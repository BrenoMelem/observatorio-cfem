"""Fonte ANM Extra: tabelas oficiais da CFEM, referência independente da validação.

RN-VPU-07 e RN-CFE-12: a tabela por município e mês do Pará (`arrecadacao_cfem_muni.aspx`) e o total
nacional do rodapé da tabela por estado (`arrecadacao_cfem_ano.aspx`) conferem o arquivo
`CFEM_Arrecadacao.csv`. Na CFEM recebida (decisão de 19/12/2026), a tabela da distribuição por município e mês
do Pará (`distribuicao_cfem_muni.aspx`, mesmo layout da arrecadação) confere a categoria `produtor`, e a coluna
Município da tabela nacional por ano e mês (`distribuicao_cfem.aspx`, uma página com todos os anos) dá o total
nacional do controle de escala. O corpo HTTP de cada página é guardado comprimido; o SHA-256 registrado é o do
HTML. Célula vazia é lacuna, nunca zero (RN-CFE-07). A linha do Pará da mesma tabela
por estado é a base conferida dos totais do Pará da estimativa pela lei (RN-CFE-26). A fonte não aprova nem
publica: só produz as referências, que a validação usa.
"""

import gzip
import hashlib
import ssl
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from typing import TypedDict
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from observatorio.modelo.territorios import MINERADORES_DO_PARA_SEM_FOCO, MUNICIPIOS

BASE = "https://sistemas.anm.gov.br/arrecadacao/extra/relatorios"
AGENTE = "Mozilla/5.0 ObservatorioCFEM/1.0"
MESES = 12


class ReferenciaMensal(TypedDict):
    municipio_id: str
    ano: int
    mes: int
    valor: str
    documento: str
    url: str
    consultado_em: str
    sha256: str


class ReferenciaNacional(TypedDict):
    ano: int
    valor: str
    documento: str
    url: str
    consultado_em: str
    sha256: str


@dataclass(frozen=True)
class Pagina:
    """Uma página capturada: o HTML (texto) e o SHA-256 do corpo HTTP original."""

    html: str
    sha256: str
    comprimido: bytes


def url_municipal(ano: int) -> str:
    return f"{BASE}/arrecadacao_cfem_muni.aspx?ano={ano}&uf=PA"


def url_nacional(ano: int) -> str:
    return f"{BASE}/arrecadacao_cfem_ano.aspx?ano={ano}"


def url_distribuicao_municipal(ano: int) -> str:
    return f"{BASE}/distribuicao_cfem_muni.aspx?ano={ano}&uf=PA"


URL_DISTRIBUICAO_NACIONAL = f"{BASE}/distribuicao_cfem.aspx"
MESES_POR_NOME = {
    nome: numero
    for numero, nome in enumerate(
        (
            "JANEIRO",
            "FEVEREIRO",
            "MARCO",
            "ABRIL",
            "MAIO",
            "JUNHO",
            "JULHO",
            "AGOSTO",
            "SETEMBRO",
            "OUTUBRO",
            "NOVEMBRO",
            "DEZEMBRO",
        ),
        1,
    )
}


