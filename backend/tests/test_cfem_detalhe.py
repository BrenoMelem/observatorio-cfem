"""CFEM arrecadada por substância e titular (D4 de 23/12/2026; RN-CFE-18, RN-CFE-28, RN-VPU-07)."""

import csv
import io
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from observatorio.api.services.dimensoes import agregar_anos
from observatorio.fontes.anm_autuacao import nomes_por_cnpj
from observatorio.fontes.cfem_arrecadacao import CABECALHO, converter
from observatorio.modelo.lote import Lote, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.publicacao.pacote import publicar
from observatorio.validacao.cfem_detalhe import INDICADOR, SEM_TITULAR, acrescentar, nome_do_titular

FIXTURES = Path(__file__).parent / "fixtures" / "anm"
RECORTE = FIXTURES / "arrecadacao-estimada.csv"
AUTUACAO = FIXTURES / "autuacao-nomes.csv"
ELDORADO = "1502954"
VALE = "33592510000154"
GRANITO = "05212138000178"


def _aprovado(lote: Lote) -> Resultado:
    """A arrecadação do recorte como se tivesse passado na conferência com a tabela da ANM."""
    observacoes = tuple(o.model_copy(update={"estado_validacao": "validado"}) for o in lote.observacoes)
    return Resultado(True, observacoes, (), {})


def _detalhe(resultado: Resultado) -> list[Observacao]:
    return [o for o in resultado.observacoes if o.indicador == INDICADOR]


def _csv(pasta: Path, linhas: list[tuple[str, str, str, str]]) -> Path:
    """CSV sintético no layout da ANM: (mês, CPF_CNPJ, substância, valor), em Eldorado do Carajás, 2020."""
    saida = io.StringIO()
    escritor = csv.writer(saida, quoting=csv.QUOTE_ALL)
    escritor.writerow(CABECALHO)
    for mes, documento, substancia, valor in linhas:
        campos = ["2020", mes, "1", "2020", "PJ", documento, substancia, "PA", ELDORADO, "ELDORADO"]
        escritor.writerow([*campos, "0", "t", valor, "2020-01-01"])
    caminho = pasta / "sintetico.csv"
    caminho.write_bytes(saida.getvalue().encode("latin-1"))
    return caminho


def test_nomes_do_recorte_real_das_autuacoes(tmp_path: Path) -> None:
    """RN-CFE-18, RN-VPU-04: nome sem o preenchimento, aspas soltas toleradas, CPF fora, layout novo falha."""
    nomes = nomes_por_cnpj(AUTUACAO)
    assert "VALE" in nomes[VALE].upper()
    assert nomes["01101535000111"] == 'EMPRESA DE MINERAÇÃO VEND"AGUA LTDA'
    assert all(len(c) == 14 and n == " ".join(n.split()) for c, n in nomes.items())
    texto = AUTUACAO.read_bytes().decode("latin-1")
    alterado = tmp_path / "alterado.csv"
    alterado.write_bytes(texto.replace("NomeTitular", "Titular", 1).encode("latin-1"))
    with pytest.raises(ValueError, match="colunas alteradas"):
        nomes_por_cnpj(alterado)
    alterado.write_bytes((texto + '"só";"três";"campos"\n').encode("latin-1"))
    with pytest.raises(ValueError, match="quantidade de colunas"):
        nomes_por_cnpj(alterado)


def test_rotulo_do_titular() -> None:
    """D4: nome com CNPJ, só o CNPJ, pessoa física com o CPF mascarado e titular não informado."""
    assert nome_do_titular(VALE, {VALE: "VALE S.A."}) == "VALE S.A. (33.592.510/0001-54)"
    assert nome_do_titular(VALE, {}) == "33.592.510/0001-54"
    assert nome_do_titular("***242965**", {}) == "Pessoa física (***242965**)"
    assert nome_do_titular(SEM_TITULAR, {}) == "Titular não informado"


