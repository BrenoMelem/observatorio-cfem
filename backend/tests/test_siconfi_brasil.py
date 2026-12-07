"""Coleta do Brasil em partes para as médias `_br` (RN-CFE-24, decisões de 30/11 e 05/12/2026).

O cadastro de entes da fixture tem um município de Minas Gerais (Abadia dos Dourados, 3100104); para ele, a API
falsa devolve o recorte real de Piçarra 2024 (`fixtures/siconfi/README.md`) com o código trocado, e página vazia
para o resto. Assim o ciclo passa pela triagem, pela MSC e pela carga nas médias sem rede.
"""

import json
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from test_siconfi import FIXTURES, coletar

from observatorio.fontes import siconfi, siconfi_brasil
from observatorio.validacao import siconfi as validacao

MG = "3100104"
AGORA = datetime(2025, 1, 15, tzinfo=UTC)  # anos 2019 a 2025; triagem de 2019 a 2024


def _api(falha_ic: bool = False, falha_msc: bool = False) -> siconfi.Buscar:
    """Recorte real de Piçarra 2024 servido como se fosse de Minas Gerais; vazio para o resto."""

    def buscar(url: str) -> bytes:
        partes = urlparse(url)
        rota = partes.path.rsplit("/", 1)[1]
        consulta = {k: v[0] for k, v in parse_qs(partes.query).items()}
        itens: list[dict[str, Any]] = []
        if rota == "entes":
            itens = json.loads((FIXTURES / "entes.json").read_text(encoding="utf-8"))["items"]
        elif (
            consulta.get("id_ente") == MG
            and int(consulta.get("an_exercicio") or consulta["an_referencia"]) == 2024
        ):
            if rota == "msc_orcamentaria":
                if falha_msc:
                    raise ValueError("MSC inacessível (teste)")
                nome = "msc.json"
            elif consulta.get("no_anexo") == "DCA-Anexo I-D":
                nome = "dca-id.json"
            elif consulta.get("no_anexo") == "DCA-Anexo I-C":
                if falha_ic:
                    raise ValueError("SICONFI inacessível (teste)")
                nome = "dca-ic.json"
            else:
                nome = "dca.json"
            itens = [
                {**i, "cod_ibge": int(MG)}
                for i in json.loads((FIXTURES / nome).read_text(encoding="utf-8"))["items"]
            ]
        return json.dumps({"items": itens, "hasMore": False}).encode()

    return buscar


def test_ciclo_completo_e_medias_do_brasil(tmp_path: Path) -> None:
    """RN-CFE-24 (05/12/2026): triagem pela DCA I-C, MSC dos candidatos, ciclo completo e médias `_br`."""
    estado = tmp_path / "brasil"
    resumo = siconfi_brasil.avancar(estado, _api(), prazo=600, agora=AGORA, ritmo=0)
    assert resumo["situacao"] == "completo", resumo
    assert (
        resumo["municipios"] == 1 and resumo["candidatos"] == 1 and resumo["com_msc"] == 1
    )  # o Pará fica fora
    assert siconfi_brasil.avancar(estado, _api(), agora=AGORA, ritmo=0)["situacao"] == "sem_mudanca"
    brasil, ciclo = siconfi_brasil.carregar(estado)
    municipio = brasil[(MG, 2024)]
    assert municipio.uf == "MG" and municipio.identificacao.situacao == "identificado"
    assert municipio.identificacao.receita_cfem == Decimal("10027214.86")
    assert municipio.receita_dca is not None and municipio.receita_dca.valor == Decimal("10027214.86")
    assert municipio.populacao == 12794  # a da DCA do ano (a do recorte de Piçarra), antes do cadastro
    assert ciclo["ciclo"] == "2025-01" and isinstance(ciclo["sha256"], str)
    # A serialização preserva o município inteiro.
    assert siconfi_brasil.de_json(siconfi_brasil.para_json(municipio)) == municipio

    lote = coletar(tmp_path / "pa")
    sem_brasil, _ = validacao.medias_dos_grupos(lote)
    assert not any(o.grupo and o.grupo.endswith("_br") for o in sem_brasil)
    medias, relatorio = validacao.medias_dos_grupos(replace(lote, comparacao_brasil=brasil))
    grupos = relatorio["grupos"]
    assert isinstance(grupos, dict)
    assert grupos["mineradores_br"]["2024"]["lista"] == ["1505635", MG]  # Pará incluído, sem o foco
    assert grupos["mineradores_pa"]["2024"]["lista"] == ["1505635"]
    receita = next(
        o
        for o in medias
        if o.grupo == "mineradores_br" and o.indicador == "receita_cfem_declarada" and o.ano == 2024
    )
    assert receita.valor == Decimal("10027214.86") and receita.municipios_na_media == 2


