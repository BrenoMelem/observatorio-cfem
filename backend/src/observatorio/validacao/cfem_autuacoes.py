"""Autuações da CFEM: eventos, série anual e médias por município (RN-CFE-13 a RN-CFE-18, RN-CFE-27).

Decisões de 25/12/2026 (D5 do plano das páginas da CFEM), como na `obcefem_api`: o ano é o do processo de cobrança e
não há conferência externa, então tudo sai com `conferencia` = `sem referência` (RN-VPU-07). Ano ou município sem
autuação fica ausente, não zero (RN-MOD-10). A série pode encolher (RN-CFE-15).

- `cfem_autuacao`: uma observação por autuação da RI, ao centavo.
- `cfem_autuada`: a soma do ano por município e na RI, arredondada só no fim (RN-CFE-11).
- `cfem_autuada_media`: a média do ano por município da RI, do Pará e do Brasil, nas quatro variantes da RN-CFE-27.

O que reprova o lote: linha idêntica (RN-VPU-11), autuação da RI repetida ou edição sem autuações válidas.
"""

from collections import Counter
from decimal import ROUND_HALF_UP, Decimal

from observatorio.fontes.anm_autuacao import AVISO, INDICADOR_EVENTO, VERSAO
from observatorio.modelo.lote import LoteAutuacoes, Resultado
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.validacao.cfem_estimada import TERRITORIOS
from observatorio.validacao.cfem_medias import CATEGORIAS, denominador

INDICADOR = "cfem_autuada"
INDICADOR_MEDIA = "cfem_autuada_media"
INDICADORES = (INDICADOR_EVENTO, INDICADOR, INDICADOR_MEDIA)


def _anual(lote: LoteAutuacoes, indicador: str, nivel: str, ano: int, valor: Decimal) -> dict[str, object]:
    """Os campos comuns da série anual e das médias (RN-MOD-03)."""
    arredondado = valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "indicador": indicador,
        "municipio_id": None,
        "municipio_nome": None,
        "nivel_territorial": nivel,
        "ano": ano,
        "mes": None,
        "valor": arredondado,
        "unidade": "BRL nominal",
        "natureza_valor": natureza_calculada(valor, arredondado),
        "estado_validacao": _estado(lote, ano),
        "fonte": "Calculado pelo observatório a partir de ANM, CFEM_Autuacao.csv",
        "edicao_fonte": lote.sha256,
        "atualizado_em": lote.coletado_em,
        "versao_tratamento": VERSAO,
        "conferencia": "sem referência",
        "aviso": AVISO,
    }


def _estado(lote: LoteAutuacoes, ano: int) -> str:
    """RN-CFE-06: o ano da coleta ainda recebe autuações e sai como provisório."""
    return "provisório" if ano == int(lote.coletado_em[:4]) else "validado"


def validar(lote: LoteAutuacoes) -> Resultado:
    """RN-VPU-06, RN-VPU-11: confere o lote, monta a série e as médias e relata."""
    erros = [f"Linha idêntica no arquivo, processo {p} (RN-VPU-11)" for p in lote.repetidas]
    chaves = Counter((o.processo_cobranca, o.numero_auto) for o in lote.eventos)
    erros += [f"Autuação repetida na RI: processo {p}, auto {a}" for (p, a), n in chaves.items() if n > 1]
    if not lote.eventos and not lote.acumulados:
        erros.append("Edição sem autuações válidas para verificar a retirada das anteriores (RN-CFE-15)")
    observacoes = [o.model_copy(update={"estado_validacao": _estado(lote, o.ano)}) for o in lote.eventos]
    for (codigo, ano), soma in sorted(lote.somas.items()):
        da_ri = codigo == "RI"
        campos = _anual(lote, INDICADOR, "RI" if da_ri else "município", ano, soma)
        if not da_ri:
            campos |= {"municipio_id": codigo, "municipio_nome": MUNICIPIOS[codigo]}
        observacoes.append(Observacao.model_validate(campos))
    for acumulado in lote.acumulados:
        territorio = acumulado.territorio_id
        for categoria, (nome, sem_foco) in CATEGORIAS.items():
            if sem_foco != acumulado.sem_foco:
                continue
            municipios = denominador(categoria, acumulado)
            nivel, territorio_nome = ("RI", None) if territorio == "RI" else TERRITORIOS[territorio]
            campos = _anual(lote, INDICADOR_MEDIA, nivel, acumulado.ano, acumulado.total / municipios)
            campos |= {
                "categoria": categoria,
                "categoria_nome": nome,
                "municipios_na_media": municipios,
                "territorio_id": None if territorio == "RI" else territorio,
                "territorio_nome": territorio_nome,
            }
            observacoes.append(Observacao.model_validate(campos))
    presentes = {o.municipio_id for o in lote.eventos}
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros else "aprovado",
        "sha256_bruto": lote.sha256,
        "origem": lote.origem,
        "coletado_em": lote.coletado_em,
        "filtros": {"UF": "PA", "municipios": list(MUNICIPIOS), "ano": "ano do processo de cobrança"},
        "linhas_lidas": lote.linhas_lidas,
        "autuacoes_na_ri": len(lote.eventos),
        "valor_na_ri": str(sum((v for (c, _), v in lote.somas.items() if c == "RI"), Decimal(0))),
        "sem_ano_de_publicacao": sum(o.ano_publicacao is None for o in lote.eventos),
        "municipios_sem_autuacao": [n for c, n in MUNICIPIOS.items() if c not in presentes],
        "processos_sem_ano_valido": list(lote.fora_sem_ano),
        "processos_sem_ano_valido_na_ri": list(lote.fora_sem_ano_ri),
        "municipios_do_para_no_arquivo": list(lote.municipios_pa),
        "publicadas": dict(Counter(o.indicador for o in observacoes)),
        "provisorias": sum(o.estado_validacao == "provisório" for o in observacoes),
        "erros": erros,
    }
    return Resultado(not erros, () if erros else tuple(observacoes), tuple(erros), relatorio)
