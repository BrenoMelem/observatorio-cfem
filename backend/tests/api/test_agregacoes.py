"""Rota de agregação da CFEM (D1, D2 e D9 do plano das páginas da CFEM; RN-CFE-05, exceção de 24/12/2026)."""

import csv
import io
import json
from collections.abc import Iterable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from observatorio.api.dtos.agregacao import RespostaAgregacao
from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.main import app
from observatorio.api.services.agregacao import Grupo, Media, Recorte, agregar
from observatorio.api.services.dimensoes import Pacote
from observatorio.modelo.lote import Resultado
from observatorio.modelo.observacao import TipoTitular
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


PESSOA = "***123456**"


def _com_tipos() -> list[Observacao]:
    """Em 2024, Parauapebas tem 114 de CNPJ e 6 sem CPF/CNPJ, em março; Piçarra, 0,30 de CPF. Em 2026, só CNPJ."""
    itens = []
    for o in _detalhe():
        titular = "não informado" if o.titular_id == OUTRO else PESSOA if o.municipio_id == PICARRA else VALE
        itens.append(o.model_copy(update={"titular_id": titular}))
    return _arrecadada() + itens


def test_filtro_por_tipo_de_titular(manifesto: Path) -> None:
    """RN-CFE-18, RN-MOD-10: pacote sem `titular_tipo`: vale o documento, e o que não o tem fica fora."""
    pacote = _pacote(manifesto, _com_tipos())

    def pedir(tipo: TipoTitular | None, **filtros: object) -> RespostaAgregacao:
        return agregar(Recorte("cfem_arrecadada", ano_fim=2024, tipo_titular=tipo, **filtros), pacote)  # type: ignore[arg-type]

    fisica, juridica = pedir("fisica"), pedir("juridica")
    assert [a.valor for a in fisica.dados] == [Decimal("0.30")]
    assert [a.valor for a in juridica.dados] == [Decimal("114.00")]
    assert pedir(None).dados[0].valor == Decimal("120.30")
    for resposta in (fisica, juridica):
        assert resposta.filtros["tipo_titular"] in ("fisica", "juridica")
        assert any("não informa o CPF/CNPJ" in n and "R$ 6,00 em 2024" in n for n in resposta.notas)
        aviso = resposta.dados[0].aviso
        assert aviso is not None and "Fora da soma, sem CPF/CNPJ do titular: R$ 6,00." in aviso
        # RN-CFE-07: a cobertura é a do município, e não a do tipo.
        assert resposta.meses_ausentes == pedir(None).meses_ausentes
    assert not any("CPF" in n for n in pedir(None).notas)


def test_tipo_declarado_pela_anm_vale_mais_que_o_documento(manifesto: Path) -> None:
    """RN-CFE-18 (30/12/2026): sem CPF/CNPJ, mas marcado `PJ` pela ANM, conta como jurídica; sem marca, fica fora."""
    com_tipo = [
        o.model_copy(update={"titular_tipo": "fisica" if o.titular_id == PESSOA else "juridica"})
        if o.titular_id
        else o
        for o in _com_tipos()
    ]
    pacote = _pacote(manifesto, com_tipo)
    juridica = agregar(Recorte("cfem_arrecadada", ano_fim=2024, tipo_titular="juridica"), pacote)
    fisica = agregar(Recorte("cfem_arrecadada", ano_fim=2024, tipo_titular="fisica"), pacote)
    assert [a.valor for a in juridica.dados] == [Decimal("120.00")]
    assert [a.valor for a in fisica.dados] == [Decimal("0.30")]
    assert any("pela classificação da ANM" in n for n in juridica.notas)
    assert not any("Fora da soma" in n for n in juridica.notas)

    # Com a coluna no pacote, o CNPJ não supre a marca que falta.
    sem_marca = [
        o.model_copy(update={"titular_tipo": None}) if o.titular_id == VALE and o.ano == 2024 else o
        for o in com_tipo
    ]
    resposta = agregar(
        Recorte("cfem_arrecadada", ano_fim=2024, tipo_titular="juridica"), _pacote(manifesto, sem_marca)
    )
    assert [a.valor for a in resposta.dados] == [Decimal("6.00")]
    assert any("não informa o tipo do titular: R$ 114,00 em 2024" in n for n in resposta.notas)
    assert "Fora da soma, sem o tipo do titular: R$ 114,00." in (resposta.dados[0].aviso or "")


