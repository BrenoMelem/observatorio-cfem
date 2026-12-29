"""Valor real pelo IPCA, calculado na consulta sobre o pacote publicado (RN-ENT-01, RN-MOD-24, RN-MOD-28).

O consumidor pede `<indicador>_real` como pede qualquer indicador e recebe o número pronto. O pacote traz o nominal, o
número-índice e a data-base; a conta é feita aqui porque gravar os valores quase dobraria a memória da API.

Um valor só tem um método: o do mês usa o índice do mês, e o do ano, a média do ano, em todas as rotas.
"""

from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Context, Decimal

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.modelo.valor_real import FONTE, INDICADOR, SUFIXO, VERSAO_TRATAMENTO, Correcao

CENTAVO = Decimal("0.01")
PRECISAO = Context(prec=60)
SEM_IPCA = "O pacote publicado não traz o IPCA: só há o valor nominal (RN-MOD-26, RN-MOD-28)."
AVISO_ZERO = "Menos de meio centavo, arredondado a zero (RN-CFE-11)"


def ler_correcao(
    definicoes: Mapping[str, Mapping[str, object]], por_indicador: Mapping[str, list[Observacao]]
) -> Correcao | None:
    """RN-MOD-24, RN-MOD-25: a data-base é a do manifesto; sem ela ou sem o índice, não há valor real."""
    data_base = definicoes.get(INDICADOR, {}).get("data_base")
    linhas = [o for o in por_indicador.get(INDICADOR, []) if o.mes is not None and o.valor]
    if data_base is None or not linhas:
        return None
    indices = {(o.ano, o.mes or 0): Decimal(str(o.valor)) for o in linhas}
    ano, _, mes = str(data_base).partition("-")
    if mes != "12" or not ano.isdecimal() or (int(ano), 12) not in indices:
        raise PublicacaoInvalida(f"Data-base do valor real sem índice no pacote: {data_base}")
    return Correcao(
        indices,
        int(ano),
        edicao=max((o.edicao_fonte for o in linhas if o.edicao_fonte), default=None),
        atualizado_em=max((o.atualizado_em for o in linhas if o.atualizado_em), default=None),
    )


def arredondar(valor: Decimal) -> Decimal:
    """RN-CFE-11: ao centavo, para cima a partir da metade, só no fim da conta."""
    return valor.quantize(CENTAVO, ROUND_HALF_UP, PRECISAO)


def parcelas(observacoes: Iterable[Observacao], correcao: Correcao | None, por_mes: bool) -> list[Observacao]:
    """As observações corrigidas sem arredondar, para somar depois; sem índice para o período, a parcela sai.

    `por_mes`: cada mês pelo seu índice, na soma de parte do ano ou agrupada por mês. Senão, a parcela é de um ano
    inteiro e usa a média do ano, para a soma dar o mesmo número do total anual (RN-MOD-28).
    """
    if correcao is None:
        return []
    saida = []
    for o in observacoes:
        if o.valor is None:
            continue
        valor = correcao.corrigir(Decimal(str(o.valor)), o.ano, o.mes if por_mes else None)
        if valor is not None:
            saida.append(o.model_copy(update=_campos(o, correcao) | {"valor": valor}))
    return saida


def _campos(o: Observacao, correcao: Correcao) -> dict[str, object]:
    """RN-MOD-17: o nome, a unidade e a proveniência do nominal e do índice."""
    return {
        "indicador": o.indicador + SUFIXO,
        "unidade": correcao.unidade(o.unidade),
        "fonte": f"{o.fonte}; corrigido por {FONTE}",
        "edicao_fonte": f"{o.edicao_fonte or ''}; IPCA {correcao.edicao}".removeprefix("; "),
        "atualizado_em": max(filter(None, (o.atualizado_em, correcao.atualizado_em)), default=None),
        "versao_tratamento": VERSAO_TRATAMENTO,
    }


def corrigir(o: Observacao, correcao: Correcao) -> Observacao:
    """RN-MOD-10, RN-MOD-28: a observação em valor real; sem IPCA do período, sai `ausente`, com o motivo."""
    campos = _campos(o, correcao)
    avisos = [o.aviso, correcao.aviso(o.indicador, o.ano, o.mes)]
    valor = None
    if o.valor is not None:
        exato = correcao.corrigir(Decimal(str(o.valor)), o.ano, o.mes)
        if exato is None:
            campos["natureza_valor"] = "ausente"
        else:
            valor = arredondar(exato)
            campos["natureza_valor"] = "zero real" if valor == 0 else "informado"
            if valor == 0 and exato != 0:
                avisos.append(AVISO_ZERO)
    texto = ". ".join(a.rstrip(".") for a in avisos if a) + "."
    return o.model_copy(update=campos | {"valor": valor, "aviso": texto})
