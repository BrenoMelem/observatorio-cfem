"""Fonte SICONFI: despesa por função da DCA e as referências do mesmo município (RN-FNT-04).

De 2019 em diante, a mesma MSC e a DCA, Anexo I-C, alimentam também a CFEM declarada pelo município
(`siconfi_cfem`, RN-CFE-24, revisões de 28/11/2026 e 05/12/2026): no ano corrente, a MSC do último mês
disponível; num ano encerrado sem a MSC de dezembro, a de novembro ou outubro; a distribuição da ANM, quando
informada, classifica produtores e não produtores (`anm_distribuicao`).

Nos anos encerrados, a DCA, Anexos I-C e I-D, e o RREO do 6º bimestre, Anexos 1 e 3, dão também a receita
corrente (bruta e líquida do FUNDEB), a cota-parte do ICMS e o investimento pago (`siconfi_receitas`,
RN-ENT-12, decisões de 15/11, 20/11 e 05/12/2026), e a composição da receita (impostos próprios, IPTU, ISSQN e
FPM; RN-IND-14, 26/12/2026).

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
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from pathlib import Path
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from observatorio.fontes import anm_distribuicao, siconfi_cfem, siconfi_receitas
from observatorio.modelo.lote import (
    Entrega,
    LinhaReferencia,
    LoteDespesa,
    MunicipioComparacao,
    ReceitaDca,
    ReferenciaReceita,
)
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MINERADORES_DO_PARA_SEM_FOCO, MUNICIPIOS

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

# Entregas que mudam o lote: DCA, RREO do 6º bimestre e MSC de dezembro (RN-TMP-04); no ano corrente, a MSC
# de qualquer mês, porque a CFEM declarada sai com o último mês disponível (RN-TMP-02, 05/12/2026).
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


MUNICIPIO_REFERENCIA_MES = "1505536"  # Parauapebas: o último mês da MSC do ano corrente, como no notebook
RECUO_MESES = 3  # o mês pedido e até dois antes (dezembro, novembro, outubro; RN-CFE-24, 05/12/2026)
TENTATIVAS_REDE = 5  # erro de rede ou 5xx
TENTATIVAS_LIMITE = 8  # HTTP 429: o SICONFI limita o ritmo; a coleta do Pará faz ~3 mil consultas
ESPERA_MAXIMA = 300


def _espera_429(erro: HTTPError, tentativa: int) -> float:
    """Segundos até tentar de novo após HTTP 429: o `Retry-After` da resposta ou 15 s dobrando, até 5 min."""
    pedido = erro.headers.get("Retry-After") if erro.headers else None
    if pedido and pedido.strip().isdigit():
        return min(float(pedido), ESPERA_MAXIMA)
    return float(min(15 * 2**tentativa, ESPERA_MAXIMA))


def buscar_http(url: str) -> bytes:
    """GET com User-Agent; cinco tentativas em erro de rede ou 5xx, oito em HTTP 429. Outro HTTP falha na hora.

    Erro de rede inclui a conexão fechada sem resposta e a resposta incompleta (05/12/2026: uma coleta caiu
    inteira por `RemoteDisconnected`, que não é `URLError`). A espera dobra a cada falha: 5, 10, 20 e 40 s.
    """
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
            if erro.code < 500 or falhas == TENTATIVAS_REDE - 1:
                raise ValueError(f"SICONFI respondeu HTTP {erro.code} em {url}") from erro
        except (URLError, TimeoutError, ConnectionError, HTTPException) as erro:
            if falhas == TENTATIVAS_REDE - 1:
                raise ValueError(f"SICONFI inacessível em {url}: {erro!r}") from erro
        time.sleep(5 * 2**falhas)
        falhas += 1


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

    def _guardar(self, rota: str, url: str, corpo: bytes) -> None:
        nome = f"{rota}-{len(self.indice):05d}.json.gz"
        (self.pasta / nome).write_bytes(gzip.compress(corpo, mtime=0))
        self.indice.append(
            {"arquivo": nome, "url": url, "sha256": hashlib.sha256(corpo).hexdigest(), "bytes": len(corpo)}
        )

    def sondar(self, rota: str, parametros: dict[str, object]) -> bool:
        """Uma página de uma linha: diz se a consulta tem dado, sem baixar tudo (guardada no índice)."""
        return sondar_pagina(self.buscar, rota, parametros, self._guardar)

    def consultar(self, rota: str, parametros: dict[str, object]) -> list[dict[str, Any]]:
        """Lê todas as páginas (`hasMore`) e confere o contrato de cada uma."""
        return ler_paginas(self.buscar, rota, parametros, self._guardar)


class Consulta(Protocol):
    """O que a leitura da MSC precisa de quem consulta a API: `Arquivo` ou o leitor da coleta do Brasil."""

    def consultar(self, rota: str, parametros: dict[str, object]) -> list[dict[str, Any]]: ...

    def sondar(self, rota: str, parametros: dict[str, object]) -> bool: ...


Guardar = Callable[[str, str, bytes], None]  # rota, URL e corpo HTTP de cada página lida


def _pagina(rota: str, url: str, corpo: bytes) -> dict[str, Any]:
    try:
        pagina = json.loads(corpo)
    except ValueError as erro:
        raise ValueError(f"SICONFI devolveu JSON inválido em {url}") from erro
    if not isinstance(pagina, dict) or not isinstance(pagina.get("items"), list):
        raise ValueError(f"Paginação do SICONFI alterada em {rota} (RN-VPU-04)")  # noqa: TRY004
    return pagina


def sondar_pagina(
    buscar: Buscar, rota: str, parametros: dict[str, object], guardar: Guardar | None = None
) -> bool:
    """Uma página de uma linha: diz se a consulta tem dado, sem baixar tudo."""
    url = f"{API}/{rota}?{urlencode({**parametros, 'offset': 0, 'limit': 1})}"
    corpo = buscar(url)
    if guardar is not None:
        guardar(rota, url, corpo)
    return bool(_pagina(rota, url, corpo)["items"])


def ler_paginas(
    buscar: Buscar, rota: str, parametros: dict[str, object], guardar: Guardar | None = None
) -> list[dict[str, Any]]:
    """Lê todas as páginas (`hasMore`) e confere o contrato de cada linha (RN-VPU-04)."""
    itens: list[dict[str, Any]] = []
    deslocamento = 0
    while True:
        consulta = {**parametros, "offset": deslocamento, "limit": LIMITE}
        url = f"{API}/{rota}?{urlencode(consulta)}"
        corpo = buscar(url)
        if guardar is not None:
            guardar(rota, url, corpo)
        pagina = _pagina(rota, url, corpo)
        if not isinstance(pagina.get("hasMore"), bool):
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
    arquivo: Arquivo,
    anos: Iterable[int],
    municipios: Iterable[str] = MUNICIPIOS,
    ano_corrente: int | None = None,
) -> tuple[Entrega, ...]:
    """Extrato das entregas que alimentam o lote, por município e exercício (RN-TMP-04, RN-TMP-02)."""
    corrente = ano_corrente or datetime.now(UTC).year
    entregas: list[Entrega] = []
    for ano in anos:
        for codigo in municipios:
            for item in arquivo.consultar("extrato_entregas", {"id_ente": codigo, "an_referencia": ano}):
                nome = str(item["entregavel"])
                if nome not in ENTREGAVEIS:
                    continue
                periodo = int(item["periodo"]) if item["periodo"] is not None else None
                mensal_corrente = nome == "MSC Agregada" and ano == corrente
                if ENTREGAVEIS[nome] is not None and periodo != ENTREGAVEIS[nome] and not mensal_corrente:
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


def parametros_msc(codigo: str, ano: int, mes: int = 12) -> dict[str, object]:
    """MSC do mês (dezembro por padrão), matriz consolidada, saldo final da classe 6 (orçamentária)."""
    return {
        "id_ente": codigo,
        "an_referencia": ano,
        "me_referencia": mes,
        "co_tipo_matriz": "MSCC",
        "classe_conta": 6,
        "id_tv": "ending_balance",
    }


def parametros_rreo(codigo: str, ano: int, anexo: str) -> dict[str, object]:
    """RREO do 6º bimestre, que cobre o exercício inteiro."""
    return {
        "an_exercicio": ano,
        "nr_periodo": 6,
        "co_tipo_demonstrativo": "RREO",
        "no_anexo": anexo,
        "id_ente": codigo,
    }


def anos_da_serie(agora: datetime | None = None) -> tuple[int, ...]:
    """De 2013 ao ano corrente; os anos ainda sem entrega simplesmente não têm linha (RN-TMP-01)."""
    return tuple(range(PRIMEIRO_ANO, (agora or datetime.now(UTC)).year + 1))


def ultimo_mes_msc(arquivo: Consulta, ano: int, codigo: str = MUNICIPIO_REFERENCIA_MES) -> int | None:
    """Último mês com MSC no ano, pela MSC de Parauapebas, como o notebook (RN-CFE-24, 05/12/2026)."""
    for mes in range(12, 0, -1):
        if arquivo.sondar("msc_orcamentaria", parametros_msc(codigo, ano, mes)):
            return mes
    return None


def msc_com_recuo(
    arquivo: Consulta, codigo: str, ano: int, mes: int, dezembro: list[dict[str, Any]] | None = None
) -> siconfi_cfem.MscReduzida | None:
    """A MSC do mês pedido ou, se o município não a enviou, de até dois meses antes (RN-CFE-24, 05/12/2026).

    `dezembro` reaproveita a MSC de dezembro já baixada para a conferência da despesa paga.
    """
    for tentativa in range(mes, max(0, mes - RECUO_MESES), -1):
        if tentativa == 12 and dezembro is not None:
            itens = dezembro
        else:
            itens = arquivo.consultar("msc_orcamentaria", parametros_msc(codigo, ano, tentativa))
        if itens:
            return siconfi_cfem.reduzir_msc(itens, f"{codigo}/{ano}/{tentativa:02d}", tentativa)
    return None


def populacoes(
    dca: dict[tuple[str, int], int], cadastro: dict[str, int], chaves: Iterable[tuple[str, int]]
) -> dict[tuple[str, int], int]:
    """RN-IND-12 (exceções de 28/11 e 05/12/2026): a população da DCA do ano; senão a da DCA do ano mais
    próximo; senão a do cadastro de entes do SICONFI."""
    anos_por_municipio: dict[str, list[int]] = defaultdict(list)
    for codigo, ano in dca:
        anos_por_municipio[codigo].append(ano)
    saida: dict[tuple[str, int], int] = {}
    for codigo, ano in chaves:
        if (codigo, ano) in dca:
            saida[(codigo, ano)] = dca[(codigo, ano)]
        elif anos := anos_por_municipio.get(codigo):
            saida[(codigo, ano)] = dca[(codigo, min(anos, key=lambda a: (abs(a - ano), a)))]
        elif codigo in cadastro:
            saida[(codigo, ano)] = cadastro[codigo]
    return saida


def coletar(
    pasta: Path,
    buscar: Buscar = buscar_http,
    anos: Iterable[int] | None = None,
    municipios: Iterable[str] = MUNICIPIOS,
    entregas: tuple[Entrega, ...] | None = None,
    uf_comparacao: str | None = siconfi_cfem.UF_COMPARACAO,
    distribuicao_anm: Path | None = None,
    ano_corrente: int | None = None,
) -> LoteDespesa:
    """Baixa DCA, RREO, MSC e entregas, guarda o bruto e converte a DCA em observações não conferidas.

    Com `uf_comparacao`, baixa também, de 2019 em diante, a MSC e a DCA (Anexos I-E e I-C) dos outros
    municípios da UF, para as médias da comparação do gasto da CFEM (RN-CFE-24, decisão de 28/11/2026). Deles
    nada é publicado individualmente. Com `distribuicao_anm` (o `distribuicao.csv.gz` da Release `anm-*`),
    classifica produtores e não produtores (05/12/2026).
    """
    coletado_em = datetime.now(UTC).isoformat()
    corrente = ano_corrente or datetime.now(UTC).year
    lista_anos = tuple(anos) if anos is not None else anos_da_serie()
    lista_municipios = tuple(municipios)
    arquivo = Arquivo(pasta, buscar)
    if entregas is None:
        entregas = consultar_entregas(arquivo, lista_anos, lista_municipios, corrente)
    dca_por_chave: dict[tuple[str, int], list[dict[str, Any]]] = {}
    rreo: list[LinhaReferencia] = []
    msc: dict[tuple[str, int], dict[str, Decimal]] = {}
    dezembro: dict[tuple[str, int], list[dict[str, Any]]] = {}
    dca_ic: dict[tuple[str, int], list[dict[str, Any]]] = {}
    alertas_natureza: dict[tuple[str, int], tuple[str, ...]] = {}
    valores_receitas: dict[tuple[str, int], siconfi_receitas.ValoresDca] = {}
    referencias_receitas: dict[tuple[str, int, str], ReferenciaReceita] = {}
    investimento_despesa: dict[tuple[str, int], tuple[Decimal, Decimal]] = {}
    linhas_lidas = 0
    anos_cfem = tuple(a for a in lista_anos if siconfi_cfem.PRIMEIRO_ANO_MSC <= a <= corrente)
    mes_corrente = ultimo_mes_msc(arquivo, corrente) if corrente in anos_cfem else None

    def mes_maximo(ano: int) -> int | None:
        return mes_corrente if ano == corrente else 12

    for ano in lista_anos:
        for codigo in lista_municipios:
            dca = arquivo.consultar(
                "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": _anexo_dca(ano)}
            )
            linhas_lidas += len(dca)
            if dca:
                dca_por_chave[(codigo, ano)] = dca
            itens_rreo = arquivo.consultar("rreo", parametros_rreo(codigo, ano, "RREO-Anexo 02"))
            linhas_lidas += len(itens_rreo)
            rreo += linhas_rreo(itens_rreo, codigo, ano)
            itens_msc = arquivo.consultar("msc_orcamentaria", parametros_msc(codigo, ano))
            linhas_lidas += len(itens_msc)
            pagas = somar_msc(itens_msc)
            if pagas:
                msc[(codigo, ano)] = pagas
            itens_ic: list[dict[str, Any]] = []
            if ano < corrente or ano in anos_cfem:
                itens_ic = arquivo.consultar(
                    "dca",
                    {
                        "an_exercicio": ano,
                        "id_ente": codigo,
                        "no_anexo": siconfi_receitas.anexo_dca("I-C", ano),
                    },
                )
                linhas_lidas += len(itens_ic)
            if ano < corrente:
                # Receita corrente, ICMS e investimento (RN-ENT-12): DCA, Anexos I-C e I-D, e o RREO do 6º
                # bimestre (Anexos 1 e 3) ou, sem ele, a MSC de dezembro como referência informativa.
                itens_id = arquivo.consultar(
                    "dca",
                    {
                        "an_exercicio": ano,
                        "id_ente": codigo,
                        "no_anexo": siconfi_receitas.anexo_dca("I-D", ano),
                    },
                )
                rreo_receitas = {
                    anexo: arquivo.consultar("rreo", parametros_rreo(codigo, ano, anexo))
                    for anexo in siconfi_receitas.ANEXOS_RREO
                }
                linhas_lidas += len(itens_id) + sum(len(v) for v in rreo_receitas.values())
                if itens_ic or itens_id:
                    valores_receitas[(codigo, ano)] = siconfi_receitas.extrair_dca(itens_ic, itens_id, ano)
                if (par := siconfi_receitas.investimento_e_despesa(itens_id)) is not None:
                    investimento_despesa[(codigo, ano)] = par
                do_rreo = siconfi_receitas.referencias_rreo(rreo_receitas)
                da_msc = siconfi_receitas.referencias_msc(itens_msc, ano)
                for indicador in siconfi_receitas.INDICADORES:
                    if indicador in do_rreo:
                        anexo = siconfi_receitas.REFERENCIAS_RREO[indicador][0]
                        referencia = ReferenciaReceita(
                            do_rreo[indicador], anexo.replace("-Anexo 0", " Anexo ")
                        )
                    elif indicador in da_msc:
                        referencia = ReferenciaReceita(da_msc[indicador], "MSC de dezembro")
                    else:
                        continue
                    referencias_receitas[(codigo, ano, indicador)] = referencia
                if ano < siconfi_cfem.PRIMEIRO_ANO_MSC:
                    # CFEM declarada na DCA antes da MSC (RN-CFE-24, 28/12/2026): código e descrição discordantes.
                    codigos = (
                        siconfi_cfem.NATUREZAS_REFERENCIA_2017
                        if ano <= 2017
                        else siconfi_cfem.NATUREZAS_REFERENCIA
                    )
                    if alertas := siconfi_cfem.alertas_natureza(
                        itens_ic, siconfi_receitas.COLUNAS_BRUTA, codigos
                    ):
                        alertas_natureza[(codigo, ano)] = alertas
            if ano not in anos_cfem:
                continue
            # CFEM declarada (RN-CFE-24): a MSC por fonte de recursos e a DCA, Anexo I-C, que é a referência
            # da receita e a base do dicionário de naturezas (05/12/2026).
            dezembro[(codigo, ano)] = itens_msc
            dca_ic[(codigo, ano)] = itens_ic
            if alertas := siconfi_cfem.alertas_natureza(itens_ic):
                alertas_natureza[(codigo, ano)] = alertas
    msc_cfem: dict[tuple[str, int], siconfi_cfem.MscReduzida] = {}
    for (codigo, ano), itens_dezembro in dezembro.items():
        mes = mes_maximo(ano)
        if mes is not None and (tabela := msc_com_recuo(arquivo, codigo, ano, mes, itens_dezembro)):
            msc_cfem[(codigo, ano)] = tabela
    observacoes, intra = converter_dca(dca_por_chave, entregas, coletado_em)
    receitas = siconfi_receitas.converter(valores_receitas, entregas, coletado_em)
    ausencias_receitas = {
        (codigo, ano, indicador): motivo
        for (codigo, ano), extraido in valores_receitas.items()
        for indicador, motivo in extraido.ausentes.items()
    }
    entes: dict[str, tuple[str, str]] = {}
    cadastro: dict[str, int] = {}
    msc_outros: dict[tuple[str, int], siconfi_cfem.MscReduzida] = {}
    dca_ie_outros: dict[tuple[str, int], list[dict[str, Any]]] = {}
    icms_uf: dict[tuple[str, int], Decimal | str] = {}
    impostos_uf: dict[tuple[str, int], tuple[Decimal, Decimal] | str] = {}
    mineradores_uf: dict[tuple[str, int], siconfi_receitas.ValoresDca] = {}
    anos_icms = tuple(a for a in lista_anos if a < corrente)
    if uf_comparacao:
        for item in arquivo.consultar("entes", {}):
            if item["esfera"] != "M":
                continue
            if isinstance(item.get("populacao"), int) and item["populacao"] > 0:
                cadastro[str(item["cod_ibge"])] = int(item["populacao"])
            if item["uf"] == uf_comparacao:
                entes[str(item["cod_ibge"])] = (str(item["ente"]), str(item["uf"]))
        linhas_lidas += len(entes)
        for codigo in sorted(entes):
            if codigo in lista_municipios:
                continue
            for ano in anos_cfem:
                mes = mes_maximo(ano)
                if mes is not None and (tabela := msc_com_recuo(arquivo, codigo, ano, mes)):
                    msc_outros[(codigo, ano)] = tabela
                dca_ie_outros[(codigo, ano)] = arquivo.consultar(
                    "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": _anexo_dca(ano)}
                )
                dca_ic[(codigo, ano)] = arquivo.consultar(
                    "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": "DCA-Anexo I-C"}
                )
                linhas_lidas += len(dca_ie_outros[(codigo, ano)]) + len(dca_ic[(codigo, ano)])
                if ano < corrente:
                    # Investimento como proporção da despesa, médias do Pará (RN-ENT-12, 06/12/2026).
                    itens_id = arquivo.consultar(
                        "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": "DCA-Anexo I-D"}
                    )
                    linhas_lidas += len(itens_id)
                    if (par := siconfi_receitas.investimento_e_despesa(itens_id)) is not None:
                        investimento_despesa[(codigo, ano)] = par
            # Divisão do ICMS (RN-ENT-12, 19/12/2026): a cota-parte dos demais municípios da UF desde 2013; de
            # 2019 em diante a DCA I-C já foi baixada acima, e só os anos anteriores custam consulta nova.
            for ano in anos_icms:
                itens = dca_ic.get((codigo, ano))
                if itens is None:
                    itens = arquivo.consultar(
                        "dca",
                        {
                            "an_exercicio": ano,
                            "id_ente": codigo,
                            "no_anexo": siconfi_receitas.anexo_dca("I-C", ano),
                        },
                    )
                    linhas_lidas += len(itens)
                icms_uf[(codigo, ano)] = siconfi_receitas.cota_parte_icms(itens, ano)
                impostos_uf[(codigo, ano)] = siconfi_receitas.impostos_e_receita(itens, ano)
                if codigo in MINERADORES_DO_PARA_SEM_FOCO:
                    # Composição da receita dos mineradores do Pará (RN-TER-09, RN-IND-14): a mesma DCA I-C.
                    mineradores_uf[(codigo, ano)] = siconfi_receitas.extrair_dca(itens, [], ano)
    dicionario = siconfi_cfem.montar_dicionario(dca_ic)
    receita_dca: dict[tuple[str, int], ReceitaDca] = {}
    populacao_dca: dict[tuple[str, int], int] = {}
    for (codigo, ano), itens in dca_ic.items():
        if (receita := siconfi_cfem.receita_dca(itens, f"{codigo}/{ano}")) is not None:
            receita_dca[(codigo, ano)] = receita
        ie = dca_por_chave.get((codigo, ano)) or dca_ie_outros.get((codigo, ano), [])
        if (habitantes := siconfi_cfem.populacao_dca(itens) or siconfi_cfem.populacao_dca(ie)) is not None:
            populacao_dca[(codigo, ano)] = habitantes
    todas = {*msc_cfem, *msc_outros}
    populacao = populacoes(populacao_dca, cadastro, todas)
    cfem, identificacao = siconfi_cfem.converter(msc_cfem, entregas, coletado_em, dicionario)
    receita_12 = {chave: valor for chave, valor in receita_dca.items() if chave[0] in lista_municipios}
    comparacao: dict[tuple[str, int], MunicipioComparacao] = {}
    for codigo, (nome, uf) in sorted(entes.items()):
        proprio = codigo in lista_municipios
        fonte_msc = msc_cfem if proprio else msc_outros
        msc_m = {a: tabela for (c, a), tabela in fonte_msc.items() if c == codigo}
        dca_m = {
            a: (dca_por_chave.get((codigo, a), []) if proprio else dca_ie_outros.get((codigo, a), []))
            for a in anos_cfem
        }
        receitas_m = {a: r for (c, a), r in receita_dca.items() if c == codigo}
        pop_m = {a: v for (c, a), v in populacao.items() if c == codigo}
        for ano, dados in siconfi_cfem.comparacao(
            codigo, nome, msc_m, dca_m, receitas_m, dicionario, pop_m, uf
        ).items():
            comparacao[(codigo, ano)] = dados
    classes: dict[tuple[str, int], str] = {}
    filtro_anm = "não informada: sem médias de produtores e não produtores"
    if distribuicao_anm is not None:
        recebida = anm_distribuicao.ler(distribuicao_anm)
        classes = anm_distribuicao.classes(recebida)
        for (codigo, ano), extraido in valores_receitas.items():
            produtor, _ = recebida.get((codigo, ano), (Decimal(0), Decimal(0)))
            if siconfi_receitas.INDICADOR_CFEM_DCA in extraido.valores and produtor > 0:
                referencias_receitas[(codigo, ano, siconfi_receitas.INDICADOR_CFEM_DCA)] = ReferenciaReceita(
                    produtor.quantize(Decimal("0.01")), siconfi_receitas.ORIGEM_ANM
                )
        resumo_anm = hashlib.sha256(distribuicao_anm.read_bytes()).hexdigest()
        filtro_anm = f"{distribuicao_anm.name}, SHA-256 {resumo_anm}; produtor = ao menos 50% como Produtor"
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
        receita_dca_cfem=receita_12,
        alertas_natureza=alertas_natureza,
        comparacao=comparacao,
        receitas=receitas,
        referencias_receitas=referencias_receitas,
        ausencias_receitas=ausencias_receitas,
        investimento_despesa=investimento_despesa,
        icms_uf=icms_uf,
        municipios_uf=tuple(sorted(entes)),
        impostos_uf=impostos_uf,
        # Sem a edição da DCA: o extrato de entregas só é consultado para os 12.
        receitas_mineradores=siconfi_receitas.converter(
            mineradores_uf, (), coletado_em, MINERADORES_DO_PARA_SEM_FOCO
        ),
        ausencias_mineradores={
            (c, a, i): motivo for (c, a), v in mineradores_uf.items() for i, motivo in v.ausentes.items()
        }
        | {
            # A MSC entregue sem nenhuma conta de receita não declara CFEM zero (RN-MOD-10).
            (c, a, siconfi_cfem.INDICADOR_RECEITA): "MSC sem nenhuma linha de receita realizada"
            for (c, a), msc in msc_outros.items()
            if c in MINERADORES_DO_PARA_SEM_FOCO and msc.receita.is_empty()
        },
        avisos_mineradores={
            (c, a, i): aviso for (c, a), v in mineradores_uf.items() for i, aviso in v.avisos.items()
        },
        populacao_cfem=populacao,
        classes_anm=classes,
        dicionario_cfem=dicionario.relatorio(),
        ano_corrente=corrente,
        filtros={
            "municipios": list(lista_municipios),
            "anos": [min(lista_anos), max(lista_anos)] if lista_anos else [],
            "dca": "Anexo I-E, colunas Despesas Empenhadas, Liquidadas e Pagas",
            "rreo": "RREO-Anexo 02, 6º bimestre, seção exceto intraorçamentárias, empenhadas e liquidadas até o bimestre",
            "msc": f"MSCC de dezembro, saldo final, classe 6, conta {CONTA_PAGA_MSC} sem a modalidade 91",
            "cfem": (
                f"De {siconfi_cfem.PRIMEIRO_ANO_MSC} em diante: MSC de dezembro (no ano corrente, o último mês; "
                "sem dezembro, novembro ou outubro), receita realizada (6.2.1.2) e despesa (6.2.2.1.3.01 a .07, "
                "sem a modalidade 91) por fonte de recursos; fonte da CFEM com pureza de ao menos 95% nas "
                "naturezas descritas como CFEM na DCA Anexo I-C de cada ano; DCA Anexo I-C como conferência "
                "informativa da receita"
            ),
            "mes_corrente": mes_corrente,
            "distribuicao_anm": filtro_anm,
            "receitas": (
                "Anos encerrados: DCA Anexo I-C (receita corrente, bruta e líquida do FUNDEB, cota-parte do ICMS, "
                "impostos próprios, IPTU, ISSQN, FPM, SUS e FUNDEB, pelos códigos de cada período; até 2018, a CFEM, pelo nome da conta) e Anexo I-D (investimento, Despesas Pagas, 4.4.00.00.00); "
                "referência informativa: RREO do 6º bimestre, Anexo 3 (total dos últimos 12 meses) e Anexo 1 "
                "(até o bimestre), ou a MSC de dezembro de 2019 em diante; na CFEM, a distribuição da ANM, tipo Produtor"
            ),
        },
    )


def linhas_rreo(itens: list[dict[str, Any]], codigo: str, ano: int) -> list[LinhaReferencia]:
    """RN-FNT-04: as linhas do RREO, Anexo 2, exceto intraorçamentárias, empenhadas e liquidadas até o bimestre."""
    saida = []
    for item in itens:
        estagio = _estagio_rreo(str(item["coluna"]))
        if estagio is None or not normalizar(str(item["rotulo"])).startswith("totaldasdespesasexcetointra"):
            continue
        saida.append(
            LinhaReferencia(codigo, ano, estagio, str(item["conta"]), _decimal(item["valor"], "RREO"))
        )
    return saida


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
            # divergente da DCA; o município e exercício saem marcados, com o motivo (RN-FNT-04).
            saida[SEM_FUNCAO] += sinal * valor
            continue
        saida[str(item["funcao"])] += sinal * valor
        saida[f"{item['funcao']}.{item['subfuncao']}"] += sinal * valor
    return dict(saida)


def converter_dca(
    dca: dict[tuple[str, int], list[dict[str, Any]]],
    entregas: Iterable[Entrega],
    coletado_em: str,
    municipios: Mapping[str, str] = MUNICIPIOS,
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
                    municipio_nome=municipios[codigo],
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
