import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useCabecalho, useEstilo } from "../../Hooks/useEstilo";
import { HeroCanvas } from "../../Components/HeroCanvas/HeroCanvas";
import { buscarAgregacao, buscarResumo, urlCsvDimensao } from "../../Services/api";
import {
  extrairResumoCfemHome,
  extrairResumoHomeSiconfi,
  formatarReaisAbreviado,
  IBGE_CANAA,
  IBGE_PARAUAPEBAS,
  type ResumoCfemHome,
  type ResumoHomeSiconfi,
} from "../../Utils/integracaoApi";
import homeCss from "./HomePage.css?inline";

type SubmenuId = "observatorio" | "cfem" | "aplicacao" | "dimensoes" | null;

export function HomePage() {
  useEstilo(homeCss, "home");
  useCabecalho(
    "Observatório da CFEM",
    "Observatório da CFEM: arrecadação, distribuição e aplicação dos recursos da mineração em Parauapebas e Canaã dos Carajás.",
  );

  const [submenuAberto, setSubmenuAberto] = useState<SubmenuId>(null);
  const [gavetaAberta, setGavetaAberta] = useState(false);
  const [resumoCfem, setResumoCfem] = useState<ResumoCfemHome>({ disponivel: false });
  const [resumoSiconfi, setResumoSiconfi] = useState<ResumoHomeSiconfi>({
    receitaCfemDisponivel: false,
    despesaDisponivel: false,
  });
  const menuRef = useRef<HTMLElement>(null);
  const abrirMenuRef = useRef<HTMLButtonElement>(null);
  const faixaRef = useRef<HTMLElement>(null);
  const fundoFaixaRef = useRef<HTMLDivElement>(null);
  const { hash } = useLocation();

  // Carrega resumo de CFEM e SICONFI (cards 1 a 4) pelas rotas de agregação e resumo (RN-ENT-01 / F4 / F29)
  useEffect(() => {
    const controller = new AbortController();
    const foco = [IBGE_PARAUAPEBAS, IBGE_CANAA];
    Promise.allSettled([
      buscarAgregacao(
        "cfem_arrecadada",
        { agrupar: ["periodo"], ano_inicio: 2022, municipio_id: foco },
        controller.signal,
      ),
      buscarAgregacao(
        "cfem_estimada",
        { categoria: "municipio", agrupar: ["categoria"], ano_inicio: 2022, municipio_id: foco },
        controller.signal,
      ),
      buscarResumo("cfem_arrecadada", { municipio_id: foco }, controller.signal),
      buscarResumo("receita_cfem_declarada", { somar_municipios: true, municipio_id: foco }, controller.signal),
      buscarResumo(
        "despesa_funcao_liquidada",
        { somar_municipios: true, categoria: "total", municipio_id: foco },
        controller.signal,
      ),
    ]).then(([rArrec, rCota, rCfemResumo, rRecResumo, rDespResumo]) => {
      if (controller.signal.aborted) return;
      const agregArrec = rArrec.status === "fulfilled" ? rArrec.value : null;
      const agregCota = rCota.status === "fulfilled" ? rCota.value : null;
      const resumoCfemAnual = rCfemResumo.status === "fulfilled" ? rCfemResumo.value : null;
      const resumoRec = rRecResumo.status === "fulfilled" ? rRecResumo.value : null;
      const resumoDesp = rDespResumo.status === "fulfilled" ? rDespResumo.value : null;
      setResumoCfem(extrairResumoCfemHome(agregArrec, agregCota, resumoCfemAnual));
      setResumoSiconfi(extrairResumoHomeSiconfi(resumoRec, resumoDesp));
    });
    return () => controller.abort();
  }, []);

  // Scroll automático quando vem de outra página com âncora (ex.: /#dinheiro, /#dimensoes, /#faq)
  useEffect(() => {
    if (!hash) return;
    const alvo = document.getElementById(hash.slice(1));
    if (alvo) alvo.scrollIntoView();
  }, [hash]);

  // Fechar submenus ao clicar fora, pressionar Escape ou redimensionar para desktop
  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setSubmenuAberto(null);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setSubmenuAberto(null);
      setGavetaAberta((aberta) => {
        if (aberta) {
          requestAnimationFrame(() => abrirMenuRef.current?.focus());
        }
        return false;
      });
    };
    const mq = window.matchMedia("(min-width: 1121px)");
    const onMqChange = (m: MediaQueryListEvent) => {
      if (m.matches) setGavetaAberta(false);
    };

    document.addEventListener("click", onDocClick);
    document.addEventListener("keydown", onKeyDown);
    mq.addEventListener("change", onMqChange);
    return () => {
      document.removeEventListener("click", onDocClick);
      document.removeEventListener("keydown", onKeyDown);
      mq.removeEventListener("change", onMqChange);
    };
  }, []);

  // Revelar ao rolar (.revelar -> .visivel)
  useEffect(() => {
    const els = [...document.querySelectorAll(".revelar")];
    const semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if ("IntersectionObserver" in window && !semMovimento) {
      const obs = new IntersectionObserver(
        (itens) =>
          itens.forEach((it) => {
            if (!it.isIntersecting) return;
            it.target.classList.add("visivel");
            obs.unobserve(it.target);
          }),
        { threshold: 0.08 },
      );
      els.forEach((el) => obs.observe(el));
      return () => obs.disconnect();
    }
    els.forEach((el) => el.classList.add("visivel"));
    return undefined;
  }, []);

  // Parallax da faixa da mineração
  useEffect(() => {
    const faixa = faixaRef.current;
    const fundo = fundoFaixaRef.current;
    const semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!faixa || !fundo || semMovimento) return;

    let pedido = false;
    let rafId = 0;
    const mover = () => {
      pedido = false;
      const r = faixa.getBoundingClientRect();
      const vh = window.innerHeight;
      if (r.bottom < -100 || r.top > vh + 100) return;
      const p = Math.max(-1, Math.min(1, (r.top + r.height / 2 - vh / 2) / (vh / 2 + r.height / 2)));
      fundo.style.transform = `translate3d(0, ${(p * 9).toFixed(2)}%, 0) scale(${(1.06 + 0.06 * Math.abs(p)).toFixed(3)})`;
    };
    const pedir = () => {
      if (!pedido) {
        pedido = true;
        rafId = requestAnimationFrame(mover);
      }
    };
    window.addEventListener("scroll", pedir, { passive: true });
    window.addEventListener("resize", pedir);
    mover();
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("scroll", pedir);
      window.removeEventListener("resize", pedir);
    };
  }, []);

  const alternarSubmenu = (id: Exclude<SubmenuId, null>) => {
    setSubmenuAberto((atual) => (atual === id ? null : id));
  };

  return (
    <>
      <a className="pular" href="#conteudo">
        Ir para o conteúdo
      </a>

      {/* ============================== Cabeçalho ============================== */}
      <header className="topo" id="topo">
        <div className="topo-linha">
          <a className="marca-logo" href="#inicio">
            <img src="/img/logo-observatorio-cfem.png" alt="Observatório da CFEM" width={640} height={235} />
          </a>

          <nav className="menu" aria-label="Menu principal" ref={menuRef}>
            <ul>
              <li>
                <a className="menu-item" href="#inicio">
                  Início
                </a>
              </li>
              <li>
                <button
                  className="menu-item"
                  type="button"
                  aria-expanded={submenuAberto === "observatorio"}
                  aria-controls="sub-observatorio"
                  onClick={(e) => {
                    e.stopPropagation();
                    alternarSubmenu("observatorio");
                  }}
                >
                  O Observatório{" "}
                  <svg
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M6 9l6 6 6-6" />
                  </svg>
                </button>
                <div className="submenu" id="sub-observatorio" hidden={submenuAberto !== "observatorio"}>
                  <p className="submenu-desc">Quem somos e o que fazemos</p>
                  <a className="sub-item" href="#sobre" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Sobre</b>
                      <small>Gestão transparente dos recursos minerais</small>
                    </span>
                  </a>
                  <a className="sub-item" href="#plataforma" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Plataforma</b>
                      <small>Painéis, assistente, relatórios e participação</small>
                    </span>
                  </a>
                  <a className="sub-item" href="#municipios" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Municípios</b>
                      <small>Parauapebas e Canaã dos Carajás</small>
                    </span>
                  </a>
                  <a className="sub-item" href="#faq" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Perguntas frequentes</b>
                      <small>O que é a CFEM, quem paga, como é calculada e dividida</small>
                    </span>
                  </a>
                </div>
              </li>
              <li>
                <button
                  className="menu-item"
                  type="button"
                  aria-expanded={submenuAberto === "cfem"}
                  aria-controls="sub-cfem"
                  onClick={(e) => {
                    e.stopPropagation();
                    alternarSubmenu("cfem");
                  }}
                >
                  CFEM{" "}
                  <svg
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M6 9l6 6 6-6" />
                  </svg>
                </button>
                <div className="submenu" id="sub-cfem" hidden={submenuAberto !== "cfem"}>
                  <p className="submenu-desc">Quanto a mineração gera e como a lei divide</p>
                  <Link
                    className="sub-item"
                    to="/dimensao-economica?tema=precos"
                    onClick={() => setSubmenuAberto(null)}
                  >
                    <span>
                      <b>Análise da arrecadação</b>
                      <small>Valor recolhido pelas mineradoras, por município, ano e substância</small>
                    </span>
                    <span className="selo">Disponível</span>
                  </Link>
                  <Link
                    className="sub-item"
                    to="/dimensao-economica?tema=financas"
                    onClick={() => setSubmenuAberto(null)}
                  >
                    <span>
                      <b>Análise da distribuição</b>
                      <small>Município produtor, Governo do Pará, municípios afetados e União</small>
                    </span>
                    <span className="selo">Disponível</span>
                  </Link>
                </div>
              </li>
              <li>
                <button
                  className="menu-item"
                  type="button"
                  aria-expanded={submenuAberto === "aplicacao"}
                  aria-controls="sub-aplicacao"
                  onClick={(e) => {
                    e.stopPropagation();
                    alternarSubmenu("aplicacao");
                  }}
                >
                  Aplicação dos recursos{" "}
                  <svg
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M6 9l6 6 6-6" />
                  </svg>
                </button>
                <div className="submenu" id="sub-aplicacao" hidden={submenuAberto !== "aplicacao"}>
                  <p className="submenu-desc">
                    O que as prefeituras fazem com o dinheiro (receitas e despesas declaradas ao Siconfi)
                  </p>
                  <Link
                    className="sub-item"
                    to="/dimensao-economica?tema=financas"
                    onClick={() => setSubmenuAberto(null)}
                  >
                    <span>
                      <b>Receitas</b>
                      <small>Composição da receita, peso da CFEM e impostos próprios</small>
                    </span>
                    <span className="selo breve">Protótipo</span>
                  </Link>
                  <Link
                    className="sub-item"
                    to="/dimensao-economica?tema=gasto"
                    onClick={() => setSubmenuAberto(null)}
                  >
                    <span>
                      <b>Despesas por função e subfunção</b>
                      <small>Explorador do gasto: saúde, educação, urbanismo, saneamento…</small>
                    </span>
                    <span className="selo breve">Protótipo</span>
                  </Link>
                  <span className="sub-item desativado" aria-disabled="true">
                    <span>
                      <b>Repasse × gasto</b>
                      <small>Cota da CFEM comparada ao gasto de cada área, por ano e por habitante</small>
                    </span>
                    <span className="selo breve">Em breve</span>
                  </span>
                </div>
              </li>
              <li>
                <button
                  className="menu-item"
                  type="button"
                  aria-expanded={submenuAberto === "dimensoes"}
                  aria-controls="sub-dimensoes"
                  onClick={(e) => {
                    e.stopPropagation();
                    alternarSubmenu("dimensoes");
                  }}
                >
                  Dimensões{" "}
                  <svg
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M6 9l6 6 6-6" />
                  </svg>
                </button>
                <div className="submenu" id="sub-dimensoes" hidden={submenuAberto !== "dimensoes"}>
                  <p className="submenu-desc">Gasto e resultado em quatro grandes dimensões</p>
                  <Link className="sub-item" to="/dimensao-social" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Social</b>
                      <small>Emprego e renda, saúde, educação, pobreza, segurança</small>
                    </span>
                    <span className="selo breve">Protótipo</span>
                  </Link>
                  <Link className="sub-item" to="/dimensao-economica" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Econômica</b>
                      <small>Atividades produtivas, PIB, finanças municipais, investimento</small>
                    </span>
                    <span className="selo breve">Protótipo</span>
                  </Link>
                  <Link className="sub-item" to="/dimensao-ambiental" onClick={() => setSubmenuAberto(null)}>
                    <span>
                      <b>Ambiental</b>
                      <small>Uso do território, emissões, saneamento, vegetação, resíduos</small>
                    </span>
                    <span className="selo breve">Protótipo</span>
                  </Link>
                  <Link
                    className="sub-item"
                    to="/dimensao-institucional"
                    onClick={() => setSubmenuAberto(null)}
                  >
                    <span>
                      <b>Institucional</b>
                      <small>Gestão pública, legislação, capacidade, conselhos, transparência</small>
                    </span>
                    <span className="selo breve">Protótipo</span>
                  </Link>
                </div>
              </li>
              <li>
                <span className="menu-item" aria-disabled="true" title="Em breve" style={{ cursor: "default" }}>
                  Metodologia
                </span>
              </li>
            </ul>
          </nav>

          <Link className="botao botao-primario" to="/dimensao-economica">
            Acessar a plataforma
          </Link>
          <button
            ref={abrirMenuRef}
            className="abrir-menu"
            type="button"
            aria-expanded={gavetaAberta}
            aria-controls="gaveta"
            aria-label={gavetaAberta ? "Fechar o menu" : "Abrir o menu"}
            onClick={() => setGavetaAberta((v) => !v)}
          >
            <svg
              className="icone-abrir"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              aria-hidden="true"
              style={gavetaAberta ? { display: "none" } : undefined}
            >
              <path d="M4 7h16M4 12h16M4 17h16" />
            </svg>
            <svg
              className="icone-fechar"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              aria-hidden="true"
              style={!gavetaAberta ? { display: "none" } : undefined}
            >
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </div>

        {/* menu do celular */}
        <div className="gaveta" id="gaveta" hidden={!gavetaAberta}>
          <div className="gaveta-dentro">
            <a className="direto" href="#inicio" onClick={() => setGavetaAberta(false)}>
              Início
            </a>
            <details>
              <summary>
                O Observatório{" "}
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 9l6 6 6-6" />
                </svg>
              </summary>
              <a className="sub-item" href="#sobre" onClick={() => setGavetaAberta(false)}>
                <span>
                  <b>Sobre</b>
                </span>
              </a>
              <a className="sub-item" href="#plataforma" onClick={() => setGavetaAberta(false)}>
                <span>
                  <b>Plataforma</b>
                </span>
              </a>
              <a className="sub-item" href="#municipios" onClick={() => setGavetaAberta(false)}>
                <span>
                  <b>Municípios</b>
                </span>
              </a>
              <a className="sub-item" href="#faq" onClick={() => setGavetaAberta(false)}>
                <span>
                  <b>Perguntas frequentes</b>
                </span>
              </a>
            </details>
            <details open>
              <summary>
                CFEM{" "}
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 9l6 6 6-6" />
                </svg>
              </summary>
              <Link
                className="sub-item"
                to="/dimensao-economica?tema=precos"
                onClick={() => setGavetaAberta(false)}
              >
                <span>
                  <b>Análise da arrecadação</b>
                </span>
                <span className="selo">Disponível</span>
              </Link>
              <Link
                className="sub-item"
                to="/dimensao-economica?tema=financas"
                onClick={() => setGavetaAberta(false)}
              >
                <span>
                  <b>Análise da distribuição</b>
                </span>
                <span className="selo">Disponível</span>
              </Link>
            </details>
            <details>
              <summary>
                Aplicação dos recursos{" "}
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 9l6 6 6-6" />
                </svg>
              </summary>
              <Link
                className="sub-item"
                to="/dimensao-economica?tema=financas"
                onClick={() => setGavetaAberta(false)}
              >
                <span>
                  <b>Receitas</b>
                </span>
                <span className="selo breve">Protótipo</span>
              </Link>
              <Link
                className="sub-item"
                to="/dimensao-economica?tema=gasto"
                onClick={() => setGavetaAberta(false)}
              >
                <span>
                  <b>Despesas por função</b>
                </span>
                <span className="selo breve">Protótipo</span>
              </Link>
              <span className="sub-item desativado" aria-disabled="true">
                <span>
                  <b>Repasse × gasto</b>
                </span>
                <span className="selo breve">Em breve</span>
              </span>
            </details>
            <details>
              <summary>
                Dimensões{" "}
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 9l6 6 6-6" />
                </svg>
              </summary>
              <div className="eixos-mini">
                <Link
                  className="eixo-mini"
                  to="/dimensao-social"
                  style={{ background: "var(--social-fundo)", color: "#0b5f66" }}
                  onClick={() => setGavetaAberta(false)}
                >
                  Social
                </Link>
                <Link
                  className="eixo-mini"
                  to="/dimensao-economica"
                  style={{ background: "var(--economica-fundo)", color: "#7a5400" }}
                  onClick={() => setGavetaAberta(false)}
                >
                  Econômica
                </Link>
                <Link
                  className="eixo-mini"
                  to="/dimensao-ambiental"
                  style={{ background: "var(--ambiental-fundo)", color: "#24603d" }}
                  onClick={() => setGavetaAberta(false)}
                >
                  Ambiental
                </Link>
                <Link
                  className="eixo-mini"
                  to="/dimensao-institucional"
                  style={{ background: "var(--institucional-fundo)", color: "#3b4863" }}
                  onClick={() => setGavetaAberta(false)}
                >
                  Institucional
                </Link>
              </div>
            </details>
            <span
              className="direto"
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                minHeight: "48px",
                fontWeight: 700,
                color: "var(--ink-2)",
                borderBottom: "1px solid var(--grid)",
              }}
            >
              Metodologia <span className="selo breve">Em breve</span>
            </span>
            <Link
              className="botao botao-primario"
              to="/dimensao-economica"
              style={{ width: "100%", marginTop: "16px" }}
              onClick={() => setGavetaAberta(false)}
            >
              Acessar a plataforma
            </Link>
          </div>
        </div>
      </header>

      <main id="conteudo">
        {/* ============================== Hero ============================== */}
        <section className="hero" id="inicio">
          <HeroCanvas />
          <div className="hero-content">
            <div className="hero-badge">
              <span className="hero-badge-dot" />
              Apoiado pela Vale · PEA · Parauapebas · Canaã dos Carajás
            </div>
            <h1 className="hero-h1">
              Participe.
              <br />
              <span className="hl-gold">Acompanhe.</span> Transforme.
            </h1>
            <p className="hero-lead">
              O Observatório da CFEM é uma plataforma digital dedicada a monitorar, analisar e tornar públicos os
              recursos da Compensação Financeira pela Exploração de Recursos Minerais nos municípios de Parauapebas e
              Canaã dos Carajás.
            </p>
            <div className="hero-btns">
              <Link to="/dimensao-economica" className="btn-pill">
                Explorar a plataforma
              </Link>
              <a href="#dinheiro" className="btn-pill-outline">
                Siga o dinheiro
              </a>
            </div>
            <div className="stats">
              <div className="stat">
                <span className="stat-val">11+</span>
                <span className="stat-label">Objetivos estratégicos</span>
              </div>
              <div className="stat">
                <span className="stat-val gold">4</span>
                <span className="stat-label">Dimensões de análise</span>
              </div>
              <div className="stat">
                <span className="stat-val">2</span>
                <span className="stat-label">Municípios monitorados</span>
              </div>
              <div className="stat">
                <span className="stat-val gold">IA</span>
                <span className="stat-label">
                  Assistente para conversar
                  <br />
                  com os dados
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* ============================== Siga o dinheiro ============================== */}
        <section className="secao" id="dinheiro" aria-labelledby="titulo-dinheiro">
          <div className="conteiner">
            <div className="cabeca revelar">
              <div className="sobrelinha">Siga o dinheiro</div>
              <h2 id="titulo-dinheiro">Do recurso mineral aos recursos financeiros</h2>
              <p className="lead">
                O Observatório acompanha o dinheiro da mineração em cinco degraus: quanto foi arrecadado, quanto
                deveria chegar às prefeituras, quanto chegou, onde foi gasto e o que mudou no município.
              </p>
            </div>
            <ol className="cadeia">
              <li className="degrau revelar">
                <div className="degrau-topo">
                  <span className="degrau-n">1</span>
                  <span className={`selo${resumoCfem.disponivel ? "" : " breve"}`}>
                    {resumoCfem.disponivel ? "Dados oficiais" : "Em atualização"}
                  </span>
                </div>
                <small>Quanto a mineração gerou?</small>
                <h3>Arrecadado</h3>
                <span className="valor">
                  {resumoCfem.disponivel && resumoCfem.totalArrecadado !== undefined
                    ? formatarReaisAbreviado(resumoCfem.totalArrecadado)
                    : "Ver no painel"}
                </span>
                <p>
                  {resumoCfem.disponivel && resumoCfem.anoInicio && resumoCfem.anoFim
                    ? `Parauapebas e Canaã · soma nominal de ${resumoCfem.anoInicio} a ${resumoCfem.anoFim}${resumoCfem.provisorio ? " (inclui ano em aberto)" : ""} · Agência Nacional de Mineração`
                    : "Parauapebas e Canaã · dados oficiais (Agência Nacional de Mineração)"}
                </p>
                <Link to="/dimensao-economica?tema=precos">Ver a arrecadação →</Link>
              </li>
              <li className="degrau revelar">
                <div className="degrau-topo">
                  <span className="degrau-n">2</span>
                  <span className={`selo${resumoCfem.disponivel ? "" : " breve"}`}>
                    {resumoCfem.disponivel ? "Estimativa legal" : "Em atualização"}
                  </span>
                </div>
                <small>Quanto deveria chegar às prefeituras?</small>
                <h3>Cota municipal</h3>
                <span className="valor">
                  {resumoCfem.disponivel && resumoCfem.cotaEstimada60 !== undefined
                    ? formatarReaisAbreviado(resumoCfem.cotaEstimada60)
                    : "65% / 60% da CFEM"}
                </span>
                <p>
                  {resumoCfem.disponivel && resumoCfem.anoInicio && resumoCfem.anoFim
                    ? resumoCfem.anoInicio <= 2017
                      ? `65% até 2017 e 60% desde 2018 (${resumoCfem.anoInicio}–${resumoCfem.anoFim}) · estimativa pela regra legal`
                      : `60% do arrecadado (${resumoCfem.anoInicio}–${resumoCfem.anoFim}) · estimativa pela regra vigente desde 2018`
                    : "65% até 2017 e 60% a partir de 2018 · estimativa pela regra legal de repartição da CFEM"}
                </p>
                <Link to="/dimensao-economica?tema=financas">Ver a distribuição →</Link>
              </li>
              <li className="degrau revelar">
                <div className="degrau-topo">
                  <span className="degrau-n">3</span>
                  <span className={`selo${resumoSiconfi.receitaCfemDisponivel ? "" : " breve"}`}>
                    {resumoSiconfi.receitaCfemDisponivel ? "Dados oficiais" : "Em atualização"}
                  </span>
                </div>
                <small>Quanto chegou de fato?</small>
                <h3>Receita declarada</h3>
                <span className="valor">
                  {resumoSiconfi.receitaCfemDisponivel && resumoSiconfi.receitaCfemTotal !== undefined
                    ? formatarReaisAbreviado(resumoSiconfi.receitaCfemTotal)
                    : "Siconfi"}
                </span>
                <p>
                  {resumoSiconfi.receitaCfemDisponivel &&
                  resumoSiconfi.receitaCfemAnoInicio &&
                  resumoSiconfi.receitaCfemAnoFim
                    ? `CFEM declarada por Parauapebas e Canaã (${resumoSiconfi.receitaCfemAnoInicio}–${resumoSiconfi.receitaCfemAnoFim}) · Siconfi`
                    : "Receita de CFEM registrada pelas prefeituras no Tesouro Nacional"}
                </p>
                <Link to="/dimensao-economica?tema=financas">Ver as receitas →</Link>
              </li>
              <li className="degrau revelar">
                <div className="degrau-topo">
                  <span className="degrau-n">4</span>
                  <span className={`selo${resumoSiconfi.despesaDisponivel ? "" : " breve"}`}>
                    {resumoSiconfi.despesaDisponivel ? "Dados oficiais" : "Em atualização"}
                  </span>
                </div>
                <small>Onde foi gasto?</small>
                <h3>Despesa por função</h3>
                <span className="valor">
                  {resumoSiconfi.despesaDisponivel && resumoSiconfi.despesaTotalUltimoAno !== undefined
                    ? formatarReaisAbreviado(resumoSiconfi.despesaTotalUltimoAno)
                    : "Siconfi"}
                </span>
                <p>
                  {resumoSiconfi.despesaDisponivel && resumoSiconfi.despesaUltimoAno
                    ? `Despesa liquidada total de Parauapebas e Canaã em ${resumoSiconfi.despesaUltimoAno} · Siconfi`
                    : "Funções e subfunções do orçamento municipal: saúde, educação, segurança…"}
                </p>
                <Link to="/dimensao-economica?tema=gasto">Explorar as despesas →</Link>
              </li>
              <li className="degrau revelar">
                <div className="degrau-topo">
                  <span className="degrau-n">5</span>
                  <span className="selo breve">Protótipo</span>
                </div>
                <small>O que mudou no município?</small>
                <h3>Resultados</h3>
                <span className="valor">4 dimensões</span>
                <p>Indicadores sociais, econômicos, ambientais e institucionais</p>
                <a href="#dimensoes">Conhecer as dimensões →</a>
              </li>
            </ol>
          </div>
        </section>

        {/* ============================== Sobre ============================== */}
        <section className="secao branca" id="sobre" aria-labelledby="titulo-sobre">
          <div className="conteiner sobre">
            <div className="revelar">
              <div className="sobrelinha">Sobre o Observatório</div>
              <h2 id="titulo-sobre">Gestão transparente dos recursos minerais</h2>
              <p className="lead">
                Integrado ao Programa de Educação Ambiental (PEA) e apoiado pela Vale, o Observatório oferece à
                sociedade instrumentos concretos para acompanhar, analisar e influenciar a aplicação das compensações
                financeiras nos territórios de Parauapebas e Canaã dos Carajás.
              </p>
              <div className="etiquetas">
                <span className="etiqueta cheia">Transparência fiscal</span>
                <span className="etiqueta">Controle social</span>
                <span className="etiqueta">Análise territorial</span>
                <span className="etiqueta">IA ética</span>
                <span className="etiqueta">Educação ambiental</span>
                <span className="etiqueta">Dados abertos</span>
              </div>
            </div>
            <div className="cartoes-sobre revelar">
              <div className="cartao">
                <div className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21" />
                    <line x1="9" y1="3" x2="9" y2="18" />
                    <line x1="15" y1="6" x2="15" y2="21" />
                  </svg>
                </div>
                <h3>Mapas interativos</h3>
                <p>Indicadores por jurisdição e bairro, com espacialização territorial dos dados da CFEM.</p>
              </div>
              <div className="cartao">
                <div className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <polyline points="22 7 13.5 15.5 8.5 10.5 2 17" />
                    <polyline points="16 7 22 7 22 13" />
                  </svg>
                </div>
                <h3>Análise estatística</h3>
                <p>Correlações, séries históricas e visualizações interativas dos recursos minerais.</p>
              </div>
              <div className="cartao">
                <div className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="16" y1="13" x2="8" y2="13" />
                    <line x1="16" y1="17" x2="8" y2="17" />
                  </svg>
                </div>
                <h3>Relatórios sob medida</h3>
                <p>Documentos técnicos personalizados para cidadãos, gestores e pesquisadores.</p>
              </div>
              <div className="cartao">
                <div className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <circle cx="9" cy="21" r="1" />
                    <circle cx="20" cy="21" r="1" />
                    <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6" />
                  </svg>
                </div>
                <h3>Iniciativas locais</h3>
                <p>Marketplace de projetos comunitários para fortalecer o desenvolvimento sustentável.</p>
              </div>
            </div>
          </div>
        </section>

        {/* ============================== Dimensões ============================== */}
        <section className="secao" id="dimensoes" aria-labelledby="titulo-dimensoes">
          <div className="conteiner">
            <div className="cabeca revelar">
              <div className="sobrelinha">Dimensões de análise</div>
              <h2 id="titulo-dimensoes">Quatro dimensões para avaliar o desenvolvimento municipal</h2>
              <p className="lead">
                Cada dimensão vai cruzar o gasto das prefeituras por função e subfunção (Siconfi) com indicadores de
                resultado, a partir da cota da CFEM que deveria chegar a cada município.
              </p>
            </div>
            <div className="eixos">
              <article className="eixo social revelar">
                <span className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <circle cx="9" cy="8" r="3.2" />
                    <path d="M3.5 19c0-3 2.5-5.2 5.5-5.2s5.5 2.2 5.5 5.2" />
                    <circle cx="17" cy="9" r="2.4" />
                    <path d="M15.5 13.9c2.6-.4 5 1.4 5 4.6" />
                  </svg>
                </span>
                <h3>Social</h3>
                <ul>
                  <li>Emprego e renda</li>
                  <li>Saúde pública</li>
                  <li>Educação</li>
                  <li>Pobreza e vulnerabilidade</li>
                  <li>Segurança e violência</li>
                </ul>
                <p className="fontes">
                  Fontes previstas: Siconfi, RAIS/CAGED, DATASUS, INEP, CadÚnico, Atlas da Violência
                </p>
                <Link className="botao botao-borda" to="/dimensao-social">
                  Ver o protótipo
                </Link>
              </article>
              <article className="eixo economica revelar">
                <span className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M12 3v18" />
                    <path d="M16.5 7.5c0-1.7-2-3-4.5-3s-4.5 1.3-4.5 3 1.6 2.6 4.5 3.2 4.5 1.6 4.5 3.3-2 3-4.5 3-4.5-1.3-4.5-3" />
                  </svg>
                </span>
                <h3>Econômica</h3>
                <ul>
                  <li>Atividades produtivas</li>
                  <li>Crescimento econômico</li>
                  <li>Finanças municipais</li>
                  <li>Distribuição da CFEM</li>
                  <li>Investimento público</li>
                </ul>
                <p className="fontes">Fontes previstas: IBGE (PIB municipal), Siconfi, ANM</p>
                <Link className="botao botao-borda" to="/dimensao-economica">
                  Ver o protótipo
                </Link>
                <Link
                  className="botao botao-primario"
                  to="/dimensao-economica?tema=financas"
                  style={{ marginTop: 0 }}
                >
                  Ver a distribuição
                </Link>
              </article>
              <article className="eixo ambiental revelar">
                <span className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M12 21v-7" />
                    <path d="M12 14c-4 0-6-3-6-6.5C6 5 8.5 3 12 3s6 2 6 4.5C18 11 16 14 12 14z" />
                  </svg>
                </span>
                <h3>Ambiental</h3>
                <ul>
                  <li>Uso do território</li>
                  <li>Emissões de gases</li>
                  <li>Saneamento básico</li>
                  <li>Cobertura vegetal</li>
                  <li>Gestão de resíduos</li>
                </ul>
                <p className="fontes">Fontes previstas: MapBiomas, SEEG, SNIS, Siconfi</p>
                <Link className="botao botao-borda" to="/dimensao-ambiental">
                  Ver o protótipo
                </Link>
              </article>
              <article className="eixo institucional revelar">
                <span className="icone">
                  <svg
                    width="26"
                    height="26"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <rect x="3.5" y="7.5" width="17" height="12" rx="2" />
                    <path d="M9 7.5V5.5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5.5v2" />
                    <path d="M9.5 7.5v12M14.5 7.5v12" />
                  </svg>
                </span>
                <h3>Institucional</h3>
                <ul>
                  <li>Organização da gestão pública</li>
                  <li>Legislação sobre a CFEM</li>
                  <li>Capacidade administrativa</li>
                  <li>Conselhos e participação</li>
                  <li>Transparência fiscal</li>
                </ul>
                <p className="fontes">Fontes previstas: IBGE (MUNIC), Tesouro Nacional, legislação municipal</p>
                <Link className="botao botao-borda" to="/dimensao-institucional">
                  Ver o protótipo
                </Link>
              </article>
            </div>
          </div>
        </section>

        {/* ============================== Plataforma ============================== */}
        <section className="secao branca" id="plataforma" aria-labelledby="titulo-plataforma">
          <div className="conteiner">
            <div className="cabeca revelar">
              <div className="sobrelinha">Funcionalidades da plataforma</div>
              <h2 id="titulo-plataforma">Ferramentas para uma cidadania informada</h2>
              <p className="lead">
                A plataforma reúne tecnologia, dados e educação em uma interface acessível para todos os perfis de
                usuários.
              </p>
            </div>
            <div className="funcoes">
              <article className="funcao revelar">
                <div className="icone">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <rect x="18" y="3" width="4" height="18" />
                    <rect x="10" y="8" width="4" height="13" />
                    <rect x="2" y="13" width="4" height="8" />
                  </svg>
                </div>
                <h3>Painéis interativos e mapas</h3>
                <p>
                  Visualizações dinâmicas da arrecadação e da distribuição da CFEM, com filtros por período, município,
                  substância e comparação com as médias da região, do Pará e do Brasil.
                </p>
                <div className="rodape-funcao">
                  <span className="selo">Disponível</span>
                  <Link to="/dimensao-economica">Abrir os painéis →</Link>
                </div>
              </article>
              <article className="funcao revelar">
                <div className="icone">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <rect x="3" y="8" width="18" height="13" rx="2" />
                    <path d="M9 8V6a3 3 0 0 1 6 0v2" />
                    <circle cx="9" cy="14" r="1" fill="currentColor" />
                    <circle cx="15" cy="14" r="1" fill="currentColor" />
                    <path d="M9 18h6" />
                  </svg>
                </div>
                <h3>Assistente de inteligência artificial</h3>
                <p>
                  IA ética e explicável, alimentada por dados validados, para responder perguntas e resumir informações
                  com total transparência.
                </p>
                <div className="rodape-funcao">
                  <span className="selo breve">Demonstração</span>
                  <span className="chip">IA responsável</span>
                </div>
              </article>
              <article className="funcao revelar">
                <div className="icone">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="16" y1="13" x2="8" y2="13" />
                    <line x1="16" y1="17" x2="8" y2="17" />
                  </svg>
                </div>
                <h3>Relatórios personalizados</h3>
                <p>
                  Documentos técnicos sob medida para cidadãos, conselhos, gestores públicos, educadores e
                  pesquisadores.
                </p>
                <div className="rodape-funcao">
                  <span className="selo breve">Em breve</span>
                  <span className="chip">Exportação de dados</span>
                </div>
              </article>
              <article className="funcao revelar">
                <div className="icone">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                  </svg>
                </div>
                <h3>Canais de participação social</h3>
                <p>
                  Espaços de escuta ativa, consultas públicas e acompanhamento de demandas comunitárias, alinhados ao
                  PEA.
                </p>
                <div className="rodape-funcao">
                  <span className="selo breve">Em breve</span>
                  <span className="chip">Controle social</span>
                </div>
              </article>
              <article className="funcao revelar">
                <div className="icone">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z" />
                    <line x1="3" y1="6" x2="21" y2="6" />
                    <path d="M16 10a4 4 0 0 1-8 0" />
                  </svg>
                </div>
                <h3>Marketplace de iniciativas locais</h3>
                <p>
                  Divulgação de projetos comunitários, fortalecendo o desenvolvimento sustentável e a articulação entre
                  atores locais.
                </p>
                <div className="rodape-funcao">
                  <span className="selo breve">Em breve</span>
                  <span className="chip">Economia local</span>
                </div>
              </article>
              <article className="funcao revelar">
                <div className="icone">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M22 10v6M2 10l10-5 10 5-10 5z" />
                    <path d="M6 12v5c3 3 9 3 12 0v-5" />
                  </svg>
                </div>
                <h3>Programa de qualificação</h3>
                <p>
                  Ações formativas, cartilhas e vídeos educativos para comunidades e lideranças, desenvolvendo letramento
                  digital e capacidade analítica.
                </p>
                <div className="rodape-funcao">
                  <span className="selo breve">Em breve</span>
                  <span className="chip">Educação ambiental</span>
                </div>
              </article>
            </div>
          </div>
        </section>

        {/* ============================== Vale ============================== */}
        <section className="faixa-mineracao" aria-label="Apoio" ref={faixaRef}>
          <div className="faixa-mineracao-fundo" aria-hidden="true" ref={fundoFaixaRef}>
            <img src="/img/mineracao.jpg" alt="" loading="lazy" decoding="async" />
          </div>
          <p className="credito-foto">
            Fonte:{" "}
            <a
              href="https://vale.com/pt/w/operacao-do-complexo-minerario-de-carajas-completa-40-anos-com-foco-no-combate-as-mudancas-climaticas-1"
              target="_blank"
              rel="noopener"
            >
              https://vale.com/pt/w/operacao-do-complexo-minerario-de-carajas-completa-40-anos-com-foco-no-combate-as-mudancas-climaticas-1
            </a>{" "}
            | Foto: Breno Pompeu
          </p>
          <div className="conteiner revelar faixa-mineracao-conteudo">
            <div className="vale">
              <div className="vale-texto">
                <blockquote>
                  “O Observatório da CFEM representa um compromisso concreto com a transparência e o desenvolvimento
                  sustentável dos territórios onde a atividade minerária ocorre, colocando dados e inteligência a
                  serviço das comunidades.”
                </blockquote>
              </div>
              <div className="vale-logo">
                <img src="/img/Logotipo_Vale.svg.png" alt="Vale" />
                <span>Parceiro estratégico</span>
              </div>
            </div>
          </div>
        </section>

        {/* ============================== Municípios ============================== */}
        <section className="secao branca" id="municipios" aria-labelledby="titulo-municipios">
          <div className="conteiner">
            <div className="cabeca revelar">
              <div className="sobrelinha">Área de atuação</div>
              <h2 id="titulo-municipios">Dois municípios no coração da Amazônia</h2>
              <p className="lead">
                A riqueza mineral do território pertence à sua comunidade. O Observatório da CFEM existe para que você
                saiba como ela está sendo usada.
              </p>
            </div>
            <div className="municipios">
              <article className="municipio revelar" style={{ ["--cor" as string]: "#2a78d6" }}>
                <div className="municipio-topo">
                  <div>
                    <h3>Parauapebas</h3>
                    <div className="municipio-uf">Pará · Região de Integração do Carajás</div>
                  </div>
                  <span className="selo">2º do Brasil em CFEM em 2025</span>
                </div>
                <div className="municipio-dados">
                  <div>
                    <b>266 mil</b>
                    <span>habitantes (Censo 2022)</span>
                  </div>
                  <div>
                    <b>Ferro</b>
                    <span>99,6% da CFEM de 2022 a 2025</span>
                  </div>
                  <div>
                    <b>
                      {resumoCfem.disponivel &&
                      resumoCfem.parauapebasUltimoAno !== null &&
                      resumoCfem.parauapebasUltimoAno !== undefined
                        ? formatarReaisAbreviado(resumoCfem.parauapebasUltimoAno)
                        : "Ver no painel"}
                    </b>
                    <span>
                      {resumoCfem.disponivel && resumoCfem.ultimoAno
                        ? `de CFEM arrecadada em ${resumoCfem.ultimoAno}`
                        : "CFEM arrecadada (dados oficiais)"}
                    </span>
                  </div>
                </div>
                <p>
                  Sede das minas de ferro de Serra Norte, no Complexo de Carajás, Parauapebas foi o município que mais
                  arrecadou CFEM no Brasil em 2023 e 2024. O Observatório acompanha como esses recursos se convertem em
                  qualidade de vida para a população.
                </p>
              </article>
              <article className="municipio revelar" style={{ ["--cor" as string]: "#eb6834" }}>
                <div className="municipio-topo">
                  <div>
                    <h3>Canaã dos Carajás</h3>
                    <div className="municipio-uf">Pará · Região de Integração do Carajás</div>
                  </div>
                  <span className="selo">1º do Brasil em CFEM em 2025</span>
                </div>
                <div className="municipio-dados">
                  <div>
                    <b>77 mil</b>
                    <span>habitantes (Censo 2022)</span>
                  </div>
                  <div>
                    <b>Ferro e cobre</b>
                    <span>94,5% e 5,5% da CFEM de 2022 a 2025</span>
                  </div>
                  <div>
                    <b>
                      {resumoCfem.disponivel &&
                      resumoCfem.canaaUltimoAno !== null &&
                      resumoCfem.canaaUltimoAno !== undefined
                        ? formatarReaisAbreviado(resumoCfem.canaaUltimoAno)
                        : "Ver no painel"}
                    </b>
                    <span>
                      {resumoCfem.disponivel && resumoCfem.ultimoAno
                        ? `de CFEM arrecadada em ${resumoCfem.ultimoAno}`
                        : "CFEM arrecadada (dados oficiais)"}
                    </span>
                  </div>
                </div>
                <p>
                  Onde ficam a mina de ferro S11D e a mina de cobre do Sossego, Canaã quase triplicou de população entre
                  2010 e 2022 (de 26,7 mil para 77,1 mil habitantes). O Observatório mapeia os impactos
                  socioeconômicos e ambientais dessa expansão sobre o território e as comunidades.
                </p>
              </article>
            </div>
            <p className="nota-fonte">
              Fontes: Agência Nacional de Mineração (arrecadação da CFEM, valores nominais) e IBGE (Censo 2022).
            </p>
          </div>
        </section>

        {/* ============================== Perguntas frequentes ============================== */}
        <section className="secao" id="faq" aria-labelledby="titulo-faq">
          <div className="conteiner faq">
            <div className="faq-lado revelar">
              <div className="sobrelinha">Perguntas frequentes</div>
              <h2 id="titulo-faq">Entenda a CFEM</h2>
              <p className="lead">
                O que é, quem paga, como é calculada, para onde vai e em que pode ser usada a compensação financeira da
                mineração.
              </p>
              <Link className="botao botao-primario" to="/dimensao-economica">
                Ver os dados na plataforma
              </Link>
            </div>
            <div className="revelar">
              <div className="perguntas">
                <details className="pergunta" open>
                  <summary>
                    O que é a CFEM?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      A <b>Compensação Financeira pela Exploração de Recursos Minerais</b> é o que as mineradoras pagam
                      ao poder público pelo aproveitamento dos minérios, que pertencem à União. Ela está prevista na
                      Constituição de 1988 e funciona como os <i>royalties</i> da mineração: parte da riqueza retirada
                      do subsolo volta para a sociedade, principalmente para os municípios onde há produção.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Quem paga a CFEM?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>Paga quem explora o minério. A lei lista:</p>
                    <ul>
                      <li>o titular do direito minerário (a empresa ou pessoa autorizada a lavrar a jazida);</li>
                      <li>quem explora a jazida no lugar do titular, pagando ou não por isso, como em arrendamentos;</li>
                      <li>o primeiro comprador do minério extraído em garimpo (permissão de lavra garimpeira);</li>
                      <li>quem compra minério vendido em leilão público.</li>
                    </ul>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Como a CFEM é calculada?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      Na venda, a CFEM incide sobre a <b>receita bruta</b>, descontados os tributos sobre a
                      comercialização. Quando o minério é consumido ou exportado, usa-se um valor calculado a partir do
                      preço de mercado. Sobre essa base, aplica-se a alíquota de cada substância:
                    </p>
                    <table className="tabela-faq">
                      <thead>
                        <tr>
                          <th>Substância</th>
                          <th>Alíquota</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td>
                            Rochas, areias, cascalhos e saibros para uso imediato na construção civil; rochas
                            ornamentais; águas minerais e termais
                          </td>
                          <td>1%</td>
                        </tr>
                        <tr>
                          <td>Ouro</td>
                          <td>1,5%</td>
                        </tr>
                        <tr>
                          <td>Diamante e demais substâncias</td>
                          <td>2%</td>
                        </tr>
                        <tr>
                          <td>Bauxita, manganês, nióbio e sal-gema</td>
                          <td>3%</td>
                        </tr>
                        <tr>
                          <td>Ferro</td>
                          <td>3,5%</td>
                        </tr>
                      </tbody>
                    </table>
                    <p>
                      A alíquota do ferro pode ser reduzida pela ANM, excepcionalmente, para até 2% em minas de baixo
                      desempenho econômico. Como Parauapebas e Canaã produzem sobretudo ferro, é essa alíquota que mais
                      pesa na região.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Como a CFEM é distribuída?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>Desde 2018, pela Lei 13.540/2017, o valor arrecadado é dividido assim:</p>
                    <ul>
                      <li>
                        <b>60%</b> para o município produtor;
                      </li>
                      <li>
                        <b>15%</b> para o estado onde ocorre a produção;
                      </li>
                      <li>
                        <b>15%</b> para municípios afetados pela mineração, sem produção no seu território;
                      </li>
                      <li>
                        <b>10%</b> para a União: 7% para a ANM, 1% para o FNDCT, 1,8% para o CETEM e 0,2% para o IBAMA.
                      </li>
                    </ul>
                    <p>
                      Até 2017 a divisão era 65% para o município, 23% para o estado e 12% para a União, sem cota para
                      afetados. Veja os valores de cada destino na{" "}
                      <Link to="/dimensao-economica?tema=financas">Análise da distribuição</Link>.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Quem são os municípios afetados pela mineração?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      São municípios que não produzem minério, mas convivem com a atividade. A lei considera afetados os
                      municípios cortados por <b>ferrovias ou dutos</b> que transportam minério, os que têm{" "}
                      <b>operações portuárias</b> de embarque e desembarque de minério e os que abrigam{" "}
                      <b>estruturas de mineração</b>, como pilhas de estéril, barragens de rejeitos e instalações de
                      beneficiamento. A cota de 15% é repartida pela ANM entre esses municípios, que podem estar em
                      outros estados.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Em que a prefeitura pode usar o dinheiro da CFEM?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      Segundo a ANM, os recursos da CFEM{" "}
                      <b>não podem ser usados para pagar dívidas nem o quadro permanente de pessoal</b>. Devem ir para
                      projetos que, direta ou indiretamente, beneficiem a comunidade local, como melhorias de
                      infraestrutura, qualidade ambiental, saúde e educação.
                    </p>
                    <p>
                      A Lei 13.540/2017 também orienta que <b>pelo menos 20%</b> das cotas de estados e municípios sejam
                      aplicados, preferencialmente, em diversificação econômica, desenvolvimento mineral sustentável e
                      desenvolvimento científico e tecnológico. Isso importa porque o minério acaba: a CFEM é a chance
                      de preparar a economia local para depois da mineração.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Quais leis regulam a CFEM?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <ul>
                      <li>
                        <b>Constituição Federal de 1988</b>, art. 20, § 1º: garante a estados, municípios e União a
                        compensação pela exploração de recursos minerais.
                      </li>
                      <li>
                        <b>Lei 7.990/1989</b>: institui a compensação financeira.
                      </li>
                      <li>
                        <b>Lei 8.001/1990</b>: define os percentuais de distribuição (alterada pela Lei 9.993/2000 e
                        pela Lei 13.540/2017).
                      </li>
                      <li>
                        <b>Lei 13.540/2017</b>: muda a base de cálculo para a receita bruta, atualiza as alíquotas e
                        cria a cota dos municípios afetados.
                      </li>
                      <li>
                        <b>Decreto 9.407/2018</b>: regulamenta a distribuição aos municípios afetados.
                      </li>
                    </ul>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Por que o Observatório acompanha Parauapebas e Canaã dos Carajás?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      Porque são os dois municípios que mais arrecadam CFEM no Brasil
                      {resumoCfem.disponivel &&
                      resumoCfem.ultimoAno &&
                      resumoCfem.canaaUltimoAno != null &&
                      resumoCfem.parauapebasUltimoAno != null
                        ? `: em ${resumoCfem.ultimoAno}, Canaã dos Carajás arrecadou ${formatarReaisAbreviado(resumoCfem.canaaUltimoAno)} e Parauapebas, ${formatarReaisAbreviado(resumoCfem.parauapebasUltimoAno)}`
                        : " (os valores consolidados mais recentes estão disponíveis nos painéis oficiais do portal)"}
                      . Acompanhar como esse dinheiro é aplicado é central para o desenvolvimento da Região de
                      Integração do Carajás.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    De onde vêm os dados e de quanto em quanto tempo são atualizados?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      A arrecadação vem dos <a href="https://dadosabertos.anm.gov.br/CFEM/">dados abertos da ANM</a>, com
                      série desde 2003. A plataforma verifica o portal da ANM todos os dias e só publica dados novos
                      depois de conferir se estão completos. A distribuição é estimada aplicando a regra de cada ano ao
                      valor arrecadado. Os dados de receitas e despesas das prefeituras virão do Siconfi, do Tesouro
                      Nacional.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Os valores mostrados são os repasses que as prefeituras receberam?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      Ainda não. A <b>Análise da arrecadação</b> mostra o que as mineradoras pagaram. A{" "}
                      <b>Análise da distribuição</b> estima quanto cabe a cada destino pela regra legal, o que pode
                      diferir do valor efetivamente creditado (por prazos, retificações ou critérios próprios no caso dos
                      afetados). O próximo passo do Observatório é comparar essa estimativa com a receita que cada
                      prefeitura declarou ao Tesouro Nacional.
                    </p>
                  </div>
                </details>
                <details className="pergunta">
                  <summary>
                    Os valores são corrigidos pela inflação?
                    <span className="mais" aria-hidden="true">
                      <svg
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.4"
                        strokeLinecap="round"
                      >
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </span>
                  </summary>
                  <div className="resposta">
                    <p>
                      Não. Todos os valores estão em reais da época (valores nominais). Ao comparar anos distantes, como
                      2005 e 2025, lembre que a inflação do período reduz o poder de compra do dinheiro.
                    </p>
                  </div>
                </details>
              </div>
              <p className="faq-fontes">
                Fontes: Constituição Federal (art. 20, § 1º), Lei 7.990/1989, Lei 8.001/1990, Lei 13.540/2017, Decreto
                9.407/2018 e Agência Nacional de Mineração. Valores: arrecadação da CFEM (ANM), em reais nominais.
              </p>
            </div>
          </div>
        </section>
      </main>

      {/* ============================== Realização e rodapé ============================== */}
      <section className="realizacao" aria-label="Realização e execução">
        <div className="conteiner">
          <figure>
            <figcaption>Realização</figcaption>
            <img className="logo-vale" src="/img/Logotipo_Vale.svg.png" alt="Vale" width={1280} height={500} />
          </figure>
          <span className="divisor" aria-hidden="true" />
          <figure>
            <figcaption>Execução</figcaption>
            <div className="logos">
              <img
                className="logo-ufpa"
                src="/img/Brasao-UFPA-colorido.png"
                alt="Universidade Federal do Pará"
                width={298}
                height={420}
              />
              <img
                className="logo-lagem"
                src="/img/logo-lagem.png"
                alt="LAGEM: Laboratório de Estudos em Governança de Municípios Mineradores, UFPA"
                width={176}
                height={200}
              />
              <img
                className="logo-lamem"
                src="/img/logo-lamem.png"
                alt="LAMEM: Laboratório de Modelagem Estatístico-Matemático"
                width={170}
                height={200}
              />
              <img
                className="logo-labes"
                src="/img/logo-labes.png"
                alt="LABES: Laboratório de Engenharia de Software"
                width={270}
                height={120}
              />
            </div>
          </figure>
        </div>
      </section>

      <footer className="rodape">
        <div className="conteiner">
          <div>
            <b>Observatório da CFEM</b>
            <small>Parauapebas · Canaã dos Carajás · Pará · Brasil · Uma iniciativa Vale</small>
          </div>
          <nav aria-label="Rodapé">
            <a href="#sobre">Sobre</a>
            <a
              href={urlCsvDimensao("economica", { periodicidade: "anual", indicador: "cfem_arrecadada" })}
              download="observatorio-cfem_cfem_arrecadada.csv"
            >
              Dados abertos
            </a>
            <a href="#faq">Perguntas frequentes</a>
            <a href="#plataforma">Participação</a>
            <a href="#">Contato</a>
            <a href="#">Privacidade</a>
          </nav>
          <small>© 2025 PEA / Vale</small>
        </div>
      </footer>
    </>
  );
}
