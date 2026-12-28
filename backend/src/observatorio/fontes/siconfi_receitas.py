"""Receita corrente, cota-parte do ICMS e investimento dos 12 municípios pela DCA (RN-ENT-12).

Decisões do mantenedor de 15/11, 20/11 e 05/12/2026 (RN-ENT-12, exceção 3):

- os valores vêm da DCA, Anexo I-C (receita) e Anexo I-D (despesa por natureza), de 2013 em diante, pelos
  códigos de cada período: receita corrente 1.0.0.0.00.00.00 (até 2017) e 1.0.0.0.00.0.0 (desde 2018);
  cota-parte do ICMS 1.7.2.2.01.01.00 (até 2017), 1.7.2.8.01.1.0 (2018 a 2021) e 1.7.2.1.50.0.0 (desde
  2022); investimento, despesa paga 4.4.00.00.00, em todo o período;
- a receita corrente sai em dois indicadores: a bruta (coluna "Receitas Brutas Realizadas"; em 2013,
  "Receitas Realizadas") e a líquida do FUNDEB (a bruta menos a coluna "Deduções - FUNDEB");
- cada valor guarda o código usado no ano (campo `conta_contabil`), e o ano em que o código muda leva o aviso
  "mudança na classificação contábil do Tesouro";
- ano sem DCA fica ausente (RN-MOD-10): o ano corrente, que ainda não tem DCA, não sai;
- a referência da conferência informativa é o RREO do 6º bimestre (Anexo 3, total dos últimos 12 meses, para
  a bruta e o ICMS; Anexo 1, até o bimestre, para a líquida e o investimento pago) e, sem RREO, de 2019 em
  diante, a MSC de dezembro.

Decisão de 06/12/2026 (RN-ENT-12): o investimento como proporção da despesa total é o investimento pago
dividido pela despesa paga total exceto intraorçamentárias (despesas correntes mais de capital), as duas da DCA,
Anexo I-D. `investimento_e_despesa` extrai o par; o percentual e as médias são da validação.

Decisões de 26/12/2026 (RN-IND-14): a composição da receita, com a mesma coluna e o mesmo anexo:

- impostos próprios, a conta "Impostos" (inclui o imposto de renda retido na fonte): 1.1.1.0.00.00.00 até 2017 e
  1.1.1.0.00.0.0 desde 2018;
- IPTU 1.1.1.2.02.00.00, 1.1.1.8.01.1.0 (2018 a 2021) e 1.1.1.2.50.0.0 (desde 2022); ISSQN 1.1.1.3.05.00.00,
  1.1.1.8.02.3.0 e 1.1.1.4.51.1.0, nos mesmos períodos;
- FPM inteiro, com as cotas de 1%: 1.7.2.1.01.02.00 até 2017 e 1.7.1.1.51.0.0 desde 2022, contas em que a fonte já
  soma tudo. De 2018 a 2021 não há conta só do FPM (a de cima, 1.7.1.8.01.0.0, tem também o ITR): soma-se a cota
  mensal (1.7.1.8.01.2.0) às cotas de 1% de dezembro (.3.0) e de julho (.4.0) que existirem.

Decisão de 28/12/2026 (RN-IND-14): SUS (União mais Estado) e FUNDEB (fundo mais complementação da União), pelas contas
de `PARTES_REPASSES`. `conta_contabil` traz só as contas achadas, e o `aviso` diz qual parte faltou. Transferências de
capital e convênios ficam fora.

Decisão de 28/12/2026 (RN-CFE-24): a CFEM declarada na DCA, só de 2013 a 2018, é o indicador próprio
`receita_cfem_declarada_dca`, reconhecida pelo nome da conta. A série desde 2019 continua a ser a da MSC (`siconfi_cfem`).
A referência informativa é a CFEM recebida da ANM (tipo `Produtor`), posta por `siconfi.coletar`.

Este módulo só extrai os valores e as referências; a marca da conferência é da validação.
"""

import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from observatorio.fontes import siconfi_cfem
from observatorio.modelo.lote import Entrega
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS

VERSAO_TRATAMENTO = "1.0.0"
PRIMEIRO_ANO_MSC = 2019  # RN-ENT-12 (05/12/2026): sem RREO, a MSC é a referência de 2019 em diante
INDICADOR_BRUTA = "receita_corrente_bruta"
INDICADOR_LIQUIDA = "receita_corrente_liquida_fundeb"
INDICADOR_ICMS = "cota_parte_icms"
INDICADOR_INVESTIMENTO = "investimento_pago"
INDICADOR_IMPOSTOS = "impostos_proprios"  # RN-IND-14, 26/12/2026
INDICADOR_IPTU = "iptu"
INDICADOR_ISSQN = "issqn"
INDICADOR_FPM = "cota_parte_fpm"
COMPOSICAO = (INDICADOR_IMPOSTOS, INDICADOR_IPTU, INDICADOR_ISSQN, INDICADOR_FPM)
INDICADOR_SUS = "transferencias_sus"  # RN-IND-14, 28/12/2026
INDICADOR_FUNDEB = "transferencias_fundeb"
REPASSES = (INDICADOR_SUS, INDICADOR_FUNDEB)
INDICADOR_CFEM_DCA = "receita_cfem_declarada_dca"  # RN-CFE-24, 28/12/2026: só antes da MSC
INDICADORES = (
    INDICADOR_BRUTA,
    INDICADOR_LIQUIDA,
    INDICADOR_ICMS,
    INDICADOR_INVESTIMENTO,
    *COMPOSICAO,
    *REPASSES,
    INDICADOR_CFEM_DCA,
)
FONTES = {
    INDICADOR_BRUTA: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 3 ou MSC)",
    INDICADOR_LIQUIDA: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 1 ou MSC)",
    INDICADOR_ICMS: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 3 ou MSC)",
    INDICADOR_INVESTIMENTO: "SICONFI, DCA Anexo I-D (conferência informativa: RREO Anexo 1 ou MSC)",
    INDICADOR_IMPOSTOS: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 1 ou MSC)",
    INDICADOR_IPTU: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 3 ou MSC)",
    INDICADOR_ISSQN: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 3 ou MSC)",
    INDICADOR_FPM: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 3 ou MSC)",
    INDICADOR_SUS: "SICONFI, DCA Anexo I-C (conferência informativa: MSC)",
    INDICADOR_FUNDEB: "SICONFI, DCA Anexo I-C (conferência informativa: RREO Anexo 3 ou MSC)",
    INDICADOR_CFEM_DCA: "SICONFI, DCA Anexo I-C (conferência informativa: CFEM recebida da ANM, tipo Produtor)",
}
AVISO_TROCA = "mudança na classificação contábil do Tesouro"
AVISO_CFEM_DCA = (
    "CFEM declarada na DCA, só até 2018; de 2019 em diante a fonte é outra, a MSC (`receita_cfem_declarada`): não ligue "
    "as duas séries"
)
ORIGEM_ANM = "ANM, CFEM recebida (tipo Produtor)"
INDICADOR_PERCENTUAL_INVESTIMENTO = "percentual_investimento_na_despesa"  # RN-ENT-12, 06/12/2026
DESPESAS_TOTAIS = ("DO3.0.00.00.00.00", "DO4.0.00.00.00.00")  # correntes e de capital, sem intraorçamentárias

COLUNAS_BRUTA = ("Receitas Brutas Realizadas", "Receitas Realizadas")  # a segunda só em 2013
COLUNA_FUNDEB = "Deduções - FUNDEB"
COLUNA_PAGA = "Despesas Pagas"
CODIGO_INVESTIMENTO = "DO4.4.00.00.00.00"