def test_tipo_de_titular_com_os_outros_filtros(manifesto: Path) -> None:
    """RN-ENT-01, RN-MOD-17: junta-se a município, substância, titular e meses; a base da RI tem o mesmo filtro."""
    pacote = _pacote(manifesto, _com_tipos())
    comum = Recorte("cfem_arrecadada", ano_fim=2024, tipo_titular="juridica")
    peso = agregar(replace(comum, municipios=(PARAUAPEBAS,), base="ri"), pacote).dados[0]
    assert (peso.valor, peso.valor_base, peso.participacao) == (Decimal(114), Decimal(114), Decimal(100))
    assert agregar(replace(comum, mes_inicio=3, mes_fim=3), pacote).dados[0].valor == Decimal(4)
    ferro = agregar(replace(comum, substancias=("FERRO",)), pacote)
    assert ferro.dados[0].valor == Decimal(114) and not any("Fora da soma" in n for n in ferro.notas)
    maiores = agregar(replace(comum, agrupar=("titular",), tipo_titular="fisica"), pacote).dados
    assert [(a.titular_id, a.posicao) for a in maiores] == [(PESSOA, 1)]
    vazia = agregar(replace(comum, titulares=(PESSOA,)), pacote)
    assert vazia.dados == [] and any("ausente, não zero" in n for n in vazia.notas)
    picarra = agregar(replace(comum, municipios=(PICARRA,), base="ri", tipo_titular="fisica"), pacote)
    assert not any("Fora da soma" in n for n in picarra.notas)
    assert any("Fora também de `valor_base`" in n and "R$ 6,00" in n for n in picarra.notas)
    # O CSV não traz as notas: a linha diz que a participação saiu sobre uma base menor.
    aviso = picarra.dados[0].aviso
    assert aviso is not None and aviso.endswith("Fora de `valor_base`, sem CPF/CNPJ do titular: R$ 6,00.")
    assert "Fora da soma" not in aviso


@pytest.mark.parametrize("documento", ["não informado", "-", "", "1", "1234567890123", "***.123.456-**"])
def test_documento_fora_do_formato_nao_tem_tipo(manifesto: Path, documento: str) -> None:
    """RN-MOD-10: nada que não seja CPF ou CNPJ vira pessoa física ou jurídica, nem com 14 caracteres."""
    itens = [o.model_copy(update={"titular_id": documento}) for o in _detalhe()]
    pacote = _pacote(manifesto, _arrecadada() + itens)
    tipos: tuple[TipoTitular, ...] = ("fisica", "juridica")
    for tipo in tipos:
        resposta = agregar(Recorte("cfem_arrecadada", ano_fim=2024, tipo_titular=tipo), pacote)
        assert resposta.dados == [] and any("R$ 120,30 em 2024" in n for n in resposta.notas)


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


def _media(indicador: str, ano: int, valor: str, categoria: str, **campos: object) -> Observacao:
    """Uma média da RI com 2 municípios no denominador."""
    base: dict[str, object] = {"nivel_territorial": "RI", "categoria_nome": "x", "municipios_na_media": 2}
    return _obs(indicador, None, ano, None, valor, categoria=categoria, **(base | campos))


