"""Estimativa da repartição legal da CFEM arrecadada (RN-CFE-25, RN-CFE-26), derivada do lote aprovado.

Dois indicadores, com as mesmas categorias, o mesmo recorte e a mesma conferência da base:

- `cfem_estimada`: a repartição da lei vigente no ano de referência da arrecadação (RN-CFE-25): até 2017, a da
  Lei 8.001/1990 com a redação da Lei 9.993/2000, também em agosto a dezembro de 2017 (exceção 1); desde 2018, a
  da Lei 13.540/2017, com os 15% dos afetados em todos os anos (exceção 2, com a ressalva no `aviso`).
- `cfem_estimada_regra_atual`: a simulação da exceção de 23/12/2026 de RN-CFE-26, com a repartição da
  Lei 13.540/2017 em todos os anos.

Por município da RI e mês, sai de cada mês da CFEM arrecadada aprovado na validação, com o mesmo estado de
validação (provisório no ano aberto, RN-CFE-06). Os totais anuais do Pará (nível `estado`, território 15) e do
Brasil (nível `pais`, território 1) saem da soma do arquivo nacional, só em ano fechado, com a base conferida
com a tabela da ANM por estado no limite de 1% (RN-CFE-12): no Brasil em modo trava, no Pará em modo
informativo, com o resultado no campo `conferencia` (RN-VPU-07). É série derivada simples (RN-IND-05) e nunca
se soma à CFEM recebida.

Arredondamento: cada parcela é o valor-base vezes o percentual, em `Decimal` exato, arredondado ao centavo só no
fim, para cima a partir da metade (RN-CFE-11). As parcelas são arredondadas uma a uma, por isso a soma dos
destinos pode diferir da base, e a soma das parcelas da União, da cota da União, em até 2 centavos; o relatório
conta essas diferenças. Nenhuma parcela é ajustada para fechar a soma.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, ConfigDict, Field

from observatorio.modelo.lote import Lote, Resultado
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.validacao.cfem import ReferenciaNacional, calendario

INDICADOR = "cfem_estimada"
INDICADOR_REGRA_ATUAL = "cfem_estimada_regra_atual"
INDICADORES = (INDICADOR, INDICADOR_REGRA_ATUAL)
ANO_LEI_13540 = 2018
"""RN-CFE-25, exceção 1 (12/11/2026): 2017 inteiro fica na repartição antiga, como na `obcefem_api`."""
LIMITE_CONTROLE = Decimal("0.01")
"""RN-CFE-12: diferença aceita entre a base calculada e a tabela da ANM por estado."""
CENTAVO = Decimal("0.01")
VERSAO = "1.0.0"

LEI_ANTIGA = "Lei 8.001/1990, art. 2º, § 2º, com a redação da Lei 9.993/2000"
LEI_ATUAL = "Lei 8.001/1990, art. 2º, § 2º, com a redação da Lei 13.540/2017"
ROTULO = "estimativa pela lei, calculada pelo observatório a partir da CFEM arrecadada"
ROTULO_SIMULACAO = "simulação: a regra atual (Lei 13.540/2017) aplicada também aos anos anteriores a 2018"
BASE = "ANM, CFEM_Arrecadacao.csv"
AVISO_AFETADOS = (
    "Ressalva (RN-CFE-25, exceção 2): a estimativa atribui os 15% aos municípios afetados em todos os anos desde "
    "2018, mas, na inexistência das hipóteses do inciso VII, a lei dá outro destino à parcela: pela redação da "
    "Lei 13.540/2017, o Estado onde ocorre a produção; pela da Lei 14.514/2022, um decreto a distribui aos "
    "municípios limítrofes aos produtores ou ao Estado onde ocorre a produção. No arquivo de distribuição da ANM, "
    "a modalidade Afetado só aparece a partir de julho de 2019."
)
AVISO_AFETADOS_ANTES_2018 = (
    " Antes de 2018 não havia cota para municípios afetados: o valor só existe na simulação."
)
AVISO_ARREDONDADO = "Parcela menor que meio centavo, arredondada a zero (RN-CFE-11)."
TERRITORIOS = {"15": ("estado", "Pará"), "1": ("pais", "Brasil")}


@dataclass(frozen=True)
class Regra:
    """Uma repartição legal: a lei citada no campo `fonte` e (categoria, nome, fração do total) por destino.

    Os destinos (`municipio`, `estado`, `afetados`, `uniao`) somam 1; as parcelas da União (`uniao.*`) somam a
    fração da União (RN-CFE-25).
    """

    lei: str
    parcelas: tuple[tuple[str, str, Decimal], ...]


REGRA_ATE_2017 = Regra(
    LEI_ANTIGA,
    (
        ("municipio", "Município produtor", Decimal("0.65")),
        ("estado", "Estado", Decimal("0.23")),
        ("uniao", "União", Decimal("0.12")),
        ("uniao.dnpm", "União: DNPM", Decimal("0.098")),
        ("uniao.fndct", "União: FNDCT", Decimal("0.02")),
        ("uniao.ibama", "União: Ibama", Decimal("0.002")),
    ),
)
REGRA_DESDE_2018 = Regra(
    LEI_ATUAL,
    (
        ("municipio", "Município produtor", Decimal("0.60")),
        ("estado", "Estado", Decimal("0.15")),
        ("afetados", "Municípios afetados", Decimal("0.15")),
        ("uniao", "União", Decimal("0.10")),
        ("uniao.anm", "União: ANM", Decimal("0.07")),
        ("uniao.fndct", "União: FNDCT", Decimal("0.01")),
        ("uniao.cetem", "União: CETEM", Decimal("0.018")),
        ("uniao.ibama", "União: Ibama", Decimal("0.002")),
    ),
)
DESTINOS = ("municipio", "estado", "afetados", "uniao")
NOME_MUNICIPIOS_NOS_TOTAIS = "Municípios produtores"
"""Nos totais do Pará e do Brasil a cota municipal soma todos os municípios (decisão do mantenedor, 23/12/2026)."""


class ReferenciaEstadual(BaseModel):
    """Total anual de uma UF na tabela da ANM por estado (`arrecadacao_cfem_ano.aspx`), para a conferência
    informativa da base do Pará (RN-CFE-26, exceção de 20/12/2026; RN-VPU-07)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    uf: str = Field(pattern=r"^[A-Z]{2}$")
    ano: int = Field(ge=2003, le=2100)
    valor: Decimal = Field(gt=0, allow_inf_nan=False, decimal_places=2)
    documento: str = Field(min_length=1)
    url: str = Field(pattern=r"^https://sistemas\.anm\.gov\.br/")
    consultado_em: date
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


