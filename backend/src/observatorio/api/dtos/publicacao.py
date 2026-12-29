"""Contratos públicos da camada publicada (RN-MOD-03), descritos no OpenAPI para o front."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from observatorio.modelo.observacao import Observacao

__all__ = [
    "Erro",
    "ErroFiltro",
    "Metadados",
    "Observacao",
    "RespostaDimensao",
    "Saude",
    "StatusDaConsulta",
    "StatusIndicador",
    "ValorReal",
]


class Metadados(BaseModel):
    """Proveniência de um indicador, tirada do manifesto publicado (RN-MOD-25, RN-VPU-09)."""

    fonte: str = Field(description="Fonte do dado, como consta no manifesto de indicadores.")
    edicao: str | None = Field(
        default=None,
        description=(
            "Edição mais recente da fonte entre as observações publicadas; nula sem publicação. É um identificador "
            "de proveniência (RN-FON-13), não um rótulo: na ANM, no Pink Sheet e no IBGE é o SHA-256 "
            "do arquivo ou da resposta lida; no SICONFI, as datas de entrega dos demonstrativos. Para exibir quando o dado mudou, "
            "use `atualizado_em` do status."
        ),
    )
    metodo: str = Field(description="Como o valor foi calculado a partir da fonte.")
    limitacoes: str = Field(description="O que o valor não diz e cuidados de leitura.")


class ValorReal(BaseModel):
    """O par nominal e real de um indicador, igual nos dois, para o botão que troca um pelo outro (RN-MOD-28)."""

    indicador_nominal: str = Field(description="O valor como a fonte o informou.", examples=["pib"])
    indicador_real: str = Field(description="O mesmo valor corrigido pelo índice.", examples=["pib_real"])
    indice: str = Field(description="Índice de preços da correção.", examples=["IPCA"])
    data_base: str = Field(description="Ano e mês da data-base (RN-MOD-24).", examples=["2025-12"])
    rotulo: str = Field(
        description="Texto pronto para a versão real no gráfico, com o rótulo próprio do PIB.",
        examples=["em reais de dezembro de 2025 (IPCA)"],
    )


class StatusIndicador(BaseModel):
    """Situação de publicação de um indicador (RN-ENT-04)."""

    indicador: str = Field(
        description="Identificador do indicador no manifesto.", examples=["cfem_arrecadada"]
    )
    situacao: Literal["publicado", "sem_dado_validado"] = Field(
        description="`publicado` quando há observação validada no pacote; `sem_dado_validado` caso contrário."
    )
    motivo: str | None = Field(
        default=None, description="Por que o indicador não tem publicação; nulo quando publicado."
    )
    ano_referencia: int | None = Field(default=None, description="Ano mais recente publicado.")
    atualizado_em: str | None = Field(
        default=None, description="Data ISO 8601 da coleta mais recente publicada."
    )
    metadados: Metadados


class StatusDaConsulta(StatusIndicador):
    """A situação de um indicador na resposta que traz os valores dele, com o par nominal e real (RN-MOD-28)."""

    valor_real: ValorReal | None = Field(
        default=None,
        description=(
            "O par nominal e real, preenchido nos dois indicadores do par. Nulo quando não há versão real: a unidade não é "
            "em reais nominais, a série já soma vários meses ou anos numa linha, ou o pacote não traz o IPCA."
        ),
    )


class RespostaDimensao(BaseModel):
    """Envelope híbrido da Fase 1: filtros, observações, status, metadados e lacunas (ADR-010, RN-MOD-03)."""

    filtros: dict[str, str | int | None] = Field(description="Os filtros aplicados, ecoados na resposta.")
    versao_dados: str | None = Field(
        description="Versão do pacote publicado lido (hash). Igual em todas as rotas enquanto o pacote não muda."
    )
    notas: list[str] = Field(description="Avisos de leitura, inclusive anos omitidos na periodicidade anual.")
    dados: list[Observacao] = Field(
        description=(
            "Observações conferidas no recorte: validadas, ou provisórias no ano aberto (RN-CFE-06). "
            "Lista vazia não significa valor zero (RN-CFE-07)."
        )
    )
    status: list[StatusDaConsulta] = Field(description="Situação de cada indicador da dimensão.")
    metadados: dict[str, Metadados] = Field(description="Proveniência de cada indicador da dimensão.")
    lacunas: list[str] = Field(description="Temas da dimensão que ainda não têm publicação homologada.")


class Saude(BaseModel):
    """Estado do pacote publicado lido pela API (RN-ENT-01)."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"estado": "pronto"}, {"estado": "publicacao_invalida", "motivo": "…"}]
        }
    )

    estado: Literal["pronto", "sem_publicacao", "publicacao_invalida"] = Field(
        description=(
            "`pronto`: manifesto e ao menos uma observação publicada válidos. "
            "`sem_publicacao`: manifesto válido, sem observação. "
            "`publicacao_invalida`: pacote ilegível ou com hash divergente; ver `motivo`."
        )
    )
    motivo: str | None = Field(default=None, description="Presente só em `publicacao_invalida`.")


class Erro(BaseModel):
    """Corpo dos erros 404 e 503."""

    detail: str = Field(description="Mensagem do erro.", examples=["Dimensão desconhecida"])


class ItemInvalido(BaseModel):
    """Um parâmetro que não passou na conferência de tipo ou de faixa."""

    loc: list[str | int] = Field(description="Onde está o erro.", examples=[["query", "ano_inicio"]])
    msg: str = Field(description="O que está errado.")
    type: str = Field(description="Código do erro.")


class ErroFiltro(BaseModel):
    """Corpo do erro 422, nas duas formas que a API envia."""

    detail: str | list[ItemInvalido] = Field(
        description=(
            "Texto quando a regra da rota recusa o filtro (município, período, indicador, limite de linhas); lista "
            "quando um parâmetro tem tipo ou faixa inválida."
        ),
        examples=["ano_inicio maior que ano_fim"],
    )
