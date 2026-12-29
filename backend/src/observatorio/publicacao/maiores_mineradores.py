"""Valores por habitante do grupo dos maiores mineradores, ao lado dos da RI (RN-TER-09, RN-IND-10, RN-MOD-18).

As contas são as da RI (`contas_prontas`), com os membros do grupo no lugar dos 12 municípios: soma dos valores ÷ soma
das populações, e não a média das razões (decisão do mantenedor de 28/12/2026). Só o grupo sai: nenhum membro vira
observação municipal. Marabá está na RI e no grupo, e cada conta soma a sua parte uma vez.
"""

import io
from collections import defaultdict
from collections.abc import Iterable

import polars as pl

from observatorio.modelo.maiores_mineradores import (
    FUNCOES,
    GRUPO,
    INDICADORES,
    INVESTIMENTO,
    QUANTIDADE,
    SUFIXO,
    GrupoMineradores,
)
from observatorio.modelo.observacao import Observacao
from observatorio.publicacao.contas_prontas import Recorte, pib_per_capita_da_ri, por_habitante_da_ri
from observatorio.publicacao.pacote import escrever_parquet

ENTRADAS = ("pib", "populacao_estimada", "populacao_censitaria", *FUNCOES, INVESTIMENTO)


def recorte(grupo: GrupoMineradores) -> Recorte:
    """RN-MOD-03, RN-TER-09: o nível `grupo`, com o identificador próprio e o aviso de quem ele reúne."""
    return Recorte(
        municipios=grupo.municipios(),
        territorio={
            "nivel_territorial": "grupo",
            "municipio_id": None,
            "municipio_nome": None,
            "grupo": GRUPO,
        },
        nome="do grupo",
        sufixo=SUFIXO,
        aviso=(
            f"Os {QUANTIDADE} municípios do Brasil que mais receberam CFEM como produtores em {grupo.ano}, sem "
            "Parauapebas e Canaã dos Carajás"
        ),
    )


def calcular(municipais: Iterable[Observacao], grupo: GrupoMineradores) -> list[Observacao]:
    """RN-MOD-18: as três medidas do grupo, por ano; onde falta um membro, o ano sai `ausente` com o nome dele."""
    por_indicador: dict[str, list[Observacao]] = defaultdict(list)
    for o in municipais:
        por_indicador[o.indicador].append(o)
    if faltam := sorted(set(ENTRADAS) - por_indicador.keys()):
        raise ValueError(f"Maiores mineradores: sem nenhum valor de {', '.join(faltam)} (RN-TER-09)")
    tabelas = {i: pl.read_parquet(io.BytesIO(escrever_parquet(por_indicador[i]))) for i in ENTRADAS}
    do_grupo = recorte(grupo)
    saida = pib_per_capita_da_ri(tabelas, do_grupo)
    for indicador in (*FUNCOES, INVESTIMENTO):
        saida += por_habitante_da_ri(indicador, tabelas, do_grupo)
    assert {o.indicador for o in saida} <= set(INDICADORES)
    return [o if o.valor is None else o.model_copy(update={"municipios_na_media": QUANTIDADE}) for o in saida]
