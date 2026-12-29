"""Confere a população das linhas do Brasil, por trava, e a leitura do ciclo (RN-VPU-07, RN-IND-12, RN-VPU-06).

A população de cada município é somada e comparada com um total que já confere o Brasil no produto: na estimativa, a soma
da tabela oficial do ano (`data/referencia-populacao-ibge.json`); em 2022 e 2023, o total do Brasil da mesma publicação. A
tolerância é zero, salvo a diferença conhecida de 2023. O ano que não confere não sai.
"""

from observatorio.modelo.financas_brasil import PopulacaoBrasil
from observatorio.modelo.referencia_populacao import ReferenciaPopulacao

DIFERENCA_CONHECIDA = {2023: 2088}
"""Na relação de 2023, o total de Pernambuco e o do Brasil têm 2.088 pessoas a mais que a soma dos municípios. É a diferença
entre a população de Vitória de Santo Antão na tabela e a que a Justiça mandou adotar (136.172, na nota 29)."""


def conferir_populacao(
    populacao: PopulacaoBrasil, referencia: ReferenciaPopulacao
) -> tuple[list[int], dict[str, str]]:
    """Os anos em que a soma dos municípios é o total oficial do Brasil, e o motivo dos que ficam fora."""
    conferidos: list[int] = []
    fora: dict[str, str] = {}
    for ano, municipios in populacao.municipios.items():
        tabela = referencia.estimativas.get(str(ano))
        oficial = populacao.totais.get(ano, tabela.brasil if tabela else None)
        soma = sum(municipios.values())
        if oficial is None:
            fora[str(ano)] = "sem total do Brasil capturado para o ano (RN-VPU-07)"
        elif oficial - soma != DIFERENCA_CONHECIDA.get(ano, 0):
            fora[str(ano)] = (
                f"a soma dos municípios diverge do total do Brasil (RN-VPU-07): {soma} ≠ {oficial}"
            )
        else:
            conferidos.append(ano)
    return conferidos, fora
