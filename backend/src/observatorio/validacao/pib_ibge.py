"""Conferência interna do PIB municipal e relatório do lote (RN-FNT-02, RN-VPU-06; exceção de RN-VPU-07/12).

Decisão do mantenedor de 27/11/2026: o SIDRA é a única publicadora do dado, e o lote é homologado sem
referência externa (exceção de RN-VPU-07), condicionado às conferências internas. Em cada município e ano
com todos os componentes, as identidades contábeis têm de fechar dentro do arredondamento do SIDRA (tolerância
da RN-FNT-02): meia unidade por valor envolvido, arredondada para baixo — até 2 mil reais em "soma dos quatro
setores = VAB total" e até 1 mil reais em "VAB total + impostos = PIB". Fora disso, as sete observações do
município e ano saem da publicação com o motivo no relatório, sem reprovar o lote.

Ano sem algum componente (2022 e 2023 na edição de dezembro de 2025) não é conferido nas identidades e é
publicado com as lacunas explícitas (RN-MOD-10). VAB negativo é publicado como o IBGE publica. A edição nova
prevalece; os anos cujos valores mudaram em relação ao parcial anterior vão para o relatório.

O PIB do Pará e o do Brasil (níveis `estado` e `pais`) são conferidos com a soma de todos os municípios da base TXT, na
mesma tolerância e com o mesmo efeito da conferência municipal. A participação da RI no PIB de cada um (RN-IND-09)
é calculada aqui, sobre os valores já aprovados, como soma sobre soma (RN-MOD-18).
"""

import hashlib
import json
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from observatorio.fontes.pib_ibge import (
    ANO_FINAL_BASE_PER_CAPITA,
    EDICAO_PER_CAPITA,
    FONTE_PER_CAPITA,
    INDICADOR_PIB,
    PARTICIPACOES,
    TERRITORIOS,
    VERSAO_TRATAMENTO,
)
from observatorio.modelo.lote import LotePib, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import RENOMEADOS
from observatorio.modelo.territorios import MUNICIPIOS

SETORES = ("vab_agropecuaria", "vab_industria", "vab_servicos", "vab_administracao_publica")
TOLERANCIA_SETORES = Decimal(2)  # cinco valores arredondados a mil reais: floor(5 × 0,5)
TOLERANCIA_PIB = Decimal(1)  # três valores: floor(3 × 0,5)
TOLERANCIA_PIB_BASE = Decimal("0.5")  # Em mil reais. O TXT conserva três casas e o SIDRA arredonda ao milhar.


def _digest(observacoes: list[Observacao]) -> str:
    """Impressão digital dos valores de um ano, para detectar revisão de uma edição para outra."""
    pontos = sorted(
        (
            o.municipio_id or "",
            str(o.valor),
            o.natureza_valor,
            *([o.categoria_nome] if o.categoria_nome else []),
        )
        for o in observacoes
    )
    return hashlib.sha256(json.dumps(pontos).encode()).hexdigest()[:16]


def resumo_edicao(lote: LotePib) -> dict[str, object]:
    """RN-TMP-02: datas de modificação por ano do SIDRA, SHA-256 dos dois arquivos de dados e versão do tratamento.

    A versão faz a coleta publicar uma vez quando o código passa a tirar mais dos mesmos arquivos.
    """
    return {
        "versao_tratamento": VERSAO_TRATAMENTO,
        "periodos": lote.periodos,
        "arquivo_sha256": lote.sha256,
        "arquivo_per_capita_sha256": lote.sha256_per_capita,
    }


def _identidades(grupo: dict[str, Observacao]) -> str:
    """Motivo da exclusão, ou texto vazio se fecha; município e ano sem algum componente não é conferido."""
    valores = {i: o.valor for i, o in grupo.items()}
    if any(not isinstance(v, Decimal) for v in valores.values()):
        return ""
    numeros = {i: v for i, v in valores.items() if isinstance(v, Decimal)}
    setores = sum((numeros[s] for s in SETORES), Decimal(0)) - numeros["vab_total"]
    if abs(setores) > TOLERANCIA_SETORES:
        return (
            f"soma dos setores difere do VAB total em {setores} mil reais (tolerância {TOLERANCIA_SETORES})"
        )
    pib = numeros["vab_total"] + numeros["pib_impostos_liquidos"] - numeros[INDICADOR_PIB]
    if abs(pib) > TOLERANCIA_PIB:
        return f"VAB total + impostos difere do PIB em {pib} mil reais (tolerância {TOLERANCIA_PIB})"
    return ""


