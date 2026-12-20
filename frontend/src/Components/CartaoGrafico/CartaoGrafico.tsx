import { useEffect, useMemo, useRef } from "react";
import Plotly from "plotly.js-dist-min";
import { useAssistente } from "../Assistente/Assistente";
import { DESCRICOES } from "../../Data/descricoes";
import {
  avisoFora,
  configPlotly,
  figura,
  foraDoPeriodo,
  periodosProvisoriosVisiveis,
  registrarLocale,
  type EstadoFiltros,
} from "../../Utils/figuras";
import type { DimensaoId, Grafico, SerieDef } from "../../Types/dimensao";

export interface CartaoGraficoProps {
  g: Grafico;
  i: number;
  dimId: DimensaoId;
  temaId: string;
  SER: SerieDef[];
  ANOS: number[];
  estado: EstadoFiltros;
  destacado: boolean;
  onCSV: () => void;
  onPNG: () => void;
}

export function CartaoGrafico({
  g,
  i,
  dimId,
  temaId,
  SER,
  ANOS,
  estado,
  destacado,
  onCSV,
  onPNG,
}: CartaoGraficoProps) {
  const { perguntar } = useAssistente();
  const d = g.dados;
  const desc = DESCRICOES[d.titulo] || "";
  const graficoRef = useRef<HTMLDivElement>(null);

  const fora = foraDoPeriodo(g, estado, ANOS);
  const f = useMemo(() => {
    const largura = graficoRef.current?.clientWidth || 600;
    return figura(g, SER, estado, largura);
  }, [g, SER, estado]);

  const semDados = !fora && f.vazio;
  const periodosProv = useMemo(() => periodosProvisoriosVisiveis(g, SER, estado), [g, SER, estado]);

  useEffect(() => {
    const el = graficoRef.current;
    if (!el) return;
    if (fora || semDados) {
      Plotly.purge(el);
      el.style.height = "auto";
      return;
    }
    registrarLocale();
    const figAtual = figura(g, SER, estado, el.clientWidth || 600);
    el.style.height = `${figAtual.layout.height}px`;
    void Plotly.react(el, figAtual.data, figAtual.layout, configPlotly(dimId, d.titulo));
  }, [g, d.titulo, SER, estado, fora, semDados, dimId]);

  useEffect(() => {
    const el = graficoRef.current;
    return () => {
      if (el) Plotly.purge(el);
    };
  }, []);

  return (
    <article
      className={`cartao${g.largo ? " largo" : ""}${g.span ? ` s${g.span}` : ""}${destacado ? " destaque" : ""}`}
      id={`cartao-${i}`}
    >
      <h3>{d.titulo}</h3>
      {d.sub && <p className="sub">{d.sub}</p>}
      <div className="grafico" ref={graficoRef} role="img" aria-label={d.titulo}>
        {fora && <p className="vazio">{avisoFora(g, estado)}</p>}
        {semDados && <p className="vazio">Nenhuma das comparações selecionadas tem dado neste gráfico.</p>}
      </div>
      {desc && <p className="descricao">{desc}</p>}
      {d.nota && <p className="nota">{d.nota}</p>}
      <div className="rodape-cartao">
        <span className="fonte">
          {d.real ? "Fonte" : "Fonte prevista"}: {d.fonte}
        </span>
        <span className="acoes">
          <span className={`selo ${d.real ? "real" : "ficticio"}`}>
            {d.real ? "Dados reais" : d.referenciaPalestra ? "Referência (protótipo)" : "Dados fictícios"}
          </span>
          {d.real && periodosProv.length > 0 && (
            <span
              className="selo provisorio"
              title="Valores ainda sujeitos a revisão oficial nos períodos indicados"
            >
              Provisório: {periodosProv.join(", ")}
            </span>
          )}
          <button
            type="button"
            className="perguntar"
            title="Perguntar ao assistente sobre este gráfico"
            onClick={() => perguntar(`Explique o gráfico "${d.titulo}"`, { tema: temaId, i })}
          >
            <svg
              width="13"
              height="13"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
            </svg>
            Perguntar
          </button>
          <button
            type="button"
            className="baixar"
            title={
              d.real && d.indicadorApi
                ? "Baixar dados (CSV com fonte, método e limitações)"
                : "Baixar dados de demonstração (CSV)"
            }
            onClick={onCSV}
          >
            CSV
          </button>
          <button
            type="button"
            className="baixar"
            title="Baixar este gráfico como imagem PNG"
            onClick={onPNG}
          >
            PNG
          </button>
        </span>
      </div>
    </article>
  );
}
