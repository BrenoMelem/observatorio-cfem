"""RN-CFE-25 e RN-CFE-26: estimativa da repartição legal da CFEM e simulação pela regra atual.

O recorte real (`fixtures/anm/arrecadacao-estimada.csv`, README da pasta) tem as linhas de Eldorado do Carajás
em dezembro de 2017 e janeiro de 2018 e uma de Aimorés (MG) em janeiro de 2018. A contagem de registros por mês
e as referências municipais e nacionais dos testes são sintéticas (iguais ao recorte), porque o recorte não tem
o país inteiro; a linha do Pará da tabela da ANM por estado é a real de 2018 (`anm-extra-brasil-2018.html`).
"""

import csv
import gzip
import hashlib
import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from observatorio.fontes.cfem_arrecadacao import CABECALHO, converter
from observatorio.fontes.referencia_anm import extrair_estado
from observatorio.modelo.lote import Lote
from observatorio.modelo.observacao import Observacao
from observatorio.validacao.cfem import Referencia, ReferenciaNacional, validar
from observatorio.validacao.cfem_estimada import (
    DESTINOS,
    INDICADOR,
    INDICADOR_REGRA_ATUAL,
    REGRA_ATE_2017,
    REGRA_DESDE_2018,
    ReferenciaEstadual,
    acrescentar,
    estimar,
    fonte,
    parcela,
    regra,
)

FIXTURES = Path(__file__).parent / "fixtures" / "anm"
RECORTE = FIXTURES / "arrecadacao-estimada.csv"
TABELA_ESTADOS_2018 = FIXTURES / "anm-extra-brasil-2018.html"
ELDORADO = "1502954"
SINTETICO = "Referência sintética de teste, igual ao recorte; não é evidência real"


def _lote(tmp_path: Path, *, ano_2018_aberto: bool = False) -> Lote:
    """O recorte real com a contagem de registros do país inteiro sintética (RN-CFE-06)."""
    lote = converter(RECORTE, tmp_path / "bruto")
    meses_2018 = range(1, 2) if ano_2018_aberto else range(1, 13)
    registros = {f"2017:{m}": 100 for m in range(1, 13)} | {f"2018:{m}": 100 for m in meses_2018}
    return replace(lote, registros_mensais=registros)


def _referencias(lote: Lote) -> list[Referencia]:
    return [
        Referencia.model_validate(
            {
                "municipio_id": o.municipio_id,
                "ano": o.ano,
                "mes": o.mes,
                "valor": str(o.valor),
                "documento": SINTETICO,
                "url": "https://sistemas.anm.gov.br/teste",
                "consultado_em": "2026-12-23",
                "sha256": "a" * 64,
            }
        )
        for o in lote.observacoes
    ]


def _nacional(ano: int, valor: Decimal | str, sha256: str = "b" * 64) -> ReferenciaNacional:
    return ReferenciaNacional.model_validate(
        {
            "ano": ano,
            "valor": str(valor),
            "documento": SINTETICO,
            "url": f"https://sistemas.anm.gov.br/arrecadacao/extra/relatorios/arrecadacao_cfem_ano.aspx?ano={ano}",
            "consultado_em": "2026-12-23",
            "sha256": sha256,
        }
    )


def _estadual(ano: int, valor: str) -> ReferenciaEstadual:
    return ReferenciaEstadual(
        uf="PA",
        ano=ano,
        valor=Decimal(valor),
        documento="ANM Extra: Arrecadação CFEM por Ano/Estado, linha PA (recorte da página real)",
        url="https://sistemas.anm.gov.br/arrecadacao/extra/relatorios/arrecadacao_cfem_ano.aspx?ano=2018",
        consultado_em=date(2026, 11, 25),
        sha256="c" * 64,
    )


def _valores(observacoes: tuple[Observacao, ...] | list[Observacao], **filtro: object) -> dict[str, Decimal]:
    return {
        str(o.categoria): Decimal(str(o.valor))
        for o in observacoes
        if all(getattr(o, campo) == valor for campo, valor in filtro.items())
    }


