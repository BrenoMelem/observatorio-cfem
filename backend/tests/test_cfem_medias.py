"""Média da CFEM arrecadada por município do Pará e do Brasil (RN-CFE-27, D3 de 23/12/2026)."""

import csv
import io
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from observatorio.fontes.cfem_arrecadacao import CABECALHO, converter
from observatorio.modelo.lote import Lote, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.publicacao.pacote import publicar
from observatorio.validacao.cfem import ReferenciaNacional
from observatorio.validacao.cfem_estimada import ReferenciaEstadual
from observatorio.validacao.cfem_medias import INDICADOR, INDICADOR_ACUMULADA, acrescentar

PARAUAPEBAS, MARABA, AIMORES = ("1505536", "PA"), ("1504208", "PA"), ("3101102", "MG")
SEM_MUNICIPIO = ("0", "")


def _lote(pasta: Path, *, aberto: bool = False) -> Lote:
    """CSV sintético: 2020 inteiro e, se `aberto`, 2021 até março, com março abaixo do volume (RN-CFE-06)."""
    linhas = [("2020", str(m), PARAUAPEBAS, "100,00") for m in range(1, 13)]
    linhas += [("2020", "3", MARABA, "50,00"), ("2020", "6", AIMORES, "10,01")]
    linhas += [("2020", "1", SEM_MUNICIPIO, "0,05")]
    registros = {f"2020:{m}": 100 for m in range(1, 13)}
    if aberto:
        linhas += [("2021", str(m), PARAUAPEBAS, "7,00") for m in (1, 2, 3)]
        registros |= {"2021:1": 100, "2021:2": 100, "2021:3": 10}
    saida = io.StringIO()
    escritor = csv.writer(saida, quoting=csv.QUOTE_ALL)
    escritor.writerow(CABECALHO)
    for ano, mes, (codigo, uf), valor in linhas:
        campos = [ano, mes, "1", "2020", "PJ", "33592510000154", "FERRO", uf, codigo, "X", "0", "t"]
        escritor.writerow([*campos, valor, "2020-01-01"])
    caminho = pasta / "sintetico.csv"
    caminho.write_bytes(saida.getvalue().encode("latin-1"))
    return replace(converter(caminho, pasta / "bruto"), registros_mensais=registros)


def _nacional(valor: str) -> ReferenciaNacional:
    return ReferenciaNacional.model_validate(_referencia(valor))


def _estadual(valor: str) -> ReferenciaEstadual:
    return ReferenciaEstadual.model_validate(_referencia(valor) | {"uf": "PA"})


def _referencia(valor: str) -> dict[str, object]:
    return {
        "ano": 2020,
        "valor": valor,
        "documento": "sintético",
        "url": "https://sistemas.anm.gov.br/teste",
        "consultado_em": "2026-12-24",
        "sha256": "a" * 64,
    }


def _medias(
    lote: Lote, brasil: str = "1260.01", para: str = "1250.00"
) -> tuple[list[Observacao], dict[str, object]]:
    aprovado = Resultado(True, lote.observacoes, (), {})
    resultado = acrescentar(aprovado, lote, [_nacional(brasil)], [_estadual(para)])
    relatorio = resultado.relatorio["cfem_medias"]
    assert isinstance(relatorio, dict)
    return [o for o in resultado.observacoes if o.indicador in {INDICADOR, INDICADOR_ACUMULADA}], relatorio


def test_quatro_variantes_do_ano(tmp_path: Path) -> None:
    """RN-CFE-27: denominador com registro e todos, com e sem o foco; RN-MOD-17: o número usado sai junto."""
    medias, relatorio = _medias(_lote(tmp_path))
    ano = {
        (o.territorio_id, o.categoria): (o.valor, o.municipios_na_media)
        for o in medias
        if o.indicador == INDICADOR
    }
    assert ano == {
        ("15", "com_registro"): (Decimal("625.00"), 2),
        ("15", "todos"): (Decimal("8.68"), 144),
        ("15", "com_registro_sem_foco"): (Decimal("50.00"), 1),
        ("15", "todos_sem_foco"): (Decimal("0.35"), 142),
        ("1", "com_registro"): (Decimal("420.00"), 3),
        ("1", "todos"): (Decimal("0.23"), 5570),
        ("1", "com_registro_sem_foco"): (Decimal("30.01"), 2),
        ("1", "todos_sem_foco"): (Decimal("0.01"), 5568),
    }
    assert {o.estado_validacao for o in medias} == {"validado"}
    assert relatorio["sem_municipio_identificado"] == {"2020": "0.05"}


