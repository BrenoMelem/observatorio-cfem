"""Rota de agregação da CFEM (D1, D2 e D9 do plano das páginas da CFEM; RN-CFE-05, exceção de 24/12/2026)."""

import csv
import io
import json
from collections.abc import Iterable
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.main import app
from observatorio.api.services.agregacao import Recorte, agregar
from observatorio.api.services.dimensoes import Pacote
from observatorio.modelo.lote import Resultado
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.publicacao.pacote import publicar

PARAUAPEBAS, CANAA, PICARRA, SAO_DOMINGOS = "1505536", "1502152", "1505635", "1507151"
VALE, OUTRO = "33592510000154", "05212138000178"


def _obs(
    indicador: str, municipio: str | None, ano: int, mes: int | None, valor: str, **campos: object
) -> Observacao:
    base: dict[str, object] = {
        "indicador": indicador,
        "municipio_id": municipio,
        "municipio_nome": MUNICIPIOS[municipio] if municipio else None,
        "nivel_territorial": "município",
        "ano": ano,
        "mes": mes,
        "valor": Decimal(valor),
        "unidade": "BRL nominal",
        "natureza_valor": "zero real" if Decimal(valor) == 0 else "informado",
        "estado_validacao": "validado",
        "fonte": "ANM",
        "edicao_fonte": "abc",
        "atualizado_em": "2026-12-24T12:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    return Observacao.model_validate(base | campos)


def _arrecadada() -> list[Observacao]:
    """2024: Parauapebas com 12 meses e Piçarra com 3. 2026: janeiro e fevereiro, provisórios."""
    itens = [_obs("cfem_arrecadada", PARAUAPEBAS, 2024, m, "10.00") for m in range(1, 13)]
    itens += [_obs("cfem_arrecadada", PICARRA, 2024, m, "0.10") for m in (1, 2, 5)]
    itens += [
        _obs("cfem_arrecadada", c, 2026, m, "20.00", estado_validacao="provisório")
        for c in (PARAUAPEBAS, CANAA)
        for m in (1, 2)
    ]
    return itens


def _detalhe() -> list[Observacao]:
    """A mesma arrecadação de 2024: um titular que só pagou em março, em Parauapebas."""
    itens = []
    for o in _arrecadada():
        partes = [("FERRO", VALE, o.valor)]
        if (o.municipio_id, o.ano, o.mes) == (PARAUAPEBAS, 2024, 3):
            partes = [("FERRO", VALE, Decimal("4.00")), ("GRANITO", OUTRO, Decimal("6.00"))]
        itens += [
            o.model_copy(
                update={
                    "indicador": "cfem_arrecadada_detalhada",
                    "substancia": s,
                    "titular_id": t,
                    "titular_nome": f"=EMPRESA {t}",
                    "valor": v,
                }
            )
            for s, t, v in partes
        ]
    return itens


def _pacote(manifesto: Path, observacoes: Iterable[Observacao]) -> Pacote:
    return Pacote(json.loads(manifesto.read_text(encoding="utf-8")), list(observacoes), "v1")


def test_total_da_ri_soma_com_aviso(manifesto: Path) -> None:
    """RN-CFE-05 (24/12/2026), RN-CFE-07: o município com meses ausentes entra na soma, e o aviso diz o que falta."""
    resposta = agregar(Recorte("cfem_arrecadada", ano_fim=2024), _pacote(manifesto, _arrecadada()))
    (total,) = resposta.dados
    assert (total.ano, total.valor, total.participacao) == (2024, Decimal("120.30"), Decimal(100))
    assert (total.estado_validacao, total.parcial, total.ultimo_mes) == ("validado", False, 12)
    assert total.aviso is not None and "Piçarra (9)" in total.aviso
    ausentes = {a.municipio_id: a.meses for a in resposta.meses_ausentes}
    assert ausentes[PICARRA] == [3, 4, 6, 7, 8, 9, 10, 11, 12]
    assert ausentes[SAO_DOMINGOS] == list(range(1, 13)) and PARAUAPEBAS not in ausentes
    assert total.municipios_com_meses_ausentes == len(ausentes) == 11
    assert total.municipios_com_valor == 2


def test_ano_aberto_sai_parcial_e_provisorio(manifesto: Path) -> None:
    """RN-CFE-05 (24/12/2026), RN-CFE-06: soma até o último mês; o filtro de meses compara o mesmo período."""
    pacote = _pacote(manifesto, _arrecadada())
    aberto = agregar(Recorte("cfem_arrecadada", ano_inicio=2026), pacote).dados[0]
    assert (aberto.valor, aberto.estado_validacao, aberto.parcial, aberto.ultimo_mes) == (
        Decimal("80.00"),
        "provisório",
        True,
        2,
    )
    assert aberto.aviso is not None and "2026, meses 3 a 12" in aberto.aviso
    comparavel = agregar(Recorte("cfem_arrecadada", mes_fim=2), pacote).dados
    assert [(a.ano, a.valor, a.parcial, a.estado_validacao) for a in comparavel] == [
        (2024, Decimal("20.20"), False, "validado"),
        (2026, Decimal("80.00"), True, "provisório"),
    ]
    assert "observações provisórias" in (comparavel[-1].aviso or "")


def test_ranking_participacao_e_limite(manifesto: Path) -> None:
    """D1, D4: do maior para o menor em cada ano; o limite não muda a base. RN-MOD-18: soma sobre soma."""
    pacote = _pacote(manifesto, _arrecadada())
    ranking = agregar(Recorte("cfem_arrecadada", agrupar=("ano", "municipio"), ano_fim=2024), pacote).dados
    assert [(a.municipio_id, a.participacao) for a in ranking] == [
        (PARAUAPEBAS, Decimal("99.7506")),
        (PICARRA, Decimal("0.2494")),
    ]
    maior = agregar(Recorte("cfem_arrecadada", agrupar=("ano", "municipio"), limite=1), pacote).dados
    assert [(a.ano, a.valor_base) for a in maior] == [(2024, Decimal("120.30")), (2026, Decimal("80.00"))]
    peso = agregar(
        Recorte("cfem_arrecadada", base="ri", municipios=(PARAUAPEBAS, CANAA), ano_fim=2024), pacote
    ).dados[0]
    assert (peso.valor, peso.valor_base) == (Decimal("120.00"), Decimal("120.30"))
    assert (peso.municipios_com_valor, peso.ultimo_mes) == (1, 12)
    assert (ranking[1].municipios_com_valor, ranking[1].ultimo_mes) == (1, 5)


def test_substancia_e_titular(manifesto: Path) -> None:
    """D2, D4, RN-CFE-28: filtros livres; quem não pagou num mês não vira mês ausente do município."""
    pacote = _pacote(manifesto, _arrecadada() + _detalhe())
    maiores = agregar(Recorte("cfem_arrecadada", agrupar=("titular",), ano_fim=2024), pacote)
    assert [(a.titular_id, a.valor) for a in maiores.dados] == [
        (VALE, Decimal("114.30")),
        (OUTRO, Decimal("6.00")),
    ]
    assert maiores.status.indicador == "cfem_arrecadada_detalhada"
    granito = agregar(
        Recorte("cfem_arrecadada", substancias=("GRANITO",), municipios=(PARAUAPEBAS,), ano_fim=2024), pacote
    ).dados[0]
    assert (granito.valor, granito.parcial, granito.municipios_com_meses_ausentes) == (Decimal(6), False, 0)
    assert (granito.ultimo_mes, granito.municipios_com_valor) == (3, 1)
    assert "meses 1, 2, 4" in (granito.aviso or "")
    assert "não permite identificar a causa" in (granito.aviso or "")


def test_aviso_distingue_o_detalhe_sem_linha_da_cobertura_da_arrecadacao(manifesto: Path) -> None:
    """RN-CFE-07 e RN-MOD-10: a série geral pode estar disponível sem registro no detalhe selecionado."""
    detalhes = [o for o in _detalhe() if (o.municipio_id, o.ano, o.mes) != (PARAUAPEBAS, 2024, 4)]
    pacote = _pacote(manifesto, _arrecadada() + detalhes)
    recorte = Recorte("cfem_arrecadada", municipios=(PARAUAPEBAS,), titulares=(VALE,), ano_fim=2024)
    resposta = agregar(recorte, pacote)
    (total,) = resposta.dados
    assert resposta.meses_ausentes == [] and not total.parcial
    assert "Sem linha no detalhe pedido em meses com arrecadação publicada: 2024, meses 4." in (
        total.aviso or ""
    )
    mensal = Recorte(
        "cfem_arrecadada", agrupar=("ano", "mes"), municipios=(PARAUAPEBAS,), titulares=(VALE,), ano_fim=2024
    )
    assert any("2024, meses 4" in nota for nota in agregar(mensal, pacote).notas)
    recorte = Recorte(
        "cfem_arrecadada", municipios=(PARAUAPEBAS,), titulares=(OUTRO,), ano_fim=2024, mes_fim=2
    )
    vazia = agregar(recorte, pacote)
    assert vazia.dados == [] and vazia.meses_ausentes == []
    assert any("2024, meses 1 a 2" in nota for nota in vazia.notas)


def test_municipio_sem_nenhuma_linha(manifesto: Path) -> None:
    """RN-CFE-07: sem soma e sem zero; os meses ausentes aparecem."""
    resposta = agregar(
        Recorte("cfem_arrecadada", municipios=(SAO_DOMINGOS,), ano_fim=2024),
        _pacote(manifesto, _arrecadada()),
    )
    assert resposta.dados == []
    assert [a.meses for a in resposta.meses_ausentes] == [list(range(1, 13))]


def test_peso_no_total_do_para(manifesto: Path) -> None:
    """D9, RN-VPU-07: cota do estado contra o total anual do Pará, com a divergência na nota; ano aberto sem base."""
    cota = {"categoria": "estado", "categoria_nome": "Estado"}
    itens = [_obs("cfem_estimada", CANAA, 2024, m, "1.00", **cota) for m in range(1, 13)]
    itens.append(_obs("cfem_estimada", CANAA, 2026, 1, "1.00", estado_validacao="provisório", **cota))
    para: dict[str, object] = {
        "nivel_territorial": "estado",
        "territorio_id": "15",
        "territorio_nome": "Pará",
        "conferencia": "divergente",
    }
    itens.append(_obs("cfem_estimada", None, 2024, None, "48.00", **cota, **para))
    resposta = agregar(Recorte("cfem_estimada", base="para", categoria="estado"), _pacote(manifesto, itens))
    assert [(a.ano, a.participacao) for a in resposta.dados] == [(2024, Decimal(25)), (2026, None)]
    assert any("diverge" in nota and "2024" in nota for nota in resposta.notas)


def test_periodo_inteiro_e_resto_da_base(manifesto: Path) -> None:
    """RN-ENT-01, RN-MOD-17: uma linha para todos os anos e o Pará menos a RI, só com os mesmos anos nos dois."""
    cota = {"categoria": "estado", "categoria_nome": "Estado"}
    para: dict[str, object] = {
        "nivel_territorial": "estado",
        "territorio_id": "15",
        "territorio_nome": "Pará",
    }
    itens = [_obs("cfem_estimada", CANAA, a, m, "1.00", **cota) for a in (2023, 2024) for m in range(1, 13)]
    itens += [_obs("cfem_estimada", None, a, None, "48.00", **cota, **para) for a in (2023, 2024)]
    itens.append(_obs("cfem_estimada", CANAA, 2026, 1, "1.00", estado_validacao="provisório", **cota))
    pacote = _pacote(manifesto, itens)
    pedido = {"agrupar": ("periodo",), "base": "para", "categoria": "estado"}
    (linha,) = agregar(Recorte("cfem_estimada", **pedido, ano_fim=2024), pacote).dados  # type: ignore[arg-type]
    assert (linha.ano, linha.valor, linha.valor_base, linha.resto_da_base) == (
        None,
        Decimal(24),
        Decimal(96),
        Decimal(72),
    )
    aberto = agregar(Recorte("cfem_estimada", **pedido), pacote)  # type: ignore[arg-type]
    assert (aberto.dados[0].valor_base, aberto.dados[0].resto_da_base) == (None, None)
    assert any("não têm os mesmos anos (2026)" in nota for nota in aberto.notas)


def test_quantas_vezes_a_media(manifesto: Path) -> None:
    """RN-ENT-01, RN-CFE-27: média do ano fechado; no aberto, a acumulada até o mesmo mês; sem ela, nulo."""
    ri: dict[str, object] = {
        "nivel_territorial": "RI",
        "categoria": "com_registro",
        "categoria_nome": "Com registro",
        "municipios_na_media": 2,
    }
    itens = _arrecadada()
    itens.append(_obs("cfem_arrecadada_media", None, 2024, None, "48.00", **ri))
    itens.append(_obs("cfem_arrecadada_media", None, 2026, None, "999.00", mes_referencia=1, **ri))
    itens += [_obs("cfem_arrecadada_media_acumulada", None, 2026, m, f"{16 * m}.00", **ri) for m in (1, 2)]
    recorte = Recorte("cfem_arrecadada", ("ano",), municipios=(PARAUAPEBAS,), comparar_media="com_registro")
    dados = agregar(recorte, _pacote(manifesto, itens)).dados
    assert [(a.ano, a.media_ri, a.vezes_media_ri, a.vezes_media_para) for a in dados] == [
        (2024, Decimal(48), Decimal("2.50"), None),
        (2026, Decimal(32), Decimal("1.25"), None),
    ]


def test_cfem_recebida_segue_as_excecoes(manifesto: Path) -> None:
    """RN-CFE-08, RN-CFE-10: 2018, 2022 e 2023 não se somam; 2025 sai parcial, sem julho; categorias não se misturam."""
    produtor = {"categoria": "produtor", "categoria_nome": "Produtor"}
    afetado = {"categoria": "afetado", "categoria_nome": "Afetado"}
    itens = [_obs("cfem_recebida", CANAA, 2022, 1, "99.00", **produtor)]
    itens += [
        _obs("cfem_recebida", CANAA, 2018, m, "7.00", **produtor) for m in range(1, 13) if m not in {3, 5}
    ]
    itens += [_obs("cfem_recebida", CANAA, 2025, m, "1.00", **produtor) for m in range(1, 13) if m != 7]
    itens += [
        _obs("cfem_recebida", CANAA, 2020, m, "5.00", **c) for m in range(1, 13) for c in (produtor, afetado)
    ]
    pacote = _pacote(manifesto, itens)
    resposta = agregar(Recorte("cfem_recebida", categoria="produtor"), pacote)
    assert [(a.ano, a.valor, a.parcial) for a in resposta.dados] == [
        (2020, Decimal("60.00"), False),
        (2025, Decimal("11.00"), True),
    ]
    assert any("Fora da soma: 2018, 2022." in nota for nota in resposta.notas)
    dois_meses = agregar(
        Recorte("cfem_recebida", categoria="produtor", ano_fim=2018, mes_fim=2), pacote
    ).dados
    assert [(a.ano, a.valor) for a in dois_meses] == [(2018, Decimal("14.00"))]
    mensal = agregar(Recorte("cfem_recebida", agrupar=("ano", "mes"), categoria="produtor"), pacote).dados
    assert Decimal("99.00") in {a.valor for a in mensal if a.ano == 2022}
    separadas = agregar(Recorte("cfem_recebida", agrupar=("categoria",), ano_fim=2020), pacote).dados
    assert {(a.categoria, a.valor, a.participacao) for a in separadas} == {
        ("produtor", Decimal("60.00"), Decimal(100)),
        ("afetado", Decimal("60.00"), Decimal(100)),
    }


@pytest.mark.parametrize(
    ("consulta", "motivo"),
    [
        ("cfem_estimada", "Categorias diferentes"),
        ("cfem_arrecadada?categoria=produtor", "não tem categoria"),
        ("cfem_recebida?categoria=produtor&agrupar=titular", "só existem na cfem_arrecadada"),
        ("cfem_arrecadada?base=para", "estimativa pela lei"),
        ("cfem_estimada?categoria=estado&base=para&mes_fim=6", "são anuais"),
        ("cfem_arrecadada?municipio_id=3550308", "fora da RI"),
        ("cfem_arrecadada?mes_inicio=6&mes_fim=2", "mes_inicio maior"),
        ("cfem_arrecadada?ano_inicio=2025&ano_fim=2024", "ano_inicio maior"),
        ("cfem_arrecadada?agrupar=periodo&agrupar=ano", "`periodo` soma todos os anos"),
        ("cfem_arrecadada?comparar_media=todos", "um município de cada vez"),
        ("cfem_arrecadada?comparar_media=todos&municipio_id=1505536&mes_inicio=2", "comece em janeiro"),
        ("cfem_arrecadada?comparar_media=todos&agrupar=substancia", "sem substância nem titular"),
        ("cfem_estimada?comparar_media=todos&categoria=estado", "`categoria=municipio`"),
        ("cfem_recebida?comparar_media=todos&categoria=produtor", "só existe na arrecadação"),
    ],
)
def test_filtro_incompativel_responde_422(consulta: str, motivo: str) -> None:
    resposta = TestClient(app).get(f"/api/v1/agregacoes/{consulta}")
    assert resposta.status_code == 422 and motivo in resposta.json()["detail"]


def test_rotas_json_csv_e_etag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> None:
    """RN-CFE-11, RN-ENT-05: dinheiro em texto decimal, CSV com proveniência, 304 com o mesmo ETag."""
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))
    publicar(Resultado(True, tuple(_arrecadada() + _detalhe()), (), {}), tmp_path, manifesto)
    cliente = TestClient(app)
    rota = "/api/v1/agregacoes/cfem_arrecadada"
    resposta = cliente.get(rota, params={"ano_fim": 2024})
    assert resposta.json()["dados"][0]["valor"] == "120.30"
    assert resposta.json()["dados"][0]["municipios_com_valor"] == 2
    assert (
        cliente.get(
            rota, params={"ano_fim": 2024}, headers={"If-None-Match": resposta.headers["ETag"]}
        ).status_code
        == 304
    )
    texto = cliente.get(f"{rota}.csv", params={"agrupar": "titular", "substancia": "ferro"}).text
    (linha,) = csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";")
    assert linha["titular_nome"].startswith("'=EMPRESA")
    assert linha["municipios_com_valor"] == "3"
    assert linha["fonte"] and linha["edicao_fonte"] and linha["metodo"] and linha["limitacoes"]
    assert cliente.get("/api/v1/agregacoes/pib").status_code == 404


