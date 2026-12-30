"""Consulta por dimensão e status, preservando ausências como lacunas."""

import hashlib
import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal

from observatorio.api.dtos.publicacao import (
    Metadados,
    Observacao,
    RespostaDimensao,
    StatusDaConsulta,
    StatusIndicador,
    ValorReal,
)
from observatorio.api.repositories.publicacao import (
    PublicacaoInvalida,
    conferir_versao,
    indicadores_publicados,
    ler_ponteiro,
    manifesto_publicado,
    normalizar_ids,
    populacao_publicada,
    resolver_pacote,
)
from observatorio.api.services import valor_real
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.modelo.territorios import MINERADORES_DO_PARA_SEM_FOCO
from observatorio.modelo.totais_anuais import AVISO_INCOMPLETO, meses_tolerados
from observatorio.modelo.valor_real import AVISO_PIB, DO_PIB, SUFIXO, Correcao, nominal_de, tem_valor_real
from observatorio.modelo.valor_real import INDICADOR as IPCA

MEDIAS_CFEM = (
    "cfem_arrecadada_media",
    "cfem_arrecadada_media_acumulada",
    "cfem_cota_municipal_media",
    "cfem_cota_municipal_media_acumulada",
    "cfem_cota_municipal_regra_atual_media",
    "cfem_cota_municipal_regra_atual_media_acumulada",
)
MEDIAS_DO_PERIODO = (
    "cfem_arrecadada_media_periodo",
    "cfem_cota_municipal_media_periodo",
    "cfem_cota_municipal_regra_atual_media_periodo",
)
MEDIA_POR_SUBSTANCIA = "cfem_arrecadada_media_substancia"
POSICOES = ("cfem_arrecadada_posicao", "cfem_arrecadada_municipios_no_ranking")
MEDIAS_MINERADORES_PARA = (
    "cfem_arrecadada_media_maiores_mineradores_para",
    "cfem_arrecadada_media_maiores_mineradores_para_acumulada",
    "cfem_cota_municipal_media_maiores_mineradores_para",
    "cfem_cota_municipal_media_maiores_mineradores_para_acumulada",
    "cfem_cota_municipal_regra_atual_media_maiores_mineradores_para",
    "cfem_cota_municipal_regra_atual_media_maiores_mineradores_para_acumulada",
)
PERIODO_MINERADORES_PARA = (
    "cfem_arrecadada_media_maiores_mineradores_para_periodo",
    "cfem_cota_municipal_media_maiores_mineradores_para_periodo",
    "cfem_cota_municipal_regra_atual_media_maiores_mineradores_para_periodo",
)
"""RN-TER-09, RN-CFE-27: as médias dos 8 mineradores do Pará (nível `grupo`), separadas das da RI, do Pará e do Brasil."""
COMPLEMENTOS_CFEM = (
    *MEDIAS_DO_PERIODO,
    MEDIA_POR_SUBSTANCIA,
    *POSICOES,
    *MEDIAS_MINERADORES_PARA,
    *PERIODO_MINERADORES_PARA,
)
"""Saem da coleta da CFEM arrecadada desde 28/12/2026; um parcial anterior não os tem."""
AUTUACOES = ("cfem_autuada", "cfem_autuacao", "cfem_autuada_media")
POR_HABITANTE_IBGE = (
    "cfem_arrecadada_por_habitante",
    "cfem_recebida_por_habitante",
    "despesa_funcao_empenhada_por_habitante",
    "despesa_funcao_liquidada_por_habitante",
    "despesa_funcao_paga_por_habitante",
    "investimento_pago_por_habitante",
)
"""Valores por habitante com a população do IBGE (RN-IND-12); os demais `_por_habitante` usam a da DCA."""
IMPOSTOS = (
    "impostos_proprios",
    "iptu",
    "issqn",
    "cota_parte_fpm",
    "percentual_impostos_na_receita_corrente",
    "percentual_impostos_no_pib",
)
REPASSES = ("transferencias_sus", "transferencias_fundeb")
"""SUS e FUNDEB, itens da composição da receita (RN-IND-14, 28/12/2026)."""
CFEM_DCA = "receita_cfem_declarada_dca"
PERCENTUAL_CFEM_DCA = "percentual_cfem_declarada_dca_na_receita_corrente"
"""CFEM declarada na DCA de 2013 a 2018, separada da série da MSC (RN-CFE-24, 28/12/2026)."""
PIB_PER_CAPITA_BRASIL = "pib_per_capita_brasil"
CONTAS_DO_PIB = (
    "pib_per_capita_ri",
    PIB_PER_CAPITA_BRASIL,
    "pib_indice",
    "participacao_municipio_no_pib_ri",
    "percentual_setor_no_vab",
)
CONTAS_DO_SICONFI = (
    "percentual_na_receita_corrente",
    "despesa_funcao_empenhada_percentual",
    "despesa_funcao_liquidada_percentual",
    "despesa_funcao_paga_percentual",
    "investimento_pago_media_ri",
)
MEDIAS_ANUAIS_DE_PRECO = ("preco_minerio_ferro_spot_media_anual", "preco_cobre_media_anual")
POPULACAO_BRASIL = ("populacao_estimada_brasil", "populacao_censitaria_brasil")
"""O total do Brasil, separado dos municípios (RN-IND-12, 30/12/2026)."""
POPULACAO_MEDIA = "populacao_estimada_media_ri"
POR_HABITANTE_RI = (
    "despesa_funcao_empenhada_por_habitante_ri",
    "despesa_funcao_liquidada_por_habitante_ri",
    "despesa_funcao_paga_por_habitante_ri",
    "investimento_pago_por_habitante_ri",
)
"""RN-MOD-18, RN-IND-12: a razão da RI, soma dos 12 ÷ população dos 12, separada da série dos municípios."""
DESPESA_GRUPOS_RI = (
    "despesa_funcao_empenhada_por_habitante_grupos_ri",
    "despesa_funcao_liquidada_por_habitante_grupos_ri",
    "despesa_funcao_paga_por_habitante_grupos_ri",
)
"""RN-MOD-18: a mesma razão da RI, para os 4 mineradores dela e para os outros 8 (nível `grupo`)."""
MAIORES_MINERADORES = (
    "pib_per_capita_maiores_mineradores",
    "despesa_funcao_empenhada_por_habitante_maiores_mineradores",
    "despesa_funcao_liquidada_por_habitante_maiores_mineradores",
    "despesa_funcao_paga_por_habitante_maiores_mineradores",
    "investimento_pago_por_habitante_maiores_mineradores",
)
"""RN-TER-09, RN-MOD-18: a mesma razão da RI, para os dez municípios que mais recebem CFEM (nível `grupo`)."""
RECEITAS_MINERADORES_PARA = "percentual_na_receita_corrente_maiores_mineradores_para"
"""RN-TER-09, RN-IND-14: a composição da receita dos 8 mineradores do Pará (nível `grupo`), com a conta da RI."""
FINANCAS_BRASIL = (
    "investimento_pago_por_habitante_brasil",
    "despesa_funcao_empenhada_por_habitante_brasil",
    "despesa_funcao_liquidada_por_habitante_brasil",
    "despesa_funcao_paga_por_habitante_brasil",
    "percentual_na_receita_corrente_brasil",
)
"""RN-MOD-18, RN-ENT-12: soma ÷ soma dos municípios do país que declararam no ano (nível `pais`)."""
CONTAS_PRONTAS = (
    *CONTAS_DO_PIB,
    *CONTAS_DO_SICONFI,
    PERCENTUAL_CFEM_DCA,
    *MEDIAS_ANUAIS_DE_PRECO,
    POPULACAO_MEDIA,
    *POR_HABITANTE_RI,
    *DESPESA_GRUPOS_RI,
)
"""RN-ENT-01 (26/12/2026): as contas fixas, calculadas na montagem para o consumidor só apresentar."""
DIMENSOES = {
    "social": (
        "populacao_estimada",
        "populacao_censitaria",
        *POPULACAO_BRASIL,
        POPULACAO_MEDIA,
        "despesa_funcao_empenhada",
        "despesa_funcao_liquidada",
        "despesa_funcao_paga",
    ),
    "economica": (
        "cfem_arrecadada",
        "cfem_arrecadada_detalhada",
        "cfem_arrecadada_media",
        "cfem_arrecadada_media_acumulada",
        "cfem_cota_municipal_media",
        "cfem_cota_municipal_media_acumulada",
        "cfem_cota_municipal_regra_atual_media",
        "cfem_cota_municipal_regra_atual_media_acumulada",
        *COMPLEMENTOS_CFEM,
        "cfem_autuada",
        "cfem_autuacao",
        "cfem_autuada_media",
        "cfem_recebida",
        "cfem_estimada",
        "cfem_estimada_regra_atual",
        "preco_minerio_ferro_contrato",
        "preco_minerio_ferro_spot",
        "preco_cobre",
        "pib",
        "pib_per_capita",
        "participacao_pib_para",
        "participacao_pib_brasil",
        "atividade_principal_vab",
        "pib_impostos_liquidos",
        "vab_total",
        "vab_agropecuaria",
        "vab_industria",
        "vab_servicos",
        "vab_administracao_publica",
        "despesa_funcao_empenhada",
        "despesa_funcao_liquidada",
        "despesa_funcao_paga",
        "receita_cfem_declarada",
        "despesa_cfem_empenhada",
        "despesa_cfem_liquidada",
        "despesa_cfem_paga",
        "despesa_nao_cfem_empenhada",
        "despesa_nao_cfem_liquidada",
        "despesa_nao_cfem_paga",
        "receita_cfem_declarada_por_habitante",
        "despesa_cfem_empenhada_por_habitante",
        "despesa_cfem_liquidada_por_habitante",
        "despesa_cfem_paga_por_habitante",
        "despesa_nao_cfem_empenhada_por_habitante",
        "despesa_nao_cfem_liquidada_por_habitante",
        "despesa_nao_cfem_paga_por_habitante",
        "receita_total_declarada",
        "despesa_total_empenhada",
        "despesa_total_liquidada",
        "despesa_total_paga",
        "despesa_total_empenhada_por_habitante",
        "despesa_total_liquidada_por_habitante",
        "despesa_total_paga_por_habitante",
        "percentual_cfem_na_area_empenhada",
        "percentual_cfem_na_area_liquidada",
        "percentual_cfem_na_area_paga",
        "percentual_despesa_com_cfem_empenhada",
        "percentual_despesa_com_cfem_liquidada",
        "percentual_despesa_com_cfem_paga",
        "percentual_cfem_executada_empenhada",
        "percentual_cfem_executada_liquidada",
        "percentual_cfem_executada_paga",
        "receita_corrente_bruta",
        "receita_corrente_liquida_fundeb",
        "cota_parte_icms",
        "participacao_icms_na_ri",
        "participacao_ri_no_icms_pa",
        "investimento_pago",
        "percentual_investimento_na_despesa",
        *POR_HABITANTE_IBGE,
        *IMPOSTOS,
        *REPASSES,
        CFEM_DCA,
        PERCENTUAL_CFEM_DCA,
        *CONTAS_DO_PIB,
        *CONTAS_DO_SICONFI,
        *MEDIAS_ANUAIS_DE_PRECO,
        *POR_HABITANTE_RI,
        *DESPESA_GRUPOS_RI,
        *MAIORES_MINERADORES,
        RECEITAS_MINERADORES_PARA,
        *FINANCAS_BRASIL,
        IPCA,
    ),
    "ambiental": ("despesa_funcao_empenhada", "despesa_funcao_liquidada", "despesa_funcao_paga"),
    "institucional": ("despesa_funcao_empenhada", "despesa_funcao_liquidada", "despesa_funcao_paga"),
}
MOTIVOS = {
    "cfem_arrecadada": "Lote da API CFEM sem homologação demonstrada para esta camada (RN-VPU-10).",
    "cfem_arrecadada_detalhada": "Sai com a próxima coleta aprovada da CFEM arrecadada (RN-CFE-28).",
    **dict.fromkeys(MEDIAS_CFEM, "Sai com a próxima coleta aprovada da CFEM arrecadada (RN-CFE-27)."),
    **dict.fromkeys(
        COMPLEMENTOS_CFEM,
        "O pacote publicado vem de uma coleta da CFEM arrecadada anterior a esta série; ela sai com a próxima aprovada.",
    ),
    **dict.fromkeys(AUTUACOES, "Sai com a primeira coleta aprovada das autuações da ANM (RN-CFE-13)."),
    "cfem_recebida": (
        "Distribuição da CFEM da ANM sem publicação homologada nesta camada (RN-CFE-10, RN-CFE-12): falta a "
        "referência capturada da página da ANM ou nenhum lote foi aprovado."
    ),
    **{
        indicador: (
            "Estimativa da CFEM pela lei sem publicação homologada nesta camada (RN-CFE-25, RN-CFE-26): ela sai "
            "da CFEM arrecadada aprovada, na mesma coleta."
        )
        for indicador in ("cfem_estimada", "cfem_estimada_regra_atual")
    },
    "preco_minerio_ferro_contrato": "Série do Pink Sheet sem publicação homologada nesta camada (RN-TMP-13, RN-VPU-07).",
    "preco_minerio_ferro_spot": "Série do Pink Sheet sem publicação homologada nesta camada (RN-TMP-13, RN-VPU-07).",
    "preco_cobre": "Série do Pink Sheet sem publicação homologada nesta camada (RN-FNT-05, RN-VPU-07).",
    **{
        indicador: "CFEM declarada pelo município no SICONFI sem publicação homologada nesta camada (RN-CFE-24)."
        for indicador in (
            "receita_cfem_declarada",
            "despesa_cfem_empenhada",
            "despesa_cfem_liquidada",
            "despesa_cfem_paga",
            "despesa_nao_cfem_empenhada",
            "despesa_nao_cfem_liquidada",
            "despesa_nao_cfem_paga",
            "receita_cfem_declarada_por_habitante",
            "despesa_cfem_empenhada_por_habitante",
            "despesa_cfem_liquidada_por_habitante",
            "despesa_cfem_paga_por_habitante",
            "despesa_nao_cfem_empenhada_por_habitante",
            "despesa_nao_cfem_liquidada_por_habitante",
            "despesa_nao_cfem_paga_por_habitante",
            "receita_total_declarada",
            "despesa_total_empenhada",
            "despesa_total_liquidada",
            "despesa_total_paga",
            "despesa_total_empenhada_por_habitante",
            "despesa_total_liquidada_por_habitante",
            "despesa_total_paga_por_habitante",
            "percentual_cfem_na_area_empenhada",
            "percentual_cfem_na_area_liquidada",
            "percentual_cfem_na_area_paga",
            "percentual_despesa_com_cfem_empenhada",
            "percentual_despesa_com_cfem_liquidada",
            "percentual_despesa_com_cfem_paga",
            "percentual_cfem_executada_empenhada",
            "percentual_cfem_executada_liquidada",
            "percentual_cfem_executada_paga",
        )
    },
    **{
        indicador: "Receitas e investimento da DCA do SICONFI sem publicação homologada nesta camada (RN-ENT-12)."
        for indicador in (
            "receita_corrente_bruta",
            "receita_corrente_liquida_fundeb",
            "cota_parte_icms",
            "participacao_icms_na_ri",
            "participacao_ri_no_icms_pa",
            "investimento_pago",
            "percentual_investimento_na_despesa",
        )
    },
    **{
        indicador: "PIB dos Municípios do SIDRA sem publicação homologada nesta camada (RN-FNT-02)."
        for indicador in (
            "pib",
            "participacao_pib_para",
            "participacao_pib_brasil",
            "pib_impostos_liquidos",
            "vab_total",
            "vab_agropecuaria",
            "vab_industria",
            "vab_servicos",
            "vab_administracao_publica",
        )
    },
    **dict.fromkeys((*IMPOSTOS, *REPASSES), "Sai com a próxima coleta aprovada do SICONFI (RN-IND-14)."),
    CFEM_DCA: "Sai com a próxima coleta aprovada do SICONFI (RN-CFE-24).",
    "percentual_impostos_no_pib": (
        "Calculado na montagem do pacote: sai quando ele tem os impostos próprios do SICONFI e o PIB do IBGE (RN-IND-14)."
    ),
    "pib_per_capita": "PIB dos Municípios, base 2010–2023 do IBGE, sem publicação homologada para o per capita.",
    **dict.fromkeys(
        ("populacao_estimada", "populacao_censitaria", *POPULACAO_BRASIL),
        "Sai com a primeira coleta aprovada da população do IBGE (RN-FNT-01, RN-IND-12).",
    ),
    **dict.fromkeys(
        POR_HABITANTE_IBGE,
        "Calculado na montagem do pacote; falta a publicação do valor de origem ou a da população do IBGE "
        "(RN-IND-12).",
    ),
    **dict.fromkeys(
        CONTAS_PRONTAS,
        "Calculado na montagem do pacote; falta a publicação de algum valor de origem (RN-ENT-01).",
    ),
    **dict.fromkeys(
        MAIORES_MINERADORES, "Sai com a primeira coleta aprovada dos maiores mineradores (RN-TER-09)."
    ),
    RECEITAS_MINERADORES_PARA: "Sai com a próxima coleta aprovada do SICONFI (RN-TER-09, RN-IND-14).",
    **dict.fromkeys(
        FINANCAS_BRASIL,
        "Sai quando completar o primeiro ciclo mensal da coleta do Brasil com os dados desde 2013 (RN-ENT-12).",
    ),
    IPCA: "Sai com a primeira coleta aprovada do IPCA (RN-MOD-28).",
    "atividade_principal_vab": (
        "PIB dos Municípios, base 2010–2023 do IBGE, sem publicação homologada das atividades (RN-FNT-02)."
    ),
}
PIB_REGIONAL = frozenset({"pib", "participacao_pib_para", "participacao_pib_brasil"})
RECEITAS_DCA = frozenset(
    {
        "receita_corrente_bruta",
        "receita_corrente_liquida_fundeb",
        "cota_parte_icms",
        "participacao_icms_na_ri",
        "participacao_ri_no_icms_pa",
        "investimento_pago",
        "percentual_investimento_na_despesa",
    }
)
LACUNAS = {
    "social": [
        "Censo, emprego, educação, saúde, pobreza, segurança, moradia e saneamento: sem publicação homologada nesta camada."
    ],
    "economica": [
        (
            "Estimativa da CFEM pela lei: os totais do Pará e do Brasil saem só em ano fechado; o Brasil só no ano "
            "em que a soma do arquivo confere em 1% com a tabela da ANM (RN-CFE-26)."
        ),
        (
            "Receita corrente, cota-parte do ICMS, divisão do ICMS e investimento: o ano corrente fica ausente até "
            "a DCA (RN-ENT-12)."
        ),
        (
            "Impostos próprios, IPTU, ISSQN e FPM: o ano corrente fica ausente até a DCA; a proporção do PIB vai só "
            "até o último ano com PIB municipal (RN-IND-14)."
        ),
        (
            "Valor adicionado por setor e atividades de maior valor adicionado: o IBGE publicou 2022 e 2023 só com o "
            "PIB e o PIB per capita; não há indústria extrativa em separado por município (RN-FNT-02)."
        ),
        (
            "Despesa com fonte CFEM e percentuais: município e ano com a CFEM em fonte misturada ficam fora "
            "(RN-CFE-24); o motivo está no relatório de qualidade do SICONFI."
        ),
        (
            "CFEM declarada: de 2013 a 2018 vem da DCA, em indicador próprio, e só para os municípios que a declararam em "
            "conta própria; a composição da receita corrente não a traz nesses anos (RN-CFE-24)."
        ),
        (
            "Valores por habitante com a população do IBGE: 2007 e 2010 ficam ausentes, porque o IBGE não publicou "
            "estimativa municipal nesses anos (RN-IND-12)."
        ),
        (
            "PIB per capita do Brasil: ausente em 2010, sem estimativa da população. 2012 sai com `conferencia` = "
            "`divergente`: o total do Brasil no SIDRA difere 0,02% da soma dos municípios (RN-IND-12, RN-VPU-07)."
        ),
        (
            "Investimento e despesa por função por habitante da RI: ausentes no ano em que falta algum dos 12 "
            "municípios; o `aviso` diz quais (RN-TER-02). Função sem linha conta como zero se a soma das funções do "
            "município fecha com o total; subfunção sem linha conta como falta (RN-MOD-10)."
        ),
        (
            "Despesa por função por habitante dos mineradores e dos não mineradores da RI: ausente no ano em que falta "
            "algum município do grupo, com o nome no `aviso`; função e subfunção sem linha seguem o tratamento da RI "
            "(RN-TER-02, RN-MOD-10)."
        ),
        (
            "Valores por habitante dos maiores mineradores: ausentes no ano em que falta algum dos 10 municípios, com o "
            "nome no `aviso`; função e subfunção sem linha seguem o tratamento da RI (RN-TER-09, RN-MOD-18)."
        ),
        (
            "Composição da receita corrente dos mineradores do Pará: ausente no ano em que a parte falta em algum dos 8 "
            "municípios, com o nome no `aviso`; sem CFEM declarada e sem `demais` antes de 2019 (RN-TER-09, RN-IND-14)."
        ),
    ],
    "ambiental": ["Uso do solo, emissões e saneamento domiciliar: sem publicação homologada nesta camada."],
    "institucional": ["Índices compostos, receita e gestão pública: sem publicação homologada nesta camada."],
}


