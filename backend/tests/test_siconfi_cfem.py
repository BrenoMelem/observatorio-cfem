"""CFEM declarada pelo município no SICONFI: receita e despesa com fonte CFEM (RN-CFE-24, revisão de 28/11/2026).

Usa o recorte real de Piçarra, 2024 (`fixtures/siconfi/README.md`): a fonte `1708` recebe toda a receita de
CFEM do ano, R$ 10.027.214,86, igual à DCA, Anexo I-C. Os casos de identificação (fonte `9400000`, fonte
misturada, saldo de outro ano) usam MSC sintética pequena.
"""

from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import polars as pl
from test_siconfi import ANO, ENTE, coletar

from observatorio.fontes import siconfi_cfem
from observatorio.fontes.siconfi_cfem import DINHEIRO, MscReduzida
from observatorio.modelo.lote import IdentificacaoCfem, MunicipioComparacao, ReceitaDca
from observatorio.validacao import siconfi as validacao


def _msc(receitas: list[tuple[str, str, str]], despesas: list[tuple[str, str, str, str, str]]) -> MscReduzida:
    """MSC sintética: receita (fonte, natureza, valor) e despesa (subconta, fonte, função, subfunção, valor)."""
    receita = pl.DataFrame(
        {
            "fonte": [r[0] for r in receitas],
            "natureza": [r[1] for r in receitas],
            "valor": [Decimal(r[2]) for r in receitas],
        },
        schema={"fonte": pl.String, "natureza": pl.String, "valor": DINHEIRO},
    )
    despesa = pl.DataFrame(
        {
            "subconta": [d[0] for d in despesas],
            "fonte": [d[1] for d in despesas],
            "funcao": [d[2] for d in despesas],
            "subfuncao": [d[3] for d in despesas],
            "valor": [Decimal(d[4]) for d in despesas],
        },
        schema={
            "subconta": pl.String,
            "fonte": pl.String,
            "funcao": pl.String,
            "subfuncao": pl.String,
            "valor": DINHEIRO,
        },
    )
    return MscReduzida(receita, despesa)


def test_receita_e_despesa_reais_de_picarra(tmp_path: Path) -> None:
    """RN-CFE-24 (revisão de 28/11/2026), RN-CFE-11: receita igual à DCA I-C; CFEM e não CFEM somam o total."""
    lote = coletar(tmp_path)
    ident = lote.identificacao_cfem[(ENTE, ANO)]
    assert ident.situacao == "identificado" and ident.fontes == ("708",)
    assert ident.receita_cfem == Decimal("10027214.86") == lote.receita_dca_cfem[(ENTE, ANO)].valor
    assert ident.totais_msc["empenhada"] == Decimal("130725615.10")  # igual ao total da DCA I-E
    resultado = validacao.validar(lote)
    assert resultado.aprovado, resultado.erros
    cfem = resultado.relatorio["cfem"]
    assert isinstance(cfem, dict) and cfem["conferidos"] == [f"{ENTE}:{ANO}"]
    saida = {
        (o.indicador, o.categoria): o for o in resultado.observacoes if o.nivel_territorial == "município"
    }
    receita = saida[("receita_cfem_declarada", None)]
    assert receita.valor == Decimal("10027214.86") and receita.estado_validacao == "validado"
    assert saida[("despesa_cfem_liquidada", "total")].valor == Decimal("8584064.94")
    assert saida[("despesa_cfem_paga", "total")].valor == Decimal("8547177.44")
    for estagio in ("empenhada", "liquidada", "paga"):
        total = ident.totais_msc[estagio]
        com = Decimal(str(saida[(f"despesa_cfem_{estagio}", "total")].valor))
        sem = Decimal(str(saida[(f"despesa_nao_cfem_{estagio}", "total")].valor))
        assert com + sem == total
    educacao = saida[("despesa_nao_cfem_paga", "12")]
    assert educacao.categoria_nome == "Educação" and isinstance(educacao.valor, Decimal)
    assert saida[("despesa_cfem_paga", "12.361")].categoria_nome == "Ensino Fundamental"
    assert receita.edicao_fonte is not None and "DCA HO" in receita.edicao_fonte


