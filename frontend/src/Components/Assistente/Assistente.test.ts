// @vitest-environment jsdom
import { describe, expect, it } from "vitest";
import { attrRef } from "./motor";
import { sanitizarHtmlAssistente } from "./Assistente";

describe("HTML do assistente (F15)", () => {
  it("preserva os dados dos controles gerados e remove scripts e eventos", () => {
    const html = `
      <button class="ast-card" data-texto="Explique a CFEM"${attrRef({ tema: "cfem", i: 2 })}>Pergunta</button>
      <button class="ast-ref" data-pagina="economica" data-tema="cfem" data-i="2"><svg viewBox="0 0 24 24"><path d="M0 0L1 1" onclick="alert(1)" /></svg>Ver gráfico</button>
      <button class="ast-mais" data-texto="O que você sabe fazer?">Mais</button>
      <script>alert(1)</script><button onclick="alert(1)">Seguro</button>
    `;
    const doc = new DOMParser().parseFromString(sanitizarHtmlAssistente(html), "text/html");

    const cartao = doc.querySelector<HTMLButtonElement>(".ast-card");
    expect(cartao?.dataset.texto).toBe("Explique a CFEM");
    expect(JSON.parse(cartao?.dataset.ref ?? "null")).toEqual({ tema: "cfem", i: 2 });
    expect(doc.querySelector<HTMLButtonElement>(".ast-ref")?.dataset.pagina).toBe("economica");
    expect(doc.querySelector(".ast-ref svg path")?.getAttribute("d")).toBe("M0 0L1 1");
    expect(doc.querySelector<HTMLButtonElement>(".ast-mais")?.dataset.texto).toBe("O que você sabe fazer?");
    expect(doc.querySelector("script")).toBeNull();
    expect(doc.querySelector("[onclick]")).toBeNull();
  });
});
