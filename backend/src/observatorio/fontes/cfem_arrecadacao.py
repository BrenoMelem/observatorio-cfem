"""Fonte ANM: arquiva bruto e produz observações provisórias (RN-CFE-01/04/11).

Também soma o arquivo nacional por UF e ano, base dos totais do Pará da estimativa pela lei (RN-CFE-26).

Abre cada município e mês da RI por substância agrupada (RN-CFE-28) e titular (D4 de 23/12/2026) e
acumula o arquivo nacional por ano e mês, base das médias por município do Pará e do Brasil (RN-CFE-27), também por
substância e por período de vários anos, e do ranking dos 12 municípios no Pará e no Brasil.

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
from bisect import bisect_right
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import polars as pl

from observatorio.modelo.lote import AcumuladoNacional, Lote, PosicaoNoRanking
from observatorio.modelo.observacao import TIPO_NA_ANM, Observacao, natureza_calculada
from observatorio.modelo.territorios import (
    MAIORES_MINERADORES_PARA,
    MINERADORES_DO_PARA_SEM_FOCO,
    MUNICIPIOS,
    MUNICIPIOS_FOCO,
)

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


SUBSTANCIA = (
    pl.col("Substância")
    .fill_null("")
    .str.strip_chars()
    .str.replace(r"^MINÉRIO DE\s+", "")
    .replace("", "NÃO INFORMADA")
)
"""RN-CFE-28: a substância agrupada, sem o prefixo "MINÉRIO DE"."""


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

    O nome do titular entra na validação, que tem o arquivo de autuações. O tipo é o da coluna `Tipo_PF_PJ` (RN-CFE-18);
    linhas somadas com tipos diferentes ficam sem tipo.
    """
    grupos = (
        recorte.with_columns(
            SUBSTANCIA.alias("substancia"),
            pl.col("CPF_CNPJ").fill_null("").str.strip_chars().replace("", "não informado").alias("titular"),
        )
        .group_by("CodigoMunicipio", "Ano", "Mês", "substancia", "titular")
        .agg(
            pl.col("dinheiro").sum().alias("valor"),
            (pl.col("dinheiro") == 0).all().alias("zeros_explicitos"),
            pl.col("Tipo_PF_PJ").fill_null("").str.strip_chars().unique().alias("tipos"),
        )
        .sort("CodigoMunicipio", "Ano", "Mês", "substancia", "titular")
    )
    saida: list[Observacao] = []
    for codigo, ano, mes, substancia, titular, soma, zeros_explicitos, tipos in grupos.iter_rows():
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
                titular_tipo=TIPO_NA_ANM.get(tipos[0]) if len(tipos) == 1 else None,
            )
        )
    return tuple(saida)


CHAVES_MUNICIPAIS = ("CodigoMunicipio", "UF")


def _municipios_validos(tabela: pl.DataFrame) -> pl.DataFrame:
    """RN-CFE-27: pares de município e UF com código IBGE coerente."""
    pares = [
        (codigo, uf)
        for codigo, uf in tabela.select(CHAVES_MUNICIPAIS).unique().iter_rows()
        if isinstance(codigo, str) and isinstance(uf, str) and _codigo_coerente(codigo, uf)
    ]
    return pl.DataFrame(pares, schema={"CodigoMunicipio": pl.String, "UF": pl.String}, orient="row")


def _identificados(tabela: pl.DataFrame, validos: pl.DataFrame, extra: tuple[str, ...] = ()) -> pl.DataFrame:
    """RN-CFE-27: as somas municipais diferentes de zero após normalizar a UF."""
    return (
        tabela.join(validos, on=CHAVES_MUNICIPAIS, how="semi")
        .with_columns(pl.col("UF").str.strip_chars().str.to_uppercase())
        .group_by("CodigoMunicipio", "UF", "Ano", "Mês", *extra)
        .agg(pl.col("total").sum())
        .filter(pl.col("total") != 0)
    )


