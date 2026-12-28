"""Pacote ou manifesto ausente, incompleto ou estragado nunca dá 500 (RN-VPU-01, RN-VPU-03).

Cada defeito é aplicado a um pacote íntegro e todas as rotas são pedidas. Aceito: 200, ou 503 com `detail`
curto; `/saude` responde sempre 200.
"""

import io
import json
import shutil
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import polars as pl
import pytest
from fastapi.testclient import TestClient

from contrato.apoio_contrato import arquivo, linha, linhas_pequenas, parquet, ponteiro, trocar_arquivo
from contrato.limites import MAX_BYTES_ERRO
from contrato.rotas import TODAS

Defeito = Callable[[Path], object]
ALVO = "cfem_arrecadada.parquet"


def _escrever(nome: str, conteudo: bytes) -> Defeito:
    return lambda pasta: trocar_arquivo(pasta, nome, conteudo)


def _apagar(nome: str) -> Defeito:
    return lambda pasta: arquivo(pasta, nome).unlink()


def _manifesto(mudar: Callable[[dict[str, object]], object]) -> Defeito:
    def aplicar(pasta: Path) -> None:
        definicoes = json.loads(arquivo(pasta, "indicadores.json").read_bytes())
        trocar_arquivo(pasta, "indicadores.json", json.dumps(mudar(definicoes)).encode())

    return aplicar


def _sem(indicador: str) -> Defeito:
    return _manifesto(lambda d: {k: v for k, v in d.items() if k != indicador})


def _linhas(alvo: str, **campos: object) -> Defeito:
    linhas = [x | campos for x in linhas_pequenas(alvo)]
    return _escrever(f"{alvo}.parquet", parquet(linhas))


def _ano_como_texto(pasta: Path) -> None:
    saida = io.BytesIO()
    pl.read_parquet(arquivo(pasta, ALVO).read_bytes()).with_columns(
        pl.col("ano").cast(pl.String)
    ).write_parquet(saida)
    trocar_arquivo(pasta, ALVO, saida.getvalue())


def _ponteiro(conteudo: str) -> Defeito:
    return lambda pasta: (pasta / "pacote.json").write_text(conteudo, encoding="utf-8")


def _ponteiro_pasta(pasta: Path) -> None:
    (pasta / "pacote.json").unlink()
    (pasta / "pacote.json").mkdir()


def _raiz_e_arquivo(pasta: Path) -> None:
    shutil.rmtree(pasta)
    pasta.write_text("não sou uma pasta", encoding="utf-8")


def _raiz_vazia(pasta: Path) -> None:
    shutil.rmtree(pasta)
    pasta.mkdir()


DETALHE_SEM_VALOR = [
    linha(
        "cfem_arrecadada_detalhada",
        mes=m,
        valor=None,
        natureza_valor="ausente",
        substancia="FERRO",
        titular_id="1",
        titular_nome="A",
    )
    for m in range(1, 13)
]