MAX_LINHAS = 25_000
"""Teto de linhas por resposta (decisão do mantenedor de 26/12/2026): a dimensão econômica inteira dava 1,1 GiB de CSV
e levava a API a 4,9 GiB de memória. Cada indicador cabe inteiro, e o CSV aberto continua completo (RN-ENT-03)."""


class RespostaGrande(Exception):
    """O recorte passa de `MAX_LINHAS`; a mensagem diz como reduzi-lo."""


class SemValorReal(ValueError):
    """RN-MOD-28: pediram o `*_real` de um indicador que não o tem."""


def conferir_tamanho(
    linhas: int, como: str = "peça menos `indicador` por vez ou filtre por `categoria`"
) -> None:
    """RN-ENT-03: recusa o recorte grande antes de montar a resposta."""
    if linhas > MAX_LINHAS:
        raise RespostaGrande(f"O recorte tem {linhas} linhas e o limite é {MAX_LINHAS}: {como}")


@dataclass(frozen=True)
class _Resumo:
    """O que o status diz da série inteira; não muda enquanto o pacote é o mesmo."""

    ano_referencia: int | None
    atualizado_em: str | None
    edicao: str | None


@dataclass(frozen=True)
class Pacote:
    """O pacote publicado lido uma vez por requisição, para não misturar versões se ele for trocado no meio."""

    definicoes: dict[str, dict[str, object]]
    populacao: list[Observacao]
    versao: str
    consumo: dict[str, dict[str, object]] | None = None
    por_indicador: dict[str, list[Observacao]] = field(init=False, repr=False, compare=False)
    resumos: dict[str, "_Resumo"] = field(init=False, repr=False, compare=False, default_factory=dict)
    """Preenchido no primeiro uso de cada indicador (`_resumo`)."""
    correcao: Correcao | None = field(init=False, repr=False, compare=False)
    """O IPCA e a data-base (RN-MOD-28); nulo se o pacote não os traz."""

    def __post_init__(self) -> None:
        indice: dict[str, list[Observacao]] = defaultdict(list)
        for observacao in self.populacao:
            indice[observacao.indicador].append(observacao)
        object.__setattr__(self, "por_indicador", dict(indice))
        object.__setattr__(self, "correcao", valor_real.ler_correcao(self.definicoes, self.por_indicador))


