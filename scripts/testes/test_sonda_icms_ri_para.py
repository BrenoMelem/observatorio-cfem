"""Testes da sonda da parte da RI Carajás na cota-parte do ICMS (sem rede)."""

from decimal import Decimal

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
