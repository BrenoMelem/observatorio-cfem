import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Plotly from "plotly.js-dist-min";
import { useAssistente } from "../Assistente/Assistente";
import { DESCRICOES } from "../../Data/descricoes";
import { buscarDimensao, urlCsvDimensao } from "../../Services/api";
import { IBGE_CANAA, IBGE_PARAUAPEBAS } from "../../Utils/integracaoApi";
import type { Observacao } from "../../Types/api";
import {
  ATALHOS,
  ativosDisponiveisExplorador,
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
  onPNG: (grafico?: Grafico, filtros?: EstadoFiltros, explorador?: EstadoExplorador) => void;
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
  const graficoRef = useRef<HTMLDivElement>(null);
  const [buscaDigitada, setBuscaDigitada] = useState(exp.busca);
  const timerBusca = useRef<number | null>(null);

  // Carrega a etapa selecionada da despesa por função sob demanda (apenas Parauapebas e Canaã — F22)
  const [cacheEtapas, setCacheEtapas] = useState<
    Partial<Record<EtapaExp, { obs: Observacao[]; fonte: string; atualizado: string | null }>>
  >({});
  const medidaAjustadaRef = useRef(false);

  useEffect(() => {
    const etapa = exp.etapa;
    if (cacheEtapas[etapa]) return;
    const indicador = `despesa_funcao_${etapa}`;
    const controller = new AbortController();

    Promise.all([
      buscarDimensao("economica", { periodicidade: "anual", indicador, municipio_id: IBGE_PARAUAPEBAS }, controller.signal),
      buscarDimensao("economica", { periodicidade: "anual", indicador, municipio_id: IBGE_CANAA }, controller.signal),
    ])
      .then(([resP, resC]) => {
        if (controller.signal.aborted) return;
        const obs = [...resP.dados, ...resC.dados].filter((o) => o.indicador === indicador && o.valor !== null);
        if (!obs.length) return;
        const meta = resP.metadados[indicador] ?? resC.metadados[indicador];
        const st = resP.status.find((s) => s.indicador === indicador) ?? resC.status.find((s) => s.indicador === indicador);
        const dataIso = st?.atualizado_em?.slice(0, 10) ?? null;
        const dataFmt = dataIso ? dataIso.split("-").reverse().join("/") : null;
        setCacheEtapas((prev) => ({
          ...prev,
          [etapa]: {
            obs,
            fonte: meta ? (dataFmt ? `${meta.fonte} · atualizado em ${dataFmt}` : meta.fonte) : g.dados.fonte,
            atualizado: dataFmt,
          },
        }));
        if (!medidaAjustadaRef.current) {
          medidaAjustadaRef.current = true;
          onChangeExp((prev) => (prev.medida === "pc" ? { ...prev, medida: "total" } : prev));
        }
      })
      .catch(() => {
        /* fallback automático para o protótipo */
      });

    return () => controller.abort();
  }, [exp.etapa, cacheEtapas, g.dados.fonte, onChangeExp]);

  const dadosEfetivos = useMemo(() => {
    const dadoApi = cacheEtapas[exp.etapa];
    if (!dadoApi || !dadoApi.obs.length) return g.dados;

    const mapa = new Map<string, number>();
    const anosSet = new Set<number>();
    for (const o of dadoApi.obs) {
      if (!o.categoria || o.valor === null || o.valor === undefined) continue;
      const k = o.municipio_id === IBGE_PARAUAPEBAS ? 0 : o.municipio_id === IBGE_CANAA ? 1 : -1;
      if (k < 0) continue;
      const num = typeof o.valor === "number" ? o.valor : Number(o.valor);
      if (!Number.isFinite(num)) continue;
      anosSet.add(o.ano);
      const chave = `${k}:${o.ano}:${o.categoria}`;
      mapa.set(chave, (mapa.get(chave) ?? 0) + num);
    }

    const anosReais = [...anosSet].sort((a, b) => a - b);
    if (!anosReais.length) return g.dados;
    const anosComuns = anosReais.filter((ano) =>
      [0, 1].every((k) => mapa.has(`${k}:${ano}:total`)),
    );

    return {
      ...g.dados,
      real: true,
      indicadorApi: `despesa_funcao_${exp.etapa}`,
      fonte: dadoApi.fonte,
      anos: anosReais,
      anoPadrao: anosComuns[anosComuns.length - 1] ?? anosReais[anosReais.length - 1],
      nota: "Valores reais declarados por Parauapebas e Canaã dos Carajás na DCA do SICONFI (Anexo I-E, sem intraorçamentárias), exibidos em R$ milhões ou % do total. O cálculo por habitante aguarda a publicação da população estimada na API. Método completo disponível no CSV.",
      valorTotalReais: (k: number, ano: number, cod: string) => mapa.get(`${k}:${ano}:${cod}`) ?? null,
    };
  }, [cacheEtapas, exp.etapa, g.dados]);

  const gEfetivo = useMemo(() => ({ ...g, dados: dadosEfetivos }), [g, dadosEfetivos]);
  const d = dadosEfetivos;
  const desc = DESCRICOES[d.titulo] || "";

  const anos = d.anos || [];
  const anoAtual = anos.includes(exp.ano) ? exp.ano : (d.anoPadrao ?? anos[anos.length - 1] ?? 2024);
  const medidaEfetiva = d.valorTotalReais && exp.medida === "pc" ? "total" : exp.medida;
  const expEfetivo: EstadoExplorador = { ...exp, ano: anoAtual, medida: medidaEfetiva };
  const ativosEfetivos = ativosDisponiveisExplorador(d, estado.ativos);
  const estadoEfetivo: EstadoFiltros = { ...estado, ativos: ativosEfetivos };
  const { funcs, total, ks, kOrd, b } = expLinhas(d, SER, ativosEfetivos, expEfetivo);

  const maxPorK: Record<number, number> = {};
  ks.forEach((k) => {
    maxPorK[k] = Math.max(...funcs.map((x) => expMedir(d, k, anoAtual, x.f.cod, medidaEfetiva, exp.etapa))
      .filter((v): v is number => v !== null), 1e-9);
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
    const f = expFigura(gEfetivo, SER, estadoEfetivo, { ...expEfetivo, sel: selValida });
    el.style.height = `${f.layout.height}px`;
    void Plotly.react(
      el,
      f.data,
      f.layout,
      configPlotly(dimId, `evolucao ${expNome(d, selValida)}`),
    );
  }, [g, d, SER, estado, exp.etapa, medidaEfetiva, anoAtual, selValida, dimId, ks.length]);

  useEffect(() => {
    const el = graficoRef.current;
    return () => {
      if (el) Plotly.purge(el);
      if (timerBusca.current !== null) window.clearTimeout(timerBusca.current);
    };
  }, []);

  const etapaRotulo = ETAPAS.find((e) => e[0] === exp.etapa)?.[1] ?? "";
  const medidaRotulo = MEDIDAS.find((m) => m[0] === medidaEfetiva)?.[1] ?? "";

  const seta = (k: number) => (kOrd === k ? (exp.ordem.desc ? " ↓" : " ↑") : "");
  const ariaSort = (k: number): "descending" | "ascending" | undefined =>
    kOrd === k ? (exp.ordem.desc ? "descending" : "ascending") : undefined;

  return (
    <article className={`cartao largo explorador${destacado ? " destaque" : ""}`} id={`cartao-${i}`}>
      <h3>{d.titulo}</h3>
      {d.sub && <p className="sub">{d.sub}</p>}
      {d.valorTotalReais && (
        <p className="nota">Nesta etapa, o pacote publicado permite comparar Parauapebas e Canaã dos Carajás. As outras comparações e a medida por habitante aguardam dados publicados.</p>
      )}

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
            value={medidaEfetiva}
            onChange={(e) => onChangeExp((p) => ({ ...p, medida: e.target.value as MedidaExp }))}
          >
            {MEDIDAS.map(([v, r]) => (
              <option key={v} value={v} disabled={Boolean(d.valorTotalReais) && v === "pc"}>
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
                        const v = expMedir(d, k, anoAtual, f.cod, medidaEfetiva, exp.etapa);
                        return (
                          <td key={k}>
                            <span className="exp-valor">{expFmt(v, medidaEfetiva)}</span>
                            <span className="exp-barra">
                              <i
                                style={{
                                  width: v === null ? "0%" : `${Math.min(100, (v / maxPorK[k]) * 100).toFixed(1)}%`,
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
                            const v = expMedir(d, k, anoAtual, s.cod, medidaEfetiva, exp.etapa);
                            return (
                              <td key={k}>
                                <span className="exp-valor">{expFmt(v, medidaEfetiva)}</span>
                                <span className="exp-barra">
                                  <i
                                    style={{
                                      width: v === null ? "0%" : `${Math.min(100, (v / maxPorK[k]) * 100).toFixed(1)}%`,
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
            title={
              d.real && d.indicadorApi
                ? "Baixar CSV oficial da API para esta etapa da despesa (com metadados)"
                : "Baixar a tabela de funções e subfunções em CSV (protótipo)"
            }
            onClick={() => {
              if (d.real && d.indicadorApi) {
                const url = urlCsvDimensao(dimId, {
                  ano_inicio: estado.de,
                  ano_fim: estado.ate,
                  periodicidade: "anual",
                  indicador: d.indicadorApi,
                });
                const a = document.createElement("a");
                a.href = url;
                a.download = `observatorio-cfem_${dimId}_${d.indicadorApi}.csv`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                return;
              }
              onCSV();
            }}
          >
            CSV
          </button>
          <button
            type="button"
            className="baixar"
            title="Baixar o gráfico de evolução como imagem PNG"
            onClick={() => onPNG(gEfetivo, estadoEfetivo, expEfetivo)}
          >
            PNG
          </button>
        </span>
      </div>
    </article>
  );
}
