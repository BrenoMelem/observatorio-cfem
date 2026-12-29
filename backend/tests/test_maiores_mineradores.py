"""Valores por habitante dos dez maiores mineradores (RN-TER-09, RN-MOD-18, RN-IND-10, RN-VPU-03/04/06).

Usa recortes reais da ANM, do IBGE e do SICONFI (`fixtures/maiores_mineradores/README.md`). Do SICONFI, só 2014 e 2024
têm linhas; os outros anos respondem vazio, como a API faz com um exercício ainda não entregue.
"""

import gzip
import hashlib
import json
from collections.abc import Callable
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse
from zipfile import ZipFile

import polars as pl
import pytest
from fastapi.testclient import TestClient
from test_publicacao_cfem import lote_aprovado

from observatorio import coleta
from observatorio.api.main import app
from observatorio.fontes import anm_distribuicao, maiores_mineradores, pib_ibge, populacao_ibge
from observatorio.modelo.maiores_mineradores import INDICADORES, GrupoMineradores
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.modelo.referencia_populacao import ReferenciaPopulacaoGrupo
from observatorio.modelo.territorios import MUNICIPIOS_FOCO
from observatorio.publicacao.montagem import montar
from observatorio.publicacao.pacote import publicar

FIXTURES = Path(__file__).parent / "fixtures"
PASTA = FIXTURES / "maiores_mineradores"
MARABA, SAO_GONCALO, ITATIAIUCU = "1504208", "3161908", "3133709"
SIDRA_PIB = (PASTA / "sidra-5938.json").read_bytes()
SICONFI: dict[str, list[dict[str, Any]]] = json.loads(
    gzip.decompress((PASTA / "siconfi-recorte.json.gz").read_bytes())
)
LAYOUT = b"layout de teste da edicao 2022-2023"
PIB, EMPENHADA = INDICADORES[0], INDICADORES[1]
INVESTIMENTO = INDICADORES[4]


def _base_pib() -> bytes:
    """O recorte da base do IBGE com linhas fictícias que fecham a soma do Pará e do Brasil em cada ano."""
    recorte = gzip.decompress((PASTA / "base-ibge-2010-2023-recorte.txt.gz").read_bytes())
    serie = next(v for v in json.loads(SIDRA_PIB) if v["id"] == "37")["resultados"][0]["series"]
    totais = {s["localidade"]["id"]: s["serie"] for s in serie}
    corpo = recorte
    for ano in range(2010, 2024):
        do_ano = [linha for linha in recorte.splitlines() if linha.startswith(str(ano).encode())]
        somas = {
            uf: sum(Decimal(ln[934:952].decode().strip()) for ln in do_ano if ln[46:48] == uf)
            for uf in (b"15", b"31")
        }
        para, brasil = (Decimal(totais[c][str(ano)]) for c in ("15", "1"))
        for uf, resto in ((b"15", para - somas[b"15"]), (b"33", brasil - para - somas[b"31"])):
            linha = do_ano[0][:20] + uf + do_ano[0][22:46] + uf + b"99999" + do_ano[0][53:]
            corpo += linha[:934] + f"{resto:18.3f}".encode() + linha[952:] + b"\r\n"
    saida = BytesIO()
    with ZipFile(saida, "w") as arquivo:
        arquivo.writestr(pib_ibge.LAYOUT_BASE_PER_CAPITA, LAYOUT)
        arquivo.writestr("PIB dos Municípios - base de dados 2010-2023.txt", corpo)
    return saida.getvalue()


BASE_PIB = _base_pib()


@pytest.fixture(autouse=True)
def layout_de_teste(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pib_ibge, "LAYOUT_BASE_SHA256", hashlib.sha256(LAYOUT).hexdigest())


def buscar_ibge(pib: bytes = SIDRA_PIB) -> pib_ibge.Buscar:
    def buscar(url: str) -> bytes:
        if url == pib_ibge.URL_PERIODOS:
            return (FIXTURES / "pib_ibge" / "periodos-recorte.json").read_bytes()
        if url == pib_ibge.URL_BASE_PER_CAPITA:
            return BASE_PIB
        if url == populacao_ibge.URL_PERIODOS:
            return (FIXTURES / "populacao_ibge" / "periodos.json").read_bytes()
        if url == populacao_ibge.URL_CENSO:
            return (PASTA / "censo-2022-1a-apuracao-mg-pa.zip").read_bytes()
        if url == populacao_ibge.URL_RELACAO:
            return (PASTA / "relacao-tcu-2023-recorte.xlsx").read_bytes()
        assert MARABA in url and "3117504" in url, url
        return pib if "/5938/" in url else (PASTA / "sidra-6579.json").read_bytes()

    return buscar