def test_csv_vazio_aponta_para_cobertura_do_mesmo_recorte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-ENT-05, RN-CFE-07: a exportação vazia leva à cobertura sem criar uma linha de valor."""
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))
    publicar(Resultado(True, tuple(_arrecadada()), (), {}), tmp_path, manifesto)
    cliente = TestClient(app)
    rota = "/api/v1/agregacoes/cfem_arrecadada"
    consulta = f"ano_inicio=2020&ano_inicio=2024&ano_fim=2024&municipio_id={SAO_DOMINGOS}"
    resposta = cliente.get(f"{rota}.csv?{consulta}")

    assert resposta.status_code == 200
    assert "X-Indicadores-Ausentes" not in resposta.headers
    leitor = csv.DictReader(io.StringIO(resposta.text.lstrip("\ufeff")), delimiter=";")
    assert leitor.fieldnames and "valor" in leitor.fieldnames and list(leitor) == []
    assert (
        resposta.headers["Link"] == f'<cfem_arrecadada?{consulta}>; rel="alternate"; type="application/json"'
    )

    json_resposta = resposta.links["alternate"]["url"]
    cobertura = cliente.get(f"/api/v1/agregacoes/{json_resposta}").json()
    assert cobertura["dados"] == []
    assert cobertura["filtros"]["ano_inicio"] == 2024
    assert [municipio["meses"] for municipio in cobertura["meses_ausentes"]] == [list(range(1, 13))]
