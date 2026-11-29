"""Fonte SICONFI: despesa por função da DCA e as referências do mesmo município (RN-FNT-04).

De 2019 em diante, a mesma MSC e a DCA, Anexo I-C, alimentam também a CFEM declarada pelo município
(`siconfi_cfem`, RN-CFE-24, revisão de 28/11/2026).

Baixa da API pública do Tesouro (sem chave) a DCA Anexo I-E, o RREO Anexo 2 do 6º bimestre, a MSC de
dezembro e o extrato de entregas dos 12 municípios (RN-TER-01), do exercício de 2013 até o ano corrente,
sem fixar o último ano (RN-TMP-01). Cada resposta é guardada comprimida, com o SHA-256 do corpo HTTP, num
índice de proveniência (RN-FON-13, RN-FON-14, RN-TMP-18, exceção de 25/11/2026). Chave esperada ausente,
exercício ou ente diferentes do pedido e conta desconhecida falham de forma explícita (RN-VPU-04).

Dinheiro em `Decimal` (RN-CFE-11); município sem linha fica ausente, nunca zero (RN-MOD-10). Não confere,
não aprova nem publica: isso é da validação.
"""

import gzip
import hashlib
import json
import re
import time
import unicodedata
from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from observatorio.fontes import siconfi_cfem
from observatorio.modelo.lote import Entrega, LinhaReferencia, LoteDespesa, MunicipioComparacao, ReceitaDca
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS

API = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
PRIMEIRO_ANO = 2013  # RN-FNT-04 e RN-TMP-15: a série começa em 2013
LIMITE = 5000
VERSAO_TRATAMENTO = "1.0.0"
FONTE = "SICONFI, DCA Anexo I-E"

ESTAGIOS_DCA = {
    "Despesas Empenhadas": "empenhada",
    "Despesas Liquidadas": "liquidada",
    "Despesas Pagas": "paga",
}
ESTAGIOS_RREO = {
    "DESPESAS EMPENHADAS ATÉ O BIMESTRE": "empenhada",
    "DESPESAS LIQUIDADAS ATÉ O BIMESTRE": "liquidada",
}
INDICADORES = {estagio: f"despesa_funcao_{estagio}" for estagio in ESTAGIOS_DCA.values()}
CONTA_PAGA_MSC = "622130400"  # crédito empenhado liquidado pago (RN-CFE-24, mapeamento de 19/11/2026)
MODALIDADE_INTRA = "91"
SEM_FUNCAO = "sem_funcao"  # linha da MSC sem função nem subfunção

# Entregas que mudam o lote: DCA, RREO do 6º bimestre e MSC de dezembro (RN-TMP-04).
ENTREGAVEIS = {
    "Balanço Anual (DCA)": None,
    "Relatório Resumido de Execução Orçamentária": 6,
    "MSC Agregada": 12,
}

# Colunas esperadas de cada resposta (RN-VPU-04). A API devolve mais campos; estes são os que o lote usa.
CHAVES = {
    "dca": ("exercicio", "cod_ibge", "anexo", "coluna", "cod_conta", "conta", "valor"),
    "rreo": ("exercicio", "cod_ibge", "anexo", "rotulo", "coluna", "conta", "valor", "periodo"),
    "msc_orcamentaria": (
        "exercicio",
        "cod_ibge",
        "mes_referencia",
        "conta_contabil",
        "funcao",
        "subfuncao",
        "natureza_despesa",
        "natureza_conta",
        "valor",
        "fonte_recursos",
        "natureza_receita",
    ),
    "entes": ("cod_ibge", "ente", "uf", "esfera"),
    "extrato_entregas": (
        "exercicio",
        "cod_ibge",
        "entregavel",
        "periodo",
        "instituicao",
        "status_relatorio",
        "data_status",
    ),
}

FUNCAO = re.compile(r"^(\d{2}) - (.+)$")
SUBFUNCAO = re.compile(r"^(\d{2})\.(\d{3}) - (.+)$")
DEMAIS = re.compile(r"^FU(\d{2}) - (Demais Subfun.+)$")

Buscar = Callable[[str], bytes]


