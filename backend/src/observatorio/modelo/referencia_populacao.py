"""Referência versionada da população, conferida por trava (RN-VPU-07, RN-FNT-01, RN-IND-12)."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from observatorio.modelo.territorios import MUNICIPIOS


class TabelaOficial(BaseModel):
    """A tabela do IBGE (DOU ou TCU) de um ano, publicada fora do SIDRA."""

    model_config = ConfigDict(extra="forbid")
    url: str
    edicao: str
    """Nome do arquivo, que traz a versão, e a data dele no FTP do IBGE."""
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    capturado_em: str
    valores: dict[str, int]

    @model_validator(mode="after")
    def conferir(self) -> "TabelaOficial":
        """RN-FNT-19: a tabela traz os 12 municípios, nem mais nem menos."""
        if set(self.valores) != set(MUNICIPIOS):
            raise ValueError("Tabela de população sem os 12 municípios (RN-FNT-19)")
        return self


class RazaoPib(BaseModel):
    """PIB e PIB per capita oficiais de um município e ano: a divisão devolve a população que o IBGE usou."""

    model_config = ConfigDict(extra="forbid")
    pib_mil_reais: Decimal = Field(gt=0)
    pib_per_capita: Decimal = Field(gt=0)

    def populacao(self) -> int:
        """RN-IND-12: a população implícita, em pessoas inteiras."""
        return round(self.pib_mil_reais * 1000 / self.pib_per_capita)


class BasePib(BaseModel):
    """O recorte da base do PIB dos Municípios que confere os denominadores de 2022 e 2023."""

    model_config = ConfigDict(extra="forbid")
    url: str
    edicao: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    capturado_em: str
    valores: dict[str, dict[str, RazaoPib]]


class ReferenciaPopulacao(BaseModel):
    """`data/referencia-populacao-ibge.json`, gravado por `observatorio.referencias_populacao`."""

    model_config = ConfigDict(extra="forbid")
    estimativas: dict[str, TabelaOficial]
    denominadores: BasePib
