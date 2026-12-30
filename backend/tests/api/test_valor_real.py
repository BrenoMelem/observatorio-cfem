"""Valor real pelo IPCA nas rotas: o par, os filtros, a conta e os casos recusados (RN-MOD-17, RN-MOD-24, RN-MOD-28)."""

import csv
import io
import json
from collections.abc import Iterable
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.main import app
from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services import valor_real
from observatorio.api.services.agregacao import AGREGAVEIS, Recorte, agregar
from observatorio.api.services.dimensoes import (
    DIMENSOES,
    Pacote,
    SemValorReal,
    consultar,
    status_geral,
    status_indicador,
    valores_reais,
)
from observatorio.api.services.resumo import Pedido, resumir
from observatorio.fontes import ipca
from observatorio.modelo.lote import Resultado
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.modelo.valor_real import tem_valor_real
from observatorio.publicacao.pacote import publicar

D = Decimal
SIDRA = (Path(__file__).parents[1] / "fixtures" / "ipca" / "sidra-1737.json").read_bytes()
INDICES = ipca.ler_sidra(SIDRA)
BASE = INDICES[2025, 12]
PARAUAPEBAS, CANAA = "1505536", "1502152"


def media(ano: int) -> Decimal:
    return sum((INDICES[ano, m] for m in range(1, 13)), D(0)) / 12


def centavo(valor: Decimal) -> Decimal:
    return valor.quantize(D("0.01"), ROUND_HALF_UP)


