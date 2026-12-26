"""PIB municipal do SIDRA 5938: leitura, conferência interna e coleta (RN-FNT-02, RN-FNT-19, RN-VPU-04/07/12)."""

import csv
import gzip
import hashlib
import json
from dataclasses import replace
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any, cast
from zipfile import ZipFile

import polars as pl
import pytest
from fastapi.testclient import TestClient

from observatorio import coleta
from observatorio.api.main import app
from observatorio.fontes import pib_ibge
from observatorio.modelo.lote import LotePib
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.publicacao.extrair_pacote import extrair
from observatorio.publicacao.montagem import montar
from observatorio.publicacao.pacote import publicar
from observatorio.validacao import pib_ibge as validacao

FIXTURES = Path(__file__).parent / "fixtures" / "pib_ibge"
DADOS = (FIXTURES / "sidra-5938-recorte.json").read_bytes()
PERIODOS = (FIXTURES / "periodos-recorte.json").read_bytes()
BASE_IBGE = gzip.decompress((FIXTURES / "base-ibge-2010-2023-recorte.txt.gz").read_bytes())
LAYOUT_TESTE = b"layout de teste da edicao 2022-2023"
ANOS = list(range(2010, 2024))
VARIAVEIS_ESPERADAS = ["37", "543", "498", "513", "517", "6575", "525"]
INDICADORES_ESPERADOS = [
    "pib",
    "pib_impostos_liquidos",
    "vab_total",
    "vab_agropecuaria",
    "vab_industria",
    "vab_servicos",
    "vab_administracao_publica",
    "pib_per_capita",
    "participacao_pib_para",
    "participacao_pib_brasil",
    "atividade_principal_vab",
]
PARAUAPEBAS = "1505536"


def _fechamento() -> bytes:
    """Linhas fictícias com o resto do Pará e do Brasil em cada ano (o recorte só tem os 12), uma com PIB negativo."""
    (pib,) = [v for v in json.loads(DADOS) if v["id"] == "37"]
    totais = {s["localidade"]["id"]: s["serie"] for s in pib["resultados"][0]["series"][-2:]}
    linhas = BASE_IBGE.splitlines()
    saida = b""
    for ano in ANOS:
        do_ano = [linha for linha in linhas if linha[:4] == b"%d" % ano]
        ri = sum(Decimal(linha[934:952].decode().strip()) for linha in do_ano)
        para, brasil = (Decimal(totais[c][str(ano)]) for c in ("15", "1"))
        for uf, resto in ((b"15", para - ri), (b"33", brasil - para + 9), (b"24", Decimal(-9))):
            linha = do_ano[0]
            linha = linha[:20] + uf + linha[22:46] + uf + b"99999" + linha[53:]
            saida += linha[:934] + f"{resto:18.3f}".encode() + linha[952:] + b"\r\n"
    return saida


def zip_base(corpo: bytes = BASE_IBGE, layout: bytes = LAYOUT_TESTE) -> bytes:
    corpo += FECHAMENTO
    saida = BytesIO()
    with ZipFile(saida, "w") as arquivo:
        arquivo.writestr(pib_ibge.LAYOUT_BASE_PER_CAPITA, layout)
        arquivo.writestr("PIB dos Municípios - base de dados 2010-2023.txt", corpo)
    return saida.getvalue()


FECHAMENTO = _fechamento()
BASE_ZIP = zip_base()


@pytest.fixture(autouse=True)
def validar_layout_de_teste(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pib_ibge, "LAYOUT_BASE_SHA256", hashlib.sha256(LAYOUT_TESTE).hexdigest())


def busca(dados: bytes = DADOS, periodos: bytes = PERIODOS, base: bytes = BASE_ZIP) -> pib_ibge.Buscar:
    respostas = {
        pib_ibge.URL_PERIODOS: periodos,
        pib_ibge.URL_BASE_PER_CAPITA: base,
        pib_ibge.url_dados(sorted(pib_ibge.ler_periodos(periodos))): dados,
    }
    return respostas.__getitem__


buscar_falso = busca()


def alterar(funcao: Any) -> bytes:
    dados = json.loads(DADOS)
    funcao(dados)
    return json.dumps(dados).encode()


def lote(tmp_path: Path) -> LotePib:
    return pib_ibge.coletar(tmp_path / "bruto", buscar_falso)


def test_variaveis_e_unidade_esperadas() -> None:
    """RN-VPU-04: as sete variáveis, os indicadores do manifesto e a unidade em mil reais."""
    assert list(pib_ibge.VARIAVEIS) == VARIAVEIS_ESPERADAS
    assert list(pib_ibge.INDICADORES) == INDICADORES_ESPERADOS
    assert pib_ibge.UNIDADE_SIDRA == "Mil Reais" and pib_ibge.UNIDADE == "BRL mil nominal"
    nomes = {v["id"]: v["variavel"] for v in json.loads(DADOS)}
    assert nomes == {id_: nome for id_, (_, nome) in pib_ibge.VARIAVEIS.items()}