def test_acumulada_conta_o_municipio_uma_vez(tmp_path: Path) -> None:
    """RN-CFE-27: soma de janeiro até o mês; o denominador só cresce quando um município novo aparece."""
    medias, _ = _medias(_lote(tmp_path))
    para = {
        o.mes: (o.valor, o.municipios_na_media)
        for o in medias
        if (o.indicador, o.territorio_id, o.categoria) == (INDICADOR_ACUMULADA, "15", "com_registro")
    }
    assert len(para) == 12
    assert para[2] == (Decimal("200.00"), 1)
    assert para[3] == (Decimal("175.00"), 2)
    assert para[12] == (Decimal("625.00"), 2)


def test_ano_aberto_so_meses_fechados(tmp_path: Path) -> None:
    """RN-CFE-06: março, abaixo do volume, fica fora; a média do ano sai provisória, até fevereiro."""
    medias, _ = _medias(_lote(tmp_path, aberto=True))
    aberto = [o for o in medias if o.ano == 2021]
    assert {o.estado_validacao for o in aberto} == {"provisório"}
    assert {o.conferencia for o in aberto} == {"sem referência"}
    assert {o.mes for o in aberto if o.indicador == INDICADOR_ACUMULADA} == {1, 2}
    (ano,) = [
        o for o in aberto if (o.indicador, o.territorio_id, o.categoria) == (INDICADOR, "15", "com_registro")
    ]
    assert (ano.valor, ano.mes, ano.mes_referencia) == (Decimal("14.00"), None, 2)
    assert ano.aviso is not None
    assert not [o for o in aberto if o.categoria == "com_registro_sem_foco"]  # sem município, sem média


def test_brasil_trava_e_para_informa(tmp_path: Path) -> None:
    """RN-VPU-07, RN-CFE-12: divergência acima de 1% tira o Brasil da publicação e só marca o Pará."""
    medias, relatorio = _medias(_lote(tmp_path), brasil="2000.00", para="2000.00")
    assert {(o.territorio_id, o.conferencia) for o in medias} == {("15", "divergente")}
    fora = relatorio["fora_da_publicacao"]
    assert isinstance(fora, list) and len(fora) == 1 and "Brasil 2020" in fora[0]


def test_lote_reprovado_nao_tem_media(tmp_path: Path) -> None:
    """RN-VPU-01."""
    reprovado = Resultado(False, (), ("erro",), {})
    assert acrescentar(reprovado, _lote(tmp_path), [], []) is reprovado


def test_api_serve_as_medias(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> None:
    """RN-CFE-27, RN-ENT-05: a rota por dimensão filtra a variante pela categoria e avisa o denominador."""
    from observatorio.api.main import app

    publicado = tmp_path / "publicado"
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(publicado))
    lote = _lote(tmp_path)
    aprovado = Resultado(True, lote.observacoes, (), {})
    publicar(acrescentar(aprovado, lote, [_nacional("1260.01")], []), publicado, manifesto)
    corpo = (
        TestClient(app)
        .get("/api/v1/dimensoes/economica", params={"indicador": INDICADOR, "categoria": "todos"})
        .json()
    )
    assert {(o["territorio_nome"], o["valor"], o["municipios_na_media"]) for o in corpo["dados"]} == {
        ("Pará", "8.68", 144),
        ("Brasil", "0.23", 5570),
    }
    assert any("denominador" in nota for nota in corpo["notas"])
