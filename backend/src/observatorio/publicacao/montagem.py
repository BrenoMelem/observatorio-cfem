"""Monta o pacote publicado a partir dos pacotes parciais aprovados de cada fonte (RN-VPU-01/03, ADR-011).

Cada fonte publica o seu pacote parcial (só os indicadores dela) depois de aprovada na validação; esta
montagem junta o último parcial de cada fonte, confere os hashes e troca o ponteiro por último. Uma fonte
não conhece as outras, e nenhuma coleta parte do pacote de outra. Os indicadores que cruzam fontes são calculados
aqui, sobre os parciais aprovados (`derivados.py`). Com o parcial do IPCA, o manifesto do pacote ganha a data-base e a
definição de cada valor real (`valor_real.py`, RN-MOD-28).
"""

import hashlib
import io
import json
import re
from pathlib import Path

import polars as pl

from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import ArquivoIndicador, DescricaoPacote
from observatorio.modelo.valor_real import INDICADOR as IPCA
from observatorio.publicacao.contas_prontas import POPULACAO_BRASIL_DIVERGENTE
from observatorio.publicacao.derivados import DERIVADORES, Derivador, derivar
from observatorio.publicacao.pacote import atualizar_nomes, escrever_parquet, gravar_versao
from observatorio.publicacao.valor_real import completar_manifesto

_RELATORIO = re.compile(r"qualidade-[a-z]+(?:-[a-z]+)*\.json")


def _ler_parcial(pasta: Path) -> tuple[DescricaoPacote, dict[str, bytes]]:
    """RN-VPU-01: lê um pacote parcial e confere o hash de cada arquivo antes de usá-lo."""
    ponteiro = pasta / "pacote.json"
    if not ponteiro.is_file():
        raise ValueError(f"Pacote parcial sem pacote.json: {pasta}")
    descricao = DescricaoPacote.model_validate_json(ponteiro.read_bytes())
    arquivos: dict[str, bytes] = {}
    for nome, resumo in descricao.arquivos.items():
        conteudo = (pasta / "versoes" / descricao.versao / nome).read_bytes()
        if hashlib.sha256(conteudo).hexdigest() != resumo:
            raise ValueError(f"Pacote parcial corrompido: {pasta} ({nome})")
        arquivos[nome] = conteudo
    return descricao, arquivos


def _populacao_divergente(relatorio: bytes) -> pl.DataFrame | None:
    """RN-VPU-07: os totais do Brasil que a trava da população barrou, do relatório dela; None num parcial antigo."""
    conferencia = json.loads(relatorio).get("conferencia") or {}
    linhas = (conferencia.get("brasil") or {}).get("divergentes")
    if linhas is None:
        return None
    observacoes = [Observacao.model_validate(x) for x in linhas]
    return pl.read_parquet(io.BytesIO(escrever_parquet(observacoes))) if observacoes else pl.DataFrame()


def _acrescentar_derivados(
    derivadores: tuple[Derivador, ...],
    arquivos: dict[str, bytes],
    indicadores: dict[str, ArquivoIndicador],
    controle: dict[str, object],
) -> None:
    """RN-IND-05: calcula os derivados entre fontes e os junta aos arquivos do pacote, com o relatório."""
    entradas = {i for d in derivadores for i in d.entradas | d.opcionais} & indicadores.keys()
    # Só as entradas são lidas; as demais ficam como tabelas vazias, para acusar um derivado repetido.
    tabelas = {
        i: pl.read_parquet(io.BytesIO(arquivos[item.arquivo])) if i in entradas else pl.DataFrame()
        for i, item in indicadores.items()
    }
    if (lido := arquivos.get("qualidade-populacao.json")) and (
        tabela := _populacao_divergente(lido)
    ) is not None:
        tabelas[POPULACAO_BRASIL_DIVERGENTE] = tabela  # não é indicador: só o PIB per capita do Brasil a lê
    observacoes, relatorio = derivar(tabelas, derivadores)
    for indicador in sorted({o.indicador for o in observacoes}):
        linhas = [o for o in observacoes if o.indicador == indicador]
        arquivo = f"{indicador}.parquet"
        arquivos[arquivo] = escrever_parquet(linhas)
        indicadores[indicador] = ArquivoIndicador(
            arquivo=arquivo,
            sha256=hashlib.sha256(arquivos[arquivo]).hexdigest(),
            ano_referencia=max(o.ano for o in linhas),
            atualizado_em=max(o.atualizado_em or "" for o in linhas),
        )
        controle.setdefault(
            indicador, {"habilitado": True, "motivo": "Calculado sobre indicadores publicados (RN-IND-05)"}
        )
    arquivos["qualidade-derivados.json"] = json.dumps(relatorio, ensure_ascii=False, sort_keys=True).encode()


def montar(
    parciais: list[Path],
    pasta: Path,
    manifesto: Path,
    derivadores: tuple[Derivador, ...] = DERIVADORES,
) -> str:
    """RN-VPU-03: junta os parciais num pacote novo; erro em qualquer um conserva o pacote anterior."""
    if not parciais:
        raise ValueError("Nenhum pacote parcial para montar")
    arquivos: dict[str, bytes] = {}
    indicadores: dict[str, ArquivoIndicador] = {}
    controle: dict[str, object] = {}
    for parcial in parciais:
        descricao, conteudos = _ler_parcial(parcial)
        do_parcial = dict(descricao.indicadores)
        atualizar_nomes(conteudos, do_parcial)
        for indicador, item in do_parcial.items():
            if indicador in indicadores:
                raise ValueError(f"Indicador {indicador} em mais de um pacote parcial")
            indicadores[indicador] = item
            arquivos[item.arquivo] = conteudos[item.arquivo]
        for nome, conteudo in conteudos.items():
            if _RELATORIO.fullmatch(nome) or nome == "populacao.json":
                if nome in arquivos and arquivos[nome] != conteudo:
                    raise ValueError(f"Arquivo {nome} diferente em dois pacotes parciais")
                arquivos[nome] = conteudo
        lido = json.loads(conteudos["consumo_assistente.json"])
        if not isinstance(lido, dict):
            raise TypeError("Controle de consumo do assistente inválido")
        controle.update(lido)
    if "populacao_estimada" in indicadores:
        arquivos.pop("populacao.json", None)  # o parquet da fonte substitui o formato da Fase 1 (RN-FNT-01)
    if derivadores:
        _acrescentar_derivados(derivadores, arquivos, indicadores, controle)
    definicoes = json.loads(manifesto.read_bytes())
    if not isinstance(definicoes, dict) or any(i not in definicoes for i in indicadores):
        raise ValueError("Manifesto sem algum indicador publicado (RN-MOD-25)")
    arquivos["indicadores.json"] = manifesto.read_bytes()
    if IPCA in indicadores:  # sem o parcial do IPCA, o pacote sai só com os nominais (RN-MOD-26)
        arquivos["indicadores.json"] = completar_manifesto(
            arquivos["indicadores.json"], arquivos[indicadores[IPCA].arquivo]
        )
    arquivos["consumo_assistente.json"] = json.dumps(controle, ensure_ascii=False).encode()
    hashes = {nome: hashlib.sha256(conteudo).hexdigest() for nome, conteudo in arquivos.items()}
    indicadores = {
        k: item.model_copy(update={"sha256": hashes[item.arquivo]}) for k, item in indicadores.items()
    }
    pasta.mkdir(parents=True, exist_ok=True)
    trava = pasta / ".publicando"
    trava.open("x").close()
    try:
        return gravar_versao(pasta, arquivos, hashes, indicadores)
    finally:
        trava.unlink(missing_ok=True)
