"""Apoio aos testes que publicam uma versão nova na mesma pasta com a API já servindo a anterior."""

from observatorio.api.repositories.publicacao import PublicacaoInvalida
from observatorio.api.services import dimensoes


def esperar_versao_nova() -> None:
    """D3 (decisão de 09/12/2026): a API serve a versão anterior enquanto lê a nova em segundo plano.

    Dispara essa leitura, se ainda não começou, e espera ela terminar, para o teste consultar a versão nova.
    """
    try:
        dimensoes.ler_pacote()
    except PublicacaoInvalida:
        return  # a versão nova (ou a anterior) é inválida: a consulta seguinte responde 503
    leitura = dimensoes._ESTADO.leitura
    if leitura is not None:
        leitura.join(timeout=10)
