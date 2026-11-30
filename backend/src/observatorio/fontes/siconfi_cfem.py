"""CFEM declarada pelo município no SICONFI: receita e despesa com fonte CFEM (RN-CFE-24).

Revisão de 28/11/2026 da RN-CFE-24, que leva ao produto o notebook de laboratório
`scripts/financas/cfem_siconfi_municipios.ipynb`:

- a fonte de recursos da CFEM, em cada município e ano, é a que recebe ao menos 95% da sua receita (fora os
  rendimentos de aplicação, natureza 1.3.2.1) de naturezas de CFEM; uma fonte que foi da CFEM em outro ano e
  não recebe receita de outra natureza continua contando, porque gasta o saldo;
- a série começa em 2019, primeiro ano da MSC na API, e por isso inclui a fonte `9400000` de 2019 a 2021;
- a despesa sai nos três estágios (empenhada = contas 6.2.2.1.3.01 a .07; liquidada = .03, .04 e .07;
  paga = .04), por função e subfunção, sem a modalidade 91 (intraorçamentária), separada em CFEM e não CFEM;
- a receita de CFEM vem da MSC (contas 6.2.1.2, receita realizada) e é conferida com a DCA, Anexo I-C.

Nenhum valor é estimado por proporção: só a fonte própria conta como despesa com fonte CFEM. A soma é feita
em polars com decimal e arredondamento só após a soma (ADR-018, RN-CFE-11). Este módulo converte; a conferência com a DCA e a
escolha do que sai na publicação são da validação.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

import polars as pl

from observatorio.modelo.classificacao_funcional import nome_funcao, nome_subfuncao
from observatorio.modelo.lote import Entrega, IdentificacaoCfem, MunicipioComparacao, ReceitaDca
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS

PRIMEIRO_ANO_MSC = 2019
VERSAO_TRATAMENTO = "1.0.0"
FONTE = "SICONFI, MSC (fonte de recursos da CFEM; conferência: DCA Anexos I-C e I-E)"
# Contas "Cota-parte da CFEM" da DCA, Anexo I-C, com os códigos de cada período (RN-CFE-24): transferência
# da União e dos Estados, 1.7.1.8.02.2 e 1.7.2.8.02.2 (2018 a 2021) e 1.7.1.2.51 e 1.7.2.2.51 (2022 em diante).
NATUREZAS_CFEM = ("1718022", "1728022", "171251", "172251")
RENDIMENTOS = "1321"  # rendimentos de aplicação financeira: não contam na pureza da fonte
PUREZA_MINIMA = Decimal("0.95")
COBERTURA_MINIMA = Decimal("0.95")
BAIXA_EXECUCAO = Decimal("0.05")  # despesa liquidada com CFEM abaixo de 5% da receita: receita sem despesa
SALDO_TOLERADO = (Decimal(1000), Decimal("0.05"))  # receita de outra natureza aceita numa fonte de saldo
ESTAGIOS_MSC = {
    "empenhada": frozenset({"01", "02", "03", "04", "05", "06", "07"}),
    "liquidada": frozenset({"03", "04", "07"}),
    "paga": frozenset({"04"}),
}
INDICADOR_RECEITA = "receita_cfem_declarada"
INDICADORES_DESPESA = {
    (estagio, parte): f"despesa_{parte}_{estagio}"
    for estagio in ESTAGIOS_MSC
    for parte in ("cfem", "nao_cfem")
}
POR_HABITANTE = "_por_habitante"
INDICADORES_MUNICIPAIS = frozenset({INDICADOR_RECEITA, *INDICADORES_DESPESA.values()})
INDICADORES = frozenset({*INDICADORES_MUNICIPAIS, *(i + POR_HABITANTE for i in INDICADORES_MUNICIPAIS)})
UF_COMPARACAO = "PA"
ESTAGIOS_DCA = {
    "Despesas Empenhadas": "empenhada",
    "Despesas Liquidadas": "liquidada",
    "Despesas Pagas": "paga",
}
FUNCAO_DCA = re.compile(r"^(\d{2}) - ")
SEM_FUNCAO = "sem_funcao"
NOME_SEM_FUNCAO = "Sem função informada na MSC"
MODALIDADE_INTRA = "91"
ZERO = Decimal(0)


@dataclass(frozen=True)
class MscReduzida:
    """A MSC de dezembro de um município e ano, somada: receita por fonte e natureza, despesa por estágio.

    `receita`: colunas `fonte`, `natureza`, `valor`. `despesa`: `subconta` (dois dígitos após 6.2.2.1.3),
    `fonte`, `funcao`, `subfuncao`, `valor`, já sem a modalidade intraorçamentária.
    """

    receita: pl.DataFrame
    despesa: pl.DataFrame


def _decimal(valor: object, onde: str) -> Decimal:
    """Valor da API em `Decimal`, sem arredondar antes da agregação (RN-CFE-11)."""
    if isinstance(valor, bool) or not isinstance(valor, int | float | str):
        raise ValueError(f"Valor não numérico em {onde} (RN-VPU-04)")  # noqa: TRY004
    try:
        numero = Decimal(str(valor))
    except InvalidOperation as erro:
        raise ValueError(f"Valor não numérico em {onde} (RN-VPU-04)") from erro
    if not numero.is_finite():
        raise ValueError(f"Valor não finito em {onde}")
    return numero


def fonte_base(fonte: object) -> str:
    """Fonte de recursos sem o dígito do exercício: `1708`/`2708` → `708`; `19400000` → `9400000`."""
    texto = str(fonte or "")
    return texto[1:] if len(texto) in (4, 8) else texto


DINHEIRO = pl.Decimal(38, 2)
DINHEIRO_INTERMEDIARIO = pl.Decimal(38, 10)


def reduzir_msc(itens: Iterable[Mapping[str, Any]], onde: str) -> MscReduzida:
    """Soma a MSC de dezembro: receita realizada (6.2.1.2) e despesa (6.2.2.1.3.xx); C soma e D subtrai."""
    receita: dict[str, list[object]] = {"fonte": [], "natureza": [], "valor": []}
    despesa: dict[str, list[object]] = {
        "subconta": [],
        "fonte": [],
        "funcao": [],
        "subfuncao": [],
        "valor": [],
    }
    for item in itens:
        conta = str(item["conta_contabil"])
        if not conta.startswith(("6212", "62213")):
            continue
        if item["natureza_conta"] not in ("C", "D"):
            raise ValueError(f"Linha da MSC sem natureza da conta em {onde} (RN-VPU-04)")
        valor = _decimal(item["valor"], f"MSC {onde}")
        if item["natureza_conta"] == "D":
            valor = -valor
        if conta.startswith("6212"):
            receita["fonte"].append(fonte_base(item["fonte_recursos"]))
            receita["natureza"].append(str(item["natureza_receita"] or ""))
            receita["valor"].append(valor)
            continue
        if str(item["natureza_despesa"] or "")[2:4] == MODALIDADE_INTRA:
            continue
        funcao, subfuncao = item["funcao"], item["subfuncao"]
        despesa["subconta"].append(conta[5:7])
        despesa["fonte"].append(fonte_base(item["fonte_recursos"]))
        despesa["funcao"].append(str(funcao).zfill(2) if funcao else SEM_FUNCAO)
        despesa["subfuncao"].append(str(subfuncao).zfill(3) if funcao and subfuncao else SEM_FUNCAO)
        despesa["valor"].append(valor)
    tabela_receita = (
        pl.DataFrame(
            receita, schema={"fonte": pl.String, "natureza": pl.String, "valor": DINHEIRO_INTERMEDIARIO}
        )
        .group_by("fonte", "natureza")
        .agg(pl.col("valor").sum())
        .with_columns(pl.col("valor").cast(DINHEIRO))
    )
    tabela_despesa = (
        pl.DataFrame(
            despesa,
            schema={
                "subconta": pl.String,
                "fonte": pl.String,
                "funcao": pl.String,
                "subfuncao": pl.String,
                "valor": DINHEIRO_INTERMEDIARIO,
            },
        )
        .group_by("subconta", "fonte", "funcao", "subfuncao")
        .agg(pl.col("valor").sum())
        .with_columns(pl.col("valor").cast(DINHEIRO))
    )
    return MscReduzida(tabela_receita, tabela_despesa)


def _prefixo(conta: str) -> str:
    """`RO1.7.1.2.51.0.0` → `171251`: os dígitos da conta sem os zeros à direita."""
    digitos = re.sub(r"\D", "", conta)[:8].rstrip("0")
    return digitos.ljust(6, "0") if len(digitos) < 6 else digitos


DESCRICAO_CFEM = re.compile(r"recursos\s+minerais|\bcfem\b", re.IGNORECASE)
OUTRA_COMPENSACAO = re.compile(
    r"h[ií]dric|petr[oó]leo|\bfep\b|g[aá]s\s+natural|icms|perdas|ressarc|usurpa|lavra\s+ilegal", re.IGNORECASE
)


def alertas_natureza(itens: Iterable[Mapping[str, Any]]) -> tuple[str, ...]:
    """Contas da DCA I-C em que o código e a descrição discordam sobre ser CFEM (decisão de 28/11/2026).

    A CFEM é reconhecida pelos códigos da RN-CFE-24; a descrição, como o notebook fazia, só gera alerta no
    relatório: conta descrita como compensação por recursos minerais com código fora da lista (código novo?),
    ou código da lista com outra descrição.
    """
    saida: list[str] = []
    for item in itens:
        if item["coluna"] != "Receitas Brutas Realizadas":
            continue
        conta, texto = str(item["cod_conta"]), str(item["conta"])
        prefixo = _prefixo(conta)
        descrita = (
            bool(DESCRICAO_CFEM.search(texto))
            and not OUTRA_COMPENSACAO.search(texto)
            and prefixo.startswith("17")
            and "compensa" in texto.lower()
        )
        if descrita != prefixo.startswith(NATUREZAS_CFEM):
            saida.append(f"{conta} {texto.strip()[:90]}")
    return tuple(sorted(set(saida)))


def receita_dca(itens: Iterable[Mapping[str, Any]], onde: str) -> ReceitaDca | None:
    """RN-CFE-24: receita de CFEM na DCA, Anexo I-C, receitas brutas realizadas, pelas contas de cada período.

    Soma só as contas mais curtas (uma conta e a sua subconta não somam duas vezes). Sem conta de CFEM, o
    município não declarou receita de CFEM no ano: `None` (ausente, nunca zero; RN-MOD-10).
    """
    linhas = [
        item
        for item in itens
        if item["coluna"] == "Receitas Brutas Realizadas"
        and _prefixo(str(item["cod_conta"])).startswith(NATUREZAS_CFEM)
    ]
    if not linhas:
        return None
    prefixos = sorted({_prefixo(str(i["cod_conta"])) for i in linhas}, key=len)
    minimos: list[str] = []
    for prefixo in prefixos:
        if not any(prefixo.startswith(outro) for outro in minimos):
            minimos.append(prefixo)
    valor = sum(
        (_decimal(i["valor"], f"DCA I-C {onde}") for i in linhas if _prefixo(str(i["cod_conta"])) in minimos),
        ZERO,
    )
    contas = tuple(sorted({str(i["cod_conta"]) for i in linhas if _prefixo(str(i["cod_conta"])) in minimos}))
    return ReceitaDca(valor.quantize(Decimal("0.01")), contas)


def _receita_por_fonte(msc: MscReduzida) -> tuple[dict[str, Decimal], dict[str, Decimal]]:
    """Receita de cada fonte (sem rendimentos) e a parte dela de naturezas de CFEM."""
    tabela = msc.receita.filter(~pl.col("natureza").str.starts_with(RENDIMENTOS)).with_columns(
        pl.any_horizontal(pl.col("natureza").str.starts_with(p) for p in NATUREZAS_CFEM).alias("cfem")
    )
    total = tabela.group_by("fonte").agg(pl.col("valor").sum())
    cfem = tabela.filter(pl.col("cfem")).group_by("fonte").agg(pl.col("valor").sum())
    return (
        {str(f): Decimal(v) for f, v in total.iter_rows()},
        {str(f): Decimal(v) for f, v in cfem.iter_rows()},
    )


def _fontes_proprias(total: dict[str, Decimal], cfem: dict[str, Decimal]) -> set[str]:
    """Fontes com receita de CFEM que é ao menos 95% da receita da fonte no ano (pureza)."""
    return {f for f, v in cfem.items() if v > 0 and total.get(f, ZERO) > 0 and v / total[f] >= PUREZA_MINIMA}


def _totais_estagio(
    msc: MscReduzida, fontes: set[str]
) -> dict[tuple[str, str, str], tuple[Decimal, Decimal]]:
    """(estágio, função, subfunção) → (total, parte das fontes da CFEM)."""
    saida: dict[tuple[str, str, str], tuple[Decimal, Decimal]] = {}
    tabela = msc.despesa.with_columns(pl.col("fonte").is_in(sorted(fontes)).alias("cfem"))
    for estagio, subcontas in ESTAGIOS_MSC.items():
        somas = (
            tabela.filter(pl.col("subconta").is_in(sorted(subcontas)))
            .group_by("funcao", "subfuncao")
            .agg(
                pl.col("valor").sum().alias("total"),
                pl.col("valor").filter(pl.col("cfem")).sum().alias("cfem"),
            )
        )
        for funcao, subfuncao, total, parte in somas.iter_rows():
            saida[(estagio, str(funcao), str(subfuncao))] = (Decimal(total), Decimal(parte or 0))
    return saida


def _por_funcao(
    despesa: dict[tuple[str, str, str], tuple[Decimal, Decimal]],
) -> dict[tuple[str, str], Decimal]:
    """(estágio, função) → total da MSC, para apontar onde está a diferença com a DCA."""
    saida: dict[tuple[str, str], Decimal] = {}
    for (estagio, funcao, _), (total, _) in despesa.items():
        saida[(estagio, funcao)] = saida.get((estagio, funcao), ZERO) + total
    return saida


def _situacao(receita: Decimal, cobertura: Decimal | None, liquidada_cfem: Decimal) -> str:
    """Como a CFEM foi achada no ano (critérios do notebook, RN-CFE-24, revisão de 28/11/2026)."""
    if receita < 1:
        return "identificado" if liquidada_cfem != 0 else "sem_cfem"
    assert cobertura is not None
    if cobertura >= COBERTURA_MINIMA:
        return "receita_sem_despesa" if liquidada_cfem < BAIXA_EXECUCAO * receita else "identificado"
    return "parcial" if cobertura > 0 else "nao_identificavel"


def identificar(
    codigo: str, msc_por_ano: Mapping[int, MscReduzida]
) -> dict[int, tuple[IdentificacaoCfem, dict[tuple[str, str, str], tuple[Decimal, Decimal]]]]:
    """RN-CFE-24: fonte da CFEM em cada ano de um município, com a despesa de cada estágio e categoria.

    Primeiro acha as fontes próprias de cada ano pela pureza; depois soma as fontes que foram da CFEM em
    outro ano e, neste, quase não recebem receita de outra natureza (até R$ 1.000 ou 5% da receita de CFEM
    da fonte): elas gastam saldo de CFEM.
    """
    receitas = {ano: _receita_por_fonte(msc) for ano, msc in msc_por_ano.items()}
    proprias = {ano: _fontes_proprias(*receitas[ano]) for ano in msc_por_ano}
    historico = set().union(*proprias.values()) if proprias else set()
    saida: dict[int, tuple[IdentificacaoCfem, dict[tuple[str, str, str], tuple[Decimal, Decimal]]]] = {}
    for ano, msc in sorted(msc_por_ano.items()):
        total, cfem = receitas[ano]
        fontes = set(proprias[ano])
        for fonte in historico - fontes:
            outra = total.get(fonte, ZERO) - cfem.get(fonte, ZERO)
            if outra <= max(SALDO_TOLERADO[0], SALDO_TOLERADO[1] * cfem.get(fonte, ZERO)):
                fontes.add(fonte)
        receita = sum(cfem.values(), ZERO)
        cobertura = sum((cfem.get(f, ZERO) for f in proprias[ano]), ZERO) / receita if receita > 0 else None
        despesa = _totais_estagio(msc, fontes)
        totais = {
            estagio: sum((t for (e, _, _), (t, _) in despesa.items() if e == estagio), ZERO)
            for estagio in ESTAGIOS_MSC
        }
        liquidada_cfem = sum((c for (e, _, _), (_, c) in despesa.items() if e == "liquidada"), ZERO)
        usadas = {f for f in fontes if cfem.get(f, ZERO) > 0} | {
            f for f in fontes if not msc.despesa.filter(pl.col("fonte") == f).is_empty()
        }
        saida[ano] = (
            IdentificacaoCfem(
                municipio_id=codigo,
                ano=ano,
                situacao=_situacao(receita, cobertura, liquidada_cfem),
                fontes=tuple(sorted(usadas)),
                receita_cfem=receita,
                cobertura=None if cobertura is None else cobertura.quantize(Decimal("0.0001")),
                despesa_liquidada_cfem=liquidada_cfem,
                totais_msc=totais,
                funcoes_msc=_por_funcao(despesa),
            ),
            despesa,
        )
    return saida


def _observacao(
    indicador: str,
    codigo: str,
    ano: int,
    valor: Decimal,
    edicao: str | None,
    coletado_em: str,
    categoria: str | None = None,
    nome: str | None = None,
) -> Observacao:
    return Observacao(
        indicador=indicador,
        municipio_id=codigo,
        municipio_nome=MUNICIPIOS[codigo],
        nivel_territorial="município",
        ano=ano,
        mes=None,
        valor=valor.quantize(Decimal("0.01")),
        unidade="BRL nominal",
        natureza_valor="zero real" if valor == 0 else "informado",
        estado_validacao="provisório",
        fonte=FONTE,
        edicao_fonte=edicao,
        atualizado_em=coletado_em,
        versao_tratamento=VERSAO_TRATAMENTO,
        categoria=categoria,
        categoria_nome=nome,
    )


def _categorias(
    despesa: dict[tuple[str, str, str], tuple[Decimal, Decimal]], estagio: str
) -> dict[str, tuple[str, Decimal, Decimal]]:
    """Categoria → (nome, total, CFEM): `total`, função `FF`, subfunção `FF.SSS` e `sem_funcao`."""
    saida: dict[str, tuple[str, Decimal, Decimal]] = {}

    def somar(categoria: str, nome: str, total: Decimal, cfem: Decimal) -> None:
        _, t, c = saida.get(categoria, (nome, ZERO, ZERO))
        saida[categoria] = (nome, t + total, c + cfem)

    for (e, funcao, subfuncao), (total, cfem) in sorted(despesa.items()):
        if e != estagio:
            continue
        somar("total", "Despesas exceto intraorçamentárias", total, cfem)
        if funcao == SEM_FUNCAO:
            somar(SEM_FUNCAO, NOME_SEM_FUNCAO, total, cfem)
            continue
        somar(funcao, nome_funcao(funcao), total, cfem)
        somar(f"{funcao}.{subfuncao}", nome_subfuncao(subfuncao), total, cfem)
    return saida


def totais_dca(
    itens: Iterable[Mapping[str, Any]], onde: str
) -> tuple[dict[str, Decimal], dict[tuple[str, str], Decimal], int | None]:
    """DCA, Anexo I-E: total exceto intraorçamentárias e funções por estágio, e a população do cadastro."""
    totais: dict[str, Decimal] = {}
    funcoes: dict[tuple[str, str], Decimal] = {}
    populacao: int | None = None
    for item in itens:
        if populacao is None and isinstance(item.get("populacao"), int):
            populacao = int(item["populacao"])
        estagio = ESTAGIOS_DCA.get(str(item["coluna"]))
        if estagio is None:
            continue
        conta = str(item["conta"])
        chave = "".join(c for c in unicodedata.normalize("NFKD", conta).lower() if c.isalnum())
        if chave.startswith("despesasexcetointra"):
            totais[estagio] = _decimal(item["valor"], f"DCA I-E {onde}")
        elif m := FUNCAO_DCA.match(conta):
            funcoes[(estagio, m[1])] = _decimal(item["valor"], f"DCA I-E {onde}")
    return totais, funcoes, populacao


def comparacao(
    codigo: str,
    nome: str,
    msc: Mapping[int, MscReduzida],
    dca_ie: Mapping[int, list[dict[str, Any]]],
    receitas: Mapping[int, ReceitaDca],
) -> dict[int, MunicipioComparacao]:
    """Dados de um município para a comparação do gasto da CFEM, ano a ano (RN-CFE-24, 28/11/2026)."""
    saida: dict[int, MunicipioComparacao] = {}
    for ano, (identificacao, despesa) in identificar(codigo, msc).items():
        totais, funcoes, populacao = totais_dca(dca_ie.get(ano, []), f"{codigo}/{ano}")
        categorias = {
            (estagio, categoria): valores
            for estagio in ESTAGIOS_MSC
            for categoria, valores in _categorias(despesa, estagio).items()
        }
        saida[ano] = MunicipioComparacao(
            municipio_id=codigo,
            nome=nome,
            ano=ano,
            populacao=populacao,
            identificacao=identificacao,
            categorias=categorias,
            totais_dca=totais,
            funcoes_dca=funcoes,
            receita_dca=receitas.get(ano),
        )
    return saida


def edicoes(entregas: Iterable[Entrega]) -> dict[tuple[str, int], str]:
    """Edição de cada município e ano: o status e a data da MSC de dezembro e da DCA (RN-TMP-04)."""
    partes: dict[tuple[str, int], list[str]] = {}
    for e in sorted(entregas, key=lambda x: (x.municipio_id, x.ano, x.entregavel, x.instituicao)):
        if e.entregavel == "Balanço Anual (DCA)":
            rotulo = "DCA"
        elif e.entregavel == "MSC Agregada":
            rotulo = "MSC"
        else:
            continue
        partes.setdefault((e.municipio_id, e.ano), []).append(
            f"{rotulo} {e.status or 'sem status'} {e.data_status}"
        )
    return {chave: "; ".join(dict.fromkeys(valores)) for chave, valores in partes.items()}


def converter(
    msc: Mapping[tuple[str, int], MscReduzida], entregas: Iterable[Entrega], coletado_em: str
) -> tuple[tuple[Observacao, ...], dict[tuple[str, int], IdentificacaoCfem]]:
    """MSC de cada município e ano → receita de CFEM e despesa com e sem fonte CFEM, ainda `provisório`.

    A receita sai em todo município e ano com receita de CFEM na MSC; a despesa, em todos, com a situação da
    identificação ao lado. A validação decide o que é publicado (RN-CFE-24, item 5 da revisão).
    """
    por_municipio: dict[str, dict[int, MscReduzida]] = {}
    for (codigo, ano), tabela in msc.items():
        if ano >= PRIMEIRO_ANO_MSC:
            por_municipio.setdefault(codigo, {})[ano] = tabela
    edicao = edicoes(entregas)
    observacoes: list[Observacao] = []
    identificacoes: dict[tuple[str, int], IdentificacaoCfem] = {}
    for codigo, anos in sorted(por_municipio.items()):
        for ano, (identificacao, despesa) in identificar(codigo, anos).items():
            identificacoes[(codigo, ano)] = identificacao
            rotulo = edicao.get((codigo, ano))
            if identificacao.receita_cfem != 0:
                observacoes.append(
                    _observacao(
                        INDICADOR_RECEITA, codigo, ano, identificacao.receita_cfem, rotulo, coletado_em
                    )
                )
            for estagio in ESTAGIOS_MSC:
                for categoria, (nome, total, cfem) in _categorias(despesa, estagio).items():
                    for parte, valor in (("cfem", cfem), ("nao_cfem", total - cfem)):
                        observacoes.append(
                            _observacao(
                                INDICADORES_DESPESA[(estagio, parte)],
                                codigo,
                                ano,
                                valor,
                                rotulo,
                                coletado_em,
                                categoria,
                                nome,
                            )
                        )
    return tuple(observacoes), identificacoes
