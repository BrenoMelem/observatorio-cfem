import Plotly, { type Layout } from "plotly.js-dist-min";
import { DESCRICOES } from "../Data/descricoes";
import {
  ativosK,
  avisoFora,
  ETAPAS,
  expFigura,
  expFmt,
  expMedir,
  expNome,
  figMapa,
  figura,
  figuraExportacao,
  filtrar,
  foraDoPeriodo,
  MEDIDAS,
  nd,
  slug,
  type EstadoExplorador,
  type EstadoFiltros,
} from "./figuras";
import type { DimensaoId, Grafico, Secao, SerieDef } from "../Types/dimensao";

const num = (v: number | null | undefined, casas = 4): string =>
  nd(v) ? "" : new Intl.NumberFormat("pt-BR", { maximumFractionDigits: casas, useGrouping: false }).format(v);

const cel = (v: unknown): string => {
  const s = String(v ?? "");
  return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};

export function expCSV(g: Grafico, SER: SerieDef[], ativos: boolean[], exp: EstadoExplorador): string {
  const d = g.dados;
  const ks = ativosK(SER, ativos);
  const cab = [
    "codigo",
    "nivel",
    "funcao_ou_subfuncao",
    ...ks.map((k) => SER[k][0]),
    "etapa",
    "medida",
    "ano",
    "fonte",
    "situacao",
  ];
  const v = (k: number, cod: string) => num(expMedir(d, k, exp.ano, cod, exp.medida, exp.etapa), 2);
  const medidaRotulo = MEDIDAS.find((m) => m[0] === exp.medida)?.[1] ?? "";
  const extra = [exp.etapa, medidaRotulo, exp.ano, d.fonte, "dados ficticios (prototipo)"];
  const linhas: unknown[][] = [];
  (d.funcoes || []).forEach((f) => {
    linhas.push([f.cod, "função", f.nome, ...ks.map((k) => v(k, f.cod)), ...extra]);
    f.subs.forEach((s) => linhas.push([s.cod, "subfunção", `${f.nome} › ${s.nome}`, ...ks.map((k) => v(k, s.cod)), ...extra]));
  });
  return "\ufeff" + [cab, ...linhas].map((l) => l.map(cel).join(";")).join("\r\n");
}

export function tabela(
  g: Grafico,
  SER: SerieDef[],
  estado: EstadoFiltros,
  exp: EstadoExplorador,
): string {
  if (g.tipo === "explorador") return expCSV(g, SER, estado.ativos, exp);
  const d = filtrar(g.tipo, g.dados, SER, estado);
  const un = d.unidade ? d.unidade.trim() : "";
  let cab: string[] = [];
  const linhas: unknown[][] = [];
  switch (g.tipo) {
    case "linhas":
      cab = ["serie", "ano", "valor"];
      (d.series || []).forEach((s) =>
        s.valores.forEach((v, i) => linhas.push([s.nome, (d.rotulos || [])[i], num(v)])),
      );
      break;
    case "barras":
      cab = ["serie", "categoria", "valor"];
      (d.series || []).forEach((s) =>
        s.valores.forEach((v, i) => linhas.push([s.nome, (d.categorias || [])[i], num(v)])),
      );
      break;
    case "barrasH":
      cab = ["serie", "valor"];
      (d.itens || []).forEach((i) => linhas.push([i.nome, num(i.valor)]));
      break;
    case "composicao":
      cab = ["linha", "categoria", "valor"];
      (d.linhas || []).forEach((r) =>
        r.partes.forEach((v, k) => linhas.push([r.nome, (d.categorias || [])[k], num(v)])),
      );
      break;
    case "dispersao":
      cab = ["municipio", d.eixoX?.titulo ?? "", d.eixoY?.titulo ?? ""];
      (d.pontos || []).forEach((p) => linhas.push([p.rotulo, num(p.x), num(p.y)]));
      break;
    case "piramide":
      cab = ["faixa_etaria", "homens_pct", "mulheres_pct"];
      (d.faixas || []).forEach((f, i) =>
        linhas.push([f, num((d.homens || [])[i]), num((d.mulheres || [])[i])]),
      );
      break;
    case "rosca": {
      const classes = d.classes || [];
      const t = classes.reduce((a, c) => a + c.ha, 0);
      cab = ["classe", "ano", "hectares", "percentual"];
      classes.forEach((c) => linhas.push([c.nome, d.ano, num(c.ha, 0), num((c.ha / t) * 100, 2)]));
      break;
    }
    case "mapa":
      figMapa(d);
      cab = ["classe", "percentual_ilustrativo"];
      (d._legenda || []).forEach((l) => linhas.push([l.nome, num(l.pct, 1)]));
      break;
  }
  cab = [...cab, "unidade", "fonte", "situacao"];
  const extra = [un, `${d.fonte}`, g.dados.real ? "dados reais" : "dados ficticios (prototipo)"];
  return "\ufeff" + [cab, ...linhas.map((l) => [...l, ...extra])].map((l) => l.map(cel).join(";")).join("\r\n");
}