def test_vezes_a_media_de_varios_anos(manifesto: Path) -> None:
    """RN-CFE-27: usa a média do período somado, do primeiro ao último ano publicado na RI, e não a soma das anuais."""
    provisoria: dict[str, object] = {"estado_validacao": "provisório", "mes_referencia": 2}
    periodo = "cfem_arrecadada_media_periodo"
    itens = _arrecadada()
    itens += [_obs("cfem_arrecadada", PARAUAPEBAS, 2025, m, "1.00") for m in range(1, 13)]
    itens += [
        _media("cfem_arrecadada_media", 2024, "999.00", "com_registro"),
        _media(periodo, 2024, "60.00", "com_registro.2024"),
        _media(periodo, 2026, "40.00", "com_registro.2024", **provisoria),
        _media(periodo, 2026, "7.00", "com_registro.2026", **provisoria),
        _media(periodo, 2026, "9.00", "todos.2024", **provisoria),
    ]
    pacote = _pacote(manifesto, itens)

    def pedir(agrupar: tuple[Grupo, ...], **filtros: int) -> list[tuple[object, ...]]:
        recorte = Recorte("cfem_arrecadada", agrupar, comparar_media="com_registro", **filtros)  # type: ignore[arg-type]
        dados = agregar(recorte, pacote).dados
        return [(a.municipio_id, a.valor, a.media_ri, a.vezes_media_ri, a.estado_validacao) for a in dados]

    todos_os_anos = [
        (PARAUAPEBAS, Decimal(172), Decimal(40), Decimal("4.30"), "provisório"),
        (CANAA, Decimal(40), None, None, "provisório"),
        (PICARRA, Decimal("0.30"), None, None, "provisório"),
    ]
    assert pedir(("municipio",)) == pedir(("periodo", "municipio"), ano_inicio=2000) == todos_os_anos
    fechado = pedir(("municipio",), ano_inicio=2024, ano_fim=2024)
    assert fechado[0] == (PARAUAPEBAS, Decimal(120), Decimal(60), Decimal("2.00"), "validado")


@pytest.mark.parametrize("denominador", ["com_registro", "com_registro_sem_foco"])
def test_vezes_a_media_dos_mineradores_do_para(manifesto: Path, denominador: Media) -> None:
    """RN-TER-09, RN-CFE-27: a média dos 8 entra nas duas opções de foco, porque nunca tem Parauapebas e Canaã."""
    grupo: dict[str, object] = {"nivel_territorial": "grupo", "grupo": "maiores_mineradores_para"}
    base = "cfem_arrecadada_media_maiores_mineradores_para"
    itens = _arrecadada()
    itens += [
        _media(base, 2024, "30.00", "com_registro", **grupo),
        _media(base, 2024, "7.00", "todos", **grupo),
        _media(f"{base}_periodo", 2024, "60.00", "com_registro.2024", **grupo),
    ]
    pacote = _pacote(manifesto, itens)
    pedido = Recorte(
        "cfem_arrecadada", ("ano",), municipios=(PARAUAPEBAS,), ano_fim=2024, comparar_media=denominador
    )
    (ano,) = agregar(pedido, pacote).dados
    assert ano.media_maiores_mineradores_para == Decimal(30)
    assert ano.vezes_media_maiores_mineradores_para == Decimal("4.00")
    (periodo,) = agregar(replace(pedido, agrupar=("periodo",)), pacote).dados
    assert periodo.vezes_media_maiores_mineradores_para == Decimal("2.00")


def test_media_do_periodo_ate_outro_mes_nao_serve(manifesto: Path) -> None:
    """RN-CFE-06, RN-MOD-17: média até janeiro e soma até fevereiro não se comparam."""
    itens = _arrecadada()
    itens += [_obs("cfem_arrecadada", PARAUAPEBAS, 2025, m, "1.00") for m in range(1, 13)]
    itens.append(_media("cfem_arrecadada_media_periodo", 2026, "40.00", "todos.2024", mes_referencia=1))
    recorte = Recorte("cfem_arrecadada", ("municipio",), comparar_media="todos")
    assert {a.media_ri for a in agregar(recorte, _pacote(manifesto, itens)).dados} == {None}


def test_media_do_periodo_com_ano_faltante_nao_serve(manifesto: Path) -> None:
    """RN-CFE-27: o denominador de 2024 a 2026 não representa um numerador sem 2025."""
    itens = _arrecadada()
    itens.append(_media("cfem_arrecadada_media_periodo", 2026, "40.00", "todos.2024", mes_referencia=2))
    recorte = Recorte("cfem_arrecadada", ("municipio",), municipios=(PARAUAPEBAS,), comparar_media="todos")
    (total,) = agregar(recorte, _pacote(manifesto, itens)).dados
    assert total.valor == Decimal(160)
    assert total.media_ri is None


