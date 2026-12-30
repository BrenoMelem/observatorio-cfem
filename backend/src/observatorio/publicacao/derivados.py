"""Indicadores que cruzam fontes, calculados na montagem do pacote (RN-IND-05, RN-IND-12, RN-MOD-17).

Nenhuma fonte conhece as outras (ADR-011): o que precisa de duas delas, como um valor por habitante, só pode ser
calculado aqui, sobre os parciais já aprovados. Cada `Derivador` declara as fontes de que precisa e devolve
observações no modelo comum. Se falta o parcial de uma delas, o indicador não sai e o motivo vai para o relatório
`qualidade-derivados.json`; a montagem segue, porque os indicadores de origem continuam válidos.
"""

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial

import polars as pl

from observatorio.modelo.observacao import Observacao
from observatorio.publicacao import contas_prontas, impostos_no_pib, por_habitante

Tabelas = Mapping[str, pl.DataFrame]
"""Indicador do pacote → as suas observações publicadas."""


@dataclass(frozen=True)
class Derivador:
    """Um cálculo entre fontes: o que lê, o que publica e a função que calcula.

    `opcionais`: entradas que um parcial antigo pode não ter; sem elas, o cálculo roda e o relatório diz quais faltam.
    """

    nome: str
    entradas: frozenset[str]
    saidas: frozenset[str]
    calcular: Callable[[Tabelas], list[Observacao]]
    opcionais: frozenset[str] = frozenset()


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

CONTAS_PRONTAS = (
    Derivador(
        nome="pib_da_regiao",
        entradas=frozenset({contas_prontas.PIB}),
        saidas=frozenset({contas_prontas.PARTICIPACAO_PIB_RI, contas_prontas.PIB_INDICE}),
        calcular=contas_prontas.pib_da_regiao,
    ),
    Derivador(
        nome=contas_prontas.PIB_PER_CAPITA_RI,
        entradas=por_habitante.POPULACOES | {contas_prontas.PIB},
        saidas=frozenset({contas_prontas.PIB_PER_CAPITA_RI}),
        calcular=contas_prontas.pib_per_capita_da_ri,
    ),
    Derivador(
        nome=contas_prontas.PIB_PER_CAPITA_BRASIL,
        entradas=por_habitante.POPULACOES_BRASIL | {contas_prontas.PIB},
        saidas=frozenset({contas_prontas.PIB_PER_CAPITA_BRASIL}),
        calcular=contas_prontas.pib_per_capita_do_brasil,
        opcionais=frozenset({contas_prontas.POPULACAO_BRASIL_DIVERGENTE}),
    ),
    Derivador(
        nome=contas_prontas.PERCENTUAL_VAB,
        entradas=frozenset({contas_prontas.VAB_TOTAL, *contas_prontas.SETORES}),
        saidas=frozenset({contas_prontas.PERCENTUAL_VAB}),
        calcular=contas_prontas.setores_no_vab,
    ),
    Derivador(
        nome=contas_prontas.PERCENTUAL_RECEITA,
        entradas=frozenset({contas_prontas.RECEITA, *contas_prontas.ITENS_DA_RECEITA}),
        saidas=frozenset({contas_prontas.PERCENTUAL_RECEITA}),
        calcular=contas_prontas.itens_da_receita,
        opcionais=frozenset(contas_prontas.REPASSES),
    ),
    Derivador(
        nome=contas_prontas.PERCENTUAL_CFEM_DCA,
        entradas=frozenset({contas_prontas.RECEITA, contas_prontas.CFEM_DCA}),
        saidas=frozenset({contas_prontas.PERCENTUAL_CFEM_DCA}),
        calcular=contas_prontas.cfem_da_dca_na_receita,
    ),
    *(
        Derivador(
            nome=origem + sufixo,
            entradas=frozenset({origem}),
            saidas=frozenset({origem + sufixo}),
            calcular=partial(calcular, origem),
        )
        for origens, sufixo, calcular in (
            (
                ("despesa_funcao_empenhada", "despesa_funcao_liquidada", "despesa_funcao_paga"),
                contas_prontas.SUFIXO_PERCENTUAL,
                contas_prontas.funcoes_na_despesa,
            ),
            (
                ("preco_minerio_ferro_spot", "preco_cobre"),
                contas_prontas.SUFIXO_MEDIA_ANUAL,
                contas_prontas.media_anual,
            ),
            (
                ("populacao_estimada", "investimento_pago"),
                contas_prontas.SUFIXO_MEDIA_RI,
                contas_prontas.media_da_ri,
            ),
        )
        for origem in origens
    ),
    *(
        Derivador(
            nome=origem + contas_prontas.SUFIXO_POR_HABITANTE_RI,
            entradas=por_habitante.POPULACOES | {origem},
            saidas=frozenset({origem + contas_prontas.SUFIXO_POR_HABITANTE_RI}),
            calcular=partial(contas_prontas.por_habitante_da_ri, origem),
        )
        for origem in por_habitante.NUMERADORES
        if origem not in por_habitante.MENSAIS
    ),
    *(
        Derivador(
            nome=origem + por_habitante.SUFIXO + contas_prontas.SUFIXO_GRUPOS_RI,
            entradas=por_habitante.POPULACOES | {origem},
            saidas=frozenset({origem + por_habitante.SUFIXO + contas_prontas.SUFIXO_GRUPOS_RI}),
            calcular=partial(contas_prontas.por_habitante_dos_grupos_da_ri, origem),
        )
        for origem in ("despesa_funcao_empenhada", "despesa_funcao_liquidada", "despesa_funcao_paga")
    ),
)
"""RN-ENT-01 (26/12/2026): as contas fixas que o front-end e o assistente não fazem mais."""

