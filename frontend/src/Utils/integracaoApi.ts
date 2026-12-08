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

function aplicarEconomica(g: Grafico, porInd: Map<string, Observacao[]>, resposta: RespostaDimensao): Grafico {
  const titulo = g.dados.titulo;

  // 1. CFEM arrecadada (ANM)
  if (titulo.startsWith("Cota municipal da CFEM")) {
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
        sub: "R$ milhões por ano (somente anos com 12 meses validados na camada publicada)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "cfem_arrecadada",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        series,
        nota: resposta.metadados.cfem_arrecadada?.metodo ?? g.dados.nota,
      },
    };
  }

  // 2. Preço do minério de ferro (Pink Sheet spot)
  if (titulo.startsWith("Preço do minério de ferro")) {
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
        nota: resposta.metadados.preco_minerio_ferro_spot?.limitacoes ?? g.dados.nota,
      },
    };
  }

  // 3. Preço do cobre (Pink Sheet)
  if (titulo.startsWith("Preço do cobre")) {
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
        nota: resposta.metadados.preco_cobre?.limitacoes ?? g.dados.nota,
      },
    };
  }

  // 4. Dinâmica econômica: PIB (índice base primeiro ano = 100)
  if (titulo.startsWith("Dinâmica econômica: PIB")) {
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
        nota: resposta.metadados.pib_municipal?.limitacoes ?? g.dados.nota,
      },
    };
  }

  // 5. Investimentos como % da despesa total (SICONFI)
  if (titulo.startsWith("Investimentos como % da despesa total")) {
    const obs = porInd.get("percentual_investimento_na_despesa");
    if (!obs?.length) return g;
    const anosNum = [...new Set(obs.filter((o) => o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA).map((o) => o.ano))].sort(
      (a, b) => a - b,
    );
    if (!anosNum.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "percentual_investimento_na_despesa", g.dados.fonte);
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
        series: [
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
        ],
        nota: resposta.metadados.percentual_investimento_na_despesa?.metodo ?? g.dados.nota,
      },
    };
  }

  return g;
}

function aplicarSocial(g: Grafico, porInd: Map<string, Observacao[]>, resposta: RespostaDimensao): Grafico {
  if (g.dados.titulo.startsWith("Evolução da população")) {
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
        nota: resposta.metadados.populacao_estimada?.metodo ?? g.dados.nota,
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
  let parauapebasUltimo: number | null = null;
  let canaaUltimo: number | null = null;

  for (const o of obs) {
    const v = parseValor(o);
    if (v === null) continue;
    total += v;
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
    cotaEstimada60: total * 0.6,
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
