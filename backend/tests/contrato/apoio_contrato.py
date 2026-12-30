"""Pacotes publicados sintéticos para os testes de contrato, e como estragá-los.

Nenhum dado aqui é real. O pacote pequeno tem todos os indicadores da API; o de volume repete a contagem de
linhas por indicador do pacote completo medido em 26/12/2026 (`volumes.json`).
"""

import hashlib
import io
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.services.dimensoes import DIMENSOES
from observatorio.modelo.pacote import ArquivoIndicador, DescricaoPacote, calcular_versao
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.publicacao.pacote import gravar_versao

PARAUAPEBAS = "1505536"
CANAA = "1502152"
INDICADORES = sorted({i for ids in DIMENSOES.values() for i in ids} - {"populacao_estimada"})
CATEGORIZADOS = ("despesa_", "percentual_cfem_na_area_", "receita_cfem_declarada")
Linha = dict[str, Any]


def linha(indicador: str, **campos: Any) -> Linha:
    """Uma observação válida no esquema comum; `campos` troca o que for preciso."""
    base: Linha = dict.fromkeys(Observacao.model_fields)
    base |= {
        "indicador": indicador,
        "municipio_id": PARAUAPEBAS,
        "municipio_nome": "Parauapebas",
        "nivel_territorial": "município",
        "ano": 2025,
        "valor": Decimal("10.00"),
        "unidade": "BRL nominal",
        "natureza_valor": "informado",
        "estado_validacao": "validado",
        "fonte": "Fonte de teste",
        "edicao_fonte": "abc",
        "atualizado_em": "2026-12-24T12:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    return base | campos


def linhas_pequenas(indicador: str) -> list[Linha]:
    """Poucas linhas de cada indicador, com a forma que ele tem no pacote real."""
    if indicador.startswith("preco_"):
        global_: Linha = {"municipio_id": None, "municipio_nome": None, "nivel_territorial": "global"}
        return [linha(indicador, mes=m, unidade="USD por tonelada", **global_) for m in (1, 2)]
    extra: Linha = {}
    if indicador in ("cfem_estimada", "cfem_estimada_regra_atual"):
        extra = {"categoria": "municipio", "categoria_nome": "Município produtor"}
    elif indicador == "cfem_recebida":
        extra = {"categoria": "produtor", "categoria_nome": "Produtor"}
    elif indicador.startswith("despesa_funcao_"):
        extra = {"categoria": "total", "categoria_nome": "Total"}
    elif indicador == "cfem_arrecadada_detalhada":
        extra = {"substancia": "FERRO", "titular_id": "33592510000154", "titular_nome": "=Empresa"}
        extra["titular_tipo"] = "juridica"
    elif indicador == "cfem_autuacao":
        extra = {
            "processo_cobranca": "950000/2025",
            "substancia": "FERRO",
            "titular_id": "00000000000000",
            "titular_nome": "Titular sintético",
            "titular_tipo": "juridica",
        }
    mensal = indicador in ("cfem_arrecadada", "cfem_arrecadada_detalhada", "cfem_recebida") or (
        indicador.startswith("cfem_estimada")
    )
    meses: tuple[int | None, ...] = tuple(range(1, 13)) if mensal else (None,)
    return [
        linha(indicador, municipio_id=c, municipio_nome=MUNICIPIOS[c], mes=m, **extra)
        for c in (PARAUAPEBAS, CANAA)
        for m in meses
    ]


def linhas_de_volume(indicador: str, quantas: int, mensal: bool) -> list[Linha]:
    """`quantas` linhas de chaves distintas, com texto do tamanho médio do pacote real (~900 bytes em JSON)."""
    municipios = list(MUNICIPIOS.items())
    saida = []
    modelo = linhas_pequenas(indicador)[0]
    modelo |= {
        "fonte": "Fonte de teste, demonstrativo declarado pelo ente e entregue ao órgão federal. " * 2,
        "edicao_fonte": "f" * 64,
        "aviso": "Aviso de leitura do valor, com o tamanho típico do pacote real. " * 2,
    }
    for i in range(quantas):
        j = i // len(municipios)
        nova = dict(modelo)
        if modelo["municipio_id"] is None:
            nova |= {"ano": 2026 - i // 12, "mes": i % 12 + 1}
        else:
            codigo, nome = municipios[i % len(municipios)]
            resto = j // (12 * 23) if mensal else j // 8
            nova |= {
                "municipio_id": codigo,
                "municipio_nome": nome,
                "ano": 2026 - ((j // 12) % 23 if mensal else j % 8),
                "mes": j % 12 + 1 if mensal else None,
            }
            if indicador == "cfem_arrecadada_detalhada":
                nova["titular_id"] = f"{resto:014d}"
            elif indicador == "cfem_autuacao":
                nova["processo_cobranca"] = f"{i:06d}/{nova['ano']}"
            # Na estimativa e na recebida, a primeira fatia fica com a categoria de verdade.
            elif resto or (indicador.startswith(CATEGORIZADOS) and modelo["categoria"] is None):
                nova |= {"categoria": f"12.{resto}", "categoria_nome": f"Subfunção {resto}"}
        saida.append(nova)
    return saida


def parquet(linhas: list[Linha]) -> bytes:
    """Serializa como a publicação: dinheiro em Decimal(38, 2)."""
    inteiros = {"ano", "mes", "municipios_na_media", "mes_referencia", "ano_publicacao", "mes_publicacao"}
    brl = str(linhas[0]["unidade"]).startswith("BRL")
    esquema: dict[str, pl.DataType] = {
        campo: pl.Int64() if campo in inteiros else pl.String() for campo in Observacao.model_fields
    }
    esquema["valor"] = pl.Decimal(38, 2) if brl else pl.Float64()
    colunas = {
        c: [float(x[c]) if c == "valor" and not brl and x[c] is not None else x[c] for x in linhas]
        for c in esquema
    }
    saida = io.BytesIO()
    pl.DataFrame(colunas, schema=esquema).write_parquet(saida)
    return saida.getvalue()


def publicar_pacote(pasta: Path, manifesto: Path, por_indicador: dict[str, list[Linha]]) -> Path:
    """Grava um pacote íntegro (ponteiro, versão, hashes) com as linhas dadas."""
    arquivos = {
        "indicadores.json": manifesto.read_bytes(),
        "consumo_assistente.json": b"{}",
        "populacao.json": json.dumps([]).encode(),
    }
    indicadores: dict[str, ArquivoIndicador] = {}
    for indicador, linhas in por_indicador.items():
        nome = f"{indicador}.parquet"
        arquivos[nome] = parquet(linhas)
        indicadores[indicador] = ArquivoIndicador(
            arquivo=nome,
            sha256=hashlib.sha256(arquivos[nome]).hexdigest(),
            ano_referencia=max(x["ano"] for x in linhas),
            atualizado_em="2026-12-24T12:00:00+00:00",
        )
    hashes = {nome: hashlib.sha256(c).hexdigest() for nome, c in arquivos.items()}
    pasta.mkdir(parents=True, exist_ok=True)
    gravar_versao(pasta, arquivos, hashes, indicadores)
    return pasta


def pequeno(pasta: Path, manifesto: Path) -> Path:
    return publicar_pacote(pasta, manifesto, {i: linhas_pequenas(i) for i in INDICADORES})


def ponteiro(pasta: Path) -> DescricaoPacote:
    return DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes())


def arquivo(pasta: Path, nome: str) -> Path:
    return pasta / "versoes" / ponteiro(pasta).versao / nome


def trocar_arquivo(pasta: Path, nome: str, conteudo: bytes) -> None:
    """Troca um arquivo e refaz os hashes: o defeito passa pela integridade e chega à leitura do conteúdo."""
    atual = ponteiro(pasta)
    origem = pasta / "versoes" / atual.versao
    arquivos = {n: (origem / n).read_bytes() for n in atual.arquivos}
    arquivos[nome] = conteudo
    hashes = {n: hashlib.sha256(c).hexdigest() for n, c in arquivos.items()}
    indicadores = {
        k: i.model_copy(update={"sha256": hashes[i.arquivo]}) for k, i in atual.indicadores.items()
    }
    assert calcular_versao(hashes, indicadores) != atual.versao or conteudo == (origem / nome).read_bytes()
    gravar_versao(pasta, arquivos, hashes, indicadores)
