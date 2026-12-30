"""CFEM recebida (RN-CFE-10, exceção de 20/12/2026): fonte, conferência em dois modos, publicação e API.

Usa recortes reais: `fixtures/anm/distribuicao-recebida.csv` (linhas do `CFEM_Distribuicao.csv`) e as páginas da
ANM Extra `anm/anm-extra-distribuicao-pa-2024.html` e `anm/anm-extra-distribuicao-brasil.html` (README em `fixtures/anm/`).
"""

import gzip
import hashlib
import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from observatorio.fontes import cfem_recebida
from observatorio.fontes.referencia_anm import (
    URL_DISTRIBUICAO_NACIONAL,
    Pagina,
    ReferenciaMensal,
    extrair_distribuicao_nacional,
    extrair_municipal,
    referencias_distribuicao_nacionais,
    referencias_municipais,
)
from observatorio.modelo.lote import Lote, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.totais_anuais import AVISO_INCOMPLETO
from observatorio.validacao.cfem import Referencia, ReferenciaNacional
from observatorio.validacao.cfem_recebida import validar

FIXTURES = Path(__file__).parent / "fixtures"
CSV = FIXTURES / "anm" / "distribuicao-recebida.csv"
PAGINA_PA = (FIXTURES / "anm" / "anm-extra-distribuicao-pa-2024.html").read_text(encoding="utf-8")
PAGINA_BR = (FIXTURES / "anm" / "anm-extra-distribuicao-brasil.html").read_text(encoding="utf-8")
CANAA, PARAUAPEBAS, PALESTINA, PICARRA = "1502152", "1505536", "1505494", "1505635"
HOJE = date(2026, 12, 20)


def _pagina(html: str) -> Pagina:
    corpo = html.encode()
    return Pagina(html, hashlib.sha256(corpo).hexdigest(), gzip.compress(corpo, mtime=0))


def _lote(tmp_path: Path, arquivo: Path = CSV) -> Lote:
    return cfem_recebida.converter(arquivo, tmp_path / "bruto")


def _referencias() -> list[Referencia]:
    """As células reais de 2024 da página da distribuição (Canaã e Parauapebas)."""
    pagina = _pagina(PAGINA_PA)
    return [
        Referencia.model_validate(r)
        for r in referencias_municipais(pagina, 2024, "2026-11-20", distribuicao=True)
    ]


def _nacional(ano: int, valor: str) -> ReferenciaNacional:
    return ReferenciaNacional(
        ano=ano,
        valor=Decimal(valor),
        documento="Valor sintético para o teste; a página real está na fixture",
        url=URL_DISTRIBUICAO_NACIONAL,
        consultado_em=date(2026, 11, 20),
        sha256="a" * 64,
    )


def _sem_controle(lote: Lote) -> list[ReferenciaNacional]:
    """Total nacional igual ao do recorte: o controle de RN-CFE-12 passa e o teste olha só o município."""
    return [_nacional(2024, lote.totais_produtor["2024"])]


