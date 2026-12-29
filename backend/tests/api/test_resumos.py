"""Rota de resumos: variação, soma, maior e menor valor prontos (RN-ENT-01, 26/12/2026)."""

import csv
import io
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.main import app
from observatorio.api.services.dimensoes import Pacote
from observatorio.api.services.resumo import RESUMIVEIS, Pedido, resumir
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.modelo.totais_anuais import AVISO_INCOMPLETO

D = Decimal
PARAUAPEBAS, CANAA = "1505536", "1502152"


def _obs(ano: int, valor: str, municipio: str = CANAA, **campos: Any) -> Observacao:
    base: dict[str, Any] = {
        "indicador": "receita_cfem_declarada",
        "municipio_id": municipio,
        "municipio_nome": MUNICIPIOS[municipio],
        "nivel_territorial": "município",
        "ano": ano,
        "mes": None,
        "valor": Decimal(valor),
        "unidade": "BRL nominal",
        "natureza_valor": "informado",
        "estado_validacao": "validado",
        "fonte": "Fonte",
        "edicao_fonte": "e",
        "atualizado_em": "2026-12-26T00:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    return Observacao.model_validate(base | campos)


def _pacote(*observacoes: Observacao) -> Pacote:
    definicao: dict[str, object] = {"fonte": "F", "metodo": "M", "limitacoes": "L"}
    return Pacote(dict.fromkeys({o.indicador for o in observacoes}, definicao), list(observacoes), "v1")


def test_variacao_maior_menor_e_soma() -> None:
    """RN-ENT-01: tudo o que o assistente dizia de uma série vem pronto, com os anos usados."""
    pacote = _pacote(_obs(2019, "100"), _obs(2021, "300", aviso="Mudou"), _obs(2022, "150"))
    (r,) = resumir(Pedido("receita_cfem_declarada"), pacote).dados
    assert (r.ano_inicial, r.ano_final, r.diferenca, r.variacao_percentual) == (2019, 2022, D(50), D(50))
    assert (r.ano_maior, r.valor_maior, r.ano_menor, r.soma) == (2021, D(300), 2019, D(550))
    assert (r.anos_com_valor, r.anos_sem_valor, r.aviso) == (3, "2020", None)
    (r,) = resumir(Pedido("receita_cfem_declarada", ano_fim=2021), pacote).dados
    assert (r.ano_final, r.variacao_percentual, r.aviso) == (2021, D(200), "2021: Mudou")


def test_lacunas_do_resumo_sao_intervalos_e_somas_preservam_centavos() -> None:
    """RN-CFE-11: o resumo preserva os centavos do pacote e exibe lacunas contíguas em um intervalo."""
    pacote = _pacote(
        _obs(2010, "123456789012345678901234567890.01"),
        _obs(2020, "0.01"),
        _obs(2022, "123456789012345678901234567890.02"),
    )
    (r,) = resumir(Pedido("receita_cfem_declarada"), pacote).dados
    assert r.anos_sem_valor == "2011 a 2019, 2021"
    assert r.soma == D("246913578024691357802469135780.04")
    assert (r.diferenca, r.variacao_percentual) == (D("0.01"), D("0.00"))


@pytest.mark.parametrize(
    "campos",
    [
        {"estado_validacao": "provisório"},
        {"mes_referencia": 11},
        {"aviso": AVISO_INCOMPLETO},
    ],
)
def test_ano_que_nao_se_compara_fica_fora(campos: dict[str, Any]) -> None:
    """RN-CFE-06, RN-CFE-08, RN-TMP-12: ano aberto, parcial ou incompleto não entra na variação."""
    pacote = _pacote(_obs(2023, "100"), _obs(2024, "110"), _obs(2025, "900", **campos))
    (r,) = resumir(Pedido("receita_cfem_declarada"), pacote).dados
    assert (r.ano_final, r.variacao_percentual) == (2024, D(10))


def test_percentual_varia_em_pontos() -> None:
    """RN-MOD-17: série em % tem diferença em pontos percentuais, sem variação nem soma."""
    campos = {"indicador": "percentual_impostos_no_pib", "unidade": "%"}
    pacote = _pacote(_obs(2020, "60", **campos), _obs(2021, "45", **campos))
    (r,) = resumir(Pedido("percentual_impostos_no_pib"), pacote).dados
    assert (r.diferenca, r.variacao_percentual, r.soma) == (D(-15), None, None)
    with pytest.raises(ValueError, match="não se somam"):
        resumir(Pedido("percentual_impostos_no_pib", somar_municipios=True), pacote)


def test_soma_de_municipios_so_nos_anos_com_todos() -> None:
    """RN-MOD-10: ano em que falta uma das cidades não entra na soma delas."""
    pacote = _pacote(
        _obs(2020, "1"), _obs(2021, "2"), _obs(2021, "30", PARAUAPEBAS), _obs(2022, "4", PARAUAPEBAS)
    )
    pedido = Pedido("receita_cfem_declarada", (PARAUAPEBAS, CANAA), somar_municipios=True)
    (r,) = resumir(pedido, pacote).dados
    assert (r.ano_inicial, r.ano_final, r.soma, r.municipio_id, r.variacao_percentual) == (
        2021,
        2021,
        D(32),
        None,
        None,
    )
    assert (r.nivel_territorial, r.municipios_agregados) == ("recorte", f"{CANAA}, {PARAUAPEBAS}")


def test_soma_dos_doze_identifica_a_ri() -> None:
    """RN-TER-02: a soma dos 12 municípios é identificada como RI e explicita a cobertura."""
    pacote = _pacote(*[_obs(2021, "10.00", codigo) for codigo in MUNICIPIOS])
    (r,) = resumir(Pedido("receita_cfem_declarada", somar_municipios=True), pacote).dados
    assert r.nivel_territorial == "RI"
    assert r.municipios_agregados == ", ".join(sorted(MUNICIPIOS))


def test_proveniencia_dos_extremos_e_da_soma_municipal() -> None:
    """RN-ENT-05 e RN-VPU-07: edição, versão de tratamento e conferência vêm dos pontos resumidos."""
    pacote = _pacote(
        _obs(2023, "1", edicao_fonte="A", conferencia="conferido"),
        _obs(2023, "3", PARAUAPEBAS, edicao_fonte="B", conferencia="divergente"),
        _obs(2024, "10", edicao_fonte="C", versao_tratamento="2.0.0"),
        _obs(2024, "20", PARAUAPEBAS, edicao_fonte="D", conferencia="sem referência"),
    )
    pedido = Pedido("receita_cfem_declarada", (PARAUAPEBAS, CANAA), somar_municipios=True)
    (r,) = resumir(pedido, pacote).dados
    assert (r.ano_menor, r.ano_maior) == (2023, 2024)
    assert r.edicao_fonte == "A; B; C; D"
    assert r.versao_tratamento == "1.0.0; 2.0.0"
    assert r.conferencia == "divergente"


def test_serie_mensal_usa_o_total_do_ano() -> None:
    """RN-CFE-05: a CFEM mensal entra pelo total dos 12 meses; ano com mês faltando fica fora."""
    meses = [_obs(a, "10", indicador="cfem_arrecadada", mes=m) for a in (2023, 2024) for m in range(1, 13)]
    meses += [_obs(2025, "10", indicador="cfem_arrecadada", mes=m) for m in range(1, 12)]
    meses[11] = meses[11].model_copy(update={"edicao_fonte": "dezembro", "conferencia": "divergente"})
    (r,) = resumir(Pedido("cfem_arrecadada"), _pacote(*meses)).dados
    assert (r.valor_inicial, r.ano_final, r.soma, r.variacao_percentual) == (D(120), 2024, D(240), D(0))
    assert (r.edicao_fonte, r.conferencia) == ("dezembro; e", "divergente")


def test_valor_inicial_sem_base_nao_tem_variacao() -> None:
    pacote = _pacote(_obs(2020, "0", natureza_valor="zero real"), _obs(2021, "5"))
    (r,) = resumir(Pedido("receita_cfem_declarada"), pacote).dados
    assert (r.diferenca, r.variacao_percentual) == (D(5), None)


def test_rotas_e_erros(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> None:
    """RN-ENT-03, RN-ENT-05: JSON e CSV iguais; indicador sem série anual e filtro errado têm resposta clara."""
    from contrato.apoio_contrato import linha, publicar_pacote

    linhas = [
        linha("investimento_pago", ano=2023, valor=Decimal(10), conferencia="divergente"),
        linha("investimento_pago", ano=2024, valor=Decimal(15), conferencia="conferido"),
    ]
    pasta = publicar_pacote(tmp_path / "p", manifesto, {"investimento_pago": linhas})
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    url = "/api/v1/resumos/investimento_pago"
    resposta = cliente.get(url)
    (dado,) = resposta.json()["dados"]
    assert dado["variacao_percentual"] == "50.00"
    assert cliente.get(url, headers={"If-None-Match": resposta.headers["ETag"]}).status_code == 304
    texto = cliente.get(f"{url}.csv").text.lstrip("\ufeff")
    (do_csv,) = csv.DictReader(io.StringIO(texto), delimiter=";")
    assert (do_csv["valor_final"], do_csv["variacao_percentual"]) == ("15.00", "50.00")
    for campo in (
        "fonte",
        "edicao_fonte",
        "versao_tratamento",
        "estado_validacao",
        "natureza_valor",
        "conferencia",
    ):
        assert dado[campo] and do_csv[campo] == dado[campo]
    assert do_csv["conferencia"] == "divergente"
    assert do_csv["limitacoes"]
    assert cliente.get("/api/v1/resumos/preco_cobre").status_code == 404
    for consulta in ("municipio_id=1", "ano_inicio=2024&ano_fim=2020"):
        assert cliente.get(f"{url}?{consulta}").status_code == 422
    media = cliente.get("/api/v1/resumos/investimento_pago_media_ri?somar_municipios=true")
    assert (media.status_code, media.json()["detail"]) == (422, "Médias não se somam")


def test_so_series_anuais() -> None:
    assert "atividade_principal_vab" not in RESUMIVEIS
    assert not [i for i in RESUMIVEIS if i.endswith(("_acumulada", "_periodo", "_posicao"))]
