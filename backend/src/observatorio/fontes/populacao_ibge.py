"""População dos 12 municípios da RI: estimativas do SIDRA 6579 e denominadores de 2022 e 2023 (RN-FNT-01, RN-IND-12).

Dois indicadores municipais, que nunca se misturam (RN-MOD-13):

- `populacao_estimada`: a variável 9324 do agregado 6579, em todos os anos que o SIDRA tiver, descobertos na
  execução. Ano que o SIDRA não traz fica ausente.
- `populacao_censitaria`: o que o IBGE usa no PIB per capita nos dois anos sem estimativa. Em 2022, a primeira
  apuração do Censo 2022; em 2023, a relação da população dos municípios enviada ao TCU. A natureza de cada ponto
  vai no `aviso`.

Na coleta da RI, o total do Brasil sai em dois indicadores próprios, `populacao_estimada_brasil` e
`populacao_censitaria_brasil`, no nível `pais` (RN-IND-12, 30/12/2026). É o denominador do PIB per capita do Brasil: a mesma variável no nível N1, pedida à parte para não mudar o arquivo dos
municípios; o total do Censo 2022, do mesmo arquivo; e o da relação de 2023, da planilha do Brasil e das UFs.

Guarda os brutos com URL e SHA-256 (RN-FON-13, RN-FON-14), confere nome, unidade e municípios (RN-VPU-04,
RN-FNT-19, RN-TER-07) e não confere, não aprova nem publica: isso é da validação.
"""

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

from observatorio.fontes.pib_ibge import SINAIS, Buscar, Natureza
from observatorio.fontes.pib_ibge import buscar_http as buscar_ibge
from observatorio.fontes.tabela_populacao import (
    LIMITE_DOWNLOAD,
    ler_censo,
    ler_censo_brasil,
    ler_municipios,
    ler_relacao_brasil,
    sem_acento,
)
from observatorio.modelo.lote import LotePopulacao
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS

SIDRA = "https://servicodados.ibge.gov.br/api/v3/agregados/6579"
VARIAVEL = "9324"
NOME_VARIAVEL = "População residente estimada"
UNIDADE_SIDRA = "Pessoas"
URL_PERIODOS = f"{SIDRA}/periodos"


BRASIL = {"1": "Brasil"}
"""RN-MOD-03: `territorio_id` e nome do país, o nível N1 do SIDRA."""


def url_dados(localidades_pedidas: Mapping[str, str], nivel: str = "N6") -> str:
    """RN-FNT-19: o pedido da estimativa, em todos os anos, dos municípios dados (ou do Brasil, no nível N1)."""
    localidades = quote(f"{nivel}[" + ",".join(localidades_pedidas) + "]", safe="")
    return f"{SIDRA}/periodos/all/variaveis/{VARIAVEL}?localidades={localidades}"


URL_DADOS = url_dados(MUNICIPIOS)
URL_BRASIL = url_dados(BRASIL, "N1")
FTP = "https://ftp.ibge.gov.br"
URL_CENSO = (
    f"{FTP}/Censos/Censo_Demografico_2022/Populacao_e_domicilios_Primeiros_resultados/"
    "Historico_dos_resultados_da_1a_apuracao_20230628/xlsx/"
    "2_1_Populacao_residente_Area_territorial_Densidade_demografica_xlsx.zip"
)
URL_RELACAO = (
    f"{FTP}/Informacoes_Gerais_e_Referencia/Relacao_da_Populacao_dos_Municipios_para_publicacao_no_DOU_em_2023/"
    "POP_TCU_2023_Municipios_POP2022_Malha2023.xls"
)
URL_RELACAO_BRASIL = URL_RELACAO.replace("_Municipios_POP2022", "_Brasil_e_UFs_POP2022")
TITULO_RELACAO = "Censo Demográfico 2022 e malha territorial 2023"
TITULO_RELACAO_BRASIL = "DOU em 2023"

INDICADOR_ESTIMADA = "populacao_estimada"
INDICADOR_CENSITARIA = "populacao_censitaria"
SUFIXO_BRASIL = "_brasil"
"""RN-IND-12 (30/12/2026): a população do Brasil não divide o indicador com a dos municípios."""
INDICADORES = (
    INDICADOR_ESTIMADA,
    INDICADOR_CENSITARIA,
    INDICADOR_ESTIMADA + SUFIXO_BRASIL,
    INDICADOR_CENSITARIA + SUFIXO_BRASIL,
)
UNIDADE = "pessoas"
VERSAO_TRATAMENTO = "1.0.0"

AVISOS_CENSITARIA = {
    2022: (
        "Quebra metodológica: população da primeira apuração do Censo Demográfico 2022 (28/06/2023), o denominador "
        "do PIB per capita do IBGE em 2022; não é estimativa anual"
    ),
    2023: (
        "Quebra metodológica: Relação da População dos Municípios enviada ao TCU em 2023, com a população do Censo "
        "Demográfico 2022 na malha territorial de 2023; a referência é de 2022 e não é estimativa de 2023"
    ),
}
"""RN-MOD-13, RN-IND-12 (15/12/2026): a natureza de cada ponto."""
FONTES_CENSITARIA = {
    2022: "IBGE, Censo Demográfico 2022, primeira apuração",
    2023: "IBGE, Relação da População dos Municípios enviada ao TCU em 2023",
}


