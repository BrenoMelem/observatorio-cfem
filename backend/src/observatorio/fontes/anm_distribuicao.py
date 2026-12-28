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
from collections.abc import Collection
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from statistics import median

import polars as pl

PARTE_MINIMA_PRODUTOR = Decimal("0.5")
COLUNAS = ("ano", "ente", "codigoente", "tipodistribuicao", "valor")  # nomes normalizados (RN-VPU-04)
ZERO = Decimal(0)


def _normalizar_coluna(nome: str) -> str:
    """`TipoDistribuição` → `tipodistribuicao`: sem acento, caixa nem pontuação."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", sem_acento.lower())


def _tabela(caminho: Path, colunas: tuple[str, ...]) -> pl.DataFrame:
    """RN-VPU-04, ADR-018: as colunas pedidas, com o nome normalizado e os valores como no arquivo."""
    bruto = caminho.read_bytes()
    if caminho.suffix == ".gz":
        bruto = gzip.decompress(bruto)
    texto = bruto.decode("latin-1").encode("utf-8")  # ADR-018: latin-1 vira UTF-8 antes do polars
    tabela = pl.read_csv(io.BytesIO(texto), infer_schema=False)
    mapa = {_normalizar_coluna(c): c for c in tabela.columns}
    faltam = [c for c in colunas if c not in mapa]
    if faltam:
        raise ValueError(f"Layout da distribuição da ANM alterado: faltam {', '.join(faltam)} (RN-VPU-04)")
    return tabela.select(pl.col(mapa[c]).alias(c) for c in colunas)


def ler(caminho: Path) -> dict[tuple[str, int], tuple[Decimal, Decimal]]:
    """(código IBGE, ano) → (CFEM recebida como produtor, como afetado), só das linhas de município."""
    tabela = (
        _tabela(caminho, COLUNAS)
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


def maiores_recebedores(
    caminho: Path, quantidade: int, fora: Collection[str]
) -> tuple[int, list[tuple[str, str, str, Decimal]]]:
    """RN-TER-09: o último ano com os 12 meses e os municípios que mais receberam CFEM como `Produtor` nele.

    Devolve (código IBGE, nome na ANM, UF, valor ao centavo), do maior para o menor, sem os municípios de `fora`. O mês só
    conta com volume suficiente no arquivo nacional, pelo critério da RN-CFE-06; linha com valor zero não conta.
    """
    tabela = _tabela(caminho, (*COLUNAS, "mes", "siglaestado", "nomeente")).with_columns(
        pl.col("valor").str.replace(",", ".", literal=True).cast(pl.Decimal(38, 19)).alias("valor"),
        pl.col("ano").cast(pl.Int64),
        pl.col("mes").cast(pl.Int64),
    )
    registros = {
        (ano, mes): n
        for ano, mes, n in tabela.filter(pl.col("valor") != 0).group_by("ano", "mes").len().iter_rows()
    }
    completos = [ano for ano in {a for a, _ in registros} if _ano_completo(registros, ano)]
    if not completos:
        raise ValueError("Distribuição da ANM sem nenhum ano com os 12 meses (RN-TER-09, RN-CFE-06)")
    ultimo = max(completos)
    soma = (
        tabela.filter(
            (pl.col("ano") == ultimo)
            & (pl.col("tipodistribuicao") == "Produtor")
            & pl.col("ente").str.to_lowercase().str.starts_with("munic")
            & ~pl.col("codigoente").is_in(list(fora))
        )
        .group_by("codigoente", "siglaestado")
        .agg(pl.col("valor").sum(), pl.col("nomeente").first())
        .sort("valor", "codigoente", descending=[True, False])
        .head(quantidade)
    )
    return ultimo, [
        (str(codigo), str(nome), str(uf), Decimal(valor).quantize(Decimal("0.01"), ROUND_HALF_UP))
        for codigo, uf, valor, nome in soma.iter_rows()
    ]


def _ano_completo(registros: dict[tuple[int, int], int], ano: int) -> bool:
    """RN-CFE-06: os 12 meses com registro e, no último ano, cada um com 50% da mediana dos anos anteriores."""
    volumes = [registros.get((ano, mes), 0) for mes in range(1, 13)]
    if ano != max(a for a, _ in registros):
        return all(volumes)
    historico = [n for (a, _), n in registros.items() if a < ano]
    return all(v > 0 and v >= (median(historico) * 0.5 if historico else 0) for v in volumes)