_log = logging.getLogger(__name__)

Chave = tuple[Path, str]
"""Pasta da versão (resolvida) e conteúdo do ponteiro: a mesma chave dá os mesmos arquivos, porque a versão é imutável."""

NOVA_TENTATIVA_S = 60.0
"""Depois de uma falha, a versão responde 503 na hora por este tempo e só então é lida de novo (D3, 09/12/2026)."""


@dataclass(frozen=True)
class _Versao:
    raiz: Path
    chave: Chave
    pasta: Path
    descricao: DescricaoPacote
    pacote: Pacote


@dataclass
class _Memoria:
    """O que a API guarda entre requisições (etapa 2 e D3 do plano de desempenho, decisões de 09/12/2026).

    `em_vigor`: o `Pacote` montado da versão servida, com o índice, o manifesto, a população e o controle do
    assistente. Quem usa o `Pacote` não altera suas listas. `lendo`: a versão nova sendo lida em segundo plano.
    `falhas`: versões cuja leitura falhou, com o momento e o motivo.
    """

    em_vigor: _Versao | None = None
    lendo: Chave | None = None
    leitura: threading.Thread | None = None
    falhas: dict[Chave, tuple[float, str]] = field(default_factory=dict)


_ESTADO = _Memoria()

_TRAVA_LEITURA = threading.Condition()
"""As rotas são síncronas e rodam em threads: sem a trava, requisições simultâneas com a memória vazia leriam
o pacote inteiro cada uma, disputando o mesmo processo (diagnóstico de 09/12/2026)."""


def _montar_versao(pasta: Path, descricao: DescricaoPacote) -> Pacote:
    """RN-VPU-01: lê e confere os parquets, o manifesto e o controle do assistente de uma versão."""
    definicoes = manifesto_publicado(pasta)
    # O `populacao.json` da Fase 1 só vale enquanto o pacote não traz o parquet da fonte (RN-FNT-01).
    populacao = [] if "populacao_estimada" in descricao.indicadores else populacao_publicada(pasta)
    populacao.extend(indicadores_publicados(pasta, descricao))
    try:
        consumo = json.loads((pasta / "consumo_assistente.json").read_bytes())
        if not isinstance(consumo, dict) or any(
            not isinstance(v, dict)
            or type(v.get("habilitado")) is not bool
            or not isinstance(v.get("motivo"), str)
            for v in consumo.values()
        ):
            raise ValueError("Controle inválido")
    except (OSError, ValueError, RecursionError) as erro:
        raise PublicacaoInvalida("Controle do assistente inválido") from erro
    return Pacote(definicoes, populacao, descricao.versao, normalizar_ids(consumo))


def _montar_e_trocar(
    estado: _Memoria, raiz: Path, chave: Chave, pasta: Path, descricao: DescricaoPacote
) -> Pacote:
    """Lê a versão com a trava tomada; quem chega espera. Falha fica guardada e responde 503 (D3)."""
    estado.em_vigor = None  # libera a memória da versão anterior antes de ler
    try:
        pacote = _montar_versao(pasta, descricao)
    except PublicacaoInvalida as erro:
        estado.falhas[chave] = (time.monotonic(), str(erro))
        raise
    estado.falhas.pop(chave, None)
    _promover_se_publicada(estado, _Versao(raiz, chave, pasta, descricao, pacote))
    return pacote


def _promover_se_publicada(estado: _Memoria, versao: _Versao) -> None:
    """D3: conclui a troca apenas se o ponteiro ainda indicar a versão que acabou de ser lida."""
    try:
        atual = ler_ponteiro(versao.raiz)
    except PublicacaoInvalida:
        return  # a próxima requisição revela a falha ao resolver o pacote
    if atual == versao.descricao:
        estado.em_vigor = versao


