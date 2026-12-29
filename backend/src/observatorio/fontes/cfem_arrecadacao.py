"""Fonte ANM: arquiva bruto e produz observações provisórias (RN-CFE-01/04/11).

Também soma o arquivo nacional por UF e ano, base dos totais do Pará da estimativa pela lei (RN-CFE-26).

Abre cada município e mês da RI por substância agrupada (RN-CFE-28) e titular (D4 de 23/12/2026) e
acumula o arquivo nacional por ano e mês, base das médias por município do Pará e do Brasil (RN-CFE-27).

Não homologa nem publica. A conversão latin-1 → UTF-8 antecede o Polars;
layout e conversões inválidas falham explicitamente (RN-VPU-04).
"""

import csv
import gzip
import hashlib
import json
import shutil
import ssl
import tempfile
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import polars as pl

from observatorio.modelo.lote import AcumuladoNacional, Lote
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MUNICIPIOS, MUNICIPIOS_FOCO

URL = "https://dadosabertos.anm.gov.br/CFEM/CFEM_Arrecadacao.csv"
CABECALHO = (
    "Ano",
    "Mês",
    "Processo",
    "AnoDoProcesso",
    "Tipo_PF_PJ",
    "CPF_CNPJ",
    "Substância",
    "UF",
    "CodigoMunicipio",
    "Município",
    "QuantidadeComercializada",
    "UnidadeDeMedida",
    "ValorRecolhido",
    "DataCriacao",
)

UFS_IBGE = dict(
    zip(
        (
            "11",
            "12",
            "13",
            "14",
            "15",
            "16",
            "17",
            "21",
            "22",
            "23",
            "24",
            "25",
            "26",
            "27",
            "28",
            "29",
            "31",
            "32",
            "33",
            "35",
            "41",
            "42",
            "43",
            "50",
            "51",
            "52",
            "53",
        ),
        (
            "RO",
            "AC",
            "AM",
            "RR",
            "PA",
            "AP",
            "TO",
            "MA",
            "PI",
            "CE",
            "RN",
            "PB",
            "PE",
            "AL",
            "SE",
            "BA",
            "MG",
            "ES",
            "RJ",
            "SP",
            "PR",
            "SC",
            "RS",
            "MS",
            "MT",
            "GO",
            "DF",
        ),
        strict=True,
    )
)
# Códigos oficiais cujo dígito foge do módulo 10, conforme o Manual da NF-e, § 8.2.2.
CODIGOS_IBGE_EXCEPCIONAIS = {
    codigo[:6]: codigo
    for codigo in (
        "4305871",
        "2201919",
        "2202251",
        "2201988",
        "2611533",
        "3117836",
        "3152131",
        "5203939",
        "5203962",
    )
}


def _codigo_coerente(codigo: str, uf: str) -> bool:
    """RN-CFE-27: o código municipal de sete dígitos deve ter dígito verificador e UF coerentes."""
    if (
        len(codigo) != 7
        or not codigo.isascii()
        or not codigo.isdecimal()
        or codigo[2:6] == "0000"
        or UFS_IBGE.get(codigo[:2]) != uf.strip().upper()
    ):
        return False
    if oficial := CODIGOS_IBGE_EXCEPCIONAIS.get(codigo[:6]):
        return codigo == oficial
    produtos = (int(digito) * peso for digito, peso in zip(codigo[:6], (1, 2, 1, 2, 1, 2), strict=True))
    soma = sum(p // 10 + p % 10 for p in produtos)
    return (soma + int(codigo[-1])) % 10 == 0


def hash_arquivo(arquivo: Path) -> str:
    with arquivo.open("rb") as entrada:
        return hashlib.file_digest(entrada, "sha256").hexdigest()


def baixar(pasta: Path, certificado: Path | None = None) -> Path:
    """GET com User-Agent e TLS verificado; bruto preservado (RN-FON-13, RN-TMP-18)."""
    pasta.mkdir(parents=True, exist_ok=True)
    contexto = ssl.create_default_context()
    if certificado:
        contexto.load_verify_locations(cafile=str(certificado))
    requisicao = Request(URL, headers={"User-Agent": "Mozilla/5.0 ObservatorioCFEM/1.0"})
    try:
        with urlopen(requisicao, timeout=120, context=contexto) as resposta:
            with tempfile.NamedTemporaryFile(dir=pasta, suffix=".download", delete=False) as saida:
                temporario = Path(saida.name)
                shutil.copyfileobj(resposta, saida)
            destino = pasta / (hash_arquivo(temporario) + ".csv")
            if destino.exists():
                temporario.unlink()
            else:
                temporario.rename(destino)
            meta = {
                "url": URL,
                "sha256": hash_arquivo(destino),
                "coletado_em": datetime.now(UTC).isoformat(),
                "last_modified": resposta.headers.get("Last-Modified"),
                "etag": resposta.headers.get("ETag"),
            }
            (pasta / (destino.stem + "-origem.json")).write_text(json.dumps(meta), encoding="utf-8")
            return destino
    except HTTPError as erro:
        raise ValueError(f"ANM respondeu HTTP {erro.code}; coleta não publicada") from erro


def descompactar(arquivo: Path, pasta: Path) -> Path:
    """RN-FON-13: o `.csv.gz` das Releases `anm-*` vira o CSV original, para o hash ser o da edição da ANM."""
    pasta.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=pasta, suffix=".download", delete=False) as saida:
        temporario = Path(saida.name)
        try:
            with gzip.open(arquivo, "rb") as entrada:
                shutil.copyfileobj(entrada, saida)
        except (OSError, EOFError) as erro:
            saida.close()
            temporario.unlink(missing_ok=True)
            raise ValueError("ANM: arquivo compactado ilegível") from erro
    return temporario


