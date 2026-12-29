"""Autuações da CFEM: leitura, série, médias, publicação e API (RN-CFE-13 a RN-CFE-18, D5 de 25/12/2026)."""

import json
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from observatorio.api.main import app
from observatorio.coleta import executar_cfem_autuacoes
from observatorio.fontes.anm_autuacao import CABECALHO, converter
from observatorio.modelo.observacao import Observacao
from observatorio.validacao.cfem_autuacoes import INDICADORES, validar

ARQUIVO = Path(__file__).parent / "fixtures" / "anm" / "autuacoes.csv"
PARAUAPEBAS, CANAA, MARABA = "1505536", "1502152", "1504208"


def _de(observacoes: tuple[Observacao, ...], indicador: str) -> list[Observacao]:
    return [o for o in observacoes if o.indicador == indicador]


def _sem_linha(destino: Path, inicio: str) -> Path:
    """O recorte sem a autuação cujo processo começa com `inicio`."""
    linhas = ARQUIVO.read_bytes().split(b"\n")
    destino.write_bytes(b"\n".join(x for x in linhas if not x.startswith(f'"{inicio}'.encode())))
    return destino


def test_colunas_esperadas() -> None:
    """RN-VPU-04: a lista das colunas do arquivo real."""
    assert ARQUIVO.read_bytes().split(b"\n")[0].decode("latin-1").strip() == ";".join(
        f'"{c}"' for c in CABECALHO
    )


def test_evento_guarda_o_detalhe_e_usa_o_ano_do_processo() -> None:
    """RN-CFE-13, RN-CFE-14 (exceção), RN-CFE-18: processo, auto, titular e ano de publicação no evento."""
    eventos = {o.processo_cobranca: o for o in _de(validar(converter(ARQUIVO)).observacoes, "cfem_autuacao")}
    assert set(eventos) == {
        "950751/2026",
        "950753/2026",
        "950245/2016",
        "950977/2007",
        "951198/2010",
    }
    vale = eventos["950245/2016"]
    assert (vale.municipio_id, vale.ano, vale.valor) == (PARAUAPEBAS, 2016, Decimal("1037618167.45"))
    assert (vale.numero_auto, vale.ano_publicacao, vale.mes_publicacao) == ("85", 2016, 5)
    assert vale.titular_nome == "VALE S.A. (33.592.510/0001-54)"
    assert vale.conferencia == "sem referência" and "não é pagamento" in str(vale.aviso)
    # Sem ano de publicação, a autuação não fica de fora (RN-CFE-16, exceção de 25/12/2026).
    assert (eventos["950977/2007"].ano, eventos["950977/2007"].ano_publicacao) == (2007, None)
    pessoa = eventos["951198/2010"]
    assert (pessoa.municipio_id, pessoa.numero_auto) == (MARABA, None)
    assert pessoa.titular_nome == "ADELÍCIO PEDRO DA SILVA (***072704**)"


def test_serie_anual_sem_zero_inventado() -> None:
    """RN-CFE-11, RN-MOD-10: soma exata, arredondada no fim; ano e município sem autuação ficam ausentes."""
    serie = {
        (o.municipio_id, o.ano): o.valor for o in _de(validar(converter(ARQUIVO)).observacoes, "cfem_autuada")
    }
    assert serie == {
        (PARAUAPEBAS, 2007): Decimal("600180112.86"),
        (MARABA, 2010): Decimal("1529.09"),
        (PARAUAPEBAS, 2016): Decimal("1037618167.45"),
        (CANAA, 2026): Decimal("4319443217.66"),
        (PARAUAPEBAS, 2026): Decimal("6650571467.54"),
        (None, 2007): Decimal("600180112.86"),
        (None, 2010): Decimal("1529.09"),
        (None, 2016): Decimal("1037618167.45"),
        (None, 2026): Decimal("10970014685.20"),
    }


def test_medias_pelo_nome_do_municipio() -> None:
    """RN-CFE-27, RN-TER-06: o denominador conta os municípios com autuação no ano, na RI, no Pará e no Brasil."""
    medias = {
        (o.nivel_territorial, o.ano, o.categoria): (o.valor, o.municipios_na_media)
        for o in _de(validar(converter(ARQUIVO)).observacoes, "cfem_autuada_media")
    }
    assert medias[("RI", 2026, "com_registro")] == (Decimal("5485007342.60"), 2)
    assert medias[("RI", 2026, "todos")] == (Decimal("914167890.43"), 12)
    assert ("RI", 2026, "com_registro_sem_foco") not in medias  # só o foco foi autuado: ausente, não zero
    assert medias[("estado", 2013, "com_registro")] == (Decimal("66590.40"), 1)  # Barcarena
    assert medias[("pais", 2013, "com_registro")] == (Decimal("38098.09"), 2)  # Barcarena e Branquinha (AL)


