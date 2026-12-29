"""Variação, soma, maior e menor valor de uma série no período pedido, na hora, sobre o pacote (RN-ENT-01).

Decisão do mantenedor de 26/12/2026: o front-end e o assistente não calculam. Aqui ficam as contas entre anos, que
dependem do período escolhido e por isso não cabem no pacote (critério D1 do plano das páginas da CFEM).
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Context, Decimal

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.dtos.resumo import RespostaResumo, Resumo
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services.dimensoes import (
    DIMENSOES,
    MEDIAS_DO_PERIODO,
    MENSAIS,
    PERIODO_MINERADORES_PARA,
    POSTERIORES_AO_MANIFESTO,
    Pacote,
    agregar_anos,
    conferir_tamanho,
    conferir_valor_real,
    nota_do_valor_real,
    status_indicador,
)
from observatorio.api.services.valor_real import arredondar, corrigir, parcelas
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.modelo.totais_anuais import AVISO_INCOMPLETO
from observatorio.modelo.valor_real import INDICADOR as IPCA
from observatorio.modelo.valor_real import SUFIXO, Correcao

SEM_RESUMO = frozenset(
    {
        "atividade_principal_vab",  # o valor é uma posição
        "cfem_arrecadada_posicao",  # idem
        "cfem_autuacao",  # uma linha por auto, não uma série
        *MEDIAS_DO_PERIODO,  # cada linha já é um período; juntas, não são uma série
        *PERIODO_MINERADORES_PARA,
        "preco_minerio_ferro_spot",  # mensais: a série anual é a `_media_anual`
        "preco_cobre",
        IPCA,
    }
)
RESUMIVEIS = tuple(
    sorted(
        i for i in {i for ids in DIMENSOES.values() for i in ids} - SEM_RESUMO if not i.endswith("_acumulada")
    )
)
SOMAVEIS = frozenset({"BRL nominal", "BRL mil nominal"})
"""Valores que se somam entre anos; a população só se soma entre municípios."""
PRECISAO = Context(prec=60)


@dataclass(frozen=True)
class Pedido:
    """O que resumir. `conferir` devolve o motivo do erro 422, ou nada."""

    indicador: str
    municipios: tuple[str, ...] = ()
    categoria: str | None = None
    ano_inicio: int | None = None
    ano_fim: int | None = None
    somar_municipios: bool = False
    real: bool = False
    """RN-MOD-28: cada ano corrigido pela média do IPCA do ano, antes das contas entre anos."""

    def conferir(self) -> str | None:
        if fora := sorted(set(self.municipios) - MUNICIPIOS.keys()):
            return f"municipio_id fora da RI Carajás: {', '.join(fora)}"
        if self.ano_inicio is not None and self.ano_fim is not None and self.ano_inicio > self.ano_fim:
            return "ano_inicio maior que ano_fim"
        if self.somar_municipios and "_media" in self.indicador:
            return "Médias não se somam"
        return None


Serie = dict[int, Observacao]


def _comparavel(o: Observacao) -> bool:
    """RN-CFE-05/06/08, RN-TMP-12: só o ano fechado, validado e inteiro se compara com outro."""
    return (
        o.valor is not None
        and o.mes is None
        and o.estado_validacao == "validado"
        and o.mes_referencia in (None, 12)
        and AVISO_INCOMPLETO not in (o.aviso or "")
    )


def _chave(o: Observacao) -> tuple[str, ...]:
    partes = (o.nivel_territorial, o.municipio_id, o.territorio_id, o.grupo)
    return tuple(p or "" for p in (*partes, o.categoria, o.substancia, o.titular_id))


def _somadas(series: dict[tuple[str, ...], Serie], pedido: Pedido) -> dict[tuple[str, ...], Serie]:
    """RN-TER-02: soma os municípios pedidos ano a ano; o ano em que falta algum fica fora."""
    esperados = len(pedido.municipios or MUNICIPIOS)
    juntas: dict[tuple[str, ...], dict[int, list[Observacao]]] = defaultdict(lambda: defaultdict(list))
    for serie in series.values():
        for ano, o in serie.items():
            if o.nivel_territorial != "município":
                continue
            juntas[(o.categoria or "", o.substancia or "", o.titular_id or "")][ano].append(o)
    saida: dict[tuple[str, ...], Serie] = {}
    for chave, anos in juntas.items():
        completos = {
            ano: partes[0].model_copy(
                update={
                    "municipio_id": None,
                    "municipio_nome": None,
                    "valor": sum((Decimal(str(o.valor)) for o in partes), Decimal(0)),
                    "aviso": "; ".join(sorted({o.aviso for o in partes if o.aviso})) or None,
                    "atualizado_em": max((o.atualizado_em for o in partes if o.atualizado_em), default=None),
                }
            )
            for ano, partes in anos.items()
            if len(partes) == esperados
        }
        if completos:
            saida[chave] = completos
    return saida


def _em_valor_real(serie: Serie, correcao: Correcao | None) -> Serie:
    """RN-MOD-28, RN-CFE-11: cada ano corrigido sem arredondar, com o aviso; ano sem a média do índice sai."""
    if correcao is None:
        return {}
    return {
        o.ano: o.model_copy(update={"aviso": corrigir(serie[o.ano], correcao).aviso})
        for o in parcelas(serie.values(), correcao, por_mes=False)
    }


def _resumir(serie: Serie, unidade: str) -> Resumo:
    """`unidade`: a do nominal, que diz se os anos se somam. Em valor real, os valores chegam sem arredondar."""
    anos = sorted(serie)
    valores = {ano: Decimal(str(serie[ano].valor)) for ano in anos}
    final = serie[anos[-1]]
    primeiro, ultimo = valores[anos[0]], valores[anos[-1]]
    maior = max(anos, key=lambda a: (valores[a], -a))
    menor = min(anos, key=lambda a: (valores[a], a))
    variacao = None
    if final.unidade != "%" and primeiro > 0 and len(anos) > 1:
        variacao = ((ultimo - primeiro) / primeiro * 100).quantize(Decimal("0.01"), ROUND_HALF_UP, PRECISAO)
    soma = unidade in SOMAVEIS and "_media" not in final.indicador
    total = sum(valores.values(), Decimal(0))
    diferenca = ultimo - primeiro
    if final.unidade != unidade:
        primeiro, ultimo, total, diferenca = map(arredondar, (primeiro, ultimo, total, diferenca))
        valores = {ano: arredondar(valor) for ano, valor in valores.items()}
    return Resumo(
        **final.model_dump(
            include={
                "indicador",
                "nivel_territorial",
                "municipio_id",
                "municipio_nome",
                "territorio_id",
                "territorio_nome",
                "grupo",
                "categoria",
                "categoria_nome",
                "substancia",
                "titular_id",
                "titular_nome",
                "unidade",
                "fonte",
            }
        ),
        ano_inicial=anos[0],
        valor_inicial=primeiro,
        ano_final=anos[-1],
        valor_final=ultimo,
        diferenca=diferenca,
        variacao_percentual=variacao,
        ano_maior=maior,
        valor_maior=valores[maior],
        ano_menor=menor,
        valor_menor=valores[menor],
        soma=total if soma else None,
        anos_com_valor=len(anos),
        anos_sem_valor=", ".join(str(a) for a in range(anos[0], anos[-1]) if a not in serie) or None,
        aviso=" ".join(
            f"{ano}: {serie[ano].aviso}" for ano in dict.fromkeys((anos[0], anos[-1])) if serie[ano].aviso
        )
        or None,
        atualizado_em=max((o.atualizado_em for o in serie.values() if o.atualizado_em), default=None),
    )


def resumir(pedido: Pedido, pacote: Pacote) -> RespostaResumo:
    """RN-ENT-01: uma linha por série, com as contas entre anos já feitas."""
    if erro := pedido.conferir():
        raise ValueError(erro)
    if pedido.indicador not in pacote.definicoes and pedido.indicador not in POSTERIORES_AO_MANIFESTO:
        raise PublicacaoInvalida(f"Manifesto de indicadores sem: {pedido.indicador}")
    linhas = [
        o
        for o in pacote.por_indicador.get(pedido.indicador, [])
        if (not pedido.municipios or o.municipio_id in pedido.municipios)
        and (pedido.categoria is None or o.categoria == pedido.categoria)
        and (pedido.ano_inicio is None or o.ano >= pedido.ano_inicio)
        and (pedido.ano_fim is None or o.ano <= pedido.ano_fim)
    ]
    if pedido.real:
        conferir_valor_real(pedido.indicador, pacote)
    if pedido.somar_municipios and any(
        o.unidade not in SOMAVEIS | {"pessoas"} for o in linhas if o.nivel_territorial == "município"
    ):
        raise ValueError("Percentuais, índices e valores por habitante não se somam entre municípios")
    if pedido.indicador in MENSAIS:
        linhas, _ = agregar_anos(linhas)
    series: dict[tuple[str, ...], Serie] = defaultdict(dict)
    for o in linhas:
        if _comparavel(o):
            series[_chave(o)][o.ano] = o
    prontas = _somadas(series, pedido) if pedido.somar_municipios else series
    unidades = {chave: serie[max(serie)].unidade for chave, serie in prontas.items()}
    if pedido.real:
        corrigidas = {chave: _em_valor_real(serie, pacote.correcao) for chave, serie in prontas.items()}
        prontas = {chave: serie for chave, serie in corrigidas.items() if serie}
    conferir_tamanho(len(prontas), "filtre por `municipio_id` ou `categoria`")
    indicador = pedido.indicador + (SUFIXO if pedido.real else "")
    return RespostaResumo(
        filtros={
            "indicador": indicador,
            "municipio_id": list(pedido.municipios),
            "categoria": pedido.categoria,
            "ano_inicio": pedido.ano_inicio,
            "ano_fim": pedido.ano_fim,
            "somar_municipios": pedido.somar_municipios,
        },
        versao_dados=pacote.versao,
        notas=[
            (
                "Contas do observatório sobre os valores publicados (RN-ENT-01). Só entram anos fechados, validados e "
                "completos: o ano em aberto e o total incompleto ficam fora (RN-CFE-06, RN-CFE-08, RN-TMP-12)."
            ),
            nota_do_valor_real(pacote, [pedido.indicador])
            if pedido.real
            else "Valores nominais, sem descontar a inflação: a variação em reais inclui a alta de preços.",
        ],
        dados=[_resumir(prontas[chave], unidades[chave]) for chave in sorted(prontas)],
        status=status_indicador(indicador, pacote),
    )
