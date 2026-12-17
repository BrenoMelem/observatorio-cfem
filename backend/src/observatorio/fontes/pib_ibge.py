"""PIB dos Municípios do IBGE pelo SIDRA 5938 e pela base 2010–2023 (RN-FNT-02, RN-FNT-19, RN-TMP-16).

Lê a lista de anos do agregado (com a data de modificação de cada um) e, num só pedido, o PIB, os impostos
líquidos e o valor adicionado bruto (total e por setor) dos 12 municípios da RI Carajás, de 2010 ao último ano
publicado. O PIB per capita vem do TXT da edição 2022–2023, com o método populacional por ano (RN-MOD-13/17).
Guarda os brutos com o SHA-256 e a URL (RN-FON-13, RN-FON-14). Confere o nome e a unidade
de cada variável (RN-VPU-04) e se a resposta identifica exatamente os municípios pedidos (RN-FNT-19, RN-TER-07).

Valores em mil reais inteiros, como o SIDRA publica (decisão do mantenedor de 27/11/2026). VAB negativo é
publicado como o IBGE publica. Os sinais do SIDRA não viram zero (RN-MOD-10, RN-MOD-12): `...` é ausente,
`..` não se aplica e `X` não divulgado; `-` é zero absoluto.

Não confere, não aprova nem publica: isso é da validação.
"""

import hashlib
import json
import re
import time
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Literal
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

from observatorio.modelo.lote import LotePib
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS

SIDRA = "https://servicodados.ibge.gov.br/api/v3/agregados/5938"
URL_PERIODOS = f"{SIDRA}/periodos"
URL_BASE_PER_CAPITA = "https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/base_de_dados_2010_2023_txt.zip"
ARQUIVO_BASE_PER_CAPITA = "base_de_dados_2010_2023_txt.zip"
LAYOUT_BASE_PER_CAPITA = "layout_da_base_de_dados_2010_2023_em_formato_txt.pdf"
# O TXT não tem cabeçalho. O layout desta edição declara posições, casas decimais e unidades.
LAYOUT_BASE_SHA256 = "35b9ecd98b14f5f3547885142522d8f838a72524fa9ce67d0fb9e3cb42f593e2"
LARGURA_REGISTRO_BASE = 1256
EDICAO_PER_CAPITA = "2022–2023"
ANO_FINAL_BASE_PER_CAPITA = 2023
INDICADOR_PER_CAPITA = "pib_per_capita"
UNIDADE_PER_CAPITA = "BRL nominal por habitante"
FONTE_PER_CAPITA = "IBGE, PIB dos Municípios, base 2010–2023 (TXT)"
ANO_INICIO = 2010  # RN-TMP-16
UNIDADE_SIDRA = "Mil Reais"
UNIDADE = "BRL mil nominal"
VERSAO_TRATAMENTO = "1.0.0"

# Variável do SIDRA → (indicador do manifesto, nome da variável como o SIDRA o publica).
VARIAVEIS: dict[str, tuple[str, str]] = {
    "37": ("pib_municipal", "Produto Interno Bruto a preços correntes"),
    "543": ("pib_impostos_liquidos", "Impostos, líquidos de subsídios, sobre produtos a preços correntes"),
    "498": ("vab_total", "Valor adicionado bruto a preços correntes total"),
    "513": ("vab_agropecuaria", "Valor adicionado bruto a preços correntes da agropecuária"),
    "517": ("vab_industria", "Valor adicionado bruto a preços correntes da indústria"),
    "6575": (
        "vab_servicos",
        (
            "Valor adicionado bruto a preços correntes dos serviços, exclusive administração, defesa, educação e "
            "saúde públicas e seguridade social"
        ),
    ),
    "525": (
        "vab_administracao_publica",
        (
            "Valor adicionado bruto a preços correntes da administração, defesa, educação e saúde públicas e "
            "seguridade social"
        ),
    ),
}
INDICADORES = (*(indicador for indicador, _ in VARIAVEIS.values()), INDICADOR_PER_CAPITA)

METODOS_POPULACIONAIS = {
    2010: "População dos primeiros resultados do Censo Demográfico 2010.",
    2022: "Quebra metodológica: população da primeira apuração do Censo Demográfico 2022.",
    2023: (
        "População do Censo Demográfico 2022 pela Relação da População dos Municípios enviada ao TCU em 2023, "
        "com limites territoriais atualizados. O denominador tem referência censitária de 2022."
    ),
}

Natureza = Literal["informado", "zero real", "ausente", "não divulgado", "não aplicável"]
SINAIS: dict[str, Natureza] = {
    "-": "zero real",
    "...": "ausente",
    "..": "não aplicável",
    "X": "não divulgado",
}