def test_recorte_real_do_arquivo_de_distribuicao(tmp_path: Path) -> None:
    """RN-VPU-04, RN-CFE-10/11, RN-CFE-07 e RN-CFE-08: colunas, categorias, zeros e o aviso de 2022."""
    assert cfem_recebida.CABECALHO == (
        "NúmeroDeDistribuição",
        "Ano",
        "Mês",
        "Ente",
        "SiglaEstado",
        "CodigoEnte",
        "NomeEnte",
        "TipoDistribuição",
        "Substância",
        "TipoAfetamento",
        "Valor",
        "DataCriacao",
    )
    lote = _lote(tmp_path)
    por_chave = {(o.municipio_id, o.ano, o.mes, o.categoria): o for o in lote.observacoes}
    assert lote.linhas_lidas == 29 and lote.linhas_recorte == 27  # sem a linha de UF nem Abaetetuba
    assert por_chave[(CANAA, 2024, 1, "produtor")].valor == Decimal("51690071.18")
    assert por_chave[(CANAA, 2024, 2, "produtor")].valor == Decimal("80619665.87")
    afetado = por_chave[(PARAUAPEBAS, 2020, 3, "afetado")]
    assert afetado.categoria_nome == "Afetado" and afetado.valor == Decimal("22165.50")
    zero = por_chave[(PALESTINA, 2018, 1, "produtor")]
    assert zero.natureza_valor == "zero real" and zero.valor == 0  # RN-CFE-07, exceção de 19/12/2026
    assert lote.linhas_zeradas == 2 and lote.registros_mensais.get("2018:1") is None
    assert f"{PALESTINA}:2018" not in lote.registros_municipais  # zeros não contam como registro
    assert por_chave[(PICARRA, 2022, 1, "produtor")].aviso == cfem_recebida.AVISO_LANCAMENTO
    assert por_chave[(CANAA, 2024, 1, "produtor")].aviso is None
    assert lote.duplicatas == 0
    assert all(
        o.estado_validacao == "provisório" and o.fonte == cfem_recebida.FONTE for o in lote.observacoes
    )
    assert {o.categoria for o in lote.observacoes} == {"produtor", "afetado"}  # a modalidade `-` fica fora
    assert lote.totais_nacionais["2020"] == "22461.46"  # o total nacional inclui UF e afetado
    assert lote.totais_produtor["2024"] == "281975662.50"  # inclui Abaetetuba, fora do recorte da RI


def test_layout_alterado_falha(tmp_path: Path) -> None:
    """RN-VPU-04: coluna renomeada ou linha curta falham de forma explícita."""
    bruto = CSV.read_bytes()
    renomeado = tmp_path / "renomeado.csv"
    renomeado.write_bytes(bruto.replace(b'"Valor"', b'"ValorDistribuido"', 1))
    with pytest.raises(ValueError, match="colunas alteradas"):
        _lote(tmp_path, renomeado)
    curto = tmp_path / "curto.csv"
    curto.write_bytes(bruto + b'"1","2024","1","Munic\xedpio","PA"\r\n')
    with pytest.raises(ValueError, match="quantidade de colunas"):
        _lote(tmp_path, curto)


def test_conferencia_ao_centavo_com_a_pagina_real(tmp_path: Path) -> None:
    """RN-VPU-07 (modo trava) e RN-CFE-12: produtor que confere sai validado; afetado sai sem referência."""
    lote = _lote(tmp_path)
    resultado = validar(lote, _referencias(), None, _sem_controle(lote), HOJE)
    assert resultado.aprovado, resultado.erros
    publicadas = {(o.municipio_id, o.ano, o.mes, o.categoria): o for o in resultado.observacoes}
    for codigo in (CANAA, PARAUAPEBAS):
        for mes in (1, 2):
            item = publicadas[(codigo, 2024, mes, "produtor")]
            # 2024 é o último ano do recorte e só tem dois meses: ano aberto, provisório (RN-CFE-06).
            assert item.estado_validacao == "provisório" and item.conferencia is None
    afetado = publicadas[(PARAUAPEBAS, 2020, 3, "afetado")]
    assert afetado.conferencia == "sem referência" and afetado.estado_validacao == "validado"
    assert "sem referência externa" in str(resultado.relatorio["modos_conferencia"])
    assert resultado.relatorio["conferidos"] == 4
    # A página tem os outros meses de 2024; o recorte do arquivo não: fica no relatório, sem reprovar.
    assert f"{CANAA}:2024:3" in resultado.relatorio["referencias_sem_observacao"]  # type: ignore[operator]
    # 2022 e 2018 não têm captura da página: o produtor fica fora, com o motivo.
    fora = {f["chave"]: f["motivo"] for f in resultado.relatorio["fora_da_publicacao"]}  # type: ignore[attr-defined]
    assert fora[f"{PICARRA}:2022:1:produtor"].startswith("sem referência")


