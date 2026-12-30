"""Médias por município da RI, do Pará, do Brasil e dos mineradores do Pará: CFEM arrecadada e cota (RN-CFE-27).

Três medidas, cada uma anual e acumulada de janeiro até o mês (`_acumulada`, para comparar o mesmo período):

- `cfem_arrecadada_media`: a CFEM arrecadada (D3 de 23/12/2026).
- `cfem_cota_municipal_media`: a cota do município produtor pela lei do ano (RN-CFE-25), derivada da mesma soma.
- `cfem_cota_municipal_regra_atual_media`: a mesma cota com a Lei 13.540/2017 em todos os anos (RN-CFE-26).

No ano em aberto entram só os meses fechados desde janeiro (RN-CFE-06), como provisória, com o último mês em
`mes_referencia`. O denominador é o número de municípios com registro no período ou o total de municípios, com ou
sem Parauapebas e Canaã dos Carajás.

Dois recortes a mais (RN-CFE-27: a média usa os mesmos filtros de período e de substância que o valor comparado):

- `_periodo`: a média de vários anos somados. O denominador é o número de municípios distintos com registro no período,
  por isso ela não é a soma nem a média das anuais. `ano` é o último ano, e o primeiro vem na categoria, por exemplo
  `com_registro.2015`. Só sai se todos os anos do período puderem ser publicados.
- `cfem_arrecadada_media_substancia`: a média anual de cada substância que algum dos 12 municípios tem (RN-CFE-28), com
  a substância na categoria, por exemplo `com_registro.FERRO`. Nenhuma tabela da ANM por substância foi capturada: sai com
  `conferencia` = `sem referência`, só nos anos em que a média do total sai.

No Pará e no Brasil, a tabela anual da ANM confere o numerador de janeiro a dezembro com foco (RN-CFE-12, 1%).
No Brasil, a conferência é em modo trava. No Pará, é em modo informativo (RN-VPU-07). Os outros recortes saem
sem referência própria. Na RI, cada numerador é comparado à CFEM arrecadada publicada dos mesmos municípios
e meses (decisão de 25/12/2026).

As três medidas saem também para os mineradores do Pará (RN-TER-09): os 8 municípios de uma lista fixa, sem Parauapebas
e Canaã dos Carajás, em indicadores próprios, com o sufixo `_maiores_mineradores_para`, desde 2013. O nível é `grupo`
(RN-MOD-03). O denominador é `com_registro` ou `todos` (8), sem `_sem_foco`, porque o grupo nunca tem os dois. O
numerador do ano fechado é conferido em 1% com a soma dos 8 na tabela da ANM por município, em modo informativo.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from decimal import ROUND_HALF_UP, Decimal

from observatorio.modelo.lote import AcumuladoNacional, Lote, Resultado
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import (
    MAIORES_MINERADORES_PARA,
    MINERADORES_DO_PARA,
    MUNICIPIOS,
    MUNICIPIOS_FOCO,
)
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
INDICADOR_SUBSTANCIA = "cfem_arrecadada_media_substancia"
SUFIXO_MINERADORES = f"_{MAIORES_MINERADORES_PARA}"
INDICADORES = (
    *(
        nome + recorte + sufixo
        for nome in MEDIDAS
        for recorte in ("", SUFIXO_MINERADORES)
        for sufixo in ("", "_acumulada", "_periodo")
    ),
    INDICADOR_SUBSTANCIA,
)
RI = "RI"
TOTAL_DE_MUNICIPIOS = {
    RI: len(MUNICIPIOS),
    "15": 144,
    "1": 5570,
    MAIORES_MINERADORES_PARA: len(MINERADORES_DO_PARA),
}
"""RN-CFE-27: total de municípios da RI, do Pará e do Brasil, fixo, como na `obcefem_api`; RN-TER-09: o da lista."""
ANO_INICIAL_MINERADORES = 2013
"""O início dos gráficos da dimensão econômica. Escolha a confirmar: a lista vale para toda a série (RN-TER-09)."""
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


def _variantes(acumulado: AcumuladoNacional) -> Iterable[tuple[str, str]]:
    """RN-CFE-27: as categorias do recorte e o nome delas; nos mineradores do Pará, sem o `_sem_foco`."""
    for categoria, (nome, sem_foco) in CATEGORIAS.items():
        if sem_foco != acumulado.sem_foco:
            continue
        if acumulado.territorio_id == MAIORES_MINERADORES_PARA:
            nome = f"Mineradores do Pará: {nome[0].lower()}{nome[1:]}"
            categoria = categoria.removesuffix("_sem_foco")
        yield categoria, nome


def _territorio(territorio_id: str) -> dict[str, str | None]:
    """RN-MOD-03: o nível e a identificação do recorte."""
    if territorio_id == MAIORES_MINERADORES_PARA:
        return {"nivel_territorial": "grupo", "grupo": territorio_id}
    if territorio_id == RI:
        return {"nivel_territorial": RI}
    nivel, nome = TERRITORIOS[territorio_id]
    return {"nivel_territorial": nivel, "territorio_id": territorio_id, "territorio_nome": nome}


def _indicador(medida: str, territorio_id: str, sufixo: str = "") -> str:
    """O indicador da medida no recorte: os mineradores do Pará têm série própria (RN-TER-09)."""
    return medida + (SUFIXO_MINERADORES if territorio_id == MAIORES_MINERADORES_PARA else "") + sufixo


@dataclass(frozen=True)
class AnoPublicavel:
    """RN-CFE-06, RN-CFE-12: um ano em que as médias de um território podem sair, até que mês e com que marca."""

    ultimo_mes: int
    aberto: bool
    conferencia: str


@dataclass(frozen=True)
class _Media:
    """Uma média a publicar, antes de virar observação: a mesma base serve às quatro variantes e às três medidas."""

    indicador: str
    acumulado: AcumuladoNacional
    """O território, o ano final, o mês e o número de municípios com registro."""
    total: Decimal
    origem: str
    conferencia: str
    aberto: bool
    mensal: bool = False
    detalhe: tuple[str, str] | None = None
    """O que separa as médias do mesmo ano, na categoria e no nome dela: o ano inicial ou a substância."""
    aviso: str | None = None


def _cota(medida: str, ano: int) -> Decimal:
    """RN-CFE-25, RN-CFE-26: a parte do município produtor no ano; na própria arrecadação, tudo."""
    estimativa = MEDIDAS[medida]
    if estimativa is None:
        return Decimal(1)
    return next(f for c, _, f in regra(ano, estimativa).parcelas if c == "municipio")


def _origem(medida: str, anos: Iterable[int]) -> str:
    estimativa = MEDIDAS[medida]
    if estimativa is None:
        return f"Média calculada pelo observatório a partir de {BASE}"
    leis = dict.fromkeys(fonte(estimativa, ano) for ano in anos)
    return f"Média da cota municipal: {'; '.join(leis)}"


def _observar(lote: Lote, media: _Media) -> list[Observacao]:
    """RN-CFE-27, RN-MOD-17: uma observação por denominador, com o número de municípios usado."""
    acumulado = media.acumulado
    aviso = media.aviso
    if acumulado.territorio_id == MAIORES_MINERADORES_PARA:
        da_lista = denominador("todos", acumulado)
        if acumulado.municipios < da_lista:
            parte = (
                f"{acumulado.municipios} dos {da_lista} municípios da lista têm registro de CFEM no período."
            )
            aviso = f"{aviso} {parte}" if aviso else parte
    saida = []
    for categoria, nome in _variantes(acumulado):
        municipios = denominador(categoria, acumulado)
        if not municipios:
            continue
        exata = media.total / municipios
        valor = exata.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        codigo, rotulo = media.detalhe or ("", "")
        saida.append(
            Observacao.model_validate(
                {
                    "indicador": media.indicador,
                    "municipio_id": None,
                    "municipio_nome": None,
                    **_territorio(acumulado.territorio_id),
                    "ano": acumulado.ano,
                    "mes": acumulado.mes if media.mensal else None,
                    "mes_referencia": acumulado.mes if media.aberto and not media.mensal else None,
                    "valor": valor,
                    "unidade": "BRL nominal",
                    "natureza_valor": natureza_calculada(exata, valor),
                    "estado_validacao": "provisório" if media.aberto else "validado",
                    "fonte": media.origem,
                    "edicao_fonte": lote.sha256,
                    "atualizado_em": lote.coletado_em,
                    "versao_tratamento": VERSAO,
                    "categoria": f"{categoria}.{codigo}" if codigo else categoria,
                    "categoria_nome": nome + rotulo,
                    "municipios_na_media": municipios,
                    "conferencia": media.conferencia,
                    "aviso": aviso,
                }
            )
        )
    return saida


def _do_ano(lote: Lote, acumulado: AcumuladoNacional, base: AnoPublicavel, anual: bool) -> list[Observacao]:
    """RN-CFE-27: as três medidas do ano ou, com `anual` falso, de janeiro até o mês."""
    aviso = f"Ano em aberto: média da soma de janeiro ao mês {acumulado.mes}."
    return [
        o
        for medida in MEDIDAS
        for o in _observar(
            lote,
            _Media(
                _indicador(medida, acumulado.territorio_id, "" if anual else "_acumulada"),
                acumulado,
                acumulado.total * _cota(medida, acumulado.ano),
                _origem(medida, [acumulado.ano]),
                base.conferencia,
                base.aberto,
                mensal=not anual,
                aviso=aviso if anual and base.aberto else None,
            ),
        )
    ]


def _pior(marcas: Iterable[str]) -> str:
    """RN-VPU-07: a marca do período é a pior entre as dos anos somados."""
    ordem = ("divergente", "sem referência", "conferido")
    return min(marcas, key=ordem.index)


def _dos_periodos(
    lote: Lote,
    anuais: dict[tuple[str, bool, int], AcumuladoNacional],
    conferencias: dict[tuple[str, bool, int], str],
    publicaveis: dict[tuple[str, int], AnoPublicavel],
) -> list[Observacao]:
    """RN-CFE-27: a média de cada par de ano inicial e final, com os municípios distintos com registro no período.

    O numerador é a soma dos numeradores anuais; na cota, cada ano com a parte da lei dele (RN-CFE-25).
    """
    saida: list[Observacao] = []
    for territorio in TOTAL_DE_MUNICIPIOS:
        anos = sorted(a for t, a in publicaveis if t == territorio)
        for i, inicio in enumerate(anos):
            for fim in anos[i:]:
                periodo = range(inicio, fim + 1)
                if any(a not in anos for a in periodo):
                    break  # um ano fora da publicação deixa fora todo período que o contém
                base = publicaveis[(territorio, fim)]
                aviso = (
                    f"Período com o ano de {fim} em aberto: a soma vai até o mês {base.ultimo_mes} dele."
                    if base.aberto
                    else None
                )
                for sem_foco in (False, True):
                    partes = [p for a in periodo if (p := anuais.get((territorio, sem_foco, a)))]
                    municipios = lote.municipios_no_periodo.get(
                        (territorio, sem_foco, inicio, fim, base.ultimo_mes), 0
                    )
                    if not partes:
                        continue
                    acumulado = AcumuladoNacional(
                        territorio, fim, base.ultimo_mes, sem_foco, Decimal(0), municipios
                    )
                    for medida in MEDIDAS:
                        media = _Media(
                            _indicador(medida, territorio, "_periodo"),
                            acumulado,
                            sum((p.total * _cota(medida, p.ano) for p in partes), Decimal(0)),
                            _origem(medida, periodo),
                            _pior(
                                conferencias.get((territorio, sem_foco, a), "sem referência") for a in periodo
                            ),
                            base.aberto,
                            detalhe=(str(inicio), f", de {inicio} a {fim}"),
                            aviso=aviso,
                        )
                        saida.extend(_observar(lote, media))
    return saida


def _das_substancias(
    lote: Lote,
    anuais: dict[tuple[str, bool, int], AcumuladoNacional],
    publicaveis: dict[tuple[str, int], AnoPublicavel],
) -> tuple[list[Observacao], dict[str, object]]:
    """RN-CFE-27, RN-CFE-28: a média anual por substância, sem referência externa (RN-VPU-07).

    Na RI, a soma das substâncias tem de fechar com o total do ano, ou o ano fica fora. No Pará e no Brasil, o que sobra
    é das substâncias que nenhum dos 12 municípios tem; ela não pode passar do total.
    """
    do_mes: dict[tuple[str, int], list[AcumuladoNacional]] = defaultdict(list)
    for item in lote.acumulados_substancia:
        base = publicaveis.get((item.territorio_id, item.ano))
        if base is not None and item.mes == base.ultimo_mes:
            do_mes[(item.territorio_id, item.ano)].append(item)
    # Uma substância que os 12 só tiveram num ano fora da publicação, como 2003, não tem com o que ser comparada.
    da_ri = {i.substancia for (territorio, _), itens in do_mes.items() if territorio == RI for i in itens}
    saida: list[Observacao] = []
    somas: list[dict[str, object]] = []
    fora: list[str] = []
    for (territorio, ano), todos in sorted(do_mes.items()):
        itens = [i for i in todos if i.substancia in da_ri]
        base = publicaveis[(territorio, ano)]
        soma = sum((i.total for i in itens if not i.sem_foco), Decimal(0))
        demais = anuais[(territorio, False, ano)].total - soma
        somas.append(
            {"territorio_id": territorio, "ano": ano, "soma": str(soma), "demais_substancias": str(demais)}
        )
        if demais < 0 or (territorio == RI and demais != 0):
            fora.append(f"{territorio} {ano}: a soma das substâncias não fecha com o total ({demais})")
            continue
        aviso = f"Ano em aberto: média da soma de janeiro ao mês {base.ultimo_mes}." if base.aberto else None
        for item in itens:
            media = _Media(
                INDICADOR_SUBSTANCIA,
                item,
                item.total,
                _origem(INDICADOR, [ano]),
                "sem referência",
                base.aberto,
                detalhe=(item.substancia or "", f", só da substância {item.substancia}"),
                aviso=aviso,
            )
            saida.extend(_observar(lote, media))
    return saida, {
        "substancias": sorted(s for s in da_ri if s),
        "observacoes": len(saida),
        "somas": somas,
        "fora_da_publicacao": fora,
    }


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
        "numeradores": {i: str(acumulado.total * _cota(i, acumulado.ano)) for i in MEDIDAS},
        "denominadores": {
            categoria: denominador(categoria, acumulado)
            for categoria, (_, sem_foco) in CATEGORIAS.items()
            if sem_foco == acumulado.sem_foco
        },
        "municipios_novos_no_mes": list(acumulado.municipios_novos),
        "origem": BASE,
        **detalhe,
    }


def anos_publicaveis(relatorio: dict[str, object]) -> dict[tuple[str, int], AnoPublicavel]:
    """RN-CFE-12: os anos em que as médias saíram, por território, como `acrescentar` os relatou; servem ao ranking."""
    medias = relatorio.get("cfem_medias")
    bases = medias.get("bases") if isinstance(medias, dict) else None
    return {
        (b["territorio_id"], b["ano"]): AnoPublicavel(b["ultimo_mes"], b["aberto"], b["conferencia"])
        for b in bases or []
        if b["medias_publicadas"]
    }


def acrescentar(
    resultado: Resultado,
    lote: Lote,
    referencias_nacionais: Sequence[ReferenciaNacional],
    referencias_estaduais: Sequence[ReferenciaEstadual],
    referencias_mineradores: Sequence[ReferenciaEstadual] = (),
) -> Resultado:
    """RN-CFE-27, RN-CFE-06, RN-VPU-07: junta as médias ao resultado aprovado da arrecadação e as relata.

    `referencias_mineradores`: a soma dos 8 mineradores do Pará na tabela da ANM por município (RN-TER-09).
    """
    if not resultado.aprovado:
        return resultado
    referencias: dict[tuple[str, int], ReferenciaNacional | ReferenciaEstadual] = {
        ("1", r.ano): r for r in referencias_nacionais
    }
    referencias.update({("15", r.ano): r for r in referencias_estaduais if r.uf == "PA"})
    referencias.update({(MAIORES_MINERADORES_PARA, r.ano): r for r in referencias_mineradores})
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
    publicaveis: dict[tuple[str, int], AnoPublicavel] = {}
    anuais: dict[tuple[str, bool, int], AcumuladoNacional] = {}
    conferencias: dict[tuple[str, bool, int], str] = {}
    for (territorio, ano), acumulados in sorted(grupos.items()):
        do_grupo = territorio == MAIORES_MINERADORES_PARA
        if do_grupo and ano < ANO_INICIAL_MINERADORES:
            continue
        nome = {RI: "RI Carajás", MAIORES_MINERADORES_PARA: "Mineradores do Pará"}.get(
            territorio
        ) or TERRITORIOS[territorio][1]
        if faltam := meses.meses_ausentes.get(str(ano)):
            fora.append(f"{nome} {ano}: meses ausentes no arquivo nacional: {faltam}")
            continue
        aberto = meses.ano_aberto and ano == meses.ultimo_ano
        ultimo = 0
        while ultimo < 12 and meses.volume_suficiente(ano, ultimo + 1):
            ultimo += 1
        if not ultimo or (do_grupo, ultimo) not in acumulados:
            fora.append(f"{nome} {ano}: nenhum mês fechado (RN-CFE-06)")
            continue
        inteiro = acumulados[(do_grupo, ultimo)]  # os mineradores do Pará só existem sem o foco
        if territorio == RI:
            base = _conferir_ri(inteiro, coletadas, publicadas, lote.totais_municipais_exatos)
        elif aberto:
            base = {
                "conferencia": "sem referência",
                "motivo": "ano em aberto: a tabela anual da ANM não serve de referência",
            }
        else:
            base = conferir_base(inteiro.total, referencias.get((territorio, ano)))
            if do_grupo:
                base["motivo"] = f"Soma dos 8 na tabela da ANM por município. {base['motivo']}"
        conferencia = str(base["conferencia"])
        bloqueado = territorio == "1" and not aberto and conferencia != "conferido"
        bases.append(
            {
                "ano": ano,
                "territorio_id": territorio,
                "modo": {"1": "trava", RI: "herdada"}.get(territorio, "informativa"),
                "ultimo_mes": ultimo,
                "numerador": str(inteiro.total),
                "municipios_com_registro": inteiro.municipios,
                "municipios_no_total": denominador("todos", inteiro),
                **base,
                "aberto": aberto,
                "medias_publicadas": not bloqueado,
            }
        )
        if bloqueado:
            fora.append(f"{nome} {ano}: {base['motivo']} (modo trava, RN-CFE-12)")
        else:
            publicaveis[(territorio, ano)] = AnoPublicavel(ultimo, aberto, conferencia)
        for (sem_foco, mes), acumulado in sorted(acumulados.items()):
            if mes > ultimo:
                continue
            if sem_foco == do_grupo and mes == ultimo:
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
            marca_recorte = AnoPublicavel(mes, aberto, str(detalhe["conferencia"]))
            observacoes.extend(_do_ano(lote, acumulado, marca_recorte, anual=False))
            if mes == ultimo:
                anuais[(territorio, sem_foco, ano)] = acumulado
                conferencias[(territorio, sem_foco, ano)] = marca_recorte.conferencia
                observacoes.extend(_do_ano(lote, acumulado, marca_recorte, anual=True))
    observacoes.extend(_dos_periodos(lote, anuais, conferencias, publicaveis))
    das_substancias, por_substancia = _das_substancias(lote, anuais, publicaveis)
    observacoes.extend(das_substancias)
    relatorio: dict[str, object] = {
        "observacoes": len(observacoes),
        "provisorias": sum(o.estado_validacao == "provisório" for o in observacoes),
        "bases": bases,
        "recortes": recortes,
        "fora_da_publicacao": fora,
        "sem_municipio_identificado": lote.sem_municipio,
        "por_substancia": por_substancia,
    }
    return replace(
        resultado,
        observacoes=resultado.observacoes + tuple(observacoes),
        relatorio={**resultado.relatorio, "cfem_medias": relatorio},
    )
