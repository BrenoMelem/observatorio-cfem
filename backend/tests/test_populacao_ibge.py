"""População do IBGE: leitura, conferência por trava, publicação e API (RN-FNT-01, RN-FNT-19, RN-IND-12, RN-VPU-07)."""

import gzip
import hashlib
import io
import json
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import polars as pl
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook
from test_publicacao_cfem import lote_aprovado

from observatorio import coleta, referencias_populacao
from observatorio.api.main import app
from observatorio.fontes import pib_ibge, populacao_ibge, tabela_populacao
from observatorio.fontes.tabela_populacao import ler_censo, ler_municipios, somar_municipios
from observatorio.modelo.lote import LotePopulacao
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.modelo.referencia_populacao import ReferenciaPopulacao
from observatorio.publicacao.montagem import _populacao_divergente, montar
from observatorio.publicacao.pacote import publicar
from observatorio.validacao import populacao_ibge as validacao

FIXTURES = Path(__file__).parent / "fixtures"
PASTA = FIXTURES / "populacao_ibge"
DADOS = (PASTA / "sidra-6579.json").read_bytes()
PERIODOS = (PASTA / "periodos.json").read_bytes()
BRASIL = (PASTA / "sidra-6579-brasil.json").read_bytes()
RELACAO_BRASIL = (PASTA / "POP_TCU_2023_Brasil_e_UFs_POP2022_Malha2023.xls").read_bytes()
RELACAO = (PASTA / "POP_TCU_2023_Municipios_POP2022_Malha2023.xls").read_bytes()
CENSO = (PASTA / "censo-2022-1a-apuracao-pa.zip").read_bytes()
CENSO_PARA = ZipFile(io.BytesIO(CENSO)).read("tabela_2_1_PA.xlsx")
ANOS = [*range(2001, 2007), 2008, 2009, *range(2011, 2022), 2024, 2025, 2026]
PARAUAPEBAS, CANAA, ELDORADO, MARABA = "1505536", "1502152", "1502954", "1504208"
SAO_JOAO = "1507508"
BRASIL_FORA = {2004, 2008, 2009, 2012}
"""Anos em que o total do SIDRA difere da soma dos municípios da tabela oficial."""


def busca(**trocas: bytes) -> pib_ibge.Buscar:
    respostas = {
        populacao_ibge.URL_PERIODOS: trocas.get("periodos", PERIODOS),
        populacao_ibge.URL_DADOS: trocas.get("dados", DADOS),
        populacao_ibge.URL_CENSO: trocas.get("censo", CENSO),
        populacao_ibge.URL_RELACAO: trocas.get("relacao", RELACAO),
        populacao_ibge.URL_BRASIL: trocas.get("brasil", BRASIL),
        populacao_ibge.URL_RELACAO_BRASIL: trocas.get("relacao_brasil", RELACAO_BRASIL),
    }
    return respostas.__getitem__


def alterar(funcao: Callable[[Any], object], corpo: bytes = DADOS) -> bytes:
    dados = json.loads(corpo)
    funcao(dados)
    return json.dumps(dados).encode()


def lote(tmp_path: Path, **trocas: bytes) -> LotePopulacao:
    return populacao_ibge.coletar(tmp_path / "bruto", busca(**trocas))


@pytest.fixture
def arquivo_referencias(request: pytest.FixtureRequest) -> Path:
    """A referência versionada de verdade (`data/`), capturada das tabelas do IBGE."""
    return request.config.rootpath.parent / "data" / "referencia-populacao-ibge.json"


@pytest.fixture
def referencias(arquivo_referencias: Path) -> ReferenciaPopulacao:
    return ReferenciaPopulacao.model_validate_json(arquivo_referencias.read_bytes())