def regra(ano: int, indicador: str = INDICADOR) -> Regra:
    """RN-CFE-25 (com a exceção 1) e RN-CFE-26 (simulação de 23/12/2026): a repartição aplicada ao ano."""
    if indicador == INDICADOR_REGRA_ATUAL or ano >= ANO_LEI_13540:
        return REGRA_DESDE_2018
    return REGRA_ATE_2017


def parcela(base: Decimal, fracao: Decimal) -> Decimal:
    """RN-CFE-11: base × percentual em `Decimal` exato, arredondado ao centavo só no fim, metade para cima."""
    return (base * fracao).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def fonte(indicador: str, ano: int) -> str:
    """RN-CFE-26: a lei do ano (a Lei 13.540/2017 em todos os anos na simulação) e o rótulo da série."""
    if indicador == INDICADOR_REGRA_ATUAL:
        return f"{LEI_ATUAL} ({ROTULO_SIMULACAO}, calculada pelo observatório a partir da CFEM arrecadada, {BASE})"
    return f"{regra(ano).lei} ({ROTULO}, {BASE})"


def _aviso(indicador: str, ano: int, categoria: str, valor: Decimal, base: Decimal) -> str | None:
    partes: list[str] = []
    if categoria == "afetados":
        partes.append(AVISO_AFETADOS)
        if ano < ANO_LEI_13540:
            partes.append(AVISO_AFETADOS_ANTES_2018.strip())
    if valor == 0 and base != 0:
        partes.append(AVISO_ARREDONDADO)
    return " ".join(partes) or None


def repartir(
    indicador: str, base: Observacao, ano: int, valor_base: Decimal, **territorio: object
) -> list[Observacao]:
    """RN-CFE-25 e RN-CFE-26: uma observação por destino e por parcela da União, a partir de `base`.

    `base` empresta o período, o estado de validação, a edição da fonte e a data; `territorio` sobrepõe o nível
    territorial e o território (totais do Pará e do Brasil), onde a cota municipal se chama "Municípios produtores".
    """
    saida: list[Observacao] = []
    for categoria, nome, fracao in regra(ano, indicador).parcelas:
        if categoria == "municipio" and territorio.get("territorio_id") is not None:
            nome = NOME_MUNICIPIOS_NOS_TOTAIS
        valor_exato = valor_base * fracao
        valor = parcela(valor_base, fracao)
        saida.append(
            Observacao.model_validate(
                base.model_dump()
                | {
                    "indicador": indicador,
                    "valor": valor,
                    "unidade": "BRL nominal",
                    "natureza_valor": natureza_calculada(valor_exato, valor),
                    "fonte": fonte(indicador, ano),
                    "versao_tratamento": VERSAO,
                    "categoria": categoria,
                    "categoria_nome": nome,
                    "aviso": _aviso(indicador, ano, categoria, valor, valor_base),
                    **territorio,
                }
            )
        )
    return saida


