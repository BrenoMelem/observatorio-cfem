"""Fonte ANM: CFEM recebida pelos 12 municípios da RI, por mês e categoria (RN-CFE-10, exceção de 20/12/2026).

Lê o `CFEM_Distribuicao.csv` (o `distribuicao.csv.gz` das Releases `anm-*`, RN-TMP-18) e produz o indicador
`cfem_recebida`, ainda `provisório`, com a categoria `produtor` (tipo `Produtor`) e `afetado` (a soma dos
subtipos de `Afetado`, 2019 a 2022). As duas nunca se somam, e a modalidade `-` (estados) fica fora. A soma é
decimal por município, ano, mês e categoria, arredondada ao centavo só no fim (RN-CFE-11).

Linhas com valor zero (RN-CFE-07, exceção de 19/12/2026) não contam como registro no volume (RN-CFE-06) nem
na checagem "a série não encolheu" (RN-VPU-02); o mês de um município só com linhas zeradas sai como zero real.
Município sem linha no mês fica ausente, sem linha publicada (RN-CFE-07). Em 2022 e 2023 o mês é o do
lançamento no arquivo, e a observação leva o aviso (RN-CFE-08, exceção de 19/12/2026).

O arquivo é latin-1 com vírgula decimal: vira UTF-8 antes do polars (ADR-018). Colunas diferentes das
esperadas, linha curta ou valor ilegível falham de forma explícita (RN-VPU-04). Não aprova nem publica.
"""

import csv
import shutil
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import polars as pl

from observatorio.fontes.cfem_arrecadacao import descompactar, hash_arquivo
from observatorio.modelo.lote import Lote
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MUNICIPIOS

URL = "https://dadosabertos.anm.gov.br/CFEM/CFEM_Distribuicao.csv"
FONTE = "ANM, CFEM_Distribuicao.csv"
INDICADOR = "cfem_recebida"
CABECALHO = (
    "NúmeroDeDistribuição",
    "Ano",
    "Mês",
    "Ente",
    "SiglaEstado",
    "CodigoEnte",
    "NomeEnte",
    "TipoDistribuição",
    "Substância",
    "TipoAfetamento",
    "Valor",
    "DataCriacao",
)
SEM_REMESSA = tuple(c for c in CABECALHO if c not in ("NúmeroDeDistribuição", "DataCriacao"))
CATEGORIAS: dict[str, tuple[str, str]] = {
    "Produtor": ("produtor", "Produtor"),
    "Afetado": ("afetado", "Afetado"),
}
"""TipoDistribuição → (categoria, nome da categoria) (RN-CFE-10); a modalidade `-` é só de estados."""
AVISO_LANCAMENTO = (
    "mês do lançamento no arquivo da ANM, não o da competência: em 2022 tudo aparece em janeiro; em 2023 "
    "faltam meses e outubro reúne duas remessas"
)
ANOS_DO_LANCAMENTO = frozenset({2022, 2023})
VERSAO_TRATAMENTO = "1.1.0"
"""RN-CFE-08, exceção de 19/12/2026: anos publicados como vêm, com `AVISO_LANCAMENTO`."""
CENTAVO = Decimal(".01")


def _centavos(valor: Decimal) -> str:
    return str(valor.quantize(CENTAVO, rounding=ROUND_HALF_UP))


def _para_utf8(bruto: Path, convertido: Path) -> None:
    """ADR-018 e RN-VPU-04: latin-1 → UTF-8, conferindo o cabeçalho e o número de colunas de cada linha."""
    with (
        bruto.open(encoding="latin-1", newline="") as entrada,
        convertido.open("w", encoding="utf-8", newline="") as saida,
    ):
        leitor = csv.reader(entrada, strict=True)
        escritor = csv.writer(saida)
        if tuple(next(leitor, [])) != CABECALHO:
            raise ValueError("ANM, distribuição: colunas alteradas ou arquivo vazio (RN-VPU-04)")
        escritor.writerow(CABECALHO)
        for numero, linha in enumerate(leitor, 2):
            if len(linha) != len(CABECALHO):
                raise ValueError(f"ANM, distribuição: quantidade de colunas inválida na linha {numero}")
            escritor.writerow(linha)