def test_um_centavo_de_diferenca_tira_so_o_municipio_e_mes(tmp_path: Path) -> None:
    """RN-CFE-12 (zero centavos) no modo trava: a divergência não reprova o lote, só tira a célula."""
    lote = _lote(tmp_path)
    referencias = [
        r.model_copy(update={"valor": r.valor + Decimal(".01")})
        if (r.municipio_id, r.mes) == (CANAA, 1)
        else r
        for r in _referencias()
        if r.ano == 2024
    ]
    resultado = validar(lote, referencias, None, _sem_controle(lote), HOJE)
    assert resultado.aprovado
    chaves = {(o.municipio_id, o.mes, o.categoria) for o in resultado.observacoes if o.ano == 2024}
    assert (CANAA, 1, "produtor") not in chaves
    assert {(CANAA, 2, "produtor"), (PARAUAPEBAS, 1, "produtor"), (PARAUAPEBAS, 2, "produtor")} <= chaves
    assert resultado.relatorio["fora_por_motivo"] == {
        "divergente": 1,
        "sem referência: ano sem captura da página da ANM": 2,
    }


def test_mes_so_com_zeros_sai_como_zero_real(tmp_path: Path) -> None:
    """RN-CFE-07 (exceção de 19/12/2026): no ano capturado, célula vazia na página confere com o zero."""
    lote = _lote(tmp_path)
    captura_2018 = Referencia(
        municipio_id=CANAA,
        ano=2018,
        mes=1,
        valor=Decimal("1.00"),
        documento="Célula sintética só para marcar 2018 como capturado",
        url="https://sistemas.anm.gov.br/teste",
        consultado_em=date(2026, 11, 20),
        sha256="b" * 64,
    )
    referencias = [*_referencias(), captura_2018]
    nacionais = [*_sem_controle(lote), _nacional(2018, "0.01")]
    resultado = validar(
        replace(lote, totais_produtor={**lote.totais_produtor, "2018": "0.01"}),
        referencias,
        None,
        nacionais,
        HOJE,
    )
    assert resultado.aprovado, resultado.erros
    zero = next(o for o in resultado.observacoes if (o.municipio_id, o.ano) == (PALESTINA, 2018))
    assert zero.natureza_valor == "zero real" and zero.valor == 0
    assert resultado.relatorio["conferidos_como_zero"] == [f"{PALESTINA}:2018:1:produtor"]


def test_controle_nacional_e_2025_fora_dele(tmp_path: Path) -> None:
    """RN-CFE-12: mais de 1% abaixo do total publicado reprova; 2025 fica fora do controle (RN-CFE-08)."""
    lote = _lote(tmp_path)
    reprovado = validar(lote, _referencias(), None, [_nacional(2024, "4426949766.31")], HOJE)
    assert not reprovado.aprovado and not reprovado.observacoes
    assert any("diverge mais de 1%" in e for e in reprovado.erros)
    sem_total = validar(lote, _referencias(), None, [], HOJE)
    assert any("Sem total nacional" in e for e in sem_total.erros)
    ref_2025 = _referencias()[0].model_copy(update={"ano": 2025})
    julho_ausente = {f"2025:{m}": 100 for m in range(1, 13) if m != 7}
    celula = next(
        o
        for o in lote.observacoes
        if o.municipio_id == ref_2025.municipio_id and o.mes == 1 and o.ano == 2024
    )
    lote = replace(
        lote,
        observacoes=(*lote.observacoes, celula.model_copy(update={"ano": 2025})),
        registros_mensais={**lote.registros_mensais, **julho_ausente},
        totais_produtor={**lote.totais_produtor, "2025": "100.00"},
    )
    referencias = [*_referencias(), ref_2025]
    com_2025 = validar(lote, referencias, None, _sem_controle(lote), HOJE)
    assert com_2025.aprovado and "2025" in com_2025.relatorio["fora_do_controle_nacional"]  # type: ignore[operator]
    assert next(o for o in com_2025.observacoes if o.ano == 2025).aviso == AVISO_INCOMPLETO
    recomposto = replace(lote, registros_mensais={**lote.registros_mensais, "2025:7": 100})
    aprovadas = validar(
        recomposto, referencias, None, [*_sem_controle(lote), _nacional(2025, "100.00")], HOJE
    )
    assert aprovadas.aprovado and aprovadas.relatorio["fora_do_controle_nacional"] == {}
    assert next(o for o in aprovadas.observacoes if o.ano == 2025).aviso is None
    assert not validar(recomposto, referencias, None, _sem_controle(lote), HOJE).aprovado


