import type {
  FiltrosDimensao,
  Observacao,
  RespostaAgregacao,
  RespostaDimensao,
  RespostaResumo,
} from "../Types/api";
import type { DadosDimensao, DimensaoId, Grafico, Serie } from "../Types/dimensao";

export const IBGE_PARAUAPEBAS = "1505536";
export const IBGE_CANAA = "1502152";
export const IBGE_MARABA = "1504208";

/**
 * Filtros enxutos por dimensão para evitar baixar a dimensão inteira (RN-ENT-03).
 * Usa o parâmetro repetível `indicador` da API, consumindo séries prontas (F29 / RN-ENT-01).
 */
export function filtrosApiPorDimensao(dimId: DimensaoId): FiltrosDimensao {
  if (dimId === "economica") {
    return {
      periodicidade: "anual",
      indicador: [
        "cfem_arrecadada",
        "preco_minerio_ferro_spot_media_anual",
        "preco_cobre_media_anual",
        "pib_indice",
        "participacao_municipio_no_pib_ri",
        "pib_per_capita",
        "pib_per_capita_ri",
        "percentual_setor_no_vab",
        "percentual_impostos_no_pib",
        "percentual_impostos_na_receita_corrente",
        "percentual_investimento_na_despesa",
        "percentual_na_receita_corrente",
        "participacao_icms_na_ri",
        "investimento_pago",
        "investimento_pago_media_ri",
        "investimento_pago_por_habitante",
      ],
    };
  }
  if (dimId === "social") {
    return {
      periodicidade: "anual",
      indicador: ["populacao_estimada", "populacao_censitaria", "populacao_estimada_media_ri"],
    };
  }
  // Ambiental e Institucional: consulta leve apenas do total de despesa liquidada para status/lacunas
  return {
    periodicidade: "anual",
    indicador: ["despesa_funcao_liquidada"],
    categoria: "total",
  };
}

const COR_PARAUAPEBAS = "#2a78d6";
const COR_CANAA = "#eb6834";
const COR_RI = "#6250d6";
const COR_MIN_PA = "#1baf7a";
const COR_BRASIL = "#52514e";

export interface ConsultaComplementar {
  dimensao: DimensaoId;
  filtros: FiltrosDimensao;
}

/**
 * Consultas leves complementares com filtro exato de município ou categoria
 * para evitar baixar indicadores grandes inteiros (RN-ENT-03 / limite 2 MiB).
 */
export function consultasComplementaresPorDimensao(dimId: DimensaoId): ConsultaComplementar[] {
  if (dimId === "economica") {
    return [
      {
        dimensao: "economica",
        filtros: { periodicidade: "anual", indicador: "despesa_funcao_liquidada_percentual", municipio_id: IBGE_CANAA },
      },
      { dimensao: "economica", filtros: { periodicidade: "anual", indicador: "despesa_funcao_liquidada_por_habitante", categoria: "15" } },
      { dimensao: "economica", filtros: { periodicidade: "anual", indicador: "despesa_funcao_liquidada_por_habitante", categoria: "20" } },
    ];
  }
  if (dimId === "social") {
    return (["12", "10", "08", "06"] as const).map((categoria) => ({
      dimensao: "economica" as const,
      filtros: { periodicidade: "anual", indicador: "despesa_funcao_liquidada_por_habitante", categoria },
    }));
  }
  if (dimId === "ambiental") {
    return (["17", "18"] as const).map((categoria) => ({
      dimensao: "economica" as const,
      filtros: { periodicidade: "anual", indicador: "despesa_funcao_liquidada_por_habitante", categoria },
    }));
  }
  return [
    { dimensao: "economica", filtros: { periodicidade: "anual", indicador: "despesa_funcao_liquidada_por_habitante", categoria: "04" } },
  ];
}

export function mesclarRespostasDimensao(
  principal: RespostaDimensao,
  extras: Array<RespostaDimensao | null>,
): RespostaDimensao {
  const validas = extras.filter((r): r is RespostaDimensao => r !== null);
  if (!validas.length) return principal;
  const metadados = { ...principal.metadados };
  const statusPorInd = new Map(principal.status.map((s) => [s.indicador, s]));
  const dados = [...principal.dados];
  for (const r of validas) {
    dados.push(...r.dados);
    Object.assign(metadados, r.metadados);
    for (const s of r.status) {
      if (!statusPorInd.has(s.indicador)) statusPorInd.set(s.indicador, s);
    }
  }
  return {
    ...principal,
    dados,
    metadados,
    status: [...statusPorInd.values()],
  };
}

function parseNumero(valor: string | number | null | undefined): number | null {
  if (valor === null || valor === undefined) return null;
  const n = typeof valor === "number" ? valor : Number(valor);
  return Number.isFinite(n) ? n : null;
}

function parseValor(obs: Observacao): number | null {
  if (obs.valor === null || obs.valor === undefined) return null;
  if (obs.natureza_valor === "ausente" || obs.natureza_valor === "não divulgado" || obs.natureza_valor === "não aplicável") {
    return null;
  }
  return parseNumero(obs.valor);
}

/**
 * Remove o selo `real: true` de todos os gráficos locais do protótipo (F3 / RN-ENT-01 / RN-VPU-10).
 * O selo "Dados reais" só pode aparecer em séries efetivamente vindas da API publicada.
 */
export function sanitizarDadosPrototipo(base: DadosDimensao): DadosDimensao {
  return {
    SER: base.SER,
    secoes: base.secoes.map((sec) => ({
      ...sec,
      graficos: sec.graficos.map((g) => ({
        ...g,
        dados: {
          ...g.dados,
          referenciaPalestra: Boolean(g.dados.real),
          real: false,
          indicadorApi: undefined,
          provisorio: false,
        },
      })),
    })),
  };
}

function agruparPorIndicador(dados: Observacao[]): Map<string, Observacao[]> {
  const mapa = new Map<string, Observacao[]>();
  for (const obs of dados) {
    const lista = mapa.get(obs.indicador);
    if (lista) lista.push(obs);
    else mapa.set(obs.indicador, [obs]);
  }
  return mapa;
}

function temProvisorio(lista: Observacao[]): boolean {
  return lista.some((o) => o.estado_validacao === "provisório");
}

function formatarDataIso(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : null;
}

function textoFonte(resposta: RespostaDimensao, indicador: string, fallback: string): { fonte: string; edicao: string | null } {
  const meta = resposta.metadados[indicador];
  if (!meta) return { fonte: fallback, edicao: null };
  const statusInd = resposta.status.find((s) => s.indicador === indicador);
  const dataAtualizacao = formatarDataIso(statusInd?.atualizado_em);
  return {
    fonte: dataAtualizacao ? `${meta.fonte} · atualizado em ${dataAtualizacao}` : meta.fonte,
    edicao: meta.edicao ?? null,
  };
}

