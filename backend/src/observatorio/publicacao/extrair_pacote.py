"""Extrai pacotes de Releases sem permitir caminhos externos ou links (RN-VPU-03)."""

import argparse
import shutil
import tarfile
from pathlib import Path, PurePosixPath


def extrair(arquivo: Path, destino: Path) -> None:
    """RN-VPU-03: valida todos os membros antes de escrever qualquer arquivo do pacote."""
    raiz = destino.resolve()
    with tarfile.open(arquivo, "r:gz") as pacote:
        membros = pacote.getmembers()
        for membro in membros:
            nome = membro.name
            partes = PurePosixPath(nome).parts
            if (
                not nome
                or nome.startswith("/")
                or "\\" in nome
                or ".." in partes
                or not (membro.isdir() or membro.isfile())
            ):
                raise ValueError(f"Membro inseguro no pacote: {nome!r}")
            alvo = raiz.joinpath(*(parte for parte in partes if parte != "."))
            if not alvo.resolve().is_relative_to(raiz):
                raise ValueError(f"Membro fora da pasta de destino: {nome!r}")
        for membro in membros:
            alvo = raiz.joinpath(*(parte for parte in PurePosixPath(membro.name).parts if parte != "."))
            if membro.isdir():
                alvo.mkdir(parents=True, exist_ok=True)
                continue
            alvo.parent.mkdir(parents=True, exist_ok=True)
            if not alvo.resolve().is_relative_to(raiz):
                raise ValueError(f"Membro fora da pasta de destino: {membro.name!r}")
            origem = pacote.extractfile(membro)
            if origem is None:
                raise ValueError(f"Arquivo ilegível no pacote: {membro.name!r}")
            with origem, alvo.open("wb") as saida:
                shutil.copyfileobj(origem, saida)


def main() -> None:
    """Entrada dos workflows de coleta e montagem."""
    parser = argparse.ArgumentParser(description="Extrai um pacote publicado com validação de caminhos")
    parser.add_argument("arquivo", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    extrair(args.arquivo, args.destino)


if __name__ == "__main__":
    main()
