import type { ApiDimensao, DadosGrafico, GraficoDetalhe } from "../../Types/dimensao";

export interface RefGrafico {
  tema: string;
  i: number;
}

export interface MsgAssistente {
  p: "u" | "a";
  t?: string;
  h?: string;
}

export interface MemoriaAssistente {
  aberto: boolean;
  expandido: boolean;
  msgs: MsgAssistente[];
  ultimo: { pagina: string; tema: string; i: number } | null;
  feitas?: string[];
  geo?: { x: number; y: number; w: number; h: number } | null;
  pendente?: string | null;
}

export const ICONE = {
  chat: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>',
  fechar: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  limpar: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg>',
  expandir: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>',
  enviar: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>',
  olho: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
  ok: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none;margin-top:2px"><path d="M5 12l5 5L20 7"/></svg>',
  seta: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
};

export const esc = (s: unknown): string =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] ?? c),
  );

export const norm = (s: unknown): string =>
  String(s ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

export const nd = (v: unknown): v is null | undefined =>
  v === null || v === undefined || Number.isNaN(v);

export const ehAno = (x: unknown): boolean => /^\d{4}$/.test(String(x));

const nf1 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });

export const fmtFab = (d: DadosGrafico) => {
  const casas = d.casas ?? 0;
  const nf = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  return (v: number | null | undefined): string =>
    nd(v) ? "sem dado" : d.prefixo ? `${d.unidade || ""}${nf.format(v)}` : `${nf.format(v)}${d.unidade || ""}`;
};

const lista = (itens: string[]): string =>
  itens.length <= 1 ? itens.join("") : `${itens.slice(0, -1).join(", ")} e ${itens[itens.length - 1]}`;

const cap = (t: string): string => t.charAt(0).toUpperCase() + t.slice(1);

const curto = (nome: string): string =>
  ({
    "Canaã dos Carajás": "Canaã",
    "Média RI Carajás": "média da RI Carajás",
    "Média dos mineradores do PA": "média dos mineradores do PA",
    "Média do Brasil": "média do Brasil",
  }[nome] || nome);

const ehMedia = (nome: string): boolean => /^média/i.test(curto(nome));
const de = (nome: string): string => `${ehMedia(nome) ? "da" : "de"} ${esc(curto(nome))}`;
const em = (nome: string): string => `${ehMedia(nome) ? "na" : "em"} ${esc(curto(nome))}`;
const ehCidade = (nome: string): boolean => /parauapebas|canaa/.test(norm(nome));

export function textoContexto(O: ApiDimensao): string {
  const e = O.estado();
  const t = O.temas().find((x) => x.id === e.tema) ?? O.temas()[0];
  const n = O.series.length;
  const per = O.anos.length ? ` · ${e.de}–${e.ate}` : "";
  const comp = e.ativos.length === n ? `${n} comparações` : `${e.ativos.length} de ${n} comparações`;
  return `Vendo <b>${esc(t.titulo)}</b>${per} · ${comp}`;
}

function serieFoco(pergunta: string): string[] {
  const q = norm(pergunta);
  const foco: string[] = [];
  if (/parauapebas/.test(q)) foco.push("Parauapebas");
  if (/canaa/.test(q)) foco.push("Canaã dos Carajás");
  return foco;
}