def _ler_em_segundo_plano(
    estado: _Memoria, raiz: Path, chave: Chave, pasta: Path, descricao: DescricaoPacote
) -> None:
    """D3 (decisão de 09/12/2026): lê a versão nova sem a trava, enquanto a anterior continua sendo servida.

    Qualquer falha encerra a leitura e passa a versão nova para 503; uma falha inesperada também sai no log.
    """
    pacote: Pacote | None = None
    motivo = "Falha ao ler a versão nova do pacote"
    try:
        pacote = _montar_versao(pasta, descricao)
    except PublicacaoInvalida as erro:
        motivo = str(erro)
    finally:
        with _TRAVA_LEITURA:
            if pacote is None:
                _log.warning("Versão nova do pacote não carregada: %s", motivo)
                estado.falhas[chave] = (time.monotonic(), motivo)
            else:
                estado.falhas.pop(chave, None)
                _promover_se_publicada(estado, _Versao(raiz, chave, pasta, descricao, pacote))
            estado.lendo = None
            _TRAVA_LEITURA.notify_all()


def _pacote_da_versao(pasta: Path, descricao: DescricaoPacote) -> Pacote | None:
    """RN-VPU-01, RN-ENT-01: só reaproveita o pacote de uma versão cujos hashes acabaram de ser conferidos.

    - Versão em vigor: devolve o `Pacote` guardado (etapa 2).
    - Versão nova na mesma pasta publicada: começa a lê-la em segundo plano e, até ela ficar pronta, serve a
      anterior, com os hashes dela conferidos agora (D1) e a `versao_dados` dela na resposta (D3).
    - Nada para servir (partida, outra pasta) ou nova tentativa depois de uma falha: lê com a trava, e quem chega
      espera a mesma leitura (etapa 1). Se outra versão estiver sendo lida, espera e pede nova resolução do ponteiro.
    - Versão cuja leitura falhou há menos de `NOVA_TENTATIVA_S`: 503 na hora (D3).
    """
    chave = (pasta.resolve(), descricao.model_dump_json())
    raiz = chave[0].parent.parent  # <raiz>/versoes/<versao>
    estado = _ESTADO
    with _TRAVA_LEITURA:
        atual = estado.em_vigor
        if atual is not None and atual.chave == chave:
            return atual.pacote
        falha = estado.falhas.get(chave)
        if falha is not None and time.monotonic() - falha[0] < NOVA_TENTATIVA_S:
            raise PublicacaoInvalida(falha[1])
        if atual is None or atual.raiz != raiz or falha is not None:
            if estado.lendo is None:
                return _montar_e_trocar(estado, raiz, chave, pasta, descricao)
            _TRAVA_LEITURA.wait_for(lambda: estado.lendo is None)
            return None

        if estado.lendo is None:
            leitura = threading.Thread(
                target=_ler_em_segundo_plano,
                args=(estado, raiz, chave, pasta, descricao),
                name="leitura-da-versao-nova",
                daemon=True,
            )
            leitura.start()
            estado.lendo = chave
            estado.leitura = leitura
    conferir_versao(atual.pasta, atual.descricao)
    return atual.pacote


def ler_pacote(pasta: Path | None = None) -> Pacote:
    """RN-ENT-01: confere os hashes a cada requisição (D1, decisão de 09/12/2026) e usa o pacote já montado."""
    while True:
        pasta_versao, descricao = resolver_pacote(pasta)
        if descricao is None:
            break
        pacote = _pacote_da_versao(pasta_versao, descricao)
        if pacote is not None:
            return pacote
    # Formato da Fase 1, sem `pacote.json` nem hashes: pequeno, lido a cada requisição para não esconder uma troca.
    definicoes = manifesto_publicado(pasta_versao)
    populacao = populacao_publicada(pasta_versao)
    conteudo = {"manifesto": definicoes, "populacao": [o.model_dump() for o in populacao]}
    versao = hashlib.sha256(
        json.dumps(conteudo, sort_keys=True, ensure_ascii=False, default=str).encode()
    ).hexdigest()[:16]
    return Pacote(definicoes, populacao, versao)


_DATA_NA_EDICAO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})?")


def _chave_edicao(edicao: str) -> tuple[int, float, str]:
    """Edições datadas comparadas pela data mais recente que trazem ("DCA HO 2026-08-18…" > "DCA RE 2025-05-28…",
    e não pelo texto); numéricas, como número ("10" > "9"); as demais, como texto (RN-ENT-04)."""
    datas = []
    for texto in _DATA_NA_EDICAO.findall(edicao):
        with suppress(
            ValueError
        ):  # data impossível (mês 99): a edição é só proveniência e não derruba a consulta
            datas.append(_chave_data(texto).timestamp())
    if datas:
        return (2, max(datas), edicao)
    return (1, float(edicao), edicao) if edicao.isdecimal() else (0, 0.0, edicao)


def _chave_data(texto: str) -> datetime:
    """Datas ISO 8601 comparadas como data, aceitando "Z" ou deslocamento ("+00:00")."""
    data = datetime.fromisoformat(texto)
    return data if data.tzinfo else data.replace(tzinfo=UTC)


def fora_da_dimensao(dimensao: str, indicadores: list[str] | None) -> list[str]:
    """RN-MOD-28: o `*_real` pertence às dimensões do seu nominal."""
    ids = DIMENSOES[dimensao]
    return sorted(i for i in set(indicadores or ()) if i not in ids and nominal_de(i) not in ids)


def _nominal(id_: str, pacote: Pacote) -> str | None:
    """O nominal de um valor real, que não está gravado no pacote; nulo para os demais indicadores."""
    return None if id_ in pacote.por_indicador else nominal_de(id_)


def conferir_valor_real(nominal: str, pacote: Pacote) -> None:
    """RN-MOD-28: recusa o valor real do que não é real nominal, pela unidade do manifesto."""
    unidade = pacote.definicoes.get(nominal, {}).get("unidade")
    if tem_valor_real(nominal, unidade):
        return
    motivo = (
        "é média de vários meses ou anos somados, e o período de cada parcela não está nela"
        if tem_valor_real("", unidade)
        else f"a unidade é {unidade or 'desconhecida'}, e não reais nominais"
    )
    raise SemValorReal(f"{nominal} não tem valor real: {motivo} (RN-MOD-28)")


def _resumo_real(nominal: str, pacote: Pacote) -> _Resumo:
    """RN-ENT-04: o ano mais recente com valor real e a coleta mais nova entre o nominal e o IPCA."""
    correcao = pacote.correcao
    if correcao is None:
        return _Resumo(None, None, None)
    periodos = {(o.ano, o.mes) for o in pacote.por_indicador.get(nominal, []) if o.valor is not None}
    ano = max((a for a, m in periodos if correcao.indice(a, m) is not None), default=None)
    origem = _resumo(nominal, pacote)
    datas = [d for d in (origem.atualizado_em, correcao.atualizado_em) if d]
    return _Resumo(
        ano_referencia=ano,
        atualizado_em=max(datas, key=_chave_data, default=None) if ano else None,
        edicao=f"{origem.edicao}; IPCA {correcao.edicao}" if ano else None,
    )


def _resumo(id_: str, pacote: Pacote) -> _Resumo:
    """RN-ENT-04: lê a série uma vez por pacote; o status de todos os indicadores levava 1,1 s por pedido."""
    if (pronto := pacote.resumos.get(id_)) is not None:
        return pronto
    if (nominal := _nominal(id_, pacote)) is not None:
        pacote.resumos[id_] = _resumo_real(nominal, pacote)
        return pacote.resumos[id_]
    observacoes = pacote.por_indicador.get(id_, [])
    # Em ordem, para o desempate entre datas iguais escritas de formas diferentes não variar.
    datas = sorted({o.atualizado_em for o in observacoes if o.atualizado_em})
    try:
        atualizado_em = max(datas, key=_chave_data, default=None)
    except ValueError as erro:
        raise PublicacaoInvalida(f"Data de atualização inválida em {id_}") from erro
    resumo = _Resumo(
        ano_referencia=max((o.ano for o in observacoes), default=None),
        atualizado_em=atualizado_em,
        edicao=max({o.edicao_fonte for o in observacoes if o.edicao_fonte}, key=_chave_edicao, default=None),
    )
    pacote.resumos[id_] = resumo
    return resumo


_INDICADORES_BASE = {
    "populacao_estimada",
    "cfem_arrecadada",
    "despesa_funcao_empenhada",
    "despesa_funcao_liquidada",
    "despesa_funcao_paga",
    "preco_cobre",
}
"""Indicadores da Fase 1 que permanecem na API; a entrada antiga e genérica de ferro saiu com o Pink Sheet."""
_MOTIVO_AUSENTE = "O pacote publicado é anterior à inclusão desta série no manifesto."


