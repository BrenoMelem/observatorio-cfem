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

export class ErroApi extends Error {
  readonly status?: number;
  constructor(mensagem: string, status?: number) {
    super(mensagem);
    this.name = "ErroApi";
    this.status = status;
  }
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
      "Não foi possível conectar à API do Observatório. Verifique se o backend está rodando em http://127.0.0.1:8000.",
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
    const lista = Array.isArray(filtros.indicador) ? filtros.indicador : [filtros.indicador];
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

export function buscarDimensao(
  dimensao: DimensaoId,
  filtros: FiltrosDimensao = {},
  signal?: AbortSignal,
): Promise<RespostaDimensao> {
  return requisitarJson<RespostaDimensao>(
    `/api/v1/dimensoes/${dimensao}${montarQuery(filtros)}`,
    signal,
  );
}

export function urlCsvDimensao(dimensao: DimensaoId, filtros: FiltrosDimensao = {}): string {
  return `${API_BASE}/api/v1/dimensoes/${dimensao}.csv${montarQuery(filtros)}`;
}
