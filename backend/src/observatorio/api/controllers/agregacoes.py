"""Rota de agregação da CFEM: total da RI, participação, ranking e filtros livres (D1, D2 e D9, 23/12/2026)."""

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
from observatorio.api.dtos.agregacao import Agregado, RespostaAgregacao
from observatorio.api.dtos.publicacao import Erro, ErroFiltro
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services.agregacao import (
    AGREGAVEIS,
    AGREGAVEIS_REAIS,
    Base,
    Grupo,
    Media,
    Recorte,
    agregar,
)
from observatorio.api.services.dimensoes import RespostaGrande, ler_pacote
from observatorio.modelo.observacao import TipoTitular
from observatorio.modelo.valor_real import SUFIXO

router = APIRouter(prefix="/api/v1", tags=["agregacoes"])

ERROS: dict[int | str, dict[str, object]] = {
    404: {"model": Erro, "description": "Indicador sem agregação."},
    422: {"model": ErroFiltro, "description": "Filtro inválido ou recorte acima do limite de linhas."},
    503: {"model": Erro, "description": "Pacote publicado inválido, ilegível ou sem manifesto (RN-VPU-03)."},
}


def _recorte(
    indicador: Annotated[
        str,
        Path(
            description=(
                "Indicador da CFEM a somar: os mensais ou `cfem_autuada`, a cobrança por ano (RN-CFE-13). Com o sufixo "
                "`_real`, cada parcela é corrigida pelo IPCA antes da soma (RN-MOD-28): o ano inteiro pela média do "
                "índice no ano; parte do ano, ou agrupado por `mes`, cada mês pelo seu índice."
            ),
            json_schema_extra={"enum": [*AGREGAVEIS, *AGREGAVEIS_REAIS]},
        ),
    ],
    agrupar: Annotated[
        list[Grupo],
        Query(
            description=(
                "Um ou mais campos, repetindo o parâmetro. `ano` dá a evolução; `ano` e `municipio`, o ranking e a "
                "participação de cada ano; `periodo`, uma linha só com todos os anos; `substancia` ou `titular`, só na `cfem_arrecadada` e na `cfem_autuada`, os maiores."
            )
        ),
    ] = ["ano"],  # noqa: B006 - o FastAPI copia o valor padrão
    base: Annotated[
        Base,
        Query(
            description=(
                "Denominador de `participacao`, no mesmo período e categoria. `recorte`: tudo o que a consulta "
                "selecionou. `ri`: o total da RI com os mesmos filtros, menos o de município (peso de Parauapebas e "
                "Canaã na RI). `para` e `brasil`: os totais anuais da estimativa pela lei (peso na cota do estado)."
            )
        ),
    ] = "recorte",
    municipio_id: Annotated[
        list[str] | None,
        Query(
            description="Um ou mais municípios da RI (código IBGE), somados se não agrupados. Omitido: todos."
        ),
    ] = None,
    categoria: Annotated[
        str | None,
        Query(
            description=(
                "Categoria da CFEM recebida (`produtor`, `afetado`) ou da estimativa (`municipio`, `estado`, "
                "`afetados`, `uniao`, `uniao.*`). Nesses indicadores, filtre ou agrupe por ela."
            )
        ),
    ] = None,
    substancia: Annotated[
        list[str] | None,
        Query(description="Uma ou mais substâncias agrupadas, por exemplo `FERRO` (RN-CFE-28)."),
    ] = None,
    titular_id: Annotated[
        list[str] | None, Query(description="Um ou mais titulares, pelo `titular_id` da resposta.")
    ] = None,
    tipo_titular: Annotated[
        TipoTitular | None,
        Query(
            description=(
                "Só titulares pessoa física (`fisica`) ou só pessoa jurídica (`juridica`), como a ANM os classifica "
                "(RN-CFE-18). Só na `cfem_arrecadada` e na `cfem_autuada`. Sem tipo no arquivo da ANM, o valor fica "
                "fora dos dois, e `notas` diz quanto. Omitido: todos."
            )
        ),
    ] = None,
    ano_inicio: Annotated[int | None, Query(ge=1900, description="Primeiro ano, inclusive.")] = None,
    ano_fim: Annotated[int | None, Query(ge=1900, description="Último ano, inclusive.")] = None,
    mes_inicio: Annotated[
        int,
        Query(
            ge=1,
            le=12,
            description="Primeiro mês somado em cada ano. Com `mes_fim`, compara o mesmo período.",
        ),
    ] = 1,
    mes_fim: Annotated[int, Query(ge=1, le=12, description="Último mês somado em cada ano.")] = 12,
    limite: Annotated[
        int | None,
        Query(
            ge=1, description="Só os N maiores de cada período e categoria; a base não muda. Omitido: todos."
        ),
    ] = None,
    comparar_media: Annotated[
        Media | None,
        Query(
            description=(
                "Acrescenta a média por município da RI, do Pará e do Brasil e quantas vezes o valor é cada uma "
                "(RN-CFE-27). A opção diz o denominador da média. Com `agrupar=ano`, a do ano ou, com `mes_fim`, a de "
                "janeiro até ele; sem `ano`, a dos anos inteiros somados. Em valor real, só por ano inteiro. Na `cfem_arrecadada`, aceita uma substância por "
                "linha, só por ano inteiro. Exige um município por linha e, na estimativa, `categoria=municipio`; não "
                "aceita titular nem `tipo_titular`, `agrupar=mes` nem recorte que não comece em janeiro."
            )
        ),
    ] = None,
) -> Recorte:
    """Filtros comuns ao JSON e ao CSV; erro de filtro responde antes da leitura do pacote."""
    real = indicador in AGREGAVEIS_REAIS
    if not real and indicador not in AGREGAVEIS:
        raise HTTPException(404, "Indicador sem agregação")
    recorte = Recorte(
        indicador=indicador.removesuffix(SUFIXO) if real else indicador,
        agrupar=tuple(dict.fromkeys(agrupar)),
        base=base,
        municipios=tuple(dict.fromkeys(municipio_id or ())),
        categoria=categoria,
        substancias=tuple(dict.fromkeys(s.strip().upper() for s in substancia or ())),
        titulares=tuple(dict.fromkeys(titular_id or ())),
        tipo_titular=tipo_titular,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
        mes_inicio=mes_inicio,
        mes_fim=mes_fim,
        limite=limite,
        comparar_media=comparar_media,
        real=real,
    )
    if erro := recorte.conferir():
        raise HTTPException(422, erro)
    return recorte


