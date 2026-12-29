"""O grupo dos maiores mineradores: os municípios que mais recebem CFEM, sem os dois em foco (RN-TER-09, RN-TER-13)."""

from decimal import Decimal
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from observatorio.modelo.territorios import MUNICIPIOS_FOCO

GRUPO = "maiores_mineradores"
"""O campo `grupo` das observações; não é `mineradores_pa` nem `mineradores_br`, que são outras médias (RN-CFE-24)."""
QUANTIDADE = 10
SUFIXO = "_maiores_mineradores"
FUNCOES = ("despesa_funcao_empenhada", "despesa_funcao_liquidada", "despesa_funcao_paga")
INVESTIMENTO = "investimento_pago"
PIB_PER_CAPITA = f"pib_per_capita{SUFIXO}"
INDICADORES = (PIB_PER_CAPITA, *(f"{i}_por_habitante{SUFIXO}" for i in (*FUNCOES, INVESTIMENTO)))


class Membro(BaseModel):
    """Um município do grupo e a CFEM que recebeu como produtor no ano do ranking."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    codigo: str = Field(pattern=r"^\d{7}$")
    nome: str = Field(min_length=1)
    uf: str = Field(pattern=r"^[A-Z]{2}$")
    recebido: Decimal = Field(gt=0, decimal_places=2)


class GrupoMineradores(BaseModel):
    """`data/maiores-mineradores.json`, gravado por `observatorio.referencias_mineradores` e conferido a cada coleta."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    ano: int
    """O último ano com os 12 meses no arquivo de distribuição da ANM (RN-TER-09, RN-CFE-06)."""
    fonte: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    """Do CSV da distribuição, sem a compressão."""
    membros: tuple[Membro, ...]

    @model_validator(mode="after")
    def conferir(self) -> Self:
        """RN-TER-09: dez municípios diferentes, sem Parauapebas e Canaã dos Carajás (28/12/2026)."""
        codigos = {m.codigo for m in self.membros}
        if len(codigos) != QUANTIDADE or len(self.membros) != QUANTIDADE:
            raise ValueError(f"O grupo dos maiores mineradores deve ter {QUANTIDADE} municípios (RN-TER-09)")
        if codigos & MUNICIPIOS_FOCO:
            raise ValueError("O grupo dos maiores mineradores não inclui os municípios em foco (RN-TER-09)")
        return self

    def municipios(self) -> dict[str, str]:
        """Código IBGE → nome."""
        return {m.codigo: m.nome for m in self.membros}