DERIVADORES: tuple[Derivador, ...] = (
    Derivador(
        nome="percentual_impostos_no_pib",
        entradas=frozenset({impostos_no_pib.IMPOSTOS, impostos_no_pib.PIB}),
        saidas=frozenset({impostos_no_pib.INDICADOR}),
        calcular=impostos_no_pib.calcular,
    ),
    *POR_HABITANTE,
    *CONTAS_PRONTAS,
)
"""Os cálculos da montagem, na ordem em que rodam. Um derivado não lê a saída de outro."""


def derivar(
    tabelas: Tabelas, derivadores: tuple[Derivador, ...]
) -> tuple[list[Observacao], dict[str, object]]:
    """RN-VPU-06/11: roda cada derivador disponível e rejeita chaves duplicadas antes da publicação."""
    observacoes: list[Observacao] = []
    relatorio: dict[str, object] = {}
    publicados = set(tabelas)
    for derivador in derivadores:
        if faltam := sorted(derivador.entradas - tabelas.keys()):
            relatorio[derivador.nome] = {"situacao": "sem_entrada", "faltam": faltam}
            continue
        lidas = derivador.entradas | (derivador.opcionais & tabelas.keys())
        novas = derivador.calcular({nome: tabelas[nome] for nome in lidas})
        indicadores = {o.indicador for o in novas}
        if fora := sorted(indicadores - derivador.saidas):
            raise ValueError(f"Derivador {derivador.nome} publicou indicadores não declarados: {fora}")
        if repetidos := sorted(indicadores & publicados):
            raise ValueError(f"Indicador derivado já publicado por outra fonte: {repetidos}")
        chaves = Counter(
            (
                o.indicador,
                o.nivel_territorial,
                o.municipio_id,
                o.territorio_id,
                o.grupo,
                o.ano,
                o.mes,
                o.categoria,
            )
            for o in novas
        )
        if duplicadas := sum(n - 1 for n in chaves.values() if n > 1):
            raise ValueError(f"Derivador {derivador.nome}: {duplicadas} linha(s) duplicada(s) (RN-VPU-11)")
        publicados |= indicadores
        observacoes.extend(novas)
        item: dict[str, object] = {
            "situacao": "calculado" if novas else "sem_observacao",
            "observacoes": {i: sum(o.indicador == i for o in novas) for i in sorted(derivador.saidas)},
        }
        if sem := sorted(derivador.opcionais - tabelas.keys()):
            item["sem_opcionais"] = sem
        relatorio[derivador.nome] = item
    return observacoes, relatorio
