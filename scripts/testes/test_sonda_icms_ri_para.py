"""Testes da sonda da parte da RI Carajás na cota-parte do ICMS (sem rede)."""

import json
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from scripts.sondas import icms_ri_para
from scripts.sondas.icms_ri_para import codigo_icms, icms_da_dca, resumir


def test_codigo_icms_por_periodo() -> None:
    assert codigo_icms(2017) == "RO1.7.2.2.01.01.00"
    assert codigo_icms(2018) == "RO1.7.2.8.01.1.0"
    assert codigo_icms(2022) == "RO1.7.2.1.50.0.0"


def test_icms_da_dca_pega_so_a_conta_e_a_coluna() -> None:
    itens = [
        {"cod_conta": "RO1.7.2.1.50.0.0", "coluna": "Receitas Brutas Realizadas", "valor": 100.5},
        {"cod_conta": "RO1.7.2.1.50.0.0", "coluna": "Deduções - FUNDEB", "valor": 20},
        {"cod_conta": "RO1.7.2.1.51.0.0", "coluna": "Receitas Brutas Realizadas", "valor": 7},
    ]
    assert icms_da_dca(itens, 2023) == Decimal("100.5")
    assert icms_da_dca(itens[2:], 2023) is None


def test_resumir_soma_sobre_soma() -> None:
    valores = {"1505536": Decimal(30), "1502152": Decimal(10), "1500107": Decimal(60)}
    r = resumir(valores, ["1505536", "1502152", "1500107", "1500206"])
    assert r["parte_ri_pct"] == 40.0
    assert r["divisao_ri_pct"] == {"Parauapebas": 75.0, "Canaã dos Carajás": 25.0}
    assert r["municipios_sem_valor"] == ["1500206"]
    assert len(r["ri_sem_valor"]) == 10
    assert r["subtotal_para_com_valor"] == "100"
    assert r["municipios_consultados"] == 4


def test_sonda_pagina_anexo_de_2013_e_registra_conflito(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    requisicoes: list[tuple[str, str, int]] = []
    item = {"cod_conta": codigo_icms(2013), "coluna": "Receitas Realizadas", "valor": 20}

    def responder(req: httpx.Request) -> httpx.Response:
        if str(req.url) == icms_ri_para.LOCALIDADES:
            return httpx.Response(200, json=[{"id": 1505536}, {"id": 1502152}])
        params = req.url.params
        codigo, offset = params["id_ente"], int(params.get("offset", "0"))
        requisicoes.append((codigo, params["no_anexo"], offset))
        if offset == 0:
            return httpx.Response(200, json={"items": [item], "hasMore": True})
        ultimo = item if codigo == "1505536" else {**item, "valor": 30}
        return httpx.Response(200, json={"items": [ultimo], "hasMore": False})

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    monkeypatch.setattr(icms_ri_para.httpx, "Client", lambda **_: cliente)
    monkeypatch.setattr(icms_ri_para.time, "sleep", lambda _: None)
    saida = tmp_path / "sonda.json"
    assert icms_ri_para.main(["--anos", "2013", "--saida", str(saida)]) == 0
    assert requisicoes == [
        ("1505536", "Anexo I-C", 0), ("1505536", "Anexo I-C", 1),
        ("1502152", "Anexo I-C", 0), ("1502152", "Anexo I-C", 1),
    ]
    ano = json.loads(saida.read_text(encoding="utf-8"))["anos"]["2013"]
    assert ano["subtotal_para_com_valor"] == "20"
    assert ano["motivos_sem_valor"] == {"1502152": "linhas duplicadas com valores distintos"}