function serieAnualGlobal(obsList: Observacao[]): {
  anos: string[];
  valores: Array<number | null>;
  provisorios: boolean[];
  mesesReferencia: Array<number | null>;
} {
  const porAno = new Map<number, number>();
  const provPorAno = new Map<number, boolean>();
  const mesPorAno = new Map<number, number | null>();
  for (const o of obsList) {
    const v = parseValor(o);
    if (v === null) continue;
    porAno.set(o.ano, v);
    if (o.estado_validacao === "provisório") {
      provPorAno.set(o.ano, true);
      mesPorAno.set(o.ano, o.mes_referencia ?? o.mes ?? null);
    }
  }
  const anosNum = [...porAno.keys()].sort((a, b) => a - b);
  return {
    anos: anosNum.map(String),
    valores: anosNum.map((a) => porAno.get(a) ?? null),
    provisorios: anosNum.map((a) => Boolean(provPorAno.get(a))),
    mesesReferencia: anosNum.map((a) => mesPorAno.get(a) ?? null),
  };
}

function estadoProvisorioPorAno(
  obsList: Observacao[],
  predicado: (o: Observacao) => boolean,
  anosNum: number[],
): { provisorios: boolean[]; mesesReferencia: Array<number | null> } {
  const provPorAno = new Map<number, boolean>();
  const mesPorAno = new Map<number, number>();
  for (const o of obsList) {
    if (!predicado(o)) continue;
    if (parseValor(o) === null) continue;
    if (o.estado_validacao === "provisório") {
      provPorAno.set(o.ano, true);
      const refMes = o.mes_referencia ?? o.mes ?? null;
      if (refMes !== null) {
        mesPorAno.set(o.ano, Math.max(mesPorAno.get(o.ano) ?? 0, refMes));
      }
    }
  }
  return {
    provisorios: anosNum.map((a) => Boolean(provPorAno.get(a))),
    mesesReferencia: anosNum.map((a) => mesPorAno.get(a) ?? null),
  };
}

function seriePorMunicipio(
  obsList: Observacao[],
  municipioId: string,
  anosNum: number[],
  fatorDivisao = 1,
): Array<number | null> {
  const porAno = new Map<number, number>();
  for (const o of obsList) {
    if (o.municipio_id !== municipioId) continue;
    const v = parseValor(o);
    if (v === null) continue;
    porAno.set(o.ano, v);
  }
  return anosNum.map((a) => {
    const v = porAno.get(a);
    return v === undefined ? null : v / fatorDivisao;
  });
}

function seriePorFiltro(
  obsList: Observacao[],
  predicado: (o: Observacao) => boolean,
  anosNum: number[],
  fatorDivisao = 1,
): Array<number | null> {
  const porAno = new Map<number, number>();
  for (const o of obsList) {
    if (!predicado(o)) continue;
    const v = parseValor(o);
    if (v === null) continue;
    porAno.set(o.ano, v);
  }
  return anosNum.map((a) => {
    const v = porAno.get(a);
    return v === undefined ? null : v / fatorDivisao;
  });
}

