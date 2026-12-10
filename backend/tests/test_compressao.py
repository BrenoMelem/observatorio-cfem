"""Compressão gzip das respostas da API (decisão do mantenedor de 09/12/2026, etapa 4 do plano de desempenho)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_publicacao_cfem import lote_aprovado

from observatorio.api.main import app
from observatorio.publicacao.pacote import publicar


@pytest.fixture
def cliente(tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    pasta = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    return TestClient(app)


@pytest.mark.parametrize("rota", ["/api/v1/dimensoes/economica", "/api/v1/dimensoes/economica.csv"])
def test_resposta_comprimida_quando_pedida(cliente: TestClient, rota: str) -> None:
    """Com `Accept-Encoding: gzip`, JSON e CSV vêm comprimidos e, descomprimidos, iguais aos sem compressão."""
    comprimida = cliente.get(rota, headers={"Accept-Encoding": "gzip"})
    simples = cliente.get(rota, headers={"Accept-Encoding": "identity"})

    assert comprimida.status_code == simples.status_code == 200
    assert comprimida.headers["content-encoding"] == "gzip"
    assert "content-encoding" not in simples.headers
    assert len(simples.content) > 1024
    assert comprimida.content == simples.content  # o cliente de teste descomprime sozinho


def test_resposta_pequena_sem_compressao(cliente: TestClient) -> None:
    """Abaixo de 1 KB, comprimir não compensa: `/saude` vem sem compressão mesmo pedindo gzip."""
    resposta = cliente.get("/saude", headers={"Accept-Encoding": "gzip"})

    assert "content-encoding" not in resposta.headers
    assert json.loads(resposta.content)["estado"] == "pronto"