export function analisar(g: GraficoDetalhe, foco: string[] = []): string[] {
  const d = g.filtrado;
  const fmt = fmtFab(g.dados);
  const linhas: string[] = [];
  if (g.foraDoPeriodo) {
    return [
      `Este gráfico é de ${g.anoUnico}, fora do período escolhido nos filtros. Amplie o período para vê-lo.`,
    ];
  }
  if (!d) return [];

  if (g.tipo === "linhas") {
    const anos = d.rotulos || [];
    const series = (d.series || []).filter((s) => s.valores.some((v) => !nd(v)));
    if (!series.length) return ["Nenhuma das comparações selecionadas tem dado neste gráfico."];
    const pontas = (s: { valores: Array<number | null> }) => {
      const idx = s.valores.map((_, i) => i).filter((i) => !nd(s.valores[i]));
      return { i0: idx[0], i1: idx[idx.length - 1] };
    };
    const ordem = [...series].sort(
      (a, b) =>
        Number(foco.includes(b.nome)) - Number(foco.includes(a.nome)) ||
        Number(ehCidade(b.nome)) - Number(ehCidade(a.nome)),
    );
    ordem.slice(0, 3).forEach((s) => {
      const { i0, i1 } = pontas(s);
      if (i0 === i1) {
        linhas.push(`<b>${esc(cap(curto(s.nome)))}</b>: ${fmt(s.valores[i1])} em ${esc(anos[i1])}.`);
        return;
      }
      const v0 = s.valores[i0] as number;
      const v1 = s.valores[i1] as number;
      const emPct = String(g.dados.unidade || "").trim().startsWith("%");
      const varia = emPct ? v1 - v0 : v0 ? ((v1 - v0) / Math.abs(v0)) * 100 : null;
      const verbo = v1 > v0 ? "subiu" : v1 < v0 ? "caiu" : "ficou estável";
      linhas.push(
        `<b>${esc(cap(curto(s.nome)))}</b> ${verbo}${v1 !== v0 ? ` de ${fmt(v0)} (${esc(anos[i0])}) para ${fmt(v1)} (${esc(anos[i1])})` : ` em ${fmt(v1)}`}` +
          (varia !== null && v1 !== v0 && Math.abs(varia) >= (emPct ? 0.1 : 1)
            ? `, ${varia > 0 ? "+" : ""}${nf1.format(varia)}${emPct ? (Math.abs(varia) >= 2 ? " pontos percentuais" : " ponto percentual") : "%"}.`
            : "."),
      );
    });
    const ultimo = anos
      .map((_, i) => i)
      .reverse()
      .find((i) => series.filter((s) => !nd(s.valores[i])).length >= Math.min(2, series.length));
    if (ultimo !== undefined && series.length > 1) {
      const r = series
        .filter((s) => !nd(s.valores[ultimo]))
        .sort((a, b) => (b.valores[ultimo] as number) - (a.valores[ultimo] as number));
      linhas.push(
        `Em ${esc(anos[ultimo])}, o maior valor é <b>${de(r[0].nome)}</b> (${fmt(r[0].valores[ultimo])}) e o menor, ${de(r[r.length - 1].nome)} (${fmt(r[r.length - 1].valores[ultimo])}).`,
      );
    }
    return linhas;
  }

  if (g.tipo === "composicao") {
    const cats = d.categorias || [];
    const rs = (d.linhas || []).filter((r) => r.partes.some((v) => !nd(v) && (v as number) > 0));
    if (!rs.length) return ["Nenhuma das comparações selecionadas tem dado neste gráfico."];
    const pct = (r: { partes: Array<number | null> }) => {
      const s = r.partes.reduce<number>((a, b) => a + (b || 0), 0) || 1;
      return r.partes.map((v) => ((v || 0) / s) * 100);
    };
    const maior = (r: { partes: Array<number | null> }): [string, number] => {
      const p = pct(r);
      const k = p.indexOf(Math.max(...p));
      return [cats[k], p[k]];
    };
    const porAno = rs.every((r) => ehAno(r.nome));
    if (porAno && rs.length > 1) {
      const a = rs[0];
      const b = rs[rs.length - 1];
      const pa = pct(a);
      const pb = pct(b);
      const difs = cats
        .map((c, k): [string, number, number, number] => [c, pb[k] - pa[k], pa[k], pb[k]])
        .sort((x, y) => Math.abs(y[1]) - Math.abs(x[1]));
      const [cm, vm] = maior(b);
      linhas.push(`Em ${esc(b.nome)}, a maior fatia é <b>${esc(cm)}</b>, com ${nf1.format(vm)}%.`);
      difs.slice(0, 2).forEach(([c, dif, x, y]) =>
        linhas.push(
          `<b>${esc(c)}</b> ${dif >= 0 ? "ganhou" : "perdeu"} espaço: ${nf1.format(x)}% em ${esc(a.nome)} → ${nf1.format(y)}% em ${esc(b.nome)}.`,
        ),
      );
      const kTop = cats.indexOf(difs[0][0]);
      const pico = rs.reduce((m, r) => (pct(r)[kTop] > pct(m)[kTop] ? r : m), rs[0]);
      linhas.push(`O pico de ${esc(difs[0][0])} foi em ${esc(pico.nome)} (${nf1.format(pct(pico)[kTop])}%).`);
    } else {
      const alvo = rs.filter((r) => !foco.length || foco.includes(r.nome) || (r.grupo ? foco.includes(r.grupo) : false));
      (alvo.length ? alvo : rs).slice(0, 4).forEach((r) => {
        const [c, v] = maior(r);
        linhas.push(`<b>${esc(cap(curto(r.nome)))}</b>: a maior fatia é ${esc(c)} (${nf1.format(v)}%).`);
      });
    }
    return linhas;
  }

  if (g.tipo === "barrasH") {
    const it = (d.itens || []).filter((i) => !nd(i.valor));
    if (!it.length) return ["Nenhuma das comparações selecionadas tem dado neste gráfico."];
    const r = [...it].sort((a, b) => (b.valor as number) - (a.valor as number));
    linhas.push(
      `O maior valor é <b>${de(r[0].nome)}</b> (${fmt(r[0].valor)}) e o menor, ${de(r[r.length - 1].nome)} (${fmt(r[r.length - 1].valor)}).`,
    );
    r.forEach((i, pos) => {
      if (ehCidade(i.nome) && pos > 0) {
        linhas.push(`<b>${esc(curto(i.nome))}</b> aparece em ${pos + 1}º de ${r.length}, com ${fmt(i.valor)}.`);
      }
    });
    return linhas;
  }

  if (g.tipo === "barras") {
    const cats = d.categorias || [];
    const ss = (d.series || []).filter((s) => s.valores.some((v) => !nd(v)));
    if (!ss.length) return ["Nenhuma das comparações selecionadas tem dado neste gráfico."];
    cats.slice(0, 4).forEach((c, k) => {
      const vals = ss
        .filter((s) => !nd(s.valores[k]))
        .sort((a, b) => (b.valores[k] as number) - (a.valores[k] as number));
      if (!vals.length) return;
      const cidades = vals.filter((s) => ehCidade(s.nome) && (!foco.length || foco.includes(s.nome)));
      linhas.push(
        `<b>${esc(c)}</b>: maior ${em(vals[0].nome)} (${fmt(vals[0].valores[k])})` +
          (cidades.length && cidades[0] !== vals[0]
            ? `; ${cidades.map((s) => `${esc(curto(s.nome))} ${fmt(s.valores[k])}`).join(", ")}`
            : "") +
          (vals.length > 1 ? `; menor ${em(vals[vals.length - 1].nome)} (${fmt(vals[vals.length - 1].valores[k])}).` : "."),
      );
    });
    if (cats.length > 4) {
      linhas.push(`O gráfico tem mais ${cats.length - 4} categorias; passe o mouse nas barras para ver todas.`);
    }
    return linhas;
  }

  if (g.tipo === "dispersao") {
    const dest = (d.pontos || []).filter((p) => p.destaque);
    const ex = d.eixoX?.titulo || "eixo horizontal";
    const ey = d.eixoY?.titulo || "eixo vertical";
    linhas.push(`Cada ponto é um município: ${esc(ex)} no eixo horizontal e ${esc(ey)} no vertical.`);
    dest.forEach((p) => linhas.push(`<b>${esc(cap(curto(p.rotulo)))}</b>: ${nf1.format(p.x)} × ${nf1.format(p.y)}.`));
    return linhas;
  }

  return [];
}