TENTATIVAS_LIMITE = 8  # HTTP 429: o SICONFI limita o ritmo; a coleta do Pará faz ~3 mil consultas
ESPERA_MAXIMA = 300


def _espera_429(erro: HTTPError, tentativa: int) -> float:
    """Segundos até tentar de novo após HTTP 429: o `Retry-After` da resposta ou 15 s dobrando, até 5 min."""
    pedido = erro.headers.get("Retry-After") if erro.headers else None
    if pedido and pedido.strip().isdigit():
        return min(float(pedido), ESPERA_MAXIMA)
    return float(min(15 * 2**tentativa, ESPERA_MAXIMA))


def buscar_http(url: str) -> bytes:
    """GET com User-Agent; três tentativas em erro de rede ou 5xx, oito em HTTP 429. Outro HTTP falha na hora."""
    falhas, limites = 0, 0
    while True:
        requisicao = Request(url, headers={"User-Agent": "Mozilla/5.0 ObservatorioCFEM/1.0"})
        try:
            with urlopen(requisicao, timeout=240) as resposta:
                corpo: bytes = resposta.read()
                return corpo
        except HTTPError as erro:
            if erro.code == 429 and limites < TENTATIVAS_LIMITE - 1:
                time.sleep(_espera_429(erro, limites))
                limites += 1
                continue
            if erro.code < 500 or falhas == 2:
                raise ValueError(f"SICONFI respondeu HTTP {erro.code} em {url}") from erro
        except (URLError, TimeoutError) as erro:
            if falhas == 2:
                raise ValueError(f"SICONFI inacessível em {url}: {erro}") from erro
        falhas += 1
        time.sleep(5 * falhas)


class Arquivo:
    """Guarda cada resposta comprimida e monta o índice de proveniência (RN-FON-13, RN-TMP-18)."""

    def __init__(self, pasta: Path, buscar: Buscar) -> None:
        self.pasta = pasta
        self.buscar = buscar
        self.indice: list[dict[str, object]] = []
        pasta.mkdir(parents=True, exist_ok=True)

    def gravar_indice(self, coletado_em: str) -> bytes:
        """`indice.json`: URL, SHA-256 do corpo e tamanho de cada resposta guardada (RN-FON-13)."""
        indice = {
            "fonte": "SICONFI (API pública do Tesouro Nacional)",
            "api": API,
            "coletado_em": coletado_em,
            "respostas": self.indice,
        }
        conteudo = json.dumps(indice, ensure_ascii=False, indent=1).encode()
        (self.pasta / "indice.json").write_bytes(conteudo)
        return conteudo

    def consultar(self, rota: str, parametros: dict[str, object]) -> list[dict[str, Any]]:
        """Lê todas as páginas (`hasMore`) e confere o contrato de cada uma."""
        itens: list[dict[str, Any]] = []
        deslocamento = 0
        while True:
            consulta = {**parametros, "offset": deslocamento, "limit": LIMITE}
            url = f"{API}/{rota}?{urlencode(consulta)}"
            corpo = self.buscar(url)
            resumo = hashlib.sha256(corpo).hexdigest()
            nome = f"{rota}-{len(self.indice):05d}.json.gz"
            (self.pasta / nome).write_bytes(gzip.compress(corpo, mtime=0))
            self.indice.append({"arquivo": nome, "url": url, "sha256": resumo, "bytes": len(corpo)})
            try:
                pagina = json.loads(corpo)
            except ValueError as erro:
                raise ValueError(f"SICONFI devolveu JSON inválido em {url}") from erro
            if (
                not isinstance(pagina, dict)
                or not isinstance(pagina.get("items"), list)
                or not isinstance(pagina.get("hasMore"), bool)
            ):
                raise ValueError(f"Paginação do SICONFI alterada em {rota} (RN-VPU-04)")  # noqa: TRY004
            for item in pagina["items"]:
                _conferir_item(rota, item, parametros)
            itens.extend(pagina["items"])
            if not pagina["hasMore"]:
                return itens
            if not pagina["items"] or deslocamento > 200_000:
                raise ValueError(f"Paginação do SICONFI inconsistente em {rota}")
            deslocamento += len(pagina["items"])