Buscar = Callable[[str], bytes]


def buscar_http(url: str) -> bytes:
    """GET com User-Agent de navegador; três tentativas em erro de rede ou 5xx."""
    for tentativa in range(3):
        requisicao = Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
        try:
            with urlopen(requisicao, timeout=120) as resposta:
                corpo: bytes = resposta.read()
                return corpo
        except HTTPError as erro:
            if erro.code < 500 or tentativa == 2:
                raise ValueError(f"IBGE respondeu HTTP {erro.code} em {url}") from erro
        except (URLError, TimeoutError) as erro:
            if tentativa == 2:
                raise ValueError(f"IBGE inacessível em {url}: {erro}") from erro
        time.sleep(5 * (tentativa + 1))
    raise AssertionError("inalcançável")


def _json(corpo: bytes, onde: str) -> object:
    try:
        return json.loads(corpo)
    except ValueError as erro:
        raise ValueError(f"PIB: resposta do SIDRA ilegível em {onde} (RN-VPU-04)") from erro


def ler_periodos(corpo: bytes) -> dict[int, str]:
    """Ano → data de modificação, para os anos a partir de 2010 (RN-TMP-16); falha em layout novo."""
    dados = _json(corpo, "periodos")
    if not isinstance(dados, list):
        raise ValueError("PIB: lista de períodos inesperada (RN-VPU-04)")  # noqa: TRY004
    saida: dict[int, str] = {}
    for item in dados:
        if not isinstance(item, dict) or not re.fullmatch(r"\d{4}", str(item.get("id"))):
            raise ValueError("PIB: período sem ano de quatro dígitos (RN-VPU-04)")
        ano = int(str(item["id"]))
        if ano >= ANO_INICIO:
            saida[ano] = str(item.get("modificacao", ""))
    if not saida:
        raise ValueError(f"PIB: nenhum ano a partir de {ANO_INICIO} no agregado 5938")
    return saida


def url_dados(anos: list[int]) -> str:
    """O pedido único com os 12 municípios, os anos e as sete variáveis (RN-FNT-19)."""
    periodos = "|".join(str(a) for a in anos)
    variaveis = "|".join(VARIAVEIS)
    localidades = quote(f"N6[{','.join(MUNICIPIOS)}]", safe="")
    return f"{SIDRA}/periodos/{quote(periodos, safe='')}/variaveis/{quote(variaveis, safe='')}?localidades={localidades}"


def _sem_acento(texto: str) -> str:
    """RN-TER-07: compara nomes sem acento e sem diferença de caixa."""
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().casefold().strip()


def _valor(bruto: object, onde: str) -> tuple[Decimal | None, Natureza]:
    texto = str(bruto).strip()
    if texto in SINAIS:
        natureza = SINAIS[texto]
        return (Decimal(0), natureza) if natureza == "zero real" else (None, natureza)
    if not re.fullmatch(r"-?\d+", texto):
        raise ValueError(f"PIB: valor inesperado {texto!r} em {onde} (RN-VPU-04)")
    valor = Decimal(texto)
    # "0" no SIDRA é arredondamento a zero de um valor pequeno; o modelo só tem "zero real" para valor zero.
    return valor, ("zero real" if valor == 0 else "informado")


