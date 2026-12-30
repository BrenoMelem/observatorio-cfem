"""PIB dos Municípios do IBGE pelo SIDRA 5938 e pela base 2010–2023 (RN-FNT-02, RN-FNT-19, RN-TMP-16).

Lê a lista de anos do agregado (com a data de modificação de cada um) e, num só pedido, o PIB, os impostos
líquidos e o valor adicionado bruto (total e por setor) dos 12 municípios da RI Carajás, de 2010 ao último ano
publicado, e o PIB do Pará e do Brasil, nos níveis `estado` e `pais` do mesmo indicador (RN-MOD-03, exceção de
15/12/2026). Os componentes do Pará e do Brasil, que vêm na mesma resposta, não são lidos. O PIB per capita vem do
TXT da edição 2022–2023, com o método populacional por ano (RN-MOD-13/17), e também as três atividades de maior valor
adicionado de cada município e ano (RN-FNT-02).
Guarda os brutos com o SHA-256 e a URL (RN-FON-13, RN-FON-14). Confere o nome e a unidade
de cada variável (RN-VPU-04) e se a resposta identifica exatamente os municípios pedidos (RN-FNT-19, RN-TER-07).

Valores em mil reais inteiros, como o SIDRA publica (decisão do mantenedor de 27/11/2026). VAB negativo é
publicado como o IBGE publica. Os sinais do SIDRA não viram zero (RN-MOD-10, RN-MOD-12): `...` é ausente,
`..` não se aplica e `X` não divulgado; `-` é zero absoluto.

Não confere, não aprova nem publica: isso é da validação.
"""

import hashlib
import json
import math
import re
import time
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Container, Mapping
from dataclasses import dataclass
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
INDICADOR_PIB = "pib"
INDICADOR_PER_CAPITA = "pib_per_capita"
INDICADOR_ATIVIDADE = "atividade_principal_vab"
UNIDADE_ATIVIDADE = "posição"
# RN-IND-09: participação da RI no PIB, calculada na validação. Indicador → código do território da base.
PARTICIPACOES = {"participacao_pib_para": "15", "participacao_pib_brasil": "1"}
UNIDADE_PER_CAPITA = "BRL nominal por habitante"
FONTE_PER_CAPITA = "IBGE, PIB dos Municípios, base 2010–2023 (TXT)"
ANO_INICIO = 2010  # RN-TMP-16
UNIDADE_SIDRA = "Mil Reais"
UNIDADE = "BRL mil nominal"
VERSAO_TRATAMENTO = "1.1.0"

