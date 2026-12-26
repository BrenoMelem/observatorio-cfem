"""Pacotes e clientes dos testes de contrato."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from fastapi.testclient import TestClient

from contrato.apoio_contrato import pequeno
from observatorio.api.main import app


@pytest.fixture
def pasta(tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    destino = pequeno(tmp_path / "publicado", manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(destino))
    return destino


@pytest.fixture
def cliente() -> Iterator[TestClient]:
    """Erro não tratado vira resposta 500, para o teste falhar pelo status e não pela exceção."""
    yield TestClient(app, raise_server_exceptions=False)


@pytest.fixture(scope="session")
def contrato(request: pytest.FixtureRequest) -> dict[str, Any]:
    """O OpenAPI versionado, que é o que o front lê (RN-ENT-03)."""
    caminho = request.config.rootpath.parent / "docs" / "api" / "openapi-producao.yaml"
    carregado: dict[str, Any] = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    return carregado
