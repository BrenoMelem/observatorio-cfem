"""Pacotes de Releases rejeitam entradas que escapariam da pasta (RN-VPU-03)."""

import io
import tarfile
from pathlib import Path

import pytest

from observatorio.publicacao.extrair_pacote import extrair


def _arquivo(caminho: Path, nome: str, *, link: bool = False) -> None:
    with tarfile.open(caminho, "w:gz") as pacote:
        membro = tarfile.TarInfo(nome)
        if link:
            membro.type = tarfile.SYMTYPE
            membro.linkname = "../fora.txt"
            pacote.addfile(membro)
        else:
            conteudo = b"seguro"
            membro.size = len(conteudo)
            pacote.addfile(membro, io.BytesIO(conteudo))


def test_extrai_arquivo_normal(tmp_path: Path) -> None:
    """RN-VPU-03: o pacote válido continua legível."""
    arquivo = tmp_path / "pacote.tar.gz"
    _arquivo(arquivo, "versoes/dados.json")
    extrair(arquivo, tmp_path / "destino")
    assert (tmp_path / "destino" / "versoes" / "dados.json").read_bytes() == b"seguro"


@pytest.mark.parametrize("nome,link", [("../fora.txt", False), ("/tmp/fora.txt", False), ("link", True)])
def test_rejeita_travessia_e_link(tmp_path: Path, nome: str, link: bool) -> None:
    """RN-VPU-03: caminhos externos e links falham antes de escrever."""
    arquivo = tmp_path / "pacote.tar.gz"
    _arquivo(arquivo, nome, link=link)
    with pytest.raises(ValueError, match="inseguro"):
        extrair(arquivo, tmp_path / "destino")
    assert not (tmp_path / "fora.txt").exists()
