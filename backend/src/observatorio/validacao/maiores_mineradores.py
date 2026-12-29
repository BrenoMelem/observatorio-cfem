"""Confere o PIB, a população e as finanças dos maiores mineradores, com as regras das próprias fontes (RN-TER-09).

- PIB: as identidades do SIDRA e a base 2010–2023 (RN-FNT-02), como na RI.
- População: trava, só o ano igual à tabela oficial do IBGE (RN-VPU-07, RN-FNT-01).
- Despesa por função e investimento: conferência informativa com o RREO e a MSC (RN-FNT-04, RN-ENT-12); a marca de cada
  município segue para o valor do grupo, que leva a pior delas.

Devolve as observações dos membros, que servem só à conta do grupo, e o relatório do lote (RN-VPU-06).
"""

from collections import defaultdict
from collections.abc import Iterable

from observatorio.modelo.lote import Entrega, LoteMineradores, LotePib, LotePopulacao, Resultado
from observatorio.modelo.maiores_mineradores import FUNCOES, INDICADORES, INVESTIMENTO, GrupoMineradores
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.referencia_populacao import ReferenciaPopulacaoGrupo
from observatorio.validacao import pib_ibge, populacao_ibge, siconfi

VERSAO_TRATAMENTO = "1.0.0"
DAS_FINANCAS = frozenset({*FUNCOES, INVESTIMENTO})


def conferir_referencia(grupo: GrupoMineradores, referencia: ReferenciaPopulacaoGrupo) -> None:
    """RN-VPU-07: a referência da população é a dos membros atuais do grupo."""
    if referencia.esperados() != set(grupo.municipios()):
        raise ValueError(
            "A referência da população não é a dos municípios do grupo: regrave-a com "
            "observatorio.referencias_mineradores (RN-VPU-07, RN-TER-09)"
        )


def resumo_edicao(
    grupo: GrupoMineradores,
    pib: LotePib,
    populacao: LotePopulacao,
    entregas: Iterable[Entrega],
    sha256_referencia: str,
) -> dict[str, object]:
    """RN-TMP-02: o que muda quando há dado novo: o grupo, as edições do IBGE, a referência ou uma entrega."""
    return {
        "versao_tratamento": VERSAO_TRATAMENTO,
        "grupo": {"ano": grupo.ano, "membros": sorted(grupo.municipios())},
        "pib": pib_ibge.resumo_edicao(pib),
        "populacao": populacao_ibge.resumo_edicao(populacao, sha256_referencia),
        "entregas": siconfi.resumo_entregas(entregas),
    }


def _pib_anterior(anterior: dict[str, object] | None) -> dict[str, object] | None:
    """RN-FNT-02: a edição do PIB já homologada, para a base antiga não reprovar uma edição nova do SIDRA."""
    edicao = anterior.get("edicao") if anterior else None
    pib = edicao.get("pib") if isinstance(edicao, dict) else None
    if anterior is None or not isinstance(pib, dict):
        return None
    return {"situacao": anterior.get("situacao")} | pib


def _partes(observacoes: list[Observacao]) -> dict[str, dict[str, dict[str, str]]]:
    """Ano → indicador → município → valor somado na conta do grupo, para quem quiser refazê-la."""
    saida: dict[str, dict[str, dict[str, str]]] = defaultdict(lambda: defaultdict(dict))
    for o in observacoes:
        if o.valor is not None and o.categoria in (None, "total"):
            saida[str(o.ano)][o.indicador][str(o.municipio_id)] = str(o.valor)
    return {ano: dict(sorted(v.items())) for ano, v in sorted(saida.items())}


def validar(
    lote: LoteMineradores, referencia: ReferenciaPopulacaoGrupo, anterior: dict[str, object] | None = None
) -> Resultado:
    """RN-VPU-06: os valores dos membros que entram na conta e o relatório; erro de uma fonte reprova o lote."""
    pib = pib_ibge.validar(lote.pib, _pib_anterior(anterior))
    populacao = populacao_ibge.validar(lote.populacao, referencia)
    financas = siconfi.validar(lote.financas)
    # Os validadores também calculam as razões da RI (participação no PIB, divisão do ICMS), que aqui não se usam.
    municipais = [
        *(o for o in pib.observacoes if o.indicador == "pib" and o.municipio_id),
        *populacao.observacoes,
        *(o for o in financas.observacoes if o.indicador in DAS_FINANCAS and o.municipio_id),
    ]
    erros = (*pib.erros, *populacao.erros, *financas.erros)
    receitas = financas.relatorio["receitas"]
    assert isinstance(receitas, dict)
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros else "aprovado",
        "indicadores": list(INDICADORES),
        "versao_tratamento": VERSAO_TRATAMENTO,
        "grupo": lote.grupo.model_dump(mode="json"),
        "coletado_em": lote.coletado_em,
        "fontes": {
            "pib": {"origem": lote.pib.origem, "sha256": lote.pib.sha256, "filtros": lote.pib.filtros},
            "populacao": {
                "origem": lote.populacao.origem,
                "arquivos_sha256": lote.populacao.arquivos,
                "filtros": lote.populacao.filtros,
            },
            "siconfi": {
                "origem": lote.financas.origem,
                "sha256": lote.financas.sha256,
                "respostas": lote.financas.respostas,
                "filtros": lote.financas.filtros,
            },
        },
        "linhas_lidas": len(lote.pib.observacoes) + len(populacao.observacoes) + lote.financas.linhas_lidas,
        "conferencia": {
            "pib_fora": pib.relatorio.get("excluidos", []),
            "populacao": populacao.relatorio["conferencia"],
            "despesa_por_funcao": financas.relatorio["conferencia"],
            "investimento": receitas["conferencia"],
        },
        "despesa_nao_conferida": financas.relatorio["nao_conferidos"],
        "investimento_divergente": receitas["divergentes"],
        "investimento_ausente": receitas["ausentes"],
        "partes": _partes(municipais),
        "erros": list(erros),
    }
    return Resultado(not erros, () if erros else tuple(municipais), erros, relatorio)