def buscar_siconfi(respostas: dict[str, list[dict[str, Any]]] = SICONFI) -> Callable[[str], bytes]:
    def buscar(url: str) -> bytes:
        partes = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        ano = q.get("an_exercicio", q.get("an_referencia"))
        chave = f"{partes.path.rsplit('/', 1)[1]}|{q['id_ente']}|{ano}|{q.get('no_anexo', '')}"
        itens = respostas.get(chave, [])
        return json.dumps({"items": itens, "hasMore": False, "count": len(itens)}).encode()

    return buscar


@pytest.fixture
def lista(request: pytest.FixtureRequest) -> Path:
    """A lista versionada de verdade (`data/`)."""
    return request.config.rootpath.parent / "data" / "maiores-mineradores.json"


@pytest.fixture
def referencia(lista: Path) -> Path:
    return lista.with_name("referencia-populacao-maiores-mineradores.json")


@pytest.fixture
def grupo(lista: Path) -> GrupoMineradores:
    return GrupoMineradores.model_validate_json(lista.read_bytes())


@pytest.fixture
def distribuicao() -> Path:
    return PASTA / "distribuicao-recorte.csv.gz"


@pytest.fixture
def rodar(
    tmp_path: Path,
    manifesto: Path,
    lista: Path,
    referencia: Path,
    distribuicao: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[..., dict[str, Any]]:
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))

    def executar(somente_se_mudou: bool = False, **trocas: Any) -> dict[str, Any]:
        resumo = coleta.executar_maiores_mineradores(
            trocas.get("distribuicao", distribuicao),
            somente_se_mudou,
            trocas.get("ibge", buscar_ibge()),
            trocas.get("siconfi", buscar_siconfi()),
            lista,
            trocas.get("referencia", referencia),
        )
        relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
        assert isinstance(relatorio, dict)
        return relatorio

    return executar


def _versao(pasta: Path) -> tuple[DescricaoPacote, Path]:
    descricao = DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes())
    return descricao, pasta / "versoes" / descricao.versao


def _linha(pasta: Path, indicador: str, ano: int, categoria: str | None = None) -> dict[str, Any]:
    tabela = pl.read_parquet(_versao(pasta)[1] / f"{indicador}.parquet").filter(
        pl.col("ano") == ano, pl.col("categoria").eq_missing(pl.lit(categoria))
    )
    return tabela.row(0, named=True)


def _alterar_distribuicao(tmp_path: Path, trocar: Callable[[list[str]], list[str]]) -> Path:
    with gzip.open(PASTA / "distribuicao-recorte.csv.gz", "rt", encoding="latin-1", newline="") as arquivo:
        linhas = arquivo.readlines()
    destino = tmp_path / "distribuicao.csv.gz"
    destino.write_bytes(gzip.compress("".join([linhas[0], *trocar(linhas[1:])]).encode("latin-1")))
    return destino


def test_ranking_reproduz_a_lista_versionada(grupo: GrupoMineradores, distribuicao: Path) -> None:
    """RN-TER-09, RN-CFE-06: só Produtor, em 2024 (2025 não tem julho e 2026 é parcial), sem os dois em foco."""
    atual = maiores_mineradores.ranking(distribuicao, grupo.municipios(), "0" * 64, "teste")
    assert atual.ano == grupo.ano == 2024
    assert atual.membros == grupo.membros
    assert not MUNICIPIOS_FOCO & set(atual.municipios()) and ITATIAIUCU not in atual.municipios()
    sem_retirar = anm_distribuicao.maiores_recebedores(distribuicao, 2, frozenset())[1]
    assert {codigo for codigo, *_ in sem_retirar} == MUNICIPIOS_FOCO


def test_manifesto_traz_a_lista_e_os_cinco_indicadores(manifesto: Path, grupo: GrupoMineradores) -> None:
    """RN-TER-09: os metadados dizem quem está no grupo, e são os da lista versionada."""
    entradas = json.loads(manifesto.read_bytes())
    for indicador in INDICADORES:
        assert set(entradas[indicador]["municipios_comparacao"]) == set(grupo.municipios())
        assert all(nome in entradas[indicador]["metodo"] for nome in grupo.municipios().values())
        assert str(grupo.ano) in entradas[indicador]["metodo"]


