"""Rotas de consulta da camada publicada por dimensão (Fase 1)."""

import csv
import io
import re
from typing import Literal

from fastapi import APIRouter, HTTPException, Path, Query, Request
from fastapi.responses import Response

from observatorio.api.controllers.comum import (
    CABECALHO_AUSENTES,
    CACHE_CONTROL,
    DESCRICAO_AUSENTES,
    cabecalho_indicadores_ausentes,
    etag_da_resposta,
    nao_mudou,
    texto_seguro,
)
from observatorio.api.dtos.publicacao import Erro, ErroFiltro, RespostaDimensao, StatusIndicador, ValorReal
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services.dimensoes import (
    DIMENSOES,
    Pacote,
    RespostaGrande,
    SemValorReal,
    consultar,
    fora_da_dimensao,
    ler_pacote,
    status_geral,
    validar_manifesto_dimensao,
    valores_reais,
)

router = APIRouter(prefix="/api/v1")

# Descrições do OpenAPI. `_validar` mantém os erros 404 e 422 antes da leitura do pacote.
DIMENSAO = Path(
    description="Dimensão do observatório (RN-ENT-12). A CFEM arrecadada fica na `economica`.",
    json_schema_extra={"enum": list(DIMENSOES)},
)
MUNICIPIO = Query(
    None,
    description="Código IBGE de 7 dígitos de um dos 12 municípios da RI Carajás. Omitido: todos.",
    examples=["1505536"],
)
ANO_INICIO = Query(None, ge=1900, description="Primeiro ano do recorte, inclusive.", examples=[2015])
ANO_FIM = Query(None, ge=1900, description="Último ano do recorte, inclusive.", examples=[2025])
PERIODICIDADE = Query(
    "mensal",
    description=(
        "`mensal`: uma observação por mês. `anual`: soma da CFEM só nos anos com os 12 meses validados; "
        "os anos omitidos aparecem em `notas` (RN-CFE-05)."
    ),
)
CATEGORIA = Query(
    None,
    description=(
        "Código da categoria dentro do indicador (RN-MOD-03): na despesa por função, `12` (função), `12.361` "
        "(subfunção), `12.demais` (Demais Subfunções) ou `total`; na CFEM recebida, `produtor` ou `afetado`; na "
        "estimativa pela lei, `municipio`, `estado`, `afetados`, `uniao` ou uma parcela da União (`uniao.anm`, "
        "`uniao.dnpm`, `uniao.fndct`, `uniao.cetem`, `uniao.ibama`). Omitido: todas as categorias."
    ),
    examples=["12"],
)
INDICADOR = Query(
    None,
    description=(
        "Um ou mais indicadores da dimensão, repetindo o parâmetro (`?indicador=cfem_arrecadada&indicador=pib`). "
        "Restringe observações, `status` e `metadados` a eles, para não baixar a dimensão inteira (RN-ENT-03). "
        "Indicador de fora da dimensão responde 422. Com o sufixo `_real`, o indicador em reais nominais vem corrigido pelo "
        "IPCA (RN-MOD-28), em reais da data-base que está em `unidade`; o que não é em reais nominais, e as médias "
        "`*_acumulada` e `*_periodo`, respondem 422. O valor real só vem se pedido pelo nome. Omitido: todos os nominais "
        "da dimensão, se couberem no limite de 25.000 linhas por resposta; acima dele, a consulta responde 422."
    ),
    examples=[["cfem_arrecadada", "pib"]],
)
ERROS: dict[int | str, dict[str, object]] = {
    404: {"model": Erro, "description": "Dimensão desconhecida."},
    422: {"model": ErroFiltro, "description": "Filtro inválido ou recorte acima do limite de linhas."},
    503: {"model": Erro, "description": "Pacote publicado inválido, ilegível ou sem manifesto (RN-VPU-03)."},
}
EXEMPLO_CSV = (
    "indicador;municipio_id;municipio_nome;nivel_territorial;ano;mes;valor;unidade;natureza_valor;"
    "estado_validacao;fonte;edicao_fonte;atualizado_em;versao_tratamento;categoria;categoria_nome;grupo;"
    "conferencia;municipios_na_media;aviso;mes_referencia;conta_contabil;territorio_id;territorio_nome;substancia;"
    "titular_id;titular_nome;titular_tipo;processo_cobranca;numero_auto;processo_minerario;ano_publicacao;mes_publicacao;"
    "metodo;limitacoes\n"
    "cfem_arrecadada;1505536;Parauapebas;município;2025;1;120784171.37;BRL nominal;informado;validado;"
    "ANM, CFEM_Arrecadacao.csv;54b112be…;2026-11-25T11:44:04+00:00;1.0.0;;;;;;;;;;;;;;;;;;;;…;…\n"
)