function aplicarEconomica(g: Grafico, porInd: Map<string, Observacao[]>, resposta: RespostaDimensao): Grafico {
  const alvo = g.dados.indicadorAlvo;
  if (!alvo) return g;

  // 1. CFEM arrecadada (ANM) — F18 / F21: exibe explicitamente arrecadação total da CFEM
  if (alvo === "cfem_arrecadada") {
    const obs = porInd.get("cfem_arrecadada");
    if (!obs?.length) return g;
    const anosNum = [...new Set(obs.filter((o) => o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA).map((o) => o.ano))].sort(
      (a, b) => a - b,
    );
    if (!anosNum.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "cfem_arrecadada", g.dados.fonte);
    const series: Serie[] = [
      {
        nome: "Parauapebas",
        cor: COR_PARAUAPEBAS,
        tracejado: false,
        valores: seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum, 1e6),
        ...estadoProvisorioPorAno(obs, (o) => o.municipio_id === IBGE_PARAUAPEBAS, anosNum),
      },
      {
        nome: "Canaã dos Carajás",
        cor: COR_CANAA,
        tracejado: false,
        valores: seriePorMunicipio(obs, IBGE_CANAA, anosNum, 1e6),
        ...estadoProvisorioPorAno(obs, (o) => o.municipio_id === IBGE_CANAA, anosNum),
      },
    ];
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `CFEM arrecadada, ${anosNum[0]}–${anosNum[anosNum.length - 1]}`,
        sub: "R$ milhões por ano · arrecadação total (não equivale à cota municipal)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "cfem_arrecadada",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        series,
        nota: "Valores nominais da arrecadação total da CFEM por município, considerando apenas anos com 12 meses validados pela ANM. Pela regra legal de repartição, a cota do município produtor corresponde a 65% até 2017 e 60% a partir de 2018. Método completo disponível no CSV.",
      },
    };
  }

  // 2. Preço do minério de ferro (média anual pronta na API; F29)
  if (alvo === "preco_minerio_ferro_spot") {
    const obs = porInd.get("preco_minerio_ferro_spot_media_anual");
    if (!obs?.length) return g;
    const { anos, valores, provisorios, mesesReferencia } = serieAnualGlobal(obs);
    if (!anos.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "preco_minerio_ferro_spot_media_anual", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Preço do minério de ferro (spot), ${anos[0]}–${anos[anos.length - 1]}`,
        sub: "US$ por tonelada métrica seca (média anual)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "preco_minerio_ferro_spot_media_anual",
        provisorio: provisorios.some(Boolean),
        rotulos: anos,
        conectarLacunas: false,
        series: [
          {
            nome: "Minério de ferro (spot 62% Fe)",
            cor: "#1c1e21",
            tracejado: false,
            grupo: null,
            valores,
            provisorios,
            mesesReferencia,
          },
        ],
        nota: "Preço internacional de referência (62% Fe, cfr China), não equivale ao preço realizado por município ou empresa. Períodos ainda abertos são destacados como provisórios. Método completo disponível no CSV.",
      },
    };
  }

  // 3. Preço do cobre (média anual pronta na API; F29)
  if (alvo === "preco_cobre") {
    const obs = porInd.get("preco_cobre_media_anual");
    if (!obs?.length) return g;
    const { anos, valores, provisorios, mesesReferencia } = serieAnualGlobal(obs);
    if (!anos.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "preco_cobre_media_anual", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Preço do cobre, ${anos[0]}–${anos[anos.length - 1]}`,
        sub: "US$ por tonelada (média anual)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "preco_cobre_media_anual",
        provisorio: provisorios.some(Boolean),
        rotulos: anos,
        conectarLacunas: false,
        series: [
          {
            nome: "Cobre (Pink Sheet)",
            cor: "#b86a12",
            tracejado: false,
            grupo: null,
            valores,
            provisorios,
            mesesReferencia,
          },
        ],
        nota: "Preço internacional de referência do cobre (World Bank Pink Sheet), não equivale ao preço realizado localmente. Períodos ainda abertos são destacados como provisórios. Método completo disponível no CSV.",
      },
    };
  }

  // 4. Dinâmica econômica: PIB (índice pronto na API `pib_indice`; F29 / RN-MOD-10)
  if (alvo === "pib") {
    const obs = porInd.get("pib_indice");
    if (!obs?.length) return g;
    const anosTodos = obs.filter((o) => parseValor(o) !== null).map((o) => o.ano);
    if (!anosTodos.length) return g;
    const anoInicial = Math.min(...anosTodos);
    const anoFinal = Math.max(...anosTodos);
    const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);
    const valsP = seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum);
    const valsC = seriePorMunicipio(obs, IBGE_CANAA, anosNum);
    if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;

    const series: Serie[] = [
      { nome: "Parauapebas", cor: COR_PARAUAPEBAS, tracejado: false, valores: valsP },
      { nome: "Canaã dos Carajás", cor: COR_CANAA, tracejado: false, valores: valsC },
    ];
    const valsRI = seriePorFiltro(obs, (o) => o.nivel_territorial === "RI", anosNum);
    if (valsRI.some((v) => v !== null)) {
      series.push({ nome: "RI Carajás", grupo: "Média RI Carajás", cor: COR_RI, tracejado: true, valores: valsRI });
    }
    const valsPA = seriePorFiltro(obs, (o) => o.nivel_territorial === "estado", anosNum);
    if (valsPA.some((v) => v !== null)) {
      series.push({ nome: "Pará", grupo: null, cor: COR_MIN_PA, tracejado: true, valores: valsPA });
    }
    const valsBR = seriePorFiltro(obs, (o) => o.nivel_territorial === "pais", anosNum);
    if (valsBR.some((v) => v !== null)) {
      series.push({ nome: "Brasil", grupo: "Média do Brasil", cor: COR_BRASIL, tracejado: true, valores: valsBR });
    }

    const unidadeBase = obs.find((o) => o.unidade)?.unidade ?? "índice (2010 = 100)";
    const { fonte, edicao } = textoFonte(resposta, "pib_indice", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Dinâmica econômica: PIB, ${anoInicial}–${anoFinal}`,
        sub: `${unidadeBase}, PIB a preços correntes (IBGE)`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "pib_indice",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        conectarLacunas: false,
        series,
        nota: "Índice do PIB a preços correntes do IBGE com base comum a todos os territórios exibidos. Anos sem valor publicado permanecem vazios. Método completo disponível no CSV.",
      },
    };
  }

  // Participação no PIB regional pronta na API (`participacao_municipio_no_pib_ri`; F29 / RN-IND-09)
  if (alvo === "participacao_pib_ri") {
    const obs = porInd.get("participacao_municipio_no_pib_ri");
    if (!obs?.length) return g;
    const anosPolos = obs
      .filter((o) => (o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA) && parseValor(o) !== null)
      .map((o) => o.ano);
    if (!anosPolos.length) return g;
    const anoInicial = Math.min(...anosPolos);
    const anoFinal = Math.max(...anosPolos);
    const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);
    const valsP = seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum);
    const valsC = seriePorMunicipio(obs, IBGE_CANAA, anosNum);
    if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;
    const { fonte, edicao } = textoFonte(resposta, "participacao_municipio_no_pib_ri", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Participação no PIB da RI Carajás, ${anoInicial}–${anoFinal}`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "participacao_municipio_no_pib_ri",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        conectarLacunas: false,
        series: [
          { nome: "Parauapebas", cor: COR_PARAUAPEBAS, valores: valsP },
          { nome: "Canaã dos Carajás", cor: COR_CANAA, valores: valsC },
        ],
        nota: "Participação de cada município na soma do PIB dos 12 municípios da RI Carajás, em valores nominais. O ano sem os 12 valores publicados permanece vazio. Método completo disponível no CSV.",
      },
    };
  }

  // PIB per capita oficial do IBGE + RI Carajás (`pib_per_capita` e `pib_per_capita_ri`; F22)
  if (alvo === "pib_per_capita") {
    const obs = porInd.get("pib_per_capita");
    if (!obs?.length) return g;
    const obsRi = porInd.get("pib_per_capita_ri") ?? [];
    const anosPolos = obs
      .filter((o) => (o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA) && parseValor(o) !== null)
      .map((o) => o.ano);
    if (!anosPolos.length) return g;
    const anoInicial = Math.min(...anosPolos);
    const anoFinal = Math.max(...anosPolos);
    const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);
    const valsP = seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum, 1e3);
    const valsC = seriePorMunicipio(obs, IBGE_CANAA, anosNum, 1e3);
    if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;
    const series: Serie[] = [
      { nome: "Parauapebas", cor: COR_PARAUAPEBAS, tracejado: false, valores: valsP },
      { nome: "Canaã dos Carajás", cor: COR_CANAA, tracejado: false, valores: valsC },
    ];
    const valsRI = seriePorFiltro(obsRi, (o) => o.nivel_territorial === "RI", anosNum, 1e3);
    if (valsRI.some((v) => v !== null)) {
      series.push({ nome: "RI Carajás", grupo: "Média RI Carajás", cor: COR_RI, tracejado: true, valores: valsRI });
    }
    const { fonte, edicao } = textoFonte(resposta, "pib_per_capita", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `PIB per capita, ${anoInicial}–${anoFinal}`,
        sub: "R$ mil por habitante, preços correntes",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "pib_per_capita",
        provisorio: temProvisorio(obs),
        casas: 1,
        prefixo: true,
        unidade: "R$ ",
        rotulos: anosNum.map(String),
        conectarLacunas: false,
        series,
        nota: "PIB per capita oficial a preços correntes (IBGE, em R$ mil por habitante) e razão regional da RI Carajás. Em 2023 o denominador usa a população censitária de 2022 enviada ao TCU. Anos sem valor publicado permanecem vazios. Método completo disponível no CSV.",
      },
    };
  }

  // Valor adicionado por setor (`percentual_setor_no_vab`; F22)
  if (alvo === "percentual_setor_no_vab") {
    const obs = porInd.get("percentual_setor_no_vab");
    if (!obs?.length) return g;
    const setores = ["industria", "servicos", "administracao_publica", "agropecuaria"] as const;
    const anosVab = [...new Set(obs.map((o) => o.ano))].sort((a, b) => b - a);
    const ultimoAno = anosVab.find((ano) =>
      [IBGE_PARAUAPEBAS, IBGE_CANAA].every((id) =>
        setores.every((cat) =>
          obs.some((o) => o.ano === ano && o.municipio_id === id && o.categoria === cat && parseValor(o) !== null),
        ),
      ),
    );
    if (ultimoAno === undefined) return g;
    const montarLinha = (nome: string, pred: (o: Observacao) => boolean) => {
      const partes = setores.map((cat) => {
        const item = obs.find((o) => o.ano === ultimoAno && o.categoria === cat && pred(o));
        return item ? parseValor(item) : null;
      });
      return partes.some((p) => p === null) ? null : { nome, partes: partes as number[] };
    };
    const linhas = [
      montarLinha("Parauapebas", (o) => o.municipio_id === IBGE_PARAUAPEBAS),
      montarLinha("Canaã dos Carajás", (o) => o.municipio_id === IBGE_CANAA),
      montarLinha("RI Carajás", (o) => o.nivel_territorial === "RI"),
    ].filter((l): l is { nome: string; partes: number[] } => l !== null);
    if (!linhas.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "percentual_setor_no_vab", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Valor adicionado por setor, ${ultimoAno}`,
        sub: "% do valor adicionado bruto (IBGE)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "percentual_setor_no_vab",
        provisorio: temProvisorio(obs.filter((o) => o.ano === ultimoAno)),
        categorias: ["Indústria", "Serviços", "Administração pública", "Agropecuária"],
        cores: ["#2a78d6", "#0f8a72", "#b88400", "#7c914b"],
        linhas,
        nota: `Participação de cada grande setor no valor adicionado bruto em ${ultimoAno} (IBGE). A indústria extrativa está incluída em Indústria. Método completo disponível no CSV.`,
      },
    };
  }

  // Composição das receitas correntes de Canaã dos Carajás por ano (`percentual_na_receita_corrente`; F22)
  if (alvo === "composicao_receitas_canaa") {
    const obs = porInd.get("percentual_na_receita_corrente")?.filter((o) => o.municipio_id === IBGE_CANAA);
    if (!obs?.length) return g;
    const chaves = ["cfem_declarada", "cota_parte_icms", "cota_parte_fpm", "impostos_proprios", "demais"] as const;
    const anos = [...new Set(obs.map((o) => o.ano))].sort((a, b) => a - b);
    const linhas = anos
      .map((ano) => {
        const partes = chaves.map((cat) => {
          const item = obs.find((o) => o.ano === ano && o.categoria === cat);
          return item ? parseValor(item) : null;
        });
        return partes.some((p) => p === null) ? null : { nome: String(ano), partes: partes as number[] };
      })
      .filter((l): l is { nome: string; partes: number[] } => l !== null);
    if (!linhas.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "percentual_na_receita_corrente", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Composição das receitas correntes de Canaã dos Carajás, ${linhas[0].nome}–${linhas[linhas.length - 1].nome}`,
        sub: "% da receita corrente bruta (Siconfi)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "percentual_na_receita_corrente",
        provisorio: temProvisorio(obs),
        categorias: [
          "CFEM declarada",
          "Cota-parte do ICMS",
          "Cota-parte do FPM",
          "Impostos próprios",
          "Demais receitas correntes",
        ],
        cores: ["#0f8a72", "#b88400", "#3d6fb0", "#7c914b", "#8a8f96"],
        linhas,
        nota: "Evolução da composição percentual da receita corrente bruta de Canaã dos Carajás (Siconfi). IPTU e ISSQN integram Impostos próprios; transferências de SUS e FUNDEB aparecem em Demais receitas. Método completo disponível no CSV.",
      },
    };
  }

  // Impostos próprios como % do PIB e % da receita corrente (`percentual_impostos_no_pib` + `percentual_impostos_na_receita_corrente`; F22)
  if (alvo === "impostos_proprios") {
    const obsPib = porInd.get("percentual_impostos_no_pib");
    const obsRec = porInd.get("percentual_impostos_na_receita_corrente");
    if (!obsPib?.length || !obsRec?.length) return g;
    const anos = [...new Set(obsPib.map((o) => o.ano))].sort((a, b) => b - a);
    const ultimoAno = anos.find((ano) =>
      [IBGE_PARAUAPEBAS, IBGE_CANAA].every(
        (id) =>
          obsPib.some((o) => o.ano === ano && o.municipio_id === id && parseValor(o) !== null) &&
          obsRec.some((o) => o.ano === ano && o.municipio_id === id && parseValor(o) !== null),
      ),
    );
    if (ultimoAno === undefined) return g;
    const par = (pred: (o: Observacao) => boolean): [number | null, number | null] => [
      seriePorFiltro(obsPib, pred, [ultimoAno])[0],
      seriePorFiltro(obsRec, pred, [ultimoAno])[0],
    ];
    const candidatas: Array<{ nome: string; cor: string; grupo?: string | null; vals: [number | null, number | null] }> = [
      { nome: "Parauapebas", cor: COR_PARAUAPEBAS, vals: par((o) => o.municipio_id === IBGE_PARAUAPEBAS) },
      { nome: "Canaã dos Carajás", cor: COR_CANAA, vals: par((o) => o.municipio_id === IBGE_CANAA) },
      { nome: "RI Carajás", cor: COR_RI, grupo: "Média RI Carajás", vals: par((o) => o.nivel_territorial === "RI") },
      { nome: "Pará", cor: COR_MIN_PA, grupo: null, vals: par((o) => o.nivel_territorial === "estado") },
    ];
    const series: Serie[] = candidatas
      .filter((c) => c.vals.some((v) => v !== null))
      .map((c) => ({ nome: c.nome, cor: c.cor, grupo: c.grupo, valores: c.vals }));
    if (!series.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "percentual_impostos_no_pib", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Impostos próprios, ${ultimoAno}`,
        sub: "Como proporção do PIB e da receita corrente (%)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "percentual_impostos_no_pib",
        provisorio: temProvisorio([...obsPib, ...obsRec].filter((o) => o.ano === ultimoAno)),
        categorias: ["% do PIB", "% da receita corrente"],
        series,
        nota: `Arrecadação própria municipal de impostos em proporção do PIB e da receita corrente bruta em ${ultimoAno} (Siconfi e IBGE). Método completo disponível no CSV.`,
      },
    };
  }

  // Canaã dos Carajás: despesa por função (`despesa_funcao_liquidada_percentual`; F22)
  if (alvo === "despesa_funcao_canaa") {
    const obs = porInd
      .get("despesa_funcao_liquidada_percentual")
      ?.filter((o) => o.municipio_id === IBGE_CANAA && o.categoria && /^\d{2}$/.test(o.categoria) && parseValor(o) !== null);
    if (!obs?.length) return g;
    const funcoesFixas = [
      { cod: "04", nome: "Administração", cor: "#b88400" },
      { cod: "12", nome: "Educação", cor: "#3d6fb0" },
      { cod: "10", nome: "Saúde", cor: "#0f8a72" },
      { cod: "15", nome: "Urbanismo", cor: "#c0407a" },
    ];
    const anos = [...new Set(obs.map((o) => o.ano))].sort((a, b) => a - b);
    const linhas = anos
      .map((ano) => {
        const partes = funcoesFixas.map((f) => {
          const item = obs.find((o) => o.ano === ano && o.categoria === f.cod);
          return item ? parseValor(item) : null;
        });
        return partes.every((p) => p !== null) ? { nome: String(ano), partes: partes as number[] } : null;
      })
      .filter((l): l is { nome: string; partes: number[] } => l !== null);
    if (!linhas.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "despesa_funcao_liquidada_percentual", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Canaã dos Carajás: despesa por função, ${linhas[0].nome}–${linhas[linhas.length - 1].nome}`,
        sub: "% da despesa total nas quatro principais funções (Siconfi)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "despesa_funcao_liquidada_percentual",
        provisorio: temProvisorio(obs),
        categorias: funcoesFixas.map((f) => f.nome),
        cores: funcoesFixas.map((f) => f.cor),
        linhas,
        nota: "Participação das quatro principais funções (Administração, Educação, Saúde e Urbanismo) na despesa liquidada total de Canaã dos Carajás (Siconfi). Demais funções ficam disponíveis no Explorador da despesa e no CSV.",
      },
    };
  }

  // 5. Investimentos como % da despesa total (SICONFI) — F20: inclui RI Carajás e médias de grupo + nota amigável
  if (alvo === "percentual_investimento_na_despesa") {
    const obs = porInd.get("percentual_investimento_na_despesa");
    if (!obs?.length) return g;
    const anosNum = [...new Set(obs.map((o) => o.ano))].sort((a, b) => a - b);
    if (!anosNum.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "percentual_investimento_na_despesa", g.dados.fonte);

    const series: Serie[] = [
      {
        nome: "Parauapebas",
        cor: COR_PARAUAPEBAS,
        tracejado: false,
        valores: seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum),
      },
      {
        nome: "Canaã dos Carajás",
        cor: COR_CANAA,
        tracejado: false,
        valores: seriePorMunicipio(obs, IBGE_CANAA, anosNum),
      },
    ];

    const valsRI = seriePorFiltro(obs, (o) => o.nivel_territorial === "RI", anosNum);
    if (valsRI.some((v) => v !== null)) {
      series.push({
        nome: "RI Carajás",
        grupo: "Média RI Carajás",
        cor: COR_RI,
        tracejado: true,
        valores: valsRI,
      });
    }

    const valsMinPA = seriePorFiltro(
      obs,
      (o) => o.nivel_territorial === "grupo" && o.grupo === "mineradores_pa",
      anosNum,
    );
    if (valsMinPA.some((v) => v !== null)) {
      series.push({
        nome: "Média dos mineradores do PA",
        grupo: "Média dos mineradores do PA",
        cor: COR_MIN_PA,
        tracejado: true,
        valores: valsMinPA,
      });
    }

    const valsBR = seriePorFiltro(
      obs,
      (o) => o.nivel_territorial === "grupo" && o.grupo === "municipios_br",
      anosNum,
    );
    const valsMinBR = valsBR.some((v) => v !== null)
      ? valsBR
      : seriePorFiltro(obs, (o) => o.nivel_territorial === "grupo" && o.grupo === "mineradores_br", anosNum);
    if (valsMinBR.some((v) => v !== null)) {
      series.push({
        nome: valsBR.some((v) => v !== null) ? "Média do Brasil" : "Média dos mineradores do Brasil",
        grupo: "Média do Brasil",
        cor: COR_BRASIL,
        tracejado: true,
        valores: valsMinBR,
      });
    }

    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Investimentos como % da despesa total, ${anosNum[0]}–${anosNum[anosNum.length - 1]}`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "percentual_investimento_na_despesa",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        series,
        nota: "Proporção de investimentos pagos (obras, instalações e equipamentos) sobre a despesa paga total, sem intraorçamentárias. A linha da RI Carajás mostra a razão regional (soma dos investimentos ÷ soma das despesas dos 12 municípios) e as médias de grupo (desde 2019) usam a razão das médias. Método completo disponível no CSV.",
      },
    };
  }

  // 6. Peso da CFEM na receita corrente (pronto na API `percentual_na_receita_corrente`; F29)
  if (alvo === "receita_cfem_declarada") {
    const obs = porInd
      .get("percentual_na_receita_corrente")
      ?.filter((o) => o.categoria === "cfem_declarada" && parseValor(o) !== null);
    if (!obs?.length) return g;
    const anosPolos = obs
      .filter((o) => o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA)
      .map((o) => o.ano);
    if (!anosPolos.length) return g;
    const anoInicial = Math.min(...anosPolos);
    const anoFinal = Math.max(...anosPolos);
    const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);
    const valsP = seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum);
    const valsC = seriePorMunicipio(obs, IBGE_CANAA, anosNum);
    if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;
    const series: Serie[] = [
      {
        nome: "Parauapebas",
        cor: COR_PARAUAPEBAS,
        tracejado: false,
        valores: valsP,
        ...estadoProvisorioPorAno(obs, (o) => o.municipio_id === IBGE_PARAUAPEBAS, anosNum),
      },
      {
        nome: "Canaã dos Carajás",
        cor: COR_CANAA,
        tracejado: false,
        valores: valsC,
        ...estadoProvisorioPorAno(obs, (o) => o.municipio_id === IBGE_CANAA, anosNum),
      },
    ];
    const valsRI = seriePorFiltro(obs, (o) => o.nivel_territorial === "RI", anosNum);
    if (valsRI.some((v) => v !== null)) {
      series.push({
        nome: "RI Carajás",
        grupo: "Média RI Carajás",
        cor: COR_RI,
        tracejado: true,
        valores: valsRI,
        ...estadoProvisorioPorAno(obs, (o) => o.nivel_territorial === "RI", anosNum),
      });
    }
    const { fonte, edicao } = textoFonte(resposta, "percentual_na_receita_corrente", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Peso da CFEM na receita corrente, ${anoInicial}–${anoFinal}`,
        sub: "% da receita corrente bruta (CFEM declarada no Siconfi)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "percentual_na_receita_corrente",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        conectarLacunas: false,
        series,
        nota: "Participação da receita de CFEM declarada pelo município sobre a receita corrente bruta (Siconfi). Anos sem ambos os valores permanecem vazios. Método completo disponível no CSV.",
      },
    };
  }

  // 7. Divisão do ICMS repassado aos municípios da RI Carajás (pronto na API `participacao_icms_na_ri`; F29)
  if (alvo === "cota_parte_icms") {
    const obs = porInd.get("participacao_icms_na_ri");
    if (!obs?.length) return g;
    const munObs = obs.filter((o) => o.nivel_territorial === "município" && parseValor(o) !== null);
    if (!munObs.length) return g;
    const anosIcms = [...new Set(munObs.map((o) => o.ano))].sort((a, b) => b - a);
    const ultimoAno = anosIcms.find((ano) =>
      [IBGE_PARAUAPEBAS, IBGE_CANAA, IBGE_MARABA].every((id) =>
        munObs.some((o) => o.ano === ano && o.municipio_id === id),
      ),
    );
    if (ultimoAno === undefined) return g;
    const doAno = munObs
      .filter((o) => o.ano === ultimoAno)
      .sort((a, b) => (parseValor(b) ?? 0) - (parseValor(a) ?? 0));

    const corMunicipio = (id: string | null) => {
      if (id === IBGE_PARAUAPEBAS) return COR_PARAUAPEBAS;
      if (id === IBGE_CANAA) return COR_CANAA;
      if (id === IBGE_MARABA) return "#8a8f96";
      return "#a3a29c";
    };

    const { fonte, edicao } = textoFonte(resposta, "participacao_icms_na_ri", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Divisão do ICMS repassado aos municípios da RI Carajás, ${ultimoAno}`,
        sub: `% do total da cota-parte do ICMS publicado na região (${doAno.length} municípios)`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "participacao_icms_na_ri",
        provisorio: temProvisorio(doAno),
        itens: doAno.map((o) => ({
          nome: o.municipio_nome ?? o.municipio_id ?? "Município",
          cor: corMunicipio(o.municipio_id),
          grupo: o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA ? undefined : null,
          valor: parseValor(o),
        })),
        nota: `Participação percentual de cada município na cota-parte do ICMS da RI Carajás em ${ultimoAno} (Siconfi). Método completo disponível no CSV.`,
      },
    };
  }

  // 8. Composição das receitas correntes (pronto na API `percentual_na_receita_corrente`; F29)
  if (alvo === "receita_corrente_bruta") {
    const obs = porInd.get("percentual_na_receita_corrente");
    if (!obs?.length) return g;
    const chavesComposicao = [
      "cfem_declarada",
      "cota_parte_icms",
      "cota_parte_fpm",
      "impostos_proprios",
      "demais",
    ] as const;
    const anosRec = [...new Set(obs.map((o) => o.ano))].sort((a, b) => b - a);
    const ultimoAno = anosRec.find((ano) =>
      [IBGE_PARAUAPEBAS, IBGE_CANAA].every((id) =>
        chavesComposicao.every((cat) =>
          obs.some((o) => o.ano === ano && o.municipio_id === id && o.categoria === cat && parseValor(o) !== null),
        ),
      ),
    );
    if (ultimoAno === undefined) return g;

    const montarLinha = (nome: string, munId: string) => {
      const partes = chavesComposicao.map((cat) => {
        const item = obs.find((o) => o.ano === ultimoAno && o.municipio_id === munId && o.categoria === cat);
        return item ? parseValor(item) : null;
      });
      if (partes.some((p) => p === null)) return null;
      return { nome, partes: partes as number[] };
    };

    const linhas = [montarLinha("Parauapebas", IBGE_PARAUAPEBAS), montarLinha("Canaã dos Carajás", IBGE_CANAA)].filter(
      (l): l is { nome: string; partes: number[] } => l !== null,
    );
    if (!linhas.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "percentual_na_receita_corrente", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Composição das receitas correntes, ${ultimoAno}`,
        sub: "% da receita corrente bruta (Siconfi)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "percentual_na_receita_corrente",
        provisorio: temProvisorio(obs.filter((o) => o.ano === ultimoAno)),
        categorias: [
          "CFEM declarada",
          "Cota-parte do ICMS",
          "Cota-parte do FPM",
          "Impostos próprios",
          "Demais receitas correntes",
        ],
        cores: ["#0f8a72", "#b88400", "#3d6fb0", "#7c914b", "#8a8f96"],
        linhas,
        nota: `Composição percentual da receita corrente bruta em ${ultimoAno} (Siconfi). IPTU e ISSQN integram Impostos próprios; transferências de SUS e FUNDEB ficam em Demais receitas até publicação individual. Método completo disponível no CSV.`,
      },
    };
  }

  // 9. Investimento público pago (prefere `investimento_pago_por_habitante`; fallback para valor total + média RI)
  if (alvo === "investimento_pago") {
    const obsPc = porInd
      .get("investimento_pago_por_habitante")
      ?.filter((o) => o.nivel_territorial === "município" && parseValor(o) !== null);
    if (obsPc?.length) {
      const ultimoAno = Math.max(...obsPc.map((o) => o.ano));
      const doAno = obsPc.filter((o) => o.ano === ultimoAno);
      const vP = seriePorMunicipio(doAno, IBGE_PARAUAPEBAS, [ultimoAno])[0];
      const vC = seriePorMunicipio(doAno, IBGE_CANAA, [ultimoAno])[0];
      if (vP !== null || vC !== null) {
        const { fonte, edicao } = textoFonte(resposta, "investimento_pago_por_habitante", g.dados.fonte);
        return {
          ...g,
          dados: {
            ...g.dados,
            titulo: `Investimento per capita, ${ultimoAno}`,
            sub: "R$ por habitante (obras, instalações e equipamentos, grupo 4.4)",
            fonte,
            edicaoFonte: edicao,
            real: true,
            referenciaPalestra: false,
            indicadorApi: "investimento_pago_por_habitante",
            provisorio: temProvisorio(doAno),
            casas: 0,
            prefixo: true,
            unidade: "R$ ",
            itens: [
              { nome: "Parauapebas", cor: COR_PARAUAPEBAS, valor: vP },
              { nome: "Canaã dos Carajás", cor: COR_CANAA, valor: vC },
            ],
            nota: `Investimento pago por habitante declarado na DCA do Siconfi em ${ultimoAno} (população oficial do IBGE). Método completo disponível no CSV.`,
          },
        };
      }
    }

    const obs = porInd.get("investimento_pago");
    if (!obs?.length) return g;
    const munObs = obs.filter((o) => o.nivel_territorial === "município" && parseValor(o) !== null);
    if (!munObs.length) return g;
    const ultimoAno = Math.max(...munObs.map((o) => o.ano));
    const doAno = munObs.filter((o) => o.ano === ultimoAno);
    const vP = seriePorMunicipio(doAno, IBGE_PARAUAPEBAS, [ultimoAno], 1e6)[0];
    const vC = seriePorMunicipio(doAno, IBGE_CANAA, [ultimoAno], 1e6)[0];
    if (vP === null && vC === null) return g;

    const obsMediaRi = porInd.get("investimento_pago_media_ri") ?? [];
    const mediaRI = seriePorFiltro(obsMediaRi, (o) => o.nivel_territorial === "RI", [ultimoAno], 1e6)[0];

    const { fonte, edicao } = textoFonte(resposta, "investimento_pago", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Investimento público pago, ${ultimoAno}`,
        sub: "R$ milhões no exercício",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "investimento_pago",
        provisorio: temProvisorio(doAno),
        casas: 1,
        prefixo: true,
        unidade: "R$ ",
        itens: [
          { nome: "Parauapebas", cor: COR_PARAUAPEBAS, valor: vP },
          { nome: "Canaã dos Carajás", cor: COR_CANAA, valor: vC },
          ...(mediaRI !== null ? [{ nome: "Média RI Carajás", cor: COR_RI, valor: mediaRI }] : []),
        ],
        nota: `Investimento pago (obras, instalações e equipamentos, grupo 4.4) declarado na DCA do Siconfi em ${ultimoAno}, em R$ milhões. Método completo disponível no CSV.`,
      },
    };
  }

  return g;
}

function aplicarDespesaPerCapita(g: Grafico, porInd: Map<string, Observacao[]>, resposta: RespostaDimensao): Grafico {
  const alvo = g.dados.indicadorAlvo;
  if (!alvo || !alvo.startsWith("despesa_pc_")) return g;
  const codFuncao = alvo.slice("despesa_pc_".length);
  const obs = porInd
    .get("despesa_funcao_liquidada_por_habitante")
    ?.filter(
      (o) =>
        o.categoria === codFuncao &&
        (o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA) &&
        parseValor(o) !== null,
    );
  if (!obs?.length) return g;
  const { fonte, edicao } = textoFonte(resposta, "despesa_funcao_liquidada_por_habitante", g.dados.fonte);

  if (g.tipo === "barrasH") {
    const ultimoAno = Math.max(...obs.map((o) => o.ano));
    const doAno = obs.filter((o) => o.ano === ultimoAno);
    const vP = seriePorMunicipio(doAno, IBGE_PARAUAPEBAS, [ultimoAno])[0];
    const vC = seriePorMunicipio(doAno, IBGE_CANAA, [ultimoAno])[0];
    if (vP === null && vC === null) return g;
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: g.dados.titulo.replace(/\d{4}$/, String(ultimoAno)),
        sub: "R$ por habitante, valores nominais (Siconfi e IBGE)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "despesa_funcao_liquidada_por_habitante",
        provisorio: temProvisorio(doAno),
        casas: 0,
        prefixo: true,
        unidade: "R$ ",
        itens: [
          { nome: "Parauapebas", cor: COR_PARAUAPEBAS, valor: vP },
          { nome: "Canaã dos Carajás", cor: COR_CANAA, valor: vC },
        ],
        nota: `Despesa liquidada por habitante na função ${codFuncao} em ${ultimoAno} (Siconfi, com população oficial do IBGE). Método completo disponível no CSV.`,
      },
    };
  }

  const anosPolos = obs.map((o) => o.ano);
  const anoInicial = Math.min(...anosPolos);
  const anoFinal = Math.max(...anosPolos);
  const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);
  const valsP = seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum);
  const valsC = seriePorMunicipio(obs, IBGE_CANAA, anosNum);
  if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;
  return {
    ...g,
    dados: {
      ...g.dados,
      titulo: g.dados.titulo.replace(/\d{4}–\d{4}$/, `${anoInicial}–${anoFinal}`),
      sub: "R$ por habitante, valores nominais (Siconfi e IBGE)",
      fonte,
      edicaoFonte: edicao,
      real: true,
      referenciaPalestra: false,
      indicadorApi: "despesa_funcao_liquidada_por_habitante",
      provisorio: temProvisorio(obs),
      casas: 0,
      prefixo: true,
      unidade: "R$ ",
      rotulos: anosNum.map(String),
      conectarLacunas: false,
      series: [
        {
          nome: "Parauapebas",
          cor: COR_PARAUAPEBAS,
          tracejado: false,
          valores: valsP,
          ...estadoProvisorioPorAno(obs, (o) => o.municipio_id === IBGE_PARAUAPEBAS, anosNum),
        },
        {
          nome: "Canaã dos Carajás",
          cor: COR_CANAA,
          tracejado: false,
          valores: valsC,
          ...estadoProvisorioPorAno(obs, (o) => o.municipio_id === IBGE_CANAA, anosNum),
        },
      ],
      nota: `Despesa liquidada por habitante na função ${codFuncao} (Siconfi, com população oficial do IBGE; em 2022 e 2023 o denominador vem do Censo). Anos sem valor publicado permanecem vazios. Método completo disponível no CSV.`,
    },
  };
}

function aplicarSocial(g: Grafico, porInd: Map<string, Observacao[]>, resposta: RespostaDimensao): Grafico {
  if (g.dados.indicadorAlvo === "populacao_estimada") {
    const obsEst = porInd.get("populacao_estimada") ?? [];
    const obsCenso = porInd.get("populacao_censitaria") ?? [];
    const todas = [...obsEst, ...obsCenso];
    if (!todas.length) return g;
    const anosTodos = todas.filter((o) => parseValor(o) !== null).map((o) => o.ano);
    if (!anosTodos.length) return g;
    const anoInicial = Math.min(...anosTodos);
    const anoFinal = Math.max(...anosTodos);
    const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);

    const obsMediaRi = porInd.get("populacao_estimada_media_ri") ?? [];
    const mediaRI = seriePorFiltro(obsMediaRi, (o) => o.nivel_territorial === "RI", anosNum, 1000);

    const series: Serie[] = [
      {
        nome: "Parauapebas",
        cor: COR_PARAUAPEBAS,
        tracejado: false,
        valores: seriePorMunicipio(obsEst, IBGE_PARAUAPEBAS, anosNum, 1000),
      },
      {
        nome: "Canaã dos Carajás",
        cor: COR_CANAA,
        tracejado: false,
        valores: seriePorMunicipio(obsEst, IBGE_CANAA, anosNum, 1000),
      },
    ];
    if (mediaRI.some((v) => v !== null)) {
      series.push({
        nome: "Média RI Carajás",
        cor: COR_RI,
        tracejado: true,
        valores: mediaRI,
      });
    }
    const censoP = seriePorMunicipio(obsCenso, IBGE_PARAUAPEBAS, anosNum, 1000);
    const censoC = seriePorMunicipio(obsCenso, IBGE_CANAA, anosNum, 1000);
    if (censoP.some((v) => v !== null)) {
      series.push({
        nome: "Parauapebas (Censo)",
        grupo: "Parauapebas",
        cor: COR_PARAUAPEBAS,
        tracejado: true,
        valores: censoP,
      });
    }
    if (censoC.some((v) => v !== null)) {
      series.push({
        nome: "Canaã dos Carajás (Censo)",
        grupo: "Canaã dos Carajás",
        cor: COR_CANAA,
        tracejado: true,
        valores: censoC,
      });
    }

    const { fonte, edicao } = textoFonte(resposta, "populacao_estimada", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Evolução da população, ${anoInicial}–${anoFinal}`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "populacao_estimada",
        provisorio: temProvisorio(todas),
        rotulos: anosNum.map(String),
        conectarLacunas: false,
        series,
        nota: "Estimativas populacionais oficiais do IBGE (linhas contínuas) e população censitária em 2022–2023 (séries separadas, sem ligar a quebra de método). Anos sem divulgação permanecem vazios. Método completo disponível no CSV.",
      },
    };
  }
  return g;
}

