"""Finanças e população de todos os municípios do país, para as linhas do Brasil (RN-ENT-12, RN-MOD-18, RN-IND-12).

As finanças vêm de um ciclo completo da coleta do Brasil (`siconfi_brasil`), que já leu a DCA e a MSC; aqui não há
consulta ao SICONFI. A população é a das linhas comparáveis: a estimativa do SIDRA 6579 e, em 2022 e 2023, a primeira
apuração do Censo 2022 e a relação enviada ao TCU, agora de todos os municípios. Não confere nem publica.
"""

import hashlib
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from observatorio.fontes import populacao_ibge, siconfi_brasil, siconfi_cfem
from observatorio.fontes.pib_ibge import Buscar, buscar_http
from observatorio.fontes.tabela_populacao import (
    ler_censo_brasil,
    ler_censo_do_pais,
    ler_relacao_brasil,
    ler_relacao_do_pais,
)
from observatorio.modelo.financas_brasil import FinancasAno, PopulacaoBrasil

URL_ESTIMATIVA = (
    f"{populacao_ibge.SIDRA}/periodos/{{anos}}/variaveis/{populacao_ibge.VARIAVEL}?localidades=N6%5Ball%5D"
)
ARQUIVO_ESTIMATIVA = "sidra-6579-municipios.json"


def _cfem(pasta: Path, codigo: str, candidatos: set[str]) -> dict[int, Decimal] | None:
    """RN-CFE-24: ano → receita de CFEM na MSC de dezembro; None para quem não a declara na DCA em ano nenhum.

    Um ano com a MSC só até outubro ou novembro fica fora: não é o total do exercício.
    """
    if codigo not in candidatos:
        return None
    dados = json.loads((pasta / siconfi_brasil.MUNICIPIOS / f"{codigo}.json").read_text(encoding="utf-8"))
    return {
        int(ano): Decimal(m["identificacao"]["receita_cfem"])
        for ano, m in dados["anos"].items()
        if m["identificacao"]["mes_referencia"] == 12
    }


def _ano(financas: dict[str, Any], cfem: Decimal | None) -> FinancasAno:
    if "erro" in financas:
        return FinancasAno(erro=str(financas["erro"]))
    despesa = financas["despesa"]
    return FinancasAno(
        receitas={i: Decimal(v) for i, v in financas["receitas"].items()},
        despesa={e: Decimal(v) for e, v in despesa["total"].items()},
        funcoes={(e, f): Decimal(v) for e, f, v in despesa["funcoes"]},
        cfem=cfem,
    )


def abrir_ciclo(pasta: Path) -> siconfi_brasil.Progresso:
    """RN-VPU-03: só um ciclo completo e com as finanças desde 2013 (versão 3) dá as linhas do Brasil."""
    progresso = siconfi_brasil.ler_progresso(pasta)
    if progresso is None or progresso.etapa != "completo":
        raise ValueError(
            "Ciclo da coleta do Brasil incompleto: as linhas do Brasil não podem sair (RN-ENT-12)"
        )
    if progresso.versao < siconfi_brasil.VERSAO_COM_FINANCAS:
        raise ValueError(
            "Ciclo da coleta do Brasil anterior às linhas do Brasil: espere o ciclo novo completar"
        )
    return progresso


def ler_municipios(
    pasta: Path, progresso: siconfi_brasil.Progresso
) -> Iterator[tuple[str, dict[int, FinancasAno]]]:
    """Um município por vez, com os anos em que entregou a DCA: o país inteiro não cabe com folga na memória."""
    candidatos = set(progresso.candidatos)
    for codigo, triagem in siconfi_brasil.ler_triagem(pasta):
        da_msc = _cfem(pasta, codigo, candidatos)
        anos = {}
        for texto, entrada in triagem["anos"].items():
            ano = int(texto)
            cfem = None
            if ano >= siconfi_cfem.PRIMEIRO_ANO_MSC:
                cfem = Decimal(0) if da_msc is None else da_msc.get(ano)
            anos[ano] = _ano(entrada["financas"], cfem)
        yield codigo, anos


