"""Linhas do Brasil nas finanças municipais (RN-ENT-12, RN-MOD-18, RN-MOD-10, RN-IND-12, RN-IND-14, RN-VPU-03).

Os municípios são os dez dos recortes reais de `fixtures/maiores_mineradores` (DCA I-D e I-E de 2014 e 2024). A receita
e a MSC de 2024 são as de Piçarra (`fixtures/siconfi`), servidas como se fossem de Itabira. O "país" do teste são esses
dez: a referência da população é a soma deles.
"""

import gzip
import io
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse
from zipfile import ZipFile

import polars as pl
import pytest
from fastapi.testclient import TestClient

from observatorio import coleta
from observatorio.api.main import app
from observatorio.fontes import financas_brasil, populacao_ibge, siconfi_brasil, tabela_populacao
from observatorio.modelo.financas_brasil import INDICADORES, INVESTIMENTO_BRASIL, FinancasAno, PopulacaoBrasil
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.modelo.referencia_populacao import ReferenciaPopulacao
from observatorio.publicacao import financas_brasil as contas
from observatorio.publicacao.contas_prontas import COMPOSICAO, REPASSES
from observatorio.publicacao.montagem import montar
from observatorio.validacao.financas_brasil import conferir_populacao

FIXTURES = Path(__file__).parent / "fixtures"
PASTA = FIXTURES / "maiores_mineradores"
ITABIRA, NOVA_LIMA, SAO_GONCALO = "3131703", "3144805", "3161908"
SICONFI: dict[str, list[dict[str, Any]]] = json.loads(
    gzip.decompress((PASTA / "siconfi-recorte.json.gz").read_bytes())
)
SIDRA = (PASTA / "sidra-6579.json").read_bytes()
SERIES = {s["localidade"]["id"]: s["serie"] for s in json.loads(SIDRA)[0]["resultados"][0]["series"]}
ANOS = sorted(int(a) for a in SERIES[ITABIRA])
DESPESA_PAGA = "despesa_funcao_paga_por_habitante_brasil"
RECEITA = "percentual_na_receita_corrente_brasil"


def _itens(nome: str, codigo: str) -> list[dict[str, Any]]:
    itens = json.loads((FIXTURES / "siconfi" / nome).read_text(encoding="utf-8"))["items"]
    return [{**i, "cod_ibge": int(codigo)} for i in itens]


def _siconfi(url: str) -> bytes:
    partes = urlparse(url)
    rota = partes.path.rsplit("/", 1)[1]
    q = {k: v[0] for k, v in parse_qs(partes.query).items()}
    ano = q.get("an_exercicio", q.get("an_referencia"))
    itens: list[dict[str, Any]] = []
    if rota == "entes":
        itens = [
            {"cod_ibge": int(c), "ente": c, "uf": "PA" if c[:2] == "15" else "MG", "esfera": "M"}
            for c in SERIES
        ]
    elif rota == "dca":
        itens = SICONFI.get(f"dca|{q['id_ente']}|{ano}|{q['no_anexo']}", [])
        if (q["id_ente"], ano, q["no_anexo"]) == (ITABIRA, "2024", "DCA-Anexo I-C"):
            itens = _itens("dca-ic.json", ITABIRA)
    elif (q["id_ente"], ano, q["me_referencia"]) == (ITABIRA, "2024", "12"):
        itens = _itens("msc.json", ITABIRA)
    return json.dumps({"items": itens, "hasMore": False}).encode()


def _censo() -> bytes:
    """As tabelas reais de MG e do Pará, mais a do Brasil, que está no recorte da população da RI."""
    saida = io.BytesIO()
    with ZipFile(saida, "w") as junto:
        for origem in (
            PASTA / "censo-2022-1a-apuracao-mg-pa.zip",
            FIXTURES / "populacao_ibge" / "censo-2022-1a-apuracao-pa.zip",
        ):
            with ZipFile(origem) as arquivo:
                for nome in set(arquivo.namelist()) - set(junto.namelist()):
                    junto.writestr(nome, arquivo.read(nome))
    return saida.getvalue()


CENSO = _censo()


def _ibge(url: str) -> bytes:
    if url == populacao_ibge.URL_PERIODOS:
        return json.dumps([{"id": str(a), "modificacao": "28/12/2026"} for a in ANOS]).encode()
    if url == populacao_ibge.URL_CENSO:
        return CENSO
    if url == populacao_ibge.URL_RELACAO:
        return (PASTA / "relacao-tcu-2023-recorte.xlsx").read_bytes()
    if url == populacao_ibge.URL_RELACAO_BRASIL:
        return (FIXTURES / "populacao_ibge" / "POP_TCU_2023_Brasil_e_UFs_POP2022_Malha2023.xls").read_bytes()
    pedidos = {a for a in ANOS if a >= 2013}
    assert url == financas_brasil.URL_ESTIMATIVA.format(anos="%7C".join(map(str, sorted(pedidos))))
    dados = json.loads(SIDRA)
    for serie in dados[0]["resultados"][0]["series"]:
        serie["serie"] = {a: v for a, v in serie["serie"].items() if int(a) in pedidos}
    return json.dumps(dados).encode()


