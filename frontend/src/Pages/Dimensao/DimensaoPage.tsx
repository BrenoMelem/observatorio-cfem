import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AssistenteProvider } from "../../Components/Assistente/Assistente";
import { BarraFiltros } from "../../Components/BarraFiltros/BarraFiltros";
import { CabecalhoDimensao, TopoDimensao } from "../../Components/CabecalhoDimensao/CabecalhoDimensao";
import { CartaoGrafico } from "../../Components/CartaoGrafico/CartaoGrafico";
import { ExploradorDespesa } from "../../Components/ExploradorDespesa/ExploradorDespesa";
import { RodapeDimensao } from "../../Components/RodapeDimensao/RodapeDimensao";
import { StatusApiDimensao } from "../../Components/StatusApiDimensao/StatusApiDimensao";
import { DESCRICOES } from "../../Data/descricoes";
import { META_DIMENSOES } from "../../Data/metaDimensoes";
import { useCabecalho, useEstilo } from "../../Hooks/useEstilo";
import { buscarDimensao, urlCsvDimensao } from "../../Services/api";
import type { RespostaDimensao } from "../../Types/api";
import type { ApiDimensao, DimensaoId, Grafico, Secao } from "../../Types/dimensao";
import { baixar, gerarPDF, png, tabela } from "../../Utils/exportacao";
import {
  aplicarDadosDaApi,
  consultasComplementaresPorDimensao,
  filtrosApiPorDimensao,
  mesclarRespostasDimensao,
  sanitizarDadosPrototipo,
} from "../../Utils/integracaoApi";
import {
  anosDaDimensao,
  anoUnico,
  filtrar,
  foraDoPeriodo,
  slug,
  type EstadoExplorador,
  type EstadoFiltros,
} from "../../Utils/figuras";
import dimCss from "./DimensaoPage.css?inline";

interface DimensaoPageProps {
  dimensaoId: DimensaoId;
}