Filtros = Annotated[Recorte, Depends(_recorte)]


def _responder(request: Request, recorte: Recorte, formato: Literal["json", "csv"]) -> Response:
    try:
        pacote = ler_pacote()
        resposta = agregar(recorte, pacote)
        etag = etag_da_resposta(request, pacote)
        if (sem_mudanca := nao_mudou(request, etag)) is not None:
            return sem_mudanca
    except PublicacaoInvalida as erro:
        raise HTTPException(503, detail=str(erro)) from erro
    except RespostaGrande as erro:
        raise HTTPException(422, detail=str(erro)) from erro
    cabecalhos = {"ETag": etag, "Cache-Control": CACHE_CONTROL}
    if formato == "json":
        return Response(resposta.model_dump_json(), media_type="application/json", headers=cabecalhos)
    cabecalhos.update(cabecalho_indicadores_ausentes((resposta.status.indicador,), pacote))
    if not resposta.dados:
        consulta = str(request.query_params)
        destino = f"{recorte.indicador}?{consulta}" if consulta else recorte.indicador
        cabecalhos["Link"] = f'<{destino}>; rel="alternate"; type="application/json"'
    saida = io.StringIO()
    escritor = csv.DictWriter(
        saida, fieldnames=[*Agregado.model_fields, "metodo", "limitacoes"], delimiter=";"
    )
    escritor.writeheader()
    meta = resposta.status.metadados
    metodo = f"Soma calculada pelo observatório sobre as observações publicadas. {meta.metodo}"
    for item in resposta.dados:
        linha = item.model_dump() | {"metodo": metodo, "limitacoes": meta.limitacoes}
        escritor.writerow({chave: texto_seguro(valor) for chave, valor in linha.items()})
    return Response("\ufeff" + saida.getvalue(), media_type="text/csv; charset=utf-8", headers=cabecalhos)


@router.get(
    "/agregacoes/{indicador}.csv",
    summary="Somas da CFEM na RI em CSV",
    response_class=Response,
    responses={
        200: {
            "description": "As mesmas somas do JSON, em UTF-8 com BOM e ponto e vírgula, com fonte, método e limitações.",
            "content": {"text/csv": {"schema": {"type": "string"}}},
            "headers": {
                CABECALHO_AUSENTES: DESCRICAO_AUSENTES,
                "Link": {
                    "description": "Com o CSV vazio, aponta para o JSON do mesmo recorte com notas e cobertura.",
                    "schema": {"type": "string"},
                },
            },
        },
        **ERROS,
    },
)
def agregacao_csv(request: Request, recorte: Filtros) -> Response:
    """Os mesmos filtros da rota JSON, para download (RN-ENT-03, RN-ENT-05)."""
    return _responder(request, recorte, "csv")


@router.get(
    "/agregacoes/{indicador}",
    response_model=RespostaAgregacao,
    summary="Somas, participações e rankings da CFEM na RI",
    responses=ERROS,
)
def agregacao(request: Request, recorte: Filtros) -> Response:
    """Soma, na hora, observações já publicadas dos municípios da RI Carajás (RN-ENT-01, RN-TER-02).

    O município sem linha em algum mês entra na soma com o que tem, e o ano em aberto é somado até o último mês
    publicado, com `parcial` verdadeiro e estado `provisório` (RN-CFE-05, exceção de 24/12/2026). O que falta está
    em `aviso` e em `meses_ausentes`. Filtros incompatíveis respondem 422.
    """
    return _responder(request, recorte, "json")