def test_soma_sobre_soma_e_so_o_grupo(rodar: Callable[..., dict[str, Any]], tmp_path: Path) -> None:
    """RN-MOD-18 (28/12/2026): soma dos valores ÷ soma das populações, e nenhum município de fora da RI publicado."""
    relatorio = rodar()
    assert relatorio["situacao"] == "aprovado", relatorio["erros"]
    pasta = tmp_path / "publicado"
    descricao, versao = _versao(pasta)
    assert set(descricao.indicadores) == set(INDICADORES)
    for indicador in INDICADORES:
        tabela = pl.read_parquet(versao / f"{indicador}.parquet")
        assert tabela["nivel_territorial"].unique().to_list() == ["grupo"]
        assert tabela["grupo"].unique().to_list() == ["maiores_mineradores"]
        assert tabela["municipio_id"].null_count() == tabela.height

    partes = relatorio["partes"]
    populacao = partes["2024"]["populacao_estimada"]
    assert len(populacao) == 10 and sum(map(Decimal, populacao.values())) == 823477
    investido = partes["2024"]["investimento_pago"]
    razao = sum(map(Decimal, investido.values()), Decimal(0)) / 823477
    linha = _linha(pasta, INVESTIMENTO, 2024)
    assert linha["valor"] == razao.quantize(Decimal("0.01")) == Decimal("1931.41")
    assert linha["municipios_na_media"] == 10
    media = sum((Decimal(investido[m]) / Decimal(populacao[m]) for m in populacao), Decimal(0)) / 10
    assert abs(media - razao) > 1  # não é a média simples
    assert _linha(pasta, PIB, 2021)["valor"] == Decimal("132107.00")
    assert _linha(pasta, PIB, 2010)["valor"] is None  # 2010 não tem população conferida


def test_ano_sem_um_membro_sai_ausente_com_o_nome(
    rodar: Callable[..., dict[str, Any]], tmp_path: Path
) -> None:
    """RN-TER-02: São Gonçalo do Rio Abaixo não tem a DCA de 2014 na API."""
    assert f"dca|{SAO_GONCALO}|2014|DCA-Anexo I-E" not in SICONFI
    rodar()
    for indicador, categoria in ((EMPENHADA, "total"), (INVESTIMENTO, None)):
        linha = _linha(tmp_path / "publicado", indicador, 2014, categoria)
        assert linha["valor"] is None and linha["natureza_valor"] == "ausente"
        assert linha["aviso"].endswith("Falta 1, sem valor publicado no ano: São Gonçalo do Rio Abaixo.")


def test_funcao_sem_linha_e_zero_com_aviso_e_soma_que_nao_fecha_reprova(
    rodar: Callable[..., dict[str, Any]], tmp_path: Path
) -> None:
    """RN-MOD-10 (exceção de 28/12/2026, aplicada ao grupo por escolha da implementação)."""
    rodar()
    pasta = tmp_path / "publicado"
    com_zero = _linha(pasta, EMPENHADA, 2024, "02")
    assert com_zero["valor"] == Decimal("3.08") and "zero" in com_zero["aviso"]
    chave = f"dca|{MARABA}|2024|DCA-Anexo I-E"
    sem_judiciaria = [
        i for i in SICONFI[chave] if not i["conta"].startswith("04 - ")
    ]  # a soma deixa de fechar com o total declarado
    assert len(sem_judiciaria) < len(SICONFI[chave])
    relatorio = rodar(siconfi=buscar_siconfi(SICONFI | {chave: sem_judiciaria}))
    assert relatorio["situacao"] == "reprovado"
    assert _linha(pasta, EMPENHADA, 2024, "02")["valor"] == Decimal("3.08")


def test_lista_que_mudou_reprova_e_conserva_o_pacote(
    rodar: Callable[..., dict[str, Any]], tmp_path: Path
) -> None:
    """RN-TER-09, RN-VPU-03: a lista não troca sozinha; o relatório diz quem entra e quem sai."""
    rodar()
    antes = _versao(tmp_path / "publicado")[0].versao
    sem_belo_vale = _alterar_distribuicao(tmp_path, lambda ls: [ln for ln in ls if '"3106408"' not in ln])
    relatorio = rodar(distribuicao=sem_belo_vale)
    assert relatorio["situacao"] == "reprovado"
    assert "entram: ITATIAIUÇU; saem: Belo Vale" in relatorio["erros"][0]
    assert _versao(tmp_path / "publicado")[0].versao == antes


