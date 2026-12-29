"""Conferência do número-índice do IPCA com a variação mensal do Banco Central, por trava (RN-VPU-07, RN-MOD-28).

A variação de cada mês, refeita do número-índice e arredondada a duas casas, tem de ser igual à da série 433 do SGS, com
tolerância zero. Como a correção é uma razão entre dois índices, conferir todas as variações confere todas as razões. O
nível da série (dezembro de 1993 = 100) não muda o valor real e não é conferido.

- Mês divergente ou lacuna no meio da série reprova o lote: ele contamina todas as razões que passam por ele.
- Meses finais que o Banco Central ainda não tem ficam fora, com o motivo, até a próxima coleta.
- O primeiro mês da série não tem anterior: só serve de base da variação do segundo.
"""

import hashlib
import itertools
import json
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from observatorio.modelo.lote import LoteIpca, Resultado
from observatorio.modelo.valor_real import ultimo_ano_completo

CENTESIMO = Decimal("0.01")
FAIXA = (Decimal(-5), Decimal(10))
"""RN-VPU-02: variação mensal plausível, em %. De 2003 a novembro de 2026 foi de -0,68 a 1,62."""


def _texto(mes: tuple[int, int]) -> str:
    return f"{mes[0]}-{mes[1]:02d}"


def validar(lote: LoteIpca) -> Resultado:
    """RN-VPU-06: publica até o último mês conferido, ou reprova o lote com todas as divergências."""
    indices = {(o.ano, o.mes or 0): Decimal(str(o.valor)) for o in lote.observacoes}
    meses = sorted(indices)
    erros: list[str] = []
    if not meses:
        erros.append("IPCA: nenhum mês lido (RN-VPU-06)")
    ultimo_conferido = meses[0] if meses else (0, 0)
    fora: dict[str, str] = {}
    maior_diferenca = Decimal(0)
    conferidos = 0
    for anterior, mes in itertools.pairwise(meses):
        if mes != ((anterior[0], anterior[1] + 1) if anterior[1] < 12 else (anterior[0] + 1, 1)):
            erros.append(f"IPCA: lacuna entre {_texto(anterior)} e {_texto(mes)} (RN-VPU-05)")
        variacao = (indices[mes] / indices[anterior] - 1) * 100
        oficial = lote.variacao.get(mes)
        if oficial is None:
            fora[_texto(mes)] = "sem variação publicada pelo Banco Central (RN-VPU-07)"
            continue
        if fora:
            erros.append(f"IPCA: {', '.join(fora)} sem referência no meio da série (RN-VPU-07)")
            fora = {}
        maior_diferenca = max(maior_diferenca, abs(variacao - oficial))
        if variacao.quantize(CENTESIMO, ROUND_HALF_UP) != oficial:
            erros.append(
                f"IPCA {_texto(mes)}: variação {variacao:.4f}% difere da do Banco Central, {oficial}% (RN-VPU-07)"
            )
        elif not FAIXA[0] <= variacao <= FAIXA[1]:
            erros.append(f"IPCA {_texto(mes)}: variação {variacao:.2f}% fora da faixa plausível (RN-VPU-02)")
        else:
            conferidos += 1
            ultimo_conferido = mes
    publicaveis = tuple(
        o.model_copy(update={"estado_validacao": "validado"})
        for o in lote.observacoes
        if (o.ano, o.mes or 0) <= ultimo_conferido
    )
    publicados = {m: v for m, v in indices.items() if m <= ultimo_conferido}
    ano_base = ultimo_ano_completo(publicados)
    if ano_base is None:
        erros.append("IPCA: nenhum ano com os 12 meses, sem data-base (RN-MOD-24)")
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros else "aprovado",
        "fonte": "IBGE, SIDRA 1737, variável 2266",
        "referencia": "Banco Central, SGS 433 (variação mensal do IPCA, em %)",
        "arquivos": lote.arquivos,
        "coletado_em": lote.coletado_em,
        "filtros": lote.filtros,
        "linhas_lidas": len(indices),
        "linhas_publicaveis": len(publicaveis),
        "conferencia": {
            "meses_conferidos": conferidos,
            "ultimo_mes": _texto(ultimo_conferido),
            "meses_fora": fora,
            "maior_diferenca_pontos": f"{maior_diferenca:.6f}",
        },
        "tolerancia": "variação mensal igual em duas casas",
        "data_base": f"{ano_base}-12" if ano_base else None,
        "valores_sha256": hashlib.sha256(
            json.dumps([[_texto(m), str(v)] for m, v in sorted(publicados.items())]).encode()
        ).hexdigest(),
        "erros": erros,
    }
    return Resultado(not erros, publicaveis, tuple(erros), relatorio)


def mes_esperado(hoje: date) -> str:
    """RN-TMP-02: o IPCA de um mês sai por volta do dia 10 do seguinte."""
    return _texto((hoje.year, hoje.month - 1) if hoje.month > 1 else (hoje.year - 1, 12))