def buscar_http(url: str) -> bytes:
    """RN-VPU-04: limita a leitura da resposta antes de carregar os dados da população."""
    return buscar_ibge(url, limite=LIMITE_DOWNLOAD)


def _json(corpo: bytes, onde: str) -> object:
    try:
        return json.loads(corpo)
    except ValueError as erro:
        raise ValueError(f"População: resposta do SIDRA ilegível em {onde} (RN-VPU-04)") from erro


def ler_periodos(corpo: bytes) -> dict[str, str]:
    """Ano → data de modificação no SIDRA; falha em layout novo (RN-VPU-04)."""
    dados = _json(corpo, "periodos")
    if (
        not isinstance(dados, list)
        or not dados
        or any(not isinstance(i, dict) or not re.fullmatch(r"\d{4}", str(i.get("id"))) for i in dados)
    ):
        raise ValueError("População: lista de períodos inesperada (RN-VPU-04)")
    return {str(i["id"]): str(i.get("modificacao", "")) for i in dados}


def valor(bruto: object, onde: str) -> tuple[Decimal | None, Natureza]:
    """RN-MOD-10/12: os sinais do SIDRA são ausências; população zero não existe e é erro de layout."""
    texto = str(bruto).strip()
    if texto in SINAIS and texto != "-":
        return None, SINAIS[texto]
    if not re.fullmatch(r"\d+", texto) or int(texto) == 0:
        raise ValueError(f"População: valor inesperado {texto!r} em {onde} (RN-VPU-04)")
    return Decimal(texto), "informado"


def _observacao(
    indicador: str,
    municipio: tuple[str, str],
    ano: int,
    valor: tuple[Decimal | None, Natureza],
    fonte: str,
    edicao: str,
    instante: str,
    aviso: str | None = None,
) -> Observacao:
    pais = municipio[0] in BRASIL
    return Observacao(
        indicador=indicador + SUFIXO_BRASIL if pais else indicador,
        municipio_id=None if pais else municipio[0],
        municipio_nome=None if pais else municipio[1],
        nivel_territorial="pais" if pais else "município",
        territorio_id=municipio[0] if pais else None,
        territorio_nome=municipio[1] if pais else None,
        ano=ano,
        mes=None,
        valor=valor[0],
        unidade=UNIDADE,
        natureza_valor=valor[1],
        estado_validacao="provisório",
        fonte=fonte,
        edicao_fonte=edicao,
        atualizado_em=instante,
        versao_tratamento=VERSAO_TRATAMENTO,
        aviso=aviso,
    )


def converter(
    corpo: bytes, anos: list[int], instante: str, edicao: str, municipios: Mapping[str, str] = MUNICIPIOS
) -> tuple[Observacao, ...]:
    """RN-VPU-04, RN-FNT-19: uma observação por município e ano; confere variável, unidade e municípios."""
    dados = _json(corpo, "dados")
    if not isinstance(dados, list) or len(dados) != 1 or not isinstance(dados[0], dict):
        raise ValueError("População: a resposta deve trazer uma variável (RN-VPU-04)")
    variavel = dados[0]
    descricao = (str(variavel.get("id")), variavel.get("variavel"), variavel.get("unidade"))
    if descricao != (VARIAVEL, NOME_VARIAVEL, UNIDADE_SIDRA):
        raise ValueError(f"População: variável ou unidade inesperada {descricao} (RN-VPU-04)")
    resultados = variavel.get("resultados")
    if (
        not isinstance(resultados, list)
        or len(resultados) != 1
        or not isinstance(resultados[0], dict)
        or resultados[0].get("classificacoes")
        or not isinstance(resultados[0].get("series"), list)
    ):
        raise ValueError("População: resultados inesperados (RN-VPU-04)")
    esperados = {str(a) for a in anos}
    saida: list[Observacao] = []
    vistos: set[str] = set()
    for serie in resultados[0]["series"]:
        localidade = serie.get("localidade", {})
        codigo = str(localidade.get("id"))
        if codigo not in municipios or codigo in vistos:
            raise ValueError(f"População: município {codigo} não pedido ou repetido (RN-FNT-19)")
        vistos.add(codigo)
        nome = re.sub(r"\s*\([A-Z]{2}\)$", "", str(localidade.get("nome", "")))
        if sem_acento(nome) != sem_acento(municipios[codigo]):
            raise ValueError(f"População: {codigo} devolvido como {nome!r} (RN-FNT-19, RN-TER-07)")
        valores = serie.get("serie")
        if not isinstance(valores, dict) or set(valores) != esperados:
            raise ValueError(f"População: {codigo}: anos diferentes dos da lista de períodos (RN-VPU-04)")
        saida.extend(
            _observacao(
                INDICADOR_ESTIMADA,
                (codigo, municipios[codigo]),
                ano,
                valor(valores[str(ano)], f"{codigo} {ano}"),
                f"IBGE SIDRA, agregado 6579, variável {VARIAVEL}",
                edicao,
                instante,
            )
            for ano in anos
        )
    if faltam := sorted(set(municipios) - vistos):
        raise ValueError(f"População: resposta sem os municípios {faltam} (RN-FNT-19)")
    return tuple(saida)