# Linhas do RREO usadas como referência (conferidas nas respostas de 2015 a 2025 em 05/12/2026). O nome da
# conta tem de ser exato: `ReceitasCorrentes` não pode casar `ReceitasCorrentesIntra`.
RREO_BRUTA = ("RREO-Anexo 03", frozenset({"ReceitasCorrentesLiquidasExcetoTransferenciasEFUNDEB"}), "TOTAL")
RREO_ICMS = ("RREO-Anexo 03", frozenset({"RREO3CotaParteDoICMS", "CotaParteDoICMS"}), "TOTAL")
RREO_LIQUIDA = ("RREO-Anexo 01", frozenset({"ReceitasCorrentes"}), "ATE O BIMESTRE")
RREO_INVESTIMENTO = ("RREO-Anexo 01", frozenset({"Investimentos"}), "DESPESAS PAGAS ATE O BIMESTRE")
RREO_IMPOSTOS = ("RREO-Anexo 01", frozenset({"Impostos"}), "ATE O BIMESTRE")
RREO_IPTU = ("RREO-Anexo 03", frozenset({"IPTULiquidoExcetoTransferenciasEFUNDEB"}), "TOTAL")
RREO_ISSQN = ("RREO-Anexo 03", frozenset({"ISSLiquidoExcetoTransferenciasEFUNDEB"}), "TOTAL")
RREO_FPM = ("RREO-Anexo 03", frozenset({"RREO3CotaParteDoFPM", "CotaParteDoFPM"}), "TOTAL")
RREO_FUNDEB = ("RREO-Anexo 03", frozenset({"RREO3TransferenciasDoFUNDEB", "TransferenciasDoFUNDEB"}), "TOTAL")
# O SUS não tem linha própria nos Anexos 1 e 3, e a API não traz os Anexos 8 e 12 (testado em 28/12/2026).
REFERENCIAS_RREO = {
    INDICADOR_BRUTA: RREO_BRUTA,
    INDICADOR_ICMS: RREO_ICMS,
    INDICADOR_LIQUIDA: RREO_LIQUIDA,
    INDICADOR_INVESTIMENTO: RREO_INVESTIMENTO,
    INDICADOR_IMPOSTOS: RREO_IMPOSTOS,
    INDICADOR_IPTU: RREO_IPTU,
    INDICADOR_ISSQN: RREO_ISSQN,
    INDICADOR_FPM: RREO_FPM,
    INDICADOR_FUNDEB: RREO_FUNDEB,
}
ANEXOS_RREO = ("RREO-Anexo 01", "RREO-Anexo 03")

# MSC de dezembro (classe 6), conferida com a DCA de Piçarra 2024 ao centavo em 05/12/2026.
MSC_RECEITA = "621200000"  # receita realizada
MSC_DEDUCAO_FUNDEB = "621310100"  # dedução da receita para a formação do FUNDEB
MSC_PAGA = "622130400"  # crédito empenhado liquidado pago
MODALIDADE_INTRA = "91"


def codigo_receita_corrente(ano: int) -> str:
    """RN-ENT-12: 1.0.0.0.00.00.00 até 2017 e 1.0.0.0.00.0.0 desde 2018 (`cod_conta` da DCA)."""
    return "RO1.0.0.0.00.00.00" if ano <= 2017 else "RO1.0.0.0.00.0.0"


def codigo_icms(ano: int) -> str:
    """RN-ENT-12: 1.7.2.2.01.01.00 até 2017, 1.7.2.8.01.1.0 de 2018 a 2021 e 1.7.2.1.50.0.0 desde 2022."""
    if ano <= 2017:
        return "RO1.7.2.2.01.01.00"
    return "RO1.7.2.8.01.1.0" if ano <= 2021 else "RO1.7.2.1.50.0.0"


def codigos_composicao(indicador: str, ano: int) -> tuple[str, ...]:
    """RN-IND-14: as contas da DCA somadas no ano; a primeira é obrigatória e as outras podem faltar."""
    periodo = 0 if ano <= 2017 else 1 if ano <= 2021 else 2
    fpm_2018 = ("RO1.7.1.8.01.2.0", "RO1.7.1.8.01.3.0", "RO1.7.1.8.01.4.0")
    return {
        INDICADOR_IMPOSTOS: (("RO1.1.1.0.00.00.00",), ("RO1.1.1.0.00.0.0",), ("RO1.1.1.0.00.0.0",)),
        INDICADOR_IPTU: (("RO1.1.1.2.02.00.00",), ("RO1.1.1.8.01.1.0",), ("RO1.1.1.2.50.0.0",)),
        INDICADOR_ISSQN: (("RO1.1.1.3.05.00.00",), ("RO1.1.1.8.02.3.0",), ("RO1.1.1.4.51.1.0",)),
        INDICADOR_FPM: (("RO1.7.2.1.01.02.00",), fpm_2018, ("RO1.7.1.1.51.0.0",)),
    }[indicador][periodo]


@dataclass(frozen=True)
class Parte:
    """RN-IND-14: uma das duas partes do SUS ou do FUNDEB, com as contas da DCA que a formam no período."""

    nome: str
    contas: tuple[str, ...]


