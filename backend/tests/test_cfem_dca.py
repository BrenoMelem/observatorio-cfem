"""CFEM declarada na DCA de 2013 a 2018, em indicador próprio (RN-CFE-24, decisão do mantenedor de 28/12/2026).

Usa a DCA real de Marabá, Parauapebas, Bom Jesus do Tocantins, Palestina do Pará e São João do Araguaia
(`fixtures/siconfi/dca-ic-cfem.json`) e, como referência, os valores do arquivo de distribuição da ANM nesses anos.
"""

import io
import json
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import polars as pl
import pytest
from fastapi.testclient import TestClient
from test_siconfi import FIXTURES, buscador

from observatorio.api.main import app
from observatorio.fontes import siconfi, siconfi_cfem
from observatorio.fontes import siconfi_receitas as receitas
from observatorio.modelo.lote import LoteDespesa
from observatorio.modelo.observacao import Observacao
from observatorio.publicacao import contas_prontas, derivados
from observatorio.publicacao.montagem import montar
from observatorio.publicacao.pacote import escrever_parquet, publicar
from observatorio.validacao import siconfi as validacao

DCA: dict[str, list[dict[str, Any]]] = json.loads((FIXTURES / "dca-ic-cfem.json").read_text(encoding="utf-8"))
PARAUAPEBAS, MARABA, BOM_JESUS = "1505536", "1504208", "1501576"
PALESTINA, SAO_JOAO = "1505494", "1507508"
CFEM, PERCENTUAL = receitas.INDICADOR_CFEM_DCA, contas_prontas.PERCENTUAL_CFEM_DCA
ANM = {(MARABA, 2013): "12763713,53", (MARABA, 2018): "77730419,08", (PARAUAPEBAS, 2016): "186616604,75"}


def _distribuicao(pasta: Path) -> Path:
    """O total anual da ANM de cada município, no layout do arquivo de distribuição, com uma linha de afetado."""
    linhas = [f'"{a}","Município","{c}","Produtor","{v}"' for (c, a), v in ANM.items()]
    linhas.append(f'"2013","Município","{MARABA}","Afetado","5000000,00"')
    texto = '"Ano","Ente","CodigoEnte","TipoDistribuição","Valor"\n' + "\n".join(linhas) + "\n"
    caminho = pasta / "distribuicao.csv"
    caminho.write_bytes(texto.encode("latin-1"))
    return caminho


def _coletar(pasta: Path, com_anm: bool = True) -> tuple[LoteDespesa, list[str]]:
    """Coleta de 2013 a 2018 com a DCA I-C real e o resto vazio; devolve também as URLs pedidas."""
    vazio, pedidas = buscador(), []

    def buscar(url: str) -> bytes:
        pedidas.append(url)
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        chave = f"{q.get('id_ente')}:{q.get('an_exercicio')}"
        if q.get("no_anexo", "").endswith("Anexo I-C") and chave in DCA:
            return json.dumps({"items": DCA[chave], "hasMore": False}).encode()
        return vazio(url)

    municipios = (BOM_JESUS, MARABA, PALESTINA, PARAUAPEBAS, SAO_JOAO)
    lote = siconfi.coletar(
        pasta / "bruto",
        buscar,
        anos=range(2013, 2019),
        municipios=municipios,
        entregas=(),
        uf_comparacao=None,
        distribuicao_anm=_distribuicao(pasta) if com_anm else None,
        ano_corrente=2026,
    )
    return lote, pedidas


def _publicadas(lote: LoteDespesa) -> dict[tuple[str | None, int], Observacao]:
    return {(o.municipio_id, o.ano): o for o in validacao.validar(lote).observacoes if o.indicador == CFEM}


@pytest.mark.parametrize(
    ("chave", "valor", "conta"),
    [
        (f"{MARABA}:2013", "12763712.65", "1.7.2.1.22.20.00"),  # 2013: coluna "Receitas Realizadas"
        (f"{PARAUAPEBAS}:2016", "186616603.85", "1.7.2.1.22.20.00"),
        (f"{PARAUAPEBAS}:2018", "400551963.89", "1.7.1.8.02.2.0"),
        (f"{MARABA}:2018", "76420659.38", "1.7.2.8.02.2.0"),  # transferência dos Estados
    ],
)
def test_valor_e_conta_de_cada_periodo(chave: str, valor: str, conta: str) -> None:
    """RN-CFE-24: a conta sai do nome, e o valor diz qual foi; petróleo e recursos hídricos não entram."""
    extraido = receitas.extrair_dca(DCA[chave], [], int(chave.split(":")[1]))
    assert (extraido.valores[CFEM], extraido.contas[CFEM]) == (Decimal(valor), conta)
    assert "não ligue as duas séries" in extraido.avisos[CFEM]