def test_le_todos_os_anos_do_sidra(tmp_path: Path) -> None:
    """RN-FNT-01: todos os anos do agregado, sem preencher 2007, 2010, 2022 e 2023 (RN-MOD-10)."""
    lido = lote(tmp_path)
    pontos = {(o.municipio_id, o.ano): o.valor for o in lido.estimadas}
    assert len(pontos) == len(lido.estimadas) == 12 * 22
    assert sorted({ano for _, ano in pontos}) == ANOS
    assert (pontos[(PARAUAPEBAS, 2025)], pontos[(CANAA, 2025)]) == (Decimal(305771), Decimal(89524))
    assert {(o.unidade, o.indicador, o.estado_validacao) for o in lido.estimadas} == {
        ("pessoas", "populacao_estimada", "provisório")
    }
    indice = json.loads((tmp_path / "bruto" / "indice.json").read_text(encoding="utf-8"))
    assert indice["arquivos"]["sidra-6579.json"] == {
        "url": populacao_ibge.URL_DADOS,
        "sha256": hashlib.sha256(DADOS).hexdigest(),
    }


def test_denominadores_ficam_em_indicador_proprio(tmp_path: Path) -> None:
    """RN-IND-12, RN-MOD-13: 2022 é a 1ª apuração do Censo e 2023 a relação do TCU; a natureza vai no aviso."""
    pontos = {(o.municipio_id, o.ano): o for o in lote(tmp_path).censitarias}
    assert len(pontos) == 24
    assert {o.indicador for o in pontos.values()} == {"populacao_censitaria"}
    # Só estes três mudaram entre a primeira apuração (28/06/2023) e a segunda, que a relação usa.
    mudaram = {
        c: (pontos[(c, 2022)].valor, pontos[(c, 2023)].valor)
        for c, _ in pontos
        if pontos[(c, 2022)].valor != pontos[(c, 2023)].valor
    }
    assert mudaram == {
        MARABA: (Decimal(266536), Decimal(266533)),
        PARAUAPEBAS: (Decimal(266424), Decimal(267836)),
        SAO_JOAO: (Decimal(13465), Decimal(13664)),
    }
    assert "primeira apuração do Censo" in (pontos[(CANAA, 2022)].aviso or "")
    assert "TCU em 2023" in (pontos[(CANAA, 2023)].aviso or "")


@pytest.mark.parametrize(
    ("trocas", "erro"),
    [
        ({"dados": b"{"}, "ilegível"),
        ({"dados": b"[]"}, "uma variável"),
        ({"periodos": b"[]"}, "períodos"),
        ({"dados": alterar(lambda d: d[0].update(unidade="Mil pessoas"))}, "unidade"),
        ({"dados": alterar(lambda d: d[0]["resultados"][0]["series"].pop())}, "sem os municípios"),
        (
            {
                "dados": alterar(
                    lambda d: d[0]["resultados"][0]["series"][0]["localidade"].update(id="1500107")
                )
            },
            "não pedido",
        ),
        (
            {
                "dados": alterar(
                    lambda d: d[0]["resultados"][0]["series"][0]["localidade"].update(nome="Belém")
                )
            },
            "devolvido como",
        ),
        (
            {"dados": alterar(lambda d: d[0]["resultados"][0]["series"][0]["serie"].pop("2025"))},
            "anos diferentes",
        ),
        (
            {"dados": alterar(lambda d: d[0]["resultados"][0]["series"][0]["serie"].update({"2025": "0"}))},
            "valor inesperado",
        ),
        ({"relacao": b"nada"}, "ilegível"),
        ({"relacao": CENSO_PARA}, "tabelas de municípios"),
        ({"censo": b"PK\x03\x04"}, "ilegível"),
        ({"brasil": DADOS}, "não pedido"),
        ({"relacao_brasil": RELACAO}, "tabelas do Brasil"),
    ],
)
def test_layout_novo_falha(tmp_path: Path, trocas: dict[str, bytes], erro: str) -> None:
    """RN-VPU-04, RN-FNT-19: mudança de layout, de unidade ou de município é erro explícito com a fonte."""
    with pytest.raises(ValueError, match=f"População: .*{erro}"):
        lote(tmp_path, **trocas)


