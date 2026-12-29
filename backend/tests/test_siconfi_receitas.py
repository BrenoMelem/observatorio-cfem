"""Receita corrente, cota-parte do ICMS e investimento pela DCA (RN-ENT-12, decisões de 15/11, 20/11 e 05/12/2026).

Usa o recorte real de Piçarra 2024 (`fixtures/siconfi/README.md`): a DCA, Anexos I-C e I-D, o RREO do 6º
bimestre, Anexos 1 e 3, e a MSC de dezembro, que em 05/12/2026 coincidiram ao centavo nos quatro indicadores. Os impostos (RN-IND-14) usam também `dca-ic-periodos.json`.
"""

import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_siconfi import ANO, COLUNAS_ESPERADAS, ENTE, FIXTURES, coletar

from observatorio.fontes import siconfi_receitas as receitas
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.validacao import siconfi as validacao

ESPERADOS = {
    receitas.INDICADOR_BRUTA: (Decimal("107232310.12"), "1.0.0.0.00.0.0", "RREO Anexo 3"),
    receitas.INDICADOR_LIQUIDA: (Decimal("101020724.69"), "1.0.0.0.00.0.0", "RREO Anexo 1"),
    receitas.INDICADOR_ICMS: (Decimal("15657160.27"), "1.7.2.1.50.0.0", "RREO Anexo 3"),
    receitas.INDICADOR_INVESTIMENTO: (Decimal("19713458.43"), "4.4.00.00.00.00", "RREO Anexo 1"),
    receitas.INDICADOR_IMPOSTOS: (Decimal("3207814.07"), "1.1.1.0.00.0.0", "RREO Anexo 1"),
    receitas.INDICADOR_IPTU: (Decimal("93696.16"), "1.1.1.2.50.0.0", "RREO Anexo 3"),
    receitas.INDICADOR_ISSQN: (Decimal("1356921.71"), "1.1.1.4.51.1.0", "RREO Anexo 3"),
    receitas.INDICADOR_FPM: (Decimal("19095798.58"), "1.7.1.1.51.0.0", "RREO Anexo 3"),
    receitas.INDICADOR_SUS: (
        Decimal("15059216.63"),
        "1.7.1.3.00.0.0 + 1.7.2.3.00.0.0",
        "MSC de dezembro",  # a API não tem linha do SUS no RREO
    ),
    receitas.INDICADOR_FUNDEB: (
        Decimal("36454413.26"),
        "1.7.5.1.00.0.0 + 1.7.1.5.00.0.0",
        "RREO Anexo 3",
    ),
}


def _publicadas(resultado_observacoes: tuple[Any, ...]) -> dict[str, Any]:
    return {
        o.indicador: o
        for o in resultado_observacoes
        if o.indicador in receitas.INDICADORES and o.municipio_id
    }


def test_colunas_esperadas_das_amostras_novas() -> None:
    """RN-VPU-04: as amostras da DCA I-D e do RREO Anexos 1 e 3 têm as colunas que a fonte exige."""
    for arquivo, rota in (
        ("dca-id.json", "dca"),
        ("rreo-anexo01.json", "rreo"),
        ("rreo-anexo03.json", "rreo"),
    ):
        for item in json.loads((FIXTURES / arquivo).read_text(encoding="utf-8"))["items"]:
            assert set(COLUNAS_ESPERADAS[rota]) <= item.keys(), arquivo


def test_amostra_real_conferida_com_o_rreo(tmp_path: Path) -> None:
    """RN-ENT-12 (05/12/2026): os valores de Piçarra 2024 saem com o código do ano e conferidos."""
    lote = coletar(tmp_path)
    resultado = validacao.validar(lote)
    assert resultado.aprovado
    publicadas = _publicadas(resultado.observacoes)
    assert publicadas.keys() == ESPERADOS.keys()
    for indicador, (valor, conta, origem) in ESPERADOS.items():
        o = publicadas[indicador]
        assert (o.valor, o.conta_contabil, o.conferencia) == (valor, conta, "conferido"), indicador
        assert o.municipio_id == ENTE and o.ano == ANO and o.estado_validacao == "validado"
        assert o.aviso is None  # 2024 não é ano de troca de código
        assert lote.referencias_receitas[(ENTE, ANO, indicador)].origem == origem
    relatorio = resultado.relatorio["receitas"]
    assert isinstance(relatorio, dict) and relatorio["divergentes"] == []
    # O ano sem DCA (2023 na API falsa) não sai, nem como zero (RN-MOD-10).
    assert not any(o.ano == 2023 for o in resultado.observacoes if o.indicador in receitas.INDICADORES)


