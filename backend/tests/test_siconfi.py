"""Fonte, conferência e publicação da despesa por função do SICONFI (RN-FNT-04, RN-VPU-04/07/12, RN-TMP-04).

Usa um recorte real da API (Piçarra, 2024; ver `fixtures/siconfi/README.md`). As outras combinações de
município e exercício respondem sem linhas, como a API faz com um exercício ainda não entregue.
"""

import gzip
import hashlib
import json
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any, Self
from urllib.parse import parse_qs, urlparse

import pytest
from apoio_api import esperar_versao_nova
from fastapi.testclient import TestClient

from observatorio.fontes import siconfi, siconfi_cfem
from observatorio.modelo.lote import LinhaReferencia, LoteDespesa, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.validacao import siconfi as validacao

FIXTURES = Path(__file__).parent / "fixtures" / "siconfi"
ENTE, ANO = "1505635", 2024
PARAUAPEBAS = "1505536"
EMPENHADA = "despesa_funcao_empenhada"
ARQUIVOS = {
    "dca": "dca.json",
    "rreo": "rreo.json",
    "msc_orcamentaria": "msc.json",
    "extrato_entregas": "extrato.json",
}

ANEXOS = {
    "DCA-Anexo I-C": "dca-ic.json",
    "DCA-Anexo I-D": "dca-id.json",
    "RREO-Anexo 01": "rreo-anexo01.json",
    "RREO-Anexo 03": "rreo-anexo03.json",
}

# RN-VPU-04: as colunas que a fonte exige de cada resposta.
COLUNAS_ESPERADAS = {
    "dca": ("exercicio", "cod_ibge", "anexo", "coluna", "cod_conta", "conta", "valor"),
    "rreo": ("exercicio", "cod_ibge", "anexo", "rotulo", "coluna", "conta", "valor", "periodo"),
    "msc_orcamentaria": (
        "exercicio",
        "cod_ibge",
        "mes_referencia",
        "conta_contabil",
        "funcao",
        "subfuncao",
        "natureza_despesa",
        "natureza_conta",
        "valor",
        "fonte_recursos",
        "natureza_receita",
    ),
    "entes": ("cod_ibge", "ente", "uf", "esfera"),
    "extrato_entregas": (
        "exercicio",
        "cod_ibge",
        "entregavel",
        "periodo",
        "instituicao",
        "status_relatorio",
        "data_status",
    ),
}

Alterar = Callable[[str, list[dict[str, Any]]], list[dict[str, Any]]]


def buscador(alterar: Alterar | None = None) -> siconfi.Buscar:
    """Responde com o recorte real para Piçarra 2024 e com página vazia para o resto.

    Em 2018, só a DCA I-C de Parauapebas, com a CFEM declarada antes da MSC (RN-CFE-24, 28/12/2026).
    """

    def buscar(url: str) -> bytes:
        partes = urlparse(url)
        rota = partes.path.rsplit("/", 1)[1]
        consulta = {k: v[0] for k, v in parse_qs(partes.query).items()}
        if rota == "entes":  # cadastro: Piçarra, Bom Jesus, Parauapebas, Abaetetuba (PA) e um de MG
            entes = json.loads((FIXTURES / "entes.json").read_text(encoding="utf-8"))["items"]
            return json.dumps(
                {"items": alterar(rota, entes) if alterar else entes, "hasMore": False}
            ).encode()
        ano = int(consulta.get("an_exercicio") or consulta["an_referencia"])
        itens: list[dict[str, Any]] = []
        if (consulta["id_ente"], ano, consulta.get("no_anexo")) == (PARAUAPEBAS, 2018, "DCA-Anexo I-C"):
            itens = json.loads((FIXTURES / "dca-ic-cfem.json").read_text(encoding="utf-8"))[
                f"{PARAUAPEBAS}:2018"
            ]
        if consulta["id_ente"] == ENTE and ano == ANO:
            nome = ANEXOS.get(consulta.get("no_anexo", ""), ARQUIVOS[rota])
            itens = json.loads((FIXTURES / nome).read_text(encoding="utf-8"))["items"]
            if alterar:
                itens = alterar(rota, itens)
        return json.dumps({"items": itens, "hasMore": False, "limit": 5000, "offset": 0}).encode()

    return buscar