def test_soma_subcentavos_antes_de_arredondar() -> None:
    """RN-CFE-11, ADR-018: frações de centavo somam antes do arredondamento final."""
    itens = [
        {
            "conta_contabil": "6212",
            "natureza_conta": "C",
            "valor": "0.005",
            "fonte_recursos": "1708",
            "natureza_receita": "17125101",
        }
        for _ in range(2)
    ]
    msc = siconfi_cfem.reduzir_msc(itens, "teste")
    assert msc.receita["valor"][0] == Decimal("0.0100000000")
    dca = [
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.2.51.0.0",
            "conta": "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais - CFEM",
            "valor": "0.005",
        }
        for _ in range(2)
    ]
    receita = siconfi_cfem.receita_dca(dca, "teste")
    assert receita is not None and receita.valor == Decimal("0.01")


def test_receita_fora_da_tolerancia_continua_publicada_como_divergente(tmp_path: Path) -> None:
    """RN-CFE-24 (05/12/2026), exceção às RN-VPU-01/07/10: a conferência com a DCA I-C só informa."""

    def receita_dca_maior(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if rota != "dca":
            return itens
        return [{**i, "valor": i["valor"] + 100000} if "51.0.0" in str(i["cod_conta"]) else i for i in itens]

    resultado = validacao.validar(coletar(tmp_path, receita_dca_maior))
    assert resultado.aprovado
    municipais = [
        o for o in resultado.observacoes if o.municipio_id == ENTE and o.indicador in siconfi_cfem.INDICADORES
    ]
    assert municipais and {o.conferencia for o in municipais} == {"divergente"}
    receita = next(o for o in municipais if o.indicador == "receita_cfem_declarada")
    assert receita.valor == Decimal("10027214.86") and receita.estado_validacao == "validado"
    cfem = resultado.relatorio["cfem"]
    assert isinstance(cfem, dict) and cfem["conferidos"] == [] and cfem["fora_da_publicacao"] == []
    nao_conferidos = cfem["nao_conferidos"]
    assert isinstance(nao_conferidos, list) and nao_conferidos[0]["chave"] == f"{ENTE}:{ANO}"
    assert nao_conferidos[0]["diferencas"][0].startswith("receita: 10027214.86 na MSC, 10127214.86 na DCA")


def test_tolerancia_de_um_real_ou_meio_por_cento() -> None:
    """RN-CFE-24 (revisão de 28/11/2026): até R$ 1 ou 0,5% da DCA, o maior dos dois."""
    assert validacao.dentro_da_tolerancia(Decimal("100.99"), Decimal("100.00"))
    assert not validacao.dentro_da_tolerancia(Decimal("101.01"), Decimal("100.00"))
    assert validacao.dentro_da_tolerancia(Decimal(1005000), Decimal(1000000))
    assert not validacao.dentro_da_tolerancia(Decimal("1005000.01"), Decimal(1000000))


def test_fonte_9400000_e_fonte_misturada() -> None:
    """RN-CFE-24, itens 1 e 2: a fonte é achada pela pureza da receita, não pelo código; misturada não serve."""
    canaa_2020 = _msc(
        [
            ("9400000", "17180221", "676101588.40"),
            ("9400000", "19990000", "10580843.24"),
            ("0010000", "11130311", "5"),
        ],
        [("04", "9400000", "12", "361", "500"), ("04", "0010000", "12", "361", "300")],
    )
    misturada = _msc(
        [("500", "17125101", "60"), ("500", "11125001", "40")],
        [("04", "500", "10", "301", "90")],
    )
    saida = siconfi_cfem.identificar("1502152", {2020: canaa_2020, 2021: misturada})
    ident, despesa = saida[2020]
    assert ident.situacao == "receita_sem_despesa" and ident.fontes == ("9400000",)
    assert despesa[("paga", "12", "361")] == (Decimal("800.00"), Decimal("500.00"))
    assert saida[2021][0].situacao == "nao_identificavel" and saida[2021][0].cobertura == 0


def test_fonte_de_outro_ano_gasta_saldo() -> None:
    """RN-CFE-24, item 1: fonte que foi da CFEM em outro ano e não recebe outra receita continua contando."""
    com_receita = _msc([("708", "17125101", "1000000")], [("04", "708", "12", "361", "900000")])
    so_saldo = _msc([("500", "11125001", "10")], [("04", "708", "10", "301", "70000")])
    saida = siconfi_cfem.identificar("1505536", {2023: com_receita, 2024: so_saldo})
    ident, despesa = saida[2024]
    assert ident.situacao == "identificado" and ident.receita_cfem == 0 and ident.fontes == ("708",)
    assert despesa[("paga", "10", "301")] == (Decimal("70000.00"), Decimal("70000.00"))


def test_fonte_base_e_contas_minimas_da_dca() -> None:
    """RN-CFE-24 (05/12/2026): o dígito do exercício sai da fonte; a CFEM da DCA é achada pela descrição, e conta
    e subconta não somam duas vezes."""
    assert siconfi_cfem.fonte_base("2708") == "708" == siconfi_cfem.fonte_base("1708")
    assert siconfi_cfem.fonte_base("19400000") == "9400000"
    itens = [
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.2.51.0.0",
            "conta": "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais - CFEM",
            "valor": 100.0,
        },
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.2.51.0.1",
            "conta": "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais - CFEM",
            "valor": 100.0,
        },
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.2.2.51.0.0",
            "conta": "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais - CFEM",
            "valor": 5.5,
        },
        {
            "coluna": "Deduções - FUNDEB",
            "cod_conta": "RO1.7.1.2.51.0.0",
            "conta": "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais - CFEM",
            "valor": -20.0,
        },
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.9.63.0.0",
            "conta": "Compensação de perdas de ICMS (recursos minerais)",
            "valor": 999.0,
        },
    ]
    receita = siconfi_cfem.receita_dca(itens, "teste")
    assert receita is not None and receita.valor == Decimal("105.50")
    assert receita.contas == ("RO1.7.1.2.51.0.0", "RO1.7.2.2.51.0.0")
    assert siconfi_cfem.receita_dca(itens[-1:], "teste") is None  # sem CFEM declarada: ausente, nunca zero


