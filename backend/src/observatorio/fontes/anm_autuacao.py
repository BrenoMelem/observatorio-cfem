"""Autuações da CFEM (ANM): os eventos (RN-CFE-13) e o nome do titular de cada CNPJ (D4 de 23/12/2026, RN-CFE-18).

O arquivo de arrecadação traz o `CPF_CNPJ` e não o nome. O nome vem do `CFEM_Autuacao.csv` (arquivado nas
Releases `anm-*`, RN-TMP-18) quando o CNPJ aparece lá, como na `obcefem_api`.

`converter` lê as autuações em si (D5 do plano das páginas da CFEM, decisões de 25/12/2026). O ano é o do processo de
cobrança, como na `obcefem_api` (RN-CFE-14 e RN-CFE-16, exceções); o de publicação fica guardado no evento. O arquivo
não traz código IBGE: o município é achado pelo nome sem acento e pela UF (RN-TER-06).

O arquivo é latin-1, com `;`, espaços de preenchimento e aspas soltas dentro de nomes (`VEND"AGUA`), que um leitor
de CSV estrito recusa: a linha é separada pela sequência `";"`. Coluna ou quantidade de campos inesperada falha de
forma explícita (RN-VPU-04).
"""

import gzip
import hashlib
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from observatorio.modelo.lote import AcumuladoNacional, LoteAutuacoes
from observatorio.modelo.observacao import TIPO_NA_ANM, Observacao
from observatorio.modelo.territorios import MUNICIPIOS, MUNICIPIOS_FOCO

URL = "https://dadosabertos.anm.gov.br/CFEM/CFEM_Autuacao.csv"
INDICADOR_EVENTO = "cfem_autuacao"
ANO_MINIMO = 1990
"""Limites do ano do processo, como na `obcefem_api`: de 1990 ao ano da coleta."""
AVISO = (
    "Valor do auto de cobrança, não é pagamento, e a ANM pode alterá-lo. O ano é o do processo de cobrança."
)
VERSAO = "1.0.0"

CABECALHO = (
    "ProcessoCobrança",
    "AnoPublicação",
    "MêsPublicação",
    "Tipo_PF_PJ",
    "CPF_CNPJ",
    "NomeTitular",
    "NúmeroAuto",
    "ProcessoMinerário",
    "Substância",
    "Município",
    "UF",
    "Valor",
)


def _campos(linha: str) -> list[str]:
    texto = linha.strip()
    if len(texto) < 2 or not (texto.startswith('"') and texto.endswith('"')):
        raise ValueError("Autuações da ANM: linha fora do formato esperado (RN-VPU-04)")
    return texto[1:-1].split('";"')


def _ler(caminho: Path) -> bytes:
    bruto = caminho.read_bytes()
    if caminho.suffix == ".gz":
        try:
            bruto = gzip.decompress(bruto)
        except (OSError, EOFError) as erro:
            raise ValueError("Autuações da ANM: arquivo compactado ilegível") from erro
    return bruto


def _linhas(bruto: bytes) -> list[list[str]]:
    """RN-VPU-04: os campos de cada linha; cabeçalho ou quantidade de campos inesperada falha."""
    linhas = bruto.decode("latin-1").splitlines()
    if not linhas or tuple(_campos(linhas[0])) != CABECALHO:
        raise ValueError("Autuações da ANM: colunas alteradas ou arquivo vazio (RN-VPU-04)")
    saida = []
    for numero, linha in enumerate(linhas[1:], 2):
        if not linha.strip():
            continue
        campos = _campos(linha)
        if len(campos) != len(CABECALHO):
            raise ValueError(f"Autuações da ANM: quantidade de colunas inválida na linha {numero}")
        saida.append(campos)
    return saida


def nomes_por_cnpj(caminho: Path) -> dict[str, str]:
    """CNPJ (14 dígitos) → nome do titular; com mais de um nome, o mais frequente (empate: ordem alfabética)."""
    linhas = _linhas(_ler(caminho))
    documento, nome = CABECALHO.index("CPF_CNPJ"), CABECALHO.index("NomeTitular")
    contagem: dict[str, Counter[str]] = defaultdict(Counter)
    for campos in linhas:
        cnpj, titular = campos[documento].strip(), " ".join(campos[nome].split())
        if re.fullmatch(r"\d{14}", cnpj) and titular:
            contagem[cnpj][titular] += 1
    return {cnpj: min(nomes, key=lambda n: (-nomes[n], n)) for cnpj, nomes in contagem.items()}