def obs(indicador: str, ano: int, mes: int | None, valor: str | None, **campos: Any) -> Observacao:
    base: dict[str, Any] = {
        "indicador": indicador,
        "municipio_id": PARAUAPEBAS,
        "municipio_nome": "Parauapebas",
        "nivel_territorial": "município",
        "ano": ano,
        "mes": mes,
        "valor": D(valor) if valor is not None else None,
        "unidade": "BRL nominal",
        "natureza_valor": "informado" if valor is not None else "ausente",
        "estado_validacao": "validado",
        "fonte": "Fonte",
        "edicao_fonte": "abc",
        "atualizado_em": "2026-12-24T12:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    return Observacao.model_validate(base | campos)


def indice() -> list[Observacao]:
    pais: dict[str, Any] = {
        "municipio_id": None,
        "municipio_nome": None,
        "nivel_territorial": "pais",
        "territorio_id": "1",
        "territorio_nome": "Brasil",
        "unidade": ipca.UNIDADE,
        "edicao_fonte": "indice",
        "atualizado_em": "2026-12-28T12:00:00+00:00",
    }
    return [obs("ipca", a, m, str(v), **pais) for (a, m), v in INDICES.items()]


def arrecadada() -> list[Observacao]:
    """2024 inteiro em dois municípios, com valores que não se dividem bem, e janeiro e fevereiro de 2026."""
    return [
        obs(
            "cfem_arrecadada",
            ano,
            mes,
            f"{1000 * mes + i}.37",
            municipio_id=codigo,
            municipio_nome=MUNICIPIOS[codigo],
            estado_validacao="provisório" if ano == 2026 else "validado",
        )
        for i, codigo in enumerate((PARAUAPEBAS, CANAA))
        for ano, meses in ((2024, range(1, 13)), (2026, (1, 2)))
        for mes in meses
    ]


def pacote(manifesto: Path, observacoes: Iterable[Observacao], com_ipca: bool = True) -> Pacote:
    definicoes = json.loads(manifesto.read_text())
    todas = list(observacoes)
    if com_ipca:
        definicoes["ipca"]["data_base"] = "2025-12"
        todas += indice()
    return Pacote(definicoes, todas, "v1")


def test_anual_usa_a_media_do_ano_e_mensal_o_indice_do_mes(manifesto: Path) -> None:
    """RN-MOD-28: os dois métodos, cada um no seu período, conferidos por conta refeita aqui."""
    aberto = obs("cota_parte_icms", 2026, None, "10", estado_validacao="provisório")
    p = pacote(manifesto, [*arrecadada(), aberto])
    anual = consultar(
        "economica", PARAUAPEBAS, periodicidade="anual", indicadores=["cfem_arrecadada_real"], pacote=p
    )
    por_ano = {o.ano: o for o in anual.dados}
    nominal = sum((D(1000 * m) + D("0.37") for m in range(1, 13)), D(0))
    assert por_ano[2024].valor == centavo(nominal * BASE / media(2024))
    (sem_media,) = consultar(
        "economica", periodicidade="anual", indicadores=["cota_parte_icms_real"], pacote=p
    ).dados
    assert (sem_media.valor, sem_media.natureza_valor) == (None, "ausente")
    assert "IPCA dos 12 meses de 2026 ainda não está publicado" in (sem_media.aviso or "")
    mensal = consultar("economica", PARAUAPEBAS, indicadores=["cfem_arrecadada_real"], pacote=p)
    por_mes = {(o.ano, o.mes): o for o in mensal.dados}
    assert por_mes[2024, 3].valor == centavo(D("3000.37") * BASE / INDICES[2024, 3])
    assert por_mes[2026, 2].valor == centavo(
        D("2000.37") * BASE / INDICES[2026, 2]
    )  # deflaciona até a data-base


def test_resposta_diz_indice_metodo_e_data_base(manifesto: Path) -> None:
    """RN-MOD-17, RN-MOD-25: unidade, fonte, aviso e nota dizem com que índice e até quando."""
    p = pacote(manifesto, [obs("pib", 2023, None, "1000", unidade="BRL mil nominal", aviso="Aviso do IBGE.")])
    r = consultar("economica", periodicidade="anual", indicadores=["pib", "pib_real"], pacote=p)
    nominal, real = r.dados
    assert (nominal.indicador, nominal.valor, nominal.unidade) == ("pib", D(1000), "BRL mil nominal")
    assert real.unidade == "BRL mil de dezembro de 2025 (IPCA)"
    assert "SIDRA, tabela 1737" in real.fonte
    assert real.atualizado_em == "2026-12-28T12:00:00+00:00"
    aviso = real.aviso or ""
    assert aviso.startswith(
        "Aviso do IBGE. Em poder de compra de dezembro de 2025 (IPCA), não é o crescimento"
    )
    assert "7.403,29" in aviso
    assert any("não é o crescimento real do IBGE" in n for n in r.notas)


def test_par_nominal_e_real_vale_nos_dois_sentidos(manifesto: Path) -> None:
    """RN-MOD-28: todo indicador com versão real aponta para uma que existe, e ela aponta de volta."""
    p = pacote(manifesto, arrecadada())
    com_par = set()
    for dimensao, ids in DIMENSOES.items():
        for id_ in ids:
            par = status_indicador(id_, p).valor_real
            assert (par is not None) == tem_valor_real(id_, p.definicoes.get(id_, {}).get("unidade")), id_
            if par is None:
                with pytest.raises(SemValorReal, match="não tem valor real"):
                    consultar(dimensao, periodicidade="anual", indicadores=[f"{id_}_real"], pacote=p)
                continue
            assert par.indicador_nominal == id_
            assert status_indicador(par.indicador_real, p).valor_real == par
            # O real é aceito na mesma dimensão, mesmo que o nominal ainda não tenha dados.
            r = consultar(dimensao, periodicidade="anual", indicadores=[par.indicador_real], pacote=p)
            assert [s.indicador for s in r.status] == [par.indicador_real]
            com_par.add(id_)
    assert com_par == {par.indicador_nominal for par in valores_reais(p)}
    assert len(com_par) == len({par.indicador_real for par in valores_reais(p)})
    assert not any(s.indicador.endswith("_real") for s in status_geral(pacote=p))
    assert com_par >= {*AGREGAVEIS, "pib", "investimento_pago_por_habitante_brasil"}


def test_rotulo_pronto_e_data_base_no_par(manifesto: Path) -> None:
    """RN-MOD-25, RN-MOD-28: o consumidor não monta o rótulo; o do PIB é o próprio."""
    p = pacote(manifesto, arrecadada())
    cfem = status_indicador("cfem_arrecadada", p).valor_real
    pib = status_indicador("pib", p).valor_real
    assert cfem is not None
    assert pib is not None
    assert (cfem.indice, cfem.data_base, cfem.rotulo) == (
        "IPCA",
        "2025-12",
        "em reais de dezembro de 2025 (IPCA)",
    )
    assert pib.rotulo == "em poder de compra de dezembro de 2025 (IPCA), não é o crescimento real do IBGE"


def test_pacote_sem_ipca_responde_sem_valor_real(manifesto: Path) -> None:
    """RN-MOD-26: sem o índice, o real sai vazio e com o motivo nas três rotas, e o par não é oferecido."""
    p = pacote(manifesto, arrecadada(), com_ipca=False)
    r = consultar("economica", periodicidade="anual", indicadores=["cfem_arrecadada_real"], pacote=p)
    assert (r.dados, r.status[0].motivo, r.status[0].valor_real) == ([], valor_real.SEM_IPCA, None)
    assert status_indicador("cfem_arrecadada", p).valor_real is None
    assert valores_reais(p) == []
    soma = agregar(Recorte("cfem_arrecadada", real=True), p)
    assert soma.dados == []
    assert valor_real.SEM_IPCA in soma.notas
    assert resumir(Pedido("cfem_arrecadada", real=True), p).dados == []


def test_sem_pedir_o_real_a_resposta_nao_muda(manifesto: Path) -> None:
    """RN-MOD-28: a dimensão inteira continua só com os nominais."""
    com, sem = (pacote(manifesto, arrecadada(), com_ipca=c) for c in (True, False))
    respostas = [
        consultar("economica", periodicidade="mensal", indicadores=["cfem_arrecadada"], pacote=p).dados
        for p in (com, sem)
    ]
    assert respostas[0] == respostas[1]
    inteira = consultar("economica", periodicidade="mensal", pacote=com)
    assert not any(o.indicador.endswith("_real") for o in inteira.dados)


def test_agregacao_do_ano_bate_com_a_serie_anual_e_o_resumo(manifesto: Path) -> None:
    """RN-MOD-28, RN-ENT-01: o mesmo total anual tem um número só, nas três rotas."""
    p = pacote(manifesto, arrecadada())
    serie = consultar(
        "economica",
        ano_inicio=2024,
        ano_fim=2024,
        periodicidade="anual",
        indicadores=["cfem_arrecadada_real"],
        pacote=p,
    ).dados
    soma = agregar(Recorte("cfem_arrecadada", ("ano", "municipio"), ano_fim=2024, real=True), p)
    resumo = resumir(Pedido("cfem_arrecadada", ano_fim=2024, real=True), p)
    esperado = {o.municipio_id: o.valor for o in serie}
    assert {o.municipio_id: o.valor for o in soma.dados} == esperado
    assert {o.municipio_id: o.valor_final for o in resumo.dados} == esperado
    assert {o.indicador for o in soma.dados} == {"cfem_arrecadada_real"}
    assert soma.status.indicador == "cfem_arrecadada_real"
    assert soma.dados[0].participacao is not None


def test_agregacao_por_mes_corrige_cada_mes_antes_da_soma(manifesto: Path) -> None:
    """RN-MOD-28, RN-CFE-11: parte do ano e o agrupado por mês usam o índice do mês; só a soma é arredondada."""
    p = pacote(manifesto, arrecadada())
    por_mes = agregar(Recorte("cfem_arrecadada", ("mes",), ano_inicio=2024, ano_fim=2024, real=True), p)
    marco = D("3000.37") + D("3001.37")
    assert por_mes.dados[2].valor == centavo(marco * BASE / INDICES[2024, 3])
    trimestre = agregar(
        Recorte("cfem_arrecadada", ("ano",), ano_inicio=2024, ano_fim=2024, mes_fim=3, real=True), p
    )
    exato = sum(((D(2000 * m) + D("1.74")) * BASE / INDICES[2024, m] for m in (1, 2, 3)), D(0))
    assert trimestre.dados[0].valor == centavo(exato)
    ano = agregar(Recorte("cfem_arrecadada", ("ano",), ano_inicio=2024, ano_fim=2024, real=True), p)
    assert ano.dados[0].valor != sum(o.valor or 0 for o in por_mes.dados)
    assert any("não é igual ao ano inteiro" in n for n in por_mes.notas)


def test_ano_aberto_fica_fora_da_soma_com_nota(manifesto: Path) -> None:
    """RN-MOD-10, RN-MOD-28: sem a média do ano não há total real; o recorte de meses responde."""
    p = pacote(manifesto, arrecadada())
    r = agregar(Recorte("cfem_arrecadada", real=True), p)
    assert [o.ano for o in r.dados] == [2024]
    assert any("sem o IPCA dos 12 meses: 2026" in n and "mes_fim" in n for n in r.notas)
    parte = agregar(Recorte("cfem_arrecadada", ano_inicio=2026, mes_fim=2, real=True), p)
    assert [o.ano for o in parte.dados] == [2026]


def test_media_em_valor_real_so_por_ano_inteiro() -> None:
    """RN-MOD-28: a média de vários meses ou anos somados não tem o período de cada parcela."""
    base = Recorte("cfem_arrecadada", ("ano", "municipio"), comparar_media="com_registro", real=True)
    assert base.conferir() is None
    for recorte in (replace(base, agrupar=("municipio",)), replace(base, mes_fim=2)):
        assert "não têm valor real" in (recorte.conferir() or "")


def test_resumo_em_valor_real_desconta_a_inflacao(manifesto: Path) -> None:
    """RN-ENT-01, RN-MOD-28: variação e soma sobre os anos corrigidos, com a nota do IPCA no lugar da nominal."""
    p = pacote(manifesto, [obs("receita_cfem_declarada", a, None, "1000") for a in (2015, 2020)])
    r = resumir(Pedido("receita_cfem_declarada", real=True), p)
    (linha,) = r.dados
    inicial, final = (D(1000) * BASE / media(a) for a in (2015, 2020))
    assert (linha.valor_inicial, linha.valor_final) == (centavo(inicial), centavo(final))
    assert linha.soma == centavo(inicial + final)
    assert (linha.variacao_percentual or 0) < -19
    assert (linha.indicador, linha.unidade) == (
        "receita_cfem_declarada_real",
        "BRL de dezembro de 2025 (IPCA)",
    )
    assert not any("Valores nominais" in n for n in r.notas)
    with pytest.raises(SemValorReal):
        resumir(Pedido("percentual_na_receita_corrente", real=True), p)


def test_zero_e_ausente_continuam_o_que_sao(manifesto: Path) -> None:
    """RN-MOD-10: zero real corrigido é zero; ausente continua ausente, com o aviso da fonte."""
    p = pacote(
        manifesto,
        [
            obs("receita_cfem_declarada", 2020, None, "0", natureza_valor="zero real"),
            obs("receita_cfem_declarada", 2021, None, None, aviso="Não declarou"),
        ],
    )
    zero, ausente = consultar(
        "economica", periodicidade="anual", indicadores=["receita_cfem_declarada_real"], pacote=p
    ).dados
    assert (zero.valor, zero.natureza_valor) == (D(0), "zero real")
    assert (ausente.valor, ausente.natureza_valor) == (None, "ausente")
    assert "Não declarou" in (ausente.aviso or "")


def test_data_base_sem_indice_e_pacote_invalido(manifesto: Path) -> None:
    """RN-VPU-03: manifesto e índice que não combinam não viram número."""
    definicoes = json.loads(manifesto.read_text())
    definicoes["ipca"]["data_base"] = "2026-12"
    with pytest.raises(PublicacaoInvalida, match="sem índice"):
        Pacote(definicoes, indice(), "v1")


def test_rotas_json_e_csv_com_os_mesmos_filtros(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-ENT-03, RN-ENT-05: o botão só troca o nome do indicador; o recusado explica o motivo em 422."""
    definicoes = json.loads(manifesto.read_text())
    definicoes["ipca"]["data_base"] = "2025-12"
    outro = tmp_path / "manifesto.json"
    outro.write_text(json.dumps(definicoes))
    publicar(Resultado(True, tuple(arrecadada() + indice()), (), {}), tmp_path / "publicado", outro)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    cliente = TestClient(app)
    for rota in (
        "/api/v1/dimensoes/economica{}?indicador={}&municipio_id=1505536&ano_fim=2024&periodicidade=anual",
        "/api/v1/agregacoes/{1}{0}?agrupar=municipio&municipio_id=1505536&ano_fim=2024",
        "/api/v1/resumos/{1}{0}?municipio_id=1505536&ano_fim=2024",
    ):
        nominal, real = (cliente.get(rota.format("", i)) for i in ("cfem_arrecadada", "cfem_arrecadada_real"))
        assert (nominal.status_code, real.status_code) == (200, 200), real.text
        assert nominal.json().keys() == real.json().keys()
        assert len(nominal.json()["dados"]) == len(real.json()["dados"]) == 1
        assert nominal.json()["dados"][0].keys() == real.json()["dados"][0].keys()
        tabelas = [
            list(csv.reader(io.StringIO(cliente.get(rota.format(".csv", i)).text.lstrip("\ufeff"))))
            for i in ("cfem_arrecadada", "cfem_arrecadada_real")
        ]
        assert tabelas[0][0] == tabelas[1][0]
        assert "dezembro de 2025 (IPCA)" in str(tabelas[1])
    for url in (
        "/api/v1/dimensoes/economica?indicador=preco_cobre_real",
        "/api/v1/dimensoes/economica?indicador=cfem_arrecadada_media_periodo_real",
        "/api/v1/resumos/percentual_na_receita_corrente_real",
    ):
        resposta = cliente.get(url)
        assert (resposta.status_code, "não tem valor real" in resposta.text) == (422, True), resposta.text
    pares = cliente.get("/api/v1/indicadores/valor-real").json()
    assert {"cfem_arrecadada", "pib"} <= {par["indicador_nominal"] for par in pares}
    assert {(par["indice"], par["data_base"]) for par in pares} == {("IPCA", "2025-12")}
    assert cliente.get("/api/v1/dimensoes/economica?indicador=nada_real").status_code == 422
    assert cliente.get("/api/v1/resumos/nada_real").status_code == 404
