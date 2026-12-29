"""SUS e FUNDEB como itens da composição da receita corrente (RN-IND-14, decisão do mantenedor de 28/12/2026).

Usa a DCA real de Parauapebas, Marabá e Bom Jesus do Tocantins (`fixtures/siconfi/dca-ic-sus-fundeb.json`), um ano de
cada período de códigos.
"""

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from test_siconfi import ANO, ENTE, FIXTURES, coletar

from observatorio.fontes import siconfi_receitas as receitas
from observatorio.validacao import siconfi as validacao

DCA: dict[str, list[dict[str, Any]]] = json.loads(
    (FIXTURES / "dca-ic-sus-fundeb.json").read_text(encoding="utf-8")
)
PARAUAPEBAS, MARABA, BOM_JESUS = "1505536", "1504208", "1501576"
SUS, FUNDEB = receitas.REPASSES


def _extrair(chave: str) -> receitas.ValoresDca:
    return receitas.extrair_dca(DCA[chave], [], int(chave.split(":")[1]))


@pytest.mark.parametrize(
    ("chave", "sus", "contas_sus", "fundeb", "contas_fundeb"),
    [
        (
            f"{PARAUAPEBAS}:2013",
            "26392154.88",
            "1.7.2.1.33.00.00 + 1.7.2.2.33.00.00",
            "86529482.72",
            "1.7.2.4.01.00.00 + 1.7.2.4.02.00.00",
        ),
        (
            f"{PARAUAPEBAS}:2016",
            "25937125.82",
            "1.7.2.1.33.00.00 + 1.7.2.2.33.00.00",
            "147463841.30",
            "1.7.2.4.01.00.00 + 1.7.2.4.02.00.00",
        ),
        # 2018: a 1.7.1.8.04.0.0 é assistência social, e a complementação já vem na conta do fundo.
        (
            f"{PARAUAPEBAS}:2018",
            "39481386.65",
            "1.7.1.8.03.0.0 + 1.7.2.8.03.0.0",
            "158816570.16",
            "1.7.5.8.01.0.0",
        ),
        (
            f"{PARAUAPEBAS}:2021",
            "52106960.20",
            "1.7.1.8.03.0.0 + 1.7.2.8.03.0.0",
            "226201248.83",
            "1.7.5.8.01.0.0 + 1.7.1.8.09.0.0",
        ),
        (
            f"{MARABA}:2021",
            "67112572.43",
            "1.7.1.8.03.0.0 + 1.7.1.8.04.0.0 + 1.7.2.8.03.0.0",
            "258332140.53",
            "1.7.5.8.01.0.0 + 1.7.5.8.99.0.0",
        ),
        (
            f"{PARAUAPEBAS}:2024",
            "74730081.52",
            "1.7.1.3.00.0.0 + 1.7.2.3.00.0.0",
            "327531313.95",
            "1.7.5.1.00.0.0 + 1.7.1.5.00.0.0",
        ),
    ],
)
def test_soma_e_contas_de_cada_periodo(
    chave: str, sus: str, contas_sus: str, fundeb: str, contas_fundeb: str
) -> None:
    """RN-IND-14: SUS = União + Estado; FUNDEB = fundo + complementação; cada valor diz as contas usadas."""
    extraido = _extrair(chave)
    assert (extraido.valores[SUS], extraido.contas[SUS]) == (Decimal(sus), contas_sus)
    assert (extraido.valores[FUNDEB], extraido.contas[FUNDEB]) == (Decimal(fundeb), contas_fundeb)


def test_transferencia_de_capital_nao_entra() -> None:
    """RN-IND-14, RN-MOD-10: Bom Jesus do Tocantins lançou o SUS de 2019 como capital; o item fica ausente."""
    assert any(i["cod_conta"].startswith("RO2.4") for i in DCA[f"{BOM_JESUS}:2019"])
    extraido = _extrair(f"{BOM_JESUS}:2019")
    assert SUS not in extraido.valores
    assert extraido.ausentes[SUS] == "sem a linha 1.7.1.8.03.0.0 na DCA Anexo I-C"
    assert FUNDEB in extraido.valores


