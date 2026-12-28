"""Cada filtro restringe o que diz restringir, e resultado vazio é 200 com lista vazia (RN-CFE-07)."""

import csv
import io
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from contrato.apoio_contrato import CANAA, publicar_pacote
from observatorio.api.services.dimensoes import DIMENSOES

ECONOMICA = "/api/v1/dimensoes/economica"
AGREGACAO = "/api/v1/agregacoes/cfem_arrecadada"


def _dados(cliente: TestClient, url: str) -> list[dict[str, Any]]:
    resposta = cliente.get(url)
    assert resposta.status_code == 200, resposta.text
    dados: list[dict[str, Any]] = resposta.json()["dados"]
    return dados


@pytest.mark.parametrize("rota", [ECONOMICA, AGREGACAO + "?agrupar=municipio&agrupar=ano"])
def test_filtro_de_municipio(pasta: Path, cliente: TestClient, rota: str) -> None:
    separador = "&" if "?" in rota else "?"
    dados = _dados(cliente, f"{rota}{separador}municipio_id={CANAA}")
    assert dados
    assert {o["municipio_id"] for o in dados} <= {CANAA, None}


@pytest.mark.parametrize("rota", [ECONOMICA, AGREGACAO])
def test_filtro_de_ano(pasta: Path, cliente: TestClient, rota: str) -> None:
    assert {o["ano"] for o in _dados(cliente, f"{rota}?ano_inicio=2025&ano_fim=2025")} == {2025}


def test_filtros_de_indicador_categoria_e_periodicidade(pasta: Path, cliente: TestClient) -> None:
    dados = _dados(cliente, f"{ECONOMICA}?indicador=cfem_arrecadada&indicador=pib_municipal")
    assert {o["indicador"] for o in dados} == {"cfem_arrecadada", "pib_municipal"}
    dados = _dados(cliente, f"{ECONOMICA}?categoria=total")
    assert dados and {o["categoria"] for o in dados} == {"total"}
    anual = _dados(cliente, f"{ECONOMICA}?indicador=cfem_arrecadada&periodicidade=anual")
    assert {(o["mes"], o["valor"]) for o in anual} == {(None, "120.00")}


def test_filtros_de_mes_limite_substancia_e_titular(pasta: Path, cliente: TestClient) -> None:
    (um,) = _dados(cliente, f"{AGREGACAO}?mes_inicio=1&mes_fim=2")
    assert um["valor"] == "40.00"
    assert len(_dados(cliente, f"{AGREGACAO}?agrupar=municipio&limite=1")) == 1
    assert _dados(cliente, f"{AGREGACAO}?substancia=ferro&titular_id=33592510000154")
    assert _dados(cliente, f"{AGREGACAO}?substancia=OURO") == []


@pytest.mark.parametrize(
    "url",
    [
        f"{ECONOMICA}?ano_inicio=1900&ano_fim=1901",
        f"{ECONOMICA}?municipio_id=9999999&indicador=cfem_arrecadada",
        f"{ECONOMICA}?categoria=nenhuma",
        f"{AGREGACAO}?ano_inicio=1900&ano_fim=1901",
        f"{AGREGACAO}?titular_id=00000000000000",
        "/api/v1/dimensoes/social?indicador=populacao_estimada",
    ],
)
def test_resultado_vazio_nas_duas_formas(pasta: Path, cliente: TestClient, url: str) -> None:
    """RN-CFE-07: sem observação no recorte não é erro, e o CSV sai só com o cabeçalho."""
    assert _dados(cliente, url) == []
    rota, _, consulta = url.partition("?")
    resposta = cliente.get(f"{rota}.csv?{consulta}")
    assert resposta.status_code == 200, resposta.text
    assert len(list(csv.reader(io.StringIO(resposta.content.decode("utf-8-sig")), delimiter=";"))) == 1


def test_pacote_sem_nenhuma_observacao(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch, cliente: TestClient
) -> None:
    """RN-ENT-04: manifesto válido sem lote publicado responde 200, com o motivo de cada ausência."""
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(publicar_pacote(tmp_path / "vazio", manifesto, {})))
    assert cliente.get("/saude").json()["estado"] == "sem_publicacao"
    assert cliente.get("/api/v1/indicadores/status").status_code == 200
    for dimensao in DIMENSOES:
        corpo = cliente.get(f"/api/v1/dimensoes/{dimensao}").json()
        assert corpo["dados"] == []
        assert all(s["motivo"] for s in corpo["status"])
        assert cliente.get(f"/api/v1/dimensoes/{dimensao}.csv").status_code == 200
    for indicador in ("cfem_arrecadada", "cfem_estimada?agrupar=categoria"):
        assert _dados(cliente, f"/api/v1/agregacoes/{indicador}") == []
