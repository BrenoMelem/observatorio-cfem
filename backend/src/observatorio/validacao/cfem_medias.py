"""Média da CFEM arrecadada por município do Pará e do Brasil (RN-CFE-27, D3 de 23/12/2026).

Dois indicadores, no nível `estado` (território 15) e `pais` (território 1), com quatro categorias cada:

- `cfem_arrecadada_media`: a média do ano. No ano em aberto, só os meses fechados desde janeiro (RN-CFE-06), como
  provisória, com o último mês em `mes_referencia`.
- `cfem_arrecadada_media_acumulada`: a média da soma de janeiro até o mês do campo `mes`, para comparar o mesmo
  período entre os anos.

O denominador é o número de municípios com registro no período ou o total de municípios, com ou sem Parauapebas e
Canaã dos Carajás. Confere-se o numerador do ano fechado com a tabela da ANM por estado (RN-CFE-12, 1%): no
Brasil, em modo trava; no Pará, em modo informativo (RN-VPU-07). O ano em aberto não tem referência e sai com
`conferencia` = `sem referência`.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal

from observatorio.modelo.lote import AcumuladoNacional, Lote, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS_FOCO
from observatorio.validacao.cfem import ReferenciaNacional, calendario
from observatorio.validacao.cfem_estimada import BASE, TERRITORIOS, ReferenciaEstadual, conferir_base

INDICADOR = "cfem_arrecadada_media"
INDICADOR_ACUMULADA = "cfem_arrecadada_media_acumulada"
INDICADORES = (INDICADOR, INDICADOR_ACUMULADA)
TOTAL_DE_MUNICIPIOS = {"15": 144, "1": 5570}
"""RN-CFE-27: total de municípios do Pará e do Brasil, fixo, como na `obcefem_api`."""
CATEGORIAS = {
    "com_registro": ("Municípios com registro no período", False),
    "com_registro_sem_foco": (
        "Municípios com registro no período, sem Parauapebas e Canaã dos Carajás",
        True,
    ),
    "todos": ("Todos os municípios", False),
    "todos_sem_foco": ("Todos os municípios, sem Parauapebas e Canaã dos Carajás", True),
}
"""Categoria → (nome, se exclui Parauapebas e Canaã)."""
VERSAO = "1.0.0"


def denominador(categoria: str, acumulado: AcumuladoNacional) -> int:
    """RN-CFE-27: municípios com registro ou todos; sem os dois municípios em foco, o total cai em 2."""
    if categoria.startswith("com_registro"):
        return acumulado.municipios
    return TOTAL_DE_MUNICIPIOS[acumulado.territorio_id] - (len(MUNICIPIOS_FOCO) if acumulado.sem_foco else 0)


def _observacoes(
    lote: Lote, acumulado: AcumuladoNacional, conferencia: str, aberto: bool, anual: bool
) -> list[Observacao]:
    nivel, territorio = TERRITORIOS[acumulado.territorio_id]
    saida = []
    for categoria, (nome, sem_foco) in CATEGORIAS.items():
        if sem_foco != acumulado.sem_foco:
            continue
        municipios = denominador(categoria, acumulado)
        if not municipios:
            continue
        media = (acumulado.total / municipios).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        saida.append(
            Observacao.model_validate(
                {
                    "indicador": INDICADOR if anual else INDICADOR_ACUMULADA,
                    "municipio_id": None,
                    "municipio_nome": None,
                    "nivel_territorial": nivel,
                    "territorio_id": acumulado.territorio_id,
                    "territorio_nome": territorio,
                    "ano": acumulado.ano,
                    "mes": None if anual else acumulado.mes,
                    "mes_referencia": acumulado.mes if anual and aberto else None,
                    "valor": media,
                    "unidade": "BRL nominal",
                    "natureza_valor": "zero real" if media == 0 else "informado",
                    "estado_validacao": "provisório" if aberto else "validado",
                    "fonte": f"Média calculada pelo observatório a partir de {BASE}",
                    "edicao_fonte": lote.sha256,
                    "atualizado_em": lote.coletado_em,
                    "versao_tratamento": VERSAO,
                    "categoria": categoria,
                    "categoria_nome": nome,
                    "municipios_na_media": municipios,
                    "conferencia": conferencia,
                    "aviso": f"Ano em aberto: média da soma de janeiro ao mês {acumulado.mes}."
                    if anual and aberto
                    else None,
                }
            )
        )
    return saida


def acrescentar(
    resultado: Resultado,
    lote: Lote,
    referencias_nacionais: Sequence[ReferenciaNacional],
    referencias_estaduais: Sequence[ReferenciaEstadual],
) -> Resultado:
    """RN-CFE-27, RN-CFE-06, RN-VPU-07: junta as médias ao resultado aprovado da arrecadação e as relata."""
    if not resultado.aprovado:
        return resultado
    referencias: dict[tuple[str, int], ReferenciaNacional | ReferenciaEstadual] = {
        ("1", r.ano): r for r in referencias_nacionais
    }
    referencias.update({("15", r.ano): r for r in referencias_estaduais if r.uf == "PA"})
    anos = sorted(int(a) for a in lote.totais_nacionais)
    meses = calendario(lote.registros_mensais, anos)
    grupos: dict[tuple[str, int], dict[tuple[bool, int], AcumuladoNacional]] = defaultdict(dict)
    for item in lote.acumulados:
        grupos[(item.territorio_id, item.ano)][(item.sem_foco, item.mes)] = item

    observacoes: list[Observacao] = []
    bases: list[dict[str, object]] = []
    fora: list[str] = []
    for (territorio, ano), acumulados in sorted(grupos.items()):
        nome = TERRITORIOS[territorio][1]
        if faltam := meses.meses_ausentes.get(str(ano)):
            fora.append(f"{nome} {ano}: meses ausentes no arquivo nacional: {faltam}")
            continue
        aberto = meses.ano_aberto and ano == meses.ultimo_ano
        ultimo = 0
        while ultimo < 12 and meses.volume_suficiente(ano, ultimo + 1):
            ultimo += 1
        if not ultimo or (False, ultimo) not in acumulados:
            fora.append(f"{nome} {ano}: nenhum mês fechado (RN-CFE-06)")
            continue
        inteiro = acumulados[(False, ultimo)]
        if aberto:
            conferencia = "sem referência"
            detalhe: dict[str, object] = {
                "motivo": "ano em aberto: a tabela anual da ANM não serve de referência"
            }
        else:
            detalhe = conferir_base(inteiro.total, referencias.get((territorio, ano)))
            conferencia = str(detalhe["conferencia"])
        bases.append(
            {
                "ano": ano,
                "territorio_id": territorio,
                "modo": "trava" if territorio == "1" else "informativa",
                "ultimo_mes": ultimo,
                "numerador": str(inteiro.total),
                "municipios_com_registro": inteiro.municipios,
                "municipios_no_total": TOTAL_DE_MUNICIPIOS[territorio],
                **detalhe,
                "conferencia": conferencia,
            }
        )
        if territorio == "1" and not aberto and conferencia != "conferido":
            fora.append(f"{nome} {ano}: {detalhe['motivo']} (modo trava, RN-CFE-12)")
            continue
        for (_, mes), acumulado in sorted(acumulados.items()):
            if mes > ultimo:
                continue
            observacoes.extend(_observacoes(lote, acumulado, conferencia, aberto, anual=False))
            if mes == ultimo:
                observacoes.extend(_observacoes(lote, acumulado, conferencia, aberto, anual=True))
    relatorio: dict[str, object] = {
        "observacoes": len(observacoes),
        "provisorias": sum(o.estado_validacao == "provisório" for o in observacoes),
        "bases": bases,
        "fora_da_publicacao": fora,
        "sem_municipio_identificado": lote.sem_municipio,
    }
    return replace(
        resultado,
        observacoes=resultado.observacoes + tuple(observacoes),
        relatorio={**resultado.relatorio, "cfem_medias": relatorio},
    )