def test_vezes_a_media_da_substancia(manifesto: Path) -> None:
    """RN-CFE-27, RN-CFE-28: cada linha com a média da sua substância, filtrada ou agrupada."""
    itens = _arrecadada() + _detalhe()
    itens += [
        _media("cfem_arrecadada_media", 2024, "999.00", "todos"),
        _media("cfem_arrecadada_media_substancia", 2024, "57.00", "todos.FERRO"),
        _media("cfem_arrecadada_media_substancia", 2024, "3.00", "todos.GRANITO"),
    ]
    pacote = _pacote(manifesto, itens)
    um = Recorte(
        "cfem_arrecadada",
        municipios=(PARAUAPEBAS,),
        substancias=("FERRO",),
        ano_fim=2024,
        comparar_media="todos",
    )
    resposta = agregar(um, pacote)
    assert [(a.valor, a.media_ri, a.vezes_media_ri) for a in resposta.dados] == [
        (Decimal(114), Decimal(57), Decimal("2.00"))
    ]
    assert any("mesma substância" in nota for nota in resposta.notas)
    todas = agregar(replace(um, agrupar=("ano", "substancia"), substancias=()), pacote).dados
    assert {a.substancia: a.vezes_media_ri for a in todas} == {
        "FERRO": Decimal("2.00"),
        "GRANITO": None,
    }


@pytest.mark.parametrize(
    ("consulta", "indicador"),
    [
        ("cfem_arrecadada?agrupar=municipio", "cfem_arrecadada_media_periodo"),
        (
            "cfem_arrecadada?agrupar=ano&agrupar=municipio&substancia=FERRO",
            "cfem_arrecadada_media_substancia",
        ),
    ],
)
def test_parcial_antigo_diz_o_que_falta(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path, consulta: str, indicador: str
) -> None:
    """RN-VPU-03, RN-ENT-04: sem as séries novas, a API serve o resto, com campos nulos e o motivo."""
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))
    publicar(Resultado(True, tuple(_arrecadada() + _detalhe()), (), {}), tmp_path, manifesto)
    cliente = TestClient(app)
    corpo = cliente.get(f"/api/v1/agregacoes/{consulta}&comparar_media=com_registro").json()
    assert corpo["dados"] and {a["vezes_media_ri"] for a in corpo["dados"]} == {None}
    assert any(f"não tem `{indicador}`" in nota for nota in corpo["notas"])
    lacunas = cliente.get("/api/v1/dimensoes/economica", params={"indicador": indicador}).json()["lacunas"]
    assert any(indicador in lacuna and "anterior a esta série" in lacuna for lacuna in lacunas)
    outras = cliente.get("/api/v1/dimensoes/economica", params={"indicador": "cfem_arrecadada"}).json()[
        "lacunas"
    ]
    assert not any(indicador in lacuna for lacuna in outras)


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


COBRANCA = "Valor do auto de cobrança, não é pagamento."


def _autuacoes(somas: Iterable[tuple[str, int, str]]) -> list[Observacao]:
    """A série por município, uma autuação por soma (titular alternado) e a linha da RI, que não pode ser somada."""
    itens: list[Observacao] = []
    por_ano: dict[int, Decimal] = {}
    for i, (municipio, ano, valor) in enumerate(somas):
        comuns: dict[str, object] = {
            "conferencia": "sem referência",
            "aviso": COBRANCA,
            "estado_validacao": "provisório" if ano == 2026 else "validado",
        }
        titular = VALE if i % 2 == 0 else OUTRO
        evento = {
            "processo_cobranca": f"48000.{i + 1:06}/{ano}-00",
            "titular_id": titular,
            "titular_nome": f"=EMPRESA {titular}",
            "substancia": "FERRO",
        }
        itens.append(_obs("cfem_autuada", municipio, ano, None, valor, **comuns))
        itens.append(_obs("cfem_autuacao", municipio, ano, None, valor, **comuns, **evento))
        por_ano[ano] = por_ano.get(ano, Decimal(0)) + Decimal(valor)
    for ano, total in por_ano.items():
        itens.append(
            _obs(
                "cfem_autuada",
                None,
                ano,
                None,
                str(total),
                nivel_territorial="RI",
                conferencia="sem referência",
            )
        )
    return itens


