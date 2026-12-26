import type { FiltrosDimensao, Observacao, RespostaDimensao } from "../Types/api";
import type { DadosDimensao, DimensaoId, Grafico, Serie } from "../Types/dimensao";

export const IBGE_PARAUAPEBAS = "1505536";
export const IBGE_CANAA = "1502152";
export const IBGE_MARABA = "1504208";
const MUNICIPIOS_RI = [
  "1501576", "1501758", IBGE_CANAA, "1502772", "1502954", IBGE_MARABA,
  "1505494", IBGE_PARAUAPEBAS, "1505635", "1507151", "1507458", "1507508",
] as const;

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
        "pib",
        "percentual_investimento_na_despesa",
        "receita_corrente_bruta",
        "cota_parte_icms",
        "investimento_pago",
        "receita_cfem_declarada",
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

function mediaAnualGlobal(obsList: Observacao[]): {
  anos: string[];
  valores: Array<number | null>;
  provisorios: boolean[];
  mesesReferencia: Array<number | null>;
} {
  const porAno = new Map<number, number[]>();
  const provPorAno = new Map<number, boolean>();
  const mesPorAno = new Map<number, number>();
  for (const o of obsList) {
    const v = parseValor(o);
    if (v === null) continue;
    const arr = porAno.get(o.ano);
    if (arr) arr.push(v);
    else porAno.set(o.ano, [v]);
    if (o.estado_validacao === "provisório") {
      provPorAno.set(o.ano, true);
      const refMes = o.mes_referencia ?? o.mes ?? null;
      if (refMes !== null) {
        mesPorAno.set(o.ano, Math.max(mesPorAno.get(o.ano) ?? 0, refMes));
      }
    }
  }
  const anosNum = [...porAno.keys()].sort((a, b) => a - b);
  return {
    anos: anosNum.map(String),
    valores: anosNum.map((a) => {
      const arr = porAno.get(a);
      if (!arr || !arr.length) return null;
      return arr.reduce((s, x) => s + x, 0) / arr.length;
    }),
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

  // 2. Preço do minério de ferro (Pink Sheet spot)
  if (alvo === "preco_minerio_ferro_spot") {
    const obs = porInd.get("preco_minerio_ferro_spot");
    if (!obs?.length) return g;
    const { anos, valores, provisorios, mesesReferencia } = mediaAnualGlobal(obs);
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
        provisorio: provisorios.some(Boolean),
        rotulos: anos,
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

  // 3. Preço do cobre (Pink Sheet)
  if (alvo === "preco_cobre") {
    const obs = porInd.get("preco_cobre");
    if (!obs?.length) return g;
    const { anos, valores, provisorios, mesesReferencia } = mediaAnualGlobal(obs);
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
        provisorio: provisorios.some(Boolean),
        rotulos: anos,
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

  // 4. Dinâmica econômica: PIB (primeiro ano com PIB positivo nos dois municípios = 100; RN-MOD-10)
  if (alvo === "pib") {
    // `pib` traz também os totais do Pará e do Brasil; aqui só entram os municípios.
    const obs = porInd.get("pib")?.filter((o) => o.nivel_territorial === "município");
    if (!obs?.length) return g;
    const anosPolos = obs
      .filter((o) => o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA)
      .map((o) => o.ano);
    if (!anosPolos.length) return g;
    const anoInicial = Math.min(...anosPolos);
    const anoFinal = Math.max(...anosPolos);
    const anosNum = Array.from({ length: anoFinal - anoInicial + 1 }, (_, i) => anoInicial + i);
    const pibParauapebas = seriePorMunicipio(obs, IBGE_PARAUAPEBAS, anosNum);
    const pibCanaa = seriePorMunicipio(obs, IBGE_CANAA, anosNum);
    const indiceBase = pibParauapebas.findIndex(
      (valor, i) => (valor ?? 0) > 0 && (pibCanaa[i] ?? 0) > 0,
    );
    if (indiceBase < 0) return g;
    const baseParauapebas = pibParauapebas[indiceBase];
    const baseCanaa = pibCanaa[indiceBase];
    if (baseParauapebas === null || baseCanaa === null) return g;
    const anoBase = anosNum[indiceBase];
    const paraIndice = (valores: Array<number | null>, base: number) =>
      valores.map((valor) => (valor === null ? null : (valor / base) * 100));
    const { fonte, edicao } = textoFonte(resposta, "pib", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Dinâmica econômica: PIB, ${anoInicial}–${anoFinal}`,
        sub: `Índice ${anoBase} = 100, PIB a preços correntes (IBGE SIDRA)`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "pib",
        provisorio: temProvisorio(obs),
        rotulos: anosNum.map(String),
        conectarLacunas: false,
        series: [
          {
            nome: "Parauapebas",
            cor: COR_PARAUAPEBAS,
            tracejado: false,
            valores: paraIndice(pibParauapebas, baseParauapebas),
          },
          {
            nome: "Canaã dos Carajás",
            cor: COR_CANAA,
            tracejado: false,
            valores: paraIndice(pibCanaa, baseCanaa),
          },
        ],
        nota: `O índice usa o PIB municipal a preços correntes do IBGE. A base comum é ${anoBase} = 100, o primeiro ano com PIB positivo nos dois municípios. Anos sem valor publicado permanecem vazios. Os valores de PIB usados no cálculo estão no CSV.`,
      },
    };
  }

  // Participação no PIB regional: exige os 12 municípios em cada ano (RN-IND-09, RN-MOD-18).
  if (alvo === "participacao_pib_ri") {
    // `pib` traz também os totais do Pará e do Brasil; aqui só entram os municípios.
    const obs = porInd.get("pib")?.filter((o) => o.nivel_territorial === "município");
    if (!obs?.length) return g;
    const anosNum = [...new Set(obs.map((o) => o.ano))].sort((a, b) => a - b);
    const valores = (municipioId: string): Array<number | null> => anosNum.map((ano) => {
      const doAno = obs.filter((o) => o.ano === ano && o.nivel_territorial === "município");
      const porMunicipio = new Map(doAno.map((o) => [o.municipio_id, parseValor(o)]));
      if (MUNICIPIOS_RI.some((id) => porMunicipio.get(id) === null || !porMunicipio.has(id))) return null;
      const total = MUNICIPIOS_RI.reduce((s, id) => s + (porMunicipio.get(id) ?? 0), 0);
      const valor = porMunicipio.get(municipioId);
      return total > 0 && valor !== null && valor !== undefined ? valor / total * 100 : null;
    });
    const valsP = valores(IBGE_PARAUAPEBAS);
    const valsC = valores(IBGE_CANAA);
    if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;
    const { fonte, edicao } = textoFonte(resposta, "pib", g.dados.fonte);
    return { ...g, dados: { ...g.dados,
      titulo: `Participação no PIB da RI Carajás, ${anosNum[0]}–${anosNum[anosNum.length - 1]}`,
      fonte, edicaoFonte: edicao, real: true, referenciaPalestra: false,
      indicadorApi: "pib", rotulos: anosNum.map(String),
      series: [
        { nome: "Parauapebas", cor: COR_PARAUAPEBAS, valores: valsP },
        { nome: "Canaã dos Carajás", cor: COR_CANAA, valores: valsC },
      ],
      nota: "Participação de cada município na soma do PIB dos 12 municípios da RI Carajás, em mil reais nominais. O ano sem os 12 valores publicados permanece vazio. Método completo disponível no CSV.",
    } };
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

  // 6. Peso da CFEM na receita corrente (SICONFI — F22)
  if (alvo === "receita_cfem_declarada") {
    const obsCfem = porInd.get("receita_cfem_declarada");
    const obsRec = porInd.get("receita_corrente_bruta");
    if (!obsCfem?.length || !obsRec?.length) return g;
    const anosNum = [...new Set(obsCfem.filter((o) => o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA).map((o) => o.ano))].sort(
      (a, b) => a - b,
    );
    if (!anosNum.length) return g;
    const calcPct = (munId: string): Array<number | null> => {
      const cfemVals = seriePorMunicipio(obsCfem, munId, anosNum);
      const recVals = seriePorMunicipio(obsRec, munId, anosNum);
      return anosNum.map((_, idx) => {
        const c = cfemVals[idx];
        const r = recVals[idx];
        if (c === null || r === null || r <= 0) return null;
        return (c / r) * 100;
      });
    };
    const valsP = calcPct(IBGE_PARAUAPEBAS);
    const valsC = calcPct(IBGE_CANAA);
    if (!valsP.some((v) => v !== null) && !valsC.some((v) => v !== null)) return g;
    const { fonte, edicao } = textoFonte(resposta, "receita_cfem_declarada", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Peso da CFEM na receita corrente, ${anosNum[0]}–${anosNum[anosNum.length - 1]}`,
        sub: "% da receita corrente bruta (CFEM declarada no SICONFI ÷ receita corrente bruta)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "receita_cfem_declarada",
        provisorio: temProvisorio(obsCfem) || temProvisorio(obsRec),
        rotulos: anosNum.map(String),
        series: [
          {
            nome: "Parauapebas",
            cor: COR_PARAUAPEBAS,
            tracejado: false,
            valores: valsP,
            ...estadoProvisorioPorAno([...obsCfem, ...obsRec], (o) => o.municipio_id === IBGE_PARAUAPEBAS, anosNum),
          },
          {
            nome: "Canaã dos Carajás",
            cor: COR_CANAA,
            tracejado: false,
            valores: valsC,
            ...estadoProvisorioPorAno([...obsCfem, ...obsRec], (o) => o.municipio_id === IBGE_CANAA, anosNum),
          },
        ],
        nota: "Calculado a partir da receita de CFEM declarada pelo município (MSC) dividida pela receita corrente bruta (DCA) publicadas no SICONFI. Anos sem ambos os valores permanecem vazios. Método completo disponível no CSV.",
      },
    };
  }

  // 7. Divisão do ICMS repassado aos municípios da RI Carajás (SICONFI — F22)
  if (alvo === "cota_parte_icms") {
    const obs = porInd.get("cota_parte_icms");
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
    const doAno = munObs.filter((o) => o.ano === ultimoAno);
    const totalRI = doAno.reduce((s, o) => s + (parseValor(o) ?? 0), 0);
    if (totalRI <= 0) return g;

    const somaMun = (id: string) => doAno.filter((o) => o.municipio_id === id).reduce((s, o) => s + (parseValor(o) ?? 0), 0);
    const vP = somaMun(IBGE_PARAUAPEBAS);
    const vC = somaMun(IBGE_CANAA);
    const vM = somaMun(IBGE_MARABA);
    const vOutros = Math.max(0, totalRI - vP - vC - vM);
    const outrosCount = doAno.filter(
      (o) => o.municipio_id !== IBGE_PARAUAPEBAS && o.municipio_id !== IBGE_CANAA && o.municipio_id !== IBGE_MARABA,
    ).length;

    const { fonte, edicao } = textoFonte(resposta, "cota_parte_icms", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Divisão do ICMS repassado aos municípios da RI Carajás, ${ultimoAno}`,
        sub: `% do total da cota-parte do ICMS publicado na região (${doAno.length} municípios com DCA)`,
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "cota_parte_icms",
        provisorio: temProvisorio(doAno),
        itens: [
          { nome: "Parauapebas", cor: COR_PARAUAPEBAS, valor: (vP / totalRI) * 100 },
          { nome: "Canaã dos Carajás", cor: COR_CANAA, valor: (vC / totalRI) * 100 },
          { nome: "Marabá", cor: "#8a8f96", grupo: null, valor: (vM / totalRI) * 100 },
          {
            nome: `Outros ${outrosCount} municípios`,
            cor: "#a3a29c",
            grupo: null,
            valor: (vOutros / totalRI) * 100,
          },
        ],
        nota: `Participação percentual na soma da cota-parte do ICMS declarada na DCA do SICONFI pelos municípios da RI Carajás em ${ultimoAno}. Método completo disponível no CSV.`,
      },
    };
  }

  // 8. Composição das receitas correntes (último ano comum publicado — F22)
  if (alvo === "receita_corrente_bruta") {
    const obsRec = porInd.get("receita_corrente_bruta");
    const obsIcms = porInd.get("cota_parte_icms");
    const obsCfem = porInd.get("receita_cfem_declarada");
    if (!obsRec?.length) return g;
    if (!obsIcms?.length || !obsCfem?.length) return g;
    const anosRec = [...new Set(obsRec.map((o) => o.ano))].sort((a, b) => b - a);
    const ultimoAno = anosRec.find((ano) =>
      [IBGE_PARAUAPEBAS, IBGE_CANAA].every((id) =>
        [obsRec, obsCfem, obsIcms].every((lista) =>
          lista.some((o) => o.ano === ano && o.municipio_id === id && parseValor(o) !== null),
        ),
      ),
    );
    if (ultimoAno === undefined) return g;

    const montarLinha = (nome: string, munId: string) => {
      const rec = seriePorMunicipio(obsRec, munId, [ultimoAno])[0];
      if (rec === null || rec <= 0) return null;
      const cfem = seriePorMunicipio(obsCfem, munId, [ultimoAno])[0];
      const icms = seriePorMunicipio(obsIcms, munId, [ultimoAno])[0];
      if (cfem === null || icms === null || cfem < 0 || icms < 0 || cfem + icms > rec) return null;
      const pctCfem = (cfem / rec) * 100;
      const pctIcms = (icms / rec) * 100;
      const pctOutras = 100 - pctCfem - pctIcms;
      return { nome, partes: [pctCfem, pctIcms, pctOutras] };
    };

    const linhas = [montarLinha("Parauapebas", IBGE_PARAUAPEBAS), montarLinha("Canaã dos Carajás", IBGE_CANAA)].filter(
      (l): l is { nome: string; partes: number[] } => l !== null,
    );
    if (!linhas.length) return g;
    const { fonte, edicao } = textoFonte(resposta, "receita_corrente_bruta", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Composição das receitas correntes, ${ultimoAno}`,
        sub: "% da receita corrente bruta (CFEM declarada, cota-parte do ICMS e demais receitas)",
        fonte,
        edicaoFonte: edicao,
        real: true,
        referenciaPalestra: false,
        indicadorApi: "receita_corrente_bruta",
        provisorio: temProvisorio(obsRec),
        categorias: ["CFEM declarada", "Cota-parte do ICMS", "Outras receitas correntes"],
        cores: ["#0f8a72", "#b88400", "#8a8f96"],
        linhas,
        nota: `Composição calculada a partir dos indicadores publicados no SICONFI para ${ultimoAno} (CFEM declarada, ICMS e receita corrente bruta). Demais receitas (FPM, tributos próprios, SUS/FUNDEB) aparecem agrupadas até sua publicação individual. Método completo disponível no CSV.`,
      },
    };
  }

  // 9. Investimento público pago (SICONFI — F22; per capita aguarda população publicada)
  if (alvo === "investimento_pago") {
    const obs = porInd.get("investimento_pago");
    if (!obs?.length) return g;
    const munObs = obs.filter((o) => o.nivel_territorial === "município" && parseValor(o) !== null);
    if (!munObs.length) return g;
    const ultimoAno = Math.max(...munObs.map((o) => o.ano));
    const doAno = munObs.filter((o) => o.ano === ultimoAno);
    const vP = seriePorMunicipio(doAno, IBGE_PARAUAPEBAS, [ultimoAno], 1e6)[0];
    const vC = seriePorMunicipio(doAno, IBGE_CANAA, [ultimoAno], 1e6)[0];
    if (vP === null && vC === null) return g;

    const valsRI = doAno.map(parseValor).filter((v): v is number => v !== null);
    const mediaRI = valsRI.length ? valsRI.reduce((s, x) => s + x, 0) / valsRI.length / 1e6 : null;

    const { fonte, edicao } = textoFonte(resposta, "investimento_pago", g.dados.fonte);
    return {
      ...g,
      dados: {
        ...g.dados,
        titulo: `Investimento público pago, ${ultimoAno}`,
        sub: "R$ milhões no exercício (valores totais; cálculo per capita aguarda população publicada)",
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
        nota: `Investimento pago (obras, instalações e equipamentos, grupo 4.4) declarado na DCA do SICONFI em ${ultimoAno}, em R$ milhões. O indicador por habitante será exibido assim que a série oficial de população for publicada. Método completo disponível no CSV.`,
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
  respReceita: RespostaDimensao | null,
  respDespesa: RespostaDimensao | null,
): ResumoHomeSiconfi {
  const out: ResumoHomeSiconfi = {
    receitaCfemDisponivel: false,
    despesaDisponivel: false,
  };

  if (respReceita) {
    const obsRec = respReceita.dados.filter(
      (o) =>
        o.indicador === "receita_cfem_declarada" &&
        (o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA) &&
        parseValor(o) !== null,
    );
    if (obsRec.length) {
      const anos = [...new Set(obsRec.map((o) => o.ano))].sort((a, b) => a - b);
      const total = obsRec.reduce((s, o) => s + (parseValor(o) ?? 0), 0);
      if (total > 0) {
        out.receitaCfemDisponivel = true;
        out.receitaCfemTotal = total;
        out.receitaCfemAnoInicio = anos[0];
        out.receitaCfemAnoFim = anos[anos.length - 1];
      }
    }
  }

  if (respDespesa) {
    const obsDesp = respDespesa.dados.filter(
      (o) =>
        o.indicador === "despesa_funcao_liquidada" &&
        (o.municipio_id === IBGE_PARAUAPEBAS || o.municipio_id === IBGE_CANAA) &&
        parseValor(o) !== null,
    );
    if (obsDesp.length) {
      const ultimoAno = Math.max(...obsDesp.map((o) => o.ano));
      const doAno = obsDesp.filter((o) => o.ano === ultimoAno);
      const total = doAno.reduce((s, o) => s + (parseValor(o) ?? 0), 0);
      if (total > 0) {
        out.despesaDisponivel = true;
        out.despesaUltimoAno = ultimoAno;
        out.despesaTotalUltimoAno = total;
      }
    }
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
