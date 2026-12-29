"""Médias por município da RI, do Pará e do Brasil: CFEM arrecadada e cota municipal estimada (RN-CFE-27).

Três medidas, cada uma anual e acumulada de janeiro até o mês (`_acumulada`, para comparar o mesmo período):

- `cfem_arrecadada_media`: a CFEM arrecadada (D3 de 23/12/2026).
- `cfem_cota_municipal_media`: a cota do município produtor pela lei do ano (RN-CFE-25), derivada da mesma soma.
- `cfem_cota_municipal_regra_atual_media`: a mesma cota com a Lei 13.540/2017 em todos os anos (RN-CFE-26).

No ano em aberto entram só os meses fechados desde janeiro (RN-CFE-06), como provisória, com o último mês em
`mes_referencia`. O denominador é o número de municípios com registro no período ou o total de municípios, com ou
sem Parauapebas e Canaã dos Carajás.

No Pará e no Brasil, a tabela anual da ANM confere o numerador de janeiro a dezembro com foco (RN-CFE-12, 1%):
no Brasil, em modo trava; no Pará, em modo informativo (RN-VPU-07). Os outros recortes saem sem referência própria.
Na RI, cada numerador é comparado à CFEM arrecadada publicada dos mesmos municípios e meses (25/12/2026).
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal

from observatorio.modelo.lote import AcumuladoNacional, Lote, Resultado
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MUNICIPIOS, MUNICIPIOS_FOCO
from observatorio.validacao.cfem import ReferenciaNacional, calendario
from observatorio.validacao.cfem_estimada import (
    BASE,
    INDICADOR_REGRA_ATUAL,
    TERRITORIOS,
    ReferenciaEstadual,
    conferir_base,
    fonte,
    regra,
)
from observatorio.validacao.cfem_estimada import (
    INDICADOR as ESTIMADA,
)

INDICADOR = "cfem_arrecadada_media"
INDICADOR_ACUMULADA = "cfem_arrecadada_media_acumulada"
MEDIDAS: dict[str, str | None] = {
    INDICADOR: None,
    "cfem_cota_municipal_media": ESTIMADA,
    "cfem_cota_municipal_regra_atual_media": INDICADOR_REGRA_ATUAL,
}
"""Indicador da média → a estimativa de onde sai o percentual da cota municipal; nulo na própria arrecadação."""
INDICADORES = tuple(nome + sufixo for nome in MEDIDAS for sufixo in ("", "_acumulada"))
RI = "RI"
TOTAL_DE_MUNICIPIOS = {RI: len(MUNICIPIOS), "15": 144, "1": 5570}
"""RN-CFE-27: total de municípios da RI, do Pará e do Brasil, fixo, como na `obcefem_api`."""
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


def _numerador(acumulado: AcumuladoNacional, estimativa: str | None) -> Decimal:
    if estimativa is None:
        return acumulado.total
    fracao = next(f for c, _, f in regra(acumulado.ano, estimativa).parcelas if c == "municipio")
    return acumulado.total * fracao


def _observacoes(
    lote: Lote, acumulado: AcumuladoNacional, conferencia: str, aberto: bool, anual: bool
) -> list[Observacao]:
    da_ri = acumulado.territorio_id == RI
    nivel, territorio = (RI, None) if da_ri else TERRITORIOS[acumulado.territorio_id]
    saida = []
    for categoria, (nome, sem_foco) in CATEGORIAS.items():
        if sem_foco != acumulado.sem_foco:
            continue
        municipios = denominador(categoria, acumulado)
        if not municipios:
            continue
        for medida, estimativa in MEDIDAS.items():
            origem = (
                f"Média da cota municipal: {fonte(estimativa, acumulado.ano)}"
                if estimativa is not None
                else f"Média calculada pelo observatório a partir de {BASE}"
            )
            exata = _numerador(acumulado, estimativa) / municipios
            media = exata.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            saida.append(
                Observacao.model_validate(
                    {
                        "indicador": medida if anual else f"{medida}_acumulada",
                        "municipio_id": None,
                        "municipio_nome": None,
                        "nivel_territorial": nivel,
                        "territorio_id": None if da_ri else acumulado.territorio_id,
                        "territorio_nome": territorio,
                        "ano": acumulado.ano,
                        "mes": None if anual else acumulado.mes,
                        "mes_referencia": acumulado.mes if anual and aberto else None,
                        "valor": media,
                        "unidade": "BRL nominal",
                        "natureza_valor": natureza_calculada(exata, media),
                        "estado_validacao": "provisório" if aberto else "validado",
                        "fonte": origem,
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


def _linhas_da_ri(observacoes: Iterable[Observacao]) -> dict[tuple[str, int, int], Decimal]:
    return {
        (o.municipio_id, o.ano, o.mes): Decimal(str(o.valor))
        for o in observacoes
        if o.indicador == "cfem_arrecadada"
        and o.municipio_id in MUNICIPIOS
        and o.municipio_id is not None
        and o.mes is not None
        and o.valor is not None
    }


def _conferir_ri(
    acumulado: AcumuladoNacional,
    coletadas: dict[tuple[str, int, int], Decimal],
    publicadas: dict[tuple[str, int, int], Decimal],
    exatas: dict[tuple[str, int, int], Decimal],
) -> dict[str, object]:
    """RN-CFE-27: verifica cobertura e valores por município/mês antes de comparar as somas."""
    recorte = {
        chave: valor
        for chave, valor in coletadas.items()
        if chave[1] == acumulado.ano
        and chave[2] <= acumulado.mes
        and not (acumulado.sem_foco and chave[0] in MUNICIPIOS_FOCO)
    }
    referencia = {chave: publicadas[chave] for chave in recorte if chave in publicadas}
    faltam = [
        chave for chave, valor in recorte.items() if exatas.get(chave, valor) != 0 and chave not in referencia
    ]
    divergem = [chave for chave, valor in referencia.items() if valor != recorte[chave]]
    total_exato = sum((exatas.get(chave, valor) for chave, valor in referencia.items()), Decimal(0))
    confere = bool(referencia) and not faltam and not divergem and total_exato == acumulado.total
    return {
        "conferencia": "conferido" if confere else "sem referência",
        "publicado": str(sum(referencia.values(), Decimal(0))),
        "base_exata_publicada": str(total_exato),
        "municipios_mes_sem_publicacao": sorted(f"{c}:{a}:{m}" for c, a, m in faltam),
        "municipios_mes_com_valor_diferente": sorted(f"{c}:{a}:{m}" for c, a, m in divergem),
        "motivo": "mesmos meses, municípios e valores da CFEM arrecadada publicada"
        if confere
        else "sem publicação da CFEM arrecadada comparável para todo o recorte",
    }


def _relatar_recorte(acumulado: AcumuladoNacional, detalhe: dict[str, object]) -> dict[str, object]:
    return {
        "ano": acumulado.ano,
        "territorio_id": acumulado.territorio_id,
        "sem_foco": acumulado.sem_foco,
        "meses": list(range(1, acumulado.mes + 1)),
        "numeradores": {i: str(_numerador(acumulado, estimativa)) for i, estimativa in MEDIDAS.items()},
        "denominadores": {
            categoria: denominador(categoria, acumulado)
            for categoria, (_, sem_foco) in CATEGORIAS.items()
            if sem_foco == acumulado.sem_foco
        },
        "municipios_novos_no_mes": list(acumulado.municipios_novos),
        "origem": BASE,
        **detalhe,
    }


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

    coletadas = _linhas_da_ri(lote.observacoes)
    publicadas = _linhas_da_ri(resultado.observacoes)
    observacoes: list[Observacao] = []
    bases: list[dict[str, object]] = []
    recortes: list[dict[str, object]] = []
    fora: list[str] = []
    for (territorio, ano), acumulados in sorted(grupos.items()):
        nome = "RI Carajás" if territorio == RI else TERRITORIOS[territorio][1]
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
        if territorio == RI:
            base = _conferir_ri(inteiro, coletadas, publicadas, lote.totais_municipais_exatos)
        elif aberto:
            base = {
                "conferencia": "sem referência",
                "motivo": "ano em aberto: a tabela anual da ANM não serve de referência",
            }
        else:
            base = conferir_base(inteiro.total, referencias.get((territorio, ano)))
        bases.append(
            {
                "ano": ano,
                "territorio_id": territorio,
                "modo": {"1": "trava", "15": "informativa"}.get(territorio, "herdada"),
                "ultimo_mes": ultimo,
                "numerador": str(inteiro.total),
                "municipios_com_registro": inteiro.municipios,
                "municipios_no_total": TOTAL_DE_MUNICIPIOS[territorio],
                **base,
            }
        )
        bloqueado = territorio == "1" and not aberto and base["conferencia"] != "conferido"
        if bloqueado:
            fora.append(f"{nome} {ano}: {base['motivo']} (modo trava, RN-CFE-12)")
        for (sem_foco, mes), acumulado in sorted(acumulados.items()):
            if mes > ultimo:
                continue
            if not sem_foco and mes == ultimo:
                detalhe = base
            elif territorio == RI:
                detalhe = _conferir_ri(acumulado, coletadas, publicadas, lote.totais_municipais_exatos)
            else:
                detalhe = {
                    "conferencia": "sem referência",
                    "motivo": "a tabela anual da ANM não cobre este período ou universo",
                }
            recortes.append(_relatar_recorte(acumulado, detalhe) | {"publicado_no_pacote": not bloqueado})
            if bloqueado:
                continue
            conferencia = str(detalhe["conferencia"])
            observacoes.extend(_observacoes(lote, acumulado, conferencia, aberto, anual=False))
            if mes == ultimo:
                observacoes.extend(_observacoes(lote, acumulado, conferencia, aberto, anual=True))
    relatorio: dict[str, object] = {
        "observacoes": len(observacoes),
        "provisorias": sum(o.estado_validacao == "provisório" for o in observacoes),
        "bases": bases,
        "recortes": recortes,
        "fora_da_publicacao": fora,
        "sem_municipio_identificado": lote.sem_municipio,
    }
    return replace(
        resultado,
        observacoes=resultado.observacoes + tuple(observacoes),
        relatorio={**resultado.relatorio, "cfem_medias": relatorio},
    )
