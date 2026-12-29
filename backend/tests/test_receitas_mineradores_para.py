"""Composição da receita corrente dos mineradores do Pará (RN-TER-09, RN-IND-14, RN-MOD-18).

Usa a DCA real dos 8 municípios em 2018 e 2024 (`fixtures/siconfi/dca-ic-mineradores-para.json`) e a CFEM declarada que
a MSC de dezembro deles traz. Os percentuais esperados foram recalculados por um script sem código do produto.
"""

import json
from collections import Counter
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from test_siconfi import FIXTURES, buscador

from observatorio import coleta
from observatorio.fontes import siconfi
from observatorio.fontes import siconfi_receitas as receitas
from observatorio.modelo.lote import IdentificacaoCfem, LoteDespesa, MunicipioComparacao, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MINERADORES_DO_PARA_SEM_FOCO, MUNICIPIOS
from observatorio.publicacao import receitas_mineradores_para as grupo
from observatorio.validacao import siconfi as validacao

DCA: dict[str, list[dict[str, Any]]] = json.loads(
    (FIXTURES / "dca-ic-mineradores-para.json").read_text(encoding="utf-8")
)
MSC_SEM_RECEITA: list[dict[str, Any]] = json.loads(
    (FIXTURES / "msc-sem-receita.json").read_text(encoding="utf-8")
)
MARABA, ITAITUBA = "1504208", "1503606"
CFEM_2024 = {
    MARABA: "173377610.78",
    "1505502": "38397103.69",
    "1502772": "47538924.61",
    "1505304": "10911519.85",
    ITAITUBA: "9504926.33",
    "1503903": "19582961.46",
    "1507979": "22814363.56",
    "1503457": "7644340.52",
}
ESPERADO_2024 = {
    "cfem_declarada": "7.39",
    "cota_parte_icms": "15.92",
    "cota_parte_fpm": "12.10",
    "impostos_proprios": "13.58",
    "transferencias_sus": "7.17",
    "transferencias_fundeb": "26.80",
    "iptu": "0.85",
    "issqn": "8.71",
    "demais": "17.04",
}
SEM_SUS = {
    "chave": "1507979:2018:transferencias_sus",
    "motivo": "sem a linha 1.7.1.8.03.0.0 na DCA Anexo I-C",
}
FORA_DA_RI = MINERADORES_DO_PARA_SEM_FOCO.keys() - MUNICIPIOS.keys()


def _comparacao(codigo: str, ano: int, cfem: str, mes: int = 12) -> MunicipioComparacao:
    identificacao = IdentificacaoCfem(
        municipio_id=codigo,
        ano=ano,
        situacao="identificado",
        fontes=("708",),
        receita_cfem=Decimal(cfem),
        cobertura=Decimal(1),
        despesa_liquidada_cfem=Decimal(0),
        totais_msc={},
        mes_referencia=mes,
    )
    return MunicipioComparacao(
        municipio_id=codigo,
        nome=MINERADORES_DO_PARA_SEM_FOCO[codigo],
        ano=ano,
        populacao=None,
        identificacao=identificacao,
        categorias={},
        totais_dca={},
        funcoes_dca={},
        receita_dca=None,
    )