def _metadados(id_: str, pacote: Pacote) -> Metadados:
    if id_ == "pib_per_capita" and id_ not in pacote.definicoes:
        return Metadados(
            fonte="IBGE, PIB dos Municípios, base 2010–2023 (TXT)",
            metodo="Valor oficial do PIB por habitante a preços correntes.",
            limitacoes=_MOTIVO_AUSENTE,
        )
    if id_ not in pacote.definicoes and (nominal := _nominal(id_, pacote)) is not None:
        return Metadados(
            fonte="Calculado pelo observatório",
            metodo=f"Valor de `{nominal}` corrigido pelo IPCA (RN-MOD-28).",
            limitacoes=valor_real.SEM_IPCA,
        )
    if id_ not in pacote.definicoes:
        return Metadados(
            fonte="IBGE"
            if id_ in ("populacao_censitaria", *POPULACAO_BRASIL)
            else "Sem definição no pacote publicado.",
            metodo="Sem descrição no pacote publicado.",
            limitacoes=_MOTIVO_AUSENTE,
        )
    definicao = pacote.definicoes[id_]
    return Metadados(
        fonte=str(definicao["fonte"]),
        metodo=str(definicao["metodo"]),
        limitacoes=str(definicao["limitacoes"]),
        edicao=_resumo(id_, pacote).edicao,
    )


def par_do_valor_real(id_: str, pacote: Pacote) -> ValorReal | None:
    """RN-MOD-28, RN-ENT-01: o nominal, o real e o rótulo, para o consumidor não deduzir nada do nome."""
    nominal = _nominal(id_, pacote) or id_
    if pacote.correcao is None or not tem_valor_real(
        nominal, pacote.definicoes.get(nominal, {}).get("unidade")
    ):
        return None
    return ValorReal(
        indicador_nominal=nominal,
        indicador_real=nominal + SUFIXO,
        indice="IPCA",
        data_base=f"{pacote.correcao.ano_base}-12",
        rotulo=pacote.correcao.rotulo(nominal),
    )


def valores_reais(pacote: Pacote) -> list[ValorReal]:
    """RN-MOD-28: o catálogo dos pares, na ordem do manifesto; vazio se o pacote não traz o IPCA."""
    pares = (par_do_valor_real(id_, pacote) for id_ in pacote.definicoes if nominal_de(id_) is None)
    return [par for par in pares if par is not None]


def status_indicador(id_: str, pacote: Pacote) -> StatusDaConsulta:
    return StatusDaConsulta(
        **dict(_status(id_, pacote)),
        valor_real=par_do_valor_real(id_, pacote),
    )


def _status(id_: str, pacote: Pacote, motivo_padrao: str | None = None) -> StatusIndicador:
    nominal = _nominal(id_, pacote)
    validar_manifesto_indicadores((nominal or id_,), pacote)
    resumo = _resumo(id_, pacote)
    originais = bool(pacote.por_indicador.get(id_)) or (
        nominal is not None and resumo.ano_referencia is not None
    )
    if nominal is None and id_ not in pacote.definicoes:
        motivo_padrao = _MOTIVO_AUSENTE
    elif nominal is not None and pacote.correcao is None:
        motivo_padrao = valor_real.SEM_IPCA
    elif nominal is not None and pacote.por_indicador.get(nominal):
        motivo_padrao = "Nenhum período do indicador tem o IPCA publicado (RN-MOD-28)."
    motivo = (
        None
        if originais
        else (
            motivo_padrao
            or MOTIVOS.get(nominal or id_, "Não há lote homologado publicado para este indicador.")
        )
    )
    return StatusIndicador(
        indicador=id_,
        situacao="publicado" if originais else "sem_dado_validado",
        motivo=motivo,
        ano_referencia=resumo.ano_referencia,
        atualizado_em=resumo.atualizado_em,
        metadados=_metadados(id_, pacote),
    )


def status_geral(pasta: Path | None = None, pacote: Pacote | None = None) -> list[StatusIndicador]:
    """Status de todos os indicadores do manifesto (RN-ENT-04), inclusive os que ainda não têm dimensão na API.

    Os `*_real` não entram: a situação deles é a do nominal, e a lista está em `valores_reais` (RN-MOD-28).

    `pacote`: o já lido na mesma requisição, para não conferir os hashes duas vezes.
    """
    pacote = pacote or ler_pacote(pasta)
    mapeados = {id_ for ids in DIMENSOES.values() for id_ in ids}
    return [
        _status(
            id_,
            pacote,
            None if id_ in mapeados else "Indicador do manifesto sem dimensão definida na API.",
        )
        for id_ in pacote.definicoes
        if nominal_de(id_) is None
    ]


def validar_manifesto_dimensao(dimensao: str, pacote: Pacote) -> None:
    """RN-VPU-03: exige as definições de base e dos indicadores publicados na dimensão."""
    validar_manifesto_indicadores(DIMENSOES[dimensao], pacote)


def validar_manifesto_indicadores(indicadores: Iterable[str], pacote: Pacote) -> None:
    """RN-VPU-03: aceita séries posteriores ausentes, preservando a validação das séries com dados."""
    faltantes = [
        id_
        for id_ in indicadores
        if id_ not in pacote.definicoes and (id_ in _INDICADORES_BASE or id_ in pacote.por_indicador)
    ]
    if faltantes:
        # Só os primeiros: com a dimensão inteira faltando, a lista passaria do tamanho de uma mensagem de erro.
        resto = f" e mais {len(faltantes) - 10}" if len(faltantes) > 10 else ""
        raise PublicacaoInvalida(f"Manifesto de indicadores sem: {', '.join(faltantes[:10])}{resto}")


def nota_do_valor_real(pacote: Pacote, nominais: Iterable[str]) -> str:
    """RN-MOD-17, RN-MOD-25, RN-MOD-28: o índice, o método, a data-base e o rótulo do PIB."""
    correcao = pacote.correcao
    if correcao is None:
        return valor_real.SEM_IPCA
    texto = (
        f"Valor real (`*_real`, RN-MOD-28): reais de {correcao.data_base}, corrigidos pelo IPCA (IBGE, SIDRA 1737). O mês "
        "usa o índice do próprio mês, e o ano, a média do índice no ano; por isso a soma dos meses não é igual ao total "
        "anual, que vem pronto. Período sem o IPCA publicado, como o ano em aberto, sai ausente. O nominal continua no "
        "indicador sem o sufixo: não misture os dois no mesmo eixo."
    )
    if any(id_.startswith(DO_PIB) for id_ in nominais):
        texto += f" No PIB, é o poder de compra de {correcao.data_base} (IPCA), {AVISO_PIB}."
    return texto


