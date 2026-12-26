import { describe, expect, it, vi } from "vitest";
import type { Observacao, RespostaDimensao } from "../Types/api";
import type { DadosDimensao } from "../Types/dimensao";
import { figura } from "./figuras";
import { aplicarDadosDaApi, extrairResumoCfemHome, IBGE_CANAA, IBGE_MARABA, IBGE_PARAUAPEBAS } from "./integracaoApi";

vi.mock("plotly.js-dist-min", () => ({ default: {} }));

function arrecadacao(ano: number, valor: string): Observacao {
  return {
    indicador: "cfem_arrecadada",
    municipio_id: IBGE_PARAUAPEBAS,
    municipio_nome: "Parauapebas",
    nivel_territorial: "município",
    ano,
    mes: null,
    valor,
    unidade: "BRL nominal",
    natureza_valor: "informado",
    estado_validacao: "validado",
    fonte: "ANM",
    edicao_fonte: "edicao-teste",
    atualizado_em: "2026-12-09T00:00:00Z",
    versao_tratamento: "1.0.0",
  };
}

describe("resumo da CFEM na Home", () => {
  it("aplica 65% em 2017 e 60% em 2018 (RN-CFE-25)", () => {
    const resposta: RespostaDimensao = {
      filtros: {},
      versao_dados: "teste",
      notas: [],
      dados: [arrecadacao(2017, "100"), arrecadacao(2018, "100")],
      status: [],
      metadados: {},
      lacunas: [],
    };

    const resumo = extrairResumoCfemHome(resposta);

    expect(resumo.totalArrecadado).toBe(200);
    expect(resumo.cotaEstimada60).toBe(125);
    expect([resumo.anoInicio, resumo.anoFim]).toEqual([2017, 2018]);
  });
});

function observacao(indicador: string, municipio_id: string, ano: number, valor: number): Observacao {
  return {
    ...arrecadacao(ano, String(valor)),
    indicador,
    municipio_id,
    valor: String(valor),
  };
}

function graficoEconomico(indicadorAlvo: string, dados: Observacao[]) {
  const base: DadosDimensao = {
    SER: [],
    secoes: [{ id: "financas", titulo: "Finanças", graficos: [
      { tipo: "composicao", largo: false, dados: { indicadorAlvo, titulo: "Protótipo", fonte: "Protótipo" } },
    ] }],
  };
  const resposta: RespostaDimensao = {
    filtros: {}, versao_dados: "teste", notas: [], dados, status: [], metadados: {}, lacunas: [],
  };
  return aplicarDadosDaApi("economica", base, resposta).secoes[0].graficos[0].dados;
}

describe("ausências nos gráficos de receitas (RN-MOD-10)", () => {
  it("usa o último ano comum completo e não transforma falta de CFEM ou ICMS em zero", () => {
    const dados = [
      ...[IBGE_PARAUAPEBAS, IBGE_CANAA].flatMap((id) => [
        observacao("receita_corrente_bruta", id, 2023, 100),
        observacao("receita_cfem_declarada", id, 2023, 20),
        observacao("cota_parte_icms", id, 2023, 30),
      ]),
      observacao("receita_corrente_bruta", IBGE_PARAUAPEBAS, 2024, 100),
      observacao("receita_cfem_declarada", IBGE_PARAUAPEBAS, 2024, 20),
    ];
    const grafico = graficoEconomico("receita_corrente_bruta", dados);
    expect(grafico.titulo).toContain("2023");
    expect(grafico.linhas).toHaveLength(2);
    expect(grafico.linhas?.map((linha) => linha.partes)).toEqual([[20, 30, 50], [20, 30, 50]]);
  });

  it("evita o ano em que falta município focal no gráfico de ICMS", () => {
    const dados = [
      ...[IBGE_PARAUAPEBAS, IBGE_CANAA, IBGE_MARABA, "1501576"].map((id) =>
        observacao("cota_parte_icms", id, 2023, 10)),
      ...[IBGE_PARAUAPEBAS, IBGE_CANAA, "1501576"].map((id) =>
        observacao("cota_parte_icms", id, 2024, 10)),
    ];
    const grafico = graficoEconomico("cota_parte_icms", dados);
    expect(grafico.titulo).toContain("2023");
    expect(grafico.itens?.map((item) => item.valor)).toEqual([25, 25, 25, 25]);
  });
});