AUTUADAS = (
    (PARAUAPEBAS, 2016, "60.00"),
    (CANAA, 2016, "30.00"),
    (PICARRA, 2016, "30.00"),
    (CANAA, 2019, "80.00"),
    (PARAUAPEBAS, 2026, "0.00"),
)


def test_ranking_das_autuacoes(manifesto: Path) -> None:
    """RN-ENT-01, RN-CFE-13: posição, participação sobre a RI e total; a linha da RI não entra em dobro."""
    pacote = _pacote(manifesto, _autuacoes(AUTUADAS))
    recorte = Recorte("cfem_autuada", ("municipio",), ano_fim=2019)
    dados = agregar(recorte, pacote).dados
    assert [(a.posicao, a.municipio_id, a.valor, a.participacao, a.resto_da_base) for a in dados] == [
        (1, CANAA, Decimal(110), Decimal("55.0000"), Decimal(90)),
        (2, PARAUAPEBAS, Decimal(60), Decimal("30.0000"), Decimal(140)),
        (3, PICARRA, Decimal(30), Decimal("15.0000"), Decimal(170)),
    ]
    assert {a.valor_base for a in dados} == {Decimal(200)}
    assert {(a.conferencia, a.estado_validacao, a.parcial, a.ultimo_mes) for a in dados} == {
        ("sem referência", "validado", False, None)
    }
    totais = agregar(Recorte("cfem_autuada"), pacote).dados
    assert [(a.ano, a.valor, a.posicao) for a in totais] == [
        (2016, Decimal(120), None),
        (2019, Decimal(80), None),
        (2026, Decimal(0), None),
    ]


def test_empate_tem_a_mesma_posicao(manifesto: Path) -> None:
    """RN-ENT-01: empate divide a posição, sai em ordem de código e não depende da ordem das linhas nem do limite."""
    somas = (*AUTUADAS, (SAO_DOMINGOS, 2016, "10.00"))
    recorte = Recorte("cfem_autuada", ("ano", "municipio"), ano_fim=2016)
    esperado = [(1, PARAUAPEBAS), (2, CANAA), (2, PICARRA), (4, SAO_DOMINGOS)]
    for linhas in (_autuacoes(somas), _autuacoes(somas)[::-1]):
        dados = agregar(recorte, _pacote(manifesto, linhas)).dados
        assert [(a.posicao, a.municipio_id) for a in dados] == esperado
    maiores = agregar(
        Recorte("cfem_autuada", ("ano", "municipio"), ano_fim=2016, limite=2), _pacote(manifesto, linhas)
    ).dados
    assert [(a.posicao, a.municipio_id) for a in maiores] == esperado[:2]


def test_posicao_na_ri_com_filtro_de_municipio(manifesto: Path) -> None:
    """RN-ENT-01: com `base=ri`, a posição e a participação são na RI; com `recorte`, entre os pedidos."""
    pacote = _pacote(manifesto, _autuacoes(AUTUADAS) + _arrecadada())
    pedido = {"agrupar": ("municipio",), "municipios": (PARAUAPEBAS,), "ano_fim": 2019}
    (na_ri,) = agregar(Recorte("cfem_autuada", base="ri", **pedido), pacote).dados  # type: ignore[arg-type]
    assert (na_ri.posicao, na_ri.participacao) == (2, Decimal(30))
    (so_ele,) = agregar(Recorte("cfem_autuada", **pedido), pacote).dados  # type: ignore[arg-type]
    assert (so_ele.posicao, so_ele.participacao) == (1, Decimal(100))
    arrecadada = agregar(
        Recorte("cfem_arrecadada", ("ano", "municipio"), base="ri", municipios=(PICARRA,)), pacote
    ).dados
    assert [(a.ano, a.posicao, a.conferencia) for a in arrecadada] == [(2024, 2, None)]