def _lote(cfem: dict[str, str], tmp_path: Path) -> LoteDespesa:
    """Um lote de 2018 e 2024 só com os mineradores: Marabá e Curionópolis nas receitas da RI, os outros 6 nas do grupo."""
    extraidos = {
        (c, a): receitas.extrair_dca(DCA[f"{c}:{a}"], [], a)
        for c in MINERADORES_DO_PARA_SEM_FOCO
        for a in (2018, 2024)
    }
    quando = "2026-12-28T00:00:00+00:00"

    def converter(da_ri: bool) -> tuple[Observacao, ...]:
        dos = {k: v for k, v in extraidos.items() if (k[0] in MUNICIPIOS) == da_ri}
        return receitas.converter(dos, (), quando, MINERADORES_DO_PARA_SEM_FOCO)

    fora = {k: v for k, v in extraidos.items() if k[0] in FORA_DA_RI}
    return replace(
        siconfi.coletar(tmp_path / "vazio", buscador(), anos=[], municipios=[], uf_comparacao=None),
        anos=(2018, 2024),
        ano_corrente=2026,
        receitas=converter(True),
        receitas_mineradores=converter(False),
        ausencias_mineradores={(c, a, i): m for (c, a), v in fora.items() for i, m in v.ausentes.items()},
        avisos_mineradores={(c, a, i): m for (c, a), v in fora.items() for i, m in v.avisos.items()},
        comparacao={(c, 2024): _comparacao(c, 2024, v) for c, v in cfem.items()},
    )


def _aprovadas(lote: LoteDespesa) -> list[Observacao]:
    """As receitas de Marabá e Curionópolis e a CFEM declarada delas, como a validação da RI as publica."""
    saida, _ = validacao.conferir_receitas(lote)
    modelo = next(o for o in saida if o.indicador == receitas.INDICADOR_BRUTA)
    return saida + [
        modelo.model_copy(
            update={
                "indicador": "receita_cfem_declarada",
                "municipio_id": c,
                "ano": ano,
                "municipio_nome": MUNICIPIOS[c],
                "valor": m.identificacao.receita_cfem,
                "mes_referencia": m.identificacao.mes_referencia,
                "conferencia": "divergente" if c == MARABA else "conferido",
            }
        )
        for (c, ano), m in lote.comparacao.items()
        if c in MUNICIPIOS
    ]


def _calcular(lote: LoteDespesa, ano: int) -> tuple[dict[str, Observacao], dict[str, object]]:
    partes, relatorio = validacao.partes_dos_mineradores_para(lote, _aprovadas(lote), grupo.ENTRADAS)
    return {str(o.categoria): o for o in grupo.calcular(partes) if o.ano == ano}, relatorio


def test_composicao_de_2024_e_soma_sobre_soma(tmp_path: Path) -> None:
    """RN-MOD-18, RN-IND-14: os percentuais do recálculo independente; só o grupo sai, e as partes fecham em 100%."""
    saida, relatorio = _calcular(_lote(CFEM_2024, tmp_path), 2024)
    assert {c: str(o.valor) for c, o in saida.items()} == ESPERADO_2024
    empilhadas = [Decimal(v) for c, v in ESPERADO_2024.items() if c not in ("iptu", "issqn")]
    assert sum(empilhadas) == Decimal("100.00")
    for o in saida.values():
        assert (o.nivel_territorial, o.grupo, o.municipio_id) == ("grupo", "maiores_mineradores_para", None)
        assert o.indicador == "percentual_na_receita_corrente_maiores_mineradores_para"
        assert o.municipios_na_media == 8 and o.edicao_fonte is None and o.estado_validacao == "validado"
        assert o.aviso is not None and "Ipixuna do Pará" in o.aviso
    # RN-VPU-07: a pior marca das partes; os itens da DCA dos 6 de fora da RI não têm referência.
    assert saida["cfem_declarada"].conferencia == "divergente"
    assert saida["cota_parte_icms"].conferencia == "sem referência"
    assert relatorio["sem_valor_fora_da_ri"] == [SEM_SUS]


def test_parte_que_falta_em_um_municipio_sai_ausente_com_o_nome(tmp_path: Path) -> None:
    """RN-TER-02, RN-MOD-10: em 2018, Terra Santa não tem a conta do SUS; as outras partes saem."""
    saida, relatorio = _calcular(_lote(CFEM_2024, tmp_path), 2018)
    sus = saida["transferencias_sus"]
    assert sus.valor is None and sus.natureza_valor == "ausente" and sus.conferencia is None
    assert sus.aviso is not None and sus.aviso.endswith("sem o que esta parte exige: Terra Santa.")
    assert "exige os 8 municípios" in sus.aviso and sus.municipios_na_media is None
    assert str(saida["cota_parte_icms"].valor) == "18.58" and str(saida["cota_parte_fpm"].valor) == "11.98"
    # RN-CFE-24: antes de 2019 a composição não tem a CFEM nem as demais receitas, como na RI.
    assert not {"cfem_declarada", "demais"} & saida.keys()
    assert relatorio["sem_valor_fora_da_ri"] == [SEM_SUS]


