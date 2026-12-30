"""Referência versionada da população, conferida por trava (RN-VPU-07, RN-FNT-01, RN-IND-12)."""

from decimal import Decimal
from typing import Self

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
    brasil: int | None = None
    """Soma de todos os municípios da tabela, que confere o total do Brasil no SIDRA (só na referência da RI)."""


class RazaoPib(BaseModel):
    """PIB e PIB per capita oficiais de um município e ano: a divisão devolve a população que o IBGE usou."""

    model_config = ConfigDict(extra="forbid")
    pib_mil_reais: Decimal = Field(gt=0)
    pib_per_capita: Decimal = Field(gt=0)

    def populacao(self) -> int:
        """RN-IND-12: a população implícita, em pessoas inteiras."""
        return round(self.pib_mil_reais * 1000 / self.pib_per_capita)


class PopulacaoImplicita(BaseModel):
    """A população do Brasil que a base do PIB dos Municípios implica: soma, nos municípios, de PIB ÷ PIB per capita."""

    model_config = ConfigDict(extra="forbid")
    pessoas: int = Field(gt=0)
    margem: int = Field(ge=0)
    """Quanto o arredondamento do PIB per capita ao centavo, em todos os municípios, pode mover a soma."""


class BasePib(BaseModel):
    """O recorte da base do PIB dos Municípios que confere os denominadores de 2022 e 2023."""

    model_config = ConfigDict(extra="forbid")
    url: str
    edicao: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    capturado_em: str
    valores: dict[str, dict[str, RazaoPib]]
    brasil: dict[str, PopulacaoImplicita] = {}
    """RN-IND-12: ano → o total do Brasil que o IBGE usou (só na referência da RI)."""


class ReferenciaPopulacao(BaseModel):
    """`data/referencia-populacao-ibge.json`, gravado por `observatorio.referencias_populacao`."""

    model_config = ConfigDict(extra="forbid")
    estimativas: dict[str, TabelaOficial]
    denominadores: BasePib

    def esperados(self) -> set[str]:
        """RN-TER-01: os municípios que cada tabela tem de trazer, nem mais nem menos."""
        return set(MUNICIPIOS)

    @model_validator(mode="after")
    def conferir(self) -> Self:
        """RN-FNT-19: cada tabela traz todos os municípios esperados e só eles."""
        for ano, tabela in self.estimativas.items():
            if set(tabela.valores) != self.esperados():
                raise ValueError(
                    f"Tabela de população de {ano} sem os {len(self.esperados())} municípios (RN-FNT-19)"
                )
        return self


class ReferenciaPopulacaoGrupo(ReferenciaPopulacao):
    """`data/referencia-populacao-maiores-mineradores.json`: a mesma referência para o grupo da RN-TER-09."""

    municipios: tuple[str, ...]

    def esperados(self) -> set[str]:
        """RN-TER-09: os membros do grupo."""
        return set(self.municipios)
