"""Impostos próprios, IPTU, ISSQN, FPM e as proporções da receita e do PIB (RN-IND-14, decisão de 26/12/2026).

As contas de cada período vêm da DCA real de Canaã dos Carajás (2013, 2017, 2020, 2022 e 2023) e de Parauapebas (2023),
em `fixtures/siconfi/dca-ic-periodos.json`; o PIB de 2023 é o do IBGE (SIDRA 5938).
"""

import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from test_siconfi import ANO, ENTE, FIXTURES, coletar

from observatorio.fontes import siconfi_receitas as receitas
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.publicacao import impostos_no_pib
from observatorio.publicacao.derivados import DERIVADORES, derivar
from observatorio.validacao import siconfi as validacao

PERIODOS: dict[str, list[dict[str, Any]]] = json.loads(
    (FIXTURES / "dca-ic-periodos.json").read_text(encoding="utf-8")
)
CANAA, PARAUAPEBAS = "1502152", "1505536"
PERCENTUAL = validacao.INDICADOR_PERCENTUAL_IMPOSTOS
FPM_2020 = "1.7.1.8.01.2.0 + 1.7.1.8.01.3.0 + 1.7.1.8.01.4.0"


def _extrair(chave: str) -> receitas.ValoresDca:
    return receitas.extrair_dca(PERIODOS[chave], [], int(chave.split(":")[1]))


@pytest.mark.parametrize(
    ("chave", "impostos", "iptu", "issqn"),
    [
        (f"{CANAA}:2023", "231090934.09", "5405262.90", "187253197.82"),
        (f"{PARAUAPEBAS}:2023", "399008982.49", "7347748.89", "252034917.68"),
    ],
)
def test_valores_de_2023_da_dca(chave: str, impostos: str, iptu: str, issqn: str) -> None:
    """RN-IND-14: os valores conferidos na DCA de 2023."""
    valores = _extrair(chave).valores
    assert valores[receitas.INDICADOR_IMPOSTOS] == Decimal(impostos)
    assert valores[receitas.INDICADOR_IPTU] == Decimal(iptu)
    assert valores[receitas.INDICADOR_ISSQN] == Decimal(issqn)


@pytest.mark.parametrize("ano", [2013, 2017, 2020, 2022, 2023])
def test_todos_os_periodos_tem_as_quatro_contas(ano: int) -> None:
    """RN-IND-14: o código de cada período acha a linha na DCA real; o IPTU e o ISSQN cabem nos impostos."""
    valores = _extrair(f"{CANAA}:{ano}").valores
    assert set(receitas.COMPOSICAO) <= valores.keys()
    partes = valores[receitas.INDICADOR_IPTU] + valores[receitas.INDICADOR_ISSQN]
    assert 0 < partes < valores[receitas.INDICADOR_IMPOSTOS]


def test_fpm_de_2018_a_2021_soma_as_cotas_e_as_de_1_por_cento_podem_faltar() -> None:
    """RN-IND-14: de 2018 a 2021 a conta-mãe inclui o ITR; o FPM é a soma das três contas dele."""
    itens = PERIODOS[f"{CANAA}:2020"]
    assert _extrair(f"{CANAA}:2020").valores[receitas.INDICADOR_FPM] == Decimal("19136003.34")
    sem_extra = [i for i in itens if i["cod_conta"] not in ("RO1.7.1.8.01.3.0", "RO1.7.1.8.01.4.0")]
    menor = receitas.extrair_dca(sem_extra, [], 2020).valores[receitas.INDICADOR_FPM]
    assert 0 < menor < Decimal("19136003.34")
    sem_mensal = [i for i in itens if i["cod_conta"] != "RO1.7.1.8.01.2.0"]
    extraido = receitas.extrair_dca(sem_mensal, [], 2020)
    assert receitas.INDICADOR_FPM not in extraido.valores and extraido.ausentes[receitas.INDICADOR_FPM]


def test_conta_que_falta_e_lacuna_e_nao_zero() -> None:
    """RN-MOD-10: sem a linha do IPTU, o IPTU fica ausente, com o motivo; os outros saem."""
    itens = [i for i in PERIODOS[f"{CANAA}:2023"] if i["cod_conta"] != "RO1.1.1.2.50.0.0"]
    extraido = receitas.extrair_dca(itens, [], 2023)
    assert receitas.INDICADOR_IPTU not in extraido.valores
    assert "1.1.1.2.50.0.0" in extraido.ausentes[receitas.INDICADOR_IPTU]
    assert receitas.INDICADOR_IMPOSTOS in extraido.valores


def test_impostos_e_receita_dos_municipios_do_para() -> None:
    """RN-IND-14: sem um dos dois lados, o município fica fora da soma do Pará, com o motivo."""
    itens = PERIODOS[f"{CANAA}:2023"]
    assert receitas.impostos_e_receita(itens, 2023) == (Decimal("231090934.09"), Decimal("1968647258.58"))
    so_receita = [i for i in itens if i["cod_conta"] != "RO1.1.1.0.00.0.0"]
    assert isinstance(receitas.impostos_e_receita(so_receita, 2023), str)
    assert isinstance(receitas.impostos_e_receita([], 2023), str)


