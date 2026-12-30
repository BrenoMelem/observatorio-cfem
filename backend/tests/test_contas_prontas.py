"""Contas fixas prontas no pacote (RN-ENT-01, RN-MOD-17, RN-MOD-18, RN-IND-09, RN-TMP-12)."""

import io
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
import pytest

from observatorio.api.services.dimensoes import (
    CONTAS_PRONTAS,
    DESPESA_GRUPOS_RI,
    DIMENSOES,
    POR_HABITANTE_RI,
)
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import GRUPOS_DA_RI, MUNICIPIOS
from observatorio.publicacao import derivados
from observatorio.publicacao.pacote import escrever_parquet

CANAA = "1502152"
PIB = {"unidade": "BRL mil nominal"}
PARA = {"nivel_territorial": "estado", "territorio_id": "15", "territorio_nome": "Pará"}


def obs(indicador: str, ano: int, valor: str, municipio: str | None = CANAA, **campos: Any) -> Observacao:
    base: dict[str, Any] = {
        "indicador": indicador,
        "municipio_id": municipio,
        "municipio_nome": MUNICIPIOS[municipio] if municipio else None,
        "nivel_territorial": "município",
        "ano": ano,
        "mes": None,
        "valor": Decimal(valor),
        "unidade": "BRL nominal",
        "natureza_valor": "zero real" if Decimal(valor) == 0 else "informado",
        "estado_validacao": "validado",
        "fonte": "Origem",
        "edicao_fonte": "e1",
        "atualizado_em": "2026-12-26T00:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    return Observacao(**(base | campos))


def dos_doze(indicador: str, ano: int, canaa: str, outros: str, **campos: Any) -> list[Observacao]:
    return [obs(indicador, ano, canaa if m == CANAA else outros, m, **campos) for m in MUNICIPIOS]


def rodar(*origem: Observacao) -> dict[str, list[Observacao]]:
    por_indicador: dict[str, list[Observacao]] = {}
    for o in origem:
        por_indicador.setdefault(o.indicador, []).append(o)
    tabelas = {i: pl.read_parquet(io.BytesIO(escrever_parquet(v))) for i, v in por_indicador.items()}
    saida: dict[str, list[Observacao]] = {}
    for o in derivados.derivar(tabelas, derivados.CONTAS_PRONTAS)[0]:
        saida.setdefault(o.indicador, []).append(o)
    return saida


def test_toda_conta_tem_lugar_na_api() -> None:
    """RN-ENT-01: o que a montagem publica está numa dimensão da API."""
    saidas = {i for d in derivados.CONTAS_PRONTAS for i in d.saidas}
    assert saidas == set(CONTAS_PRONTAS)
    assert saidas <= {i for ids in DIMENSOES.values() for i in ids}


def test_participacao_e_indice_do_pib() -> None:
    """RN-TER-02, RN-MOD-18: participação só com os 12; índice com a mesma base em todos os territórios."""
    incompleto = dos_doze("pib", 2010, "5", "5", **PIB)[:-1]
    saida = rodar(
        *incompleto,
        *dos_doze("pib", 2011, "45", "5", **PIB),
        *dos_doze("pib", 2012, "90", "5", **PIB),
        *(obs("pib", a, v, None, **PIB, **PARA) for a, v in ((2010, "1"), (2011, "200"), (2012, "300"))),
    )
    participacao = {(o.municipio_id, o.ano): o.valor for o in saida["participacao_municipio_no_pib_ri"]}
    assert participacao[(CANAA, 2011)] == Decimal("45.00")
    assert participacao[(CANAA, 2012)] == Decimal("62.07")
    assert {ano for _, ano in participacao} == {2011, 2012}
    indice = {(o.nivel_territorial, o.municipio_id, o.ano): o for o in saida["pib_indice"]}
    assert {o.unidade for o in indice.values()} == {"índice (2011 = 100)"}
    assert indice[("município", CANAA, 2012)].valor == 200
    assert indice[("RI", None, 2012)].valor == 145
    assert indice[("estado", None, 2012)].valor == 150
    assert ("RI", None, 2010) not in indice


def test_pib_per_capita_da_ri() -> None:
    """RN-IND-09 (exceção de 26/12/2026): soma sobre soma em reais; sem população, ausente com o motivo."""
    saida = rodar(
        *dos_doze("pib", 2010, "45", "5", **PIB),
        *dos_doze("pib", 2021, "45", "5", **PIB),
        *dos_doze("pib", 2022, "45", "5", **PIB),
        *dos_doze("populacao_estimada", 2021, "900", "100", unidade="pessoas"),
        *dos_doze("populacao_censitaria", 2022, "2900", "100", unidade="pessoas", aviso="Quebra: Censo"),
    )["pib_per_capita_ri"]
    assert [(o.ano, o.valor, o.natureza_valor) for o in saida] == [
        (2010, None, "ausente"),
        (2021, Decimal("50.00"), "informado"),
        (2022, Decimal("25.00"), "informado"),
    ]
    assert {o.nivel_territorial for o in saida} == {"RI"}
    assert "2000 pessoas" in (saida[1].aviso or "")
    assert "Quebra: Censo" in (saida[2].aviso or "")
    assert all(o.fonte.startswith("Calculado pelo observatório") for o in saida)


PAIS = {"nivel_territorial": "pais", "territorio_id": "1", "territorio_nome": "Brasil"}


def _do_brasil(indicador: str, ano: int, valor: str, **campos: Any) -> Observacao:
    return obs(indicador, ano, valor, None, **(PAIS | campos))


def test_pib_per_capita_do_brasil() -> None:
    """RN-IND-09 (exceção de 28/12/2026), RN-IND-12, RN-MOD-18: valores reais do IBGE; 2023 é o que ele publica."""
    saida = rodar(
        *(
            _do_brasil("pib", a, v, **PIB)
            for a, v in (
                (2010, "3885847000"),
                (2012, "4814760000"),
                (2021, "9012142000"),
                (2023, "10943345439"),
            )
        ),
        *dos_doze("pib", 2021, "45", "5", **PIB),
        obs("pib", 2021, "7", None, **PIB, **PARA),
        *dos_doze("populacao_estimada", 2012, "900", "100", unidade="pessoas"),
        *dos_doze("populacao_estimada", 2021, "900", "100", unidade="pessoas"),
        *dos_doze("populacao_censitaria", 2022, "900", "100", unidade="pessoas"),
        _do_brasil("populacao_estimada_brasil", 2021, "213317639", unidade="pessoas"),
        _do_brasil(
            "populacao_estimada_brasil",
            2012,
            "193904015",
            unidade="pessoas",
            conferencia="divergente",
            aviso="População do Brasil: diverge",
        ).model_copy(update={"indicador": "populacao_brasil_divergente"}),
        _do_brasil(
            "populacao_censitaria_brasil", 2023, "203080756", unidade="pessoas", aviso="Quebra: relação"
        ),
    )
    pontos = saida["pib_per_capita_brasil"]
    assert [(o.ano, o.valor, o.natureza_valor) for o in pontos] == [
        (2010, None, "ausente"),
        (2012, Decimal("24830.64"), "informado"),
        (2021, Decimal("42247.52"), "informado"),
        (2023, Decimal("53886.67"), "informado"),
    ]
    assert {(o.nivel_territorial, o.territorio_id, o.municipio_id, o.unidade) for o in pontos} == {
        ("pais", "1", None, "BRL nominal por habitante")
    }
    avisos = [o.aviso or "" for o in pontos]
    assert "não foi publicada pelo IBGE" in avisos[0] and "diverge" in avisos[1]
    assert "213317639 pessoas, total do Brasil" in avisos[2] and "Contas Nacionais" in avisos[2]
    assert "Quebra: relação" in avisos[3]
    # RN-VPU-07: a conferência só informa.
    assert [o.conferencia for o in pontos] == [None, "divergente", "conferido", "conferido"]
    # A linha do país não entra na conta da RI nem na média da população.
    ri = [o for o in saida["pib_per_capita_ri"] if o.ano == 2021]
    assert [o.valor for o in ri] == [Decimal("50.00")]
    assert {o.valor for o in saida["populacao_estimada_media_ri"]} == {Decimal("166.67")}


def test_pib_per_capita_do_brasil_sem_a_populacao_do_pais() -> None:
    """RN-VPU-03: com o parcial antigo da população, o indicador não sai; população repetida reprova."""
    pib = _do_brasil("pib", 2021, "10", **PIB)
    municipais = [
        *dos_doze("populacao_estimada", 2021, "900", "100", unidade="pessoas"),
        *dos_doze("populacao_censitaria", 2022, "900", "100", unidade="pessoas"),
    ]
    assert "pib_per_capita_brasil" not in rodar(pib, *municipais)
    duas = [
        _do_brasil(i, 2021, "5", unidade="pessoas")
        for i in ("populacao_estimada_brasil", "populacao_censitaria_brasil")
    ]
    with pytest.raises(ValueError, match="Duas populações do Brasil"):
        rodar(pib, *municipais, *duas)


def test_setores_do_vab() -> None:
    """RN-MOD-18: a RI é soma sobre soma, e não a média dos percentuais."""
    setores = [
        o
        for i in ("vab_agropecuaria", "vab_industria", "vab_servicos", "vab_administracao_publica")
        for o in dos_doze(i, 2021, "80", "1", **PIB)
    ]
    saida = rodar(*setores, *dos_doze("vab_total", 2021, "320", "10", **PIB))["percentual_setor_no_vab"]
    industria = {o.nivel_territorial: o.valor for o in saida if o.categoria == "industria" and o.ano == 2021}
    assert industria["RI"] == Decimal("21.16")  # 91 ÷ 430
    assert {o.valor for o in saida if o.municipio_id == CANAA} == {Decimal("25.00")}


def _receitas(ano: int, cfem: str = "40", **da_cfem: Any) -> list[Observacao]:
    valores = {"receita_corrente_bruta": "100", "cota_parte_icms": "30", "cota_parte_fpm": "5"}
    valores |= {"impostos_proprios": "15", "iptu": "1", "issqn": "9"}
    valores |= {"transferencias_sus": "2", "transferencias_fundeb": "3"}
    return [
        obs("receita_cfem_declarada", ano, cfem, **da_cfem),
        *(obs(i, ano, v) for i, v in valores.items()),
    ]


def test_itens_da_receita() -> None:
    """RN-IND-14: IPTU e ISSQN não entram de novo no resto; a pior conferência passa ao resultado."""
    itens = _receitas(2024, conferencia="divergente")
    saida = {o.categoria: o for o in rodar(*itens)["percentual_na_receita_corrente"]}
    assert {c: o.valor for c, o in saida.items()} == {
        "cfem_declarada": 40,
        "cota_parte_icms": 30,
        "cota_parte_fpm": 5,
        "impostos_proprios": 15,
        "iptu": 1,
        "issqn": 9,
        "transferencias_sus": 2,
        "transferencias_fundeb": 3,
        "demais": 5,
    }
    assert saida["demais"].categoria_nome == "Demais receitas correntes"
    assert (saida["cfem_declarada"].conferencia, saida["demais"].conferencia) == ("divergente", "divergente")


def test_parcial_antigo_sem_sus_e_fundeb() -> None:
    """RN-IND-14 (28/12/2026), RN-VPU-03: sem os itens novos, a composição sai como antes, e o nome do resto diz isso."""
    antigos = [o for o in _receitas(2024) if not o.indicador.startswith("transferencias_")]
    saida = {o.categoria: o for o in rodar(*antigos)["percentual_na_receita_corrente"]}
    assert not {c for c in saida if c and c.startswith("transferencias_")}
    assert saida["demais"].valor == 10
    assert saida["demais"].categoria_nome == "Demais receitas correntes, com SUS e FUNDEB"
    tabelas = {o.indicador: pl.read_parquet(io.BytesIO(escrever_parquet([o]))) for o in antigos}
    relatorio = derivados.derivar(tabelas, derivados.CONTAS_PRONTAS)[1]["percentual_na_receita_corrente"]
    assert isinstance(relatorio, dict)
    assert relatorio["situacao"] == "calculado"
    assert relatorio["sem_opcionais"] == ["transferencias_fundeb", "transferencias_sus"]


def test_municipio_sem_o_sus_nao_tem_resto() -> None:
    """RN-MOD-10: com os itens no pacote, o município que não declara um deles fica sem `demais`, e não com ele maior."""
    sem_sus = [o for o in _receitas(2019) if o.indicador != "transferencias_sus"]
    saida = rodar(*sem_sus, *_receitas(2020))["percentual_na_receita_corrente"]
    assert {o.ano for o in saida if o.categoria == "demais"} == {2020}
    assert {o.ano for o in saida if o.categoria == "transferencias_fundeb"} == {2019, 2020}


@pytest.mark.parametrize("campos", [{"cfem": "60"}, {"mes_referencia": 11}])
def test_sem_resto_quando_ele_seria_errado(campos: dict[str, Any]) -> None:
    """RN-CFE-24: partes maiores que o total, ou a CFEM só até novembro, não geram `demais`."""
    saida = {o.categoria: o for o in rodar(*_receitas(2022, **campos))["percentual_na_receita_corrente"]}
    assert "demais" not in saida
    if "mes_referencia" in campos:
        assert "cfem_declarada" not in saida
    else:
        assert saida["cfem_declarada"].mes_referencia is None


def test_funcao_sobre_total_e_subfuncao_sobre_funcao() -> None:
    """RN-FNT-04: cada nível é dividido pelo de cima; o total não vira 100%."""
    linhas = [("total", "1000000"), ("12", "250000"), ("12.361", "50000"), ("99", "10"), ("08.244", "5")]
    saida = rodar(
        *(obs("despesa_funcao_paga", 2024, v, categoria=c, categoria_nome=f"Nome {c}") for c, v in linhas)
    )["despesa_funcao_paga_percentual"]
    assert {o.categoria: o.valor for o in saida} == {"12": 25, "12.361": 20, "99": 0}
    zero = next(o for o in saida if o.categoria == "99")
    assert (zero.natureza_valor, zero.aviso) == ("zero arredondado", "Menos de 0,005, arredondado a zero.")


def test_media_anual_do_preco_so_com_doze_meses() -> None:
    """RN-TMP-12: ano com 11 meses, ou provisório, não tem média."""
    mundo: dict[str, Any] = {"municipio": None, "nivel_territorial": "global", "unidade": "USD/t"}
    precos = [obs("preco_cobre", 2024, str(m), mes=m, **mundo) for m in range(1, 13)]
    precos += [obs("preco_cobre", 2025, "9", mes=m, **mundo) for m in range(1, 12)]
    precos += [
        obs("preco_cobre", 2026, "9", mes=m, estado_validacao="provisório", **mundo) for m in range(1, 13)
    ]
    saida = rodar(*precos)["preco_cobre_media_anual"]
    assert [(o.ano, o.valor, o.unidade, o.mes) for o in saida] == [(2024, Decimal("6.50"), "USD/t", None)]


def test_media_da_ri_diz_quantos_municipios() -> None:
    """RN-MOD-10: município sem valor não conta como zero, e o aviso diz quantos entraram."""
    saida = rodar(obs("investimento_pago", 2025, "10"), obs("investimento_pago", 2025, "20", "1505536"))
    (media,) = saida["investimento_pago_media_ri"]
    assert (media.valor, media.municipios_na_media, media.nivel_territorial) == (15, 2, "RI")
    assert "2 dos 12" in (media.aviso or "")


def test_parcial_antigo_sem_as_colunas_novas() -> None:
    """RN-VPU-03: um parquet anterior aos campos opcionais ainda gera as contas, sem derrubar a montagem."""
    tabela = pl.read_parquet(io.BytesIO(escrever_parquet(dos_doze("pib", 2021, "45", "5", **PIB))))
    antiga = tabela.drop("territorio_id", "territorio_nome", "conferencia", "aviso", "mes_referencia")
    saida, relatorio = derivados.derivar({"pib": antiga}, derivados.CONTAS_PRONTAS)
    assert len(saida) == 25  # 12 participações, 12 índices municipais e o da RI
    assert relatorio["pib_per_capita_ri"] == {
        "situacao": "sem_entrada",
        "faltam": ["populacao_censitaria", "populacao_estimada"],
    }


def test_unidade_trocada_reprova() -> None:
    """RN-MOD-17: PIB em reais no lugar de mil reais para a montagem."""
    with pytest.raises(ValueError, match="Unidade inesperada em pib"):
        rodar(*dos_doze("pib", 2021, "45", "5"))


POPULACAO = [
    *dos_doze("populacao_estimada", 2021, "900", "100", unidade="pessoas"),
    *dos_doze("populacao_estimada", 2024, "900", "100", unidade="pessoas"),
    *dos_doze("populacao_censitaria", 2022, "2900", "100", unidade="pessoas", aviso="Quebra: Censo"),
]


def test_investimento_por_habitante_da_ri_e_soma_sobre_soma() -> None:
    """RN-MOD-18, RN-IND-12: 2.100 ÷ 2.000, e não a média das razões municipais; 2022 marca a quebra."""
    saida = rodar(
        *dos_doze("investimento_pago", 2021, "1000", "100"),
        *dos_doze("investimento_pago", 2022, "1000", "100"),
        obs("investimento_pago", 2022, "5", None, nivel_territorial="grupo", grupo="demais_ri"),
        *POPULACAO,
    )["investimento_pago_por_habitante_ri"]
    assert [(o.ano, o.valor, o.nivel_territorial, o.municipio_id) for o in saida] == [
        (2021, Decimal("1.05"), "RI", None),
        (2022, Decimal("0.53"), "RI", None),  # 2100 ÷ 4000 = 0,525, para cima na metade (RN-CFE-11)
    ]
    assert {o.unidade for o in saida} == {"BRL nominal por habitante"}
    assert "2000 pessoas, soma dos 12" in (saida[0].aviso or "")
    assert "Quebra: Censo" in (saida[1].aviso or "")


def test_por_habitante_da_ri_ausente_sem_os_doze() -> None:
    """RN-TER-02, RN-MOD-11: falta de um município ou da população deixa o ano ausente, com o motivo."""
    completo = dos_doze("investimento_pago", 2021, "1000", "100", conferencia="divergente")
    saida = rodar(
        *completo[:-1],
        *dos_doze("investimento_pago", 2023, "1000", "100"),
        *dos_doze("investimento_pago", 2024, "1000", "100"),
        *POPULACAO[:-1],
    )["investimento_pago_por_habitante_ri"]
    assert [(o.ano, o.valor, o.natureza_valor) for o in saida] == [
        (2021, None, "ausente"),
        (2023, None, "ausente"),
        (2024, Decimal("1.05"), "informado"),
    ]
    assert (completo[-1].municipio_nome or "?") in (saida[0].aviso or "")
    assert saida[0].conferencia is None
    assert "não tem população" in (saida[1].aviso or "")


def test_populacao_de_onze_municipios_nao_serve() -> None:
    """RN-TER-02, RN-MOD-17: numerador dos 12 não é dividido pela população de 11."""
    saida = rodar(
        *dos_doze("investimento_pago", 2021, "1000", "100"),
        *dos_doze("populacao_estimada", 2021, "900", "100", unidade="pessoas")[:-1],
        *dos_doze("populacao_censitaria", 2022, "900", "100", unidade="pessoas"),
    )["investimento_pago_por_habitante_ri"]
    assert [(o.valor, o.natureza_valor) for o in saida] == [(None, "ausente")]
    assert list(MUNICIPIOS.values())[-1] in (saida[0].aviso or "")


def test_despesa_por_habitante_da_ri_com_soma_que_nao_fecha_nao_conta_zero() -> None:
    """RN-MOD-10: sem a soma das funções igual ao total, a falta de linha é falta, separada de quem não declarou."""
    total = {"categoria": "total", "categoria_nome": "Total"}
    urbanismo = {"categoria": "15", "categoria_nome": "Urbanismo"}
    i = "despesa_funcao_liquidada"
    sem_canaa = [o for o in dos_doze(i, 2024, "0", "100", **urbanismo) if o.municipio_id != CANAA]
    saida = {
        (o.ano, o.categoria): o
        for o in rodar(
            *dos_doze(i, 2021, "1000", "100", conferencia="conferido", **total)[:-1],
            *dos_doze(i, 2021, "1000", "100", **urbanismo)[:-2],
            *dos_doze(i, 2024, "1000", "100", conferencia="conferido", **total),
            *sem_canaa,
            *POPULACAO,
        )["despesa_funcao_liquidada_por_habitante_ri"]
    }
    completo = saida[(2024, "total")]
    assert (completo.valor, completo.categoria_nome, completo.conferencia) == (
        Decimal("1.05"),
        "Total",
        "conferido",
    )
    so_a_funcao = saida[(2024, "15")]
    assert (so_a_funcao.valor, so_a_funcao.natureza_valor) == (None, "ausente")
    assert (so_a_funcao.aviso or "").endswith(
        "Falta 1, com declaração, mas sem linha nesta categoria: Canaã dos Carajás."
    )
    penultimo, ultimo = list(MUNICIPIOS.values())[-2:]
    assert (saida[(2021, "15")].aviso or "").endswith(
        f"Faltam 2, sem valor publicado no ano: {ultimo}; "
        f"com declaração, mas sem linha nesta categoria: {penultimo}."
    )


def test_funcao_sem_linha_conta_como_zero_se_a_soma_fecha() -> None:
    """RN-MOD-10 (exceção de 28/12/2026): zero só na função e com a soma fechando; o município fica como está."""
    i = "despesa_funcao_liquidada"
    total, saude, saneamento, subfuncao = (
        {"categoria": c, "categoria_nome": n}
        for c, n in (("total", "Total"), ("10", "Saúde"), ("17", "Saneamento"), ("17.512", "Básico Urbano"))
    )
    so_canaa = [
        obs(i, ano, "400", CANAA, **categoria)
        for ano in (2021, 2024)
        for categoria in (saneamento, subfuncao)
    ]
    origem = [
        *dos_doze(i, 2021, "1000", "100", conferencia="divergente", **total),
        *dos_doze(i, 2021, "600", "100", conferencia="conferido", **saude),
        *dos_doze(i, 2024, "1000", "100", **total)[:-1],  # um município sem a DCA do ano
        *dos_doze(i, 2024, "600", "100", **saude)[:-1],
        *so_canaa,
        *POPULACAO,
    ]
    saida = {(o.ano, o.categoria): o for o in rodar(*origem)["despesa_funcao_liquidada_por_habitante_ri"]}
    com_zero = saida[(2021, "17")]
    assert (com_zero.valor, com_zero.natureza_valor) == (Decimal("0.20"), "informado")  # 400 ÷ 2.000
    assert com_zero.conferencia == "divergente"  # a do total, que sustenta o zero
    aviso = com_zero.aviso or ""
    assert "contados como zero (RN-MOD-10): " in aviso and "Marabá" in aviso and "Canaã" not in aviso
    assert "contados como zero" not in (saida[(2021, "10")].aviso or "")
    assert saida[(2021, "17.512")].valor is None
    assert saida[(2024, "17")].valor is None
    assert list(MUNICIPIOS.values())[-1] in (saida[(2024, "17")].aviso or "")


def test_ri_por_habitante_fora_da_serie_dos_municipios(manifesto: Path) -> None:
    """RN-ENT-01: indicador próprio, com o método no nome, para a RI não entrar em soma ou ranking de municípios."""
    saida, _ = derivados.derivar(
        {
            i: pl.read_parquet(io.BytesIO(escrever_parquet([o for o in origem if o.indicador == i])))
            for origem in [[*dos_doze("investimento_pago", 2021, "1000", "100"), *POPULACAO]]
            for i in {o.indicador for o in origem}
        },
        derivados.DERIVADORES,
    )
    municipais = [o for o in saida if o.indicador == "investimento_pago_por_habitante"]
    assert {o.nivel_territorial for o in municipais} == {"município"}
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    for indicador in POR_HABITANTE_RI:
        assert "soma dos 12 municípios ÷ população dos 12" in definicoes[indicador]["nome"]
        assert "média" not in definicoes[indicador]["nome"]
        assert "RN-MOD-18" in definicoes[indicador]["metodo"]


MINERADORES = {"1505536", "1502152", "1504208", "1502772"}
TOTAL = {"categoria": "total", "categoria_nome": "Total"}
AGRICULTURA = {"categoria": "20", "categoria_nome": "Agricultura"}
SEGURANCA = {"categoria": "06", "categoria_nome": "Segurança Pública"}


def _dos_grupos(*origem: Observacao) -> dict[tuple[str | None, int, str | None], Observacao]:
    saida = rodar(*origem)["despesa_funcao_liquidada_por_habitante_grupos_ri"]
    chaves = [(o.grupo, o.ano, o.categoria) for o in saida]
    assert len(chaves) == len(set(chaves))
    return dict(zip(chaves, saida, strict=True))


def test_grupos_da_ri_dividem_os_doze() -> None:
    """RN-MOD-18 (28/12/2026), RN-TER-01: os 4 mineradores e os outros 8, sem sobra nem repetição."""
    mineradores, demais = GRUPOS_DA_RI["mineradores_ri"], GRUPOS_DA_RI["nao_mineradores_ri"]
    assert set(mineradores) == MINERADORES
    assert len(demais) == 8 and not mineradores.keys() & demais.keys()
    assert mineradores | demais == MUNICIPIOS


@pytest.mark.parametrize("etapa", ["empenhada", "liquidada", "paga"])
def test_despesa_por_habitante_dos_grupos_e_soma_sobre_soma(etapa: str) -> None:
    """RN-MOD-18: 1.300 ÷ 1.200 nos mineradores, e não a média das quatro razões; cada grupo com os seus."""
    i = f"despesa_funcao_{etapa}"
    saida = rodar(*dos_doze(i, 2021, "1000", "100", **TOTAL), *POPULACAO)[f"{i}_por_habitante_grupos_ri"]
    assert [(o.grupo, o.valor, o.municipios_na_media) for o in saida] == [
        ("mineradores_ri", Decimal("1.08"), 4),
        ("nao_mineradores_ri", Decimal("1.00"), 8),
    ]
    assert {(o.nivel_territorial, o.municipio_id, o.unidade) for o in saida} == {
        ("grupo", None, "BRL nominal por habitante")
    }
    avisos = [o.aviso or "" for o in saida]
    assert "Parauapebas, Canaã dos Carajás, Marabá e Curionópolis" in avisos[0]
    assert "1200 pessoas, soma dos 4" in avisos[0] and "800 pessoas, soma dos 8" in avisos[1]


def test_falta_num_grupo_nao_derruba_o_outro() -> None:
    """RN-TER-02: sem um dos 8, a linha deles sai ausente com o nome de quem falta; a dos mineradores segue."""
    i = "despesa_funcao_liquidada"
    sem_picarra = [o for o in dos_doze(i, 2021, "1000", "100", **TOTAL) if o.municipio_nome != "Piçarra"]
    saida = _dos_grupos(*sem_picarra, *POPULACAO)
    assert saida[("mineradores_ri", 2021, "total")].valor == Decimal("1.08")
    falta = saida[("nao_mineradores_ri", 2021, "total")]
    assert (falta.valor, falta.natureza_valor, falta.municipios_na_media) == (None, "ausente", None)
    assert (falta.aviso or "").endswith(
        "Sem valor dos não mineradores da RI, que exige os 8 municípios (RN-TER-02). "
        "Falta 1, sem valor publicado no ano: Piçarra."
    )


def test_funcao_sem_linha_no_grupo_segue_a_ri() -> None:
    """RN-MOD-10: conta zero se a soma fecha, com o nome no aviso, mesmo sem linha em todo o grupo (30/12/2026)."""
    i = "despesa_funcao_liquidada"
    so_canaa = [obs(i, 2021, "400", **SEGURANCA)]
    origem = [
        *dos_doze(i, 2021, "1000", "100", **TOTAL),
        *dos_doze(i, 2021, "600", "100", **AGRICULTURA),
        *POPULACAO,
    ]
    saida = _dos_grupos(*origem, *so_canaa)
    com_zero = saida[("mineradores_ri", 2021, "06")]
    assert com_zero.valor == Decimal("0.33")  # 400 ÷ 1.200
    assert (com_zero.aviso or "").count(
        "contados como zero (RN-MOD-10): Curionópolis, Marabá, Parauapebas"
    ) == 1
    vazio = saida[("nao_mineradores_ri", 2021, "06")]
    assert (vazio.valor, vazio.natureza_valor, vazio.municipios_na_media) == (0, "zero calculado", 8)
    assert vazio.categoria_nome == SEGURANCA["categoria_nome"] and "Piçarra" in (vazio.aviso or "")
    # Função que nenhum dos 12 tem no ano não existe em nenhum dos grupos.
    assert not any(categoria == "18" for _, _, categoria in saida)
    # Em Canaã, 600 + 300 não fecha com 1.000: Agricultura sai, e a função que falta a ela, não.
    nao_fecha = _dos_grupos(*origem, obs(i, 2021, "100", "1505536", **SEGURANCA))
    assert nao_fecha[("mineradores_ri", 2021, "20")].valor == Decimal("0.75")  # 900 ÷ 1.200
    # Sem linha em todo o grupo e com um município sem a declaração do ano: ausente, com o motivo.
    sem_um = _dos_grupos(*[o for o in (*origem, *so_canaa) if o.municipio_nome != "Piçarra"])
    ausente = sem_um[("nao_mineradores_ri", 2021, "06")]
    assert (ausente.valor, ausente.natureza_valor) == (None, "ausente")
    assert "sem valor publicado no ano: Piçarra" in (ausente.aviso or "")
    sem_valor = nao_fecha[("mineradores_ri", 2021, "06")]
    assert sem_valor.valor is None and "Canaã dos Carajás" in (sem_valor.aviso or "")


def test_grupos_da_ri_nao_se_confundem_com_os_outros(manifesto: Path) -> None:
    """RN-MOD-25, RN-TER-09, RN-CFE-24: o manifesto diz a composição e de quais grupos estes se distinguem."""
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    assert GRUPOS_DA_RI.keys().isdisjoint(
        {"mineradores_pa", "mineradores_br", "demais_ri", "maiores_mineradores"}
    )
    for indicador in DESPESA_GRUPOS_RI:
        definicao = definicoes[indicador]
        assert "média" not in definicao["nome"] and "RN-MOD-18" in definicao["metodo"]
        assert all(nome in definicao["metodo"] for nome in MUNICIPIOS.values())
        assert all(
            g in definicao["limitacoes"] for g in ("mineradores_pa", "demais_ri", "maiores_mineradores")
        )
