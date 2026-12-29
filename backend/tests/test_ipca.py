"""IPCA: leitura, conferência com o Banco Central, coleta e data-base no manifesto (RN-MOD-24, RN-MOD-28, RN-VPU-07).

As amostras são as respostas inteiras do SIDRA e do SGS em 28/12/2026: janeiro de 2003 a novembro de 2026.
"""

import json
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from test_publicacao_cfem import lote_aprovado

from observatorio import coleta
from observatorio.fontes import ipca
from observatorio.modelo.lote import LoteIpca
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.modelo.valor_real import Correcao, nominal_de, tem_valor_real, ultimo_ano_completo
from observatorio.publicacao.montagem import montar
from observatorio.publicacao.pacote import publicar
from observatorio.publicacao.valor_real import completar_manifesto
from observatorio.validacao import ipca as validacao

PASTA = Path(__file__).parent / "fixtures" / "ipca"
SIDRA = (PASTA / "sidra-1737.json").read_bytes()
SGS = (PASTA / "bcb-sgs-433.json").read_bytes()
AGORA = datetime(2026, 12, 28, tzinfo=UTC)
D = Decimal


def busca(sidra: bytes = SIDRA, sgs: bytes = SGS) -> ipca.Buscar:
    return lambda url: sidra if url.startswith(ipca.SIDRA) else sgs


def lote(tmp_path: Path, sidra: bytes = SIDRA, sgs: bytes = SGS) -> LoteIpca:
    return ipca.coletar(tmp_path / "bruto", busca(sidra, sgs), AGORA)


def alterar(funcao: Callable[[Any], object], corpo: bytes) -> bytes:
    dados = json.loads(corpo)
    funcao(dados)
    return json.dumps(dados).encode()


def _serie(dados: Any) -> dict[str, str]:
    serie: dict[str, str] = dados[0]["resultados"][0]["series"][0]["serie"]
    return serie


def test_le_o_numero_indice_com_a_proveniencia(tmp_path: Path) -> None:
    """RN-MOD-28, RN-FON-13: o índice de dezembro de 2025 é o citado na regra; os brutos ficam com URL e hash."""
    lido = lote(tmp_path)
    valores = {(o.ano, o.mes): o.valor for o in lido.observacoes}
    assert (len(valores), min(valores), max(valores)) == (287, (2003, 1), (2026, 11))
    assert valores[2025, 12] == D("7403.29")
    assert {(o.nivel_territorial, o.territorio_id, o.unidade) for o in lido.observacoes} == {
        ("pais", "1", ipca.UNIDADE)
    }
    indice = json.loads((tmp_path / "bruto" / "indice.json").read_text())
    assert indice["arquivos"].keys() == {"sidra-1737.json", "bcb-sgs-433.json"}
    assert "200301-202612" in indice["arquivos"]["sidra-1737.json"]["url"]


@pytest.mark.parametrize(
    "funcao",
    [
        lambda d: d[0].update(variavel="IPCA - Variação mensal"),
        lambda d: d[0].update(unidade="%"),
        lambda d: d[0]["resultados"][0]["series"][0]["localidade"].update(id="15"),
        lambda d: d[0].pop("resultados"),
        lambda d: d.append(d[0]),
        lambda d: _serie(d).update({"202611": "7734.335"}),
        lambda d: _serie(d).update({"202611": "0"}),
        lambda d: _serie(d).update({"2026": "7734.33"}),
    ],
)
def test_layout_novo_do_sidra_falha(tmp_path: Path, funcao: Callable[[Any], object]) -> None:
    """RN-VPU-04: variável, unidade, território ou formato inesperado para a coleta."""
    with pytest.raises(ValueError, match="RN-VPU-04"):
        lote(tmp_path, sidra=alterar(funcao, SIDRA))


@pytest.mark.parametrize(
    "corpo", [b"<html>", b"[]", b'{"erro": 1}', b'[{"data": "2026-11", "valor": "0.1"}]']
)
def test_layout_novo_do_banco_central_falha(tmp_path: Path, corpo: bytes) -> None:
    """RN-VPU-04: a referência ilegível não vira aprovação sem conferência."""
    with pytest.raises(ValueError, match="RN-VPU-04"):
        lote(tmp_path, sgs=corpo)


