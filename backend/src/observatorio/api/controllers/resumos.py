"""Rota de resumos: as contas entre anos que o front-end e o assistente não fazem (RN-ENT-01, 26/12/2026)."""

import csv
import io
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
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
from observatorio.api.dtos.publicacao import Erro, ErroFiltro
from observatorio.api.dtos.resumo import RespostaResumo, Resumo
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services.dimensoes import RespostaGrande, ler_pacote
from observatorio.api.services.resumo import RESUMIVEIS, Pedido, resumir
from observatorio.modelo.valor_real import SUFIXO, nominal_de

router = APIRouter(prefix="/api/v1", tags=["resumos"])

ERROS: dict[int | str, dict[str, object]] = {
    404: {"model": Erro, "description": "Indicador sem resumo."},
    422: {"model": ErroFiltro, "description": "Filtro inválido, soma sem sentido ou recorte grande demais."},
    503: {"model": Erro, "description": "Pacote publicado inválido, ilegível ou sem manifesto (RN-VPU-03)."},
}


def _pedido(
    indicador: Annotated[
        str,
        Path(
            description=(
                "Indicador com série anual. Com o sufixo `_real`, o indicador em reais nominais vem corrigido pelo IPCA, e a "
                "variação desconta a inflação (RN-MOD-28); o que não é em reais nominais responde 422."
            ),
            json_schema_extra={"anyOf": [{"enum": list(RESUMIVEIS)}, {"pattern": f"^[a-z_]+{SUFIXO}$"}]},
        ),
    ],
    municipio_id: Annotated[
        list[str] | None,
        Query(
            description="Um ou mais municípios da RI (código IBGE). Omitido: todos, e também a RI, o Pará, o Brasil e os grupos, quando o indicador os tem."
        ),
    ] = None,
    categoria: Annotated[
        str | None, Query(description="Uma categoria do indicador, por exemplo `total` ou `12`.")
    ] = None,
    ano_inicio: Annotated[int | None, Query(ge=1900, description="Primeiro ano, inclusive.")] = None,
    ano_fim: Annotated[int | None, Query(ge=1900, description="Último ano, inclusive.")] = None,
    somar_municipios: Annotated[
        bool,
        Query(
            description=(
                "Junta os municípios pedidos (ou os 12) numa série só, com os anos em que todos têm valor. Só em "
                "reais e em pessoas."
            )
        ),
    ] = False,
) -> Pedido:
    """Filtros comuns ao JSON e ao CSV; erro de filtro responde antes da leitura do pacote."""
    nominal = nominal_de(indicador) or indicador
    if nominal not in RESUMIVEIS:
        raise HTTPException(404, "Indicador sem resumo")
    pedido = Pedido(
        indicador=nominal,
        municipios=tuple(dict.fromkeys(municipio_id or ())),
        categoria=categoria,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
        somar_municipios=somar_municipios,
        real=nominal != indicador,
    )
    if erro := pedido.conferir():
        raise HTTPException(422, erro)
    return pedido


Filtros = Annotated[Pedido, Depends(_pedido)]


def _responder(request: Request, pedido: Pedido, formato: Literal["json", "csv"]) -> Response:
    try:
        pacote = ler_pacote()
        resposta = resumir(pedido, pacote)
        etag = etag_da_resposta(request, pacote)
        if (sem_mudanca := nao_mudou(request, etag)) is not None:
            return sem_mudanca
    except PublicacaoInvalida as erro:
        raise HTTPException(503, detail=str(erro)) from erro
    except (RespostaGrande, ValueError) as erro:
        raise HTTPException(422, detail=str(erro)) from erro
    cabecalhos = {"ETag": etag, "Cache-Control": CACHE_CONTROL}
    if formato == "json":
        return Response(resposta.model_dump_json(), media_type="application/json", headers=cabecalhos)
    cabecalhos.update(cabecalho_indicadores_ausentes((resposta.status.indicador,), pacote))
    saida = io.StringIO()
    escritor = csv.DictWriter(saida, fieldnames=[*Resumo.model_fields, "metodo", "limitacoes"], delimiter=";")
    escritor.writeheader()
    meta = resposta.status.metadados
    metodo = f"Comparação entre anos calculada pelo observatório. {meta.metodo}"
    for item in resposta.dados:
        linha = item.model_dump() | {"metodo": metodo, "limitacoes": meta.limitacoes}
        escritor.writerow({chave: texto_seguro(valor) for chave, valor in linha.items()})
    return Response("\ufeff" + saida.getvalue(), media_type="text/csv; charset=utf-8", headers=cabecalhos)


@router.get(
    "/resumos/{indicador}.csv",
    summary="Variação, soma, maior e menor valor em CSV",
    response_class=Response,
    responses={
        200: {
            "description": "Os mesmos resumos do JSON, em UTF-8 com BOM e ponto e vírgula, com fonte, método e limitações.",
            "content": {"text/csv": {"schema": {"type": "string"}}},
            "headers": {CABECALHO_AUSENTES: DESCRICAO_AUSENTES},
        },
        **ERROS,
    },
)
def resumo_csv(request: Request, pedido: Filtros) -> Response:
    """Os mesmos filtros da rota JSON, para download (RN-ENT-03, RN-ENT-05)."""
    return _responder(request, pedido, "csv")


@router.get(
    "/resumos/{indicador}",
    response_model=RespostaResumo,
    summary="Variação, soma, maior e menor valor de cada série",
    responses=ERROS,
)
def resumo(request: Request, pedido: Filtros) -> Response:
    """As contas entre anos, prontas para o portal e para o assistente (RN-ENT-01).

    Uma linha por série (território e categoria), só com anos fechados e completos. `ano_inicial` e `ano_final` dizem
    que anos foram comparados, que podem não ser os pedidos.
    """
    return _responder(request, pedido, "json")
