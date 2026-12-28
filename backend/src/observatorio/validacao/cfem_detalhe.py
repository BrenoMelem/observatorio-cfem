"""CFEM arrecadada por substância e titular nos municípios da RI (D4 de 23/12/2026; RN-CFE-28, RN-VPU-07).

Uma tabela única, por município, mês, substância agrupada e titular, no mesmo pacote parcial da arrecadação. Só sai
o município e mês publicado em `cfem_arrecadada`, com o mesmo estado de validação, e só se a soma do detalhe fechar
ao centavo com ele (modo trava). O detalhe é, assim, a abertura de um total já conferido com a tabela da ANM.
"""

import re
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import replace
from decimal import Decimal

from observatorio.modelo.lote import Lote, Resultado
from observatorio.modelo.observacao import Observacao

INDICADOR = "cfem_arrecadada_detalhada"
SEM_TITULAR = "não informado"
"""`titular_id` das linhas em que a ANM deixa o CPF/CNPJ vazio."""


def nome_do_titular(titular_id: str, nomes: Mapping[str, str]) -> str:
    """D4 (23/12/2026): nome das autuações com o CNPJ formatado; sem nome, só o CNPJ; pessoa física, o CPF como a
    ANM o publica, já mascarado."""
    if titular_id == SEM_TITULAR:
        return "Titular não informado"
    if re.fullmatch(r"\d{14}", titular_id) is None:
        return f"Pessoa física ({titular_id})"
    t = titular_id
    formatado = f"{t[:2]}.{t[2:5]}.{t[5:8]}/{t[8:12]}-{t[12:]}"
    return f"{nomes[t]} ({formatado})" if t in nomes else formatado


def acrescentar(resultado: Resultado, lote: Lote, nomes: Mapping[str, str]) -> Resultado:
    """RN-VPU-07, RN-VPU-06: junta o detalhe conferido ao resultado aprovado da arrecadação e o relata.

    Lote reprovado volta como veio (RN-VPU-01). Município e mês em que a soma não fecha fica fora, com o motivo no
    relatório.
    """
    if not resultado.aprovado:
        return resultado
    grupos: dict[tuple[str | None, int, int | None], list[Observacao]] = defaultdict(list)
    for item in lote.detalhe:
        grupos[(item.municipio_id, item.ano, item.mes)].append(item)
    detalhe: list[Observacao] = []
    fora: list[str] = []
    conferidos = 0
    for total in resultado.observacoes:
        if total.indicador != "cfem_arrecadada":
            continue
        partes = grupos.get((total.municipio_id, total.ano, total.mes), [])
        soma = sum((Decimal(str(o.valor)) for o in partes), Decimal(0))
        if not partes or soma != total.valor:
            fora.append(
                f"{total.municipio_id}:{total.ano}:{total.mes}: soma do detalhe ({soma}) diferente da "
                f"CFEM arrecadada ({total.valor})"
            )
            continue
        conferidos += 1
        detalhe.extend(
            o.model_copy(
                update={
                    "estado_validacao": total.estado_validacao,
                    "titular_nome": nome_do_titular(str(o.titular_id), nomes),
                }
            )
            for o in partes
        )
    cnpjs = {o.titular_id for o in detalhe if o.titular_id and re.fullmatch(r"\d{14}", o.titular_id)}
    valor_total = sum((Decimal(str(o.valor)) for o in detalhe), Decimal(0))
    valor_com_nome = sum((Decimal(str(o.valor)) for o in detalhe if o.titular_id in nomes), Decimal(0))
    relatorio: dict[str, object] = {
        "observacoes": len(detalhe),
        "provisorias": sum(o.estado_validacao == "provisório" for o in detalhe),
        "municipios_mes_conferidos": conferidos,
        "fora_da_publicacao": fora,
        "substancias": sorted({str(o.substancia) for o in detalhe}),
        "titulares": len({o.titular_id for o in detalhe}),
        "cnpjs": len(cnpjs),
        "cnpjs_com_nome": len(cnpjs & nomes.keys()),
        "parte_do_valor_com_nome": str((valor_com_nome / valor_total).quantize(Decimal("0.0001")))
        if valor_total
        else None,
        "linhas_sem_titular": sum(o.titular_id == SEM_TITULAR for o in detalhe),
    }
    return replace(
        resultado,
        observacoes=resultado.observacoes + tuple(detalhe),
        relatorio={**resultado.relatorio, "cfem_detalhada": relatorio},
    )
