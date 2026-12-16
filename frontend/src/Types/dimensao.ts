/**
 * Tipos compartilhados da dimensão (páginas Social, Econômica, Ambiental e Institucional).
 * Descrevem os dados que as páginas originais (HTML do protótipo) montavam em `dadosDimensao()`
 * e a API que o assistente usava (`window.OBCFEM`), agora sem variáveis globais.
 */

export type DimensaoId = "social" | "economica" | "ambiental" | "institucional";

export type TipoGrafico =
  | "linhas"
  | "barras"
  | "barrasH"
  | "composicao"
  | "dispersao"
  | "piramide"
  | "rosca"
  | "mapa"
  | "explorador";

/** [nome, cor, tracejado] — as 5 comparações fixas (Parauapebas, Canaã, médias…). */
export type SerieDef = [nome: string, cor: string, tracejado: boolean];

export interface Serie {
  nome: string;
  cor: string;
  tracejado?: boolean;
  grupo?: string | null;
  valores: Array<number | null>;
  /** Marca ponto a ponto quais períodos estão com estado_validacao === "provisório" (F23). */
  provisorios?: boolean[];
  /** Mês de referência de cada ponto quando o dado é acumulado/provisório (F23). */
  mesesReferencia?: Array<number | null>;
}

export interface Item {
  nome: string;
  cor: string;
  valor: number | null;
  grupo?: string | null;
  tracejado?: boolean;
  /** Indica se este item específico está provisório (F23). */
  provisorio?: boolean;
  mesReferencia?: number | null;
}

export interface LinhaComposicao {
  nome: string;
  partes: Array<number | null>;
  grupo?: string | null;
  cor?: string;
  tracejado?: boolean;
}

export interface Ponto {
  x: number;
  y: number;
  cor: string;
  rotulo: string;
  destaque?: boolean;
}

export interface EixoDispersao {
  titulo: string;
  casas?: number;
}

export interface ClasseRosca {
  nome: string;
  ha: number;
  cor: string;
}

export interface FuncaoDespesa {
  cod: string;
  nome: string;
  palavras?: string;
  subs: Array<{ cod: string; nome: string; palavras?: string }>;
}

/** Campos de todos os tipos de gráfico juntos; cada tipo usa só os seus. */
export interface DadosGrafico {
  titulo: string;
  sub?: string;
  fonte: string;
  /** Indicador da API que alimenta este gráfico (declaração explícita no protótipo — F21 / RN-ENT-01). */
  indicadorAlvo?: string;
  /** Verdadeiro somente quando a série foi alimentada pela API publicada (RN-ENT-01 / F3). */
  real?: boolean;
  /** Identificador do indicador na API quando o gráfico usa dados reais publicados (RN-ENT-03 / F5). */
  indicadorApi?: string;
  /** Indica presença de observações com estado_validacao === "provisório" (RN-CFE-06 / F2). */
  provisorio?: boolean;
  /** Edição da fonte informada pela API nos metadados. */
  edicaoFonte?: string | null;
  /** Referência de dados da palestra do protótipo (nunca recebe selo "Dados reais"). */
  referenciaPalestra?: boolean;
  nota?: string;
  ano?: string;
  casas?: number;
  prefixo?: boolean;
  unidade?: string;
  altura?: number;
  yMin?: number;
  // linhas / barras
  rotulos?: string[];
  conectarLacunas?: boolean;
  categorias?: string[];
  series?: Serie[];
  // barrasH
  itens?: Item[];
  // composicao
  linhas?: LinhaComposicao[];
  cores?: string[];
  // dispersao
  pontos?: Ponto[];
  eixoX?: EixoDispersao;
  eixoY?: EixoDispersao;
  quadrantes?: { x?: number; y?: number; supEsq: string; supDir: string; infEsq: string; infDir: string };
  legenda?: Array<{ nome: string; cor: string }>;
  // piramide
  faixas?: string[];
  homens?: number[];
  mulheres?: number[];
  // rosca
  classes?: ClasseRosca[];
  // mapa (ilustração)
  semente?: number;
  mineracao?: boolean;
  urbano?: number;
  floresta?: number;
  _legenda?: Array<{ nome: string; pct: number }>;
  // explorador da despesa
  funcoes?: FuncaoDespesa[];
  anos?: number[];
  anoPadrao?: number;
  pop?: number[][];
  valor?: (k: number, ano: number, cod: string, etapa: string) => number;
  /** Quando preenchido pela API SICONFI, fornece valores totais em R$ nominais (F22). */
  valorTotalReais?: (k: number, ano: number, cod: string, etapa: string) => number | null;
}

export interface Grafico {
  tipo: TipoGrafico;
  dados: DadosGrafico;
  largo: boolean;
  /** Largura da grade (3 ou 6 colunas) em gráficos pequenos. */
  span?: number;
}

export interface Secao {
  id: string;
  titulo: string;
  pergunta?: string;
  cruzamento?: boolean;
  graficos: Grafico[];
}

export interface DadosDimensao {
  SER: SerieDef[];
  secoes: Secao[];
}

// ----------------------------------------------------------------------------
// API que o assistente usa para "ver" e agir sobre a página (antes: window.OBCFEM)
// ----------------------------------------------------------------------------

export interface GraficoResumo {
  i: number;
  tipo: TipoGrafico;
  titulo: string;
  sub: string;
  fonte: string;
  real: boolean;
  descricao: string;
  nota: string;
}

export interface TemaResumo {
  id: string;
  titulo: string;
  pergunta: string;
  graficos: GraficoResumo[];
}

export interface EstadoResumo {
  tema: string;
  de: number;
  ate: number;
  /** Nomes das comparações ligadas. */
  ativos: string[];
}

export interface GraficoDetalhe extends GraficoResumo {
  /** Dados completos, sem filtros. */
  dados: DadosGrafico;
  /** Dados já filtrados por período e comparações (null no explorador). */
  filtrado: DadosGrafico | null;
  foraDoPeriodo: boolean;
  anoUnico: number | null;
}

export interface ApiDimensao {
  dimensao: { id: DimensaoId; titulo: string };
  series: Array<{ nome: string; cor: string; tracejado: boolean }>;
  /** Anos disponíveis nos filtros (ordem crescente). */
  anos: number[];
  temas(): TemaResumo[];
  estado(): EstadoResumo;
  grafico(temaId: string, i: number): GraficoDetalhe | null;
  escolherTema(id: string): void;
  definirPeriodo(de: number | null, ate: number | null): boolean;
  definirSeries(nomes: string[]): boolean;
  restaurar(): void;
  /** Troca de aba (se preciso), rola até o gráfico e o destaca por alguns segundos. */
  destacar(temaId: string | null, i: number): void;
  /** Avisa quando tema, período ou comparações mudam (antes: evento "obcfem:estado"). Devolve a função que cancela. */
  assinar(aoMudar: () => void): () => void;
}