def test_tabelas_oficiais_de_cada_epoca() -> None:
    """RN-TER-07: código sem dígito até 2006, grafia antiga de Eldorado, xls em zip e xlsx."""
    antiga = (PASTA / "2001-UF_Municipio.zip").read_bytes()
    assert ler_municipios(antiga, "2001", "2001", com_digito=False)[ELDORADO] == 31806
    tcu_2011 = ler_municipios((PASTA / "2011-tab_Municipios_TCU.zip").read_bytes(), "2011", "2011")
    assert (tcu_2011[PARAUAPEBAS], tcu_2011[ELDORADO]) == (160229, 31954)
    nova = (PASTA / "POP2026_20261029.xlsx").read_bytes()
    assert ler_municipios(nova, "2026", "2026")[CANAA] == 92311
    assert ler_censo(CENSO, "Censo")[SAO_JOAO] == 13465
    with pytest.raises(ValueError, match="título"):
        ler_municipios(nova, "2025", "2025")
    with pytest.raises(ValueError, match="sem os municípios"):
        ler_municipios(antiga, "2001", "2001")


def test_todos_os_anos_conferem_com_a_tabela_oficial(
    tmp_path: Path, referencias: ReferenciaPopulacao
) -> None:
    """RN-VPU-07: trava de tolerância zero; em 26/12/2026 os 22 anos e os 2 denominadores conferem."""
    resultado = validacao.validar(lote(tmp_path), referencias)
    assert resultado.aprovado and len(resultado.observacoes) == 288 + 18 + 2
    assert {o.estado_validacao for o in resultado.observacoes} == {"validado"}
    conferencia: Any = resultado.relatorio["conferencia"]
    do_brasil = conferencia.pop("brasil")
    assert set(do_brasil["anos_fora"]["populacao_estimada_brasil"]) == {str(a) for a in BRASIL_FORA}
    assert conferencia == {
        "anos_conferidos": {"populacao_estimada": ANOS, "populacao_censitaria": [2022, 2023]},
        "anos_fora": {"populacao_estimada": {}, "populacao_censitaria": {}},
    }


def test_ano_que_nao_confere_fica_fora_com_o_motivo(tmp_path: Path, referencias: ReferenciaPopulacao) -> None:
    """RN-VPU-07, RN-VPU-06: uma pessoa de diferença, ou a falta da tabela, tira o ano inteiro e só ele."""
    menor = referencias.model_copy(deep=True)
    menor.estimativas["2025"].valores[PARAUAPEBAS] += 1
    del menor.estimativas["2026"]

    def sem_valor(dados: Any) -> None:
        dados[0]["resultados"][0]["series"][0]["serie"]["2024"] = "..."

    resultado = validacao.validar(lote(tmp_path, dados=alterar(sem_valor)), menor)
    assert resultado.aprovado
    publicados = {
        o.ano for o in resultado.observacoes if o.indicador == "populacao_estimada" and o.municipio_id
    }
    assert publicados == set(ANOS) - {2024, 2025, 2026}
    conferencia: Any = resultado.relatorio["conferencia"]
    fora = conferencia["anos_fora"]["populacao_estimada"]
    assert "algum dos 12" in fora["2024"]
    assert "1505536: 305771 ≠ 305772" in fora["2025"]
    assert "sem tabela oficial" in fora["2026"]


def test_segunda_apuracao_do_censo_seria_barrada(tmp_path: Path, referencias: ReferenciaPopulacao) -> None:
    """RN-IND-12: o denominador de 2022 tem de ser o que o IBGE usou no PIB per capita, e a 2ª apuração não é."""
    lido = lote(tmp_path)
    segunda = tuple(
        o.model_copy(update={"valor": Decimal(267836)})
        if (o.municipio_id, o.ano) == (PARAUAPEBAS, 2022)
        else o
        for o in lido.censitarias
    )
    trocado = LotePopulacao(**{**lido.__dict__, "censitarias": segunda})
    resultado = validacao.validar(trocado, referencias)
    assert not resultado.aprovado
    assert any("2022" in erro for erro in resultado.erros)
    municipais = [o for o in resultado.observacoes if o.municipio_id]
    assert {o.ano for o in municipais if o.indicador == "populacao_censitaria"} == {2023}


