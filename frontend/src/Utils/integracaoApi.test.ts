import { describe, expect, it, vi } from "vitest";
import type { Observacao, RespostaAgregacao, RespostaDimensao, RespostaResumo } from "../Types/api";
import type { DadosDimensao } from "../Types/dimensao";
import { figura } from "./figuras";
import {
  aplicarDadosDaApi,
  extrairResumoCfemHome,
  extrairResumoHomeSiconfi,
  IBGE_CANAA,
  IBGE_MARABA,
  IBGE_PARAUAPEBAS,
} from "./integracaoApi";

vi.mock("plotly.js-dist-min", () => ({ default: {} }));

function observacao(
  indicador: string,
  municipio_id: string | null,
  ano: number,
  valor: number | null,
  extra: Partial<Observacao> = {},
): Observacao {
  return {
    indicador,
    municipio_id,
    municipio_nome:
      municipio_id === IBGE_PARAUAPEBAS
        ? "Parauapebas"
        : municipio_id === IBGE_CANAA
          ? "Canaã dos Carajás"
          : municipio_id === IBGE_MARABA
            ? "Marabá"
            : municipio_id
              ? `Município ${municipio_id}`
              : null,
    nivel_territorial: "município",
    ano,
    mes: null,
    valor: valor === null ? null : String(valor),
    unidade: "%",
    natureza_valor: valor === null ? "ausente" : "informado",
    estado_validacao: "validado",
    fonte: "Fonte teste",
    edicao_fonte: "edicao-teste",
    atualizado_em: "2026-12-26T00:00:00Z",
    versao_tratamento: "1.0.0",
    ...extra,
  };
}

function graficoEconomico(indicadorAlvo: string, dados: Observacao[]) {
  const base: DadosDimensao = {
    SER: [],
    secoes: [
      {
        id: "financas",
        titulo: "Finanças",
        graficos: [{ tipo: "composicao", largo: false, dados: { indicadorAlvo, titulo: "Protótipo", fonte: "Protótipo" } }],
      },
    ],
  };
  const resposta: RespostaDimensao = {
    filtros: {},
    versao_dados: "teste",
    notas: [],
    dados,
    status: [],
    metadados: {},
    lacunas: [],
  };
  return aplicarDadosDaApi("economica", base, resposta).secoes[0].graficos[0].dados;
}