def test_camara_fora_da_msc_aponta_a_legislativa(tmp_path: Path) -> None:
    """RN-CFE-24 (28/11 e 05/12/2026): sai como divergente, e o relatório aponta a função da diferença."""

    def sem_camara(rota: str, itens: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [i for i in itens if i.get("funcao") != "01"] if rota == "msc_orcamentaria" else itens

    resultado = validacao.validar(coletar(tmp_path, sem_camara))
    cfem = resultado.relatorio["cfem"]
    assert isinstance(cfem, dict)
    fora = cfem["nao_conferidos"]
    assert (
        isinstance(fora, list)
        and fora[0]["chave"] == f"{ENTE}:{ANO}"
        and fora[0]["conferencia"] == "divergente"
    )
    assert "a maior é a Legislativa" in fora[0]["diferencas"][0]
    assert fora[0]["diferencas"][0].split("por função: ")[1].startswith("01 (+")


def test_codigo_e_descricao_que_discordam_viram_alerta() -> None:
    """RN-CFE-24 (05/12/2026): a CFEM é reconhecida pela descrição; o código fora da referência só gera alerta."""
    itens = [
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.2.51.0.0",
            "conta": "Cota-parte da Compensação Financeira pela Exploração de Recursos Minerais",
        },
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.2.99.0.0",
            "conta": "Compensação Financeira pela Exploração de Recursos Minerais - código novo",
        },
        {
            "coluna": "Receitas Brutas Realizadas",
            "cod_conta": "RO1.7.1.9.63.0.0",
            "conta": "Compensação de perdas de ICMS (recursos minerais)",
        },
    ]
    alertas = siconfi_cfem.alertas_natureza(itens)
    assert alertas == (
        "RO1.7.1.2.99.0.0 Compensação Financeira pela Exploração de Recursos Minerais - código novo",
    )


def _municipio(
    codigo: str, receita: str, cfem: str, total: str, populacao: int | None
) -> MunicipioComparacao:
    """Um município sintético que passa na conferência: DCA igual à MSC."""
    totais = {e: Decimal(total) for e in ("empenhada", "liquidada", "paga")}
    ident = IdentificacaoCfem(
        municipio_id=codigo,
        ano=2024,
        situacao="identificado",
        fontes=("708",),
        receita_cfem=Decimal(receita),
        cobertura=Decimal(1),
        despesa_liquidada_cfem=Decimal(cfem),
        totais_msc=totais,
    )
    categorias = {
        (e, c): (n, Decimal(total), Decimal(cfem))
        for e in ("empenhada", "liquidada", "paga")
        for c, n in (("total", "Despesas exceto intraorçamentárias"), ("12", "Educação"))
    }
    return MunicipioComparacao(
        municipio_id=codigo,
        nome=codigo,
        ano=2024,
        populacao=populacao,
        identificacao=ident,
        categorias=categorias,
        totais_dca=totais,
        funcoes_dca={},
        receita_dca=ReceitaDca(Decimal(receita), ("RO1.7.1.2.51.0.0",)),
    )


