import type { FiltrosDimensao, Observacao, RespostaDimensao } from "../Types/api";
import type { DadosDimensao, DimensaoId, Grafico, Serie } from "../Types/dimensao";

export const IBGE_PARAUAPEBAS = "1505536";
export const IBGE_CANAA = "1502152";

/**
 * Filtros enxutos por dimensão para evitar baixar a dimensão inteira (RN-ENT-03).
 * Usa o parâmetro repetível `indicador` da API.
 */
export function filtrosApiPorDimensao(dimId: DimensaoId): FiltrosDimensao {
  if (dimId === "economica") {
    return {
      periodicidade: "anual",
      indicador: [
        "cfem_arrecadada",
        "preco_minerio_ferro_spot",
        "preco_cobre",
        "pib_municipal",
        "percentual_investimento_na_despesa",
      ],
    };
  }
  if (dimId === "social") {
    return {
      periodicidade: "anual",
      indicador: ["populacao_estimada"],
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

function parseValor(obs: Observacao): number | null {
  if (obs.valor === null || obs.valor === undefined) return null;
  if (obs.natureza_valor === "ausente" || obs.natureza_valor === "não divulgado" || obs.natureza_valor === "não aplicável") {
    return null;
  }
  const n = typeof obs.valor === "number" ? obs.valor : Number(obs.valor);
  return Number.isFinite(n) ? n : null;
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

function mediaAnualGlobal(obsList: Observacao[]): { anos: string[]; valores: Array<number | null> } {
  const porAno = new Map<number, number[]>();
  for (const o of obsList) {
    const v = parseValor(o);
    if (v === null) continue;
    const arr = porAno.get(o.ano);
    if (arr) arr.push(v);
    else porAno.set(o.ano, [v]);
  }
  const anosNum = [...porAno.keys()].sort((a, b) => a - b);
  return {
    anos: anosNum.map(String),
    valores: anosNum.map((a) => {
      const arr = porAno.get(a);
      if (!arr || !arr.length) return null;
      return arr.reduce((s, x) => s + x, 0) / arr.length;
    }),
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
    porAno.set(o.ano, (porAno.get(o.ano) ?? 0) + v);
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
    porAno.set(o.ano, (porAno.get(o.ano) ?? 0) + v);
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
      },
      {
        nome: "Canaã dos Carajás",
        cor: COR_CANAA,
        tracejado: false,
        valores: seriePorMunicipio(obs, IBGE_CANAA, anosNum, 1e6),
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

  // 2. Preço do minério de ferro (Pink Sheet spot)
  if (alvo === "preco_minerio_ferro_spot") {
    const obs = porInd.get("preco_minerio_ferro_spot");
    if (!obs?.length) return g;
    const { anos, valores } = mediaAnualGlobal(obs);
    if (!anos.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "preco_minerio_ferro_spot", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Preço do minério de ferro (spot), ${anos[0]}–${anos[anos.length - 1]}`,
        sub: "US$ por tonelada métrica seca (média anual dos meses validados)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "preco_minerio_ferro_spot",
        provisorio: temProvisorio(obs),
        rotulos: anos,
        series: [{ nome: "Minério de ferro (spot 62% Fe)", cor: "#1c1e21", tracejado: false, grupo: null, valores }],
        nota: "Preço internacional de referência (62% Fe, cfr China), não equivale ao preço realizado por município ou empresa. O ano em aberto aparece como provisório. Método completo disponível no CSV.",
      },
    };
  }

  // 3. Preço do cobre (Pink Sheet)
  if (alvo === "preco_cobre") {
    const obs = porInd.get("preco_cobre");
    if (!obs?.length) return g;
    const { anos, valores } = mediaAnualGlobal(obs);
    if (!anos.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "preco_cobre", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Preço do cobre, ${anos[0]}–${anos[anos.length - 1]}`,
        sub: "US$ por tonelada (média anual dos meses validados)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "preco_cobre",
        provisorio: temProvisorio(obs),
        rotulos: anos,
        series: [{ nome: "Cobre (Pink Sheet)", cor: "#b86a12", tracejado: false, grupo: null, valores }],
        nota: "Preço internacional de referência do cobre (World Bank Pink Sheet), não equivale ao preço realizado localmente. O ano em aberto aparece como provisório. Método completo disponível no CSV.",
      },
    };
  }

  // 4. Dinâmica econômica: PIB (índice base primeiro ano = 100)
  if (alvo === "pib_municipal") {
    const obs = porInd.get("pib_municipal");
    if (!obs?.length) return g;
    const anosNum = [...new Set(obs.filter((o) => o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA).map((o) => o.ano))].sort(
      (a, b) => a - b,
    );
    if (!anosNum.length) return g;
    const paraIndice = (vals: Array<number | null>) => {
      const base = vals.find((v) => v !== null && v > 0);
      if (!base) return vals.map(() => null);
      return vals.map((v) => (v === null ? null : (v / base) * 100));
    };
    const { fonte, edicao } = textoFonte(resposta, "pib_municipal", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Dinâmica econômica: PIB, ${anosNum[0]}–${anosNum[anosNum.length - 1]}`,
        sub: `Índice ${anosNum[0]} = 100, PIB a preços correntes (IBGE SIDRA)`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "pib_municipal",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        series: [
          {
            nome: "Parauapebas",
            cor: COR_PARAUAPEBAS,
            tracejado: false,
            valores: paraIndice(seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum)),
          },
          {
            nome: "Canaã dos Carajás",
            cor: COR_CANAA,
            tracejado: false,
            valores: paraIndice(seriePorMunicipio(obs, IBGE_CANAA, anosNum)),
          },
        ],
        nota: `Índice calculado a partir do PIB municipal a preços correntes do IBGE (base ${anosNum[0]} = 100). Anos sem dado publicado permanecem vazios. Método completo disponível no CSV.`,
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

  return g;
}

function aplicarSocial(g: Grafico, porInd: Map<string, Observacao[]>, resposta: RespostaDimensao): Grafico {
  if (g.dados.indicadorAlvo === "populacao_estimada") {
    const obs = porInd.get("populacao_estimada");
    if (!obs?.length) return g;
    const anosNum = [...new Set(obs.map((o) => o.ano))].sort((a, b) => a - b);
    if (!anosNum.length) return g;

    const mediaRI = anosNum.map((a) => {
      const vals = obs
        .filter((o) => o.ano === a && o.nivel_territorial === "município")
        .map(parseValor)
        .filter((v): v is number => v !== null);
      if (!vals.length) return null;
      return vals.reduce((s, x) => s + x, 0) / vals.length / 1000;
    });

    const { fonte, edicao } = textoFonte(resposta, "populacao_estimada", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Evolução da população, ${anosNum[0]}–${anosNum[anosNum.length - 1]}`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "populacao_estimada",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        series: [
          {
            nome: "Parauapebas",
            cor: COR_PARAUAPEBAS,
            tracejado: false,
            valores: seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum, 1000),
          },
          {
            nome: "Canaã dos Carajás",
            cor: COR_CANAA,
            tracejado: false,
            valores: seriePorMunicipio(obs, IBGE_CANAA, anosNum, 1000),
          },
          {
            nome: "Média RI Carajás",
            cor: COR_RI,
            tracejado: true,
            valores: mediaRI,
          },
        ],
        nota: "Estimativas populacionais oficiais do IBGE (SIDRA), sem interpolação para anos sem divulgação. Método completo disponível no CSV.",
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

export function extrairResumoCfemHome(resposta: RespostaDimensao): ResumoCfemHome {
  const obs = resposta.dados.filter(
    (o) =>
      o.indicador === "cfem_arrecadada" &&
      (o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA),
  );
  if (!obs.length) return { disponivel: false, versaoDados: resposta.versao_dados };

  const anos = [...new Set(obs.map((o) => o.ano))].sort((a, b) => a - b);
  const ultimoAno = anos[anos.length - 1];
  let total = 0;
  let cotaEstimada = 0;
  let parauapebasUltimo: number | null = null;
  let canaaUltimo: number | null = null;

  for (const o of obs) {
    const v = parseValor(o);
    if (v === null) continue;
    total += v;
    // RN-CFE-25 (F17): cota do município produtor era 65% até 2017 e passou para 60% a partir de 2018
    const aliquotaCota = o.ano <= 2017 ? 0.65 : 0.6;
    cotaEstimada += v * aliquotaCota;
    if (o.ano === ultimoAno) {
      if (o.municipio_id === IBGE_PARAUAPEBAS) parauapebasUltimo = (parauapebasUltimo ?? 0) + v;
      if (o.municipio_id === IBGE_CANAA) canaaUltimo = (canaaUltimo ?? 0) + v;
    }
  }

  return {
    disponivel: total > 0,
    anoInicio: anos[0],
    anoFim: ultimoAno,
    ultimoAno,
    totalArrecadado: total,
    cotaEstimada60: cotaEstimada,
    parauapebasUltimoAno: parauapebasUltimo,
    canaaUltimoAno: canaaUltimo,
    provisorio: temProvisorio(obs),
    versaoDados: resposta.versao_dados,
  };
}

export function formatarReaisAbreviado(valor: number): string {
  const fmt = (n: number) =>
    new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n);
  if (Math.abs(valor) >= 1e9) return `R$ ${fmt(valor / 1e9)} bi`;
  if (Math.abs(valor) >= 1e6) return `R$ ${fmt(valor / 1e6)} mi`;
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(valor);
}
