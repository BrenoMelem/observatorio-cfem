"""Composição das receitas correntes dos mineradores do Pará, ao lado da da RI (RN-TER-09, RN-IND-14, RN-MOD-18).

As partes e a conta são as de `percentual_na_receita_corrente`: soma da parte ÷ soma da receita corrente bruta, com os 8
mineradores do Pará (sem Parauapebas e Canaã dos Carajás) no lugar dos 12 municípios da RI. Só o grupo sai, no nível
`grupo`. É calculada na coleta do SICONFI, e não na montagem do pacote, porque 6 dos 8 não são da RI e não têm valor
publicado.
"""

import io
from collections import defaultdict
from collections.abc import Iterable

import polars as pl

from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MAIORES_MINERADORES_PARA, MINERADORES_DO_PARA_SEM_FOCO
from observatorio.publicacao.contas_prontas import (
    ITENS_DA_RECEITA,
    PERCENTUAL_RECEITA,
    RECEITA,
    REPASSES,
    Recorte,
    itens_da_receita_do_grupo,
)
from observatorio.publicacao.pacote import escrever_parquet

INDICADOR = f"{PERCENTUAL_RECEITA}_{MAIORES_MINERADORES_PARA}"
ENTRADAS = frozenset({RECEITA, *ITENS_DA_RECEITA, *REPASSES})
RECORTE = Recorte(
    municipios=MINERADORES_DO_PARA_SEM_FOCO,
    territorio={
        "nivel_territorial": "grupo",
        "municipio_id": None,
        "municipio_nome": None,
        "grupo": MAIORES_MINERADORES_PARA,
    },
    nome="dos mineradores do Pará",
    sufixo=f"_{MAIORES_MINERADORES_PARA}",
    aviso=(
        f"Mineradores do Pará: {', '.join(MINERADORES_DO_PARA_SEM_FOCO.values())}, sem Parauapebas e Canaã dos Carajás"
    ),
)


def calcular(municipais: Iterable[Observacao]) -> list[Observacao]:
    """RN-MOD-18: a composição do grupo por ano; sem alguma das partes no lote inteiro, o indicador não sai."""
    por_indicador: dict[str, list[Observacao]] = defaultdict(list)
    for o in municipais:
        por_indicador[o.indicador].append(o)
    if ENTRADAS - por_indicador.keys():
        return []
    tabelas = {i: pl.read_parquet(io.BytesIO(escrever_parquet(por_indicador[i]))) for i in ENTRADAS}
    return itens_da_receita_do_grupo(tabelas, RECORTE)
