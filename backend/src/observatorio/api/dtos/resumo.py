"""Contrato da rota de resumos: variação, soma, maior e menor valor de cada série (RN-ENT-01, 26/12/2026)."""

from decimal import Decimal

from pydantic import BaseModel, Field

from observatorio.api.dtos.publicacao import StatusDaConsulta


class Resumo(BaseModel):
    """Uma série anual resumida. Só entram anos fechados, validados e completos."""

    indicador: str
    nivel_territorial: str = Field(
        description="Nível da série; `recorte` na soma de parte dos municípios da RI."
    )
    municipio_id: str | None = Field(description="Nulo nas somas de municípios e nos outros níveis.")
    municipio_nome: str | None
    territorio_id: str | None = Field(description="`15` para o Pará e `1` para o Brasil.")
    territorio_nome: str | None
    grupo: str | None = Field(description="Grupo da média, no nível `grupo`.")
    municipios_agregados: str | None = Field(
        description="Códigos IBGE separados por vírgula; cada ano da soma cobre todos esses municípios."
    )
    categoria: str | None
    categoria_nome: str | None
    substancia: str | None
    titular_id: str | None
    titular_nome: str | None
    unidade: str
    ano_inicial: int = Field(description="Primeiro ano com valor no recorte: pode ser depois do pedido.")
    valor_inicial: Decimal
    ano_final: int = Field(description="Último ano com valor no recorte: pode ser antes do pedido.")
    valor_final: Decimal
    diferenca: Decimal = Field(
        description="`valor_final` − `valor_inicial`, na unidade da série; em pontos percentuais quando ela é `%`."
    )
    variacao_percentual: Decimal | None = Field(
        description=(
            "`diferenca` ÷ `valor_inicial`, em %, com 2 casas. Nula quando a série já é `%` (use `diferenca`), "
            "quando o valor inicial não é positivo ou quando só há um ano."
        ),
        examples=["37.42"],
    )
    ano_maior: int = Field(description="Ano do maior valor; no empate, o primeiro.")
    valor_maior: Decimal
    ano_menor: int = Field(description="Ano do menor valor; no empate, o primeiro.")
    valor_menor: Decimal
    soma: Decimal | None = Field(
        description="Soma dos `anos_com_valor` anos. Só em valores em reais que se somam; nula nos demais."
    )
    anos_com_valor: int
    anos_sem_valor: str | None = Field(
        description="Anos ou intervalos entre o inicial e o final que ficaram fora, separados por vírgula.",
        examples=["2011 a 2019, 2021"],
    )
    aviso: str | None = Field(description="Os avisos do ano inicial e do final, como a mudança de método.")
    fonte: str = Field(description="Fontes dos pontos usados nas contas, separadas por ponto e vírgula.")
    edicao_fonte: str | None = Field(description="Edições dos pontos usados, separadas por ponto e vírgula.")
    atualizado_em: str | None = Field(description="Data de coleta mais recente entre os pontos usados.")
    versao_tratamento: str = Field(description="Versões dos pontos usados, separadas por ponto e vírgula.")
    conferencia: str | None = Field(
        description="Pior marca de conferência entre os pontos usados (RN-VPU-07)."
    )
    natureza_valor: str = Field(description="Natureza dos pontos usados, separada por ponto e vírgula.")
    estado_validacao: str = Field(description="Todos os pontos usados são validados.")


class RespostaResumo(BaseModel):
    """Envelope dos resumos: filtros, séries e a situação do indicador."""

    filtros: dict[str, str | int | bool | list[str] | None] = Field(description="Os filtros aplicados.")
    versao_dados: str | None = Field(description="Versão do pacote publicado lido (hash).")
    notas: list[str] = Field(description="Avisos de leitura.")
    dados: list[Resumo]
    status: StatusDaConsulta
