import type {
  DimensaoId,
  FiltrosAgregacao,
  FiltrosDimensao,
  FiltrosResumo,
  RespostaAgregacao,
  RespostaDimensao,
  RespostaResumo,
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

interface ComVersao {
  versao_dados: string | null;
}

const cacheConsultas = new Map<string, EntradaCache<ComVersao>>();
const chamadasEmAndamento = new Map<string, ChamadaCompartilhada<ComVersao>>();
let versaoConhecida: string | null = null;
let geracaoCache = 0;

/** Limpa o estado de cache em memória (útil em testes e resets explícitos). */
export function limparCacheApi(): void {
  cacheConsultas.clear();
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

function adicionarListaOrdenada(params: URLSearchParams, chave: string, valor?: string | string[]): void {
  if (!valor) return;
  const lista = Array.isArray(valor) ? [...valor].sort() : [valor];
  for (const item of lista) {
    if (item) params.append(chave, item);
  }
}

function montarQuery(filtros: FiltrosDimensao): string {
  const params = new URLSearchParams();
  if (filtros.municipio_id) params.set("municipio_id", filtros.municipio_id);
  if (filtros.ano_inicio !== undefined) params.set("ano_inicio", String(filtros.ano_inicio));
  if (filtros.ano_fim !== undefined) params.set("ano_fim", String(filtros.ano_fim));
  if (filtros.periodicidade) params.set("periodicidade", filtros.periodicidade);
  if (filtros.categoria) params.set("categoria", filtros.categoria);
  adicionarListaOrdenada(params, "indicador", filtros.indicador);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

function montarQueryAgregacao(filtros: FiltrosAgregacao): string {
  const params = new URLSearchParams();
  adicionarListaOrdenada(params, "agrupar", filtros.agrupar);
  if (filtros.base) params.set("base", filtros.base);
  adicionarListaOrdenada(params, "municipio_id", filtros.municipio_id);
  if (filtros.categoria) params.set("categoria", filtros.categoria);
  adicionarListaOrdenada(params, "substancia", filtros.substancia);
  adicionarListaOrdenada(params, "titular_id", filtros.titular_id);
  if (filtros.ano_inicio !== undefined) params.set("ano_inicio", String(filtros.ano_inicio));
  if (filtros.ano_fim !== undefined) params.set("ano_fim", String(filtros.ano_fim));
  if (filtros.mes_inicio !== undefined) params.set("mes_inicio", String(filtros.mes_inicio));
  if (filtros.mes_fim !== undefined) params.set("mes_fim", String(filtros.mes_fim));
  if (filtros.limite !== undefined) params.set("limite", String(filtros.limite));
  if (filtros.comparar_media) params.set("comparar_media", filtros.comparar_media);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

function montarQueryResumo(filtros: FiltrosResumo): string {
  const params = new URLSearchParams();
  adicionarListaOrdenada(params, "municipio_id", filtros.municipio_id);
  if (filtros.categoria) params.set("categoria", filtros.categoria);
  if (filtros.ano_inicio !== undefined) params.set("ano_inicio", String(filtros.ano_inicio));
  if (filtros.ano_fim !== undefined) params.set("ano_fim", String(filtros.ano_fim));
  if (filtros.somar_municipios) params.set("somar_municipios", "true");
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
        if (chamadasEmAndamento.get(chave) === (chamada as unknown as ChamadaCompartilhada<ComVersao>)) {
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

function buscarComCache<T extends ComVersao>(caminho: string, signal?: AbortSignal): Promise<T> {
  if (signal?.aborted) {
    return Promise.reject(criarAbortError());
  }

  const agora = Date.now();
  const entrada = cacheConsultas.get(caminho);
  if (entrada && agora < entrada.expiraEm) {
    return Promise.resolve(entrada.dados as T);
  }

  let chamada = chamadasEmAndamento.get(caminho);
  if (!chamada || chamada.geracaoInicio !== geracaoCache) {
    const controller = new AbortController();
    const geracaoInicio = geracaoCache;
    const promise = requisitarJson<T>(caminho, controller.signal)
      .then((res) => {
        const novaVersao = res.versao_dados ?? null;

        // Se uma versão mais nova foi descoberta enquanto esta chamada estava em voo,
        // ignora o preenchimento do cache para não repovoar dados antigos (F25).
        if (geracaoInicio < geracaoCache) {
          return res;
        }

        // Se a versão mudou em relação à conhecida, invalida todo o cache anterior.
        if (versaoConhecida !== null && novaVersao !== null && novaVersao !== versaoConhecida) {
          cacheConsultas.clear();
          geracaoCache += 1;
        }
        if (novaVersao !== null) {
          versaoConhecida = novaVersao;
        }

        cacheConsultas.set(caminho, {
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

  return anexarConsumidor(chamada as ChamadaCompartilhada<T>, caminho, signal);
}

export function buscarDimensao(
  dimensao: DimensaoId,
  filtros: FiltrosDimensao = {},
  signal?: AbortSignal,
): Promise<RespostaDimensao> {
  const caminho = `/api/v1/dimensoes/${dimensao}${montarQuery(filtros)}`;
  return buscarComCache<RespostaDimensao>(caminho, signal);
}

export function urlCsvDimensao(dimensao: DimensaoId, filtros: FiltrosDimensao = {}): string {
  return `${API_BASE}/api/v1/dimensoes/${dimensao}.csv${montarQuery(filtros)}`;
}

export function buscarAgregacao(
  indicador: string,
  filtros: FiltrosAgregacao = {},
  signal?: AbortSignal,
): Promise<RespostaAgregacao> {
  const caminho = `/api/v1/agregacoes/${encodeURIComponent(indicador)}${montarQueryAgregacao(filtros)}`;
  return buscarComCache<RespostaAgregacao>(caminho, signal);
}

export function urlCsvAgregacao(indicador: string, filtros: FiltrosAgregacao = {}): string {
  return `${API_BASE}/api/v1/agregacoes/${encodeURIComponent(indicador)}.csv${montarQueryAgregacao(filtros)}`;
}

export function buscarResumo(
  indicador: string,
  filtros: FiltrosResumo = {},
  signal?: AbortSignal,
): Promise<RespostaResumo> {
  const caminho = `/api/v1/resumos/${encodeURIComponent(indicador)}${montarQueryResumo(filtros)}`;
  return buscarComCache<RespostaResumo>(caminho, signal);
}

export function urlCsvResumo(indicador: string, filtros: FiltrosResumo = {}): string {
  return `${API_BASE}/api/v1/resumos/${encodeURIComponent(indicador)}.csv${montarQueryResumo(filtros)}`;
}