def test_municipio_sem_dca_tira_todas_as_partes_do_ano(tmp_path: Path) -> None:
    """RN-TER-02: sem a DCA de um dos 8, nenhuma parte do ano tem valor; ninguém entra como zero."""
    lote = _lote(CFEM_2024, tmp_path)
    sem_ipixuna = tuple(o for o in lote.receitas_mineradores if o.municipio_id != "1503457")
    saida, _ = _calcular(replace(lote, receitas_mineradores=sem_ipixuna), 2018)
    assert saida and all(o.valor is None for o in saida.values())
    aviso = saida["cota_parte_icms"].aviso
    assert aviso is not None and "sem valor publicado no ano: Ipixuna do Pará" in aviso


def test_sem_msc_faltam_a_cfem_e_as_demais(tmp_path: Path) -> None:
    """RN-CFE-24, RN-MOD-10: sem a MSC de Itaituba, a CFEM e `demais` saem ausentes, e o resto da pilha sai."""
    cfem = {c: v for c, v in CFEM_2024.items() if c != ITAITUBA}
    saida, relatorio = _calcular(_lote(cfem, tmp_path), 2024)
    assert {c for c, o in saida.items() if o.valor is None} == {"cfem_declarada", "demais"}
    assert all("Itaituba" in str(saida[c].aviso) for c in ("cfem_declarada", "demais"))
    assert relatorio["sem_valor_fora_da_ri"] == [
        SEM_SUS,
        {
            "chave": f"{ITAITUBA}:2024:receita_cfem_declarada",
            "motivo": "sem MSC de dezembro, novembro ou outubro",
        },
    ]


def test_msc_sem_receita_nao_vira_zero(tmp_path: Path) -> None:
    """RN-MOD-10: a MSC de Itaituba de dezembro de 2019 existe, mas sem conta de receita; a CFEM fica ausente."""
    lote = _lote(CFEM_2024 | {ITAITUBA: "0"}, tmp_path)
    chave = (ITAITUBA, 2024, "receita_cfem_declarada")
    ausencias = {**lote.ausencias_mineradores, chave: "MSC sem nenhuma linha de receita realizada"}
    saida, relatorio = _calcular(replace(lote, ausencias_mineradores=ausencias), 2024)
    assert {c for c, o in saida.items() if o.valor is None} == {"cfem_declarada", "demais"}
    assert "Itaituba" in str(saida["cfem_declarada"].aviso)
    assert relatorio["sem_valor_fora_da_ri"] == [
        {"chave": f"{ITAITUBA}:2024:receita_cfem_declarada", "motivo": ausencias[chave]},
        SEM_SUS,
    ]


def test_msc_so_ate_outubro_leva_o_mes_e_tira_as_demais(tmp_path: Path) -> None:
    """RN-CFE-24: um ano declarado só até outubro marca a CFEM do grupo e deixa `demais` sem valor, como na RI."""
    lote = _lote(CFEM_2024, tmp_path)
    comparacao = {**lote.comparacao, (ITAITUBA, 2024): _comparacao(ITAITUBA, 2024, "9504926.33", mes=10)}
    saida, _ = _calcular(replace(lote, comparacao=comparacao), 2024)
    assert saida["cfem_declarada"].mes_referencia == 10 and "só até o mês" in str(
        saida["cfem_declarada"].aviso
    )
    assert saida["demais"].valor is None and "Itaituba" in str(saida["demais"].aviso)