def test_periodos_desde_2010() -> None:
    """RN-TMP-16: só os anos a partir de 2010, com a data de modificação de cada um."""
    periodos = pib_ibge.ler_periodos(PERIODOS)
    assert sorted(periodos) == ANOS
    assert periodos[2022] == periodos[2023] == "19/12/2025"


def test_observacoes_lacunas_e_negativos(tmp_path: Path) -> None:
    """RN-MOD-10/12: `...` é lacuna, nunca zero; VAB negativo publicado como o IBGE publica (27/11/2026)."""
    observacoes = lote(tmp_path).observacoes
    assert len(observacoes) == 12 * len(ANOS) * 7 + 2 * len(ANOS)
    assert {o.unidade for o in observacoes} == {"BRL mil nominal"}
    assert all(o.mes is None for o in observacoes)
    assert {o.nivel_territorial for o in observacoes} == {"município", "estado", "pais"}
    pib_2023 = next(
        o for o in observacoes if o.indicador == "pib" and o.ano == 2023 and o.municipio_id == "1501576"
    )
    assert (pib_2023.valor, pib_2023.natureza_valor) == (Decimal(336974), "informado")
    componentes_recentes = [o for o in observacoes if o.ano >= 2022 and o.indicador != "pib"]
    assert len(componentes_recentes) == 12 * 2 * 6
    assert all(o.valor is None and o.natureza_valor == "ausente" for o in componentes_recentes)
    negativos = sorted(
        (o.municipio_id, o.valor)
        for o in observacoes
        if o.ano == 2012 and o.valor is not None and o.valor < 0
    )
    assert negativos == [
        ("1501576", Decimal(-2890)),
        ("1501758", Decimal(-1252)),
        ("1507151", Decimal(-1750)),
        ("1507508", Decimal(-456)),
    ]


def test_proveniencia_do_bruto(tmp_path: Path) -> None:
    """RN-FON-13/14: as respostas e o ZIP da base guardados, com URL, SHA-256 e filtros."""
    lido = lote(tmp_path)
    indice = json.loads((lido.bruto / "indice.json").read_text(encoding="utf-8"))
    assert set(indice["arquivos"]) == {"periodos.json", "sidra-5938.json", pib_ibge.ARQUIVO_BASE_PER_CAPITA}
    assert indice["arquivos"]["sidra-5938.json"]["sha256"] == lido.sha256
    assert indice["filtros"]["anos"] == ANOS
    assert (lido.bruto / "sidra-5938.json").read_bytes() == DADOS
    assert indice["arquivos"][pib_ibge.ARQUIVO_BASE_PER_CAPITA] == {
        "url": pib_ibge.URL_BASE_PER_CAPITA,
        "sha256": hashlib.sha256(BASE_ZIP).hexdigest(),
    }
    assert (lido.bruto / pib_ibge.ARQUIVO_BASE_PER_CAPITA).read_bytes() == BASE_ZIP


def test_valores_oficiais_e_metodo_do_pib_per_capita(tmp_path: Path) -> None:
    """RN-VPU-04 e RN-MOD-13/17: cobertura, unidade, precisão e referências da população."""
    lido = lote(tmp_path)
    pontos = {(o.municipio_id, o.ano): o for o in lido.pib_per_capita}
    assert len(pontos) == 168
    assert {o.unidade for o in pontos.values()} == {"BRL nominal por habitante"}
    assert {o.edicao_fonte for o in pontos.values()} == {"2022–2023"}
    assert pontos[PARAUAPEBAS, 2023].valor == Decimal("98646.44")
    assert pontos["1502152", 2023].valor == Decimal("215643.17")
    assert pontos[PARAUAPEBAS, 2010].aviso == "População dos primeiros resultados do Censo Demográfico 2010."
    assert "julho de 2012" in (pontos[PARAUAPEBAS, 2012].aviso or "")
    assert "primeira apuração" in (pontos[PARAUAPEBAS, 2022].aviso or "")
    assert "referência censitária de 2022" in (pontos[PARAUAPEBAS, 2023].aviso or "")
    assert set(pontos) | {(c, a) for c in ("15", "1") for a in ANOS} == set(lido.pib_base_ibge)
    assert lido.pib_base_ibge[PARAUAPEBAS, 2023] == Decimal("26421066.668")