/**
 * Mescla os dados publicados pela API nos gráficos correspondentes da dimensão.
 * Gráficos sem indicador publicado permanecem com os dados do protótipo (`real: false`).
 */
export function aplicarDadosDaApi(
  dimId: DimensaoId,
  baseSanitizada: DadosDimensao,
  resposta: RespostaDimensao,
): DadosDimensao {
  if (!resposta.dados.length) return baseSanitizada;
  const porInd = agruparPorIndicador(resposta.dados);

  return {
    SER: baseSanitizada.SER,
    secoes: baseSanitizada.secoes.map((sec) => ({
      ...sec,
      graficos: sec.graficos.map((g) => {
        const comDesp = aplicarDespesaPerCapita(g, porInd, resposta);
        if (comDesp !== g) return comDesp;
        if (dimId === "economica") return aplicarEconomica(g, porInd, resposta);
        if (dimId === "social") return aplicarSocial(g, porInd, resposta);
        return g;
      }),
    })),
  };
}

export interface ResumoCfemHome {
  disponivel: boolean;
  anoInicio?: number;
  anoFim?: number;
  ultimoAno?: number;
  totalArrecadado?: number;
  cotaEstimada60?: number;
  parauapebasUltimoAno?: number | null;
  canaaUltimoAno?: number | null;
  provisorio?: boolean;
  versaoDados?: string | null;
}

