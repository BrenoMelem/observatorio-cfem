"""Contas fixas que o consumidor fazia, agora prontas no pacote (RN-ENT-01, RN-IND-05, RN-MOD-17, RN-MOD-18).

O front-end e o assistente só apresentam (decisão do mantenedor de 26/12/2026). Aqui ficam as contas que não dependem
de filtro: percentuais, índice do PIB, valores por habitante da RI e médias. As que dependem do filtro são da API.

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
from observatorio.modelo.territorios import GRUPOS_DA_RI, MINERADORES_RI, MUNICIPIOS, NAO_MINERADORES_RI
from observatorio.publicacao.por_habitante import (
    AVISO_SEM_POPULACAO,
    POPULACAO_CENSITARIA,
    POPULACAO_ESTIMADA,
    SUFIXO,
    UNIDADE,
)

Tabelas = Mapping[str, pl.DataFrame]
Linha = dict[str, Any]

VERSAO_TRATAMENTO = "1.0.0"
CENTESIMO = Decimal("0.01")
MIL = Decimal(1000)
TODOS = len(MUNICIPIOS)
AVISO_ZERO = "Menos de 0,005, arredondado a zero"
AVISO_PARCIAIS = "Há município com o ano declarado só até o mês de referência"
BRASIL = "1"
AVISO_SEM_POPULACAO_BRASIL = (
    "Sem valor por habitante: a população do Brasil não foi publicada pelo IBGE para este ano ou não tem "
    "tabela oficial para conferir (RN-IND-12, RN-VPU-07)"
)
AVISO_CONTAS_NACIONAIS = "Não é o PIB per capita das Contas Nacionais do IBGE, que divide o mesmo PIB pela projeção revista da população"

PIB = "pib"
PIB_PER_CAPITA = "pib_per_capita"
PIB_PER_CAPITA_RI = f"{PIB_PER_CAPITA}_ri"
PIB_PER_CAPITA_BRASIL = f"{PIB_PER_CAPITA}_brasil"
POPULACAO_BRASIL_DIVERGENTE = "populacao_brasil_divergente"
"""Entrada da montagem, e não indicador: os totais do Brasil que a trava da população não deixa publicar."""
PIB_INDICE = "pib_indice"
PARTICIPACAO_PIB_RI = "participacao_municipio_no_pib_ri"
PERCENTUAL_VAB = "percentual_setor_no_vab"
PERCENTUAL_RECEITA = "percentual_na_receita_corrente"
PREFIXO_DESPESA = "despesa_funcao_"
SUFIXO_PERCENTUAL = "_percentual"
SUFIXO_MEDIA_ANUAL = "_media_anual"
SUFIXO_MEDIA_RI = "_media_ri"
SUFIXO_POR_HABITANTE_RI = f"{SUFIXO}_ri"
SUFIXO_GRUPOS_RI = "_grupos_ri"
TOTAL = "total"

VAB_TOTAL = "vab_total"
SETORES = {
    "vab_agropecuaria": ("agropecuaria", "Agropecuária"),
    "vab_industria": ("industria", "Indústria"),
    "vab_servicos": ("servicos", "Serviços"),
    "vab_administracao_publica": ("administracao_publica", "Administração pública"),
}
RECEITA = "receita_corrente_bruta"
CFEM_DECLARADA = "receita_cfem_declarada"
CFEM_DCA = "receita_cfem_declarada_dca"
PERCENTUAL_CFEM_DCA = "percentual_cfem_declarada_dca_na_receita_corrente"
AVISO_CFEM_DCA = (
    "CFEM declarada na DCA, só até 2018; de 2019 em diante ela vem de outra fonte, a MSC (categoria `cfem_declarada` de "
    "`percentual_na_receita_corrente`): não ligue as duas séries"
)
ITENS_DA_RECEITA = {
    CFEM_DECLARADA: ("cfem_declarada", "CFEM declarada pelo município"),
    "cota_parte_icms": ("cota_parte_icms", "Cota-parte do ICMS"),
    "cota_parte_fpm": ("cota_parte_fpm", "Cota-parte do FPM"),
    "impostos_proprios": ("impostos_proprios", "Impostos próprios"),
    "iptu": ("iptu", "IPTU"),
    "issqn": ("issqn", "ISSQN"),
}
REPASSES = {
    "transferencias_sus": ("transferencias_sus", "Transferências do SUS"),
    "transferencias_fundeb": ("transferencias_fundeb", "Transferências do FUNDEB"),
}
"""RN-IND-14 (28/12/2026). Um parcial do SICONFI anterior a esta data não os tem, e os dois ficam em `demais`."""
COMPOSICAO = (CFEM_DECLARADA, "cota_parte_icms", "cota_parte_fpm", "impostos_proprios")
"""As partes que não se repetem: o IPTU e o ISSQN já estão nos impostos próprios (RN-IND-14)."""
DEMAIS_RECEITAS = ("demais", "Demais receitas correntes")
DEMAIS_COM_REPASSES = ("demais", "Demais receitas correntes, com SUS e FUNDEB")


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


@dataclass(frozen=True)
class Recorte:
    """Os municípios de uma razão "soma ÷ soma" (RN-MOD-18) e como o resultado se identifica."""

    municipios: Mapping[str, str]
    territorio: Mapping[str, object]
    nome: str
    """Completa "Sem valor …", no aviso do ano com município faltando."""
    sufixo: str
    aviso: str | None = None
    """Vai em todas as observações: diz quem são os municípios quando o território não basta."""

    @property
    def total(self) -> int:
        return len(self.municipios)


RI: dict[str, object] = {"nivel_territorial": "RI", "municipio_id": None, "municipio_nome": None}
RI_CARAJAS = Recorte(MUNICIPIOS, RI, "da RI", "_ri")


def _grupo_da_ri(grupo: str, nome: str, aviso: str) -> Recorte:
    """RN-MOD-03: o nível `grupo`; os dois grupos ficam no mesmo indicador, e o campo `grupo` os separa."""
    territorio = {"nivel_territorial": "grupo", "municipio_id": None, "municipio_nome": None, "grupo": grupo}
    return Recorte(GRUPOS_DA_RI[grupo], territorio, nome, SUFIXO_GRUPOS_RI, aviso)


_QUATRO = "Parauapebas, Canaã dos Carajás, Marabá e Curionópolis"
GRUPOS = (
    _grupo_da_ri(MINERADORES_RI, "dos mineradores da RI", f"Mineradores da RI: {_QUATRO}"),
    _grupo_da_ri(
        NAO_MINERADORES_RI,
        "dos não mineradores da RI",
        f"Não mineradores da RI: os 8 municípios da RI fora {_QUATRO}",
    ),
)


def _municipais(
    linhas: Iterable[Linha], municipios: Mapping[str, str] = MUNICIPIOS
) -> dict[tuple[str, int], Linha]:
    """Município e ano → a linha dele; a repetida reprova a montagem."""
    saida: dict[tuple[str, int], Linha] = {}
    for x in linhas:
        if x["nivel_territorial"] != "município" or x["municipio_id"] not in municipios:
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
        aviso = AVISO_PARCIAIS if parciais else None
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


def _populacao_por_ano(
    tabelas: Tabelas, municipios: Mapping[str, str] = MUNICIPIOS
) -> dict[int, list[Linha]]:
    """RN-IND-12: a população de cada município no ano, pela estimativa ou, em 2022 e 2023, pelo Censo."""
    pessoas: dict[int, list[Linha]] = defaultdict(list)
    for indicador in (POPULACAO_ESTIMADA, POPULACAO_CENSITARIA):
        for (_, ano), x in _municipais(_linhas(tabelas, indicador, "pessoas"), municipios).items():
            pessoas[ano].append(x)
    return pessoas


def _ausente(
    conta: _Conta, partes: list[Linha], aviso: str, territorio: Mapping[str, object], **campos: object
) -> Observacao:
    """RN-TER-02, RN-MOD-11: o ano existe, sem valor e com o motivo."""
    vazia = _observacao(conta, Decimal(0), partes, (aviso,), **{**territorio, **campos})
    return vazia.model_copy(update={"valor": None, "natureza_valor": "ausente", "conferencia": None})


def _por_habitante(
    conta: _Conta,
    partes: list[Linha],
    populacao: list[Linha],
    recorte: Recorte,
    aviso: str | None = None,
    fator: Decimal = Decimal(1),
    **campos: object,
) -> Observacao:
    """RN-MOD-18: soma dos numeradores ÷ soma das populações dos mesmos municípios e do mesmo ano.

    Quem chama garante que `partes` está completa; o recorte diz de quem é a razão.
    """
    municipios = {x["municipio_id"] for x in partes}
    populacao = [x for x in populacao if x["municipio_id"] in municipios]
    faltam = municipios - {x["municipio_id"] for x in populacao}
    if faltam:
        nomes = ", ".join(sorted(recorte.municipios[c] for c in faltam))
        motivo = f"{AVISO_SEM_POPULACAO.rstrip('.')}: {nomes}"
        return _ausente(conta, [*partes, *populacao], _com(recorte, motivo), recorte.territorio, **campos)
    total = _soma(populacao)
    if total <= 0:
        motivo = _com(recorte, "População total inválida")
        return _ausente(conta, [*partes, *populacao], motivo, recorte.territorio, **campos)
    natureza = populacao[0]["aviso"] or f"Estimativa do IBGE para 1º de julho de {partes[0]['ano']}"
    return _observacao(
        conta,
        _soma(partes) * fator / total,
        [*partes, *populacao],
        (
            recorte.aviso,
            aviso,
            *(x["aviso"] for x in partes),
            f"População usada: {total:.0f} pessoas, soma dos {len(populacao)} municípios",
            natureza,
        ),
        **{**recorte.territorio, **campos},
    )


def _com(recorte: Recorte, aviso: str) -> str:
    """O aviso de um ano sem valor, precedido do que diz quem são os municípios."""
    return f"{recorte.aviso}. {aviso}" if recorte.aviso else aviso


def pib_per_capita_da_ri(tabelas: Tabelas, recorte: Recorte = RI_CARAJAS) -> list[Observacao]:
    """RN-IND-09 (exceção de 26/12/2026), RN-MOD-18: soma do PIB dos municípios ÷ soma da população deles.

    O recorte é o da RI ou o do grupo dos maiores mineradores (RN-TER-09).
    """
    pib: dict[int, list[Linha]] = defaultdict(list)
    for (_, ano), x in _municipais(_linhas(tabelas, PIB, "BRL mil nominal"), recorte.municipios).items():
        pib[ano].append(x)
    pessoas = _populacao_por_ano(tabelas, recorte.municipios)
    n = recorte.total
    conta = _Conta(
        PIB_PER_CAPITA + recorte.sufixo,
        UNIDADE,
        f"IBGE, PIB dos Municípios (soma dos {n} municípios) ÷ população do IBGE (soma dos {n})",
    )
    saida = []
    for ano, partes in sorted(pib.items()):
        populacao = pessoas.get(ano, [])
        faltam_pib = [
            nome
            for codigo, nome in recorte.municipios.items()
            if codigo not in {x["municipio_id"] for x in partes}
        ]
        if not faltam_pib:
            saida.append(_por_habitante(conta, partes, populacao, recorte, fator=MIL))
            continue
        faltam_pop = [
            nome
            for codigo, nome in recorte.municipios.items()
            if codigo not in {x["municipio_id"] for x in populacao}
        ]
        motivo = f"PIB indisponível para {', '.join(faltam_pib)}"
        if faltam_pop:
            motivo += f". {AVISO_SEM_POPULACAO.rstrip('.')}: {', '.join(faltam_pop)}"
        elif _soma(populacao) <= 0:
            motivo += ". População total inválida"
        saida.append(_ausente(conta, [*partes, *populacao], _com(recorte, motivo), recorte.territorio))
    return saida


def _do_pais(linhas: Iterable[Linha]) -> dict[int, Linha]:
    """RN-MOD-03: ano → a linha do Brasil; a repetida reprova a montagem."""
    saida: dict[int, Linha] = {}
    for x in linhas:
        if x["nivel_territorial"] != "pais" or x["territorio_id"] != BRASIL:
            continue
        if x["ano"] in saida:
            raise ValueError(f"{x['indicador']} do Brasil repetido em {x['ano']}")
        saida[x["ano"]] = x
    return saida


def pib_per_capita_do_brasil(tabelas: Tabelas) -> list[Observacao]:
    """RN-IND-09 (exceção de 28/12/2026), RN-MOD-18: PIB do Brasil ÷ população do Brasil no mesmo ano.

    A população é a da RN-IND-12, como nos municípios, na RI e no grupo dos maiores mineradores. O ano sem ela sai
    `ausente`. A conferência é informativa (RN-VPU-07, 28/12/2026): o ano em que a população diverge da soma dos
    municípios sai com a marca `divergente`, embora a trava não a publique como população. Um parcial da população
    anterior a 28/12/2026 não tem o Brasil, e o indicador não sai.
    """
    pessoas: dict[int, Linha] = {}
    for indicador in (POPULACAO_ESTIMADA, POPULACAO_CENSITARIA):
        do_indicador = _do_pais(_linhas(tabelas, indicador, "pessoas"))
        if repetidos := sorted(pessoas.keys() & do_indicador.keys()):
            raise ValueError(f"Duas populações do Brasil em {repetidos} (RN-MOD-13)")
        pessoas |= do_indicador
    if not pessoas:
        return []
    divergentes: dict[int, Linha] = {}
    if POPULACAO_BRASIL_DIVERGENTE in tabelas and tabelas[POPULACAO_BRASIL_DIVERGENTE].height:
        divergentes = _do_pais(_linhas(tabelas, POPULACAO_BRASIL_DIVERGENTE, "pessoas"))
    pessoas = divergentes | pessoas  # o total conferido prevalece
    conta = _Conta(
        PIB_PER_CAPITA_BRASIL, UNIDADE, "IBGE, PIB dos Municípios (Brasil) ÷ população do IBGE (Brasil)"
    )
    saida = []
    for ano, pib in sorted(_do_pais(_linhas(tabelas, PIB, "BRL mil nominal")).items()):
        populacao = pessoas.get(ano)
        if populacao is None:
            saida.append(_ausente(conta, [pib], AVISO_SEM_POPULACAO_BRASIL, _territorio(pib)))
            continue
        total = Decimal(str(populacao["valor"]))
        natureza = populacao["aviso"] or f"Estimativa do IBGE para 1º de julho de {ano}"
        saida.append(
            _observacao(
                conta,
                Decimal(str(pib["valor"])) * MIL / total,
                [pib, populacao],
                (f"População usada: {total:.0f} pessoas, total do Brasil", natureza, AVISO_CONTAS_NACIONAIS),
                **{**_territorio(pib), "conferencia": populacao["conferencia"] or "conferido"},
            )
        )
    return saida


def _contou_como_zero(zeros: list[Linha]) -> str | None:
    """RN-MOD-10 (exceção de 28/12/2026): quem entrou na soma sem linha na função."""
    if not zeros:
        return None
    nomes = ", ".join(sorted(str(x["municipio_nome"]) for x in zeros))
    return f"Sem despesa declarada nesta função, contados como zero (RN-MOD-10): {nomes}"


def _faltam(partes: list[Linha], do_ano: set[str], sem_linha: str, recorte: Recorte = RI_CARAJAS) -> str:
    """RN-TER-02, RN-MOD-10: quem falta, separando o município sem declaração do que não tem linha na categoria."""
    faltam = recorte.municipios.keys() - {str(x["municipio_id"]) for x in partes}
    motivos = (
        ("sem valor publicado no ano", faltam - do_ano),
        (sem_linha, faltam & do_ano),
    )
    quem = "; ".join(
        f"{motivo}: {', '.join(sorted(recorte.municipios[c] for c in codigos))}"
        for motivo, codigos in motivos
        if codigos
    )
    verbo = "Falta" if len(faltam) == 1 else "Faltam"
    return _com(
        recorte,
        f"Sem valor {recorte.nome}, que exige os {recorte.total} municípios (RN-TER-02). {verbo} {len(faltam)}, {quem}",
    )


def _funcoes_completas(linhas: list[Linha]) -> dict[tuple[int, str], Linha]:
    """RN-MOD-10 (exceção de 28/12/2026): o total de cada ano e município em que a soma das funções fecha com ele."""
    somas: dict[tuple[int, str], Decimal] = defaultdict(Decimal)
    totais: dict[tuple[int, str], Linha] = {}
    for x in linhas:
        chave = (x["ano"], str(x["municipio_id"]))
        if x["categoria"] == TOTAL:
            totais[chave] = x
        elif _e_funcao(x["categoria"]):
            somas[chave] += Decimal(str(x["valor"]))
    return {c: x for c, x in totais.items() if c in somas and somas[c] == Decimal(str(x["valor"]))}


def _e_funcao(categoria: str | None) -> bool:
    """Função de governo tem dois dígitos (`17`); a subfunção traz mais (`17.512`)."""
    return categoria is not None and len(categoria) == 2 and categoria.isdigit()


def por_habitante_da_ri(indicador: str, tabelas: Tabelas, recorte: Recorte = RI_CARAJAS) -> list[Observacao]:
    """RN-MOD-18, RN-IND-12: soma do valor dos municípios ÷ soma da população deles, por ano e categoria.

    O recorte é o da RI ou o do grupo dos maiores mineradores (RN-TER-09). O ano em que falta algum deles sai
    `ausente`, com o motivo (RN-TER-02). O município sem linha numa função conta como zero se tem a DCA do ano e a soma
    das suas funções fecha com o total; na subfunção, continua faltando (RN-MOD-10, exceção de 28/12/2026). O `aviso`
    diz quem contou como zero. Vale também quando nenhum deles tem a função e outro município da tabela a tem no ano
    (30/12/2026): o ano sai com zero, ou `ausente` se falta uma das condições.
    """
    por_categoria: dict[str | None, list[Linha]] = defaultdict(list)
    do_ano: dict[int, set[str]] = defaultdict(set)
    do_recorte: dict[int, list[Linha]] = defaultdict(list)
    todas = [x for x in _linhas(tabelas, indicador, "BRL nominal") if x["municipio_id"]]
    completas = _funcoes_completas(todas)
    for x in todas:
        por_categoria[x["categoria"]].append(x)
        do_ano[x["ano"]].add(str(x["municipio_id"]))
        if x["municipio_id"] in recorte.municipios:
            do_recorte[x["ano"]].append(x)
    pessoas = _populacao_por_ano(tabelas, recorte.municipios)
    n = recorte.total
    saida = []
    for categoria, linhas in sorted(por_categoria.items(), key=lambda item: item[0] or ""):
        anos: dict[int, list[Linha]] = defaultdict(list)
        for (_, ano), x in _municipais(linhas, recorte.municipios).items():
            anos[ano].append(x)
        exemplo = {x["ano"]: x for x in linhas}
        if _e_funcao(categoria):
            for ano in exemplo.keys() & do_recorte.keys():
                anos.setdefault(ano, [])
        for ano, partes in sorted(anos.items()):
            conta = _Conta(
                indicador + SUFIXO + recorte.sufixo,
                UNIDADE,
                f"{exemplo[ano]['fonte']} (soma dos {n} municípios) ÷ população do IBGE (soma dos {n})",
            )
            campos = {
                "categoria": categoria,
                "categoria_nome": (partes or [exemplo[ano]])[0]["categoria_nome"],
            }
            zeros = []
            if _e_funcao(categoria):
                faltam = recorte.municipios.keys() - {str(x["municipio_id"]) for x in partes}
                # O zero leva a proveniência e a conferência do total, que é a linha que o sustenta.
                zeros = [
                    completas[(ano, c)] | {"valor": Decimal(0), "aviso": None}
                    for c in sorted(faltam)
                    if (ano, c) in completas
                ]
            if len(partes) + len(zeros) == n:
                contou = _contou_como_zero(zeros)
                saida.append(
                    _por_habitante(conta, [*partes, *zeros], pessoas.get(ano, []), recorte, contou, **campos)
                )
            else:
                aviso = _faltam(partes, do_ano[ano], "com declaração, mas sem linha nesta categoria", recorte)
                saida.append(_ausente(conta, partes or do_recorte[ano], aviso, recorte.territorio, **campos))
    return saida


def por_habitante_dos_grupos_da_ri(indicador: str, tabelas: Tabelas) -> list[Observacao]:
    """RN-MOD-18 (28/12/2026): a conta da RI para os 4 mineradores dela e para os outros 8, cada um com o seu `grupo`.

    Ano sem algum município do grupo sai `ausente` (RN-TER-02). A função sem linha segue a RI (RN-MOD-10), para as três
    linhas serem comparáveis.
    """
    return [
        o if o.valor is None else o.model_copy(update={"municipios_na_media": recorte.total})
        for recorte in GRUPOS
        for o in por_habitante_da_ri(indicador, tabelas, recorte)
    ]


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


@dataclass(frozen=True)
class _ParteDaReceita:
    """Uma categoria da composição, com o valor de cada município e ano."""

    categoria: str
    nome: str
    linhas: dict[tuple[str, int], Linha]


def _partes_da_receita(
    tabelas: Tabelas, municipios: Mapping[str, str] = MUNICIPIOS
) -> tuple[dict[tuple[str, int], Linha], list[_ParteDaReceita]]:
    """RN-ENT-12, RN-IND-14, RN-CFE-24: a receita corrente bruta e cada parte dela, com o que sobra (`demais`).

    `demais` só sai com todas as partes da composição no ano, a CFEM declarada até dezembro e um resto que não seja
    negativo. As partes vêm de declarações diferentes (MSC e DCA) e podem não caber no total. Com um parcial sem SUS e
    FUNDEB (28/12/2026), eles não saem, e o nome de `demais` diz que os inclui.
    """
    separados = REPASSES.keys() <= tabelas.keys()
    definicoes = ITENS_DA_RECEITA | (REPASSES if separados else {})
    composicao = (*COMPOSICAO, *(REPASSES if separados else ()))
    demais, nome_demais = DEMAIS_RECEITAS if separados else DEMAIS_COM_REPASSES
    receita = _municipais(_linhas(tabelas, RECEITA, "BRL nominal"), municipios)
    itens = {i: _municipais(_linhas(tabelas, i, "BRL nominal"), municipios) for i in definicoes}
    saida = [_ParteDaReceita(categoria, nome, itens[i]) for i, (categoria, nome) in definicoes.items()]
    resto: dict[tuple[str, int], Linha] = {}
    for chave, total in receita.items():
        partes = [itens[i][chave] for i in composicao if chave in itens[i]]
        sobra = Decimal(str(total["valor"])) - _soma(partes)
        if len(partes) != len(composicao) or _parciais(partes) or sobra < 0:
            continue
        provisorio = any(x["estado_validacao"] != "validado" for x in partes)
        resto[chave] = total | {
            "valor": sobra,
            "conferencia": _conferencia([total, *partes]),
            "estado_validacao": "provisório" if provisorio else total["estado_validacao"],
        }
    return receita, [*saida, _ParteDaReceita(demais, nome_demais, resto)]


FONTE_RECEITA = "SICONFI: item ÷ receita corrente bruta (DCA, Anexo I-C)"


def itens_da_receita(tabelas: Tabelas) -> list[Observacao]:
    """RN-IND-14, RN-MOD-18: o peso de cada parte na receita corrente bruta de cada município e da RI."""
    receita, partes = _partes_da_receita(tabelas)
    conta = _Conta(PERCENTUAL_RECEITA, "%", FONTE_RECEITA)
    return [
        o
        for p in partes
        for o in _razoes(conta, p.linhas, receita, categoria=p.categoria, categoria_nome=p.nome)
    ]


def itens_da_receita_do_grupo(tabelas: Tabelas, recorte: Recorte) -> list[Observacao]:
    """RN-IND-14, RN-MOD-18: a mesma conta da RI (soma ÷ soma) para um grupo de municípios, sem a linha de cada um.

    O ano em que falta a parte ou a receita de algum deles sai `ausente`, com o nome no `aviso` (RN-TER-02, RN-MOD-10).
    A parte que nenhum deles tem no ano não sai, como a CFEM declarada e `demais` antes de 2019 (RN-CFE-24).
    """
    receita, partes = _partes_da_receita(tabelas, recorte.municipios)
    com_receita: dict[int, set[str]] = defaultdict(set)
    for codigo, ano in receita:
        com_receita[ano].add(codigo)
    n = recorte.total
    conta = _Conta(PERCENTUAL_RECEITA + recorte.sufixo, "%", f"{FONTE_RECEITA}, soma dos {n} municípios")
    saida = []
    for p in partes:
        anos: dict[int, list[tuple[Linha, Linha]]] = defaultdict(list)
        for chave, x in sorted(p.linhas.items(), key=lambda item: item[0]):
            if chave in receita and receita[chave]["valor"] > 0:
                anos[chave[1]].append((x, receita[chave]))
        for ano, pares in sorted(anos.items()):
            cima, baixo = [c for c, _ in pares], [b for _, b in pares]
            campos: dict[str, object] = {
                "categoria": p.categoria,
                "categoria_nome": p.nome,
                # A coleta só conhece a data de entrega dos membros da RI: a de um não vale pelo grupo.
                "edicao_fonte": None,
            }
            if len(pares) != n:
                motivo = "com receita corrente declarada, mas sem o que esta parte exige"
                aviso = _faltam(cima, com_receita[ano], motivo, recorte)
                saida.append(_ausente(conta, [*cima, *baixo], aviso, recorte.territorio, **campos))
                continue
            parciais = _parciais(cima)
            avisos = (recorte.aviso, AVISO_PARCIAIS if parciais else None)
            campos |= {**recorte.territorio, **parciais, "municipios_na_media": n}
            saida.append(
                _observacao(conta, _soma(cima) / _soma(baixo) * 100, [*cima, *baixo], avisos, **campos)
            )
    return saida


def cfem_da_dca_na_receita(tabelas: Tabelas) -> list[Observacao]:
    """RN-CFE-24 (28/12/2026): o peso, de 2013 a 2018, da CFEM declarada na DCA, fora da composição da receita.

    É um indicador à parte de `percentual_na_receita_corrente`, cuja CFEM vem da MSC; o `aviso` diz isso.
    """
    conta = _Conta(
        PERCENTUAL_CFEM_DCA, "%", "SICONFI, DCA Anexo I-C: CFEM declarada ÷ receita corrente bruta"
    )
    cfem, receita = (_municipais(_linhas(tabelas, i, "BRL nominal")) for i in (CFEM_DCA, RECEITA))
    return _razoes(conta, {k: x | {"aviso": AVISO_CFEM_DCA} for k, x in cfem.items()}, receita)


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
        if categoria == TOTAL:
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
