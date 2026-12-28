"""RN-TMP-18: arquivo das versões dos CSV da ANM, comparação entre edições e CLI do arquivamento."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from observatorio import arquivamento
from observatorio.fontes import arquivo_anm
from observatorio.fontes.arquivo_anm import ARQUIVOS, Cabecalhos, arquivar, comparar, resumir, texto_markdown

AMOSTRA = Path(__file__).parent / "fixtures" / "cfem-arrecadacao-real.csv"
CABECALHO = (
    "Ano,Mês,Processo,AnoDoProcesso,Tipo_PF_PJ,CPF_CNPJ,Substância,UF,CodigoMunicipio,Município,"
    "QuantidadeComercializada,UnidadeDeMedida,ValorRecolhido,DataCriacao"
)
VAZIO_DISTRIBUICAO = '"Ano","Valor","CodigoEnte"\n'
VAZIO_AUTUACAO = '"AnoPublicação";"Valor";"Município";"UF"\n'
SEM_CABECALHOS: Cabecalhos = {
    "last_modified": None,
    "etag": None,
    "content_type": None,
    "content_length": None,
}


def _linha(ano: str, mes: str, codigo: str, valor: str) -> str:
    return f'{ano},{mes},P,2010,PJ,X,FERRO,PA,{codigo},M,0,t,"{valor}",2025-01-01 00:00:00'


def _csv(caminho: Path, *linhas: str) -> Path:
    caminho.write_bytes(("\n".join([CABECALHO, *linhas]) + "\n").encode("cp1252"))
    return caminho


def test_amostra_real_tem_as_colunas_esperadas_e_resume_o_recorte() -> None:
    """RN-VPU-04: as colunas que o resumo usa estão no cabeçalho real; o hash vai em maiúsculas."""
    assert arquivo_anm.ler_cabecalho(AMOSTRA, "arrecadacao") == CABECALHO.split(",")
    resumo = resumir(AMOSTRA, "arrecadacao")
    assert resumo["sha256"] == resumo["sha256"].upper() and len(resumo["sha256"]) == 64
    assert resumo["cabecalho"] == CABECALHO
    assert resumo["linhas"] == len(AMOSTRA.read_bytes().splitlines()) - 1
    assert set(resumo["recorte_por_ano"]) == {"2025"}
    assert resumo["recorte_por_ano"]["2025"]["linhas"] > 0


def test_autuacao_recorta_pelo_nome_e_pela_uf(tmp_path: Path) -> None:
    """RN-TER-01: a autuação traz o nome do município; o mesmo nome fora do Pará não entra."""
    arquivo = tmp_path / "autuacao.csv"
    arquivo.write_bytes(
        (
            '"AnoPublicação";"Valor";"Município";"UF"\n'
            '"2024";"10,00";"CANAA DOS CARAJAS";"PA"\n'
            '"2024";"99,00";"Marabá";"MG"\n'
        ).encode("cp1252")
    )
    assert resumir(arquivo, "autuacao")["recorte_por_ano"] == {"2024": {"linhas": 1, "valor": "10.00"}}


def test_comparar_separa_adicionadas_removidas_e_modificadas_no_recorte(tmp_path: Path) -> None:
    """RN-TMP-18: modificada é a linha igual em tudo menos no valor; fora do recorte não aparece."""
    comum = _linha("2024", "2", "1505536", "100,00")
    antigo = _csv(tmp_path / "a.csv", comum, comum, _linha("2024", "3", "1504208", "50,50"))
    novo = _csv(
        tmp_path / "n.csv",
        comum,
        _linha("2024", "3", "1504208", "60,00"),
        _linha("2024", "3", "3550308", "9,00"),
        _linha("2024", "4", "1502152", "7,00"),
    )
    r = comparar("arrecadacao", antigo, novo)
    assert (r["linhas_antigo"], r["linhas_novo"]) == (3, 4)
    assert (r["adicionadas"], r["removidas"], r["modificadas"]) == (2, 1, 1)
    assert r["recorte_removidas"] == {"2024": {"Parauapebas": {"linhas": 1, "valor": "100.00"}}}
    assert r["recorte_adicionadas"] == {"2024": {"Canaã dos Carajás": {"linhas": 1, "valor": "7.00"}}}
    assert r["recorte_modificadas"] == {
        "2024": {"Marabá": {"linhas": 1, "valor_antes": "50.50", "valor_depois": "60.00"}}
    }
    assert "3550308" not in json.dumps(r)
    texto = texto_markdown(r)
    assert "adicionadas 2, removidas 1, modificadas 1" in texto
    assert "| 2024 | Marabá | 1 | 50.50 | 60.00 | 9.50 |" in texto


def test_comparar_nao_pareia_quando_o_cabecalho_mudou(tmp_path: Path) -> None:
    antigo = _csv(tmp_path / "a.csv", _linha("2024", "3", "1504208", "50,00"))
    novo = tmp_path / "n.csv"
    novo.write_bytes(
        (CABECALHO + ",Extra\n" + _linha("2024", "3", "1504208", "60,00") + ",x\n").encode("cp1252")
    )
    r = comparar("arrecadacao", antigo, novo)
    assert r["cabecalho_alterado"] and r["modificadas"] == 0
    assert "O cabeçalho (colunas) mudou" in texto_markdown(r)


def _baixador(conteudo: dict[str, str]) -> arquivo_anm.Baixador:
    def baixar(url: str, destino: Path) -> Cabecalhos:
        vazio = VAZIO_AUTUACAO if destino.stem == "autuacao" else VAZIO_DISTRIBUICAO
        destino.write_bytes(conteudo.get(destino.stem, vazio).encode("cp1252"))
        return {**SEM_CABECALHOS, "last_modified": "x"}

    return baixar


def test_arquivar_so_acrescenta_ao_manifesto_quando_algo_mudou(tmp_path: Path) -> None:
    """RN-TMP-18: vale o SHA-256; sem mudança o manifesto fica intacto."""
    conteudo = {"arrecadacao": CABECALHO + "\n" + _linha("2024", "2", "1505536", "100,00") + "\n"}
    manifesto = tmp_path / "manifesto.json"
    instante = datetime(2026, 12, 5, 4, 0, 1, 234000, tzinfo=UTC)
    r1 = arquivar(tmp_path / "p1", manifesto, _baixador(conteudo), instante=instante)
    assert r1.mudou and set(r1.arquivos_alterados) == set(ARQUIVOS) and r1.tag == "anm-2026-12-05-0400"
    entrada = json.loads(manifesto.read_text(encoding="utf-8"))[0]
    assert entrada["coletado_em"] == "2026-12-05T04:00:01.234Z" and entrada["release"] == r1.tag
    assert list(entrada["arquivos"]["arrecadacao"])[:5] == [
        "url",
        "last_modified",
        "etag",
        "content_type",
        "content_length",
    ]
    r2 = arquivar(tmp_path / "p2", manifesto, _baixador(conteudo), anterior=tmp_path / "p1")
    assert not r2.mudou and len(json.loads(manifesto.read_text(encoding="utf-8"))) == 1
    assert not (tmp_path / "p2" / "diferencas.md").exists()
    conteudo["arrecadacao"] = CABECALHO + "\n" + _linha("2024", "2", "1505536", "999,00") + "\n"
    r3 = arquivar(tmp_path / "p3", manifesto, _baixador(conteudo), anterior=tmp_path / "p1")
    assert r3.arquivos_alterados == ["arrecadacao"]
    entradas = json.loads(manifesto.read_text(encoding="utf-8"))
    assert len(entradas) == 2 and entradas[1]["arquivos"]["arrecadacao"]["mudou"] is True
    assert entradas[1]["arquivos"]["distribuicao"]["mudou"] is False
    assert entradas[1]["arquivos"]["arrecadacao"]["recorte_por_ano"]["2024"]["valor"] == "999.00"
    assert "removidas 0, modificadas 1" in (tmp_path / "p3" / "diferencas.md").read_text(encoding="utf-8")


def test_baixar_repete_so_a_falha_transitoria(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """RN-TMP-18: rede ou HTTP 5xx tenta de novo com espera; 4xx falha na hora."""
    chamadas: list[str] = []
    esperas: list[float] = []

    def falha_transitoria(url: str, destino: Path, certificado: Path | None) -> Cabecalhos:
        chamadas.append(url)
        if len(chamadas) < 3:
            raise arquivo_anm.ErroTransitorio("HTTP 503")
        return SEM_CABECALHOS

    monkeypatch.setattr(arquivo_anm, "_baixar_uma_vez", falha_transitoria)
    assert arquivo_anm.baixar("u", tmp_path / "x.csv", dormir=esperas.append) == SEM_CABECALHOS
    assert len(chamadas) == 3 and esperas == [2, 5]

    def falha_definitiva(url: str, destino: Path, certificado: Path | None) -> Cabecalhos:
        chamadas.append(url)
        raise OSError("HTTP 403")

    chamadas.clear()
    monkeypatch.setattr(arquivo_anm, "_baixar_uma_vez", falha_definitiva)
    with pytest.raises(OSError, match="403"):
        arquivo_anm.baixar("u", tmp_path / "x.csv", dormir=esperas.append)
    assert len(chamadas) == 1


def test_cli_grava_saidas_do_github(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """O workflow decide pelas saídas `arrecadacao_mudou` e `distribuicao_mudou` quais coletas chama (RN-CFE-10)."""
    conteudo = {"arrecadacao": CABECALHO + "\n" + _linha("2024", "2", "1505536", "1,00") + "\n"}
    baixador = _baixador(conteudo)
    monkeypatch.setattr(arquivamento, "baixar", lambda url, destino, certificado: baixador(url, destino))
    saida = tmp_path / "github_output"
    argumentos = ["--pasta", str(tmp_path / "p"), "--manifesto", str(tmp_path / "m.json")]
    assert arquivamento.main([*argumentos, "--github-output", str(saida)]) == 0
    linhas = saida.read_text(encoding="utf-8").splitlines()
    assert "mudou=true" in linhas and "arrecadacao_mudou=true" in linhas
    assert any(linha.startswith("distribuicao_mudou=") for linha in linhas)
    assert any(linha.startswith("tag=anm-") for linha in linhas)
    saida.unlink()
    assert arquivamento.main([*argumentos, "--github-output", str(saida)]) == 0
    assert saida.read_text(encoding="utf-8").splitlines()[:4] == [
        "mudou=false",
        "arrecadacao_mudou=false",
        "distribuicao_mudou=false",
        "autuacao_mudou=false",
    ]
