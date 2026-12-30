"""Lê exclusivamente o pacote publicado, sem consultar fonte externa (RN-ENT-01)."""

import hashlib
import io
import json
from pathlib import Path

import polars as pl
from pydantic import ValidationError

from observatorio import config
from observatorio.api.dtos.publicacao import Observacao
from observatorio.modelo.pacote import RENOMEADOS, DescricaoPacote

MANIFESTO = "indicadores.json"
CAMPOS_MANIFESTO = ("fonte", "metodo", "limitacoes")
CAMPOS_OPCIONAIS = {
    "categoria",
    "categoria_nome",
    "grupo",
    "conferencia",
    "municipios_na_media",
    "aviso",
    "mes_referencia",
    "conta_contabil",
    "territorio_id",
    "territorio_nome",
    "substancia",
    "titular_id",
    "titular_nome",
    "titular_tipo",
    "processo_cobranca",
    "numero_auto",
    "processo_minerario",
    "ano_publicacao",
    "mes_publicacao",
}
CAMPOS_INTEIROS = {"municipios_na_media", "mes_referencia", "ano_publicacao", "mes_publicacao"}


class PublicacaoInvalida(Exception):
    pass


def resolver_pacote(pasta: Path | None = None) -> tuple[Path, DescricaoPacote | None]:
    """RN-ENT-01: lê o ponteiro uma vez; arquivos ficam numa versão imutável."""
    raiz = pasta or pasta_publicada()
    descricao = ler_ponteiro(raiz)
    if descricao is None:
        return raiz, None  # compatibilidade explícita com publicação de população da Fase 1
    versao = raiz / "versoes" / descricao.versao
    conferir_versao(versao, descricao)
    return versao, descricao


def ler_ponteiro(raiz: Path) -> DescricaoPacote | None:
    """Lê o manifesto que aponta para a versão publicada (RN-ENT-01)."""
    try:
        conteudo = (raiz / "pacote.json").read_bytes()
    except FileNotFoundError:
        return None
    except OSError as erro:
        raise PublicacaoInvalida("Pacote publicado ilegível") from erro
    try:
        return DescricaoPacote.model_validate_json(conteudo)
    except ValueError as erro:
        raise PublicacaoInvalida("Integridade do pacote publicado inválida") from erro


def conferir_versao(versao: Path, descricao: DescricaoPacote) -> None:
    """RN-ENT-01: confere o SHA-256 de todos os arquivos de uma versão contra a descrição do pacote."""
    try:
        for nome, resumo in descricao.arquivos.items():
            if hashlib.sha256((versao / nome).read_bytes()).hexdigest() != resumo:
                raise ValueError("Hash divergente")
    except (OSError, ValueError) as erro:
        raise PublicacaoInvalida("Integridade do pacote publicado inválida") from erro


def indicadores_publicados(pasta: Path, descricao: DescricaoPacote) -> list[Observacao]:
    """RN-VPU-01, RN-MOD-03: confere tipos, chaves, indicador e estado em cada parquet."""
    observacoes: list[Observacao] = []
    try:
        if len({RENOMEADOS.get(i, i) for i in descricao.indicadores}) != len(descricao.indicadores):
            raise ValueError("Indicador publicado com o nome anterior e o atual")
        for indicador, item in descricao.indicadores.items():
            conteudo = (pasta / item.arquivo).read_bytes()
            if hashlib.sha256(conteudo).hexdigest() != item.sha256:
                raise ValueError("Hash divergente")
            tabela = pl.read_parquet(io.BytesIO(conteudo))
            faltam = set(Observacao.model_fields) - set(tabela.columns)
            if faltam and faltam <= CAMPOS_OPCIONAIS:
                # Pacotes anteriores a 25/11/2026 não têm as colunas de categoria, os anteriores a 28/11/2026
                # não têm a de grupo e os anteriores a 05/12/2026 não têm conferência, número de municípios,
                # aviso nem mês de referência (RN-MOD-03, RN-CFE-24), nem a conta contábil (RN-ENT-12); os
                # anteriores a 19/12/2026 não têm o território dos níveis estado e país (RN-MOD-03);
                # os anteriores a 24/12/2026 não têm a substância e o titular; os anteriores a
                # 25/12/2026 não têm os campos da autuação (RN-CFE-13); os anteriores a 30/12/2026 não têm o tipo do
                # titular (RN-CFE-18).
                tabela = tabela.with_columns(
                    pl.lit(None, dtype=pl.Int64 if c in CAMPOS_INTEIROS else pl.String).alias(c)
                    for c in sorted(faltam)
                )
            if set(tabela.columns) != set(Observacao.model_fields):
                raise ValueError("Esquema de observação inválido")
            if tabela.schema["ano"] != pl.Int64 or tabela.schema["mes"] != pl.Int64:
                raise ValueError("Tipos temporais inválidos")
            monetario = tabela.height > 0 and (
                indicador.startswith("cfem_") or bool(tabela["unidade"].str.starts_with("BRL").any())
            )
            if monetario and tabela.schema["valor"] != pl.Decimal(38, 2):
                raise ValueError("Dinheiro sem precisão decimal")  # RN-CFE-11
            linhas = [Observacao.model_validate(linha) for linha in tabela.iter_rows(named=True)]
            # RN-CFE-06: "provisório" só no último ano publicado (o ano aberto); o resto é validado.
            ultimo_ano = max((o.ano for o in linhas), default=0)
            if any(
                o.indicador != indicador or (o.estado_validacao != "validado" and o.ano != ultimo_ano)
                for o in linhas
            ):
                raise ValueError("Indicador ou estado inválido")
            chaves = [
                (
                    o.municipio_id,
                    o.grupo,
                    o.territorio_id,
                    o.ano,
                    o.mes,
                    o.categoria,
                    o.substancia,
                    o.titular_id,
                    o.processo_cobranca,
                    o.numero_auto,
                )
                for o in linhas
            ]
            if len(chaves) != len(set(chaves)):
                raise ValueError("Chaves duplicadas")
            if (atual := RENOMEADOS.get(indicador)) is not None:
                linhas = [o.model_copy(update={"indicador": atual}) for o in linhas]
            observacoes.extend(linhas)
        return observacoes
    # Bytes trocados podem dar pânico no polars, que não é `Exception`.
    except (OSError, ValueError, pl.exceptions.PolarsError, pl.exceptions.PanicException) as erro:
        raise PublicacaoInvalida("Observações publicadas inválidas") from erro