def _chave_nome(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


_CODIGO_POR_NOME = {_chave_nome(nome): codigo for codigo, nome in MUNICIPIOS.items()}


def valor_brl(texto: str) -> Decimal | None:
    """'1.234,56' → Decimal('1234.56'); célula vazia → None (RN-CFE-07: lacuna, nunca zero)."""
    texto = texto.strip()
    if not texto:
        return None
    try:
        return Decimal(texto.replace(".", "").replace(",", "."))
    except InvalidOperation as erro:
        raise ValueError(f"ANM Extra: valor ilegível: {texto!r}") from erro


class _Tabela(HTMLParser):
    """Linhas (`<tr>`) com o texto de cada `<td>`, separando as do rodapé (`<tfoot>`)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.linhas: list[list[str]] = []
        self.rodape: list[list[str]] = []
        self.legendas: list[str] = []
        self.cabecalhos: list[list[str]] = []
        self._legenda: list[str] | None = None
        self._cabecalho: list[str] | None = None
        self._linha: list[str] | None = None
        self._celula: list[str] | None = None
        self._no_rodape = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "caption":
            self._legenda = []
        elif tag == "thead":
            self._cabecalho = []
        elif tag == "tfoot":
            self._no_rodape = True
        elif tag == "tr":
            self._linha = []
        elif tag in {"td", "th"} and (self._linha is not None or self._cabecalho is not None):
            self._celula = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "caption" and self._legenda is not None:
            self.legendas.append(_chave_nome(" ".join(self._legenda)))
            self._legenda = None
        elif tag == "thead" and self._cabecalho is not None:
            self.cabecalhos.append(self._cabecalho)
            self._cabecalho = None
        elif tag == "tfoot":
            self._no_rodape = False
        elif tag in {"td", "th"} and self._celula is not None:
            texto = " ".join("".join(self._celula).split())
            if self._cabecalho is not None:
                self._cabecalho.append(texto)
            elif self._linha is not None:
                self._linha.append(texto)
            self._celula = None
        elif tag == "tr" and self._linha is not None:
            (self.rodape if self._no_rodape else self.linhas).append(self._linha)
            self._linha = None

    def handle_data(self, data: str) -> None:
        if self._legenda is not None:
            self._legenda.append(data)
        if self._celula is not None:
            self._celula.append(data)


def _ler(html: str) -> _Tabela:
    tabela = _Tabela()
    tabela.feed(html)
    tabela.close()
    return tabela


MEIO_CENTAVO = Decimal("0.005")


def _conferir_total(
    rotulo: str, meses: list[Decimal | None], total: Decimal | None, arredondada: bool = False
) -> None:
    """RN-VPU-04: uma linha cujos meses não fecham com o total indica leitura errada da página.

    Uma linha com todas as células vazias, inclusive o total, é aceita: a ANM lista o município sem valor.

    `arredondada`: a página soma os valores sem arredondar e arredonda cada célula, como as da distribuição
    (19/12/2026); a soma dos meses pode diferir do total em até meio centavo por mês.
    """
    if total is None and all(m is None for m in meses):
        return  # linha sem nenhum valor, como Palestina do Pará em 2018 na distribuição (23/12/2026)
    soma = sum((m for m in meses if m is not None), Decimal(0))
    folga = MEIO_CENTAVO * sum(m is not None for m in meses) if arredondada else Decimal(0)
    if total is None or abs(soma - total) > folga:
        raise ValueError(f"ANM Extra, {rotulo}: soma dos meses ({soma}) diferente do total ({total})")


def extrair_municipal(html: str, ano: int, arredondada: bool = False) -> dict[str, list[Decimal | None]]:
    """Valores mensais dos 12 municípios da RI na tabela do Pará; município sem linha fica de fora.

    `arredondada`: página da distribuição, cujo total pode diferir da soma das células pelo arredondamento.
    """
    saida: dict[str, list[Decimal | None]] = {}
    for linha in _ler(html).linhas:
        if len(linha) != 2 + MESES:
            continue
        codigo = _CODIGO_POR_NOME.get(_chave_nome(linha[0]))
        if codigo is None:
            continue
        if codigo in saida:
            raise ValueError(f"ANM Extra, {ano}: município repetido na tabela: {linha[0]}")
        meses = [valor_brl(c) for c in linha[1 : 1 + MESES]]
        _conferir_total(f"{ano} {linha[0]}", meses, valor_brl(linha[-1]), arredondada)
        saida[codigo] = meses
    if not saida:
        raise ValueError(f"ANM Extra, {ano}: nenhum município da RI na tabela (layout alterado?)")
    return saida


def _totais_do_para(html: str, ano: int) -> dict[str, Decimal]:
    """RN-VPU-07: o total do ano de cada município com valor na tabela do Pará, pelo nome normalizado."""
    totais: dict[str, Decimal] = {}
    for linha in _ler(html).linhas:
        if len(linha) != 2 + MESES or _chave_nome(linha[-1]) == "TOTAL":  # a última é o cabeçalho
            continue
        nome, total = _chave_nome(linha[0]), valor_brl(linha[-1])
        if nome in totais:
            raise ValueError(f"ANM Extra, {ano}: município repetido na tabela: {linha[0]}")
        if total:
            _conferir_total(f"{ano} {linha[0]}", [valor_brl(c) for c in linha[1 : 1 + MESES]], total)
            totais[nome] = total
    if not totais:
        raise ValueError(f"ANM Extra, {ano}: nenhum município na tabela (layout alterado?)")
    return totais


def total_dos_mineradores(html: str, ano: int) -> Decimal:
    """RN-TER-09, RN-VPU-07: a soma do ano dos 8 mineradores do Pará na tabela da ANM.

    A tabela não lista município sem arrecadação no ano: o que falta nela não soma.
    """
    totais = _totais_do_para(html, ano)
    nomes = (_chave_nome(nome) for nome in MINERADORES_DO_PARA_SEM_FOCO.values())
    return sum((totais.get(nome, Decimal(0)) for nome in nomes), Decimal(0))


def ranking_municipal(html: str, ano: int) -> tuple[dict[str, int], int]:
    """RN-VPU-07: a posição dos 12 na tabela do Pará, pelo total do ano, e quantos municípios têm valor nela.

    A tabela traz todos os municípios do estado com arrecadação. Empate tem a mesma posição (1, 1, 3).
    """
    totais = _totais_do_para(html, ano)
    posicoes = {
        codigo: 1 + sum(outro > totais[nome] for outro in totais.values())
        for nome, codigo in _CODIGO_POR_NOME.items()
        if nome in totais
    }
    return posicoes, len(totais)


def extrair_nacional(html: str, ano: int) -> Decimal:
    """RN-CFE-12: total anual do rodapé `Total:` da tabela por estado."""
    rodapes = [r for r in _ler(html).rodape if r and r[0].startswith("Total")]
    if len(rodapes) != 1 or len(rodapes[0]) != 2 + MESES:
        raise ValueError(f"ANM Extra, {ano}: rodapé 'Total:' ausente ou com formato inesperado")
    meses = [valor_brl(c) for c in rodapes[0][1 : 1 + MESES]]
    total = valor_brl(rodapes[0][-1])
    _conferir_total(f"{ano} Brasil", meses, total)
    if total is None:
        raise ValueError(f"ANM Extra, {ano}: total nacional vazio")
    return total


def extrair_estado(html: str, ano: int, uf: str = "PA") -> Decimal | None:
    """RN-CFE-12 e RN-CFE-26 (exceção de 20/12/2026): total anual da linha de uma UF na tabela por estado.

    A tabela `arrecadacao_cfem_ano.aspx` traz uma linha por UF (sigla, 12 meses e total) antes do rodapé
    nacional. É a base dos totais do Pará da estimativa pela lei, conferida em modo informativo. UF sem linha
    devolve `None`, sem referência; linha cujos meses não fecham com o total indica leitura errada (RN-VPU-04).
    """
    linhas = [linha for linha in _ler(html).linhas if len(linha) == 2 + MESES and linha[0].strip() == uf]
    if len(linhas) > 1:
        raise ValueError(f"ANM Extra, {ano}: UF {uf} repetida na tabela por estado")
    if not linhas:
        return None
    meses = [valor_brl(c) for c in linhas[0][1 : 1 + MESES]]
    total = valor_brl(linhas[0][-1])
    _conferir_total(f"{ano} {uf}", meses, total)
    return total


@dataclass(frozen=True)
class AnoDistribuicao:
    """Um ano da tabela nacional da distribuição: o total da coluna Município, os meses e se está aberto."""

    total_municipios: Decimal
    meses: dict[int, Decimal]
    aberto: bool


def extrair_distribuicao_nacional(html: str) -> dict[int, AnoDistribuicao]:
    """RN-CFE-12: a coluna Município de cada ano da tabela `distribuicao_cfem.aspx` (decisão de 19/12/2026).

    A página traz uma linha por ano ("2026 (Em Aberto)" no ano corrente) seguida das linhas dos meses
    presentes, do mais recente ao mais antigo, com as colunas Estado e Município. RN-VPU-04: a soma dos meses
    de cada ano tem de fechar com o total do ano, senão a leitura está errada.
    """
    anos: dict[int, AnoDistribuicao] = {}
    vistos: set[int] = set()
    atual: int | None = None
    for linha in _ler(html).linhas:
        if len(linha) != 3:
            continue
        rotulo = _chave_nome(linha[0])
        if rotulo[:4].isdigit() and len(rotulo) >= 4:
            atual = int(rotulo[:4])
            if atual in anos:
                raise ValueError(f"ANM Extra, distribuição: ano repetido na tabela nacional: {atual}")
            total = valor_brl(linha[2])
            if total is None:
                raise ValueError(f"ANM Extra, distribuição: total de {atual} vazio")
            anos[atual] = AnoDistribuicao(total, {}, "ABERTO" in rotulo)
            vistos.clear()
        elif rotulo in MESES_POR_NOME and atual is not None:
            mes = MESES_POR_NOME[rotulo]
            if mes in vistos:
                raise ValueError(f"ANM Extra, distribuição {atual}: mês repetido: {rotulo}")
            vistos.add(mes)
            valor = valor_brl(linha[2])
            if valor is not None:
                anos[atual].meses[mes] = valor
    if not anos:
        raise ValueError("ANM Extra, distribuição: nenhum ano na tabela nacional (layout alterado?)")
    for ano, dados in anos.items():
        meses: list[Decimal | None] = [dados.meses.get(m) for m in range(1, MESES + 1)]
        _conferir_total(f"distribuição {ano} Brasil", meses, dados.total_municipios, arredondada=True)
    return anos


def baixar(url: str, certificado: Path | None = None) -> Pagina:
    """GET com User-Agent de navegador (a ANM recusa sem) e TLS verificado (RN-FON-13)."""
    contexto = ssl.create_default_context()
    if certificado:
        contexto.load_verify_locations(cafile=str(certificado))
    requisicao = Request(url, headers={"User-Agent": AGENTE})
    try:
        with urlopen(requisicao, timeout=120, context=contexto) as resposta:
            corpo: bytes = resposta.read()
    except (HTTPError, URLError) as erro:
        raise ValueError(f"ANM Extra indisponível em {url}: {erro}") from erro
    return Pagina(corpo.decode("utf-8"), hashlib.sha256(corpo).hexdigest(), gzip.compress(corpo, mtime=0))


def ler_captura(arquivo: Path) -> Pagina:
    """Página guardada em `.html.gz`; o hash é do HTML original, não do arquivo comprimido."""
    comprimido = arquivo.read_bytes()
    corpo = gzip.decompress(comprimido)
    return Pagina(corpo.decode("utf-8"), hashlib.sha256(corpo).hexdigest(), comprimido)


def referencias_municipais(
    pagina: Pagina, ano: int, consultado_em: str, ate_mes: int = MESES, *, distribuicao: bool = False
) -> list[ReferenciaMensal]:
    """Uma referência por célula preenchida até `ate_mes` (no ano corrente, só os meses já fechados).

    `distribuicao`: a página é a da distribuição (`distribuicao_cfem_muni.aspx`, RN-CFE-12, decisão de
    19/12/2026), com o mesmo layout da arrecadação.
    """
    tabela = _ler(pagina.html)
    tipo = "DISTRIBUICAO" if distribuicao else "ARRECADACAO"
    legenda = f"{tipo} CFEM DO ESTADO: PA E ANO: {ano}"
    meses_esperados = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
    tem_meses = any(
        [_chave_nome(c).rstrip(".") for c in cabecalho[1:-1]] == meses_esperados
        for cabecalho in tabela.cabecalhos
    )
    if legenda not in tabela.legendas or not tem_meses or not 1 <= ate_mes <= MESES:
        raise ValueError(f"ANM Extra, PA {ano}: cabeçalho ou intervalo de meses inesperado (RN-VPU-04)")
    if distribuicao:
        documento = f"ANM Extra: Distribuição CFEM por Município, PA, {ano}; tabela municipal"
        url = url_distribuicao_municipal(ano)
    else:
        documento = f"ANM Extra: Arrecadação CFEM por Ano/Estado, PA, {ano}; tabela municipal"
        url = url_municipal(ano)
    saida: list[ReferenciaMensal] = []
    for codigo, meses in sorted(extrair_municipal(pagina.html, ano, arredondada=distribuicao).items()):
        for mes, valor in enumerate(meses[:ate_mes], 1):
            if valor is None:
                continue
            saida.append(
                {
                    "municipio_id": codigo,
                    "ano": ano,
                    "mes": mes,
                    "valor": f"{valor:.2f}",
                    "documento": documento,
                    "url": url,
                    "consultado_em": consultado_em,
                    "sha256": pagina.sha256,
                }
            )
    return saida


def referencia_nacional(pagina: Pagina, ano: int, consultado_em: str) -> ReferenciaNacional:
    if f"ARRECADACAO CFEM ANO: {ano}" not in _ler(pagina.html).legendas:
        raise ValueError(f"ANM Extra, Brasil {ano}: cabeçalho de ano inesperado (RN-VPU-04)")
    return {
        "ano": ano,
        "valor": f"{extrair_nacional(pagina.html, ano):.2f}",
        "documento": f"ANM Extra: Arrecadação CFEM por Ano/Estado, Brasil, {ano}",
        "url": url_nacional(ano),
        "consultado_em": consultado_em,
        "sha256": pagina.sha256,
    }


def referencias_distribuicao_nacionais(
    pagina: Pagina, consultado_em: str, anos: range
) -> list[ReferenciaNacional]:
    """RN-CFE-12: total da coluna Município de cada ano fechado de `anos` presente na tabela nacional."""
    extraidos = extrair_distribuicao_nacional(pagina.html)
    return [
        {
            "ano": ano,
            "valor": f"{extraidos[ano].total_municipios:.2f}",
            "documento": f"ANM Extra: Distribuição CFEM, Brasil, coluna Município, {ano}",
            "url": URL_DISTRIBUICAO_NACIONAL,
            "consultado_em": consultado_em,
            "sha256": pagina.sha256,
        }
        for ano in anos
        if ano in extraidos and not extraidos[ano].aberto
    ]
