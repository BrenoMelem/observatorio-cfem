"""Lê as planilhas de população do FTP do IBGE: estimativas, Censo 2022 e relação de 2023 (RN-VPU-04, RN-FNT-19).

Os arquivos mudam de nome e de formato a cada ano (xls dentro de zip até 2014, depois xls ou xlsx), mas a tabela
municipal tem sempre as mesmas cinco primeiras colunas: UF, código da UF, código do município, nome e população.
Até 2006 o código do município vem sem o dígito verificador. O município é achado pelo código e conferido pelo
nome (RN-TER-07).
"""

import io
import re
import unicodedata
from collections.abc import Mapping
from zipfile import BadZipFile, ZipFile

from observatorio.modelo.territorios import MUNICIPIOS

UFS = {"15": "PA", "31": "MG"}
"""Código → sigla das UFs lidas: o Pará da RI e, no grupo dos maiores mineradores (RN-TER-09), Minas Gerais."""
ULTIMO_ANO_SEM_DIGITO = 2006
GRAFIAS = {"1502954": ("Eldorado dos Carajás",)}
"""Grafias que o IBGE usou além da oficial: Eldorado dos Carajás, nas tabelas até 2015."""
TABELA_CENSO = "tabela_2_1_{uf}.xlsx"

Linhas = list[tuple[object, ...]]


def sem_acento(texto: object) -> str:
    """RN-TER-07: compara nomes sem acento e sem diferença de caixa."""
    return unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().casefold().strip()


def _abas(corpo: bytes, onde: str) -> dict[str, Linhas]:
    """As abas de um xls ou xlsx; as duas bibliotecas são do extra `coleta` (ADR-013)."""
    try:
        if corpo[:4] == b"PK\x03\x04":
            from openpyxl import load_workbook

            livro = load_workbook(io.BytesIO(corpo), read_only=True, data_only=True)
            return {aba.title: [tuple(r) for r in aba.iter_rows(values_only=True)] for aba in livro}
        import xlrd

        antigo = xlrd.open_workbook(file_contents=corpo)
        return {a.name: [tuple(a.row_values(i)) for i in range(a.nrows)] for a in antigo.sheets()}
    except Exception as erro:
        raise ValueError(f"População: planilha ilegível em {onde} (RN-VPU-04)") from erro


def _planilha(corpo: bytes, onde: str, membro: str | None = None) -> bytes:
    """O xls ou xlsx de dentro do zip; um xlsx também é zip e volta como está."""
    if corpo[:4] != b"PK\x03\x04":
        return corpo
    try:
        with ZipFile(io.BytesIO(corpo)) as pacote:
            if "[Content_Types].xml" in pacote.namelist():
                return corpo
            nomes = [
                n for n in pacote.namelist() if n.endswith((".xls", ".xlsx")) and (not membro or n == membro)
            ]
            if len(nomes) != 1:
                raise ValueError(f"População: {len(nomes)} planilhas no zip de {onde} (RN-VPU-04)")
            return pacote.read(nomes[0])
    except BadZipFile as erro:
        raise ValueError(f"População: zip ilegível em {onde} (RN-VPU-04)") from erro


def _inteiro(celula: object, onde: str) -> int:
    if isinstance(celula, bool) or not isinstance(celula, int | float) or celula != int(celula):
        raise ValueError(f"População: valor inesperado {celula!r} em {onde} (RN-VPU-04)")
    return int(celula)


def _numero(celula: object) -> int | None:
    texto = str(celula).strip()
    return int(float(texto)) if re.fullmatch(r"\d+(\.0)?", texto) else None


def _ufs(municipios: Mapping[str, str]) -> dict[str, str]:
    """RN-TER-07: código → sigla das UFs dos municípios pedidos."""
    codigos = {c[:2] for c in municipios}
    if fora := sorted(codigos - UFS.keys()):
        raise ValueError(f"População: UF {fora} sem sigla conhecida para ler as tabelas do IBGE (RN-TER-07)")
    return {c: UFS[c] for c in sorted(codigos)}