def test_uniao_e_estados_somam() -> None:
    """RN-CFE-24: um município com as duas contas tem a soma, e as duas em `conta_contabil`."""
    da_uniao = next(i for i in DCA[f"{PARAUAPEBAS}:2018"] if i["cod_conta"] == "RO1.7.1.8.02.2.0")
    extraido = receitas.extrair_dca([*DCA[f"{MARABA}:2018"], {**da_uniao, "valor": 1.5}], [], 2018)
    assert extraido.valores[CFEM] == Decimal("76420660.88")
    assert extraido.contas[CFEM] == "1.7.1.8.02.2.0 + 1.7.2.8.02.2.0"


@pytest.mark.parametrize("chave", [f"{BOM_JESUS}:2013", f"{SAO_JOAO}:2017"])
def test_sem_conta_com_o_nome_fica_ausente(chave: str) -> None:
    """RN-MOD-10: só a conta genérica (1.7.2.1.22.90.00) não é CFEM; o município fica ausente, nunca zero."""
    assert any(i["cod_conta"] == "RO1.7.2.1.22.90.00" for i in DCA[chave])
    extraido = receitas.extrair_dca(DCA[chave], [], int(chave.split(":")[1]))
    assert CFEM not in extraido.valores
    assert extraido.ausentes[CFEM] == "sem conta de cota-parte da CFEM na DCA Anexo I-C"


def test_so_antes_de_2019() -> None:
    """RN-CFE-24 (28/12/2026): de 2019 em diante o indicador não existe, nem como ausência."""
    extraido = receitas.extrair_dca(DCA[f"{PARAUAPEBAS}:2018"], [], 2019)
    assert CFEM not in extraido.valores | extraido.ausentes


def test_conta_repetida_tira_so_a_cfem() -> None:
    """RN-VPU-11: a mesma conta com dois valores deixa a CFEM ausente, com o motivo."""
    itens = DCA[f"{MARABA}:2018"]
    repetida = next(i for i in itens if i["cod_conta"] == "RO1.7.2.8.02.2.0")
    extraido = receitas.extrair_dca([*itens, {**repetida, "valor": 1.0}], [], 2018)
    assert "RN-VPU-11" in extraido.ausentes[CFEM]
    assert receitas.INDICADOR_BRUTA in extraido.valores
    identica = receitas.extrair_dca([*itens, repetida], [], 2018)
    assert identica.valores[CFEM] == Decimal("76420659.38")


def test_conferencia_com_a_anm(tmp_path: Path) -> None:
    """RN-VPU-07, RN-CFE-24: até R$ 1 ou 0,5% do que a ANM registra como Produtor; sem registro, `sem referência`."""
    lote, _ = _coletar(tmp_path)
    saida = _publicadas(lote)
    assert {k: o.conferencia for k, o in saida.items()} == {
        (MARABA, 2013): "conferido",  # a linha de afetado da ANM não entra
        (MARABA, 2018): "divergente",
        (PALESTINA, 2014): "sem referência",
        (PARAUAPEBAS, 2016): "conferido",
        (PARAUAPEBAS, 2018): "sem referência",
    }
    assert lote.referencias_receitas[(MARABA, 2018, CFEM)].origem == receitas.ORIGEM_ANM
    assert all(o.estado_validacao == "validado" and o.unidade == "BRL nominal" for o in saida.values())
    assert (saida[(MARABA, 2018)].aviso or "").startswith(receitas.AVISO_TROCA)
    assert saida[(MARABA, 2013)].aviso == receitas.AVISO_CFEM_DCA


def test_sem_o_arquivo_da_anm(tmp_path: Path) -> None:
    """RN-VPU-07: sem a distribuição, os valores saem todos `sem referência`."""
    lote, _ = _coletar(tmp_path, com_anm=False)
    assert {o.conferencia for o in _publicadas(lote).values()} == {"sem referência"}


def test_nenhuma_consulta_nova(tmp_path: Path) -> None:
    """RN-FON-14: a CFEM usa a DCA I-C que a coleta das receitas já baixa, pedida uma vez por município e ano."""
    _, pedidas = _coletar(tmp_path)
    da_ic = [u for u in pedidas if "I-C" in u]
    assert len(da_ic) == len(set(da_ic)) == 5 * 6