def test_total_do_brasil_no_nivel_pais(tmp_path: Path, referencias: ReferenciaPopulacao) -> None:
    """RN-IND-12 (30/12/2026): o país em indicadores próprios, sem linha dele nos municipais."""
    lido = lote(tmp_path)
    assert {
        (o.nivel_territorial, o.territorio_id, o.territorio_nome, o.municipio_id) for o in lido.brasil
    } == {("pais", "1", "Brasil", None)}
    publicados = {
        (o.indicador, o.ano): o for o in validacao.validar(lido, referencias).observacoes if o.territorio_id
    }
    assert publicados[("populacao_estimada_brasil", 2021)].valor == 213317639
    assert publicados[("populacao_censitaria_brasil", 2022)].valor == 203062512
    assert publicados[("populacao_censitaria_brasil", 2023)].valor == 203080756
    assert "TCU em 2023" in (publicados[("populacao_censitaria_brasil", 2023)].aviso or "")
    assert {i for i, _ in publicados} == {"populacao_estimada_brasil", "populacao_censitaria_brasil"}
    assert {a for i, a in publicados if i == "populacao_estimada_brasil"} == set(ANOS) - BRASIL_FORA


def test_brasil_que_nao_confere_nao_tira_os_municipios(
    tmp_path: Path, referencias: ReferenciaPopulacao
) -> None:
    """RN-VPU-07: tolerância zero na estimativa; em 2022 e 2023, só a margem do arredondamento do PIB per capita."""
    sem = referencias.model_copy(deep=True)
    sem.estimativas["2026"].brasil = None
    sem.denominadores.brasil["2022"].pessoas += sem.denominadores.brasil["2022"].margem + 1

    def revisar(dados: Any) -> None:
        serie = dados[0]["resultados"][0]["series"][0]["serie"]
        serie.update({"2025": "213421038", "2024": "..."})

    resultado = validacao.validar(lote(tmp_path, brasil=alterar(revisar, BRASIL)), sem)
    conferencia: Any = resultado.relatorio["conferencia"]
    fora = conferencia["brasil"]["anos_fora"]
    assert "sem valor" in fora["populacao_estimada_brasil"]["2024"]
    assert "213421038 ≠ 213421037" in fora["populacao_estimada_brasil"]["2025"]
    assert "sem total do Brasil" in fora["populacao_estimada_brasil"]["2026"]
    assert set(fora["populacao_censitaria_brasil"]) == {"2022"}
    # O que diverge vai para o PIB per capita, com a marca; o que não tem valor ou referência, não.
    divergentes = {x["ano"]: x for x in conferencia["brasil"]["divergentes"]}
    assert {2012, 2022, 2025} <= divergentes.keys() and not {2024, 2026} & divergentes.keys()
    assert Observacao.model_validate(divergentes[2025]).valor == 213421038
    assert divergentes[2025]["conferencia"] == "divergente" and "≠ 213421037" in divergentes[2025]["aviso"]
    assert sum(o.municipio_id is not None for o in resultado.observacoes) == 288


def test_grupo_dos_mineradores_nao_pede_o_brasil(tmp_path: Path, referencias: ReferenciaPopulacao) -> None:
    """RN-TER-09: sem o Brasil, nada muda na coleta e no relatório."""
    pedidos: list[str] = []

    def buscar(url: str) -> bytes:
        pedidos.append(url)
        return busca()(url)

    lido = populacao_ibge.coletar(tmp_path / "bruto", buscar, com_brasil=False)
    assert not lido.brasil and len(pedidos) == 4
    conferencia: Any = validacao.validar(lido, referencias).relatorio["conferencia"]
    assert "brasil" not in conferencia and "territorios" not in lido.filtros


def test_denominador_ausente_reprova_primeira_publicacao(
    tmp_path: Path, referencias: ReferenciaPopulacao
) -> None:
    """RN-IND-12: a primeira publicação precisa conferir tanto 2022 como 2023."""
    lido = lote(tmp_path)
    apenas_2022 = tuple(o for o in lido.censitarias if o.ano == 2022)
    resultado = validacao.validar(LotePopulacao(**{**lido.__dict__, "censitarias": apenas_2022}), referencias)
    assert not resultado.aprovado
    assert any("2023" in erro for erro in resultado.erros)