DEFEITOS: dict[str, Defeito] = {
    "pasta inexistente": lambda p: shutil.rmtree(p),
    "pasta vazia": _raiz_vazia,
    "pasta é um arquivo": _raiz_e_arquivo,
    "sem pacote.json": lambda p: (p / "pacote.json").unlink(),
    "ponteiro vazio": _ponteiro(""),
    "ponteiro não é JSON": _ponteiro("{"),
    "ponteiro é lista": _ponteiro("[]"),
    "ponteiro sem campos": _ponteiro("{}"),
    "ponteiro é uma pasta": _ponteiro_pasta,
    "versão apagada": lambda p: shutil.rmtree(p / "versoes"),
    **{
        f"falta {nome}": _apagar(nome)
        for nome in ("indicadores.json", "consumo_assistente.json", "populacao.json", ALVO)
    },
    "hash divergente": lambda p: arquivo(p, ALVO).write_bytes(b"outro"),
    "manifesto vazio": _escrever("indicadores.json", b""),
    "manifesto é lista": _escrever("indicadores.json", b"[]"),
    "manifesto {}": _escrever("indicadores.json", b"{}"),
    "manifesto binário": _escrever("indicadores.json", b"\xff\xfe\x00"),
    "manifesto muito aninhado": _escrever("indicadores.json", b"[" * 200_000 + b"]" * 200_000),
    "consumo muito aninhado": _escrever("consumo_assistente.json", b"[" * 200_000 + b"]" * 200_000),
    "população muito aninhada": _escrever("populacao.json", b"[" * 200_000 + b"]" * 200_000),
    "método com surrogate isolado": _manifesto(
        lambda d: {**d, "cfem_arrecadada": {"fonte": "f", "metodo": "a\ud800", "limitacoes": "l"}}
    ),
    "indicador com surrogate isolado": _manifesto(
        lambda d: {**d, "\ud800": {"fonte": "f", "metodo": "m", "limitacoes": "l"}}
    ),
    "população com surrogate isolado": _escrever(
        "populacao.json",
        json.dumps([linha("populacao_estimada", valor=1, unidade="habitantes", fonte="\ud800")]).encode(),
    ),
    "CFEM fora de BRL": _linhas("cfem_arrecadada", unidade="USD", valor=1e308),
    "definição sem método": _manifesto(lambda d: {**d, "cfem_arrecadada": {"fonte": "x"}}),
    "sem cfem_arrecadada": _sem("cfem_arrecadada"),
    "sem cfem_arrecadada_detalhada": _sem("cfem_arrecadada_detalhada"),
    "sem pib_per_capita": _sem("pib_per_capita"),
    "sem populacao_estimada": _sem("populacao_estimada"),
    "indicador a mais no manifesto": _manifesto(
        lambda d: {**d, "novo": {"fonte": "f", "metodo": "m", "limitacoes": "l"}}
    ),
    "consumo inválido": _escrever("consumo_assistente.json", b"[1]"),
    "população inválida": _escrever("populacao.json", b"{}"),
    "parquet corrompido": _escrever(ALVO, b"nao sou parquet"),
    "parquet vazio": _escrever(ALVO, b""),
    "ano como texto": _ano_como_texto,
    "mês 13": _linhas("cfem_arrecadada", mes=13),
    "indicador trocado": _linhas("cfem_arrecadada", indicador="pib_municipal"),
    "linhas duplicadas": _escrever(ALVO, parquet([linha("cfem_arrecadada", mes=1)] * 2)),
    "data de atualização inválida": _linhas("cfem_arrecadada", atualizado_em="ontem"),
    "edição com data impossível": _linhas("cfem_arrecadada", edicao_fonte="DCA 2026-99-99T00:00:00"),
    "edição só com dígito sobrescrito": _linhas("cfem_arrecadada", edicao_fonte="²"),
    "detalhe de um ano inteiro sem valor": _escrever(
        "cfem_arrecadada_detalhada.parquet", parquet(DETALHE_SEM_VALOR)
    ),
    "valor enorme": _linhas("cfem_arrecadada", valor=Decimal("9" * 35 + ".00")),
}


def _pedir_tudo(cliente: TestClient) -> list[str]:
    falhas = []
    for url in (*TODAS, "/api/v1/dimensoes/economica?periodicidade=anual"):
        resposta = cliente.get(url)
        aceitos = (200,) if url == "/saude" else (200, 503)
        if resposta.status_code not in aceitos:
            falhas.append(f"{url}: {resposta.status_code}")
        elif resposta.status_code == 503:
            assert set(resposta.json()) == {"detail"}
            assert len(resposta.content) <= MAX_BYTES_ERRO, url
    return falhas


@pytest.mark.parametrize("defeito", DEFEITOS)
def test_defeito_no_pacote_nunca_da_500(pasta: Path, cliente: TestClient, defeito: str) -> None:
    DEFEITOS[defeito](pasta)
    assert _pedir_tudo(cliente) == []


@pytest.mark.parametrize("defeito", DEFEITOS)
def test_defeito_depois_de_servir_nunca_da_500(pasta: Path, cliente: TestClient, defeito: str) -> None:
    """O pacote estraga com a API já no ar e a versão anterior na memória."""
    assert cliente.get("/api/v1/dimensoes/economica").status_code == 200
    DEFEITOS[defeito](pasta)
    assert _pedir_tudo(cliente) == []
    assert _pedir_tudo(cliente) == []


def test_sem_manifesto_diz_o_motivo(pasta: Path, cliente: TestClient) -> None:
    """RN-VPU-03: o erro é 503 e nomeia o que falta."""
    _sem("cfem_arrecadada")(pasta)
    resposta = cliente.get("/api/v1/dimensoes/economica")
    assert resposta.status_code == 503
    assert "cfem_arrecadada" in resposta.json()["detail"]
    assert ponteiro(pasta).versao