@pytest.fixture(autouse=True)
def pais_de_dez_municipios(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tabela_populacao, "MINIMO_MUNICIPIOS", 10)


@pytest.fixture
def ciclo(tmp_path: Path) -> Path:
    pasta = tmp_path / "ciclo"
    agora = datetime(2026, 1, 15, tzinfo=UTC)
    resumo = siconfi_brasil.avancar(pasta, _siconfi, prazo=600, agora=agora, ritmo=0)
    assert resumo["situacao"] == "completo", resumo
    return pasta


@pytest.fixture
def referencia(tmp_path: Path, request: pytest.FixtureRequest) -> Path:
    """A referência versionada, com o Brasil trocado pela soma dos dez municípios do teste."""
    dados = json.loads((request.config.rootpath.parent / "data/referencia-populacao-ibge.json").read_bytes())
    for ano, tabela in dados["estimativas"].items():
        if int(ano) in ANOS:
            tabela["brasil"] = sum(int(s[ano]) for s in SERIES.values())
    destino = tmp_path / "referencia.json"
    destino.write_text(json.dumps(dados), encoding="utf-8")
    return destino


def _valor(codigo: str, ano: int, anexo: str, conta: str, coluna: str = "Despesas Pagas") -> Decimal:
    """O valor direto do recorte real, sem passar pelo produto."""
    linhas = SICONFI[f"dca|{codigo}|{ano}|DCA-Anexo {anexo}"]
    achados = [i for i in linhas if str(i["conta"]).startswith(conta) and i["coluna"] == coluna]
    assert len(achados) == 1, (codigo, ano, conta)
    return Decimal(str(achados[0]["valor"]))


