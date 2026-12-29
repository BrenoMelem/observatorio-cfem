"""Divisão do ICMS repassado entre os municípios da RI (RN-ENT-12 e RN-MOD-03, decisões de 19/12/2026).

Usa o recorte real de Piçarra 2024 (`fixtures/siconfi/README.md`), em que a cota-parte do ICMS coincide ao
centavo com o RREO, e lotes montados à mão para as contas com os 12 municípios e com municípios faltando.
"""

import io
import json
from csv import reader as leitor_csv
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_siconfi import ANO, ENTE, FIXTURES, coletar

from observatorio.fontes import siconfi_receitas as receitas
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.validacao import siconfi as validacao

NA_RI = validacao.INDICADOR_ICMS_NA_RI
NO_PA = validacao.INDICADOR_RI_NO_ICMS_PA


def _icms(codigo: str, ano: int, valor: str, conferencia: str = "conferido") -> Observacao:
    return Observacao(
        indicador=receitas.INDICADOR_ICMS,
        municipio_id=codigo,
        municipio_nome=MUNICIPIOS[codigo],
        nivel_territorial="município",
        ano=ano,
        mes=None,
        valor=Decimal(valor),
        unidade="BRL nominal",
        natureza_valor="informado",
        estado_validacao="validado",
        fonte=receitas.FONTES[receitas.INDICADOR_ICMS],
        edicao_fonte=f"DCA Homologado {ano + 1}-05-30",
        atualizado_em="2026-12-19T00:00:00+00:00",
        versao_tratamento="1.0.0",
        conferencia=conferencia,
    )


def test_cota_parte_icms_da_dca_real_e_sem_dca() -> None:
    """RN-ENT-12 (19/12/2026): a mesma conta e coluna da cota-parte; sem DCA I-C, o motivo, nunca zero."""
    itens = json.loads((FIXTURES / "dca-ic.json").read_text(encoding="utf-8"))["items"]
    assert receitas.cota_parte_icms(itens, ANO) == Decimal("15657160.27")
    assert receitas.cota_parte_icms([], ANO) == "sem DCA Anexo I-C na API"
    assert receitas.cota_parte_icms(itens, 2013) == "sem a linha 1.7.2.2.01.01.00 na DCA Anexo I-C"


def test_amostra_real_herda_a_marca_e_avisa_os_faltantes(tmp_path: Path) -> None:
    """RN-ENT-12 (19/12/2026): com só Piçarra entre os 12, as duas partes são 100%, com os avisos."""
    resultado = validacao.validar(coletar(tmp_path))
    assert resultado.aprovado
    saida = {o.indicador: o for o in resultado.observacoes if o.indicador in validacao.INDICADORES_ICMS}
    municipio, para = saida[NA_RI], saida[NO_PA]
    assert (municipio.municipio_id, municipio.ano, municipio.valor) == (ENTE, ANO, Decimal("100.00"))
    assert municipio.conferencia == "conferido" and municipio.unidade == "%"
    assert municipio.aviso == "1 de 12 municípios da RI com DCA"
    assert (para.nivel_territorial, para.territorio_id, para.territorio_nome) == ("estado", "15", "Pará")
    assert para.municipio_id is None and para.conferencia is None
    # Abaetetuba, de fora da RI, está no cadastro e não tem DCA na API falsa.
    assert para.aviso == "1 de 12 municípios da RI com DCA; 1 município(s) do Pará sem DCA no ano"
    relatorio = resultado.relatorio["receitas"]
    assert isinstance(relatorio, dict)
    assert relatorio["divisao_icms"]["anos"]["2024"]["pa_sem_valor"] == ["1500107"]
    # 2023 não tem DCA na API falsa: nada sai, nem como zero (RN-MOD-10).
    assert not any(o.ano == 2023 for o in saida.values())


def _lote_com(tmp_path: Path, valores: dict[str, str], fora: dict[str, Decimal | str]) -> list[Observacao]:
    lote = replace(
        coletar(tmp_path),
        icms_uf={(c, 2020): v for c, v in fora.items()},
        municipios_uf=tuple(sorted({*MUNICIPIOS, *fora})),
    )
    observacoes, _ = validacao.divisao_icms(lote, [_icms(c, 2020, v) for c, v in valores.items()])
    return observacoes


def test_divisao_com_os_doze_e_parte_no_para(tmp_path: Path) -> None:
    """RN-ENT-12: cada um sobre a soma da RI, e a RI sobre a soma do Pará, com duas casas e sem aviso."""
    valores = dict.fromkeys(MUNICIPIOS, "100.00")
    valores["1505536"] = "1200.00"  # Parauapebas: 1200 de 2300
    saida = _lote_com(tmp_path, valores, {"1500107": Decimal("2300.00"), "1500206": Decimal(0)})
    partes = {o.municipio_id: o.valor for o in saida if o.indicador == NA_RI}
    assert partes["1505536"] == Decimal("52.17") and partes["1502152"] == Decimal("4.35")
    para = next(o for o in saida if o.indicador == NO_PA)
    assert para.valor == Decimal("50.00") and para.aviso is None  # 2300 de 4600
    assert all(o.aviso is None for o in saida)