# Variável do SIDRA → (indicador do manifesto, nome da variável como o SIDRA o publica).
VARIAVEIS: dict[str, tuple[str, str]] = {
    "37": (INDICADOR_PIB, "Produto Interno Bruto a preços correntes"),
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
INDICADORES = (
    *(indicador for indicador, _ in VARIAVEIS.values()),
    INDICADOR_PER_CAPITA,
    *PARTICIPACOES,
    INDICADOR_ATIVIDADE,
)

# Código IBGE → (nome, nível do modelo, nível do SIDRA) dos denominadores da participação (RN-MOD-03, RN-IND-09).
TERRITORIOS: dict[str, tuple[str, Literal["estado", "pais"], str]] = {
    "15": ("Pará", "estado", "N3"),
    "1": ("Brasil", "pais", "N1"),
}
MUNICIPIO: tuple[None, Literal["município"], str] = (None, "município", "N6")

# As dez atividades da nota 4 do layout da edição, com o nome como a base o publica (RN-VPU-04).
ATIVIDADES = frozenset(
    {
        "Agricultura, inclusive apoio à agricultura e a pós colheita",
        "Pecuária, inclusive apoio à pecuária",
        "Produção florestal, pesca e aquicultura",
        "Indústrias extrativas",
        "Indústrias de transformação",
        "Eletricidade e gás, água, esgoto, atividades de gestão de resíduos e descontaminação",
        "Construção",
        "Comércio e reparação de veículos automotores e motocicletas",
        "Administração, defesa, educação e saúde públicas e seguridade social",
        "Demais serviços",
    }
)
# Início, no registro, do nome da atividade de cada posição (973, 1068 e 1163 no layout, que numera a partir de 1).
INICIO_ATIVIDADES = {1: 972, 2: 1067, 3: 1162}
LARGURA_ATIVIDADE = 94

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


def buscar_http(url: str, *, limite: int | None = None) -> bytes:
    """GET com User-Agent de navegador; três tentativas em erro de rede ou 5xx (RN-VPU-04)."""
    for tentativa in range(3):
        requisicao = Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
        try:
            with urlopen(requisicao, timeout=120) as resposta:
                corpo: bytes = resposta.read(-1 if limite is None else limite + 1)
                if limite is not None and len(corpo) > limite:
                    raise ValueError(f"IBGE: arquivo acima do limite de {limite} bytes em {url} (RN-VPU-04)")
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


def url_dados(anos: list[int], municipios: Mapping[str, str] = MUNICIPIOS) -> str:
    """O pedido único com os municípios (os 12 da RI), o Pará, o Brasil, os anos e as sete variáveis (RN-FNT-19)."""
    periodos = "|".join(str(a) for a in anos)
    variaveis = "|".join(VARIAVEIS)
    niveis = [f"N6[{','.join(municipios)}]", *(f"{n}[{c}]" for c, (_, _, n) in TERRITORIOS.items())]
    localidades = quote("|".join(niveis), safe="")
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


def converter(
    corpo: bytes, anos: list[int], instante: str, edicao: str, municipios: Mapping[str, str] = MUNICIPIOS
) -> tuple[Observacao, ...]:
    """RN-VPU-04: uma observação por variável, município e ano, e o PIB do Pará e do Brasil; confere layout e unidade."""
    dados = _json(corpo, "dados")
    if not isinstance(dados, list):
        raise ValueError("PIB: resposta de dados inesperada (RN-VPU-04)")  # noqa: TRY004
    por_id = {str(v.get("id")): v for v in dados if isinstance(v, dict)}
    if len(por_id) != len(dados) or set(por_id) != set(VARIAVEIS):
        raise ValueError(
            f"PIB: variáveis {sorted(por_id)} diferentes das esperadas {sorted(VARIAVEIS)} (RN-VPU-04)"
        )
    esperados = {str(a) for a in anos}
    localidades = dict(municipios) | {codigo: nome for codigo, (nome, _, _) in TERRITORIOS.items()}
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
            if codigo not in localidades or codigo in vistos:
                raise ValueError(f"PIB: localidade {codigo} não pedida ou repetida na resposta (RN-FNT-19)")
            vistos.add(codigo)
            nome_devolvido = re.sub(r"\s*\([A-Z]{2}\)$", "", str(localidade.get("nome", "")))
            if _sem_acento(nome_devolvido) != _sem_acento(localidades[codigo]):
                raise ValueError(f"PIB: {codigo} devolvido como {nome_devolvido!r} (RN-FNT-19, RN-TER-07)")
            valores = serie.get("serie")
            if not isinstance(valores, dict) or set(valores) != esperados:
                raise ValueError(f"PIB: {codigo}, variável {id_variavel}: anos diferentes dos pedidos")
            if codigo in TERRITORIOS and indicador != INDICADOR_PIB:
                continue
            nome_territorio, nivel, _ = TERRITORIOS.get(codigo, MUNICIPIO)
            for ano in anos:
                valor, natureza = _valor(valores[str(ano)], f"{codigo} {ano} variável {id_variavel}")
                saida.append(
                    Observacao(
                        indicador=indicador,
                        municipio_id=None if nome_territorio else codigo,
                        municipio_nome=municipios.get(codigo),
                        nivel_territorial=nivel,
                        territorio_id=codigo if nome_territorio else None,
                        territorio_nome=nome_territorio,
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
        if faltam := sorted(set(localidades) - vistos):
            raise ValueError(f"PIB: variável {id_variavel} sem as localidades {faltam} (RN-FNT-19)")
    return tuple(saida)


def _decimal_base(bruto: bytes, casas: int, onde: str) -> Decimal:
    """Um número da base com as casas do layout. O PIB pode ser negativo (Guamaré, RN, em 2012)."""
    texto = bruto.strip()
    if not re.fullmatch(rb"-?[0-9]+\.[0-9]{%d}" % casas, texto):
        raise ValueError(f"PIB per capita: valor ou escala inesperada em {onde} (RN-VPU-04)")
    return Decimal(texto.decode("ascii"))


def _valor_base(bruto: bytes, casas: int, onde: str) -> Decimal:
    """Nos 12 municípios, PIB e PIB per capita são sempre positivos."""
    valor = _decimal_base(bruto, casas, onde)
    if valor <= 0:
        raise ValueError(f"PIB per capita: valor não positivo em {onde} (RN-VPU-04)")
    return valor


def _atividades(linha: bytes, codigo: str, nome_municipio: str, ano: int, instante: str) -> list[Observacao]:
    """RN-FNT-02: as três atividades de maior VAB; ano sem nenhuma vira uma observação ausente (RN-MOD-10/15).

    A posição que falta num registro com as outras não é preenchida: a validação tira o município e ano.
    """
    nomes = {
        posicao: linha[inicio : inicio + LARGURA_ATIVIDADE].decode("latin-1").strip()
        for posicao, inicio in INICIO_ATIVIDADES.items()
    }
    if novos := sorted({nome for nome in nomes.values() if nome} - ATIVIDADES):
        raise ValueError(
            f"PIB dos Municípios: atividade fora do layout em {codigo}/{ano}: {novos} (RN-VPU-04)"
        )
    comum = Observacao(
        indicador=INDICADOR_ATIVIDADE,
        municipio_id=codigo,
        municipio_nome=nome_municipio,
        nivel_territorial="município",
        ano=ano,
        mes=None,
        valor=None,
        unidade=UNIDADE_ATIVIDADE,
        natureza_valor="ausente",
        estado_validacao="provisório",
        fonte=FONTE_PER_CAPITA,
        edicao_fonte=EDICAO_PER_CAPITA,
        atualizado_em=instante,
        versao_tratamento=VERSAO_TRATAMENTO,
    )
    return [
        comum.model_copy(
            update={
                "valor": Decimal(posicao),
                "natureza_valor": "informado",
                "categoria": re.sub(r"[^a-z]+", "_", _sem_acento(nome)),
                "categoria_nome": nome,
            }
        )
        for posicao, nome in nomes.items()
        if nome
    ] or [comum]


@dataclass(frozen=True)
class BaseIbge:
    """O que a base TXT dá: PIB per capita, atividades e o PIB em mil reais, com a soma do Pará (15) e do Brasil (1)."""

    per_capita: tuple[Observacao, ...]
    atividades: tuple[Observacao, ...]
    pib: dict[tuple[str, int], Decimal]


def ler_base(corpo: bytes, instante: str, municipios: Mapping[str, str] = MUNICIPIOS) -> BaseIbge:
    """RN-VPU-04 e RN-MOD-13/17: lê o PIB per capita oficial (R$/hab.), as atividades e o PIB da base (mil reais).

    O PIB de todos os municípios do arquivo é somado para conferir o do Pará e o do Brasil no SIDRA (RN-FNT-02).
    """
    esperados = {
        (codigo, ano) for codigo in municipios for ano in range(ANO_INICIO, ANO_FINAL_BASE_PER_CAPITA + 1)
    }
    pib_base: dict[tuple[str, int], Decimal] = {}
    somas: dict[tuple[str, int], Decimal] = defaultdict(Decimal)
    observacoes = []
    atividades: list[Observacao] = []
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
                    if len(linha.rstrip(b"\r\n")) != LARGURA_REGISTRO_BASE or not linha[:4].isdigit():
                        raise ValueError(f"PIB per capita: registro inesperado em {codigo} (RN-VPU-04)")
                    ano = int(linha[:4])
                    chave = (codigo, ano)
                    onde = f"{codigo}/{ano}"
                    pib = _decimal_base(linha[934:952], 3, f"PIB {onde}")
                    somas["1", ano] += pib
                    if linha[20:22] == b"15":
                        somas["15", ano] += pib
                    if codigo not in municipios:
                        continue
                    if chave not in esperados or chave in pib_base:
                        raise ValueError(
                            f"PIB per capita: município e ano inesperados ou repetidos em {onde}"
                        )
                    nome = linha[54:94].decode("latin-1")
                    if _sem_acento(nome) != _sem_acento(municipios[codigo]):
                        raise ValueError(
                            f"PIB per capita: {codigo} devolvido como {nome.strip()!r} (RN-TER-07)"
                        )
                    pib_base[chave] = _valor_base(linha[934:952], 3, f"PIB {onde}")
                    atividades.extend(_atividades(linha, codigo, municipios[codigo], ano, instante))
                    valor = _valor_base(linha[953:971], 2, onde)
                    metodo = METODOS_POPULACIONAIS.get(
                        ano, f"Estimativa municipal da população residente em 1º de julho de {ano}."
                    )
                    observacoes.append(
                        Observacao(
                            indicador=INDICADOR_PER_CAPITA,
                            municipio_id=codigo,
                            municipio_nome=municipios[codigo],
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
    return BaseIbge(tuple(observacoes), tuple(atividades), pib_base | somas)


def populacao_implicita_do_brasil(corpo: bytes, anos: Container[int]) -> dict[int, tuple[int, int]]:
    """RN-IND-12: ano → população do Brasil implícita na base (soma de PIB ÷ PIB per capita) e a margem dela.

    A margem é o que o arredondamento do PIB per capita ao centavo pode mover na soma. Só serve para capturar a
    referência da população, depois de `ler_base` conferir o layout; a coleta do PIB não a usa.
    """
    somas: dict[int, Decimal] = defaultdict(Decimal)
    margens: dict[int, Decimal] = defaultdict(Decimal)
    with ZipFile(BytesIO(corpo)) as arquivo:
        tabela = next(n for n in arquivo.namelist() if n.endswith(" - base de dados 2010-2023.txt"))
        with arquivo.open(tabela) as linhas:
            for linha in linhas:
                ano = int(linha[:4])
                if ano not in anos:
                    continue
                onde = f"{linha[46:53].decode('latin-1')}/{ano}"
                per_capita = _decimal_base(linha[953:971], 2, onde)
                if per_capita == 0:
                    raise ValueError(f"PIB per capita: valor zero em {onde} (RN-VPU-04)")
                pessoas = _decimal_base(linha[934:952], 3, f"PIB {onde}") * 1000 / per_capita
                somas[ano] += pessoas
                margens[ano] += pessoas * Decimal("0.005") / abs(per_capita)
    return {ano: (round(soma), math.ceil(margens[ano])) for ano, soma in somas.items()}


def coletar(
    pasta: Path,
    buscar: Buscar = buscar_http,
    agora: datetime | None = None,
    municipios: Mapping[str, str] = MUNICIPIOS,
) -> LotePib:
    """RN-FON-13/14: guarda os brutos do SIDRA 5938 e da base 2010–2023 com a proveniência.

    `municipios` (código → nome) são os 12 da RI, salvo na coleta do grupo dos maiores mineradores (RN-TER-09).
    """
    instante = (agora or datetime.now(UTC)).isoformat()
    corpo_periodos = buscar(URL_PERIODOS)
    periodos = ler_periodos(corpo_periodos)
    anos = sorted(periodos)
    origem = url_dados(anos, municipios)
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
        "municipios": list(municipios),
        "territorios": list(TERRITORIOS),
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
    base = ler_base(corpo_per_capita, instante, municipios)
    return LotePib(
        observacoes=converter(corpo, anos, instante, sha, municipios),
        periodos={str(ano): data for ano, data in periodos.items()},
        bruto=pasta,
        sha256=sha,
        coletado_em=instante,
        origem=origem,
        filtros=filtros,
        pib_per_capita=base.per_capita,
        atividades=base.atividades,
        pib_base_ibge=base.pib,
        origem_per_capita=URL_BASE_PER_CAPITA,
        sha256_per_capita=sha_per_capita,
    )
