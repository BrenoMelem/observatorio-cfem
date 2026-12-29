"""Cache HTTP e escrita de CSV comuns às rotas da camada publicada."""

import hashlib
import uuid
from collections.abc import Iterable

from fastapi import Request
from fastapi.responses import Response

from observatorio.api.services.dimensoes import Pacote

_INSTANCIA = uuid.uuid4().hex
"""Muda a cada partida da API: um deploy que altere o formato da resposta não reaproveita o ETag antigo."""
CACHE_CONTROL = "no-cache"
"""O navegador guarda a resposta, mas sempre pergunta antes de usá-la (decisão do mantenedor de 09/12/2026)."""
CABECALHO_AUSENTES = "X-Indicadores-Ausentes"
DESCRICAO_AUSENTES: dict[str, object] = {
    "description": "IDs separados por vírgula das séries solicitadas ausentes no manifesto do pacote publicado.",
    "schema": {"type": "string"},
}


def cabecalho_indicadores_ausentes(indicadores: Iterable[str], pacote: Pacote) -> dict[str, str]:
    """RN-ENT-04: informa no CSV a ausência sem inventar observações para indicadores novos."""
    ausentes = sorted(set(indicadores) - pacote.definicoes.keys())
    return {CABECALHO_AUSENTES: ",".join(ausentes)} if ausentes else {}


def etag_da_resposta(request: Request, pacote: Pacote) -> str:
    """ETag fraco: a resposta depende só da versão do pacote, da rota, dos parâmetros e do código da API."""
    # O último valor de um parâmetro escalar repetido é o que vale na consulta.
    parametros = sorted(request.query_params.multi_items(), key=lambda item: item[0])
    base = f"{_INSTANCIA}|{pacote.versao}|{request.url.path}|{parametros}"
    return f'W/"{hashlib.sha256(base.encode()).hexdigest()[:32]}"'


def nao_mudou(request: Request, etag: str) -> Response | None:
    """Etapa 5 do plano de desempenho (decisão de 09/12/2026): mesmo ETag no `If-None-Match` responde 304, sem corpo."""
    pedidos = {item.strip() for item in request.headers.get("if-none-match", "").split(",")}
    if etag in pedidos or "*" in pedidos:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": CACHE_CONTROL})
    return None


def texto_seguro(valor: object) -> object:
    """RN-ENT-05: protege células textuais sem alterar os números do CSV."""
    if isinstance(valor, str) and valor.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + valor
    return valor