const refHTML = (pagina: string, temaId: string, i: number, titulo: string): string =>
  `<button type="button" class="ast-ref" data-pagina="${esc(pagina)}" data-tema="${esc(temaId)}" data-i="${i}">${ICONE.olho}Ver gráfico: ${esc(titulo)}</button>`;

function explicar(O: ApiDimensao, memoria: MemoriaAssistente, temaId: string, i: number, pergunta = ""): string {
  const g = O.grafico(temaId, i);
  if (!g) return "<p>Não encontrei esse gráfico.</p>";
  const foco = serieFoco(pergunta);
  const pontos = analisar(g, foco);
  const desligados = foco.filter((n) => !O.estado().ativos.includes(n));
  if (desligados.length) {
    pontos.unshift(
      `<i>${lista(desligados.map((n) => esc(curto(n))))} ${desligados.length > 1 ? "estão" : "está"} fora da comparação nos filtros. Diga "restaurar filtros" para ver de novo.</i>`,
    );
  }
  memoria.ultimo = { pagina: O.dimensao.id, tema: temaId, i };
  return (
    `<p><b>${esc(g.titulo)}</b>${g.sub ? ` <span style="color:#69707a">(${esc(g.sub)})</span>` : ""}</p>` +
    (g.descricao ? `<p>${esc(g.descricao)}</p>` : "") +
    (pontos.length ? `<p>Com os filtros atuais:</p><ul>${pontos.map((p) => `<li>${p}</li>`).join("")}</ul>` : "") +
    (g.nota ? `<p class="fonte">${esc(g.nota)}</p>` : "") +
    `<p class="fonte">${g.real ? "Fonte" : "Fonte prevista"}: ${esc(g.fonte)}</p>` +
    (g.real ? "" : '<p class="alerta">Atenção: os dados deste gráfico ainda são fictícios (protótipo). Não use esses números.</p>') +
    refHTML(O.dimensao.id, temaId, i, g.titulo)
  );
}