def test_ano_invalido_sai_da_serie_e_vai_para_o_relatorio() -> None:
    """RN-CFE-14, RN-VPU-06: o processo com ano 9999 não entra em nenhuma soma e é relatado."""
    resultado = validar(converter(ARQUIVO))
    assert resultado.relatorio["processos_sem_ano_valido"] == ["930830/9999"]
    assert resultado.relatorio["processos_sem_ano_valido_na_ri"] == []
    assert max(o.ano for o in resultado.observacoes) == 2026


def test_linha_identica_reprova(tmp_path: Path) -> None:
    """RN-VPU-11: uma linha repetida bloqueia o lote inteiro."""
    linhas = ARQUIVO.read_bytes().split(b"\n")
    repetido = tmp_path / "repetido.csv"
    repetido.write_bytes(b"\n".join([*linhas[:-1], linhas[1], b""]))
    resultado = validar(converter(repetido))
    assert not resultado.aprovado and not resultado.observacoes
    assert "950751/2026" in resultado.erros[0]


@pytest.mark.parametrize(
    ("antes", "depois", "erro"),
    [(b"NomeTitular", b"Titular", "colunas alteradas"), (b"4319443217,6571", b"R$ 10", "valor inválido")],
)
def test_layout_alterado_falha(tmp_path: Path, antes: bytes, depois: bytes, erro: str) -> None:
    """RN-VPU-04: coluna nova ou valor fora do formato para a leitura."""
    alterado = tmp_path / "alterado.csv"
    alterado.write_bytes(ARQUIVO.read_bytes().replace(antes, depois))
    with pytest.raises(ValueError, match=erro):
        converter(alterado)


def test_coleta_publica_pode_encolher_e_serve_na_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-CFE-15, RN-TMP-02, RN-VPU-03, RN-ENT-05: autuação cancelada sai da série; falha preserva o pacote."""
    publicado = tmp_path / "publicado"
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(publicado))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    assert executar_cfem_autuacoes(ARQUIVO)["situacao"] == "aprovado"
    assert executar_cfem_autuacoes(ARQUIVO, somente_se_mudou=True)["situacao"] == "sem_mudanca"

    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica", params={"indicador": "cfem_autuacao"}).json()
    assert len(corpo["dados"]) == 5 and any("não é valor pago" in n for n in corpo["notas"])
    csv = cliente.get("/api/v1/dimensoes/economica.csv", params={"indicador": "cfem_autuacao"}).text
    assert "processo_cobranca;numero_auto;processo_minerario;ano_publicacao;mes_publicacao" in csv

    menor = _sem_linha(tmp_path / "menor.csv", "950245/2016")
    assert executar_cfem_autuacoes(menor, somente_se_mudou=True)["situacao"] == "aprovado"
    ponteiro = (publicado / "pacote.json").read_bytes()
    assert set(json.loads(ponteiro)["indicadores"]) == set(INDICADORES)
    ruim = tmp_path / "ruim.csv"
    ruim.write_bytes(b"outra coisa\n")
    assert executar_cfem_autuacoes(ruim)["situacao"] == "reprovado"
    assert (publicado / "pacote.json").read_bytes() == ponteiro


def test_edicao_integral_pode_retirar_todas_as_autuacoes_da_ri(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-CFE-15: uma edição válida sem eventos regionais retira os eventos regionais anteriores."""
    publicado = tmp_path / "publicado"
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(publicado))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    assert executar_cfem_autuacoes(ARQUIVO)["situacao"] == "aprovado"
    cabecalho, *linhas = ARQUIVO.read_bytes().splitlines()
    fora_da_ri = (b'"NOVA LIMA"', b'"BARCARENA"')
    nova_edicao = tmp_path / "sem-eventos-na-ri.csv"
    nova_edicao.write_bytes(
        b"\n".join([cabecalho, *(linha for linha in linhas if any(n in linha for n in fora_da_ri))])
    )
    assert executar_cfem_autuacoes(nova_edicao)["situacao"] == "aprovado"
    assert set(json.loads((publicado / "pacote.json").read_bytes())["indicadores"]) == {"cfem_autuada_media"}
    resposta = TestClient(app).get("/api/v1/dimensoes/economica", params={"indicador": "cfem_autuacao"})
    assert resposta.status_code == 200
    assert resposta.json()["dados"] == []
