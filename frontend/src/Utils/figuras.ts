import Plotly from "plotly.js-dist-min";
import type { Config, Data, Layout } from "plotly.js";
import type { DadosGrafico, FuncaoDespesa, Grafico, Secao, SerieDef } from "../Types/dimensao";
import { nomeMesCurto } from "./textoLeitor";

export const PALETA = ["#0f8a72", "#b88400", "#c0407a", "#3d6fb0", "#8a6d4b", "#7c914b", "#8a8f96"];
export const FONTE = "'Public Sans', system-ui, sans-serif";

export const esc = (s: unknown): string =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] ?? c),
  );

export const ehAno = (x: unknown): boolean => /^\d{4}$/.test(String(x));
export const nd = (v: unknown): v is null | undefined =>
  v === null || v === undefined || Number.isNaN(v);

export const semAcento = (t: unknown): string =>
  String(t ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

export const slug = (t: unknown): string =>
  semAcento(t)
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 70);

export interface EstadoFiltros {
  tema: string;
  ativos: boolean[];
  de: number;
  ate: number;
}

export function anoUnico(g: Grafico): number | null {
  if (g.tipo === "linhas") return null;
  if (g.tipo === "composicao" && (g.dados.linhas || []).every((l) => ehAno(l.nome))) return null;
  if (g.dados.ano && ehAno(g.dados.ano)) return Number(g.dados.ano);
  const m = String(g.dados.titulo).match(/\b(19|20)\d{2}\b/g);
  return m && m.length === 1 ? Number(m[0]) : null;
}

export function anosDaDimensao(secoes: Secao[]): number[] {
  const a = new Set<number>();
  secoes.forEach((s) =>
    s.graficos.forEach((g) => {
      const u = anoUnico(g);
      if (u) a.add(u);
    }),
  );
  secoes.forEach((s) =>
    s.graficos.forEach(({ tipo, dados: d }) => {
      if (tipo === "linhas") (d.rotulos || []).forEach((r) => ehAno(r) && a.add(Number(r)));
      if (tipo === "composicao" && (d.linhas || []).every((l) => ehAno(l.nome))) {
        (d.linhas || []).forEach((l) => a.add(Number(l.nome)));
      }
    }),
  );
  return [...a].sort((x, y) => x - y);
}

export function foraDoPeriodo(g: Grafico, estado: EstadoFiltros, anos: number[]): boolean {
  const a = anoUnico(g);
  return a !== null && anos.length > 0 && (a < estado.de || a > estado.ate);
}

export function avisoFora(g: Grafico, estado: EstadoFiltros): string {
  return `Este gráfico é de ${anoUnico(g)}, fora do período escolhido (${estado.de} a ${estado.ate}).`;
}

export function filtrar(
  tipo: Grafico["tipo"],
  d: DadosGrafico,
  SER: SerieDef[],
  estado: EstadoFiltros,
): DadosGrafico {
  const ok = (nome: string): boolean => {
    const k = SER.findIndex((s) => s[0] === nome);
    return k < 0 || estado.ativos[k];
  };

  const n: DadosGrafico = { ...d };
  if (tipo === "linhas") {
    const rotulos = d.rotulos || [];
    const dentro = rotulos
      .map((_, i) => i)
      .filter((i) => !ehAno(rotulos[i]) || (Number(rotulos[i]) >= estado.de && Number(rotulos[i]) <= estado.ate));
    const usar = dentro.length >= 2 ? dentro : rotulos.map((_, i) => i);
    n.rotulos = usar.map((i) => rotulos[i]);
    n.series = (d.series || [])
      .filter((s) => ok(s.grupo || s.nome))
      .map((s) => ({
        ...s,
        valores: usar.map((i) => s.valores[i]),
        provisorios: s.provisorios ? usar.map((i) => s.provisorios![i]) : undefined,
        mesesReferencia: s.mesesReferencia ? usar.map((i) => s.mesesReferencia![i]) : undefined,
      }));
  } else if (d.series) {
    n.series = d.series.filter((s) => ok(s.grupo || s.nome));
  }
  if (d.itens) n.itens = d.itens.filter((i) => ok(i.grupo || i.nome));
  if (d.linhas) {
    n.linhas = d.linhas.filter((r) => ok(r.grupo || r.nome));
    if (n.linhas.length && n.linhas.every((r) => ehAno(r.nome))) {
      n.linhas = n.linhas.filter((r) => Number(r.nome) >= estado.de && Number(r.nome) <= estado.ate);
    }
  }
  if (d.pontos) n.pontos = d.pontos.filter((p) => !p.destaque || ok(p.rotulo));
  return n;
}

/**
 * Retorna os rótulos de períodos provisórios efetivamente visíveis no recorte filtrado (F23).
 * Nunca inclui pontos fora do recorte de período ou de séries ocultas.
 */