def test_marca_da_troca_de_codigo() -> None:
    """RN-IND-14: o ano em que o código muda leva o aviso; o campo traz as contas somadas."""
    trocas = {i: [a for a in range(2013, 2026) if receitas.mudou_o_codigo(i, a)] for i in receitas.COMPOSICAO}
    assert trocas == {
        receitas.INDICADOR_IMPOSTOS: [2018],
        receitas.INDICADOR_IPTU: [2018, 2022],
        receitas.INDICADOR_ISSQN: [2018, 2022],
        receitas.INDICADOR_FPM: [2018, 2022],
    }
    assert receitas.codigo_do_ano(receitas.INDICADOR_FPM, 2020) == FPM_2020


def test_divergencia_do_imposto_so_marca(tmp_path: Path) -> None:
    """RN-IND-14, RN-VPU-07: o RREO 10% maior marca o imposto e a proporção; os valores são os da DCA."""

    def rreo_maior(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "rreo":
            return itens
        return [{**i, "valor": i["valor"] * 1.1} if i.get("cod_conta") == "Impostos" else i for i in itens]

    saida = {
        o.indicador: o
        for o in validacao.validar(coletar(tmp_path, rreo_maior)).observacoes
        if o.municipio_id == ENTE and o.categoria is None and o.ano == ANO
    }
    assert saida[receitas.INDICADOR_IMPOSTOS].valor == Decimal("3207814.07")
    assert saida[receitas.INDICADOR_IMPOSTOS].conferencia == "divergente"
    assert saida[receitas.INDICADOR_ISSQN].conferencia == "conferido"
    assert (saida[PERCENTUAL].valor, saida[PERCENTUAL].conferencia) == (Decimal("2.99"), "divergente")


@pytest.mark.parametrize(
    ("numerador", "denominador", "marca"),
    [
        ("conferido", "conferido", "conferido"),
        ("conferido", "divergente", "divergente"),
        ("sem referência", "divergente", "divergente"),
        ("conferido", "sem referência", "sem referência"),
    ],
)
def test_marca_da_razao(numerador: str, denominador: str, marca: str) -> None:
    """RN-IND-14: a razão só é conferida se os dois lados forem."""
    assert validacao._marca_da_razao(numerador, denominador) == marca


def _obs(indicador: str, codigo: str | None, valor: str, ano: int = 2023, **campos: Any) -> Observacao:
    base: dict[str, Any] = {
        "indicador": indicador,
        "municipio_id": codigo,
        "municipio_nome": MUNICIPIOS[codigo] if codigo else None,
        "nivel_territorial": "município" if codigo else "estado",
        "ano": ano,
        "mes": None,
        "valor": Decimal(valor),
        "unidade": "BRL nominal",
        "natureza_valor": "informado",
        "estado_validacao": "validado",
        "fonte": "teste",
        "edicao_fonte": "DCA HO 2024-04-11T09:15:33Z",
        "atualizado_em": None,
        "versao_tratamento": "1.0.0",
    }
    if codigo is None:
        base |= {"territorio_id": "15", "territorio_nome": "Pará"}
    return Observacao(**(base | campos))


def test_ri_e_para_sao_razao_das_somas_com_aviso(tmp_path: Path) -> None:
    """RN-IND-14, RN-MOD-18: razão das somas, e não média dos percentuais; quem falta vai para o aviso."""
    lote = replace(
        coletar(tmp_path),
        municipios_uf=(*MUNICIPIOS, "1500107", "1500131"),
        impostos_uf={
            ("1500107", 2023): (Decimal(10), Decimal(1000)),
            ("1500131", 2023): "sem DCA Anexo I-C na API",
        },
    )
    linhas = [
        _obs(receitas.INDICADOR_IMPOSTOS, CANAA, "10", conferencia="conferido"),
        _obs(receitas.INDICADOR_BRUTA, CANAA, "100", conferencia="conferido"),
        _obs(receitas.INDICADOR_IMPOSTOS, PARAUAPEBAS, "90", conferencia="conferido"),
        _obs(receitas.INDICADOR_BRUTA, PARAUAPEBAS, "300", conferencia="conferido"),
        _obs(receitas.INDICADOR_BRUTA, ENTE, "500", conferencia="conferido"),  # sem imposto: fora da soma
    ]
    saida, _ = validacao.percentual_impostos(lote, linhas)
    por_nivel = {(o.indicador, o.nivel_territorial): o for o in saida if o.municipio_id is None}
    ri = por_nivel[PERCENTUAL, "RI"]
    assert ri.valor == Decimal("25.00") and ri.aviso == "2 de 12 municípios da RI com DCA"
    para = por_nivel[PERCENTUAL, "estado"]
    assert para.valor == Decimal("7.86") and para.territorio_id == "15"  # 110 ÷ 1.400
    assert para.aviso is not None and "1 município(s) do Pará sem DCA no ano" in para.aviso
    assert por_nivel[receitas.INDICADOR_IMPOSTOS, "estado"].valor == Decimal(110)
    # Sem a DCA dos demais municípios no lote, o Pará não sai com os 12 no lugar dele.
    sem_uf, _ = validacao.percentual_impostos(replace(lote, impostos_uf={}), linhas)
    assert not any(o.nivel_territorial == "estado" for o in sem_uf)


def _pib(codigo: str | None, valor: str, indicador: str = "pib", **campos: Any) -> Observacao:
    return _obs(indicador, codigo, valor, **({"unidade": "BRL mil nominal", "edicao_fonte": "2023"} | campos))


def _tabelas(*observacoes: Observacao) -> dict[str, pl.DataFrame]:
    grupos: dict[str, list[dict[str, Any]]] = {}
    for o in observacoes:
        grupos.setdefault(o.indicador, []).append(o.model_dump())
    return {i: pl.DataFrame(linhas, infer_schema_length=None) for i, linhas in grupos.items()}


IMPOSTOS_2023 = (
    _obs(receitas.INDICADOR_IMPOSTOS, CANAA, "231090934.09", conferencia="conferido"),
    _obs(receitas.INDICADOR_IMPOSTOS, PARAUAPEBAS, "399008982.49", conferencia="divergente"),
)
PIB_2023 = {CANAA: "16621560", PARAUAPEBAS: "26421067"}


@pytest.mark.parametrize("indicador", ["pib", "pib_municipal"])
def test_percentual_do_pib_com_pib_ou_pib_municipal(indicador: str) -> None:
    """RN-IND-14: o PIB está em mil reais e o imposto em reais; 1,39% em Canaã e 1,51% em Parauapebas (2023)."""
    tabelas = _tabelas(*IMPOSTOS_2023, *(_pib(c, v, indicador) for c, v in PIB_2023.items()))
    observacoes, relatorio = derivar(tabelas, DERIVADORES)
    saida = [o for o in observacoes if o.indicador == impostos_no_pib.INDICADOR]
    por_municipio = {o.municipio_id: o for o in saida if o.nivel_territorial == "município"}
    assert por_municipio[CANAA].valor == Decimal("1.39") and por_municipio[CANAA].conferencia == "conferido"
    assert por_municipio[PARAUAPEBAS].valor == Decimal("1.51")
    assert por_municipio[PARAUAPEBAS].conferencia == "divergente"
    ri = next(o for o in saida if o.nivel_territorial == "RI")
    assert ri.valor == Decimal("1.46") and ri.aviso == "2 de 12 municípios da RI com DCA e PIB"
    assert ri.conferencia is None and "Calculado pelo observatório" in ri.fonte  # RN-MOD-17
    assert not any(o.nivel_territorial == "estado" for o in saida)
    assert str(relatorio).count("'calculado'") == 1


def test_com_os_dois_pibs_vale_o_pib() -> None:
    """RN-MOD-03 (15/12/2026): `pib` substitui `pib_municipal`; os dois no pacote não repetem o indicador."""
    tabelas = _tabelas(*IMPOSTOS_2023, _pib(CANAA, "16621560"), _pib(CANAA, "1", "pib_municipal"))
    observacoes, relatorio = derivar(tabelas, DERIVADORES)
    canaa = [o for o in observacoes if o.indicador == impostos_no_pib.INDICADOR and o.municipio_id == CANAA]
    assert [o.valor for o in canaa] == [Decimal("1.39")]
    assert relatorio["percentual_impostos_no_pib_pelo_pib_municipal"] == {
        "situacao": "dispensado",
        "por": ["pib"],
    }


def test_para_so_com_todos_os_municipios() -> None:
    """RN-IND-14: com município sem DCA, a soma dos impostos sobre o PIB do Estado inteiro sairia menor."""
    completo = _obs(receitas.INDICADOR_IMPOSTOS, None, "4522276003.32")
    faltando = _obs(
        receitas.INDICADOR_IMPOSTOS,
        None,
        "5406388008.68",
        2024,
        aviso="3 município(s) do Pará sem DCA no ano",
    )
    tabelas = _tabelas(completo, faltando, _pib(None, "250000000"), _pib(None, "260000000", ano=2024))
    saida = impostos_no_pib.calcular("pib", tabelas)
    assert [(o.ano, o.nivel_territorial, o.valor) for o in saida] == [(2023, "estado", Decimal("1.81"))]


def test_pib_em_unidade_errada_ou_zero() -> None:
    """RN-IND-14: unidade trocada reprova; sem PIB do ano, ou com PIB zero, não há razão (RN-MOD-10)."""
    em_reais = _tabelas(IMPOSTOS_2023[0], _pib(CANAA, "16621560000", unidade="BRL nominal"))
    with pytest.raises(ValueError, match="RN-IND-14"):
        impostos_no_pib.calcular("pib", em_reais)
    outro_ano = _tabelas(IMPOSTOS_2023[0], _pib(CANAA, "16621560", ano=2022))
    assert impostos_no_pib.calcular("pib", outro_ano) == []
    zero = _tabelas(IMPOSTOS_2023[0], _pib(CANAA, "0", natureza_valor="zero real"))
    assert impostos_no_pib.calcular("pib", zero) == []
