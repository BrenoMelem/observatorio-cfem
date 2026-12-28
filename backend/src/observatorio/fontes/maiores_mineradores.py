"""PIB, população e finanças dos dez maiores mineradores do país, para a comparação por habitante (RN-TER-09, RN-IND-10).

Não é uma fonte nova: são as consultas do PIB (SIDRA 5938 e base 2010–2023), da população (SIDRA 6579, Censo 2022 e
relação de 2023) e do SICONFI que o produto já faz para os 12 da RI, com os membros do grupo no lugar deles e os mesmos
leitores. Do SICONFI, só o que as três medidas e a conferência delas pedem: a DCA, Anexos I-D e I-E, o RREO do 6º
bimestre, Anexos 1 e 2, e, de 2019 em diante, a MSC de dezembro.

A lista do grupo é a de `data/maiores-mineradores.json`, conferida a cada coleta com a distribuição da ANM. Guarda cada
resposta com URL e SHA-256 (RN-FON-13, RN-FON-14). Não confere valores, não aprova nem publica.
"""

import hashlib
import json
from collections.abc import Iterable
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from observatorio.fontes import anm_distribuicao, pib_ibge, populacao_ibge, siconfi, siconfi_receitas
from observatorio.modelo.lote import (
    Entrega,
    LinhaReferencia,
    LoteDespesa,
    LoteMineradores,
    LotePib,
    LotePopulacao,
    ReferenciaReceita,
)
from observatorio.modelo.maiores_mineradores import INVESTIMENTO, QUANTIDADE, GrupoMineradores, Membro
from observatorio.modelo.territorios import MUNICIPIOS_FOCO

ANEXO_INVESTIMENTO = "RREO-Anexo 01"


def ranking(distribuicao: Path, nomes: dict[str, str], sha256: str, fonte: str) -> GrupoMineradores:
    """RN-TER-09: o grupo que sai do arquivo da ANM hoje; sem nome em `nomes`, vale o que a ANM escreve."""
    ano, maiores = anm_distribuicao.maiores_recebedores(distribuicao, QUANTIDADE, MUNICIPIOS_FOCO)
    return GrupoMineradores(
        ano=ano,
        fonte=fonte,
        sha256=sha256,
        membros=tuple(
            Membro(codigo=codigo, nome=nomes.get(codigo, nome), uf=uf, recebido=valor)
            for codigo, nome, uf, valor in maiores
        ),
    )


def conferir_grupo(grupo: GrupoMineradores, atual: GrupoMineradores) -> None:
    """RN-TER-09: a lista versionada é a do último ano completo do arquivo da ANM; se mudou, pede revisão.

    A ordem e pequenas correções de valor não importam: o que define a série é quem está no grupo.
    """
    if (grupo.ano, set(grupo.municipios())) == (atual.ano, set(atual.municipios())):
        return
    entram = [m.nome for m in atual.membros if m.codigo not in grupo.municipios()]
    saem = [m.nome for m in grupo.membros if m.codigo not in atual.municipios()]
    raise ValueError(
        f"O grupo dos maiores mineradores mudou na distribuição da ANM: era de {grupo.ano}, agora é de {atual.ano}; "
        f"entram: {', '.join(entram) or 'nenhum'}; saem: {', '.join(saem) or 'nenhum'}. Regrave a lista e a "
        "referência da população com observatorio.referencias_mineradores (RN-TER-09)"
    )


