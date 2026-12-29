"""Valores por habitante com a população do IBGE (RN-IND-10, RN-IND-12, RN-MOD-17, RN-CFE-05/06/08/11)."""

import io
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
import pytest

from observatorio.api.dtos.publicacao import Observacao as ObservacaoApi
from observatorio.api.services.dimensoes import DIMENSOES, POR_HABITANTE_IBGE, agregar_anos
from observatorio.modelo.observacao import Observacao
from observatorio.publicacao.derivados import POR_HABITANTE, derivar
from observatorio.publicacao.pacote import escrever_parquet

CANAA = "1502152"


def obs(indicador: str, ano: int, valor: str | None, **campos: Any) -> Observacao:
    base: dict[str, Any] = {
        "indicador": indicador,
        "municipio_id": CANAA,
        "municipio_nome": "Canaã dos Carajás",
        "nivel_territorial": "município",
        "ano": ano,
        "mes": None,
        "valor": None if valor is None else Decimal(valor),
        "unidade": "BRL nominal",
        "natureza_valor": "ausente" if valor is None else "informado",
        "estado_validacao": "validado",
        "fonte": "Origem",
        "edicao_fonte": "e1",
        "atualizado_em": "2026-12-24T00:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    return Observacao(**(base | campos))


def pessoas(indicador: str, ano: int, valor: str, aviso: str | None = None) -> Observacao:
    return obs(indicador, ano, valor, unidade="pessoas", fonte="IBGE", aviso=aviso)


def meses(indicador: str, ano: int, quais: range | list[int], valor: str = "100.00", **campos: Any) -> Any:
    return [obs(indicador, ano, valor, mes=m, **campos) for m in quais]


def rodar(*origem: Observacao, sem_populacao: bool = False) -> tuple[list[Observacao], dict[str, Any]]:
    populacao = [
        pessoas("populacao_estimada", 2021, "39103"),
        pessoas("populacao_estimada", 2024, "86629"),
        pessoas("populacao_estimada", 2025, "89524"),
        pessoas("populacao_estimada", 2026, "92311"),
        pessoas("populacao_censitaria", 2022, "77079", "Quebra metodológica: Censo 2022"),
        pessoas("populacao_censitaria", 2023, "77079", "Quebra metodológica: relação do TCU"),
    ]
    por_indicador: dict[str, list[Observacao]] = {}
    for o in (*origem, *([] if sem_populacao else populacao)):
        por_indicador.setdefault(o.indicador, []).append(o)
    tabelas = {i: pl.read_parquet(io.BytesIO(escrever_parquet(v))) for i, v in por_indicador.items()}
    return derivar(tabelas, POR_HABITANTE)


def test_cada_numerador_e_independente() -> None:
    """RN-IND-12: sem a CFEM recebida os demais saem, e o relatório diz o que faltou."""
    saida, relatorio = rodar(obs("investimento_pago", 2021, "39103000.00"))
    assert [(o.indicador, o.valor) for o in saida] == [
        ("investimento_pago_por_habitante", Decimal("1000.00"))
    ]
    assert relatorio["cfem_recebida_por_habitante"] == {
        "situacao": "sem_entrada",
        "faltam": ["cfem_recebida"],
    }
    assert set(relatorio) >= set(POR_HABITANTE_IBGE)
    assert set(POR_HABITANTE_IBGE) <= set(DIMENSOES["economica"])


def test_sem_populacao_nada_sai() -> None:
    """RN-MOD-10: sem o parcial da população não há denominador, e nenhum valor é inventado."""
    saida, relatorio = rodar(obs("investimento_pago", 2021, "1.00"), sem_populacao=True)
    assert saida == []
    assert relatorio["investimento_pago_por_habitante"]["faltam"] == [
        "populacao_censitaria",
        "populacao_estimada",
    ]


def test_populacao_e_quebra_no_aviso() -> None:
    """RN-MOD-13, RN-MOD-17: cada ponto diz a população usada; 2022 e 2023 marcam a quebra; sem ela, ausente."""
    origem = [obs("investimento_pago", ano, "1000000.00") for ano in (2010, 2021, 2022, 2023)]
    saida = {o.ano: o for o in rodar(*origem)[0]}
    assert saida[2021].aviso == (
        "População usada: 39103 pessoas. Estimativa do IBGE para 1º de julho de 2021."
    )
    assert "77079 pessoas. Quebra metodológica: Censo 2022" in (saida[2022].aviso or "")
    assert "Quebra metodológica: relação do TCU" in (saida[2023].aviso or "")
    assert (saida[2010].valor, saida[2010].natureza_valor) == (None, "ausente")
    assert "não tem população" in (saida[2010].aviso or "")
    assert saida[2021].unidade == "BRL nominal por habitante"
    assert saida[2021].fonte == "Calculado pelo observatório a partir de Origem ÷ IBGE"


def test_herda_categoria_conferencia_e_aviso() -> None:
    """RN-VPU-07, RN-ENT-12: a marca da conferência, a categoria, a conta e o aviso da origem continuam."""
    campos: dict[str, Any] = {
        "categoria": "12.361",
        "categoria_nome": "Ensino Fundamental",
        "conferencia": "divergente",
        "aviso": "Mudança na classificação contábil",
        "conta_contabil": "4.4",
    }
    saida, _ = rodar(
        obs("despesa_funcao_paga", 2024, "86629.00", **campos),
        obs("despesa_funcao_paga", 2024, "0.10", categoria="total", categoria_nome="Total"),
        obs("despesa_funcao_paga", 2024, None, categoria="99", categoria_nome="Sem valor"),
    )
    por_categoria = {o.categoria: o for o in saida}
    primeira = por_categoria["12.361"]
    assert (primeira.valor, primeira.conferencia, primeira.conta_contabil) == (
        Decimal("1.00"),
        "divergente",
        "4.4",
    )
    assert (primeira.aviso or "").startswith("Mudança na classificação contábil. População usada: 86629")
    assert (por_categoria["total"].valor, por_categoria["total"].natureza_valor) == (0, "zero arredondado")
    assert "arredondado a zero" in (por_categoria["total"].aviso or "")
    assert (por_categoria["99"].valor, por_categoria["99"].natureza_valor) == (None, "ausente")


def test_arredonda_uma_vez_e_para_cima_na_metade() -> None:
    """RN-CFE-11: o total anual cheio é dividido e só então arredondado, para cima a partir da metade."""
    populacao = 39103
    total = Decimal(populacao) * Decimal("0.125")  # 0,125 por habitante → 0,13
    saida, _ = rodar(
        *meses("cfem_arrecadada", 2021, range(1, 12), "1.00"),
        obs("cfem_arrecadada", 2021, str((total - 11).quantize(Decimal("0.01"))), mes=12),
    )
    assert [o.valor for o in saida] == [Decimal("0.13")]


def test_so_ano_com_total_anual_publicavel() -> None:
    """RN-CFE-05/06: mês ausente ou provisório deixa o ano sem total; nada é somado pela metade."""
    saida, _ = rodar(
        *meses("cfem_arrecadada", 2021, range(1, 13)),
        *meses("cfem_arrecadada", 2024, range(1, 12)),
        *meses("cfem_arrecadada", 2025, [*range(1, 7), *range(8, 13)]),  # a exceção de julho é só da recebida
        *meses("cfem_arrecadada", 2026, range(1, 13), estado_validacao="provisório"),
    )
    assert [(o.ano, o.mes) for o in saida] == [(2021, None)]


def test_cfem_recebida_por_categoria_e_2025_incompleto() -> None:
    """RN-CFE-08, RN-CFE-10: `produtor` e `afetado` não se somam; 2025 sai com o aviso de incompleto."""
    produtor = {"categoria": "produtor", "categoria_nome": "Produtor"}
    afetado = {"categoria": "afetado", "categoria_nome": "Afetado", "conferencia": "sem referência"}
    origem = [
        *meses("cfem_recebida", 2021, range(1, 13), "39103.00", **produtor),
        *meses("cfem_recebida", 2021, range(1, 13), "3910.30", **afetado),
        *meses("cfem_recebida", 2025, [*range(1, 7), *range(8, 13)], "89524.00", **produtor),
        *meses("cfem_recebida", 2022, [1], "1.00", **produtor),
    ]
    saida, _ = rodar(*origem)
    valores = {(o.ano, o.categoria): o for o in saida}
    assert {k: o.valor for k, o in valores.items()} == {
        (2021, "produtor"): Decimal("12.00"),
        (2021, "afetado"): Decimal("1.20"),
        (2025, "produtor"): Decimal("11.00"),
    }
    assert valores[(2021, "afetado")].conferencia == "sem referência"
    assert (valores[(2025, "produtor")].aviso or "").startswith("Total anual incompleto")
    # O numerador é o mesmo total anual que a API mostra.
    da_api, _ = agregar_anos([ObservacaoApi(**o.model_dump()) for o in origem])
    populacao = {2021: 39103, 2025: 89524}
    assert {
        (o.ano, o.categoria): (Decimal(str(o.valor)) / populacao[o.ano]).quantize(Decimal("0.01"))
        for o in da_api
    } == {k: o.valor for k, o in valores.items()}


def test_so_municipios() -> None:
    """RN-IND-12: médias de grupo e totais de estado da origem não viram valor por habitante."""
    grupo = {"nivel_territorial": "grupo", "grupo": "demais_ri", "municipio_id": None, "municipio_nome": None}
    saida, _ = rodar(
        obs("investimento_pago", 2021, "39103.00"), obs("investimento_pago", 2021, "5.00", **grupo)
    )
    assert [o.municipio_id for o in saida] == [CANAA]


def test_uma_populacao_por_municipio_e_ano() -> None:
    """RN-MOD-13: estimativa e Censo no mesmo ano são erro, não escolha silenciosa."""
    with pytest.raises(ValueError, match="Duas populações"):
        rodar(obs("investimento_pago", 2021, "1.00"), pessoas("populacao_censitaria", 2021, "1"))


def test_manifesto_diz_a_diferenca_para_a_populacao_da_dca(manifesto: Path) -> None:
    """RN-IND-12, RN-IND-05: os novos indicadores se dizem calculados e distintos dos que usam a DCA."""
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    for indicador in POR_HABITANTE_IBGE:
        assert definicoes[indicador]["fonte"].startswith("Calculado pelo observatório")
        assert "vem na DCA" in definicoes[indicador]["limitacoes"]
        assert "populacao_censitaria" in definicoes[indicador]["metodo"]