def coletar(tmp_path: Path, alterar: Alterar | None = None) -> LoteDespesa:
    return siconfi.coletar(
        tmp_path / "bruto", buscador(alterar), anos=[2023, ANO], municipios=[ENTE, "1501576"]
    )


def test_colunas_esperadas_e_amostra_real() -> None:
    """RN-VPU-04: a lista de colunas exigidas é a documentada, e o recorte real a cumpre."""
    assert siconfi.CHAVES == COLUNAS_ESPERADAS
    for rota, arquivo in [*ARQUIVOS.items(), ("dca", "dca-ic.json"), ("entes", "entes.json")]:
        for item in json.loads((FIXTURES / arquivo).read_text(encoding="utf-8"))["items"]:
            assert set(COLUNAS_ESPERADAS[rota]) <= set(item)


def test_fonte_converte_dca_com_decimal_categoria_e_proveniencia(tmp_path: Path) -> None:
    """RN-FNT-04, RN-CFE-11, RN-FON-13/14, RN-TMP-04: categorias, Decimal, edição da entrega e bruto."""
    lote = coletar(tmp_path)
    assert {o.municipio_id for o in lote.observacoes} == {ENTE}  # Bom Jesus sem DCA: ausente, não zero
    paga = {o.categoria: o for o in lote.observacoes if o.indicador == "despesa_funcao_paga"}
    assert paga["total"].categoria_nome == "Despesas Exceto Intraorçamentárias"
    assert paga["12"].categoria_nome == "Educação"
    categorias = [c for c in paga if c is not None]
    assert any(c.endswith(".demais") for c in categorias) and any(len(c) == 6 for c in categorias)
    assert all(isinstance(o.valor, Decimal) for o in lote.observacoes)
    assert paga["total"].edicao_fonte is not None and paga["total"].edicao_fonte.startswith("DCA HO ")
    bruto_dca = json.loads((FIXTURES / "dca.json").read_text(encoding="utf-8"))["items"]
    assert lote.intraorcamentarias == sum(i["conta"] == "Despesas Intraorçamentárias" for i in bruto_dca)
    indice = json.loads((tmp_path / "bruto" / "indice.json").read_text(encoding="utf-8"))
    primeira = indice["respostas"][0]
    corpo = gzip.decompress((tmp_path / "bruto" / primeira["arquivo"]).read_bytes())
    assert hashlib.sha256(corpo).hexdigest() == primeira["sha256"]  # SHA-256 do conteúdo, não do .gz
    assert len(lote.sha256) == 64 and lote.sha256 == coletar(tmp_path / "de-novo").sha256


def test_conta_2013_e_conta_desconhecida() -> None:
    """RN-FNT-04: o total de 2013 tem hífen; conta nova é layout novo (RN-VPU-04)."""
    assert siconfi.classificar_conta("Despesas (Exceto Intra-Orçamentárias)") == (
        "total",
        "Despesas (Exceto Intra-Orçamentárias)",
    )
    assert siconfi.classificar_conta("Despesas Intraorçamentárias") is None
    assert siconfi.classificar_conta("FU12 - Demais Subfunções") == ("12.demais", "Demais Subfunções")
    with pytest.raises(ValueError, match="Conta desconhecida"):
        siconfi.classificar_conta("Reserva de Contingência")


def test_layout_alterado_falha(tmp_path: Path) -> None:
    """RN-VPU-04: coluna esperada ausente falha de forma explícita."""

    def sem_conta(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{k: v for k, v in i.items() if k != "conta"} for i in itens] if rota == "dca" else itens

    with pytest.raises(ValueError, match="faltam conta"):
        coletar(tmp_path, sem_conta)


