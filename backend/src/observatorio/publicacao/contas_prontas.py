"""Contas fixas que o consumidor fazia, agora prontas no pacote (RN-ENT-01, RN-IND-05, RN-MOD-17, RN-MOD-18).

O front-end e o assistente só apresentam (decisão do mantenedor de 26/12/2026). Aqui ficam as contas que não dependem
de filtro: percentuais, índice do PIB, PIB per capita da RI e médias. As que dependem do filtro são da API.

Toda conta usa numerador e denominador do mesmo ano, divide o valor cheio e arredonda só no fim, com duas casas
(RN-CFE-11). A RI é soma sobre soma, e o resultado leva o pior estado e a pior conferência das partes.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import polars as pl

from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.publicacao.por_habitante import (
    AVISO_SEM_POPULACAO,
    POPULACAO_CENSITARIA,
    POPULACAO_ESTIMADA,
)

Tabelas = Mapping[str, pl.DataFrame]
Linha = dict[str, Any]

VERSAO_TRATAMENTO = "1.0.0"
CENTESIMO = Decimal("0.01")
MIL = Decimal(1000)
TODOS = len(MUNICIPIOS)
AVISO_ZERO = "Menos de 0,005, arredondado a zero"

PIB = "pib"
PIB_PER_CAPITA_RI = "pib_per_capita_ri"
PIB_INDICE = "pib_indice"
PARTICIPACAO_PIB_RI = "participacao_municipio_no_pib_ri"
PERCENTUAL_VAB = "percentual_setor_no_vab"
PERCENTUAL_RECEITA = "percentual_na_receita_corrente"
PREFIXO_DESPESA = "despesa_funcao_"
SUFIXO_PERCENTUAL = "_percentual"
SUFIXO_MEDIA_ANUAL = "_media_anual"
SUFIXO_MEDIA_RI = "_media_ri"

VAB_TOTAL = "vab_total"
SETORES = {
    "vab_agropecuaria": ("agropecuaria", "Agropecuária"),
    "vab_industria": ("industria", "Indústria"),
    "vab_servicos": ("servicos", "Serviços"),
    "vab_administracao_publica": ("administracao_publica", "Administração pública"),
}
RECEITA = "receita_corrente_bruta"
CFEM_DECLARADA = "receita_cfem_declarada"
ITENS_DA_RECEITA = {
    CFEM_DECLARADA: ("cfem_declarada", "CFEM declarada pelo município"),
    "cota_parte_icms": ("cota_parte_icms", "Cota-parte do ICMS"),
    "cota_parte_fpm": ("cota_parte_fpm", "Cota-parte do FPM"),
    "impostos_proprios": ("impostos_proprios", "Impostos próprios"),
    "iptu": ("iptu", "IPTU"),
    "issqn": ("issqn", "ISSQN"),
}
COMPOSICAO = (CFEM_DECLARADA, "cota_parte_icms", "cota_parte_fpm", "impostos_proprios")
"""As partes que não se repetem: o IPTU e o ISSQN já estão nos impostos próprios (RN-IND-14)."""
DEMAIS_RECEITAS = ("demais", "Demais receitas correntes")


@dataclass(frozen=True)
class _Conta:
    """O que muda de um indicador para outro."""

    indicador: str
    unidade: str
    fonte: str


def _linhas(tabelas: Tabelas, indicador: str, unidade: str | None = None) -> list[Linha]:
    """As observações com valor; com `unidade`, confere-a, porque um PIB em reais daria uma razão mil vezes menor."""
    # Um parcial antigo não tem as colunas criadas depois dele (RN-VPU-03): entram nulas.
    vazia: Linha = dict.fromkeys(Observacao.model_fields)
    linhas = [vazia | x for x in tabelas[indicador].iter_rows(named=True) if x["valor"] is not None]
    if unidade is not None and (fora := sorted({str(x["unidade"]) for x in linhas} - {unidade})):
        raise ValueError(f"Unidade inesperada em {indicador}: {', '.join(fora)} (RN-MOD-17)")
    return linhas


def _municipais(linhas: Iterable[Linha]) -> dict[tuple[str, int], Linha]:
    """Município e ano → a linha dele; a repetida reprova a montagem."""
    saida: dict[tuple[str, int], Linha] = {}
    for x in linhas:
        if x["nivel_territorial"] != "município" or x["municipio_id"] not in MUNICIPIOS:
            continue
        chave = (str(x["municipio_id"]), int(x["ano"]))
        if chave in saida:
            raise ValueError(f"{x['indicador']} repetido em {chave}")
        saida[chave] = x
    return saida


def _soma(linhas: Iterable[Linha]) -> Decimal:
    return sum((Decimal(str(x["valor"])) for x in linhas), Decimal(0))


def _data(edicao: str) -> str:
    """A edição da DCA termina na data da entrega ("DCA HO 2024-04-11T…")."""
    return edicao.rsplit(" ", 1)[-1]


def _conferencia(partes: list[Linha]) -> str | None:
    """RN-VPU-07: a pior marca entre as partes que a têm."""
    marcas = {str(x["conferencia"]) for x in partes if x["conferencia"]}
    for marca in ("divergente", "sem referência"):
        if marca in marcas:
            return marca
    return "conferido" if marcas == {"conferido"} else None


def _territorio(linha: Linha) -> dict[str, object]:
    campos = ("nivel_territorial", "municipio_id", "municipio_nome", "territorio_id", "territorio_nome")
    return {c: linha[c] for c in campos}


RI: dict[str, object] = {"nivel_territorial": "RI", "municipio_id": None, "municipio_nome": None}


def _observacao(
    conta: _Conta, valor: Decimal, partes: list[Linha], avisos: Iterable[str | None] = (), **campos: object
) -> Observacao:
    """RN-VPU-06, RN-VPU-10: o resultado arredondado, com proveniência e o pior estado das partes."""
    final = valor.quantize(CENTESIMO, ROUND_HALF_UP)
    textos = [a.rstrip(".") for a in (*avisos, AVISO_ZERO if final == 0 and valor != 0 else None) if a]
    edicoes: dict[str, str] = {}
    for x in partes:
        if edicao := x["edicao_fonte"]:
            edicoes[x["fonte"]] = max(edicoes.get(x["fonte"], ""), str(edicao), key=_data)
    base: dict[str, object] = {
        "indicador": conta.indicador,
        "ano": partes[0]["ano"],
        "mes": None,
        "valor": final,
        "unidade": conta.unidade,
        "natureza_valor": natureza_calculada(valor, final),
        "estado_validacao": "validado"
        if all(x["estado_validacao"] == "validado" for x in partes)
        else "provisório",
        "fonte": f"Calculado pelo observatório a partir de {conta.fonte}",
        "edicao_fonte": "; ".join(sorted(set(edicoes.values()))) or None,
        "atualizado_em": max((x["atualizado_em"] for x in partes if x["atualizado_em"]), default=None),
        "versao_tratamento": VERSAO_TRATAMENTO,
        "conferencia": _conferencia(partes),
        "aviso": ". ".join(dict.fromkeys(textos)) + "." if textos else None,
    }
    return Observacao.model_validate(base | campos)


def _parciais(partes: Iterable[Linha]) -> dict[str, object]:
    """RN-CFE-24: o ano declarado só até outubro ou novembro leva a marca ao resultado."""
    meses = [x["mes_referencia"] for x in partes if x["mes_referencia"] not in (None, 12)]
    return {"mes_referencia": min(meses)} if meses else {}


def _razoes(
    conta: _Conta,
    numeradores: dict[tuple[str, int], Linha],
    denominadores: dict[tuple[str, int], Linha],
    **campos: object,
) -> list[Observacao]:
    """RN-MOD-17, RN-MOD-18: o percentual de cada município e, com os 12 no ano, o da RI."""
    saida = []
    da_ri: dict[int, list[tuple[Linha, Linha]]] = defaultdict(list)
    for (codigo, ano), numerador in sorted(numeradores.items(), key=lambda item: item[0]):
        denominador = denominadores.get((codigo, ano))
        if denominador is None or Decimal(str(denominador["valor"])) <= 0:
            continue
        if (numerador["mes_referencia"] or 12) != (denominador["mes_referencia"] or 12):
            continue
        da_ri[ano].append((numerador, denominador))
        partes = [numerador, denominador]
        saida.append(
            _observacao(
                conta,
                Decimal(str(numerador["valor"])) / Decimal(str(denominador["valor"])) * 100,
                partes,
                (numerador["aviso"], denominador["aviso"]),
                **(
                    _territorio(numerador)
                    | _parciais(partes)
                    | {"conta_contabil": numerador.get("conta_contabil")}
                    | campos
                ),
            )
        )
    for pares in da_ri.values():
        if len(pares) != TODOS or len({n["mes_referencia"] or 12 for n, _ in pares}) != 1:
            continue
        cima, baixo = [n for n, _ in pares], [d for _, d in pares]
        parciais = _parciais(cima)
        aviso = "Há município com o ano declarado só até o mês de referência" if parciais else None
        contas = sorted({str(n["conta_contabil"]) for n in cima if n.get("conta_contabil")})
        saida.append(
            _observacao(
                conta,
                _soma(cima) / _soma(baixo) * 100,
                [*cima, *baixo],
                (aviso,),
                **(RI | parciais | {"conta_contabil": ", ".join(contas) or None} | campos),
            )
        )
    return saida


def pib_da_regiao(tabelas: Tabelas) -> list[Observacao]:
    """RN-IND-09, RN-MOD-18: a parte de cada município no PIB da RI e o índice do PIB a preços correntes.

    A participação só sai no ano com os 12 municípios. O índice tem uma base só para todos os territórios: o primeiro
    ano em que todos os publicados têm PIB positivo.
    """
    linhas = _linhas(tabelas, PIB, "BRL mil nominal")
    municipios = _municipais(linhas)
    por_ano: dict[int, list[Linha]] = defaultdict(list)
    for (_, ano), x in municipios.items():
        por_ano[ano].append(x)
    completos = {ano: partes for ano, partes in por_ano.items() if len(partes) == TODOS and _soma(partes) > 0}
    fonte = "IBGE, PIB dos Municípios, a preços correntes"
    participacao = _Conta(PARTICIPACAO_PIB_RI, "%", f"{fonte}: município ÷ soma dos 12 municípios")
    saida = [
        _observacao(
            participacao,
            Decimal(str(x["valor"])) / _soma(partes) * 100,
            [x, *partes],
            (),
            **_territorio(x),
        )
        for _, partes in sorted(completos.items())
        for x in partes
    ]
    territorios: dict[tuple[str, str], dict[int, tuple[dict[str, object], list[Linha]]]] = defaultdict(dict)
    for x in linhas:
        if x["nivel_territorial"] in {"estado", "pais"} or (x["municipio_id"], x["ano"]) in municipios:
            chave = (str(x["nivel_territorial"]), str(x["municipio_id"] or x["territorio_id"]))
            territorios[chave][x["ano"]] = (_territorio(x), [x])
    for ano, partes in completos.items():
        territorios[("RI", "RI")][ano] = (RI, partes)
    com_todos = [
        ano for ano in completos if all(ano in s and _soma(s[ano][1]) > 0 for s in territorios.values())
    ]
    if not com_todos:
        return saida
    base = min(com_todos)
    indice = _Conta(PIB_INDICE, f"índice ({base} = 100)", fonte)
    for _, serie in sorted(territorios.items()):
        referencia = _soma(serie[base][1])
        saida.extend(
            _observacao(
                indice,
                _soma(partes) / referencia * 100,
                [*partes, *serie[base][1]],
                (),
                **(campos | {"ano": ano}),
            )
            for ano, (campos, partes) in sorted(serie.items())
        )
    return saida


def pib_per_capita_da_ri(tabelas: Tabelas) -> list[Observacao]:
    """RN-IND-09 (exceção de 26/12/2026), RN-MOD-18: soma do PIB dos 12 municípios ÷ soma da população deles."""
    pib: dict[int, list[Linha]] = defaultdict(list)
    for (_, ano), x in _municipais(_linhas(tabelas, PIB, "BRL mil nominal")).items():
        pib[ano].append(x)
    pessoas: dict[int, list[Linha]] = defaultdict(list)
    for indicador in (POPULACAO_ESTIMADA, POPULACAO_CENSITARIA):
        for (_, ano), x in _municipais(_linhas(tabelas, indicador, "pessoas")).items():
            pessoas[ano].append(x)
    conta = _Conta(
        PIB_PER_CAPITA_RI,
        "BRL nominal por habitante",
        "IBGE, PIB dos Municípios (soma dos 12) ÷ população do IBGE (soma dos 12)",
    )
    saida = []
    for ano, partes in sorted(pib.items()):
        populacao = pessoas.get(ano, [])
        total = _soma(populacao)
        faltam_pib = [
            nome for codigo, nome in MUNICIPIOS.items() if codigo not in {x["municipio_id"] for x in partes}
        ]
        faltam_pop = [
            nome
            for codigo, nome in MUNICIPIOS.items()
            if codigo not in {x["municipio_id"] for x in populacao}
        ]
        if faltam_pib or faltam_pop or total <= 0:
            avisos = (
                f"PIB indisponível para {', '.join(faltam_pib)}" if faltam_pib else None,
                f"{AVISO_SEM_POPULACAO.rstrip('.')}: {', '.join(faltam_pop)}" if faltam_pop else None,
                "População total inválida" if not faltam_pop and total <= 0 else None,
            )
            ausente = _observacao(conta, Decimal(0), [*partes, *populacao], avisos, **RI)
            saida.append(ausente.model_copy(update={"valor": None, "natureza_valor": "ausente"}))
            continue
        natureza = populacao[0]["aviso"] or f"Estimativa do IBGE para 1º de julho de {ano}"
        saida.append(
            _observacao(
                conta,
                _soma(partes) * MIL / total,
                [*partes, *populacao],
                (f"População usada: {total:.0f} pessoas, soma dos 12 municípios", natureza),
                **RI,
            )
        )
    return saida


def setores_no_vab(tabelas: Tabelas) -> list[Observacao]:
    """RN-FNT-02, RN-MOD-18: a parte de cada setor no valor adicionado total do município e da RI."""
    total = _municipais(_linhas(tabelas, VAB_TOTAL, "BRL mil nominal"))
    saida = []
    for indicador, (categoria, nome) in SETORES.items():
        conta = _Conta(PERCENTUAL_VAB, "%", "IBGE, PIB dos Municípios: valor adicionado do setor ÷ total")
        saida += _razoes(
            conta,
            _municipais(_linhas(tabelas, indicador, "BRL mil nominal")),
            total,
            categoria=categoria,
            categoria_nome=nome,
        )
    return saida


def itens_da_receita(tabelas: Tabelas) -> list[Observacao]:
    """RN-ENT-12, RN-IND-14, RN-CFE-24: o peso de cada item na receita corrente bruta, e o que sobra (`demais`).

    `demais` só sai com as quatro partes da composição no ano, a CFEM declarada até dezembro e um resto que não seja
    negativo. As partes vêm de declarações diferentes (MSC e DCA) e podem não caber no total.
    """
    receita = _municipais(_linhas(tabelas, RECEITA, "BRL nominal"))
    fonte = "SICONFI: item ÷ receita corrente bruta (DCA, Anexo I-C)"
    conta = _Conta(PERCENTUAL_RECEITA, "%", fonte)
    itens = {i: _municipais(_linhas(tabelas, i, "BRL nominal")) for i in ITENS_DA_RECEITA}
    saida = []
    for indicador, (categoria, nome) in ITENS_DA_RECEITA.items():
        saida += _razoes(conta, itens[indicador], receita, categoria=categoria, categoria_nome=nome)
    resto: dict[tuple[str, int], Linha] = {}
    for chave, total in receita.items():
        partes = [itens[i][chave] for i in COMPOSICAO if chave in itens[i]]
        sobra = Decimal(str(total["valor"])) - _soma(partes)
        if len(partes) != len(COMPOSICAO) or _parciais(partes) or sobra < 0:
            continue
        provisorio = any(x["estado_validacao"] != "validado" for x in partes)
        resto[chave] = total | {
            "valor": sobra,
            "conferencia": _conferencia([total, *partes]),
            "estado_validacao": "provisório" if provisorio else total["estado_validacao"],
        }
    saida += _razoes(conta, resto, receita, categoria=DEMAIS_RECEITAS[0], categoria_nome=DEMAIS_RECEITAS[1])
    return saida


def funcoes_na_despesa(indicador: str, tabelas: Tabelas) -> list[Observacao]:
    """RN-FNT-04: a função sobre a despesa total e a subfunção sobre a função dela, por município e ano."""
    linhas = _linhas(tabelas, indicador, "BRL nominal")
    por_chave = {
        (x["municipio_id"], x["ano"], x["categoria"]): x
        for x in linhas
        if x["nivel_territorial"] == "município"
    }
    etapa = indicador.removeprefix(PREFIXO_DESPESA)
    no_total = _Conta(
        indicador + SUFIXO_PERCENTUAL, "%", f"SICONFI, DCA Anexo I-E ({etapa}): função ÷ despesa total"
    )
    na_funcao = _Conta(
        indicador + SUFIXO_PERCENTUAL, "%", f"SICONFI, DCA Anexo I-E ({etapa}): subfunção ÷ função"
    )
    saida = []
    for (codigo, ano, categoria), x in por_chave.items():
        if categoria == "total":
            continue
        funcao, ponto, _ = str(categoria).partition(".")
        base = por_chave.get((codigo, ano, funcao if ponto else "total"))
        if base is None or Decimal(str(base["valor"])) <= 0:
            continue
        saida.append(
            _observacao(
                na_funcao if ponto else no_total,
                Decimal(str(x["valor"])) / Decimal(str(base["valor"])) * 100,
                [x, base],
                (x["aviso"], base["aviso"]),
                categoria=categoria,
                categoria_nome=x["categoria_nome"],
                **_territorio(x),
            )
        )
    return saida


def media_anual(indicador: str, tabelas: Tabelas) -> list[Observacao]:
    """RN-TMP-12: a média simples dos preços do ano, só com os 12 meses validados."""
    anos: dict[int, list[Linha]] = defaultdict(list)
    for x in _linhas(tabelas, indicador):
        if x["mes"] is not None:
            anos[x["ano"]].append(x)
    return [
        _observacao(
            _Conta(indicador + SUFIXO_MEDIA_ANUAL, str(meses[0]["unidade"]), str(meses[0]["fonte"])),
            _soma(meses) / 12,
            meses,
            nivel_territorial="global",
            municipio_id=None,
            municipio_nome=None,
        )
        for _, meses in sorted(anos.items())
        if sorted(x["mes"] for x in meses) == list(range(1, 13))
        and all(x["estado_validacao"] == "validado" for x in meses)
    ]


def media_da_ri(indicador: str, tabelas: Tabelas) -> list[Observacao]:
    """RN-MOD-18: a média por município da RI, com o número de municípios da conta e aviso quando faltam."""
    anos: dict[int, list[Linha]] = defaultdict(list)
    for (_, ano), x in _municipais(_linhas(tabelas, indicador)).items():
        anos[ano].append(x)
    saida = []
    for _, partes in sorted(anos.items()):
        n = len(partes)
        conta = _Conta(indicador + SUFIXO_MEDIA_RI, str(partes[0]["unidade"]), str(partes[0]["fonte"]))
        aviso = None if n == TODOS else f"Média de {n} dos {TODOS} municípios da RI, os que têm valor no ano"
        saida.append(_observacao(conta, _soma(partes) / n, partes, (aviso,), municipios_na_media=n, **RI))
    return saida