def consultar(
    dimensao: str,
    municipio_id: str | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
    pasta: Path | None = None,
    periodicidade: Literal["mensal", "anual"] = "mensal",
    categoria: str | None = None,
    indicadores: list[str] | None = None,
    pacote: Pacote | None = None,
) -> RespostaDimensao:
    """RN-MOD-19: consulta a dimensão e oculta séries globais sob filtro municipal.

    RN-ENT-03: `indicadores` restringe a resposta (observações, status e metadados) a indicadores da dimensão,
    para o consumidor não baixar a dimensão inteira; indicador de fora da dimensão é erro (`ValueError`), e recorte
    acima de `MAX_LINHAS`, `RespostaGrande`.
    `pacote`: o já lido na mesma requisição, para não conferir os hashes duas vezes.
    RN-MOD-28: o valor real (`<indicador>_real`) só sai se pedido pelo nome; sem `indicadores`, a resposta é a dos
    nominais.
    """
    if fora := fora_da_dimensao(dimensao, indicadores):
        raise ValueError(f"Indicador fora da dimensão {dimensao}: {', '.join(fora)}")
    pacote = pacote or ler_pacote(pasta)
    validar_manifesto_dimensao(dimensao, pacote)
    permitidos = tuple(id_ for id_ in DIMENSOES[dimensao] if not indicadores or id_ in indicadores)
    corrigidos = tuple(id_ for id_ in DIMENSOES[dimensao] if id_ + SUFIXO in (indicadores or ()))
    for nominal in corrigidos:
        conferir_valor_real(nominal, pacote)
    pedidos = (*permitidos, *(id_ + SUFIXO for id_ in corrigidos))
    origens = dict.fromkeys((*permitidos, *corrigidos))
    todas = [o for id_ in origens for o in pacote.por_indicador.get(id_, [])]
    # O filtro só afeta observações; status informa a publicação inteira, mesmo sem pontos no recorte.
    recorte = [
        o
        for o in todas
        # RN-MOD-19: preço global não aparece no recorte municipal. A média de grupo
        # permanece visível para comparação (RN-CFE-24).
        if (municipio_id is None or o.nivel_territorial == "grupo" or o.municipio_id == municipio_id)
        and (ano_inicio is None or o.ano >= ano_inicio)
        and (ano_fim is None or o.ano <= ano_fim)
        and (categoria is None or o.categoria == categoria)
    ]
    linhas = [o for o in recorte if o.indicador in permitidos] if corrigidos else recorte
    a_corrigir = [o for o in recorte if o.indicador in corrigidos] if pacote.correcao else []
    # No anual, as séries mensais ainda encolhem: aqui contam só as linhas que passam como estão.
    conferir_tamanho(
        len(linhas) + len(a_corrigir)
        if periodicidade == "mensal"
        else sum(1 for o in (*linhas, *a_corrigir) if o.mes is None or o.indicador not in MENSAIS)
    )
    notas = [
        (
            "Somente observações de lotes aprovados na validação; no ano ainda aberto saem como provisórias "
            "(RN-CFE-06). Onde a conferência só informa, o resultado está no campo `conferencia` (RN-VPU-07). "
            "Ausência não equivale a zero."
        )
    ]
    if any(o.indicador.startswith("despesa_funcao_") for o in todas):
        notas.append(
            "Despesa por função: tudo o que o município declarou na DCA (RN-FNT-04, 26/12/2026). A conferência com o "
            "RREO (empenhada e liquidada) ou com a MSC (paga), outras declarações dele, só informa: veja o campo "
            "`conferencia` (`conferido` quando coincide ao centavo em todas as linhas, `divergente`, `sem referência`). "
            "Funções, subfunções e o total estão na mesma série: filtre por `categoria` antes de somar."
        )
    if any(
        o.indicador.startswith(
            ("despesa_cfem_", "despesa_nao_cfem_", "despesa_total_", "receita_cfem_", "percentual_")
        )
        and o.indicador not in (*IMPOSTOS, CFEM_DCA, PERCENTUAL_CFEM_DCA, RECEITAS_MINERADORES_PARA)
        for o in todas
    ):
        notas.append(
            "CFEM declarada pelo município (SICONFI, MSC): receita, despesa com e sem fonte CFEM, total da área "
            "e percentuais, como o notebook do laboratório (RN-CFE-24, 05/12/2026). A conferência com a DCA "
            "(até R$ 1 ou 0,5%) só informa: veja o campo `conferencia` (`conferido`, `divergente`, "
            "`sem referência`). A despesa com fonte CFEM só sai onde a CFEM está numa fonte própria, sem "
            "estimativa por proporção. Declarado pelo município, não comprovado. No ano corrente o valor é "
            "acumulado até `mes_referencia` e provisório. As linhas com `nivel_territorial` = `grupo` são "
            "médias (mineradores, produtores e não produtores do Pará e, com a coleta do Brasil completa, do "
            "Brasil, grupos `_br`; demais municípios da RI; sempre sem Parauapebas e Canaã), com "
            "`municipios_na_media` e `aviso` abaixo de 5 municípios; o filtro de município não as esconde."
        )
    if any(o.indicador == CFEM_DETALHADA for o in todas):
        notas.append(
            "CFEM arrecadada detalhada: a mesma `cfem_arrecadada` aberta por `substancia` (sem o prefixo MINÉRIO DE, "
            "RN-CFE-28) e titular (`titular_id`, `titular_nome`); a soma de cada município e mês fecha ao centavo "
            "com ela, e as duas não se somam. O arquivo da arrecadação não traz o nome: ele vem das autuações da ANM "
            "quando o CNPJ aparece lá, o que não quer dizer que o valor pago seja de autuação. O CPF já vem "
            "mascarado pela ANM."
        )
    if any(o.indicador in MEDIAS_CFEM for o in todas):
        notas.append(
            "Médias por município da RI (`nivel_territorial` = `RI`), do Pará (`territorio_id` 15) e do Brasil "
            "(`territorio_id` 1), calculadas pelo observatório (RN-CFE-27): `cfem_arrecadada_media` é a da CFEM "
            "arrecadada; `cfem_cota_municipal_media`, a da cota do município produtor estimada pela lei do ano; e "
            "`cfem_cota_municipal_regra_atual_media`, a da simulação com a lei atual em todos os anos (RN-CFE-26). A `categoria` diz o denominador: `com_registro` (municípios com "
            "CFEM no período) ou `todos` (12 na RI, 144 no Pará, 5.570 no Brasil), e `_sem_foco` tira Parauapebas e Canaã da "
            "conta; `municipios_na_media` traz o número usado. Declare no gráfico qual está em uso. "
            "Os indicadores com `_acumulada` são a média da soma de janeiro ao `mes`; os demais, a do ano. No "
            "ano em aberto entram só os meses fechados, até `mes_referencia`, como provisória. O filtro de município "
            "esconde as médias."
        )
    if any(o.indicador in (*MEDIAS_MINERADORES_PARA, *PERIODO_MINERADORES_PARA) for o in todas):
        notas.append(
            "Média dos mineradores do Pará (`*_media_maiores_mineradores_para`, nível `grupo`, RN-TER-09, RN-CFE-27): a média "
            f"por município de {', '.join(MINERADORES_DO_PARA_SEM_FOCO.values())}. São os 10 municípios do Pará que mais "
            "geraram CFEM de 2015 a 2024, sem Parauapebas e Canaã dos Carajás; a lista é fixa e vale para toda a série, que "
            "começa em 2013. A `categoria` diz o denominador: `com_registro` (os da lista com CFEM no período) ou `todos` "
            "(os 8); só diferem quando um deles não tem CFEM, como em 2013 e 2014, e o `aviso` diz. Na cota, é "
            "estimativa pela lei, não repasse (RN-CFE-26). Não é a média do Pará `com_registro_sem_foco`, que conta todo município com "
            "CFEM, nem `mineradores_pa`, da CFEM declarada (RN-CFE-24), nem `maiores_mineradores`, os do Brasil. O filtro "
            "de município não esconde estas linhas."
        )
    if any(o.indicador in (*MEDIAS_DO_PERIODO, *PERIODO_MINERADORES_PARA) for o in todas):
        notas.append(
            "Médias de vários anos somados (`*_periodo`, RN-CFE-27): `ano` é o último ano do período, e o primeiro "
            "vem na `categoria`, depois do denominador, por exemplo `com_registro.2015`. O denominador conta uma vez só o "
            "município com registro em vários anos: não some nem tire a média das anuais para chegar a ela. O filtro "
            "de anos vale para o último ano do período."
        )
    if any(o.indicador == MEDIA_POR_SUBSTANCIA for o in todas):
        notas.append(
            "Médias por substância (`cfem_arrecadada_media_substancia`, RN-CFE-27, RN-CFE-28): a substância vem na "
            "`categoria`, depois do denominador, por exemplo `com_registro.FERRO`. Só as que algum município da RI já "
            "teve. Em `com_registro`, o denominador é o de municípios com registro da substância. Sem referência "
            "externa: nenhuma tabela da ANM por substância foi capturada."
        )
    if any(o.indicador in POSICOES for o in todas):
        notas.append(
            "Posição pela CFEM arrecadada (`cfem_arrecadada_posicao`): `valor` é a posição do município no ano, e a "
            "`categoria`, o ranking (`para` ou `brasil`); empate tem a mesma posição (1, 1, 3). O número de municípios no "
            "ranking está em `cfem_arrecadada_municipios_no_ranking`, no nível `estado` ou `pais`, que o filtro de "
            "município esconde. A do Pará coincide com a tabela da ANM; a ordem dos municípios do Brasil não tem "
            "referência capturada. No ano em aberto, vai até `mes_referencia` e é provisória."
        )
    if any(o.indicador in AUTUACOES for o in todas):
        notas.append(
            "Autuações da CFEM (ANM, RN-CFE-13 a RN-CFE-18): valor do auto de cobrança, não é valor pago nem devido, e "
            "nunca se soma à CFEM arrecadada nem à recebida. A ANM pode alterar ou cancelar uma autuação, e a série "
            "pode diminuir. O ano é o do processo de cobrança; o de publicação, quando existe, está em "
            "`ano_publicacao`. Não há conferência externa (`conferencia` = `sem referência`). `cfem_autuacao` traz uma "
            "linha por autuação; `cfem_autuada`, a soma do ano por município e na RI (`nivel_territorial` = `RI`); "
            "`cfem_autuada_media`, a média por município da RI, do Pará e do Brasil, com o denominador em `categoria`. "
            "Ano ou município sem linha quer dizer que o arquivo da ANM não traz autuação ali; não é falha nem zero "
            "informado."
        )
    if any(o.indicador == CFEM_RECEBIDA for o in todas):
        notas.append(
            "CFEM recebida (distribuição da ANM, RN-CFE-10): o campo `categoria` separa `produtor` (o tipo Produtor, "
            "a CFEM recebida, só onde confere ao centavo com a tabela da ANM por município e mês, RN-CFE-12) e "
            "`afetado` (soma dos subtipos de afetamento, 2019 a 2022, publicada sem referência externa: "
            "`conferencia` = `sem referência`, RN-VPU-07). As duas categorias nunca se somam: filtre por "
            "`categoria`. Em 2022 e 2023 o mês é o do lançamento no arquivo da ANM (campo `aviso`) e não há total "
            "anual; o total anual de 2025 sai marcado como incompleto, sem julho (RN-CFE-08). Município sem linha no "
            "mês fica ausente, nunca zero."
        )
    if any(o.indicador in ESTIMADAS for o in todas):
        notas.append(
            "Estimativa da CFEM pela lei (RN-CFE-25, RN-CFE-26): análise derivada, calculada pelo observatório a "
            "partir da CFEM arrecadada (arrecadado × percentual da repartição legal); não é o valor repassado e "
            "nunca se soma à CFEM recebida. `cfem_estimada` usa a lei vigente no ano (65/23/12 até 2017, "
            "60/15/15/10 desde 2018; o campo `fonte` cita a lei); `cfem_estimada_regra_atual` é a simulação da "
            "Lei 13.540/2017 em todos os anos. O campo `categoria` traz os destinos (`municipio`, `estado`, "
            "`afetados`, `uniao`) e as parcelas da União (`uniao.*`): filtre por `categoria` antes de somar. "
            "Cada parcela é arredondada ao centavo, e a soma dos destinos pode diferir da arrecadação em até 2 "
            "centavos. Os totais anuais do Pará (`nivel_territorial` = `estado`, `territorio_id` 15, com o campo "
            "`conferencia`) e do Brasil (`pais`, `territorio_id` 1) saem só em ano fechado; o filtro de município "
            "os esconde. A categoria `afetados` leva no `aviso` a ressalva sobre o destino da parcela."
        )
    if any(o.indicador in RECEITAS_DCA for o in todas):
        notas.append(
            "Receita corrente (bruta e líquida do FUNDEB), cota-parte do ICMS e investimento pago: DCA do SICONFI, "
            "Anexos I-C e I-D, desde 2013, só anos encerrados (RN-ENT-12). O campo `conta_contabil` traz o código "
            "usado no ano e o `aviso` marca a mudança na classificação contábil do Tesouro (2018 e 2022). A "
            "conferência com o RREO do 6º bimestre ou com a MSC (até R$ 1 ou 0,5%) só informa: veja o campo "
            "`conferencia`. Valores nominais, declarados pelo município. O investimento como proporção da despesa "
            "total tem também a razão da RI (`nivel_territorial` = `RI`, soma sobre soma) e médias de grupo desde "
            "2019 (todos os municípios do Pará e do Brasil e os grupos da CFEM), pela razão das médias. A divisão "
            "do ICMS (19/12/2026) traz a parte de cada município na soma da RI e, com `nivel_territorial` = "
            "`estado` (`territorio_id` 15), a parte da RI na soma dos municípios do Pará com DCA; o `aviso` diz "
            "quantos municípios faltaram. O filtro de município esconde a linha do Pará."
        )
    if any(o.indicador in POR_HABITANTE_IBGE for o in todas):
        notas.append(
            "Valores por habitante com a população do IBGE (RN-IND-12): `cfem_arrecadada_por_habitante`, "
            "`cfem_recebida_por_habitante`, `despesa_funcao_*_por_habitante` e `investimento_pago_por_habitante`, "
            "calculados pelo observatório. O `aviso` de cada ponto diz a população usada: a estimativa do ano e, em "
            "2022 e 2023, a do Censo 2022, com quebra metodológica nesses anos. Não compare com os indicadores por "
            "habitante da CFEM declarada (`despesa_total_*`, `despesa_cfem_*`, `despesa_nao_cfem_*` e "
            "`receita_cfem_declarada`), que usam a população da DCA."
        )
    if any(o.indicador == "populacao_censitaria" for o in todas):
        notas.append(
            "População censitária: em 2022, a primeira apuração do Censo 2022; em 2023, a relação enviada ao TCU, com "
            "referência em 2022. Não são estimativas e não formam uma série com `populacao_estimada` (RN-MOD-13)."
        )
    if any(o.indicador in IMPOSTOS for o in todas):
        notas.append(
            "Impostos próprios (IPTU, ISSQN, ITBI e o imposto de renda retido na fonte), IPTU, ISSQN e FPM: DCA do "
            "SICONFI, Anexo I-C, desde 2013, só anos encerrados (RN-IND-14). O IPTU e o ISSQN já estão nos impostos "
            "próprios: não some. As proporções da receita corrente bruta e do PIB são calculadas pelo observatório. As "
            "linhas da RI (`nivel_territorial` = `RI`) e do Pará (`estado`, `territorio_id` 15) são somas "
            "dos municípios, ou razões delas, e não do governo do Estado; o `aviso` diz quantos faltaram. O filtro "
            "de município as esconde."
        )
    if any(o.indicador in REPASSES for o in todas):
        notas.append(
            "SUS e FUNDEB: DCA do SICONFI, Anexo I-C, desde 2013, só anos encerrados (RN-IND-14). O SUS soma as "
            "transferências correntes da União e do Estado; o FUNDEB, as do fundo e a complementação da União. O campo "
            "`conta_contabil` traz as contas usadas em cada valor, e o `aviso` diz qual parte o município não declarou em "
            "conta própria. Transferências de capital e convênios ficam fora. O FUNDEB é o que o município recebe, e "
            "não o saldo depois da dedução que ele faz para formar o fundo."
        )
    if any(o.indicador in (CFEM_DCA, PERCENTUAL_CFEM_DCA) for o in todas):
        notas.append(
            "CFEM declarada na DCA (`receita_cfem_declarada_dca`, em reais, e "
            "`percentual_cfem_declarada_dca_na_receita_corrente`): só de 2013 a 2018 (RN-CFE-24). De 2019 em diante a "
            "CFEM declarada é `receita_cfem_declarada`, e o peso dela, a categoria `cfem_declarada` de "
            "`percentual_na_receita_corrente`, com a MSC como fonte: mostre os dois períodos separados, sem ligar as "
            "linhas. O campo `conta_contabil` traz as contas usadas. A conferência compara com a CFEM recebida do "
            "arquivo da ANM, tipo Produtor (até R$ 1 ou 0,5%), e só informa. Município que não declarou CFEM em conta "
            "própria fica ausente, nunca zero, e não há linha da RI."
        )
    if any(o.indicador in PIB_REGIONAL for o in todas):
        notas.append(
            "PIB (IBGE, RN-FNT-02, RN-IND-09): `pib` traz os municípios da RI e, com `nivel_territorial` = `estado` "
            "(`territorio_id` 15) e `pais` (`territorio_id` 1), os totais do Pará e do Brasil: filtre pelo nível antes de "
            "somar. `participacao_pib_para` e `participacao_pib_brasil` são a soma do PIB dos 12 municípios sobre o "
            "PIB da base, no nível `RI`, ausentes no ano em que falte algum município. O filtro de município esconde os "
            "totais e as participações."
        )
    if any(o.indicador in CONTAS_PRONTAS for o in todas):
        notas.append(
            "Contas prontas (RN-ENT-01): percentuais, índice e médias calculados pelo observatório na montagem do "
            "pacote, para o consumidor só apresentar. Numerador e denominador são do mesmo ano, e as linhas da RI "
            "(`nivel_territorial` = `RI`) são soma sobre soma (RN-MOD-18). Nos percentuais da despesa, a função é "
            "sobre a despesa total e a subfunção, sobre a função dela. Em `percentual_na_receita_corrente`, `iptu` e "
            "`issqn` já estão em `impostos_proprios`; o que sobra está em `demais`, cujo `categoria_nome` diz se SUS e "
            "FUNDEB estão nele (pacote com a coleta do SICONFI anterior a 28/12/2026). A média anual dos preços só sai "
            "com os 12 meses (RN-TMP-12). O filtro de município esconde as linhas da RI."
        )
    if any(o.indicador == PIB_PER_CAPITA_BRASIL for o in todas):
        notas.append(
            "PIB per capita do Brasil (`pib_per_capita_brasil`, nível `pais`): PIB do Brasil ÷ população do Brasil, com a "
            "mesma população dos municípios, da RI e dos maiores mineradores (RN-IND-12, RN-MOD-18). Não é o PIB per "
            "capita das Contas Nacionais, que usa a projeção revista da população. A conferência só informa: "
            "`conferencia` é `divergente` no ano em que a população do Brasil não é a soma dos municípios (RN-VPU-07). "
            "O filtro de município esconde esta linha."
        )
    if any(o.indicador in POPULACAO_BRASIL for o in todas):
        notas.append(
            "População do Brasil: `populacao_estimada_brasil` e, em 2022 e 2023, `populacao_censitaria_brasil`, no nível "
            "`pais` (`territorio_id` 1), separadas das dos municípios (RN-IND-12). Censo e estimativa não formam uma "
            "série só (RN-MOD-13). O filtro de município esconde estas linhas."
        )
    if any(o.indicador in POR_HABITANTE_RI for o in todas):
        notas.append(
            "Valores por habitante da RI (`*_por_habitante_ri`): razão regional, a soma dos 12 municípios dividida "
            "pela soma da população deles (RN-MOD-18), e não a média dos valores municipais. Municípios populosos "
            "pesam mais. O ano só tem valor com os 12 municípios (RN-TER-02); município sem linha numa função "
            "conta como zero se a soma das suas funções fecha com o total, e o `aviso` diz quais; na subfunção, conta "
            "como falta (RN-MOD-10). Compare com `*_por_habitante`, que usa a mesma população do IBGE."
        )
    if any(o.indicador in DESPESA_GRUPOS_RI for o in todas):
        notas.append(
            "Mineradores e não mineradores da RI (`*_por_habitante_grupos_ri`, nível `grupo`): em `grupo`, "
            "`mineradores_ri` são Parauapebas, Canaã dos Carajás, Marabá e Curionópolis, os da RI entre os 10 municípios "
            "do Pará que mais geraram CFEM de 2015 a 2024 (RN-TER-09), e `nao_mineradores_ri`, os outros "
            "8 municípios da RI. Cada linha é a soma da despesa do grupo ÷ a soma da população dele (RN-MOD-18), e o ano "
            "sem algum município do grupo sai ausente, com o nome no `aviso`. Não são `mineradores_pa`, `demais_ri` nem "
            "`maiores_mineradores`, que são outros municípios ou outra conta. O filtro de município não esconde estas "
            "linhas."
        )
    if any(o.indicador in MAIORES_MINERADORES for o in todas):
        notas.append(
            "Maiores mineradores (`*_maiores_mineradores`, nível `grupo`): os dez municípios do Brasil que mais receberam "
            "CFEM como produtores no último ano completo da distribuição da ANM, sem Parauapebas e Canaã dos Carajás; a "
            "lista está no `metodo` dos metadados (RN-TER-09). A conta é a da RI, soma dos dez ÷ população "
            "dos dez (RN-MOD-18), e o ano sem algum deles sai ausente, com o nome no `aviso`. Marabá está na RI e no "
            "grupo. Não são `mineradores_pa` nem `mineradores_br`. O filtro de município não esconde estas linhas."
        )
    if any(o.indicador == RECEITAS_MINERADORES_PARA for o in todas):
        notas.append(
            "Composição da receita corrente dos mineradores do Pará (`percentual_na_receita_corrente_maiores_mineradores_para`, "
            f"nível `grupo`, RN-TER-09, RN-IND-14): {', '.join(MINERADORES_DO_PARA_SEM_FOCO.values())}, sem Parauapebas e "
            "Canaã dos Carajás. As categorias e a conta são as da linha da RI de `percentual_na_receita_corrente`: soma da "
            "parte ÷ soma da receita corrente bruta dos 8 (RN-MOD-18), e não a média dos percentuais. `iptu` e `issqn` já "
            "estão em `impostos_proprios`: não some. A parte que falta em algum dos 8 sai ausente no ano, com o nome no "
            "`aviso`. A CFEM declarada e `demais` só saem desde 2019. Não é `mineradores_pa`, da CFEM declarada, nem "
            "`maiores_mineradores`, os do Brasil. O filtro de município não esconde estas linhas."
        )
    if any(o.indicador in FINANCAS_BRASIL for o in todas):
        notas.append(
            "Finanças do Brasil (`*_por_habitante_brasil` e `percentual_na_receita_corrente_brasil`, nível `pais`): soma "
            "dos municípios que declararam no ano ÷ soma da população ou da receita deles (RN-MOD-18); "
            "`municipios_na_media` diz quantos entraram, e o `aviso`, quantos ficaram fora. Compare com "
            "`*_por_habitante_ri` e com a linha da RI de `percentual_na_receita_corrente`. Valores declarados e sem "
            "conferência com outra publicação. A CFEM e `demais` só saem desde 2019. O filtro de município esconde "
            "estas linhas."
        )
    if corrigidos:
        notas.append(nota_do_valor_real(pacote, corrigidos))
    if periodicidade == "anual":
        linhas, avisos = agregar_anos(linhas)
        a_corrigir, avisos_dos_reais = agregar_anos(a_corrigir)
        notas.extend(dict.fromkeys((*avisos, *avisos_dos_reais)))
        conferir_tamanho(len(linhas) + len(a_corrigir))
    if pacote.correcao:  # depois da soma do ano, para o total anual usar a média do índice (RN-MOD-28)
        linhas += [valor_real.corrigir(o, pacote.correcao) for o in a_corrigir]
    lacunas = LACUNAS[dimensao].copy()
    lacunas.extend(f"{id_}: {_MOTIVO_AUSENTE}" for id_ in permitidos if id_ not in pacote.definicoes)
    lacunas.extend(
        f"`{id_}`: {MOTIVOS[id_]}"
        for id_ in COMPLEMENTOS_CFEM
        if id_ in permitidos and id_ in pacote.definicoes and not pacote.por_indicador.get(id_)
    )
    return RespostaDimensao(
        filtros={
            "dimensao": dimensao,
            "municipio_id": municipio_id,
            "ano_inicio": ano_inicio,
            "ano_fim": ano_fim,
            "periodicidade": periodicidade,
            "categoria": categoria,
            "indicador": ",".join(pedidos) if indicadores else None,
        },
        versao_dados=pacote.versao,
        notas=notas,
        dados=linhas,
        status=[status_indicador(id_, pacote) for id_ in pedidos],
        metadados={id_: _metadados(id_, pacote) for id_ in pedidos},
        lacunas=lacunas,
    )


