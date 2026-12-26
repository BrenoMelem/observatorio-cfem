"""Tamanho e latência das respostas com o volume real de linhas (RN-ENT-03). Os números estão em `limites.py`."""

import gzip
import json
import statistics
import time
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from contrato import limites
from contrato.apoio_contrato import linhas_de_volume, publicar_pacote
from observatorio.api.main import app
from observatorio.api.services import dimensoes

VOLUMES: dict[str, dict[str, int]] = json.loads(Path(__file__).with_name("volumes.json").read_text("utf-8"))
E_ = "/api/v1/dimensoes/economica"
ECONOMICA_DO_FRONT = (
    "cfem_arrecadada",
    "preco_minerio_ferro_spot",
    "preco_cobre",
    "pib_municipal",
    "percentual_investimento_na_despesa",
    "receita_corrente_bruta",
    "cota_parte_icms",
    "investimento_pago",
    "receita_cfem_declarada",
)
FRONT = (
    f"{E_}?periodicidade=anual&" + urlencode([("indicador", i) for i in ECONOMICA_DO_FRONT]),
    f"{E_}?periodicidade=anual&indicador=cfem_arrecadada&indicador=receita_cfem_declarada",
    f"{E_}?periodicidade=anual&categoria=total&indicador=despesa_funcao_liquidada",
    f"{E_}?periodicidade=anual&indicador=despesa_funcao_liquidada&municipio_id=1505536",
    f"{E_}.csv?periodicidade=anual&indicador=cfem_arrecadada",
    "/api/v1/dimensoes/social?periodicidade=anual&indicador=populacao_estimada",
    "/api/v1/dimensoes/ambiental?periodicidade=anual&categoria=total&indicador=despesa_funcao_liquidada",
)
# Os pedidos que podem crescer: sem filtro nenhum, ou o agrupamento mais fino.
PESADAS = (
    *(
        f"/api/v1/dimensoes/{d}{s}"
        for d in ("social", "economica", "ambiental", "institucional")
        for s in ("", ".csv")
    ),
    f"{E_}?periodicidade=anual",
    "/api/v1/agregacoes/cfem_arrecadada?agrupar=ano&agrupar=mes&agrupar=municipio&agrupar=substancia&agrupar=titular",
    "/api/v1/agregacoes/cfem_arrecadada.csv?agrupar=ano&agrupar=mes&agrupar=municipio&agrupar=substancia&agrupar=titular",
    "/api/v1/agregacoes/cfem_estimada?agrupar=ano&agrupar=mes&agrupar=municipio&agrupar=categoria",
)


@pytest.fixture
def memoria_da_api_limpa() -> None:
    """Aqui o pacote é lido uma vez por módulo: troca a limpeza por teste do `conftest.py` de `tests/`."""


@pytest.fixture(scope="module")
def volume(tmp_path_factory: pytest.TempPathFactory, request: pytest.FixtureRequest) -> Iterator[TestClient]:
    manifesto = request.config.rootpath.parent / "data" / "indicadores.json"
    linhas = {i: linhas_de_volume(i, v["linhas"], bool(v["mensal"])) for i, v in VOLUMES.items()}
    pasta = publicar_pacote(tmp_path_factory.mktemp("volume") / "publicado", manifesto, linhas)
    with pytest.MonkeyPatch.context() as ambiente:
        ambiente.setenv("OBS_PUBLICADO_DIR", str(pasta))
        ambiente.setattr(dimensoes, "_ESTADO", dimensoes._Memoria())
        cliente = TestClient(app, raise_server_exceptions=False)
        assert cliente.get("/saude").json() == {"estado": "pronto"}
        yield cliente


def _medir(
    cliente: TestClient, url: str, vezes: int = 5, cabecalhos: dict[str, str] | None = None
) -> tuple[Response, float]:
    """A resposta e a mediana do tempo, em segundos; uma chamada antes, fora da conta."""
    resposta = cliente.get(url, headers=cabecalhos)
    tempos = []
    for _ in range(vezes):
        inicio = time.perf_counter()
        cliente.get(url, headers=cabecalhos)
        tempos.append(time.perf_counter() - inicio)
    return resposta, statistics.median(tempos)


def _gzip(resposta: Response) -> int:
    return len(gzip.compress(resposta.content, compresslevel=5))


@pytest.mark.parametrize("url", FRONT)
def test_consultas_do_front(volume: TestClient, url: str) -> None:
    resposta, segundos = _medir(volume, url)
    assert resposta.status_code == 200, resposta.text[:300]
    assert len(resposta.content) <= limites.MAX_BYTES_FRONT
    assert _gzip(resposta) <= limites.MAX_BYTES_GZIP_FRONT
    assert segundos <= limites.MAX_S_FRONT