def test_todos_os_meses_batem_com_o_banco_central(tmp_path: Path) -> None:
    """RN-VPU-07: 286 variações refeitas do índice, iguais às da série 433 em duas casas."""
    resultado = validacao.validar(lote(tmp_path))
    assert resultado.aprovado
    assert len(resultado.observacoes) == 287
    assert {o.estado_validacao for o in resultado.observacoes} == {"validado"}
    assert resultado.relatorio["conferencia"] == {
        "meses_conferidos": 286,
        "ultimo_mes": "2026-11",
        "meses_fora": {},
        "maior_diferenca_pontos": "0.000231",
    }
    assert resultado.relatorio["data_base"] == "2025-12"


def test_mes_divergente_reprova_o_lote(tmp_path: Path) -> None:
    """RN-VPU-07: um índice trocado muda a variação do mês e a do seguinte."""
    trocado = alterar(lambda d: _serie(d).update({"201506": "4500.00"}), SIDRA)
    resultado = validacao.validar(lote(tmp_path, sidra=trocado))
    assert not resultado.aprovado
    assert [e[:12] for e in resultado.erros if "RN-VPU-07" in e] == ["IPCA 2015-06", "IPCA 2015-07"]


def test_lacuna_no_meio_da_serie_reprova(tmp_path: Path) -> None:
    """RN-VPU-05: mês sem índice no meio da série não passa em silêncio."""
    resultado = validacao.validar(
        lote(tmp_path, sidra=alterar(lambda d: _serie(d).update({"201506": "..."}), SIDRA))
    )
    assert not resultado.aprovado
    assert "lacuna entre 2015-05 e 2015-07" in resultado.erros[0]


def test_referencia_que_falta_no_meio_reprova_e_no_fim_espera(tmp_path: Path) -> None:
    """RN-VPU-07: o mês que o Banco Central ainda não tem fica fora; no meio da série, é erro."""
    fim = validacao.validar(lote(tmp_path, sgs=alterar(lambda d: d.pop(), SGS)))
    assert fim.aprovado
    assert max((o.ano, o.mes) for o in fim.observacoes) == (2026, 10)
    meio = validacao.validar(lote(tmp_path, sgs=alterar(lambda d: d.pop(100), SGS)))
    assert not meio.aprovado


def test_data_base_troca_sozinha_com_o_ipca_de_dezembro() -> None:
    """RN-MOD-24, RN-TMP-01: só dezembro do ano com os 12 meses vira data-base."""
    indices = {(a, m): D(100 + m) for a in (2025, 2026) for m in range(1, 13)}
    assert ultimo_ano_completo(indices) == 2026
    del indices[2026, 12]
    assert ultimo_ano_completo(indices) == 2025
    assert ultimo_ano_completo({(2026, 1): D(1)}) is None


def test_fator_do_mes_e_do_ano() -> None:
    """RN-MOD-28: mês pelo próprio índice, ano pela média dos 12; sem índice, sem valor real."""
    indices = {(2025, m): D(100) for m in range(1, 12)} | {(2025, 12): D(112), (2026, 1): D(224)}
    correcao = Correcao(indices, 2025)
    assert correcao.corrigir(D(50), 2025, 1) == D(56)
    assert correcao.corrigir(D(101), 2025, None) == D(112)
    assert correcao.corrigir(D(2), 2026, 1) == D(1)
    assert correcao.corrigir(D(2), 2026, None) is None
    assert "não é o crescimento real do IBGE" in correcao.aviso("pib_ri", 2025, None)
    assert "não é o crescimento" not in correcao.aviso("cfem_arrecadada", 2025, None)


def test_quem_tem_valor_real_sai_da_unidade(manifesto: Path) -> None:
    """RN-MOD-28: todo indicador em reais nominais, e só ele; dólar, percentual, posição e contagem ficam fora."""
    definicoes = json.loads(manifesto.read_text())
    com = {i for i, d in definicoes.items() if tem_valor_real(i, d["unidade"])}
    em_reais = {i for i, d in definicoes.items() if "BRL" in d["unidade"]}
    assert em_reais - com == {i for i in em_reais if i.endswith(("_acumulada", "_periodo"))}
    assert com >= {
        "cfem_arrecadada",
        "cfem_recebida",
        "receita_cfem_declarada",
        "cfem_autuada",
        "despesa_funcao_paga",
        "receita_corrente_bruta",
        "cota_parte_icms",
        "pib",
        "pib_per_capita",
        "investimento_pago_por_habitante_brasil",
    }
    assert not {"preco_cobre", "ipca", "populacao_estimada", "posicao_pib_per_capita_pa"} & com
    assert nominal_de("pib_real") == "pib"
    assert nominal_de("pib") is None


