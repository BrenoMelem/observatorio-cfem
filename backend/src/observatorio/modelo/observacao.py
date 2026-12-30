"""Observação comum (RN-MOD-03/12, RN-MOD-19); dinheiro decimal (RN-CFE-11); categoria opcional (RN-MOD-03)."""

import math
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

NaturezaValor = Literal[
    "informado",
    "zero real",
    "zero calculado",
    "zero arredondado",
    "ausente",
    "não divulgado",
    "não aplicável",
]
TipoTitular = Literal["fisica", "juridica"]
TIPO_NA_ANM: dict[str, TipoTitular] = {"PF": "fisica", "F": "fisica", "PJ": "juridica", "J": "juridica"}
"""RN-CFE-18: a coluna `Tipo_PF_PJ` da ANM, `PF`/`PJ` na arrecadação e `F`/`J` nas autuações. Outro valor fica sem tipo."""
ZEROS = frozenset({"zero real", "zero calculado", "zero arredondado"})
TERRITORIOS = {"estado": ("15", "Pará"), "pais": ("1", "Brasil")}


def natureza_calculada(
    valor_exato: Decimal, valor_publicado: Decimal, *, zero_da_fonte: bool = False
) -> NaturezaValor:
    """RN-MOD-06: distingue o zero informado pela fonte do resultado de um cálculo."""
    if valor_publicado != 0:
        return "informado"
    if valor_exato != 0:
        return "zero arredondado"
    return "zero real" if zero_da_fonte else "zero calculado"