@pytest.mark.parametrize("caso", ["layout_pib", "layout_siconfi", "layout_anm", "referencia"])
def test_layout_alterado_reprova(
    rodar: Callable[..., dict[str, Any]], tmp_path: Path, referencia: Path, caso: str
) -> None:
    """RN-VPU-04, RN-VPU-07: coluna que some, resposta fora do formato ou referência de outros municípios."""
    trocas: dict[str, Any] = {}
    if caso == "layout_pib":
        trocas["ibge"] = buscar_ibge(b"[]")
    elif caso == "layout_siconfi":
        chave = f"dca|{MARABA}|2024|DCA-Anexo I-E"
        sem_valor = [{k: v for k, v in i.items() if k != "valor"} for i in SICONFI[chave]]
        trocas["siconfi"] = buscar_siconfi(SICONFI | {chave: sem_valor})
    elif caso == "layout_anm":
        destino = tmp_path / "outra.csv.gz"
        corpo = gzip.decompress((PASTA / "distribuicao-recorte.csv.gz").read_bytes())
        destino.write_bytes(gzip.compress(corpo.replace(b'"Valor"', b'"Quantia"', 1)))
        trocas["distribuicao"] = destino
    else:
        outra = tmp_path / "referencia.json"
        outra.write_text(referencia.read_text("utf-8").replace(MARABA, "3106200"), encoding="utf-8")
        trocas["referencia"] = outra
    relatorio = rodar(**trocas)
    assert relatorio["situacao"] == "reprovado" and relatorio["erros"]
    assert not (tmp_path / "publicado" / "pacote.json").exists()


def test_somente_se_mudou(rodar: Callable[..., dict[str, Any]]) -> None:
    """RN-TMP-02: sem novidade termina antes das finanças; uma entrega nova refaz a coleta."""
    assert rodar(True)["situacao"] == "aprovado"

    def so_entregas(url: str) -> bytes:
        assert "extrato_entregas" in url
        return buscar_siconfi()(url)

    assert rodar(True, siconfi=so_entregas)["situacao"] == "sem_mudanca"
    chave = f"extrato_entregas|{MARABA}|2024|"
    nova = [i | {"data_status": "2026-12-28T00:00:00Z"} for i in SICONFI[chave]]
    assert rodar(True, siconfi=buscar_siconfi(SICONFI | {chave: nova}))["situacao"] == "aprovado"


def test_montagem_com_e_sem_o_parcial_e_api(
    rodar: Callable[..., dict[str, Any]], tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-01, RN-ENT-01: o pacote monta sem o parcial novo; com ele, a API serve só o grupo."""
    rodar()
    outro = tmp_path / "cfem"
    publicar(lote_aprovado(tmp_path), outro, manifesto)
    sozinho, junto = tmp_path / "antes", tmp_path / "junto"
    montar([outro], sozinho, manifesto)
    assert not set(INDICADORES) & set(_versao(sozinho)[0].indicadores)
    montar([outro, tmp_path / "publicado"], junto, manifesto)
    assert set(INDICADORES) <= set(_versao(junto)[0].indicadores)

    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(junto))
    with TestClient(app) as cliente:
        rota = "/api/v1/dimensoes/economica"
        filtros: dict[str, str | int] = {"indicador": INVESTIMENTO, "ano_inicio": 2024, "ano_fim": 2024}
        resposta = cliente.get(rota, params=filtros)
        assert resposta.status_code == 200, resposta.text
        (ponto,) = resposta.json()["dados"]
        assert ponto["grupo"] == "maiores_mineradores" and ponto["municipio_id"] is None
        assert Decimal(str(ponto["valor"])) == Decimal("1931.41") and ponto["municipios_na_media"] == 10
        em_csv = cliente.get(f"{rota}.csv", params=filtros)
        assert em_csv.status_code == 200 and "maiores_mineradores" in em_csv.text


def test_referencia_da_populacao_e_a_do_grupo(referencia: Path, grupo: GrupoMineradores) -> None:
    """RN-VPU-07: a referência versionada é dos dez, sem ano a menos."""
    oficiais = ReferenciaPopulacaoGrupo.model_validate_json(referencia.read_bytes())
    assert oficiais.esperados() == set(grupo.municipios())
