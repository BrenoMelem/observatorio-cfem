"""Conferência da população por trava, com tolerância zero, e relatório do lote (RN-VPU-07, RN-VPU-02, RN-VPU-06).

A população estimada está no modo trava da RN-VPU-07: só sai o ano da estimativa em que os 12 municípios são iguais aos da
tabela oficial do IBGE (DOU ou TCU). O ano sem tabela capturada, incompleto ou divergente fica fora, com o motivo em
`anos_fora`; se ele já estava publicado, a publicação para (RN-VPU-02) em vez de o ano sumir.

Os denominadores de 2022 e 2023 (RN-IND-12) são conferidos com a população implícita na base oficial do PIB
(PIB ÷ PIB per capita, arredondada à pessoa): é o que prova que são os que o IBGE usou.

O total do Brasil (nível `pais`), denominador do PIB per capita do Brasil, é conferido à parte, ano a ano, e nunca tira um
ano dos municípios: a estimativa, com a soma de todos os municípios da mesma tabela oficial, em tolerância zero; 2022
e 2023, com a população do Brasil implícita na base do PIB, na margem do arredondamento do PIB per capita ao centavo.
O total que diverge não sai como população, mas vai para `conferencia.brasil.divergentes`: o PIB per capita do Brasil, de
conferência informativa, o usa com a marca.
"""

from collections import defaultdict
from decimal import Decimal

from observatorio.fontes import populacao_ibge
from observatorio.modelo.lote import LotePopulacao, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.referencia_populacao import ReferenciaPopulacao

FAIXA = (Decimal(1), Decimal(5_000_000))
"""RN-VPU-02: faixa plausível da população de um município, a do laboratório."""


DIVERGE = "diverge da soma dos municípios"


def resumo_edicao(lote: LotePopulacao, sha256_referencias: str) -> dict[str, object]:
    """RN-TMP-02: o que muda quando há edição nova na fonte ou na referência."""
    return {
        "periodos": lote.periodos,
        "arquivos_sha256": lote.arquivos,
        "referencias_sha256": sha256_referencias,
        "versao_tratamento": populacao_ibge.VERSAO_TRATAMENTO,
    }


def _motivo(pontos: list[Observacao], referencia: dict[str, int] | None, esperados: set[str]) -> str:
    """Por que o ano fica fora; texto vazio se todos os municípios conferem."""
    valores = {o.municipio_id or "": o.valor for o in pontos}
    if len(valores) != len(pontos):
        return "ano com município repetido (RN-FNT-19)"
    if set(valores) != esperados or any(v is None for v in valores.values()):
        return f"ano sem valor para algum dos {len(esperados)} municípios (RN-MOD-10)"
    if fora := sorted(c for c, v in valores.items() if v is None or not FAIXA[0] <= v <= FAIXA[1]):
        return f"população fora da faixa plausível em {fora} (RN-VPU-02)"
    if referencia is None or set(referencia) != esperados:
        return "sem tabela oficial do IBGE capturada para o ano (RN-VPU-07)"
    if divergentes := {c: (int(v or 0), referencia[c]) for c, v in valores.items() if v != referencia[c]}:
        lista = "; ".join(f"{c}: {lido} ≠ {oficial}" for c, (lido, oficial) in sorted(divergentes.items()))
        return f"diverge da tabela oficial do IBGE (RN-VPU-07): {lista}"
    return ""


def _motivo_brasil(o: Observacao, referencias: ReferenciaPopulacao) -> str:
    """RN-VPU-07: por que o total do Brasil do ano fica fora; texto vazio se confere."""
    if o.valor is None:
        return "ano sem valor para o Brasil (RN-MOD-10)"
    if o.indicador == populacao_ibge.INDICADOR_CENSITARIA + populacao_ibge.SUFIXO_BRASIL:
        implicita = referencias.denominadores.brasil.get(str(o.ano))
        oficial, margem = (implicita.pessoas, implicita.margem) if implicita else (None, 0)
    else:
        tabela = referencias.estimativas.get(str(o.ano))
        oficial, margem = tabela.brasil if tabela else None, 0
    if oficial is None:
        return "sem total do Brasil capturado para o ano (RN-VPU-07)"
    if abs(Decimal(str(o.valor)) - oficial) > margem:
        return f"{DIVERGE} (RN-VPU-07): {o.valor:.0f} ≠ {oficial}"
    return ""


def _divergentes(brasil: tuple[Observacao, ...], motivos: dict[tuple[str, int], str]) -> list[object]:
    """RN-VPU-07 (28/12/2026): os totais do Brasil com valor que não batem com a referência, para o PIB per capita."""
    return [
        o.model_copy(
            update={
                "estado_validacao": "validado",
                "conferencia": "divergente",
                "aviso": ". ".join(a.rstrip(".") for a in (o.aviso, f"População do Brasil: {motivo}") if a),
            }
        ).model_dump(mode="json")
        for o in brasil
        if (motivo := motivos[(o.indicador, o.ano)]).startswith(DIVERGE)
    ]