def test_virada_do_ano_respeita_abertura_da_anm(tmp_path: Path) -> None:
    """RN-CFE-06/12: a virada civil ainda não encerra a edição que a ANM marca como aberta."""
    lote = _lote(tmp_path)
    resultado = validar(lote, _referencias(), None, [], date(2025, 1, 2), anos_abertos_anm=frozenset({2024}))
    assert resultado.aprovado and resultado.relatorio["ano_aberto"] == 2024
    assert "2024" in resultado.relatorio["fora_do_controle_nacional"]  # type: ignore[operator]


@pytest.mark.parametrize(
    ("parcelas", "natureza"), [(b"0,004", "zero arredondado"), (b"-1", "zero calculado")]
)
def test_celula_vazia_nao_confere_soma_arredondada_ou_cancelada(
    tmp_path: Path, parcelas: bytes, natureza: str
) -> None:
    """RN-CFE-07: só linhas explicitamente zeradas podem conferir com célula vazia."""
    linhas = CSV.read_bytes().splitlines(keepends=True)
    linha = next(linha for linha in linhas if b'"2018","1"' in linha and PALESTINA.encode() in linha)
    valor = linha.rsplit(b'","', 2)[-2]
    alterada = linha.replace(b'","' + valor + b'","', b'","' + parcelas + b'","', 1)
    if natureza == "zero calculado":
        alterada += linha.replace(b'","' + valor + b'","', b'","1","', 1)
    arquivo = tmp_path / "zero.csv"
    arquivo.write_bytes(b"".join(alterada if x == linha else x for x in linhas))
    lote = _lote(tmp_path, arquivo)
    zero = next(o for o in lote.observacoes if o.municipio_id == PALESTINA and o.ano == 2018)
    assert zero.valor == 0 and zero.natureza_valor == natureza
    ao_lado = _referencias()[0].model_copy(update={"ano": 2018})
    resultado = validar(
        replace(lote, totais_produtor={**lote.totais_produtor, "2018": "0.01"}),
        [*_referencias(), ao_lado],
        None,
        [*_sem_controle(lote), _nacional(2018, "0.01")],
        HOJE,
    )
    assert resultado.aprovado
    assert zero not in resultado.observacoes
    assert not any(o.municipio_id == PALESTINA and o.ano == 2018 for o in resultado.observacoes)


def test_sem_referencia_nenhuma_reprova(tmp_path: Path) -> None:
    """RN-VPU-07: sem a página da ANM, o produtor não tem conferência e o lote não é homologado."""
    resultado = validar(_lote(tmp_path), [], None, [], HOJE)
    assert not resultado.aprovado
    assert any("Sem publicação oficial independente" in e for e in resultado.erros)


def test_ano_aberto_provisorio_e_volume(tmp_path: Path) -> None:
    """RN-CFE-06: no último ano, mês com volume sai provisório; abaixo de 50% da mediana fica fora."""
    lote = _lote(tmp_path)
    registros = {f"{a}:{m}": 100 for a in (2018, 2020, 2022) for m in range(1, 13)}
    registros |= {"2024:1": 100, "2024:2": 10}  # fevereiro de 2024, último ano, ainda sendo lançado
    resultado = validar(
        replace(lote, registros_mensais=registros), _referencias(), None, _sem_controle(lote), HOJE
    )
    assert resultado.aprovado
    produtor_2024 = {o.mes: o.estado_validacao for o in resultado.observacoes if o.ano == 2024}
    assert produtor_2024 == {1: "provisório"}
    assert f"{CANAA}:2024:2:produtor" in resultado.relatorio["aguardando_volume"]  # type: ignore[operator]