def test_divergencia_so_marca_e_continua_publicada(tmp_path: Path) -> None:
    """RN-ENT-12 e exceção às RN-VPU-01/07/10: 1% de diferença no RREO marca `divergente`, sem tirar o valor."""

    def rreo_maior(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "rreo":
            return itens
        return [
            {**i, "valor": round(i["valor"] * 1.01, 2)} if i["cod_conta"] == "RREO3CotaParteDoICMS" else i
            for i in itens
        ]

    resultado = validacao.validar(coletar(tmp_path, rreo_maior))
    publicadas = _publicadas(resultado.observacoes)
    assert publicadas[receitas.INDICADOR_ICMS].conferencia == "divergente"
    assert publicadas[receitas.INDICADOR_ICMS].valor == Decimal("15657160.27")
    assert publicadas[receitas.INDICADOR_BRUTA].conferencia == "conferido"
    relatorio = resultado.relatorio["receitas"]
    assert isinstance(relatorio, dict)
    assert [d["chave"] for d in relatorio["divergentes"]] == [f"{ENTE}:{ANO}:{receitas.INDICADOR_ICMS}"]


def test_sem_rreo_a_msc_e_a_referencia(tmp_path: Path) -> None:
    """RN-ENT-12 (05/12/2026): sem RREO, de 2019 em diante, a MSC de dezembro é a referência (Piçarra 2024)."""

    def sem_anexos(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [i for i in itens if i.get("anexo") not in ("RREO-Anexo 01", "RREO-Anexo 03")]

    lote = coletar(tmp_path, sem_anexos)
    resultado = validacao.validar(lote)
    for indicador, o in _publicadas(resultado.observacoes).items():
        assert o.conferencia == "conferido", indicador
        assert lote.referencias_receitas[(ENTE, ANO, indicador)].origem == "MSC de dezembro"


def test_antes_de_2019_sem_rreo_fica_sem_referencia() -> None:
    """RN-ENT-12: a MSC só serve de referência de 2019 em diante (primeiro ano da MSC na API)."""
    msc = json.loads((FIXTURES / "msc.json").read_text(encoding="utf-8"))["items"]
    assert receitas.referencias_msc(msc, 2018) == {}
    assert receitas.referencias_msc(msc, 2024)[receitas.INDICADOR_INVESTIMENTO] == Decimal("19713458.43")


def test_msc_sem_contas_dos_indicadores_nao_inventa_referencia_zero() -> None:
    """RN-MOD-10 e RN-ENT-12: linhas alheias não provam zero em receita ou investimento."""
    itens = [{"mes_referencia": 12, "conta_contabil": "699999999", "natureza_conta": "C", "valor": 10}]
    assert receitas.referencias_msc(itens, 2024) == {}


def test_codigos_de_cada_periodo_e_marca_da_troca() -> None:
    """RN-ENT-12 (20/11/2026): códigos por período; a marca sai no ano em que o código muda."""
    assert receitas.codigo_do_ano(receitas.INDICADOR_BRUTA, 2017) == "1.0.0.0.00.00.00"
    assert receitas.codigo_do_ano(receitas.INDICADOR_BRUTA, 2018) == "1.0.0.0.00.0.0"
    assert receitas.codigo_do_ano(receitas.INDICADOR_ICMS, 2013) == "1.7.2.2.01.01.00"
    assert receitas.codigo_do_ano(receitas.INDICADOR_ICMS, 2021) == "1.7.2.8.01.1.0"
    assert receitas.codigo_do_ano(receitas.INDICADOR_ICMS, 2022) == "1.7.2.1.50.0.0"
    trocas = {
        indicador: [a for a in range(2013, 2026) if receitas.mudou_o_codigo(indicador, a)]
        for indicador in receitas.INDICADORES
    }
    assert trocas[receitas.INDICADOR_BRUTA] == [2018] and trocas[receitas.INDICADOR_ICMS] == [2018, 2022]
    assert trocas[receitas.INDICADOR_INVESTIMENTO] == []  # o código é o mesmo em todo o período
    assert (
        receitas.anexo_dca("I-C", 2013) == "Anexo I-C" and receitas.anexo_dca("I-D", 2014) == "DCA-Anexo I-D"
    )
    assert receitas.natureza_icms_msc(2022) == "1721500" and receitas.natureza_icms_msc(2019) == "1728011"


def _linha(cod_conta: str, coluna: str, valor: float) -> dict[str, Any]:
    return {"cod_conta": cod_conta, "conta": cod_conta, "coluna": coluna, "valor": valor}


def test_2013_sem_deducao_do_fundeb_e_linhas_repetidas() -> None:
    """RN-ENT-12 e RN-MOD-10: em 2013 a DCA não separa o FUNDEB, e a líquida fica ausente, com o motivo;
    linhas repetidas com valores diferentes tiram só o indicador (RN-VPU-11)."""
    ic_2013 = [
        _linha("RO1.0.0.0.00.00.00", "Receitas Realizadas", 100.0),
        _linha("RO1.0.0.0.00.00.00", "Deduções da Receita", 10.0),
        _linha("RO1.7.2.2.01.01.00", "Receitas Realizadas", 30.0),
        _linha("RO1.7.2.2.01.01.00", "Receitas Realizadas", 31.0),
    ]
    extraido = receitas.extrair_dca(ic_2013, [], 2013)
    assert extraido.valores == {receitas.INDICADOR_BRUTA: Decimal("100.0")}
    assert "Deduções - FUNDEB" in extraido.ausentes[receitas.INDICADOR_LIQUIDA]
    assert "RN-VPU-11" in extraido.ausentes[receitas.INDICADOR_ICMS]
    assert extraido.ausentes[receitas.INDICADOR_INVESTIMENTO] == "sem DCA Anexo I-D na API"


def test_rreo_com_linhas_repetidas_e_intra() -> None:
    """De 2015 a 2017 o RREO Anexo 1 repete as linhas (rótulo vazio e `Padrão`); `ReceitasCorrentesIntra`
    não pode entrar na receita corrente (a sonda de 05/12/2026 somava as duas e dava divergência falsa)."""
    coluna = "Até o Bimestre (c)"
    anexo01 = [
        {"cod_conta": "ReceitasCorrentes", "coluna": coluna, "rotulo": "", "valor": 90.0},
        {"cod_conta": "ReceitasCorrentes", "coluna": coluna, "rotulo": "Padrão", "valor": 100.0},
        {"cod_conta": "ReceitasCorrentesIntra", "coluna": coluna, "rotulo": "Padrão", "valor": 7.0},
    ]
    assert receitas.referencias_rreo({"RREO-Anexo 01": anexo01}) == {
        receitas.INDICADOR_LIQUIDA: Decimal("100.0")
    }


def test_api_serve_conta_contabil_e_conferencia(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-01, RN-ENT-05, RN-ENT-12: a API e o CSV trazem a conta contábil e a marca da conferência."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    publicar(validacao.validar(coletar(tmp_path)), pasta, manifesto, qualidade="qualidade-siconfi.json")
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica", params={"municipio_id": ENTE}).json()
    icms = next(d for d in corpo["dados"] if d["indicador"] == receitas.INDICADOR_ICMS)
    assert icms["conta_contabil"] == "1.7.2.1.50.0.0" and icms["conferencia"] == "conferido"
    assert icms["valor"] == "15657160.27"
    assert any("conta_contabil" in nota for nota in corpo["notas"])
    status = {s["indicador"]: s for s in cliente.get("/api/v1/indicadores/status").json()}
    assert status[receitas.INDICADOR_INVESTIMENTO]["situacao"] != "sem_dado_validado"
    csv = cliente.get("/api/v1/dimensoes/economica.csv", params={"municipio_id": ENTE}).text
    cabecalho = csv.splitlines()[0].split(";")
    linha = next(c.split(";") for c in csv.splitlines() if c.startswith(receitas.INDICADOR_ICMS + ";"))
    assert linha[cabecalho.index("conta_contabil")] == "1.7.2.1.50.0.0"


PERCENTUAL = receitas.INDICADOR_PERCENTUAL_INVESTIMENTO


@pytest.mark.parametrize(
    ("marca_receita", "cota", "marca_ri", "marca_pa", "natureza"),
    (
        ("conferido", "0.01", "conferido", "sem referência", "zero arredondado"),
        ("divergente", "0.00", "divergente", "divergente", "zero calculado"),
    ),
)
def test_percentual_impostos_preserva_pior_marca_e_natureza(
    tmp_path: Path, marca_receita: str, cota: str, marca_ri: str, marca_pa: str, natureza: str
) -> None:
    """RN-IND-14 e RN-MOD-06: a razão herda as duas marcas e distingue zero exato de arredondamento."""
    lote = coletar(tmp_path)
    lote = replace(
        lote,
        municipios_uf=tuple(sorted({"1500107", *MUNICIPIOS})),
        impostos_uf={("1500107", ANO): (Decimal("0.00"), Decimal("1000.00"))},
    )
    valores = {
        receitas.INDICADOR_IMPOSTOS: (Decimal(cota), "conferido"),
        receitas.INDICADOR_BRUTA: (Decimal("1000.00"), marca_receita),
    }
    entradas = [
        o.model_copy(
            update={
                "valor": valores[o.indicador][0],
                "conferencia": valores[o.indicador][1],
                "natureza_valor": "zero real" if valores[o.indicador][0] == 0 else "informado",
            }
        )
        for o in lote.receitas
        if o.indicador in valores and o.ano == ANO
    ]
    observacoes, _ = validacao.percentual_impostos(lote, entradas)
    assert {
        o.nivel_territorial: (o.conferencia, o.valor, o.natureza_valor)
        for o in observacoes
        if o.indicador == validacao.INDICADOR_PERCENTUAL_IMPOSTOS
    } == {
        "município": (marca_ri, Decimal("0.00"), natureza),
        "RI": (marca_ri, Decimal("0.00"), natureza),
        "estado": (marca_pa, Decimal("0.00"), natureza),
    }


def test_investimento_como_proporcao_da_despesa_amostra_real(tmp_path: Path) -> None:
    """RN-ENT-12 (06/12/2026): investimento pago ÷ despesa paga total sem intra (DCA I-D), Piçarra 2024."""
    id_ = json.loads((FIXTURES / "dca-id.json").read_text(encoding="utf-8"))["items"]
    assert receitas.investimento_e_despesa(id_) == (Decimal("19713458.43"), Decimal("114701495.15"))
    assert receitas.investimento_e_despesa([i for i in id_ if i["cod_conta"] != "DO3.0.00.00.00.00"]) is None
    resultado = validacao.validar(coletar(tmp_path))
    percentuais = [o for o in resultado.observacoes if o.indicador == PERCENTUAL]
    municipio = next(o for o in percentuais if o.nivel_territorial == "município")
    assert (municipio.municipio_id, municipio.ano, municipio.valor) == (ENTE, ANO, Decimal("17.19"))
    assert municipio.unidade == "%" and municipio.conferencia == "conferido"
    # RN-MOD-02: a edição é a da DCA do investimento, e não o número de municípios das médias.
    assert municipio.edicao_fonte is not None and municipio.edicao_fonte.startswith("DCA ")
    # Só Piçarra tem a DCA I-D na API falsa: a RI fica de fora no ano, e as médias têm 1 município, com aviso.
    relatorio = resultado.relatorio["receitas"]
    assert isinstance(relatorio, dict)
    assert ANO in relatorio["percentual_investimento"]["ri_incompleta"]
    grupos = {o.grupo: o for o in percentuais if o.nivel_territorial == "grupo"}
    assert {"municipios_pa", "mineradores_pa"} <= grupos.keys() and "municipios_br" not in grupos
    assert grupos["municipios_pa"].municipios_na_media == 1 and grupos["municipios_pa"].aviso
    assert all(o.edicao_fonte is None for o in grupos.values())


def test_ri_soma_sobre_soma_e_grupos_pela_razao_das_medias(tmp_path: Path) -> None:
    """RN-ENT-12 (06/12/2026) e RN-MOD-18: a RI é soma sobre soma; o grupo, média do investimento sobre média
    da despesa (não a média dos percentuais); `municipios_br` inclui o Pará e só sai com a coleta do Brasil."""
    lote = coletar(tmp_path)
    doze = {(c, 2020): (Decimal(10), Decimal(100)) for c in MUNICIPIOS}
    doze["1505536", 2020] = (Decimal(90), Decimal(100))  # Parauapebas: 90%
    fora = {("1500107", 2020): (Decimal(1), Decimal(1000))}  # Abaetetuba (PA, fora da RI): 0,1%
    brasil = {("3100104", 2020): (Decimal(500), Decimal(1000))}  # Minas Gerais: 50%
    sem_brasil = replace(lote, investimento_despesa={**doze, **fora})
    observacoes, _ = validacao.percentual_investimento(sem_brasil, [], {})
    ri = next(o for o in observacoes if o.nivel_territorial == "RI" and o.ano == 2020)
    assert ri.valor == Decimal("16.67")  # (11 × 10 + 90) ÷ 1.200
    medias = {o.grupo: o for o in observacoes if o.nivel_territorial == "grupo" and o.ano == 2020}
    assert (
        medias["municipios_pa"].valor == Decimal("9.14") and medias["municipios_pa"].municipios_na_media == 13
    )
    assert "municipios_br" not in medias
    com_brasil = replace(sem_brasil, investimento_brasil=brasil)
    grupos_cfem = {"mineradores_br": {"2020": {"lista": ["1504208", "3100104"]}}}
    observacoes, _ = validacao.percentual_investimento(com_brasil, [], grupos_cfem)
    medias = {o.grupo: o for o in observacoes if o.nivel_territorial == "grupo" and o.ano == 2020}
    assert medias["municipios_br"].municipios_na_media == 14
    assert medias["mineradores_br"].valor == Decimal("46.36")  # (10 + 500) ÷ 2 sobre (100 + 1.000) ÷ 2
    assert medias["mineradores_br"].aviso  # 2 municípios: menos de 5
