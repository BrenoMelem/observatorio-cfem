import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent as ReactKeyboardEvent,
  type MouseEvent as ReactMouseEvent,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
} from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import type { ApiDimensao } from "../../Types/dimensao";
import { useEstilo } from "../../Hooks/useEstilo";
import astCss from "./Assistente.css?inline";
import {
  cartoesHTML,
  esc,
  perguntasProntas,
  responder,
  textoContexto,
  type MemoriaAssistente,
  type RefGrafico,
} from "./motor";

const CHAVE = "obcfem-assistente-v1";
const MAX_MSGS = 40;
const MIN_L = 320;
const MIN_A = 380;
const MARGEM = 8;

const reduzMovimento = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const ehCelular = (): boolean => window.matchMedia("(max-width: 767.98px)").matches;

interface Geo {
  x: number;
  y: number;
  w: number;
  h: number;
}

const TAGS_PERMITIDAS = new Set([
  "b",
  "strong",
  "i",
  "em",
  "u",
  "br",
  "p",
  "ul",
  "ol",
  "li",
  "div",
  "span",
  "small",
  "button",
  "a",
  "code",
  "svg",
  "path",
  "circle",
]);

const ATRIBUTOS_PERMITIDOS = new Set([
  "class",
  "type",
  "href",
  "title",
  "aria-label",
  "data-pergunta",
  "data-ir",
  "data-levar",
  "data-dica",
  "data-tema",
  "data-i",
  "data-pagina",
  "data-texto",
  "data-ref",
  "width",
  "height",
  "viewbox",
  "fill",
  "stroke",
  "stroke-width",
  "stroke-linecap",
  "stroke-linejoin",
  "aria-hidden",
  "d",
  "cx",
  "cy",
  "r",
]);