def test_medias_dos_grupos_sem_foco_com_zero_e_por_habitante(tmp_path: Path) -> None:
    """RN-CFE-24 (28/11/2026), RN-IND-12 (exceção) e RN-MOD-03 (nível grupo): quem entra e como se calcula."""
    lote = coletar(tmp_path)
    picarra = _municipio("1505635", "100", "60", "1000", 10)  # RI
    abaetetuba = _municipio("1500107", "300", "0", "3000", 100)  # Pará, fora da RI
    sem_educacao = {k: v for k, v in abaetetuba.categorias.items() if k[1] != "12"}
    abaetetuba = replace(abaetetuba, categorias=sem_educacao)
    parauapebas = _municipio("1505536", "999999", "1", "999999", 1)  # foco: fica fora
    misturada = replace(
        _municipio("1500131", "50", "0", "500", 5),
        identificacao=replace(
            _municipio("1500131", "50", "0", "500", 5).identificacao, situacao="nao_identificavel"
        ),
    )
    lote = replace(
        lote,
        comparacao={(m.municipio_id, 2024): m for m in (picarra, abaetetuba, parauapebas, misturada)},
    )
    medias, relatorio = validacao.medias_dos_grupos(lote)
    valor = {(o.indicador, o.grupo, o.categoria): o.valor for o in medias}
    assert valor[("receita_cfem_declarada", "mineradores_pa", None)] == Decimal("200.00")
    assert valor[("receita_cfem_declarada", "demais_ri", None)] == Decimal("100.00")
    assert valor[("receita_cfem_declarada_por_habitante", "mineradores_pa", None)] == Decimal(
        "6.50"
    )  # (10 + 3) / 2
    assert valor[("despesa_cfem_paga", "mineradores_pa", "12")] == Decimal(
        "30.00"
    )  # Abaetetuba entra com zero
    assert valor[("despesa_nao_cfem_paga", "mineradores_pa", "total")] == Decimal(
        "1970.00"
    )  # (940 + 3000) / 2
    assert all(o.nivel_territorial == "grupo" and o.municipio_id is None for o in medias)
    # RN-MOD-02: a média não tem edição própria; o número de municípios está em municipios_na_media.
    assert all(o.edicao_fonte is None and o.municipios_na_media for o in medias)
    grupos = relatorio["grupos"]
    assert isinstance(grupos, dict) and grupos["mineradores_pa"]["2024"]["lista"] == ["1500107", "1505635"]
    fora = relatorio["fora_das_medias"]
    assert isinstance(fora, dict) and fora["Parauapebas e Canaã ficam fora das médias"] == 1
    assert fora["CFEM fora de fonte própria ou sem despesa (nao_identificavel)"] == 1


def test_media_por_habitante_exclui_so_membro_sem_populacao(tmp_path: Path) -> None:
    """RN-CFE-24: município sem população sai da média por habitante, preservando os demais."""
    lote = coletar(tmp_path)
    membros = (
        _municipio("1505635", "100", "60", "1000", 10),
        _municipio("1500107", "300", "0", "3000", None),
    )
    lote = replace(lote, comparacao={(m.municipio_id, 2024): m for m in membros})
    medias, relatorio = validacao.medias_dos_grupos(lote)
    assert any(o.indicador == "receita_cfem_declarada" and o.grupo == "mineradores_pa" for o in medias)
    valores = {(o.indicador, o.grupo, o.categoria): o.valor for o in medias}
    assert valores[("receita_cfem_declarada_por_habitante", "mineradores_pa", None)] == Decimal("10.00")
    assert valores[("despesa_cfem_paga_por_habitante", "mineradores_pa", "total")] == Decimal("6.00")
    grupos = relatorio["grupos"]
    assert isinstance(grupos, dict)
    assert grupos["mineradores_pa"]["2024"]["sem_populacao"] == ["1500107"]


def test_por_habitante_dos_municipios_publicados(tmp_path: Path) -> None:
    """RN-IND-12 (exceção de 28/11/2026): Piçarra 2024 por habitante, com a população da DCA (12.794)."""
    resultado = validacao.validar(coletar(tmp_path))
    saida = {
        (o.indicador, o.categoria): o for o in resultado.observacoes if o.nivel_territorial == "município"
    }
    por_habitante = saida[("receita_cfem_declarada_por_habitante", None)]
    assert por_habitante.valor == Decimal("783.74") and por_habitante.unidade == "BRL nominal por habitante"