SUS_UNIAO, SUS_ESTADO = "transferências da União", "transferências do Estado"
FUNDO, COMPLEMENTACAO = "transferências do fundo", "complementação da União"
PARTES_REPASSES: dict[str, tuple[tuple[int, tuple[Parte, ...]], ...]] = {
    INDICADOR_SUS: (
        (2017, (Parte(SUS_UNIAO, ("1.7.2.1.33.00.00",)), Parte(SUS_ESTADO, ("1.7.2.2.33.00.00",)))),
        # Em 2018 a 1.7.1.8.04 é a assistência social (FNAS); só em 2019 passa a ser o bloco de investimentos do SUS.
        (2018, (Parte(SUS_UNIAO, ("1.7.1.8.03.0.0",)), Parte(SUS_ESTADO, ("1.7.2.8.03.0.0",)))),
        (
            2021,
            (
                Parte(SUS_UNIAO, ("1.7.1.8.03.0.0", "1.7.1.8.04.0.0")),
                Parte(SUS_ESTADO, ("1.7.2.8.03.0.0",)),
            ),
        ),
        (9999, (Parte(SUS_UNIAO, ("1.7.1.3.00.0.0",)), Parte(SUS_ESTADO, ("1.7.2.3.00.0.0",)))),
    ),
    INDICADOR_FUNDEB: (
        (2017, (Parte(FUNDO, ("1.7.2.4.01.00.00",)), Parte(COMPLEMENTACAO, ("1.7.2.4.02.00.00",)))),
        (
            2018,
            (Parte(FUNDO, ("1.7.5.8.01.0.0",)),),
        ),  # sem conta própria, a complementação já vem na do fundo
        (2021, (Parte(FUNDO, ("1.7.5.8.01.0.0",)), Parte(COMPLEMENTACAO, ("1.7.1.8.09.0.0",)))),
        (9999, (Parte(FUNDO, ("1.7.5.1.00.0.0",)), Parte(COMPLEMENTACAO, ("1.7.1.5.00.0.0",)))),
    ),
}
"""RN-IND-14 (28/12/2026): até que ano vale → as partes. A primeira conta da primeira parte é a obrigatória."""
OUTRAS_MULTIGOVERNAMENTAIS = "1.7.5.8.99.0.0"
"""De 2019 a 2021, onde Marabá lança a complementação do FUNDEB (notas de evidência da RN-IND-14)."""


def partes_repasse(indicador: str, ano: int) -> tuple[Parte, ...]:
    """RN-IND-14: as partes do SUS ou do FUNDEB no ano."""
    return next(partes for ate, partes in PARTES_REPASSES[indicador] if ano <= ate)


def naturezas_msc(indicador: str, ano: int) -> tuple[str, ...]:
    """RN-IND-14: prefixos da natureza da receita na MSC. Impostos, o FPM desde 2022, SUS e FUNDEB são grupos."""
    if indicador in REPASSES:  # os dígitos do grupo: 1.7.1.3.00.0.0 → 1713; 1.7.1.8.03.0.0 → 171803
        contas = (c for p in partes_repasse(indicador, ano) for c in p.contas)
        return tuple("".join(c.split(".")[: 4 if ano >= 2022 else 5]) for c in contas)
    if indicador == INDICADOR_IMPOSTOS:
        return ("111",)
    if indicador == INDICADOR_FPM and ano >= 2022:
        return ("171151",)
    return tuple(c.removeprefix("RO").replace(".", "")[:-1] for c in codigos_composicao(indicador, ano))


def natureza_icms_msc(ano: int) -> str:
    """O código do ICMS do ano como prefixo da natureza da receita da MSC: os dígitos sem o último (o tipo).

    Não se podem cortar os zeros finais: `17215` casaria também a cota-parte do IPVA (1.7.2.1.51, `17215101`).
    """
    return codigo_icms(ano).removeprefix("RO").replace(".", "")[:-1]


def codigo_do_ano(indicador: str, ano: int) -> str:
    """O código da DCA de cada indicador no ano, sem o prefixo do anexo (o que vai no campo `conta_contabil`).

    No SUS e no FUNDEB, só a conta obrigatória: as usadas variam por município e vêm de `ValoresDca.contas`.
    """
    if indicador in REPASSES:
        return partes_repasse(indicador, ano)[0].contas[0]
    if indicador in COMPOSICAO:
        return " + ".join(c[2:] for c in codigos_composicao(indicador, ano))
    if indicador == INDICADOR_CFEM_DCA:  # o da União; os usados vêm de `ValoresDca.contas`
        return "1.7.2.1.22.20.00" if ano <= 2017 else "1.7.1.8.02.2.0"
    if indicador == INDICADOR_ICMS:
        codigo = codigo_icms(ano)
    elif indicador == INDICADOR_INVESTIMENTO:
        codigo = CODIGO_INVESTIMENTO
    else:
        codigo = codigo_receita_corrente(ano)
    return codigo[2:]


