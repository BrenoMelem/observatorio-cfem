"""Valores por habitante com a população do IBGE, calculados na montagem (RN-IND-10, RN-IND-12, RN-MOD-17, RN-IND-05).

Divide a CFEM arrecadada, a CFEM recebida, a despesa por função (três estágios) e o investimento pago de cada
município e ano pela população do mesmo ano. O denominador é a estimativa do IBGE (`populacao_estimada`) e, em 2022
e 2023, a `populacao_censitaria`; o `aviso` de cada ponto diz qual foi, com o número de pessoas, e marca a quebra
metodológica. Ano sem população sai `ausente`, com o motivo: não há interpolação nem população de outro ano.

Não são os `*_por_habitante` da comparação do SICONFI (RN-CFE-24), que usam a população da DCA (RN-IND-12, exceção de
28/11/2026).

A divisão usa o valor cheio, e o arredondamento ao centavo, para cima a partir da metade, vem só no fim (RN-CFE-11).
"""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

import polars as pl

from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.totais_anuais import AVISO_INCOMPLETO, meses_tolerados

SUFIXO = "_por_habitante"
UNIDADE = "BRL nominal por habitante"
VERSAO_TRATAMENTO = "1.0.0"
CENTAVO = Decimal("0.01")
POPULACAO_ESTIMADA = "populacao_estimada"
POPULACAO_CENSITARIA = "populacao_censitaria"
POPULACOES = frozenset({POPULACAO_ESTIMADA, POPULACAO_CENSITARIA})
POPULACOES_BRASIL = frozenset(f"{p}_brasil" for p in POPULACOES)
"""RN-IND-12 (30/12/2026): a população do Brasil, em indicadores separados dos municipais."""
MENSAIS = frozenset({"cfem_arrecadada", "cfem_recebida"})
"""Numeradores mensais, dos quais só o total anual é dividido (RN-CFE-05, RN-CFE-06, RN-CFE-08)."""
NUMERADORES = (
    *sorted(MENSAIS),
    "despesa_funcao_empenhada",
    "despesa_funcao_liquidada",
    "despesa_funcao_paga",
    "investimento_pago",
)
AVISO_SEM_POPULACAO = "Sem valor por habitante: o IBGE não tem população municipal publicada e conferida para este ano (RN-IND-12)"
AVISO_ZERO = "Menos de meio centavo por habitante, arredondado a zero (RN-CFE-11)"


@dataclass(frozen=True)
class _Populacao:
    pessoas: Decimal
    descricao: str
    fonte: str
    atualizado_em: str


def _populacoes(tabelas: Mapping[str, pl.DataFrame]) -> dict[tuple[str, int], _Populacao]:
    """RN-MOD-13: a população de cada município e ano, com a natureza dela por escrito."""
    saida: dict[tuple[str, int], _Populacao] = {}
    for indicador in sorted(POPULACOES):
        for linha in tabelas[indicador].iter_rows(named=True):
            if linha["municipio_id"] is None or linha["valor"] is None:
                continue
            chave = (str(linha["municipio_id"]), int(linha["ano"]))
            if chave in saida:
                raise ValueError(f"Duas populações do IBGE para {chave} (RN-MOD-13)")
            pessoas = Decimal(linha["valor"])
            natureza = linha["aviso"] or f"estimativa do IBGE para 1º de julho de {linha['ano']}"
            saida[chave] = _Populacao(
                pessoas=pessoas,
                descricao=f"População usada: {pessoas:.0f} pessoas. {natureza[0].upper()}{natureza[1:]}",
                fonte=str(linha["fonte"]),
                atualizado_em=str(linha["atualizado_em"] or ""),
            )
    return saida


def totais_anuais(observacoes: list[Observacao]) -> list[Observacao]:
    """RN-CFE-05/06/08: o total de um município e ano com os 12 meses validados, por categoria, como na API.

    Ano aberto, com mês ausente ou provisório, não tem total. Em 2025, o da CFEM recebida sai com 11 meses e o aviso.
    """
    grupos: dict[tuple[str | None, int, str | None], list[Observacao]] = defaultdict(list)
    for o in observacoes:
        if o.mes is not None:
            grupos[(o.municipio_id, o.ano, o.categoria)].append(o)
    saida = []
    tolerados = meses_tolerados(observacoes)
    for (_, ano, _), meses in grupos.items():
        faltam = tolerados if ano == 2025 else frozenset()
        if sorted(o.mes or 0 for o in meses) != sorted(set(range(1, 13)) - faltam) or any(
            o.valor is None or o.estado_validacao != "validado" for o in meses
        ):
            continue
        total = sum((Decimal(str(o.valor)) for o in meses), Decimal(0))
        saida.append(
            meses[0].model_copy(
                update={
                    "mes": None,
                    "valor": total,
                    "natureza_valor": natureza_calculada(
                        total, total, zero_da_fonte=all(o.natureza_valor == "zero real" for o in meses)
                    ),
                    "atualizado_em": max(o.atualizado_em or "" for o in meses),
                    "aviso": AVISO_INCOMPLETO if faltam else meses[0].aviso,
                }
            )
        )
    return saida


def _dividir(o: Observacao, populacao: _Populacao | None) -> Observacao:
    """RN-MOD-17: numerador e denominador do mesmo município e ano; herda categoria, conferência e estado."""
    avisos = [o.aviso, populacao.descricao if populacao else AVISO_SEM_POPULACAO]
    valor = None
    natureza = o.natureza_valor
    if populacao is None:
        natureza = "ausente"
    elif o.valor is not None:
        numerador = Decimal(str(o.valor))
        exato = numerador / populacao.pessoas
        valor = exato.quantize(CENTAVO, rounding=ROUND_HALF_UP)
        natureza = natureza_calculada(exato, valor, zero_da_fonte=o.natureza_valor == "zero real")
        if o.natureza_valor == "zero arredondado":
            natureza = "zero arredondado"
        if valor == 0 and numerador != 0:
            avisos.append(AVISO_ZERO)
    campos = o.model_dump() | {
        "indicador": o.indicador + SUFIXO,
        "valor": valor,
        "unidade": UNIDADE,
        "natureza_valor": natureza,
        "fonte": f"Calculado pelo observatório a partir de {o.fonte} ÷ "
        + (populacao.fonte if populacao else "população do IBGE"),
        "atualizado_em": max(o.atualizado_em or "", populacao.atualizado_em if populacao else "") or None,
        "versao_tratamento": VERSAO_TRATAMENTO,
        "aviso": ". ".join(a.rstrip(".") for a in avisos if a) + ".",
    }
    return Observacao(**campos)


def calcular(numerador: str, tabelas: Mapping[str, pl.DataFrame]) -> list[Observacao]:
    """RN-IND-12: o numerador por habitante, só nos municípios; não supõe quais anos existem na origem."""
    populacoes = _populacoes(tabelas)
    municipais = [
        Observacao(**linha)
        for linha in tabelas[numerador]
        .filter(pl.col("nivel_territorial") == "município")
        .iter_rows(named=True)
    ]
    anuais = totais_anuais(municipais) if numerador in MENSAIS else municipais
    return [_dividir(o, populacoes.get((o.municipio_id or "", o.ano))) for o in anuais]