export function extrairResumoCfemHome(
  agregArrecadada: RespostaAgregacao | null,
  agregCota: RespostaAgregacao | null,
  resumoAnual: RespostaResumo | null,
): ResumoCfemHome {
  const itemArrec = agregArrecadada?.dados[0];
  const itemCota = agregCota?.dados[0];
  const totalArrecadado = parseNumero(itemArrec?.valor);
  const cotaEstimada = parseNumero(itemCota?.valor);

  const resumoP = resumoAnual?.dados.find((r) => r.municipio_id === IBGE_PARAUAPEBAS);
  const resumoC = resumoAnual?.dados.find((r) => r.municipio_id === IBGE_CANAA);
  const ultimoAno = resumoP?.ano_final ?? resumoC?.ano_final;
  const anoInicioFiltro = typeof agregArrecadada?.filtros.ano_inicio === "number"
    ? agregArrecadada.filtros.ano_inicio
    : resumoP?.ano_inicial ?? resumoC?.ano_inicial;
  const anoFimFiltro = typeof agregArrecadada?.filtros.ano_fim === "number"
    ? agregArrecadada.filtros.ano_fim
    : ultimoAno;

  const disponivel =
    (totalArrecadado !== null && totalArrecadado > 0) ||
    (cotaEstimada !== null && cotaEstimada > 0) ||
    resumoP !== undefined ||
    resumoC !== undefined;

  return {
    disponivel,
    anoInicio: anoInicioFiltro,
    anoFim: anoFimFiltro,
    ultimoAno,
    totalArrecadado: totalArrecadado ?? undefined,
    cotaEstimada60: cotaEstimada ?? undefined,
    parauapebasUltimoAno: parseNumero(resumoP?.valor_final),
    canaaUltimoAno: parseNumero(resumoC?.valor_final),
    provisorio: Boolean(itemArrec?.parcial || itemCota?.parcial),
    versaoDados: agregArrecadada?.versao_dados ?? resumoAnual?.versao_dados ?? null,
  };
}