def test_ano_e_municipio_sem_autuacao_ficam_ausentes(manifesto: Path) -> None:
    """RN-MOD-10, RN-CFE-17: sem linha e sem zero, com aviso que fala de autuação, e não de meses."""
    pacote = _pacote(manifesto, _autuacoes(AUTUADAS))
    resposta = agregar(Recorte("cfem_autuada", ("municipio",), ano_fim=2030), pacote)
    canaa = next(a for a in resposta.dados if a.municipio_id == CANAA)
    assert canaa.aviso == (
        f"{COBRANCA} Anos sem autuação no arquivo da ANM, que não contam como zero: 2017 a 2018, 2020 a 2026."
        " A base inclui observações provisórias."
    )
    assert canaa.parcial
    assert SAO_DOMINGOS not in {a.municipio_id for a in resposta.dados}
    assert resposta.meses_ausentes == []
    assert any("em nenhum dos anos" in n and "São Domingos do Araguaia" in n for n in resposta.notas)
    assert any("em: 2017 a 2018, 2020 a 2025." in n for n in resposta.notas)
    total = agregar(Recorte("cfem_autuada", ano_inicio=2019, ano_fim=2019), pacote).dados[0]
    assert total.aviso is not None and "Municípios sem autuação" in total.aviso
    assert "São Domingos do Araguaia" in total.aviso and "Canaã" not in total.aviso
    assert all("Mês" not in n and "meses" not in n for n in resposta.notas)

    vazia = agregar(Recorte("cfem_autuada", ("municipio",), ano_inicio=2020, ano_fim=2025), pacote)
    assert vazia.dados == [] and any("ausente e não zero" in n for n in vazia.notas)


def test_pacote_sem_autuacoes_nao_diz_que_nao_houve(manifesto: Path) -> None:
    """RN-MOD-10: sem a fonte no pacote, a nota não afirma que os municípios não têm autuação."""
    resposta = agregar(Recorte("cfem_autuada", ano_inicio=2015), _pacote(manifesto, _arrecadada()))
    assert resposta.dados == [] and "ainda não tem autuações" in resposta.notas[-1]
    assert not any("sem autuação no arquivo da ANM em" in n for n in resposta.notas)


def test_zero_e_valor_nulo_na_autuacao(manifesto: Path) -> None:
    """RN-MOD-10, RN-MOD-11: o zero informado tem linha e não divide; o nulo fica fora, e a nota diz quantos."""
    itens = _autuacoes(AUTUADAS)
    itens.append(
        _obs("cfem_autuada", CANAA, 2026, None, "1.00", estado_validacao="provisório").model_copy(
            update={"valor": None, "natureza_valor": "ausente"}
        )
    )
    resposta = agregar(
        Recorte("cfem_autuada", ("ano", "municipio"), ano_inicio=2026), _pacote(manifesto, itens)
    )
    (zero,) = resposta.dados
    assert (zero.valor, zero.participacao, zero.natureza_valor) == (Decimal(0), None, "zero real")
    assert (zero.estado_validacao, zero.parcial) == ("provisório", True)
    assert zero.aviso is not None and "Ainda pode receber autuações: 2026." in zero.aviso
    assert any("Fora da soma" in n and "1 observações" in n for n in resposta.notas)


def test_titulares_autuados(manifesto: Path) -> None:
    """RN-CFE-13, RN-CFE-18: o ranking por titular sai dos eventos, com nome, posição e participação."""
    pacote = _pacote(manifesto, _autuacoes(AUTUADAS))
    resposta = agregar(Recorte("cfem_autuada", ("titular",), ano_fim=2019), pacote)
    assert [(a.posicao, a.titular_id, a.valor, a.participacao) for a in resposta.dados] == [
        (1, OUTRO, Decimal(110), Decimal(55)),
        (2, VALE, Decimal(90), Decimal(45)),
    ]
    assert resposta.dados[0].titular_nome == f"=EMPRESA {OUTRO}"
    assert resposta.dados[0].indicador == resposta.status.indicador == "cfem_autuacao"


