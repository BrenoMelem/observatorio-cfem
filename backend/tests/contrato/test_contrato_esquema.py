"""Esquema de cada resposta contra o OpenAPI versionado (RN-ENT-03, RN-ENT-05)."""

import csv
import io
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from contrato.rotas import CSV, JSON, TODAS
from observatorio.api.dtos.agregacao import Agregado
from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.dtos.resumo import Resumo
from observatorio.api.main import app


def conferir(contrato: dict[str, Any], caminho: str, status: int, corpo: object) -> None:
    """O corpo obedece ao esquema que o contrato declara para este caminho e status."""
    respostas = contrato["paths"][caminho]["get"]["responses"]
    assert str(status) in respostas, f"{caminho}: status {status} fora do contrato"
    esquema = respostas[str(status)]["content"]["application/json"]["schema"]
    validador = Draft202012Validator({**esquema, "components": contrato["components"]})
    erros = [f"{list(e.absolute_path)}: {e.message[:200]}" for e in validador.iter_errors(corpo)]
    assert not erros, erros[:5]


def test_inventario_cobre_todas_as_rotas_do_contrato() -> None:
    """Rota nova sem teste de contrato reprova aqui."""
    cobertas = {caminho for caminho, _ in JSON} | {
        "/api/v1/dimensoes/{dimensao}.csv",
        "/api/v1/agregacoes/{indicador}.csv",
        "/api/v1/resumos/{indicador}.csv",
    }
    assert set(app.openapi()["paths"]) == cobertas


@pytest.mark.parametrize(("caminho", "url"), JSON)
def test_resposta_json_obedece_o_contrato(
    pasta: Path, cliente: TestClient, contrato: dict[str, Any], caminho: str, url: str
) -> None:
    resposta = cliente.get(url)
    assert resposta.status_code == 200, resposta.text
    conferir(contrato, caminho, 200, resposta.json())


@pytest.mark.parametrize("url", CSV)
def test_resposta_csv_tem_bom_cabecalho_e_colunas(pasta: Path, cliente: TestClient, url: str) -> None:
    resposta = cliente.get(url)
    assert resposta.status_code == 200, resposta.text
    assert resposta.headers["content-type"] == "text/csv; charset=utf-8"
    assert resposta.content.startswith(b"\xef\xbb\xbf")
    leitor = csv.DictReader(io.StringIO(resposta.content.decode("utf-8-sig")), delimiter=";")
    modelo = Agregado if "/agregacoes/" in url else Resumo if "/resumos/" in url else Observacao
    assert set(leitor.fieldnames or ()) == {*modelo.model_fields, "metodo", "limitacoes"}
    linhas = list(leitor)
    assert linhas
    assert all(None not in x for x in linhas)


ERROS = (
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/nenhuma", 404),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/nenhum", 404),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/social?municipio_id=x", 422),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/social?ano_inicio=x", 422),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/social?ano_inicio=2025&ano_fim=2020", 422),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_arrecadada?base=para", 422),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_arrecadada?limite=0", 422),
    ("/api/v1/dimensoes/{dimensao}.csv", "/api/v1/dimensoes/social.csv?municipio_id=x", 422),
    ("/api/v1/agregacoes/{indicador}.csv", "/api/v1/agregacoes/cfem_recebida.csv", 422),
    ("/api/v1/resumos/{indicador}", "/api/v1/resumos/preco_cobre", 404),
    ("/api/v1/resumos/{indicador}", "/api/v1/resumos/pib?ano_inicio=2025&ano_fim=2020", 422),
    ("/api/v1/resumos/{indicador}.csv", "/api/v1/resumos/pib_indice.csv?municipio_id=x", 422),
)


@pytest.mark.parametrize(("caminho", "url", "status"), ERROS)
def test_resposta_de_erro_obedece_o_contrato(
    pasta: Path, cliente: TestClient, contrato: dict[str, Any], caminho: str, url: str, status: int
) -> None:
    resposta = cliente.get(url)
    assert resposta.status_code == status, resposta.text
    conferir(contrato, caminho, status, resposta.json())


@pytest.mark.parametrize("url", TODAS)
def test_etag_e_304(pasta: Path, cliente: TestClient, url: str) -> None:
    """RN-ENT-01: rotas de dados revalidam por ETag; `/saude` não usa."""
    primeira = cliente.get(url)
    if url == "/saude":
        assert "etag" not in primeira.headers
        return
    repetida = cliente.get(url, headers={"If-None-Match": primeira.headers["etag"]})
    assert repetida.status_code == 304
    assert repetida.content == b""