describe("índice do PIB municipal (RN-MOD-10)", () => {
  it("usa a primeira base comum positiva e mantém lacunas e valores anteriores à base", () => {
    const dados = [
      observacao("pib", IBGE_PARAUAPEBAS, 2010, 50),
      observacao("pib", IBGE_PARAUAPEBAS, 2011, 100),
      observacao("pib", IBGE_CANAA, 2011, 0),
      observacao("pib", IBGE_PARAUAPEBAS, 2013, 200),
      observacao("pib", IBGE_CANAA, 2013, 20),
      observacao("pib", IBGE_PARAUAPEBAS, 2014, 300),
      observacao("pib", IBGE_CANAA, 2014, 40),
      observacao("pib", IBGE_MARABA, 2015, 10),
    ];

    const grafico = graficoEconomico("pib", dados);

    expect(grafico.real).toBe(true);
    expect(grafico.rotulos).toEqual(["2010", "2011", "2012", "2013", "2014"]);
    expect(grafico.series?.map((serie) => serie.valores)).toEqual([
      [25, 50, null, 100, 150],
      [null, 0, null, 100, 200],
    ]);
    expect(grafico.sub).toContain("2013 = 100");
    expect(grafico.nota).toContain("2013 = 100");
    const { data } = figura({ tipo: "linhas", largo: false, dados: grafico }, [], {
      tema: "crescimento", ativos: [], de: 2010, ate: 2014,
    });
    expect(data).toMatchObject([{ connectgaps: false }, { connectgaps: false }]);
  });

  it("mantém o protótipo sem um ano de PIB positivo nos dois municípios", () => {
    const dados = [
      observacao("pib", IBGE_PARAUAPEBAS, 2010, 50),
      observacao("pib", IBGE_CANAA, 2010, 0),
      observacao("pib", IBGE_CANAA, 2011, 20),
    ];

    expect(graficoEconomico("pib", dados)).toEqual(graficoEconomico("pib", []));
  });
});

describe("totais do Pará e do Brasil no indicador `pib`", () => {
  it("não mudam os gráficos dos municípios", () => {
    const municipios = [IBGE_PARAUAPEBAS, IBGE_CANAA].flatMap((id) => [
      observacao("pib", id, 2010, 50), observacao("pib", id, 2011, 100),
    ]);
    const totais = (["estado", "pais"] as const).flatMap((nivel_territorial) => [2009, 2010, 2011, 2012].map((ano) => ({
      ...observacao("pib", "", ano, 5000), municipio_id: null, municipio_nome: null, nivel_territorial,
    })));
    for (const alvo of ["pib", "participacao_pib_ri"]) {
      expect(graficoEconomico(alvo, [...totais, ...municipios])).toEqual(graficoEconomico(alvo, municipios));
    }
  });
});

describe("participação no PIB regional (RN-IND-09, RN-MOD-18)", () => {
  it("soma os 12 municípios no ano e mantém lacuna quando um falta", () => {
    const ids = [
      "1501576", "1501758", IBGE_CANAA, "1502772", "1502954", IBGE_MARABA,
      "1505494", IBGE_PARAUAPEBAS, "1505635", "1507151", "1507458", "1507508",
    ];
    const valor = (id: string) => id === IBGE_PARAUAPEBAS ? 20 : id === IBGE_CANAA ? 10 : 7;
    const dados = [
      ...ids.map((id) => observacao("pib", id, 2010, valor(id))),
      ...ids.slice(1).map((id) => observacao("pib", id, 2011, valor(id))),
    ];
    const grafico = graficoEconomico("participacao_pib_ri", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.series?.[0].valores).toEqual([20, null]);
    expect(grafico.series?.[1].valores).toEqual([10, null]);
  });
});
