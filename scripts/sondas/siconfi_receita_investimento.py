"""Sonda: confere a receita corrente, a cota-parte do ICMS e o investimento da DCA com o RREO.

Script de teste e laboratório, não é código de produção. Responde à pendência da referência
independente dos indicadores de RN-ENT-12 (Anexos I-C e I-D da DCA): para cada município e ano,
baixa o RREO do 6º bimestre (Anexo 01, balanço orçamentário, e Anexo 03, receita corrente líquida)
e compara com o CSV gerado por `scripts.financas.dca_anexos`:

- receita corrente: DCA I-C (receitas brutas realizadas, e brutas menos a dedução do FUNDEB)
  contra o RREO 03 "TOTAL (ÚLTIMOS 12 MESES)" e o RREO 01 "Até o Bimestre (c)";
- cota-parte do ICMS: DCA I-C bruta contra o RREO 03, total dos 12 meses;
- investimento: DCA I-D (empenhadas, liquidadas, pagas) contra o RREO 01, grupo Investimentos.

As respostas da API ficam em cache na pasta indicada (fora do Git). Não decide nada: só mede.

Uso:
    uv run python -m scripts.sondas.siconfi_receita_investimento output/financas/dca_anexos.csv \
        --cache tmp/sonda_rreo --inicio 2013 --fim 2025
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from scripts.financas.dca_csv import MUNICIPIOS

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo"
UA = {"User-Agent": "observatorio-cfem-sonda/1.0"}


def baixar_rreo(cache: Path, codigo: int, ano: int, anexo: str) -> list[dict[str, object]]:
    """Baixa (ou lê do cache) o RREO do 6º bimestre de um município, ano e anexo."""
    arquivo = cache / f"{codigo}_{ano}_{anexo.replace(' ', '')}.json"
    if not arquivo.exists():
        parametros = {
            "an_exercicio": ano,
            "nr_periodo": 6,
            "co_tipo_demonstrativo": "RREO",
            "no_anexo": anexo,
            "id_ente": codigo,
        }
        for tentativa in range(8):
            try:
                pedido = urllib.request.Request(f"{API}?{urllib.parse.urlencode(parametros)}", headers=UA)
                with urllib.request.urlopen(pedido, timeout=60) as resposta:
                    arquivo.write_bytes(resposta.read())
                break
            except urllib.error.HTTPError as erro:
                if erro.code != 429:
                    raise
                time.sleep(15 * 2**tentativa)
        time.sleep(0.3)
    return list(json.loads(arquivo.read_text())["items"])


def valor_rreo(itens: list[dict[str, object]], cod_conta: str, coluna_prefixo: str) -> Decimal | None:
    """Valor da conta (nome exato) na coluna (pelo prefixo) do RREO; None se a linha não existe.

    O nome tem de ser exato: pelo prefixo, `ReceitasCorrentes` casava `ReceitasCorrentesIntra`. De 2015 a 2017
    o Anexo 01 repete as linhas com rótulo vazio e `Padrão`: vale a `Padrão` (correção de 05/12/2026).
    """
    achados = [
        i
        for i in itens
        if str(i["cod_conta"]) == cod_conta and str(i["coluna"]).upper().startswith(coluna_prefixo.upper())
    ]
    if not achados:
        return None
    padrao = [i for i in achados if i.get("rotulo") == "Padrão"]
    return Decimal(str((padrao or achados)[0]["valor"]))


def ler_dca(caminho: Path) -> dict[tuple[int, int], dict[str, Decimal]]:
    """Valores da DCA por (município, ano) para os conceitos da sonda."""
    saida: dict[tuple[int, int], dict[str, Decimal]] = defaultdict(dict)
    with caminho.open(encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (int(linha["cod_ibge"]), int(linha["exercicio"]))
            conta, coluna, valor = linha["conta"], linha["coluna"], Decimal(linha["valor"])
            if conta.startswith(("1.0.0.0.00.0.0 ", "1.0.0.0.00.00.00 ")) and conta.endswith(
                "Receitas Correntes"
            ):
                if coluna in ("Receitas Brutas Realizadas", "Receitas Realizadas"):
                    saida[chave]["rc_bruta"] = valor
                elif coluna == "Deduções - FUNDEB":
                    saida[chave]["rc_fundeb"] = valor
                elif coluna.startswith(("Deduções", "Outras Deduções")):
                    saida[chave]["rc_outras_deducoes"] = (
                        saida[chave].get("rc_outras_deducoes", Decimal(0)) + valor
                    )
            elif conta.endswith("Cota-Parte do ICMS") and coluna in (
                "Receitas Brutas Realizadas",
                "Receitas Realizadas",
            ):
                saida[chave]["icms"] = saida[chave].get("icms", Decimal(0)) + valor
            elif conta.startswith("4.4.00.00.00 ") and linha["anexo"] == "I-D":
                mapa = {
                    "Despesas Empenhadas": "inv_emp",
                    "Despesas Liquidadas": "inv_liq",
                    "Despesas Pagas": "inv_pag",
                }
                if coluna in mapa:
                    saida[chave][mapa[coluna]] = valor
    return saida


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dca", type=Path)
    parser.add_argument("--cache", type=Path, default=Path("tmp/sonda_rreo"))
    parser.add_argument("--inicio", type=int, default=2013)
    parser.add_argument("--fim", type=int, default=2025)
    parser.add_argument("--saida", type=Path, default=None, help="CSV com a comparação linha a linha")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    dca = ler_dca(args.dca)

    linhas: list[dict[str, object]] = []
    for nome, codigo in MUNICIPIOS.items():
        for ano in range(args.inicio, args.fim + 1):
            d = dca.get((codigo, ano))
            if not d:
                continue
            r1 = baixar_rreo(args.cache, codigo, ano, "RREO-Anexo 01")
            r3 = baixar_rreo(args.cache, codigo, ano, "RREO-Anexo 03")
            ref = {
                "rc_rreo3": valor_rreo(r3, "ReceitasCorrentesLiquidasExcetoTransferenciasEFUNDEB", "TOTAL"),
                "rc_rreo1": valor_rreo(r1, "ReceitasCorrentes", "Até o Bimestre"),
                "icms_rreo3": valor_rreo(r3, "RREO3CotaParteDoICMS", "TOTAL"),
                "inv_emp_rreo1": valor_rreo(r1, "Investimentos", "DESPESAS EMPENHADAS ATÉ"),
                "inv_liq_rreo1": valor_rreo(r1, "Investimentos", "DESPESAS LIQUIDADAS ATÉ"),
                "inv_pag_rreo1": valor_rreo(r1, "Investimentos", "DESPESAS PAGAS ATÉ"),
            }
            rc_liq = d["rc_bruta"] - d.get("rc_fundeb", Decimal(0)) if "rc_bruta" in d else None
            pares = {
                "rc_bruta_x_rreo3": (d.get("rc_bruta"), ref["rc_rreo3"]),
                "rc_liq_fundeb_x_rreo1": (rc_liq, ref["rc_rreo1"]),
                "icms_x_rreo3": (d.get("icms"), ref["icms_rreo3"]),
                "inv_emp": (d.get("inv_emp"), ref["inv_emp_rreo1"]),
                "inv_liq": (d.get("inv_liq"), ref["inv_liq_rreo1"]),
                "inv_pag": (d.get("inv_pag"), ref["inv_pag_rreo1"]),
            }
            for conceito, (a, b) in pares.items():
                linhas.append(
                    {
                        "municipio": nome,
                        "cod_ibge": codigo,
                        "ano": ano,
                        "conceito": conceito,
                        "dca": a,
                        "rreo": b,
                        "diferenca": (a - b) if a is not None and b is not None else None,
                    }
                )

    resumo: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0, 0])
    for linha in linhas:
        faixa = "2013-2017" if int(linha["ano"]) <= 2017 else "2018-2025"  # type: ignore[call-overload]
        contagem = resumo[(str(linha["conceito"]), faixa)]
        if linha["diferenca"] is None:
            contagem[2] += 1
        elif linha["diferenca"] == 0:
            contagem[0] += 1
        else:
            contagem[1] += 1
    print(f"{'conceito':26} {'faixa':10} {'igual':>6} {'difere':>6} {'sem_ref':>7}")
    for (conceito, faixa), (igual, difere, sem) in sorted(resumo.items()):
        print(f"{conceito:26} {faixa:10} {igual:6} {difere:6} {sem:7}")
    if args.saida:
        with args.saida.open("w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]))
            escritor.writeheader()
            escritor.writerows(linhas)


if __name__ == "__main__":
    main()