def test_censo_com_uma_coluna_reprova_com_relatorio(ambiente: Path, arquivo_referencias: Path) -> None:
    """RN-VPU-04/06: uma mudança de largura no cabeçalho produz relatório estruturado."""
    livro = Workbook()
    assert livro.active is not None
    for texto in ("Título", "Tabela", "2022", "População", "Município"):
        livro.active.append([texto])
    bruto = io.BytesIO()
    livro.save(bruto)
    resumo = coleta.executar_populacao(arquivo_referencias, True, busca(censo=bruto.getvalue()))
    assert resumo["situacao"] == "reprovado"
    relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    assert "cabeçalho" in relatorio["erros"][0]


@pytest.fixture
def ambiente(tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    return tmp_path / "publicado"


def _versao(pasta: Path) -> tuple[DescricaoPacote, Path]:
    descricao = DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes())
    return descricao, pasta / "versoes" / descricao.versao


def test_coleta_publica_e_a_segunda_nao_muda(
    ambiente: Path, arquivo_referencias: Path, tmp_path: Path
) -> None:
    """RN-TMP-02, RN-VPU-06: a mesma edição e a mesma referência terminam em `sem_mudanca`; referência nova, não."""
    primeira = coleta.executar_populacao(arquivo_referencias, True, busca())
    assert primeira["situacao"] == "aprovado"
    descricao, versao = _versao(ambiente)
    assert set(descricao.indicadores) == set(populacao_ibge.INDICADORES)
    linhas = {i: pl.read_parquet(versao / f"{i}.parquet").height for i in descricao.indicadores}
    assert linhas == dict(zip(populacao_ibge.INDICADORES, (264, 24, 18, 2), strict=True))
    assert "qualidade-populacao.json" in descricao.arquivos
    assert coleta.executar_populacao(arquivo_referencias, True, busca())["situacao"] == "sem_mudanca"
    outra = tmp_path / "ref.json"
    outra.write_bytes(arquivo_referencias.read_bytes() + b"\n")
    assert coleta.executar_populacao(outra, True, busca())["situacao"] == "aprovado"


