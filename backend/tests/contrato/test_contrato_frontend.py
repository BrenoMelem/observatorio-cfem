"""O que o front-end pede e lê existe na API (RN-ENT-01). Lê o código de `frontend/src`."""

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from observatorio.api.services.dimensoes import DIMENSOES


@pytest.fixture(scope="session")
def fontes(request: pytest.FixtureRequest) -> dict[str, str]:
    raiz = request.config.rootpath.parent / "frontend" / "src"
    return {p.relative_to(raiz).as_posix(): p.read_text(encoding="utf-8") for p in raiz.rglob("*.ts*")}


def _consultas(fontes: dict[str, str]) -> list[tuple[str, dict[str, Any]]]:
    """As chamadas de `buscarDimensao` e os filtros de `filtrosApiPorDimensao`."""
    trecho = fontes["Utils/integracaoApi.ts"].split("export function filtrosApiPorDimensao")[1]
    trecho = trecho.split("const COR_PARAUAPEBAS")[0]
    economica, social, _ = (re.findall(r'"([a-z_]+)"', p) for p in re.split(r"periodicidade:", trecho)[1:])
    anual = {"periodicidade": "anual"}
    return [
        ("economica", anual | {"indicador": [i for i in economica if i not in ("anual", "social")]}),
        ("social", anual | {"indicador": [i for i in social if i == "populacao_estimada"]}),
        ("ambiental", anual | {"indicador": "despesa_funcao_liquidada", "categoria": "total"}),
        ("institucional", anual | {"indicador": "despesa_funcao_liquidada", "categoria": "total"}),
        ("economica", anual | {"indicador": ["cfem_arrecadada", "receita_cfem_declarada"]}),
        ("economica", anual | {"indicador": "despesa_funcao_liquidada", "categoria": "total"}),
        *(
            ("economica", anual | {"indicador": f"despesa_funcao_{e}", "municipio_id": "1505536"})
            for e in ("empenhada", "liquidada", "paga")
        ),
    ]


def test_indicadores_citados_pelo_front_existem_na_dimensao_economica(fontes: dict[str, str]) -> None:
    citados = set(re.findall(r'indicadorApi: "([a-z_]+)"', fontes["Utils/integracaoApi.ts"]))
    assert citados
    assert citados <= set(DIMENSOES["economica"]) | set(DIMENSOES["social"])


def test_consultas_do_front_respondem(pasta: Path, cliente: TestClient, fontes: dict[str, str]) -> None:
    consultas = _consultas(fontes)
    assert len(consultas[0][1]["indicador"]) >= 9
    for dimensao, filtros in consultas:
        for sufixo in ("", ".csv"):
            url = f"/api/v1/dimensoes/{dimensao}{sufixo}?{urlencode(filtros, doseq=True)}"
            assert cliente.get(url).status_code == 200, url


def _tipos(fonte: str, interface: str) -> set[str]:
    corpo = re.search(rf"export interface {interface} \{{(.*?)\n\}}", fonte, re.DOTALL)
    assert corpo, interface
    return set(re.findall(r"^\s{2}(\w+)\??:", corpo.group(1), re.MULTILINE))


@pytest.mark.parametrize(
    ("interface", "esquema"),
    [
        ("Observacao", "Observacao"),
        ("StatusIndicador", "StatusIndicador"),
        ("Metadados", "Metadados"),
        ("RespostaDimensao", "RespostaDimensao"),
        ("Saude", "Saude"),
    ],
)
def test_campos_que_o_front_declara_existem_no_contrato(
    fontes: dict[str, str], contrato: dict[str, Any], interface: str, esquema: str
) -> None:
    declarados = _tipos(fontes["Types/api.ts"], interface)
    assert declarados <= set(contrato["components"]["schemas"][esquema]["properties"])


@pytest.mark.parametrize(
    ("tipo", "campo"),
    [
        ("NivelTerritorial", "nivel_territorial"),
        ("NaturezaValor", "natureza_valor"),
        ("EstadoValidacao", "estado_validacao"),
    ],
)
def test_front_conhece_todos_os_valores_que_a_api_envia(
    fontes: dict[str, str], contrato: dict[str, Any], tipo: str, campo: str
) -> None:
    uniao = re.search(rf"export type {tipo} =(.*?);", fontes["Types/api.ts"], re.DOTALL)
    assert uniao, tipo
    enviados = contrato["components"]["schemas"]["Observacao"]["properties"][campo]["enum"]
    assert set(enviados) <= set(re.findall(r'"([^"]+)"', uniao.group(1)))


def test_demonstracao_pede_so_o_indicador_que_desenha(request: pytest.FixtureRequest) -> None:
    """RN-ENT-03: `demo/grafico-cfem.html` não baixa a dimensão inteira para desenhar um indicador."""
    pagina = (request.config.rootpath / "demo" / "grafico-cfem.html").read_text(encoding="utf-8")
    parametros = re.search(r"new URLSearchParams\(\{(.*?)\}\)", pagina)
    assert parametros
    assert "indicador" in parametros.group(1)
