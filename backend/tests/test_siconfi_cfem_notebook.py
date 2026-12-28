"""CFEM declarada como o notebook do laboratório (RN-CFE-24, revisão de 05/12/2026).

Cobre o que a revisão acrescentou: a distribuição da ANM que separa produtores e não produtores (recorte real em
`fixtures/anm/`), o dicionário de naturezas pela descrição da DCA, o recuo de mês e o ano corrente da MSC, as
saídas da planilha padrão (percentuais), o aviso das médias com menos de 5 municípios, a população substituta
(RN-IND-12) e a coleta que volta a trabalhar quando a distribuição da ANM muda.
"""

import gzip
import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from test_siconfi import ANO, ENTE, buscador, coletar
from test_siconfi_cfem import _msc, _municipio

from observatorio.fontes import anm_distribuicao, siconfi, siconfi_cfem
from observatorio.validacao import siconfi as validacao

FIXTURE_ANM = Path(__file__).parent / "fixtures" / "anm" / "distribuicao.csv"
# RN-VPU-04: as colunas do arquivo da ANM que a classificação usa (nomes como vêm no cabeçalho).
COLUNAS_ANM = ("Ano", "Ente", "CodigoEnte", "TipoDistribuição", "Valor")
DESCRICAO = "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais - CFEM"


def test_distribuicao_anm_colunas_e_classes() -> None:
    """RN-CFE-24 (05/12/2026), RN-VPU-04, RN-CFE-11: produtor com ao menos 50% como Produtor, em decimal."""
    cabecalho = FIXTURE_ANM.read_bytes().decode("latin-1").splitlines()[0]
    assert all(f'"{c}"' in cabecalho for c in COLUNAS_ANM)
    valores = anm_distribuicao.ler(FIXTURE_ANM)
    assert ("1504208", 2020) in valores and all(
        len(codigo) == 7 for codigo, _ in valores
    )  # sem a linha de UF
    assert valores[("1504208", 2020)] == (Decimal("891.048"), Decimal("19.758174"))  # inclui o ",0023…"
    classes = anm_distribuicao.classes(valores)
    assert classes[("1504208", 2020)] == "produtor"
    assert classes[("1501576", 2020)] == "nao_produtor"  # só Afetado
    assert classes[("1505635", 2024)] == classes[("1505536", 2023)] == "produtor"
    assert anm_distribuicao.classe(Decimal(1), Decimal(1)) == "produtor"  # exatamente 50%
    assert anm_distribuicao.classe(Decimal(0), Decimal(0)) == "sem_registro_anm"


def test_distribuicao_anm_layout_alterado(tmp_path: Path) -> None:
    """RN-VPU-04: coluna esperada ausente falha de forma explícita, também no arquivo comprimido."""
    texto = FIXTURE_ANM.read_bytes().replace("TipoDistribuição".encode("latin-1"), b"Modalidade")
    caminho = tmp_path / "distribuicao.csv.gz"
    caminho.write_bytes(gzip.compress(texto))
    with pytest.raises(ValueError, match="tipodistribuicao"):
        anm_distribuicao.ler(caminho)


def test_dicionario_pela_descricao_por_ano() -> None:
    """RN-CFE-24 (05/12/2026): a natureza é CFEM pela descrição da conta na DCA, Anexo I-C, ano a ano."""
    assert siconfi_cfem.motivo_descricao(DESCRICAO, "RO1.7.1.2.51.0.0") is None
    assert siconfi_cfem.motivo_descricao("Cota-parte da CFEM", "RO1.7.1.2.51.0.0") is None
    assert siconfi_cfem.motivo_descricao("Imposto sobre Serviços", "RO1.1.1.4.51.1.1") == ""
    assert "outra receita" in str(
        siconfi_cfem.motivo_descricao(
            "Compensação pelos Recursos Hídricos e Recursos Minerais", "RO1.7.1.2.52.0.0"
        )
    )
    assert "1.7" in str(siconfi_cfem.motivo_descricao(DESCRICAO, "RO1.3.2.1.00.0.0"))

    def item(cod: str, conta: str = DESCRICAO) -> dict[str, object]:
        return {"coluna": "Receitas Brutas Realizadas", "cod_conta": cod, "conta": conta, "valor": 1}

    dicionario = siconfi_cfem.montar_dicionario(
        {
            ("1505635", 2021): [item("RO1.7.1.8.02.2.0"), item("RO1.7.1.8.02.2.1")],
            ("1505635", 2024): [item("RO1.7.1.2.51.0.0"), item("RO1.7.2.2.99.0.0")],
            ("1501576", 2024): [
                item("RO1.7.1.9.63.0.0", "Compensação de perdas de ICMS (recursos minerais)")
            ],
        }
    )
    assert dicionario.prefixos(2021) == ("1718022",)  # conta e subconta não somam duas vezes
    assert dicionario.prefixos(2024) == ("171251", "172299")  # código novo entra pela descrição
    assert dicionario.prefixos(2019) == ("171251", "172299", "1718022")  # ano sem DCA: a união
    assert any("ICMS" in descricao for descricao in dicionario.descartadas)
    sem_dca = siconfi_cfem.montar_dicionario({})
    assert sem_dca.prefixos(2024) == siconfi_cfem.NATUREZAS_REFERENCIA


