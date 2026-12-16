import type {
  DimensaoId,
  FiltrosDimensao,
  RespostaDimensao,
  Saude,
  StatusIndicador,
} from "../Types/api";

/**
 * Base da API:
 * - Em dev (`npm run dev`), se VITE_API_URL estiver vazio, usa caminhos relativos
 *   que o proxy do Vite (vite.config.ts) encaminha para http://127.0.0.1:8000.
 * - Em produção (ou apontando para outra origem), configure VITE_API_URL no .env
 *   e libere a origem do front-end em OBS_CORS_ORIGENS no backend (ADR-015).
 */
export const API_BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

/**
 * Prazo máximo de validade do cache em memória das consultas de dimensão (F25):
 * 60 segundos. Ao vencer, a próxima chamada revalida contra o servidor (aproveitando
 * ETag/304 no modo padrão do `fetch`) e invalida o cache inteiro se `versao_dados` mudar.
 */
export const CACHE_TTL_MS = 60_000;

export class ErroApi extends Error {
  readonly status?: number;
  constructor(mensagem: string, status?: number) {
    super(mensagem);
    this.name = "ErroApi";
    this.status = status;
  }
}

interface EntradaCache<T> {
  dados: T;
  expiraEm: number;
  versao: string | null;
}

interface ChamadaCompartilhada<T> {
  promise: Promise<T>;
  controller: AbortController;
  consumidores: number;
  geracaoInicio: number;
}

const cacheDimensoes = new Map<string, EntradaCache<RespostaDimensao>>();
const chamadasEmAndamento = new Map<string, ChamadaCompartilhada<RespostaDimensao>>();
let versaoConhecida: string | null = null;
let geracaoCache = 0;

/** Limpa o estado de cache em memória (útil em testes e resets explícitos). */
export function limparCacheApi(): void {
  cacheDimensoes.clear();
  for (const ch of chamadasEmAndamento.values()) {
    ch.controller.abort();
  }
  chamadasEmAndamento.clear();
  versaoConhecida = null;
  geracaoCache += 1;
}

function criarAbortError(): DOMException {
  return new DOMException("Requisição cancelada.", "AbortError");
}

