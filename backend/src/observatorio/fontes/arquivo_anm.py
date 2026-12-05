"""Fonte ANM (dados abertos): arquivo das versões dos três CSV da CFEM e o que mudou entre elas (RN-TMP-18).

A ANM republica `CFEM_Arrecadacao.csv`, `CFEM_Distribuicao.csv` e `CFEM_Autuacao.csv` sem aviso e sem
histórico; o `Last-Modified` não prova mudança, vale o SHA-256. Este módulo baixa os três, resume cada um
(tamanho, SHA-256, linhas e total do recorte dos 12 municípios por ano) e compara uma versão com a anterior:
linhas adicionadas, removidas e modificadas (iguais em tudo menos no valor), só com contagens e somas por ano
e município, sem linhas brutas nem CPF/CNPJ. Não converte em observação nem publica: os brutos vão para uma
Release `anm-*`, de onde a coleta da CFEM os lê (RN-FON-13).

Portado de `scripts/cfem/arquivar_anm.py`, `anm_arquivos.py` e `comparar_versoes_anm.py` em 05/12/2026,
com o mesmo formato de manifesto (SHA-256 em maiúsculas, instantes `AAAA-MM-DDTHH:MM:SS.mmmZ`), para que o
histórico da branch `arquivo-anm` continue comparável. As linhas são lidas em bytes e decodificadas uma a uma
como cp1252: o hash precisa ser o do arquivo original, e os arquivos têm centenas de MB.
"""

import csv
import hashlib
import json
import shutil
import ssl
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, TypedDict
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from observatorio.modelo.territorios import MUNICIPIOS

BASE = "https://dadosabertos.anm.gov.br/CFEM"
ENCODING = "cp1252"
AGENTE = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
ESPERAS_ENTRE_TENTATIVAS: tuple[float, ...] = (2, 5, 15)  # segundos; 4 tentativas no total


@dataclass(frozen=True)
class ArquivoAnm:
    """Um dos CSV da ANM e as colunas que localizam ano, valor e município no recorte."""

    url: str
    delimitador: str
    ano: str
    valor: str
    local: str
    por_codigo: bool
    """O município vem pelo código IBGE (arrecadação, distribuição) ou pelo nome com a UF (autuação)."""
    uf: str | None = None


ARQUIVOS: dict[str, ArquivoAnm] = {
    "arrecadacao": ArquivoAnm(
        f"{BASE}/CFEM_Arrecadacao.csv", ",", "Ano", "ValorRecolhido", "CodigoMunicipio", True
    ),
    "distribuicao": ArquivoAnm(f"{BASE}/CFEM_Distribuicao.csv", ",", "Ano", "Valor", "CodigoEnte", True),
    "autuacao": ArquivoAnm(
        f"{BASE}/CFEM_Autuacao.csv", ";", "AnoPublicação", "Valor", "Município", False, uf="UF"
    ),
}


class Cabecalhos(TypedDict):
    last_modified: str | None
    etag: str | None
    content_type: str | None
    content_length: str | None


class Agregado(TypedDict):
    linhas: int
    valor: str


class Modificado(TypedDict):
    linhas: int
    valor_antes: str
    valor_depois: str


class Resumo(TypedDict):
    bytes: int
    sha256: str
    linhas: int
    cabecalho: str
    recorte_por_ano: dict[str, Agregado]


class Comparacao(TypedDict):
    fonte: str
    linhas_antigo: int
    linhas_novo: int
    adicionadas: int
    removidas: int
    modificadas: int
    cabecalho_alterado: bool
    recorte_adicionadas: dict[str, dict[str, Agregado]]
    recorte_removidas: dict[str, dict[str, Agregado]]
    recorte_modificadas: dict[str, dict[str, Modificado]]


@dataclass(frozen=True)
class Resultado:
    mudou: bool
    arquivos_alterados: list[str]
    tag: str