def test_recorte_real_fecha_com_a_arrecadada(tmp_path: Path) -> None:
    """RN-CFE-28, RN-VPU-07: uma linha por substância e titular; a soma do mês é a da CFEM arrecadada."""
    lote = converter(RECORTE, tmp_path)
    resultado = acrescentar(_aprovado(lote), lote, {GRANITO: "EMPRESA X"})
    dezembro = {(o.substancia, o.titular_id): o.valor for o in _detalhe(resultado) if o.ano == 2017}
    assert dezembro == {
        ("GRANITO", GRANITO): Decimal("5996.04"),
        ("ARGILA", "02921841000167"): Decimal("209.37"),
    }
    for total in lote.observacoes:
        partes = [o for o in _detalhe(resultado) if (o.ano, o.mes) == (total.ano, total.mes)]
        assert sum(Decimal(str(o.valor)) for o in partes) == total.valor
        assert {o.estado_validacao for o in partes} == {"validado"}
    relatorio = resultado.relatorio["cfem_detalhada"]
    assert isinstance(relatorio, dict)
    assert relatorio["fora_da_publicacao"] == [] and relatorio["cnpjs_com_nome"] == 1


def test_agrupa_minerio_de_e_marca_titular_vazio(tmp_path: Path) -> None:
    """RN-CFE-28: só o prefixo MINÉRIO DE é retirado; o documento vazio não some da soma."""
    linhas = [
        ("1", VALE, "MINÉRIO DE FERRO", "10,50"),
        ("1", VALE, "FERRO", "1,25"),
        ("1", "", "GRANITO P/ BRITA", "2,00"),
    ]
    lote = converter(_csv(tmp_path, linhas), tmp_path / "bruto")
    assert {(o.substancia, o.titular_id): o.valor for o in lote.detalhe} == {
        ("FERRO", VALE): Decimal("11.75"),
        ("GRANITO P/ BRITA", SEM_TITULAR): Decimal("2.00"),
    }


def test_tipo_do_titular_e_o_da_coluna_da_anm(tmp_path: Path) -> None:
    """RN-CFE-18 (30/12/2026): vale `Tipo_PF_PJ`, mesmo sem documento; marca vazia ou tipos misturados ficam sem tipo."""
    linhas = [("1", "", "FERRO", "2,00"), ("2", "***123456**", "FERRO", "3,00"), ("3", "-", "FERRO", "4,00")]
    linhas += [("4", "", "FERRO", "5,00"), ("4", "", "FERRO", "6,00")]
    caminho = _csv(tmp_path, linhas)
    partes = caminho.read_bytes().split(b'"PJ"')
    marcas = [b'"PJ"', b'"PF"', b'"-"', b'"PJ"', b'"PF"']
    caminho.write_bytes(
        partes[0] + b"".join(marca + parte for marca, parte in zip(marcas, partes[1:], strict=True))
    )
    detalhe = converter(caminho, tmp_path / "bruto").detalhe
    assert {o.mes: o.titular_tipo for o in detalhe} == {1: "juridica", 2: "fisica", 3: None, 4: None}
    assert [o.valor for o in detalhe if o.mes == 4] == [Decimal("11.00")]


def test_distingue_zeros_na_arrecadacao_e_no_detalhe(tmp_path: Path) -> None:
    """RN-CFE-11 e RN-MOD-12: presença de zero, arredondamento e cancelamento têm origens diferentes."""
    bruto = _csv(
        tmp_path,
        [
            ("1", VALE, "FERRO", "0,00"),
            ("2", VALE, "FERRO", "0,0001"),
            ("3", VALE, "FERRO", "0,01"),
            ("3", VALE, "FERRO", "-0,01"),
        ],
    )
    lote = converter(bruto, tmp_path / "bruto")
    detalhe = _detalhe(acrescentar(_aprovado(lote), lote, {}))
    esperado = {1: "zero real", 2: "zero arredondado", 3: "zero calculado"}
    assert {o.mes: o.natureza_valor for o in lote.observacoes} == esperado
    assert {o.mes: o.natureza_valor for o in detalhe} == esperado