def converter(corpo: bytes, anos: list[int], instante: str, edicao: str) -> tuple[Observacao, ...]:
    """RN-VPU-04: uma observação por variável, município e ano; confere layout e unidade."""
    dados = _json(corpo, "dados")
    if not isinstance(dados, list):
        raise ValueError("PIB: resposta de dados inesperada (RN-VPU-04)")  # noqa: TRY004
    por_id = {str(v.get("id")): v for v in dados if isinstance(v, dict)}
    if len(por_id) != len(dados) or set(por_id) != set(VARIAVEIS):
        raise ValueError(
            f"PIB: variáveis {sorted(por_id)} diferentes das esperadas {sorted(VARIAVEIS)} (RN-VPU-04)"
        )
    esperados = {str(a) for a in anos}
    saida: list[Observacao] = []
    for id_variavel, (indicador, nome) in VARIAVEIS.items():
        variavel = por_id[id_variavel]
        if variavel.get("variavel") != nome:
            raise ValueError(f"PIB: variável {id_variavel} com nome inesperado {variavel.get('variavel')!r}")
        if variavel.get("unidade") != UNIDADE_SIDRA:
            raise ValueError(
                f"PIB: variável {id_variavel} com unidade inesperada {variavel.get('unidade')!r}"
            )
        resultados = variavel.get("resultados")
        if (
            not isinstance(resultados, list)
            or len(resultados) != 1
            or not isinstance(resultados[0], dict)
            or resultados[0].get("classificacoes")
        ):
            raise ValueError(f"PIB: variável {id_variavel} com resultados inesperados (RN-VPU-04)")
        series = resultados[0].get("series")
        if not isinstance(series, list):
            raise ValueError(f"PIB: variável {id_variavel} sem séries (RN-VPU-04)")  # noqa: TRY004
        vistos: set[str] = set()
        for serie in series:
            localidade = serie.get("localidade", {})
            codigo = str(localidade.get("id"))
            if codigo not in MUNICIPIOS or codigo in vistos:
                raise ValueError(f"PIB: município {codigo} não pedido ou repetido na resposta (RN-FNT-19)")
            vistos.add(codigo)
            nome_devolvido = re.sub(r"\s*\(PA\)$", "", str(localidade.get("nome", "")))
            if _sem_acento(nome_devolvido) != _sem_acento(MUNICIPIOS[codigo]):
                raise ValueError(f"PIB: {codigo} devolvido como {nome_devolvido!r} (RN-FNT-19, RN-TER-07)")
            valores = serie.get("serie")
            if not isinstance(valores, dict) or set(valores) != esperados:
                raise ValueError(f"PIB: {codigo}, variável {id_variavel}: anos diferentes dos pedidos")
            for ano in anos:
                valor, natureza = _valor(valores[str(ano)], f"{codigo} {ano} variável {id_variavel}")
                saida.append(
                    Observacao(
                        indicador=indicador,
                        municipio_id=codigo,
                        municipio_nome=MUNICIPIOS[codigo],
                        nivel_territorial="município",
                        ano=ano,
                        mes=None,
                        valor=valor,
                        unidade=UNIDADE,
                        natureza_valor=natureza,
                        estado_validacao="provisório",
                        fonte=f"IBGE SIDRA, agregado 5938, variável {id_variavel}",
                        edicao_fonte=edicao,
                        atualizado_em=instante,
                        versao_tratamento=VERSAO_TRATAMENTO,
                    )
                )
        if vistos != set(MUNICIPIOS):
            faltam = sorted(set(MUNICIPIOS) - vistos)
            raise ValueError(f"PIB: variável {id_variavel} sem os municípios {faltam} (RN-FNT-19)")
    return tuple(saida)


def _valor_base(bruto: bytes, casas: int, onde: str) -> Decimal:
    texto = bruto.strip()
    if not re.fullmatch(rb"[0-9]+\.[0-9]{%d}" % casas, texto):
        raise ValueError(f"PIB per capita: valor ou escala inesperada em {onde} (RN-VPU-04)")
    valor = Decimal(texto.decode("ascii"))
    if valor <= 0:
        raise ValueError(f"PIB per capita: valor não positivo em {onde} (RN-VPU-04)")
    return valor


