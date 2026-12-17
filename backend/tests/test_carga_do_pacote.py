"""RN-ENT-01, RN-VPU-01: o pacote publicado é lido uma vez por versão, em segundo plano na partida e sob concorrência."""

import json
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_publicacao_cfem import lote_aprovado

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.main import app
from observatorio.api.repositories.publicacao import (
    PublicacaoInvalida,
    conferir_versao,
    indicadores_publicados,
    manifesto_publicado,
)
from observatorio.api.services import dimensoes
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.publicacao.pacote import publicar


def _contar_leituras(monkeypatch: pytest.MonkeyPatch, espera: float = 0.0) -> list[int]:
    """Troca a leitura dos parquets por uma que conta as chamadas e demora, e esvazia a memória da API."""
    chamadas: list[int] = []

    def lenta(pasta: Path, descricao: DescricaoPacote) -> list[Observacao]:
        chamadas.append(1)
        time.sleep(espera)
        return indicadores_publicados(pasta, descricao)

    monkeypatch.setattr("observatorio.api.services.dimensoes.indicadores_publicados", lenta)
    return chamadas


def test_leituras_simultaneas_leem_o_pacote_uma_vez(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01: requisições que chegam juntas com a memória vazia esperam uma única leitura da versão."""
    pasta = tmp_path / "publicado"
    versao = publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    chamadas = _contar_leituras(monkeypatch, espera=0.2)

    with ThreadPoolExecutor(max_workers=8) as executor:
        pacotes = list(executor.map(lambda _: dimensoes.ler_pacote(), range(8)))

    assert len(chamadas) == 1
    assert {p.versao for p in pacotes} == {versao}


def test_pacote_lido_em_segundo_plano_na_partida(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01: a API sobe sem esperar a leitura; `/saude` espera a mesma leitura e só então diz "pronto"."""
    pasta = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    chamadas = _contar_leituras(monkeypatch, espera=1.0)

    inicio = time.monotonic()
    with TestClient(app) as cliente:
        assert time.monotonic() - inicio < 0.9  # a partida não esperou a leitura de 1 s
        assert cliente.get("/saude").json()["estado"] == "pronto"
        assert cliente.get("/api/v1/dimensoes/economica").status_code == 200
        app.state.leitura_inicial.join(timeout=5)
    assert len(chamadas) == 1


def test_pacote_invalido_na_partida_nao_impede_a_api(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-01: com hash divergente na partida, a API sobe e informa a publicação inválida, sem expor dados."""
    pasta = tmp_path / "publicado"
    versao = publicar(lote_aprovado(tmp_path), pasta, manifesto)
    (pasta / "versoes" / versao / "cfem_arrecadada.parquet").write_bytes(b"corrompido")
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))

    with TestClient(app) as cliente:
        app.state.leitura_inicial.join(timeout=5)
        assert cliente.get("/saude").json()["estado"] == "publicacao_invalida"
        assert cliente.get("/api/v1/dimensoes/economica").status_code == 503


def test_pacote_montado_e_reaproveitado(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01, D1: com a versão montada, a leitura seguinte recalcula os hashes de todos os arquivos (lê os bytes
    do disco), mas não converte os parquets nem valida o manifesto de novo."""
    pasta = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    leituras = _contar_leituras(monkeypatch)
    manifestos: list[int] = []

    def contar_manifesto(pasta: Path | None = None) -> dict[str, dict[str, object]]:
        manifestos.append(1)
        return manifesto_publicado(pasta)

    monkeypatch.setattr("observatorio.api.services.dimensoes.manifesto_publicado", contar_manifesto)
    conferencias: list[int] = []

    def contar_conferencia(versao: Path, descricao: DescricaoPacote) -> None:
        conferencias.append(1)
        conferir_versao(versao, descricao)

    monkeypatch.setattr("observatorio.api.repositories.publicacao.conferir_versao", contar_conferencia)

    primeiro = dimensoes.ler_pacote()
    segundo = dimensoes.ler_pacote()

    assert segundo is primeiro
    assert (len(leituras), len(manifestos)) == (1, 1)
    assert len(conferencias) == 2  # D1: os hashes são recalculados em cada leitura


def _manifesto_revisado(tmp_path: Path, manifesto: Path, texto: str = "Texto revisado para o teste.") -> Path:
    """Um manifesto com outro texto de limitações: publicado, gera uma versão nova do pacote."""
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    definicoes["cfem_arrecadada"]["limitacoes"] = texto
    outro = tmp_path / "indicadores.json"
    outro.write_text(json.dumps(definicoes, ensure_ascii=False), encoding="utf-8")
    return outro


def _esperar_leitura() -> None:
    leitura = dimensoes._ESTADO.leitura
    if leitura is not None:
        leitura.join(timeout=10)


def test_troca_de_versao_aparece_quando_a_leitura_termina(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01, RN-VPU-03: o pacote guardado vale só para a versão em vigor; a nova entra quando estiver lida."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    _contar_leituras(monkeypatch)
    assert dimensoes.ler_pacote().versao == antiga

    nova = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto))
    dimensoes.ler_pacote()
    _esperar_leitura()
    pacote = dimensoes.ler_pacote()

    assert nova != antiga
    assert pacote.versao == nova
    assert pacote.definicoes["cfem_arrecadada"]["limitacoes"] == "Texto revisado para o teste."


def test_versao_anterior_servida_durante_a_leitura_da_nova(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D3 (decisão de 09/12/2026): com a versão nova sendo lida, a requisição recebe a anterior sem esperar."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    leituras = _contar_leituras(monkeypatch, espera=1.0)
    dimensoes.ler_pacote()
    nova = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto))

    inicio = time.monotonic()
    durante = [dimensoes.ler_pacote().versao for _ in range(3)]
    assert time.monotonic() - inicio < 0.9  # ninguém esperou a leitura de 1 s
    _esperar_leitura()

    assert durante == [antiga] * 3
    assert dimensoes.ler_pacote().versao == nova
    assert len(leituras) == 2  # uma leitura por versão, mesmo com três requisições durante a troca


