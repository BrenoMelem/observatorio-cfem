"""Parâmetro inválido responde 4xx com mensagem curta, nunca 500."""

from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from contrato.limites import MAX_BYTES_ERRO

LIXO = (
    "",
    " ",
    "abc",
    "-1",
    "0",
    "13",
    "1.5",
    "1e9",
    "9" * 40,
    "null",
    "' OR 1=1 --",
    "%00",
    "é🚀",
    "x" * 5000,
    "١٥٠٥٥٣٦",
)
COMUNS = ("municipio_id", "ano_inicio", "ano_fim", "categoria")
PARAMETROS = {
    "/api/v1/dimensoes/economica": (*COMUNS, "periodicidade", "indicador"),
    "/api/v1/dimensoes/economica.csv": (*COMUNS, "periodicidade", "indicador"),
    "/api/v1/agregacoes/cfem_arrecadada": (
        *COMUNS,
        "agrupar",
        "base",
        "mes_inicio",
        "mes_fim",
        "limite",
        "substancia",
        "titular_id",
        "tipo_titular",
        "comparar_media",
    ),
    "/api/v1/agregacoes/cfem_arrecadada.csv": (*COMUNS, "agrupar", "base", "mes_inicio", "mes_fim", "limite"),
    "/api/v1/resumos/receita_cfem_declarada": (*COMUNS, "somar_municipios"),
}
CASOS = [(rota, nome) for rota, nomes in PARAMETROS.items() for nome in nomes]


@pytest.mark.parametrize(("rota", "nome"), CASOS)
def test_valor_qualquer_nunca_da_500(pasta: Path, cliente: TestClient, rota: str, nome: str) -> None:
    for valor in LIXO:
        resposta = cliente.get(f"{rota}?{nome}={quote(valor)}")
        assert resposta.status_code in (200, 422), f"{nome}={valor[:30]!r}: {resposta.status_code}"
        if resposta.status_code == 422:
            assert len(resposta.content) <= MAX_BYTES_ERRO + 6 * len(valor), "erro grande demais"


@pytest.mark.parametrize("caminho", ["x" * 3000, "..%2F..%2Fpacote.json", "%00", "economica.json", ".csv"])
def test_caminho_qualquer_responde_404(pasta: Path, cliente: TestClient, caminho: str) -> None:
    for prefixo in ("/api/v1/dimensoes/", "/api/v1/agregacoes/", "/api/v1/resumos/"):
        assert cliente.get(prefixo + caminho).status_code == 404


@pytest.mark.parametrize(
    "consulta",
    [
        "municipio_id=15055",
        "periodicidade=diaria",
        "ano_inicio=1899",
        "ano_inicio=2025&ano_fim=2024",
        "indicador=nenhum",
    ],
)
def test_valor_invalido_na_dimensao_responde_422(pasta: Path, cliente: TestClient, consulta: str) -> None:
    for rota in ("/api/v1/dimensoes/economica", "/api/v1/dimensoes/economica.csv"):
        assert cliente.get(f"{rota}?{consulta}").status_code == 422


@pytest.mark.parametrize(
    "consulta",
    [
        "municipio_id=1500000",
        "agrupar=estado",
        "base=mundo",
        "mes_inicio=13",
        "mes_inicio=5&mes_fim=4",
        "limite=0",
        "categoria=produtor",
        "ano_inicio=2025&ano_fim=2024",
    ],
)
def test_valor_invalido_na_agregacao_responde_422(pasta: Path, cliente: TestClient, consulta: str) -> None:
    for rota in ("/api/v1/agregacoes/cfem_arrecadada", "/api/v1/agregacoes/cfem_arrecadada.csv"):
        assert cliente.get(f"{rota}?{consulta}").status_code == 422