export function periodosProvisoriosVisiveis(
  g: Grafico,
  SER: SerieDef[],
  estado: EstadoFiltros,
): string[] {
  if (!g.dados.real || g.tipo === "explorador") return [];
  const d = filtrar(g.tipo, g.dados, SER, estado);
  const encontrados = new Map<string, number | null>();

  if (d.series && d.rotulos) {
    for (const s of d.series) {
      if (!s.provisorios?.some(Boolean)) continue;
      for (let i = 0; i < d.rotulos.length; i++) {
        if (s.provisorios[i] && !nd(s.valores[i])) {
          const rot = d.rotulos[i];
          const mes = s.mesesReferencia?.[i] ?? null;
          const atual = encontrados.get(rot) ?? null;
          if (!encontrados.has(rot) || (mes !== null && (atual === null || mes > atual))) {
            encontrados.set(rot, mes);
          }
        }
      }
    }
  }

  if (d.itens) {
    const anoItem = d.ano || "atual";
    for (const it of d.itens) {
      if (it.provisorio && !nd(it.valor)) {
        encontrados.set(anoItem, it.mesReferencia ?? null);
      }
    }
  }

  return [...encontrados.entries()].map(([rot, mes]) =>
    mes !== null ? `${rot} (até ${nomeMesCurto(mes)})` : rot,
  );
}

export function formatador(d: Pick<DadosGrafico, "casas" | "prefixo" | "unidade">, casas = d.casas ?? 0) {
  const nf = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  return (v: number | null | undefined): string =>
    nd(v) ? "sem dado" : d.prefixo ? `${d.unidade || ""}${nf.format(v)}` : `${nf.format(v)}${d.unidade || ""}`;
}

export const eixoValor = (d: DadosGrafico) => ({
  tickprefix: d.prefixo ? d.unidade || "" : "",
  ticksuffix: d.prefixo ? "" : d.unidade || "",
  tickformat: ",~r",
  rangemode: "tozero" as const,
});

function juntarObjetos(a: Record<string, unknown>, c: Record<string, unknown>): Record<string, unknown> {
  for (const [k, v] of Object.entries(c)) {
    a[k] =
      v && typeof v === "object" && !Array.isArray(v) && a[k] && typeof a[k] === "object"
        ? juntarObjetos({ ...(a[k] as Record<string, unknown>) }, v as Record<string, unknown>)
        : v;
  }
  return a;
}

export function baseLayout(extra: Record<string, unknown> = {}): Partial<Layout> {
  const eixo = {
    gridcolor: "#e8eae6",
    linecolor: "#d6d9d5",
    zeroline: false,
    tickfont: { color: "#69707a", size: 11.5 },
    automargin: true,
  };
  const b: Record<string, unknown> = {
    font: { family: FONTE, size: 12.5, color: "#464b52" },
    separators: ",.",
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    margin: { l: 8, r: 16, t: 8, b: 8 },
    height: 340,
    bargap: 0.25,
    bargroupgap: 0.06,
    hoverlabel: { bgcolor: "#ffffff", bordercolor: "#d6d9d5", font: { family: FONTE, color: "#1c1e21", size: 12.5 } },
    legend: { orientation: "h", x: 0, y: 1.02, yanchor: "bottom", font: { color: "#464b52", size: 12 } },
    xaxis: { ...eixo },
    yaxis: { ...eixo },
  };
  return juntarObjetos(b, extra) as Partial<Layout>;
}

function quebrar(t: string, max = 16): string {
  const l: string[] = [];
  String(t)
    .split(" ")
    .forEach((p) => {
      if (l.length && (l[l.length - 1] + " " + p).length <= max) l[l.length - 1] += " " + p;
      else l.push(p);
    });
  return l.join("<br>");
}