@pytest.mark.parametrize("url", PESADAS)
def test_resposta_limitada_ou_recusada(volume: TestClient, url: str) -> None:
    """Qualquer pedido cabe nos limites, ou é recusado depressa dizendo como filtrar."""
    resposta, segundos = _medir(volume, url, vezes=1)
    if resposta.status_code == 422:
        assert url.startswith(E_), "só a dimensão econômica passa do limite de linhas"
        assert len(resposta.content) <= limites.MAX_BYTES_ERRO
        assert "indicador" in resposta.json()["detail"]
        assert str(limites.MAX_LINHAS) in resposta.json()["detail"]
        assert segundos <= limites.MAX_S_RECUSA
        return
    assert resposta.status_code == 200, resposta.text[:300]
    csv_ = resposta.headers["content-type"].startswith("text/csv")
    linhas = resposta.content.count(b"\r\n") - 1 if csv_ else len(resposta.json()["dados"])
    assert linhas <= limites.MAX_LINHAS
    assert len(resposta.content) <= (limites.MAX_BYTES_CSV if csv_ else limites.MAX_BYTES_JSON)
    assert _gzip(resposta) <= limites.MAX_BYTES_GZIP
    assert segundos <= (limites.MAX_S_CSV if csv_ else limites.MAX_S_JSON)


MAIOR = max(VOLUMES, key=lambda i: VOLUMES[i]["linhas"])
# O CSV mais pesado não é o de mais linhas: o texto de método e limitações deste indicador é mais longo.
MAIOR_CSV = "despesa_nao_cfem_empenhada"


def test_o_maior_indicador_sai_inteiro(volume: TestClient) -> None:
    """O limite não corta série: o indicador com mais linhas cabe numa resposta."""
    resposta, segundos = _medir(volume, f"{E_}?indicador={MAIOR}", vezes=1)
    assert resposta.status_code == 200, resposta.text[:300]
    assert len(resposta.json()["dados"]) == VOLUMES[MAIOR]["linhas"]
    assert len(resposta.content) <= limites.MAX_BYTES_JSON
    assert _gzip(resposta) <= limites.MAX_BYTES_GZIP
    assert segundos <= limites.MAX_S_JSON


@pytest.mark.parametrize("indicador", [MAIOR, MAIOR_CSV])
def test_o_maior_indicador_sai_inteiro_em_csv(volume: TestClient, indicador: str) -> None:
    """RN-ENT-03: todo indicador continua disponível inteiro em CSV aberto."""
    resposta, segundos = _medir(volume, f"{E_}.csv?indicador={indicador}", vezes=1)
    assert resposta.status_code == 200, resposta.text[:300]
    assert resposta.content.count(b"\r\n") - 1 == VOLUMES[indicador]["linhas"]
    assert len(resposta.content) <= limites.MAX_BYTES_CSV
    assert _gzip(resposta) <= limites.MAX_BYTES_GZIP
    assert segundos <= limites.MAX_S_CSV


def test_status(volume: TestClient) -> None:
    resposta, segundos = _medir(volume, "/api/v1/indicadores/status")
    assert resposta.status_code == 200
    assert len(resposta.content) <= limites.MAX_BYTES_STATUS
    assert segundos <= limites.MAX_S_STATUS


def test_saude_e_304(volume: TestClient) -> None:
    resposta, segundos = _medir(volume, "/saude")
    assert resposta.status_code == 200
    assert segundos <= limites.MAX_S_SAUDE
    etag = volume.get(FRONT[0]).headers["etag"]
    resposta, segundos = _medir(volume, FRONT[0], cabecalhos={"If-None-Match": etag})
    assert resposta.status_code == 304
    assert segundos <= limites.MAX_S_304


@pytest.mark.parametrize("sufixo", ["", ".csv"])
@pytest.mark.parametrize(
    ("rota", "consulta", "linhas"),
    [
        ("/api/v1/dimensoes/economica", "indicador=cfem_arrecadada", 24),
        ("/api/v1/dimensoes/economica", "indicador=cfem_arrecadada&periodicidade=anual", 2),
        ("/api/v1/dimensoes/economica", "indicador=pib_municipal&periodicidade=anual", 2),
        ("/api/v1/agregacoes/cfem_arrecadada", "agrupar=mes&agrupar=municipio", 24),
    ],
)
def test_fronteira_do_limite_de_linhas(
    pasta: Path,
    cliente: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    rota: str,
    consulta: str,
    linhas: int,
    sufixo: str,
) -> None:
    """Conta o que sai na resposta: no limite passa, uma linha acima é recusada."""
    url = f"{rota}{sufixo}?{consulta}"
    assert dimensoes.MAX_LINHAS == limites.MAX_LINHAS
    monkeypatch.setattr(dimensoes, "MAX_LINHAS", linhas)
    assert cliente.get(url).status_code == 200
    monkeypatch.setattr(dimensoes, "MAX_LINHAS", linhas - 1)
    recusa = cliente.get(url)
    assert recusa.status_code == 422
    assert f"{linhas} linhas" in recusa.json()["detail"]
    # A recusa sugere só o que a rota aceita.
    assert ("`limite`" if "/agregacoes/" in rota else "`indicador`") in recusa.json()["detail"]
