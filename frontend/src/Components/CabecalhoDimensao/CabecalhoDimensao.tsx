import { Link } from "react-router-dom";
import { META_DIMENSOES, ORDEM_DIMENSOES, type MetaDimensao } from "../../Data/metaDimensoes";
import type { DimensaoId } from "../../Types/dimensao";

interface CabecalhoDimensaoProps {
  dimensaoId: DimensaoId;
  meta: MetaDimensao;
}

export function TopoDimensao() {
  return (
    <header style={{ background: "var(--surface)", borderBottom: "1px solid var(--rule)", position: "sticky", top: 0, zIndex: 10 }}>
      <div
        style={{
          maxWidth: "1280px",
          margin: "0 auto",
          padding: "10px 32px",
          display: "flex",
          alignItems: "center",
          gap: "32px",
          flexWrap: "wrap",
        }}
      >
        <Link to="/" style={{ display: "flex", textDecoration: "none" }}>
          <img
            src="/img/logo-observatorio-cfem.png"
            alt="Observatório da CFEM"
            style={{ height: "44px", width: "auto", display: "block" }}
          />
        </Link>
        <nav aria-label="Menu principal" style={{ flex: 1, minWidth: 0 }}>
          <ul
            className="nav-lista"
            style={{
              listStyle: "none",
              margin: 0,
              padding: 0,
              display: "flex",
              gap: "4px",
              flexWrap: "wrap",
              justifyContent: "flex-end",
            }}
          >
            <li>
              <Link
                to="/"
                style={{
                  display: "flex",
                  alignItems: "center",
                  minHeight: "44px",
                  padding: "0 14px",
                  fontWeight: 600,
                  color: "var(--ink-2)",
                  textDecoration: "none",
                }}
              >
                Início
              </Link>
            </li>
            <li>
              <Link
                to="/dimensao-economica?tema=precos"
                style={{
                  display: "flex",
                  alignItems: "center",
                  minHeight: "44px",
                  padding: "0 14px",
                  fontWeight: 600,
                  color: "var(--ink-2)",
                  textDecoration: "none",
                }}
              >
                CFEM
              </Link>
            </li>
            <li>
              <Link
                to="/#dinheiro"
                style={{
                  display: "flex",
                  alignItems: "center",
                  minHeight: "44px",
                  padding: "0 14px",
                  fontWeight: 600,
                  color: "var(--ink-2)",
                  textDecoration: "none",
                }}
              >
                Aplicação dos recursos
              </Link>
            </li>
            <li>
              <Link
                to="/#dimensoes"
                aria-current="page"
                style={{
                  display: "flex",
                  alignItems: "center",
                  minHeight: "44px",
                  padding: "0 14px",
                  fontWeight: 700,
                  color: "var(--marca)",
                  textDecoration: "none",
                  boxShadow: "inset 0 -3px 0 var(--marca)",
                }}
              >
                Dimensões
              </Link>
            </li>
            <li>
              <Link
                to="/#faq"
                style={{
                  display: "flex",
                  alignItems: "center",
                  minHeight: "44px",
                  padding: "0 14px",
                  fontWeight: 600,
                  color: "var(--ink-2)",
                  textDecoration: "none",
                }}
              >
                Metodologia
              </Link>
            </li>
          </ul>
        </nav>
      </div>
    </header>
  );
}

export function CabecalhoDimensao({ dimensaoId, meta }: CabecalhoDimensaoProps) {
  return (
    <>
      <nav aria-label="Você está em" style={{ fontSize: "13px", color: "var(--muted)", marginBottom: "16px" }}>
        <Link to="/">Início</Link> › Dimensões › <b style={{ color: "var(--ink)" }}>{meta.titulo}</b>
      </nav>

      <nav aria-label="Dimensões" style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "24px" }}>
        {ORDEM_DIMENSOES.map((id) => {
          const m = META_DIMENSOES[id];
          const atual = id === dimensaoId;
          return (
            <Link
              key={id}
              className="aba-eixo"
              to={`/dimensao-${id}`}
              aria-current={atual ? "page" : undefined}
              style={
                atual
                  ? {
                      display: "flex",
                      alignItems: "center",
                      gap: id === "social" ? "8px" : undefined,
                      minHeight: "44px",
                      padding: "0 16px",
                      borderRadius: "999px",
                      background: m.cor,
                      color: "var(--surface)",
                      fontWeight: 700,
                      textDecoration: "none",
                    }
                  : {
                      display: "flex",
                      alignItems: "center",
                      minHeight: "44px",
                      padding: "0 16px",
                      borderRadius: "999px",
                      background: "var(--surface)",
                      border: "1px solid var(--rule)",
                      color: "var(--ink-2)",
                      fontWeight: 600,
                      textDecoration: "none",
                    }
              }
            >
              {m.titulo}
            </Link>
          );
        })}
      </nav>

      <section style={{ display: "flex", gap: "20px", alignItems: "flex-start", flexWrap: "wrap", marginBottom: "20px" }}>
        <span
          style={{
            width: "64px",
            height: "64px",
            borderRadius: "14px",
            background: meta.corFundo,
            color: meta.cor,
            display: "grid",
            placeItems: "center",
            flex: "none",
          }}
        >
          {meta.icone}
        </span>
        <div style={{ flex: 1, minWidth: "280px" }}>
          <h1 style={{ margin: 0, fontSize: "34px", fontWeight: 800, letterSpacing: "-.02em" }}>
            Dimensão {meta.titulo}
          </h1>
          <p id="descricao-dimensao" style={{ margin: "6px 0 0", fontSize: "16px", color: "var(--ink-2)", maxWidth: "80ch" }}>
            {meta.descricao}
          </p>
        </div>
      </section>
    </>
  );
}