def _resumo_brasil(brasil: tuple[Observacao, ...], motivos: dict[tuple[str, int], str]) -> dict[str, object]:
    """RN-VPU-06: os anos do Brasil conferidos e os que ficaram fora, separados dos anos dos municípios."""
    conferidos: dict[str, list[int]] = {indicador: [] for indicador, _ in motivos}
    fora: dict[str, dict[str, str]] = {indicador: {} for indicador, _ in motivos}
    for (indicador, ano), motivo in sorted(motivos.items()):
        if motivo:
            fora[indicador][str(ano)] = motivo
        else:
            conferidos[indicador].append(ano)
    return {
        "anos_conferidos": conferidos,
        "anos_fora": fora,
        "divergentes": _divergentes(brasil, motivos),
    }


def validar(lote: LotePopulacao, referencias: ReferenciaPopulacao) -> Resultado:
    """RN-VPU-06: separa os anos que conferem dos que ficam fora; os dois denominadores têm de conferir.

    Os municípios são os da referência: os 12 da RI ou os do grupo dos maiores mineradores (RN-TER-09).
    """
    esperados = referencias.esperados()
    oficiais = {ano: tabela.valores for ano, tabela in referencias.estimativas.items()}
    implicitas = {
        ano: {codigo: razao.populacao() for codigo, razao in valores.items()}
        for ano, valores in referencias.denominadores.valores.items()
        if set(valores) == esperados
    }
    publicaveis: list[Observacao] = []
    conferidos: dict[str, list[int]] = {}
    fora: dict[str, dict[str, str]] = {}
    for indicador, grupo, referencia in (
        (populacao_ibge.INDICADOR_ESTIMADA, lote.estimadas, oficiais),
        (populacao_ibge.INDICADOR_CENSITARIA, lote.censitarias, implicitas),
    ):
        por_ano: dict[int, list[Observacao]] = defaultdict(list)
        for o in grupo:
            por_ano[o.ano].append(o)
        motivos = {ano: _motivo(p, referencia.get(str(ano)), esperados) for ano, p in sorted(por_ano.items())}
        if indicador == populacao_ibge.INDICADOR_CENSITARIA:
            for ano, fonte in populacao_ibge.FONTES_CENSITARIA.items():
                if not por_ano.get(ano):
                    motivos[ano] = f"denominador de {ano} ausente (RN-IND-12)"
                elif any(o.fonte != fonte for o in por_ano[ano]):
                    motivos[ano] = f"fonte do denominador de {ano} diferente de {fonte} (RN-IND-12)"
        conferidos[indicador] = [ano for ano, motivo in motivos.items() if not motivo]
        fora[indicador] = {str(ano): motivo for ano, motivo in motivos.items() if motivo}
        for ano in conferidos[indicador]:
            publicaveis.extend(o.model_copy(update={"estado_validacao": "validado"}) for o in por_ano[ano])
    motivos_brasil = {(o.indicador, o.ano): _motivo_brasil(o, referencias) for o in lote.brasil}
    publicaveis.extend(
        o.model_copy(update={"estado_validacao": "validado"})
        for o in lote.brasil
        if not motivos_brasil[(o.indicador, o.ano)]
    )
    erros = [f"{indicador}: nenhum ano conferido (RN-VPU-07)" for indicador, a in conferidos.items() if not a]
    censitaria = populacao_ibge.INDICADOR_CENSITARIA
    for ano in sorted(set(populacao_ibge.FONTES_CENSITARIA) - set(conferidos[censitaria])):
        erros.append(f"{censitaria} {ano}: {fora[censitaria][str(ano)]}")
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros else "aprovado",
        "fonte": "IBGE SIDRA 6579, Censo 2022 (1ª apuração) e relação enviada ao TCU em 2023",
        "referencia_externa": {
            "estimativas": {
                a: {"url": t.url, "sha256": t.sha256} for a, t in referencias.estimativas.items()
            },
            "denominadores": {
                "url": referencias.denominadores.url,
                "sha256": referencias.denominadores.sha256,
            },
        },
        "arquivo_url": lote.origem,
        "coletado_em": lote.coletado_em,
        "filtros": lote.filtros,
        "linhas_lidas": len(lote.estimadas) + len(lote.censitarias) + len(lote.brasil),
        "linhas_publicaveis": len(publicaveis),
        "conferencia": {"anos_conferidos": conferidos, "anos_fora": fora}
        | ({"brasil": _resumo_brasil(lote.brasil, motivos_brasil)} if motivos_brasil else {}),
        "tolerancia": "0 pessoas",
        "erros": erros,
    }
    return Resultado(not erros, tuple(publicaveis), tuple(erros), relatorio)
