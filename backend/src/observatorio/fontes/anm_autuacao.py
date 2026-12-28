"""Autuações da CFEM (ANM): só o nome do titular de cada CNPJ (decisão D4 de 23/12/2026, RN-CFE-18).

O arquivo de arrecadação traz o `CPF_CNPJ` e não o nome. O nome vem do `CFEM_Autuacao.csv` (arquivado nas
Releases `anm-*`, RN-TMP-18) quando o CNPJ aparece lá, como na `obcefem_api`. As autuações em si não são
publicadas aqui: são uma fonte própria, para depois (D5 do plano das páginas da CFEM).

O arquivo é latin-1, com `;`, espaços de preenchimento e aspas soltas dentro de nomes (`VEND"AGUA`), que um leitor
de CSV estrito recusa: a linha é separada pela sequência `";"`. Coluna ou quantidade de campos inesperada falha de
forma explícita (RN-VPU-04).
"""

import gzip
import re
from collections import Counter, defaultdict
from pathlib import Path

CABECALHO = (
    "ProcessoCobrança",
    "AnoPublicação",
    "MêsPublicação",
    "Tipo_PF_PJ",
    "CPF_CNPJ",
    "NomeTitular",
    "NúmeroAuto",
    "ProcessoMinerário",
    "Substância",
    "Município",
    "UF",
    "Valor",
)


def _campos(linha: str) -> list[str]:
    texto = linha.strip()
    if len(texto) < 2 or not (texto.startswith('"') and texto.endswith('"')):
        raise ValueError("Autuações da ANM: linha fora do formato esperado (RN-VPU-04)")
    return texto[1:-1].split('";"')


def nomes_por_cnpj(caminho: Path) -> dict[str, str]:
    """CNPJ (14 dígitos) → nome do titular; com mais de um nome, o mais frequente (empate: ordem alfabética)."""
    bruto = caminho.read_bytes()
    if caminho.suffix == ".gz":
        try:
            bruto = gzip.decompress(bruto)
        except (OSError, EOFError) as erro:
            raise ValueError("Autuações da ANM: arquivo compactado ilegível") from erro
    linhas = bruto.decode("latin-1").splitlines()
    if not linhas or tuple(_campos(linhas[0])) != CABECALHO:
        raise ValueError("Autuações da ANM: colunas alteradas ou arquivo vazio (RN-VPU-04)")
    documento, nome = CABECALHO.index("CPF_CNPJ"), CABECALHO.index("NomeTitular")
    contagem: dict[str, Counter[str]] = defaultdict(Counter)
    for numero, linha in enumerate(linhas[1:], 2):
        if not linha.strip():
            continue
        campos = _campos(linha)
        if len(campos) != len(CABECALHO):
            raise ValueError(f"Autuações da ANM: quantidade de colunas inválida na linha {numero}")
        cnpj, titular = campos[documento].strip(), " ".join(campos[nome].split())
        if re.fullmatch(r"\d{14}", cnpj) and titular:
            contagem[cnpj][titular] += 1
    return {cnpj: min(nomes, key=lambda n: (-nomes[n], n)) for cnpj, nomes in contagem.items()}