export interface ResumoHomeSiconfi {
  receitaCfemDisponivel: boolean;
  receitaCfemTotal?: number;
  receitaCfemAnoInicio?: number;
  receitaCfemAnoFim?: number;
  despesaDisponivel: boolean;
  despesaUltimoAno?: number;
  despesaTotalUltimoAno?: number;
}

export function extrairResumoHomeSiconfi(
  resumoReceita: RespostaResumo | null,
  resumoDespesa: RespostaResumo | null,
): ResumoHomeSiconfi {
  const out: ResumoHomeSiconfi = {
    receitaCfemDisponivel: false,
    despesaDisponivel: false,
  };

  const itemRec = resumoReceita?.dados[0];
  const somaRec = parseNumero(itemRec?.soma);
  if (itemRec && somaRec !== null && somaRec > 0) {
    out.receitaCfemDisponivel = true;
    out.receitaCfemTotal = somaRec;
    out.receitaCfemAnoInicio = itemRec.ano_inicial;
    out.receitaCfemAnoFim = itemRec.ano_final;
  }

  const itemDesp = resumoDespesa?.dados[0];
  const valorDesp = parseNumero(itemDesp?.valor_final);
  if (itemDesp && valorDesp !== null && valorDesp > 0) {
    out.despesaDisponivel = true;
    out.despesaUltimoAno = itemDesp.ano_final;
    out.despesaTotalUltimoAno = valorDesp;
  }

  return out;
}

export function formatarReaisAbreviado(valor: number): string {
  const fmt = (n: number) =>
    new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n);
  if (Math.abs(valor) >= 1e9) return `R$ ${fmt(valor / 1e9)} bi`;
  if (Math.abs(valor) >= 1e6) return `R$ ${fmt(valor / 1e6)} mi`;
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(valor);
}
