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

MINERADORES_DO_PARA: dict[str, str] = {
    "1505536": "Parauapebas",
    "1502152": "Canaã dos Carajás",
    "1504208": "Marabá",
    "1505502": "Paragominas",
    "1502772": "Curionópolis",
    "1505304": "Oriximiná",
    "1503606": "Itaituba",
    "1503903": "Juruti",
    "1507979": "Terra Santa",
    "1503457": "Ipixuna do Pará",
}
"""RN-TER-09 (28/12/2026): os 10 municípios do Pará que mais geraram CFEM na soma de 2015 a 2024, pela arrecadação da
ANM. Lista fixa, na ordem do valor, para toda a série. É a única cópia da lista: os grupos abaixo saem dela."""

MAIORES_MINERADORES_PARA = "maiores_mineradores_para"
MINERADORES_DO_PARA_SEM_FOCO = {c: n for c, n in MINERADORES_DO_PARA.items() if c not in MUNICIPIOS_FOCO}
"""RN-TER-09: os 8 da média do Pará, o grupo `maiores_mineradores_para`. Não é `mineradores_pa`, da CFEM declarada
(RN-CFE-24), nem `maiores_mineradores`, os que mais recebem CFEM no Brasil."""

MINERADORES_RI = "mineradores_ri"
NAO_MINERADORES_RI = "nao_mineradores_ri"
GRUPOS_DA_RI: dict[str, dict[str, str]] = {
    MINERADORES_RI: {c: n for c, n in MUNICIPIOS.items() if c in MINERADORES_DO_PARA},
    NAO_MINERADORES_RI: {c: n for c, n in MUNICIPIOS.items() if c not in MINERADORES_DO_PARA},
}
"""Os dois grupos em que a RI se divide na despesa por habitante (RN-MOD-18, 28/12/2026): os 4 mineradores
(Parauapebas, Canaã dos Carajás, Marabá e Curionópolis), que são os da RI entre os 10 que mais geraram CFEM no Pará de
2015 a 2024 (RN-TER-09), e os outros 8. Não são `mineradores_pa` nem `demais_ri`, da
CFEM declarada (RN-CFE-24), nem `maiores_mineradores` (RN-TER-09)."""
