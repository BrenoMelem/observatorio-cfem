"""O IPCA no manifesto do pacote: a data-base e a definição de cada `*_real` (RN-MOD-24, RN-MOD-25, RN-MOD-28).

O pacote leva o número-índice (`ipca.parquet`) e a descrição de cada valor real; a API faz a conta na consulta, porque
gravar os valores quase dobraria as observações e a memória dela (registro `valor-real-ipca-2026-12-28.md`).
"""

import io
import json
from decimal import Decimal

import polars as pl

from observatorio.modelo.valor_real import (
    AVISO_PIB,
    DO_PIB,
    FONTE,
    INDICADOR,
    SUFIXO,
    Correcao,
    numero,
    tem_valor_real,
    ultimo_ano_completo,
)


def ler_correcao(parquet: bytes) -> Correcao:
    """RN-MOD-24: a data-base sai dos meses publicados, sem ano fixo no código (RN-TMP-01)."""
    tabela = pl.read_parquet(io.BytesIO(parquet)).drop_nulls(["mes", "valor"])
    indices = {(int(a), int(m)): Decimal(v) for a, m, v in tabela.select("ano", "mes", "valor").iter_rows()}
    ano_base = ultimo_ano_completo(indices)
    if ano_base is None:
        raise ValueError("IPCA sem nenhum ano com os 12 meses: não há data-base (RN-MOD-24)")
    return Correcao(indices, ano_base)


def _definicao(indicador: str, nominal: dict[str, object], correcao: Correcao) -> dict[str, object]:
    base = f"{correcao.data_base} (número-índice {numero(correcao.indice_base)})"
    rotulo = (
        f"Em poder de compra de {correcao.data_base} (IPCA), {AVISO_PIB}. "
        if indicador.startswith(DO_PIB)
        else ""
    )
    return nominal | {
        "nome": f"{nominal['nome']}, em valor real (IPCA)",
        "fonte": f"{nominal['fonte']}; corrigido por {FONTE}",
        "unidade": correcao.unidade(str(nominal["unidade"])),
        "metodo": (
            f"{rotulo}Valor de `{indicador}` corrigido pelo IPCA até {base}: valor × índice da data-base ÷ índice do "
            "período. O dado mensal usa o índice do próprio mês; o anual, a média dos 12 índices do ano (RN-MOD-28). A "
            f"conta parte do valor nominal publicado e só arredonda no fim. O método do valor é o de `{indicador}`."
        ),
        "limitacoes": (
            "A soma dos meses corrigidos não é igual ao ano, que usa a média do índice: use o total anual pronto. Período "
            "sem IPCA publicado, como o ano em aberto, sai ausente. A data-base muda uma vez por ano, com o IPCA de "
            f"dezembro, e todos os valores mudam com ela. Valem também as limitações de `{indicador}`."
        ),
        "nominal": indicador,
        "indice": FONTE,
        "data_base": f"{correcao.ano_base}-12",
        "indice_data_base": str(correcao.indice_base),
    }


def completar_manifesto(manifesto: bytes, parquet: bytes) -> bytes:
    """RN-MOD-25: acrescenta a data-base ao `ipca` e uma definição por indicador em reais nominais do manifesto."""
    definicoes = json.loads(manifesto)
    correcao = ler_correcao(parquet)
    definicoes[INDICADOR] |= {
        "data_base": f"{correcao.ano_base}-12",
        "indice_data_base": str(correcao.indice_base),
    }
    reais = {
        i + SUFIXO: _definicao(i, d, correcao)
        for i, d in definicoes.items()
        if tem_valor_real(i, d.get("unidade"))
    }
    if repetidos := sorted(reais.keys() & definicoes.keys()):
        raise ValueError(f"Valor real já definido no manifesto: {repetidos}")
    return json.dumps(definicoes | reais, ensure_ascii=False, indent=1).encode()