def test_truncamento_reprova(tmp_path: Path) -> None:
    """RN-VPU-02, exceção 3: queda de mais de 2% no total nacional ou perda de registros reprova o lote."""
    lote = _lote(tmp_path)
    anterior: dict[str, object] = {
        "totais_nacionais": {"2020": "30000.00"},
        "registros_municipais": {f"{PARAUAPEBAS}:2024": 9},
    }
    resultado = validar(lote, _referencias(), anterior, _sem_controle(lote), HOJE)
    assert not resultado.aprovado
    assert sum("encolheu" in e for e in resultado.erros) == 1  # Parauapebas tem 9 registros em 2024
    anterior["registros_municipais"] = {f"{PARAUAPEBAS}:2024": 10}
    assert (
        sum("encolheu" in e for e in validar(lote, _referencias(), anterior, _sem_controle(lote), HOJE).erros)
        == 2
    )


# Páginas da ANM Extra (RN-VPU-04, RN-CFE-12, decisão de 19/12/2026)


def test_paginas_reais_da_distribuicao() -> None:
    """RN-VPU-04: a tabela municipal tem o layout da arrecadação; a nacional, um ano por linha e os meses."""
    municipal = extrair_municipal(PAGINA_PA, 2024, arredondada=True)
    assert set(municipal) == {CANAA, PARAUAPEBAS}  # Abaetetuba está no recorte e fica de fora
    assert municipal[CANAA][0] == Decimal("51690071.18")
    with pytest.raises(ValueError, match="soma dos meses"):
        extrair_municipal(PAGINA_PA, 2024)  # o total da página não é a soma das células arredondadas
    nacional = extrair_distribuicao_nacional(PAGINA_BR)
    assert sorted(nacional) == [2022, 2024, 2025, 2026]
    assert nacional[2026].aberto and not nacional[2025].aberto
    assert nacional[2025].total_municipios == Decimal("4278420802.25") and 7 not in nacional[2025].meses
    assert list(nacional[2022].meses) == [1]
    referencias = referencias_distribuicao_nacionais(_pagina(PAGINA_BR), "2026-11-20", range(2008, 2026))
    assert [r["ano"] for r in referencias] == [2022, 2024, 2025]  # 2026 aberto não entra
    with pytest.raises(ValueError, match="soma dos meses"):
        extrair_distribuicao_nacional(PAGINA_BR.replace("451.581.451,45", "451.581.452,45"))
    with pytest.raises(ValueError, match="nenhum ano"):
        extrair_distribuicao_nacional("<table><tr><td>x</td><td>1</td><td>2</td></tr></table>")


def test_atualizar_distribuicao_so_regrava_o_que_mudou(tmp_path: Path) -> None:
    """RN-VPU-07: a captura só é regravada quando os valores extraídos mudam (o HTML muda a cada pedido)."""
    from observatorio.referencias import atualizar_distribuicao

    def obter(url: str) -> Pagina:
        if url == URL_DISTRIBUICAO_NACIONAL:
            return _pagina(PAGINA_BR)
        return _pagina(PAGINA_PA.replace("2024", "2025") if "2025" in url else PAGINA_PA)

    hoje = date(2025, 3, 10)
    mensais, nacionais, resumo = atualizar_distribuicao(tmp_path, [], [], hoje, obter, primeiro_ano=2024)
    assert resumo.anos_atualizados == ["Distribuição PA 2024", "Distribuição PA 2025", "Distribuição Brasil"]
    assert [r["ano"] for r in nacionais] == [2024]  # 2025 é o ano corrente da data de referência
    assert {r["mes"] for r in mensais if r["ano"] == 2025} == {1, 2}  # março ainda não fechou
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "anm-distribuicao-brasil.html.gz",
        "anm-distribuicao-pa-2024.html.gz",
        "anm-distribuicao-pa-2025.html.gz",
    ]
    for arquivo in tmp_path.iterdir():
        arquivo.unlink()
    mesmas_m, mesmas_n, sem_mudanca = atualizar_distribuicao(tmp_path, mensais, nacionais, hoje, obter, 2024)
    assert not sem_mudanca.mudou and not list(tmp_path.iterdir())
    assert mesmas_m == mensais and mesmas_n == nacionais
    alterada: list[ReferenciaMensal] = [{**r, "valor": "1.00"} if r is mensais[0] else r for r in mensais]
    _, _, revisao = atualizar_distribuicao(tmp_path, alterada, nacionais, hoje, obter, 2024)
    assert revisao.valores_alterados == [f"distribuicao:{CANAA}:2024:01: 1.00 → 51690071.18"]