export function DimensaoPage({ dimensaoId }: DimensaoPageProps) {
  const meta = META_DIMENSOES[dimensaoId];
  useEstilo(dimCss, "dimensao");
  useCabecalho(meta.titleDoc, meta.metaDesc);

  const [searchParams] = useSearchParams();
  const baseSanitizada = useMemo(() => sanitizarDadosPrototipo(meta.carregarDados()), [meta]);
  const [respostaApi, setRespostaApi] = useState<RespostaDimensao | null>(null);
  const [carregandoApi, setCarregandoApi] = useState(true);
  const [erroApi, setErroApi] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setCarregandoApi(true);
    setErroApi(null);
    setRespostaApi(null);

    const complementares = consultasComplementaresPorDimensao(dimensaoId);
    Promise.all([
      buscarDimensao(dimensaoId, filtrosApiPorDimensao(dimensaoId), controller.signal),
      Promise.allSettled(
        complementares.map((c) => buscarDimensao(c.dimensao, c.filtros, controller.signal)),
      ),
    ])
      .then(([principal, extrasRes]) => {
        if (controller.signal.aborted) return;
        const extras = extrasRes.map((r) => (r.status === "fulfilled" ? r.value : null));
        setRespostaApi(mesclarRespostasDimensao(principal, extras));
        setCarregandoApi(false);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setErroApi(err instanceof Error ? err.message : String(err));
        setCarregandoApi(false);
      });

    return () => controller.abort();
  }, [dimensaoId]);

  const { SER, secoes: SECOES } = useMemo(
    () => (respostaApi ? aplicarDadosDaApi(dimensaoId, baseSanitizada, respostaApi) : baseSanitizada),
    [dimensaoId, baseSanitizada, respostaApi],
  );
  const ANOS = useMemo(() => anosDaDimensao(SECOES), [SECOES]);

  const [estado, setEstado] = useState<EstadoFiltros>(() => {
    const temaParam = searchParams.get("tema");
    const semParam = (searchParams.get("sem") || "").split(",");
    const deParam = Number(searchParams.get("de"));
    const ateParam = Number(searchParams.get("ate"));
    return {
      tema: SECOES.some((s) => s.id === temaParam) ? (temaParam as string) : SECOES[0].id,
      ativos: SER.map((_, k) => !semParam.includes(String(k + 1))),
      de: ANOS.includes(deParam) ? deParam : ANOS[0],
      ate: ANOS.includes(ateParam) ? ateParam : ANOS[ANOS.length - 1],
    };
  });

  const [exp, setExp] = useState<EstadoExplorador>({
    etapa: "liquidada",
    medida: "pc",
    ano: 0,
    busca: "",
    abertos: new Set<string>(),
    sel: "12",
    ordem: { k: 1, desc: true },
    todas: false,
  });

  const [aviso, setAviso] = useState<string | null>(null);
  const [pdfTextoBtn, setPdfTextoBtn] = useState<string | null>(null);
  const [destacado, setDestacado] = useState<{ tema: string; i: number } | null>(null);

  const estadoRef = useRef(estado);
  estadoRef.current = estado;
  const assinantesRef = useRef<Set<() => void>>(new Set());
  const abaRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const timerDestaqueRef = useRef<number | null>(null);
  const timerAvisoRef = useRef<number | null>(null);

  const alertar = useCallback((msg: string) => {
    setAviso(msg);
    if (timerAvisoRef.current !== null) window.clearTimeout(timerAvisoRef.current);
    timerAvisoRef.current = window.setTimeout(() => setAviso(null), 8000);
  }, []);

  // Sincroniza estado com a URL e avisa os assinantes (Assistente)
  useEffect(() => {
    const p = new URLSearchParams();
    if (estado.tema !== SECOES[0].id) p.set("tema", estado.tema);
    const sem = estado.ativos.map((a, k) => (a ? null : k + 1)).filter(Boolean);
    if (sem.length) p.set("sem", sem.join(","));
    if (estado.de !== ANOS[0]) p.set("de", String(estado.de));
    if (estado.ate !== ANOS[ANOS.length - 1]) p.set("ate", String(estado.ate));
    window.history.replaceState(null, "", p.toString() ? `?${p}` : window.location.pathname);
    assinantesRef.current.forEach((cb) => cb());
  }, [estado, SECOES, ANOS]);

  useEffect(() => {
    return () => {
      if (timerDestaqueRef.current !== null) window.clearTimeout(timerDestaqueRef.current);
      if (timerAvisoRef.current !== null) window.clearTimeout(timerAvisoRef.current);
    };
  }, []);

  const escolher = useCallback((id: string, focar = false) => {
    setEstado((prev) => ({ ...prev, tema: id }));
    if (focar) {
      requestAnimationFrame(() => abaRefs.current[id]?.focus());
    }
  }, []);

  const restaurar = useCallback(() => {
    setEstado((prev) => ({
      ...prev,
      ativos: SER.map(() => true),
      de: ANOS[0],
      ate: ANOS[ANOS.length - 1],
    }));
  }, [SER, ANOS]);

  const destacar = useCallback(
    (temaId: string | null, i: number) => {
      const alvoTema = temaId || estadoRef.current.tema;
      if (temaId && temaId !== estadoRef.current.tema && SECOES.some((s) => s.id === temaId)) {
        setEstado((prev) => ({ ...prev, tema: temaId }));
      }
      requestAnimationFrame(() => {
        setTimeout(() => {
          const el = document.getElementById(`cartao-${i}`);
          if (!el) return;
          el.scrollIntoView({
            behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
            block: "center",
          });
          setDestacado(null);
          requestAnimationFrame(() => {
            setDestacado({ tema: alvoTema, i });
            if (timerDestaqueRef.current !== null) window.clearTimeout(timerDestaqueRef.current);
            timerDestaqueRef.current = window.setTimeout(() => setDestacado(null), 2600);
          });
        }, 30);
      });
    },
    [SECOES],
  );

  // Contrato passado para o AssistenteProvider (mesma interface de window.OBCFEM)
  const api = useMemo<ApiDimensao>(() => {
    const resumoGrafico = (g: Grafico, i: number) => ({
      i,
      tipo: g.tipo,
      titulo: g.dados.titulo,
      sub: g.dados.sub || "",
      fonte: g.dados.fonte || "",
      real: !!g.dados.real,
      descricao: DESCRICOES[g.dados.titulo] || "",
      nota: g.dados.nota || "",
    });
    return {
      dimensao: { id: dimensaoId, titulo: meta.titulo },
      series: SER.map(([nome, cor, tr]) => ({ nome, cor, tracejado: !!tr })),
      anos: ANOS,
      temas: () =>
        SECOES.map((s) => ({
          id: s.id,
          titulo: s.titulo,
          pergunta: s.pergunta || "",
          graficos: s.graficos.map(resumoGrafico),
        })),
      estado: () => {
        const e = estadoRef.current;
        return {
          tema: e.tema,
          de: e.de,
          ate: e.ate,
          ativos: SER.filter((_, k) => e.ativos[k]).map((s) => s[0]),
        };
      },
      grafico(temaId, i) {
        const t = SECOES.find((s) => s.id === temaId);
        const g = t?.graficos[i];
        if (!g) return null;
        const e = estadoRef.current;
        return {
          ...resumoGrafico(g, i),
          dados: g.dados,
          filtrado: g.tipo === "explorador" ? null : filtrar(g.tipo, g.dados, SER, e),
          foraDoPeriodo: foraDoPeriodo(g, e, ANOS),
          anoUnico: anoUnico(g),
        };
      },
      escolherTema(id) {
        if (SECOES.some((s) => s.id === id) && id !== estadoRef.current.tema) {
          escolher(id);
        }
      },
      definirPeriodo(de, ate) {
        if (!ANOS.length) return false;
        const perto = (a: number) =>
          ANOS.reduce((m, x) => (Math.abs(x - a) < Math.abs(m - a) ? x : m), ANOS[0]);
        let d = perto(de ?? ANOS[0]);
        let a = perto(ate ?? ANOS[ANOS.length - 1]);
        if (d > a) [d, a] = [a, d];
        setEstado((prev) => ({ ...prev, de: d, ate: a }));
        return true;
      },
      definirSeries(nomes) {
        const quer = SER.map(([n]) => nomes.includes(n));
        if (!quer.some(Boolean)) return false;
        setEstado((prev) => ({ ...prev, ativos: quer }));
        return true;
      },
      restaurar,
      destacar,
      assinar(aoMudar) {
        assinantesRef.current.add(aoMudar);
        return () => {
          assinantesRef.current.delete(aoMudar);
        };
      },
    };
  }, [dimensaoId, meta.titulo, SER, ANOS, SECOES, escolher, restaurar, destacar]);

  const temaAtual: Secao = SECOES.find((s) => s.id === estado.tema) ?? SECOES[0];

  const handleBaixarPDF = async () => {
    setPdfTextoBtn("Gerando PDF…");
    try {
      await gerarPDF({
        dim: { id: dimensaoId, titulo: meta.titulo },
        descricaoDimensao: meta.descricao,
        SER,
        SECOES,
        ANOS,
        estado,
        exp,
        onProgresso: (txt) => setPdfTextoBtn(txt),
      });
    } catch (e) {
      alertar(`Não foi possível gerar o PDF: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setPdfTextoBtn(null);
    }
  };

  return (
    <AssistenteProvider api={api}>
      <TopoDimensao />

      <main className="pagina" id="conteudo">
        <CabecalhoDimensao dimensaoId={dimensaoId} meta={meta} />

        <BarraFiltros
          SER={SER}
          ANOS={ANOS}
          estado={estado}
          setEstado={setEstado}
          onRestaurar={restaurar}
          onBaixarPDF={handleBaixarPDF}
          pdfTextoBtn={pdfTextoBtn}
        />

        <StatusApiDimensao carregando={carregandoApi} erro={erroApi} resposta={respostaApi} />

        <p className="aviso" id="aviso" role="alert" hidden={!aviso}>
          {aviso}
        </p>

        <div
          className="abas"
          role="tablist"
          aria-label="Temas desta dimensão"
          id="abas"
          onKeyDown={(e) => {
            const ids = SECOES.map((s) => s.id);
            const i = ids.indexOf(estado.tema);
            const novo =
              e.key === "ArrowRight"
                ? i + 1
                : e.key === "ArrowLeft"
                  ? i - 1
                  : e.key === "Home"
                    ? 0
                    : e.key === "End"
                      ? ids.length - 1
                      : undefined;
            if (novo === undefined) return;
            e.preventDefault();
            escolher(ids[(novo + ids.length) % ids.length], true);
          }}
        >
          {SECOES.map((s) => (
            <button
              key={s.id}
              ref={(el) => {
                abaRefs.current[s.id] = el;
              }}
              type="button"
              className="aba"
              role="tab"
              id={`aba-${s.id}`}
              aria-controls="painel"
              aria-selected={s.id === estado.tema}
              tabIndex={s.id === estado.tema ? 0 : -1}
              onClick={() => escolher(s.id)}
            >
              {s.titulo}
            </button>
          ))}
        </div>

        <section className="painel" role="tabpanel" id="painel" aria-labelledby={`aba-${temaAtual.id}`} tabIndex={0}>
          <div className="cabeca-tema">
            <div>
              <h2>{temaAtual.titulo}</h2>
              {temaAtual.pergunta && <p>{temaAtual.pergunta}</p>}
            </div>
            {temaAtual.cruzamento && <span className="selo-cruzamento">Gasto × resultado</span>}
          </div>

          <div className="grade">
            {temaAtual.graficos.map((g, i) => {
              const ehDestacado = destacado !== null && destacado.tema === temaAtual.id && destacado.i === i;
              const onCSV = () => {
                try {
                  if (g.dados.real && g.dados.indicadorApi) {
                    const url = urlCsvDimensao(dimensaoId, {
                      ano_inicio: estado.de,
                      ano_fim: estado.ate,
                      periodicidade: "anual",
                      indicador: g.dados.indicadorApi,
                    });
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = `observatorio-cfem_${dimensaoId}_${g.dados.indicadorApi}.csv`;
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    return;
                  }
                  baixar(
                    `observatorio-cfem_${dimensaoId}_${slug(g.dados.titulo)}.csv`,
                    tabela(g, SER, estado, exp),
                    "text/csv;charset=utf-8",
                  );
                } catch (erro) {
                  alertar(`Não foi possível baixar: ${erro instanceof Error ? erro.message : String(erro)}`);
                }
              };
              const onPNG = async (graficoAtual = g, filtrosAtuais = estado, exploradorAtual = exp) => {
                try {
                  await png(graficoAtual, dimensaoId, SER, filtrosAtuais, exploradorAtual);
                } catch (erro) {
                  alertar(`Não foi possível baixar: ${erro instanceof Error ? erro.message : String(erro)}`);
                }
              };

              if (g.tipo === "explorador") {
                return (
                  <ExploradorDespesa
                    key={`${temaAtual.id}-${i}`}
                    g={g}
                    i={i}
                    dimId={dimensaoId}
                    temaId={temaAtual.id}
                    SER={SER}
                    estado={estado}
                    exp={exp}
                    onChangeExp={setExp}
                    destacado={ehDestacado}
                    onCSV={onCSV}
                    onPNG={onPNG}
                  />
                );
              }
              return (
                <CartaoGrafico
                  key={`${temaAtual.id}-${i}`}
                  g={g}
                  i={i}
                  dimId={dimensaoId}
                  temaId={temaAtual.id}
                  SER={SER}
                  ANOS={ANOS}
                  estado={estado}
                  destacado={ehDestacado}
                  onCSV={onCSV}
                  onPNG={() => { void onPNG(); }}
                />
              );
            })}
          </div>
        </section>
      </main>

      <RodapeDimensao />
    </AssistenteProvider>
  );
}
