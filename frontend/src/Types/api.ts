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
  conferencia?: string | null;
  municipios_na_media?: number | null;
  aviso?: string | null;
  conta_contabil?: string | null;
  territorio_id?: string | null;
  territorio_nome?: string | null;
  substancia?: string | null;
  titular_id?: string | null;
  titular_nome?: string | null;
  processo_cobranca?: string | null;
  numero_auto?: string | null;
  processo_minerario?: string | null;
  ano_publicacao?: number | null;
  mes_publicacao?: number | null;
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

export type AgruparAgregacao = "ano" | "mes" | "municipio" | "categoria" | "periodo" | "substancia" | "titular";
export type BaseAgregacao = "recorte" | "ri" | "para" | "brasil";
export type MediaAgregacao = "com_registro" | "todos" | "com_registro_sem_foco" | "todos_sem_foco";

export interface FiltrosAgregacao {
  agrupar?: AgruparAgregacao | AgruparAgregacao[];
  base?: BaseAgregacao;
  municipio_id?: string | string[];
  categoria?: string;
  substancia?: string | string[];
  titular_id?: string | string[];
  ano_inicio?: number;
  ano_fim?: number;
  mes_inicio?: number;
  mes_fim?: number;
  limite?: number;
  comparar_media?: MediaAgregacao;
}

/** Uma soma de observações publicadas retornada por GET /api/v1/agregacoes/{indicador}. */
export interface Agregado {
  indicador: string;
  ano: number | null;
  mes: number | null;
  municipio_id: string | null;
  municipio_nome: string | null;
  categoria: string | null;
  categoria_nome: string | null;
  substancia: string | null;
  titular_id: string | null;
  titular_nome: string | null;
  valor: string | number;
  unidade: string;
  natureza_valor: "informado" | "zero real";
  valor_base: string | number | null;
  participacao: string | number | null;
  resto_da_base: string | number | null;
  estado_validacao: EstadoValidacao;
  parcial: boolean;
  ultimo_mes: number | null;
  municipios_com_meses_ausentes: number;
  aviso: string | null;
  fonte: string;
  edicao_fonte: string | null;
  atualizado_em: string | null;
  versao_tratamento: string;
  media_ri?: string | number | null;
  vezes_media_ri?: string | number | null;
  media_para?: string | number | null;
  vezes_media_para?: string | number | null;
  media_brasil?: string | number | null;
  vezes_media_brasil?: string | number | null;
}

export interface MesesAusentes {
  ano: number;
  categoria: string | null;
  municipio_id: string;
  municipio_nome: string;
  meses: number[];
}

export interface RespostaAgregacao {
  filtros: Record<string, string | number | string[] | null>;
  versao_dados: string | null;
  notas: string[];
  dados: Agregado[];
  meses_ausentes: MesesAusentes[];
  status: StatusIndicador;
}

export interface FiltrosResumo {
  municipio_id?: string | string[];
  categoria?: string;
  ano_inicio?: number;
  ano_fim?: number;
  somar_municipios?: boolean;
}

/** Uma série anual resumida retornada por GET /api/v1/resumos/{indicador}. */
export interface Resumo {
  indicador: string;
  nivel_territorial: string;
  municipio_id: string | null;
  municipio_nome: string | null;
  territorio_id: string | null;
  territorio_nome: string | null;
  grupo: string | null;
  categoria: string | null;
  categoria_nome: string | null;
  substancia: string | null;
  titular_id: string | null;
  titular_nome: string | null;
  unidade: string;
  ano_inicial: number;
  valor_inicial: string | number;
  ano_final: number;
  valor_final: string | number;
  diferenca: string | number;
  variacao_percentual: string | number | null;
  ano_maior: number;
  valor_maior: string | number;
  ano_menor: number;
  valor_menor: string | number;
  soma: string | number | null;
  anos_com_valor: number;
  anos_sem_valor: string | null;
  aviso: string | null;
  fonte: string;
  atualizado_em: string | null;
}

export interface RespostaResumo {
  filtros: Record<string, string | number | boolean | string[] | null>;
  versao_dados: string | null;
  notas: string[];
  dados: Resumo[];
  status: StatusIndicador;
}
