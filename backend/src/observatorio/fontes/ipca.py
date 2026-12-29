"""Número-índice mensal do IPCA (SIDRA, tabela 1737, variável 2266) e a variação mensal do Banco Central (RN-MOD-28).

Lê, sem chave, o número-índice (base dezembro de 1993 = 100) do Brasil desde janeiro de 2003, até o mês mais recente que
o IBGE tiver (RN-TMP-01), e a série 433 do SGS, a variação mensal que o Banco Central publica, usada só na conferência
(RN-VPU-07). Guarda os dois brutos com URL e SHA-256 (RN-FON-13, RN-FON-14); nome, unidade ou layout novo falha
(RN-VPU-04). Não confere, não aprova nem publica: isso é da validação.
"""

import hashlib
import json
import re
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from observatorio.fontes.pib_ibge import buscar_http
from observatorio.modelo.lote import LoteIpca
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.valor_real import FONTE, INDICADOR, VERSAO_TRATAMENTO

SIDRA = "https://servicodados.ibge.gov.br/api/v3/agregados/1737"
VARIAVEL = "2266"
NOME_VARIAVEL = "IPCA - Número-índice (base: dezembro de 1993 = 100)"
UNIDADE_SIDRA = "Número-índice"
UNIDADE = "número-índice (dezembro de 1993 = 100)"
SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
ANO_INICIO = 2003
"""O início da consulta de 02/11/2026 na RN-MOD-28; a série em reais mais antiga do pacote começa em 2004."""

Buscar = Callable[[str], bytes]
Serie = dict[tuple[int, int], Decimal]


def url_sidra(ano_fim: int) -> str:
    return f"{SIDRA}/periodos/{ANO_INICIO}01-{ano_fim}12/variaveis/{VARIAVEL}?localidades=N1%5B1%5D"


def url_sgs(ano_fim: int) -> str:
    return f"{SGS}?formato=json&dataInicial=01/01/{ANO_INICIO}&dataFinal=31/12/{ano_fim}"


def _json(corpo: bytes, onde: str) -> object:
    try:
        return json.loads(corpo)
    except ValueError as erro:
        raise ValueError(f"IPCA: resposta ilegível de {onde} (RN-VPU-04)") from erro


def ler_sidra(corpo: bytes) -> Serie:
    """RN-VPU-04: o número-índice por ano e mês, com no máximo duas casas, como o IBGE o publica."""
    dados: Any = _json(corpo, "SIDRA")
    try:
        (variavel,) = dados
        descricao = (variavel["id"], variavel["variavel"], variavel["unidade"])
        (resultado,) = variavel["resultados"]
        (serie,) = resultado["series"]
        localidade, valores = serie["localidade"]["id"], dict(serie["serie"])
    except (TypeError, ValueError, KeyError) as erro:
        raise ValueError("IPCA: layout inesperado no SIDRA (RN-VPU-04)") from erro
    if descricao != (VARIAVEL, NOME_VARIAVEL, UNIDADE_SIDRA) or localidade != "1":
        raise ValueError(f"IPCA: variável, unidade ou território inesperado {descricao} (RN-VPU-04)")
    saida: Serie = {}
    for periodo, texto in valores.items():
        mes = re.fullmatch(r"(\d{4})(0[1-9]|1[0-2])", str(periodo))
        numero = re.fullmatch(r"(\d+)(?:\.(\d{1,2})0*)?", str(texto))
        if texto in ("...", "..", "-"):
            continue  # mês ainda sem índice: ausente (RN-MOD-10)
        if not mes or not numero or Decimal(texto) <= 0:
            raise ValueError(f"IPCA: valor inesperado {texto!r} em {periodo} (RN-VPU-04)")
        saida[(int(mes[1]), int(mes[2]))] = Decimal(texto).quantize(Decimal("0.01"))
    return saida


def ler_sgs(corpo: bytes) -> Serie:
    """RN-VPU-04: a variação mensal em %, com duas casas, por ano e mês."""
    dados = _json(corpo, "SGS do Banco Central")
    if not isinstance(dados, list) or not dados:
        raise ValueError("IPCA: layout inesperado no SGS (RN-VPU-04)")
    saida: Serie = {}
    for item in dados:
        data = re.fullmatch(r"01/(\d{2})/(\d{4})", str(item.get("data"))) if isinstance(item, dict) else None
        if not data or not re.fullmatch(r"-?\d+\.\d{1,2}", str(item.get("valor"))):
            raise ValueError(f"IPCA: item inesperado no SGS: {item!r} (RN-VPU-04)")
        saida[(int(data[2]), int(data[1]))] = Decimal(item["valor"])
    return saida


def coletar(pasta: Path, buscar: Buscar = buscar_http, agora: datetime | None = None) -> LoteIpca:
    """RN-FON-13/14: guarda os dois brutos com a proveniência e devolve o índice e a variação de referência."""
    momento = agora or datetime.now(UTC)
    instante = momento.isoformat()
    origens = {"sidra-1737.json": url_sidra(momento.year), "bcb-sgs-433.json": url_sgs(momento.year)}
    corpos = {nome: buscar(url) for nome, url in origens.items()}
    hashes = {nome: hashlib.sha256(corpo).hexdigest() for nome, corpo in corpos.items()}
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, corpo in corpos.items():
        (pasta / nome).write_bytes(corpo)
    filtros: dict[str, object] = {
        "agregado": "1737",
        "variavel": VARIAVEL,
        "territorio": "1",
        "inicio": f"{ANO_INICIO}-01",
    }
    arquivos = {nome: {"url": url, "sha256": hashes[nome]} for nome, url in origens.items()}
    (pasta / "indice.json").write_text(
        json.dumps(
            {"coletado_em": instante, "arquivos": arquivos, "filtros": filtros}, ensure_ascii=False, indent=2
        ),
        encoding="utf-8",
    )
    observacoes = tuple(
        Observacao(
            indicador=INDICADOR,
            municipio_id=None,
            municipio_nome=None,
            nivel_territorial="pais",
            territorio_id="1",
            territorio_nome="Brasil",
            ano=ano,
            mes=mes,
            valor=valor,
            unidade=UNIDADE,
            natureza_valor="informado",
            estado_validacao="provisório",
            fonte=FONTE,
            edicao_fonte=hashes["sidra-1737.json"],
            atualizado_em=instante,
            versao_tratamento=VERSAO_TRATAMENTO,
        )
        for (ano, mes), valor in sorted(ler_sidra(corpos["sidra-1737.json"]).items())
    )
    return LoteIpca(
        observacoes=observacoes,
        variacao=ler_sgs(corpos["bcb-sgs-433.json"]),
        arquivos=arquivos,
        bruto=pasta,
        coletado_em=instante,
        filtros=filtros,
    )
