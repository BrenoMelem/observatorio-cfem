"""Correção pelo IPCA: que indicadores têm valor real, a data-base e o fator de cada período (RN-MOD-24, RN-MOD-28).

O valor real é um indicador à parte, com o nome do nominal e o sufixo `_real`. Quem o tem sai da unidade do manifesto,
e não de uma lista: todo indicador em reais nominais ganha o seu ao entrar no manifesto.

- **Mês:** índice do próprio mês. **Ano:** média anual do índice, só no ano com os 12 meses publicados.
- **Data-base:** dezembro do último ano com os 12 meses do índice; troca sozinha quando sai o IPCA de dezembro.
- Preço em dólar, percentual, índice, posição e contagem não são corrigidos, porque a unidade não é real nominal.
"""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal

INDICADOR = "ipca"
SUFIXO = "_real"
FONTE = "IBGE, IPCA (SIDRA, tabela 1737, variável 2266)"
VERSAO_TRATAMENTO = "1.0.0"
SEM_VALOR_REAL = ("_acumulada", "_periodo")
"""Médias que já somam vários meses ou vários anos numa linha só: não têm o período de cada parcela para corrigir."""
MESES = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)
AVISO_PIB = "não é o crescimento real do IBGE"
DO_PIB = ("pib", "vab_")
"""RN-MOD-28: o PIB, os componentes e o per capita levam o rótulo próprio."""

Periodo = tuple[int, int | None]
"""Ano e mês; mês nulo é o ano inteiro."""


def tem_valor_real(indicador: str, unidade: object) -> bool:
    """RN-MOD-28: todo indicador em reais nominais, pela unidade do manifesto."""
    return (
        isinstance(unidade, str)
        and unidade.startswith("BRL")
        and "nominal" in unidade
        and not indicador.endswith((SUFIXO, *SEM_VALOR_REAL))
    )


def nominal_de(indicador: str) -> str | None:
    """O nominal de um `*_real`; nulo se o nome não é de valor real."""
    return indicador.removesuffix(SUFIXO) if indicador.endswith(SUFIXO) else None


def numero(valor: Decimal, casas: int = 2) -> str:
    """O índice em texto, com vírgula decimal: `7.403,29`."""
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def ultimo_ano_completo(indices: Mapping[tuple[int, int], Decimal]) -> int | None:
    """RN-MOD-24: o último ano com os 12 meses do índice; o seu dezembro é a data-base."""
    meses: dict[int, int] = defaultdict(int)
    for ano, _ in indices:
        meses[ano] += 1
    return max((ano for ano, quantos in meses.items() if quantos == 12), default=None)


@dataclass(frozen=True)
class Correcao:
    """O número-índice por ano e mês e o ano da data-base."""

    indices: Mapping[tuple[int, int], Decimal]
    ano_base: int
    edicao: str | None = None
    atualizado_em: str | None = None
    _indice_do_periodo: dict[Periodo, Decimal | None] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    @property
    def indice_base(self) -> Decimal:
        return self.indices[(self.ano_base, 12)]

    @property
    def data_base(self) -> str:
        return f"dezembro de {self.ano_base}"

    def indice(self, ano: int, mes: int | None) -> Decimal | None:
        """RN-MOD-28: o índice do mês ou a média do ano; nulo se o mês ou algum dos 12 ainda não saiu."""
        periodo = (ano, mes)
        if periodo not in self._indice_do_periodo:
            self._indice_do_periodo[periodo] = self._calcular(ano, mes)
        return self._indice_do_periodo[periodo]

    def _calcular(self, ano: int, mes: int | None) -> Decimal | None:
        if mes is not None:
            return self.indices.get((ano, mes))
        doze = [self.indices[(ano, m)] for m in range(1, 13) if (ano, m) in self.indices]
        return sum(doze, Decimal(0)) / 12 if len(doze) == 12 else None

    def corrigir(self, valor: Decimal, ano: int, mes: int | None) -> Decimal | None:
        """O valor em reais da data-base, sem arredondar (RN-CFE-11)."""
        indice = self.indice(ano, mes)
        return None if indice is None else valor * self.indice_base / indice

    def unidade(self, nominal: str) -> str:
        """`BRL mil nominal` → `BRL mil de dezembro de 2025 (IPCA)`."""
        return nominal.replace("nominal", f"de {self.data_base} (IPCA)")

    def rotulo(self, indicador: str) -> str:
        """RN-MOD-28: como apresentar o valor real; o PIB tem o rótulo próprio."""
        if indicador.startswith(DO_PIB):
            return f"em poder de compra de {self.data_base} (IPCA), {AVISO_PIB}"
        return f"em reais de {self.data_base} (IPCA)"

    def aviso(self, indicador: str, ano: int, mes: int | None) -> str:
        """RN-MOD-17, RN-MOD-25: o índice, o método e a data-base de um valor, ou por que ele não existe."""
        indice = self.indice(ano, mes)
        if indice is None:
            periodo = f"de {MESES[mes - 1]} de {ano}" if mes else f"dos 12 meses de {ano}"
            return f"Sem valor real: o IPCA {periodo} ainda não está publicado (RN-MOD-28)"
        base = f"para {self.data_base} ({numero(self.indice_base)})"
        origem = (
            f"do índice de {MESES[mes - 1]} de {ano} ({numero(indice)})"
            if mes
            else f"da média anual do índice de {ano} ({numero(indice, 4)})"
        )
        texto = f"Corrigido pelo IPCA, {origem} {base}"
        if indicador.startswith(DO_PIB):
            texto = f"Em poder de compra de {self.data_base} (IPCA), {AVISO_PIB}. {texto}"
        return texto