export function baixar(nome: string, conteudo: Blob | string, tipo?: string): void {
  const url =
    conteudo instanceof Blob
      ? URL.createObjectURL(conteudo)
      : typeof conteudo === "string" && conteudo.startsWith("data:")
        ? conteudo
        : URL.createObjectURL(new Blob([conteudo], { type: tipo }));
  const a = Object.assign(document.createElement("a"), { href: url, download: nome });
  document.body.appendChild(a);
  a.click();
  a.remove();
  if (url.startsWith("blob:")) setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export async function png(
  g: Grafico,
  dimId: DimensaoId,
  SER: SerieDef[],
  estado: EstadoFiltros,
  exp: EstadoExplorador,
): Promise<void> {
  if (g.tipo === "explorador") {
    const f = expFigura(g, SER, estado, exp);
    const nome = expNome(g.dados, exp.sel);
    const h = (typeof f.layout.height === "number" ? f.layout.height : 320) + 140;
    const etapaTxt = ETAPAS.find((e) => e[0] === exp.etapa)?.[1] ?? "";
    const medidaTxt = MEDIDAS.find((m) => m[0] === exp.medida)?.[1] ?? "";
    const lay: Partial<Layout> = {
      ...f.layout,
      paper_bgcolor: "#ffffff",
      plot_bgcolor: "#ffffff",
      width: 1000,
      height: h,
      margin: { t: 90, b: 56, l: 16, r: 16 },
      title: {
        text: `<b>${nome}</b><br><span style="font-size:12px;color:#69707a">${etapaTxt} · ${medidaTxt}</span>`,
        xref: "container",
        x: 0,
        xanchor: "left",
        yref: "container",
        y: 1,
        yanchor: "top",
        pad: { t: 18, l: 16 },
        font: { size: 16, color: "#1c1e21" },
      },
      annotations: [
        {
          xref: "paper",
          yref: "paper",
          x: 0,
          y: 0,
          yshift: -40,
          xanchor: "left",
          yanchor: "top",
          showarrow: false,
          text: `Fonte prevista: ${g.dados.fonte} · dados fictícios (protótipo) · Observatório da CFEM`,
          font: { size: 11, color: "#69707a" },
        },
      ],
    };
    const url = await Plotly.toImage({ data: f.data, layout: lay }, { format: "png", width: 1000, height: h, scale: 2 });
    baixar(`observatorio-cfem_${dimId}_despesa_${slug(nome)}.png`, url);
    return;
  }
  const fig = figuraExportacao(g, SER, estado, true);
  const url = await Plotly.toImage(
    { data: fig.data, layout: fig.layout },
    { format: "png", width: fig.largura, height: fig.altura, scale: 2 },
  );
  baixar(`observatorio-cfem_${dimId}_${slug(g.dados.titulo)}.png`, url);
}

const pdfTexto = (t: unknown): string =>
  String(t ?? "")
    .replace(/[–—]/g, "-")
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/…/g, "...")
    .replace(/→/g, "->")
    .replace(/›/g, ">")
    .replace(/≥/g, ">=")
    .replace(/≤/g, "<=")
    .replace(/[^\u0000-\u00ff]/g, "");