function figLinhas(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const fmt = formatador(d);
  const rotulos = d.rotulos || [];
  const x = rotulos.map((r) => (ehAno(r) ? Number(r) : r));
  const data: Data[] = [];
  let legendaProvisorioCriada = false;

  for (const s of (d.series || []).filter((sr) => sr.valores.some((v) => !nd(v)))) {
    const temProv = Boolean(s.provisorios?.some((p, idx) => p && !nd(s.valores[idx])));

    if (!temProv) {
      data.push({
        type: "scatter",
        mode: "lines+markers",
        name: s.nome,
        x,
        y: s.valores,
        connectgaps: d.conectarLacunas ?? true,
        line: { color: s.cor, width: s.tracejado ? 2 : 2.6, dash: s.tracejado ? "dash" : "solid" },
        marker: { size: x.length > 20 ? 4 : 6, color: s.cor },
        customdata: s.valores.map(fmt),
        hovertemplate: `${esc(s.nome)}<br>%{x}: <b>%{customdata}</b><extra></extra>`,
      });
      continue;
    }

    const provFlags = s.provisorios!;
    const yConsolidado = s.valores.map((v, idx) => (provFlags[idx] ? null : v));
    data.push({
      type: "scatter",
      mode: "lines+markers",
      name: s.nome,
      x,
      y: yConsolidado,
      connectgaps: d.conectarLacunas ?? true,
      line: { color: s.cor, width: s.tracejado ? 2 : 2.6, dash: s.tracejado ? "dash" : "solid" },
      marker: { size: x.length > 20 ? 4 : 6, color: s.cor },
      customdata: yConsolidado.map(fmt),
      hovertemplate: `${esc(s.nome)}<br>%{x}: <b>%{customdata}</b><extra></extra>`,
    });

    // Conecta visualmente do último consolidado até os pontos provisórios (F23)
    const yProv = s.valores.map((v, idx) => {
      if (provFlags[idx]) return v;
      const proxProv = idx + 1 < provFlags.length && provFlags[idx + 1] && !nd(s.valores[idx + 1]);
      return proxProv ? v : null;
    });
    const customProv = s.valores.map((v, idx) => {
      if (!provFlags[idx]) return null;
      const f = fmt(v);
      const mes = s.mesesReferencia?.[idx] ?? null;
      return mes !== null ? `${f} (provisório · até ${nomeMesCurto(mes)}/${rotulos[idx]})` : `${f} (provisório)`;
    });

    data.push({
      type: "scatter",
      mode: "lines",
      legendgroup: "provisorio",
      showlegend: false,
      x,
      y: yProv,
      connectgaps: false,
      line: { color: s.cor, width: 2.2, dash: "dot" },
      hoverinfo: "skip",
    }, {
      type: "scatter",
      mode: "markers",
      name: "Provisório",
      legendgroup: "provisorio",
      showlegend: !legendaProvisorioCriada,
      x,
      y: s.valores.map((v, idx) => (provFlags[idx] ? v : null)),
      marker: {
        size: x.length > 20 ? 6 : 8,
        color: "#ffffff",
        symbol: "circle",
        line: { color: s.cor, width: 2.2 },
      },
      customdata: customProv,
      hovertemplate: `${esc(s.nome)}<br>%{x}: <b>%{customdata}</b><extra></extra>`,
    });
    legendaProvisorioCriada = true;
  }

  return {
    data,
    layout: baseLayout({
      height: d.altura || 340,
      xaxis: ehAno(rotulos[0]) ? { tickformat: "d" } : { type: "category" },
      yaxis: { ...eixoValor(d), rangemode: d.yMin !== undefined ? "normal" : "tozero" },
      hovermode: "closest",
    }),
  };
}

function figBarras(d: DadosGrafico, largura: number): { data: Data[]; layout: Partial<Layout> } {
  const fmt = formatador(d);
  const cats = d.categorias || [];
  const series = d.series || [];
  const n = cats.length * series.length;
  const rotulos = n <= (largura < 420 ? 4 : 10);
  const data: Data[] = series.map((s) => ({
    type: "bar",
    name: s.nome,
    x: cats.map((c) => quebrar(c)),
    y: s.valores,
    marker: { color: s.cor },
    text: rotulos ? s.valores.map((v) => (nd(v) ? "" : fmt(v))) : undefined,
    textposition: "outside",
    cliponaxis: false,
    textfont: { size: 11, color: "#464b52" },
    customdata: s.valores.map(fmt),
    hovertemplate: `${esc(s.nome)}<br>%{x}: <b>%{customdata}</b><extra></extra>`,
  }));
  return {
    data,
    layout: baseLayout({
      barmode: "group",
      xaxis: { type: "category", tickangle: 0 },
      yaxis: eixoValor(d),
    }),
  };
}

function figBarrasH(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const fmt = formatador(d);
  const itens = [...(d.itens || [])].reverse();
  const data: Data[] = [
    {
      type: "bar",
      orientation: "h",
      y: itens.map((i) => i.nome),
      x: itens.map((i) => (nd(i.valor) ? 0 : (i.valor as number))),
      marker: { color: itens.map((i) => i.cor) },
      text: itens.map((i) => fmt(i.valor)),
      textposition: "outside",
      cliponaxis: false,
      textfont: { size: 11.5, color: "#1c1e21" },
      customdata: itens.map((i) => fmt(i.valor)),
      hovertemplate: "%{y}: <b>%{customdata}</b><extra></extra>",
    },
  ];
  return {
    data,
    layout: baseLayout({
      height: 60 + 40 * itens.length,
      showlegend: false,
      margin: { r: 80 },
      xaxis: { ...eixoValor(d), showticklabels: false, showgrid: false },
      yaxis: { type: "category" },
    }),
  };
}