def _conferir_pib_base(
    lote: LotePib, anterior: dict[str, object] | None
) -> tuple[dict[str, object], list[str]]:
    """RN-VPU-07: compara o PIB da base com o SIDRA, com a tolerância de arredondamento da RN-FNT-02."""
    posterior = False
    base_ja_homologada = (
        anterior is not None
        and anterior.get("situacao") == "aprovado"
        and anterior.get("arquivo_per_capita_sha256") == lote.sha256_per_capita
    )
    comparados: set[tuple[str, int]] = set()
    divergentes: list[dict[str, object]] = []
    for ponto in lote.observacoes:
        if ponto.indicador != INDICADOR_PIB or not isinstance(ponto.valor, Decimal):
            continue
        if ponto.ano > ANO_FINAL_BASE_PER_CAPITA:
            posterior = True
        chave = (ponto.municipio_id or ponto.territorio_id or "", ponto.ano)
        valor_base = lote.pib_base_ibge.get(chave)
        if valor_base is None:
            continue
        comparados.add(chave)
        if abs(ponto.valor - valor_base) > TOLERANCIA_PIB_BASE:
            divergentes.append(
                {
                    "municipio_id": ponto.municipio_id,
                    "territorio_id": ponto.territorio_id,
                    "ano": ponto.ano,
                    "pib_base_mil_reais": str(valor_base),
                    "pib_sidra_mil_reais": str(ponto.valor),
                }
            )
    erros = []
    if faltantes := sorted(lote.pib_base_ibge.keys() - comparados):
        erros.append(f"PIB da base {EDICAO_PER_CAPITA}: faltam {len(faltantes)} pares no SIDRA (RN-FNT-02)")
    if divergentes and not (posterior and base_ja_homologada):
        erros.append(
            f"PIB da base {EDICAO_PER_CAPITA} e do SIDRA divergem em "
            f"{len(divergentes)} de {len(comparados)} pares (RN-FNT-02)"
        )
    return {
        "fonte": FONTE_PER_CAPITA,
        "edicao": EDICAO_PER_CAPITA,
        "url": lote.origem_per_capita,
        "observacoes": len(lote.pib_per_capita),
        "pares_comparados": len(comparados),
        "pares_sem_pib_sidra": [{"codigo_ibge": codigo, "ano": ano} for codigo, ano in faltantes],
        "tolerancia_mil_reais": str(TOLERANCIA_PIB_BASE),
        "divergencias": divergentes,
        "edicao_sidra_posterior": posterior,
        "base_ja_homologada": base_ja_homologada,
    }, erros


def _atividades(lote: LotePib) -> tuple[list[Observacao], list[dict[str, object]]]:
    """RN-FNT-02: publica as três atividades distintas do município e ano, ou a ausência; o resto sai com o motivo."""
    grupos: dict[tuple[str, int], list[Observacao]] = defaultdict(list)
    for o in lote.atividades:
        grupos[(o.municipio_id or "", o.ano)].append(o)
    publicaveis: list[Observacao] = []
    excluidos: list[dict[str, object]] = []
    for (municipio, ano), pontos in sorted(grupos.items()):
        if all(o.valor is None for o in pontos) or (len(pontos) == 3 == len({o.categoria for o in pontos})):
            publicaveis.extend(pontos)
        else:
            motivo = "a base não traz três atividades distintas"
            excluidos.append({"municipio_id": municipio, "ano": ano, "motivo": motivo})
    return publicaveis, excluidos


def _participacoes(pib: list[Observacao]) -> list[Observacao]:
    """RN-IND-09, RN-MOD-18: soma do PIB dos 12 ÷ PIB da base no ano, em %, com duas casas.

    Sem o PIB de algum dos 12, ou da base, a participação do ano é `ausente`, com o motivo no aviso (RN-TER-02).
    """
    valores = {(o.municipio_id or o.territorio_id, o.ano): o.valor for o in pib}
    modelos = {o.ano: o for o in pib}
    saida: list[Observacao] = []
    for indicador, base in PARTICIPACOES.items():
        nome = TERRITORIOS[base][0]
        for ano, modelo in sorted(modelos.items()):
            partes = {c: v for c in (*MUNICIPIOS, base) if isinstance(v := valores.get((c, ano)), Decimal)}
            faltam = [n for c, n in (*MUNICIPIOS.items(), (base, nome)) if c not in partes]
            denominador = partes.pop(base, Decimal(0))
            valor = (
                None
                if faltam or not denominador
                else (sum(partes.values(), Decimal(0)) / denominador * 100).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
            )
            saida.append(
                modelo.model_copy(
                    update={
                        "indicador": indicador,
                        "municipio_id": None,
                        "municipio_nome": None,
                        "nivel_territorial": "RI",
                        "territorio_id": None,
                        "territorio_nome": None,
                        "valor": valor,
                        "unidade": "%",
                        "natureza_valor": "ausente" if valor is None else "informado",
                        "fonte": f"{modelo.fonte} (soma dos 12 municípios da RI ÷ {nome})",
                        "aviso": f"Sem o PIB publicado de: {', '.join(faltam)}." if faltam else None,
                    }
                )
            )
    return saida