def _validar(
    dimensao: str,
    municipio_id: str | None,
    ano_inicio: int | None,
    ano_fim: int | None,
    indicador: list[str] | None,
) -> None:
    if dimensao not in DIMENSOES:
        raise HTTPException(404, "Dimensão desconhecida")
    if municipio_id is not None and re.fullmatch(r"\d{7}", municipio_id) is None:
        raise HTTPException(422, "municipio_id deve ter sete dígitos")
    if ano_inicio is not None and ano_fim is not None and ano_inicio > ano_fim:
        raise HTTPException(422, "ano_inicio maior que ano_fim")
    if fora := fora_da_dimensao(dimensao, indicador):
        raise HTTPException(422, f"Indicador fora da dimensão {dimensao}: {', '.join(fora)}")


def _pacote(dimensao: str | None = None) -> Pacote:
    """RN-ENT-01: o pacote da requisição, com os hashes conferidos uma vez (D1); inválido responde 503."""
    try:
        pacote = ler_pacote()
        if dimensao is not None:
            validar_manifesto_dimensao(dimensao, pacote)
        return pacote
    except PublicacaoInvalida as erro:
        raise HTTPException(503, detail=str(erro)) from erro


def _consultar(
    dimensao: str,
    municipio_id: str | None,
    ano_inicio: int | None,
    ano_fim: int | None,
    periodicidade: Literal["mensal", "anual"],
    categoria: str | None,
    indicador: list[str] | None,
    pacote: Pacote,
) -> RespostaDimensao:
    try:
        return consultar(
            dimensao,
            municipio_id,
            ano_inicio,
            ano_fim,
            periodicidade=periodicidade,
            categoria=categoria,
            indicadores=indicador,
            pacote=pacote,
        )
    except PublicacaoInvalida as erro:
        raise HTTPException(503, detail=str(erro)) from erro
    except (RespostaGrande, SemValorReal) as erro:
        raise HTTPException(422, detail=str(erro)) from erro


@router.get(
    "/dimensoes/{dimensao}.csv",
    tags=["dimensoes"],
    summary="Observações de uma dimensão em CSV",
    response_class=Response,
    responses={
        200: {
            "description": (
                "CSV em UTF-8 com BOM, separado por ponto e vírgula. Cada linha traz fonte, edição, método e "
                "limitações (RN-ENT-05). Texto que começa com `=`, `+`, `-` ou `@` ganha um apóstrofo."
            ),
            "content": {"text/csv": {"schema": {"type": "string"}, "example": EXEMPLO_CSV}},
            "headers": {CABECALHO_AUSENTES: DESCRICAO_AUSENTES},
        },
        **ERROS,
    },
)
def dimensao_csv(
    request: Request,
    dimensao: str = DIMENSAO,
    municipio_id: str | None = MUNICIPIO,
    ano_inicio: int | None = ANO_INICIO,
    ano_fim: int | None = ANO_FIM,
    periodicidade: Literal["mensal", "anual"] = PERIODICIDADE,
    categoria: str | None = CATEGORIA,
    indicador: list[str] | None = INDICADOR,
) -> Response:
    """Os mesmos filtros e observações da rota JSON, para download (RN-ENT-03)."""
    _validar(dimensao, municipio_id, ano_inicio, ano_fim, indicador)
    pacote = _pacote(dimensao)
    resposta = _consultar(
        dimensao, municipio_id, ano_inicio, ano_fim, periodicidade, categoria, indicador, pacote
    )
    etag = etag_da_resposta(request, pacote)
    if (sem_mudanca := nao_mudou(request, etag)) is not None:
        return sem_mudanca
    saida = io.StringIO()
    campos = [
        "indicador",
        "municipio_id",
        "municipio_nome",
        "nivel_territorial",
        "ano",
        "mes",
        "valor",
        "unidade",
        "natureza_valor",
        "estado_validacao",
        "fonte",
        "edicao_fonte",
        "atualizado_em",
        "versao_tratamento",
        "categoria",
        "categoria_nome",
        "grupo",
        "conferencia",
        "municipios_na_media",
        "aviso",
        "mes_referencia",
        "conta_contabil",
        "territorio_id",
        "territorio_nome",
        "substancia",
        "titular_id",
        "titular_nome",
        "titular_tipo",
        "processo_cobranca",
        "numero_auto",
        "processo_minerario",
        "ano_publicacao",
        "mes_publicacao",
        "metodo",
        "limitacoes",
    ]
    escritor = csv.DictWriter(saida, fieldnames=campos, delimiter=";")
    escritor.writeheader()
    for observacao in resposta.dados:
        linha = observacao.model_dump()
        meta = resposta.metadados[observacao.indicador]
        linha["metodo"], linha["limitacoes"] = meta.metodo, meta.limitacoes
        escritor.writerow({chave: texto_seguro(valor) for chave, valor in linha.items()})
    return Response(
        "﻿" + saida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={
            "ETag": etag,
            "Cache-Control": CACHE_CONTROL,
            **cabecalho_indicadores_ausentes((s.indicador for s in resposta.status), pacote),
        },
    )