def test_falta_de_dca_na_ri_e_no_para_sai_com_aviso(tmp_path: Path) -> None:
    """RN-ENT-12 (19/12/2026, caso de 2013): a divisão sai entre os que têm DCA, com "N de 12"."""
    valores = {c: "100.00" for c in list(MUNICIPIOS)[:10]}
    saida = _lote_com(
        tmp_path, valores, {"1500107": Decimal("1000.00"), "1500206": "sem DCA Anexo I-C na API"}
    )
    partes = [o for o in saida if o.indicador == NA_RI]
    assert len(partes) == 10 and {o.valor for o in partes} == {Decimal("10.00")}
    assert {o.aviso for o in partes} == {"10 de 12 municípios da RI com DCA"}
    para = next(o for o in saida if o.indicador == NO_PA)
    assert para.valor == Decimal("50.00")
    assert para.aviso == "10 de 12 municípios da RI com DCA; 1 município(s) do Pará sem DCA no ano"


def test_sem_os_demais_municipios_do_para_nao_ha_linha_do_estado(tmp_path: Path) -> None:
    """RN-ENT-12: sem a DCA dos demais municípios do Pará no lote, a parte da RI no Pará não é calculada."""
    lote = replace(coletar(tmp_path), icms_uf={}, municipios_uf=())
    saida, relatorio = validacao.divisao_icms(lote, [_icms("1505536", 2020, "10.00")])
    assert [o.indicador for o in saida] == [NA_RI]
    assert "não calculado" in str(relatorio["anos"])


def test_relatorio_icms_rastreia_denominador_e_motivos_por_municipio(tmp_path: Path) -> None:
    """RN-ENT-12 e RN-VPU-06: o relatório reconstitui o denominador e distingue zero de cota não apurada."""
    parauapebas, canaa = "1505536", "1502152"
    sem_dca = "sem DCA Anexo I-C na API"
    sem_conta = "sem a linha de ICMS na DCA Anexo I-C"
    duplicada = "linhas repetidas com valores diferentes (RN-VPU-11)"
    lote = replace(
        coletar(tmp_path),
        ausencias_receitas={(canaa, 2020, receitas.INDICADOR_ICMS): sem_conta},
        icms_uf={
            ("1500107", 2020): Decimal("0.00"),
            ("1500206", 2020): Decimal("12.89"),
            ("1500305", 2020): sem_dca,
            ("1500347", 2020): duplicada,
        },
        municipios_uf=tuple(sorted({*MUNICIPIOS, "1500107", "1500206", "1500305", "1500347", "1500404"})),
    )
    _, relatorio = validacao.divisao_icms(lote, [_icms(parauapebas, 2020, "10.12")])
    anos = relatorio["anos"]
    assert isinstance(anos, dict)
    ano = anos["2020"]
    assert (ano["numerador_ri"], ano["denominador_pa"]) == ("10.12", "23.01")
    assert ano["contribuicoes_ri"] == {parauapebas: "10.12"}
    assert ano["contribuicoes_pa"] == {"1500107": "0.00", "1500206": "12.89", parauapebas: "10.12"}
    assert canaa in ano["ri_sem_dca"] and ano["ausencias_ri"][canaa] == sem_conta
    assert ano["pa_sem_valor"] == ["1500305", "1500347", "1500404"]
    assert {c: ano["ausencias_pa"][c] for c in (canaa, *ano["pa_sem_valor"])} == {
        canaa: sem_conta,
        "1500305": sem_dca,
        "1500347": duplicada,
        "1500404": "cota-parte do ICMS não apurada neste lote",
    }


def test_nivel_estado_exige_territorio() -> None:
    """RN-MOD-03 (exceções de 15/12 e 19/12/2026): `estado` e `pais` vêm com o território e sem município."""
    base = _icms("1505536", 2020, "10.00").model_dump()
    estado = {**base, "nivel_territorial": "estado", "municipio_id": None, "municipio_nome": None}
    assert Observacao(**{**estado, "territorio_id": "15", "territorio_nome": "Pará"}).territorio_id == "15"
    with pytest.raises(ValidationError):
        Observacao(**estado)
    with pytest.raises(ValidationError):
        Observacao(**{**base, "territorio_id": "15", "territorio_nome": "Pará"})
    with pytest.raises(ValidationError):
        Observacao(**{**estado, "municipio_id": "1505536", "territorio_id": "15", "territorio_nome": "Pará"})


def test_api_serve_a_linha_do_para_e_o_csv_traz_o_territorio(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01, RN-ENT-05, RN-ENT-12: a API serve a linha `estado`, e o CSV traz o território."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    publicar(validacao.validar(coletar(tmp_path)), pasta, manifesto, qualidade="qualidade-siconfi.json")
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica", params={"indicador": NO_PA}).json()
    (linha,) = corpo["dados"]
    assert (linha["nivel_territorial"], linha["territorio_id"], linha["valor"]) == ("estado", "15", "100.00")
    csv = cliente.get("/api/v1/dimensoes/economica.csv", params={"indicador": NO_PA}).text
    # O `aviso` tem ";" e sai entre aspas: a leitura tem de ser a do módulo csv.
    cabecalho, dados = list(leitor_csv(io.StringIO(csv.removeprefix("\ufeff")), delimiter=";"))[:2]
    assert dados[cabecalho.index("territorio_nome")] == "Pará"
    # O filtro de município esconde a linha do Pará, como a da RI.
    filtrado = cliente.get("/api/v1/dimensoes/economica", params={"indicador": NO_PA, "municipio_id": ENTE})
    assert filtrado.json()["dados"] == []
