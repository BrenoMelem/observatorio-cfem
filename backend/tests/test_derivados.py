"""Indicadores que cruzam fontes, calculados na montagem (RN-IND-05, RN-MOD-17, ADR-011)."""

import json
from pathlib import Path

import polars as pl
import pytest
from test_publicacao_cfem import lote_aprovado

from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.publicacao.derivados import Derivador, Tabelas
from observatorio.publicacao.montagem import montar
from observatorio.publicacao.pacote import publicar

SAIDA = "pib_per_capita"  # um id qualquer do manifesto que a CFEM não publica


def _dobro(tabelas: Tabelas) -> list[Observacao]:
    primeira = tabelas["cfem_arrecadada"].row(0, named=True)
    return [Observacao(**{**primeira, "indicador": SAIDA, "valor": primeira["valor"] * 2})]


def _derivador(entradas: set[str], saidas: set[str]) -> Derivador:
    return Derivador("dobro", frozenset(entradas), frozenset(saidas), _dobro)


def _descricao(pasta: Path) -> tuple[DescricaoPacote, Path]:
    descricao = DescricaoPacote.model_validate_json((pasta / "pacote.json").read_bytes())
    return descricao, pasta / "versoes" / descricao.versao


def _parcial(tmp_path: Path, manifesto: Path) -> Path:
    cfem = tmp_path / "cfem"
    publicar(lote_aprovado(tmp_path), cfem, manifesto)
    return cfem


def test_montagem_publica_o_derivado_com_relatorio(tmp_path: Path, manifesto: Path) -> None:
    """RN-IND-05, RN-VPU-06: o derivado entra no pacote com valor decimal e fica no relatório."""
    pasta = tmp_path / "p"
    montar(
        [_parcial(tmp_path, manifesto)],
        pasta,
        manifesto,
        (_derivador({"cfem_arrecadada"}, {SAIDA}),),
    )
    descricao, versao = _descricao(pasta)
    assert {SAIDA, "cfem_arrecadada"} == set(descricao.indicadores)
    origem = pl.read_parquet(versao / "cfem_arrecadada.parquet")
    derivado = pl.read_parquet(versao / f"{SAIDA}.parquet")
    assert derivado.schema["valor"] == pl.Decimal(38, 2)
    assert derivado["valor"][0] == origem["valor"][0] * 2
    relatorio = json.loads((versao / "qualidade-derivados.json").read_bytes())
    assert relatorio["dobro"] == {"situacao": "calculado", "observacoes": {SAIDA: 1}}
    assert SAIDA in json.loads((versao / "consumo_assistente.json").read_bytes())


def test_sem_uma_das_fontes_o_derivado_fica_fora(tmp_path: Path, manifesto: Path) -> None:
    """RN-MOD-10: falta de um parcial não derruba a montagem nem inventa valor."""
    pasta = tmp_path / "p"
    montar(
        [_parcial(tmp_path, manifesto)],
        pasta,
        manifesto,
        (_derivador({"cfem_arrecadada", "populacao_estimada"}, {SAIDA}),),
    )
    descricao, versao = _descricao(pasta)
    assert set(descricao.indicadores) == {"cfem_arrecadada"}
    relatorio = json.loads((versao / "qualidade-derivados.json").read_bytes())
    assert relatorio["dobro"] == {"situacao": "sem_entrada", "faltam": ["populacao_estimada"]}


@pytest.mark.parametrize(
    ("saidas", "erro"), [({"cfem_recebida"}, "não declarados"), ({SAIDA, "cfem_arrecadada"}, "já publicado")]
)
def test_derivado_fora_do_contrato_reprova(
    tmp_path: Path, manifesto: Path, saidas: set[str], erro: str
) -> None:
    """RN-VPU-03: saída não declarada ou repetida reprova a montagem e conserva o pacote anterior."""
    cfem, pasta = _parcial(tmp_path, manifesto), tmp_path / "p"
    anterior = montar([cfem], pasta, manifesto, ())

    def calcular(tabelas: Tabelas) -> list[Observacao]:
        if erro == "não declarados":
            return _dobro(tabelas)
        return [Observacao(**tabelas["cfem_arrecadada"].row(0, named=True))]

    ruim = Derivador("ruim", frozenset({"cfem_arrecadada"}), frozenset(saidas), calcular)
    with pytest.raises(ValueError, match=erro):
        montar([cfem], pasta, manifesto, (ruim,))
    assert _descricao(pasta)[0].versao == anterior


def test_derivador_com_duas_linhas_da_mesma_chave_reprova(tmp_path: Path, manifesto: Path) -> None:
    """RN-VPU-11: o mesmo indicador não pode repetir a chave dentro de um lote derivado."""
    cfem, pasta = _parcial(tmp_path, manifesto), tmp_path / "p"
    anterior = montar([cfem], pasta, manifesto, ())

    def calcular(tabelas: Tabelas) -> list[Observacao]:
        return _dobro(tabelas) * 2

    duplicado = Derivador("duplicado", frozenset({"cfem_arrecadada"}), frozenset({SAIDA}), calcular)
    with pytest.raises(ValueError, match="duplicada"):
        montar([cfem], pasta, manifesto, (duplicado,))
    assert _descricao(pasta)[0].versao == anterior