def test_tratamento_novo_publica_mesmo_com_insumos_iguais(
    ambiente: Path, arquivo_referencias: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-TMP-02: alteração apenas no tratamento republica uma vez."""
    assert coleta.executar_populacao(arquivo_referencias, True, busca())["situacao"] == "aprovado"
    monkeypatch.setattr(populacao_ibge, "VERSAO_TRATAMENTO", "9.0.0")
    assert coleta.executar_populacao(arquivo_referencias, True, busca())["situacao"] == "aprovado"
    assert coleta.executar_populacao(arquivo_referencias, True, busca())["situacao"] == "sem_mudanca"


@pytest.mark.parametrize("caso", ["revisao", "layout", "sem_referencia"])
def test_reprovacao_conserva_o_pacote(
    ambiente: Path, arquivo_referencias: Path, tmp_path: Path, caso: str
) -> None:
    """RN-VPU-02/03: ano publicado que deixa de conferir não some em silêncio; a coleta reprova e conserva."""
    coleta.executar_populacao(arquivo_referencias, False, busca())
    antes = _versao(ambiente)[0].versao

    def revisar(dados: Any) -> None:
        dados[0]["resultados"][0]["series"][0]["serie"]["2025"] = "19130"

    trocas = {"revisao": {"dados": alterar(revisar)}, "layout": {"dados": b"[]"}}.get(caso, {})
    ref = tmp_path / "nao-existe.json" if caso == "sem_referencia" else arquivo_referencias
    resumo = coleta.executar_populacao(ref, True, busca(**trocas))
    assert resumo["situacao"] == "reprovado"
    assert _versao(ambiente)[0].versao == antes
    relatorio = json.loads(Path(str(resumo["relatorio"])).read_text(encoding="utf-8"))
    if caso == "revisao":
        assert "encolheu" in relatorio["erros"][0]
        assert "1501576: 19130 ≠ 19129" in relatorio["conferencia"]["anos_fora"]["populacao_estimada"]["2025"]


def _legado(pasta: Path) -> None:
    pasta.mkdir(parents=True)
    linha = {
        "indicador": "populacao_estimada",
        "municipio_id": PARAUAPEBAS,
        "municipio_nome": "Parauapebas",
        "nivel_territorial": "município",
        "ano": 2025,
        "mes": None,
        "valor": 305771,
        "unidade": "pessoas",
        "natureza_valor": "informado",
        "estado_validacao": "validado",
        "fonte": "IBGE SIDRA",
        "edicao_fonte": "2025",
        "atualizado_em": "2026-10-30T00:00:00+00:00",
        "versao_tratamento": "1.0.0",
    }
    (pasta / "populacao.json").write_text(json.dumps([linha]), encoding="utf-8")


def test_formato_antigo_nao_duplica_a_populacao(
    ambiente: Path, arquivo_referencias: Path, tmp_path: Path, manifesto: Path
) -> None:
    """RN-FNT-01, RN-ENT-01: o `populacao.json` da Fase 1 segue legível sozinho e sai quando há o parquet."""
    antigo = tmp_path / "antigo"
    _legado(antigo)
    publicar(lote_aprovado(tmp_path), antigo, manifesto)
    assert "populacao.json" in _versao(antigo)[0].arquivos
    _legado(ambiente)
    (ambiente / "indicadores.json").write_bytes(manifesto.read_bytes())
    cliente = TestClient(app)
    rota = "/api/v1/dimensoes/social?indicador=populacao_estimada"
    assert [d["ano"] for d in cliente.get(rota).json()["dados"]] == [2025]  # só o formato antigo

    coleta.executar_populacao(arquivo_referencias, False, busca())
    assert "populacao.json" not in _versao(ambiente)[0].arquivos
    novo = tmp_path / "montado"
    montar([antigo, ambiente], novo, manifesto)
    assert "populacao.json" not in _versao(novo)[0].arquivos
    montar([antigo], tmp_path / "so-antigo", manifesto)
    assert "populacao.json" in _versao(tmp_path / "so-antigo")[0].arquivos
    assert len(cliente.get(rota).json()["dados"]) == 264


def test_api_serve_as_duas_series_separadas(ambiente: Path, arquivo_referencias: Path) -> None:
    """RN-ENT-12, RN-MOD-13: a população sai na dimensão social, em dois indicadores e com a nota da quebra."""
    coleta.executar_populacao(arquivo_referencias, False, busca())
    cliente = TestClient(app)
    corpo = cliente.get(f"/api/v1/dimensoes/social?municipio_id={CANAA}&periodicidade=anual").json()
    valores = {(d["indicador"], d["ano"]): d["valor"] for d in corpo["dados"]}
    assert valores[("populacao_estimada", 2025)] == "89524.00"
    assert valores[("populacao_censitaria", 2022)] == "77079.00"
    assert ("populacao_estimada", 2022) not in valores
    assert any("População censitária" in n for n in corpo["notas"])
    csv = cliente.get("/api/v1/dimensoes/social.csv?indicador=populacao_censitaria").text
    assert csv.count("\n") == 25 and "Quebra metodológica" in csv
    # RN-IND-12 (30/12/2026): o Brasil só vem nos indicadores dele.
    brasil = cliente.get("/api/v1/dimensoes/social?indicador=populacao_estimada_brasil").json()
    assert {(d["nivel_territorial"], d["territorio_id"]) for d in brasil["dados"]} == {("pais", "1")}
    assert any("População do Brasil" in n for n in brasil["notas"])


def test_captura_das_referencias(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """RN-VPU-07: a captura escolhe a edição mais recente, diz o ano sem tabela e não regrava o que não mudou."""
    monkeypatch.setattr(tabela_populacao, "MINIMO_MUNICIPIOS", 14)
    layout = b"layout de teste"
    monkeypatch.setattr(pib_ibge, "LAYOUT_BASE_SHA256", hashlib.sha256(layout).hexdigest())
    base = io.BytesIO()
    with ZipFile(base, "w") as arquivo:
        arquivo.writestr(pib_ibge.LAYOUT_BASE_PER_CAPITA, layout)
        arquivo.writestr(
            "PIB dos Municípios - base de dados 2010-2023.txt",
            gzip.decompress((FIXTURES / "pib_ibge" / "base-ibge-2010-2023-recorte.txt.gz").read_bytes()),
        )
    pasta_2026 = referencias_populacao.PASTA_FTP.format(ano=2026)
    respostas = {
        populacao_ibge.URL_PERIODOS: b'[{"id": "2026", "modificacao": ""}, {"id": "2027", "modificacao": ""}]',
        pasta_2026: (PASTA / "ftp-2026.html").read_bytes(),
        pasta_2026 + "POP2026_20261029.xlsx": (PASTA / "POP2026_20261029.xlsx").read_bytes(),
        referencias_populacao.PASTA_FTP.format(ano=2027): b"<html></html>",
        pib_ibge.URL_BASE_PER_CAPITA: base.getvalue(),
    }
    capturada, sem_tabela = referencias_populacao.capturar(
        None, respostas.__getitem__, "2026-12-26", tmp_path
    )
    assert capturada.estimativas["2026"].edicao == "POP2026_20261029.xlsx (30/10/2026)"
    assert set(sem_tabela) == {"2027"}
    assert capturada.denominadores.valores["2022"][PARAUAPEBAS].populacao() == 266424
    assert capturada.denominadores.valores["2023"][PARAUAPEBAS].populacao() == 267836
    de_novo, _ = referencias_populacao.capturar(capturada, respostas.__getitem__, "2027-01-01")
    assert de_novo == capturada
    # A referência anterior a 28/12/2026 não tem o Brasil: ele entra sem mudar a edição nem a data da captura.
    antiga = capturada.model_copy(deep=True)
    antiga.estimativas["2026"].brasil = None
    antiga.denominadores.brasil = {}
    completada, _ = referencias_populacao.capturar(antiga, respostas.__getitem__, "2027-01-01")
    assert completada == capturada
    monkeypatch.setattr(tabela_populacao, "MINIMO_MUNICIPIOS", 5560)
    incompleta, sem_tabela = referencias_populacao.capturar(None, respostas.__getitem__, "2027-01-01")
    assert incompleta.estimativas["2026"].brasil is None and "2026, Brasil" in sem_tabela
    assert incompleta.estimativas["2026"].valores == capturada.estimativas["2026"].valores


def test_soma_dos_municipios_le_as_chamadas_de_nota(monkeypatch: pytest.MonkeyPatch) -> None:
    """RN-VPU-04: "15.464(1)" e "59.881(*)" são números com nota; texto de outra forma é erro."""
    linhas: list[tuple[object, ...]] = [
        ("PA", 15.0, "01725", "Brasil Novo", "15.464(1)"),
        ("PA", 15.0, "08159", "Uruará", "59.881 (*)"),
        ("PA", 15.0, "05536", "Parauapebas", 100.0),
        ("Fonte: IBGE", "", "", "", ""),
    ]
    monkeypatch.setattr(tabela_populacao, "MINIMO_MUNICIPIOS", 3)
    monkeypatch.setattr(tabela_populacao, "_abas", lambda corpo, onde: {"Municípios": linhas})
    assert somar_municipios(b"", "teste") == 15464 + 59881 + 100
    linhas.append(("PA", 15.0, "05536", "Parauapebas", 100.0))
    with pytest.raises(ValueError, match="repetido"):
        somar_municipios(b"", "teste")
    linhas[-1] = ("PA", 15.0, "05537", "Outro", "15.4")
    with pytest.raises(ValueError, match="valor inesperado"):
        somar_municipios(b"", "teste")


def test_total_divergente_chega_ao_pib_per_capita(tmp_path: Path, referencias: ReferenciaPopulacao) -> None:
    """RN-VPU-07 (28/12/2026): a montagem lê do relatório o total que a trava barrou; o relatório antigo não o tem."""
    resultado = validacao.validar(lote(tmp_path), referencias)
    assert not any(o.ano == 2012 and o.nivel_territorial == "pais" for o in resultado.observacoes)
    tabela = _populacao_divergente(json.dumps(resultado.relatorio).encode())
    assert tabela is not None
    de_2012 = [(int(x["valor"]), x["conferencia"]) for x in tabela.iter_rows(named=True) if x["ano"] == 2012]
    assert de_2012 == [(193904015, "divergente")]
    assert _populacao_divergente(b'{"conferencia": {"brasil": {"anos_fora": {}}}}') is None