def _conferir_item(rota: str, item: object, parametros: dict[str, object]) -> None:
    """RN-VPU-04: chaves esperadas presentes e o mesmo ente e exercício do pedido."""
    if not isinstance(item, dict):
        raise ValueError(f"Linha do SICONFI não é objeto em {rota}")  # noqa: TRY004
    faltantes = [c for c in CHAVES[rota] if c not in item]
    if faltantes:
        raise ValueError(f"Layout do SICONFI alterado em {rota}: faltam {', '.join(faltantes)} (RN-VPU-04)")
    if "id_ente" not in parametros:
        return  # cadastro de entes: não é de um ente nem de um exercício
    ano = parametros.get("an_exercicio", parametros.get("an_referencia"))
    if str(item["cod_ibge"]) != str(parametros["id_ente"]) or str(item["exercicio"]) != str(ano):
        raise ValueError(f"SICONFI devolveu ente ou exercício diferente do pedido em {rota}")


def _decimal(valor: object, onde: str) -> Decimal:
    """Valor da API em `Decimal`, sem passar por float (RN-CFE-11)."""
    if isinstance(valor, bool) or not isinstance(valor, int | float | str):
        raise ValueError(f"Valor não numérico em {onde} (RN-VPU-04)")  # noqa: TRY004
    try:
        numero = Decimal(str(valor))
    except InvalidOperation as erro:
        raise ValueError(f"Valor não numérico em {onde} (RN-VPU-04)") from erro
    if not numero.is_finite():
        raise ValueError(f"Valor não finito em {onde}")
    return numero.quantize(Decimal("0.01"))