def _do_brasil(
    corpos: Mapping[str, bytes], hashes: Mapping[str, str], anos: list[int], instante: str
) -> tuple[Observacao, ...]:
    """RN-MOD-03, RN-IND-12: o total do país nos seus dois indicadores, com a mesma fonte e o mesmo aviso dos municípios."""
    totais = {
        2022: (ler_censo_brasil(corpos[URL_CENSO], "Censo 2022"), URL_CENSO),
        2023: (
            ler_relacao_brasil(corpos[URL_RELACAO_BRASIL], TITULO_RELACAO_BRASIL, "relação de 2023"),
            URL_RELACAO_BRASIL,
        ),
    }
    return (
        *converter(corpos[URL_BRASIL], anos, instante, hashes["sidra-6579-brasil.json"], BRASIL),
        *(
            _observacao(
                INDICADOR_CENSITARIA,
                ("1", BRASIL["1"]),
                ano,
                (Decimal(valor), "informado"),
                FONTES_CENSITARIA[ano],
                hashes[url.rsplit("/", 1)[1]],
                instante,
                AVISOS_CENSITARIA[ano],
            )
            for ano, (valor, url) in totais.items()
        ),
    )


def coletar(
    pasta: Path,
    buscar: Buscar = buscar_http,
    agora: datetime | None = None,
    municipios: Mapping[str, str] = MUNICIPIOS,
    com_brasil: bool = True,
) -> LotePopulacao:
    """RN-FON-13/14: guarda os brutos com a proveniência e devolve os dois indicadores separados.

    `municipios` (código → nome) são os 12 da RI, salvo na coleta do grupo dos maiores mineradores (RN-TER-09), que
    também não pede o total do Brasil (`com_brasil`): ele sai uma vez só, da coleta da RI.
    """
    instante = (agora or datetime.now(UTC)).isoformat()
    origem = url_dados(municipios)
    origens = {
        "periodos.json": URL_PERIODOS,
        "sidra-6579.json": origem,
        URL_CENSO.rsplit("/", 1)[1]: URL_CENSO,
        URL_RELACAO.rsplit("/", 1)[1]: URL_RELACAO,
        **(
            {"sidra-6579-brasil.json": URL_BRASIL, URL_RELACAO_BRASIL.rsplit("/", 1)[1]: URL_RELACAO_BRASIL}
            if com_brasil
            else {}
        ),
    }
    pasta.mkdir(parents=True, exist_ok=True)
    corpos: dict[str, bytes] = {}
    for nome, url in origens.items():
        corpos[url] = buscar(url)
        (pasta / nome).write_bytes(corpos[url])
    hashes = {nome: hashlib.sha256(corpos[url]).hexdigest() for nome, url in origens.items()}
    periodos = ler_periodos(corpos[URL_PERIODOS])
    anos = sorted(int(a) for a in periodos)
    filtros: dict[str, object] = {
        "agregado": "6579",
        "variavel": VARIAVEL,
        "municipios": list(municipios),
        **({"territorios": list(BRASIL)} if com_brasil else {}),
        "anos": anos,
    }
    indice = {
        "coletado_em": instante,
        "arquivos": {nome: {"url": url, "sha256": hashes[nome]} for nome, url in origens.items()},
        "filtros": filtros,
    }
    (pasta / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")
    denominadores = {
        2022: (ler_censo(corpos[URL_CENSO], "Censo 2022", municipios), URL_CENSO),
        2023: (
            ler_municipios(corpos[URL_RELACAO], TITULO_RELACAO, "relação de 2023", municipios=municipios),
            URL_RELACAO,
        ),
    }
    dados = {nome: h for nome, h in hashes.items() if nome != "periodos.json"}
    return LotePopulacao(
        estimadas=converter(corpos[origem], anos, instante, hashes["sidra-6579.json"], municipios),
        censitarias=tuple(
            _observacao(
                INDICADOR_CENSITARIA,
                (codigo, municipios[codigo]),
                ano,
                (Decimal(valor), "informado"),
                FONTES_CENSITARIA[ano],
                hashes[url.rsplit("/", 1)[1]],
                instante,
                AVISOS_CENSITARIA[ano],
            )
            for ano, (valores, url) in denominadores.items()
            for codigo, valor in valores.items()
        ),
        periodos=periodos,
        arquivos=dados,
        bruto=pasta,
        coletado_em=instante,
        origem=origem,
        filtros=filtros,
        brasil=_do_brasil(corpos, hashes, anos, instante) if com_brasil else (),
    )