def test_versao_anterior_corrompida_durante_a_troca_responde_503(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-01, D1: a versão anterior servida durante a troca tem os hashes conferidos a cada requisição."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    _contar_leituras(monkeypatch, espera=1.0)
    dimensoes.ler_pacote()
    publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto))
    (pasta / "versoes" / antiga / "cfem_arrecadada.parquet").write_bytes(b"corrompido")

    with pytest.raises(PublicacaoInvalida):
        dimensoes.ler_pacote()
    _esperar_leitura()


def test_versao_nova_invalida_responde_503_e_tenta_de_novo_depois(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D3 (decisão de 09/12/2026): versão nova inválida responde 503, sem reler a cada requisição, até a nova tentativa."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    publicar(resultado, pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    dimensoes.ler_pacote()
    nova = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto))
    tentativas: list[str] = []
    quebrada = {"sim": True}

    def leitura(pasta_versao: Path, descricao: DescricaoPacote) -> list[Observacao]:
        tentativas.append(descricao.versao)
        if quebrada["sim"]:
            raise PublicacaoInvalida("Observações publicadas inválidas")
        return indicadores_publicados(pasta_versao, descricao)

    monkeypatch.setattr("observatorio.api.services.dimensoes.indicadores_publicados", leitura)
    dimensoes.ler_pacote()  # ainda a anterior; a nova começa a ser lida e falha
    _esperar_leitura()
    for _ in range(3):
        with pytest.raises(PublicacaoInvalida):
            dimensoes.ler_pacote()
    assert tentativas == [nova]  # as três requisições responderam 503 sem reler

    quebrada["sim"] = False
    monkeypatch.setattr(dimensoes, "NOVA_TENTATIVA_S", 0.0)
    assert dimensoes.ler_pacote().versao == nova
    assert tentativas == [nova, nova]


def test_trocas_sobrepostas_leem_uma_versao_por_vez(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01, D3: trocas rapidas nao iniciam leituras completas concorrentes nem repetidas."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    assert dimensoes.ler_pacote().versao == antiga

    nova = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto, "Segunda versao."))
    iniciou = threading.Event()
    liberar = threading.Event()
    leituras: list[str] = []

    def leitura(pasta_versao: Path, descricao: DescricaoPacote) -> list[Observacao]:
        leituras.append(descricao.versao)
        if descricao.versao == nova:
            iniciou.set()
            if not liberar.wait(timeout=10):
                raise PublicacaoInvalida("Tempo esgotado na leitura do teste")
        return indicadores_publicados(pasta_versao, descricao)

    monkeypatch.setattr("observatorio.api.services.dimensoes.indicadores_publicados", leitura)
    assert dimensoes.ler_pacote().versao == antiga
    assert iniciou.wait(timeout=10)
    primeira_leitura = dimensoes._ESTADO.leitura
    assert primeira_leitura is not None

    mais_nova = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto, "Terceira versao."))
    assert dimensoes.ler_pacote().versao == antiga
    assert dimensoes._ESTADO.leitura is primeira_leitura
    assert leituras == [nova]

    liberar.set()
    primeira_leitura.join(timeout=10)
    assert not primeira_leitura.is_alive()
    assert dimensoes.ler_pacote().versao == antiga
    _esperar_leitura()
    assert dimensoes.ler_pacote().versao == mais_nova
    assert leituras == [nova, mais_nova]