def normalizar(texto: str) -> str:
    """Compara contas de publicações diferentes: sem acento, caixa, espaço nem pontuação."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sem_acento.lower() if c.isalnum())


def classificar_conta(conta: str) -> tuple[str, str] | None:
    """Conta da DCA → (categoria, nome). `None` para a linha intraorçamentária, que fica fora.

    RN-FNT-04: o total "Despesas (Exceto Intraorçamentárias)" vira `total` (2013 grafa "Intra-Orçamentárias");
    funções `FF`, subfunções `FF.SSS` e "FUxx - Demais Subfunções" `FF.demais`. Conta desconhecida é layout
    novo e falha (RN-VPU-04).
    """
    chave = normalizar(conta)
    if chave == "despesasexcetointraorcamentarias":
        return "total", conta
    if chave == "despesasintraorcamentarias":
        return None
    if m := SUBFUNCAO.match(conta):
        return f"{m[1]}.{m[2]}", m[3]
    if m := FUNCAO.match(conta):
        return m[1], m[2]
    if m := DEMAIS.match(conta):
        return f"{m[1]}.demais", m[2]
    raise ValueError(f"Conta desconhecida na DCA: {conta!r} (RN-VPU-04)")


def _anexo_dca(ano: int) -> str:
    """De 2014 em diante `DCA-Anexo I-E`; em 2013, `Anexo I-E` (RN-FNT-04)."""
    return "Anexo I-E" if ano == 2013 else "DCA-Anexo I-E"


def consultar_entregas(
    arquivo: Arquivo, anos: Iterable[int], municipios: Iterable[str] = MUNICIPIOS
) -> tuple[Entrega, ...]:
    """Extrato das entregas que alimentam o lote, por município e exercício (RN-TMP-04)."""
    entregas: list[Entrega] = []
    for ano in anos:
        for codigo in municipios:
            for item in arquivo.consultar("extrato_entregas", {"id_ente": codigo, "an_referencia": ano}):
                nome = str(item["entregavel"])
                if nome not in ENTREGAVEIS:
                    continue
                periodo = int(item["periodo"]) if item["periodo"] is not None else None
                if ENTREGAVEIS[nome] is not None and periodo != ENTREGAVEIS[nome]:
                    continue
                entregas.append(
                    Entrega(
                        municipio_id=codigo,
                        ano=ano,
                        entregavel=nome,
                        periodo=periodo,
                        instituicao=str(item["instituicao"]),
                        status=item["status_relatorio"],
                        data_status=str(item["data_status"]),
                    )
                )
    return tuple(sorted(entregas, key=lambda e: (e.municipio_id, e.ano, e.entregavel, e.instituicao)))


def _parametros_msc(codigo: str, ano: int) -> dict[str, object]:
    """MSC de dezembro, matriz consolidada, saldo final da classe 6 (orçamentária)."""
    return {
        "id_ente": codigo,
        "an_referencia": ano,
        "me_referencia": 12,
        "co_tipo_matriz": "MSCC",
        "classe_conta": 6,
        "id_tv": "ending_balance",
    }


def anos_da_serie(agora: datetime | None = None) -> tuple[int, ...]:
    """De 2013 ao ano corrente; os anos ainda sem entrega simplesmente não têm linha (RN-TMP-01)."""
    return tuple(range(PRIMEIRO_ANO, (agora or datetime.now(UTC)).year + 1))


def coletar(
    pasta: Path,
    buscar: Buscar = buscar_http,
    anos: Iterable[int] | None = None,
    municipios: Iterable[str] = MUNICIPIOS,
    entregas: tuple[Entrega, ...] | None = None,
    uf_comparacao: str | None = siconfi_cfem.UF_COMPARACAO,
) -> LoteDespesa:
    """Baixa DCA, RREO, MSC e entregas, guarda o bruto e converte a DCA em observações não conferidas.

    Com `uf_comparacao`, baixa também, de 2019 em diante, a MSC de dezembro e a DCA (Anexos I-E e I-C) dos
    outros municípios da UF, para as médias da comparação do gasto da CFEM (RN-CFE-24, decisão de
    28/11/2026). Deles nada é publicado individualmente.
    """
    coletado_em = datetime.now(UTC).isoformat()
    lista_anos = tuple(anos) if anos is not None else anos_da_serie()
    lista_municipios = tuple(municipios)
    arquivo = Arquivo(pasta, buscar)
    if entregas is None:
        entregas = consultar_entregas(arquivo, lista_anos, lista_municipios)
    dca_por_chave: dict[tuple[str, int], list[dict[str, Any]]] = {}
    rreo: list[LinhaReferencia] = []
    msc: dict[tuple[str, int], dict[str, Decimal]] = {}
    msc_cfem: dict[tuple[str, int], siconfi_cfem.MscReduzida] = {}
    receita_dca: dict[tuple[str, int], ReceitaDca] = {}
    alertas_natureza: dict[tuple[str, int], tuple[str, ...]] = {}
    linhas_lidas = 0
    for ano in lista_anos:
        for codigo in lista_municipios:
            dca = arquivo.consultar(
                "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": _anexo_dca(ano)}
            )
            linhas_lidas += len(dca)
            if dca:
                dca_por_chave[(codigo, ano)] = dca
            parametros_rreo = {
                "an_exercicio": ano,
                "nr_periodo": 6,
                "co_tipo_demonstrativo": "RREO",
                "no_anexo": "RREO-Anexo 02",
                "id_ente": codigo,
            }
            for item in arquivo.consultar("rreo", parametros_rreo):
                linhas_lidas += 1
                estagio = _estagio_rreo(str(item["coluna"]))
                if estagio is None or not normalizar(str(item["rotulo"])).startswith(
                    "totaldasdespesasexcetointra"
                ):
                    continue
                rreo.append(
                    LinhaReferencia(codigo, ano, estagio, str(item["conta"]), _decimal(item["valor"], "RREO"))
                )
            itens_msc = arquivo.consultar("msc_orcamentaria", _parametros_msc(codigo, ano))
            linhas_lidas += len(itens_msc)
            pagas = somar_msc(itens_msc)
            if pagas:
                msc[(codigo, ano)] = pagas
            if ano < siconfi_cfem.PRIMEIRO_ANO_MSC:
                continue
            # CFEM declarada (RN-CFE-24, revisão de 28/11/2026): a mesma MSC por fonte de recursos e a
            # receita de CFEM da DCA, Anexo I-C, que é a referência dela.
            if itens_msc:
                msc_cfem[(codigo, ano)] = siconfi_cfem.reduzir_msc(itens_msc, f"{codigo}/{ano}")
            itens_ic = arquivo.consultar(
                "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": "DCA-Anexo I-C"}
            )
            linhas_lidas += len(itens_ic)
            if alertas := siconfi_cfem.alertas_natureza(itens_ic):
                alertas_natureza[(codigo, ano)] = alertas
            receita = siconfi_cfem.receita_dca(itens_ic, f"{codigo}/{ano}")
            if receita is not None:
                receita_dca[(codigo, ano)] = receita
    observacoes, intra = converter_dca(dca_por_chave, entregas, coletado_em)
    cfem, identificacao = siconfi_cfem.converter(msc_cfem, entregas, coletado_em)
    comparacao: dict[tuple[str, int], MunicipioComparacao] = {}
    if uf_comparacao:
        entes = {
            str(item["cod_ibge"]): str(item["ente"])
            for item in arquivo.consultar("entes", {})
            if item["uf"] == uf_comparacao and item["esfera"] == "M"
        }
        linhas_lidas += len(entes)
        for codigo, nome in sorted(entes.items()):
            msc_m: dict[int, siconfi_cfem.MscReduzida] = {}
            dca_m: dict[int, list[dict[str, Any]]] = {}
            receitas_m: dict[int, ReceitaDca] = {}
            for ano in (a for a in lista_anos if a >= siconfi_cfem.PRIMEIRO_ANO_MSC):
                if codigo in lista_municipios:
                    if (codigo, ano) in msc_cfem:
                        msc_m[ano] = msc_cfem[(codigo, ano)]
                    dca_m[ano] = dca_por_chave.get((codigo, ano), [])
                    if (codigo, ano) in receita_dca:
                        receitas_m[ano] = receita_dca[(codigo, ano)]
                    continue
                itens = arquivo.consultar("msc_orcamentaria", {**_parametros_msc(codigo, ano)})
                linhas_lidas += len(itens)
                if itens:
                    msc_m[ano] = siconfi_cfem.reduzir_msc(itens, f"{codigo}/{ano}")
                dca_m[ano] = arquivo.consultar(
                    "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": _anexo_dca(ano)}
                )
                itens_ic = arquivo.consultar(
                    "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": "DCA-Anexo I-C"}
                )
                linhas_lidas += len(dca_m[ano]) + len(itens_ic)
                if (receita := siconfi_cfem.receita_dca(itens_ic, f"{codigo}/{ano}")) is not None:
                    receitas_m[ano] = receita
            for ano, dados in siconfi_cfem.comparacao(codigo, nome, msc_m, dca_m, receitas_m).items():
                comparacao[(codigo, ano)] = dados
    arquivo.gravar_indice(coletado_em)
    # Edição do lote: o conjunto de corpos HTTP lidos, sem a data da coleta (o mesmo dado dá o mesmo SHA).
    sha = hashlib.sha256(json.dumps([(r["url"], r["sha256"]) for r in arquivo.indice]).encode()).hexdigest()
    return LoteDespesa(
        observacoes=observacoes,
        rreo=tuple(rreo),
        msc=msc,
        entregas=entregas,
        anos=lista_anos,
        bruto=pasta,
        sha256=sha,
        coletado_em=coletado_em,
        origem=API,
        respostas=len(arquivo.indice),
        linhas_lidas=linhas_lidas,
        intraorcamentarias=intra,
        cfem=cfem,
        identificacao_cfem=identificacao,
        receita_dca_cfem=receita_dca,
        alertas_natureza=alertas_natureza,
        comparacao=comparacao,
        filtros={
            "municipios": list(lista_municipios),
            "anos": [min(lista_anos), max(lista_anos)] if lista_anos else [],
            "dca": "Anexo I-E, colunas Despesas Empenhadas, Liquidadas e Pagas",
            "rreo": "RREO-Anexo 02, 6º bimestre, seção exceto intraorçamentárias, empenhadas e liquidadas até o bimestre",
            "msc": f"MSCC de dezembro, saldo final, classe 6, conta {CONTA_PAGA_MSC} sem a modalidade 91",
            "cfem": (
                f"De {siconfi_cfem.PRIMEIRO_ANO_MSC} em diante: MSC de dezembro, receita realizada (6.2.1.2) e "
                "despesa (6.2.2.1.3.01 a .07, sem a modalidade 91) por fonte de recursos; fonte da CFEM com pureza "
                f"de ao menos 95% nas naturezas {', '.join(siconfi_cfem.NATUREZAS_CFEM)}; DCA Anexo I-C, "
                "receitas brutas realizadas, como referência da receita"
            ),
        },
    )


def _estagio_rreo(coluna: str) -> str | None:
    texto = normalizar(coluna)
    for prefixo, estagio in ESTAGIOS_RREO.items():
        if texto.startswith(normalizar(prefixo)):
            return estagio
    return None


def somar_msc(itens: list[dict[str, Any]]) -> dict[str, Decimal]:
    """Despesa paga da MSC por função (`FF`) e subfunção (`FF.SSS`), sem intraorçamentária.

    Linha sem função ou subfunção soma em `sem_funcao`. Natureza C soma e D subtrai; a modalidade (3º e 4º dígitos da natureza da despesa) 91 fica fora,
    como na DCA "exceto intraorçamentárias".
    """
    saida: dict[str, Decimal] = defaultdict(Decimal)
    for item in itens:
        if item["conta_contabil"] != CONTA_PAGA_MSC or str(item["mes_referencia"]) != "12":
            continue
        if str(item["natureza_despesa"] or "")[2:4] == MODALIDADE_INTRA:
            continue
        if item["natureza_conta"] not in ("C", "D"):
            raise ValueError("Linha da MSC sem natureza da conta (RN-VPU-04)")
        valor = _decimal(item["valor"], "MSC")
        sinal = 1 if item["natureza_conta"] == "C" else -1
        if not item["funcao"] or not item["subfuncao"]:
            # Dado do município, não layout: a linha não cabe em função nenhuma e torna a referência
            # divergente da DCA; o município e exercício ficam fora, com o motivo (RN-FNT-04).
            saida[SEM_FUNCAO] += sinal * valor
            continue
        saida[str(item["funcao"])] += sinal * valor
        saida[f"{item['funcao']}.{item['subfuncao']}"] += sinal * valor
    return dict(saida)


def converter_dca(
    dca: dict[tuple[str, int], list[dict[str, Any]]], entregas: Iterable[Entrega], coletado_em: str
) -> tuple[tuple[Observacao, ...], int]:
    """Linhas da DCA → observações por estágio e categoria; a edição é o status e a data da entrega."""
    edicoes = {
        (e.municipio_id, e.ano): f"DCA {e.status or 'sem status'} {e.data_status}"
        for e in entregas
        if e.entregavel == "Balanço Anual (DCA)"
    }
    observacoes: list[Observacao] = []
    intra = 0
    for (codigo, ano), itens in sorted(dca.items(), key=lambda par: par[0]):
        for item in itens:
            estagio = ESTAGIOS_DCA.get(str(item["coluna"]))
            if estagio is None:
                continue  # inscrição de restos a pagar: fora do indicador
            classe = classificar_conta(str(item["conta"]))
            if classe is None:
                intra += 1
                continue
            categoria, nome = classe
            valor = _decimal(item["valor"], f"DCA {codigo}/{ano}")
            observacoes.append(
                Observacao(
                    indicador=INDICADORES[estagio],
                    municipio_id=codigo,
                    municipio_nome=MUNICIPIOS[codigo],
                    nivel_territorial="município",
                    ano=ano,
                    mes=None,
                    valor=valor,
                    unidade="BRL nominal",
                    natureza_valor="zero real" if valor == 0 else "informado",
                    estado_validacao="provisório",
                    fonte=FONTE,
                    edicao_fonte=edicoes.get((codigo, ano)),
                    atualizado_em=coletado_em,
                    versao_tratamento=VERSAO_TRATAMENTO,
                    categoria=categoria,
                    categoria_nome=nome,
                )
            )
    return tuple(observacoes), intra
