"""Soma, participação e ranking da CFEM na RI, na hora, só sobre o pacote publicado (RN-ENT-01, RN-TER-02).

Decisões D1, D2 e D9 de 23/12/2026 do plano das páginas da CFEM e, de 24/12/2026, as exceções de RN-CFE-05: o
município com meses ausentes entra na soma com aviso, e o ano em aberto é somado como parcial. O resultado herda o
pior estado de validação das partes.

As autuações (`cfem_autuada`) entram pela mesma rota, mas são eventos, sem mês (RN-CFE-13): a soma é por ano do
processo de cobrança, e o que falta são anos e municípios sem autuação, nunca zero (RN-MOD-10).
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Context, Decimal, localcontext
from typing import Literal

from observatorio.api.dtos.agregacao import Agregado, MesesAusentes, RespostaAgregacao
from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.services.dimensoes import (
    CFEM_DETALHADA,
    CFEM_RECEBIDA,
    ESTIMADAS,
    MEDIA_POR_SUBSTANCIA,
    Pacote,
    conferir_tamanho,
    status_indicador,
    validar_manifesto_indicadores,
)
from observatorio.api.services.valor_real import SEM_IPCA, arredondar, parcelas
from observatorio.modelo.observacao import TipoTitular
from observatorio.modelo.territorios import MAIORES_MINERADORES_PARA, MUNICIPIOS
from observatorio.modelo.totais_anuais import meses_tolerados
from observatorio.modelo.valor_real import SUFIXO, Correcao

Grupo = Literal["periodo", "ano", "mes", "municipio", "categoria", "substancia", "titular"]
Base = Literal["recorte", "ri", "para", "brasil"]
Media = Literal["com_registro", "todos", "com_registro_sem_foco", "todos_sem_foco"]

AUTUADA = "cfem_autuada"
DETALHES = {"cfem_arrecadada": CFEM_DETALHADA, AUTUADA: "cfem_autuacao"}
"""Onde estão a substância e o titular de cada indicador; nos demais, eles não existem."""
DOCUMENTO_DO_TIPO: dict[TipoTitular, re.Pattern[str]] = {
    "fisica": re.compile(r"[0-9*]{11}"),
    "juridica": re.compile(r"[0-9]{14}"),
}
"""O tipo pelo `titular_id`, CPF (a ANM o mascara) ou CNPJ, só nos pacotes sem `titular_tipo`, anteriores a 30/12/2026."""
AGREGAVEIS = ("cfem_arrecadada", CFEM_RECEBIDA, *sorted(ESTIMADAS), AUTUADA)
AGREGAVEIS_REAIS = tuple(i + SUFIXO for i in AGREGAVEIS)
"""RN-MOD-28: os mesmos em valor real; todos são em reais nominais."""
COM_CATEGORIA = ESTIMADAS | {CFEM_RECEBIDA}
TERRITORIO_DA_BASE = {"para": "15", "brasil": "1"}
MEDIA_DE = {
    "cfem_arrecadada": "cfem_arrecadada_media",
    "cfem_estimada": "cfem_cota_municipal_media",
    "cfem_estimada_regra_atual": "cfem_cota_municipal_regra_atual_media",
}
"""RN-CFE-27: a média por município publicada com que cada indicador se compara."""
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
    tipo_titular: TipoTitular | None = None
    ano_inicio: int | None = None
    ano_fim: int | None = None
    mes_inicio: int = 1
    mes_fim: int = 12
    limite: int | None = None
    comparar_media: Media | None = None
    real: bool = False
    """RN-MOD-28: soma em valor real, cada parcela corrigida no seu período antes da soma."""

    @property
    def por_mes(self) -> bool:
        """RN-MOD-28: se cada parcela é um mês, com o índice dele; senão é um ano inteiro, com a média do ano."""
        return "mes" in self.agrupar or len(self.meses) != 12

    @property
    def detalhado(self) -> bool:
        return bool(
            self.substancias
            or self.titulares
            or self.tipo_titular
            or {"substancia", "titular"} & set(self.agrupar)
        )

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
        if "periodo" in self.agrupar and {"ano", "mes"} & set(self.agrupar):
            return "`periodo` soma todos os anos numa linha: não agrupe também por `ano` ou `mes`"
        if self.detalhado and self.indicador not in DETALHES:
            return "Substância e titular só existem na cfem_arrecadada e na cfem_autuada"
        if self.indicador == AUTUADA and ("mes" in self.agrupar or len(self.meses) != 12):
            return "Autuação é um evento, sem mês (RN-CFE-13): não agrupe por `mes` nem recorte os meses"
        com_categoria = self.categoria is not None or "categoria" in self.agrupar
        if self.indicador in COM_CATEGORIA and not com_categoria:
            return "Categorias diferentes não se somam: filtre por `categoria` ou agrupe por ela"
        if self.indicador not in COM_CATEGORIA and com_categoria:
            return f"{self.indicador} não tem categoria"
        if self.base in TERRITORIO_DA_BASE:
            if self.indicador not in ESTIMADAS:
                return "As bases `para` e `brasil` só existem na estimativa pela lei"
            if "mes" in self.agrupar or len(self.meses) != 12:
                return "As bases `para` e `brasil` são anuais: não agrupe por `mes` nem recorte os meses"
        return self._conferir_media() if self.comparar_media else None

    @property
    def media_usada(self) -> tuple[str, ...]:
        """RN-CFE-27: os indicadores com a média do mesmo período e substância de cada soma."""
        if self.detalhado:
            return (MEDIA_POR_SUBSTANCIA,)
        return self._do_periodo(MEDIA_DE[self.indicador])

    @property
    def media_dos_mineradores(self) -> tuple[str, ...]:
        """RN-TER-09: o mesmo para os mineradores do Pará, que não têm média por substância."""
        return (
            ()
            if self.detalhado
            else self._do_periodo(f"{MEDIA_DE[self.indicador]}_{MAIORES_MINERADORES_PARA}")
        )

    def _do_periodo(self, nome: str) -> tuple[str, ...]:
        return (nome, f"{nome}_acumulada") if "ano" in self.agrupar else (f"{nome}_periodo",)

    def _conferir_media(self) -> str | None:
        """RN-CFE-27: a média é por município, do ano, de janeiro até um mês, de vários anos inteiros ou da substância."""
        if self.real and ("ano" not in self.agrupar or len(self.meses) != 12):
            return (
                "Em valor real, `comparar_media` é só anual: agrupe por `ano` e não recorte os meses; as médias de parte do "
                "ano e de vários anos somados não têm valor real (RN-MOD-28)"
            )
        if self.indicador not in MEDIA_DE:
            return "`comparar_media` só existe na arrecadação e na estimativa"
        if self.titulares or self.tipo_titular or "titular" in self.agrupar:
            return "`comparar_media` não separa titular: não filtre por ele nem pelo tipo, nem agrupe por ele"
        if self.indicador in ESTIMADAS and self.categoria != "municipio":
            return "Na estimativa, `comparar_media` é da cota municipal: use `categoria=municipio`"
        if "mes" in self.agrupar or self.mes_inicio != 1:
            return "`comparar_media` é do ano ou de vários anos: não agrupe por `mes` e comece em janeiro"
        if "municipio" not in self.agrupar and len(self.municipios) != 1:
            return "`comparar_media` compara um município de cada vez: agrupe por `municipio`"
        if self.detalhado:
            if "ano" not in self.agrupar or self.mes_fim != 12:
                return (
                    "Por substância, `comparar_media` é só anual: agrupe por `ano` e não recorte os meses; para vários "
                    "anos somados ou parte do ano, tire a substância"
                )
            if "substancia" not in self.agrupar and len(self.substancias) != 1:
                return "`comparar_media` compara uma substância de cada vez: agrupe por `substancia`"
        elif "ano" not in self.agrupar and self.mes_fim != 12:
            return "Em vários anos somados, `comparar_media` é de anos inteiros: não use `mes_fim`, ou agrupe por `ano`"
        return None


@dataclass
class _Soma:
    valor: Decimal = Decimal(0)
    provisoria: bool = False
    partes: list[Observacao] = field(default_factory=list)

    def somar(self, observacao: Observacao) -> None:
        self.valor = PRECISAO.add(self.valor, Decimal(str(observacao.valor)))
        self.provisoria |= observacao.estado_validacao != "validado"
        self.partes.append(observacao)


Periodo = tuple[int | None, int | None, str | None]
"""Ano e mês, quando agrupados, e a categoria: a base da participação nunca mistura categorias."""
Chave = tuple[Periodo, str | None, str | None, str | None]
"""O período e, quando agrupados, o município, a substância e o titular de uma linha da resposta."""


def _periodo(o: Observacao, agrupar: Iterable[str]) -> Periodo:
    return (o.ano if "ano" in agrupar else None, o.mes if "mes" in agrupar else None, o.categoria)


def _somar(
    observacoes: Iterable[Observacao], agrupar: Iterable[str], real: bool = False
) -> dict[Chave, _Soma]:
    """RN-CFE-11: em valor real, as parcelas vêm sem arredondar, e a soma é arredondada ao centavo no fim."""
    somas: dict[Chave, _Soma] = defaultdict(_Soma)
    for o in observacoes:
        chave = (
            _periodo(o, agrupar),
            o.municipio_id if "municipio" in agrupar else None,
            o.substancia if "substancia" in agrupar else None,
            o.titular_id if "titular" in agrupar else None,
        )
        somas[chave].somar(o)
    if real:
        for soma in somas.values():
            soma.valor = arredondar(soma.valor)
    return somas


def _posicoes(recorte: Recorte, somas: dict[Chave, _Soma], da_ri: list[Observacao]) -> dict[Chave, int]:
    """RN-ENT-01: a posição de cada linha no seu período e categoria, antes do `limite`.

    Valores iguais têm a mesma posição, e a seguinte é pulada (1, 1, 3). Por município e com base que não seja o
    recorte, a posição é entre todos os municípios da RI, mesmo que a consulta peça só alguns.
    """
    if not {"municipio", "substancia", "titular"} & set(recorte.agrupar):
        return {}
    if recorte.municipios and recorte.base != "recorte" and "municipio" in recorte.agrupar:
        somas = _somar(da_ri, recorte.agrupar, recorte.real)
    valores: dict[Periodo, list[Decimal]] = defaultdict(list)
    for chave, soma in somas.items():
        valores[chave[0]].append(soma.valor)
    primeira: dict[tuple[Periodo, Decimal], int] = {}
    for periodo, do_periodo in valores.items():
        for posicao, valor in enumerate(sorted(do_periodo, reverse=True), start=1):
            primeira.setdefault((periodo, valor), posicao)
    return {chave: primeira[(chave[0], soma.valor)] for chave, soma in somas.items()}


def _conferencia(partes: Iterable[Observacao]) -> str | None:
    """RN-VPU-07: a pior marca entre as observações somadas; nula se nenhuma traz marca."""
    marcas = {o.conferencia for o in partes}
    return next((m for m in ("divergente", "sem referência", "conferido") if m in marcas), None)


def _faixas(anos: Iterable[int]) -> str:
    """Anos em texto, com os seguidos juntos: `2020, 2022 a 2025`."""
    faixas: list[list[int]] = []
    for ano in sorted(anos):
        if faixas and ano == faixas[-1][-1] + 1:
            faixas[-1].append(ano)
        else:
            faixas.append([ano])
    return ", ".join(str(f[0]) if len(f) == 1 else f"{f[0]} a {f[-1]}" for f in faixas)


class _CoberturaDasAutuacoes:
    """RN-CFE-13, RN-MOD-10: que anos e municípios da consulta não têm autuação no arquivo da ANM.

    Como em `_Cobertura`, usa a série por município, sem o filtro de substância e titular.
    """

    def __init__(self, serie: Iterable[Observacao], recorte: Recorte) -> None:
        validas = [o for o in serie if o.municipio_id]
        self.municipios = recorte.municipios or tuple(MUNICIPIOS)
        self.do_municipio: dict[str, set[int]] = defaultdict(set)
        for o in validas:
            self.do_municipio[o.municipio_id or ""].add(o.ano)
        anos = {o.ano for o in validas}
        coleta = max(
            (int(o.atualizado_em[:4]) for o in validas if o.atualizado_em), default=max(anos, default=0)
        )
        primeiro = recorte.ano_inicio if recorte.ano_inicio is not None else min(anos, default=coleta + 1)
        ultimo = coleta if recorte.ano_fim is None else min(recorte.ano_fim, coleta)
        self.pedidos = set(range(primeiro, ultimo + 1))
        """Vai até o ano da coleta: do que vem depois dela, o arquivo não diz nada."""

    def anos_sem(self, municipio: str | None = None) -> set[int]:
        codigos = (municipio,) if municipio else self.municipios
        return self.pedidos - {a for c in codigos for a in self.do_municipio.get(c, set())}

    def municipios_sem(self, anos: set[int]) -> list[str]:
        return [MUNICIPIOS[c] for c in self.municipios if not anos & self.do_municipio.get(c, set())]

    def aviso(self, soma: _Soma, ano: int | None, municipio: str | None) -> str:
        """A ressalva da cobrança (RN-CFE-17), o ano que ainda recebe autuações e o que não tem autuação."""
        partes = sorted({o.aviso for o in soma.partes if o.aviso})
        if abertos := {o.ano for o in soma.partes if o.estado_validacao != "validado"}:
            partes.append(f"Ainda pode receber autuações: {_faixas(abertos)}.")
        if ano is None and (anos := self.anos_sem(municipio)):
            partes.append(f"Anos sem autuação no arquivo da ANM, que não contam como zero: {_faixas(anos)}.")
        if municipio is None and (sem := self.municipios_sem(self.pedidos if ano is None else {ano})):
            partes.append(
                f"Municípios sem autuação no arquivo da ANM, que não contam como zero: {', '.join(sem)}."
            )
        return " ".join(partes)


def _meses_do_ano(meses: Iterable[int]) -> str:
    ordenados = sorted(meses)
    if len(ordenados) > 1 and ordenados == list(range(ordenados[0], ordenados[-1] + 1)):
        return f"{ordenados[0]} a {ordenados[-1]}"
    return ", ".join(map(str, ordenados))


def _anos_e_meses(anos: dict[int, set[int]]) -> str:
    return "; ".join(f"{ano}, meses {_meses_do_ano(meses)}" for ano, meses in sorted(anos.items()))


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

    def anos(self, periodo: Periodo) -> tuple[int, int] | None:
        """O primeiro e o último ano que a soma cobre, entre os publicados na RI."""
        anos = [a for a, _ in self._anos(periodo)]
        return (anos[0], anos[-1]) if anos else None

    def aviso_do_detalhe(
        self, periodo: Periodo, municipio: str | None, partes: Iterable[Observacao]
    ) -> str | None:
        """RN-CFE-07 e RN-MOD-10: a falta de uma linha no detalhe não explica por que ela está ausente."""
        _, mes, _ = periodo
        pedidos = {mes} if mes is not None else set(self.meses)
        municipios = (municipio,) if municipio else self.municipios
        publicados: dict[int, set[int]] = {}
        for ano, categoria in self._anos(periodo):
            meses = {m for codigo in municipios for m in self.do_municipio.get((ano, categoria, codigo), ())}
            publicados[ano] = meses & pedidos
        for o in partes:
            if o.mes is not None and o.ano in publicados:
                publicados[o.ano].discard(o.mes)
        if faltam := {ano: meses for ano, meses in publicados.items() if meses}:
            return (
                f"Sem linha no detalhe pedido em meses com arrecadação publicada: {_anos_e_meses(faltam)}. "
                "A falta de linha não permite identificar a causa e não conta como zero."
            )
        return None


def _aviso(ausentes: list[MesesAusentes], sem_publicacao: dict[int, set[int]]) -> str | None:
    partes = []
    if sem_publicacao:
        partes.append(f"Soma parcial: sem publicação em {_anos_e_meses(sem_publicacao)}.")
    if ausentes:
        quantos: dict[str, int] = defaultdict(int)
        for item in ausentes:
            quantos[item.municipio_nome] += len(item.meses)
        nomes = ", ".join(f"{nome} ({n})" for nome, n in quantos.items())
        partes.append(f"Municípios com meses ausentes, que não contam como zero: {nomes}.")
    return " ".join(partes) or None


def _tipo(o: Observacao, declarado: bool) -> TipoTitular | None:
    """RN-CFE-18: o tipo que a ANM declara; nulo se ela não declara (RN-MOD-10: não se supõe um tipo).

    `declarado`: o pacote traz `titular_tipo`. Sem ele, vale o documento, até a próxima coleta.
    """
    if declarado:
        return o.titular_tipo
    return next(
        (t for t, documento in DOCUMENTO_DO_TIPO.items() if documento.fullmatch(o.titular_id or "")), None
    )


def _reais(valor: Decimal) -> str:
    return "R$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))


def _notas_do_tipo(
    recorte: Recorte, sem_tipo: list[Observacao], sem_tipo_na_ri: list[Observacao], declarado: bool
) -> list[str]:
    """RN-MOD-10, RN-ENT-04: como o tipo foi achado e quanto ficou fora por não ter tipo."""
    if recorte.tipo_titular is None:
        return []
    nome = {"fisica": "pessoas físicas", "juridica": "pessoas jurídicas"}[recorte.tipo_titular]
    como = (
        "pela classificação da ANM, em `titular_tipo`"
        if declarado
        else "pelo documento em `titular_id`: 11 caracteres é CPF, 14 dígitos é CNPJ"
    )
    falta = "o tipo" if declarado else "o CPF/CNPJ"
    notas = [
        (
            f"Só titulares {nome}, {como}. Sem linha, "
            "não há registro publicado desse tipo: é ausente, não zero (RN-MOD-10)."
        )
    ]

    def fora(partes: list[Observacao]) -> str:
        return f"{_reais(sum((Decimal(str(o.valor)) for o in partes), Decimal(0)))} em {_faixas({o.ano for o in partes})}"

    if sem_tipo:
        notas.append(
            f"Fora da soma, porque a ANM não informa {falta} do titular: {fora(sem_tipo)}. Não conta como pessoa "
            "física nem jurídica."
        )
    if recorte.base == "ri" and len(sem_tipo_na_ri) > len(sem_tipo):
        notas.append(
            f"Fora também de `valor_base`, o total da RI, pelo mesmo motivo: {fora(sem_tipo_na_ri)}."
        )
    return notas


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
    if recorte.real:
        for soma in bases.values():
            soma.valor = arredondar(soma.valor)
    return bases


def _sem_anos_diferentes(
    recorte: Recorte, bases: dict[Periodo, _Soma], sem_municipio: list[Observacao]
) -> list[int]:
    """RN-MOD-17: no período inteiro, a base territorial só vale se tiver os mesmos anos que a RI.

    Tira a base que não os tem e devolve os anos que faltam nela, para a nota.
    """
    if recorte.base not in TERRITORIO_DA_BASE or "ano" in recorte.agrupar:
        return []
    anos: dict[Periodo, set[int]] = defaultdict(set)
    for o in sem_municipio:
        anos[_periodo(o, recorte.agrupar)].add(o.ano)
    faltam: set[int] = set()
    for periodo, da_ri in anos.items():
        da_base = {o.ano for o in bases[periodo].partes} if periodo in bases else set()
        if da_ri != da_base:
            faltam |= da_ri ^ da_base
            bases.pop(periodo, None)
    return sorted(faltam)


@dataclass(frozen=True)
class _Medias:
    """RN-CFE-27: as médias publicadas da RI, do Pará, do Brasil e dos mineradores do Pará no período de cada soma.

    A chave é o território, o ano, o último mês da média e o detalhe: o ano inicial, na de vários anos; a substância, na
    dela; nulo, nas demais.
    """

    por_chave: dict[tuple[str, int, int, str | None], Observacao]
    detalhe: Literal["inicio", "substancia"] | None = None

    @classmethod
    def ler(cls, recorte: Recorte, pacote: Pacote) -> "_Medias":
        if recorte.comparar_media is None:
            return cls({})
        rotulos = {"RI": "ri", **{codigo: base for base, codigo in TERRITORIO_DA_BASE.items()}}
        por_chave: dict[tuple[str, int, int, str | None], Observacao] = {}
        for indicador in (*recorte.media_usada, *recorte.media_dos_mineradores):
            linhas = pacote.por_indicador.get(indicador, [])
            if recorte.real:  # só as anuais: a de dezembro da acumulada é a mesma média do ano (RN-MOD-28)
                anuais = [o for o in linhas if o.mes is None]
                linhas = [
                    o.model_copy(update={"valor": arredondar(Decimal(str(o.valor)))})
                    for o in parcelas(anuais, pacote.correcao, por_mes=False)
                ]
            for o in linhas:
                denominador, _, detalhe = (o.categoria or "").partition(".")
                pedido: str = recorte.comparar_media
                if o.grupo:  # os mineradores do Pará nunca têm Parauapebas e Canaã (RN-TER-09)
                    pedido = pedido.removesuffix("_sem_foco")
                if denominador != pedido or o.valor is None:
                    continue
                # Com a acumulada no pacote, a do ano em aberto é a mesma do último mês.
                mes = o.mes or o.mes_referencia or 12
                territorio = o.grupo or rotulos[o.territorio_id or o.nivel_territorial]
                por_chave[(territorio, o.ano, mes, detalhe or None)] = o
        if recorte.detalhado:
            return cls(por_chave, "substancia")
        return cls(por_chave, None if "ano" in recorte.agrupar else "inicio")

    def comparar(
        self, valor: Decimal, anos: tuple[int, int] | None, ultimo_mes: int | None, substancia: str | None
    ) -> tuple[dict[str, Decimal], bool]:
        """Os campos da comparação e se alguma média é provisória. A média tem de ir até o mesmo mês da soma."""
        campos: dict[str, Decimal] = {}
        provisoria = False
        if not self.por_chave or anos is None or ultimo_mes is None:
            return campos, provisoria
        detalhe = {None: None, "inicio": str(anos[0]), "substancia": substancia}[self.detalhe]
        for territorio in ("ri", *TERRITORIO_DA_BASE, MAIORES_MINERADORES_PARA):
            media = self.por_chave.get((territorio, anos[1], ultimo_mes, detalhe))
            if media is None or not media.valor:
                continue
            campos[f"media_{territorio}"] = Decimal(str(media.valor))
            with localcontext(PRECISAO):
                campos[f"vezes_media_{territorio}"] = (valor / campos[f"media_{territorio}"]).quantize(
                    Decimal("0.01"), ROUND_HALF_UP
                )
            provisoria |= media.estado_validacao != "validado"
        return campos, provisoria


def _anos_nao_somaveis(indicador: str, edicao: list[Observacao], pedidos: set[int]) -> set[int]:
    """RN-CFE-08: anos da CFEM recebida sem soma de meses.

    São 2022 e 2023, em que o mês é o do lançamento, e o ano fechado em que um mês pedido falta no arquivo inteiro
    (decisão de 23/12/2026). Julho de 2025 é a exceção: o ano sai parcial.
    """
    if indicador != CFEM_RECEBIDA:
        return set()
    meses: dict[int, set[int]] = defaultdict(set)
    abertos = {o.ano for o in edicao if o.estado_validacao != "validado"}
    for o in edicao:
        if o.mes is not None:
            meses[o.ano].add(o.mes)
    fora = meses.keys() & MES_DO_LANCAMENTO
    for ano, presentes in meses.items():
        toleradas = meses_tolerados(edicao) if ano == 2025 else frozenset()
        if ano not in abertos and pedidos - presentes - toleradas:
            fora.add(ano)
    return fora


def _notas_das_autuacoes(autuacoes: _CoberturaDasAutuacoes, sem_valor: int, vazia: bool) -> list[str]:
    """RN-CFE-02, RN-CFE-11, RN-CFE-13 a RN-CFE-17, RN-VPU-07: o que ler junto com as somas das autuações."""
    notas = [
        (
            "Autuação é cobrança, não receita: não é valor pago nem devido e nunca se soma à CFEM arrecadada nem à "
            "recebida (RN-CFE-02, RN-CFE-17). A ANM pode alterar ou cancelar uma autuação. Sem conferência externa: "
            "`conferencia` = `sem referência` (RN-VPU-07)."
        ),
        (
            "O ano é o do processo de cobrança, não o de publicação (RN-CFE-14, RN-CFE-16). São poucas autuações por "
            "ano, e uma só pode decidir a posição e a participação."
        ),
        (
            "Por município e ano, a soma é a de `cfem_autuada`; por substância ou titular, a das linhas de "
            "`cfem_autuacao`. Cada uma foi arredondada ao centavo antes desta soma: os totais das duas, e o da linha "
            "da RI em `cfem_autuada`, podem diferir em centavos (RN-CFE-11)."
        ),
    ]
    if not autuacoes.do_municipio:
        return [*notas, "O pacote ainda não tem autuações: isto não diz se houve ou não; ver `status`."]
    if vazia:
        notas.append(
            "Nenhuma soma para esta consulta: sem autuação com valor, ausente e não zero (RN-MOD-10)."
        )
    if anos := autuacoes.anos_sem():
        notas.append(
            f"Sem autuação no arquivo da ANM, nos municípios da consulta, em: {_faixas(anos)}. Esses anos não têm "
            "linha e não são zero (RN-MOD-10)."
        )
    if autuacoes.pedidos and (sem := autuacoes.municipios_sem(autuacoes.pedidos)):
        notas.append(
            f"Municípios da consulta sem autuação no arquivo da ANM em nenhum dos anos: {', '.join(sem)}. Não têm "
            "linha e não são zero (RN-MOD-10)."
        )
    if sem_valor:
        notas.append(f"Fora da soma, por não terem valor no pacote: {sem_valor} observações (RN-MOD-11).")
    return notas


def _notas(
    recorte: Recorte,
    bases: dict[Periodo, _Soma],
    anos_fora: set[int],
    sem_base: list[int],
    tem_medias: bool,
) -> list[str]:
    notas = [
        (
            "Somas calculadas pelo observatório sobre os municípios da RI Carajás (RN-TER-02), só com observações "
            "publicadas. "
        )
        + (
            "Ano ou município sem autuação não tem linha e não conta como zero: `aviso` diz quais."
            if recorte.indicador == AUTUADA
            else "Mês sem linha não conta como zero: `aviso` e `meses_ausentes` dizem o que falta."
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
            "CFEM recebida: `produtor` e `afetado` nunca se somam (RN-CFE-10). Quando julho de 2025 estiver ausente "
            "na edição, o total parcial tem aviso de cobertura (RN-CFE-08)."
        )
    if anos_fora:
        notas.append(
            f"Fora da soma: {', '.join(map(str, sorted(anos_fora)))}. No arquivo da ANM faltam meses desses anos e, "
            "em 2022 e 2023, o mês é o do lançamento (RN-CFE-08). Agrupe por `ano` e `mes` para vê-los."
        )
    if sem_base:
        notas.append(
            f"Sem base no período: a RI e o território não têm os mesmos anos ({', '.join(map(str, sem_base))}). "
            "Peça só anos fechados ou agrupe por `ano`."
        )
    if recorte.comparar_media:
        notas.append(
            "`vezes_media_*` é o valor dividido pela média por município do mesmo período (RN-CFE-27), publicada em "
            f"`{recorte.media_usada[0]}`, com o denominador `{recorte.comparar_media}`. No ano em aberto, a "
            "média vai até o mesmo mês da soma; sem ela, os campos ficam nulos."
        )
        notas.append(
            "`media_maiores_mineradores_para` é a dos 8 mineradores do Pará, sem Parauapebas e Canaã dos Carajás em qualquer "
            "opção (RN-TER-09): vem nula antes de 2013, por substância e em pacote anterior a ela."
        )
        if not tem_medias:
            notas.append(
                f"O pacote publicado não tem `{recorte.media_usada[0]}`: `media_*` e `vezes_media_*` vêm nulos."
            )
        elif recorte.detalhado:
            notas.append(
                "A média é a da mesma substância (RN-CFE-28), sem referência externa; em `com_registro`, conta só os "
                "municípios com registro dela no ano."
            )
        elif "ano" not in recorte.agrupar:
            notas.append(
                "A média é a dos anos somados, com cada município contado uma vez no denominador: não é a soma nem a "
                "média das anuais."
            )
    divergentes = sorted({o.ano for b in bases.values() for o in b.partes if o.conferencia == "divergente"})
    if recorte.base in TERRITORIO_DA_BASE and divergentes:
        notas.append(f"A base diverge da tabela da ANM em: {', '.join(map(str, divergentes))} (RN-VPU-07).")
    return notas


def _notas_do_valor_real(recorte: Recorte, correcao: Correcao | None, serie: list[Observacao]) -> list[str]:
    """RN-MOD-17, RN-MOD-25, RN-MOD-28: o índice, o método, a data-base e o que ficou fora por não ter índice."""
    if correcao is None:
        return [SEM_IPCA]
    metodo = (
        "Cada mês foi corrigido pelo índice do próprio mês antes da soma. A soma dos 12 meses não é igual ao ano inteiro, "
        "que usa a média do índice no ano: para o total anual, agrupe por `ano` sem recortar os meses."
        if recorte.por_mes
        else "Cada ano foi corrigido pela média do índice no ano antes da soma, como no total anual da série."
    )
    notas = [
        f"Valor real (RN-MOD-28): reais de {correcao.data_base}, corrigidos pelo IPCA (IBGE, SIDRA 1737). {metodo}"
    ]
    if recorte.por_mes:
        fora = {(o.ano, o.mes) for o in serie if o.mes and correcao.indice(o.ano, o.mes) is None}
        if fora:
            meses = ", ".join(f"{mes:02d}/{ano}" for ano, mes in sorted(fora) if mes)
            notas.append(
                f"Fora da soma, sem o IPCA publicado do mês: {meses}. Ausente, e não zero (RN-MOD-10)."
            )
    elif anos := {o.ano for o in serie if correcao.indice(o.ano, None) is None}:
        como = (
            ""
            if recorte.indicador == AUTUADA
            else " Para somar parte do ano, recorte os meses com `mes_fim`."
        )
        notas.append(
            f"Fora da soma, sem o IPCA dos 12 meses: {_faixas(anos)}. Ausente, e não zero (RN-MOD-10).{como}"
        )
    return notas


def agregar(recorte: Recorte, pacote: Pacote) -> RespostaAgregacao:
    """RN-TER-02, RN-CFE-05: soma o recorte por grupo e calcula a participação de cada um na base."""
    with localcontext(PRECISAO):
        return _agregar(recorte, pacote)


def _agregar(recorte: Recorte, pacote: Pacote) -> RespostaAgregacao:
    if erro := recorte.conferir():
        raise ValueError(erro)
    usado = DETALHES[recorte.indicador] if recorte.detalhado else recorte.indicador
    eventos = recorte.indicador == AUTUADA
    validar_manifesto_indicadores(dict.fromkeys((recorte.indicador, usado)), pacote)
    agrupar = set(recorte.agrupar)

    def no_periodo(o: Observacao) -> bool:
        return (
            (recorte.ano_inicio is None or o.ano >= recorte.ano_inicio)
            and (recorte.ano_fim is None or o.ano <= recorte.ano_fim)
            and (recorte.categoria is None or o.categoria == recorte.categoria)
        )

    todas = [o for o in pacote.por_indicador.get(usado, []) if no_periodo(o)]
    serie = pacote.por_indicador.get(recorte.indicador, [])
    com_soma = serie
    if recorte.real:
        todas = parcelas(todas, pacote.correcao, recorte.por_mes)
        com_soma = parcelas(serie, pacote.correcao, recorte.por_mes)
    por_mes = [
        o for o in todas if o.municipio_id and (eventos or o.mes in recorte.meses) and o.valor is not None
    ]
    anos_fora: set[int] = set()
    if not {"ano", "mes"} <= agrupar:
        anos_fora = _anos_nao_somaveis(usado, pacote.por_indicador.get(usado, []), set(recorte.meses))
        anos_fora &= {o.ano for o in por_mes}
        por_mes = [o for o in por_mes if o.ano not in anos_fora]
    sem_municipio = [
        o
        for o in por_mes
        if (not recorte.substancias or o.substancia in recorte.substancias)
        and (not recorte.titulares or o.titular_id in recorte.titulares)
    ]
    sem_tipo_na_ri: list[Observacao] = []
    tipo_declarado = bool(recorte.tipo_titular) and any(
        o.titular_tipo for o in pacote.por_indicador.get(usado, [])
    )
    if recorte.tipo_titular:
        sem_tipo_na_ri = [o for o in sem_municipio if _tipo(o, tipo_declarado) is None]
        sem_municipio = [o for o in sem_municipio if _tipo(o, tipo_declarado) == recorte.tipo_titular]

    def nos_municipios(observacoes: list[Observacao]) -> list[Observacao]:
        return [o for o in observacoes if not recorte.municipios or o.municipio_id in recorte.municipios]

    do_recorte, sem_tipo = nos_municipios(sem_municipio), nos_municipios(sem_tipo_na_ri)

    somas = _somar(do_recorte, agrupar, recorte.real)
    quantidade = Counter(chave[0] for chave in somas)
    conferir_tamanho(
        sum(min(n, recorte.limite) if recorte.limite is not None else n for n in quantidade.values()),
        "use `limite`, um período menor ou menos campos em `agrupar`",
    )
    somas_sem_tipo = _somar(sem_tipo, agrupar, recorte.real)
    base_sem_tipo = _bases(recorte, [], sem_tipo, sem_tipo_na_ri)
    posicoes = _posicoes(recorte, somas, sem_municipio)
    bases = _bases(recorte, todas, do_recorte, sem_municipio)
    sem_base = _sem_anos_diferentes(recorte, bases, sem_municipio)
    medias = _Medias.ler(recorte, pacote)
    cobertura = _Cobertura((o for o in com_soma if no_periodo(o) and o.ano not in anos_fora), recorte)
    autuacoes = _CoberturaDasAutuacoes(serie, recorte) if eventos else None

    por_periodo: dict[Periodo, list[Agregado]] = defaultdict(list)
    for chave, soma in somas.items():
        periodo, municipio, substancia, titular = chave
        base = bases.get(periodo)
        ausentes = cobertura.ausentes(periodo, municipio)
        sem_publicacao = cobertura.sem_publicacao(periodo)
        primeira = soma.partes[0]
        meses_dos_anos: dict[int, set[int]] = defaultdict(set)
        for o in soma.partes:
            if o.mes is not None:
                meses_dos_anos[o.ano].add(o.mes)
        ultimo_ano = max(o.ano for o in soma.partes)
        meses_somados = meses_dos_anos.get(ultimo_ano, set())
        ultimo_mes = max(meses_somados, default=None)
        anos = cobertura.anos(periodo)
        comparavel = (
            ultimo_mes is not None
            and anos is not None
            and anos[1] == ultimo_ano
            and meses_somados == set(range(1, ultimo_mes + 1))
            and all(meses_dos_anos.get(a) == set(range(1, 13)) for a in range(anos[0], ultimo_ano))
        )
        comparacao, media_provisoria = medias.comparar(
            soma.valor, anos, ultimo_mes if comparavel else None, primeira.substancia
        )
        if (
            base is not None
            and recorte.base in TERRITORIO_DA_BASE
            and {o.ano for o in base.partes} != {o.ano for o in soma.partes}
        ):
            base = None
        base_aberta = bool(base and base.provisoria and not soma.provisoria)
        aviso_provisorio = "A soma inclui observações provisórias." if soma.provisoria else None
        aviso_base = "A base inclui observações provisórias." if base_aberta else None
        aviso_detalhe = (
            cobertura.aviso_do_detalhe(periodo, municipio, soma.partes)
            if recorte.detalhado and not eventos
            else None
        )
        avisos = dict.fromkeys(
            a
            for a in (
                autuacoes.aviso(soma, periodo[0], municipio)
                if autuacoes
                else _aviso(ausentes, sem_publicacao),
                aviso_provisorio,
                aviso_base,
                aviso_detalhe,
                *(o.aviso for o in soma.partes if not autuacoes),
            )
            if a
        )
        falta = "o tipo" if tipo_declarado else "CPF/CNPJ"
        for onde, sem_documento in (
            ("da soma", somas_sem_tipo.get(chave)),
            ("de `valor_base`", base_sem_tipo.get(periodo)),
        ):
            if sem_documento:
                avisos[f"Fora {onde}, sem {falta} do titular: {_reais(sem_documento.valor)}."] = None
        por_periodo[periodo].append(
            Agregado(
                indicador=primeira.indicador,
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
                natureza_valor=(
                    "informado"
                    if soma.valor != 0
                    else "zero real"
                    if all(o.natureza_valor == "zero real" for o in soma.partes)
                    else "zero calculado"
                ),
                valor_base=base.valor if base else None,
                resto_da_base=base.valor - soma.valor if base else None,
                participacao=(soma.valor / base.valor * 100).quantize(
                    Decimal("0.0001"), ROUND_HALF_UP, PRECISAO
                )
                if base and base.valor
                else None,
                estado_validacao="provisório"
                if soma.provisoria or media_provisoria or (base is not None and base.provisoria)
                else "validado",
                parcial=bool(sem_publicacao or soma.provisoria or base_aberta),
                ultimo_mes=ultimo_mes,
                municipios_com_valor=len({o.municipio_id for o in soma.partes if o.municipio_id}),
                municipios_com_meses_ausentes=len({a.municipio_id for a in ausentes}),
                aviso=" ".join(avisos) or None,
                fonte="; ".join(sorted({o.fonte for o in soma.partes})),
                edicao_fonte="; ".join(sorted({o.edicao_fonte for o in soma.partes if o.edicao_fonte}))
                or None,
                atualizado_em=max((o.atualizado_em for o in soma.partes if o.atualizado_em), default=None),
                versao_tratamento="; ".join(sorted({o.versao_tratamento for o in soma.partes})),
                posicao=posicoes.get(chave),
                conferencia=_conferencia(soma.partes),
                **comparacao,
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
    notas = _notas(recorte, bases, anos_fora, sem_base, bool(medias.por_chave))
    notas += _notas_do_tipo(recorte, sem_tipo, sem_tipo_na_ri, tipo_declarado)
    if recorte.real:
        notas += _notas_do_valor_real(recorte, pacote.correcao, [o for o in serie if no_periodo(o)])
    if autuacoes:
        sem_valor = sum(
            o.valor is None and o.municipio_id in (recorte.municipios or MUNICIPIOS) for o in todas
        )
        notas += _notas_das_autuacoes(autuacoes, sem_valor, not dados)
    elif recorte.detalhado and (aviso := cobertura.aviso_do_detalhe((None, None, None), None, do_recorte)):
        notas.append(aviso)
    categorias = sorted({c for _, c in cobertura.da_ri}, key=lambda c: c or "")
    return RespostaAgregacao(
        filtros={
            "indicador": recorte.indicador + (SUFIXO if recorte.real else ""),
            "agrupar": list(recorte.agrupar),
            "base": recorte.base,
            "municipio_id": list(recorte.municipios),
            "categoria": recorte.categoria,
            "substancia": list(recorte.substancias),
            "titular_id": list(recorte.titulares),
            "tipo_titular": recorte.tipo_titular,
            "ano_inicio": recorte.ano_inicio,
            "ano_fim": recorte.ano_fim,
            "mes_inicio": recorte.mes_inicio,
            "mes_fim": recorte.mes_fim,
            "limite": recorte.limite,
            "comparar_media": recorte.comparar_media,
        },
        versao_dados=pacote.versao,
        notas=notas,
        dados=dados,
        meses_ausentes=[a for c in categorias for a in cobertura.ausentes((None, None, c))],
        status=status_indicador(usado + (SUFIXO if recorte.real else ""), pacote),
    )
