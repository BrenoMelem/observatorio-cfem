import { Fragment, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Plotly from "plotly.js-dist-min";
import { useAssistente } from "../Assistente/Assistente";
import { DESCRICOES } from "../../Data/descricoes";
import {
  ATALHOS,
  configPlotly,
  ETAPAS,
  expFigura,
  expFmt,
  expFuncao,
  expLinhas,
  expMedir,
  expNome,
  MEDIDAS,
  registrarLocale,
  type EstadoExplorador,
  type EstadoFiltros,
  type EtapaExp,
  type MedidaExp,
} from "../../Utils/figuras";
import type { DimensaoId, Grafico, SerieDef } from "../../Types/dimensao";

interface ExploradorDespesaProps {
  g: Grafico;
  i: number;
  dimId: DimensaoId;
  temaId: string;
  SER: SerieDef[];
  estado: EstadoFiltros;
  exp: EstadoExplorador;
  onChangeExp: (atualizador: (prev: EstadoExplorador) => EstadoExplorador) => void;
  destacado: boolean;
  onCSV: () => void;
  onPNG: () => void;
}

export function ExploradorDespesa({
  g,
  i,
  dimId,
  temaId,
  SER,
  estado,
  exp,
  onChangeExp,
  destacado,
  onCSV,
  onPNG,
}: ExploradorDespesaProps) {
  const { perguntar } = useAssistente();
  const d = g.dados;
  const desc = DESCRICOES[d.titulo] || "";
  const graficoRef = useRef<HTMLDivElement>(null);
  const [buscaDigitada, setBuscaDigitada] = useState(exp.busca);
  const timerBusca = useRef<number | null>(null);

  const anos = d.anos || [];
  const anoAtual = anos.includes(exp.ano) ? exp.ano : (anos[anos.length - 1] ?? 2024);
  const expEfetivo: EstadoExplorador = { ...exp, ano: anoAtual };
  const { funcs, total, ks, kOrd, b } = expLinhas(d, SER, estado.ativos, expEfetivo);

  const maxPorK: Record<number, number> = {};
  ks.forEach((k) => {
    maxPorK[k] = Math.max(
      ...funcs.map((x) => expMedir(d, k, anoAtual, x.f.cod, exp.medida, exp.etapa)),
      1e-9,
    );
  });

  const selValida = expFuncao(d, exp.sel) ? exp.sel : (d.funcoes?.[0]?.cod ?? "12");
  const funcSel = expFuncao(d, selValida);
  const atalho = funcSel ? ATALHOS[funcSel.cod] : undefined;

  useEffect(() => {
    const el = graficoRef.current;
    if (!el || !ks.length) {
      if (el) Plotly.purge(el);
      return;
    }
    registrarLocale();
    const f = expFigura(g, SER, estado, { ...expEfetivo, sel: selValida });
    el.style.height = `${f.layout.height}px`;
    void Plotly.react(
      el,
      f.data,
      f.layout,
      configPlotly(dimId, `evolucao ${expNome(d, selValida)}`),
    );
  }, [g, d, SER, estado, exp.etapa, exp.medida, anoAtual, selValida, dimId, ks.length]);

  useEffect(() => {
    const el = graficoRef.current;
    return () => {
      if (el) Plotly.purge(el);
      if (timerBusca.current !== null) window.clearTimeout(timerBusca.current);
    };
  }, []);

  const etapaRotulo = ETAPAS.find((e) => e[0] === exp.etapa)?.[1] ?? "";
  const medidaRotulo = MEDIDAS.find((m) => m[0] === exp.medida)?.[1] ?? "";

  const seta = (k: number) => (kOrd === k ? (exp.ordem.desc ? " ↓" : " ↑") : "");
  const ariaSort = (k: number): "descending" | "ascending" | undefined =>
    kOrd === k ? (exp.ordem.desc ? "descending" : "ascending") : undefined;

  return (
    <article className={`cartao largo explorador${destacado ? " destaque" : ""}`} id={`cartao-${i}`}>
      <h3>{d.titulo}</h3>
      {d.sub && <p className="sub">{d.sub}</p>}

      <div className="exp-controles" id={`exp-${i}`}>
        <div className="exp-segmentado" role="radiogroup" aria-label="Etapa da despesa">
          {ETAPAS.map(([v, r]) => (
            <button
              key={v}
              type="button"
              role="radio"
              aria-checked={v === exp.etapa}
              onClick={() => onChangeExp((p) => ({ ...p, etapa: v as EtapaExp }))}
            >
              {r}
            </button>
          ))}
        </div>

        <label>
          Medida{" "}
          <select
            value={exp.medida}
            onChange={(e) => onChangeExp((p) => ({ ...p, medida: e.target.value as MedidaExp }))}
          >
            {MEDIDAS.map(([v, r]) => (
              <option key={v} value={v}>
                {r}
              </option>
            ))}
          </select>
        </label>

        <label>
          Ano{" "}
          <select
            value={anoAtual}
            onChange={(e) => onChangeExp((p) => ({ ...p, ano: Number(e.target.value) }))}
          >
            {[...anos].reverse().map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>

        <input
          type="search"
          placeholder="Buscar função ou subfunção (ex.: creche)"
          aria-label="Buscar função ou subfunção"
          value={buscaDigitada}
          onChange={(e) => {
            const val = e.target.value;
            setBuscaDigitada(val);
            if (timerBusca.current !== null) window.clearTimeout(timerBusca.current);
            timerBusca.current = window.setTimeout(() => {
              onChangeExp((p) => ({ ...p, busca: val }));
            }, 150);
          }}
        />
      </div>

      <div className="exp-rolagem">
        <table className="exp-tabela" id={`exp-tab-${i}`}>
          <caption className="exp-legenda">
            {etapaRotulo} · {medidaRotulo} · {anoAtual}
          </caption>
          <thead>
            <tr>
              <th scope="col" aria-sort={ariaSort(-1)}>
                <button
                  type="button"
                  onClick={() =>
                    onChangeExp((p) => ({
                      ...p,
                      ordem: p.ordem.k === -1 ? { k: -1, desc: !p.ordem.desc } : { k: -1, desc: false },
                    }))
                  }
                >
                  Função / subfunção{seta(-1)}
                </button>
              </th>
              {ks.map((k) => (
                <th key={k} scope="col" aria-sort={ariaSort(k)}>
                  <button
                    type="button"
                    onClick={() =>
                      onChangeExp((p) => ({
                        ...p,
                        ordem: p.ordem.k === k ? { k, desc: !p.ordem.desc } : { k, desc: true },
                      }))
                    }
                  >
                    <span
                      className="traco"
                      style={{
                        borderTop: `${SER[k][2] ? "2px dashed" : "3px solid"} ${SER[k][1]}`,
                      }}
                    />
                    {SER[k][0]}
                    {seta(k)}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {funcs.length ? (
              funcs.map(({ f, subs, abrir }) => {
                const aberto = abrir || exp.abertos.has(f.cod);
                return (
                  <Fragment key={f.cod}>
                    <tr className={`exp-f${selValida === f.cod ? " sel" : ""}`}>
                      <th scope="row">
                        <span className="exp-nome">
                          <button
                            type="button"
                            className="exp-abrir"
                            aria-expanded={aberto}
                            aria-label={`${aberto ? "Fechar" : "Abrir"} as subfunções de ${f.nome}`}
                            onClick={() =>
                              onChangeExp((p) => {
                                const prox = new Set(p.abertos);
                                if (prox.has(f.cod)) prox.delete(f.cod);
                                else prox.add(f.cod);
                                return { ...p, abertos: prox };
                              })
                            }
                          >
                            {aberto ? "▾" : "▸"}
                          </button>
                          <button
                            type="button"
                            className="exp-item"
                            aria-pressed={selValida === f.cod}
                            onClick={() => onChangeExp((p) => ({ ...p, sel: f.cod }))}
                          >
                            <span className="cod">{f.cod}</span> {f.nome}
                          </button>
                        </span>
                      </th>
                      {ks.map((k) => {
                        const v = expMedir(d, k, anoAtual, f.cod, exp.medida, exp.etapa);
                        return (
                          <td key={k}>
                            <span className="exp-valor">{expFmt(v, exp.medida)}</span>
                            <span className="exp-barra">
                              <i
                                style={{
                                  width: `${Math.min(100, (v / maxPorK[k]) * 100).toFixed(1)}%`,
                                  background: SER[k][1],
                                }}
                              />
                            </span>
                          </td>
                        );
                      })}
                    </tr>
                    {aberto &&
                      subs.map((s) => (
                        <tr key={s.cod} className={`exp-s${selValida === s.cod ? " sel" : ""}`}>
                          <th scope="row">
                            <button
                              type="button"
                              className="exp-item"
                              aria-pressed={selValida === s.cod}
                              onClick={() => onChangeExp((p) => ({ ...p, sel: s.cod }))}
                            >
                              <span className="cod">{s.cod}</span> {s.nome}
                            </button>
                          </th>
                          {ks.map((k) => {
                            const v = expMedir(d, k, anoAtual, s.cod, exp.medida, exp.etapa);
                            return (
                              <td key={k}>
                                <span className="exp-valor">{expFmt(v, exp.medida)}</span>
                                <span className="exp-barra">
                                  <i
                                    style={{
                                      width: `${Math.min(100, (v / maxPorK[k]) * 100).toFixed(1)}%`,
                                      background: SER[k][1],
                                    }}
                                  />
                                </span>
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                  </Fragment>
                );
              })
            ) : (
              <tr>
                <td colSpan={ks.length + 1} className="vazio">
                  Nenhuma função ou subfunção com “{exp.busca}”.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="exp-mais">
        {!b && total > 12 && (
          <button
            type="button"
            className="botao-texto"
            onClick={() => onChangeExp((p) => ({ ...p, todas: !p.todas }))}
          >
            {exp.todas ? "Mostrar só as 12 maiores funções" : `Mostrar todas as ${total} funções`}
          </button>
        )}
      </div>

      <div className="exp-detalhe">
        <div className="exp-detalhe-cab">
          <h4>Evolução: {expNome(d, selValida)}</h4>
          {atalho && (
            <Link className="exp-atalho" to={atalho[0]}>
              {atalho[1]} →
            </Link>
          )}
        </div>
        <div className="grafico" ref={graficoRef} role="img" aria-label="Evolução do item escolhido">
          {!ks.length && <p className="vazio">Escolha ao menos uma comparação nos filtros.</p>}
        </div>
      </div>

      {desc && <p className="descricao">{desc}</p>}
      {d.nota && <p className="nota">{d.nota}</p>}
      <div className="rodape-cartao">
        <span className="fonte">
          {d.real ? "Fonte" : "Fonte prevista"}: {d.fonte}
        </span>
        <span className="acoes">
          <span className={`selo ${d.real ? "real" : "ficticio"}`}>
            {d.real ? "Dados reais" : "Dados fictícios"}
          </span>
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
            title="Baixar a tabela de funções e subfunções em CSV"
            onClick={onCSV}
          >
            CSV
          </button>
          <button
            type="button"
            className="baixar"
            title="Baixar o gráfico de evolução como imagem PNG"
            onClick={onPNG}
          >
            PNG
          </button>
        </span>
      </div>
    </article>
  );
}