def test_ano_do_detalhe_sem_valor_fica_fora_da_soma_com_nota(pasta: Path, cliente: TestClient) -> None:
    """RN-CFE-05, RN-CFE-07: valor ausente não vira zero nem total anual."""
    DEFEITOS["detalhe de um ano inteiro sem valor"](pasta)
    corpo = cliente.get(
        "/api/v1/dimensoes/economica?periodicidade=anual&indicador=cfem_arrecadada_detalhada"
    ).json()
    assert corpo["dados"] == []
    assert any("cfem_arrecadada_detalhada 1505536/2025: ano incompleto" in n for n in corpo["notas"])


def test_edicao_estranha_nao_esconde_a_edicao_datada(pasta: Path, cliente: TestClient) -> None:
    """RN-ENT-04: a edição com data impossível é comparada como texto; a datada mais recente continua valendo."""
    boa, ruim = "DCA HO 2026-08-18T00:00:00", "DCA HO 2026-99-99T00:00:00"
    linhas = [linha("cfem_arrecadada", mes=m, edicao_fonte=e) for m, e in ((1, ruim), (2, boa), (3, "²"))]
    trocar_arquivo(pasta, ALVO, parquet(linhas))
    corpo = cliente.get("/api/v1/dimensoes/economica?indicador=cfem_arrecadada").json()
    assert corpo["metadados"]["cfem_arrecadada"]["edicao"] == boa


# Status, econômica, social e agregação da arrecadada. Fora daqui, o defeito invalida o pacote: tudo 503.
ESPERADO: dict[str, tuple[int, int, int, int]] = {
    "manifesto {}": (200, 503, 503, 503),
    "sem cfem_arrecadada": (200, 503, 200, 503),
    "sem cfem_arrecadada_detalhada": (200, 503, 200, 200),
    "sem pib_per_capita": (200, 503, 200, 200),
    "sem populacao_estimada": (200, 200, 503, 200),
    "data de atualização inválida": (503, 503, 200, 503),
    **dict.fromkeys(
        (
            "indicador a mais no manifesto",
            "edição com data impossível",
            "edição só com dígito sobrescrito",
            "detalhe de um ano inteiro sem valor",
            "valor enorme",
        ),
        (200, 200, 200, 200),
    ),
}


@pytest.mark.parametrize("defeito", DEFEITOS)
def test_defeito_tem_o_status_esperado(pasta: Path, cliente: TestClient, defeito: str) -> None:
    """RN-VPU-01: conteúdo estragado não é servido como bom, e `/saude` conta a mesma história."""
    DEFEITOS[defeito](pasta)
    rotas = ("indicadores/status", "dimensoes/economica", "dimensoes/social", "agregacoes/cfem_arrecadada")
    obtido = tuple(cliente.get(f"/api/v1/{rota}").status_code for rota in rotas)
    assert obtido == ESPERADO.get(defeito, (503, 503, 503, 503))
    saude = cliente.get("/saude").json()["estado"]
    assert saude == ("pronto" if defeito in ESPERADO else "publicacao_invalida")


def test_panico_do_polars_responde_503_e_nao_rele_a_cada_pedido(
    pasta: Path, cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Parquet com bytes trocados pode dar pânico no polars, que não é `Exception` (visto em 26/12/2026)."""
    leituras = []

    def panico(_: object) -> None:
        leituras.append(1)
        raise pl.exceptions.PanicException("index out of bounds")

    monkeypatch.setattr(pl, "read_parquet", panico)
    assert _pedir_tudo(cliente) == []
    assert cliente.get("/saude").json()["estado"] == "publicacao_invalida"
    assert len(leituras) == 1


def test_participacao_enorme_na_agregacao_nao_da_500(pasta: Path, cliente: TestClient) -> None:
    """RN-MOD-17: base minúscula dá participação com mais de 28 dígitos."""
    municipais = [
        linha(
            "cfem_estimada", mes=m, categoria="municipio", categoria_nome="Município", valor=Decimal(10) ** 33
        )
        for m in range(1, 13)
    ]
    para = linha(
        "cfem_estimada",
        municipio_id=None,
        municipio_nome=None,
        nivel_territorial="estado",
        territorio_id="15",
        territorio_nome="Pará",
        categoria="municipio",
        categoria_nome="Município",
        valor=Decimal("0.01"),
    )
    trocar_arquivo(pasta, "cfem_estimada.parquet", parquet([*municipais, para]))
    resposta = cliente.get("/api/v1/agregacoes/cfem_estimada?categoria=municipio&base=para")
    assert resposta.status_code == 200, resposta.text
    assert Decimal(resposta.json()["dados"][0]["participacao"]) == Decimal(12) * 10**37