def test_prazo_esgotado_continua_na_proxima_execucao(tmp_path: Path) -> None:
    """RN-CFE-24 (05/12/2026): sem tempo, o ciclo fica em andamento e não entra nas médias."""
    estado = tmp_path / "brasil"
    resumo = siconfi_brasil.avancar(estado, _api(), prazo=0, agora=AGORA, ritmo=0)
    assert resumo["situacao"] == "em_andamento" and resumo["triados"] == 0
    with pytest.raises(ValueError, match="incompleto"):
        siconfi_brasil.carregar(estado)
    assert siconfi_brasil.avancar(estado, _api(), prazo=600, agora=AGORA, ritmo=0)["situacao"] == "completo"
    # Mês novo: novo ciclo, do zero.
    novo = siconfi_brasil.avancar(estado, _api(), prazo=0, agora=datetime(2025, 2, 1, tzinfo=UTC), ritmo=0)
    assert novo["ciclo"] == "2025-02" and novo["situacao"] == "em_andamento"


def test_falha_na_triagem_vira_candidato_depois_de_duas_execucoes(tmp_path: Path) -> None:
    """Como o notebook: a DCA que não pôde ser lida põe o município na lista da MSC, por precaução."""
    estado = tmp_path / "brasil"
    primeira = siconfi_brasil.avancar(estado, _api(falha_ic=True), prazo=600, agora=AGORA, ritmo=0)
    assert primeira["situacao"] == "em_andamento" and primeira["falhas"] == 1
    segunda = siconfi_brasil.avancar(estado, _api(falha_ic=True), prazo=600, agora=AGORA, ritmo=0)
    assert segunda["situacao"] == "completo" and segunda["falhas_triagem"] == 1 and segunda["candidatos"] == 1
    brasil, _ = siconfi_brasil.carregar(estado)
    assert brasil[(MG, 2024)].receita_dca is None  # sem DCA I-C: sem referência da receita


def test_falha_na_msc_nao_completa_o_ciclo(tmp_path: Path) -> None:
    """RN-CFE-24: a média do Brasil espera o resultado de todos os candidatos, mesmo após duas falhas."""
    estado = tmp_path / "brasil"
    for _ in range(2):
        resumo = siconfi_brasil.avancar(estado, _api(falha_msc=True), prazo=600, agora=AGORA, ritmo=0)
    assert resumo["situacao"] == "em_andamento" and resumo["falhas"] == 1
    with pytest.raises(ValueError, match="incompleto"):
        siconfi_brasil.carregar(estado)
    assert siconfi_brasil.avancar(estado, _api(), prazo=600, agora=AGORA, ritmo=0)["situacao"] == "completo"


def test_hash_do_ciclo_inclui_investimento_da_triagem(tmp_path: Path) -> None:
    """RN-ENT-12: corrigir a DCA I-D de um ciclo completo exige republicar a média do Brasil."""
    estado = tmp_path / "brasil"
    assert siconfi_brasil.avancar(estado, _api(), prazo=600, agora=AGORA, ritmo=0)["situacao"] == "completo"
    _, antes = siconfi_brasil.carregar(estado)
    caminho = estado / siconfi_brasil.TRIAGEM / f"{MG}.json"
    triagem = json.loads(caminho.read_text(encoding="utf-8"))
    triagem["anos"]["2024"]["investimento"][0] = "19713459.43"
    caminho.write_text(json.dumps(triagem), encoding="utf-8")
    _, depois = siconfi_brasil.carregar(estado)
    assert antes["sha256"] != depois["sha256"]


def test_linha_de_comando_do_brasil(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A coleta do Brasil na linha de comando falha de forma explícita sem a pasta do ciclo."""
    from observatorio import coleta

    monkeypatch.setattr("sys.argv", ["coleta", "siconfi-brasil"])
    with pytest.raises(SystemExit):
        coleta.main()
    resumo = coleta.executar_siconfi_brasil(tmp_path / "brasil", 0, _api())
    assert resumo["situacao"] == "em_andamento"


def test_triagem_guarda_o_investimento_e_ciclo_antigo_recomeca(tmp_path: Path) -> None:
    """RN-ENT-12 (06/12/2026): a triagem guarda o investimento pago e a despesa paga total da DCA I-D; um
    ciclo gravado antes disso (versão 1) recomeça, porque não tem o Anexo I-D."""
    estado = tmp_path / "brasil"
    assert siconfi_brasil.avancar(estado, _api(), prazo=600, agora=AGORA, ritmo=0)["situacao"] == "completo"
    investimento = siconfi_brasil.carregar_investimento(estado)
    assert investimento == {(MG, 2024): (Decimal("19713458.43"), Decimal("114701495.15"))}
    progresso = json.loads((estado / siconfi_brasil.ESTADO).read_text(encoding="utf-8"))
    progresso["versao"] = 1
    (estado / siconfi_brasil.ESTADO).write_text(json.dumps(progresso), encoding="utf-8")
    novo = siconfi_brasil.avancar(estado, _api(), prazo=0, agora=AGORA, ritmo=0)
    assert novo["situacao"] == "em_andamento" and novo["triados"] == 0