def test_coleta_guarda_a_dca_dos_seis_sem_consulta_nova(tmp_path: Path) -> None:
    """RN-IND-14: a DCA I-C que a divisão do ICMS já baixa serve à composição; cada consulta é feita uma vez."""
    cadastro = [
        {"cod_ibge": int(c), "ente": n, "uf": "PA", "esfera": "M", "populacao": 1000}
        for c, n in MINERADORES_DO_PARA_SEM_FOCO.items()
    ]
    consultas: Counter[tuple[str, str]] = Counter()

    def buscar(url: str) -> bytes:
        partes = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        rota = partes.path.rsplit("/", 1)[1]
        itens: list[dict[str, Any]] = []
        if rota == "entes":
            itens = cadastro
        elif q.get("no_anexo") == "DCA-Anexo I-C":
            consultas[(q["id_ente"], q["an_exercicio"])] += 1
            itens = DCA.get(f"{q['id_ente']}:{q['an_exercicio']}", [])
        elif "msc" in rota and (q["id_ente"], q["an_referencia"]) == (ITAITUBA, "2019"):
            itens = MSC_SEM_RECEITA
        return json.dumps({"items": itens, "hasMore": False}).encode()

    da_ri = [c for c in MINERADORES_DO_PARA_SEM_FOCO if c in MUNICIPIOS]
    lote = siconfi.coletar(
        tmp_path / "bruto", buscar, anos=[2018, 2019, 2024], municipios=da_ri, entregas=(), ano_corrente=2026
    )
    assert set(consultas.values()) == {1} and len(consultas) == 24
    assert {o.municipio_id for o in lote.receitas_mineradores} == FORA_DA_RI
    assert not {o.municipio_id for o in lote.receitas} & FORA_DA_RI  # não são publicados um a um
    icms = {
        (o.municipio_id, o.ano): o.valor
        for o in lote.receitas_mineradores
        if o.indicador == "cota_parte_icms"
    }
    assert icms == {k: v for k, v in lote.icms_uf.items() if k[0] in FORA_DA_RI and k[1] != 2019}
    assert lote.ausencias_mineradores[("1507979", 2018, "transferencias_sus")]
    # RN-MOD-10: a MSC entregue sem conta de receita não é CFEM zero.
    assert (ITAITUBA, 2019) in lote.comparacao
    assert "sem nenhuma linha" in lote.ausencias_mineradores[(ITAITUBA, 2019, "receita_cfem_declarada")]


def test_lote_leva_o_grupo_e_o_relatorio(tmp_path: Path) -> None:
    """RN-VPU-06, RN-TMP-02: o grupo entra no lote aprovado e no relatório; lote reprovado não muda."""
    lote = _lote(CFEM_2024, tmp_path)
    base = Resultado(True, tuple(_aprovadas(lote)), (), {"indicadores": ["iptu"], "receitas": {"anos": 1}})
    novo = coleta._com_mineradores_do_para(lote, base)
    assert novo.observacoes[: len(base.observacoes)] == base.observacoes
    do_grupo = novo.observacoes[len(base.observacoes) :]
    assert {o.indicador for o in do_grupo} == {grupo.INDICADOR}
    assert len(do_grupo) == 16  # 7 partes em 2018 e 9 em 2024
    assert not {o.municipio_id for o in novo.observacoes} & FORA_DA_RI
    receitas_rel = novo.relatorio["receitas"]
    assert isinstance(receitas_rel, dict) and receitas_rel["anos"] == 1
    assert receitas_rel["mineradores_para"]["linhas"] == 16
    assert receitas_rel["mineradores_para"]["sem_valor"] == ["2018:transferencias_sus"]
    assert novo.relatorio["indicadores"] == ["iptu", grupo.INDICADOR]
    assert grupo.INDICADOR in coleta.INDICADORES_SICONFI
    reprovado = Resultado(False, (), ("erro",), {})
    assert coleta._com_mineradores_do_para(lote, reprovado) is reprovado
