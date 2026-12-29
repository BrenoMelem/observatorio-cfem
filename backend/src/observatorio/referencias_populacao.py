"""CLI que captura as tabelas oficiais que conferem a população (RN-VPU-07, RN-FNT-01, RN-IND-12).

Uso (da raiz):
    python -m observatorio.referencias_populacao --saida data/referencia-populacao-ibge.json [--bruto PASTA]

Para cada ano do agregado 6579 do SIDRA, baixa do FTP do IBGE a edição mais recente da tabela de população (a do TCU
ou, sem ela, a do DOU) e grava os 12 municípios com URL, edição e SHA-256. Um ano cuja tabela não muda os valores fica
como estava. Também grava o PIB e o PIB per capita de 2022 e 2023 da base oficial, que conferem os denominadores
desses anos. A mudança vai para revisão humana num PR: a coleta só publica o ano que estiver neste arquivo.
"""

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from observatorio.fontes import pib_ibge, populacao_ibge
from observatorio.fontes.pib_ibge import Buscar
from observatorio.fontes.tabela_populacao import ULTIMO_ANO_SEM_DIGITO, ler_municipios
from observatorio.modelo.referencia_populacao import (
    BasePib,
    RazaoPib,
    ReferenciaPopulacao,
    ReferenciaPopulacaoGrupo,
    TabelaOficial,
)
from observatorio.modelo.territorios import MUNICIPIOS

PASTA_FTP = f"{populacao_ibge.FTP}/Estimativas_de_Populacao/Estimativas_{{ano}}/"
PREFERENCIA = (
    r"tab_Municipios_TCU\.zip",  # 2011: a do TCU corrige em 1 pessoa a do DOU em parte dos municípios
    r"POP\d{4}_\d{8}\.xlsx?",  # 2017 em diante, versões do TCU com data
    r"estimativa_(?:TCU_)?\d{4}_(?:TCU_)?\d{8}\.xls",  # TCU, 2012 a 2016
    r"estimativa_dou_\d{4}(?:_\d{8})?\.xlsx?",
    r"UF_Municipio\.zip",  # 2001 a 2009
)
"""Nomes dos arquivos no FTP, do preferido ao último; no mesmo nome, vale a data mais recente."""


def escolher(pagina: str, ano: int) -> tuple[str, str] | None:
    """O arquivo da edição mais recente e a data dele na listagem do FTP."""
    listados = re.findall(r'href="([^"?/]+)"[^\n]*?(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}', pagina)
    for padrao in PREFERENCIA:
        nomes = sorted(i for i in listados if re.fullmatch(padrao, i[0]))
        if nomes:
            nome, data = nomes[-1]
            return str(nome), str(data)
    return None


def _guardar(bruto: Path | None, nome: str, corpo: bytes) -> str:
    if bruto is not None:
        bruto.mkdir(parents=True, exist_ok=True)
        (bruto / nome).write_bytes(corpo)
    return hashlib.sha256(corpo).hexdigest()


def capturar(
    anterior: ReferenciaPopulacao | None,
    buscar: Buscar,
    instante: str,
    bruto: Path | None = None,
    municipios: Mapping[str, str] = MUNICIPIOS,
) -> tuple[ReferenciaPopulacao, dict[str, str]]:
    """RN-VPU-07: a referência atual e, por ano sem tabela legível, o motivo.

    `municipios` (código → nome) são os 12 da RI, salvo na referência do grupo dos maiores mineradores (RN-TER-09).
    """
    anos = sorted(populacao_ibge.ler_periodos(buscar(populacao_ibge.URL_PERIODOS)))
    estimativas = dict(anterior.estimativas) if anterior else {}
    sem_tabela: dict[str, str] = {}
    for texto in anos:
        ano = int(texto)
        pasta = PASTA_FTP.format(ano=ano)
        try:
            escolhido = escolher(buscar(pasta).decode("latin-1"), ano)
            if escolhido is None:
                raise ValueError("nenhum arquivo com nome conhecido na pasta do FTP")
            nome, data = escolhido
            corpo = buscar(pasta + nome)
            valores = ler_municipios(
                corpo, texto, texto, com_digito=ano > ULTIMO_ANO_SEM_DIGITO, municipios=municipios
            )
        except ValueError as erro:
            sem_tabela[texto] = str(erro)
            continue
        resumo = _guardar(bruto, f"{ano}-{nome}", corpo)
        if texto in estimativas and estimativas[texto].valores == valores:
            continue
        estimativas[texto] = TabelaOficial(
            url=pasta + nome,
            edicao=f"{nome} ({data[8:]}/{data[5:7]}/{data[:4]})",
            sha256=resumo,
            capturado_em=instante,
            valores=valores,
        )
    corpo = buscar(pib_ibge.URL_BASE_PER_CAPITA)
    lida = pib_ibge.ler_base(corpo, instante, municipios)
    base = BasePib(
        url=pib_ibge.URL_BASE_PER_CAPITA,
        edicao=pib_ibge.EDICAO_PER_CAPITA,
        sha256=_guardar(bruto, pib_ibge.ARQUIVO_BASE_PER_CAPITA, corpo),
        capturado_em=instante,
        valores={
            str(ano): {
                o.municipio_id: RazaoPib.model_validate(
                    {"pib_mil_reais": lida.pib[(o.municipio_id, ano)], "pib_per_capita": o.valor}
                )
                for o in lida.per_capita
                if o.ano == ano and o.municipio_id is not None
            }
            for ano in populacao_ibge.AVISOS_CENSITARIA
        },
    )
    if anterior and anterior.denominadores.valores == base.valores:
        base = anterior.denominadores
    ordenadas = {a: estimativas[a] for a in sorted(estimativas)}
    if municipios.keys() == MUNICIPIOS.keys():
        return ReferenciaPopulacao(estimativas=ordenadas, denominadores=base), sem_tabela
    grupo = ReferenciaPopulacaoGrupo(
        estimativas=ordenadas, denominadores=base, municipios=tuple(sorted(municipios))
    )
    return grupo, sem_tabela


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument(
        "--bruto", type=Path, help="pasta fora do repositório para guardar os arquivos do IBGE"
    )
    args = parser.parse_args()
    anterior = (
        ReferenciaPopulacao.model_validate_json(args.saida.read_bytes()) if args.saida.exists() else None
    )
    atual, sem_tabela = capturar(
        anterior, populacao_ibge.buscar_http, datetime.now(UTC).isoformat(), args.bruto
    )
    if atual != anterior:
        args.saida.write_text(atual.model_dump_json(indent=2) + "\n", encoding="utf-8")
    alterados = [
        a for a, t in atual.estimativas.items() if anterior is None or anterior.estimativas.get(a) != t
    ]
    print(
        json.dumps(
            {"mudou": atual != anterior, "anos_alterados": alterados, "anos_sem_tabela": sem_tabela},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
