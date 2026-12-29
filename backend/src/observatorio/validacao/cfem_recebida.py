"""Conferência da CFEM recebida e relatório do lote (RN-VPU-07 em três modos, RN-CFE-12, RN-VPU-02/06).

- `produtor`, modo trava (RN-VPU-07, RN-CFE-12): cada município e mês confere com zero centavos com a página da
  ANM por município e mês do Pará (`distribuicao_cfem_muni.aspx`). O que não confere, ou não tem célula na
  página, fica fora da publicação com o motivo no relatório, sem reprovar o lote. O total nacional do tipo
  `Produtor` de cada ano fechado com referência municipal é comparado com a página nacional
  (`distribuicao_cfem.aspx`): diferença acima de 1% reprova o lote. 2025 fica fora desse controle, porque o
  seu total é incompleto (RN-CFE-08).
- `afetado`, modo sem referência (RN-VPU-07, exceção de 20/12/2026): publicado com `conferencia` = "sem
  referência"; o relatório registra que a categoria não teve referência externa.

O calendário (ano aberto, critério de volume) e a checagem "a série não encolheu" são os da arrecadação
(`validacao.cfem`), com os registros contados sem as linhas zeradas (RN-CFE-07, exceção de 19/12/2026).
"""

from datetime import date
from decimal import Decimal

from observatorio.modelo.lote import Lote, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.modelo.totais_anuais import AVISO_INCOMPLETO
from observatorio.validacao.cfem import Referencia, ReferenciaNacional, calendario, serie_encolheu

__all__ = ["ANOS_FORA_DO_CONTROLE", "SEM_REFERENCIA", "validar"]

SEM_REFERENCIA = "sem referência"
ANOS_FORA_DO_CONTROLE = {2025: "total incompleto, sem julho de 2025 (RN-CFE-08)"}
"""RN-CFE-08: o total anual de 2025 não entra nos controles de escala (RN-CFE-12)."""
LIMITE_NACIONAL = Decimal("0.01")


def _controle_nacional(
    lote: Lote,
    anos_com_referencia: set[int],
    referencias_nacionais: list[ReferenciaNacional],
    hoje: date,
    anos_abertos_anm: frozenset[int],
    julho_ausente: bool,
) -> tuple[list[dict[str, object]], list[str], dict[str, str]]:
    """RN-CFE-12: o total nacional do tipo `Produtor` em cada ano fechado com referência municipal."""
    controle: list[dict[str, object]] = []
    erros: list[str] = []
    fora: dict[str, str] = {}
    por_ano: dict[int, ReferenciaNacional] = {}
    for referencia in referencias_nacionais:
        if referencia.ano in por_ano:
            erros.append(f"Referência nacional duplicada: {referencia.ano} (RN-CFE-12)")
            continue
        por_ano[referencia.ano] = referencia
    for ano in sorted(a for a in anos_com_referencia if a < hoje.year):
        if ano in anos_abertos_anm:
            fora[str(ano)] = "ano ainda aberto na tabela da ANM (RN-CFE-06/12)"
            continue
        if ano in ANOS_FORA_DO_CONTROLE and julho_ausente:
            fora[str(ano)] = ANOS_FORA_DO_CONTROLE[ano]
            continue
        oficial = por_ano.get(ano)
        calculado = lote.totais_produtor.get(str(ano))
        if oficial is None or calculado is None:
            erros.append(f"Sem total nacional da distribuição para {ano} (RN-CFE-12)")
            continue
        diferenca = Decimal(calculado) - oficial.valor
        percentual = abs(diferenca) / oficial.valor
        controle.append(
            {
                "ano": ano,
                "calculado": calculado,
                "referencia": str(oficial.valor),
                "diferenca": str(diferenca),
                "percentual": str(percentual),
                "documento": oficial.model_dump(mode="json"),
            }
        )
        if percentual > LIMITE_NACIONAL:
            erros.append(f"Total nacional da distribuição diverge mais de 1% em {ano} (RN-CFE-12)")
    return controle, erros, fora