def _serie(o: Observacao) -> str:
    """Nome da série no resumo por ano: o PIB do Pará e o do Brasil são contados à parte dos municípios."""
    return f"{o.indicador}/{o.nivel_territorial}" if o.territorio_id else o.indicador


def validar(lote: LotePib, anterior: dict[str, object] | None = None) -> Resultado:
    """RN-VPU-06: confere identidades do SIDRA e o PIB da base que acompanha a série per capita."""
    grupos: dict[tuple[str, int], dict[str, Observacao]] = defaultdict(dict)
    territorios: list[Observacao] = []
    for o in lote.observacoes:
        if o.territorio_id:
            territorios.append(o)
        else:
            grupos[(o.municipio_id or "", o.ano)][o.indicador] = o
    publicaveis: list[Observacao] = []
    excluidos: list[dict[str, object]] = []
    conferidos = sem_componentes = 0
    for (municipio, ano), grupo in sorted(grupos.items()):
        motivo = _identidades(grupo)
        if motivo:
            excluidos.append({"municipio_id": municipio, "ano": ano, "motivo": motivo})
            continue
        if all(isinstance(o.valor, Decimal) for o in grupo.values()):
            conferidos += 1
        else:
            sem_componentes += 1
        publicaveis.extend(grupo.values())
    base_per_capita, erros = _conferir_pib_base(lote, anterior)
    atividades, atividades_excluidas = _atividades(lote)
    if not erros:
        publicaveis.extend(territorios)
        publicaveis.extend(_participacoes([o for o in publicaveis if o.indicador == INDICADOR_PIB]))
        publicaveis.extend(lote.pib_per_capita)
        publicaveis.extend(atividades)
    publicaveis = [o.model_copy(update={"estado_validacao": "validado"}) for o in publicaveis]
    por_ano: dict[str, dict[int, list[Observacao]]] = defaultdict(lambda: defaultdict(list))
    for o in publicaveis:
        por_ano[_serie(o)][o.ano].append(o)
    resumo_anos = {
        indicador: {str(ano): _digest(pontos) for ano, pontos in sorted(anos.items())}
        for indicador, anos in sorted(por_ano.items())
    }
    anteriores = anterior.get("resumo_anos") if anterior else None
    if isinstance(anteriores, dict):  # o parcial anterior pode ter o nome antigo de um indicador
        anteriores = {RENOMEADOS.get(i, i): anos for i, anos in anteriores.items()}
    alterados = sorted(
        f"{indicador}:{ano}"
        for indicador, anos in resumo_anos.items()
        for ano, digest in anos.items()
        if isinstance(anteriores, dict)
        and isinstance(anteriores.get(indicador), dict)
        and anteriores[indicador].get(ano) not in (None, digest)
    )
    naturezas: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for o in publicaveis:
        naturezas[o.indicador][o.natureza_valor] += 1
    if not any(o.indicador == INDICADOR_PIB and o.municipio_id and o.valor is not None for o in publicaveis):
        erros.append("Nenhum PIB municipal publicável (RN-VPU-06)")
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros else "aprovado",
        "fonte": "IBGE SIDRA, agregado 5938 (PIB dos Municípios)",
        "referencia_externa": None,
        "homologacao": "Fonte oficial única, sem referência externa; conferências internas (exceção de "
        "RN-VPU-07 de 27/11/2026)",
        "arquivo_url": lote.origem,
        **resumo_edicao(lote),
        "coletado_em": lote.coletado_em,
        "filtros": lote.filtros,
        "linhas_lidas": len(lote.observacoes) + len(lote.pib_per_capita) + len(lote.atividades),
        "linhas_publicaveis": len(publicaveis),
        "base_per_capita": base_per_capita,
        "conferencia": {
            "municipio_ano_com_identidades_fechadas": conferidos,
            "municipio_ano_sem_todos_os_componentes": sem_componentes,
            "municipio_ano_excluidos": len(excluidos),
        },
        "naturezas": {i: dict(sorted(n.items())) for i, n in sorted(naturezas.items())},
        "negativos": sorted(
            f"{o.indicador}:{o.municipio_id}:{o.ano}"
            for o in publicaveis
            if isinstance(o.valor, Decimal) and o.valor < 0
        ),
        "excluidos": excluidos,
        "atividades_excluidas": atividades_excluidas,
        "anos_alterados": alterados,
        "resumo_anos": resumo_anos,
        "tolerancia": {"setores_vab": str(TOLERANCIA_SETORES), "vab_impostos_pib": str(TOLERANCIA_PIB)},
        "erros": erros,
    }
    return Resultado(
        aprovado=not erros,
        observacoes=tuple(publicaveis),
        erros=tuple(erros),
        relatorio=relatorio,
    )