def _parciais(tmp_path: Path, manifesto: Path) -> tuple[Path, Path]:
    cfem, indice = tmp_path / "cfem", tmp_path / "ipca"
    publicar(lote_aprovado(tmp_path), cfem, manifesto)
    publicar(validacao.validar(lote(tmp_path)), indice, manifesto, qualidade="qualidade-ipca.json")
    return cfem, indice


def _manifesto_do_pacote(pasta: Path) -> bytes:
    descricao = DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes())
    return (pasta / "versoes" / descricao.versao / "indicadores.json").read_bytes()


def test_pacote_sem_ipca_sai_como_antes(tmp_path: Path, manifesto: Path) -> None:
    """RN-MOD-26: sem o parcial do IPCA, o manifesto do pacote é o do repositório, byte a byte."""
    cfem, _ = _parciais(tmp_path, manifesto)
    montar([cfem], tmp_path / "publicado", manifesto)
    assert _manifesto_do_pacote(tmp_path / "publicado") == manifesto.read_bytes()


def test_pacote_com_ipca_descreve_cada_valor_real(tmp_path: Path, manifesto: Path) -> None:
    """RN-MOD-25, RN-MOD-28: nominais intactos, e um real por nominal elegível, inclusive o que está sem dados."""
    cfem, indice = _parciais(tmp_path, manifesto)
    pasta = tmp_path / "publicado"
    montar([cfem, indice], pasta, manifesto)
    antes, depois = json.loads(manifesto.read_text()), json.loads(_manifesto_do_pacote(pasta))
    assert {i: d for i, d in depois.items() if i in antes and i != "ipca"} == {
        i: d for i, d in antes.items() if i != "ipca"
    }
    assert depois["ipca"] == antes["ipca"] | {"data_base": "2025-12", "indice_data_base": "7403.29"}
    reais = {i: d for i, d in depois.items() if i not in antes}
    assert {d["nominal"] + "_real" for d in reais.values()} == set(reais)
    assert {d["nominal"] for d in reais.values()} == {
        i for i, d in antes.items() if tem_valor_real(i, d["unidade"])
    }
    assert "investimento_pago_por_habitante_brasil_real" in reais  # sem dados até o primeiro ciclo nacional
    assert reais["pib_real"]["unidade"] == "BRL mil de dezembro de 2025 (IPCA)"
    assert "não é o crescimento real do IBGE" in reais["pib_real"]["metodo"]
    parquets = DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes()).indicadores
    assert set(parquets) == {"cfem_arrecadada", "ipca"}  # os reais são calculados na consulta


def test_indicador_que_ja_usa_o_nome_do_real_e_recusado(tmp_path: Path, manifesto: Path) -> None:
    """RN-MOD-28: um `*_real` escrito à mão no manifesto não é trocado em silêncio."""
    _, indice = _parciais(tmp_path, manifesto)
    descricao = DescricaoPacote.model_validate_json((indice / "pacote.json").read_bytes())
    parquet = (indice / "versoes" / descricao.versao / "ipca.parquet").read_bytes()
    dados = json.loads(manifesto.read_text())
    with pytest.raises(ValueError, match="já definido"):
        completar_manifesto(json.dumps(dados | {"pib_real": dados["ipca"]}).encode(), parquet)


def test_coleta_publica_e_depois_nao_ve_mudanca(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-TMP-02, RN-VPU-03: a segunda coleta igual não publica; a que falha preserva a versão anterior."""
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    primeira = coleta.executar_ipca(True, busca())
    assert (primeira["situacao"], primeira["data_base"]) == ("aprovado", "2025-12")
    ponteiro = (tmp_path / "publicado" / "pacote.json").read_bytes()
    assert coleta.executar_ipca(True, busca())["situacao"] == "sem_mudanca"
    assert coleta.executar_ipca(True, busca(sidra=b"<html>"))["situacao"] == "reprovado"
    assert (tmp_path / "publicado" / "pacote.json").read_bytes() == ponteiro
    menos = alterar(lambda d: _serie(d).pop("202611"), SIDRA)
    assert coleta.executar_ipca(True, busca(sidra=menos))["situacao"] == "reprovado"  # a série não encolhe
    assert (tmp_path / "publicado" / "pacote.json").read_bytes() == ponteiro


def test_mes_esperado_vira_o_ano() -> None:
    """RN-TMP-02: em janeiro, espera-se o IPCA de dezembro, que troca a data-base."""
    assert validacao.mes_esperado(date(2027, 1, 16)) == "2026-12"
    assert validacao.mes_esperado(date(2026, 12, 16)) == "2026-11"