describe("resumos prontos da Home (F29 / RN-ENT-01)", () => {
  it("lê arrecadação, cota estimada e último ano direto de agregações e resumos sem calcular", () => {
    const statusBase = {
      indicador: "cfem_arrecadada",
      situacao: "publicado" as const,
      metadados: { fonte: "ANM", metodo: "", limitacoes: "" },
    };
    const agregArrec: RespostaAgregacao = {
      filtros: { ano_inicio: 2022 },
      versao_dados: "v1",
      notas: [],
      meses_ausentes: [],
      status: statusBase,
      dados: [
        {
          indicador: "cfem_arrecadada",
          ano: null,
          mes: null,
          municipio_id: null,
          municipio_nome: null,
          categoria: null,
          categoria_nome: null,
          substancia: null,
          titular_id: null,
          titular_nome: null,
          valor: "9800000000.00",
          unidade: "BRL nominal",
          natureza_valor: "informado",
          valor_base: null,
          participacao: null,
          resto_da_base: null,
          estado_validacao: "provisório",
          parcial: true,
          ultimo_mes: 10,
          municipios_com_meses_ausentes: 0,
          aviso: null,
          fonte: "ANM",
          edicao_fonte: null,
          atualizado_em: null,
          versao_tratamento: "1.0.0",
        },
      ],
    };
    const agregCota: RespostaAgregacao = {
      ...agregArrec,
      dados: [{ ...agregArrec.dados[0], indicador: "cfem_estimada", categoria: "municipio", valor: "5880000000.00" }],
    };
    const resumoAnual: RespostaResumo = {
      filtros: {},
      versao_dados: "v1",
      notas: [],
      status: statusBase,
      dados: [
        {
          indicador: "cfem_arrecadada",
          nivel_territorial: "município",
          municipio_id: IBGE_PARAUAPEBAS,
          municipio_nome: "Parauapebas",
          territorio_id: null,
          territorio_nome: null,
          grupo: null,
          categoria: null,
          categoria_nome: null,
          substancia: null,
          titular_id: null,
          titular_nome: null,
          unidade: "BRL nominal",
          ano_inicial: 2004,
          valor_inicial: "100",
          ano_final: 2025,
          valor_final: "1100000000.00",
          diferenca: "0",
          variacao_percentual: null,
          ano_maior: 2021,
          valor_maior: "2400000000.00",
          ano_menor: 2004,
          valor_menor: "100",
          soma: "12000000000.00",
          anos_com_valor: 22,
          anos_sem_valor: null,
          aviso: null,
          fonte: "ANM",
          atualizado_em: null,
        },
        {
          indicador: "cfem_arrecadada",
          nivel_territorial: "município",
          municipio_id: IBGE_CANAA,
          municipio_nome: "Canaã dos Carajás",
          territorio_id: null,
          territorio_nome: null,
          grupo: null,
          categoria: null,
          categoria_nome: null,
          substancia: null,
          titular_id: null,
          titular_nome: null,
          unidade: "BRL nominal",
          ano_inicial: 2005,
          valor_inicial: "50",
          ano_final: 2025,
          valor_final: "1250000000.00",
          diferenca: "0",
          variacao_percentual: null,
          ano_maior: 2021,
          valor_maior: "1800000000.00",
          ano_menor: 2005,
          valor_menor: "50",
          soma: "10000000000.00",
          anos_com_valor: 21,
          anos_sem_valor: null,
          aviso: null,
          fonte: "ANM",
          atualizado_em: null,
        },
      ],
    };

    const resumo = extrairResumoCfemHome(agregArrec, agregCota, resumoAnual);
    expect(resumo.disponivel).toBe(true);
    expect(resumo.totalArrecadado).toBe(9800000000);
    expect(resumo.cotaEstimada60).toBe(5880000000);
    expect(resumo.parauapebasUltimoAno).toBe(1100000000);
    expect(resumo.canaaUltimoAno).toBe(1250000000);
    expect([resumo.anoInicio, resumo.anoFim, resumo.ultimoAno]).toEqual([2022, 2025, 2025]);
    expect(resumo.provisorio).toBe(true);

    const siconfi = extrairResumoHomeSiconfi(
      { ...resumoAnual, dados: [{ ...resumoAnual.dados[0], municipio_id: null, ano_inicial: 2019, ano_final: 2025, soma: "7500000000.00" }] },
      { ...resumoAnual, dados: [{ ...resumoAnual.dados[0], municipio_id: null, ano_final: 2025, valor_final: "4200000000.00" }] },
    );
    expect(siconfi).toEqual({
      receitaCfemDisponivel: true,
      receitaCfemTotal: 7500000000,
      receitaCfemAnoInicio: 2019,
      receitaCfemAnoFim: 2025,
      despesaDisponivel: true,
      despesaUltimoAno: 2025,
      despesaTotalUltimoAno: 4200000000,
    });
  });
});

