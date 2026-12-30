"""Médias por município da RI, do Pará e do Brasil: arrecadação e cota municipal estimada (RN-CFE-27)."""

import csv
import io
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from observatorio.fontes.cfem_arrecadacao import CABECALHO, converter
from observatorio.modelo.lote import AcumuladoNacional, Lote, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import (
    GRUPOS_DA_RI,
    MINERADORES_DO_PARA,
    MINERADORES_DO_PARA_SEM_FOCO,
    MUNICIPIOS,
    MUNICIPIOS_FOCO,
)
from observatorio.publicacao.pacote import publicar
from observatorio.validacao import cfem_posicao
from observatorio.validacao.cfem import ReferenciaNacional
from observatorio.validacao.cfem_estimada import ReferenciaEstadual
from observatorio.validacao.cfem_medias import (
    INDICADOR,
    INDICADOR_ACUMULADA,
    INDICADOR_SUBSTANCIA,
    INDICADORES,
    acrescentar,
)

PARAUAPEBAS, MARABA, AIMORES = ("1505536", "PA"), ("1504208", "PA"), ("3101102", "MG")
SEM_MUNICIPIO = ("0", "")


def _converter(
    pasta: Path, linhas: list[tuple[str, str, tuple[str, str], str, str]], registros: dict[str, int]
) -> Lote:
    """Lê um CSV sintético no layout da ANM: ano, mês, município, valor e substância."""
    saida = io.StringIO()
    escritor = csv.writer(saida, quoting=csv.QUOTE_ALL)
    escritor.writerow(CABECALHO)
    for ano, mes, (codigo, uf), valor, substancia in linhas:
        campos = [ano, mes, "1", "2020", "PJ", "33592510000154", substancia, uf, codigo, "X", "0", "t"]
        escritor.writerow([*campos, valor, "2020-01-01"])
    caminho = pasta / "sintetico.csv"
    caminho.write_bytes(saida.getvalue().encode("latin-1"))
    return replace(converter(caminho, pasta / "bruto"), registros_mensais=registros)


def _lote(
    pasta: Path, *, aberto: bool = False, extras: tuple[tuple[str, str, tuple[str, str], str], ...] = ()
) -> Lote:
    """CSV sintético: 2020 inteiro e, se `aberto`, 2021 até março, com março abaixo do volume (RN-CFE-06)."""
    linhas = [("2020", str(m), PARAUAPEBAS, "100,00") for m in range(1, 13)]
    linhas += [("2020", "3", MARABA, "50,00"), ("2020", "6", AIMORES, "10,01")]
    linhas += [("2020", "1", SEM_MUNICIPIO, "0,05")]
    linhas.extend(extras)
    registros = {f"2020:{m}": 100 for m in range(1, 13)}
    if aberto:
        linhas += [("2021", str(m), PARAUAPEBAS, "7,00") for m in (1, 2, 3)]
        registros |= {"2021:1": 100, "2021:2": 100, "2021:3": 10}
    return _converter(pasta, [(*linha, "FERRO") for linha in linhas], registros)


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
    return [o for o in resultado.observacoes if o.indicador in INDICADORES], relatorio