def mudou_o_codigo(indicador: str, ano: int) -> bool:
    """RN-ENT-12: o ano em que o código muda leva a marca da mudança na classificação contábil."""
    return codigo_do_ano(indicador, ano) != codigo_do_ano(indicador, ano - 1)


def anexo_dca(anexo: str, ano: int) -> str:
    """Em 2013 os anexos se chamam `Anexo I-C` e `Anexo I-D`; de 2014 em diante, `DCA-Anexo I-C` e I-D."""
    return f"Anexo {anexo}" if ano == 2013 else f"DCA-Anexo {anexo}"


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.upper().split())


def _decimal(valor: object, onde: str) -> Decimal:
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"Valor inválido em {onde}: {valor!r} (RN-VPU-04)")
    try:
        return Decimal(str(valor))
    except InvalidOperation as erro:
        raise ValueError(f"Valor inválido em {onde}: {valor!r} (RN-VPU-04)") from erro


def _unico(itens: Iterable[dict[str, Any]], cod_conta: str, colunas: Iterable[str]) -> Decimal | str | None:
    """O valor da linha da DCA; None se ela não existe; o motivo se há linhas repetidas com valores diferentes."""
    alvo = set(colunas)
    valores = {
        _decimal(i["valor"], f"DCA {cod_conta}")
        for i in itens
        if str(i["cod_conta"]) == cod_conta and str(i["coluna"]) in alvo
    }
    if len(valores) > 1:
        return f"linhas repetidas com valores diferentes em {cod_conta} (RN-VPU-11)"
    return valores.pop() if valores else None


@dataclass(frozen=True)
class ValoresDca:
    """Os valores de um município e ano, e o motivo de cada um que ficou ausente.

    `contas` e `avisos`: as contas usadas e a parte que faltou no SUS e no FUNDEB (RN-IND-14).
    """

    valores: dict[str, Decimal]
    ausentes: dict[str, str]
    contas: dict[str, str] = field(default_factory=dict)
    avisos: dict[str, str] = field(default_factory=dict)


def _somar_contas(ic: list[dict[str, Any]], codigos: tuple[str, ...]) -> Decimal | str | None:
    """A soma das contas que existem; None sem a primeira; o motivo se alguma vier repetida (RN-VPU-11)."""
    achados = [_unico(ic, codigo, COLUNAS_BRUTA) for codigo in codigos]
    if repetida := next((a for a in achados if isinstance(a, str)), None):
        return repetida
    if achados[0] is None:
        return None
    return sum((a for a in achados if isinstance(a, Decimal)), Decimal(0))


@dataclass(frozen=True)
class Repasse:
    """O SUS, o FUNDEB ou a CFEM de um município e ano: a soma, as contas usadas e o aviso."""

    valor: Decimal
    contas: str
    aviso: str | None


def somar_repasse(ic: list[dict[str, Any]], indicador: str, ano: int) -> Repasse | str:
    """RN-IND-14 (28/12/2026): soma as partes do SUS ou do FUNDEB; o motivo (texto) quando não há valor.

    Sem a conta obrigatória não há valor (RN-MOD-10). A outra parte pode faltar: o valor sai com aviso. De 2019 a 2021,
    a complementação sem conta própria é procurada em "Outras Transferências Multigovernamentais".
    """
    partes = partes_repasse(indicador, ano)
    achados: dict[str, Decimal] = {}
    avisos: list[str] = []
    for parte in partes:
        contas = parte.contas
        valores = {c: _unico(ic, f"RO{c}", COLUNAS_BRUTA) for c in contas}
        if parte.nome == COMPLEMENTACAO and 2019 <= ano <= 2021 and valores[contas[0]] is None:
            valores[OUTRAS_MULTIGOVERNAMENTAIS] = _unico(ic, f"RO{OUTRAS_MULTIGOVERNAMENTAIS}", COLUNAS_BRUTA)
        if repetida := next((v for v in valores.values() if isinstance(v, str)), None):
            return repetida
        if parte is partes[0] and valores[contas[0]] is None:
            return f"sem a linha {contas[0]} na DCA Anexo I-C"
        da_parte = {c: v for c, v in valores.items() if isinstance(v, Decimal)}
        if OUTRAS_MULTIGOVERNAMENTAIS in da_parte:
            avisos.append(
                f"{parte.nome} lançada em Outras Transferências Multigovernamentais ({OUTRAS_MULTIGOVERNAMENTAIS})"
            )
        elif not da_parte:
            avisos.append(f"sem conta de {parte.nome} na DCA ({contas[0]})")
        achados |= da_parte
    return Repasse(sum(achados.values(), Decimal(0)), " + ".join(achados), "; ".join(avisos) or None)