def test_alerta_de_codigo_e_descricao(tmp_path: Path) -> None:
    """RN-CFE-24: na DCA real não há discordância até 2018; um código estranho é apontado, sem mudar o cálculo."""
    lote, _ = _coletar(tmp_path)
    assert lote.alertas_natureza == {}
    itens = [
        {**i, "cod_conta": "RO1.7.2.1.99.00.00"} if i["cod_conta"] == "RO1.7.2.1.22.20.00" else i
        for i in DCA[f"{MARABA}:2013"]
    ]
    alertas = siconfi_cfem.alertas_natureza(
        itens, receitas.COLUNAS_BRUTA, siconfi_cfem.NATUREZAS_REFERENCIA_2017
    )
    assert len(alertas) == 1 and alertas[0].startswith("RO1.7.2.1.99.00.00")
    assert receitas.extrair_dca(itens, [], 2013).valores[CFEM] == Decimal("12763712.65")


def test_percentual_na_montagem(tmp_path: Path) -> None:
    """RN-CFE-24, RN-ENT-01, RN-TER-02: CFEM ÷ receita corrente bruta, sem RI e fora da composição da receita."""
    lote, _ = _coletar(tmp_path)
    observacoes = validacao.validar(lote).observacoes
    tabelas = {
        i: pl.read_parquet(io.BytesIO(escrever_parquet([o for o in observacoes if o.indicador == i])))
        for i in {o.indicador for o in observacoes}
    }
    saida, relatorio = derivados.derivar(tabelas, derivados.CONTAS_PRONTAS)
    por_chave = {(o.municipio_id, o.ano): o for o in saida if o.indicador == PERCENTUAL}
    assert set(por_chave) == set(_publicadas(lote))
    maraba = por_chave[(MARABA, 2018)]
    receita = next(i["valor"] for i in DCA[f"{MARABA}:2018"] if i["cod_conta"] == "RO1.0.0.0.00.0.0")
    assert maraba.valor == (Decimal(7642065938) / Decimal(str(receita))).quantize(Decimal("0.01"))
    assert (maraba.conferencia, maraba.unidade) == ("divergente", "%")
    assert maraba.aviso == f"{contas_prontas.AVISO_CFEM_DCA}. {receitas.AVISO_TROCA}."
    palestina = por_chave[(PALESTINA, 2014)]  # R$ 0,37
    assert (palestina.valor, palestina.natureza_valor) == (0, "zero arredondado")
    assert "arredondado a zero" in (palestina.aviso or "")
    # A composição de 2013 a 2018 segue sem a CFEM (e sem `demais`).
    assert not {o.categoria for o in saida if o.indicador == contas_prontas.PERCENTUAL_RECEITA} & {
        "cfem_declarada",
        "demais",
    }
    # Um parcial anterior a 28/12/2026 não tem a CFEM da DCA: a montagem segue sem o percentual.
    antigo = {i: t for i, t in tabelas.items() if i != CFEM}
    saida, relatorio = derivados.derivar(antigo, derivados.CONTAS_PRONTAS)
    assert relatorio[PERCENTUAL] == {"situacao": "sem_entrada", "faltam": [CFEM]}
    assert PERCENTUAL not in {o.indicador for o in saida}


def test_api_separa_os_dois_periodos(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-CFE-24, RN-ENT-01: a API serve os dois indicadores com a nota da DCA, e não com a da série da MSC."""
    lote, _ = _coletar(tmp_path)
    parcial, pasta = tmp_path / "parcial", tmp_path / "publicado"
    publicar(validacao.validar(lote), parcial, manifesto, qualidade="qualidade-siconfi.json")
    montar([parcial], pasta, manifesto)
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(pasta))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    resposta = TestClient(app).get("/api/v1/dimensoes/economica", params={"indicador": [CFEM, PERCENTUAL]})
    corpo = resposta.json()
    assert resposta.status_code == 200, corpo
    assert {o["indicador"] for o in corpo["dados"]} == {CFEM, PERCENTUAL}
    assert {s["situacao"] for s in corpo["status"]} == {"publicado"}
    assert any(n.startswith("CFEM declarada na DCA") for n in corpo["notas"])
    assert not any("(SICONFI, MSC)" in n for n in corpo["notas"])