function figComposicao(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const cores = d.cores || PALETA;
  const nf = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
  const cats = d.categorias || [];
  const linhas = [...(d.linhas || [])].reverse().map((r) => {
    const soma = r.partes.reduce<number>((a, b) => a + (b || 0), 0) || 1;
    return { nome: r.nome, p: r.partes.map((v) => ((v || 0) / soma) * 100) };
  });
  const data: Data[] = cats.map((cat, k) => ({
    type: "bar",
    orientation: "h",
    name: cat,
    y: linhas.map((r) => r.nome),
    x: linhas.map((r) => r.p[k]),
    marker: { color: cores[k % cores.length], line: { color: "#ffffff", width: 1 } },
    text: linhas.map((r) => (r.p[k] >= 7 ? `${nf.format(r.p[k])}%` : "")),
    textposition: "inside",
    insidetextanchor: "middle",
    textfont: { color: "#ffffff", size: 11 },
    customdata: linhas.map((r) => `${nf.format(r.p[k])}%`),
    hovertemplate: `%{y} · ${esc(cat)}: <b>%{customdata}</b><extra></extra>`,
  }));
  return {
    data,
    layout: baseLayout({
      barmode: "stack",
      height: 90 + 34 * linhas.length,
      bargap: 0.3,
      legend: { traceorder: "normal" },
      xaxis: { range: [0, 100.5], ticksuffix: "%", dtick: 25 },
      yaxis: { type: "category" },
    }),
  };
}

function figDispersao(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const eixoX = d.eixoX || { titulo: "", casas: 0 };
  const eixoY = d.eixoY || { titulo: "", casas: 0 };
  const pontos = d.pontos || [];
  const fx = formatador({ casas: eixoX.casas ?? 0 });
  const fy = formatador({ casas: eixoY.casas ?? 0 });
  const outros = pontos.filter((p) => !p.destaque);
  const dest = pontos.filter((p) => p.destaque);
  const med = (a: number[]) => {
    const s = [...a].sort((x, y) => x - y);
    return s[Math.floor(s.length / 2)];
  };
  const q = d.quadrantes;
  const qx = q && q.x !== undefined ? q.x : med(pontos.map((p) => p.x));
  const qy = q && q.y !== undefined ? q.y : med(pontos.map((p) => p.y));
  const nomeOutros = (d.legenda || []).find((l) => l.nome !== "Parauapebas" && l.nome !== "Canaã dos Carajás");
  const data: Data[] = [
    {
      type: "scatter",
      mode: "markers",
      name: nomeOutros ? nomeOutros.nome : "Outros municípios",
      x: outros.map((p) => p.x),
      y: outros.map((p) => p.y),
      marker: { size: 8, color: outros[0] ? outros[0].cor : "#a3a29c", opacity: 0.75, line: { color: "#ffffff", width: 1 } },
      text: outros.map((p) => p.rotulo),
      customdata: outros.map((p) => [fx(p.x), fy(p.y)]),
      hovertemplate: `%{text}<br>${esc(eixoX.titulo)}: <b>%{customdata[0]}</b><br>${esc(eixoY.titulo)}: <b>%{customdata[1]}</b><extra></extra>`,
    },
    ...dest.map(
      (p): Data => ({
        type: "scatter",
        mode: "text+markers",
        name: p.rotulo,
        x: [p.x],
        y: [p.y],
        text: [p.rotulo],
        textposition: "middle right",
        textfont: { size: 12, color: "#1c1e21" },
        marker: { size: 14, color: p.cor, line: { color: "#ffffff", width: 2 } },
        cliponaxis: false,
        customdata: [[fx(p.x), fy(p.y)]],
        hovertemplate: `<b>%{text}</b><br>${esc(eixoX.titulo)}: <b>%{customdata[0]}</b><br>${esc(eixoY.titulo)}: <b>%{customdata[1]}</b><extra></extra>`,
      }),
    ),
  ];
  const linha = { type: "line", line: { color: "#8a8f96", width: 1.5, dash: "dash" } };
  const canto = (texto: string, x: number, y: number, xa: string, ya: string) => ({
    text: esc(texto),
    xref: "paper",
    yref: "paper",
    x,
    y,
    xanchor: xa,
    yanchor: ya,
    showarrow: false,
    font: { size: 11, color: "#69707a" },
  });
  const layout = baseLayout({
    height: 420,
    showlegend: true,
    hovermode: "closest",
    xaxis: { title: { text: esc(eixoX.titulo), font: { size: 12, color: "#464b52" } }, tickformat: ",~r" },
    yaxis: { title: { text: esc(eixoY.titulo), font: { size: 12, color: "#464b52" } }, tickformat: ",~r" },
    shapes: q
      ? [
          { ...linha, xref: "x", yref: "paper", x0: qx, x1: qx, y0: 0, y1: 1 },
          { ...linha, xref: "paper", yref: "y", x0: 0, x1: 1, y0: qy, y1: qy },
        ]
      : [],
    annotations: q
      ? [
          canto(q.supEsq, 0.01, 0.99, "left", "top"),
          canto(q.supDir, 0.99, 0.99, "right", "top"),
          canto(q.infEsq, 0.01, 0.01, "left", "bottom"),
          canto(q.infDir, 0.99, 0.01, "right", "bottom"),
        ]
      : [],
  });
  return { data, layout };
}