def test_aviso_da_parte_que_falta() -> None:
    """RN-MOD-10: a parte sem conta não vira zero calado; o aviso diz qual falta."""
    maraba = _extrair(f"{MARABA}:2016")
    assert maraba.contas[SUS] == "1.7.2.1.33.00.00"
    assert maraba.avisos == {SUS: "sem conta de transferências do Estado na DCA (1.7.2.2.33.00.00)"}
    assert _extrair(f"{PARAUAPEBAS}:2024").avisos == {}


def test_complementacao_de_maraba_em_outra_conta() -> None:
    """RN-IND-14: a soma de Marabá em 2020 é a linha do FUNDEB no RREO (R$ 206.545.764,16), com aviso."""
    itens = DCA[f"{MARABA}:2020"]
    extraido = receitas.extrair_dca(itens, [], 2020)
    assert extraido.valores[FUNDEB] == Decimal("206545764.16")
    assert "complementação da União lançada em Outras" in extraido.avisos[FUNDEB]
    # Com a conta própria da complementação, a outra não entra: não se sabe o que ela traz.
    propria = {**itens[0], "cod_conta": "RO1.7.1.8.09.0.0", "valor": 10.0}
    com_propria = receitas.extrair_dca([*itens, propria], [], 2020)
    assert com_propria.valores[FUNDEB] == Decimal("136235248.22")
    assert FUNDEB not in com_propria.avisos
    sem_nenhuma = receitas.extrair_dca([i for i in itens if "8.99" not in i["cod_conta"]], [], 2020)
    assert sem_nenhuma.avisos[FUNDEB] == "sem conta de complementação da União na DCA (1.7.1.8.09.0.0)"


def test_conta_repetida_tira_so_o_item() -> None:
    """RN-VPU-11: a mesma conta com dois valores deixa o item ausente, com o motivo."""
    itens = DCA[f"{PARAUAPEBAS}:2024"]
    repetida = next(i for i in itens if i["cod_conta"] == "RO1.7.1.5.00.0.0")
    extraido = receitas.extrair_dca([*itens, {**repetida, "valor": 1.0}], [], 2024)
    assert "RN-VPU-11" in extraido.ausentes[FUNDEB]
    assert SUS in extraido.valores


def test_marca_da_troca_e_prefixos_da_msc() -> None:
    """RN-IND-14: a troca é a da conta obrigatória; na MSC, o grupo da natureza."""
    for indicador in receitas.REPASSES:
        assert [a for a in range(2013, 2026) if receitas.mudou_o_codigo(indicador, a)] == [2018, 2022]
    assert receitas.naturezas_msc(SUS, 2020) == ("171803", "171804", "172803")
    assert receitas.naturezas_msc(SUS, 2024) == ("1713", "1723")
    assert receitas.naturezas_msc(FUNDEB, 2019) == ("175801", "171809")
    assert receitas.naturezas_msc(FUNDEB, 2025) == ("1751", "1715")


def test_aviso_e_contas_chegam_a_observacao(tmp_path: Path) -> None:
    """RN-MOD-10: sem a conta do Estado, a observação sai só com a União, divergente da MSC e com o aviso."""

    def sem_estado(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [i for i in itens if i.get("cod_conta") != "RO1.7.2.3.00.0.0"]

    resultado = validacao.validar(coletar(tmp_path, sem_estado))
    (sus,) = [o for o in resultado.observacoes if o.indicador == SUS]
    assert (sus.municipio_id, sus.ano, sus.valor) == (ENTE, ANO, Decimal("13022899.44"))
    assert (sus.conta_contabil, sus.conferencia) == ("1.7.1.3.00.0.0", "divergente")
    assert sus.aviso == "sem conta de transferências do Estado na DCA (1.7.2.3.00.0.0)"