def test_do_ciclo_a_api(
    tmp_path: Path, ciclo: Path, referencia: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-MOD-18, RN-MOD-10, RN-VPU-03: soma ÷ soma só de quem declarou, com o aviso; segunda execução sem mudança."""
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "parcial"))
    # No recorte, só Itabira tem o Anexo I-C de 2024: aqui se confere a conta; o mínimo de 90% tem teste próprio.
    monkeypatch.setattr(contas, "COBERTURA_MINIMA", Decimal(0))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    resumo = coleta.executar_financas_brasil(ciclo, buscar=_ibge, referencia=referencia)
    assert resumo["situacao"] == "aprovado", resumo["erros"]
    segunda = coleta.executar_financas_brasil(ciclo, True, _ibge, referencia)
    assert segunda["situacao"] == "sem_mudanca"

    montar([tmp_path / "parcial"], tmp_path / "publicado", manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    corpo = (
        TestClient(app)
        .get("/api/v1/dimensoes/economica", params=[("indicador", i) for i in INDICADORES])
        .json()
    )
    pontos = {(d["indicador"], d["ano"], d["categoria"]): d for d in corpo["dados"]}
    assert {d["nivel_territorial"] for d in corpo["dados"]} == {"pais"}
    assert all(d["municipio_id"] is None and d["territorio_id"] == "1" for d in corpo["dados"])

    # 2014: São Gonçalo do Rio Abaixo não entregou a DCA e sai dos dois lados.
    com_dca = [c for c in SERIES if c != SAO_GONCALO]
    pessoas = sum(int(SERIES[c]["2014"]) for c in com_dca)
    investimento = sum(_valor(c, 2014, "I-D", "4.4.00.00.00") for c in com_dca)
    ponto = pontos[(INVESTIMENTO_BRASIL, 2014, None)]
    assert Decimal(ponto["valor"]) == round(investimento / pessoas, 2)
    assert ponto["municipios_na_media"] == 9 and ponto["conferencia"] == "sem referência"
    assert "9 de 10 municípios na conta" in ponto["aviso"] and "1 fora" in ponto["aviso"]

    # Segurança pública em 2024: quem não tem linha entra com zero e com a sua população (RN-MOD-10).
    com_linha = [
        c
        for c in SERIES
        if any(
            str(i["conta"]).startswith("06 - ") and i["coluna"] == "Despesas Pagas"
            for i in SICONFI[f"dca|{c}|2024|DCA-Anexo I-E"]
        )
    ]
    assert 0 < len(com_linha) < 10
    todos = sum(int(SERIES[c]["2024"]) for c in SERIES)
    seguranca = pontos[(DESPESA_PAGA, 2024, "06")]
    assert Decimal(seguranca["valor"]) == round(
        sum(_valor(c, 2024, "I-E", "06 - ") for c in com_linha) / todos, 2
    )
    assert f"{10 - len(com_linha)} sem despesa declarada nesta função" in seguranca["aviso"]
    assert seguranca["categoria_nome"] == "Segurança Pública"

    # 2022 e 2023 não conferem com o total do Brasil neste recorte: ficam fora, com o motivo.
    fora = json.loads(Path(str(resumo["relatorio"])).read_text())["conferencia"]["populacao"]["anos_fora"]
    assert set(fora) == {"2022", "2023"}

    composicao = {c: Decimal(d["valor"]) for (i, a, c), d in pontos.items() if i == RECEITA and a == 2024}
    partes = {c for c in composicao if c not in ("iptu", "issqn")}
    assert len(partes) == 7 and abs(sum((composicao[c] for c in partes), Decimal(0)) - 100) <= Decimal("0.04")
    cfem = Decimal("10027214.86")  # a CFEM de Piçarra em 2024, na MSC
    receita = next(
        Decimal(str(i["valor"]))
        for i in _itens("dca-ic.json", ITABIRA)
        if i["cod_conta"] == "RO1.0.0.0.00.0.0" and i["coluna"] == "Receitas Brutas Realizadas"
    )
    assert composicao["cfem_declarada"] == round(cfem / receita * 100, 2)
    assert "9 fora" in pontos[(RECEITA, 2024, "cfem_declarada")]["aviso"]

    descricao = DescricaoPacote.model_validate_json((tmp_path / "publicado" / "pacote.json").read_bytes())
    tabela = pl.read_parquet(
        tmp_path / "publicado" / "versoes" / descricao.versao / f"{INVESTIMENTO_BRASIL}.parquet"
    )
    assert tabela["municipio_id"].null_count() == tabela.height  # nenhum município é publicado


def test_ciclo_incompleto_ou_antigo_nao_publica(ciclo: Path) -> None:
    """RN-VPU-03: só um ciclo completo com as finanças desde 2013 dá as linhas do Brasil."""
    caminho = ciclo / siconfi_brasil.ESTADO
    original = json.loads(caminho.read_text())
    caminho.write_text(json.dumps(original | {"versao": 2}))
    with pytest.raises(ValueError, match="anterior às linhas do Brasil"):
        financas_brasil.abrir_ciclo(ciclo)
    caminho.write_text(json.dumps(original | {"etapa": "msc"}))
    with pytest.raises(ValueError, match="incompleto"):
        financas_brasil.abrir_ciclo(ciclo)


def test_populacao_do_pais_e_a_mesma_das_linhas_comparaveis(tmp_path: Path) -> None:
    """RN-IND-12, RN-FNT-19: estimativa, Censo em 2022 e relação em 2023, pelo código do município."""
    populacao = financas_brasil.coletar_populacao(tmp_path, 2013, _ibge)
    assert populacao.municipios[2024][ITABIRA] == int(SERIES[ITABIRA]["2024"])
    assert min(populacao.municipios) == 2013 and {2022, 2023} <= set(populacao.municipios)
    municipios = {c: c for c in SERIES}
    nomes = {
        c: nome
        for c, (_, nome, _) in tabela_populacao.ler_relacao_do_pais(
            _ibge(populacao_ibge.URL_RELACAO), populacao_ibge.TITULO_RELACAO, "teste"
        ).items()
        if c in municipios
    }
    da_ri = tabela_populacao.ler_censo(CENSO, "teste", nomes)
    assert {c: populacao.municipios[2022][c] for c in SERIES} == da_ri
    with pytest.raises(ValueError, match="RN-VPU-04"):
        financas_brasil.ler_estimativas(b"[]", [2024])


def test_trava_da_populacao(referencia: Path) -> None:
    """RN-VPU-07: ano cuja soma não é o total oficial fica fora; em 2023 vale só a diferença conhecida."""
    oficiais = ReferenciaPopulacao.model_validate_json(referencia.read_bytes())
    soma = {c: int(s["2024"]) for c, s in SERIES.items()}
    populacao = PopulacaoBrasil(
        municipios={2013: {ITABIRA: 1}, 2023: {ITABIRA: 100}, 2024: soma, 2099: soma},
        totais={2023: 2188},
        avisos={},
        arquivos={},
    )
    conferidos, fora = conferir_populacao(populacao, oficiais)
    assert conferidos == [2023, 2024]
    assert "diverge" in fora["2013"] and "sem total" in fora["2099"]


def _somas(anos: dict[str, FinancasAno], ano: int = 2024) -> contas.Somas:
    pessoas = dict.fromkeys(("1", "2", "3", "5300108"), 100)
    somas = contas.Somas(PopulacaoBrasil({ano: pessoas}, {}, {}, {}))
    for codigo, financas in anos.items():
        somas.acrescentar(codigo, {ano: financas})
    somas.fechar()
    return somas


def _despesa(total: str, **funcoes: str) -> FinancasAno:
    return FinancasAno(
        despesa={"paga": Decimal(total)},
        funcoes={("paga", f.removeprefix("f")): Decimal(v) for f, v in funcoes.items()},
    )


def test_funcao_sem_linha_so_vira_zero_se_a_soma_fecha() -> None:
    """RN-MOD-10 (exceção de 28/12/2026): quem não fecha com o total sai dos dois lados da função que não tem."""
    somas = _somas(
        {
            "1": _despesa("300", f10="100", f12="200"),
            "2": _despesa("50", f10="50"),
            "3": _despesa("80", f10="70"),  # faltam 10 sem função
            "5300108": _despesa("9999", f10="9999"),  # Brasília não entra
        }
    )
    pontos = {o.categoria: o for o in contas.calcular(somas, "teste", "2026-12-28")}
    assert pontos["total"].valor == Decimal("1.43")  # 430 ÷ 300
    assert pontos["12"].valor == Decimal("1.00") and pontos["12"].municipios_na_media == 2  # 200 ÷ 200
    assert pontos["10"].valor == Decimal("0.73")  # 220 ÷ 300
    assert somas.fora[2024]["funções que não fecham com o total, na despesa paga"] == 1


def _receita(cfem: str | None, **trocas: str) -> FinancasAno:
    valores = {i: "10" for i in (*COMPOSICAO, *REPASSES) if i != "receita_cfem_declarada"}
    valores |= {"receita_corrente_bruta": "100"} | trocas
    return FinancasAno(
        receitas={i: Decimal(v) for i, v in valores.items() if v},
        cfem=None if cfem is None else Decimal(cfem),
    )


def test_composicao_usa_a_mesma_base_em_todas_as_partes() -> None:
    """RN-IND-14, RN-CFE-24: falta uma parte, ou elas passam da receita: o município sai da composição inteira."""
    anos = {
        "1": _receita("20"),
        "2": _receita(None),  # MSC sem dezembro
        "3": _receita("60"),  # 110 de partes em 100 de receita
    }
    pontos = {o.categoria: o.valor for o in contas.calcular(_somas(anos), "teste", "2026-12-28")}
    assert pontos == {
        "cfem_declarada": 20,
        "demais": 30,
        **dict.fromkeys(
            ("cota_parte_icms", "cota_parte_fpm", "impostos_proprios", "transferencias_sus"), Decimal(10)
        ),
        "transferencias_fundeb": 10,
    }
    # Antes da MSC, a CFEM e `demais` não saem, como na RI (RN-CFE-24, 28/12/2026).
    antes = {o.categoria for o in contas.calcular(_somas({"1": _receita(None)}, 2018), "teste", "2026-12-28")}
    assert antes == set(pontos) - {"cfem_declarada", "demais"}


def test_extremo_e_relatado_e_nao_excluido() -> None:
    """RN-VPU-02: o valor em escala errada continua na soma, e o relatório diz o peso dele."""
    somas = _somas({"1": _despesa("100"), "2": _despesa("120"), "3": _despesa("100000")})
    (extremo,) = contas.extremos(somas)
    assert extremo["municipio_id"] == "3" and extremo["peso_no_total_percentual"] == "99.7805"
    (total,) = contas.calcular(somas, "teste", "2026-12-28")
    assert total.valor == Decimal("334.07")


@pytest.mark.parametrize(("fora", "sai"), [(100, True), (101, False)])
def test_ano_com_menos_de_90_por_cento_da_populacao_sai_ausente(fora: int, sai: bool) -> None:
    """RN-ENT-12 (28/12/2026): o mínimo vale para quem declarou o item; quem só sai da composição não o derruba."""
    pessoas = {"1": 450, "2": 450, "3": fora}
    somas = contas.Somas(PopulacaoBrasil({2024: pessoas}, {}, {}, {}))
    somas.acrescentar("1", {2024: _receita("20")})
    somas.acrescentar("2", {2024: _receita(None)})  # declarou a receita, sem a CFEM: fora da base
    somas.fechar()
    pontos = contas.calcular(somas, "teste", "2026-12-28")
    assert pontos and {o.valor is not None for o in pontos} == {sai}
    assert {o.natureza_valor for o in pontos} == {"informado" if sai else "ausente"}
    assert all(("o mínimo é 90,0%" in (o.aviso or "")) is not sai for o in pontos)