def test_contrato_base_ibge() -> None:
    """RN-VPU-04: layout, escala, cobertura e unicidade são obrigatórios."""
    linhas = BASE_IBGE.splitlines(keepends=True)
    linha = linhas[0]
    with pytest.raises(ValueError, match="layout ou unidade"):
        pib_ibge.ler_base(zip_base(layout=b"layout diferente"), "agora")
    with pytest.raises(ValueError, match="faltam 1 pares"):
        pib_ibge.ler_base(zip_base(b"".join(linhas[1:])), "agora")
    with pytest.raises(ValueError, match="repetidos"):
        pib_ibge.ler_base(zip_base(BASE_IBGE + linha), "agora")
    com_escala_invalida = linha[:953] + b"           123.456" + linha[971:]
    with pytest.raises(ValueError, match="valor ou escala"):
        pib_ibge.ler_base(zip_base(com_escala_invalida + b"".join(linhas[1:])), "agora")
    with pytest.raises(ValueError, match="ZIP oficial ilegível"):
        pib_ibge.ler_base(b"zip quebrado", "agora")


def test_unidade_alterada_falha() -> None:
    """RN-VPU-04: unidade diferente de mil reais falha de forma explícita."""
    corpo = alterar(lambda d: d[0].update(unidade="Reais"))
    with pytest.raises(ValueError, match="unidade inesperada"):
        pib_ibge.converter(corpo, ANOS, "agora", "x")


def test_variavel_ausente_falha() -> None:
    """RN-VPU-04: resposta sem uma das sete variáveis."""
    with pytest.raises(ValueError, match="diferentes das esperadas"):
        pib_ibge.converter(alterar(lambda d: d.pop()), ANOS, "agora", "x")


def test_resultado_malformado_falha_de_forma_explicita() -> None:
    """RN-VPU-04: formato inesperado do SIDRA reprova o lote com erro de domínio."""
    corpo = alterar(lambda d: d[0].update(resultados=[None]))
    with pytest.raises(ValueError, match="resultados inesperados"):
        pib_ibge.converter(corpo, ANOS, "agora", "x")


def test_municipio_faltando_ou_trocado_falha() -> None:
    """RN-FNT-19: falta de município ou nome que não confere bloqueia o lote."""
    with pytest.raises(ValueError, match="sem as localidades"):
        pib_ibge.converter(alterar(lambda d: d[0]["resultados"][0]["series"].pop()), ANOS, "agora", "x")

    def trocar_nome(d: list[dict[str, Any]]) -> None:
        d[0]["resultados"][0]["series"][0]["localidade"]["nome"] = "Marabá (PA)"

    with pytest.raises(ValueError, match="RN-TER-07"):
        pib_ibge.converter(alterar(trocar_nome), ANOS, "agora", "x")


def test_nome_sem_acento_confere() -> None:
    """RN-TER-07: o nome é conferido sem acento e sem diferença de caixa."""

    def sem_acento(d: list[dict[str, Any]]) -> None:
        for variavel in d:
            for serie in variavel["resultados"][0]["series"]:
                serie["localidade"]["nome"] = serie["localidade"]["nome"].upper().replace("Ã", "A")

    assert len(pib_ibge.converter(alterar(sem_acento), ANOS, "agora", "x")) == 12 * len(ANOS) * 7 + 28


def test_valor_nao_numerico_falha() -> None:
    """RN-VPU-04: texto que não é número nem sinal do SIDRA."""
    corpo = alterar(lambda d: d[0]["resultados"][0]["series"][0]["serie"].update({"2012": "1.234,5"}))
    with pytest.raises(ValueError, match="valor inesperado"):
        pib_ibge.converter(corpo, ANOS, "agora", "x")


def test_validacao_identidades_e_lacunas(tmp_path: Path) -> None:
    """Exceção de RN-VPU-07/12: identidades dentro do arredondamento; anos sem componentes publicados como lacuna."""
    resultado = validacao.validar(lote(tmp_path))
    assert resultado.aprovado
    # SIDRA dos 12 + Pará e Brasil + per capita + participações + três atividades até 2021 e a ausência depois.
    assert len(resultado.observacoes) == 12 * len(ANOS) * 7 + 28 + 168 + 28 + 12 * (12 * 3 + 2)
    assert {o.estado_validacao for o in resultado.observacoes} == {"validado"}
    relatorio = resultado.relatorio
    assert relatorio["referencia_externa"] is None
    assert relatorio["conferencia"] == {
        "municipio_ano_com_identidades_fechadas": 144,
        "municipio_ano_sem_todos_os_componentes": 24,
        "municipio_ano_excluidos": 0,
    }
    assert "vab_industria:1501576:2012" in cast(list[str], relatorio["negativos"])
    base = cast(dict[str, object], relatorio["base_per_capita"])
    assert base["pares_comparados"] == 14 * len(ANOS)
    assert base["divergencias"] == []


