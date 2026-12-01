"""Sonda: compara a população do cadastro do SICONFI (campo `populacao` da DCA) com a estimativa do IBGE.

Script de teste/laboratório (não é o produto). Responde à pendência de RN-IND-12 (exceção de
28/11/2026): a comparação do gasto da CFEM (RN-CFE-24) divide os valores pela população que vem na
DCA, e não pela estimativa anual do IBGE (SIDRA 6579, variável 9324). Mede a diferença entre as duas
nos municípios do Pará, por ano, também contra a estimativa do ano anterior e o Censo 2022
(SIDRA 4709, variável 93).

Faz uma consulta à DCA (Anexo I-C) por município e ano, em ritmo lento para não receber HTTP 429,
e uma consulta ao SIDRA. Sem chave. A saída vai para `output/`.

Uso:
    uv run python -m scripts.sondas.populacao_siconfi_ibge [--anos 2019-2025] \
        [--saida output/sonda-populacao-siconfi-ibge.json]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import httpx

DCA = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/15/municipios"
SIDRA = "https://apisidra.ibge.gov.br/values/t/6579/n6/in%20n3%2015/v/9324/p/all"
CENSO = "https://apisidra.ibge.gov.br/values/t/4709/n6/in%20n3%2015/v/93/p/2022"
ANEXO = "DCA-Anexo I-C"


def comparar(siconfi: dict[tuple[str, int], int], ibge: dict[tuple[str, int], int],
             defasagem: int = 0) -> dict:
    """Diferença relativa (SICONFI ÷ IBGE − 1) por município e ano e resumo por ano.

    Com `defasagem` = 1, a população do SICONFI do ano A é comparada com a do IBGE do ano A − 1.
    Só entram os pares com as duas populações. Retorna as linhas, o resumo por ano do SICONFI
    (quantidade, iguais, mediana e máximo da diferença absoluta em %) e os pares sem uma das duas.
    """
    ibge = {(c, a + defasagem): v for (c, a), v in ibge.items()}
    linhas = []
    for chave in sorted(set(siconfi) & set(ibge)):
        s, i = siconfi[chave], ibge[chave]
        linhas.append({"codigo": chave[0], "ano": chave[1], "siconfi": s, "ibge": i,
                       "diferenca_pct": round((s / i - 1) * 100, 4)})
    resumo = {}
    for ano in sorted({linha["ano"] for linha in linhas}):
        dif = [abs(linha["diferenca_pct"]) for linha in linhas if linha["ano"] == ano]
        resumo[str(ano)] = {
            "municipios": len(dif),
            "iguais": sum(1 for d in dif if d == 0),
            "ate_1pct": sum(1 for d in dif if d <= 1),
            "mediana_abs_pct": round(statistics.median(dif), 4),
            "max_abs_pct": round(max(dif), 4),
        }
    return {
        "linhas": linhas,
        "resumo_por_ano": resumo,
        "so_siconfi": sorted(f"{c}/{a}" for c, a in set(siconfi) - set(ibge)),
        "so_ibge": sorted(f"{c}/{a}" for c, a in set(ibge) - set(siconfi)),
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--anos", default="2019-2025")
    parser.add_argument("--saida", default="output/sonda-populacao-siconfi-ibge.json")
    parser.add_argument("--pausa", type=float, default=0.4, help="segundos entre consultas à DCA")
    args = parser.parse_args(argv)
    inicio, fim = (int(a) for a in args.anos.split("-"))
    anos = range(inicio, fim + 1)

    with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}) as cliente:
        municipios = {str(m["id"]): m["nome"] for m in _get(cliente, LOCALIDADES).json()}
        ibge: dict[tuple[str, int], int] = {}
        for linha in _get(cliente, SIDRA).json()[1:]:
            if linha["V"].isdigit():
                ibge[(linha["D1C"], int(linha["D3C"]))] = int(linha["V"])
        censo = {linha["D1C"]: int(linha["V"]) for linha in _get(cliente, CENSO).json()[1:]
                 if linha["V"].isdigit()}
        siconfi: dict[tuple[str, int], int] = {}
        for n, codigo in enumerate(sorted(municipios), 1):
            for ano in anos:
                itens = _get(cliente, DCA, {"an_exercicio": ano, "no_anexo": ANEXO,
                                            "id_ente": codigo}).json().get("items", [])
                pop = next((i["populacao"] for i in itens if isinstance(i.get("populacao"), int)), None)
                if pop is not None:
                    siconfi[(codigo, ano)] = pop
                time.sleep(args.pausa)
            print(f"{n}/{len(municipios)} {municipios[codigo]}", file=sys.stderr)

    ibge_anos = {k: v for k, v in ibge.items() if k[1] in anos}
    resultado = comparar(siconfi, ibge_anos)
    resultado["estimativa_do_ano_anterior"] = comparar(siconfi, ibge, defasagem=1)["resumo_por_ano"]
    resultado["censo_2022"] = {
        str(ano): comparar({(c, 2022): v for (c, a), v in siconfi.items() if a == ano},
                           {(c, 2022): v for c, v in censo.items()})["resumo_por_ano"].get("2022")
        for ano in anos
    }
    resultado["siconfi"] = {f"{c}/{a}": v for (c, a), v in sorted(siconfi.items())}
    resultado["consulta"] = {"anos": f"{inicio}-{fim}", "municipios": len(municipios),
                             "dca_anexo": ANEXO, "sidra": SIDRA, "censo": CENSO,
                             "data": time.strftime("%Y-%m-%d")}
    for linha in resultado["linhas"]:
        linha["nome"] = municipios.get(linha["codigo"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    for chave in ("resumo_por_ano", "estimativa_do_ano_anterior", "censo_2022"):
        print(chave, json.dumps(resultado[chave], indent=2))
    print("só SICONFI:", len(resultado["so_siconfi"]), "| só IBGE:", len(resultado["so_ibge"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