class Observacao(BaseModel):
    """Uma observação no esquema comum (RN-MOD-03): um valor de um indicador num território e período."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "indicador": "cfem_arrecadada",
                    "municipio_id": "1505536",
                    "municipio_nome": "Parauapebas",
                    "nivel_territorial": "município",
                    "ano": 2025,
                    "mes": 1,
                    "valor": "120784171.37",
                    "unidade": "BRL nominal",
                    "natureza_valor": "informado",
                    "estado_validacao": "validado",
                    "fonte": "ANM, CFEM_Arrecadacao.csv",
                    "edicao_fonte": "54b112bef22b4bfc8e9d0cf02b3119d93a5969b948c7b1b0e02c65c9a7c3ca7f",
                    "atualizado_em": "2026-11-25T11:44:04.724818+00:00",
                    "versao_tratamento": "1.0.0",
                }
            ]
        },
    )
    indicador: str = Field(description="Identificador do indicador no manifesto (RN-MOD-25).")
    municipio_id: str | None = Field(
        description="Código IBGE de 7 dígitos; nulo nos níveis RI, global, grupo, estado e país (RN-TER, RN-MOD-19)."
    )
    municipio_nome: str | None = Field(
        description="Nome do município; nulo nos níveis RI, global, grupo, estado e país."
    )
    nivel_territorial: Literal["município", "RI", "global", "grupo", "estado", "pais"] = Field(
        description=(
            "Município, a Região de Integração, `global` (série internacional sem recorte territorial, como o "
            "preço de commodity; RN-MOD-03, exceção de 21/11/2026; RN-MOD-19), `grupo` (média de um grupo "
            "de municípios que não é a RI, identificado no campo `grupo`; exceção de 28/11/2026) ou `estado` e "
            "`pais` (o território do campo `territorio_id`; exceções de 15/12/2026 e de 19/12/2026)."
        )
    )
    ano: int = Field(description="Ano de referência do valor.")
    mes: int | None = Field(description="Mês de 1 a 12; nulo em séries anuais e nos totais anuais.")
    valor: Decimal | float | None = Field(
        description=(
            'Valor do indicador. Dinheiro sai como texto decimal (por exemplo, "120784171.37") para não '
            "perder centavos (RN-CFE-11). Nulo quando a natureza indica um valor indisponível."
        )
    )
    unidade: str = Field(description="Unidade do valor, por exemplo `BRL nominal` ou `pessoas`.")
    natureza_valor: NaturezaValor = Field(
        description="Distingue zero explícito, calculado ou arredondado de um valor indisponível (RN-MOD-06/12)."
    )
    estado_validacao: Literal["validado", "provisório"] = Field(
        description=(
            "`validado` em ano fechado; `provisório` nos meses conferidos do ano ainda aberto, que ainda não "
            "somam total anual (RN-CFE-06, RN-VPU-10)."
        )
    )
    fonte: str = Field(description="Fonte do dado.")
    edicao_fonte: str | None = Field(
        description="Edição da fonte; na CFEM, o SHA-256 do arquivo bruto lido (RN-FON-13)."
    )
    atualizado_em: str | None = Field(description="Data ISO 8601 da coleta.")
    versao_tratamento: str = Field(description="Versão do tratamento que gerou a observação.")
    categoria: str | None = Field(
        default=None,
        description=(
            "Código da categoria dentro do indicador, quando houver (RN-MOD-03, exceção de 25/11/2026): na "
            "despesa por função, `12` (função), `12.361` (subfunção), `12.demais` (Demais Subfunções) ou "
            "`total`; na CFEM recebida, `produtor` ou `afetado`, que nunca se somam (RN-CFE-10, exceção de "
            "20/12/2026); na estimativa pela lei, o destino (`municipio`, `estado`, `afetados`, `uniao`) ou a "
            "parcela da União (`uniao.anm`, `uniao.dnpm`, `uniao.fndct`, `uniao.cetem`, `uniao.ibama`; RN-CFE-26); em "
            "`atividade_principal_vab`, a atividade econômica, com a posição (1 a 3) em `valor` (RN-FNT-02). "
            "Nulo nos indicadores sem categoria."
        ),
        examples=["12.361"],
    )
    categoria_nome: str | None = Field(
        default=None,
        description="Nome da categoria como a fonte o publica, por exemplo `Ensino Fundamental`.",
        examples=["Ensino Fundamental"],
    )
    grupo: str | None = Field(
        default=None,
        description=(
            "Grupo de municípios da média, no nível `grupo` (RN-MOD-03, exceção de 28/11/2026; RN-CFE-24): "
            "`mineradores_pa` (mineradores do Pará), `demais_ri` (demais municípios da RI), `produtores_pa` e "
            "`nao_produtores_pa` (pela distribuição da ANM, 05/12/2026) e os mesmos grupos do Brasil (`_br`), "
            "todos sem Parauapebas e Canaã dos Carajás; `maiores_mineradores`, os dez que mais recebem CFEM, sem "
            "os mesmos dois (RN-TER-09, 28/12/2026). Na despesa por habitante da RI dividida em dois grupos (RN-MOD-18, "
            "28/12/2026), `mineradores_ri` (Parauapebas, Canaã dos Carajás, Marabá e Curionópolis) e "
            "`nao_mineradores_ri` (os outros 8 da RI). Nas médias da CFEM e na composição da receita, `maiores_mineradores_para`: os 8 "
            "mineradores do Pará sem Parauapebas e Canaã dos Carajás (RN-TER-09). Nulo nos outros níveis."
        ),
        examples=["mineradores_pa"],
    )
    conferencia: str | None = Field(
        default=None,
        description=(
            "Conferência com uma segunda declaração, quando ela só informa (RN-CFE-24, decisão de 05/12/2026): na "
            "CFEM declarada pelo município, `conferido` (MSC igual à DCA na tolerância), `divergente` ou "
            "`sem referência`; na despesa por função, desde 26/12/2026, os mesmos três, contra o RREO ou a MSC, ao "
            "centavo (RN-FNT-04); nas receitas e nos impostos da DCA, em até R$ 1 ou 0,5% (RN-ENT-12, RN-IND-14); nas médias, quantos membros não conferiam; na CFEM recebida, `sem referência` na "
            "categoria `afetado`, publicada sem referência externa (RN-VPU-07, 20/12/2026); na estimativa pela "
            "lei, a base do total do Pará contra a tabela da ANM por estado, em 1% (RN-CFE-26). Nulo nos indicadores "
            "e categorias em que a conferência é trava de publicação (RN-VPU-07)."
        ),
        examples=["conferido"],
    )
    municipios_na_media: int | None = Field(
        default=None,
        description=(
            "Número de municípios da média, ou da razão das somas (RN-TER-09), no nível `grupo` (RN-CFE-24, "
            "decisão de 30/11/2026) e nas médias da RI, "
            "do Pará e do Brasil (RN-CFE-27)."
        ),
        examples=[12],
    )
    aviso: str | None = Field(
        default=None,
        description=(
            "Aviso de leitura do valor: média com menos de 5 municípios, pouco representativa (RN-CFE-24, "
            "30/11/2026), o motivo de uma média ausente ou, no ano em que o código da conta muda, a mudança na "
            "classificação contábil do Tesouro (RN-ENT-12). Na CFEM recebida, o mês do lançamento em 2022 e 2023 "
            "e o total anual incompleto de 2025 (RN-CFE-08). Na estimativa pela lei, a ressalva sobre o "
            "destino da parcela dos afetados (RN-CFE-25, exceção 2) e a parcela arredondada a zero (RN-CFE-26)."
        ),
    )
    mes_referencia: int | None = Field(
        default=None,
        description=(
            "Mês da declaração usada num valor anual acumulado: no ano corrente, o último mês da MSC; num ano "
            "encerrado sem a MSC de dezembro, novembro ou outubro (RN-CFE-24, decisão de 05/12/2026)."
        ),
        examples=[9],
    )
    conta_contabil: str | None = Field(
        default=None,
        description=(
            "Código da conta da fonte usado no ano, quando o código muda ao longo da série (RN-ENT-12, decisão "
            "de 20/11/2026): na receita corrente, na cota-parte do ICMS e no investimento, o código da DCA, por "
            "exemplo `1.7.2.1.50.0.0`. O ano da troca leva o `aviso` da mudança na classificação contábil."
        ),
        examples=["1.7.2.1.50.0.0"],
    )

    territorio_id: str | None = Field(
        default=None,
        description=(
            "Código IBGE do território nos níveis `estado` e `pais` (RN-MOD-03, exceção de 15/12/2026): `15` "
            "para o Pará, `1` para o Brasil. Nulo nos outros níveis."
        ),
        examples=["15"],
    )
    territorio_nome: str | None = Field(
        default=None,
        description="Nome do território nos níveis `estado` e `pais`, por exemplo `Pará`. Nulo nos outros níveis.",
        examples=["Pará"],
    )
    substancia: str | None = Field(
        default=None,
        description=(
            "Substância agrupada, sem o prefixo `MINÉRIO DE` (RN-CFE-28), na CFEM arrecadada detalhada (RN-MOD-03, "
            "exceção de 23/12/2026) e nas autuações (25/12/2026). Nulo nos outros indicadores."
        ),
        examples=["FERRO"],
    )
    titular_id: str | None = Field(
        default=None,
        description=(
            "CNPJ do titular (14 dígitos), CPF já mascarado pela ANM ou `não informado`, na CFEM arrecadada "
            "detalhada e nas autuações. Nulo nos outros indicadores."
        ),
        examples=["33592510000154"],
    )
    titular_nome: str | None = Field(
        default=None,
        description=(
            "Titular para exibição: o nome, quando o CNPJ aparece nas autuações da ANM, com o CNPJ formatado; só o "
            "CNPJ; ou `Pessoa física` com o CPF mascarado. Nas autuações, o nome e o CPF/CNPJ como a ANM os publica."
        ),
    )
    titular_tipo: TipoTitular | None = Field(
        default=None,
        description=(
            "Pessoa física (`fisica`) ou jurídica (`juridica`), como a ANM declara na coluna `Tipo_PF_PJ` (RN-CFE-18, "
            "30/12/2026), na CFEM arrecadada detalhada e nas autuações. Nulo quando ela não declara, nos pacotes "
            "anteriores a essa data e nos outros indicadores."
        ),
        examples=["juridica"],
    )

    processo_cobranca: str | None = Field(
        default=None,
        description=(
            "Processo de cobrança da autuação, `NNNNNN/AAAA`; o ano dele é o `ano` da observação (RN-CFE-14, "
            "exceção de 25/12/2026). Só em `cfem_autuacao`, como os quatro campos seguintes (RN-MOD-03)."
        ),
        examples=["950245/2016"],
    )
    numero_auto: str | None = Field(
        default=None, description="Número do auto, quando o arquivo da ANM o traz. Só em `cfem_autuacao`."
    )
    processo_minerario: str | None = Field(
        default=None, description="Processo minerário fiscalizado, `NNNNNN/AAAA`. Só em `cfem_autuacao`."
    )
    ano_publicacao: int | None = Field(
        default=None,
        description="Ano da publicação da autuação no Diário Oficial, quando informado. Só em `cfem_autuacao`.",
    )
    mes_publicacao: int | None = Field(
        default=None,
        description="Mês da publicação no Diário Oficial, quando informado. Só em `cfem_autuacao`.",
    )

    @model_validator(mode="after")
    def conferir_valor(self) -> "Observacao":
        if self.unidade.startswith("BRL") and self.valor is not None:
            self.valor = Decimal(str(self.valor))  # RN-CFE-11: dinheiro nunca em float
        if self.valor is not None and not math.isfinite(self.valor):
            raise ValueError("Valor deve ser finito")
        if self.natureza_valor == "informado" and (self.valor is None or self.valor == 0):
            raise ValueError("Valor informado deve ser diferente de zero")
        if self.natureza_valor in ZEROS and self.valor != 0:
            raise ValueError("A natureza de zero exige valor zero")
        if self.natureza_valor in {"ausente", "não divulgado", "não aplicável"} and self.valor is not None:
            raise ValueError("Valor indisponível deve ser nulo")
        if self.mes is not None and not 1 <= self.mes <= 12:
            raise ValueError("Mês inválido")
        if self.mes_referencia is not None and not 1 <= self.mes_referencia <= 12:
            raise ValueError("Mês de referência inválido")
        if self.municipios_na_media is not None and self.nivel_territorial not in {
            "grupo",
            "RI",
            "estado",
            "pais",
        }:
            raise ValueError("Número de municípios só vale para média de grupo, da RI, do estado ou do país")
        if self.nivel_territorial == "global" and (self.municipio_id or self.municipio_nome):
            raise ValueError("Série global não leva município (RN-MOD-19)")
        if (self.nivel_territorial == "grupo") != (self.grupo is not None):
            raise ValueError("O nível grupo e o campo grupo vêm juntos (RN-MOD-03)")
        if self.nivel_territorial == "grupo" and (self.municipio_id or self.municipio_nome):
            raise ValueError("Média de grupo não leva município (RN-MOD-03)")
        if (self.nivel_territorial in {"estado", "pais"}) != (self.territorio_id is not None):
            raise ValueError("Os níveis estado e país e o campo territorio_id vêm juntos (RN-MOD-03)")
        if (self.territorio_id is None) != (self.territorio_nome is None):
            raise ValueError("Território e nome do território vêm juntos")
        if (
            self.nivel_territorial in TERRITORIOS
            and (self.territorio_id, self.territorio_nome) != TERRITORIOS[self.nivel_territorial]
        ):
            raise ValueError("Código e nome incompatíveis com o nível territorial (RN-MOD-03)")
        if self.nivel_territorial in {"estado", "pais"} and (self.municipio_id or self.municipio_nome):
            raise ValueError("Estado e país não levam município (RN-MOD-03)")
        if (self.categoria is None) != (self.categoria_nome is None):
            raise ValueError("Categoria e nome da categoria vêm juntos")
        if len({self.substancia is None, self.titular_id is None, self.titular_nome is None}) != 1:
            raise ValueError("Substância, titular e nome do titular vêm juntos (RN-MOD-03)")
        if self.titular_tipo is not None and self.titular_id is None:
            raise ValueError("O tipo do titular exige o titular (RN-CFE-18)")
        if (self.substancia is not None) != (
            self.indicador in {"cfem_arrecadada_detalhada", "cfem_autuacao"}
        ):
            raise ValueError(
                "Identificação de substância e titular só vale no detalhe e nas autuações (RN-MOD-03)"
            )
        if self.processo_cobranca is None and any(
            v is not None
            for v in (self.numero_auto, self.processo_minerario, self.ano_publicacao, self.mes_publicacao)
        ):
            raise ValueError("Os campos da autuação exigem o processo de cobrança (RN-CFE-13)")
        if (self.processo_cobranca is not None) != (self.indicador == "cfem_autuacao"):
            raise ValueError("Processo de cobrança obrigatório e exclusivo em autuações (RN-CFE-13)")
        return self