# Coleta de ponta a ponta, publicação e API


def _preparar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> dict[str, Path]:
    """Capturas, referências e pastas da coleta, com o total nacional do recorte (valor sintético)."""
    evidencias = tmp_path / "evidencias"
    evidencias.mkdir()
    pa = _pagina(PAGINA_PA)
    br = _pagina(PAGINA_BR)
    (evidencias / "anm-distribuicao-pa-2024.html.gz").write_bytes(pa.comprimido)
    (evidencias / "anm-distribuicao-brasil.html.gz").write_bytes(br.comprimido)
    mensal = tmp_path / "mensal.json"
    mensal.write_text(json.dumps(referencias_municipais(pa, 2024, "2026-11-20", distribuicao=True)))
    nacional = tmp_path / "nacional.json"
    total = cfem_recebida.converter(CSV, tmp_path / "rascunho").totais_produtor["2024"]
    nacional.write_text(json.dumps([{**_nacional(2024, total).model_dump(mode="json"), "sha256": br.sha256}]))
    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    return {"mensal": mensal, "nacional": nacional, "evidencias": evidencias}


def test_coleta_publica_e_truncamento_preserva_o_pacote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-VPU-02 (exceção 3) e RN-VPU-03: o arquivo truncado reprova e a publicação anterior fica como estava."""
    from observatorio.coleta import executar_cfem_recebida

    caminhos = _preparar(tmp_path, monkeypatch, manifesto)

    def coletar(arquivo: Path, somente_se_mudou: bool = False) -> dict[str, object]:
        return executar_cfem_recebida(
            arquivo, caminhos["mensal"], caminhos["nacional"], caminhos["evidencias"], None, somente_se_mudou
        )

    primeira = coletar(CSV)
    assert primeira["situacao"] == "aprovado", primeira
    assert primeira["publicadas"] == {"produtor": 4, "afetado": 1}
    ponteiro = tmp_path / "publicado" / "pacote.json"
    antes = ponteiro.read_bytes()
    versao = json.loads(antes)["versao"]
    assert (tmp_path / "publicado" / "versoes" / versao / "qualidade-cfem-recebida.json").is_file()
    assert coletar(CSV, somente_se_mudou=True)["situacao"] == "sem_mudanca"  # RN-TMP-02

    linhas = CSV.read_bytes().splitlines(keepends=True)
    truncado = tmp_path / "truncado.csv"
    truncado.write_bytes(b"".join(linha for linha in linhas if b'"PARAUAPEBAS","Afetado"' not in linha))
    reprovada = coletar(truncado)
    assert reprovada["situacao"] == "reprovado"
    relatorio = json.loads(Path(str(reprovada["relatorio"])).read_text(encoding="utf-8"))
    assert any("encolheu" in e for e in relatorio["erros"])
    assert ponteiro.read_bytes() == antes


def test_coleta_confere_as_capturas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path) -> None:
    """RN-VPU-07: referência cujo SHA-256 não é o da captura arquivada reprova antes da publicação."""
    from observatorio.coleta import executar_cfem_recebida

    caminhos = _preparar(tmp_path, monkeypatch, manifesto)
    (caminhos["evidencias"] / "anm-distribuicao-pa-2024.html.gz").write_bytes(gzip.compress(b"outra"))
    resumo = executar_cfem_recebida(CSV, caminhos["mensal"], caminhos["nacional"], caminhos["evidencias"])
    assert resumo["situacao"] == "reprovado"
    assert not (tmp_path / "publicado" / "pacote.json").exists()


def _observacao(ano: int, mes: int, categoria: str, valor: str = "10.00") -> Observacao:
    return Observacao(
        indicador="cfem_recebida",
        municipio_id=CANAA,
        municipio_nome="Canaã dos Carajás",
        nivel_territorial="município",
        ano=ano,
        mes=mes,
        valor=Decimal(valor),
        unidade="BRL nominal",
        natureza_valor="informado",
        estado_validacao="validado",
        fonte=cfem_recebida.FONTE,
        edicao_fonte="c" * 64,
        atualizado_em="2026-12-20T00:00:00+00:00",
        versao_tratamento="1.0.0",
        categoria=categoria,
        categoria_nome=categoria.capitalize(),
        conferencia="sem referência" if categoria == "afetado" else None,
        aviso=cfem_recebida.AVISO_LANCAMENTO if ano in cfem_recebida.ANOS_DO_LANCAMENTO else None,
    )


def test_api_serve_categorias_total_de_2025_incompleto_e_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, manifesto: Path
) -> None:
    """RN-CFE-05/08/10, RN-ENT-03: total por categoria; 2025 sem julho sai marcado incompleto; 2022 com aviso."""
    from observatorio.api.main import app
    from observatorio.publicacao.pacote import publicar

    observacoes = (
        [_observacao(2025, m, "produtor") for m in range(1, 13) if m != 7]
        + [_observacao(2024, m, "produtor") for m in range(1, 12)]  # 2024 sem dezembro: sem total
        + [_observacao(2021, m, "afetado", "1.00") for m in range(1, 13)]
        + [_observacao(2022, 1, "produtor", "5.00")]
    )
    resultado = Resultado(True, tuple(observacoes), (), {"situacao": "aprovado"})
    publicar(
        resultado,
        tmp_path,
        manifesto,
        qualidade="qualidade-cfem-recebida.json",
        indicadores_da_fonte=frozenset({"cfem_recebida"}),
    )
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path))
    cliente = TestClient(app)
    url = "/api/v1/dimensoes/economica"
    anual = cliente.get(url, params={"periodicidade": "anual", "indicador": "cfem_recebida"}).json()
    totais = {(o["ano"], o["categoria"]): o for o in anual["dados"]}
    assert set(totais) == {(2025, "produtor"), (2021, "afetado")}
    assert (
        totais[(2025, "produtor")]["valor"] == "110.00"
        and "incompleto" in totais[(2025, "produtor")]["aviso"]
    )
    assert totais[(2021, "afetado")]["valor"] == "12.00" and totais[(2021, "afetado")]["aviso"] is None
    assert totais[(2021, "afetado")]["conferencia"] == "sem referência"
    assert any("CFEM recebida" in nota for nota in anual["notas"])
    mensal = cliente.get(url, params={"indicador": "cfem_recebida", "categoria": "afetado"}).json()
    assert {o["categoria"] for o in mensal["dados"]} == {"afetado"} and len(mensal["dados"]) == 12
    em_2022 = cliente.get(
        url, params={"indicador": "cfem_recebida", "ano_inicio": 2022, "ano_fim": 2022}
    ).json()
    assert em_2022["dados"][0]["aviso"].startswith("mês do lançamento no arquivo da ANM")
    csv = cliente.get(url + ".csv", params={"indicador": "cfem_recebida", "categoria": "afetado"}).text
    assert "cfem_recebida;1502152;Canaã dos Carajás" in csv and ";afetado;Afetado;;sem referência;" in csv
    status = {s["indicador"]: s for s in cliente.get("/api/v1/indicadores/status").json()}
    assert status["cfem_recebida"]["situacao"] == "publicado"


def test_linha_toda_vazia_na_pagina_e_aceita() -> None:
    """RN-VPU-04: a página de 2018 lista Palestina do Pará com todas as células vazias (captura de 23/12/2026)."""
    vazia = "<td>&nbsp;</td>" * 13
    canaa = "".join(f"<td>{v}</td>" for v in ["1,00"] * 12 + ["12,00"])
    html = (
        f"<table><tr><td>PALESTINA DO PARÁ</td>{vazia}</tr><tr><td>CANAÃ DOS CARAJÁS</td>{canaa}</tr></table>"
    )
    municipal = extrair_municipal(html, 2018, arredondada=True)
    assert municipal["1505494"] == [None] * 12 and municipal[CANAA][0] == Decimal("1.00")
    with pytest.raises(ValueError, match="soma dos meses"):
        extrair_municipal(
            html.replace("<td>&nbsp;</td></tr>", "<td>5,00</td></tr>", 1), 2018, arredondada=True
        )