const PARADAS = new Set(
  "a o as os de da do das dos e em no na nos nas um uma uns umas que qual quais quanto quanta quantos quantas como por para pelo pela com sem se ser foi sao e é ao aos mais menos muito sobre entre ou isso este esta esse essa grafico graficos mostre mostra me explique explica explicar dados valor valores ano anos municipio municipios cidade cidades desde ate aba abra abrir so apenas somente periodo tire remova deixe agora nesta neste".split(
    " ",
  ),
);
const radical = (w: string): string => w.replace(/(oes|aes|ais|eis|res|es|s)$/, "").slice(0, 6);
const termos = (t: string): string[] =>
  norm(t)
    .split(/[^a-z0-9]+/)
    .filter((w) => w.length > 2 && !PARADAS.has(w))
    .map(radical);

function buscarGrafico(O: ApiDimensao, pergunta: string): { tema: string; i: number; pontos: number } | null {
  const q = termos(pergunta).filter((w) => !/^(parau|canaa|caraj|brasil|media|minera)/.test(w));
  if (!q.length) return null;
  let melhor: { tema: string; i: number; pontos: number } | null = null;
  O.temas().forEach((t) =>
    t.graficos.forEach((g) => {
      const titulo = new Set(termos(`${g.titulo} ${g.sub}`));
      const resto = new Set(termos(`${t.titulo} ${g.descricao}`));
      const pontos =
        q.reduce((s, w) => s + (titulo.has(w) ? 3 : resto.has(w) ? 1 : 0), 0) +
        (t.id === O.estado().tema ? 0.5 : 0);
      if (pontos >= 3 && (!melhor || pontos > melhor.pontos)) melhor = { tema: t.id, i: g.i, pontos };
    }),
  );
  return melhor;
}

const APELIDOS: Array<[RegExp, string]> = [
  [/parauapebas/, "Parauapebas"],
  [/canaa/, "Canaã dos Carajás"],
  [/\bri\b|regiao|regional|media (da |de )?ri|carajas(?! *dos)/, "Média RI Carajás"],
  [/mineradores|\bpa\b|do para\b|estado/, "Média dos mineradores do PA"],
  [/brasil|\bbr\b|nacional|pais/, "Média do Brasil"],
];

function seriesCitadas(O: ApiDimensao, q: string): string[] {
  const nomes = O.series.map((s) => s.nome);
  const sem = q.replace(/canaa dos carajas/g, "canaa");
  return APELIDOS.filter(([re, nome]) => nomes.includes(nome) && re.test(sem)).map(([, nome]) => nome);
}