def validar(
    lote: Lote,
    referencias: list[Referencia],
    anterior: dict[str, object] | None = None,
    referencias_nacionais: list[ReferenciaNacional] | None = None,
    hoje: date | None = None,
    *,
    anos_abertos_anm: frozenset[int] = frozenset(),
) -> Resultado:
    """RN-VPU-07 (modos trava e sem referência), RN-CFE-06/07/12, RN-VPU-02/06: o que publicar e o relatório.

    `referencias` são as células da página da ANM por município e mês (só do tipo `Produtor`). Um ano com
    captura da página e sem célula para um município e mês cujo valor é zero confere como zero real (célula vazia
    é a ausência de repasse); com valor diferente de zero, fica fora. Um ano sem captura fica todo fora
    ("sem referência").
    """
    hoje = hoje or date.today()
    erros: list[str] = []
    por_chave = {(o.municipio_id, o.ano, o.mes, o.categoria): o for o in lote.observacoes}
    if len(por_chave) != len(lote.observacoes):
        erros.append("Observações agregadas duplicadas")
    if not referencias:
        erros.append("Sem publicação oficial independente para conferir a categoria produtor (RN-VPU-07)")
    refs: dict[tuple[str, int, int], Referencia] = {}
    for referencia in referencias:
        chave_ref = (referencia.municipio_id, referencia.ano, referencia.mes)
        if chave_ref in refs:
            erros.append(f"Referência duplicada: {chave_ref}")
            continue
        refs[chave_ref] = referencia
    anos_com_referencia = {r.ano for r in refs.values()}
    anos = sorted({o.ano for o in lote.observacoes})
    meses = calendario(lote.registros_mensais, anos)
    julho_ausente = {m for m in range(1, 13) if lote.registros_mensais.get(f"2025:{m}")} == (
        set(range(1, 13)) - {7}
    )
    aprovadas: list[Observacao] = []
    fora: list[dict[str, object]] = []
    comparacoes: list[dict[str, object]] = []
    aguardando_volume: list[str] = []
    conferidos_zero: list[str] = []
    for chave, item in sorted(por_chave.items(), key=lambda par: str(par[0])):
        codigo, ano, mes, categoria = chave
        if codigo is None or mes is None or item.valor is None:
            erros.append(f"Observação sem município, mês ou valor: {chave}")
            continue
        rotulo = f"{codigo}:{ano}:{mes}:{categoria}"
        if not meses.volume_suficiente(ano, mes):
            aguardando_volume.append(rotulo)
            continue
        aberto = ano in anos_abertos_anm or (meses.ano_aberto and ano == meses.ultimo_ano)
        estado = "provisório" if aberto else "validado"
        if ano == 2025 and julho_ausente:
            item = item.model_copy(update={"aviso": AVISO_INCOMPLETO})
        if categoria != "produtor":  # afetado: modo sem referência (RN-VPU-07, 20/12/2026)
            aprovadas.append(
                item.model_copy(update={"estado_validacao": estado, "conferencia": SEM_REFERENCIA})
            )
            continue
        ref = refs.get((codigo, ano, mes))
        valor = Decimal(str(item.valor))
        if ref is None:
            if ano in anos_com_referencia and item.natureza_valor == "zero real":
                conferidos_zero.append(rotulo)
                aprovadas.append(item.model_copy(update={"estado_validacao": estado}))
            else:
                motivo = (
                    "sem célula na página da ANM para o município e mês"
                    if ano in anos_com_referencia
                    else "sem referência: ano sem captura da página da ANM"
                )
                fora.append({"chave": rotulo, "motivo": motivo, "calculado": str(valor)})
            continue
        diferenca = valor - ref.valor
        comparacoes.append(
            {
                "municipio_id": codigo,
                "ano": ano,
                "mes": mes,
                "calculado": str(valor),
                "referencia": str(ref.valor),
                "diferenca": str(diferenca),
                "sha256": ref.sha256,
            }
        )
        if diferenca != 0:
            fora.append(
                {
                    "chave": rotulo,
                    "motivo": f"diverge da página da ANM em {diferenca} BRL (RN-CFE-12, zero centavos)",
                    "calculado": str(valor),
                    "referencia": str(ref.valor),
                }
            )
        else:
            aprovadas.append(item.model_copy(update={"estado_validacao": estado}))
    referencias_sem_observacao = sorted(
        f"{c}:{a}:{m}" for (c, a, m) in refs if (c, a, m, "produtor") not in por_chave
    )
    controle, erros_nacionais, fora_do_controle = _controle_nacional(
        lote, anos_com_referencia, referencias_nacionais or [], hoje, anos_abertos_anm, julho_ausente
    )
    erros.extend(erros_nacionais)
    erros.extend(serie_encolheu(anterior, lote.totais_nacionais, lote.registros_municipais, hoje))
    publicadas = {categoria: 0 for categoria in ("produtor", "afetado")}
    for observacao in aprovadas:
        publicadas[str(observacao.categoria)] = publicadas.get(str(observacao.categoria), 0) + 1
    motivos: dict[str, int] = {}
    for item_fora in fora:
        motivo = str(item_fora["motivo"])
        tipo = "divergente" if motivo.startswith("diverge") else motivo
        motivos[tipo] = motivos.get(tipo, 0) + 1
    valores = [o.valor for o in lote.observacoes if o.valor is not None]
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros or not aprovadas else "aprovado",
        "indicadores": ["cfem_recebida"],
        "sha256_bruto": lote.sha256,
        "origem": lote.origem,
        "coletado_em": lote.coletado_em,
        "filtros": lote.filtros,
        "linhas_lidas": lote.linhas_lidas,
        "linhas_recorte": lote.linhas_recorte,
        "linhas_zeradas": lote.linhas_zeradas,
        "duplicatas": lote.duplicatas,
        "repeticoes_entre_remessas": lote.repeticoes_entre_remessas,
        "modos_conferencia": {
            "produtor": (
                "trava: cada município e mês confere com zero centavos com a página da ANM por município e mês "
                "(distribuicao_cfem_muni.aspx); o que não confere fica fora (RN-VPU-07, RN-CFE-12)"
            ),
            "afetado": (
                "sem referência: a página da ANM não traz o afetamento; publicado só com as conferências "
                "internas do lote, sem referência externa (RN-VPU-07, exceção de 20/12/2026)"
            ),
        },
        "municipios_presentes": sorted({o.municipio_id for o in lote.observacoes if o.municipio_id}),
        "anos": anos,
        "faixa_valores": {
            "minimo": str(min(valores)) if valores else None,
            "maximo": str(max(valores)) if valores else None,
        },
        "meses_nacionais_ausentes": meses.meses_ausentes,
        "ausencias_municipais_produtor": [
            f"{c}:{a}:{m}"
            for a in anos
            for m in range(1, 13)
            if m not in meses.meses_ausentes.get(str(a), []) and lote.registros_mensais.get(f"{a}:{m}")
            for c in MUNICIPIOS
            if (c, a, m, "produtor") not in por_chave
        ],
        "causa_ausencias": "não confirmada; ausência não equivale a zero (RN-CFE-07)",
        "totais_nacionais": lote.totais_nacionais,
        "totais_produtor": lote.totais_produtor,
        "registros_municipais": lote.registros_municipais,
        "anos_com_referencia": sorted(anos_com_referencia),
        "conferidos": sum(Decimal(str(c["diferenca"])) == 0 for c in comparacoes),
        "conferidos_como_zero": conferidos_zero,
        "reconciliacao": comparacoes,
        "fora_da_publicacao": fora,
        "fora_por_motivo": motivos,
        "referencias_sem_observacao": referencias_sem_observacao,
        "controle_nacional": controle,
        "fora_do_controle_nacional": fora_do_controle,
        "publicadas": publicadas,
        "erros": erros,
        "ano_aberto": max(
            (a for a in anos if a in anos_abertos_anm or (meses.ano_aberto and a == meses.ultimo_ano)),
            default=None,
        ),
        "provisorias": sum(o.estado_validacao == "provisório" for o in aprovadas),
        "aguardando_volume": aguardando_volume,
    }
    aprovado = not erros and bool(aprovadas)
    return Resultado(aprovado, tuple(aprovadas) if aprovado else (), tuple(erros), relatorio)