def test_conferencia_real_coincide_nos_tres_estagios(tmp_path: Path) -> None:
    """RN-FNT-04, RN-VPU-07/12: Piçarra 2024 coincide com o RREO e com a MSC, ao centavo."""
    resultado = validacao.validar(coletar(tmp_path))
    assert resultado.aprovado, resultado.erros
    assert resultado.relatorio["conferidos"] == [
        f"{ENTE}:{ANO}:{e}" for e in ("empenhada", "liquidada", "paga")
    ]
    assert all(o.estado_validacao == "validado" for o in resultado.observacoes)
    assert f"1501576:{ANO}" in resultado.relatorio["ausencias_municipais"]  # type: ignore[operator]


def _observacao(categoria: str, nome: str, valor: str) -> Observacao:
    return Observacao(
        indicador=EMPENHADA,
        municipio_id=PARAUAPEBAS,
        municipio_nome="Parauapebas",
        ano=2025,
        mes=None,
        valor=Decimal(valor),
        unidade="BRL nominal",
        categoria=categoria,
        categoria_nome=nome,
        nivel_territorial="município",
        natureza_valor="informado",
        estado_validacao="provisório",
        fonte="SICONFI",
        edicao_fonte=None,
        atualizado_em=None,
        versao_tratamento="1.0.0",
    )


def _marcas(resultado: Resultado) -> dict[str, set[str | None]]:
    marcas: dict[str, set[str | None]] = {}
    for o in resultado.observacoes:
        if o.indicador.startswith("despesa_funcao_"):
            marcas.setdefault(o.indicador.removeprefix("despesa_funcao_"), set()).add(o.conferencia)
    return marcas


