import { describe, expect, it, vi } from "vitest";
import type { DadosGrafico, Grafico, SerieDef } from "../Types/dimensao";
import { ativosDisponiveisExplorador, expFigura, expFmt, expMedir } from "./figuras";

vi.mock("plotly.js-dist-min", () => ({ default: {} }));

const dados: DadosGrafico = {
  titulo: "Despesa por função",
  fonte: "SICONFI",
  anos: [2023, 2024],
  funcoes: [{ cod: "12", nome: "Educação", subs: [] }],
  valorTotalReais: (k, ano, cod) =>
    k === 0 && ano === 2023 ? (cod === "12" ? 1_000_000 : cod === "total" ? 2_000_000 : null) : null,
};

describe("explorador com dados publicados (RN-MOD-10)", () => {
  it("preserva ausências de ano, município e comparação sem dado", () => {
    expect(expMedir(dados, 0, 2024, "12", "total", "paga")).toBeNull();
    expect(expMedir(dados, 1, 2023, "12", "total", "paga")).toBeNull();
    for (const k of [2, 3, 4]) {
      expect(expMedir(dados, k, 2023, "12", "total", "paga")).toBeNull();
    }
    expect(expFmt(expMedir(dados, 0, 2024, "12", "total", "paga"), "total")).toBe("–");
  });

  it("não oferece valor por habitante sem denominador publicado", () => {
    expect(expMedir(dados, 0, 2023, "12", "pc", "paga")).toBeNull();
    expect(expMedir(dados, 0, 2023, "12", "pct", "paga")).toBe(50);
    expect(ativosDisponiveisExplorador(dados, [true, true, true, true, true])).toEqual([true, true, false, false, false]);
  });

  it("desenha só as duas séries disponíveis entre as cinco e interrompe a linha no ano ausente", () => {
    const SER: SerieDef[] = ["Parauapebas", "Canaã", "RI", "Mineradores PA", "Brasil"]
      .map((nome) => [nome, "#000000", false]);
    const ativos = ativosDisponiveisExplorador(dados, SER.map(() => true));
    const grafico: Grafico = { tipo: "explorador", largo: true, dados };
    const figura = expFigura(grafico, SER, { tema: "gasto", ativos, de: 2023, ate: 2024 }, {
      etapa: "paga", medida: "total", ano: 2023, busca: "", abertos: new Set(),
      sel: "12", ordem: { k: 0, desc: true }, todas: false,
    });
    expect(figura.data).toHaveLength(2);
    const traces = figura.data as Array<{ y?: unknown }>;
    expect(traces[0].y).toEqual([1, null]);
    expect(traces[1].y).toEqual([null, null]);
  });
});