describe("contas prontas na Dimensão Econômica (F29 / RN-MOD-10)", () => {
  it("lê composição de receitas pronta de percentual_na_receita_corrente no último ano completo", () => {
    const categorias = [
      ["cfem_declarada", 25],
      ["cota_parte_icms", 20],
      ["cota_parte_fpm", 10],
      ["impostos_proprios", 15],
      ["demais", 30],
    ] as const;
    const dados = [
      ...[IBGE_PARAUAPEBAS, IBGE_CANAA].flatMap((id) =>
        categorias.map(([cat, val]) => observacao("percentual_na_receita_corrente", id, 2024, val, { categoria: cat })),
      ),
      observacao("percentual_na_receita_corrente", IBGE_PARAUAPEBAS, 2025, 22, { categoria: "cfem_declarada" }),
    ];
    const grafico = graficoEconomico("receita_corrente_bruta", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.indicadorApi).toBe("percentual_na_receita_corrente");
    expect(grafico.titulo).toContain("2024");
    expect(grafico.linhas?.map((l) => l.partes)).toEqual([
      [25, 20, 10, 15, 30],
      [25, 20, 10, 15, 30],
    ]);
  });

  it("lê divisão do ICMS pronta de participacao_icms_na_ri ordenada por valor", () => {
    const dados = [
      observacao("participacao_icms_na_ri", IBGE_PARAUAPEBAS, 2024, 39),
      observacao("participacao_icms_na_ri", IBGE_CANAA, 2024, 33),
      observacao("participacao_icms_na_ri", IBGE_MARABA, 2024, 19),
      observacao("participacao_icms_na_ri", "1501576", 2024, 9),
      observacao("participacao_icms_na_ri", IBGE_PARAUAPEBAS, 2025, 40),
    ];
    const grafico = graficoEconomico("cota_parte_icms", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.indicadorApi).toBe("participacao_icms_na_ri");
    expect(grafico.titulo).toContain("2024");
    expect(grafico.itens?.map((item) => item.valor)).toEqual([39, 33, 19, 9]);
  });

  it("lê pib_indice pronto incluindo RI, Pará e Brasil sem conectar lacunas", () => {
    const dados = [
      observacao("pib_indice", IBGE_PARAUAPEBAS, 2010, 100, { unidade: "índice (2010 = 100)" }),
      observacao("pib_indice", IBGE_PARAUAPEBAS, 2012, 150, { unidade: "índice (2010 = 100)" }),
      observacao("pib_indice", IBGE_CANAA, 2010, 100, { unidade: "índice (2010 = 100)" }),
      observacao("pib_indice", IBGE_CANAA, 2012, 200, { unidade: "índice (2010 = 100)" }),
      observacao("pib_indice", null, 2010, 100, { nivel_territorial: "RI", unidade: "índice (2010 = 100)" }),
      observacao("pib_indice", null, 2010, 100, { nivel_territorial: "estado", territorio_id: "15", territorio_nome: "Pará", unidade: "índice (2010 = 100)" }),
      observacao("pib_indice", null, 2010, 100, { nivel_territorial: "pais", territorio_id: "1", territorio_nome: "Brasil", unidade: "índice (2010 = 100)" }),
    ];

    const grafico = graficoEconomico("pib", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.indicadorApi).toBe("pib_indice");
    expect(grafico.rotulos).toEqual(["2010", "2011", "2012"]);
    expect(grafico.series?.map((s) => s.nome)).toEqual(["Parauapebas", "Canaã dos Carajás", "RI Carajás", "Pará", "Brasil"]);
    expect(grafico.series?.[0].valores).toEqual([100, null, 150]);
    const { data } = figura({ tipo: "linhas", largo: false, dados: grafico }, [], {
      tema: "crescimento",
      ativos: [],
      de: 2010,
      ate: 2012,
    });
    expect(data[0]).toMatchObject({ connectgaps: false });
  });

  it("lê participacao_municipio_no_pib_ri pronta mantendo lacunas entre anos", () => {
    const dados = [
      observacao("participacao_municipio_no_pib_ri", IBGE_PARAUAPEBAS, 2010, 69.5),
      observacao("participacao_municipio_no_pib_ri", IBGE_CANAA, 2010, 10.1),
      observacao("participacao_municipio_no_pib_ri", IBGE_PARAUAPEBAS, 2012, 65.2),
      observacao("participacao_municipio_no_pib_ri", IBGE_CANAA, 2012, 12.4),
    ];
    const grafico = graficoEconomico("participacao_pib_ri", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.indicadorApi).toBe("participacao_municipio_no_pib_ri");
    expect(grafico.rotulos).toEqual(["2010", "2011", "2012"]);
    expect(grafico.series?.[0].valores).toEqual([69.5, null, 65.2]);
    expect(grafico.series?.[1].valores).toEqual([10.1, null, 12.4]);
  });

  it("lê média da RI pronta em investimento_pago_media_ri sem calcular média no front", () => {
    const dados = [
      observacao("investimento_pago", IBGE_PARAUAPEBAS, 2025, 300_500_000, { unidade: "BRL nominal" }),
      observacao("investimento_pago", IBGE_CANAA, 2025, 174_600_000, { unidade: "BRL nominal" }),
      observacao("investimento_pago_media_ri", null, 2025, 61_600_000, { nivel_territorial: "RI", unidade: "BRL nominal" }),
    ];
    const grafico = graficoEconomico("investimento_pago", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.itens?.map((i) => i.valor)).toEqual([300.5, 174.6, 61.6]);
  });

  it("prefere investimento_pago_por_habitante quando publicado", () => {
    const dados = [
      observacao("investimento_pago_por_habitante", IBGE_PARAUAPEBAS, 2024, 1320, { unidade: "BRL nominal por habitante" }),
      observacao("investimento_pago_por_habitante", IBGE_CANAA, 2024, 2050, { unidade: "BRL nominal por habitante" }),
    ];
    const grafico = graficoEconomico("investimento_pago", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.indicadorApi).toBe("investimento_pago_por_habitante");
    expect(grafico.itens?.map((i) => i.valor)).toEqual([1320, 2050]);
  });

  it("lê PIB per capita oficial e da RI em R$ mil por habitante sem conectar lacunas", () => {
    const dados = [
      observacao("pib_per_capita", IBGE_PARAUAPEBAS, 2021, 227400),
      observacao("pib_per_capita", IBGE_CANAA, 2021, 894800),
      observacao("pib_per_capita", IBGE_PARAUAPEBAS, 2023, 98646.44),
      observacao("pib_per_capita", IBGE_CANAA, 2023, 215643.17),
      observacao("pib_per_capita_ri", null, 2023, 48600, { nivel_territorial: "RI" }),
    ];
    const grafico = graficoEconomico("pib_per_capita", dados);
    expect(grafico.real).toBe(true);
    expect(grafico.rotulos).toEqual(["2021", "2022", "2023"]);
    expect(grafico.series?.map((s) => s.nome)).toEqual(["Parauapebas", "Canaã dos Carajás", "RI Carajás"]);
    expect(grafico.series?.[1].valores).toEqual([894.8, null, expect.closeTo(215.64317, 5)]);
    expect(grafico.series?.[2].valores).toEqual([null, null, 48.6]);
  });

  it("lê valor adicionado por setor e impostos próprios", () => {
    const setores = [
      ["industria", 70],
      ["servicos", 18],
      ["administracao_publica", 8],
      ["agropecuaria", 4],
    ] as const;
    const dadosVab = [IBGE_PARAUAPEBAS, IBGE_CANAA].flatMap((id) =>
      setores.map(([cat, val]) => observacao("percentual_setor_no_vab", id, 2021, val, { categoria: cat })),
    );
    const vab = graficoEconomico("percentual_setor_no_vab", dadosVab);
    expect(vab.real).toBe(true);
    expect(vab.titulo).toContain("2021");
    expect(vab.linhas?.map((l) => l.partes)).toEqual([
      [70, 18, 8, 4],
      [70, 18, 8, 4],
    ]);

    const dadosImp = [
      observacao("percentual_impostos_no_pib", IBGE_PARAUAPEBAS, 2023, 2.8),
      observacao("percentual_impostos_na_receita_corrente", IBGE_PARAUAPEBAS, 2023, 14),
      observacao("percentual_impostos_no_pib", IBGE_CANAA, 2023, 1.5),
      observacao("percentual_impostos_na_receita_corrente", IBGE_CANAA, 2023, 12),
    ];
    const imp = graficoEconomico("impostos_proprios", dadosImp);
    expect(imp.real).toBe(true);
    expect(imp.series?.map((s) => s.valores)).toEqual([
      [2.8, 14],
      [1.5, 12],
    ]);
  });

  it("lê despesa per capita por função em linhas e barras horizontais e população censitária separada", () => {
    const baseDesp: DadosDimensao = {
      SER: [],
      secoes: [
        {
          id: "educacao",
          titulo: "Educação",
          graficos: [
            { tipo: "linhas", largo: false, dados: { indicadorAlvo: "despesa_pc_12", titulo: "Educação, 2013–2024", fonte: "P" } },
            { tipo: "barrasH", largo: false, dados: { indicadorAlvo: "despesa_pc_04", titulo: "Administração, 2024", fonte: "P" } },
          ],
        },
      ],
    };
    const respDesp: RespostaDimensao = {
      filtros: {},
      versao_dados: "v1",
      notas: [],
      status: [],
      metadados: {},
      lacunas: [],
      dados: [
        observacao("despesa_funcao_liquidada_por_habitante", IBGE_PARAUAPEBAS, 2023, 2100, { categoria: "12" }),
        observacao("despesa_funcao_liquidada_por_habitante", IBGE_CANAA, 2023, 4453, { categoria: "12" }),
        observacao("despesa_funcao_liquidada_por_habitante", IBGE_PARAUAPEBAS, 2024, 690, { categoria: "04" }),
        observacao("despesa_funcao_liquidada_por_habitante", IBGE_CANAA, 2024, 940, { categoria: "04" }),
      ],
    };
    const resSocial = aplicarDadosDaApi("social", baseDesp, respDesp);
    expect(resSocial.secoes[0].graficos[0].dados.real).toBe(true);
    expect(resSocial.secoes[0].graficos[0].dados.series?.[1].valores).toEqual([4453]);
    expect(resSocial.secoes[0].graficos[1].dados.real).toBe(true);
    expect(resSocial.secoes[0].graficos[1].dados.itens?.map((i) => i.valor)).toEqual([690, 940]);

    const basePop: DadosDimensao = {
      SER: [],
      secoes: [
        {
          id: "pop",
          titulo: "Pop",
          graficos: [{ tipo: "linhas", largo: false, dados: { indicadorAlvo: "populacao_estimada", titulo: "Pop", fonte: "P" } }],
        },
      ],
    };
    const respPop: RespostaDimensao = {
      filtros: {},
      versao_dados: "v1",
      notas: [],
      status: [],
      metadados: {},
      lacunas: [],
      dados: [
        observacao("populacao_estimada", IBGE_PARAUAPEBAS, 2021, 218000),
        observacao("populacao_censitaria", IBGE_PARAUAPEBAS, 2022, 267836),
      ],
    };
    const pop = aplicarDadosDaApi("social", basePop, respPop).secoes[0].graficos[0].dados;
    expect(pop.real).toBe(true);
    expect(pop.rotulos).toEqual(["2021", "2022"]);
    expect(pop.series?.map((s) => s.nome)).toContain("Parauapebas (Censo)");
  });
});
