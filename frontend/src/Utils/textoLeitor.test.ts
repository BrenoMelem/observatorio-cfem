import { describe, expect, it, vi } from "vitest";
import type { Grafico, SerieDef } from "../Types/dimensao";
import { figura, periodosProvisoriosVisiveis, type EstadoFiltros } from "./figuras";
import { formatarTextoParaLeitor, nomeIndicadorParaLeitor } from "./textoLeitor";

vi.mock("plotly.js-dist-min", () => ({ default: {} }));

const SER: SerieDef[] = [
  ["Parauapebas", "#2a78d6", false],
  ["Canaã dos Carajás", "#eb6834", false],
];

describe("linguagem voltada ao leitor (F24)", () => {
  it("troca códigos IBGE por nomes de municípios e remove RN-xxx e termos de engenharia", () => {
    const bruto = "1505536/2026: ano incompleto, sem total anual homologado (RN-CFE-06).";
    const limpo = formatarTextoParaLeitor(bruto);
    expect(limpo).toContain("Parauapebas (2026)");
    expect(limpo).not.toMatch(/1505536|RN-/);
  });

  it("remove menções a API e camada publicada em motivos de indicadores", () => {
    const bruto = "Lote da API CFEM sem homologação demonstrada para esta camada (RN-VPU-10).";
    const limpo = formatarTextoParaLeitor(bruto);
    expect(limpo).not.toMatch(/\bAPI\b|camada|RN-/i);
  });

  it("traduz identificadores de indicadores para rótulos legíveis", () => {
    expect(nomeIndicadorParaLeitor("cfem_arrecadada")).toBe("CFEM arrecadada");
    expect(nomeIndicadorParaLeitor("percentual_investimento_na_despesa")).toBe("Investimentos (% da despesa total)");
  });

  it("traduz a orientação da despesa e os grupos nacionais nas notas da API", () => {
    expect(formatarTextoParaLeitor(
      "Funções, subfunções e o total estão na mesma série: filtre por `categoria` antes de somar.",
    )).toBe("Funções, subfunções e o total estão na mesma série: escolha o nível de detalhe antes de somar.");
    expect(formatarTextoParaLeitor(
      "Médias (mineradores, produtores e não produtores do Pará e, com a coleta do Brasil completa, do Brasil, grupos `_br`; demais municípios da RI; sempre sem Parauapebas e Canaã).",
    )).toContain("do Brasil; demais municípios da RI");
  });
});

describe("marcação de pontos provisórios por recorte (F23)", () => {
  const grafico: Grafico = {
    tipo: "linhas",
    largo: false,
    dados: {
      titulo: "Preço do cobre, 2024–2026",
      fonte: "World Bank Pink Sheet",
      real: true,
      provisorio: true,
      rotulos: ["2024", "2025", "2026"],
      series: [
        {
          nome: "Cobre (Pink Sheet)",
          cor: "#b86a12",
          grupo: null,
          valores: [9100, 9500, 10200],
          provisorios: [false, false, true],
          mesesReferencia: [null, null, 11],
        },
      ],
    },
  };

  it("lista o período provisório com mês de referência quando ele está visível no recorte", () => {
    const estado: EstadoFiltros = { tema: "precos", ativos: [true, true], de: 2024, ate: 2026 };
    expect(periodosProvisoriosVisiveis(grafico, SER, estado)).toEqual(["2026 (até nov)"]);

    const fig = figura(grafico, SER, estado, 600);
    const trecho = fig.data.find((t) => "hoverinfo" in t && t.hoverinfo === "skip");
    expect(trecho).toMatchObject({ mode: "lines", y: [null, 9500, 10200], showlegend: false });
    const marcadores = fig.data.find((t) => t.name === "Provisório");
    expect(marcadores).toMatchObject({
      mode: "markers",
      y: [null, null, 10200],
      customdata: [null, null, expect.stringContaining("provisório · até nov/2026")],
    });
  });

  it("oculta o aviso e o trace provisório quando o recorte de anos exclui o ano provisório", () => {
    const estado: EstadoFiltros = { tema: "precos", ativos: [true, true], de: 2024, ate: 2025 };
    expect(periodosProvisoriosVisiveis(grafico, SER, estado)).toEqual([]);

    const fig = figura(grafico, SER, estado, 600);
    expect(fig.data.some((t) => t.name === "Provisório")).toBe(false);
  });
});