function figPiramide(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const nf = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const faixas = [...(d.faixas || [])].reverse();
  const h = [...(d.homens || [])].reverse();
  const m = [...(d.mulheres || [])].reverse();
  const max = Math.ceil(Math.max(...h, ...m) / 2) * 2;
  const ticks: number[] = [];
  for (let v = -max; v <= max; v += max / 2) ticks.push(v);
  const data: Data[] = [
    {
      type: "bar",
      orientation: "h",
      name: "Homens",
      y: faixas,
      x: h.map((v) => -v),
      marker: { color: "#3d6fb0" },
      customdata: h.map((v) => `${nf.format(v)}%`),
      hovertemplate: "Homens, %{y}: <b>%{customdata}</b><extra></extra>",
    },
    {
      type: "bar",
      orientation: "h",
      name: "Mulheres",
      y: faixas,
      x: m,
      marker: { color: "#c0407a" },
      customdata: m.map((v) => `${nf.format(v)}%`),
      hovertemplate: "Mulheres, %{y}: <b>%{customdata}</b><extra></extra>",
    },
  ];
  return {
    data,
    layout: baseLayout({
      barmode: "relative",
      bargap: 0.12,
      height: 380,
      yaxis: { type: "category" },
      xaxis: {
        tickvals: ticks,
        ticktext: ticks.map((v) => `${nf.format(Math.abs(v))}%`),
        range: [-max * 1.05, max * 1.05],
      },
    }),
  };
}

function figRosca(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const nf = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
  const np = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const classes = d.classes || [];
  const total = classes.reduce((a, c) => a + c.ha, 0);
  const pct = classes.map((c) => (c.ha / total) * 100);
  const data: Data[] = [
    {
      type: "pie",
      hole: 0.58,
      sort: false,
      direction: "clockwise",
      rotation: 0,
      labels: classes.map((c, k) => `<b>${nf.format(c.ha)} ha</b> (${np.format(pct[k])}%)<br>${esc(c.nome)}`),
      values: classes.map((c) => c.ha),
      marker: { colors: classes.map((c) => c.cor), line: { color: "#ffffff", width: 2 } },
      textinfo: "none",
      customdata: classes.map((c, k) => [c.nome, nf.format(c.ha), np.format(pct[k])]),
      hovertemplate: "%{customdata[0]}<br><b>%{customdata[1]} ha</b> (%{customdata[2]}%)<extra></extra>",
    } as Data,
  ];
  return {
    data,
    layout: baseLayout({
      height: 470,
      margin: { t: 8, b: 8, l: 8, r: 8 },
      showlegend: true,
      legend: { orientation: "v", x: 0, y: -0.02, yanchor: "top", font: { size: 11.5 }, traceorder: "normal" },
      annotations: [{ text: `<b>${esc(d.ano)}</b>`, showarrow: false, font: { size: 20, color: "#1c1e21" }, x: 0.5, y: 0.5, xref: "paper", yref: "paper" }],
      grid: undefined,
    }),
  };
}

