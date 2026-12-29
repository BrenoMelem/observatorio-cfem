"""Exceções do total anual da CFEM, iguais na API e nos derivados da montagem (RN-CFE-05, RN-CFE-08)."""

from collections.abc import Iterable

from observatorio.modelo.observacao import Observacao

AVISO_INCOMPLETO = (
    "Total anual incompleto: 11 de 12 meses, sem julho de 2025, ausente no arquivo da ANM (RN-CFE-08); não use "
    "em comparações entre anos."
)


def meses_tolerados(observacoes: Iterable[Observacao]) -> frozenset[int]:
    """RN-CFE-08: usa a condição registrada na edição; suporta os pacotes anteriores à marcação."""
    de_2025 = [o for o in observacoes if o.indicador == "cfem_recebida" and o.ano == 2025 and o.mes]
    if not de_2025 or any(o.mes == 7 for o in de_2025):
        return frozenset()
    if any(AVISO_INCOMPLETO in (o.aviso or "") for o in de_2025):
        return frozenset({7})
    return frozenset({7}) if all(o.versao_tratamento == "1.0.0" for o in de_2025) else frozenset()
