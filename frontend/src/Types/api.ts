/**
 * Tipos TypeScript gerados a partir do contrato oficial:
 * docs/api/openapi-producao.yaml (Observatório CFEM — camada publicada).
 */

export type DimensaoId = "social" | "economica" | "ambiental" | "institucional";
export type Periodicidade = "mensal" | "anual";
export type NivelTerritorial = "município" | "RI" | "global" | "grupo" | "estado" | "pais";
export type NaturezaValor =
  | "informado"
  | "zero real"
  | "zero calculado"
  | "zero arredondado"
  | "ausente"
  | "não divulgado"
  | "não aplicável";
export type EstadoValidacao = "validado" | "provisório";
export type SituacaoIndicador = "publicado" | "sem_dado_validado";
export type EstadoSaude = "pronto" | "sem_publicacao" | "publicacao_invalida";

export interface Metadados {
  fonte: string;
  edicao?: string | null;
  metodo: string;
  limitacoes: string;
}

/** Uma observação no esquema comum (RN-MOD-03). */
export interface Observacao {
  indicador: string;
  municipio_id: string | null;
  municipio_nome: string | null;
  nivel_territorial: NivelTerritorial;
  ano: number;
  mes: number | null;
  /** Último mês incluído quando o acumulado do ano em aberto é provisório (RN-CFE-06). */
  mes_referencia?: number | null;
  /** Dinheiro sai como texto decimal (RN-CFE-11); ausente é null (RN-MOD-12). */
  valor: string | number | null;
  unidade: string;
  natureza_valor: NaturezaValor;
  estado_validacao: EstadoValidacao;
  fonte: string;
  edicao_fonte: string | null;
  atualizado_em: string | null;
  versao_tratamento: string;
  categoria?: string | null;
  categoria_nome?: string | null;
  grupo?: string | null;
}

/** Situação de publicação de um indicador (RN-ENT-04). */
export interface StatusIndicador {
  indicador: string;
  situacao: SituacaoIndicador;
  motivo?: string | null;
  ano_referencia?: number | null;
  atualizado_em?: string | null;
  metadados: Metadados;
}

/** Envelope híbrido retornado por GET /api/v1/dimensoes/{dimensao} (ADR-010). */
export interface RespostaDimensao {
  filtros: Record<string, string | number | string[] | null>;
  versao_dados: string | null;
  notas: string[];
  dados: Observacao[];
  status: StatusIndicador[];
  metadados: Record<string, Metadados>;
  lacunas: string[];
}

export interface Saude {
  estado: EstadoSaude;
  motivo?: string | null;
}

export interface FiltrosDimensao {
  municipio_id?: string;
  ano_inicio?: number;
  ano_fim?: number;
  periodicidade?: Periodicidade;
  categoria?: string;
  /** Um ou mais indicadores da dimensão (repetidos na query string). */
  indicador?: string | string[];
}