def converter(arquivo: Path, pasta_bruta: Path, origem: str = URL) -> Lote:
    """RN-CFE-10/11, RN-CFE-07 (zeros), RN-VPU-04/11: observações de `cfem_recebida` e contagens nacionais.

    RN-FON-13: `origem` é de onde os bytes vieram (a ANM ou a Release que arquivou a edição); aceita o CSV ou o
    `.csv.gz` da Release, e o SHA-256 é sempre o do CSV. RN-VPU-11: linha repetida em todas as colunas é somada e
    contada; linhas iguais salvo `NúmeroDeDistribuição` e `DataCriacao` são remessas diferentes, não duplicatas.
    """
    pasta_bruta.mkdir(parents=True, exist_ok=True)
    if arquivo.suffix == ".gz":
        descompactado = descompactar(arquivo, pasta_bruta)
        try:
            return converter(descompactado, pasta_bruta, origem)
        finally:
            descompactado.unlink(missing_ok=True)
    sha256 = hash_arquivo(arquivo)
    bruto = pasta_bruta / f"{sha256}.csv"
    if not bruto.exists():
        shutil.copyfile(arquivo, bruto)
    elif hash_arquivo(bruto) != sha256:
        raise ValueError("Arquivo bruto arquivado foi alterado")
    convertido = pasta_bruta / f"{sha256}.utf8.csv"
    _para_utf8(bruto, convertido)
    try:
        return _ler(convertido, bruto, sha256, origem)
    except pl.exceptions.PolarsError as erro:
        raise ValueError("ANM, distribuição: falha explícita de leitura/conversão tabular") from erro
    finally:
        convertido.unlink(missing_ok=True)


