"""Territórios oficiais RN-TER-01; porte explícito do laboratório."""

MUNICIPIOS: dict[str, str] = {
    "1501576": "Bom Jesus do Tocantins",
    "1501758": "Brejo Grande do Araguaia",
    "1502152": "Canaã dos Carajás",
    "1502772": "Curionópolis",
    "1502954": "Eldorado do Carajás",
    "1504208": "Marabá",
    "1505494": "Palestina do Pará",
    "1505536": "Parauapebas",
    "1505635": "Piçarra",
    "1507151": "São Domingos do Araguaia",
    "1507458": "São Geraldo do Araguaia",
    "1507508": "São João do Araguaia",
}

CAMPOS: tuple[str, ...] = (
    "indicador",
    "municipio_id",
    "municipio_nome",
    "nivel_territorial",
    "ano",
    "mes",
    "valor",
    "unidade",
    "natureza_valor",
    "estado_validacao",
    "fonte",
    "edicao_fonte",
    "atualizado_em",
    "versao_tratamento",
    "categoria",
    "categoria_nome",
    "grupo",
)

MUNICIPIOS_FOCO = frozenset({"1505536", "1502152"})
"""Parauapebas e Canaã dos Carajás (RN-TER-13)."""

MINERADORES_RI = "mineradores_ri"
NAO_MINERADORES_RI = "nao_mineradores_ri"
_MINERADORES = frozenset({"1505536", "1502152", "1504208", "1502772"})
GRUPOS_DA_RI: dict[str, dict[str, str]] = {
    MINERADORES_RI: {c: n for c, n in MUNICIPIOS.items() if c in _MINERADORES},
    NAO_MINERADORES_RI: {c: n for c, n in MUNICIPIOS.items() if c not in _MINERADORES},
}
"""Os dois grupos em que a RI se divide na despesa por habitante (RN-MOD-18, 28/12/2026): os 4 mineradores
(Parauapebas, Canaã dos Carajás, Marabá e Curionópolis), que são os da RI entre os 10 que mais geraram CFEM no Pará de
2015 a 2024 (RN-TER-09), e os outros 8. Não são `mineradores_pa` nem `demais_ri`, da
CFEM declarada (RN-CFE-24), nem `maiores_mineradores` (RN-TER-09)."""