def _residuos(partes: list[Observacao], base: Decimal) -> tuple[Decimal, Decimal]:
    """Diferença (base − soma dos destinos) e (cota da União − soma das parcelas da União)."""
    valores = {o.categoria: Decimal(str(o.valor)) for o in partes}
    destinos = sum((valores.get(c, Decimal(0)) for c in DESTINOS), Decimal(0))
    uniao = sum((v for c, v in valores.items() if c and c.startswith("uniao.")), Decimal(0))
    return base - destinos, valores["uniao"] - uniao


@dataclass(frozen=True)
class Estimativa:
    """As observações dos dois indicadores e a seção `cfem_estimada` do relatório de qualidade (RN-VPU-06)."""

    observacoes: tuple[Observacao, ...]
    relatorio: dict[str, object]


def estimar(
    aprovadas: Sequence[Observacao],
    lote: Lote,
    referencias_nacionais: Sequence[ReferenciaNacional],
    referencias_estaduais: Sequence[ReferenciaEstadual],
) -> Estimativa:
    """RN-CFE-25, RN-CFE-26, RN-CFE-12, RN-VPU-07: estimativa municipal mensal e totais do Pará e do Brasil.

    `aprovadas`: as observações da CFEM arrecadada aprovadas na validação (as municipais herdam o estado de
    validação delas). Os totais vêm de `lote.totais_nacionais` e `lote.totais_por_uf`, só em ano fechado: sem mês
    ausente no arquivo nacional e fora do ano aberto (RN-CFE-06). Brasil: trava; ano sem referência ou com base
    diferente da tabela da ANM em mais de 1% fica fora, com o motivo no relatório. Pará: informativa; tudo é
    publicado, com `conferencia` = `conferido`, `divergente` ou `sem referência`.
    """
    observacoes: list[Observacao] = []
    residuos: dict[str, Counter[str]] = {i: Counter() for i in INDICADORES}
    maximo = {i: Decimal(0) for i in INDICADORES}
    zeradas: Counter[str] = Counter()
    for item in aprovadas:
        if (
            item.indicador != "cfem_arrecadada"
            or item.valor is None
            or item.municipio_id is None
            or item.mes is None
        ):
            continue
        valor_base = lote.totais_municipais_exatos.get(
            (item.municipio_id, item.ano, item.mes), Decimal(str(item.valor))
        )
        for indicador in INDICADORES:
            partes = repartir(indicador, item, item.ano, valor_base)
            observacoes.extend(partes)
            zeradas[indicador] += sum(o.valor == 0 and valor_base != 0 for o in partes)
            destinos, uniao = _residuos(partes, valor_base.quantize(CENTAVO, rounding=ROUND_HALF_UP))
            residuos[indicador]["destinos"] += destinos != 0
            residuos[indicador]["uniao"] += uniao != 0
            maximo[indicador] = max(maximo[indicador], abs(destinos), abs(uniao))
    municipais = len(observacoes)

    anos = sorted(int(a) for a in lote.totais_nacionais)
    meses = calendario(lote.registros_mensais, anos)
    nacionais = {r.ano: r for r in referencias_nacionais}
    estaduais = {r.ano: r for r in referencias_estaduais if r.uf == "PA"}
    totais: list[dict[str, object]] = []
    fora: list[str] = []
    nao_fechados: dict[str, str] = {}
    modelo = next((o for o in aprovadas if o.indicador == "cfem_arrecadada"), None)
    for ano in anos:
        if meses.meses_ausentes.get(str(ano)):
            nao_fechados[str(ano)] = f"meses ausentes no arquivo nacional: {meses.meses_ausentes[str(ano)]}"
            continue
        if ano == meses.ultimo_ano and meses.ano_aberto:
            nao_fechados[str(ano)] = "ano aberto (RN-CFE-06): sem total anual"
            continue
        if modelo is None:
            break
        base_ano = modelo.model_copy(
            update={
                "municipio_id": None,
                "municipio_nome": None,
                "ano": ano,
                "mes": None,
                "estado_validacao": "validado",
                "edicao_fonte": lote.sha256,
                "atualizado_em": lote.coletado_em,
            }
        )
        brasil = lote.totais_nacionais[str(ano)]
        conferencia_br = conferir_base(Decimal(brasil), nacionais.get(ano))
        totais.append({"ano": ano, "territorio_id": "1", "modo": "trava", **conferencia_br})
        if conferencia_br["conferencia"] != "conferido":
            fora.append(f"Brasil {ano}: {conferencia_br['motivo']} (modo trava, RN-CFE-12)")
        else:
            exato = lote.totais_nacionais_exatos.get(str(ano), Decimal(brasil))
            observacoes.extend(_total(base_ano, ano, exato, "1", None))
        chave_para = f"PA:{ano}"
        para = lote.totais_por_uf.get(chave_para)
        if para is None:
            fora.append(f"Pará {ano}: sem linha do Pará no arquivo nacional")
            continue
        conferencia_pa = conferir_base(Decimal(para), estaduais.get(ano))
        totais.append({"ano": ano, "territorio_id": "15", "modo": "informativa", **conferencia_pa})
        exato = lote.totais_por_uf_exatos.get(chave_para, Decimal(para))
        observacoes.extend(_total(base_ano, ano, exato, "15", str(conferencia_pa["conferencia"])))

    contagem = Counter(o.indicador for o in observacoes)
    relatorio: dict[str, object] = {
        "indicadores": list(INDICADORES),
        "regras": {
            "ate_2017": _descrever(REGRA_ATE_2017),
            "desde_2018": _descrever(REGRA_DESDE_2018),
            "simulacao": f"{INDICADOR_REGRA_ATUAL}: a repartição desde 2018 em todos os anos ({ROTULO_SIMULACAO})",
        },
        "arredondamento": (
            "Cada parcela = base × percentual em decimal exato, arredondada ao centavo, metade para cima "
            "(RN-CFE-11); parcelas arredondadas uma a uma, sem ajuste para fechar a soma."
        ),
        "observacoes": dict(sorted(contagem.items())),
        "observacoes_municipais": municipais,
        "provisorias": dict(
            sorted(Counter(o.indicador for o in observacoes if o.estado_validacao == "provisório").items())
        ),
        "residuos": {
            indicador: {
                "meses_soma_destinos_diferente_da_base": residuos[indicador]["destinos"],
                "meses_soma_uniao_diferente_da_cota": residuos[indicador]["uniao"],
                "maior_diferenca": str(maximo[indicador]),
            }
            for indicador in INDICADORES
        },
        "parcelas_arredondadas_a_zero": dict(sorted(zeradas.items())),
        "totais": totais,
        "anos_sem_total": nao_fechados,
        "fora_da_publicacao": fora,
        "conferencia_para": dict(
            sorted(Counter(str(t["conferencia"]) for t in totais if t["territorio_id"] == "15").items())
        ),
    }
    return Estimativa(tuple(observacoes), relatorio)