def _com_valor(tmp_path: Path, indicador: str, ano: int, delta: int) -> LotePib:
    original = lote(tmp_path)
    observacoes = tuple(
        o.model_copy(update={"valor": Decimal(str(o.valor)) + delta})
        if (o.indicador, o.municipio_id, o.ano) == (indicador, PARAUAPEBAS, ano)
        else o
        for o in original.observacoes
    )
    return replace(original, observacoes=observacoes)


def test_identidade_fora_da_tolerancia_exclui_municipio_e_ano(tmp_path: Path) -> None:
    """RN-FNT-02 (tolerância): 3 mil reais a mais num setor tira as sete observações do município e ano."""
    resultado = validacao.validar(_com_valor(tmp_path, "vab_industria", 2012, 3))
    assert resultado.aprovado
    excluidos = cast(list[dict[str, Any]], resultado.relatorio["excluidos"])
    assert [(e["municipio_id"], e["ano"]) for e in excluidos] == [(PARAUAPEBAS, 2012)]
    assert "soma dos setores" in str(excluidos[0]["motivo"])
    assert [
        o.indicador for o in resultado.observacoes if o.municipio_id == PARAUAPEBAS and o.ano == 2012
    ] == ["pib_per_capita", *["atividade_principal_vab"] * 3]


def test_pib_fora_da_tolerancia_exclui(tmp_path: Path) -> None:
    """RN-FNT-02 (tolerância): 3 mil reais a mais no PIB passam do limite de 1 em VAB + impostos = PIB."""
    resultado = validacao.validar(_com_valor(tmp_path, "pib", 2012, 3))
    excluidos = cast(list[dict[str, Any]], resultado.relatorio["excluidos"])
    assert "difere do PIB" in str(excluidos[0]["motivo"])


def test_arredondamento_dentro_da_tolerancia_passa(tmp_path: Path) -> None:
    """RN-FNT-02 (tolerância): deslocar um setor em 1 mil reais ainda fica dentro do arredondamento."""
    resultado = validacao.validar(_com_valor(tmp_path, "vab_agropecuaria", 2012, 1))
    assert resultado.relatorio["excluidos"] == []


def test_pib_base_com_arredondamento_e_divergencia(tmp_path: Path) -> None:
    """RN-FNT-02: diferença de meio milhar aceita; um real a mais reprova a edição em comum."""
    original = lote(tmp_path)
    chave = (PARAUAPEBAS, 2023)
    pib_sidra = Decimal(26421067)
    no_limite = replace(
        original, pib_base_ibge=original.pib_base_ibge | {chave: pib_sidra - Decimal("0.500")}
    )
    assert validacao.validar(no_limite).aprovado
    divergente = replace(
        original, pib_base_ibge=original.pib_base_ibge | {chave: pib_sidra - Decimal("0.501")}
    )
    resultado = validacao.validar(divergente)
    assert not resultado.aprovado
    assert any("divergem em 1 de 196 pares" in erro for erro in resultado.erros)


def test_revisao_posterior_exige_base_homologada_e_cobertura_integral(tmp_path: Path) -> None:
    """RN-VPU-03/06: divergência posterior só passa com o mesmo ZIP homologado e cobertura completa."""
    original = lote(tmp_path)
    anterior = validacao.validar(original)
    assert anterior.aprovado
    revisado = _com_valor(tmp_path, "pib", 2023, 2)
    novo_ano = tuple(o.model_copy(update={"ano": 2024}) for o in revisado.observacoes if o.ano == 2023)
    posterior = replace(
        revisado,
        periodos=revisado.periodos | {"2024": "19/12/2026"},
        observacoes=revisado.observacoes + novo_ano,
    )
    assert not validacao.validar(posterior).aprovado
    assert validacao.validar(posterior, anterior.relatorio).aprovado
    assert not validacao.validar(replace(posterior, sha256_per_capita="outro"), anterior.relatorio).aprovado
    sem_2010 = replace(posterior, observacoes=tuple(o for o in posterior.observacoes if o.ano != 2010))
    resultado = validacao.validar(sem_2010, anterior.relatorio)
    assert not resultado.aprovado
    assert any("faltam 14 pares no SIDRA" in erro for erro in resultado.erros)


def configurar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> Path:
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    return tmp_path / "publicado"