def _recortes(tabela: pl.DataFrame) -> Iterator[tuple[str, bool, pl.DataFrame]]:
    """RN-CFE-27: RI, Pará e Brasil, com e sem Parauapebas e Canaã dos Carajás; RN-TER-09: os 8 mineradores do Pará."""
    fora_do_foco = ~pl.col("CodigoMunicipio").is_in(list(MUNICIPIOS_FOCO))
    for territorio, do_territorio in (
        ("RI", tabela.filter(pl.col("CodigoMunicipio").is_in(list(MUNICIPIOS)))),
        ("15", tabela.filter(pl.col("UF") == "PA")),
        ("1", tabela),
    ):
        yield territorio, False, do_territorio
        yield territorio, True, do_territorio.filter(fora_do_foco)
    mineradores = pl.col("CodigoMunicipio").is_in(list(MINERADORES_DO_PARA_SEM_FOCO))
    yield MAIORES_MINERADORES_PARA, True, tabela.filter(mineradores)


def _sem_municipio(por_municipio: pl.DataFrame, validos: pl.DataFrame) -> dict[str, str]:
    """RN-CFE-27: a soma por ano das linhas que não entram na média por falta de um município válido."""
    fora = (
        por_municipio.join(validos, on=CHAVES_MUNICIPAIS, how="anti")
        .group_by("Ano")
        .agg(pl.col("total").sum())
        .sort("Ano")
    )
    return {
        str(ano): str(total.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
        for ano, total in fora.iter_rows()
    }


def _acumular(tabela: pl.DataFrame, por_substancia: bool = False) -> tuple[AcumuladoNacional, ...]:
    """RN-CFE-27: soma de janeiro a cada mês e municípios com valor no período, em cada recorte de `_recortes`.

    `por_substancia`: o mesmo para cada substância agrupada (RN-CFE-28), só em dezembro e nos meses do último ano,
    e sem os mineradores do Pará, que não têm média por substância.
    """
    extra = ["substancia"] if por_substancia else []
    com_valor = tabela.with_columns(
        # O município conta uma vez no ano: no primeiro mês em que tem registro.
        (pl.col("Mês") == pl.col("Mês").min().over("CodigoMunicipio", "Ano", *extra)).alias("novo")
    )
    ultimo_ano = tabela["Ano"].max()
    saida: list[AcumuladoNacional] = []
    anos_territoriais: dict[str, set[tuple[int, str | None]]] = {}
    for territorio, sem_foco, recorte in _recortes(com_valor):
        if por_substancia and territorio == MAIORES_MINERADORES_PARA:
            continue
        mensal: dict[tuple[int, str | None], dict[int, tuple[Decimal, tuple[str, ...]]]] = {}
        for ano, mes, total, novos, *resto in (
            recorte.group_by("Ano", "Mês", *extra)
            .agg(
                pl.col("total").sum(),
                pl.col("CodigoMunicipio").filter(pl.col("novo")).sort().alias("novo"),
            )
            .select("Ano", "Mês", "total", "novo", *extra)
            .iter_rows()
        ):
            mensal.setdefault((ano, resto[0] if resto else None), {})[mes] = (total, tuple(novos))
        if not sem_foco:
            anos_territoriais[territorio] = set(mensal)
        chaves = (
            set(mensal)
            if por_substancia or territorio == MAIORES_MINERADORES_PARA
            else anos_territoriais[territorio]
        )
        for ano, substancia in sorted(chaves, key=lambda c: (c[0], c[1] or "")):
            soma, municipios = Decimal(0), 0
            for mes in range(1, 13):
                total, novos = mensal.get((ano, substancia), {}).get(mes, (Decimal(0), ()))
                soma, municipios = soma + total, municipios + len(novos)
                if not por_substancia or mes == 12 or (ano == ultimo_ano and municipios):
                    saida.append(
                        AcumuladoNacional(territorio, ano, mes, sem_foco, soma, municipios, substancia, novos)
                    )
    return tuple(saida)


def _contar_no_periodo(tabela: pl.DataFrame) -> dict[tuple[str, bool, int, int, int], int]:
    """RN-CFE-27: municípios distintos com registro do ano inicial ao final; não é a soma dos de cada ano."""
    saida: dict[tuple[str, bool, int, int, int], int] = {}
    if tabela.is_empty():
        return saida
    anos = sorted(set(tabela["Ano"].to_list()))
    com_periodo = tabela.with_columns((pl.col("Ano") * 12 + pl.col("Mês")).alias("quando"))
    for territorio, sem_foco, recorte in _recortes(com_periodo):
        for inicio in anos:
            primeiros = sorted(
                recorte.filter(pl.col("Ano") >= inicio)
                .group_by("CodigoMunicipio")
                .agg(pl.col("quando").min())["quando"]
                .to_list()
            )
            for fim in (a for a in anos if a >= inicio):
                for mes in range(1, 13) if fim == anos[-1] else (12,):
                    saida[(territorio, sem_foco, inicio, fim, mes)] = bisect_right(primeiros, fim * 12 + mes)
    return saida


def _posicionar(tabela: pl.DataFrame) -> tuple[PosicaoNoRanking, ...]:
    """RN-ENT-01: a posição dos 12 pela soma de janeiro ao mês, entre os municípios com registro no período.

    Compara ao centavo (RN-CFE-11); valores iguais têm a mesma posição, e a seguinte é pulada (1, 1, 3).
    """
    saida: list[PosicaoNoRanking] = []
    ultimo_ano = tabela["Ano"].max()
    for territorio, recorte in (("15", tabela.filter(pl.col("UF") == "PA")), ("1", tabela)):
        for ano in sorted(set(recorte["Ano"].to_list())):
            do_ano = recorte.filter(pl.col("Ano") == ano)
            for mes in range(1, 13) if ano == ultimo_ano else (12,):
                somas = {
                    str(codigo): total.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
                    for codigo, total in do_ano.filter(pl.col("Mês") <= mes)
                    .group_by("CodigoMunicipio")
                    .agg(pl.col("total").sum())
                    .iter_rows()
                }
                saida.extend(
                    PosicaoNoRanking(
                        territorio,
                        codigo,
                        ano,
                        mes,
                        somas[codigo],
                        1 + sum(outra > somas[codigo] for outra in somas.values()),
                        len(somas),
                    )
                    for codigo in MUNICIPIOS
                    if codigo in somas
                )
    return tuple(saida)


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
        # Uma só passada pelo arquivo: por município, ano, mês e substância; o nacional, o por UF, as médias e o
        # ranking saem dessa soma.
        por_substancia = (
            tabela.group_by("UF", "CodigoMunicipio", "Ano", "Mês", "Substância")
            .agg(pl.len().alias("registros"), pl.col("dinheiro").sum().alias("total"))
            .collect()
            # Agrupar o nome depois da soma evita refazê-lo em cada uma das linhas do arquivo.
            .group_by("UF", "CodigoMunicipio", "Ano", "Mês", SUBSTANCIA.alias("substancia"))
            .agg(pl.col("registros", "total").sum())
        )
        por_municipio = por_substancia.group_by("UF", "CodigoMunicipio", "Ano", "Mês").agg(
            pl.col("registros", "total").sum()
        )
        nacional = por_municipio.group_by("UF", "Ano", "Mês").agg(pl.col("registros", "total").sum())
        validos = _municipios_validos(por_municipio)
        com_registro = _identificados(por_municipio, validos)
        # RN-CFE-28: a média por substância só serve para comparar os 12; as que nenhum deles tem ficam fora.
        das_substancias = _identificados(por_substancia, validos, ("substancia",))
        da_ri = das_substancias.filter(pl.col("CodigoMunicipio").is_in(list(MUNICIPIOS)))
        das_substancias = das_substancias.filter(
            pl.col("substancia").is_in(da_ri["substancia"].unique().to_list())
        )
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
            acumulados=_acumular(com_registro),
            sem_municipio=_sem_municipio(por_municipio, validos),
            acumulados_substancia=_acumular(das_substancias, por_substancia=True),
            municipios_no_periodo=_contar_no_periodo(com_registro),
            posicoes=_posicionar(com_registro),
            totais_municipais_exatos=municipais,
            totais_nacionais_exatos=totais,
            totais_por_uf_exatos=totais_uf,
        )
    except pl.exceptions.PolarsError as erro:
        raise ValueError("ANM: falha explícita de leitura/conversão tabular") from erro


def sha256_csv(arquivo: Path) -> str:
    """RN-FON-13: SHA-256 do CSV, descompactando o `.csv.gz` da Release, igual ao registrado pela fonte."""
    if arquivo.suffix != ".gz":
        return hash_arquivo(arquivo)
    resumo = hashlib.sha256()
    try:
        with gzip.open(arquivo, "rb") as entrada:
            while bloco := entrada.read(1 << 20):
                resumo.update(bloco)
    except (OSError, EOFError) as erro:
        raise ValueError("ANM: arquivo compactado ilegível") from erro
    return resumo.hexdigest()