export function figMapa(d: DadosGrafico): { data: Data[]; layout: Partial<Layout> } {
  const C = 40;
  const L = 24;
  const CHAVES = ["floresta", "pastagem", "agricultura", "mineracao", "urbano", "agua"] as const;
  const CORES: Record<string, string> = {
    floresta: "#2f7d4f",
    pastagem: "#e3c66b",
    agricultura: "#d9a35f",
    mineracao: "#8a6d4b",
    urbano: "#c0407a",
    agua: "#3d6fb0",
  };
  const NOMES: Record<string, string> = {
    floresta: "Floresta",
    pastagem: "Pastagem",
    agricultura: "Agricultura",
    mineracao: "Mineração",
    urbano: "Área urbana",
    agua: "Água",
  };
  const rnd = (s: number) => {
    const x = Math.sin(s * 12.9898 + (d.semente || 1) * 78.233) * 43758.5453;
    return x - Math.floor(x);
  };
  const classe: string[] = [];
  const livres: Array<{ i: number; chave: number; agri: boolean }> = [];
  for (let y = 0; y < L; y++) {
    for (let x = 0; x < C; x++) {
      const i = y * C + x;
      if (Math.abs(y - (12 + 4 * Math.sin(x * 0.25))) < 0.7) {
        classe[i] = "agua";
        continue;
      }
      if (d.mineracao && Math.hypot(x - 28, (y - 7) * 1.2) < 3.2) {
        classe[i] = "mineracao";
        continue;
      }
      if (Math.hypot(x - 13, (y - 16) * 1.2) < (d.urbano || 0)) {
        classe[i] = "urbano";
        continue;
      }
      const corredor = Math.abs(y - (0.35 * x + 6)) + Math.abs(x - 14) * 0.15;
      livres.push({ i, chave: corredor + rnd(i) * 6, agri: rnd(i + 999) > 0.78 });
    }
  }
  livres.sort((a, b) => a.chave - b.chave);
  const desmatado = Math.round(livres.length * (1 - (d.floresta ?? 0)));
  livres.forEach((c, k) => {
    classe[c.i] = k < desmatado ? (c.agri ? "agricultura" : "pastagem") : "floresta";
  });
  const cont: Record<string, number> = {};
  classe.forEach((c) => {
    cont[c] = (cont[c] || 0) + 1;
  });
  const z: number[][] = [];
  const txt: string[][] = [];
  for (let y = 0; y < L; y++) {
    z.push([]);
    txt.push([]);
    for (let x = 0; x < C; x++) {
      const c = classe[y * C + x];
      z[y].push(CHAVES.indexOf(c as (typeof CHAVES)[number]) + 0.5);
      txt[y].push(NOMES[c]);
    }
  }
  const escala: Array<[number, string]> = [];
  CHAVES.forEach((k, i) => {
    escala.push([i / 6, CORES[k]], [(i + 1) / 6, CORES[k]]);
  });
  const nf = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
  const presentes = CHAVES.filter((k) => cont[k]);
  d._legenda = presentes.map((k) => ({ nome: NOMES[k], pct: (cont[k] / classe.length) * 100 }));
  const data: Data[] = [
    {
      type: "heatmap",
      z,
      text: txt,
      zmin: 0,
      zmax: 6,
      colorscale: escala,
      showscale: false,
      xgap: 1,
      ygap: 1,
      hovertemplate: "%{text}<extra></extra>",
    } as unknown as Data,
    ...presentes.map(
      (k): Data => ({
        type: "scatter",
        mode: "markers",
        x: [null],
        y: [null],
        name: `${NOMES[k]} ${nf.format((cont[k] / classe.length) * 100)}%`,
        marker: { size: 11, symbol: "square", color: CORES[k] },
        hoverinfo: "skip",
      }),
    ),
  ];
  return {
    data,
    layout: baseLayout({
      height: 360,
      legend: { y: -0.02, yanchor: "top" },
      xaxis: { visible: false, showgrid: false },
      yaxis: { visible: false, autorange: "reversed", scaleanchor: "x", showgrid: false },
    }),
  };
}

export function figura(
  g: Grafico,
  SER: SerieDef[],
  estado: EstadoFiltros,
  largura = 600,
): { data: Data[]; layout: Partial<Layout>; dados: DadosGrafico; vazio: boolean } {
  const d = filtrar(g.tipo, g.dados, SER, estado);
  const f =
    g.tipo === "linhas"
      ? figLinhas(d)
      : g.tipo === "barras"
        ? figBarras(d, largura)
        : g.tipo === "barrasH"
          ? figBarrasH(d)
          : g.tipo === "composicao"
            ? figComposicao(d)
            : g.tipo === "dispersao"
              ? figDispersao(d)
              : g.tipo === "piramide"
                ? figPiramide(d)
                : g.tipo === "mapa"
                  ? figMapa(d)
                  : figRosca(d);

  const vazio =
    !f.data.length ||
    (g.tipo === "barrasH" && !(d.itens || []).length) ||
    (g.tipo === "composicao" && !(d.linhas || []).length) ||
    (g.tipo === "barras" && !(d.series || []).length);
  return { ...f, dados: d, vazio };
}

export function figuraExportacao(
  g: Grafico,
  SER: SerieDef[],
  estado: EstadoFiltros,
  comTexto: boolean,
): { data: Data[]; layout: Partial<Layout>; largura: number; altura: number } {
  const f = figura(g, SER, estado, 1000);
  const lay = JSON.parse(JSON.stringify(f.layout)) as Partial<Layout> & Record<string, unknown>;
  lay.paper_bgcolor = "#ffffff";
  lay.plot_bgcolor = "#ffffff";
  lay.width = g.tipo === "mapa" ? 760 : g.tipo === "rosca" ? 560 : 1000;
  let h = (typeof lay.height === "number" ? lay.height : 340);
  if (comTexto) {
    lay.title = {
      text: `<b>${esc(g.dados.titulo)}</b>${g.dados.sub ? `<br><span style="font-size:12px;color:#69707a">${esc(g.dados.sub)}</span>` : ""}`,
      xref: "container",
      x: 0,
      xanchor: "left",
      yref: "container",
      y: 1,
      yanchor: "top",
      pad: { t: 18, l: 16 },
      font: { size: 16, color: "#1c1e21" },
    };
    lay.margin = { ...((lay.margin as Record<string, unknown>) || {}), t: 90, b: 56, l: 16 };
    lay.legend = { ...((lay.legend as Record<string, unknown>) || {}), y: 1.02, yanchor: "bottom" };
    lay.annotations = [
      ...((lay.annotations as Array<Record<string, unknown>>) || []),
      {
        xref: "paper",
        yref: "paper",
        x: 0,
        y: 0,
        yshift: -40,
        xanchor: "left",
        yanchor: "top",
        showarrow: false,
        align: "left",
        text: `${g.dados.real ? "Fonte" : "Fonte prevista"}: ${esc(g.dados.fonte)} · ${g.dados.real ? "dados reais" : "dados fictícios (protótipo)"} · Observatório da CFEM`,
        font: { size: 11, color: "#69707a" },
      },
    ];
    h += 140;
  } else {
    lay.margin = { ...((lay.margin as Record<string, unknown>) || {}), t: 24, b: 16, l: 16 };
  }
  lay.height = h;
  return { data: f.data, layout: lay, largura: lay.width as number, altura: h };
}