export function sanitizarHtmlAssistente(html: string): string {
  if (!html || typeof DOMParser === "undefined") return html;
  const doc = new DOMParser().parseFromString(html, "text/html");
  const limparNo = (no: Node): void => {
    for (const filho of Array.from(no.childNodes)) {
      if (filho.nodeType === Node.ELEMENT_NODE) {
        const el = filho as Element;
        const tag = el.tagName.toLowerCase();
        if (!TAGS_PERMITIDAS.has(tag)) {
          el.remove();
          continue;
        }
        for (const attr of Array.from(el.attributes)) {
          const nome = attr.name.toLowerCase();
          if (!ATRIBUTOS_PERMITIDOS.has(nome)) {
            el.removeAttribute(attr.name);
            continue;
          }
          if (nome === "href") {
            const val = attr.value.trim();
            if (!/^(\/|#|https?:\/\/)/i.test(val)) {
              el.removeAttribute("href");
            }
          }
        }
        limparNo(el);
      } else if (filho.nodeType !== Node.TEXT_NODE) {
        filho.remove();
      }
    }
  };
  limparNo(doc.body);
  return doc.body.innerHTML;
}

function lerMemoria(): MemoriaAssistente {
  const padrao: MemoriaAssistente = { aberto: false, expandido: false, msgs: [], ultimo: null };
  try {
    const raw = sessionStorage.getItem(CHAVE);
    if (!raw) return padrao;
    const parsed = JSON.parse(raw) as Partial<MemoriaAssistente>;
    const msgs = Array.isArray(parsed.msgs)
      ? parsed.msgs
          .filter((m) => m && (m.p === "u" || m.p === "a"))
          .map((m) => ({
            ...m,
            h: typeof m.h === "string" ? sanitizarHtmlAssistente(m.h) : m.h,
          }))
      : [];
    return { ...padrao, ...parsed, msgs };
  } catch {
    return padrao;
  }
}

function gravarMemoria(m: MemoriaAssistente): void {
  m.msgs = m.msgs.slice(-MAX_MSGS);
  try {
    sessionStorage.setItem(CHAVE, JSON.stringify(m));
  } catch {
    /* sem armazenamento */
  }
}

function geoPadrao(): Geo {
  const w = Math.min(420, window.innerWidth - 32);
  const h = Math.min(660, window.innerHeight - 48);
  return { x: window.innerWidth - w - 24, y: window.innerHeight - h - 24, w, h };
}

function limitarGeo(g: Geo): Geo {
  const w = Math.max(MIN_L, Math.min(g.w, window.innerWidth - 2 * MARGEM));
  const h = Math.max(MIN_A, Math.min(g.h, window.innerHeight - 2 * MARGEM));
  const x = Math.max(MARGEM, Math.min(g.x, window.innerWidth - w - MARGEM));
  const y = Math.max(MARGEM, Math.min(g.y, window.innerHeight - h - MARGEM));
  return { x, y, w, h };
}

interface ContextoAssistenteValor {
  aberto: boolean;
  alternar: () => void;
  abrir: (focar?: boolean) => void;
  fechar: () => void;
  perguntar: (texto: string, ref?: RefGrafico | null) => void;
}

const AssistenteContext = createContext<ContextoAssistenteValor | null>(null);

export function useAssistente(): ContextoAssistenteValor {
  const ctx = useContext(AssistenteContext);
  if (!ctx) throw new Error("useAssistente deve ser usado dentro de AssistenteProvider");
  return ctx;
}

export function BotaoAssistente() {
  const { aberto, alternar } = useAssistente();
  return (
    <button
      type="button"
      className="ast-alternar"
      aria-controls="assistente"
      aria-expanded={aberto}
      title="Abrir ou fechar o assistente, que conversa sobre os gráficos desta página"
      onClick={alternar}
    >
      <svg
        width="15"
        height="15"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
      </svg>
      <span>{aberto ? "Fechar assistente" : "Assistente"}</span>
    </button>
  );
}

interface AssistenteProviderProps {
  api: ApiDimensao;
  children: ReactNode;
}

export function AssistenteProvider({ api, children }: AssistenteProviderProps) {
  useEstilo(astCss, "assistente");

  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const memoriaRef = useRef<MemoriaAssistente>(lerMemoria());

  const [aberto, setAberto] = useState<boolean>(() => memoriaRef.current.aberto && !ehCelular());
  const [expandido, setExpandido] = useState<boolean>(() => !!memoriaRef.current.expandido);
  const [ocupado, setOcupado] = useState(false);
  const [textoInput, setTextoInput] = useState("");
  const [, setVersaoUi] = useState(0);

  const painelRef = useRef<HTMLElement>(null);
  const lancadorRef = useRef<HTMLButtonElement>(null);
  const msgsRef = useRef<HTMLDivElement>(null);
  const campoRef = useRef<HTMLTextAreaElement>(null);
  const dragRef = useRef<{ modo: string; px: number; py: number; g: Geo } | null>(null);
  const timerRespRef = useRef<number | null>(null);

  const forcarRender = useCallback(() => setVersaoUi((v) => v + 1), []);

  // Sincroniza classe `ast-aberto` no <body>
  useEffect(() => {
    document.body.classList.toggle("ast-aberto", aberto);
    return () => {
      document.body.classList.remove("ast-aberto");
    };
  }, [aberto]);

  // Aplica posição/tamanho da janela em desktop e tablet
  const aplicarGeo = useCallback((g?: Geo | null) => {
    const painel = painelRef.current;
    if (!painel) return;
    if (ehCelular()) {
      painel.style.left = "";
      painel.style.top = "";
      painel.style.width = "";
      painel.style.height = "";
      return;
    }
    const alvo = limitarGeo(g || memoriaRef.current.geo || geoPadrao());
    Object.assign(painel.style, {
      left: `${alvo.x}px`,
      top: `${alvo.y}px`,
      width: `${alvo.w}px`,
      height: `${alvo.h}px`,
    });
  }, []);

  useEffect(() => {
    if (aberto) aplicarGeo();
  }, [aberto, aplicarGeo]);

  useEffect(() => {
    const onResize = () => {
      if (aberto) aplicarGeo();
    };
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [aberto, aplicarGeo]);

  // Escuta mudanças de aba/período/séries vindas da página
  useEffect(() => {
    return api.assinar(() => forcarRender());
  }, [api, forcarRender]);

  // Limpa timer pendente ao desmontar
  useEffect(() => {
    return () => {
      if (timerRespRef.current !== null) window.clearTimeout(timerRespRef.current);
    };
  }, []);

  const rolar = useCallback(() => {
    const el = msgsRef.current;
    if (!el) return;
    el.scrollTop = memoriaRef.current.msgs.length ? el.scrollHeight : 0;
  }, []);

  useEffect(() => {
    if (aberto) requestAnimationFrame(rolar);
  });

  const abrir = useCallback((focar = false) => {
    memoriaRef.current.aberto = true;
    gravarMemoria(memoriaRef.current);
    setAberto(true);
    if (focar && !ehCelular()) {
      requestAnimationFrame(() => campoRef.current?.focus());
    }
  }, []);

  const fechar = useCallback(() => {
    const focoDentro = painelRef.current?.contains(document.activeElement);
    memoriaRef.current.aberto = false;
    gravarMemoria(memoriaRef.current);
    setAberto(false);
    if (focoDentro) {
      requestAnimationFrame(() => lancadorRef.current?.focus());
    }
  }, []);

  const alternar = useCallback(() => {
    if (aberto) fechar();
    else abrir(true);
  }, [aberto, abrir, fechar]);

  const perguntar = useCallback(
    (texto: string, ref: RefGrafico | null = null) => {
      abrir(false);
      const mem = memoriaRef.current;
      mem.msgs.push({ p: "u", t: texto });
      mem.feitas = [...new Set([...(mem.feitas || []), texto])].slice(-60);
      gravarMemoria(mem);
      setOcupado(true);
      forcarRender();

      const atraso = reduzMovimento() ? 150 : 550 + Math.random() * 350;
      if (timerRespRef.current !== null) window.clearTimeout(timerRespRef.current);
      timerRespRef.current = window.setTimeout(() => {
        timerRespRef.current = null;
        let html: string;
        try {
          html = responder(api, mem, texto, ref);
        } catch (erro) {
          const msg = erro instanceof Error ? erro.message : String(erro);
          html = `<p>Algo deu errado ao montar a resposta (${esc(msg)}).</p>`;
        }
        mem.msgs.push({ p: "a", h: html });
        gravarMemoria(mem);
        if (ref && !ehCelular()) api.destacar(ref.tema, ref.i);
        setOcupado(false);
        forcarRender();
      }, atraso);
    },
    [abrir, api, forcarRender],
  );

  // Destaca ?ver=N na abertura e processa pergunta trazida de outra dimensão (memoria.pendente)
  useEffect(() => {
    const ver = searchParams.get("ver");
    const t1 =
      ver !== null
        ? window.setTimeout(() => api.destacar(api.estado().tema, Number(ver)), 400)
        : null;
    let t2: number | null = null;
    if (memoriaRef.current.pendente) {
      const q = memoriaRef.current.pendente;
      memoriaRef.current.pendente = null;
      gravarMemoria(memoriaRef.current);
      t2 = window.setTimeout(() => perguntar(q), 300);
    }
    return () => {
      if (t1 !== null) window.clearTimeout(t1);
      if (t2 !== null) window.clearTimeout(t2);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api.dimensao.id]);

  const irPara = useCallback(
    (pagina: string | undefined, tema: string, i: number) => {
      if (pagina && pagina !== api.dimensao.id) {
        navigate(`/dimensao-${pagina}?tema=${encodeURIComponent(tema)}&ver=${i}`);
        return;
      }
      if (ehCelular()) {
        memoriaRef.current.expandido = false;
        gravarMemoria(memoriaRef.current);
        setExpandido(false);
      }
      api.destacar(tema, i);
    },
    [api, navigate],
  );

  const mostrarCartoes = useCallback(() => {
    const mem = memoriaRef.current;
    mem.msgs.push({
      p: "a",
      h: `<p class="ast-titulo-cards" style="margin-top:0">Perguntas prontas · Dimensão ${esc(api.dimensao.titulo)}</p>${cartoesHTML(api, mem, 12)}`,
    });
    gravarMemoria(mem);
    forcarRender();
    requestAnimationFrame(() => {
      const box = msgsRef.current;
      const ult = box?.lastElementChild as HTMLElement | null;
      if (box && ult) box.scrollTop = ult.offsetTop - box.offsetTop - 8;
    });
  }, [api, forcarRender]);

  // Arrastar e redimensionar janela
  const comecarArraste = (e: ReactPointerEvent<HTMLElement>, modo: string) => {
    if (ehCelular() || e.button > 0 || !painelRef.current) return;
    if (modo === "mover" && (e.target as HTMLElement).closest("button")) return;
    const r = painelRef.current.getBoundingClientRect();
    dragRef.current = { modo, px: e.clientX, py: e.clientY, g: { x: r.left, y: r.top, w: r.width, h: r.height } };
    painelRef.current.classList.add("movendo");
    e.currentTarget.setPointerCapture(e.pointerId);
    e.preventDefault();
  };

  const moverArraste = (e: ReactPointerEvent<HTMLElement>) => {
    const ini = dragRef.current;
    if (!ini) return;
    const dx = e.clientX - ini.px;
    const dy = e.clientY - ini.py;
    const g = { ...ini.g };
    if (ini.modo === "mover") {
      g.x += dx;
      g.y += dy;
    } else {
      if (ini.modo.includes("w")) {
        const w = Math.max(MIN_L, g.w - dx);
        g.x += g.w - w;
        g.w = w;
      }
      if (ini.modo.includes("e")) g.w = Math.max(MIN_L, g.w + dx);
      if (ini.modo.includes("n")) {
        const h = Math.max(MIN_A, g.h - dy);
        g.y += g.h - h;
        g.h = h;
      }
      if (ini.modo.includes("s")) g.h = Math.max(MIN_A, g.h + dy);
    }
    aplicarGeo(g);
  };

  const soltarArraste = () => {
    if (!dragRef.current || !painelRef.current) return;
    dragRef.current = null;
    painelRef.current.classList.remove("movendo");
    const r = painelRef.current.getBoundingClientRect();
    memoriaRef.current.geo = { x: r.left, y: r.top, w: r.width, h: r.height };
    gravarMemoria(memoriaRef.current);
  };

  const onDoubleClickTopo = (e: ReactMouseEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest("button") || ehCelular()) return;
    memoriaRef.current.geo = null;
    gravarMemoria(memoriaRef.current);
    aplicarGeo();
  };

  const onCliqueMsgs = (e: ReactMouseEvent<HTMLDivElement>) => {
    const alvo = e.target as HTMLElement;
    const a = alvo.closest<HTMLAnchorElement>("a.ast-ref[data-levar]");
    if (a) {
      e.preventDefault();
      memoriaRef.current.pendente = a.dataset.levar ?? null;
      memoriaRef.current.aberto = true;
      gravarMemoria(memoriaRef.current);
      const href = a.getAttribute("href");
      if (href) navigate(href);
      return;
    }
    const c = alvo.closest<HTMLButtonElement>("button.ast-card, button.ast-mais");
    if (c) {
      if (!ocupado && c.dataset.texto) {
        const ref = c.dataset.ref ? (JSON.parse(c.dataset.ref) as RefGrafico) : null;
        perguntar(c.dataset.texto, ref);
      }
      return;
    }
    const b = alvo.closest<HTMLButtonElement>("button.ast-ref");
    if (b) {
      irPara(b.dataset.pagina, b.dataset.tema || "", Number(b.dataset.i));
    }
  };

  const limparConversa = () => {
    const mem = memoriaRef.current;
    mem.msgs = [];
    mem.ultimo = null;
    mem.feitas = [];
    gravarMemoria(mem);
    forcarRender();
    campoRef.current?.focus();
  };

  const alternarExpandir = () => {
    setExpandido((prev) => {
      const prox = !prev;
      memoriaRef.current.expandido = prox;
      gravarMemoria(memoriaRef.current);
      return prox;
    });
  };

  const enviarForm = (e: FormEvent) => {
    e.preventDefault();
    const t = textoInput.trim();
    if (!t || ocupado) return;
    setTextoInput("");
    if (campoRef.current) campoRef.current.style.height = "auto";
    perguntar(t);
  };

  const onKeyDownCampo = (e: ReactKeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const t = textoInput.trim();
      if (t && !ocupado) {
        setTextoInput("");
        if (campoRef.current) campoRef.current.style.height = "auto";
        perguntar(t);
      }
    }
  };

  const mem = memoriaRef.current;
  const ctxHtml = textoContexto(api);

  // Sugestões abaixo da conversa
  const sugestoes = (() => {
    if (!mem.msgs.length) return [];
    const e = api.estado();
    const ss: Array<{ texto: string; ref?: RefGrafico; cartoes?: boolean }> = perguntasProntas(api, mem)
      .filter((p) => !p.feita && p.ref.tema === e.tema)
      .slice(0, 2)
      .map((p) => ({ texto: p.texto, ref: p.ref }));
    if (ss.length < 2) {
      const t = api.temas().find((x) => x.id === e.tema) ?? api.temas()[0];
      const g = t.graficos.find((x) => x.real && x.tipo !== "explorador") || t.graficos[0];
      if (g && !ss.some((p) => p.ref?.i === g.i)) {
        ss.push({ texto: `Explique "${g.titulo}"`, ref: { tema: t.id, i: g.i } });
      }
    }
    if (
      e.ativos.length < api.series.length ||
      (api.anos.length && (e.de !== api.anos[0] || e.ate !== api.anos[api.anos.length - 1]))
    ) {
      ss.push({ texto: "Restaurar filtros" });
    }
    ss.push({ texto: "Ver perguntas prontas", cartoes: true });
    return ss;
  })();

  const boasVindasHtml = mem.msgs.length
    ? ""
    : `<div class="ast-msg a">
      <p>Olá! Sou o assistente do Observatório da CFEM. Vejo os gráficos desta página e respondo com os números deles.</p>
      <p class="ast-titulo-cards">Perguntas prontas · Dimensão ${esc(api.dimensao.titulo)}</p>${cartoesHTML(api, mem, 6)}
      <button type="button" class="ast-mais" data-texto="O que você sabe fazer?">O que mais posso perguntar?</button></div>`;

  const msgsHtml =
    boasVindasHtml +
    mem.msgs
      .map((m) => (m.p === "u" ? `<div class="ast-msg u">${esc(m.t)}</div>` : `<div class="ast-msg a">${m.h ?? ""}</div>`))
      .join("") +
    (ocupado ? '<div class="ast-msg a"><span class="ast-digitando" aria-label="Escrevendo"><i></i><i></i><i></i></span></div>' : "");

  const valorContexto = useMemo<ContextoAssistenteValor>(
    () => ({ aberto, alternar, abrir, fechar, perguntar }),
    [aberto, alternar, abrir, fechar, perguntar],
  );

  return (
    <AssistenteContext.Provider value={valorContexto}>
      {children}

      <button
        ref={lancadorRef}
        type="button"
        className="ast-lancador"
        aria-controls="assistente"
        aria-expanded={aberto}
        aria-label="Abrir o assistente"
        title="Assistente"
        onClick={() => abrir(true)}
      >
        <svg
          width="20"
          height="20"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
        </svg>
        Assistente
        <span className="ponto" aria-hidden="true" />
      </button>

      <aside
        ref={painelRef}
        className={`ast${expandido ? " expandido" : ""}`}
        id="assistente"
        hidden={!aberto}
        aria-label="Assistente do Observatório"
        onKeyDown={(e) => {
          if (e.key === "Escape") fechar();
        }}
      >
        <button
          type="button"
          className="ast-alca"
          aria-label="Expandir ou reduzir o assistente"
          onClick={alternarExpandir}
        />
        {(["w", "e", "n", "s", "nw", "se"] as const).map((d) => (
          <span
            key={d}
            className="ast-borda"
            data-dir={d}
            aria-hidden="true"
            onPointerDown={(e) => comecarArraste(e, d)}
            onPointerMove={moverArraste}
            onPointerUp={soltarArraste}
            onPointerCancel={soltarArraste}
          />
        ))}
        <div
          className="ast-topo"
          title="Arraste para mover. Duplo clique volta para o canto."
          onPointerDown={(e) => comecarArraste(e, "mover")}
          onPointerMove={moverArraste}
          onPointerUp={soltarArraste}
          onPointerCancel={soltarArraste}
          onDoubleClick={onDoubleClickTopo}
        >
          <span className="ast-pegador" aria-hidden="true">
            <svg width="12" height="18" viewBox="0 0 12 18" fill="currentColor">
              <circle cx="3" cy="3" r="1.6" />
              <circle cx="9" cy="3" r="1.6" />
              <circle cx="3" cy="9" r="1.6" />
              <circle cx="9" cy="9" r="1.6" />
              <circle cx="3" cy="15" r="1.6" />
              <circle cx="9" cy="15" r="1.6" />
            </svg>
          </span>
          <h2>
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
            </svg>
            Assistente <span className="ast-selo">Protótipo</span>
          </h2>
          <button
            type="button"
            className="ast-icone ast-expandir"
            title="Expandir"
            aria-label="Expandir o assistente"
            onClick={alternarExpandir}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M6 15l6-6 6 6" />
            </svg>
          </button>
          <button
            type="button"
            className="ast-icone ast-limpar"
            title="Nova conversa"
            aria-label="Começar uma nova conversa"
            onClick={limparConversa}
          >
            <svg
              width="17"
              height="17"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" />
            </svg>
          </button>
          <button
            type="button"
            className="ast-fechar-txt ast-fechar"
            title="Fechar o assistente (Esc). Ele continua disponível no botão Assistente."
            onClick={fechar}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              aria-hidden="true"
            >
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
            Fechar
          </button>
        </div>

        <div className="ast-contexto" aria-live="polite">
          <svg
            width="15"
            height="15"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
            <circle cx="12" cy="12" r="3" />
          </svg>
          <span dangerouslySetInnerHTML={{ __html: sanitizarHtmlAssistente(ctxHtml) }} />
        </div>

        <div
          ref={msgsRef}
          className="ast-msgs"
          role="log"
          aria-live="polite"
          aria-label="Conversa"
          onClick={onCliqueMsgs}
          dangerouslySetInnerHTML={{ __html: sanitizarHtmlAssistente(msgsHtml) }}
        />

        <div className="ast-sugestoes" aria-label="Sugestões de perguntas">
          {sugestoes.map((s) => (
            <button
              key={s.texto}
              type="button"
              disabled={ocupado}
              onClick={() => {
                if (ocupado) return;
                if (s.cartoes) mostrarCartoes();
                else perguntar(s.texto, s.ref ?? null);
              }}
            >
              {s.texto}
            </button>
          ))}
        </div>

        <form className="ast-form" onSubmit={enviarForm}>
          <textarea
            ref={campoRef}
            rows={1}
            placeholder="Pergunte sobre os dados desta página…"
            aria-label="Sua pergunta"
            value={textoInput}
            onChange={(e) => {
              setTextoInput(e.target.value);
              e.target.style.height = "auto";
              e.target.style.height = `${Math.min(e.target.scrollHeight, 120)}px`;
            }}
            onKeyDown={onKeyDownCampo}
          />
          <button
            type="submit"
            className="ast-enviar"
            aria-label="Enviar"
            disabled={!textoInput.trim() || ocupado}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        </form>

        <p className="ast-rodape">
          Protótipo: respostas montadas a partir dos dados desta página, sem IA. Confira sempre a fonte de cada gráfico.
        </p>
      </aside>
    </AssistenteContext.Provider>
  );
}