CFEM_DETALHADA = "cfem_arrecadada_detalhada"
CFEM_RECEBIDA = "cfem_recebida"
ESTIMADAS = frozenset({"cfem_estimada", "cfem_estimada_regra_atual"})
"""A estimativa pela lei e a simulação pela regra atual (RN-CFE-26): mensais por município, anuais no Pará e no Brasil."""
MENSAIS = frozenset({"cfem_arrecadada", CFEM_DETALHADA, CFEM_RECEBIDA}) | ESTIMADAS
"""Indicadores mensais cujo total anual a API calcula (RN-CFE-05/11)."""


def _agregar_detalhe(observacoes: list[Observacao]) -> tuple[list[Observacao], list[str]]:
    """RN-CFE-05/11: total anual por substância e titular, só no município e ano com os 12 meses validados."""
    anos: dict[tuple[str | None, int], list[Observacao]] = defaultdict(list)
    for item in observacoes:
        anos[(item.municipio_id, item.ano)].append(item)
    saida: list[Observacao] = []
    notas: list[str] = []
    for (codigo, ano), itens in anos.items():
        if {o.mes for o in itens} != set(range(1, 13)) or any(
            o.valor is None or o.estado_validacao != "validado" for o in itens
        ):
            notas.append(f"{CFEM_DETALHADA} {codigo}/{ano}: ano incompleto, sem total anual homologado.")
            continue
        partes: dict[tuple[str | None, str | None], list[Observacao]] = defaultdict(list)
        for item in itens:
            partes[(item.substancia, item.titular_id)].append(item)
        for meses in partes.values():
            total = sum((Decimal(str(o.valor)) for o in meses), Decimal(0))
            natureza = "zero real" if total == 0 else "informado"
            saida.append(
                meses[0].model_copy(update={"mes": None, "valor": total, "natureza_valor": natureza})
            )
    return saida, notas