export function configPlotly(dimensaoId: string, titulo: string): Partial<Config> {
  return {
    displaylogo: false,
    responsive: true,
    locale: "pt-BR",
    modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
    toImageButtonOptions: {
      format: "png",
      scale: 3,
      filename: `observatorio-cfem_${dimensaoId}_${slug(titulo)}`,
    },
  };
}

let localeOk = false;
export function registrarLocale(): void {
  if (localeOk) return;
  const P = Plotly as unknown as {
    register?: (mod: Record<string, unknown>) => void;
  };
  if (typeof P.register === "function") {
    P.register({
      moduleType: "locale",
      name: "pt-BR",
      format: { decimal: ",", thousands: "." },
      dictionary: {
        "Download plot as a png": "Baixar como PNG",
        "Zoom in": "Aproximar",
        "Zoom out": "Afastar",
        "Reset axes": "Restaurar eixos",
        Pan: "Mover",
        Zoom: "Zoom",
        Autoscale: "Ajustar",
      },
    });
  }
  localeOk = true;
}

// ============================================================================ helpers do explorador da despesa
export type EtapaExp = "empenhada" | "liquidada" | "paga";
export type MedidaExp = "pc" | "total" | "pct";

export interface EstadoExplorador {
  etapa: EtapaExp;
  medida: MedidaExp;
  ano: number;
  busca: string;
  abertos: Set<string>;
  sel: string;
  ordem: { k: number; desc: boolean };
  todas: boolean;
}

export const ETAPAS: Array<[EtapaExp, string]> = [
  ["empenhada", "Empenhada"],
  ["liquidada", "Liquidada"],
  ["paga", "Paga"],
];

export const MEDIDAS: Array<[MedidaExp, string]> = [
  ["pc", "R$ por habitante"],
  ["total", "R$ total (milhões)"],
  ["pct", "% da despesa total"],
];

export const ATALHOS: Record<string, [string, string]> = {
  "12": ["/dimensao-social?tema=educacao", "Ver IDEB e distorção idade-série"],
  "10": ["/dimensao-social?tema=saude", "Ver indicadores de saúde"],
  "08": ["/dimensao-social?tema=pobreza", "Ver pobreza e CadÚnico"],
  "06": ["/dimensao-social?tema=seguranca", "Ver indicadores de violência"],
  "17": ["/dimensao-ambiental?tema=saneamento", "Ver acesso a água e esgoto"],
  "18": ["/dimensao-ambiental?tema=uso", "Ver cobertura da terra"],
  "15": ["/dimensao-social?tema=moradia", "Ver infraestrutura dos domicílios"],
  "16": ["/dimensao-social?tema=moradia", "Ver moradia e infraestrutura"],
  "20": ["/dimensao-economica?tema=crescimento", "Ver dinâmica econômica"],
};

export const ativosK = (SER: SerieDef[], ativos: boolean[]): number[] =>
  SER.map((_, k) => k).filter((k) => ativos[k]);

/** O pacote SICONFI do explorador traz só Parauapebas e Canaã (RN-MOD-10). */
export const ativosDisponiveisExplorador = (d: DadosGrafico, ativos: boolean[]): boolean[] =>
  d.valorTotalReais ? ativos.map((ativo, k) => ativo && k < 2) : ativos;

export const expFuncao = (d: DadosGrafico, cod: string): FuncaoDespesa | undefined =>
  (d.funcoes || []).find((f) => f.cod === cod || f.subs.some((s) => s.cod === cod));

export function expNome(d: DadosGrafico, cod: string): string {
  const f = expFuncao(d, cod);
  if (!f) return cod;
  if (f.cod === cod) return `${f.cod} ${f.nome}`;
  const s = f.subs.find((x) => x.cod === cod);
  return `${f.nome} › ${s?.cod ?? cod} ${s?.nome ?? ""}`;
}