function comandos(O: ApiDimensao, pergunta: string): string[] {
  const q = norm(pergunta);
  const feito: string[] = [];
  if (/restaur|limpa(r)? (os )?filtros|todos os (filtros|municipios)|mostre tudo|tudo de novo/.test(q)) {
    O.restaurar();
    return ["Filtros restaurados: todas as comparações e o período completo."];
  }
  const citadas = seriesCitadas(O, q);
  const ordem = /\b(so|somente|apenas|mostre|mostrar|exiba|exibir|deixe)\b/.test(q);
  const tirar = /\b(tire|tirar|remova|remover|esconda|esconder|oculte|sem)\b/.test(q);
  if (citadas.length && (ordem || tirar)) {
    const ativos = O.estado().ativos;
    const novos =
      tirar && !/\b(so|somente|apenas)\b/.test(q) ? ativos.filter((n) => !citadas.includes(n)) : citadas;
    if (O.definirSeries(novos)) feito.push(`Comparando agora: ${lista(novos.map((n) => esc(curto(n))))}.`);
  }
  const anos = (q.match(/\b(19[89]\d|20[0-3]\d)\b/g) || []).map(Number);
  if (anos.length && O.anos.length) {
    let deAno: number | null = null;
    let ateAno: number | null = null;
    if (anos.length >= 2 && /(entre|de|desde).*(e|a|ate)/.test(q)) {
      deAno = Math.min(...anos);
      ateAno = Math.max(...anos);
    } else if (/desde|a partir|em diante|depois de|apos/.test(q)) deAno = anos[0];
    else if (/\bate\b|antes de/.test(q)) ateAno = anos[0];
    else if (/periodo|mostre|so |apenas|somente/.test(q)) {
      deAno = anos[0];
      ateAno = anos[0];
    }
    if (deAno !== null || ateAno !== null) {
      O.definirPeriodo(deAno ?? O.anos[0], ateAno ?? O.anos[O.anos.length - 1]);
      const n = O.estado();
      feito.push(
        `Período ajustado para ${n.de}–${n.ate}${(deAno !== null && n.de !== deAno) || (ateAno !== null && n.ate !== ateAno) ? " (o ano mais próximo com dados nesta dimensão)" : ""}.`,
      );
    }
  }
  if (/\b(abra|abrir|va|ir|vai|leve|mostre|mude|troque|aba)\b/.test(q)) {
    const alvo = O.temas().find(
      (t) =>
        q.includes(norm(t.titulo)) ||
        termos(t.titulo).filter((w) => termos(q).includes(w)).length >= Math.min(2, termos(t.titulo).length),
    );
    if (alvo && alvo.id !== O.estado().tema && !feito.length) {
      O.escolherTema(alvo.id);
      feito.push(`Abri a aba <b>${esc(alvo.titulo)}</b>.`);
    }
  }
  return feito;
}

function sobreCFEM(q: string): string | null | undefined {
  if (/o que (e|eh) (a )?cfem|cfem (e|significa)|significa cfem/.test(q)) {
    return "<p>A <b>CFEM</b> (Compensação Financeira pela Exploração de Recursos Minerais) é paga pelas mineradoras sobre a venda dos minérios. Desde 2018, 60% ficam com o município produtor, 15% com o estado, 15% com municípios afetados e 10% com a União.</p><p>Nesta página, a pergunta é o que o município consegue transformar em desenvolvimento com esse dinheiro.</p>";
  }
  if (/ficticio|selo|dados reais|confiar|confiavel/.test(q)) {
    return "<p>Cada gráfico tem um selo: <b>Dados reais</b> (já vêm da fonte indicada) ou <b>Dados fictícios</b> (protótipo, só para mostrar o formato; serão trocados pela fonte prevista). Quando eu comentar um gráfico fictício, aviso.</p>";
  }
  if (/o que (voce|vc) (faz|sabe)|ajuda|como (te )?uso|como funciona/.test(q)) return null;
  return undefined;
}

function ajuda(O: ApiDimensao): string {
  const t = O.temas().find((x) => x.id === O.estado().tema) ?? O.temas()[0];
  return `<p>Eu vejo o que está na tela (<b>${esc(t.titulo)}</b>) e posso:</p><ul>
    <li>explicar um gráfico com os números do período escolhido (ou use o botão <b>Perguntar</b> em cada gráfico);</li>
    <li>mudar os filtros: <i>"mostre só Canaã desde 2018"</i>, <i>"tire a média do Brasil"</i>, <i>"restaurar filtros"</i>;</li>
    <li>abrir outra aba: <i>"abra Finanças municipais"</i>;</li>
    <li>achar o gráfico de um assunto: <i>"PIB per capita"</i>, <i>"peso da CFEM na receita"</i>.</li></ul>
    <p class="fonte">Este é um protótipo: as respostas são montadas a partir dos dados da página, sem IA. A conversa continua quando você muda de dimensão.</p>`;
}