Baixador = Callable[[str, Path], Cabecalhos]


class ErroTransitorio(OSError):
    """Falha que vale repetir: rede interrompida, tempo esgotado ou HTTP 5xx."""


# --- leitura das linhas -------------------------------------------------------------------------------


def _chave_nome(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


_POR_NOME = {_chave_nome(nome): nome for nome in MUNICIPIOS.values()}


def decodificar(linha: bytes) -> str:
    return linha.decode(ENCODING, errors="replace").rstrip("\r\n")


def separar(linha: str, fonte: str) -> list[str]:
    return next(csv.reader([linha], delimiter=ARQUIVOS[fonte].delimitador))


def indices(cabecalho: list[str], fonte: str) -> dict[str, int]:
    """Posição das colunas de ano, valor, município e UF; a que faltar fica de fora (a linha sai do recorte)."""
    arquivo = ARQUIVOS[fonte]
    nomes = [c.lstrip("﻿") for c in cabecalho]
    colunas = {"ano": arquivo.ano, "valor": arquivo.valor, "local": arquivo.local}
    if arquivo.uf:
        colunas["uf"] = arquivo.uf
    return {chave: nomes.index(coluna) for chave, coluna in colunas.items() if coluna in nomes}


def valor_decimal(texto: str) -> Decimal:
    """'1.234,56' → Decimal('1234.56'). Só para o resumo do arquivo: valor ilegível conta como zero aqui."""
    try:
        return Decimal(texto.strip().replace(".", "").replace(",", ".") or "0")
    except InvalidOperation:
        return Decimal(0)


def interpretar(colunas: list[str], idx: dict[str, int], fonte: str) -> tuple[int, str, Decimal] | None:
    """(ano, nome do município, valor) se a linha é do recorte dos 12 municípios (RN-TER-01); senão None."""
    try:
        local = colunas[idx["local"]].strip()
        ano = int(colunas[idx["ano"]])
        valor = valor_decimal(colunas[idx["valor"]])
        if ARQUIVOS[fonte].por_codigo:
            nome = MUNICIPIOS.get(local)
        else:
            nome = _POR_NOME.get(_chave_nome(local))
            if "uf" in idx and colunas[idx["uf"]].strip().upper() != "PA":
                nome = None
    except (KeyError, IndexError, ValueError):
        return None
    return (ano, nome, valor) if nome else None


def ler_cabecalho(arquivo: Path, fonte: str) -> list[str]:
    with arquivo.open("rb") as f:
        return separar(decodificar(f.readline()), fonte)


# --- download ---------------------------------------------------------------------------------------


def _baixar_uma_vez(url: str, destino: Path, certificado: Path | None) -> Cabecalhos:
    """GET com User-Agent de navegador (a ANM devolve 403 sem ele) e TLS verificado, em fluxo."""
    contexto = ssl.create_default_context()
    if certificado:
        contexto.load_verify_locations(cafile=str(certificado))  # a ANM não envia o intermediário
    destino.parent.mkdir(parents=True, exist_ok=True)
    requisicao = Request(
        url, headers={"User-Agent": AGENTE, "Accept": "*/*", "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.5"}
    )
    try:
        with urlopen(requisicao, timeout=600, context=contexto) as resposta, destino.open("wb") as saida:
            shutil.copyfileobj(resposta, saida, 1 << 20)
            h = resposta.headers
            return {
                "last_modified": h.get("Last-Modified"),
                "etag": h.get("ETag"),
                "content_type": h.get("Content-Type"),
                "content_length": h.get("Content-Length"),
            }
    except HTTPError as erro:
        if erro.code >= 500:
            raise ErroTransitorio(f"{url}: HTTP {erro.code}") from erro
        raise OSError(f"{url}: HTTP {erro.code}") from erro
    except (URLError, TimeoutError, ConnectionError) as erro:
        raise ErroTransitorio(f"{url}: {type(erro).__name__}: {erro}") from erro


def baixar(
    url: str,
    destino: Path,
    certificado: Path | None = None,
    esperas: tuple[float, ...] = ESPERAS_ENTRE_TENTATIVAS,
    dormir: Callable[[float], None] = time.sleep,
) -> Cabecalhos:
    """RN-TMP-18: baixa com novas tentativas (espera crescente) quando a falha é transitória; 4xx não repete."""
    for espera in esperas:
        try:
            return _baixar_uma_vez(url, destino, certificado)
        except ErroTransitorio as erro:
            print(f"Tentativa falhou ({erro}); nova tentativa em {espera}s.", file=sys.stderr)
            destino.unlink(missing_ok=True)
            dormir(espera)
    return _baixar_uma_vez(url, destino, certificado)


# --- resumo e comparação ----------------------------------------------------------------------------


def resumir(arquivo: Path, fonte: str) -> Resumo:
    """RN-TMP-18: impressão digital do arquivo (bytes, SHA-256 em maiúsculas, linhas) e recorte por ano."""
    sha, tamanho, linhas = hashlib.sha256(), 0, 0
    por_ano: dict[int, tuple[int, Decimal]] = defaultdict(lambda: (0, Decimal(0)))
    idx: dict[str, int] = {}
    cabecalho = ""
    with arquivo.open("rb") as f:
        for n, bruto in enumerate(f):
            sha.update(bruto)
            tamanho += len(bruto)
            if n == 0:
                cabecalho = decodificar(bruto).lstrip("﻿")
                idx = indices(separar(cabecalho, fonte), fonte)
                continue
            linhas += 1
            try:
                achado = interpretar(separar(decodificar(bruto), fonte), idx, fonte)
            except csv.Error:
                continue
            if achado:
                contagem, soma = por_ano[achado[0]]
                por_ano[achado[0]] = (contagem + 1, soma + achado[2])
    return {
        "bytes": tamanho,
        "sha256": sha.hexdigest().upper(),
        "linhas": linhas,
        "cabecalho": cabecalho,
        "recorte_por_ano": {
            str(a): {"linhas": c, "valor": f"{v:.2f}"} for a, (c, v) in sorted(por_ano.items())
        },
    }


def _linhas(arquivo: Path) -> Iterator[bytes]:
    with arquivo.open("rb") as f:
        f.readline()  # cabeçalho
        yield from f


def _agregar(linhas: list[bytes], fonte: str, idx: dict[str, int]) -> dict[str, dict[str, Agregado]]:
    por_ano: dict[str, dict[str, tuple[int, Decimal]]] = defaultdict(dict)
    for bruto in linhas:
        try:
            achado = interpretar(separar(decodificar(bruto), fonte), idx, fonte)
        except csv.Error:  # linha que não é CSV válido sozinha (ex.: quebra de linha dentro de aspas)
            continue
        if achado:
            ano, nome, valor = achado
            contagem, soma = por_ano[str(ano)].get(nome, (0, Decimal(0)))
            por_ano[str(ano)][nome] = (contagem + 1, soma + valor)
    return {
        a: {m: {"linhas": c, "valor": f"{v:.2f}"} for m, (c, v) in sorted(ms.items())}
        for a, ms in sorted(por_ano.items())
    }


def _chave_sem_valor(bruto: bytes, fonte: str, coluna_valor: int) -> tuple[str, ...] | None:
    try:
        colunas = separar(decodificar(bruto), fonte)
    except csv.Error:
        return None
    if coluna_valor >= len(colunas):
        return None
    return tuple(colunas[:coluna_valor] + colunas[coluna_valor + 1 :])


def _parear(
    removidas: list[bytes], adicionadas: list[bytes], fonte: str, coluna_valor: int
) -> tuple[list[tuple[bytes, bytes]], list[bytes], list[bytes]]:
    """Separa os pares (antes, depois) com a mesma chave sem o valor; devolve (pares, removidas, adicionadas).

    Com mais de uma linha na mesma chave, os pares seguem a ordem do arquivo e o excedente fica como
    removida ou adicionada.
    """
    fila: dict[tuple[str, ...], list[bytes]] = defaultdict(list)
    so_removidas: list[bytes] = []
    for linha in removidas:
        chave = _chave_sem_valor(linha, fonte, coluna_valor)
        if chave is None:
            so_removidas.append(linha)
        else:
            fila[chave].append(linha)
    pares: list[tuple[bytes, bytes]] = []
    so_adicionadas: list[bytes] = []
    for linha in adicionadas:
        chave = _chave_sem_valor(linha, fonte, coluna_valor)
        espera = fila.get(chave) if chave is not None else None
        if espera:
            pares.append((espera.pop(0), linha))
        else:
            so_adicionadas.append(linha)
    for sobra in fila.values():
        so_removidas += sobra
    return pares, so_removidas, so_adicionadas


def _agregar_modificadas(
    pares: list[tuple[bytes, bytes]], fonte: str, idx: dict[str, int]
) -> dict[str, dict[str, Modificado]]:
    antes = _agregar([a for a, _ in pares], fonte, idx)
    depois = _agregar([d for _, d in pares], fonte, idx)
    return {
        ano: {
            m: {"linhas": r["linhas"], "valor_antes": r["valor"], "valor_depois": depois[ano][m]["valor"]}
            for m, r in ms.items()
        }
        for ano, ms in antes.items()
    }


def comparar(fonte: str, antigo: Path, novo: Path) -> Comparacao:
    """RN-TMP-18: o que mudou entre duas versões do mesmo arquivo, por linha inteira, no recorte."""
    cab_antigo, cab_novo = ler_cabecalho(antigo, fonte), ler_cabecalho(novo, fonte)
    restante: Counter[int] = Counter()
    total_antigo = 0
    for linha in _linhas(antigo):
        restante[hash(linha)] += 1
        total_antigo += 1
    adicionadas: list[bytes] = []
    total_novo = 0
    for linha in _linhas(novo):
        total_novo += 1
        h = hash(linha)
        if restante[h] > 0:
            restante[h] -= 1
        else:
            adicionadas.append(linha)
    removidas: list[bytes] = []
    for linha in _linhas(antigo):
        h = hash(linha)
        if restante[h] > 0:
            restante[h] -= 1
            removidas.append(linha)
    idx = indices(cab_novo, fonte)
    pares: list[tuple[bytes, bytes]] = []
    if cab_antigo == cab_novo and "valor" in idx:  # com colunas diferentes não há chave comum para parear
        pares, removidas, adicionadas = _parear(removidas, adicionadas, fonte, idx["valor"])
    return {
        "fonte": fonte,
        "linhas_antigo": total_antigo,
        "linhas_novo": total_novo,
        "adicionadas": len(adicionadas),
        "removidas": len(removidas),
        "modificadas": len(pares),
        "cabecalho_alterado": cab_antigo != cab_novo,
        "recorte_adicionadas": _agregar(adicionadas, fonte, idx),
        "recorte_removidas": _agregar(removidas, fonte, idx),
        "recorte_modificadas": _agregar_modificadas(pares, fonte, idx),
    }


def texto_markdown(r: Comparacao) -> str:
    saida = [
        f"### {r['fonte']}",
        "",
        (
            f"- Linhas: {r['linhas_antigo']} → {r['linhas_novo']} (adicionadas {r['adicionadas']}, "
            f"removidas {r['removidas']}, modificadas {r['modificadas']})."
        ),
    ]
    if r["modificadas"]:
        saida.append("- Modificada: linha igual à anterior em todas as colunas, menos no valor.")
    if r["cabecalho_alterado"]:
        saida.append(
            "- **O cabeçalho (colunas) mudou.** Sem colunas iguais, nenhuma linha é tratada como modificada."
        )
    for rotulo, recorte in (("Adicionadas", r["recorte_adicionadas"]), ("Removidas", r["recorte_removidas"])):
        if recorte:
            saida += [
                "",
                f"{rotulo} no recorte dos 12 municípios:",
                "",
                "| Ano | Município | Linhas | Valor (R$) |",
                "| --- | --- | ---: | ---: |",
            ]
            saida += [
                f"| {a} | {m} | {v['linhas']} | {v['valor']} |"
                for a, ms in recorte.items()
                for m, v in ms.items()
            ]
    if r["recorte_modificadas"]:
        saida += [
            "",
            "Modificadas no recorte dos 12 municípios:",
            "",
            "| Ano | Município | Linhas | Valor antes (R$) | Valor depois (R$) | Diferença (R$) |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
        saida += [
            f"| {a} | {m} | {v['linhas']} | {v['valor_antes']} | {v['valor_depois']} | "
            f"{Decimal(v['valor_depois']) - Decimal(v['valor_antes']):.2f} |"
            for a, ms in r["recorte_modificadas"].items()
            for m, v in ms.items()
        ]
    return "\n".join(saida) + "\n"


# --- arquivamento -----------------------------------------------------------------------------------


def iso_utc(instante: datetime) -> str:
    """Formato do manifesto: 2026-10-30T12:00:00.000Z."""
    instante = instante.astimezone(UTC)
    return instante.strftime("%Y-%m-%dT%H:%M:%S.") + f"{instante.microsecond // 1000:03d}Z"


def _ler_manifesto(caminho: Path) -> list[dict[str, Any]]:
    try:
        entradas: list[dict[str, Any]] = json.loads(caminho.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    return entradas


def arquivar(
    pasta: Path,
    manifesto: Path,
    baixador: Baixador,
    anterior: Path | None = None,
    instante: datetime | None = None,
) -> Resultado:
    """RN-TMP-18: baixa os três arquivos e, se algum SHA-256 mudou desde a última entrada do manifesto,
    grava `diferencas.md` na pasta e acrescenta uma entrada ao manifesto. Sem mudança, o manifesto fica intacto.
    """
    entradas = _ler_manifesto(manifesto)
    ultima: dict[str, Any] = entradas[-1]["arquivos"] if entradas else {}
    instante = instante or datetime.now(UTC)
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos: dict[str, dict[str, Any]] = {}
    mudou: list[str] = []
    for nome, arquivo in ARQUIVOS.items():
        destino = pasta / f"{nome}.csv"
        cabecalhos = baixador(arquivo.url, destino)
        resumo = resumir(destino, nome)
        alterado = ultima.get(nome, {}).get("sha256") != resumo["sha256"]
        if alterado:
            mudou.append(nome)
        arquivos[nome] = {"url": arquivo.url, **cabecalhos, **resumo, "mudou": alterado}
    resultado = Resultado(bool(mudou), mudou, f"anm-{instante:%Y-%m-%d-%H%M}")
    if not mudou:
        return resultado
    diferencas = []
    for nome in mudou:
        antigo = anterior / f"{nome}.csv" if anterior else None
        if antigo and antigo.exists():
            diferencas.append(texto_markdown(comparar(nome, antigo, pasta / f"{nome}.csv")))
        else:
            diferencas.append(
                f"### {nome}\n\nSem versão anterior arquivada para comparar (primeira coleta ou arquivo novo).\n"
            )
    (pasta / "diferencas.md").write_text(
        f"# Diferenças da coleta de {instante:%d/%m/%Y}\n\n" + "\n".join(diferencas), encoding="utf-8"
    )
    entradas.append({"coletado_em": iso_utc(instante), "release": resultado.tag, "arquivos": arquivos})
    manifesto.parent.mkdir(parents=True, exist_ok=True)
    manifesto.write_text(json.dumps(entradas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return resultado