def test_quatro_variantes_do_ano(tmp_path: Path) -> None:
    """RN-CFE-27: denominador com registro e todos, com e sem o foco; RN-MOD-17: o número usado sai junto."""
    medias, relatorio = _medias(_lote(tmp_path))
    ano = {
        (o.territorio_id, o.categoria): (o.valor, o.municipios_na_media)
        for o in medias
        if o.indicador == INDICADOR
    }
    assert ano == {
        (None, "com_registro"): (Decimal("625.00"), 2),
        (None, "todos"): (Decimal("104.17"), 12),
        (None, "com_registro_sem_foco"): (Decimal("50.00"), 1),
        (None, "todos_sem_foco"): (Decimal("5.00"), 10),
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


def test_media_da_cota_municipal(tmp_path: Path) -> None:
    """RN-CFE-25, RN-CFE-26: a cota da lei do ano (65% até 2017) e a da simulação, com um só arredondamento."""
    lote = _lote(tmp_path)
    antigas = [replace(a, ano=2017) for a in lote.acumulados]
    antigo = replace(
        lote,
        acumulados=tuple(antigas),
        observacoes=tuple(o.model_copy(update={"ano": 2017}) for o in lote.observacoes),
        totais_nacionais={"2017": "1260.06"},
        registros_mensais={f"2017:{m}": 100 for m in range(1, 13)},
    )
    resultado = acrescentar(Resultado(True, antigo.observacoes, (), {}), antigo, [], [])
    cotas = {
        (o.nivel_territorial, o.indicador): o.valor
        for o in resultado.observacoes
        if o.categoria == "com_registro" and o.mes is None
    }
    assert cotas[("RI", "cfem_cota_municipal_media")] == Decimal("406.25")  # 1.250 × 65% ÷ 2
    assert cotas[("estado", "cfem_cota_municipal_regra_atual_media")] == Decimal("375.00")  # 60%
    desde_2018, _ = _medias(lote)
    assert {o.valor for o in desde_2018 if o.categoria == "com_registro" and o.mes == 12} >= {
        Decimal("375.00"),
        Decimal("252.00"),  # Brasil: 1.260,01 × 60% ÷ 3
    }


def test_media_da_ri_com_valor_nao_publicado(tmp_path: Path) -> None:
    """RN-CFE-27, RN-VPU-07: a média da RI sai do arquivo e só é conferida se iguala a soma publicada."""
    lote = _lote(tmp_path)
    publicadas = tuple(o for o in lote.observacoes if o.municipio_id != MARABA[0])
    resultado = acrescentar(Resultado(True, publicadas, (), {}), lote, [_nacional("1260.01")], [])
    ri = [
        o
        for o in resultado.observacoes
        if o.indicador == INDICADOR and o.nivel_territorial == "RI" and o.categoria == "com_registro"
    ]
    assert [(o.valor, o.conferencia) for o in ri] == [(Decimal("625.00"), "sem referência")]


def test_conferencia_ri_por_recorte_mesmo_quando_ausencias_se_compensam(tmp_path: Path) -> None:
    """RN-CFE-27: totais iguais no fim do ano não conferem os municípios e meses ausentes."""
    lote = _lote(tmp_path, extras=(("2020", "4", MARABA, "-50,00"),))
    publicadas = tuple(o for o in lote.observacoes if o.municipio_id != MARABA[0])
    resultado = acrescentar(Resultado(True, publicadas, (), {}), lote, [], [])
    medias = {
        (o.mes, o.categoria): o.conferencia
        for o in resultado.observacoes
        if o.indicador in (INDICADOR, INDICADOR_ACUMULADA) and o.nivel_territorial == "RI"
    }
    assert medias[(1, "com_registro")] == "conferido"
    assert medias[(3, "com_registro")] == "sem referência"
    assert medias[(12, "com_registro")] == "sem referência"
    assert medias[(None, "com_registro_sem_foco")] == "sem referência"
    relatorio = resultado.relatorio["cfem_medias"]
    assert isinstance(relatorio, dict)
    (recorte,) = [
        r
        for r in relatorio["recortes"]
        if r["territorio_id"] == "RI" and not r["sem_foco"] and r["meses"] == [1, 2, 3]
    ]
    assert recorte["municipios_mes_sem_publicacao"] == [f"{MARABA[0]}:2020:3"]
    assert recorte["municipios_novos_no_mes"] == [MARABA[0]]
    assert recorte["numeradores"][INDICADOR] == "350.0000"
    assert recorte["denominadores"] == {"com_registro": 2, "todos": 12}


def test_media_conta_codigo_uma_vez_com_uf_e_digito_coerentes(tmp_path: Path) -> None:
    """RN-CFE-27: UF indevida e dígito inválido não movem a média; mantém código oficial excepcional."""
    lote = _lote(
        tmp_path,
        extras=(
            ("2020", "6", (AIMORES[0], "PA"), "10,00"),
            ("2020", "6", ("3101103", "MG"), "20,00"),
            ("2020", "6", ("3152131", "MG"), "5,00"),
        ),
    )
    (acumulado,) = [a for a in lote.acumulados if a.mes == 12 and not a.sem_foco and a.territorio_id == "1"]
    assert (acumulado.municipios, acumulado.total) == (4, Decimal("1265.01"))
    assert lote.sem_municipio["2020"] == "30.05"


def test_ano_aberto_so_meses_fechados(tmp_path: Path) -> None:
    """RN-CFE-06: março, abaixo do volume, fica fora; a média do ano sai provisória, até fevereiro."""
    medias, _ = _medias(_lote(tmp_path, aberto=True))
    aberto = [o for o in medias if o.ano == 2021]
    assert {o.estado_validacao for o in aberto} == {"provisório"}
    assert {(o.nivel_territorial, o.conferencia) for o in aberto if o.indicador == INDICADOR} == {
        ("RI", "conferido"),
        ("RI", "sem referência"),
        ("estado", "sem referência"),
        ("pais", "sem referência"),
    }
    assert {o.mes for o in aberto if o.indicador == INDICADOR_ACUMULADA} == {1, 2}
    (ano,) = [
        o for o in aberto if (o.indicador, o.territorio_id, o.categoria) == (INDICADOR, "15", "com_registro")
    ]
    assert (ano.valor, ano.mes, ano.mes_referencia) == (Decimal("14.00"), None, 2)
    assert ano.aviso is not None
    assert not [o for o in aberto if o.categoria == "com_registro_sem_foco"]  # sem município, sem média
    todos_sem_foco = [o for o in aberto if o.categoria == "todos_sem_foco"]
    assert {o.nivel_territorial for o in todos_sem_foco} == {"RI", "estado", "pais"}
    assert {(o.valor, o.natureza_valor) for o in todos_sem_foco} == {(Decimal("0.00"), "zero calculado")}


def test_brasil_trava_e_para_informa(tmp_path: Path) -> None:
    """RN-VPU-07, RN-CFE-12: divergência acima de 1% tira o Brasil da publicação e só marca o Pará."""
    medias, relatorio = _medias(_lote(tmp_path), brasil="2000.00", para="2000.00")
    assert {o.territorio_id for o in medias if o.nivel_territorial != "grupo"} == {"15", None}
    assert {o.territorio_id for o in medias if o.indicador == INDICADOR_SUBSTANCIA} == {"15", None}
    assert {
        (o.mes, o.categoria, o.conferencia)
        for o in medias
        if o.territorio_id == "15" and o.indicador in (INDICADOR, INDICADOR_ACUMULADA)
    } >= {
        (None, "com_registro", "divergente"),
        (None, "com_registro_sem_foco", "sem referência"),
        (1, "com_registro", "sem referência"),
    }
    fora = relatorio["fora_da_publicacao"]
    assert isinstance(fora, list) and len(fora) == 1 and "Brasil 2020" in fora[0]


def _tres_anos(pasta: Path) -> Lote:
    """2017 e 2018 inteiros e 2019 aberto, até fevereiro. Os municípios mudam de um ano para o outro."""
    linhas = [(str(a), str(m), PARAUAPEBAS, "100,00", "FERRO") for a in (2017, 2018) for m in range(1, 13)]
    linhas += [
        ("2017", "5", MARABA, "60,00", "MINÉRIO DE COBRE"),
        ("2017", "6", AIMORES, "40,00", "BAUXITA"),  # nenhum dos 12 tem
        ("2018", "5", MARABA, "30,00", "COBRE"),
        ("2018", "7", AIMORES, "10,00", "COBRE"),
        ("2019", "1", ("3106200", "MG"), "8,00", "FERRO"),
        ("2019", "2", PARAUAPEBAS, "2,00", "FERRO"),
        ("2019", "3", ("3550308", "SP"), "5,00", "FERRO"),  # março ainda não fechou
    ]
    registros = {f"{a}:{m}": 100 for a in (2017, 2018) for m in range(1, 13)}
    return _converter(pasta, linhas, registros | {"2019:1": 100, "2019:2": 100, "2019:3": 10})


def _dos_tres_anos(lote: Lote, brasil_2018: str = "1240.00") -> list[Observacao]:
    referencias = [
        ReferenciaNacional.model_validate(_referencia(valor) | {"ano": ano})
        for ano, valor in ((2017, "1300.00"), (2018, brasil_2018))
    ]
    resultado = acrescentar(Resultado(True, lote.observacoes, (), {}), lote, referencias, [])
    return [o for o in resultado.observacoes if o.indicador in INDICADORES]


def test_media_de_varios_anos_conta_o_municipio_uma_vez(tmp_path: Path) -> None:
    """RN-CFE-27, RN-MOD-17: soma do período ÷ municípios distintos com registro nele, e não a soma das anuais."""
    medias = _dos_tres_anos(_tres_anos(tmp_path))
    obtido = {
        (o.territorio_id, o.categoria, o.ano): (o.valor, o.municipios_na_media)
        for o in medias
        if o.indicador == "cfem_arrecadada_media_periodo"
    }
    # 2017 e 2018: 1.300 + 1.240, com 3 municípios nos dois anos.
    assert obtido[("1", "com_registro.2017", 2018)] == (Decimal("846.67"), 3)
    # Até fevereiro de 2019 entra Belo Horizonte, mas não São Paulo, que só tem março.
    assert obtido[("1", "com_registro.2017", 2019)] == (Decimal("637.50"), 4)  # 2.550 ÷ 4
    assert obtido[("1", "com_registro.2019", 2019)] == (Decimal("5.00"), 2)
    assert obtido[("1", "todos_sem_foco.2017", 2019)] == (Decimal("0.03"), 5568)
    assert obtido[(None, "com_registro_sem_foco.2017", 2019)] == (Decimal("90.00"), 1)
    # O período de um ano só é a média anual.
    anuais = {
        (o.territorio_id, f"{o.categoria}.{o.ano}", o.ano): (o.valor, o.municipios_na_media)
        for o in medias
        if o.indicador == INDICADOR
    }
    assert anuais and all(obtido[c] == v for c, v in anuais.items())
    aberto = next(o for o in medias if o.categoria == "com_registro.2017" and o.ano == 2019)
    assert (aberto.estado_validacao, aberto.mes, aberto.mes_referencia) == ("provisório", None, 2)
    assert aberto.aviso and "até o mês 2" in aberto.aviso
    assert aberto.categoria_nome and aberto.categoria_nome.endswith("de 2017 a 2019")


def test_cota_do_periodo_usa_a_lei_de_cada_ano(tmp_path: Path) -> None:
    """RN-CFE-25, RN-CFE-26: 65% em 2017 e 60% em 2018; na simulação, 60% nos dois. A fonte cita as duas leis."""
    medias = _dos_tres_anos(_tres_anos(tmp_path))
    (lei,), (simulada,) = (
        [
            o
            for o in medias
            if (o.indicador, o.territorio_id, o.categoria, o.ano) == (i, "15", "com_registro.2017", 2018)
        ]
        for i in ("cfem_cota_municipal_media_periodo", "cfem_cota_municipal_regra_atual_media_periodo")
    )
    assert lei.valor == Decimal("778.50")  # (1.260 × 65% + 1.230 × 60%) ÷ 2
    assert simulada.valor == Decimal("747.00")
    assert "13.540/2017" in lei.fonte and lei.fonte.count(";") >= 1


def test_ano_fora_da_publicacao_tira_os_periodos_que_o_contem(tmp_path: Path) -> None:
    """RN-CFE-12, RN-VPU-07: sem 2018 no Brasil, sobram os períodos de 2017 e de 2019; o Pará não muda."""
    medias = _dos_tres_anos(_tres_anos(tmp_path), brasil_2018="9999.00")
    periodos = {
        (o.territorio_id, o.categoria, o.ano)
        for o in medias
        if o.indicador == "cfem_arrecadada_media_periodo" and o.categoria and o.categoria.startswith("todos.")
    }
    assert {p for p in periodos if p[0] == "1"} == {("1", "todos.2017", 2017), ("1", "todos.2019", 2019)}
    assert ("15", "todos.2017", 2019) in periodos


def test_media_por_substancia(tmp_path: Path) -> None:
    """RN-CFE-28: soma "MINÉRIO DE COBRE" e "COBRE"; só as substâncias dos 12; sem referência (RN-VPU-07)."""
    medias = [o for o in _dos_tres_anos(_tres_anos(tmp_path)) if o.indicador == INDICADOR_SUBSTANCIA]
    obtido = {(o.territorio_id, o.categoria, o.ano): (o.valor, o.municipios_na_media) for o in medias}
    assert {o.categoria.partition(".")[2] for o in medias if o.categoria} == {"FERRO", "COBRE"}
    assert obtido[("1", "com_registro.COBRE", 2017)] == (Decimal("60.00"), 1)
    assert obtido[("1", "com_registro.COBRE", 2018)] == (Decimal("20.00"), 2)
    assert obtido[(None, "todos.COBRE", 2018)] == (Decimal("2.50"), 12)
    assert obtido[("1", "com_registro.FERRO", 2019)] == (Decimal("5.00"), 2)
    assert (
        "15",
        "com_registro_sem_foco.FERRO",
        2017,
    ) not in obtido  # só Parauapebas tem: sem município, sem média
    assert {o.conferencia for o in medias} == {"sem referência"}


def test_substancias_da_ri_fecham_com_o_total(tmp_path: Path) -> None:
    """RN-CFE-28: na RI, o ano em que a soma das substâncias não dá o total fica fora, com o motivo."""
    lote = _tres_anos(tmp_path)

    def estragar(a: AcumuladoNacional) -> AcumuladoNacional:
        errado = (a.territorio_id, a.ano, a.substancia, a.sem_foco) == ("RI", 2017, "COBRE", False)
        return replace(a, total=a.total + 1) if errado else a

    lote = replace(lote, acumulados_substancia=tuple(estragar(a) for a in lote.acumulados_substancia))
    resultado = acrescentar(Resultado(True, lote.observacoes, (), {}), lote, [], [])
    anos = {
        o.ano
        for o in resultado.observacoes
        if o.indicador == INDICADOR_SUBSTANCIA and o.nivel_territorial == "RI"
    }
    assert anos == {2018, 2019}
    relatorio = resultado.relatorio["cfem_medias"]
    assert isinstance(relatorio, dict)
    assert relatorio["por_substancia"]["fora_da_publicacao"][0].startswith("RI 2017")


def test_posicao_no_para_e_no_brasil(tmp_path: Path) -> None:
    """RN-ENT-01, RN-CFE-06, RN-VPU-07: a do Pará só sai igual à da ANM; a do Brasil, no ano que confere no total."""
    lote = _tres_anos(tmp_path)
    referencias = [
        ReferenciaNacional.model_validate(_referencia(valor) | {"ano": ano})
        for ano, valor in ((2017, "1300.00"), (2018, "9999.00"))
    ]
    com_medias = acrescentar(Resultado(True, lote.observacoes, (), {}), lote, referencias, [])
    certo = {PARAUAPEBAS[0]: 1, MARABA[0]: 2}
    resultado = cfem_posicao.acrescentar(com_medias, lote, {2017: (certo, 2), 2018: (certo, 3)})
    novas = [o for o in resultado.observacoes if o.indicador in cfem_posicao.INDICADORES]
    posicoes = {
        (o.categoria, o.ano, o.municipio_nome): (o.valor, o.conferencia, o.estado_validacao, o.mes_referencia)
        for o in novas
        if o.indicador == cfem_posicao.INDICADOR
    }
    assert posicoes == {
        ("para", 2017, "Parauapebas"): (1, "conferido", "validado", None),
        ("para", 2017, "Marabá"): (2, "conferido", "validado", None),
        ("brasil", 2017, "Parauapebas"): (1, "sem referência", "validado", None),
        ("brasil", 2017, "Marabá"): (2, "sem referência", "validado", None),
        # 2018: o tamanho difere no Pará e o total difere no Brasil. 2019, aberto: só até fevereiro.
        ("para", 2019, "Parauapebas"): (1, "sem referência", "provisório", 2),
        ("brasil", 2019, "Parauapebas"): (2, "sem referência", "provisório", 2),
    }
    tamanhos = {
        (o.territorio_id, o.ano): o.valor for o in novas if o.indicador == cfem_posicao.INDICADOR_TAMANHO
    }
    assert tamanhos == {("15", 2017): 2, ("1", 2017): 3, ("15", 2019): 1, ("1", 2019): 2}
    relatorio = resultado.relatorio["cfem_posicao"]
    assert isinstance(relatorio, dict)
    assert relatorio["fora_da_publicacao"] == [
        "Pará 2018: 2 municípios no arquivo e 3 na tabela da ANM (modo trava, RN-VPU-07)"
    ]


def test_posicao_com_empate(tmp_path: Path) -> None:
    """RN-ENT-01: valores iguais têm a mesma posição, e a seguinte é pulada (1, 1, 3)."""
    linhas = [
        ("2020", "1", m, v, "FERRO") for m, v in ((PARAUAPEBAS, "5,00"), (AIMORES, "5,00"), (MARABA, "4,00"))
    ]
    lote = _converter(tmp_path, linhas, {"2020:1": 1})
    do_ano = {
        (p.territorio_id, p.municipio_id): (p.posicao, p.municipios) for p in lote.posicoes if p.mes == 12
    }
    assert do_ano == {
        ("15", PARAUAPEBAS[0]): (1, 2),
        ("15", MARABA[0]): (2, 2),
        ("1", PARAUAPEBAS[0]): (1, 3),
        ("1", MARABA[0]): (3, 3),
    }


PARAGOMINAS, BELEM = ("1505502", "PA"), ("1501402", "PA")
MEDIA_MINERADORES = "cfem_cota_municipal_media_maiores_mineradores_para"


def _dos_mineradores(pasta: Path, conferidos: dict[int, str]) -> tuple[list[Observacao], dict[str, object]]:
    """2012, 2017 e 2018 inteiros e 2019 aberto, até fevereiro: Paragominas só entra em 2018, e Belém não é da lista."""
    linhas = [
        (str(a), str(m), PARAUAPEBAS, "100,00", "FERRO") for a in (2012, 2017, 2018) for m in range(1, 13)
    ]
    linhas += [
        ("2012", "4", MARABA, "9,00", "COBRE"),
        ("2017", "5", MARABA, "80,00", "COBRE"),
        ("2017", "5", BELEM, "33,00", "AREIA"),
        ("2018", "5", MARABA, "30,00", "COBRE"),
        ("2018", "7", PARAGOMINAS, "10,00", "BAUXITA"),
        ("2019", "2", PARAGOMINAS, "20,00", "BAUXITA"),
        ("2019", "3", MARABA, "5,00", "COBRE"),  # março ainda não fechou
    ]
    registros = {f"{a}:{m}": 100 for a in (2012, 2017, 2018) for m in range(1, 13)}
    lote = _converter(pasta, linhas, registros | {"2019:1": 100, "2019:2": 100, "2019:3": 10})
    referencias = [
        ReferenciaEstadual.model_validate(_referencia(valor) | {"uf": "PA", "ano": ano})
        for ano, valor in conferidos.items()
    ]
    resultado = acrescentar(Resultado(True, lote.observacoes, (), {}), lote, [], [], referencias)
    relatorio = resultado.relatorio["cfem_medias"]
    assert isinstance(relatorio, dict)
    return [o for o in resultado.observacoes if o.indicador in INDICADORES], relatorio


def test_mineradores_do_para_estao_num_lugar_so() -> None:
    """RN-TER-09: 10 na lista, 8 na média do Pará; RN-MOD-18: os da RI na lista são os 4 mineradores dela."""
    assert len(MINERADORES_DO_PARA) == 10
    assert (
        len(MINERADORES_DO_PARA_SEM_FOCO) == 8 and not MUNICIPIOS_FOCO & MINERADORES_DO_PARA_SEM_FOCO.keys()
    )
    assert set(GRUPOS_DA_RI["mineradores_ri"]) == MINERADORES_DO_PARA.keys() & MUNICIPIOS.keys()
    assert set(GRUPOS_DA_RI["mineradores_ri"]) == {"1505536", "1502152", "1504208", "1502772"}


def test_media_dos_mineradores_do_para(tmp_path: Path) -> None:
    """RN-TER-09, RN-CFE-27, RN-CFE-25: soma da cota dos 8 ÷ os que têm registro ou os 8, sem o foco e desde 2013."""
    medias, _ = _dos_mineradores(tmp_path, {})
    obtido = {
        (o.ano, o.categoria): (o.valor, o.municipios_na_media)
        for o in medias
        if o.indicador == MEDIA_MINERADORES
    }
    assert obtido == {
        (2017, "com_registro"): (Decimal("52.00"), 1),  # 80 × 65%
        (2017, "todos"): (Decimal("6.50"), 8),
        (2018, "com_registro"): (Decimal("12.00"), 2),  # 40 × 60% ÷ 2
        (2018, "todos"): (Decimal("3.00"), 8),
        (2019, "com_registro"): (Decimal("12.00"), 1),
        (2019, "todos"): (Decimal("1.50"), 8),
    }
    grupo = [o for o in medias if o.grupo]
    assert {(o.nivel_territorial, o.grupo, o.territorio_id) for o in grupo} == {
        ("grupo", "maiores_mineradores_para", None)
    }
    assert {o.indicador for o in grupo} == {i for i in INDICADORES if "maiores_mineradores_para" in i}
    assert min(o.ano for o in grupo) == 2017  # 2012 é anterior ao início da série
    aberto = next(o for o in grupo if o.indicador == MEDIA_MINERADORES and o.ano == 2019)
    assert (aberto.estado_validacao, aberto.mes_referencia) == ("provisório", 2)
    assert aberto.aviso and "ao mês 2" in aberto.aviso and "1 dos 8 municípios da lista" in aberto.aviso


def test_media_dos_mineradores_de_varios_anos_e_ate_o_mes(tmp_path: Path) -> None:
    """RN-CFE-27, RN-CFE-26: cada município conta uma vez no período, e cada ano usa a sua lei; a simulação, 60%."""
    medias, _ = _dos_mineradores(tmp_path, {})
    valor = {(o.indicador, o.ano, o.mes, o.categoria): o.valor for o in medias}
    periodo = (2018, None, "com_registro.2017")
    assert valor[(f"{MEDIA_MINERADORES}_periodo", *periodo)] == Decimal("38.00")  # (52 + 24) ÷ 2
    simulada = "cfem_cota_municipal_regra_atual_media_maiores_mineradores_para_periodo"
    assert valor[(simulada, *periodo)] == Decimal("36.00")  # (48 + 24) ÷ 2
    acumulada = f"{MEDIA_MINERADORES}_acumulada"
    assert valor[(acumulada, 2018, 6, "com_registro")] == Decimal("18.00")  # só Marabá até junho
    assert valor[(acumulada, 2018, 12, "com_registro")] == Decimal("12.00")
    assert (acumulada, 2019, 3, "com_registro") not in valor


def test_conferencia_dos_mineradores_so_informa(tmp_path: Path) -> None:
    """RN-VPU-07: a soma dos 8 é comparada com a tabela da ANM por município; divergente sai marcado."""
    medias, relatorio = _dos_mineradores(tmp_path, {2017: "80.00", 2018: "50.00"})
    marcas = {o.ano: o.conferencia for o in medias if o.indicador == MEDIA_MINERADORES}
    assert marcas == {2017: "conferido", 2018: "divergente", 2019: "sem referência"}
    bases = relatorio["bases"]
    assert isinstance(bases, list)
    do_grupo = [b for b in bases if b["territorio_id"] == "maiores_mineradores_para"]
    assert {(b["modo"], b["municipios_no_total"]) for b in do_grupo} == {("informativa", 8)}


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
        (None, "104.17", 12),
        ("Pará", "8.68", 144),
        ("Brasil", "0.23", 5570),
    }
    assert any("denominador" in nota for nota in corpo["notas"])
