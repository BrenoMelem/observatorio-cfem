"""As linhas do Brasil nas finanças municipais: soma ÷ soma dos municípios que declararam (RN-MOD-18, RN-ENT-12).

Decisão do mantenedor de 28/12/2026: o valor por habitante do Brasil é a soma do valor dos municípios que declararam
dividida pela soma da população deles, desde 2013, com o `aviso` de quantos ficaram fora. Quem não tem a DCA do ano sai
do numerador e do denominador, e nunca entra como zero (RN-MOD-10).

- **Função sem linha** num município que declarou: conta como zero se a soma das funções dele fecha com o total, como na
  RI (RN-MOD-10, exceção de 28/12/2026); se não fecha, ele sai das duas somas daquela função.
- **Composição da receita:** a mesma base de municípios em todas as partes, para elas somarem 100%: os que têm a receita
  corrente e todas as partes, com resto não negativo. De 2013 a 2018 a CFEM e `demais` não saem, como na RI.
- **Cobertura mínima** (RN-ENT-12): o ano só tem valor se os municípios que declararam o item somam ao menos 90% da
  população; senão sai `ausente`, com o motivo. Acontece nos primeiros meses do ano, com o exercício recém-encerrado.

Só sai o Brasil: nenhum município vira observação. Os municípios são lidos um por vez e só as somas ficam na memória.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from observatorio.modelo.classificacao_funcional import nome_funcao
from observatorio.modelo.financas_brasil import (
    DESPESA_BRASIL,
    INVESTIMENTO,
    INVESTIMENTO_BRASIL,
    RECEITA_BRASIL,
    SEM_DCA_MUNICIPAL,
    FinancasAno,
    PopulacaoBrasil,
)
from observatorio.modelo.observacao import Observacao
from observatorio.publicacao.contas_prontas import (
    CFEM_DECLARADA,
    COMPOSICAO,
    DEMAIS_RECEITAS,
    ITENS_DA_RECEITA,
    RECEITA,
    REPASSES,
    TOTAL,
)
from observatorio.publicacao.por_habitante import UNIDADE

VERSAO_TRATAMENTO = "1.0.0"
CENTESIMO = Decimal("0.01")
ZERO = Decimal(0)
PRIMEIRO_ANO_CFEM = 2019
"""RN-CFE-24: antes da MSC, a CFEM declarada é um indicador à parte, fora da composição."""
PARTES = (*COMPOSICAO, *REPASSES)
NOMES = {**ITENS_DA_RECEITA, **REPASSES}
DETALHES = ("iptu", "issqn")
"""Já estão nos impostos próprios: saem ao lado da composição, e não nela (RN-IND-14)."""
COBERTURA_MINIMA = Decimal("0.90")
"""RN-ENT-12 (28/12/2026): parte da população do país que os municípios que declararam o item precisam somar."""
EXTREMO = 10
"""Quantas vezes acima (ou abaixo) da mediana nacional um valor por habitante vai para o relatório."""
FONTE = "Calculado pelo observatório a partir de SICONFI, DCA Anexo {anexo} (soma dos municípios) ÷ "
AVISO_AUSENTES = (
    "Brasília e Fernando de Noronha não entram na conta nem na contagem: não entregam a DCA como município"
)


@dataclass
class _Soma:
    """Numerador, denominador e quantos municípios entraram numa razão."""

    cima: Decimal = ZERO
    baixo: Decimal = ZERO
    municipios: int = 0
    zeros: int = 0

    def somar(self, cima: Decimal, baixo: Decimal | int) -> None:
        self.cima += cima
        self.baixo += baixo
        self.municipios += 1


@dataclass
class Somas:
    """RN-MOD-18: as somas nacionais, por indicador, ano e categoria, e o que ficou fora delas (RN-VPU-06)."""

    populacao: PopulacaoBrasil
    razoes: dict[tuple[str, int, str | None], _Soma] = field(default_factory=lambda: defaultdict(_Soma))
    declararam: dict[tuple[str, int], int] = field(default_factory=lambda: defaultdict(int))
    """(Indicador, ano) → população dos municípios que declararam o item, estejam ou não na base da conta."""
    fora: dict[int, dict[str, int]] = field(default_factory=lambda: defaultdict(lambda: defaultdict(int)))
    """Ano → motivo → municípios."""
    por_habitante: dict[tuple[str, int], dict[str, Decimal]] = field(
        default_factory=lambda: defaultdict(dict)
    )
    """(Medida, ano) → município → valor por habitante, para achar os extremos."""
    fechados: dict[tuple[str, int, str | None], _Soma] = field(default_factory=lambda: defaultdict(_Soma))
    """Municípios cuja soma das funções fecha com o total: todos (categoria nula) e os que têm linha em cada função."""

    def acrescentar(self, codigo: str, anos: Mapping[int, FinancasAno]) -> None:
        """Soma um município; o que ele não declarou não entra em nenhum dos dois lados."""
        if codigo in SEM_DCA_MUNICIPAL:
            return
        for ano, f in anos.items():
            pessoas = self.populacao.municipios.get(ano, {}).get(codigo)
            if f.erro is not None or pessoas is None:
                self.fora[ano]["DCA ilegível" if f.erro is not None else "sem população do IBGE"] += 1
                continue
            self._investimento(codigo, ano, f, pessoas)
            for estagio in DESPESA_BRASIL:
                self._despesa(codigo, ano, estagio, f, pessoas)
            self._receita(codigo, ano, f, pessoas)

    def _medir(self, medida: str, ano: int, codigo: str, valor: Decimal, pessoas: int) -> None:
        self.por_habitante[(medida, ano)][codigo] = valor / pessoas

    def _investimento(self, codigo: str, ano: int, f: FinancasAno, pessoas: int) -> None:
        if (valor := f.receitas.get(INVESTIMENTO)) is None:
            self.fora[ano]["sem o investimento na DCA"] += 1
            return
        self.razoes[(INVESTIMENTO_BRASIL, ano, None)].somar(valor, pessoas)
        self.declararam[(INVESTIMENTO_BRASIL, ano)] += pessoas
        self._medir(INVESTIMENTO, ano, codigo, valor, pessoas)

    def _despesa(self, codigo: str, ano: int, estagio: str, f: FinancasAno, pessoas: int) -> None:
        """RN-FNT-04, RN-MOD-10: o total e as funções; a subfunção não sai para o Brasil."""
        if (total := f.despesa.get(estagio)) is None:
            self.fora[ano][f"sem a despesa {estagio} na DCA"] += 1
            return
        indicador = DESPESA_BRASIL[estagio]
        self.razoes[(indicador, ano, TOTAL)].somar(total, pessoas)
        self.declararam[(indicador, ano)] += pessoas
        self._medir(f"despesa_{estagio}", ano, codigo, total, pessoas)
        funcoes = {funcao: v for (e, funcao), v in f.funcoes.items() if e == estagio}
        for funcao, valor in funcoes.items():
            self.razoes[(indicador, ano, funcao)].somar(valor, pessoas)
        if funcoes and sum(funcoes.values(), ZERO) == total:
            for categoria in (None, *funcoes):
                self.fechados[(indicador, ano, categoria)].somar(ZERO, pessoas)
        else:
            self.fora[ano][f"funções que não fecham com o total, na despesa {estagio}"] += 1

    def _receita(self, codigo: str, ano: int, f: FinancasAno, pessoas: int) -> None:
        """RN-IND-14, RN-CFE-24: as partes na receita corrente, só de quem tem todas elas."""
        receita = f.receitas.get(RECEITA)
        if receita is None or receita <= 0:
            self.fora[ano]["sem a receita corrente na DCA"] += 1
            return
        self._medir(RECEITA, ano, codigo, receita, pessoas)
        self.declararam[(RECEITA_BRASIL, ano)] += pessoas
        com_cfem = ano >= PRIMEIRO_ANO_CFEM
        valores = dict(f.receitas) | ({CFEM_DECLARADA: f.cfem} if f.cfem is not None else {})
        exigidas = [p for p in PARTES if com_cfem or p != CFEM_DECLARADA]
        if faltam := [p for p in exigidas if p not in valores]:
            for parte in faltam:
                self.fora[ano][f"composição: sem {parte}"] += 1
            self.fora[ano]["composição: fora da base, por falta de alguma parte"] += 1
            return
        resto = receita - sum((valores[p] for p in exigidas), ZERO)
        if resto < 0:
            self.fora[ano]["composição: fora da base, partes maiores que a receita"] += 1
            return
        for parte in exigidas:
            self.razoes[(RECEITA_BRASIL, ano, NOMES[parte][0])].somar(valores[parte], receita)
        for detalhe in DETALHES:
            if detalhe in valores:
                self.razoes[(RECEITA_BRASIL, ano, NOMES[detalhe][0])].somar(valores[detalhe], receita)
        if com_cfem:
            self.razoes[(RECEITA_BRASIL, ano, DEMAIS_RECEITAS[0])].somar(resto, receita)

    def fechar(self) -> None:
        """RN-MOD-10 (exceção de 28/12/2026): quem declarou e não tem linha na função entra com zero e a população.

        Só no fim se sabe quais funções existem no país em cada ano.
        """
        for (indicador, ano, funcao), soma in self.razoes.items():
            if funcao in (None, TOTAL) or indicador == RECEITA_BRASIL:
                continue
            todos = self.fechados[(indicador, ano, None)]
            com_linha = self.fechados[(indicador, ano, funcao)]
            soma.zeros = todos.municipios - com_linha.municipios
            soma.municipios += soma.zeros
            soma.baixo += todos.baixo - com_linha.baixo
        self.fechados.clear()

    def cobertura(self, indicador: str, ano: int) -> Decimal:
        """RN-ENT-12: a parte da população do país nos municípios que declararam o item no ano."""
        return Decimal(self.declararam[(indicador, ano)]) / sum(self.universo(ano).values())

    def universo(self, ano: int) -> dict[str, int]:
        """Os municípios que existiam no ano, sem os que não entregam a DCA municipal."""
        return {c: p for c, p in self.populacao.municipios.get(ano, {}).items() if c not in SEM_DCA_MUNICIPAL}


def _nome(indicador: str, categoria: str | None) -> str | None:
    if categoria is None:
        return None
    if categoria == TOTAL:
        return "Despesas exceto intraorçamentárias"
    if indicador != RECEITA_BRASIL:
        return nome_funcao(categoria)
    return dict([*NOMES.values(), DEMAIS_RECEITAS])[categoria]


def _por_cento(parte: Decimal | int, total: Decimal | int) -> str:
    return f"{Decimal(parte) / Decimal(total) * 100:.1f}%".replace(".", ",")


def _milhar(numero: Decimal | int) -> str:
    return f"{int(numero):,}".replace(",", ".")


def calcular(somas: Somas, edicao: str, atualizado_em: str) -> list[Observacao]:
    """RN-MOD-18, RN-CFE-11: divide as somas e arredonda só no fim; o `aviso` diz quantos entraram e quantos faltam."""
    saida = []
    for (indicador, ano, categoria), soma in sorted(
        somas.razoes.items(), key=lambda i: (i[0][0], i[0][1], i[0][2] or "")
    ):
        universo = somas.universo(ano)
        if soma.baixo <= 0 or not universo:
            continue
        percentual = indicador == RECEITA_BRASIL
        valor = (soma.cima / soma.baixo * (100 if percentual else 1)).quantize(CENTESIMO, ROUND_HALF_UP)
        faltam = len(universo) - soma.municipios
        avisos = [f"{_milhar(soma.municipios)} de {_milhar(len(universo))} municípios na conta"]
        if percentual:
            avisos[0] += f"; {_milhar(faltam)} fora, por não terem a DCA do ano ou alguma parte da composição"
            anexo, denominador = "I-C, e a CFEM na MSC", "receita corrente bruta dos mesmos municípios"
        else:
            avisos[0] += (
                f", com {_por_cento(soma.baixo, sum(universo.values()))} da população deles; {_milhar(faltam)} fora, por "
                "não terem o valor na DCA do ano"
            )
            natureza = somas.populacao.avisos.get(ano) or f"Estimativa do IBGE para 1º de julho de {ano}"
            avisos.append(f"População usada: {_milhar(soma.baixo)} pessoas")
            avisos.append(natureza)
            anexo = "I-D" if indicador == INVESTIMENTO_BRASIL else "I-E"
            denominador = "população do IBGE dos mesmos municípios"
        if soma.zeros:
            avisos.append(
                f"{_milhar(soma.zeros)} sem despesa declarada nesta função, contados como zero (RN-MOD-10)"
            )
        if valor == 0 and soma.cima != 0:
            avisos.append("Menos de 0,005, arredondado a zero")
        avisos.append(AVISO_AUSENTES)
        parte = somas.cobertura(indicador, ano)
        suficiente = parte >= COBERTURA_MINIMA
        if not suficiente:
            avisos.insert(
                0,
                f"Sem valor: os municípios que já declararam têm {_por_cento(parte, 1)} da população, e o mínimo é "
                f"{_por_cento(COBERTURA_MINIMA, 1)} (RN-ENT-12)",
            )
        saida.append(
            Observacao(
                indicador=indicador,
                municipio_id=None,
                municipio_nome=None,
                nivel_territorial="pais",
                territorio_id="1",
                territorio_nome="Brasil",
                ano=ano,
                mes=None,
                valor=valor if suficiente else None,
                unidade="%" if percentual else UNIDADE,
                natureza_valor="ausente" if not suficiente else "zero real" if valor == 0 else "informado",
                estado_validacao="validado",
                fonte=FONTE.format(anexo=anexo) + denominador,
                edicao_fonte=edicao,
                atualizado_em=atualizado_em,
                versao_tratamento=VERSAO_TRATAMENTO,
                categoria=categoria,
                categoria_nome=_nome(indicador, categoria),
                conferencia="sem referência" if suficiente else None,
                municipios_na_media=soma.municipios,
                aviso=". ".join(avisos) + ".",
            )
        )
    return saida


def cobertura(somas: Somas, observacoes: Iterable[Observacao]) -> dict[str, dict[str, object]]:
    """RN-VPU-06: por ano, os municípios que existiam, os que entraram em cada conta e os motivos de quem ficou fora."""
    entraram: dict[int, dict[str, int]] = defaultdict(dict)
    for o in observacoes:
        if o.categoria in (None, TOTAL, NOMES["impostos_proprios"][0]):
            entraram[o.ano][o.indicador] = o.municipios_na_media or 0
    return {
        str(ano): {
            "municipios_do_pais": len(somas.universo(ano)),
            "na_conta": dict(sorted(contas.items())),
            "fora": dict(sorted(somas.fora.get(ano, {}).items())),
        }
        for ano, contas in sorted(entraram.items())
    }


def extremos(somas: Somas) -> list[dict[str, object]]:
    """RN-VPU-02: valores por habitante a mais de 10 vezes da mediana nacional, com o peso no total do país.

    Só relata: pode ser erro de escala na declaração ou um município pequeno e rico. Nada é excluído.
    """
    saida: list[dict[str, object]] = []
    for (medida, ano), valores in sorted(somas.por_habitante.items()):
        ordenados = sorted(valores.values())
        mediana = ordenados[len(ordenados) // 2]
        pessoas = somas.universo(ano)
        total = sum((v * pessoas[c] for c, v in valores.items()), ZERO)
        for codigo, valor in sorted(valores.items(), key=lambda i: -i[1]):
            if mediana <= 0 or mediana / EXTREMO <= valor <= mediana * EXTREMO:
                continue
            saida.append(
                {
                    "medida": medida,
                    "ano": ano,
                    "municipio_id": codigo,
                    "valor_por_habitante": str(valor.quantize(CENTESIMO)),
                    "mediana": str(mediana.quantize(CENTESIMO)),
                    "peso_no_total_percentual": str(
                        (valor * pessoas[codigo] / total * 100).quantize(Decimal("0.0001"))
                    )
                    if total
                    else None,
                }
            )
    return saida