def _financas(
    pasta: Path, buscar: siconfi.Buscar, grupo: GrupoMineradores, entregas: tuple[Entrega, ...], corrente: int
) -> LoteDespesa:
    """RN-FNT-04, RN-ENT-12: despesa por função e investimento pago dos membros, com as referências da conferência."""
    arquivo = siconfi.Arquivo(pasta, buscar)
    instante = datetime.now(UTC).isoformat()
    nomes = grupo.municipios()
    anos = tuple(a for a in siconfi.anos_da_serie() if a < corrente)
    dca: dict[tuple[str, int], list[dict[str, Any]]] = {}
    valores: dict[tuple[str, int], siconfi_receitas.ValoresDca] = {}
    ausencias: dict[tuple[str, int, str], str] = {}
    rreo: list[LinhaReferencia] = []
    msc: dict[tuple[str, int], dict[str, Decimal]] = {}
    referencias: dict[tuple[str, int, str], ReferenciaReceita] = {}
    linhas = 0
    for ano in anos:
        for codigo in nomes:
            chave = (codigo, ano)
            itens: dict[str, list[dict[str, Any]]] = {
                anexo: arquivo.consultar(
                    "dca",
                    {
                        "an_exercicio": ano,
                        "id_ente": codigo,
                        "no_anexo": siconfi_receitas.anexo_dca(anexo, ano),
                    },
                )
                for anexo in ("I-E", "I-D")
            } | {
                anexo: arquivo.consultar("rreo", siconfi.parametros_rreo(codigo, ano, anexo))
                for anexo in ("RREO-Anexo 02", ANEXO_INVESTIMENTO)
            }
            da_msc = (
                arquivo.consultar("msc_orcamentaria", siconfi.parametros_msc(codigo, ano))
                if ano >= siconfi_receitas.PRIMEIRO_ANO_MSC
                else []
            )
            linhas += sum(len(v) for v in itens.values()) + len(da_msc)
            if itens["I-E"]:
                dca[chave] = itens["I-E"]
            rreo += siconfi.linhas_rreo(itens["RREO-Anexo 02"], codigo, ano)
            if pagas := siconfi.somar_msc(da_msc):
                msc[chave] = pagas
            extraido = siconfi_receitas.extrair_dca([], itens["I-D"], ano)
            if INVESTIMENTO in extraido.valores:
                valores[chave] = siconfi_receitas.ValoresDca(
                    {INVESTIMENTO: extraido.valores[INVESTIMENTO]}, {}
                )
            else:
                ausencias[(*chave, INVESTIMENTO)] = extraido.ausentes[INVESTIMENTO]
            do_rreo = siconfi_receitas.referencias_rreo({ANEXO_INVESTIMENTO: itens[ANEXO_INVESTIMENTO]})
            do_saldo = siconfi_receitas.referencias_msc(da_msc, ano)
            if INVESTIMENTO in do_rreo:
                referencias[(*chave, INVESTIMENTO)] = ReferenciaReceita(do_rreo[INVESTIMENTO], "RREO Anexo 1")
            elif INVESTIMENTO in do_saldo:
                referencias[(*chave, INVESTIMENTO)] = ReferenciaReceita(
                    do_saldo[INVESTIMENTO], "MSC de dezembro"
                )
    observacoes, intra = siconfi.converter_dca(dca, entregas, instante, nomes)
    arquivo.gravar_indice(instante)
    return LoteDespesa(
        observacoes=observacoes,
        rreo=tuple(rreo),
        msc=msc,
        entregas=entregas,
        anos=anos,
        bruto=pasta,
        sha256=hashlib.sha256(
            json.dumps([(r["url"], r["sha256"]) for r in arquivo.indice]).encode()
        ).hexdigest(),
        coletado_em=instante,
        origem=siconfi.API,
        respostas=len(arquivo.indice),
        linhas_lidas=linhas,
        intraorcamentarias=intra,
        receitas=siconfi_receitas.converter(valores, entregas, instante, nomes),
        referencias_receitas=referencias,
        ausencias_receitas=ausencias,
        ano_corrente=corrente,
        filtros={
            "municipios": list(nomes),
            "anos": [min(anos), max(anos)],
            "dca": "Anexo I-E (empenhadas, liquidadas e pagas) e Anexo I-D (investimento, 4.4.00.00.00, pagas)",
            "conferencia": "RREO do 6º bimestre, Anexos 1 e 2, e MSC de dezembro desde 2019",
        },
    )


def consultar_entregas(
    pasta: Path, buscar: siconfi.Buscar, grupo: GrupoMineradores, corrente: int
) -> tuple[Entrega, ...]:
    """RN-TMP-04: as entregas da DCA, do RREO do 6º bimestre e da MSC de dezembro dos membros, nos anos encerrados."""
    arquivo = siconfi.Arquivo(pasta / "entregas", buscar)
    anos: Iterable[int] = (a for a in siconfi.anos_da_serie() if a < corrente)
    entregas = siconfi.consultar_entregas(arquivo, anos, grupo.municipios(), corrente)
    arquivo.gravar_indice(datetime.now(UTC).isoformat())
    return entregas


def coletar_ibge(
    pasta: Path, buscar: pib_ibge.Buscar, grupo: GrupoMineradores
) -> tuple[LotePib, LotePopulacao]:
    """RN-FNT-01, RN-FNT-02: o PIB e a população dos membros, pelos leitores das duas fontes."""
    municipios = grupo.municipios()
    return (
        pib_ibge.coletar(pasta / "pib", buscar, municipios=municipios),
        populacao_ibge.coletar(pasta / "populacao", buscar, municipios=municipios, com_brasil=False),
    )


def coletar(
    pasta: Path,
    grupo: GrupoMineradores,
    ibge: tuple[LotePib, LotePopulacao],
    entregas: tuple[Entrega, ...],
    buscar: siconfi.Buscar,
    corrente: int,
) -> LoteMineradores:
    """RN-TER-09: junta o PIB e a população já lidos com as finanças dos membros."""
    return LoteMineradores(
        grupo=grupo,
        pib=ibge[0],
        populacao=ibge[1],
        financas=_financas(pasta / "siconfi", buscar, grupo, entregas, corrente),
        bruto=pasta,
        coletado_em=datetime.now(UTC).isoformat(),
    )
