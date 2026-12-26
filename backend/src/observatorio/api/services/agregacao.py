"""Soma, participação e ranking da CFEM na RI, na hora, só sobre o pacote publicado (RN-ENT-01, RN-TER-02).

Decisões D1, D2 e D9 de 23/12/2026 do plano das páginas da CFEM e, de 24/12/2026, as exceções de RN-CFE-05: o
município com meses ausentes entra na soma com aviso, e o ano em aberto é somado como parcial. O resultado herda o
pior estado de validação das partes.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Context, Decimal
from typing import Literal

from observatorio.api.dtos.agregacao import Agregado, MesesAusentes, RespostaAgregacao
from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services.dimensoes import (
    CFEM_DETALHADA,
    CFEM_RECEBIDA,
    ESTIMADAS,
    Pacote,
    conferir_tamanho,
    status_indicador,
)
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.modelo.totais_anuais import MESES_AUSENTES_NO_ARQUIVO

Grupo = Literal["ano", "mes", "municipio", "categoria", "substancia", "titular"]
Base = Literal["recorte", "ri", "para", "brasil"]

AGREGAVEIS = ("cfem_arrecadada", CFEM_RECEBIDA, *sorted(ESTIMADAS))
COM_CATEGORIA = ESTIMADAS | {CFEM_RECEBIDA}
TERRITORIO_DA_BASE = {"para": "15", "brasil": "1"}
PRECISAO = Context(prec=60)
"""Cabe a maior soma de `Decimal(38, 2)` sobre a menor base; os 28 dígitos padrão estouravam no arredondamento."""
MES_DO_LANCAMENTO = frozenset({2022, 2023})
"""RN-CFE-08 (19/12/2026): na CFEM recebida, nesses anos o mês é o do lançamento, e faltam meses."""


@dataclass(frozen=True)
class Recorte:
    """O que somar. `conferir` devolve o motivo do erro 422, ou nada."""

    indicador: str
    agrupar: tuple[Grupo, ...] = ("ano",)
    base: Base = "recorte"
    municipios: tuple[str, ...] = ()
    categoria: str | None = None
    substancias: tuple[str, ...] = ()
    titulares: tuple[str, ...] = ()
    ano_inicio: int | None = None
    ano_fim: int | None = None
    mes_inicio: int = 1
    mes_fim: int = 12
    limite: int | None = None

    @property
    def detalhado(self) -> bool:
        return bool(self.substancias or self.titulares or {"substancia", "titular"} & set(self.agrupar))

    @property
    def meses(self) -> range:
        return range(self.mes_inicio, self.mes_fim + 1)

    def conferir(self) -> str | None:
        if fora := sorted(set(self.municipios) - MUNICIPIOS.keys()):
            return f"municipio_id fora da RI Carajás: {', '.join(fora)}"
        if self.ano_inicio is not None and self.ano_fim is not None and self.ano_inicio > self.ano_fim:
            return "ano_inicio maior que ano_fim"
        if self.mes_inicio > self.mes_fim:
            return "mes_inicio maior que mes_fim"
        if self.detalhado and self.indicador != "cfem_arrecadada":
            return "Substância e titular só existem na cfem_arrecadada"
        com_categoria = self.categoria is not None or "categoria" in self.agrupar
        if self.indicador in COM_CATEGORIA and not com_categoria:
            return "Categorias diferentes não se somam: filtre por `categoria` ou agrupe por ela"
        if self.indicador not in COM_CATEGORIA and com_categoria:
            return f"{self.indicador} não tem categoria"
        if self.base in TERRITORIO_DA_BASE:
            if self.indicador not in ESTIMADAS:
                return "As bases `para` e `brasil` só existem na estimativa pela lei"
            if "ano" not in self.agrupar or "mes" in self.agrupar or len(self.meses) != 12:
                return "As bases `para` e `brasil` são anuais: agrupe por `ano`, sem recorte de meses"
        return None


@dataclass
class _Soma:
    valor: Decimal = Decimal(0)
    provisoria: bool = False
    partes: list[Observacao] = field(default_factory=list)

    def somar(self, observacao: Observacao) -> None:
        self.valor += Decimal(str(observacao.valor))
        self.provisoria |= observacao.estado_validacao != "validado"
        self.partes.append(observacao)


Periodo = tuple[int | None, int | None, str | None]
"""Ano e mês, quando agrupados, e a categoria: a base da participação nunca mistura categorias."""


def _periodo(o: Observacao, agrupar: Iterable[str]) -> Periodo:
    return (o.ano if "ano" in agrupar else None, o.mes if "mes" in agrupar else None, o.categoria)


def _meses_do_ano(meses: Iterable[int]) -> str:
    ordenados = sorted(meses)
    if len(ordenados) > 1 and ordenados == list(range(ordenados[0], ordenados[-1] + 1)):
        return f"{ordenados[0]} a {ordenados[-1]}"
    return ", ".join(map(str, ordenados))


class _Cobertura:
    """RN-CFE-06, RN-CFE-07: que meses a RI e cada município têm publicados, por ano e categoria.

    Usa a série por município inteira, e não a filtrada por substância ou titular: um titular que não pagou num mês
    não é mês ausente.
    """

    def __init__(self, observacoes: Iterable[Observacao], recorte: Recorte) -> None:
        self.meses = recorte.meses
        self.municipios = recorte.municipios or tuple(MUNICIPIOS)
        self.da_ri: dict[tuple[int, str | None], set[int]] = defaultdict(set)
        self.do_municipio: dict[tuple[int, str | None, str], set[int]] = defaultdict(set)
        for o in observacoes:
            if o.mes is not None and o.municipio_id is not None:
                self.da_ri[(o.ano, o.categoria)].add(o.mes)
                self.do_municipio[(o.ano, o.categoria, o.municipio_id)].add(o.mes)

    def sem_publicacao(self, periodo: Periodo) -> dict[int, set[int]]:
        """Ano → meses pedidos que nenhum município da RI tem."""
        _, mes, _ = periodo
        pedidos = {mes} if mes is not None else set(self.meses)
        faltam = {a: pedidos - self.da_ri[(a, c)] for a, c in self._anos(periodo)}
        return {a: meses for a, meses in faltam.items() if meses}

    def _anos(self, periodo: Periodo) -> list[tuple[int, str | None]]:
        ano, _, categoria = periodo
        return sorted(
            ((a, c) for a, c in self.da_ri if c == categoria and (ano is None or a == ano)),
            key=lambda chave: chave[0],
        )

    def ausentes(self, periodo: Periodo, municipio: str | None = None) -> list[MesesAusentes]:
        """Meses publicados para a RI em que o município não tem linha."""
        _, mes, _ = periodo
        saida = []
        for ano, categoria in self._anos(periodo):
            esperados = self.da_ri[(ano, categoria)] & ({mes} if mes is not None else set(self.meses))
            for codigo in (municipio,) if municipio else self.municipios:
                if meses := esperados - self.do_municipio.get((ano, categoria, codigo), set()):
                    saida.append(
                        MesesAusentes(
                            ano=ano,
                            categoria=categoria,
                            municipio_id=codigo,
                            municipio_nome=MUNICIPIOS[codigo],
                            meses=sorted(meses),
                        )
                    )
        return saida

    def ultimo_mes(self, periodo: Periodo) -> int | None:
        anos = self._anos(periodo)
        if not anos:
            return None
        pedidos = {periodo[1]} if periodo[1] is not None else set(self.meses)
        return max(self.da_ri[anos[-1]] & pedidos, default=None)


def _aviso(ausentes: list[MesesAusentes], sem_publicacao: dict[int, set[int]]) -> str | None:
    partes = []
    if sem_publicacao:
        meses = "; ".join(f"{ano}, meses {_meses_do_ano(m)}" for ano, m in sorted(sem_publicacao.items()))
        partes.append(f"Soma parcial: sem publicação em {meses}.")
    if ausentes:
        quantos: dict[str, int] = defaultdict(int)
        for item in ausentes:
            quantos[item.municipio_nome] += len(item.meses)
        nomes = ", ".join(f"{nome} ({n})" for nome, n in quantos.items())
        partes.append(f"Municípios com meses ausentes, que não contam como zero: {nomes}.")
    return " ".join(partes) or None


def _bases(
    recorte: Recorte, todas: list[Observacao], do_recorte: list[Observacao], sem_municipio: list[Observacao]
) -> dict[Periodo, _Soma]:
    """RN-MOD-17, RN-MOD-18: o denominador de cada período e categoria."""
    if recorte.base in TERRITORIO_DA_BASE:
        territorio = TERRITORIO_DA_BASE[recorte.base]
        origem = [o for o in todas if o.territorio_id == territorio and o.valor is not None]
    else:
        origem = do_recorte if recorte.base == "recorte" else sem_municipio
    bases: dict[Periodo, _Soma] = defaultdict(_Soma)
    for o in origem:
        bases[_periodo(o, recorte.agrupar)].somar(o)
    return bases


def _anos_nao_somaveis(indicador: str, por_mes: list[Observacao], pedidos: set[int]) -> set[int]:
    """RN-CFE-08: anos da CFEM recebida sem soma de meses.

    São 2022 e 2023, em que o mês é o do lançamento, e o ano fechado em que um mês pedido falta no arquivo inteiro
    (decisão de 23/12/2026). Julho de 2025 é a exceção: o ano sai parcial.
    """
    if indicador != CFEM_RECEBIDA:
        return set()
    meses: dict[tuple[int, str | None], set[int]] = defaultdict(set)
    abertos = {o.ano for o in por_mes if o.estado_validacao != "validado"}
    for o in por_mes:
        meses[(o.ano, o.categoria)].add(o.mes or 0)
    fora = {ano for ano, _ in meses} & MES_DO_LANCAMENTO
    for (ano, _), presentes in meses.items():
        toleradas = MESES_AUSENTES_NO_ARQUIVO.get((indicador, ano), frozenset())
        if ano not in abertos and pedidos - presentes - toleradas:
            fora.add(ano)
    return fora


def _notas(recorte: Recorte, bases: dict[Periodo, _Soma], anos_fora: set[int]) -> list[str]:
    notas = [
        (
            "Somas calculadas pelo observatório sobre os municípios da RI Carajás (RN-TER-02), só com observações "
            "publicadas. Mês sem linha não conta como zero: `aviso` e `meses_ausentes` dizem o que falta."
        ),
        "`participacao` é o valor sobre `valor_base`: "
        + {
            "recorte": "o total de tudo o que a consulta selecionou no mesmo período.",
            "ri": "o total da RI no mesmo período, com os mesmos filtros, menos o de município.",
            "para": "o total estimado do Pará no ano, pela mesma regra e categoria. Só há base em ano fechado.",
            "brasil": "o total estimado do Brasil no ano, pela mesma regra e categoria. Só há base em ano fechado.",
        }[recorte.base],
    ]
    if recorte.indicador in ESTIMADAS:
        notas.append(
            "Estimativa pela lei (RN-CFE-26): não é o valor repassado e não se soma à CFEM recebida. A categoria "
            "`uniao` já contém as `uniao.*`."
        )
    if recorte.indicador == CFEM_RECEBIDA:
        notas.append(
            "CFEM recebida: `produtor` e `afetado` nunca se somam (RN-CFE-10). O total de 2025 não tem julho e não "
            "serve para comparar anos (RN-CFE-08)."
        )
    if anos_fora:
        notas.append(
            f"Fora da soma: {', '.join(map(str, sorted(anos_fora)))}. No arquivo da ANM faltam meses desses anos e, "
            "em 2022 e 2023, o mês é o do lançamento (RN-CFE-08). Agrupe por `ano` e `mes` para vê-los."
        )
    divergentes = sorted({o.ano for b in bases.values() for o in b.partes if o.conferencia == "divergente"})
    if recorte.base in TERRITORIO_DA_BASE and divergentes:
        notas.append(f"A base diverge da tabela da ANM em: {', '.join(map(str, divergentes))} (RN-VPU-07).")
    return notas


def agregar(recorte: Recorte, pacote: Pacote) -> RespostaAgregacao:
    """RN-TER-02, RN-CFE-05: soma o recorte por grupo e calcula a participação de cada um na base."""
    if erro := recorte.conferir():
        raise ValueError(erro)
    usado = CFEM_DETALHADA if recorte.detalhado else recorte.indicador
    if usado not in pacote.definicoes:
        raise PublicacaoInvalida(f"Manifesto de indicadores sem: {usado}")
    agrupar = set(recorte.agrupar)

    def no_periodo(o: Observacao) -> bool:
        return (
            (recorte.ano_inicio is None or o.ano >= recorte.ano_inicio)
            and (recorte.ano_fim is None or o.ano <= recorte.ano_fim)
            and (recorte.categoria is None or o.categoria == recorte.categoria)
        )

    todas = [o for o in pacote.por_indicador.get(usado, []) if no_periodo(o)]
    por_mes = [o for o in todas if o.municipio_id and o.mes in recorte.meses and o.valor is not None]
    anos_fora: set[int] = set()
    if not {"ano", "mes"} <= agrupar:
        anos_fora = _anos_nao_somaveis(usado, por_mes, set(recorte.meses))
        por_mes = [o for o in por_mes if o.ano not in anos_fora]
    sem_municipio = [
        o
        for o in por_mes
        if (not recorte.substancias or o.substancia in recorte.substancias)
        and (not recorte.titulares or o.titular_id in recorte.titulares)
    ]
    do_recorte = [o for o in sem_municipio if not recorte.municipios or o.municipio_id in recorte.municipios]

    somas: dict[tuple[Periodo, str | None, str | None, str | None], _Soma] = defaultdict(_Soma)
    for o in do_recorte:
        chave = (
            _periodo(o, agrupar),
            o.municipio_id if "municipio" in agrupar else None,
            o.substancia if "substancia" in agrupar else None,
            o.titular_id if "titular" in agrupar else None,
        )
        somas[chave].somar(o)
    bases = _bases(recorte, todas, do_recorte, sem_municipio)
    serie = pacote.por_indicador.get(recorte.indicador, [])
    cobertura = _Cobertura((o for o in serie if no_periodo(o) and o.ano not in anos_fora), recorte)

    por_periodo: dict[Periodo, list[Agregado]] = defaultdict(list)
    for (periodo, municipio, substancia, titular), soma in somas.items():
        base = bases.get(periodo)
        ausentes = cobertura.ausentes(periodo, municipio)
        sem_publicacao = cobertura.sem_publicacao(periodo)
        primeira = soma.partes[0]
        por_periodo[periodo].append(
            Agregado(
                indicador=usado,
                ano=periodo[0],
                mes=periodo[1],
                municipio_id=municipio,
                municipio_nome=primeira.municipio_nome if municipio else None,
                categoria=periodo[2],
                categoria_nome=primeira.categoria_nome,
                substancia=substancia,
                titular_id=titular,
                titular_nome=primeira.titular_nome if titular else None,
                valor=soma.valor,
                unidade=primeira.unidade,
                natureza_valor="zero real" if soma.valor == 0 else "informado",
                valor_base=base.valor if base else None,
                participacao=(soma.valor / base.valor * 100).quantize(
                    Decimal("0.0001"), ROUND_HALF_UP, PRECISAO
                )
                if base and base.valor
                else None,
                estado_validacao="provisório"
                if soma.provisoria or (base is not None and base.provisoria)
                else "validado",
                parcial=bool(sem_publicacao),
                ultimo_mes=cobertura.ultimo_mes(periodo),
                municipios_com_meses_ausentes=len({a.municipio_id for a in ausentes}),
                aviso=_aviso(ausentes, sem_publicacao),
                fonte="; ".join(sorted({o.fonte for o in soma.partes})),
                edicao_fonte="; ".join(sorted({o.edicao_fonte for o in soma.partes if o.edicao_fonte}))
                or None,
                atualizado_em=max((o.atualizado_em for o in soma.partes if o.atualizado_em), default=None),
                versao_tratamento="; ".join(sorted({o.versao_tratamento for o in soma.partes})),
            )
        )
    dados: list[Agregado] = []
    for periodo in sorted(por_periodo, key=lambda p: (p[0] or 0, p[1] or 0, p[2] or "")):
        itens = sorted(
            por_periodo[periodo],
            key=lambda a: (-a.valor, a.municipio_id or "", a.substancia or "", a.titular_id or ""),
        )
        dados.extend(itens[: recorte.limite])
    conferir_tamanho(len(dados), "use `limite`, um período menor ou menos campos em `agrupar`")
    categorias = sorted({c for _, c in cobertura.da_ri}, key=lambda c: c or "")
    return RespostaAgregacao(
        filtros={
            "indicador": recorte.indicador,
            "agrupar": list(recorte.agrupar),
            "base": recorte.base,
            "municipio_id": list(recorte.municipios),
            "categoria": recorte.categoria,
            "substancia": list(recorte.substancias),
            "titular_id": list(recorte.titulares),
            "ano_inicio": recorte.ano_inicio,
            "ano_fim": recorte.ano_fim,
            "mes_inicio": recorte.mes_inicio,
            "mes_fim": recorte.mes_fim,
            "limite": recorte.limite,
        },
        versao_dados=pacote.versao,
        notas=_notas(recorte, bases, anos_fora),
        dados=dados,
        meses_ausentes=[a for c in categorias for a in cobertura.ausentes((None, None, c))],
        status=status_indicador(usado, pacote),
    )