def _detalhar(recorte: pl.DataFrame, sha256: str, agora: str) -> tuple[Observacao, ...]:
    """RN-CFE-28, RN-CFE-11: soma por município, mês, substância sem "MINÉRIO DE" e CPF/CNPJ, como a ANM os publica.

    O nome do titular entra na validação, que tem o arquivo de autuações.
    """
    grupos = (
        recorte.with_columns(
            pl.col("Substância")
            .fill_null("")
            .str.strip_chars()
            .str.replace(r"^MINÉRIO DE\s+", "")
            .replace("", "NÃO INFORMADA")
            .alias("substancia"),
            pl.col("CPF_CNPJ").fill_null("").str.strip_chars().replace("", "não informado").alias("titular"),
        )
        .group_by("CodigoMunicipio", "Ano", "Mês", "substancia", "titular")
        .agg(
            pl.col("dinheiro").sum().alias("valor"), (pl.col("dinheiro") == 0).all().alias("zeros_explicitos")
        )
        .sort("CodigoMunicipio", "Ano", "Mês", "substancia", "titular")
    )
    saida: list[Observacao] = []
    for codigo, ano, mes, substancia, titular, soma, zeros_explicitos in grupos.iter_rows():
        valor = soma.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
        saida.append(
            Observacao(
                indicador="cfem_arrecadada_detalhada",
                municipio_id=codigo,
                municipio_nome=MUNICIPIOS[codigo],
                nivel_territorial="município",
                ano=int(ano),
                mes=int(mes),
                valor=valor,
                unidade="BRL nominal",
                natureza_valor=natureza_calculada(soma, valor, zero_da_fonte=zeros_explicitos),
                estado_validacao="provisório",
                fonte="ANM, CFEM_Arrecadacao.csv",
                edicao_fonte=sha256,
                atualizado_em=agora,
                versao_tratamento="1.0.0",
                substancia=substancia,
                titular_id=titular,
                titular_nome=titular,
            )
        )
    return tuple(saida)


