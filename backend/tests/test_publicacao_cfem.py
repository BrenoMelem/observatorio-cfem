"""RN-VPU-01/02/03, RN-ENT-01: pacote atômico e leitura consistente."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_fonte_cfem import arquivo_sintetico

from observatorio.fontes.cfem_arrecadacao import converter
from observatorio.validacao.cfem import Referencia, Resultado, validar


def lote_aprovado(pasta: Path) -> Resultado:
    lote = converter(arquivo_sintetico(pasta), pasta / "bruto")
    lote = replace(lote, registros_mensais={f"2025:{m}": 100 for m in range(1, 13)})
    ref = Referencia.model_validate(
        {
            "municipio_id": "1505536",
            "ano": 2025,
            "mes": 1,
            "valor": "0.01",
            "documento": "Fixture sintética, não é evidência real",
            "url": "https://sistemas.anm.gov.br/teste",
            "consultado_em": "2026-11-23",
            "sha256": "a" * 64,
        }
    )
    return validar(lote, [ref])


def test_publicacao_api_decimal_e_conservacao(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-03/12, RN-ENT-01: reprovação não muda os bytes publicados."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    versao = publicar(resultado, pasta, manifesto)
    antes = (pasta / "pacote.json").read_bytes()
    with pytest.raises(ValueError):
        publicar(replace(resultado, aprovado=False), pasta, manifesto)
    assert (pasta / "pacote.json").read_bytes() == antes
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica").json()
    assert corpo["versao_dados"] == versao
    assert corpo["dados"][0]["valor"] == "0.01"
    assert cliente.get("/saude").json()["estado"] == "pronto"
    assert cliente.get("/api/v1/dimensoes/economica.csv").status_code == 200


def test_corrupcao_nao_expoe_dados(tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """RN-VPU-01: hash divergente invalida o pacote inteiro."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    versao = publicar(lote_aprovado(tmp_path), pasta, manifesto)
    (pasta / "versoes" / versao / "cfem_arrecadada.parquet").write_bytes(b"corrompido")
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    assert TestClient(app).get("/api/v1/dimensoes/economica").status_code == 503