def cfem_declarada(ic: list[dict[str, Any]], ano: int) -> Repasse | str:
    """RN-CFE-24 (28/12/2026): a CFEM da DCA de 2013 a 2018, pelo nome da conta; o motivo (texto) sem valor.

    Soma as contas da União e dos Estados. Sem conta de CFEM, o município fica ausente, nunca zero (RN-MOD-10).
    """
    achada = siconfi_cfem.receita_dca(ic, str(ano), COLUNAS_BRUTA)
    if achada is None:
        return "sem conta de cota-parte da CFEM na DCA Anexo I-C"
    total = Decimal(0)
    for conta in achada.contas:
        valor = _unico(ic, conta, COLUNAS_BRUTA)
        if not isinstance(valor, Decimal):
            return valor or f"sem a linha {conta} na DCA Anexo I-C"
        total += valor
    return Repasse(total, " + ".join(c.removeprefix("RO") for c in achada.contas), AVISO_CFEM_DCA)


def extrair_dca(ic: list[dict[str, Any]], id_: list[dict[str, Any]], ano: int) -> ValoresDca:
    """RN-ENT-12: valores da DCA, Anexos I-C e I-D, pelos códigos do ano; linha ausente é ausência (RN-MOD-10).

    A líquida do FUNDEB exige a coluna "Deduções - FUNDEB", que não existe em 2013 (a DCA de 2013 só traz
    "Deduções da Receita", com todas as deduções juntas): nesse ano ela fica ausente, com o motivo.
    """
    valores: dict[str, Decimal] = {}
    ausentes: dict[str, str] = {}
    contas: dict[str, str] = {}
    avisos: dict[str, str] = {}

    def guardar(indicador: str, achado: Decimal | str | None, motivo_ausente: str) -> None:
        if isinstance(achado, Decimal):
            valores[indicador] = achado
        else:
            ausentes[indicador] = achado or motivo_ausente

    sem_ic = "sem DCA Anexo I-C na API" if not ic else None
    receita = codigo_receita_corrente(ano)
    bruta = _unico(ic, receita, COLUNAS_BRUTA)
    guardar(INDICADOR_BRUTA, bruta, sem_ic or f"sem a linha {receita[2:]} na DCA Anexo I-C")
    guardar(
        INDICADOR_ICMS,
        _unico(ic, codigo_icms(ano), COLUNAS_BRUTA),
        sem_ic or f"sem a linha {codigo_icms(ano)[2:]} na DCA Anexo I-C",
    )
    for indicador in COMPOSICAO:
        codigos = codigos_composicao(indicador, ano)
        guardar(
            indicador,
            _somar_contas(ic, codigos),
            sem_ic or f"sem a linha {codigos[0][2:]} na DCA Anexo I-C",
        )
    repasses = {i: somar_repasse(ic, i, ano) for i in REPASSES}
    if ano < PRIMEIRO_ANO_MSC:
        repasses[INDICADOR_CFEM_DCA] = cfem_declarada(ic, ano)
    for indicador, repasse in repasses.items():
        if isinstance(repasse, str):
            ausentes[indicador] = sem_ic or repasse
            continue
        valores[indicador] = repasse.valor
        contas[indicador] = repasse.contas
        if repasse.aviso:
            avisos[indicador] = repasse.aviso
    fundeb = _unico(ic, receita, (COLUNA_FUNDEB,))
    if isinstance(bruta, Decimal) and isinstance(fundeb, Decimal):
        valores[INDICADOR_LIQUIDA] = bruta - fundeb
    elif isinstance(fundeb, str):
        ausentes[INDICADOR_LIQUIDA] = fundeb
    elif not isinstance(bruta, Decimal):
        ausentes[INDICADOR_LIQUIDA] = ausentes[INDICADOR_BRUTA]
    else:
        ausentes[INDICADOR_LIQUIDA] = (
            f'sem a coluna "{COLUNA_FUNDEB}" na linha {receita[2:]} da DCA Anexo I-C'
        )
    guardar(
        INDICADOR_INVESTIMENTO,
        _unico(id_, CODIGO_INVESTIMENTO, (COLUNA_PAGA,)),
        "sem DCA Anexo I-D na API" if not id_ else f"sem a linha {CODIGO_INVESTIMENTO[2:]} na DCA Anexo I-D",
    )
    return ValoresDca(valores, ausentes, contas, avisos)