def ler_base_per_capita(
    corpo: bytes, instante: str
) -> tuple[tuple[Observacao, ...], dict[tuple[str, int], Decimal]]:
    """RN-VPU-04 e RN-MOD-13/17: lê o PIB per capita oficial (R$/hab.) e o PIB da base (mil reais)."""
    esperados = {
        (codigo, ano) for codigo in MUNICIPIOS for ano in range(ANO_INICIO, ANO_FINAL_BASE_PER_CAPITA + 1)
    }
    pib_base: dict[tuple[str, int], Decimal] = {}
    observacoes = []
    try:
        with ZipFile(BytesIO(corpo)) as arquivo:
            nomes = arquivo.namelist()
            # O acento de "Municípios" depende da codificação usada no diretório do ZIP.
            tabelas = [nome for nome in nomes if nome.endswith(" - base de dados 2010-2023.txt")]
            if len(tabelas) != 1 or nomes.count(LAYOUT_BASE_PER_CAPITA) != 1:
                raise ValueError(
                    "PIB per capita: ZIP sem a tabela ou o layout da edição 2022–2023 (RN-VPU-04)"
                )
            if hashlib.sha256(arquivo.read(LAYOUT_BASE_PER_CAPITA)).hexdigest() != LAYOUT_BASE_SHA256:
                raise ValueError("PIB per capita: layout ou unidade da edição mudou (RN-VPU-04)")
            with arquivo.open(tabelas[0]) as tabela:
                for linha in tabela:
                    # O PDF numera a partir de 1: ano 1, código 47, nome 55, PIB 935 e PIB per capita 954.
                    codigo = linha[46:53].decode("latin-1")
                    if codigo not in MUNICIPIOS:
                        continue
                    if len(linha.rstrip(b"\r\n")) != LARGURA_REGISTRO_BASE or not linha[:4].isdigit():
                        raise ValueError(f"PIB per capita: registro inesperado em {codigo} (RN-VPU-04)")
                    ano = int(linha[:4])
                    chave = (codigo, ano)
                    onde = f"{codigo}/{ano}"
                    if chave not in esperados or chave in pib_base:
                        raise ValueError(
                            f"PIB per capita: município e ano inesperados ou repetidos em {onde}"
                        )
                    nome = linha[54:94].decode("latin-1")
                    if _sem_acento(nome) != _sem_acento(MUNICIPIOS[codigo]):
                        raise ValueError(
                            f"PIB per capita: {codigo} devolvido como {nome.strip()!r} (RN-TER-07)"
                        )
                    pib_base[chave] = _valor_base(linha[934:952], 3, f"PIB {onde}")
                    valor = _valor_base(linha[953:971], 2, onde)
                    metodo = METODOS_POPULACIONAIS.get(
                        ano, f"Estimativa municipal da população residente em 1º de julho de {ano}."
                    )
                    observacoes.append(
                        Observacao(
                            indicador=INDICADOR_PER_CAPITA,
                            municipio_id=codigo,
                            municipio_nome=MUNICIPIOS[codigo],
                            nivel_territorial="município",
                            ano=ano,
                            mes=None,
                            valor=valor,
                            unidade=UNIDADE_PER_CAPITA,
                            natureza_valor="informado",
                            estado_validacao="provisório",
                            fonte=FONTE_PER_CAPITA,
                            edicao_fonte=EDICAO_PER_CAPITA,
                            atualizado_em=instante,
                            versao_tratamento=VERSAO_TRATAMENTO,
                            aviso=metodo,
                        )
                    )
    except (BadZipFile, EOFError, NotImplementedError, RuntimeError) as erro:
        raise ValueError("PIB per capita: ZIP oficial ilegível (RN-VPU-04)") from erro
    if faltam := esperados - pib_base.keys():
        raise ValueError(f"PIB per capita: faltam {len(faltam)} pares município/ano, como {min(faltam)}")
    return tuple(observacoes), pib_base


def coletar(pasta: Path, buscar: Buscar = buscar_http, agora: datetime | None = None) -> LotePib:
    """RN-FON-13/14: guarda os brutos do SIDRA 5938 e da base 2010–2023 com a proveniência."""
    instante = (agora or datetime.now(UTC)).isoformat()
    corpo_periodos = buscar(URL_PERIODOS)
    periodos = ler_periodos(corpo_periodos)
    anos = sorted(periodos)
    origem = url_dados(anos)
    corpo = buscar(origem)
    if not corpo:
        raise ValueError("PIB: resposta vazia do SIDRA")
    corpo_per_capita = buscar(URL_BASE_PER_CAPITA)
    sha_periodos, sha = hashlib.sha256(corpo_periodos).hexdigest(), hashlib.sha256(corpo).hexdigest()
    sha_per_capita = hashlib.sha256(corpo_per_capita).hexdigest()
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "periodos.json").write_bytes(corpo_periodos)
    (pasta / "sidra-5938.json").write_bytes(corpo)
    (pasta / ARQUIVO_BASE_PER_CAPITA).write_bytes(corpo_per_capita)
    filtros: dict[str, object] = {
        "agregado": "5938",
        "variaveis": list(VARIAVEIS),
        "municipios": list(MUNICIPIOS),
        "anos": anos,
        "anos_base_per_capita": [ANO_INICIO, ANO_FINAL_BASE_PER_CAPITA],
    }
    (pasta / "indice.json").write_text(
        json.dumps(
            {
                "coletado_em": instante,
                "arquivos": {
                    "periodos.json": {"url": URL_PERIODOS, "sha256": sha_periodos},
                    "sidra-5938.json": {"url": origem, "sha256": sha},
                    ARQUIVO_BASE_PER_CAPITA: {"url": URL_BASE_PER_CAPITA, "sha256": sha_per_capita},
                },
                "filtros": filtros,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    per_capita, pib_base = ler_base_per_capita(corpo_per_capita, instante)
    return LotePib(
        observacoes=converter(corpo, anos, instante, sha),
        periodos={str(ano): data for ano, data in periodos.items()},
        bruto=pasta,
        sha256=sha,
        coletado_em=instante,
        origem=origem,
        filtros=filtros,
        pib_per_capita=per_capita,
        pib_base_ibge=pib_base,
        origem_per_capita=URL_BASE_PER_CAPITA,
        sha256_per_capita=sha_per_capita,
    )
