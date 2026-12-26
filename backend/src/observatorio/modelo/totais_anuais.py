"""Exceções do total anual da CFEM, iguais na API e nos derivados da montagem (RN-CFE-05, RN-CFE-08)."""

MESES_AUSENTES_NO_ARQUIVO = {("cfem_recebida", 2025): frozenset({7})}
"""RN-CFE-08 (19/11/2026): julho de 2025 falta no arquivo de distribuição; o total de 2025 sai marcado incompleto."""
AVISO_INCOMPLETO = (
    "Total anual incompleto: 11 de 12 meses, sem julho de 2025, ausente no arquivo da ANM (RN-CFE-08); não use "
    "em comparações entre anos."
)