@router.get(
    "/dimensoes/{dimensao}",
    response_model=RespostaDimensao,
    tags=["dimensoes"],
    summary="Observações conferidas de uma dimensão",
    responses=ERROS,
)
def dimensao(
    request: Request,
    response: Response,
    dimensao: str = DIMENSAO,
    municipio_id: str | None = MUNICIPIO,
    ano_inicio: int | None = ANO_INICIO,
    ano_fim: int | None = ANO_FIM,
    periodicidade: Literal["mensal", "anual"] = PERIODICIDADE,
    categoria: str | None = CATEGORIA,
    indicador: list[str] | None = INDICADOR,
) -> RespostaDimensao | Response:
    """Devolve só observações conferidas do pacote publicado (RN-ENT-01, RN-VPU-10).

    No ano ainda aberto, os meses conferidos saem com `estado_validacao` = `provisório` (RN-CFE-06).

    Indicador sem publicação aparece em `status` com o motivo, sem observação inventada; temas ainda sem
    indicador aparecem em `lacunas`. Filtro inválido (`municipio_id` sem 7 dígitos, `ano_inicio` maior que
    `ano_fim`) responde 422, e também o recorte com mais de 25.000 linhas: filtre por `indicador`.

    A resposta traz `ETag`; com o mesmo valor em `If-None-Match`, a API responde 304, sem corpo.
    """
    _validar(dimensao, municipio_id, ano_inicio, ano_fim, indicador)
    pacote = _pacote(dimensao)
    resposta = _consultar(
        dimensao, municipio_id, ano_inicio, ano_fim, periodicidade, categoria, indicador, pacote
    )
    etag = etag_da_resposta(request, pacote)
    if (sem_mudanca := nao_mudou(request, etag)) is not None:
        return sem_mudanca
    response.headers["ETag"], response.headers["Cache-Control"] = etag, CACHE_CONTROL
    return resposta


@router.get(
    "/indicadores/status",
    response_model=list[StatusIndicador],
    tags=["indicadores"],
    summary="Situação de todos os indicadores do manifesto",
    responses={503: ERROS[503]},
)
def indicadores_status(request: Request, response: Response) -> list[StatusIndicador] | Response:
    """Lista cada indicador do manifesto, publicado ou não, com o motivo da ausência (RN-ENT-04).

    Os `*_real` estão em `/indicadores/valor-real`, com o nominal de cada um (RN-MOD-28).
    """
    pacote = _pacote()
    etag = etag_da_resposta(request, pacote)
    if (sem_mudanca := nao_mudou(request, etag)) is not None:
        return sem_mudanca
    response.headers["ETag"], response.headers["Cache-Control"] = etag, CACHE_CONTROL
    try:
        return status_geral(pacote=pacote)
    except PublicacaoInvalida as erro:
        raise HTTPException(503, detail=str(erro)) from erro


@router.get(
    "/indicadores/valor-real",
    response_model=list[ValorReal],
    tags=["indicadores"],
    summary="Quais indicadores têm versão real, e qual é ela",
    responses={503: ERROS[503]},
)
def indicadores_valor_real(request: Request, response: Response) -> list[ValorReal] | Response:
    """O par nominal e real de cada indicador em reais, com o índice, a data-base e o rótulo prontos (RN-MOD-28).

    Serve ao botão que alterna entre os dois: troque o nome do indicador na mesma consulta. O indicador que não está em
    nenhum par não tem versão real. Lista vazia: o pacote publicado não traz o IPCA. O mesmo par vem em
    `status[].valor_real` das dimensões e em `status.valor_real` das agregações e dos resumos.
    """
    pacote = _pacote()
    etag = etag_da_resposta(request, pacote)
    if (sem_mudanca := nao_mudou(request, etag)) is not None:
        return sem_mudanca
    response.headers["ETag"], response.headers["Cache-Control"] = etag, CACHE_CONTROL
    return valores_reais(pacote)