def test_coleta_publica_e_so_se_mudou(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-01/03 e RN-TMP-02: mudança apenas no ZIP aciona nova publicação."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    primeiro = coleta.executar_pib(buscar=buscar_falso)
    assert primeiro["situacao"] == "aprovado"
    pacote = json.loads((publicado / "pacote.json").read_text(encoding="utf-8"))
    assert set(pacote["indicadores"]) == set(INDICADORES_ESPERADOS)
    tabela = pl.read_parquet(publicado / "versoes" / pacote["versao"] / "pib.parquet")
    assert tabela.schema["valor"] == pl.Decimal(38, 2) and tabela.height == 14 * len(ANOS)
    segundo = coleta.executar_pib(somente_se_mudou=True, buscar=buscar_falso)
    assert segundo["situacao"] == "sem_mudanca"
    assert json.loads((publicado / "pacote.json").read_text(encoding="utf-8"))["versao"] == pacote["versao"]
    revisado = BASE_IBGE.replace(b"98646.44", b"98646.45", 1)
    terceiro = coleta.executar_pib(somente_se_mudou=True, buscar=busca(base=zip_base(revisado)))
    assert terceiro["situacao"] == "aprovado"
    relatorio = json.loads(Path(str(terceiro["relatorio"])).read_text(encoding="utf-8"))
    assert relatorio["anos_alterados"] == ["pib_per_capita:2023"]


def test_revisao_prevalece_e_vai_para_o_relatorio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """Decisão de 27/11/2026: a edição nova prevalece; os anos alterados ficam no relatório."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    coleta.executar_pib(buscar=buscar_falso)

    def revisar(d: list[dict[str, Any]]) -> None:
        for variavel in d:
            for serie in variavel["resultados"][0]["series"]:
                serie["serie"]["2024"] = serie["serie"]["2023"]
        for serie in d[0]["resultados"][0]["series"]:
            if serie["localidade"]["id"] == "1501576":
                serie["serie"]["2023"] = "336975"

    periodos = json.loads(PERIODOS)
    periodos.append({"id": "2024", "modificacao": "19/12/2026"})
    resumo = coleta.executar_pib(
        somente_se_mudou=True, buscar=busca(alterar(revisar), json.dumps(periodos).encode())
    )
    assert resumo["situacao"] == "aprovado"
    relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    assert relatorio["anos_alterados"] == ["pib:2023"]  # a participação não muda em duas casas
    assert relatorio["base_per_capita"]["edicao_sidra_posterior"]
    assert len(relatorio["base_per_capita"]["divergencias"]) == 1
    pacote = json.loads((publicado / "pacote.json").read_text(encoding="utf-8"))
    versao = publicado / "versoes" / pacote["versao"]
    assert pl.read_parquet(versao / "pib_per_capita.parquet").height == 168
    assert pl.read_parquet(versao / "pib.parquet")["ano"].max() == 2024


def test_layout_alterado_preserva_o_pacote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-03: lote reprovado não troca o pacote publicado."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    coleta.executar_pib(buscar=buscar_falso)
    antes = (publicado / "pacote.json").read_bytes()
    quebrado = alterar(lambda d: d[0].update(unidade="Reais"))
    resumo = coleta.executar_pib(buscar=busca(quebrado))
    assert resumo["situacao"] == "reprovado"
    assert (publicado / "pacote.json").read_bytes() == antes


def test_parcial_anterior_sem_per_capita(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-TMP-02, RN-ENT-03/05: serve o pacote antigo até a migração sem revisões no SIDRA."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    atual = validacao.validar(lote(tmp_path))
    relatorio = atual.relatorio.copy()
    del relatorio["arquivo_per_capita_sha256"]
    del cast(dict[str, object], relatorio["resumo_anos"])["pib_per_capita"]
    anterior = replace(
        atual,
        observacoes=tuple(o for o in atual.observacoes if o.indicador != "pib_per_capita"),
        relatorio=relatorio,
    )
    definicoes = json.loads(manifesto.read_text(encoding="utf-8"))
    del definicoes["pib_per_capita"]
    manifesto_anterior = tmp_path / "indicadores-anteriores.json"
    manifesto_anterior.write_text(json.dumps(definicoes), encoding="utf-8")
    publicar(anterior, publicado, manifesto_anterior, qualidade="qualidade-pib.json")

    cliente = TestClient(app)
    rota = "/api/v1/dimensoes/economica"
    completa = cliente.get(rota)
    assert completa.status_code == 200
    assert any(ponto["indicador"] == "pib" for ponto in completa.json()["dados"])
    assert cliente.get(f"{rota}.csv", params={"indicador": "pib"}).status_code == 200

    filtros = {"indicador": "pib_per_capita"}
    per_capita = cliente.get(rota, params=filtros)
    assert per_capita.status_code == 200
    resposta = per_capita.json()
    assert resposta["dados"] == []
    (status,) = resposta["status"]
    assert status["situacao"] == "sem_dado_validado"
    assert status["motivo"]
    assert any("PIB per capita" in lacuna for lacuna in resposta["lacunas"])

    csv_resposta = cliente.get(f"{rota}.csv", params=filtros)
    assert csv_resposta.status_code == 200
    csv_vazio = csv.DictReader(StringIO(csv_resposta.text.removeprefix("\ufeff")), delimiter=";")
    assert csv_vazio.fieldnames and "indicador" in csv_vazio.fieldnames
    assert list(csv_vazio) == []

    resumo = coleta.executar_pib(somente_se_mudou=True, buscar=buscar_falso)
    assert resumo["situacao"] == "aprovado"
    novo = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    assert novo["anos_alterados"] == []


def test_api_e_csv_per_capita(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> None:
    """RN-ENT-03/05 e RN-MOD-13/17: consulta e CSV entregam o valor e o método por ponto."""
    configurar(tmp_path, monkeypatch, manifesto)
    assert coleta.executar_pib(buscar=buscar_falso)["situacao"] == "aprovado"
    cliente = TestClient(app)
    rota = "/api/v1/dimensoes/economica"
    filtros = {
        "indicador": "pib_per_capita",
        "municipio_id": PARAUAPEBAS,
        "ano_inicio": 2023,
        "ano_fim": 2023,
    }
    resposta = cliente.get(rota, params=filtros)
    assert resposta.status_code == 200
    (ponto,) = resposta.json()["dados"]
    assert ponto["valor"] == "98646.44"
    assert ponto["edicao_fonte"] == "2022–2023"
    assert "referência censitária de 2022" in ponto["aviso"]
    csv_resposta = cliente.get(f"{rota}.csv", params=filtros)
    assert csv_resposta.status_code == 200
    (linha,) = csv.DictReader(StringIO(csv_resposta.text.removeprefix("\ufeff")), delimiter=";")
    assert all(linha[campo] == ponto[campo] for campo in ("valor", "unidade", "edicao_fonte", "aviso"))
    assert "numerador" in linha["metodo"]


def _de(observacoes: tuple[Observacao, ...], indicador: str) -> list[Observacao]:
    return [o for o in observacoes if o.indicador == indicador]


def test_pib_do_para_e_do_brasil(tmp_path: Path) -> None:
    """RN-FNT-02, RN-MOD-03: totais oficiais nos níveis estado e país, com os valores do registro de 09/12/2026."""
    pontos = [o for o in _de(lote(tmp_path).observacoes, "pib") if o.territorio_id]
    assert len(pontos) == 2 * len(ANOS)
    assert all(o.municipio_id is None and o.municipio_nome is None for o in pontos)
    de_2023 = {
        (o.nivel_territorial, o.territorio_id, o.territorio_nome): o.valor for o in pontos if o.ano == 2023
    }
    assert de_2023 == {
        ("estado", "15", "Pará"): Decimal(254546511),
        ("pais", "1", "Brasil"): Decimal(10943345439),
    }


def test_territorio_que_falta_ou_nao_pedido_falha() -> None:
    """RN-FNT-19: sem o Brasil, ou com outro estado no lugar do Pará, o lote é recusado."""
    with pytest.raises(ValueError, match="sem as localidades"):
        pib_ibge.converter(alterar(lambda d: d[0]["resultados"][0]["series"].pop()), ANOS, "agora", "x")

    def outro_estado(d: list[dict[str, Any]]) -> None:
        d[0]["resultados"][0]["series"][-2]["localidade"].update(id="13", nome="Amazonas")

    with pytest.raises(ValueError, match="localidade 13 não pedida"):
        pib_ibge.converter(alterar(outro_estado), ANOS, "agora", "x")


def test_participacao_e_soma_sobre_soma(tmp_path: Path) -> None:
    """RN-IND-09, RN-MOD-18: soma dos 12 ÷ PIB da base do mesmo ano, em %, no nível RI."""
    resultado = validacao.validar(lote(tmp_path))
    para = {o.ano: o for o in _de(resultado.observacoes, "participacao_pib_para")}
    brasil = {o.ano: o for o in _de(resultado.observacoes, "participacao_pib_brasil")}
    assert sorted(para) == sorted(brasil) == ANOS
    assert {(o.nivel_territorial, o.unidade, o.municipio_id, o.territorio_id) for o in para.values()} == {
        ("RI", "%", None, None)
    }
    # Contas feitas à parte, sobre a base TXT inteira do IBGE (26/12/2026).
    assert (para[2010].valor, para[2021].valor, para[2023].valor) == (
        Decimal("25.96"),
        Decimal("39.75"),
        Decimal("22.39"),
    )
    assert (brasil[2010].valor, brasil[2021].valor, brasil[2023].valor) == (
        Decimal("0.55"),
        Decimal("1.16"),
        Decimal("0.52"),
    )


def test_participacao_ausente_sem_um_municipio(tmp_path: Path) -> None:
    """RN-TER-02: município fora da publicação no ano deixa a participação ausente, com o motivo; nunca parcial."""
    resultado = validacao.validar(_com_valor(tmp_path, "vab_industria", 2012, 3))
    for indicador in pib_ibge.PARTICIPACOES:
        pontos = {o.ano: o for o in _de(resultado.observacoes, indicador)}
        assert (pontos[2012].valor, pontos[2012].natureza_valor) == (None, "ausente")
        assert pontos[2012].aviso == "Sem o PIB publicado de: Parauapebas."
        assert pontos[2011].natureza_valor == "informado" and pontos[2011].aviso is None


def test_total_do_para_diferente_da_soma_dos_municipios_reprova(tmp_path: Path) -> None:
    """RN-FNT-02: o denominador é conferido com a soma da base TXT, na tolerância do arredondamento."""
    original = lote(tmp_path)
    observacoes = tuple(
        o.model_copy(update={"valor": Decimal(str(o.valor)) + 1})
        if (o.territorio_id, o.ano) == ("15", 2020)
        else o
        for o in original.observacoes
    )
    resultado = validacao.validar(replace(original, observacoes=observacoes))
    assert not resultado.aprovado
    (divergencia,) = cast(dict[str, Any], resultado.relatorio["base_per_capita"])["divergencias"]
    assert (divergencia["territorio_id"], divergencia["ano"]) == ("15", 2020)


def test_atividades_de_maior_valor_adicionado(tmp_path: Path) -> None:
    """RN-FNT-02: posição em `valor`, nome em `categoria_nome`; 2022 e 2023 ausentes (RN-MOD-10, RN-MOD-15)."""
    pontos = _de(validacao.validar(lote(tmp_path)).observacoes, "atividade_principal_vab")
    assert len(pontos) == 12 * (12 * 3 + 2)
    assert [
        (o.valor, o.categoria_nome) for o in pontos if (o.municipio_id, o.ano) == (PARAUAPEBAS, 2021)
    ] == [
        (1, "Indústrias extrativas"),
        (2, "Demais serviços"),
        (3, "Administração, defesa, educação e saúde públicas e seguridade social"),
    ]
    canaa = [o for o in pontos if (o.municipio_id, o.ano) == ("1502152", 2021)]
    assert [o.categoria for o in canaa] == ["industrias_extrativas", "demais_servicos", "construcao"]
    recentes = [o for o in pontos if o.ano >= 2022]
    assert len(recentes) == 24
    assert all((o.valor, o.natureza_valor, o.categoria) == (None, "ausente", None) for o in recentes)


def test_atividade_desconhecida_ou_incompleta(tmp_path: Path) -> None:
    """RN-VPU-04: nome fora do layout reprova; posição vazia ou repetida tira só o município e ano."""
    linhas = BASE_IBGE.splitlines(keepends=True)
    linha = linhas[0]
    assert linha[972:1066].strip() and linha[:4] < b"2022"
    with pytest.raises(ValueError, match="atividade fora do layout"):
        pib_ibge.ler_base(
            zip_base(linha[:972] + b"Garimpo".ljust(94) + linha[1066:] + b"".join(linhas[1:])), "agora"
        )
    for terceira in (b" " * 94, linha[972:1066]):
        corpo = linha[:1162] + terceira + linha[1256:] + b"".join(linhas[1:])
        resultado = validacao.validar(pib_ibge.coletar(tmp_path / "bruto", busca(base=zip_base(corpo))))
        assert resultado.aprovado
        (excluido,) = cast(list[dict[str, Any]], resultado.relatorio["atividades_excluidas"])
        assert (excluido["municipio_id"], excluido["ano"]) == (linha[46:53].decode(), int(linha[:4]))
        assert len(_de(resultado.observacoes, "atividade_principal_vab")) == 12 * 38 - 3


def _parcial_de_producao(pasta: Path) -> DescricaoPacote:
    """O parcial `fonte-pib-2026-12-08-0130`, em produção quando o indicador mudou de nome."""
    pasta.mkdir(parents=True, exist_ok=True)
    extrair(FIXTURES / "fonte-pib-2026-12-08-0130.tar.gz", pasta)
    return DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes())


def test_primeira_coleta_sobre_o_parcial_de_producao(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-FNT-02, RN-VPU-02, RN-TMP-02: sai `pib_municipal`, entra `pib`, uma vez; depois, `sem_mudanca`."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    assert "pib_municipal" in _parcial_de_producao(publicado).indicadores
    resumo = coleta.executar_pib(somente_se_mudou=True, buscar=buscar_falso)
    relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    assert resumo["situacao"] == "aprovado", relatorio
    assert relatorio["anos_alterados"] == []  # os valores municipais são os mesmos com o nome novo
    novo = DescricaoPacote.model_validate_json((publicado / "pacote.json").read_bytes())
    assert set(novo.indicadores) == set(INDICADORES_ESPERADOS)
    assert not any("pib_municipal" in nome for nome in novo.arquivos)
    controle = json.loads((publicado / "versoes" / novo.versao / "consumo_assistente.json").read_bytes())
    assert "pib" in controle and "pib_municipal" not in controle
    assert coleta.executar_pib(somente_se_mudou=True, buscar=buscar_falso)["situacao"] == "sem_mudanca"


def test_troca_de_nome_nao_desliga_a_protecao_da_serie(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-02/03: município e ano que estava em `pib_municipal` não pode sumir de `pib`."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    _parcial_de_producao(publicado)
    antes = (publicado / "pacote.json").read_bytes()
    resultado = validacao.validar(_com_valor(tmp_path, "vab_industria", 2012, 3))
    assert resultado.aprovado
    with pytest.raises(ValueError, match="Série homologada de pib encolheu"):
        publicar(resultado, publicado, manifesto, qualidade="qualidade-pib.json")
    assert (publicado / "pacote.json").read_bytes() == antes


def test_mesmos_brutos_com_tratamento_novo_publicam_uma_vez(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-TMP-02: brutos iguais e versão do tratamento diferente publicam de novo; depois, `sem_mudanca`."""
    configurar(tmp_path, monkeypatch, manifesto)
    with monkeypatch.context() as antes:
        antes.setattr(validacao, "VERSAO_TRATAMENTO", "1.0.0")
        assert coleta.executar_pib(buscar=buscar_falso)["situacao"] == "aprovado"
    assert coleta.executar_pib(somente_se_mudou=True, buscar=buscar_falso)["situacao"] == "aprovado"
    assert coleta.executar_pib(somente_se_mudou=True, buscar=buscar_falso)["situacao"] == "sem_mudanca"


def test_montagem_le_o_parcial_antigo_com_o_nome_novo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-03: enquanto o PIB não é coletado de novo, a montagem de outra fonte não falha e serve `pib`."""
    _parcial_de_producao(tmp_path / "parcial")
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    montar([tmp_path / "parcial"], publicado, manifesto)
    montado = DescricaoPacote.model_validate_json((publicado / "pacote.json").read_bytes())
    assert "pib" in montado.indicadores and "pib_municipal" not in montado.indicadores
    dados = TestClient(app).get("/api/v1/dimensoes/economica?indicador=pib").json()["dados"]
    assert len(dados) == 168


def test_atividade_revista_pelo_ibge_nao_trava_a_publicacao(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-02: a edição nova pode trocar a atividade de um ano; o município e ano não pode sumir."""
    publicado = configurar(tmp_path, monkeypatch, manifesto)
    assert coleta.executar_pib(buscar=buscar_falso)["situacao"] == "aprovado"
    linhas = BASE_IBGE.splitlines(keepends=True)
    linha = linhas[0]
    revista = linha[:972] + "Construção".encode("latin-1").ljust(94) + linha[1066:]
    resumo = coleta.executar_pib(buscar=busca(base=zip_base(revista + b"".join(linhas[1:]))))
    relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    assert resumo["situacao"] == "aprovado", relatorio
    assert relatorio["anos_alterados"] == [f"atividade_principal_vab:{linha[:4].decode()}"]

    antes = (publicado / "pacote.json").read_bytes()
    incompleta = linha[:1162] + b" " * 94 + linha[1256:]
    resumo = coleta.executar_pib(buscar=busca(base=zip_base(incompleta + b"".join(linhas[1:]))))
    assert resumo["situacao"] == "reprovado"
    assert (publicado / "pacote.json").read_bytes() == antes


def test_api_e_csv_dos_indicadores_novos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-ENT-03/05: níveis, categoria e unidade chegam à API e ao CSV."""
    configurar(tmp_path, monkeypatch, manifesto)
    coleta.executar_pib(buscar=buscar_falso)
    cliente = TestClient(app)
    rota = "/api/v1/dimensoes/economica"
    pib = cliente.get(f"{rota}?indicador=pib&ano_inicio=2023").json()
    assert len(pib["dados"]) == 14 and any("filtre pelo nível" in nota for nota in pib["notas"])
    assert {o["territorio_nome"] for o in pib["dados"]} == {None, "Pará", "Brasil"}
    assert len(cliente.get(f"{rota}?indicador=pib&municipio_id={PARAUAPEBAS}").json()["dados"]) == len(ANOS)
    (ponto,) = cliente.get(f"{rota}?indicador=participacao_pib_para&ano_inicio=2023").json()["dados"]
    assert (ponto["valor"], ponto["unidade"], ponto["nivel_territorial"]) == ("22.39", "%", "RI")
    texto = cliente.get(
        f"{rota}.csv?indicador=atividade_principal_vab&categoria=industrias_extrativas&ano_inicio=2021"
    ).text
    linhas = list(csv.DictReader(StringIO(texto.removeprefix("\ufeff")), delimiter=";"))
    assert linhas and {x["categoria_nome"] for x in linhas} == {"Indústrias extrativas"}