export function responder(
  O: ApiDimensao,
  memoria: MemoriaAssistente,
  pergunta: string,
  ref: RefGrafico | null = null,
): string {
  if (ref) return explicar(O, memoria, ref.tema, ref.i, pergunta);
  const q = norm(pergunta);
  const cf = sobreCFEM(q);
  if (cf === null) return ajuda(O);
  if (cf) return cf;
  const feito = comandos(O, pergunta);
  const cab = feito.length ? `<p class="feito">${ICONE.ok}<span>${feito.join(" ")}</span></p>` : "";
  const ult = memoria.ultimo && memoria.ultimo.pagina === O.dimensao.id ? memoria.ultimo : null;
  if (/(este|esse|desse|deste|ultimo) grafico|explique de novo|e agora|como ficou/.test(q) && ult) {
    return cab + explicar(O, memoria, ult.tema, ult.i, pergunta);
  }
  if (/compar/.test(q) && /parauapebas/.test(q) && /canaa/.test(q) && !buscarGrafico(O, pergunta)) {
    const t = O.temas().find((x) => x.id === O.estado().tema) ?? O.temas()[0];
    const gs = t.graficos.filter((g) => ["linhas", "barras", "barrasH"].includes(g.tipo)).slice(0, 2);
    if (gs.length) {
      return (
        cab +
        `<p>Parauapebas × Canaã em <b>${esc(t.titulo)}</b>:</p>` +
        gs
          .map((g) => {
            const a = O.grafico(t.id, g.i);
            const pts = a ? analisar(a, ["Parauapebas", "Canaã dos Carajás"]).slice(0, 3) : [];
            return `<p><b>${esc(g.titulo)}</b></p><ul>${pts.map((p) => `<li>${p}</li>`).join("")}</ul>${a?.real ? "" : '<p class="alerta">Dados fictícios (protótipo).</p>'}${refHTML(O.dimensao.id, t.id, g.i, g.titulo)}`;
          })
          .join("")
      );
    }
  }
  const achado = buscarGrafico(O, pergunta);
  if (achado) {
    const outraAba = achado.tema !== O.estado().tema;
    const tituloAba = O.temas().find((t) => t.id === achado.tema)?.titulo ?? "";
    return (
      cab +
      (outraAba ? `<p>Encontrei na aba <b>${esc(tituloAba)}</b>:</p>` : "") +
      explicar(O, memoria, achado.tema, achado.i, pergunta)
    );
  }
  if (feito.length) {
    return cab + `<p>${textoContexto(O)}. Quer que eu explique algum gráfico desta aba?</p>`;
  }

  const OUTRAS: Record<string, RegExp> = {
    social: /popula|emprego|renda|educa|ideb|escola|saude|mortal|pobreza|bolsa|cadunico|homic|violen|moradia|favela/,
    economica: /pib|economi|minerio|cobre|preco|receita|financ|icms|iptu|iss|imposto|despesa|gasto|investiment|funcao|subfunc/,
    ambiental: /floresta|desmat|solo|cobertura|emiss|co2|carbono|saneament|esgoto|agua|ambient/,
    institucional: /sustentab|idsc|barometro|competitiv|gestao|transpar|conselho|servidor|siconfi/,
  };
  const pag = Object.entries(OUTRAS).find(([id, re]) => id !== O.dimensao.id && re.test(q));
  if (pag) {
    const nome = ({ social: "Social", economica: "Econômica", ambiental: "Ambiental", institucional: "Institucional" }[
      pag[0]
    ] ?? pag[0]);
    return `<p>Isso parece estar na dimensão <b>${nome}</b>. Posso levar sua pergunta para lá: a conversa continua e eu respondo assim que a página abrir.</p><a class="ast-ref" href="/dimensao-${pag[0]}" data-levar="${esc(pergunta)}">${ICONE.seta}Ir para a dimensão ${nome}</a>`;
  }
  return `<p>Ainda não sei responder isso neste protótipo.</p>` + ajuda(O);
}

