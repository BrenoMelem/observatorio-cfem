"""RN-ENT-01, RN-VPU-01: o pacote publicado é lido uma vez por versão, em segundo plano na partida e sob concorrência."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_publicacao_cfem import lote_aprovado

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.main import app
from observatorio.api.repositories.publicacao import indicadores_publicados, manifesto_publicado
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
    monkeypatch.setattr(dimensoes, "_PACOTES", {})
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
    monkeypatch.setattr(dimensoes, "_PACOTES", {})

    with TestClient(app) as cliente:
        app.state.leitura_inicial.join(timeout=5)
        assert cliente.get("/saude").json()["estado"] == "publicacao_invalida"
        assert cliente.get("/api/v1/dimensoes/economica").status_code == 503


def test_pacote_montado_e_reaproveitado(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01: com a versão já montada, a requisição seguinte confere os hashes e não relê parquet nem manifesto."""
    pasta = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    leituras = _contar_leituras(monkeypatch)
    manifestos: list[int] = []

    def contar_manifesto(pasta: Path | None = None) -> dict[str, dict[str, object]]:
        manifestos.append(1)
        return manifesto_publicado(pasta)

    monkeypatch.setattr("observatorio.api.services.dimensoes.manifesto_publicado", contar_manifesto)

    primeiro = dimensoes.ler_pacote()
    segundo = dimensoes.ler_pacote()

    assert segundo is primeiro
    assert (len(leituras), len(manifestos)) == (1, 1)


def test_troca_de_versao_aparece_na_requisicao_seguinte(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01, RN-VPU-03: o pacote guardado vale só para a versão do ponteiro; uma versão nova é montada na hora."""
    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    antiga = publicar(resultado, pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    _contar_leituras(monkeypatch)
    assert dimensoes.ler_pacote().versao == antiga

    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    definicoes["cfem_arrecadada"]["limitacoes"] = "Texto revisado para o teste."
    outro = tmp_path / "indicadores.json"
    outro.write_text(json.dumps(definicoes, ensure_ascii=False), encoding="utf-8")
    nova = publicar(resultado, pasta, outro)

    pacote = dimensoes.ler_pacote()
    assert nova != antiga
    assert pacote.versao == nova
    assert pacote.definicoes["cfem_arrecadada"]["limitacoes"] == "Texto revisado para o teste."