def test_soma_diferente_fica_fora_e_lote_reprovado_nao_muda(tmp_path: Path) -> None:
    """RN-VPU-07, RN-VPU-01: trava por município e mês; sem arrecadação aprovada não há detalhe."""
    lote = converter(RECORTE, tmp_path)
    primeira = lote.detalhe[0]
    adulterada = primeira.model_copy(update={"valor": Decimal(str(primeira.valor)) + Decimal("0.01")})
    resultado = acrescentar(_aprovado(lote), replace(lote, detalhe=(adulterada, *lote.detalhe[1:])), {})
    assert {o.ano for o in _detalhe(resultado)} == {2018}
    relatorio = resultado.relatorio["cfem_detalhada"]
    assert isinstance(relatorio, dict) and len(relatorio["fora_da_publicacao"]) == 1
    reprovado = Resultado(False, (), ("erro",), {})
    assert acrescentar(reprovado, lote, {}) is reprovado


def test_total_anual_usa_os_meses_do_municipio(tmp_path: Path) -> None:
    """RN-CFE-05: titular que só pagou em um mês tem total anual se o município tem os 12 meses."""
    linhas = [(str(m), VALE, "FERRO", "1,00") for m in range(1, 13)] + [("3", GRANITO, "GRANITO", "5,00")]
    lote = converter(_csv(tmp_path, linhas), tmp_path / "bruto")
    detalhe = _detalhe(acrescentar(_aprovado(lote), lote, {}))
    anuais, notas = agregar_anos(detalhe)
    assert {(o.titular_id, o.valor, o.mes) for o in anuais} == {
        (VALE, Decimal("12.00"), None),
        (GRANITO, Decimal("5.00"), None),
    }
    assert notas == []
    anuais, notas = agregar_anos([o for o in detalhe if o.mes != 12])
    assert anuais == [] and len(notas) == 1 and "ano incompleto" in notas[0]


def test_publica_serve_e_aceita_correcao_do_titular(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-02, RN-ENT-05: a API serve os campos; CNPJ corrigido pela ANM não é a série encolher; mês sumido é."""
    from observatorio.api.main import app

    publicado = tmp_path / "publicado"
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(publicado))
    lote = converter(RECORTE, tmp_path)
    resultado = acrescentar(_aprovado(lote), lote, nomes_por_cnpj(AUTUACAO))
    publicar(resultado, publicado, manifesto)
    cliente = TestClient(app)
    corpo = cliente.get("/api/v1/dimensoes/economica", params={"indicador": INDICADOR}).json()
    assert len(corpo["dados"]) == len(_detalhe(resultado))
    assert {o["substancia"] for o in corpo["dados"] if o["ano"] == 2017} == {"GRANITO", "ARGILA"}
    assert any("detalhada" in n for n in corpo["notas"])
    texto = cliente.get("/api/v1/dimensoes/economica.csv", params={"indicador": INDICADOR}).text
    linhas = list(csv.DictReader(io.StringIO(texto.lstrip("\ufeff")), delimiter=";"))
    assert {ln["titular_id"] for ln in linhas} >= {GRANITO}

    corrigidas = tuple(
        o.model_copy(update={"titular_id": VALE, "titular_nome": "corrigido"})
        if o.titular_id == "02921841000167"
        else o
        for o in resultado.observacoes
    )
    publicar(replace(resultado, observacoes=corrigidas), publicado, manifesto)
    antes = json.loads((publicado / "pacote.json").read_text(encoding="utf-8"))
    sem_2017 = tuple(o for o in corrigidas if not (o.indicador == INDICADOR and o.ano == 2017))
    with pytest.raises(ValueError, match="encolheu"):
        publicar(replace(resultado, observacoes=sem_2017), publicado, manifesto)
    assert json.loads((publicado / "pacote.json").read_text(encoding="utf-8")) == antes


def test_campos_vem_juntos(tmp_path: Path) -> None:
    """RN-MOD-03, exceção de 23/12/2026: substância, titular e nome do titular só existem juntos."""
    item = converter(RECORTE, tmp_path).detalhe[0].model_dump()
    with pytest.raises(ValidationError, match="vêm juntos"):
        Observacao.model_validate(item | {"titular_nome": None})