def test_saidas_da_planilha_padrao() -> None:
    """RN-CFE-24 (05/12/2026): receita total, despesa total da área e os três percentuais do notebook."""
    com_cfem = _msc(
        [("708", "17125101", "1000"), ("500", "11125001", "9000")],
        [
            ("04", "708", "12", "361", "400"),
            ("04", "500", "12", "361", "600"),
            ("04", "500", "10", "301", "1000"),
        ],
    )
    sem_cfem = _msc([("500", "11125001", "100")], [("04", "500", "10", "301", "50")])
    observacoes, identificacao = siconfi_cfem.converter(
        {("1505635", 2024): com_cfem, ("1501576", 2024): sem_cfem}, [], "2026-12-05T00:00:00+00:00"
    )
    assert identificacao[("1505635", 2024)].situacao == "identificado"
    valor = {(o.municipio_id, o.indicador, o.categoria): o for o in observacoes}
    picarra = "1505635"
    assert valor[(picarra, "receita_total_declarada", None)].valor == Decimal("10000.00")
    assert valor[(picarra, "despesa_total_paga", "total")].valor == Decimal("2000.00")
    area_total = valor[(picarra, "percentual_cfem_na_area_paga", "total")]
    assert area_total.valor == Decimal("20.00") and area_total.unidade == "%"
    assert valor[(picarra, "percentual_cfem_na_area_paga", "12")].valor == Decimal("40.00")
    assert valor[(picarra, "percentual_despesa_com_cfem_paga", None)].valor == Decimal("20.00")
    assert valor[(picarra, "percentual_cfem_executada_paga", None)].valor == Decimal("40.00")
    # Sem CFEM na MSC: receita zero real, e o percentual executado (divisão por zero) não sai.
    receita = valor[("1501576", "receita_cfem_declarada", None)]
    assert receita.valor == 0 and receita.natureza_valor == "zero real"
    assert ("1501576", "percentual_cfem_executada_paga", None) not in valor


def _buscar_meses(meses_parauapebas: set[int], meses_picarra: set[int]) -> siconfi.Buscar:
    """O recorte real, mas com a MSC só nos meses pedidos (Piçarra) e uma linha nos de Parauapebas."""
    base = buscador()

    def buscar(url: str) -> bytes:
        consulta = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        if "me_referencia" in consulta:
            mes, ente = int(consulta["me_referencia"]), consulta["id_ente"]
            if ente == "1505536":
                sonda = consulta.get("limit") == "1"  # só a sonda do último mês; a coleta completa vem vazia
                itens = [{"mes_referencia": mes}] if sonda and mes in meses_parauapebas else []
                return json.dumps({"items": itens, "hasMore": False}).encode()
            if ente == ENTE and mes not in meses_picarra:
                return json.dumps({"items": [], "hasMore": False}).encode()
        return base(url)

    return buscar


def test_recuo_de_mes_em_ano_encerrado(tmp_path: Path) -> None:
    """RN-CFE-24 (05/12/2026): ano encerrado sem a MSC de dezembro usa a de novembro, com o mês marcado."""
    arquivo = siconfi.Arquivo(tmp_path, _buscar_meses(set(), {10}))
    msc = siconfi.msc_com_recuo(arquivo, ENTE, ANO, 12)
    assert msc is not None and msc.mes == 10
    assert (
        siconfi.msc_com_recuo(siconfi.Arquivo(tmp_path / "b", _buscar_meses(set(), {9})), ENTE, ANO, 12)
        is None
    )
    assert siconfi.ultimo_mes_msc(siconfi.Arquivo(tmp_path / "c", _buscar_meses({7, 8}, set())), ANO) == 8


