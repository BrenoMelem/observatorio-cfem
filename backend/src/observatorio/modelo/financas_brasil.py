"""As linhas do Brasil nas finanças municipais: os indicadores e o que se lê de cada município (RN-ENT-12, RN-MOD-18)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal

ESTAGIOS = ("empenhada", "liquidada", "paga")
INVESTIMENTO = "investimento_pago"
SUFIXO = "_por_habitante_brasil"
INVESTIMENTO_BRASIL = f"{INVESTIMENTO}{SUFIXO}"
DESPESA_BRASIL = {e: f"despesa_funcao_{e}{SUFIXO}" for e in ESTAGIOS}
RECEITA_BRASIL = "percentual_na_receita_corrente_brasil"
INDICADORES = (INVESTIMENTO_BRASIL, *DESPESA_BRASIL.values(), RECEITA_BRASIL)

SEM_DCA_MUNICIPAL = {"5300108": "Brasília", "2605459": "Fernando de Noronha"}
"""Estão nas tabelas de municípios do IBGE, mas não declaram como município: o Distrito Federal entrega a DCA como ente
estadual (código 53), com receitas de estado e de município juntas, e Fernando de Noronha é distrito de Pernambuco."""


@dataclass(frozen=True)
class FinancasAno:
    """O que um município declarou num exercício. O que falta não está nos dicionários (RN-MOD-10)."""

    receitas: Mapping[str, Decimal] = field(default_factory=dict)
    """Indicador da DCA, Anexos I-C e I-D → valor."""
    despesa: Mapping[str, Decimal] = field(default_factory=dict)
    """Estágio → despesa total exceto intraorçamentárias, da DCA, Anexo I-E."""
    funcoes: Mapping[tuple[str, str], Decimal] = field(default_factory=dict)
    """(Estágio, função) → valor."""
    cfem: Decimal | None = None
    """CFEM declarada na MSC até dezembro, de 2019 em diante (RN-CFE-24); zero para quem não declara CFEM na DCA."""
    erro: str | None = None


@dataclass(frozen=True)
class PopulacaoBrasil:
    """A população de cada município do país por ano, ainda não conferida (RN-IND-12)."""

    municipios: Mapping[int, Mapping[str, int]]
    """Ano → município → pessoas."""
    totais: Mapping[int, int]
    """O total do Brasil publicado junto dos denominadores de 2022 e 2023."""
    avisos: Mapping[int, str]
    arquivos: Mapping[str, str]
    """Nome do bruto → SHA-256 (RN-FON-13)."""
