"""CLI que grava a lista dos maiores mineradores e a referência da população deles (RN-TER-09, RN-VPU-07).

Uso (da raiz):
    python -m observatorio.referencias_mineradores --distribuicao distribuicao.csv.gz --fonte "Release anm-AAAA-MM-DD-HHMM"

Lê a distribuição da CFEM da ANM e grava em `data/maiores-mineradores.json` os 10 municípios que mais receberam CFEM como
`Produtor` no último ano com os 12 meses, sem Parauapebas e Canaã dos Carajás, com o nome do IBGE. Depois captura a tabela
oficial da população deles em `data/referencia-populacao-maiores-mineradores.json`, como `referencias_populacao` faz para
os 12 da RI. A mudança vai para revisão humana num PR: a coleta para, sem publicar, enquanto a lista versionada não for a
que sai do arquivo da ANM.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from observatorio.fontes import maiores_mineradores
from observatorio.fontes.cfem_arrecadacao import sha256_csv
from observatorio.fontes.pib_ibge import Buscar, buscar_http
from observatorio.modelo.maiores_mineradores import GrupoMineradores
from observatorio.modelo.referencia_populacao import ReferenciaPopulacaoGrupo
from observatorio.referencias_populacao import capturar

LISTA = Path("data/maiores-mineradores.json")
REFERENCIA = Path("data/referencia-populacao-maiores-mineradores.json")
LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios/{codigo}"


def nomear(grupo: GrupoMineradores, buscar: Buscar) -> GrupoMineradores:
    """RN-TER-07: troca o nome da ANM, em maiúsculas, pelo do IBGE, achado pelo código."""
    membros = []
    for membro in grupo.membros:
        dados = json.loads(buscar(LOCALIDADES.format(codigo=membro.codigo)))
        if not isinstance(dados, dict) or str(dados.get("id")) != membro.codigo or not dados.get("nome"):
            raise ValueError(f"IBGE: resposta inesperada para o município {membro.codigo} (RN-VPU-04)")
        membros.append(membro.model_copy(update={"nome": str(dados["nome"])}))
    return grupo.model_copy(update={"membros": tuple(membros)})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distribuicao", type=Path, required=True)
    parser.add_argument("--fonte", required=True, help="de onde veio o arquivo, por exemplo a Release anm-*")
    parser.add_argument("--saida", type=Path, default=LISTA)
    parser.add_argument("--saida-populacao", type=Path, default=REFERENCIA)
    parser.add_argument(
        "--bruto", type=Path, help="pasta fora do repositório para guardar os arquivos do IBGE"
    )
    args = parser.parse_args()
    grupo = nomear(
        maiores_mineradores.ranking(args.distribuicao, {}, sha256_csv(args.distribuicao), args.fonte),
        buscar_http,
    )
    args.saida.write_text(grupo.model_dump_json(indent=2) + "\n", encoding="utf-8")
    anterior = None
    if args.saida_populacao.exists():
        lida = ReferenciaPopulacaoGrupo.model_validate_json(args.saida_populacao.read_bytes())
        anterior = lida if set(lida.municipios) == set(grupo.municipios()) else None
    atual, sem_tabela = capturar(
        anterior, buscar_http, datetime.now(UTC).isoformat(), args.bruto, grupo.municipios()
    )
    args.saida_populacao.write_text(
        atual.model_dump_json(indent=2, exclude_defaults=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "ano": grupo.ano,
                "membros": [f"{m.nome} ({m.uf})" for m in grupo.membros],
                "anos_sem_tabela": sem_tabela,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
