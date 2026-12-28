"""Distribuição da CFEM da ANM: produtor e não produtor por município e ano (RN-CFE-24, 05/12/2026).

Leva ao produto o passo 2b do notebook `scripts/financas/cfem_siconfi_municipios.ipynb`: o arquivo
`CFEM_Distribuicao.csv` (o mesmo arquivado nas Releases `anm-*`, RN-TMP-18) só classifica os municípios;
receita e despesa continuam vindo do SICONFI. Produtor no ano é o município que recebeu ao menos 50% da sua
CFEM na modalidade `Produtor`; não produtor, o que recebeu CFEM abaixo desse limite. Desde 2023 o arquivo só
traz `Produtor` (RN-CFE-10), e por isso não há não produtores nesses anos.

O arquivo é latin-1 com vírgula decimal: é convertido para UTF-8 antes da leitura em polars (ADR-018), e o
valor é somado em decimal (RN-CFE-11). Coluna esperada ausente falha de forma explícita (RN-VPU-04).
"""

import gzip
import io
import re
import unicodedata
from decimal import Decimal
from pathlib import Path

import polars as pl

PARTE_MINIMA_PRODUTOR = Decimal("0.5")
COLUNAS = ("ano", "ente", "codigoente", "tipodistribuicao", "valor")  # nomes normalizados (RN-VPU-04)
ZERO = Decimal(0)


def _normalizar_coluna(nome: str) -> str:
    """`TipoDistribuição` → `tipodistribuicao`: sem acento, caixa nem pontuação."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", sem_acento.lower())


def ler(caminho: Path) -> dict[tuple[str, int], tuple[Decimal, Decimal]]:
    """(código IBGE, ano) → (CFEM recebida como produtor, como afetado), só das linhas de município."""
    bruto = caminho.read_bytes()
    if caminho.suffix == ".gz":
        bruto = gzip.decompress(bruto)
    texto = bruto.decode("latin-1").encode("utf-8")  # ADR-018: latin-1 vira UTF-8 antes do polars
    tabela = pl.read_csv(io.BytesIO(texto), infer_schema=False)
    mapa = {_normalizar_coluna(c): c for c in tabela.columns}
    faltam = [c for c in COLUNAS if c not in mapa]
    if faltam:
        raise ValueError(f"Layout da distribuição da ANM alterado: faltam {', '.join(faltam)} (RN-VPU-04)")
    tabela = (
        tabela.select(pl.col(mapa[c]).alias(c) for c in COLUNAS)
        .filter(pl.col("ente").str.to_lowercase().str.starts_with("munic"))
        .with_columns(
            pl.col("tipodistribuicao").str.to_lowercase().str.slice(0, 4).alias("tipo"),
            pl.col("valor").str.replace(",", ".", literal=True).cast(pl.Decimal(38, 19)).alias("valor"),
        )
        .filter(pl.col("tipo").is_in(["prod", "afet"]) & pl.col("codigoente").str.contains(r"^\d{7}$"))
        .group_by("codigoente", "ano", "tipo")
        .agg(pl.col("valor").sum())
    )
    saida: dict[tuple[str, int], tuple[Decimal, Decimal]] = {}
    for codigo, ano, tipo, valor in tabela.iter_rows():
        produtor, afetado = saida.get((str(codigo), int(ano)), (ZERO, ZERO))
        if tipo == "prod":
            produtor += Decimal(valor)
        else:
            afetado += Decimal(valor)
        saida[(str(codigo), int(ano))] = (produtor, afetado)
    return saida


def classe(produtor: Decimal, afetado: Decimal) -> str:
    """RN-CFE-24 (05/12/2026): `produtor` com ao menos 50% como produtor, `nao_produtor` abaixo disso."""
    total = produtor + afetado
    if total <= 0:
        return "sem_registro_anm"
    return "produtor" if produtor > 0 and produtor / total >= PARTE_MINIMA_PRODUTOR else "nao_produtor"


def classes(recebida: dict[tuple[str, int], tuple[Decimal, Decimal]]) -> dict[tuple[str, int], str]:
    """Classe de cada município e ano com registro na distribuição da ANM, a partir do que `ler` devolve."""
    return {chave: classe(*valores) for chave, valores in recebida.items()}