def cota_parte_icms(ic: list[dict[str, Any]], ano: int) -> Decimal | str:
    """RN-ENT-12 (19/12/2026): a cota-parte do ICMS de um município do Pará, para a divisão do ICMS na RI.

    A mesma conta e coluna do indicador `cota_parte_icms`. Devolve o motivo (texto) quando não há valor: sem a
    DCA, Anexo I-C, o município não entra na soma do Pará e é contado entre os que faltam.
    """
    if not ic:
        return "sem DCA Anexo I-C na API"
    achado = _unico(ic, codigo_icms(ano), COLUNAS_BRUTA)
    return (
        achado
        if isinstance(achado, Decimal)
        else achado or f"sem a linha {codigo_icms(ano)[2:]} na DCA Anexo I-C"
    )


def impostos_e_receita(ic: list[dict[str, Any]], ano: int) -> tuple[Decimal, Decimal] | str:
    """RN-IND-14: impostos próprios e receita corrente bruta de um município do Pará, para a razão das somas.

    As mesmas contas e coluna dos indicadores publicados. Sem um dos dois, o motivo: o município não entra em
    nenhuma das somas e é contado entre os que faltam (RN-MOD-10).
    """
    if not ic:
        return "sem DCA Anexo I-C na API"
    impostos = _somar_contas(ic, codigos_composicao(INDICADOR_IMPOSTOS, ano))
    receita = _unico(ic, codigo_receita_corrente(ano), COLUNAS_BRUTA)
    if isinstance(impostos, Decimal) and isinstance(receita, Decimal):
        return impostos, receita
    return next(
        (a for a in (impostos, receita) if isinstance(a, str)), "sem os impostos ou a receita corrente"
    )


def investimento_e_despesa(id_: list[dict[str, Any]]) -> tuple[Decimal, Decimal] | None:
    """RN-ENT-12 (06/12/2026): investimento pago e despesa paga total sem intraorçamentárias da DCA, Anexo I-D.

    A despesa total é a soma das despesas correntes (3.0) e de capital (4.0); em Piçarra 2024 e em Parauapebas
    2013, 2017 e 2024 ela é igual ao "Total Geral da Despesa" do anexo. Sem uma das três linhas, ou com linhas
    repetidas de valores diferentes, não há par (ausente, nunca zero; RN-MOD-10).
    """
    investimento = _unico(id_, CODIGO_INVESTIMENTO, (COLUNA_PAGA,))
    partes = [_unico(id_, codigo, (COLUNA_PAGA,)) for codigo in DESPESAS_TOTAIS]
    if not isinstance(investimento, Decimal) or not all(isinstance(p, Decimal) for p in partes):
        return None
    return investimento, sum((p for p in partes if isinstance(p, Decimal)), Decimal(0))


def _linha_rreo(itens: list[dict[str, Any]], contas: frozenset[str], coluna: str) -> Decimal | None:
    """A linha do RREO com o nome exato da conta e a coluna pelo começo do nome.

    De 2015 a 2017 o RREO Anexo 1 repete as linhas com o rótulo vazio e `Padrão`: vale a `Padrão`.
    """
    achados = [
        i for i in itens if str(i["cod_conta"]) in contas and _normalizar(str(i["coluna"])).startswith(coluna)
    ]
    if not achados:
        return None
    padrao = [i for i in achados if str(i.get("rotulo") or "") == "Padrão"]
    return _decimal((padrao or achados)[0]["valor"], "RREO")


def referencias_rreo(rreo: Mapping[str, list[dict[str, Any]]]) -> dict[str, Decimal]:
    """RN-ENT-12 (05/12/2026): referência de cada indicador no RREO do 6º bimestre, quando a linha existe."""
    saida: dict[str, Decimal] = {}
    for indicador, (anexo, contas, coluna) in REFERENCIAS_RREO.items():
        if (valor := _linha_rreo(rreo.get(anexo, []), contas, coluna)) is not None:
            saida[indicador] = valor
    return saida