def _ler(convertido: Path, bruto: Path, sha256: str, origem: str) -> Lote:
    tabela = pl.scan_csv(convertido, schema={c: pl.String for c in CABECALHO})
    incorretas = (
        tabela.filter(
            pl.col("Ano").is_null()
            | pl.col("Mês").is_null()
            | ~pl.col("Ano").str.contains(r"^\d{4}$")
            | ~pl.col("Mês").str.contains(r"^(0?[1-9]|1[0-2])$")
            | pl.col("Valor").is_null()
            | ~pl.col("Valor").str.contains(r"^-?(?:\d+|\d*,\d+)$")
            | pl.col("TipoDistribuição").is_null()
            | pl.col("Ente").is_null()
        )
        .select(pl.len())
        .collect()
        .item()
    )
    if incorretas:
        raise ValueError("ANM, distribuição: ano, mês, valor, ente ou tipo inválido/nulo (RN-VPU-04)")
    tabela = tabela.with_columns(
        pl.col("Ano").cast(pl.Int64),
        pl.col("Mês").cast(pl.Int64),
        pl.col("Valor")
        .str.replace(r"^(-?),", "${1}0,")
        .str.replace(",", ".", literal=True)
        .cast(pl.Decimal(38, 19))
        .alias("dinheiro"),
    ).with_columns((pl.col("dinheiro") != 0).alias("registro"))
    nacional = (
        tabela.group_by("Ano", "Mês")
        .agg(
            pl.len().alias("linhas"),
            pl.col("registro").sum().alias("registros"),
            pl.col("dinheiro").sum().alias("total"),
            pl.col("dinheiro")
            .filter((pl.col("TipoDistribuição") == "Produtor") & pl.col("Ente").str.starts_with("Munic"))
            .sum()
            .alias("produtor"),
        )
        .collect()
    )
    recorte = tabela.filter(pl.col("CodigoEnte").is_in(list(MUNICIPIOS))).collect()
    if recorte.filter((pl.col("SiglaEstado") != "PA") | ~pl.col("Ente").str.starts_with("Munic")).height:
        raise ValueError("ANM, distribuição: código municipal da RI com UF ou ente incompatível")
    desconhecidos = sorted(set(recorte["TipoDistribuição"].unique()) - set(CATEGORIAS))
    if desconhecidos:
        raise ValueError(
            f"ANM, distribuição: tipo de distribuição desconhecido na RI: {desconhecidos} (RN-VPU-04)"
        )
    duplicatas = recorte.height - recorte.unique(subset=list(CABECALHO)).height
    entre_remessas = recorte.height - recorte.unique(subset=list(SEM_REMESSA)).height - duplicatas
    mensal = (
        recorte.group_by("CodigoEnte", "Ano", "Mês", "TipoDistribuição")
        .agg(pl.col("dinheiro").sum().alias("valor"), pl.col("registro").any())
        .sort("CodigoEnte", "Ano", "Mês", "TipoDistribuição")
    )
    agora = datetime.now(UTC).isoformat()
    observacoes: list[Observacao] = []
    for codigo, ano, mes, tipo, soma, tem_valor_nao_zero in mensal.iter_rows():
        if not isinstance(soma, Decimal) or not isinstance(codigo, str):
            raise TypeError("Tipo monetário/municipal inesperado no Polars")
        valor = soma.quantize(CENTAVO, rounding=ROUND_HALF_UP)
        categoria, categoria_nome = CATEGORIAS[str(tipo)]
        observacoes.append(
            Observacao(
                indicador=INDICADOR,
                municipio_id=codigo,
                municipio_nome=MUNICIPIOS[codigo],
                nivel_territorial="município",
                ano=int(ano),
                mes=int(mes),
                valor=valor,
                unidade="BRL nominal",
                natureza_valor=natureza_calculada(soma, valor, zero_da_fonte=not tem_valor_nao_zero),
                estado_validacao="provisório",
                fonte=FONTE,
                edicao_fonte=sha256,
                atualizado_em=agora,
                versao_tratamento=VERSAO_TRATAMENTO,
                categoria=categoria,
                categoria_nome=categoria_nome,
                aviso=AVISO_LANCAMENTO if int(ano) in ANOS_DO_LANCAMENTO else None,
            )
        )
    totais: dict[str, Decimal] = {}
    produtor: dict[str, Decimal] = {}
    registros_mensais: dict[str, int] = {}
    linhas_lidas = 0
    for ano, mes, linhas, registros, total, total_produtor in nacional.iter_rows():
        if not isinstance(total, Decimal) or not isinstance(total_produtor, Decimal | None):
            raise TypeError("Total nacional sem tipo decimal")
        totais[str(ano)] = totais.get(str(ano), Decimal(0)) + total
        produtor[str(ano)] = produtor.get(str(ano), Decimal(0)) + (total_produtor or Decimal(0))
        linhas_lidas += int(linhas)
        if registros:
            registros_mensais[f"{ano}:{mes}"] = int(registros)
    registros_municipais = {
        f"{codigo}:{ano}": int(quantidade)
        for codigo, ano, quantidade in recorte.filter(pl.col("registro"))
        .group_by("CodigoEnte", "Ano")
        .len()
        .iter_rows()
    }
    return Lote(
        tuple(observacoes),
        bruto,
        sha256,
        agora,
        origem,
        linhas_lidas,
        recorte.height,
        duplicatas,
        registros_municipais,
        registros_mensais,
        {a: _centavos(v) for a, v in sorted(totais.items())},
        {
            "municipios": list(MUNICIPIOS),
            "UF": "PA",
            "tipos": {tipo: categoria for tipo, (categoria, _) in CATEGORIAS.items()},
            "fora": "modalidade '-' (só estados) e demais municípios",
        },
        totais_produtor={a: _centavos(v) for a, v in sorted(produtor.items())},
        linhas_zeradas=linhas_lidas - sum(registros_mensais.values()),
        repeticoes_entre_remessas=entre_remessas,
    )