def test_reparticao_usa_base_exata_mensal_e_anual(tmp_path: Path) -> None:
    """RN-CFE-11/26: arredondar a base antes da repartição altera o centavo no município e nos totais."""
    bruto = tmp_path / "sintetico.csv"
    with bruto.open("w", encoding="latin-1", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(CABECALHO)
        for mes in range(1, 13):
            escritor.writerow(
                [
                    2018,
                    mes,
                    "1",
                    2018,
                    "PJ",
                    "",
                    "FERRO",
                    "PA",
                    ELDORADO,
                    "X",
                    "0",
                    "t",
                    "0,0079",
                    "2018-01-01",
                ]
            )
    lote = converter(bruto, tmp_path / "bruto")
    assert lote.totais_nacionais["2018"] == "0.09"
    assert lote.totais_nacionais_exatos["2018"] == Decimal("0.0948")
    assert lote.observacoes[0].valor == Decimal("0.01")
    saida = estimar(lote.observacoes, lote, [_nacional(2018, "0.09")], [_estadual(2018, "0.09")])
    cota = [o for o in saida.observacoes if o.indicador == INDICADOR and o.categoria == "municipio"]
    assert {(o.valor, o.natureza_valor) for o in cota if o.mes} == {(Decimal("0.00"), "zero arredondado")}
    assert {(o.territorio_id, o.valor) for o in cota if not o.mes} == {
        ("1", Decimal("0.06")),
        ("15", Decimal("0.06")),
    }


def test_percentuais_por_ano_e_simulacao() -> None:
    """RN-CFE-25 (exceção 1: 2017 inteiro na regra antiga) e RN-CFE-26 (simulação de 23/12/2026)."""
    for regra_ in (REGRA_ATE_2017, REGRA_DESDE_2018):
        fracoes = {c: f for c, _, f in regra_.parcelas}
        assert sum(fracoes.get(c, Decimal(0)) for c in DESTINOS) == 1
        assert sum(f for c, f in fracoes.items() if c.startswith("uniao.")) == fracoes["uniao"]
    assert regra(2017) is REGRA_ATE_2017 and regra(2003) is REGRA_ATE_2017
    assert regra(2018) is REGRA_DESDE_2018 and regra(2026) is REGRA_DESDE_2018
    assert regra(2017, INDICADOR_REGRA_ATUAL) is REGRA_DESDE_2018
    assert {c: f for c, _, f in REGRA_ATE_2017.parcelas} == {
        "municipio": Decimal("0.65"),
        "estado": Decimal("0.23"),
        "uniao": Decimal("0.12"),
        "uniao.dnpm": Decimal("0.098"),
        "uniao.fndct": Decimal("0.02"),
        "uniao.ibama": Decimal("0.002"),
    }
    assert {c: f for c, _, f in REGRA_DESDE_2018.parcelas} == {
        "municipio": Decimal("0.60"),
        "estado": Decimal("0.15"),
        "afetados": Decimal("0.15"),
        "uniao": Decimal("0.10"),
        "uniao.anm": Decimal("0.07"),
        "uniao.fndct": Decimal("0.01"),
        "uniao.cetem": Decimal("0.018"),
        "uniao.ibama": Decimal("0.002"),
    }
    assert "Lei 9.993/2000" in fonte(INDICADOR, 2017) and "estimativa pela lei" in fonte(INDICADOR, 2017)
    assert "Lei 13.540/2017" in fonte(INDICADOR, 2018)
    assert "Lei 13.540/2017" in fonte(INDICADOR_REGRA_ATUAL, 2010)
    assert "simulação" in fonte(INDICADOR_REGRA_ATUAL, 2010)


def test_arredondamento_metade_para_cima_e_diferenca_da_soma() -> None:
    """RN-CFE-11: cada parcela arredondada ao centavo, metade para cima; a soma difere em até 2 centavos."""
    assert parcela(Decimal("0.10"), Decimal("0.15")) == Decimal("0.02")  # 0,015 sobe
    assert parcela(Decimal("0.03"), Decimal("0.60")) == Decimal("0.02")  # 0,018
    assert parcela(Decimal("-0.10"), Decimal("0.15")) == Decimal("-0.02")
    diferencas: set[Decimal] = set()
    for centavos in range(1, 3001):
        base = Decimal(centavos) / 100
        for regra_ in (REGRA_ATE_2017, REGRA_DESDE_2018):
            partes = {c: parcela(base, f) for c, _, f in regra_.parcelas}
            destinos = base - sum(partes.get(c, Decimal(0)) for c in DESTINOS)
            uniao = partes["uniao"] - sum(v for c, v in partes.items() if c.startswith("uniao."))
            diferencas |= {destinos, uniao}
    assert max(abs(d) for d in diferencas) <= Decimal("0.02")
    assert Decimal("0.01") in diferencas or Decimal("-0.01") in diferencas  # existe, e o relatório a conta


def test_recorte_real_categorias_valores_e_avisos(tmp_path: Path) -> None:
    """RN-CFE-25 e RN-CFE-26 no recorte real: categorias por ano, valores, `fonte`, `aviso` e diferença da soma."""
    lote = _lote(tmp_path)
    assert lote.totais_por_uf == {"MG:2018": "67.33", "PA:2017": "6205.41", "PA:2018": "29812.18"}
    resultado = validar(lote, _referencias(lote))
    assert resultado.aprovado
    estimativa = estimar(resultado.observacoes, lote, [], [])
    municipais = [o for o in estimativa.observacoes if o.nivel_territorial == "município"]

    dezembro = _valores(municipais, indicador=INDICADOR, ano=2017, mes=12)
    assert dezembro == {
        "municipio": Decimal("4033.52"),  # 6.205,41 × 65%
        "estado": Decimal("1427.24"),
        "uniao": Decimal("744.65"),
        "uniao.dnpm": Decimal("608.13"),
        "uniao.fndct": Decimal("124.11"),
        "uniao.ibama": Decimal("12.41"),
    }
    janeiro = _valores(municipais, indicador=INDICADOR, ano=2018, mes=1)
    assert janeiro == {
        "municipio": Decimal("17887.31"),  # 29.812,18 × 60%
        "estado": Decimal("4471.83"),
        "afetados": Decimal("4471.83"),
        "uniao": Decimal("2981.22"),
        "uniao.anm": Decimal("2086.85"),
        "uniao.fndct": Decimal("298.12"),
        "uniao.cetem": Decimal("536.62"),
        "uniao.ibama": Decimal("59.62"),
    }
    # Parcelas arredondadas uma a uma: 1 centavo a mais nos destinos e 1 a menos nas parcelas da União.
    assert sum(janeiro[c] for c in DESTINOS) - Decimal("29812.18") == Decimal("0.01")
    assert janeiro["uniao"] - sum(v for c, v in janeiro.items() if c.startswith("uniao.")) == Decimal("0.01")
    residuos = estimativa.relatorio["residuos"]
    assert isinstance(residuos, dict)
    assert residuos[INDICADOR]["meses_soma_destinos_diferente_da_base"] == 1
    assert residuos[INDICADOR]["maior_diferenca"] == "0.01"

    simulacao = _valores(municipais, indicador=INDICADOR_REGRA_ATUAL, ano=2017, mes=12)
    assert set(simulacao) == set(janeiro)
    assert simulacao["municipio"] == Decimal("3723.25")  # 6.205,41 × 60%
    assert _valores(municipais, indicador=INDICADOR_REGRA_ATUAL, ano=2018, mes=1) == janeiro

    for item in municipais:
        assert item.municipio_id == ELDORADO and item.estado_validacao == "validado"
        assert item.unidade == "BRL nominal" and item.edicao_fonte == lote.sha256
        assert ("13.540/2017" in item.fonte) == (item.ano >= 2018 or item.indicador == INDICADOR_REGRA_ATUAL)
        assert (item.aviso is not None) == (item.categoria == "afetados")
        if item.categoria == "afetados":
            assert item.aviso is not None and "RN-CFE-25, exceção 2" in item.aviso
            assert ("Antes de 2018" in item.aviso) == (item.ano == 2017)


def test_ano_aberto_sai_provisorio_e_sem_total(tmp_path: Path) -> None:
    """RN-CFE-26 e RN-CFE-06: o mês herda o estado da arrecadação; ano aberto não tem total do Pará nem do Brasil."""
    lote = _lote(tmp_path, ano_2018_aberto=True)
    resultado = acrescentar(
        validar(lote, _referencias(lote)), lote, [_nacional(2017, lote.totais_nacionais["2017"])], []
    )
    assert resultado.aprovado
    estimadas = [o for o in resultado.observacoes if o.indicador != "cfem_arrecadada"]
    assert {o.estado_validacao for o in estimadas if o.ano == 2018} == {"provisório"}
    assert {o.estado_validacao for o in estimadas if o.ano == 2017} == {"validado"}
    assert not [o for o in estimadas if o.mes is None and o.ano == 2018]
    relatorio = resultado.relatorio["cfem_estimada"]
    assert isinstance(relatorio, dict) and "2018" in relatorio["anos_sem_total"]
    assert relatorio["provisorias"] == {INDICADOR: 8, INDICADOR_REGRA_ATUAL: 8}


def test_totais_brasil_trava_e_para_informativo(tmp_path: Path) -> None:
    """RN-CFE-26, RN-CFE-12, RN-VPU-07: Brasil em trava (fora se diverge mais de 1%); Pará só marca."""
    lote = _lote(tmp_path)
    nacionais = [
        _nacional(2017, lote.totais_nacionais["2017"]),  # confere
        _nacional(
            2018, (Decimal(lote.totais_nacionais["2018"]) * Decimal("1.05")).quantize(Decimal("0.01"))
        ),  # 5% acima: trava
    ]
    html = TABELA_ESTADOS_2018.read_text(encoding="utf-8")
    para_2018 = extrair_estado(html, 2018)
    assert para_2018 == Decimal("1294063533.93") and extrair_estado(html, 2018, "SP") is None
    estimativa = estimar(
        validar(lote, _referencias(lote)).observacoes, lote, nacionais, [_estadual(2018, "1294063533.93")]
    )

    brasil = [o for o in estimativa.observacoes if o.nivel_territorial == "pais"]
    assert {o.ano for o in brasil} == {2017}  # 2018 fora pela trava
    assert {(o.territorio_id, o.territorio_nome, o.conferencia, o.mes) for o in brasil} == {
        ("1", "Brasil", None, None)
    }
    assert _valores(brasil, indicador=INDICADOR)["municipio"] == Decimal("4033.52")
    nomes = {o.categoria_nome for o in brasil if o.categoria == "municipio"}
    assert nomes == {"Municípios produtores"}  # plural nos totais (23/12/2026)
    fora = estimativa.relatorio["fora_da_publicacao"]
    assert isinstance(fora, list) and any(m.startswith("Brasil 2018") and "1%" in m for m in fora)

    para = [o for o in estimativa.observacoes if o.nivel_territorial == "estado"]
    assert {(o.ano, o.territorio_id, o.territorio_nome, o.conferencia) for o in para} == {
        (2017, "15", "Pará", "sem referência"),
        (2018, "15", "Pará", "divergente"),  # o recorte não é o Pará inteiro: informa e publica mesmo assim
    }
    assert _valores(para, indicador=INDICADOR, ano=2018)["estado"] == Decimal("4471.83")
    assert {o.estado_validacao for o in brasil + para} == {"validado"}
    assert all(o.municipio_id is None for o in brasil + para)
    assert len(_valores(para, indicador=INDICADOR_REGRA_ATUAL, ano=2017)) == 8  # mesma conferência e recorte

    conferido = estimar(
        validar(lote, _referencias(lote)).observacoes, lote, nacionais, [_estadual(2018, "29812.18")]
    )
    assert {
        o.conferencia for o in conferido.observacoes if o.nivel_territorial == "estado" and o.ano == 2018
    } == {"conferido"}


def test_lote_reprovado_nao_gera_estimativa(tmp_path: Path) -> None:
    """RN-VPU-01 e RN-CFE-26: sem arrecadação aprovada, não há estimativa."""
    lote = _lote(tmp_path)
    reprovado = validar(lote, [])
    assert not reprovado.aprovado
    assert acrescentar(reprovado, lote, [], []) is reprovado


def _gz(pasta: Path, nome: str, conteudo: bytes) -> str:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / f"{nome}.html.gz").write_bytes(gzip.compress(conteudo, mtime=0))
    return hashlib.sha256(conteudo).hexdigest()


