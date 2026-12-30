"""Contrato da rota de agregação da CFEM (D1, D2 e D9 do plano das páginas da CFEM, 23/12/2026)."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from observatorio.api.dtos.publicacao import StatusDaConsulta


class Agregado(BaseModel):
    """Uma soma de observações publicadas. Os campos do grupo que não foi pedido em `agrupar` vêm nulos."""

    indicador: str = Field(
        description="Indicador somado; com substância ou titular, `cfem_arrecadada_detalhada` ou `cfem_autuacao`."
    )
    ano: int | None = Field(description="Ano, se agrupado por `ano`.")
    mes: int | None = Field(description="Mês, se agrupado por `mes`.")
    municipio_id: str | None = Field(description="Código IBGE, se agrupado por `municipio`.")
    municipio_nome: str | None
    categoria: str | None = Field(
        description="Categoria somada (RN-MOD-03); categorias diferentes nunca se somam."
    )
    categoria_nome: str | None
    substancia: str | None = Field(
        description="Substância agrupada (RN-CFE-28), se agrupado por `substancia`."
    )
    titular_id: str | None = Field(description="CNPJ ou CPF mascarado, se agrupado por `titular`.")
    titular_nome: str | None
    valor: Decimal = Field(description="Soma decimal, em texto (RN-CFE-11).", examples=["2883400000.00"])
    unidade: str
    natureza_valor: Literal["informado", "zero real", "zero calculado", "zero arredondado"]
    valor_base: Decimal | None = Field(
        description="Denominador da participação, no mesmo período e categoria (RN-MOD-17); nulo se não houver."
    )
    participacao: Decimal | None = Field(
        description="`valor` ÷ `valor_base`, em %, com 4 casas; soma sobre soma (RN-MOD-18).",
        examples=["44.6800"],
    )
    resto_da_base: Decimal | None = Field(
        description="`valor_base` − `valor`. Com `base=para`, o Pará menos a RI; nulo se não houver base."
    )
    estado_validacao: Literal["validado", "provisório"] = Field(
        description="O pior estado entre as observações somadas e as da base."
    )
    parcial: bool = Field(
        description=(
            "Verdadeiro se a soma ou a base inclui observações provisórias (RN-CFE-06) ou se algum mês pedido "
            "não tem publicação em nenhum município da RI (RN-CFE-08). As autuações do ano da coleta são provisórias."
        )
    )
    ultimo_mes: int | None = Field(
        description="Último mês efetivamente incluído no valor, no ano mais recente da soma. Nulo nas autuações."
    )
    municipios_com_valor: int = Field(
        description="Municípios distintos que compõem o valor, incluindo zeros informados."
    )
    municipios_com_meses_ausentes: int = Field(
        description="Municípios do recorte sem linha em algum mês publicado para a RI; ver `meses_ausentes`. "
        "Sempre 0 nas autuações, que não têm mês."
    )
    aviso: str | None = Field(
        description=(
            "Ressalvas de cobertura, inclusive meses com arrecadação geral e sem linha no detalhe pedido. "
            "Nas autuações, informa que os valores são de cobrança (RN-CFE-17) e cobre anos e municípios sem autuação."
        )
    )

    fonte: str
    edicao_fonte: str | None
    atualizado_em: str | None
    versao_tratamento: str
    media_ri: Decimal | None = Field(
        default=None,
        description="Média por município da RI no mesmo período, só com `comparar_media` (RN-CFE-27).",
    )
    vezes_media_ri: Decimal | None = Field(
        default=None, description="`valor` ÷ `media_ri`, com 2 casas: quantas vezes a média da RI."
    )
    media_para: Decimal | None = Field(
        default=None,
        description="Média por município do Pará no mesmo período, só com `comparar_media` (RN-CFE-27).",
    )
    vezes_media_para: Decimal | None = Field(
        default=None, description="`valor` ÷ `media_para`, com 2 casas: quantas vezes a média do Pará."
    )
    media_brasil: Decimal | None = Field(
        default=None,
        description="Média por município do Brasil no mesmo período, só com `comparar_media` (RN-CFE-27).",
    )
    vezes_media_brasil: Decimal | None = Field(
        default=None, description="`valor` ÷ `media_brasil`, com 2 casas: quantas vezes a média do Brasil."
    )
    media_maiores_mineradores_para: Decimal | None = Field(
        default=None,
        description=(
            "Média por município dos 8 mineradores do Pará, sem Parauapebas e Canaã dos Carajás, no mesmo período, só "
            "com `comparar_media` (RN-TER-09, RN-CFE-27). Desde 2013; não existe por substância."
        ),
    )
    vezes_media_maiores_mineradores_para: Decimal | None = Field(
        default=None,
        description=(
            "`valor` ÷ `media_maiores_mineradores_para`, com 2 casas: quantas vezes a média dos mineradores do Pará."
        ),
    )
    posicao: int | None = Field(
        default=None,
        description=(
            "Posição pelo `valor`, do maior para o menor, no mesmo período e categoria; não muda com `limite`. "
            "Valores iguais têm a mesma posição (1, 1, 3) e saem em ordem de código. Com `base=ri` e agrupado por "
            "`municipio`, é a posição na RI, mesmo com filtro de município; senão, entre as linhas da consulta. Só "
            "existe ao agrupar por `municipio`, `substancia` ou `titular`."
        ),
        examples=[1],
    )
    conferencia: str | None = Field(
        default=None,
        description=(
            "A pior marca de conferência entre as observações somadas (RN-VPU-07); nula se não trazem marca. Nas "
            "autuações, `sem referência`."
        ),
    )


class MesesAusentes(BaseModel):
    """RN-CFE-07: meses em que o município não tem linha, com causa não confirmada. Não são zero."""

    ano: int
    categoria: str | None
    municipio_id: str
    municipio_nome: str
    meses: list[int]


class RespostaAgregacao(BaseModel):
    """Envelope da agregação: filtros, somas, o que falta nelas e a situação do indicador."""

    filtros: dict[str, str | int | list[str] | None] = Field(description="Os filtros aplicados.")
    versao_dados: str | None = Field(description="Versão do pacote publicado lido (hash).")
    notas: list[str] = Field(description="Avisos de leitura.")
    dados: list[Agregado] = Field(
        description="Em ordem de período e categoria e, dentro deles, do maior valor."
    )
    meses_ausentes: list[MesesAusentes] = Field(description="Os meses que faltam nas somas (RN-CFE-07).")
    status: StatusDaConsulta