def test_ano_corrente_acumulado_e_provisorio(tmp_path: Path) -> None:
    """RN-CFE-24 e RN-TMP-02 (05/12/2026), RN-CFE-06: o ano corrente usa o último mês da MSC e é provisório."""
    lote = siconfi.coletar(
        tmp_path / "bruto",
        _buscar_meses({1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}, set(range(1, 13))),
        anos=[2023, ANO],
        municipios=[ENTE, "1501576"],
        ano_corrente=ANO,
    )
    assert lote.ano_corrente == ANO and lote.filtros["mes_corrente"] == 11
    resultado = validacao.validar(lote)
    assert resultado.aprovado, resultado.erros
    receita = next(
        o for o in resultado.observacoes if o.indicador == "receita_cfem_declarada" and o.municipio_id == ENTE
    )
    assert receita.estado_validacao == "provisório" and receita.mes_referencia == 11
    assert receita.conferencia == "conferido"  # o recorte de dezembro, repetido em novembro, bate com a DCA


def test_medias_com_aviso_produtores_e_percentuais(tmp_path: Path) -> None:
    """RN-CFE-24 (30/11 e 05/12/2026): aviso abaixo de 5, produtores pela ANM, percentual como razão das médias."""
    lote = coletar(tmp_path)
    picarra = _municipio("1505635", "100", "60", "1000", 10)
    abaetetuba = _municipio("1500107", "300", "0", "3000", 100)
    lote = replace(
        lote,
        comparacao={(m.municipio_id, 2024): m for m in (picarra, abaetetuba)},
        classes_anm={("1505635", 2024): "produtor", ("1500107", 2024): "sem_registro_anm"},
    )
    medias, relatorio = validacao.medias_dos_grupos(lote)
    por_chave = {(o.indicador, o.grupo, o.categoria): o for o in medias}
    receita = por_chave[("receita_cfem_declarada", "mineradores_pa", None)]
    assert receita.municipios_na_media == 2 and receita.aviso is not None and "2 município" in receita.aviso
    assert por_chave[("receita_cfem_declarada", "produtores_pa", None)].valor == Decimal("100.00")
    # (60 + 0) / 2 dividido por (1000 + 3000) / 2, não a média de 6% e 0%.
    assert por_chave[("percentual_cfem_na_area_paga", "mineradores_pa", "total")].valor == Decimal("1.50")
    assert por_chave[("percentual_cfem_executada_paga", "mineradores_pa", None)].valor == Decimal("15.00")
    vazia = por_chave[("receita_cfem_declarada", "nao_produtores_pa", None)]
    assert vazia.valor is None and vazia.natureza_valor == "ausente"
    assert vazia.aviso is not None and "desde 2023" in vazia.aviso
    grupos = relatorio["grupos"]
    assert isinstance(grupos, dict) and grupos["nao_produtores_pa"]["2024"]["municipios"] == 0
    cinco = {(f"15000{i}0", 2024): _municipio(f"15000{i}0", "10", "0", "100", 1) for i in range(5)}
    medias_cinco, _ = validacao.medias_dos_grupos(replace(lote, comparacao=cinco, classes_anm={}))
    assert all(o.aviso is None and o.municipios_na_media == 5 for o in medias_cinco)


def test_populacao_substituta() -> None:
    """RN-IND-12 (exceção de 05/12/2026): a DCA do ano, a do ano mais próximo e, por fim, o cadastro de entes."""
    dca = {("A", 2020): 10, ("A", 2023): 30}
    saida = siconfi.populacoes(
        dca, {"A": 5, "B": 7}, [("A", 2023), ("A", 2022), ("A", 2021), ("B", 2024), ("C", 2024)]
    )
    assert saida == {("A", 2023): 30, ("A", 2022): 30, ("A", 2021): 10, ("B", 2024): 7}


def test_coleta_volta_a_trabalhar_quando_a_distribuicao_muda(
    tmp_path: Path, manifesto: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RN-TMP-04, RN-FON-14: a distribuição da ANM usada fica nos filtros; outra edição obriga a coletar."""
    from observatorio import coleta

    monkeypatch.setenv("OBS_DATA_DIR", str(tmp_path / "dados"))
    monkeypatch.setenv("OBS_PUBLICADO_DIR", str(tmp_path / "dados" / "publicado"))
    monkeypatch.setenv("OBS_MANIFESTO", str(manifesto))
    monkeypatch.setattr(siconfi, "anos_da_serie", lambda agora=None: (2018, 2023, ANO))
    primeira = coleta.executar_siconfi(True, buscador(), FIXTURE_ANM)
    assert primeira["situacao"] == "aprovado", primeira
    assert coleta.executar_siconfi(True, buscador(), FIXTURE_ANM)["situacao"] == "sem_mudanca"
    outra = tmp_path / "distribuicao.csv"
    outra.write_bytes(FIXTURE_ANM.read_bytes() + b"\n")
    assert coleta.executar_siconfi(True, buscador(), outra)["situacao"] != "sem_mudanca"