def test_divergencia_de_um_centavo_marca_so_o_estagio(tmp_path: Path) -> None:
    """RN-FNT-04, RN-VPU-07 (26/12/2026): R$ 0,01 de diferença no RREO marca a empenhada, que continua publicada."""

    def um_centavo(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "rreo":
            return itens
        alvo = next(  # só o RREO Anexo 2 tem a linha; os Anexos 1 e 3 passam sem alteração
            (i for i in itens if i["coluna"].startswith("DESPESAS EMPENHADAS") and i["conta"] == "Educação"),
            None,
        )
        return [{**i, "valor": i["valor"] + 0.01} if i is alvo else i for i in itens]

    resultado = validacao.validar(coletar(tmp_path, um_centavo))
    assert resultado.aprovado
    assert _marcas(resultado) == {
        "empenhada": {"divergente"},
        "liquidada": {"conferido"},
        "paga": {"conferido"},
    }
    fora = resultado.relatorio["nao_conferidos"]
    assert isinstance(fora, list) and fora[0]["chave"] == f"{ENTE}:{ANO}:empenhada"
    assert "12:" in fora[0]["diferencas"][0]
    # O valor publicado é o da DCA, e não o da referência.
    educacao = next(o for o in resultado.observacoes if (o.indicador, o.categoria) == (EMPENHADA, "12"))
    na_dca = next(
        o for o in coletar(tmp_path / "b").observacoes if (o.indicador, o.categoria) == (EMPENHADA, "12")
    )
    assert educacao.valor == na_dca.valor


def test_nomes_renomeados_de_subfuncao_coincidem() -> None:
    """RN-FNT-04: caso real de Parauapebas 2025; a DCA usa o nome novo da subfunção 241 e o RREO, o antigo."""
    linhas = {
        "08": ("Assistência Social", "287753.76"),
        "08.241": ("Assistência à Pessoa Idosa", "186936.43"),
        "08.demais": ("Demais Subfunções", "100817.33"),
        "10": ("Saúde", "10.00"),
        "10.999": ("Demais Subfunções Saúde", "10.00"),
    }
    grupo = validacao.Grupo([_observacao(c, n, v) for c, (n, v) in linhas.items()])
    rreo = [
        ("Assistência Social", "287753.76"),
        ("Assistência ao Idoso", "186936.43"),
        ("FU08 - Demais Subfunções", "100817.33"),
        ("Saúde", "10.00"),
        ("Demais Subfunções", "10.00"),  # Marabá 2015: a DCA dá o código 999 ao resíduo
    ]
    referencia, problemas = validacao.mapear_rreo(
        [LinhaReferencia(PARAUAPEBAS, 2025, "empenhada", c, Decimal(v)) for c, v in rreo], grupo
    )
    assert problemas == [] and validacao.comparar(grupo, referencia) == []


def test_sem_msc_a_paga_sai_sem_referencia(tmp_path: Path) -> None:
    """RN-VPU-07 (26/12/2026): sem a MSC, a paga sai marcada `sem referência`; o motivo vai para o relatório."""

    def sem_msc(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [] if rota == "msc_orcamentaria" else itens

    resultado = validacao.validar(coletar(tmp_path, sem_msc))
    assert _marcas(resultado)["paga"] == {"sem referência"}
    assert resultado.relatorio["conferencia"]["paga"]["sem_referencia"] == 1  # type: ignore[index]
    assert resultado.relatorio["nao_conferidos"] == [
        {
            "chave": f"{ENTE}:{ANO}:paga",
            "conferencia": "sem referência",
            "motivo": "sem MSC de dezembro na API",
        }
    ]


def test_fechamento_quebrado_reprova_o_lote(tmp_path: Path) -> None:
    """RN-FNT-04: se a soma das funções não bate com o total, o lote bloqueia."""

    def total_errado(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "dca":
            return itens
        return [
            {**i, "valor": i["valor"] + 1}
            if i["conta"].startswith("Despesas Exceto") and i["coluna"] == "Despesas Pagas"
            else i
            for i in itens
        ]

    resultado = validacao.validar(coletar(tmp_path, total_errado))
    assert not resultado.aprovado and not resultado.observacoes
    assert any("Fechamento da DCA" in e for e in resultado.erros)


def test_publicacao_conserva_cfem_e_api_filtra_categoria(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-02/03, RN-ENT-01, RN-MOD-03: o pacote ganha a despesa sem perder a CFEM; filtro por categoria."""
    from test_publicacao_cfem import lote_aprovado

    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    pasta = tmp_path / "publicado"
    publicar(lote_aprovado(tmp_path), pasta, manifesto)
    resultado = validacao.validar(coletar(tmp_path))
    versao = publicar(resultado, pasta, manifesto, qualidade="qualidade-siconfi.json")
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica", params={"categoria": "12"}).json()
    assert corpo["versao_dados"] == versao
    indicadores = {d["indicador"] for d in corpo["dados"]}
    assert indicadores == {
        *(f"despesa_funcao_{e}" for e in ("empenhada", "liquidada", "paga")),
        *(
            f"despesa_{p}_{e}{h}"
            for e in ("empenhada", "liquidada", "paga")
            for p in ("cfem", "nao_cfem", "total")
            for h in ("", "_por_habitante")
        ),
        *(f"percentual_cfem_na_area_{e}" for e in ("empenhada", "liquidada", "paga")),
    }
    assert all(d["categoria_nome"] == "Educação" and isinstance(d["valor"], str) for d in corpo["dados"])
    todos = cliente.get("/api/v1/dimensoes/economica").json()["dados"]
    assert any(d["indicador"] == "cfem_arrecadada" and d["categoria"] is None for d in todos)
    csv = cliente.get("/api/v1/dimensoes/economica.csv", params={"categoria": "total"}).text
    assert ";categoria;categoria_nome;" in csv.splitlines()[0]
    # RN-VPU-02: uma coleta que perde um estágio já publicado não troca o pacote...
    menor = validacao.validar(coletar(tmp_path / "b", lambda r, i: [] if r == "msc_orcamentaria" else i))
    da_fonte = frozenset(siconfi.INDICADORES.values()) | siconfi_cfem.INDICADORES
    with pytest.raises(ValueError, match="encolheu"):
        publicar(menor, pasta, manifesto, qualidade="qualidade-siconfi.json", indicadores_da_fonte=da_fonte)
    # RN-VPU-02: a média de grupo pode sumir, mas o relatório registra a mudança.
    nova_versao = publicar(
        menor,
        pasta,
        manifesto,
        qualidade="qualidade-siconfi.json",
        retificados=frozenset({(ENTE, ANO)}),
        indicadores_da_fonte=da_fonte,
    )
    relatorio = json.loads((pasta / "versoes" / nova_versao / "qualidade-siconfi.json").read_text())
    assert any(alerta["tipo"] == "media_ausente" for alerta in relatorio["alertas_grupos"])
    esperar_versao_nova()
    assert cliente.get("/api/v1/dimensoes/economica").json()["versao_dados"] == nova_versao


def test_entregas_alteradas_detecta_retificacao(tmp_path: Path) -> None:
    """RN-TMP-04: a data nova de uma entrega marca o município e o exercício."""
    lote = coletar(tmp_path)
    anterior: dict[str, object] = {"entregas": validacao.resumo_entregas(lote.entregas)}
    assert validacao.entregas_alteradas(lote.entregas, anterior) == []

    def retificada(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "extrato_entregas":
            return itens
        return [{**i, "status_relatorio": "RE", "data_status": "2026-11-01T00:00:00Z"} for i in itens]

    novo = coletar(tmp_path / "novo", retificada)
    assert validacao.entregas_alteradas(novo.entregas, anterior) == [f"{ENTE}:{ANO}"]


def test_coleta_siconfi_somente_se_mudou(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-TMP-02 (exceção de 25/11/2026) e RN-VPU-06: publica uma vez; sem entrega nova, não coleta de novo."""
    from observatorio import coleta

    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "dados" / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    monkeypatch.setattr(siconfi, "anos_da_serie", lambda agora=None: (2018, 2023, ANO))
    primeira = coleta.executar_siconfi(True, buscador())
    assert primeira["situacao"] == "aprovado", primeira
    segunda = coleta.executar_siconfi(True, buscador())
    assert segunda["situacao"] == "sem_mudanca"
    # Pacote publicado antes da CFEM declarada (sem os indicadores novos): coleta mesmo sem entrega nova.
    publicado = tmp_path / "dados" / "publicado"
    versao = json.loads((publicado / "pacote.json").read_text(encoding="utf-8"))["versao"]
    caminho = publicado / "versoes" / versao / "qualidade-siconfi.json"
    antigo = json.loads(caminho.read_text(encoding="utf-8"))
    antigo["indicadores"] = [i for i in antigo["indicadores"] if i.startswith("despesa_funcao_")]
    caminho.write_text(json.dumps(antigo), encoding="utf-8")
    assert coleta.executar_siconfi(True, buscador())["situacao"] != "sem_mudanca"
    relatorio = json.loads(Path(str(primeira["relatorio"])).read_text(encoding="utf-8"))
    bruto = Path(str(primeira["bruto"]))
    assert (bruto / "indice.json").is_file() and (bruto / "entregas" / "indice.json").is_file()
    assert relatorio["conferencia"]["paga"]["conferidos"] == 1


def test_indicador_novo_coleta_uma_vez_e_volta_a_sem_mudanca(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-TMP-02, RN-IND-14 (26/12/2026): o parcial sem os impostos publica de novo uma vez, sem entrega nova."""
    from observatorio import coleta

    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "dados" / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    monkeypatch.setattr(siconfi, "anos_da_serie", lambda agora=None: (2018, 2023, ANO))
    with monkeypatch.context() as antes:
        antes.setattr(validacao, "percentual_impostos", lambda lote, receitas: ([], {}))
        assert coleta.executar_siconfi(True, buscador())["situacao"] == "aprovado"
    segunda = coleta.executar_siconfi(True, buscador())
    assert segunda["situacao"] == "aprovado", segunda
    assert coleta.executar_siconfi(True, buscador())["situacao"] == "sem_mudanca"


def test_alerta_de_grupo_chega_ao_relatorio_da_coleta(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-VPU-02: o relatório da execução registra a média que sumiu na publicação."""
    from dataclasses import replace

    from observatorio import coleta

    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "dados" / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    monkeypatch.setattr(siconfi, "anos_da_serie", lambda agora=None: (2023, ANO))
    primeira = coleta.executar_siconfi(buscar=buscador())
    assert primeira["situacao"] == "aprovado"

    validar_original = validacao.validar

    def sem_medias(lote: LoteDespesa, anterior: dict[str, object] | None = None) -> Resultado:
        resultado = validar_original(lote, anterior)
        return replace(
            resultado,
            observacoes=tuple(o for o in resultado.observacoes if o.nivel_territorial != "grupo"),
        )

    monkeypatch.setattr(validacao, "validar", sem_medias)
    segunda = coleta.executar_siconfi(buscar=buscador())
    assert segunda["situacao"] == "aprovado"
    relatorio = json.loads(Path(str(segunda["relatorio"])).read_text(encoding="utf-8"))
    assert any(alerta["tipo"] == "media_ausente" for alerta in relatorio["alertas_grupos"])


def test_linha_da_msc_sem_funcao_marca_so_a_paga(tmp_path: Path) -> None:
    """RN-FNT-04: caso real de 25/11/2026 (São Domingos do Araguaia, 2019), uma linha da conta paga sem
    função nem subfunção. Não é layout novo: a paga daquele município e ano sai `divergente`."""

    def sem_funcao(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "msc_orcamentaria":
            return itens
        paga = next(i for i in itens if i["conta_contabil"] == siconfi.CONTA_PAGA_MSC)
        extra = {**paga, "funcao": None, "subfuncao": None, "natureza_despesa": None, "valor": 1000.0}
        return [*itens, extra]

    resultado = validacao.validar(coletar(tmp_path, sem_funcao))
    assert resultado.aprovado
    assert _marcas(resultado) == {
        "empenhada": {"conferido"},
        "liquidada": {"conferido"},
        "paga": {"divergente"},
    }
    fora = resultado.relatorio["nao_conferidos"]
    assert isinstance(fora, list)
    assert any("sem_funcao: ausente na DCA, 1000.00" in d for d in fora[0]["diferencas"])


def test_http_429_espera_e_tenta_de_novo(monkeypatch: pytest.MonkeyPatch) -> None:
    """RN-FON-13: o limite de ritmo do SICONFI (HTTP 429) não derruba a coleta; espera o Retry-After."""
    from email.message import Message
    from urllib.error import HTTPError

    esperas: list[float] = []
    respostas: list[object] = []

    class Resposta:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b'{"items": [], "hasMore": false}'

    def abrir(requisicao: object, timeout: float) -> Resposta:
        respostas.append(requisicao)
        if len(respostas) <= 2:
            cabecalho = Message()
            cabecalho["Retry-After"] = "7" if len(respostas) == 1 else ""
            raise HTTPError("https://siconfi", 429, "Too Many Requests", cabecalho, None)
        return Resposta()

    monkeypatch.setattr(siconfi, "urlopen", abrir)
    monkeypatch.setattr("observatorio.fontes.siconfi.time.sleep", esperas.append)
    assert siconfi.buscar_http("https://siconfi") == b'{"items": [], "hasMore": false}'
    assert esperas == [7.0, 30.0]  # Retry-After e, sem ele, 15 s dobrando

    def sempre_429(requisicao: object, timeout: float) -> Resposta:
        raise HTTPError("https://siconfi", 429, "Too Many Requests", Message(), None)

    monkeypatch.setattr(siconfi, "urlopen", sempre_429)
    with pytest.raises(ValueError, match="HTTP 429"):
        siconfi.buscar_http("https://siconfi")

    # Conexão fechada sem resposta (RemoteDisconnected) e resposta incompleta também são repetidas.
    from http.client import IncompleteRead, RemoteDisconnected

    quedas: list[Exception] = [RemoteDisconnected("fechou"), IncompleteRead(b"")]
    esperas.clear()

    def cai_duas_vezes(requisicao: object, timeout: float) -> Resposta:
        if quedas:
            raise quedas.pop(0)
        return Resposta()

    monkeypatch.setattr(siconfi, "urlopen", cai_duas_vezes)
    assert siconfi.buscar_http("https://siconfi") == b'{"items": [], "hasMore": false}'
    assert esperas == [5, 10]

    def sempre_cai(requisicao: object, timeout: float) -> Resposta:
        raise RemoteDisconnected("fechou")

    monkeypatch.setattr(siconfi, "urlopen", sempre_cai)
    with pytest.raises(ValueError, match="inacessível"):
        siconfi.buscar_http("https://siconfi")