def test_rollback_durante_leitura_nao_promove_versao_superada(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D3: o retorno do ponteiro à anterior impede a promoção da versão que ainda está carregando."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    ponteiro = pasta / "pacote.json"
    descricao_antiga = ponteiro.read_bytes()
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    pacote_antigo = dimensoes.ler_pacote()
    publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto))
    iniciou = threading.Event()
    liberar = threading.Event()

    def leitura(pasta_versao: Path, descricao: DescricaoPacote) -> list[Observacao]:
        iniciou.set()
        assert liberar.wait(timeout=10)
        return indicadores_publicados(pasta_versao, descricao)

    monkeypatch.setattr(dimensoes, "indicadores_publicados", leitura)
    assert dimensoes.ler_pacote().versao == antiga
    try:
        assert iniciou.wait(timeout=10)
        ponteiro.write_bytes(descricao_antiga)
    finally:
        liberar.set()
        _esperar_leitura()
    assert dimensoes.ler_pacote() is pacote_antigo


@pytest.mark.parametrize("retorna_antiga", [False, True])
def test_retry_aguarda_leitura_ja_iniciada(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch, retorna_antiga: bool
) -> None:
    """D3: uma nova tentativa não lê nem promove o pacote em paralelo à montagem já em curso."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    ponteiro = pasta / "pacote.json"
    descricao_antiga = ponteiro.read_bytes()
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    assert dimensoes.ler_pacote().versao == antiga
    falha = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto, "Versão com falha."))
    descricao_falha = ponteiro.read_bytes()
    iniciou = threading.Event()
    iniciou_retry = threading.Event()
    liberar = threading.Event()
    tentativas: list[str] = []
    esperar = dimensoes._TRAVA_LEITURA.wait_for

    def esperar_retry(condicao: Callable[[], bool]) -> bool:
        iniciou_retry.set()
        return esperar(condicao)

    def leitura(pasta_versao: Path, descricao: DescricaoPacote) -> list[Observacao]:
        tentativas.append(descricao.versao)
        if descricao.versao == falha and tentativas == [falha]:
            raise PublicacaoInvalida("Falha transitória")
        if descricao.versao != falha:
            iniciou.set()
            assert liberar.wait(timeout=10)
        return indicadores_publicados(pasta_versao, descricao)

    monkeypatch.setattr(dimensoes, "indicadores_publicados", leitura)
    monkeypatch.setattr(dimensoes._TRAVA_LEITURA, "wait_for", esperar_retry)
    assert dimensoes.ler_pacote().versao == antiga
    _esperar_leitura()
    nova = publicar(resultado, pasta, _manifesto_revisado(tmp_path, manifesto, "Versão em leitura."))
    assert dimensoes.ler_pacote().versao == antiga
    with ThreadPoolExecutor(max_workers=1) as executor:
        try:
            assert iniciou.wait(timeout=10)
            ponteiro.write_bytes(descricao_falha)
            monkeypatch.setattr(dimensoes, "NOVA_TENTATIVA_S", 0.0)
            recuperado = executor.submit(dimensoes.ler_pacote)
            assert iniciou_retry.wait(timeout=10)
            assert not recuperado.done()
            assert tentativas == [falha, nova]
            if retorna_antiga:
                ponteiro.write_bytes(descricao_antiga)
        finally:
            liberar.set()
            _esperar_leitura()
        esperada = antiga if retorna_antiga else falha
        assert recuperado.result(timeout=10).versao == esperada
    assert tentativas == ([falha, nova] if retorna_antiga else [falha, nova, falha])
    assert dimensoes.ler_pacote().versao == esperada