def test_coleta_publica_as_duas_series_e_a_api_serve(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-CFE-26 de ponta a ponta: coleta da CFEM → pacote parcial com os 16 indicadores → API em JSON e CSV."""
    from observatorio import coleta
    from observatorio.api.main import app

    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    lote = _lote(tmp_path)
    original = converter

    def converter_com_registros(arquivo: Path, pasta: Path, origem: str = "") -> Lote:
        lido = original(arquivo, pasta, origem) if origem else original(arquivo, pasta)
        return replace(lido, registros_mensais=lote.registros_mensais)

    monkeypatch.setattr(coleta, "converter", converter_com_registros)
    evidencias = tmp_path / "evidencias"
    tabela_pa = (TABELA_ESTADOS_2018.parents[1] / "anm-extra-pa-2025.html").read_bytes()
    sha_pa = {
        ano: _gz(evidencias, f"anm-pa-{ano}", tabela_pa + f"<!-- {ano} -->".encode()) for ano in (2017, 2018)
    }
    sha_br_2017 = _gz(evidencias, "anm-brasil-2017", b"<html>sem a linha do Para</html>")
    sha_br_2018 = _gz(evidencias, "anm-brasil-2018", TABELA_ESTADOS_2018.read_bytes())
    municipais: list[dict[str, Any]] = [
        r.model_dump(mode="json") | {"sha256": sha_pa[r.ano]} for r in _referencias(lote)
    ]
    nacionais = [
        _nacional(2017, lote.totais_nacionais["2017"], sha_br_2017).model_dump(mode="json"),
        _nacional(2018, lote.totais_nacionais["2018"], sha_br_2018).model_dump(mode="json"),
    ]
    (tmp_path / "mensal.json").write_text(json.dumps(municipais), encoding="utf-8")
    (tmp_path / "nacional.json").write_text(json.dumps(nacionais), encoding="utf-8")

    resumo = coleta.executar(RECORTE, tmp_path / "mensal.json", None, tmp_path / "nacional.json", evidencias)

    assert resumo["situacao"] == "aprovado", resumo
    assert resumo["cfem_estimada"] == {
        # Município (2 meses), Brasil e Pará (2 anos): 6 categorias em 2017 e 8 em 2018; 8 sempre na simulação.
        "observacoes": {INDICADOR: 14 * 3, INDICADOR_REGRA_ATUAL: 16 * 3},
        "provisorias": {},
        "conferencia_para": {"divergente": 1, "sem referência": 1},
        "fora_da_publicacao": 0,
    }
    relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    para_2018 = [
        t for t in relatorio["cfem_estimada"]["totais"] if (t["ano"], t["territorio_id"]) == (2018, "15")
    ]
    assert (
        para_2018[0]["referencia"] == "1294063533.93" and para_2018[0]["documento"]["sha256"] == sha_br_2018
    )
    # A tabela da amostra é de outro ano: a posição no Pará não confere e fica fora, e a do Brasil sai (RN-VPU-07).
    fora = relatorio["cfem_posicao"]["fora_da_publicacao"]
    assert [f[:9] for f in fora] == ["Pará 2017", "Pará 2018"]
    pacote = json.loads((tmp_path / "publicado" / "pacote.json").read_text(encoding="utf-8"))
    assert set(pacote["indicadores"]) == {
        "cfem_arrecadada",
        "cfem_arrecadada_detalhada",
        "cfem_arrecadada_media",
        "cfem_arrecadada_media_acumulada",
        "cfem_cota_municipal_media",
        "cfem_cota_municipal_media_acumulada",
        "cfem_cota_municipal_regra_atual_media",
        "cfem_cota_municipal_regra_atual_media_acumulada",
        "cfem_arrecadada_media_periodo",
        "cfem_cota_municipal_media_periodo",
        "cfem_cota_municipal_regra_atual_media_periodo",
        "cfem_arrecadada_media_substancia",
        "cfem_arrecadada_posicao",
        "cfem_arrecadada_municipios_no_ranking",
        INDICADOR,
        INDICADOR_REGRA_ATUAL,
    }

    cliente = TestClient(app)
    parametros = {"indicador": [INDICADOR, INDICADOR_REGRA_ATUAL]}
    corpo = cliente.get("/api/v1/dimensoes/economica", params=parametros).json()
    assert {o["indicador"] for o in corpo["dados"]} == {INDICADOR, INDICADOR_REGRA_ATUAL}
    assert {s["situacao"] for s in corpo["status"]} == {"publicado"}
    assert any("Estimativa da CFEM pela lei" in nota for nota in corpo["notas"])
    territorios = {(o["nivel_territorial"], o["territorio_id"]) for o in corpo["dados"]}
    assert territorios == {("município", None), ("estado", "15"), ("pais", "1")}
    assert all(isinstance(o["valor"], str) for o in corpo["dados"])  # dinheiro como texto decimal

    anual = cliente.get("/api/v1/dimensoes/economica", params=parametros | {"periodicidade": "anual"}).json()
    assert {o["nivel_territorial"] for o in anual["dados"]} == {
        "estado",
        "pais",
    }  # 1 mês por ano no município
    assert sum(f"{INDICADOR} {ELDORADO}/2017" in nota for nota in anual["notas"]) == 1  # uma nota, não 6

    so_municipio = cliente.get(
        "/api/v1/dimensoes/economica", params=parametros | {"municipio_id": ELDORADO, "categoria": "afetados"}
    ).json()
    assert {(o["municipio_id"], o["categoria"]) for o in so_municipio["dados"]} == {(ELDORADO, "afetados")}

    csv = cliente.get("/api/v1/dimensoes/economica.csv", params=parametros).text
    linhas_para = [linha for linha in csv.splitlines() if ";15;Pará;" in linha]
    assert linhas_para and all("Lei 8.001/1990" in linha for linha in linhas_para)
    assert any("divergente" in linha for linha in linhas_para)
    assert "simulação: a regra atual (Lei 13.540/2017)" in csv