def agregar_anos(observacoes: list[Observacao]) -> tuple[list[Observacao], list[str]]:
    """RN-CFE-05/11: somente 12 meses validados, soma decimal calculada no servidor.

    Na CFEM recebida, o total é por categoria (`produtor` e `afetado` nunca se somam, RN-CFE-10), e o de 2025 sai
    com os 11 meses presentes no arquivo, marcado como incompleto no campo `aviso` (RN-CFE-08). Na estimativa pela
    lei (RN-CFE-26), também por categoria; os totais do Pará e do Brasil já são anuais e passam como estão, e o
    ano incompleto de um município gera uma nota só, não uma por categoria. Na arrecadação detalhada, os 12 meses
    são os do município, somadas todas as substâncias e titulares: quem não pagou num mês não torna o ano incompleto.
    """
    detalhadas = [o for o in observacoes if o.indicador == CFEM_DETALHADA]
    if detalhadas:
        observacoes = [o for o in observacoes if o.indicador != CFEM_DETALHADA]
    grupos: dict[tuple[str, str | None, int, str | None], list[Observacao]] = defaultdict(list)
    saida = [o for o in observacoes if o.indicador not in MENSAIS or o.mes is None]
    notas: list[str] = []
    vistas: set[str] = set()
    tolerados = meses_tolerados(observacoes)
    for item in observacoes:
        if item.indicador in MENSAIS and item.mes is not None:
            grupos[(item.indicador, item.municipio_id, item.ano, item.categoria)].append(item)
    if detalhadas:
        anuais, avisos = _agregar_detalhe(detalhadas)
        saida.extend(anuais)
        notas.extend(avisos)
    for (indicador, codigo, ano, categoria), meses in grupos.items():
        faltam = tolerados if indicador == CFEM_RECEBIDA and ano == 2025 else frozenset()
        esperados = set(range(1, 13)) - faltam
        if indicador == "cfem_arrecadada":
            rotulo = f"{codigo}/{ano}"
        elif indicador in ESTIMADAS:
            rotulo = f"{indicador} {codigo}/{ano}"
        else:
            rotulo = f"{indicador} {codigo}/{ano}/{categoria}"
        if (
            len(meses) != len(esperados)
            or {o.mes for o in meses} != esperados
            or any(o.valor is None or o.estado_validacao != "validado" for o in meses)
        ):
            nota = f"{rotulo}: ano incompleto, sem total anual homologado."
            if nota not in vistas:
                vistas.add(nota)
                notas.append(nota)
            continue
        total = sum((Decimal(str(o.valor)) for o in meses), Decimal(0))
        atualizacao: dict[str, object] = {
            "mes": None,
            "valor": total,
            "natureza_valor": "zero real" if total == 0 else "informado",
        }
        if faltam:
            atualizacao["aviso"] = AVISO_INCOMPLETO
            notas.append(f"{rotulo}: {AVISO_INCOMPLETO}")
        saida.append(meses[0].model_copy(update=atualizacao))
    return saida, notas