def pasta_publicada() -> Path:
    return config.carregar().publicado_dir


def _ler_json(caminho: Path) -> object:
    """JSON do pacote cujo texto pode voltar a UTF-8: um surrogate isolado (`"\\ud800"`) só falharia na resposta."""
    bruto: object = json.loads(caminho.read_text(encoding="utf-8"))
    json.dumps(bruto, ensure_ascii=False).encode()  # UnicodeEncodeError é ValueError
    return bruto


def normalizar_ids(indicadores: dict[str, dict[str, object]]) -> dict[str, dict[str, object]]:
    """RN-FNT-02: interpreta os manifestos anteriores à renomeação do PIB sem modificar o pacote."""
    atuais = {RENOMEADOS.get(id_, id_): definicao for id_, definicao in indicadores.items()}
    if len(atuais) != len(indicadores):
        raise PublicacaoInvalida("Manifesto contém o nome anterior e o atual de um indicador")
    return atuais


def manifesto_publicado(pasta: Path | None = None) -> dict[str, dict[str, object]]:
    """Manifesto de indicadores (RN-MOD-25), lido de dentro do pacote publicado (ADR-014)."""
    caminho = (pasta or pasta_publicada()) / MANIFESTO
    try:
        bruto = _ler_json(caminho)
    except FileNotFoundError as erro:
        raise PublicacaoInvalida("Pacote publicado sem o manifesto de indicadores") from erro
    except OSError as erro:  # permissão, pasta no lugar do arquivo etc.
        raise PublicacaoInvalida("Manifesto de indicadores ilegível") from erro
    except (ValueError, RecursionError) as erro:  # RecursionError: JSON aninhado demais
        raise PublicacaoInvalida("Manifesto de indicadores inválido") from erro
    if not isinstance(bruto, dict) or not all(
        isinstance(d, dict) and all(isinstance(d.get(c), str) for c in CAMPOS_MANIFESTO)
        for d in bruto.values()
    ):
        raise PublicacaoInvalida("Manifesto de indicadores inválido")
    return normalizar_ids(bruto)


def populacao_publicada(pasta: Path | None = None) -> list[Observacao]:
    caminho = (pasta or pasta_publicada()) / "populacao.json"
    try:
        bruto = _ler_json(caminho)
        if not isinstance(bruto, list):
            raise PublicacaoInvalida("Publicação de população não é uma lista")
        linhas = [Observacao.model_validate(o) for o in bruto]
        if any(o.indicador != "populacao_estimada" or o.estado_validacao != "validado" for o in linhas):
            raise PublicacaoInvalida("Publicação de população contém indicador ou validação incompatível")
        chaves = [(o.municipio_id, o.ano, o.mes) for o in linhas]
        if len(chaves) != len(set(chaves)):
            raise PublicacaoInvalida("Publicação de população contém duplicatas")
        return linhas
    except FileNotFoundError:
        return []
    except OSError as erro:  # permissão, pasta no lugar do arquivo etc.
        raise PublicacaoInvalida("Publicação de população ilegível") from erro
    except (ValueError, ValidationError, RecursionError) as erro:
        raise PublicacaoInvalida("Publicação de população inválida") from erro