export function expMedir(
  d: DadosGrafico,
  k: number,
  ano: number,
  cod: string,
  medida: MedidaExp,
  etapa: EtapaExp,
): number | null {
  if (d.valorTotalReais) {
    const reais = d.valorTotalReais(k, ano, cod, etapa);
    if (reais === null || medida === "pc") return null;
    if (medida === "total") return reais / 1e6;
    if (medida === "pct") {
      const total = d.valorTotalReais(k, ano, "total", etapa);
      return total !== null && total > 0 ? (reais / total) * 100 : null;
    }
    return null;
  }
  const valorFn = d.valor!;
  const pc = valorFn(k, ano, cod, etapa);
  if (medida === "pc") return pc;
  if (medida === "total") {
    const anos = d.anos || [];
    const t = anos.indexOf(ano);
    const p = (d.pop || [])[k];
    return (pc * (p[0] + ((p[1] - p[0]) * t) / (anos.length - 1)) * 1000) / 1e6;
  }
  const soma = (d.funcoes || []).reduce((a, f) => a + valorFn(k, ano, f.cod, etapa), 0);
  return (pc / soma) * 100;
}

export function expFmt(v: number | null | undefined, medida: MedidaExp): string {
  if (nd(v)) return "–";
  const n = (c: number) => new Intl.NumberFormat("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
  return medida === "pc" ? `R$ ${n(0).format(v)}` : medida === "total" ? `R$ ${n(v < 10 ? 2 : 1).format(v)} mi` : `${n(1).format(v)}%`;
}

export function expLinhas(d: DadosGrafico, SER: SerieDef[], ativos: boolean[], exp: EstadoExplorador) {
  const b = semAcento(exp.busca.trim());
  const ks = ativosK(SER, ativos);
  const kOrd = exp.ordem.k === -1 ? -1 : ks.includes(exp.ordem.k) ? exp.ordem.k : ks[0];
  const val = (cod: string): number | null =>
    kOrd === undefined || kOrd === -1 ? null : expMedir(d, kOrd, exp.ano, cod, exp.medida, exp.etapa);
  const ord = (a: { cod: string }, c: { cod: string }): number => {
    if (kOrd === -1) return a.cod.localeCompare(c.cod) * (exp.ordem.desc ? -1 : 1);
    const va = val(a.cod);
    const vc = val(c.cod);
    if (va === null && vc === null) return a.cod.localeCompare(c.cod);
    if (va === null) return 1;
    if (vc === null) return -1;
    return (vc - va) * (exp.ordem.desc ? 1 : -1);
  };

  let funcs = (d.funcoes || [])
    .map((f) => {
      const casaF = !b || semAcento(`${f.cod} ${f.nome} ${f.palavras || ""}`).includes(b);
      const subs = f.subs
        .filter((s) => !b || casaF || semAcento(`${s.cod} ${s.nome} ${s.palavras || ""}`).includes(b))
        .sort(ord);
      return { f, subs, mostra: casaF || subs.length > 0, abrir: Boolean(b) && !casaF };
    })
    .filter((x) => x.mostra)
    .sort((a, c) => ord(a.f, c.f));

  const total = funcs.length;
  if (!b && !exp.todas) funcs = funcs.slice(0, 12);
  return { funcs, total, ks, kOrd, b };
}

export function expFigura(
  g: Grafico,
  SER: SerieDef[],
  estado: EstadoFiltros,
  exp: EstadoExplorador,
): { data: Data[]; layout: Partial<Layout> } {
  const d = g.dados;
  const anos = d.anos || [];
  const anosP = anos.filter((a) => a >= estado.de && a <= estado.ate);
  const usar = anosP.length >= 2 ? anosP : anos;
  const data: Data[] = ativosK(SER, estado.ativos).map((k) => {
    const [nome, cor, tr] = SER[k];
    const y = usar.map((a) => expMedir(d, k, a, exp.sel, exp.medida, exp.etapa));
    return {
      type: "scatter",
      mode: "lines+markers",
      name: nome,
      x: usar,
      y,
      line: { color: cor, width: tr ? 2 : 2.6, dash: tr ? "dash" : "solid" },
      marker: { size: 6, color: cor },
      customdata: y.map((v) => expFmt(v, exp.medida)),
      hovertemplate: `${esc(nome)}<br>%{x}: <b>%{customdata}</b><extra></extra>`,
    };
  });
  const eixo =
    exp.medida === "pc"
      ? { tickprefix: "R$ " }
      : exp.medida === "total"
        ? { tickprefix: "R$ ", ticksuffix: " mi" }
        : { ticksuffix: "%" };
  return {
    data,
    layout: baseLayout({
      height: 320,
      xaxis: { tickformat: "d" },
      yaxis: { ...eixo, tickformat: ",~r", rangemode: "tozero" },
      hovermode: "closest",
    }),
  };
}