def _total(
    base: Observacao, ano: int, valor: Decimal, territorio_id: str, conferencia: str | None
) -> list[Observacao]:
    nivel, nome = TERRITORIOS[territorio_id]
    return [
        o
        for indicador in INDICADORES
        for o in repartir(
            indicador,
            base,
            ano,
            valor,
            nivel_territorial=nivel,
            territorio_id=territorio_id,
            territorio_nome=nome,
            conferencia=conferencia,
        )
    ]


def conferir_base(
    calculado: Decimal, referencia: ReferenciaNacional | ReferenciaEstadual | None
) -> dict[str, object]:
    """RN-CFE-12: base calculada × tabela da ANM, com limite de 1% do total publicado."""
    if referencia is None:
        return {
            "base": str(calculado),
            "conferencia": "sem referência",
            "motivo": "sem a tabela da ANM por estado capturada para o ano",
        }
    diferenca = calculado - referencia.valor
    percentual = abs(diferenca) / referencia.valor
    dentro = percentual <= LIMITE_CONTROLE
    return {
        "base": str(calculado),
        "referencia": str(referencia.valor),
        "diferenca": str(diferenca),
        "percentual": str(percentual.quantize(Decimal("0.000001"))),
        "conferencia": "conferido" if dentro else "divergente",
        "motivo": "base dentro de 1% da tabela da ANM"
        if dentro
        else "base difere mais de 1% da tabela da ANM",
        "documento": referencia.model_dump(mode="json"),
    }


def _descrever(regra_: Regra) -> dict[str, str]:
    return {"lei": regra_.lei, **{c: f"{f * 100}%" for c, _, f in regra_.parcelas}}


def acrescentar(
    resultado: Resultado,
    lote: Lote,
    referencias_nacionais: Sequence[ReferenciaNacional],
    referencias_estaduais: Sequence[ReferenciaEstadual],
) -> Resultado:
    """RN-CFE-26: junta a estimativa ao resultado aprovado da arrecadação, no mesmo pacote parcial da CFEM.

    Lote reprovado volta como veio: a estimativa só existe sobre a arrecadação aprovada (RN-VPU-01).
    """
    if not resultado.aprovado:
        return resultado
    estimativa = estimar(resultado.observacoes, lote, referencias_nacionais, referencias_estaduais)
    return replace(
        resultado,
        observacoes=resultado.observacoes + estimativa.observacoes,
        relatorio={**resultado.relatorio, "cfem_estimada": estimativa.relatorio},
    )
