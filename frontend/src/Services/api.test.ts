import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { RespostaDimensao } from "../Types/api";
import {
  buscarAgregacao,
  buscarDimensao,
  buscarResumo,
  CACHE_TTL_MS,
  limparCacheApi,
  urlCsvAgregacao,
  urlCsvResumo,
} from "./api";

function respostaMock(versao: string, nota = ""): RespostaDimensao {
  return {
    filtros: {},
    versao_dados: versao,
    notas: nota ? [nota] : [],
    dados: [],
    status: [],
    metadados: {},
    lacunas: [],
  };
}

function responseJson(body: unknown, ok = true, status = 200): Response {
  return {
    ok,
    status,
    json: async () => body,
  } as unknown as Response;
}

describe("cache e deduplicação de buscarDimensao (F25)", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    limparCacheApi();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
    limparCacheApi();
  });

  it("reaproveita o cache dentro do TTL e revalida após expirar", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(responseJson(respostaMock("v1", "primeira")))
      .mockResolvedValueOnce(responseJson(respostaMock("v1", "segunda")));
    vi.stubGlobal("fetch", fetchMock);

    const r1 = await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    const r2 = await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    expect(r1.notas).toEqual(["primeira"]);
    expect(r2.notas).toEqual(["primeira"]);
    expect(fetchMock).toHaveBeenCalledTimes(1);

    vi.advanceTimersByTime(CACHE_TTL_MS + 1);
    const r3 = await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    expect(r3.notas).toEqual(["segunda"]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("invalida demais entradas quando versao_dados muda na revalidação", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(responseJson(respostaMock("v1", "econ-v1")))
      .mockResolvedValueOnce(responseJson(respostaMock("v1", "soc-v1")))
      .mockResolvedValueOnce(responseJson(respostaMock("v2", "econ-v2")))
      .mockResolvedValueOnce(responseJson(respostaMock("v2", "soc-v2")));
    vi.stubGlobal("fetch", fetchMock);

    await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    vi.advanceTimersByTime(30_000);
    await buscarDimensao("social", { indicador: "populacao_estimada" });

    // Econômica expira (60s), social ainda teria 30s — mas v2 invalida social também
    vi.advanceTimersByTime(31_000);
    const econNova = await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    expect(econNova.versao_dados).toBe("v2");

    const socNova = await buscarDimensao("social", { indicador: "populacao_estimada" });
    expect(socNova.versao_dados).toBe("v2");
    expect(fetchMock).toHaveBeenCalledTimes(4);
  });

  it("impede que resposta tardia iniciada antes da mudança de versão repovoe o cache antigo", async () => {
    let resolverTardia!: (r: Response) => void;
    const promessaTardia = new Promise<Response>((res) => {
      resolverTardia = res;
    });

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(responseJson(respostaMock("v1", "econ-v1")))
      .mockReturnValueOnce(promessaTardia) // social iniciada na geração v1
      .mockResolvedValueOnce(responseJson(respostaMock("v2", "econ-v2")))
      .mockResolvedValueOnce(responseJson(respostaMock("v2", "soc-v2")));
    vi.stubGlobal("fetch", fetchMock);

    await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    const reqSocialTardia = buscarDimensao("social", { indicador: "populacao_estimada" });

    // Econômica expira e descobre v2 enquanto social ainda está em voo
    vi.advanceTimersByTime(CACHE_TTL_MS + 1);
    await buscarDimensao("economica", { indicador: "cfem_arrecadada" });

    // Resposta tardia de social (v1) chega depois de v2 já ter sido descoberta
    resolverTardia(responseJson(respostaMock("v1", "soc-tardia")));
    await reqSocialTardia;

    // Próxima chamada de social NÃO pode receber a resposta tardia v1 do cache
    const socAtual = await buscarDimensao("social", { indicador: "populacao_estimada" });
    expect(socAtual.versao_dados).toBe("v2");
    expect(fetchMock).toHaveBeenCalledTimes(4);
  });

  it("compartilha só a requisição da geração atual após descobrir uma nova versão", async () => {
    let resolverAntiga!: (r: Response) => void;
    let resolverAtual!: (r: Response) => void;
    const respostaAntiga = new Promise<Response>((resolve) => { resolverAntiga = resolve; });
    const respostaAtual = new Promise<Response>((resolve) => { resolverAtual = resolve; });
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(responseJson(respostaMock("v1")))
      .mockReturnValueOnce(respostaAntiga)
      .mockResolvedValueOnce(responseJson(respostaMock("v2")))
      .mockReturnValueOnce(respostaAtual);
    vi.stubGlobal("fetch", fetchMock);

    await buscarDimensao("economica");
    const antiga = buscarDimensao("social");
    vi.advanceTimersByTime(CACHE_TTL_MS + 1);
    expect((await buscarDimensao("economica")).versao_dados).toBe("v2");

    const atual = buscarDimensao("social");
    expect(fetchMock).toHaveBeenCalledTimes(4);
    resolverAntiga(responseJson(respostaMock("v1")));
    expect((await antiga).versao_dados).toBe("v1");

    const compartilhada = buscarDimensao("social");
    expect(fetchMock).toHaveBeenCalledTimes(4);
    resolverAtual(responseJson(respostaMock("v2")));
    const respostas = await Promise.all([atual, compartilhada]);
    expect(respostas.map((r) => r.versao_dados)).toEqual(["v2", "v2"]);
  });

  it("não prolonga silenciosamente o cache expirado quando a revalidação falha", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(responseJson(respostaMock("v1", "ok")))
      .mockResolvedValueOnce(responseJson({ detail: "Indisponível" }, false, 503));
    vi.stubGlobal("fetch", fetchMock);

    await buscarDimensao("economica", { indicador: "cfem_arrecadada" });
    vi.advanceTimersByTime(CACHE_TTL_MS + 1);

    await expect(buscarDimensao("economica", { indicador: "cfem_arrecadada" })).rejects.toThrow("Indisponível");
  });

  it("compartilha uma chamada entre dois consumidores e só cancela o fetch quando ambos abortam", async () => {
    let sinalFetch: AbortSignal | undefined;
    let resolver!: (r: Response) => void;
    const fetchMock = vi.fn().mockImplementation((_url: string, init?: RequestInit) => {
      sinalFetch = init?.signal ?? undefined;
      return new Promise<Response>((res, rej) => {
        resolver = res;
        sinalFetch?.addEventListener("abort", () => rej(new DOMException("Abortado", "AbortError")));
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    const c1 = new AbortController();
    const c2 = new AbortController();
    const p1 = buscarDimensao("economica", { indicador: "pib" }, c1.signal);
    const p2 = buscarDimensao("economica", { indicador: "pib" }, c2.signal);
    expect(fetchMock).toHaveBeenCalledTimes(1);

    // Cancelar c1 não aborta a chamada de rede nem c2
    c1.abort();
    await expect(p1).rejects.toThrow();
    expect(sinalFetch?.aborted).toBe(false);

    resolver(responseJson(respostaMock("v1", "ok")));
    const r2 = await p2;
    expect(r2.notas).toEqual(["ok"]);

    // Novo teste: cancelar ambos os consumidores aborta o fetch compartilhado
    limparCacheApi();
    const c3 = new AbortController();
    const c4 = new AbortController();
    const p3 = buscarDimensao("economica", { indicador: "pib" }, c3.signal);
    const p4 = buscarDimensao("economica", { indicador: "pib" }, c4.signal);

    c3.abort();
    expect(sinalFetch?.aborted).toBe(false);
    c4.abort();
    expect(sinalFetch?.aborted).toBe(true);
    await expect(p3).rejects.toThrow();
    await expect(p4).rejects.toThrow();
  });

  it("monta URLs de agregações e resumos e reutiliza cache por versão", async () => {
    expect(
      urlCsvAgregacao("cfem_arrecadada", {
        agrupar: ["municipio", "ano"],
        municipio_id: ["1505536", "1502152"],
        ano_inicio: 2022,
      }),
    ).toBe(
      "/api/v1/agregacoes/cfem_arrecadada.csv?agrupar=ano&agrupar=municipio&municipio_id=1502152&municipio_id=1505536&ano_inicio=2022",
    );

    expect(
      urlCsvResumo("receita_cfem_declarada", {
        municipio_id: ["1505536", "1502152"],
        somar_municipios: true,
      }),
    ).toBe(
      "/api/v1/resumos/receita_cfem_declarada.csv?municipio_id=1502152&municipio_id=1505536&somar_municipios=true",
    );

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        responseJson({ filtros: {}, versao_dados: "v1", notas: [], dados: [], meses_ausentes: [], status: {} }),
      )
      .mockResolvedValueOnce(
        responseJson({ filtros: {}, versao_dados: "v1", notas: [], dados: [], status: {} }),
      );
    vi.stubGlobal("fetch", fetchMock);

    await buscarAgregacao("cfem_arrecadada", { agrupar: ["periodo"] });
    await buscarAgregacao("cfem_arrecadada", { agrupar: ["periodo"] });
    await buscarResumo("receita_cfem_declarada", { somar_municipios: true });
    await buscarResumo("receita_cfem_declarada", { somar_municipios: true });

    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