def ler_estimativas(corpo: bytes, anos: list[int]) -> dict[int, dict[str, int]]:
    """RN-VPU-04, RN-FNT-19: a estimativa de cada município em cada ano; o que o SIDRA não traz fica de fora."""
    try:
        dados = json.loads(corpo)
        variavel = dados[0]
        series = variavel["resultados"][0]["series"]
        descricao = (str(variavel["id"]), variavel["variavel"], variavel["unidade"])
    except (ValueError, KeyError, IndexError, TypeError) as erro:
        raise ValueError("População: resposta do SIDRA inesperada para o país (RN-VPU-04)") from erro
    esperado = (populacao_ibge.VARIAVEL, populacao_ibge.NOME_VARIAVEL, populacao_ibge.UNIDADE_SIDRA)
    if len(dados) != 1 or len(variavel["resultados"]) != 1 or descricao != esperado:
        raise ValueError(f"População: variável ou unidade inesperada {descricao} (RN-VPU-04)")
    saida: dict[int, dict[str, int]] = {ano: {} for ano in anos}
    for serie in series:
        codigo = str(serie["localidade"]["id"])
        if set(serie["serie"]) != {str(a) for a in anos}:
            raise ValueError(f"População: {codigo}: anos diferentes dos pedidos (RN-VPU-04)")
        for texto, bruto in serie["serie"].items():
            valor = populacao_ibge.valor(bruto, f"{codigo} {texto}")[0]
            if valor is None:
                continue
            if codigo in saida[int(texto)]:
                raise ValueError(f"População: município {codigo} repetido (RN-FNT-19)")
            saida[int(texto)][codigo] = int(valor)
    return saida


def coletar_populacao(pasta: Path, primeiro_ano: int, buscar: Buscar = buscar_http) -> PopulacaoBrasil:
    """RN-IND-12, RN-FON-13: a população de todos os municípios, desde `primeiro_ano`, com os brutos guardados."""
    pasta.mkdir(parents=True, exist_ok=True)
    corpos: dict[str, bytes] = {}

    def baixar(nome: str, url: str) -> bytes:
        corpos[nome] = buscar(url)
        (pasta / nome).write_bytes(corpos[nome])
        return corpos[nome]

    periodos = populacao_ibge.ler_periodos(baixar("periodos.json", populacao_ibge.URL_PERIODOS))
    anos = sorted(int(a) for a in periodos if int(a) >= primeiro_ano)
    url_estimativa = URL_ESTIMATIVA.format(anos="%7C".join(map(str, anos)))
    urls = {
        ARQUIVO_ESTIMATIVA: url_estimativa,
        **{
            u.rsplit("/", 1)[1]: u
            for u in (
                populacao_ibge.URL_CENSO,
                populacao_ibge.URL_RELACAO,
                populacao_ibge.URL_RELACAO_BRASIL,
            )
        },
    }
    censo, relacao, relacao_brasil = list(urls)[1:]
    for nome, url in urls.items():
        baixar(nome, url)
    da_relacao = ler_relacao_do_pais(corpos[relacao], populacao_ibge.TITULO_RELACAO, "relação de 2023")
    municipios = ler_estimativas(corpos[ARQUIVO_ESTIMATIVA], anos)
    municipios[2022] = ler_censo_do_pais(
        corpos[censo], "Censo 2022", {c: (uf, nome) for c, (uf, nome, _) in da_relacao.items()}
    )
    municipios[2023] = {c: pessoas for c, (_, _, pessoas) in da_relacao.items()}
    hashes = {n: hashlib.sha256(c).hexdigest() for n, c in corpos.items()}
    indice = {
        "coletado_em": datetime.now(UTC).isoformat(),
        "arquivos": {n: {"url": u, "sha256": hashes[n]} for n, u in urls.items()},
        "filtros": {
            "agregado": "6579",
            "variavel": populacao_ibge.VARIAVEL,
            "nivel": "N6[all]",
            "anos": anos,
        },
    }
    (pasta / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")
    return PopulacaoBrasil(
        municipios=dict(sorted(municipios.items())),
        totais={
            2022: ler_censo_brasil(corpos[censo], "Censo 2022"),
            2023: ler_relacao_brasil(
                corpos[relacao_brasil], populacao_ibge.TITULO_RELACAO_BRASIL, "relação de 2023"
            ),
        },
        avisos=dict(populacao_ibge.AVISOS_CENSITARIA),
        arquivos={n: hashes[n] for n in urls},
    )