def test_falha_antes_da_troca_preserva_pacote(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-03: falha de rename não publica versão parcial."""
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    resultado = lote_aprovado(tmp_path)
    publicar(resultado, pasta, manifesto)
    antes = (pasta / "pacote.json").read_bytes()

    def falhar(self: Path, target: str | Path) -> Path:
        raise OSError("Falha simulada de disco")

    monkeypatch.setattr(Path, "replace", falhar)
    with pytest.raises(OSError):
        publicar(resultado, pasta, manifesto)
    assert (pasta / "pacote.json").read_bytes() == antes


def test_media_de_grupo_pode_sumir_sem_bloquear_publicacao(tmp_path: Path, manifesto: Path) -> None:
    """RN-VPU-02: média de grupo recalculada não bloqueia o lote quando some."""
    from observatorio.publicacao.pacote import publicar

    base = lote_aprovado(tmp_path)
    observacao = base.observacoes[0]
    grupo = observacao.model_copy(
        update={
            "nivel_territorial": "grupo",
            "grupo": "mineradores_pa",
            "municipio_id": None,
            "municipio_nome": None,
        }
    )
    pasta = tmp_path / "publicado"
    publicar(replace(base, observacoes=(grupo,)), pasta, manifesto)
    antes = (pasta / "pacote.json").read_bytes()

    outro = grupo.model_copy(update={"grupo": "demais_ri"})
    versao = publicar(replace(base, observacoes=(outro,)), pasta, manifesto)

    assert (pasta / "pacote.json").read_bytes() != antes
    relatorio = json.loads((pasta / "versoes" / versao / "qualidade-cfem.json").read_text())
    assert any(
        alerta["tipo"] == "media_ausente"
        and alerta["indicador"] == grupo.indicador
        and alerta["grupo"] == "mineradores_pa"
        and alerta["ano"] == grupo.ano
        for alerta in relatorio["alertas_grupos"]
    )


def test_queda_de_membros_do_grupo_aparece_no_relatorio(tmp_path: Path, manifesto: Path) -> None:
    """RN-VPU-02: a redução do grupo é informada sem bloquear a publicação."""
    from observatorio.publicacao.pacote import publicar

    base = lote_aprovado(tmp_path)
    relatorio_antigo: dict[str, object] = {
        "cfem": {"comparacao": {"grupos": {"mineradores_pa": {"2025": {"municipios": 5}}}}}
    }
    relatorio_novo: dict[str, object] = {
        "cfem": {"comparacao": {"grupos": {"mineradores_pa": {"2025": {"municipios": 3}}}}}
    }
    pasta = tmp_path / "publicado"
    publicar(replace(base, relatorio=relatorio_antigo), pasta, manifesto)

    versao = publicar(replace(base, relatorio=relatorio_novo), pasta, manifesto)

    relatorio = json.loads((pasta / "versoes" / versao / "qualidade-cfem.json").read_text())
    assert {
        "tipo": "municipios_reduzidos",
        "grupo": "mineradores_pa",
        "ano": 2025,
        "antes": 5,
        "agora": 3,
    } in relatorio["alertas_grupos"]


def test_provisorio_so_no_ano_aberto_e_sem_total_anual(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-CFE-05/06: mês provisório do ano aberto é publicado e servido, mas não soma total anual."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    resultado = lote_aprovado(tmp_path)
    validado = resultado.observacoes[0]
    anterior = validado.model_copy(update={"ano": 2024})
    provisorio = validado.model_copy(update={"estado_validacao": "provisório"})
    pasta = tmp_path / "publicado"
    publicar(replace(resultado, observacoes=(anterior, provisorio)), pasta, manifesto)
    with pytest.raises(ValueError, match="ano aberto"):
        publicar(
            replace(
                resultado,
                observacoes=(anterior.model_copy(update={"estado_validacao": "provisório"}), provisorio),
            ),
            tmp_path / "outro",
            manifesto,
        )
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    mensal = cliente.get("/api/v1/dimensoes/economica").json()["dados"]
    assert [(o["ano"], o["estado_validacao"]) for o in mensal] == [(2024, "validado"), (2025, "provisório")]
    anual = cliente.get("/api/v1/dimensoes/economica?periodicidade=anual").json()
    assert anual["dados"] == []
    assert any("2025" in nota for nota in anual["notas"])


def test_pacote_anterior_sem_colunas_de_categoria_e_grupo() -> None:
    """RN-VPU-02, RN-MOD-03: um parcial anterior às colunas `categoria`, `grupo` e `territorio_id` não derruba a publicação.

    Em 05/12/2026 a coleta do SICONFI caiu ao publicar sobre o parcial de 26/11/2026, anterior à coluna `grupo`.
    """
    import polars as pl

    from observatorio.publicacao.pacote import _chaves, _chaves_medias

    antigo = pl.DataFrame(
        {"municipio_id": ["1505635"], "nivel_territorial": ["município"], "ano": [2024], "mes": [None]},
        schema={"municipio_id": pl.String, "nivel_territorial": pl.String, "ano": pl.Int64, "mes": pl.Int64},
    )
    assert _chaves_medias(antigo) == set()
    assert _chaves(antigo) == {("1505635", None, None, 2024, None, None)}


def test_filtro_por_indicador(tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """RN-ENT-03: o consumidor pede só os indicadores que usa; indicador de outra dimensão é 422."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica", params={"indicador": ["cfem_arrecadada"]}).json()
    assert {d["indicador"] for d in corpo["dados"]} == {"cfem_arrecadada"}
    assert [s["indicador"] for s in corpo["status"]] == ["cfem_arrecadada"]
    assert list(corpo["metadados"]) == ["cfem_arrecadada"]
    assert corpo["filtros"]["indicador"] == "cfem_arrecadada"
    sem_dado = cliente.get("/api/v1/dimensoes/economica", params={"indicador": "preco_cobre"}).json()
    assert sem_dado["dados"] == [] and sem_dado["status"][0]["situacao"] == "sem_dado_validado"
    todos = cliente.get("/api/v1/dimensoes/economica").json()
    assert todos["filtros"]["indicador"] is None and len(todos["status"]) > 1
    for rota in ("/api/v1/dimensoes/economica", "/api/v1/dimensoes/economica.csv"):
        assert cliente.get(rota, params={"indicador": "populacao_estimada"}).status_code == 422
    csv = cliente.get("/api/v1/dimensoes/economica.csv", params={"indicador": "preco_cobre"}).text
    assert csv.count("\n") == 1


def test_leitura_reaproveitada_confere_os_hashes(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-01: a leitura guardada da versão não dispensa a conferência; corrupção depois dela ainda dá 503."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    versao = publicar(lote_aprovado(tmp_path), pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    assert cliente.get("/api/v1/dimensoes/economica").status_code == 200
    (pasta / "versoes" / versao / "cfem_arrecadada.parquet").write_bytes(b"corrompido")
    assert cliente.get("/api/v1/dimensoes/economica").status_code == 503