def referencias_msc(itens: list[dict[str, Any]], ano: int) -> dict[str, Decimal]:
    """RN-ENT-12 (05/12/2026): sem RREO, de 2019 em diante, a referência é a MSC de dezembro.

    Receita bruta: receita realizada (6.2.1.2) nas naturezas de receita corrente (começam por 1); dedução
    do FUNDEB: conta 6.2.1.3.1.01; ICMS: receita realizada na natureza do ICMS do ano; investimento: despesa
    paga (6.2.2.1.3.04) nas naturezas 4.4, sem a modalidade 91. Natureza C soma e D subtrai. Impostos, IPTU,
    ISSQN, FPM, SUS e FUNDEB (RN-IND-14): receita realizada nas naturezas do ano.
    """
    if ano < PRIMEIRO_ANO_MSC or not itens:
        return {}
    bruta = icms = deducao = investimento = Decimal(0)
    tem_bruta = tem_icms = tem_deducao = tem_investimento = False
    natureza_icms = natureza_icms_msc(ano)
    composicao: dict[str, Decimal] = {}
    naturezas = {i: naturezas_msc(i, ano) for i in (*COMPOSICAO, *REPASSES)}
    for item in itens:
        if str(item["mes_referencia"]) != "12":
            continue
        conta = str(item["conta_contabil"])
        sinal = 1 if item["natureza_conta"] == "C" else -1
        valor = sinal * _decimal(item["valor"], "MSC")
        receita = str(item.get("natureza_receita") or "")
        despesa = str(item.get("natureza_despesa") or "")
        if conta == MSC_RECEITA and receita.startswith("1"):
            bruta += valor
            tem_bruta = True
            if receita.startswith(natureza_icms):
                icms += valor
                tem_icms = True
            for indicador, prefixos in naturezas.items():
                if receita.startswith(prefixos):
                    composicao[indicador] = composicao.get(indicador, Decimal(0)) + valor
        elif conta == MSC_DEDUCAO_FUNDEB:
            deducao -= valor  # saldo devedor: a dedução reduz a receita
            tem_deducao = True
        elif conta == MSC_PAGA and despesa.startswith("44") and despesa[2:4] != MODALIDADE_INTRA:
            investimento += valor
            tem_investimento = True
    referencias = composicao
    if tem_bruta:
        referencias[INDICADOR_BRUTA] = bruta
    if tem_bruta and tem_deducao:
        referencias[INDICADOR_LIQUIDA] = bruta - deducao
    if tem_icms:
        referencias[INDICADOR_ICMS] = icms
    if tem_investimento:
        referencias[INDICADOR_INVESTIMENTO] = investimento
    return referencias


def converter(
    dca: Mapping[tuple[str, int], ValoresDca],
    entregas: Iterable[Entrega],
    coletado_em: str,
    municipios: Mapping[str, str] = MUNICIPIOS,
) -> tuple[Observacao, ...]:
    """Valores da DCA → observações ainda `provisório`, com o código do ano e a marca da troca (RN-ENT-12)."""
    edicoes = {
        (e.municipio_id, e.ano): f"DCA {e.status or 'sem status'} {e.data_status}"
        for e in entregas
        if e.entregavel == "Balanço Anual (DCA)"
    }
    observacoes: list[Observacao] = []
    for (codigo, ano), extraido in sorted(dca.items()):
        for indicador in INDICADORES:
            valor = extraido.valores.get(indicador)
            if valor is None:
                continue
            troca = AVISO_TROCA if mudou_o_codigo(indicador, ano) else None
            observacoes.append(
                Observacao(
                    indicador=indicador,
                    municipio_id=codigo,
                    municipio_nome=municipios[codigo],
                    nivel_territorial="município",
                    ano=ano,
                    mes=None,
                    valor=valor,
                    unidade="BRL nominal",
                    natureza_valor="zero real" if valor == 0 else "informado",
                    estado_validacao="provisório",
                    fonte=FONTES[indicador],
                    edicao_fonte=edicoes.get((codigo, ano)),
                    atualizado_em=coletado_em,
                    versao_tratamento=VERSAO_TRATAMENTO,
                    conta_contabil=extraido.contas.get(indicador) or codigo_do_ano(indicador, ano),
                    aviso="; ".join(a for a in (troca, extraido.avisos.get(indicador)) if a) or None,
                )
            )
    return tuple(observacoes)
