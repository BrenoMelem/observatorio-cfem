"""ETag e 304 nas rotas de dados (decisão do mantenedor de 09/12/2026, etapa 5 do plano de desempenho)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_publicacao_cfem import lote_aprovado

from observatorio.api.main import app
from observatorio.api.services import dimensoes
from observatorio.publicacao.pacote import publicar

ROTAS_DIMENSAO = ["/api/v1/dimensoes/economica", "/api/v1/dimensoes/economica.csv"]
ROTAS = [*ROTAS_DIMENSAO, "/api/v1/indicadores/status"]


@pytest.fixture
def pasta(tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    destino = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), destino, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(destino))
    return destino


@pytest.mark.parametrize("rota", ROTAS)
def test_mesmo_etag_responde_304_sem_corpo(pasta: Path, rota: str) -> None:
    """RN-ENT-01: com o pacote igual, o navegador reaproveita a resposta que já tem; a API não manda corpo."""
    cliente = TestClient(app)
    primeira = cliente.get(rota)
    etag = primeira.headers["etag"]

    repetida = cliente.get(rota, headers={"If-None-Match": etag})

    assert primeira.status_code == 200
    assert etag.startswith('W/"')
    assert primeira.headers["cache-control"] == "no-cache"
    assert repetida.status_code == 304
    assert repetida.content == b""
    assert repetida.headers["etag"] == etag


def test_parametros_diferentes_tem_etag_diferente(pasta: Path) -> None:
    """Cada recorte tem o seu ETag: o de um filtro não vale para outro."""
    cliente = TestClient(app)
    todos = cliente.get("/api/v1/dimensoes/economica").headers["etag"]
    filtrada = cliente.get(
        "/api/v1/dimensoes/economica?municipio_id=1505536", headers={"If-None-Match": todos}
    )

    assert filtrada.status_code == 200
    assert filtrada.headers["etag"] != todos


@pytest.mark.parametrize("rota", ROTAS_DIMENSAO)
def test_etag_preserva_ordem_dos_valores_repetidos(pasta: Path, rota: str) -> None:
    """RN-ENT-01: inverter valores de um parâmetro escalar muda o filtro efetivo e o ETag."""
    cliente = TestClient(app)
    primeira = cliente.get(f"{rota}?municipio_id=0000000&municipio_id=1505536&ano_inicio=2025")
    assert primeira.status_code == 200
    assert b"1505536" in primeira.content
    etag = primeira.headers["etag"]

    mesma = cliente.get(
        f"{rota}?municipio_id=0000000&ano_inicio=2025&municipio_id=1505536",
        headers={"If-None-Match": etag},
    )
    outra = cliente.get(
        f"{rota}?municipio_id=1505536&municipio_id=0000000&ano_inicio=2025",
        headers={"If-None-Match": etag},
    )

    assert mesma.status_code == 304
    assert outra.status_code == 200
    assert outra.headers["etag"] != etag
    assert b"1505536" not in outra.content


def test_versao_nova_muda_o_etag(pasta: Path, tmp_path: Path, manifesto: Path) -> None:
    """RN-ENT-01, RN-VPU-03: com um pacote novo no ponteiro, o ETag antigo não vale e a resposta nova vem inteira."""
    cliente = TestClient(app)
    antigo = cliente.get("/api/v1/dimensoes/economica").headers["etag"]

    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    definicoes["cfem_arrecadada"]["limitacoes"] = "Texto revisado para o teste."
    outro = tmp_path / "indicadores.json"
    outro.write_text(json.dumps(definicoes, ensure_ascii=False), encoding="utf-8")
    publicar(lote_aprovado(tmp_path), pasta, outro)
    assert cliente.get("/api/v1/dimensoes/economica", headers={"If-None-Match": antigo}).status_code == 304
    leitura = dimensoes._ESTADO.leitura  # D3: a anterior é servida até a nova estar lida
    assert leitura is not None
    leitura.join(timeout=10)
    nova = cliente.get("/api/v1/dimensoes/economica", headers={"If-None-Match": antigo})

    assert nova.status_code == 200
    assert nova.headers["etag"] != antigo
    assert nova.json()["metadados"]["cfem_arrecadada"]["limitacoes"] == "Texto revisado para o teste."


def test_pacote_corrompido_nao_responde_304(pasta: Path) -> None:
    """RN-VPU-01: o ETag é conferido depois dos hashes; arquivo corrompido dá 503, nunca 'não mudou'."""
    cliente = TestClient(app)
    etag = cliente.get("/api/v1/dimensoes/economica").headers["etag"]
    versao = json.loads((pasta / "pacote.json").read_text(encoding="utf-8"))["versao"]
    (pasta / "versoes" / versao / "cfem_arrecadada.parquet").write_bytes(b"corrompido")

    assert cliente.get("/api/v1/dimensoes/economica", headers={"If-None-Match": etag}).status_code == 503


@pytest.mark.parametrize("rota", ROTAS_DIMENSAO)
def test_manifesto_sem_indicador_base_nao_responde_304(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch, rota: str
) -> None:
    """RN-VPU-03: hashes válidos não dispensam as definições que já existiam na Fase 1."""
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    del definicoes["despesa_funcao_liquidada"]
    incompleto = tmp_path / "indicadores.json"
    incompleto.write_text(json.dumps(definicoes, ensure_ascii=False), encoding="utf-8")
    destino = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), destino, incompleto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(destino))
    cliente = TestClient(app)

    resposta = cliente.get(rota, headers={"If-None-Match": "*"})

    assert resposta.status_code == 503
    assert resposta.json()["detail"].endswith("sem: despesa_funcao_liquidada")


def test_erro_de_filtro_continua_antes_do_etag(pasta: Path) -> None:
    """Filtro inválido segue respondendo 422 e dimensão desconhecida 404, mesmo com `If-None-Match: *`."""
    cliente = TestClient(app)
    assert (
        cliente.get("/api/v1/dimensoes/economica?municipio_id=12", headers={"If-None-Match": "*"}).status_code
        == 422
    )
    assert cliente.get("/api/v1/dimensoes/inexistente", headers={"If-None-Match": "*"}).status_code == 404
