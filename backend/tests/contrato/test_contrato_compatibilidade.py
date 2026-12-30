"""Um pacote válido anterior continua disponível na troca da API (RN-VPU-03)."""

import csv
import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from contrato.apoio_contrato import linha, publicar_pacote
from observatorio.api.services import dimensoes

ECONOMICA = "/api/v1/dimensoes/economica"


@pytest.mark.parametrize(
    "ausentes",
    [
        ("participacao_icms_na_ri", "participacao_ri_no_icms_pa"),
        ("cfem_arrecadada_detalhada", "cfem_arrecadada_media", "cfem_arrecadada_media_acumulada"),
        ("cfem_cota_municipal_media", "cfem_cota_municipal_regra_atual_media_acumulada"),
        ("cfem_autuada", "cfem_autuacao", "cfem_autuada_media"),
        ("participacao_pib_para", "participacao_pib_brasil", "atividade_principal_vab"),
        ("impostos_proprios", "iptu", "issqn", "cota_parte_fpm", "percentual_impostos_no_pib"),
    ],
)
def test_familia_posterior_ausente(
    tmp_path: Path,
    manifesto: Path,
    monkeypatch: pytest.MonkeyPatch,
    cliente: TestClient,
    ausentes: tuple[str, ...],
) -> None:
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    for id_ in ausentes:
        del definicoes[id_]
    caminho = tmp_path / "indicadores.json"
    caminho.write_text(json.dumps(definicoes), encoding="utf-8")
    publicar_pacote(tmp_path, caminho, {"cfem_arrecadada": [linha("cfem_arrecadada", mes=1)]})
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))
    filtros = {"indicador": ["cfem_arrecadada", *ausentes]}

    resposta = cliente.get(ECONOMICA, params=filtros)
    assert resposta.status_code == 200
    assert [o["indicador"] for o in resposta.json()["dados"]] == ["cfem_arrecadada"]
    status = {s["indicador"]: s for s in resposta.json()["status"]}
    for id_ in ausentes:
        assert status[id_]["situacao"] == "sem_dado_validado"
        assert "anterior" in status[id_]["motivo"]

    download = cliente.get(ECONOMICA + ".csv", params=filtros)
    assert download.status_code == 200
    assert set(download.headers["X-Indicadores-Ausentes"].split(",")) == set(ausentes)
    assert [
        o["indicador"] for o in csv.DictReader(io.StringIO(download.text.lstrip("\ufeff")), delimiter=";")
    ] == ["cfem_arrecadada"]


def test_pib_do_pacote_anterior_e_rollback(
    tmp_path: Path,
    manifesto: Path,
    monkeypatch: pytest.MonkeyPatch,
    cliente: TestClient,
) -> None:
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    minimos = (
        "populacao_estimada",
        "cfem_arrecadada",
        "despesa_funcao_empenhada",
        "despesa_funcao_liquidada",
        "despesa_funcao_paga",
        "preco_cobre",
    )
    antigo = {id_: definicoes[id_] for id_ in minimos} | {
        "pib_municipal": definicoes["pib"],
        "preco_minerio_ferro": definicoes["preco_minerio_ferro_contrato"],
    }
    caminho = tmp_path / "indicadores.json"
    caminho.write_text(json.dumps(antigo), encoding="utf-8")
    publicar_pacote(tmp_path, caminho, {"pib_municipal": [linha("pib_municipal", ano=2021)]})
    ponteiro = tmp_path / "pacote.json"
    rollback = ponteiro.read_bytes()
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))

    def conferir(ano: int) -> None:
        resposta = cliente.get(ECONOMICA, params={"indicador": "pib"})
        assert resposta.status_code == 200
        assert [(o["indicador"], o["ano"]) for o in resposta.json()["dados"]] == [("pib", ano)]
        download = cliente.get(ECONOMICA + ".csv", params={"indicador": "pib"})
        assert download.status_code == 200
        assert f"pib;1505536;Parauapebas;município;{ano};" in download.text

    def aguardar_troca() -> None:
        cliente.get(ECONOMICA, params={"indicador": "pib"})
        leitura = dimensoes._ESTADO.leitura
        assert leitura is not None
        leitura.join(timeout=10)
        assert not leitura.is_alive()

    conferir(2021)
    caminho.write_text(json.dumps(definicoes), encoding="utf-8")
    publicar_pacote(tmp_path, caminho, {"pib": [linha("pib", ano=2023)]})
    aguardar_troca()
    conferir(2023)

    ponteiro.write_bytes(rollback)
    aguardar_troca()
    conferir(2021)
    assert cliente.get(ECONOMICA, params={"indicador": "pib_municipal"}).status_code == 422