export async function gerarPDF(opts: {
  dim: { id: DimensaoId; titulo: string };
  descricaoDimensao: string;
  SER: SerieDef[];
  SECOES: Secao[];
  ANOS: number[];
  estado: EstadoFiltros;
  exp: EstadoExplorador;
  onProgresso: (texto: string) => void;
}): Promise<void> {
  const { dim, descricaoDimensao, SER, SECOES, ANOS, estado, exp, onProgresso } = opts;
  const { jsPDF } = await import("jspdf");
  const doc = new jsPDF({ unit: "mm", format: "a4", compress: true });
  const M = 15;
  const W = 180;
  const BASE = 282;
  let y = M;

  const texto = (
    t: string,
    { tam = 9.5, cor = [28, 30, 33] as [number, number, number], negrito = false, entre = 1.5 } = {},
  ) => {
    doc.setFont("helvetica", negrito ? "bold" : "normal");
    doc.setFontSize(tam);
    doc.setTextColor(...cor);
    const linhas = doc.splitTextToSize(pdfTexto(t), W) as string[];
    const alt = linhas.length * tam * 0.3528 * 1.25;
    if (y + alt > BASE) {
      doc.addPage();
      y = M;
    }
    doc.text(linhas, M, y + tam * 0.3528);
    y += alt + entre;
  };

  const altura = (t: string, tam: number): number => {
    doc.setFontSize(tam);
    const linhas = doc.splitTextToSize(pdfTexto(t), W) as string[];
    return linhas.length * tam * 0.3528 * 1.25 + 1.5;
  };

  texto("Observatório da CFEM", { tam: 11, cor: [35, 122, 90], negrito: true });
  texto(`Dimensão ${dim.titulo}`, { tam: 22, negrito: true, entre: 3 });
  texto(descricaoDimensao, { tam: 10.5, cor: [70, 75, 82], entre: 4 });
  const comp = SER.filter((_, k) => estado.ativos[k]).map((s) => s[0]).join(", ") || "nenhuma";
  texto(`Comparações: ${comp}.`, { tam: 9.5, cor: [70, 75, 82] });
  if (ANOS.length) texto(`Período: ${estado.de} a ${estado.ate}.`, { tam: 9.5, cor: [70, 75, 82] });
  texto(
    `Gerado em ${new Date().toLocaleString("pt-BR", { dateStyle: "long", timeStyle: "short" })} a partir de ${location.href}`,
    { tam: 8.5, cor: [105, 112, 122], entre: 4 },
  );
  texto(
    'Protótipo: os gráficos marcados como "dados reais" usam os números da palestra de indicadores do LAGEM/UFPA (Curso Canaã, setembro de 2026); os demais são fictícios e só mostram o formato.',
    { tam: 9, cor: [122, 84, 0], entre: 6 },
  );

  const total = SECOES.reduce((a, s) => a + s.graficos.length, 0);
  let n = 0;

  for (const [ti, t] of SECOES.entries()) {
    if (ti > 0) {
      doc.addPage();
      y = M;
    }
    texto(t.titulo, { tam: 16, negrito: true, entre: 1 });
    texto(t.pergunta || "", { tam: 10, cor: [70, 75, 82], entre: 5 });

    for (const g of t.graficos) {
      n += 1;
      onProgresso(`Gerando PDF… ${n}/${total}`);
      const d = g.dados;

      if (g.tipo === "explorador") {
        if (y + 60 > BASE) {
          doc.addPage();
          y = M;
        }
        texto(d.titulo, { tam: 11.5, negrito: true, entre: 0.5 });

        const ks = ativosK(SER, estado.ativos);
        const etapaTxt = ETAPAS.find((e) => e[0] === exp.etapa)?.[1] ?? "";
        const medidaTxt = MEDIDAS.find((m) => m[0] === exp.medida)?.[1] ?? "";
        texto(`${etapaTxt} · ${medidaTxt} · ${exp.ano}`, { tam: 9, cor: [70, 75, 82], entre: 2 });
        const c0 = 62;
        const cw = ks.length ? (W - c0) / ks.length : 0;
        const lh = 4.6;
        const cab = () => {
          doc.setFont("helvetica", "bold");
          doc.setFontSize(7.5);
          doc.setTextColor(70, 75, 82);
          doc.text("Função", M, y + 3);
          const CURTO = ["Parauapebas", "Canaã", "Média RI", "Média min. PA", "Média BR"];
          ks.forEach((k, j) =>
            doc.text(pdfTexto(CURTO[k] || SER[k][0]), M + c0 + cw * (j + 1) - 1, y + 3, { align: "right" }),
          );
          doc.setDrawColor(214, 217, 213);
          doc.line(M, y + lh, M + W, y + lh);
          y += lh + 1;
        };
        if (y + lh * 4 > BASE) {
          doc.addPage();
          y = M;
        }
        cab();
        const funcs = [...(d.funcoes || [])].sort((a, c) => {
          const vc = expMedir(d, ks[0] ?? 0, exp.ano, c.cod, exp.medida, exp.etapa);
          const va = expMedir(d, ks[0] ?? 0, exp.ano, a.cod, exp.medida, exp.etapa);
          if (vc === null && va === null) return 0;
          if (vc === null) return 1;
          if (va === null) return -1;
          return vc - va;
        });
        for (const f of funcs) {
          if (y + lh > BASE) {
            doc.addPage();
            y = M;
            cab();
          }
          doc.setFont("helvetica", "normal");
          doc.setFontSize(7.5);
          doc.setTextColor(28, 30, 33);
          doc.text(pdfTexto(`${f.cod} ${f.nome}`), M, y + 3);
          ks.forEach((k, j) =>
            doc.text(
              pdfTexto(expFmt(expMedir(d, k, exp.ano, f.cod, exp.medida, exp.etapa), exp.medida)),
              M + c0 + cw * (j + 1) - 1,
              y + 3,
              { align: "right" },
            ),
          );
          y += lh;
        }
        y += 4;
        texto(`Evolução: ${expNome(d, exp.sel)}`, { tam: 10, negrito: true, entre: 1 });
        if (ks.length) {
          const f = expFigura(g, SER, estado, exp);
          const hFig = typeof f.layout.height === "number" ? f.layout.height : 320;
          const lay: Partial<Layout> = {
            ...f.layout,
            paper_bgcolor: "#ffffff",
            plot_bgcolor: "#ffffff",
            width: 1000,
            margin: { t: 24, b: 16, l: 16, r: 16 },
          };
          const img = await Plotly.toImage({ data: f.data, layout: lay }, { format: "jpeg", width: 1000, height: hFig, scale: 1.6 });
          const alt = (W * hFig) / 1000;
          if (y + alt > BASE) {
            doc.addPage();
            y = M;
          }
          doc.addImage(img, "JPEG", M, y, W, alt, undefined, "FAST");
          y += alt + 3;
        }

        if (DESCRICOES[d.titulo]) texto(DESCRICOES[d.titulo], { tam: 9 });
        if (d.nota) texto(d.nota, { tam: 8.5, cor: [105, 112, 122] });
        texto(`Fonte prevista: ${d.fonte} · dados fictícios (protótipo)`, { tam: 8.5, cor: [70, 75, 82], entre: 7 });
        continue;
      }

      const f = figuraExportacao(g, SER, estado, false);
      const fora = foraDoPeriodo(g, estado, ANOS);
      const vazio = fora || figura(g, SER, estado).vazio;
      const img = vazio
        ? null
        : await Plotly.toImage({ data: f.data, layout: f.layout }, { format: "jpeg", width: f.largura, height: f.altura, scale: 1.6 });
      const larg = g.tipo === "mapa" ? W * 0.76 : g.tipo === "rosca" ? W * 0.5 : W;
      const alt = vazio ? 0 : (larg * f.altura) / f.largura;
      const precisa =
        altura(d.titulo, 11.5) + (d.sub ? altura(d.sub, 8.5) : 0) + alt + 4 + altura(DESCRICOES[d.titulo] || "", 9);
      if (y + Math.min(precisa, BASE - M) > BASE) {
        doc.addPage();
        y = M;
      }
      texto(d.titulo, { tam: 11.5, negrito: true, entre: 0.5 });
      if (d.sub) texto(d.sub, { tam: 8.5, cor: [105, 112, 122], entre: 2 });
      if (img) {
        if (y + alt > BASE) {
          doc.addPage();
          y = M;
        }
        doc.addImage(img, "JPEG", M, y, larg, alt, undefined, "FAST");
        y += alt + 3;
      } else {
        texto(
          fora ? avisoFora(g, estado) : "Nenhuma das comparações selecionadas tem dado neste gráfico.",
          { tam: 9, cor: [105, 112, 122] },
        );
      }
      if (DESCRICOES[d.titulo]) texto(DESCRICOES[d.titulo], { tam: 9 });
      if (d.nota) texto(d.nota, { tam: 8.5, cor: [105, 112, 122] });
      texto(
        `${d.real ? "Fonte" : "Fonte prevista"}: ${d.fonte} · ${d.real ? "dados reais" : "dados fictícios (protótipo)"}`,
        { tam: 8.5, cor: [70, 75, 82], entre: 7 },
      );
    }
  }

  const paginas = doc.getNumberOfPages();
  for (let p = 1; p <= paginas; p++) {
    doc.setPage(p);
    doc.setFont("helvetica", "normal");
    doc.setFontSize(8);
    doc.setTextColor(105, 112, 122);
    doc.text(pdfTexto(`Observatório da CFEM · Dimensão ${dim.titulo}`), M, 291);
    doc.text(`${p} / ${paginas}`, M + W, 291, { align: "right" });
  }
  doc.save(`observatorio-cfem_dimensao-${dim.id}.pdf`);
}