async function requisitarJson<T>(caminho: string, signal?: AbortSignal): Promise<T> {
  const url = `${API_BASE}${caminho}`;
  let resp: Response;
  try {
    resp = await fetch(url, {
      signal,
      headers: { Accept: "application/json" },
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new ErroApi(
      "Não foi possível conectar ao servidor de dados. Verifique se o serviço está ativo.",
    );
  }

  if (!resp.ok) {
    let detalhe = `Erro HTTP ${resp.status}`;
    try {
      const corpo = (await resp.json()) as { detail?: string | Array<{ msg?: string }> };
      if (typeof corpo.detail === "string") {
        detalhe = corpo.detail;
      } else if (Array.isArray(corpo.detail) && corpo.detail[0]?.msg) {
        detalhe = corpo.detail[0].msg;
      }
    } catch {
      /* corpo sem JSON */
    }
    throw new ErroApi(detalhe, resp.status);
  }

  return (await resp.json()) as T;
}

function montarQuery(filtros: FiltrosDimensao): string {
  const params = new URLSearchParams();
  if (filtros.municipio_id) params.set("municipio_id", filtros.municipio_id);
  if (filtros.ano_inicio !== undefined) params.set("ano_inicio", String(filtros.ano_inicio));
  if (filtros.ano_fim !== undefined) params.set("ano_fim", String(filtros.ano_fim));
  if (filtros.periodicidade) params.set("periodicidade", filtros.periodicidade);
  if (filtros.categoria) params.set("categoria", filtros.categoria);
  if (filtros.indicador) {
    const lista = Array.isArray(filtros.indicador) ? [...filtros.indicador].sort() : [filtros.indicador];
    for (const ind of lista) {
      if (ind) params.append("indicador", ind);
    }
  }
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function buscarSaude(signal?: AbortSignal): Promise<Saude> {
  return requisitarJson<Saude>("/saude", signal);
}

export function buscarStatusIndicadores(signal?: AbortSignal): Promise<StatusIndicador[]> {
  return requisitarJson<StatusIndicador[]>("/api/v1/indicadores/status", signal);
}

function anexarConsumidor<T>(
  chamada: ChamadaCompartilhada<T>,
  chave: string,
  signal?: AbortSignal,
): Promise<T> {
  if (signal?.aborted) {
    return Promise.reject(criarAbortError());
  }

  chamada.consumidores += 1;

  return new Promise<T>((resolve, reject) => {
    let finalizado = false;

    const aoAbortar = () => {
      if (finalizado) return;
      finalizado = true;
      chamada.consumidores = Math.max(0, chamada.consumidores - 1);
      if (chamada.consumidores === 0) {
        chamada.controller.abort();
        if (chamadasEmAndamento.get(chave) === (chamada as unknown as ChamadaCompartilhada<RespostaDimensao>)) {
          chamadasEmAndamento.delete(chave);
        }
      }
      reject(criarAbortError());
    };

    signal?.addEventListener("abort", aoAbortar, { once: true });

    chamada.promise.then(
      (valor) => {
        if (finalizado) return;
        finalizado = true;
        signal?.removeEventListener("abort", aoAbortar);
        chamada.consumidores = Math.max(0, chamada.consumidores - 1);
        resolve(valor);
      },
      (erro) => {
        if (finalizado) return;
        finalizado = true;
        signal?.removeEventListener("abort", aoAbortar);
        chamada.consumidores = Math.max(0, chamada.consumidores - 1);
        reject(erro);
      },
    );
  });
}

export function buscarDimensao(
  dimensao: DimensaoId,
  filtros: FiltrosDimensao = {},
  signal?: AbortSignal,
): Promise<RespostaDimensao> {
  if (signal?.aborted) {
    return Promise.reject(criarAbortError());
  }

  const caminho = `/api/v1/dimensoes/${dimensao}${montarQuery(filtros)}`;
  const agora = Date.now();
  const entrada = cacheDimensoes.get(caminho);
  if (entrada && agora < entrada.expiraEm) {
    return Promise.resolve(entrada.dados);
  }

  let chamada = chamadasEmAndamento.get(caminho);
  if (!chamada) {
    const controller = new AbortController();
    const geracaoInicio = geracaoCache;
    const promise = requisitarJson<RespostaDimensao>(caminho, controller.signal)
      .then((res) => {
        const novaVersao = res.versao_dados ?? null;

        // Se uma versão mais nova foi descoberta enquanto esta chamada estava em voo,
        // ignora o preenchimento do cache para não repovoar dados antigos (F25).
        if (geracaoInicio < geracaoCache) {
          if (novaVersao && versaoConhecida && novaVersao !== versaoConhecida) {
            return res;
          }
          return res;
        }

        // Se a versão mudou em relação à conhecida, invalida todo o cache anterior.
        if (versaoConhecida !== null && novaVersao !== null && novaVersao !== versaoConhecida) {
          cacheDimensoes.clear();
          geracaoCache += 1;
        }
        if (novaVersao !== null) {
          versaoConhecida = novaVersao;
        }

        cacheDimensoes.set(caminho, {
          dados: res,
          expiraEm: Date.now() + CACHE_TTL_MS,
          versao: novaVersao,
        });
        return res;
      })
      .finally(() => {
        if (chamadasEmAndamento.get(caminho) === chamada) {
          chamadasEmAndamento.delete(caminho);
        }
      });

    chamada = { promise, controller, consumidores: 0, geracaoInicio };
    chamadasEmAndamento.set(caminho, chamada);
  }

  return anexarConsumidor(chamada, caminho, signal);
}

export function urlCsvDimensao(dimensao: DimensaoId, filtros: FiltrosDimensao = {}): string {
  return `${API_BASE}/api/v1/dimensoes/${dimensao}.csv${montarQuery(filtros)}`;
}