def _acumular(por_municipio: pl.DataFrame) -> tuple[tuple[AcumuladoNacional, ...], dict[str, str]]:
    """RN-CFE-27: soma de janeiro a cada mês e municípios com valor no período, na RI, no Pará e no Brasil.

    Com e sem Parauapebas e Canaã. A linha sem código IBGE de 7 dígitos não entra numa média por município; a soma
    dela, por ano, volta à parte para o relatório.
    """
    chaves = ("CodigoMunicipio", "UF")
    pares = [
        (codigo, uf)
        for codigo, uf in por_municipio.select(chaves).unique().iter_rows()
        if isinstance(codigo, str) and isinstance(uf, str) and _codigo_coerente(codigo, uf)
    ]
    identificados = pl.DataFrame(pares, schema={"CodigoMunicipio": pl.String, "UF": pl.String}, orient="row")
    fora = (
        por_municipio.join(identificados, on=chaves, how="anti")
        .group_by("Ano")
        .agg(pl.col("total").sum())
        .sort("Ano")
    )
    sem_municipio = {
        str(ano): str(total.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
        for ano, total in fora.iter_rows()
    }
    com_valor = (
        por_municipio.join(identificados, on=chaves, how="semi")
        .with_columns(pl.col("UF").str.strip_chars().str.to_uppercase())
        .group_by("CodigoMunicipio", "UF", "Ano", "Mês")
        .agg(pl.col("total").sum())
        .filter(pl.col("total") != 0)
    ).with_columns(
        # O município conta uma vez no ano: no primeiro mês em que tem registro.
        (pl.col("Mês") == pl.col("Mês").min().over("CodigoMunicipio", "Ano")).alias("novo")
    )
    saida: list[AcumuladoNacional] = []
    territorios = {
        "RI": com_valor.filter(pl.col("CodigoMunicipio").is_in(list(MUNICIPIOS))),
        "15": com_valor.filter(pl.col("UF") == "PA"),
        "1": com_valor,
    }
    for territorio, do_territorio in territorios.items():
        anos = sorted(do_territorio["Ano"].unique().to_list())
        for sem_foco in (False, True):
            recorte = (
                do_territorio.filter(~pl.col("CodigoMunicipio").is_in(list(MUNICIPIOS_FOCO)))
                if sem_foco
                else do_territorio
            )
            mensal = {
                (int(ano), int(mes)): (total, tuple(novos))
                for ano, mes, total, novos in recorte.group_by("Ano", "Mês")
                .agg(pl.col("total").sum(), pl.col("CodigoMunicipio").filter(pl.col("novo")).sort())
                .iter_rows()
            }
            for ano in anos:
                soma, municipios = Decimal(0), 0
                for mes in range(1, 13):
                    total, novos = mensal.get((ano, mes), (Decimal(0), ()))
                    soma, municipios = soma + total, municipios + len(novos)
                    saida.append(AcumuladoNacional(territorio, ano, mes, sem_foco, soma, municipios, novos))
    return tuple(saida), sem_municipio


def converter(arquivo: Path, pasta_bruta: Path, origem: str = URL) -> Lote:
    """RN-CFE-11, RN-VPU-04/11: soma decimal sem deduplicar; só arredonda o grupo.

    RN-FON-13: `origem` é de onde os bytes vieram (a ANM ou a Release que arquivou a edição); aceita o
    CSV ou o `.csv.gz` da Release.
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
    # csv.reader confere também linhas curtas: Polars poderia completá-las com nulos.
    with (
        bruto.open(encoding="latin-1", newline="") as entrada,
        convertido.open("w", encoding="utf-8", newline="") as saida,
    ):
        leitor = csv.reader(entrada, strict=True)
        escritor = csv.writer(saida)
        if tuple(next(leitor, [])) != CABECALHO:
            raise ValueError("ANM: colunas alteradas ou arquivo vazio")
        escritor.writerow(CABECALHO)
        for numero, linha in enumerate(leitor, 2):
            if len(linha) != len(CABECALHO):
                raise ValueError(f"ANM: quantidade de colunas inválida na linha {numero}")
            escritor.writerow(linha)
    try:
        tabela = pl.scan_csv(convertido, schema={c: pl.String for c in CABECALHO})
        incorretas = (
            tabela.filter(
                pl.col("Ano").is_null()
                | pl.col("Mês").is_null()
                | ~pl.col("Ano").str.contains(r"^\d{4}$")
                | ~pl.col("Mês").str.contains(r"^(0?[1-9]|1[0-2])$")
                | pl.col("ValorRecolhido").is_null()
                | ~pl.col("ValorRecolhido").str.contains(r"^-?\d+(?:\.\d{3})*(?:,\d{1,4})?$")
            )
            .select(pl.len())
            .collect()
            .item()
        )
        if incorretas:
            raise ValueError("ANM: ano, mês ou valor inválido/nulo")
        tabela = tabela.with_columns(
            pl.col("Ano").cast(pl.Int64),
            pl.col("Mês").cast(pl.Int64),
            pl.col("ValorRecolhido")
            .str.replace_all(".", "", literal=True)
            .str.replace(",", ".", literal=True)
            .cast(pl.Decimal(38, 4))
            .alias("dinheiro"),
        )
        # Uma só passada pelo arquivo: por município, ano e mês; o nacional, o por UF e as médias saem dessa soma.
        por_municipio = (
            tabela.group_by("UF", "CodigoMunicipio", "Ano", "Mês")
            .agg(pl.len().alias("registros"), pl.col("dinheiro").sum().alias("total"))
            .collect()
        )
        nacional = por_municipio.group_by("UF", "Ano", "Mês").agg(pl.col("registros", "total").sum())
        acumulados, sem_municipio = _acumular(por_municipio)
        recorte = tabela.filter(
            pl.col("CodigoMunicipio").is_in(list(MUNICIPIOS)) & (pl.col("Ano") >= 2003)
        ).collect()
        if recorte.filter(pl.col("UF") != "PA").height:
            raise ValueError("Código municipal da RI com UF incompatível")
        duplicatas = recorte.height - recorte.unique(subset=list(CABECALHO)).height
        mensal = (
            recorte.group_by("CodigoMunicipio", "Ano", "Mês")
            .agg(
                pl.col("dinheiro").sum().alias("valor"),
                (pl.col("dinheiro") == 0).all().alias("zeros_explicitos"),
            )
            .sort("CodigoMunicipio", "Ano", "Mês")
        )
        agora = datetime.now(UTC).isoformat()
        observacoes: list[Observacao] = []
        municipais: dict[tuple[str, int, int], Decimal] = {}
        for codigo, ano, mes, soma, zeros_explicitos in mensal.iter_rows():
            if not isinstance(soma, Decimal) or not isinstance(codigo, str):
                raise TypeError("Tipo monetário/municipal inesperado no Polars")
            valor = soma.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
            municipais[(codigo, int(ano), int(mes))] = soma
            observacoes.append(
                Observacao(
                    indicador="cfem_arrecadada",
                    municipio_id=codigo,
                    municipio_nome=MUNICIPIOS[codigo],
                    nivel_territorial="município",
                    ano=int(ano),
                    mes=int(mes),
                    valor=valor,
                    unidade="BRL nominal",
                    natureza_valor=natureza_calculada(soma, valor, zero_da_fonte=zeros_explicitos),
                    estado_validacao="provisório",
                    fonte="ANM, CFEM_Arrecadacao.csv",
                    edicao_fonte=sha256,
                    atualizado_em=agora,
                    versao_tratamento="1.0.0",
                )
            )
        totais: dict[str, Decimal] = {}
        totais_uf: dict[str, Decimal] = {}
        registros_mensais: dict[str, int] = {}
        for uf, ano, mes, quantidade, total in nacional.iter_rows():
            if not isinstance(total, Decimal):
                raise TypeError("Total nacional sem tipo decimal")
            totais[str(ano)] = totais.get(str(ano), Decimal(0)) + total
            registros_mensais[f"{ano}:{mes}"] = registros_mensais.get(f"{ano}:{mes}", 0) + int(quantidade)
            if isinstance(uf, str) and uf.strip():
                chave_uf = f"{uf.strip()}:{ano}"
                totais_uf[chave_uf] = totais_uf.get(chave_uf, Decimal(0)) + total
        registros_municipais = {
            f"{codigo}:{ano}": int(quantidade)
            for codigo, ano, quantidade in recorte.group_by("CodigoMunicipio", "Ano").len().iter_rows()
        }
        return Lote(
            tuple(observacoes),
            bruto,
            sha256,
            agora,
            origem,
            sum(registros_mensais.values()),
            recorte.height,
            duplicatas,
            registros_municipais,
            registros_mensais,
            {a: str(v.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)) for a, v in totais.items()},
            {"municipios": list(MUNICIPIOS), "ano_inicio": 2003, "UF": "PA"},
            totais_por_uf={
                chave: str(valor.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
                for chave, valor in sorted(totais_uf.items())
            },
            detalhe=_detalhar(recorte, sha256, agora),
            acumulados=acumulados,
            sem_municipio=sem_municipio,
            totais_municipais_exatos=municipais,
            totais_nacionais_exatos=totais,
            totais_por_uf_exatos=totais_uf,
        )
    except pl.exceptions.PolarsError as erro:
        raise ValueError("ANM: falha explícita de leitura/conversão tabular") from erro
