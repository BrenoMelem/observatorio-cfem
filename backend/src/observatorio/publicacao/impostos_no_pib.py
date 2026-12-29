"""Impostos próprios como proporção do PIB, calculados na montagem (RN-IND-14, RN-MOD-17, RN-MOD-18).

Cruza o SICONFI (`impostos_proprios`, em reais) com o IBGE (PIB a preços correntes, em mil reais), sempre no mesmo ano.
Um parcial do IBGE anterior à troca de nome chega aqui já como `pib` (`RENOMEADOS`, RN-FNT-02).
"""

import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import polars as pl

from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MUNICIPIOS

INDICADOR = "percentual_impostos_no_pib"
IMPOSTOS = "impostos_proprios"
PIB = "pib"
UNIDADE_PIB = "BRL mil nominal"
MIL = Decimal(1000)
CENTESIMO = Decimal("0.01")
FONTE = "Calculado pelo observatório a partir de SICONFI, DCA Anexo I-C (impostos próprios) ÷ IBGE, PIB dos Municípios"
PARA = "15"
SEM_DCA = re.compile(r"\bsem DCA\b|municípios da RI com DCA")
"""O aviso da soma do Pará em que falta a DCA de algum município (RN-IND-14)."""

Tabelas = Mapping[str, pl.DataFrame]
Linha = dict[str, Any]


def _linhas(tabelas: Tabelas, indicador: str, unidade: str) -> list[Linha]:
    """As observações com valor, conferida a unidade: um PIB em reais daria um percentual mil vezes menor."""
    linhas = [x for x in tabelas[indicador].iter_rows(named=True) if x["valor"] is not None]
    if fora := sorted({str(x["unidade"]) for x in linhas} - {unidade}):
        raise ValueError(f"Unidade inesperada em {indicador}: {', '.join(fora)} (RN-IND-14)")
    return linhas


def _razao(impostos: Iterable[Linha], pibs: Iterable[Linha], **campos: object) -> Observacao | None:
    """Soma dos impostos ÷ soma do PIB (RN-MOD-18); sem PIB positivo não há razão."""
    numerador, denominador = list(impostos), list(pibs)
    pib = sum((Decimal(str(x["valor"])) for x in denominador), Decimal(0)) * MIL
    if pib <= 0:
        return None
    total = sum((Decimal(str(x["valor"])) for x in numerador), Decimal(0))
    exato = total / pib * 100
    valor = exato.quantize(CENTESIMO, ROUND_HALF_UP)
    todas = [*numerador, *denominador]
    edicoes = {
        nome: max((str(x["edicao_fonte"]) for x in partes if x["edicao_fonte"]), key=_data, default=None)
        for nome, partes in (("SICONFI", numerador), ("IBGE", denominador))
    }
    marcas = {x.get("conferencia") for x in numerador}
    conferencia = next((m for m in ("divergente", "sem referência") if m in marcas), None)
    base: dict[str, object] = {
        "indicador": INDICADOR,
        "municipio_id": None,
        "municipio_nome": None,
        "ano": numerador[0]["ano"],
        "mes": None,
        "valor": valor,
        "unidade": "%",
        "natureza_valor": natureza_calculada(exato, valor),
        "conferencia": conferencia or ("conferido" if marcas == {"conferido"} else None),
        "estado_validacao": "validado"
        if all(x["estado_validacao"] == "validado" for x in todas)
        else "provisório",
        "fonte": FONTE,
        "edicao_fonte": "; ".join(f"{nome}: {e}" for nome, e in edicoes.items() if e) or None,
        "atualizado_em": max((x["atualizado_em"] for x in todas if x["atualizado_em"]), default=None),
        "versao_tratamento": "1.1.0",
    }
    return Observacao.model_validate(base | campos)


def _data(edicao: str) -> str:
    """A edição da DCA termina na data da entrega ("DCA HO 2024-04-11T…"): a mais recente é a da maior data."""
    return edicao.rsplit(" ", 1)[-1]


def calcular(tabelas: Tabelas) -> list[Observacao]:
    """RN-IND-14: o percentual de cada município, da RI e, se a fonte tiver o PIB do Pará, do Estado.

    RI: razão das somas dos municípios que têm imposto e PIB no ano, com o aviso de quantos são. Pará: a soma dos
    impostos dos municípios sobre o PIB do Estado, só no ano em que todos têm DCA: o PIB do Estado inclui os que
    faltam, e a razão sairia menor do que é.
    """
    impostos = _linhas(tabelas, IMPOSTOS, "BRL nominal")
    pibs = _linhas(tabelas, PIB, UNIDADE_PIB)
    pib_municipio = {(x["municipio_id"], x["ano"]): x for x in pibs if x["nivel_territorial"] == "município"}
    pib_para = {
        x["ano"]: x for x in pibs if x["nivel_territorial"] == "estado" and x["territorio_id"] == PARA
    }
    da_ri: dict[int, list[tuple[Linha, Linha]]] = defaultdict(list)
    saida: list[Observacao | None] = []
    for x in impostos:
        if x["nivel_territorial"] == "município" and x["municipio_id"] in MUNICIPIOS:
            pib = pib_municipio.get((x["municipio_id"], x["ano"]))
            if pib is None:
                continue
            da_ri[x["ano"]].append((x, pib))
            saida.append(
                _razao(
                    [x],
                    [pib],
                    nivel_territorial="município",
                    municipio_id=x["municipio_id"],
                    municipio_nome=x["municipio_nome"],
                    conferencia=x["conferencia"],
                )
            )
        elif x["nivel_territorial"] == "estado" and x["territorio_id"] == PARA:
            pib = pib_para.get(x["ano"])
            if pib is None or SEM_DCA.search(x["aviso"] or ""):
                continue
            saida.append(
                _razao(
                    [x],
                    [pib],
                    nivel_territorial="estado",
                    territorio_id=x["territorio_id"],
                    territorio_nome=x["territorio_nome"],
                )
            )
    for _, pares in sorted(da_ri.items()):
        n = len(pares)
        aviso = None if n == len(MUNICIPIOS) else f"{n} de {len(MUNICIPIOS)} municípios da RI com DCA e PIB"
        saida.append(
            _razao((i for i, _ in pares), (p for _, p in pares), nivel_territorial="RI", aviso=aviso)
        )
    return [o for o in saida if o is not None]