const PERGUNTAS: Record<string, Array<[string, string, string]>> = {
  social: [
    ["populacao", "Evolução da população", "Quanto a população de Canaã cresceu desde 2000?"],
    ["populacao", "Crescimento médio anual da população", "Qual cidade cresceu mais rápido entre 2010 e 2022?"],
    ["trabalho", "Emprego formal como % da população", "Quantos moradores têm emprego com carteira?"],
    ["trabalho", "Remuneração média do trabalhador formal", "Quanto ganha o trabalhador formal, e há diferença entre homens e mulheres?"],
    ["educacao", "Despesa per capita em educação", "Quanto as prefeituras gastam com educação por habitante?"],
    ["educacao", "Notas do IDEB", "Como estão as notas do IDEB nas escolas?"],
    ["saude", "Despesa per capita em saúde", "O gasto com saúde acompanhou o dinheiro da CFEM?"],
    ["saude", "Mortalidade em menores de 5 anos", "Como está a mortalidade de crianças pequenas?"],
    ["pobreza", "Famílias pobres no CadÚnico", "Quantas famílias pobres estão no CadÚnico?"],
    ["seguranca", "Taxa de homicídio", "A violência aumentou junto com a mineração?"],
    ["moradia", "Infraestrutura dos domicílios", "As casas têm água, esgoto e coleta de lixo?"],
  ],
  economica: [
    ["financas", "Peso da CFEM na receita corrente", "Quanto a receita de Canaã depende da CFEM?"],
    ["financas", "Composição das receitas correntes de Canaã", "De onde vem o dinheiro da prefeitura de Canaã?"],
    ["financas", "Impostos próprios", "As prefeituras arrecadam impostos próprios ou dependem de repasses?"],
    ["crescimento", "PIB per capita", "Quanto vale o PIB per capita de Parauapebas e Canaã?"],
    ["crescimento", "Valor adicionado por setor", "A economia depende só da indústria extrativa?"],
    ["precos", "Preço do minério de ferro", "Como o preço do minério variou ao longo dos anos?"],
    ["gasto", "Canaã dos Carajás: despesa por função", "Em que a prefeitura de Canaã gasta o dinheiro?"],
    ["gasto", "Investimentos como % da despesa total", "Quanto da despesa vira obras e equipamentos?"],
    ["gasto", "Agricultura: despesa per capita", "Quanto se investe em agricultura, pensando no pós-mineração?"],
  ],
  ambiental: [
    ["uso", "Evolução da cobertura da terra em Canaã", "Quanto de floresta Canaã perdeu desde 1985?"],
    ["uso", "Uso do solo: área urbana", "Quanto a área urbana cresceu?"],
    ["emissoes", "Emissão de CO2 equivalente", "Quanto os municípios emitem de gases de efeito estufa?"],
    ["emissoes", "Emissões por setor", "Que setor mais emite?"],
    ["saneamento", "Saneamento nos domicílios", "Quantas casas têm esgoto adequado?"],
    ["saneamento", "Saneamento: despesa per capita", "Quanto as prefeituras gastam com saneamento?"],
  ],
  institucional: [
    ["sustentabilidade", "Índice de Desenvolvimento Sustentável", "Como Parauapebas e Canaã estão no índice de cidades sustentáveis?"],
    ["sustentabilidade", "Barômetro da Sustentabilidade", "O que mostra o Barômetro da Sustentabilidade?"],
    ["receita", "Receita per capita e IDSC", "Receita alta garante desenvolvimento?"],
    ["gestao", "Qualidade da informação contábil", "As prefeituras prestam contas com qualidade no Siconfi?"],
    ["gestao", "Conselhos municipais ativos", "A participação social funciona nos conselhos municipais?"],
  ],
};

export interface PerguntaPronta {
  texto: string;
  ref: RefGrafico;
  temaTitulo: string;
  real: boolean;
  feita: boolean;
}

export function perguntasProntas(O: ApiDimensao, memoria: MemoriaAssistente): PerguntaPronta[] {
  const temas = O.temas();
  const atual = O.estado().tema;
  const r = (PERGUNTAS[O.dimensao.id] || [])
    .map(([tema, inicio, texto]): PerguntaPronta | null => {
      const t = temas.find((x) => x.id === tema);
      const g = t?.graficos.find((x) => x.titulo.startsWith(inicio));
      return g
        ? {
            texto,
            ref: { tema, i: g.i },
            temaTitulo: t!.titulo,
            real: g.real,
            feita: (memoria.feitas || []).includes(texto),
          }
        : null;
    })
    .filter((x): x is PerguntaPronta => x !== null);
  return [...r.filter((p) => p.ref.tema === atual), ...r.filter((p) => p.ref.tema !== atual)];
}

export const attrRef = (ref: RefGrafico | null | undefined): string =>
  ref ? ` data-ref='${esc(JSON.stringify(ref))}'` : "";

export function cartoesHTML(O: ApiDimensao, memoria: MemoriaAssistente, max = 6): string {
  const ps = perguntasProntas(O, memoria);
  const itens = [...ps.filter((p) => !p.feita), ...ps.filter((p) => p.feita)].slice(0, max);
  return `<div class="ast-cards">${itens
    .map(
      (p) => `
      <button type="button" class="ast-card${p.feita ? " feita" : ""}" data-texto="${esc(p.texto)}"${attrRef(p.ref)}>
        <span class="q">${esc(p.texto)}</span>
        <span class="tema">${esc(p.temaTitulo)}${p.real ? "" : " · dados fictícios"}</span>
      </button>`,
    )
    .join("")}</div>`;
}
