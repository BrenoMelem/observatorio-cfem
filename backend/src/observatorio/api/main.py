"""Aplicação FastAPI da camada publicada; o OpenAPI gerado aqui é o contrato do front."""

import logging
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from observatorio import config
from observatorio.api.controllers.agregacoes import router as router_agregacoes
from observatorio.api.controllers.dimensoes import router
from observatorio.api.controllers.resumos import router as router_resumos
from observatorio.api.dtos.publicacao import Saude
from observatorio.api.repositories.publicacao import (
    PublicacaoInvalida,
)
from observatorio.api.services.dimensoes import ler_pacote

DESCRICAO = """
Dados públicos sobre a CFEM e indicadores dos 12 municípios da Região de Integração Carajás (PA).

A API lê **só o pacote publicado** (RN-ENT-01): um lote entra no pacote apenas depois de validado contra
publicação oficial independente, e um lote reprovado não substitui o anterior (RN-VPU-01, RN-VPU-03).

- **As contas vêm prontas.** Soma, média, percentual, índice e variação saem daqui; o consumidor só apresenta.
- **Ausência não é zero.** Município ou mês sem observação é lacuna (RN-CFE-07).
- **Dinheiro é texto decimal** (`"120784171.37"`), para não perder centavos (RN-CFE-11).
- **`versao_dados`** identifica o pacote publicado; serve para invalidar cache no front.
- Somente leitura, sem autenticação.
"""
TAGS = [
    {"name": "dimensoes", "description": "Observações por dimensão do observatório, em JSON ou CSV."},
    {
        "name": "agregacoes",
        "description": "Somas, participações e rankings da CFEM na RI Carajás, calculados sobre o pacote publicado.",
    },
    {
        "name": "resumos",
        "description": "Variação entre anos, soma, maior e menor valor de cada série, sobre o pacote publicado.",
    },
    {"name": "indicadores", "description": "Situação de publicação de cada indicador."},
    {"name": "saude", "description": "Estado do pacote publicado."},
]

_log = logging.getLogger(__name__)


def _ler_na_partida() -> None:
    """Lê o pacote em segundo plano; um pacote inválido fica no log e em `/saude` (RN-ENT-01, RN-VPU-01)."""
    try:
        ler_pacote()
    except PublicacaoInvalida as erro:
        _log.warning("Pacote publicado não carregado na partida: %s", erro)


@asynccontextmanager
async def ciclo_de_vida(aplicacao: FastAPI) -> AsyncIterator[None]:
    """RN-ENT-01: começa a ler o pacote ao iniciar, sem atrasar a partida (decisão do mantenedor de 09/12/2026).

    A API aceita conexões na hora. Quem chega durante a leitura, inclusive `/saude`, espera a trava de
    `services/dimensoes.py` e usa a mesma leitura; assim `/saude` só responde "pronto" com o pacote lido.
    """
    leitura = threading.Thread(target=_ler_na_partida, name="leitura-do-pacote", daemon=True)
    aplicacao.state.leitura_inicial = leitura
    leitura.start()
    yield


app = FastAPI(
    title="Observatório CFEM — camada publicada",
    lifespan=ciclo_de_vida,
    version="0.1.0",
    description=DESCRICAO.strip(),
    openapi_tags=TAGS,
)
app.include_router(router)
app.include_router(router_agregacoes)
app.include_router(router_resumos)
# Compressão gzip (decisão do mantenedor de 09/12/2026, etapa 4 do plano de desempenho): a página econômica cai de
# ~989 KB para ~35 KB. Nível 5: quase o tamanho do nível 9 com metade do processador. Quem não pede gzip recebe sem.
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
if config.carregar().cors_origens:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.carregar().cors_origens),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["Link"],
    )


@app.get(
    "/saude",
    response_model=Saude,
    response_model_exclude_none=True,
    tags=["saude"],
    summary="Estado do pacote publicado",
)
def saude() -> Saude:
    """Pronto só com manifesto e ao menos uma observação publicada lidos e validados (RN-ENT-01)."""
    try:
        pacote = ler_pacote()
    except PublicacaoInvalida as erro:
        return Saude(estado="publicacao_invalida", motivo=str(erro))
    return Saude(estado="pronto" if pacote.populacao else "sem_publicacao")
