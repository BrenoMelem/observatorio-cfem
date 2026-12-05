import type { Dispatch, SetStateAction } from "react";
import { BotaoAssistente } from "../Assistente/Assistente";
import type { EstadoFiltros } from "../../Utils/figuras";
import type { SerieDef } from "../../Types/dimensao";

interface BarraFiltrosProps {
  SER: SerieDef[];
  ANOS: number[];
  estado: EstadoFiltros;
  setEstado: Dispatch<SetStateAction<EstadoFiltros>>;
  onRestaurar: () => void;
  onBaixarPDF: () => void;
  pdfTextoBtn: string | null;
}

export function BarraFiltros({
  SER,
  ANOS,
  estado,
  setEstado,
  onRestaurar,
  onBaixarPDF,
  pdfTextoBtn,
}: BarraFiltrosProps) {
  return (
    <section className="filtros" aria-label="Filtros">
      <div className="grupo" role="group" aria-label="Municípios e médias na comparação">
        <b>Comparar</b>
        <span className="grupo" id="chips">
          {SER.map(([nome, cor, tr], k) => (
            <button
              key={nome}
              type="button"
              className="chip"
              data-k={k}
              aria-pressed={estado.ativos[k]}
              onClick={() =>
                setEstado((prev) => ({
                  ...prev,
                  ativos: prev.ativos.map((v, idx) => (idx === k ? !v : v)),
                }))
              }
            >
              <span
                className="traco"
                style={{
                  borderTop: `${tr ? "2px dashed" : "3px solid"} ${estado.ativos[k] ? cor : "#b5b8b4"}`,
                }}
              />
              {nome}
            </button>
          ))}
        </span>
      </div>

      <div className="periodo" id="periodo" hidden={!ANOS.length}>
        <b>Período</b>
        <label>
          de{" "}
          <select
            id="ano-de"
            aria-label="Ano inicial"
            value={estado.de}
            onChange={(e) => {
              const de = Number(e.target.value);
              setEstado((prev) => ({ ...prev, de, ate: prev.ate < de ? de : prev.ate }));
            }}
          >
            {ANOS.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>
        <label>
          até{" "}
          <select
            id="ano-ate"
            aria-label="Ano final"
            value={estado.ate}
            onChange={(e) => {
              const ate = Number(e.target.value);
              setEstado((prev) => ({ ...prev, ate, de: prev.de > ate ? ate : prev.de }));
            }}
          >
            {ANOS.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="acoes-filtro">
        <button type="button" className="botao-texto" id="restaurar" onClick={onRestaurar}>
          Restaurar filtros
        </button>
        <BotaoAssistente />
        <button
          type="button"
          className="botao-discreto"
          id="baixar-pdf"
          disabled={pdfTextoBtn !== null}
          title="Baixar um PDF com todos os gráficos desta dimensão, com descrição e fonte"
          onClick={onBaixarPDF}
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
            <path d="M12 4v11" />
            <path d="M7 10l5 5 5-5" />
            <path d="M5 20h14" />
          </svg>
          {pdfTextoBtn ?? "Download"}
        </button>
      </div>
    </section>
  );
}
