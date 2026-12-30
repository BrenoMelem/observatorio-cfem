"""Sonda: parte da RI Carajás na cota-parte do ICMS dos municípios do Pará, pela DCA do SICONFI.

Script de teste/laboratório (não é o produto). Responde à pendência da divisão do ICMS repassado
entre os municípios da RI Carajás (RN-ENT-12, RN-FNT-17): o gráfico do protótipo usa dado da FAPESPA
e diz que a RI recebe 33% do ICMS repassado aos municípios do Pará. A sonda verifica se essa parte e
a divisão entre os 12 municípios podem sair da cota-parte do ICMS que o produto já coleta (DCA,
Anexo I-C, coluna "Receitas Brutas Realizadas"), somando os 144 municípios do Pará.

Consulta paginada à DCA por município e ano, em ritmo lento para não receber HTTP 429. Sem chave.
A saída vai para `output/`.

Uso:
    uv run python -m scripts.sondas.icms_ri_para [--anos 2023-2024] \
        [--saida output/sonda-icms-ri-para.json]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from decimal import Decimal
from pathlib import Path

import httpx

DCA = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/15/municipios"
RI_CARAJAS = {
    "1501576": "Bom Jesus do Tocantins", "1501758": "Brejo Grande do Araguaia",
    "1502152": "Canaã dos Carajás", "1502772": "Curionópolis", "1502954": "Eldorado do Carajás",
    "1504208": "Marabá", "1505494": "Palestina do Pará", "1505536": "Parauapebas",
    "1505635": "Piçarra", "1507151": "São Domingos do Araguaia", "1507458": "São Geraldo do Araguaia",
    "1507508": "São João do Araguaia",
}
COLUNAS = ("Receitas Brutas Realizadas", "Receitas Realizadas")


def codigo_icms(ano: int) -> str:
    """Código da cota-parte do ICMS na DCA em cada período (RN-ENT-12)."""
    if ano <= 2017:
        return "RO1.7.2.2.01.01.00"
    return "RO1.7.2.8.01.1.0" if ano <= 2021 else "RO1.7.2.1.50.0.0"


def icms_da_dca(itens: list[dict], ano: int) -> Decimal | str | None:
    """Lê a conta do exercício, contando uma vez as repetições do mesmo valor (RN-ENT-12)."""
    valores = {Decimal(str(i["valor"])) for i in itens
               if i.get("cod_conta") == codigo_icms(ano) and i.get("coluna") in COLUNAS}
    if len(valores) > 1:
        return "linhas duplicadas com valores distintos"
    return next(iter(valores), None)


def resumir(valores: dict[str, Decimal], todos: list[str]) -> dict:
    """Subtotais dos declarantes com valor apurado e suas participações (RN-ENT-12)."""
    total_pa = sum(valores.values(), Decimal(0))
    ri = {c: valores[c] for c in RI_CARAJAS if c in valores}
    total_ri = sum(ri.values(), Decimal(0))
    return {
        "municipios_consultados": len(todos),
        "municipios_com_valor": len(valores),
        "municipios_sem_valor": sorted(set(todos) - set(valores)),
        "ri_sem_valor": sorted(set(RI_CARAJAS) - set(ri)),
        "subtotal_para_com_valor": str(total_pa),
        "total_ri": str(total_ri),
        "parte_ri_pct": round(float(total_ri / total_pa * 100), 2) if total_pa else None,
        "divisao_ri_pct": {RI_CARAJAS[c]: round(float(v / total_ri * 100), 2)
                           for c, v in sorted(ri.items(), key=lambda kv: -kv[1])} if total_ri else {},
    }


def _get(cliente: httpx.Client, url: str, params: dict | None = None) -> httpx.Response:
    espera = 15.0
    for _ in range(8):
        resposta = cliente.get(url, params=params, timeout=120)
        if resposta.status_code != 429:
            resposta.raise_for_status()
            return resposta
        time.sleep(float(resposta.headers.get("Retry-After") or espera))
        espera *= 2
    resposta.raise_for_status()
    return resposta


def _dca(cliente: httpx.Client, codigo: str, ano: int) -> list[dict]:
    """Lê todas as páginas do Anexo I-C conforme o exercício (RN-ENT-12, RN-VPU-04)."""
    anexo = "Anexo I-C" if ano == 2013 else "DCA-Anexo I-C"
    itens: list[dict] = []
    while True:
        pagina = _get(cliente, DCA, {"an_exercicio": ano, "id_ente": codigo,
                                    "no_anexo": anexo, "offset": len(itens), "limit": 5000})
        corpo = pagina.json(parse_float=Decimal)
        linhas, ha_mais = corpo.get("items"), corpo.get("hasMore")
        if not isinstance(linhas, list) or not isinstance(ha_mais, bool) or (ha_mais and not linhas):
            raise ValueError(f"Paginação da DCA inconsistente para {codigo}, {ano} (RN-VPU-04)")
        itens.extend(linhas)
        time.sleep(1.1)
        if not ha_mais:
            return itens


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--anos", default="2023-2024")
    args.add_argument("--saida", default="output/sonda-icms-ri-para.json")
    opcoes = args.parse_args(argv)
    inicio, _, fim = opcoes.anos.partition("-")
    anos = range(int(inicio), int(fim or inicio) + 1)
    with httpx.Client(headers={"User-Agent": "observatorio-cfem-sonda"}) as cliente:
        municipios = [str(m["id"]) for m in _get(cliente, LOCALIDADES).json()]
        resultado = {}
        for ano in anos:
            valores: dict[str, Decimal] = {}
            motivos: dict[str, str] = {}
            for codigo in municipios:
                itens = _dca(cliente, codigo, ano)
                valor = icms_da_dca(itens, ano)
                if isinstance(valor, Decimal):
                    valores[codigo] = valor
                else:
                    motivos[codigo] = valor or ("sem a conta do ICMS" if itens else "sem DCA Anexo I-C")
            resultado[str(ano)] = resumir(valores, municipios)
            resultado[str(ano)]["motivos_sem_valor"] = motivos
            print(ano, json.dumps({k: v for k, v in resultado[str(ano)].items()
                                   if k != "municipios_sem_valor"}, ensure_ascii=False))
    saida = Path(opcoes.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps({"consulta": time.strftime("%d/%m/%Y"), "anos": resultado},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