def _conferir(valores: dict[str, int], onde: str, municipios: Mapping[str, str]) -> dict[str, int]:
    if faltam := sorted(set(municipios) - set(valores)):
        raise ValueError(f"População: {onde} sem os municípios {faltam} (RN-FNT-19)")
    return {codigo: valores[codigo] for codigo in municipios}


def ler_municipios(
    corpo: bytes,
    titulo: str,
    onde: str,
    *,
    com_digito: bool = True,
    municipios: Mapping[str, str] = MUNICIPIOS,
) -> dict[str, int]:
    """RN-VPU-04, RN-FNT-19: a população dos municípios pedidos (os 12 da RI) na tabela municipal do IBGE.

    `titulo`: texto que as primeiras linhas da aba têm de trazer (o ano, por exemplo), para não ler a tabela errada.
    """
    ufs = _ufs(municipios)
    codigos = {(c[:2], int(c[2:] if com_digito else c[2:6])): c for c in municipios}
    achados: list[dict[str, int]] = []
    for linhas in _abas(_planilha(corpo, onde), onde).values():
        topo = sem_acento(" ".join(str(c) for linha in linhas[:8] for c in linha if c is not None))
        if "cod" not in topo or "munic" not in topo:
            continue  # a aba do Brasil e das UFs
        if sem_acento(titulo) not in topo:
            raise ValueError(f"População: a tabela de {onde} não traz {titulo!r} no título (RN-VPU-04)")
        valores: dict[str, int] = {}
        for linha in linhas:
            if len(linha) < 5:
                continue
            uf = str(_numero(linha[1]))
            if ufs.get(uf) != str(linha[0]).strip():
                continue
            codigo = codigos.get((uf, _numero(linha[2]) or 0))
            if codigo is None:
                continue
            if sem_acento(linha[3]) not in {
                sem_acento(n) for n in (municipios[codigo], *GRAFIAS.get(codigo, ()))
            }:
                raise ValueError(f"População: {codigo} como {linha[3]!r} em {onde} (RN-TER-07)")
            if codigo in valores:
                raise ValueError(f"População: {codigo} repetido em {onde} (RN-FNT-19)")
            valores[codigo] = _inteiro(linha[4], f"{onde}, {codigo}")
        achados.append(valores)
    if len(achados) != 1:
        raise ValueError(f"População: {len(achados)} tabelas de municípios em {onde} (RN-VPU-04)")
    return _conferir(achados[0], onde, municipios)


def ler_censo(corpo: bytes, onde: str, municipios: Mapping[str, str] = MUNICIPIOS) -> dict[str, int]:
    """RN-IND-12: a primeira apuração do Censo 2022, nas tabelas das UFs, que trazem só o nome do município."""
    valores: dict[str, int] = {}
    for codigo_uf, uf in _ufs(municipios).items():
        abas = _abas(_planilha(corpo, onde, TABELA_CENSO.format(uf=uf)), onde)
        linhas = next(iter(abas.values()))
        if len(linhas) < 5 or linhas[2][1] != "2022" or linhas[3][1] != "População residente (Pessoas)":
            raise ValueError(f"População: cabeçalho inesperado em {onde} (RN-VPU-04)")
        nomes = {
            f"{sem_acento(nome)} ({uf.lower()})": codigo
            for codigo, nome in municipios.items()
            if codigo.startswith(codigo_uf)
        }
        for linha in linhas[4:]:
            codigo = nomes.get(sem_acento(linha[0]))
            if codigo is None:
                continue
            if codigo in valores:
                raise ValueError(f"População: {codigo} repetido em {onde} (RN-FNT-19)")
            valores[codigo] = _inteiro(linha[1], f"{onde}, {codigo}")
    return _conferir(valores, onde, municipios)
