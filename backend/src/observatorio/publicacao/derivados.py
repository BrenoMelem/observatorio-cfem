"""Indicadores que cruzam fontes, calculados na montagem do pacote (RN-IND-05, RN-IND-12, RN-MOD-17).

Nenhuma fonte conhece as outras (ADR-011): o que precisa de duas delas, como um valor por habitante, só pode ser
calculado aqui, sobre os parciais já aprovados. Cada `Derivador` declara as fontes de que precisa e devolve
observações no modelo comum. Se falta o parcial de uma delas, o indicador não sai e o motivo vai para o relatório
`qualidade-derivados.json`; a montagem segue, porque os indicadores de origem continuam válidos.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial

import polars as pl

from observatorio.modelo.observacao import Observacao
from observatorio.publicacao import impostos_no_pib, por_habitante

Tabelas = Mapping[str, pl.DataFrame]
"""Indicador do pacote → as suas observações publicadas."""


@dataclass(frozen=True)
class Derivador:
    """Um cálculo entre fontes: o que lê, o que publica e a função que calcula."""

    nome: str
    entradas: frozenset[str]
    saidas: frozenset[str]
    calcular: Callable[[Tabelas], list[Observacao]]


POR_HABITANTE = tuple(
    Derivador(
        nome=numerador + por_habitante.SUFIXO,
        entradas=por_habitante.POPULACOES | {numerador},
        saidas=frozenset({numerador + por_habitante.SUFIXO}),
        calcular=partial(por_habitante.calcular, numerador),
    )
    for numerador in por_habitante.NUMERADORES
)
"""RN-IND-12: um derivador por numerador, para a falta de uma fonte não derrubar os demais."""

DERIVADORES: tuple[Derivador, ...] = (
    Derivador(
        nome="percentual_impostos_no_pib",
        entradas=frozenset({impostos_no_pib.IMPOSTOS, impostos_no_pib.PIB}),
        saidas=frozenset({impostos_no_pib.INDICADOR}),
        calcular=impostos_no_pib.calcular,
    ),
    *POR_HABITANTE,
)
"""Os cálculos da montagem, na ordem em que rodam. Um derivado não lê a saída de outro."""


def derivar(
    tabelas: Tabelas, derivadores: tuple[Derivador, ...]
) -> tuple[list[Observacao], dict[str, object]]:
    """RN-VPU-06: roda cada derivador com todas as entradas presentes e relata os que ficaram de fora."""
    observacoes: list[Observacao] = []
    relatorio: dict[str, object] = {}
    publicados = set(tabelas)
    for derivador in derivadores:
        if faltam := sorted(derivador.entradas - tabelas.keys()):
            relatorio[derivador.nome] = {"situacao": "sem_entrada", "faltam": faltam}
            continue
        novas = derivador.calcular({nome: tabelas[nome] for nome in derivador.entradas})
        indicadores = {o.indicador for o in novas}
        if fora := sorted(indicadores - derivador.saidas):
            raise ValueError(f"Derivador {derivador.nome} publicou indicadores não declarados: {fora}")
        if repetidos := sorted(indicadores & publicados):
            raise ValueError(f"Indicador derivado já publicado por outra fonte: {repetidos}")
        publicados |= indicadores
        observacoes.extend(novas)
        relatorio[derivador.nome] = {
            "situacao": "calculado" if novas else "sem_observacao",
            "observacoes": {i: sum(o.indicador == i for o in novas) for i in sorted(derivador.saidas)},
        }
    return observacoes, relatorio
