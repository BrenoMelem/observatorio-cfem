"""CLI que arquiva os três CSV da CFEM da ANM e registra o que mudou entre as edições (RN-TMP-18).

Uso (da raiz):
    python -m observatorio.arquivamento --pasta DESTINO [--anterior PASTA] [--manifesto ARQ.json] \\
        [--github-output ARQ]

Baixa arrecadação, distribuição e autuação, compara o SHA-256 de cada um com a última entrada do manifesto
e, se algum mudou, grava `diferencas.md` (comparado com a versão em `--anterior`) e uma entrada nova no
manifesto. Não publica nada: no GitHub Actions, `arquivar-anm.yml` põe os brutos numa Release `anm-*`,
grava o manifesto na branch `arquivo-anm` e chama a coleta da CFEM arrecadada quando a arrecadação mudou e a da
CFEM recebida quando a distribuição mudou (RN-CFE-10, exceção de 20/12/2026); a das autuações, quando a autuação
mudou (RN-CFE-13).
Com `--github-output`, grava `mudou`, `arrecadacao_mudou`, `distribuicao_mudou`, `autuacao_mudou` e `tag`. O certificado
intermediário da ANM vem de `OBS_ANM_CA` (config.py).
"""

import argparse
import sys
from pathlib import Path

from observatorio import config
from observatorio.fontes.arquivo_anm import Cabecalhos, arquivar, baixar

MANIFESTO_PADRAO = Path("registros/manifesto.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--pasta", type=Path, required=True, help="Onde guardar os arquivos baixados")
    parser.add_argument(
        "--anterior", type=Path, help="Pasta com a versão anterior, para o relatório de diferenças"
    )
    parser.add_argument("--manifesto", type=Path, default=MANIFESTO_PADRAO, help="Manifesto JSON das edições")
    parser.add_argument("--github-output", type=Path, help="Arquivo $GITHUB_OUTPUT")
    args = parser.parse_args(argv)
    certificado = config.carregar().certificado_anm

    def baixador(url: str, destino: Path) -> Cabecalhos:
        return baixar(url, destino, certificado)

    try:
        r = arquivar(args.pasta, args.manifesto, baixador, args.anterior)
    except (OSError, ValueError) as erro:
        print(erro, file=sys.stderr)
        return 1
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as f:
            f.write(
                f"mudou={'true' if r.mudou else 'false'}\n"
                f"arrecadacao_mudou={'true' if 'arrecadacao' in r.arquivos_alterados else 'false'}\n"
                f"distribuicao_mudou={'true' if 'distribuicao' in r.arquivos_alterados else 'false'}\n"
                f"autuacao_mudou={'true' if 'autuacao' in r.arquivos_alterados else 'false'}\n"
                f"tag={r.tag}\n"
            )
    alterados = ", ".join(r.arquivos_alterados) if r.mudou else "nenhum arquivo"
    print(f"Mudou: {alterados}. Tag: {r.tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