def test_autuacoes_por_tipo_de_titular(manifesto: Path) -> None:
    """RN-CFE-13, RN-CFE-18: o mesmo filtro nas autuações, sem mudar o que o aviso diz dos anos sem autuação."""
    itens = [
        o.model_copy(update={"titular_id": PESSOA}) if o.titular_id == OUTRO else o
        for o in _autuacoes(AUTUADAS)
    ]
    pacote = _pacote(manifesto, itens)
    casos: tuple[tuple[TipoTitular, int], ...] = (("fisica", 110), ("juridica", 90))
    for tipo, valor in casos:
        resposta = agregar(Recorte("cfem_autuada", ("periodo",), ano_fim=2019, tipo_titular=tipo), pacote)
        assert [a.valor for a in resposta.dados] == [Decimal(valor)]
        assert resposta.dados[0].aviso is not None and COBRANCA in resposta.dados[0].aviso


def test_autuacoes_json_e_csv_iguais(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-CFE-11, RN-ENT-05: o CSV traz os mesmos números do JSON, a ressalva e as limitações."""
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))
    publicar(Resultado(True, tuple(_autuacoes(AUTUADAS)), (), {}), tmp_path, manifesto)
    cliente = TestClient(app)
    for grupo in ("municipio", "titular", "substancia"):
        params = {"agrupar": ["ano", grupo]}
        dados = cliente.get("/api/v1/agregacoes/cfem_autuada", params=params).json()["dados"]
        texto = cliente.get("/api/v1/agregacoes/cfem_autuada.csv", params=params).text
        linhas = list(csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";"))
        campos = (
            "ano",
            "municipio_id",
            "titular_id",
            "valor",
            "valor_base",
            "participacao",
            "posicao",
            "aviso",
        )
        assert len(dados) == len(linhas) > 0
        for do_json, do_csv in zip(dados, linhas, strict=True):
            assert {c: "" if do_json[c] is None else str(do_json[c]) for c in campos} == {
                c: do_csv[c] for c in campos
            }
            assert "RN-CFE-17" in do_csv["limitacoes"] and do_csv["conferencia"] == "sem referência"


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
        ("cfem_arrecadada?comparar_media=todos&agrupar=mes&municipio_id=1505536", "não agrupe por `mes`"),
        ("cfem_arrecadada?comparar_media=todos&agrupar=substancia&municipio_id=1505536", "é só anual"),
        (
            "cfem_arrecadada?comparar_media=todos&municipio_id=1505536&substancia=FERRO&mes_fim=6",
            "é só anual",
        ),
        (
            "cfem_arrecadada?comparar_media=todos&municipio_id=1505536&substancia=FERRO&substancia=OURO",
            "uma substância de cada vez",
        ),
        ("cfem_arrecadada?comparar_media=todos&municipio_id=1505536&titular_id=1", "não separa titular"),
        (
            "cfem_arrecadada?comparar_media=todos&municipio_id=1505536&tipo_titular=juridica",
            "não separa titular",
        ),
        ("cfem_estimada?categoria=municipio&tipo_titular=fisica", "só existem na cfem_arrecadada"),
        ("cfem_recebida?categoria=produtor&tipo_titular=fisica", "só existem na cfem_arrecadada"),
        ("cfem_arrecadada?comparar_media=todos&agrupar=municipio&mes_fim=6", "anos inteiros"),
        ("cfem_estimada?comparar_media=todos&categoria=estado", "`categoria=municipio`"),
        ("cfem_recebida?comparar_media=todos&categoria=produtor", "só existe na arrecadação"),
        ("cfem_autuada?agrupar=mes", "sem mês (RN-CFE-13)"),
        ("cfem_autuada?mes_fim=6", "sem mês (RN-CFE-13)"),
        ("cfem_autuada?categoria=produtor", "não tem categoria"),
        ("cfem_autuada?base=para", "estimativa pela lei"),
        ("cfem_autuada?comparar_media=todos&agrupar=ano&agrupar=municipio", "só existe na arrecadação"),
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
    juridica = {"tipo_titular": "juridica", "ano_fim": 2024}
    assert cliente.get(rota, params=juridica).json()["dados"][0]["valor"] == "120.30"
    assert "120.30" in cliente.get(f"{rota}.csv", params=juridica).text
    assert cliente.get(rota, params={"tipo_titular": "PJ"}).status_code == 422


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