def normalizar(nome: str) -> str:
    """RN-TER-06: nome de município sem acento, em maiúsculas e com um só espaço entre as palavras."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Za-z ]", " ", sem_acento).upper().split())


CODIGO_POR_NOME = {normalizar(nome): codigo for codigo, nome in MUNICIPIOS.items()} | {
    "ELDORADO DOS CARAJAS": "1502954"
}
"""RN-TER-06: nome normalizado → código IBGE dos 12 municípios, com a grafia alternativa de Eldorado do Carajás."""


def _valor(texto: str, processo: str) -> Decimal:
    if re.fullmatch(r"(\d+|\d{1,3}(\.\d{3})+)(,\d{1,4})?", texto) is None:
        raise ValueError(f"Autuações da ANM: valor inválido no processo {processo} (RN-VPU-04)")
    return Decimal(texto.replace(".", "").replace(",", "."))


def _inteiro(texto: str, nome: str, processo: str) -> int | None:
    if not texto:
        return None
    if not texto.isdigit():
        raise ValueError(f"Autuações da ANM: {nome} inválido no processo {processo} (RN-VPU-04)")
    return int(texto)


def _titular(documento: str, nome: str) -> str:
    """RN-CFE-18: o nome e o CPF/CNPJ como a ANM os publica (o CPF já vem mascarado)."""
    d = documento
    if re.fullmatch(r"\d{14}", d):
        d = f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return f"{nome or 'Titular não informado'} ({d or 'sem CPF/CNPJ'})"


def converter(caminho: Path, origem: str = URL) -> LoteAutuacoes:
    """RN-CFE-13, RN-CFE-11, RN-FON-13: lê as autuações; não aprova nem publica."""
    bruto = _ler(caminho)
    linhas = _linhas(bruto)
    sha256 = hashlib.sha256(bruto).hexdigest()
    agora = datetime.now(UTC)
    repetidas = tuple(sorted(c[0].strip() for c, n in Counter(map(tuple, linhas)).items() if n > 1))
    eventos: list[Observacao] = []
    somas: dict[tuple[str, int], Decimal] = defaultdict(Decimal)
    # (território, ano, sem Parauapebas e Canaã) → soma e municípios com autuação
    totais: dict[tuple[str, int, bool], Decimal] = defaultdict(Decimal)
    municipios: dict[tuple[str, int, bool], set[str]] = defaultdict(set)
    sem_ano: list[str] = []
    sem_ano_ri: list[str] = []
    nomes_pa: set[str] = set()
    for linha in linhas:
        c = dict(zip(CABECALHO, (" ".join(v.split()) for v in linha), strict=True))
        processo, uf = c["ProcessoCobrança"], c["UF"]
        nome = normalizar(c["Município"])
        codigo = CODIGO_POR_NOME.get(nome) if uf == "PA" else None
        valor = _valor(c["Valor"], processo)
        if uf == "PA":
            nomes_pa.add(nome)
        achado = re.fullmatch(r"\d+/(\d{4})", processo)
        ano = int(achado[1]) if achado else 0
        if not ANO_MINIMO <= ano <= agora.year:
            sem_ano.append(processo)
            if codigo:
                sem_ano_ri.append(processo)
            continue
        for territorio in ("1", *(("15",) if uf == "PA" else ()), *(("RI",) if codigo else ())):
            for sem_foco in (False, True):
                if nome and not (sem_foco and codigo in MUNICIPIOS_FOCO):
                    totais[(territorio, ano, sem_foco)] += valor
                    municipios[(territorio, ano, sem_foco)].add(f"{uf}:{nome}")
        if codigo is None:
            continue
        somas[(codigo, ano)] += valor
        somas[("RI", ano)] += valor
        eventos.append(
            Observacao(
                indicador=INDICADOR_EVENTO,
                municipio_id=codigo,
                municipio_nome=MUNICIPIOS[codigo],
                nivel_territorial="município",
                ano=ano,
                mes=None,
                valor=valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                unidade="BRL nominal",
                natureza_valor="informado",
                estado_validacao="provisório",
                fonte="ANM, CFEM_Autuacao.csv",
                edicao_fonte=sha256,
                atualizado_em=agora.isoformat(),
                versao_tratamento=VERSAO,
                conferencia="sem referência",
                aviso=AVISO,
                substancia=re.sub(r"^MINÉRIO DE\s+", "", c["Substância"]) or "não informada",
                titular_id=c["CPF_CNPJ"] or "não informado",
                titular_nome=_titular(c["CPF_CNPJ"], c["NomeTitular"]),
                titular_tipo=TIPO_NA_ANM.get(c["Tipo_PF_PJ"]),
                processo_cobranca=processo,
                numero_auto=c["NúmeroAuto"] or None,
                processo_minerario=c["ProcessoMinerário"] or None,
                ano_publicacao=_inteiro(c["AnoPublicação"], "ano de publicação", processo),
                mes_publicacao=_inteiro(c["MêsPublicação"], "mês de publicação", processo),
            )
        )
    return LoteAutuacoes(
        eventos=tuple(eventos),
        somas=dict(somas),
        acumulados=tuple(
            AcumuladoNacional(t, ano, 12, sem_foco, total, len(municipios[(t, ano, sem_foco)]))
            for (t, ano, sem_foco), total in sorted(totais.items())
        ),
        sha256=sha256,
        coletado_em=agora.isoformat(),
        origem=origem,
        linhas_lidas=len(linhas),
        repetidas=repetidas,
        fora_sem_ano=tuple(sem_ano),
        fora_sem_ano_ri=tuple(sem_ano_ri),
        municipios_pa=tuple(sorted(nomes_pa)),
    )
