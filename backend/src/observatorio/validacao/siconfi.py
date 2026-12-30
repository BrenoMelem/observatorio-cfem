"""Conferência da despesa por função com o RREO e a MSC, e relatório do lote (RN-FNT-04, RN-VPU-06/07/12).

Decisão do mantenedor de 25/11/2026 (RN-FNT-04): a empenhada e a liquidada da DCA são conferidas com o RREO
Anexo 2 do 6º bimestre, e a paga com a MSC de dezembro, ao centavo (tolerância da RN-FNT-04). A unidade é o município, o
exercício e o estágio, que confere quando coincide no total e em todas as linhas (funções, subfunções e
"Demais Subfunções"). Desde 26/12/2026 a conferência só informa (RN-VPU-07): tudo o que a DCA traz sai, com o campo
`conferencia` (`conferido`, `divergente` ou `sem referência`) e o motivo no relatório. O fechamento da DCA (soma das
funções igual ao total) continua reprovando o lote (RN-FNT-04).

CFEM declarada pelo município (RN-CFE-24, revisões de 28/11/2026 e 05/12/2026): a receita de CFEM da MSC
é conferida com a DCA, Anexo I-C, e o total de cada estágio da MSC com a DCA, Anexo I-E, até R$ 1 ou 0,5% do
valor da DCA, o maior dos dois. Desde 05/12/2026, como no notebook, a conferência só informa (exceção da CFEM
declarada em RN-VPU-01, RN-VPU-07 e RN-VPU-10): tudo sai, com o campo `conferencia` (`conferido`,
`divergente` ou `sem referência`). A despesa com e sem fonte CFEM e os percentuais só saem quando a CFEM está
numa fonte própria (`identificado` ou `receita_sem_despesa`). O ano corrente sai como `provisório`.

Receita corrente, cota-parte do ICMS e investimento (RN-ENT-12, decisões de 05/12/2026; exceção às RN-VPU-01,
07 e 10): a DCA é conferida com o RREO do 6º bimestre ou, sem ele, com a MSC de dezembro, até R$ 1 ou 0,5%
da referência, o maior dos dois, mas a conferência só informa: tudo sai, com o campo `conferencia`. Os impostos
próprios, o IPTU, o ISSQN e o FPM seguem o mesmo modo (RN-IND-14, 26/12/2026). A CFEM declarada na DCA de 2013 a 2018
também, com a CFEM recebida da ANM como referência (RN-CFE-24, 28/12/2026).
"""

import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from decimal import Decimal
from typing import Literal

from observatorio.fontes import siconfi_cfem
from observatorio.fontes.siconfi_cfem import (
    COM_POR_HABITANTE,
    DEPENDEM_DA_FONTE,
    INDICADOR_RECEITA,
    INDICADOR_RECEITA_TOTAL,
    INDICADORES_DESPESA,
    PERCENTUAL_AREA,
    PERCENTUAL_DESPESA,
    PERCENTUAL_EXECUTADA,
    UNIDADE_PERCENTUAL,
    percentual,
)
from observatorio.fontes.siconfi_receitas import (
    INDICADOR_BRUTA,
    INDICADOR_ICMS,
    INDICADOR_IMPOSTOS,
    INDICADOR_INVESTIMENTO,
    INDICADOR_PERCENTUAL_INVESTIMENTO,
)
from observatorio.modelo.lote import (
    Entrega,
    IdentificacaoCfem,
    LinhaReferencia,
    LoteDespesa,
    MunicipioComparacao,
    ReceitaDca,
    Resultado,
)
from observatorio.modelo.observacao import Observacao, natureza_calculada
from observatorio.modelo.territorios import MINERADORES_DO_PARA_SEM_FOCO, MUNICIPIOS, MUNICIPIOS_FOCO

ESTAGIOS = ("empenhada", "liquidada", "paga")
ZERO = Decimal(0)
TOLERANCIA_CFEM = (Decimal(1), Decimal("0.005"))  # RN-CFE-24, revisão de 28/11/2026
SITUACOES_PUBLICADAS = frozenset({"identificado", "receita_sem_despesa"})  # despesa no próprio município
SITUACOES_MEDIA = frozenset({"identificado"})  # RN-CFE-24, 05/12/2026: como o notebook
SITUACOES_MEDIA_RI = frozenset({"identificado", "sem_cfem"})  # demais da RI: sem CFEM entra com zero
FOCO = MUNICIPIOS_FOCO  # Parauapebas e Canaã dos Carajás (RN-TER-13), fora das médias
GRUPOS = (
    "mineradores_pa",
    "demais_ri",
    "produtores_pa",
    "nao_produtores_pa",
    "mineradores_br",
    "produtores_br",
    "nao_produtores_br",
)
GRUPOS_ANM = {"produtor": "produtores_pa", "nao_produtor": "nao_produtores_pa"}
GRUPOS_ANM_BR = {"produtor": "produtores_br", "nao_produtor": "nao_produtores_br"}
MINIMO_REPRESENTATIVO = 5  # RN-CFE-24, 30/11/2026: média com menos de 5 municípios leva aviso
RECEITA_MINIMA = Decimal(1)
POR_HABITANTE = "_por_habitante"
UNIDADE_POR_HABITANTE = "BRL nominal por habitante"
CENTAVO = Decimal("0.01")


def _normalizar(texto: str) -> str:
    """Sem acento, caixa, espaço nem pontuação, para casar nomes de publicações diferentes."""
    return "".join(c for c in unicodedata.normalize("NFKD", texto).lower() if c.isalnum())


# Subfunções que o Tesouro renomeou: a DCA e o RREO do mesmo ano às vezes trazem nomes de épocas diferentes, com o
# mesmo valor (Parauapebas 2024 e 2025, Canaã, Marabá e Eldorado 2025; medido em 26/12/2026).
RENOMEADAS = {
    "assistenciaaoidoso": "assistenciaapessoaidosa",
    "assistenciaaoportadordedeficiencia": "assistenciaapessoacomdeficiencia",
}


def _nome_subfuncao(nome: str) -> str:
    """RN-FNT-04: o nome normalizado da subfunção, com o nome antigo levado ao atual."""
    chave = _normalizar(nome)
    return RENOMEADAS.get(chave, chave)


class Grupo:
    """As linhas da DCA de um município, exercício e estágio, por categoria."""

    def __init__(self, observacoes: list[Observacao]) -> None:
        self.observacoes = observacoes
        self.valores: dict[str, Decimal] = {}
        self.nomes: dict[str, str] = {}
        for o in observacoes:
            assert o.categoria is not None and o.categoria_nome is not None and o.valor is not None
            self.valores[o.categoria] = Decimal(str(o.valor))
            self.nomes[o.categoria] = o.categoria_nome

    def funcoes(self) -> list[str]:
        return [c for c in self.valores if c.isdigit()]

    def subfuncoes(self, funcao: str) -> list[str]:
        return [c for c in self.valores if c.startswith(funcao + ".") and c[3:].isdigit()]

    def residuo(self, funcao: str) -> str:
        """A categoria das "Demais Subfunções": `FF.demais` ou, em Marabá 2015 e 2016, o código `FF.999`."""
        if f"{funcao}.demais" not in self.valores and f"{funcao}.999" in self.valores:
            return f"{funcao}.999"
        return f"{funcao}.demais"


def fechamento(grupo: Grupo) -> str | None:
    """RN-FNT-04: a soma das funções fecha com "Despesas (Exceto Intraorçamentárias)"; senão, o erro."""
    total = grupo.valores.get("total")
    if total is None:
        return "sem a linha de total"
    soma = sum((grupo.valores[f] for f in grupo.funcoes()), ZERO)
    return None if soma == total else f"soma das funções {soma} diferente do total {total}"


def mapear_rreo(linhas: list[LinhaReferencia], grupo: Grupo) -> tuple[dict[str, Decimal], list[str]]:
    """Leva as linhas do RREO (sem código) às categorias da DCA do mesmo município e exercício.

    Função e subfunção são reconhecidas pelo nome, sem acento nem pontuação ("Infra-Estrutura" e
    "Infraestrutura" coincidem) e com as renomeações do Tesouro (`RENOMEADAS`); "FUxx - Administração Geral" é
    a subfunção xx.122. O que o RREO lista e a DCA agrupa em "Demais Subfunções" soma no resíduo da função
    (`Grupo.residuo`).
    """
    por_nome_funcao = {_normalizar(grupo.nomes[f]): f for f in grupo.funcoes()}
    por_nome_sub = {
        f: {_nome_subfuncao(grupo.nomes[s]): s for s in grupo.subfuncoes(f)} for f in grupo.funcoes()
    }
    saida: dict[str, Decimal] = defaultdict(Decimal)
    problemas: list[str] = []
    atual: str | None = None
    for linha in linhas:
        conta = linha.conta.strip()
        chave = _normalizar(conta)
        if chave.startswith("despesasexcetointra"):
            saida["total"] += linha.valor
            continue
        if chave.startswith(("despesasintra", "totaliii")):
            continue
        if conta.startswith("FU") and conta[2:4].isdigit() and " - " in conta:
            atual = conta[2:4]
            resto = _nome_subfuncao(conta.split(" - ", 1)[1])
            destino = por_nome_sub.get(atual, {}).get(resto, grupo.residuo(atual))
            saida[destino] += linha.valor
            continue
        if chave in por_nome_funcao:
            atual = por_nome_funcao[chave]
            if atual in saida:
                problemas.append(f"função repetida no RREO: {conta}")
            saida[atual] += linha.valor
            continue
        if atual is None:
            problemas.append(f"linha do RREO fora de função: {conta}")
            continue
        saida[por_nome_sub.get(atual, {}).get(_nome_subfuncao(conta), grupo.residuo(atual))] += linha.valor
    return dict(saida), problemas


def referencia_msc(msc: dict[str, Decimal], grupo: Grupo) -> dict[str, Decimal]:
    """MSC por função e subfunção → as categorias da DCA; "Demais" é a função menos as listadas."""
    saida: dict[str, Decimal] = {}
    funcoes_msc = {c for c in msc if c.isdigit()}
    saida["total"] = sum((msc[f] for f in funcoes_msc), ZERO) + msc.get("sem_funcao", ZERO)
    if msc.get("sem_funcao"):
        saida["sem_funcao"] = msc["sem_funcao"]  # não existe na DCA: a comparação aponta a linha
    for f in funcoes_msc:
        saida[f] = msc[f]
        listadas = ZERO
        for s in grupo.subfuncoes(f):
            if s in msc:
                saida[s] = msc[s]
                listadas += msc[s]
        saida[f"{f}.demais"] = msc[f] - listadas
    return saida


def comparar(grupo: Grupo, referencia: dict[str, Decimal]) -> list[str]:
    """RN-FNT-04 (tolerância): cada categoria da DCA igual à da referência, ao centavo; e nada sobrando na referência."""
    diferencas: list[str] = []
    for categoria, valor in grupo.valores.items():
        outro = referencia.get(categoria)
        if outro is None:
            diferencas.append(f"{categoria}: {valor} na DCA, ausente na referência")
        elif outro != valor:
            diferencas.append(f"{categoria}: {valor} na DCA, {outro} na referência")
    for categoria, valor in referencia.items():
        if categoria not in grupo.valores and valor != 0:
            diferencas.append(f"{categoria}: ausente na DCA, {valor} na referência")
    return diferencas


def dentro_da_tolerancia(valor: Decimal, referencia: Decimal) -> bool:
    """RN-CFE-24 (revisão de 28/11/2026): diferença de até R$ 1 ou 0,5% da referência, o maior dos dois."""
    return abs(valor - referencia) <= max(TOLERANCIA_CFEM[0], TOLERANCIA_CFEM[1] * abs(referencia))


def _diferencas_cfem(lote: LoteDespesa, identificacao: IdentificacaoCfem) -> list[str] | str:
    """Confere a receita e os totais de um município e ano com a DCA; texto se não houver referência."""
    chave = (identificacao.municipio_id, identificacao.ano)
    totais_dca: dict[str, Decimal] = {}
    funcoes_dca: dict[tuple[str, str], Decimal] = {}
    for o in lote.observacoes:
        if (o.municipio_id, o.ano) != chave or o.valor is None or o.categoria is None:
            continue
        estagio = o.indicador.removeprefix("despesa_funcao_")
        if o.categoria == "total":
            totais_dca[estagio] = Decimal(str(o.valor))
        elif o.categoria.isdigit():
            funcoes_dca[(estagio, o.categoria)] = Decimal(str(o.valor))
    return _conferir(identificacao, lote.receita_dca_cfem.get(chave), totais_dca, funcoes_dca)


def _conferir(
    identificacao: IdentificacaoCfem,
    receita: ReceitaDca | None,
    totais_dca: dict[str, Decimal],
    funcoes_dca: dict[tuple[str, str], Decimal],
) -> list[str] | str:
    """RN-CFE-24, item 5: receita e total de cada estágio da MSC contra a DCA, na tolerância."""
    if set(totais_dca) != set(ESTAGIOS):
        return "sem DCA Anexo I-E com os três estágios (sem referência)"
    diferencas: list[str] = []
    if receita is None and identificacao.receita_cfem != 0:
        diferencas.append(f"receita: {identificacao.receita_cfem} na MSC, ausente na DCA Anexo I-C")
    elif receita is not None and not dentro_da_tolerancia(identificacao.receita_cfem, receita.valor):
        diferencas.append(f"receita: {identificacao.receita_cfem} na MSC, {receita.valor} na DCA Anexo I-C")
    for estagio in ESTAGIOS:
        msc = identificacao.totais_msc.get(estagio, ZERO)
        if not dentro_da_tolerancia(msc, totais_dca[estagio]):
            diferencas.append(
                f"{estagio}: {msc} na MSC, {totais_dca[estagio]} na DCA Anexo I-E"
                + _onde_diverge(estagio, funcoes_dca, identificacao.funcoes_msc)
            )
    return diferencas


def _onde_diverge(
    estagio: str, dca: dict[tuple[str, str], Decimal], msc: dict[tuple[str, str], Decimal]
) -> str:
    """As funções com a maior diferença entre DCA e MSC num estágio; função 01 sugere a Câmara fora da MSC."""
    funcoes = {f for e, f in (*dca, *msc) if e == estagio}
    diferencas = sorted(
        ((f, dca.get((estagio, f), ZERO) - msc.get((estagio, f), ZERO)) for f in funcoes),
        key=lambda par: -abs(par[1]),
    )
    maiores = [f"{f} ({d:+})" for f, d in diferencas[:3] if abs(d) >= 1]
    if not maiores:
        return ""
    texto = "; DCA menos MSC por função: " + ", ".join(maiores)
    if diferencas[0][0] == "01":
        texto += "; a maior é a Legislativa: a Câmara pode não estar na MSC agregada"
    return texto


def _dinheiro(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO)


def _estado(ano: int, lote: LoteDespesa) -> Literal["validado", "provisório"]:
    """RN-CFE-06 e RN-CFE-24 (05/12/2026): o ano corrente, acumulado até o último mês, é provisório."""
    return "provisório" if lote.ano_corrente is not None and ano >= lote.ano_corrente else "validado"


def _conferencia(diferencas: list[str] | str) -> str:
    """O resultado da conferência informativa com a DCA (RN-CFE-24, 05/12/2026)."""
    if isinstance(diferencas, str):
        return "sem referência"
    return "divergente" if diferencas else "conferido"


def _por_habitante(o: Observacao, populacao: int) -> Observacao:
    """O mesmo valor dividido pela população (RN-IND-12, exceções de 28/11 e 05/12/2026)."""
    valor = _dinheiro(Decimal(str(o.valor)) / populacao)
    return o.model_copy(
        update={
            "indicador": o.indicador + POR_HABITANTE,
            "valor": valor,
            "unidade": UNIDADE_POR_HABITANTE,
            "natureza_valor": "zero real" if valor == 0 else "informado",
        }
    )


class _Media:
    """Os campos comuns das médias de um grupo e ano (RN-CFE-24, 28/11, 30/11 e 05/12/2026)."""

    def __init__(self, grupo: str, ano: int, membros: list[MunicipioComparacao], lote: LoteDespesa) -> None:
        self.grupo, self.ano, self.lote = grupo, ano, lote
        self.n = len(membros)
        conferencias = [
            _conferencia(_conferir(m.identificacao, m.receita_dca, m.totais_dca, m.funcoes_dca))
            for m in membros
        ]
        self.sem_conferencia = sum(1 for c in conferencias if c != "conferido")
        meses = Counter(m.identificacao.mes_referencia for m in membros)
        self.mes = meses.most_common(1)[0][0] if meses else 12

    def aviso(self) -> str | None:
        if self.n < MINIMO_REPRESENTATIVO:
            return f"média de {self.n} município(s): pouco representativa (menos de {MINIMO_REPRESENTATIVO})"
        return None

    def observacao(
        self,
        indicador: str,
        valor: Decimal | None,
        unidade: str,
        categoria: str | None = None,
        nome: str | None = None,
    ) -> Observacao:
        valor = None if valor is None else valor.quantize(CENTAVO)
        return Observacao(
            indicador=indicador,
            municipio_id=None,
            municipio_nome=None,
            nivel_territorial="grupo",
            grupo=self.grupo,
            ano=self.ano,
            mes=None,
            valor=valor,
            unidade=unidade,
            natureza_valor="ausente" if valor is None else "zero real" if valor == 0 else "informado",
            estado_validacao=_estado(self.ano, self.lote),
            fonte="SICONFI, MSC e DCA dos municípios do grupo (média; conferência informativa: DCA Anexos I-C e I-E)",
            edicao_fonte=None,  # média de vários municípios: o número está em municipios_na_media
            atualizado_em=self.lote.coletado_em,
            versao_tratamento="1.1.0",
            categoria=categoria,
            categoria_nome=nome,
            conferencia=(
                "conferido"
                if not self.sem_conferencia
                else f"{self.sem_conferencia} de {self.n} município(s) sem conferência com a DCA"
            ),
            municipios_na_media=self.n,
            aviso=self.aviso(),
            mes_referencia=self.mes,
        )


def _media_simples(valores: list[Decimal]) -> Decimal:
    return sum(valores, ZERO) / len(valores)


def _grupos_do_membro(m: MunicipioComparacao, classe: str | None, brasil: bool = False) -> list[str] | str:
    """Os grupos em que o município e ano entram, ou o motivo de ficar fora (RN-CFE-24, 05/12/2026).

    Como o notebook: nas médias só entra a situação `identificado`; nos demais da RI também `sem_cfem`, com
    zero; mineradores, produtores e não produtores exigem receita de CFEM de pelo menos R$ 1. A conferência
    com a DCA não tira ninguém. Com `brasil` (um ciclo completo da coleta do Brasil), os mesmos critérios valem
    para os grupos `_br`, de qualquer UF, Pará incluído.
    """
    if m.municipio_id in FOCO:
        return "Parauapebas e Canaã ficam fora das médias"
    situacao, receita = m.identificacao.situacao, m.identificacao.receita_cfem
    grupos: list[str] = []
    if m.municipio_id in MUNICIPIOS and situacao in SITUACOES_MEDIA_RI:
        grupos.append("demais_ri")
    if situacao in SITUACOES_MEDIA and receita >= RECEITA_MINIMA:
        if m.uf == "PA":
            grupos.append("mineradores_pa")
            if classe in GRUPOS_ANM:
                grupos.append(GRUPOS_ANM[classe])
        if brasil:
            grupos.append("mineradores_br")
            if classe in GRUPOS_ANM_BR:
                grupos.append(GRUPOS_ANM_BR[classe])
    if grupos:
        return grupos
    if situacao not in SITUACOES_MEDIA_RI:
        return f"CFEM fora de fonte própria ou sem despesa ({situacao})"
    return "sem receita de CFEM declarada"


def medias_dos_grupos(lote: LoteDespesa) -> tuple[list[Observacao], dict[str, object]]:
    """RN-CFE-24: médias dos mineradores do Pará, dos demais da RI e, com a ANM, de produtores e não produtores.

    Revisão de 05/12/2026 (notebook): quem entra segue `_grupos_do_membro`; a média é simples, com zero para
    quem não tem a categoria; o valor por habitante é a média das razões municipais; os percentuais são a razão
    das médias. Cada média leva o número de municípios e o aviso abaixo de 5 (30/11/2026). Grupo de produtores
    ou não produtores sem municípios no ano sai como ausente, com o motivo.
    """
    membros: dict[tuple[str, int], list[MunicipioComparacao]] = defaultdict(list)
    motivos: dict[str, int] = defaultdict(int)
    anos: set[int] = set()
    brasil = bool(lote.comparacao_brasil)
    todos = {**lote.comparacao_brasil, **lote.comparacao}
    for (codigo, ano), m in sorted(todos.items()):
        anos.add(ano)
        resultado = _grupos_do_membro(m, lote.classes_anm.get((codigo, ano)), brasil)
        if isinstance(resultado, str):
            motivos[resultado] += 1
            continue
        for grupo in resultado:
            membros[(grupo, ano)].append(m)
    saida: list[Observacao] = []
    relatorio: dict[str, dict[str, object]] = {g: {} for g in GRUPOS}
    for (grupo, ano), lista in sorted(membros.items()):
        media = _Media(grupo, ano, lista, lote)
        com_populacao = [m for m in lista if m.populacao]
        relatorio[grupo][str(ano)] = {
            "municipios": len(lista),
            "com_populacao": len(com_populacao),
            "lista": [m.municipio_id for m in lista],
            "sem_populacao": [m.municipio_id for m in lista if not m.populacao],
            "sem_conferencia_com_a_dca": media.sem_conferencia,
            "aviso": media.aviso(),
        }
        receita = _media_simples([m.identificacao.receita_cfem for m in lista])
        saida.append(media.observacao(INDICADOR_RECEITA, receita, "BRL nominal"))
        receita_total = _media_simples([m.identificacao.receita_total for m in lista])
        saida.append(media.observacao(INDICADOR_RECEITA_TOTAL, receita_total, "BRL nominal"))
        if com_populacao:
            razoes = [m.identificacao.receita_cfem / (m.populacao or 1) for m in com_populacao]
            saida.append(
                media.observacao(
                    INDICADOR_RECEITA + POR_HABITANTE, _media_simples(razoes), UNIDADE_POR_HABITANTE
                )
            )
        for estagio, categoria in sorted({c for m in lista for c in m.categorias}):
            nome = next(
                m.categorias[(estagio, categoria)][0] for m in lista if (estagio, categoria) in m.categorias
            )
            medias_partes: dict[str, Decimal] = {}
            for parte in ("cfem", "nao_cfem", "total"):
                indicador = INDICADORES_DESPESA[(estagio, parte)]
                valores = []
                for m in lista:
                    _, total, cfem = m.categorias.get((estagio, categoria), (nome, ZERO, ZERO))
                    valores.append({"cfem": cfem, "nao_cfem": total - cfem, "total": total}[parte])
                medias_partes[parte] = _media_simples(valores)
                saida.append(
                    media.observacao(indicador, medias_partes[parte], "BRL nominal", categoria, nome)
                )
                if com_populacao and indicador in COM_POR_HABITANTE:
                    razoes = [
                        v / (m.populacao or 1) for v, m in zip(valores, lista, strict=True) if m.populacao
                    ]
                    saida.append(
                        media.observacao(
                            indicador + POR_HABITANTE,
                            _media_simples(razoes),
                            UNIDADE_POR_HABITANTE,
                            categoria,
                            nome,
                        )
                    )
            area = percentual(medias_partes["cfem"], medias_partes["total"])
            if area is not None:
                saida.append(
                    media.observacao(PERCENTUAL_AREA[estagio], area, UNIDADE_PERCENTUAL, categoria, nome)
                )
            if categoria != "total":
                continue
            if area is not None:
                saida.append(media.observacao(PERCENTUAL_DESPESA[estagio], area, UNIDADE_PERCENTUAL))
            if (executada := percentual(medias_partes["cfem"], receita)) is not None:
                saida.append(media.observacao(PERCENTUAL_EXECUTADA[estagio], executada, UNIDADE_PERCENTUAL))
    if lote.classes_anm:
        for grupo in (*GRUPOS_ANM.values(), *(GRUPOS_ANM_BR.values() if brasil else ())):
            for ano in sorted(anos):
                if (grupo, ano) in membros:
                    continue
                vazia = _Media(grupo, ano, [], lote)
                motivo = "nenhum município do grupo no ano"
                if ano >= 2023:
                    motivo += "; desde 2023 a distribuição da ANM só traz a modalidade Produtor (RN-CFE-10)"
                ausente = vazia.observacao(INDICADOR_RECEITA, None, "BRL nominal")
                saida.append(ausente.model_copy(update={"aviso": motivo, "conferencia": None}))
                relatorio[grupo][str(ano)] = {"municipios": 0, "lista": [], "aviso": motivo}
    resumo: dict[str, object] = {
        "municipios_da_uf": len({c for c, _ in lote.comparacao}),
        "municipios_fora_da_uf": len({c for c, _ in lote.comparacao_brasil}),
        "medias_do_brasil": "informadas (ciclo completo da coleta do Brasil)"
        if brasil
        else "não informadas: sem ciclo completo da coleta do Brasil",
        "grupos": relatorio,
        "fora_das_medias": dict(sorted(motivos.items())),
        "classificacao_anm": "informada"
        if lote.classes_anm
        else "não informada: sem produtores e não produtores",
        "regra": (
            "média simples entre municípios, zero para quem não tem a categoria; por habitante, média das razões "
            "com a população da DCA (ou do ano mais próximo, ou do cadastro de entes); percentuais como razão das "
            "médias; só a situação identificado (e sem_cfem nos demais da RI); conferência com a DCA informativa; "
            "sem Parauapebas e Canaã (RN-CFE-24, 28/11/2026 e 05/12/2026)"
        ),
    }
    return saida, resumo


def alertas_fonte_tipica(lote: LoteDespesa) -> list[dict[str, object]]:
    """Fonte típica da CFEM no ano recebendo receita de outra natureza, como o notebook (05/12/2026).

    A fonte típica é a mais usada como da CFEM entre os municípios do ano; o alerta aponta quem recebe nela mais
    de R$ 1.000 com menos de 95% de CFEM (pode ser erro de classificação da prefeitura; o valor não conta como
    CFEM). Só informa.
    """
    identificacoes = {
        **{chave: m.identificacao for chave, m in lote.comparacao.items()},
        **lote.identificacao_cfem,
    }
    saida: list[dict[str, object]] = []
    for ano in sorted({a for _, a in identificacoes}):
        do_ano = {c: i for (c, a), i in identificacoes.items() if a == ano}
        contagem = Counter(f for i in do_ano.values() for f in i.fontes)
        if not contagem:
            continue
        tipica = contagem.most_common(1)[0][0]
        for codigo, ident in sorted(do_ano.items()):
            total, cfem = ident.receitas_por_fonte.get(tipica, (ZERO, ZERO))
            if total > 1000 and cfem < Decimal("0.95") * total:
                saida.append(
                    {
                        "municipio_id": codigo,
                        "ano": ano,
                        "fonte_tipica_cfem": tipica,
                        "receita_na_fonte": str(total),
                        "dessa_receita_cfem": str(cfem),
                    }
                )
    return saida


def conferir_cfem(lote: LoteDespesa) -> tuple[list[Observacao], dict[str, object]]:
    """RN-CFE-24 (revisões de 28/11 e 05/12/2026): o que sai da CFEM declarada e a parte dela no relatório."""
    por_chave: dict[tuple[str, int], list[Observacao]] = defaultdict(list)
    for o in lote.cfem:
        assert o.municipio_id is not None
        por_chave[(o.municipio_id, o.ano)].append(o)
    aprovadas: list[Observacao] = []
    conferidos: list[str] = []
    nao_conferidos: list[dict[str, object]] = []
    so_receita: list[str] = []
    fora: list[dict[str, object]] = []
    identificacao: dict[str, dict[str, object]] = {}
    for chave, ident in sorted(lote.identificacao_cfem.items()):
        rotulo = f"{chave[0]}:{chave[1]}"
        receita_dca = lote.receita_dca_cfem.get(chave)
        identificacao[rotulo] = {
            "situacao": ident.situacao,
            "fontes": list(ident.fontes),
            "receita_msc": str(ident.receita_cfem),
            "receita_dca": None if receita_dca is None else str(receita_dca.valor),
            "contas_dca": [] if receita_dca is None else list(receita_dca.contas),
            "cobertura": None if ident.cobertura is None else str(ident.cobertura),
            "mes_referencia": ident.mes_referencia,
        }
        diferencas = _diferencas_cfem(lote, ident)
        conferencia = _conferencia(diferencas)
        if conferencia == "conferido":
            conferidos.append(rotulo)
        else:
            nao_conferidos.append(
                {"chave": rotulo, "conferencia": conferencia, "motivo": diferencas}
                if isinstance(diferencas, str)
                else {
                    "chave": rotulo,
                    "conferencia": conferencia,
                    "motivo": f"diverge da DCA em {len(diferencas)} valor(es) além da tolerância",
                    "diferencas": diferencas,
                }
            )
        observacoes = por_chave.get(chave, [])
        publicadas = observacoes
        if ident.situacao not in SITUACOES_PUBLICADAS:
            publicadas = [o for o in observacoes if o.indicador not in DEPENDEM_DA_FONTE]
            so_receita.append(rotulo)
            fora.append(
                {
                    "chave": rotulo,
                    "motivo": f"despesa com fonte CFEM e percentuais não publicados: situação {ident.situacao}",
                }
            )
        marcadas = [
            o.model_copy(update={"estado_validacao": _estado(chave[1], lote), "conferencia": conferencia})
            for o in publicadas
        ]
        aprovadas.extend(marcadas)
        populacao = lote.populacao_cfem.get(chave)
        if populacao is None and (dados := lote.comparacao.get(chave)) is not None:
            populacao = dados.populacao
        if populacao:
            aprovadas.extend(
                _por_habitante(o, populacao) for o in marcadas if o.indicador in COM_POR_HABITANTE
            )
    medias, relatorio_comparacao = medias_dos_grupos(lote)
    aprovadas.extend(medias)
    situacoes: dict[str, int] = defaultdict(int)
    for ident in lote.identificacao_cfem.values():
        situacoes[ident.situacao] += 1
    relatorio: dict[str, object] = {
        "municipio_anos": len(lote.identificacao_cfem),
        "situacoes": dict(sorted(situacoes.items())),
        "conferidos": conferidos,
        "nao_conferidos": nao_conferidos,
        "so_receita": so_receita,
        "fora_da_publicacao": fora,
        "identificacao": identificacao,
        "comparacao": relatorio_comparacao,
        "dicionario_cfem": lote.dicionario_cfem,
        "alertas_natureza": {
            f"{c}:{a}": list(alertas) for (c, a), alertas in sorted(lote.alertas_natureza.items())
        },
        "alertas_fonte_tipica": alertas_fonte_tipica(lote),
        "tolerancia": "até R$ 1 ou 0,5% do valor da DCA, o maior dos dois (RN-CFE-24, revisão de 28/11/2026)",
        "conferencia": "informativa: não tira valor da publicação (RN-CFE-24, 05/12/2026)",
    }
    return aprovadas, relatorio


def resumo_entregas(entregas: Iterable[Entrega]) -> dict[str, list[str]]:
    """`município:ano` → entregas `entregável|período|status|data`, para comparar coletas (RN-TMP-04)."""
    saida: dict[str, list[str]] = defaultdict(list)
    for e in entregas:
        saida[f"{e.municipio_id}:{e.ano}"].append(f"{e.entregavel}|{e.periodo}|{e.status}|{e.data_status}")
    return {k: sorted(v) for k, v in sorted(saida.items())}


def entregas_alteradas(entregas: Iterable[Entrega], anterior: dict[str, object] | None) -> list[str]:
    """RN-TMP-04: município e exercício cuja entrega mudou desde a coleta anterior."""
    if not anterior or not isinstance(anterior.get("entregas"), dict):
        return []
    antigas = anterior["entregas"]
    assert isinstance(antigas, dict)
    atuais = resumo_entregas(entregas)
    return sorted(
        chave
        for chave in set(antigas) | set(atuais)
        if sorted(antigas.get(chave, [])) != sorted(atuais.get(chave, []))
    )


def conferir_receitas(lote: LoteDespesa) -> tuple[list[Observacao], dict[str, object]]:
    """RN-ENT-12 (05/12/2026): marca cada valor da DCA como `conferido`, `divergente` ou `sem referência`.

    A tolerância é a da CFEM declarada (até R$ 1 ou 0,5% da referência, o maior dos dois); nada fica fora
    da publicação por causa da conferência (exceção às RN-VPU-01, 07 e 10).
    """
    saida: list[Observacao] = []
    contagem: dict[str, Counter[str]] = defaultdict(Counter)
    divergentes: list[dict[str, object]] = []
    sem_referencia: list[str] = []
    for o in lote.receitas:
        assert o.municipio_id is not None and o.valor is not None
        rotulo = f"{o.municipio_id}:{o.ano}:{o.indicador}"
        referencia = lote.referencias_receitas.get((o.municipio_id, o.ano, o.indicador))
        valor = Decimal(str(o.valor))
        if referencia is None:
            marca = "sem referência"
            sem_referencia.append(rotulo)
        elif dentro_da_tolerancia(valor, referencia.valor):
            marca = "conferido"
        else:
            marca = "divergente"
            divergentes.append(
                {
                    "chave": rotulo,
                    "dca": str(valor),
                    "referencia": str(referencia.valor),
                    "origem": referencia.origem,
                    "diferenca": str(valor - referencia.valor),
                }
            )
        contagem[o.indicador][marca] += 1
        if referencia is not None:
            contagem[o.indicador][referencia.origem] += 1
        saida.append(o.model_copy(update={"estado_validacao": "validado", "conferencia": marca}))
    relatorio: dict[str, object] = {
        "regra": (
            "RN-ENT-12 (05/12/2026) e RN-IND-14 (26/12/2026): DCA Anexos I-C e I-D; conferência "
            "informativa com o RREO do 6º bimestre ou, sem ele, a MSC de dezembro, até R$ 1 ou 0,5% da referência; a "
            "CFEM da DCA até 2018 (RN-CFE-24, 28/12/2026), com a CFEM recebida da ANM, tipo Produtor"
        ),
        "conferencia": {indicador: dict(sorted(c.items())) for indicador, c in sorted(contagem.items())},
        "divergentes": divergentes,
        "sem_referencia": sem_referencia,
        "ausentes": [
            {"chave": f"{codigo}:{ano}:{indicador}", "motivo": motivo}
            for (codigo, ano, indicador), motivo in sorted(lote.ausencias_receitas.items())
        ],
    }
    return saida, relatorio


GRUPOS_TODOS = {"municipios_pa": "PA", "municipios_br": None}  # RN-ENT-12, 06/12/2026: todos com DCA I-D
FONTE_PERCENTUAL = "SICONFI, DCA Anexo I-D (investimento pago ÷ despesa paga total sem intraorçamentárias)"
PRIMEIRO_ANO_MEDIAS_INVESTIMENTO = 2019  # RN-ENT-12, 06/12/2026: médias do Pará e do Brasil desde 2019


def _observacao_percentual(
    lote: LoteDespesa,
    ano: int,
    valor: Decimal,
    nivel: Literal["município", "RI", "grupo"],
    codigo: str | None = None,
    grupo: str | None = None,
    n: int | None = None,
    conferencia: str | None = None,
    edicao: str | None = None,
) -> Observacao:
    aviso = None
    if nivel == "grupo" and n is not None and n < MINIMO_REPRESENTATIVO:
        aviso = f"média de {n} município(s): pouco representativa (menos de {MINIMO_REPRESENTATIVO})"
    return Observacao(
        indicador=INDICADOR_PERCENTUAL_INVESTIMENTO,
        municipio_id=codigo,
        municipio_nome=MUNICIPIOS[codigo] if codigo else None,
        nivel_territorial=nivel,
        grupo=grupo,
        ano=ano,
        mes=None,
        valor=valor,
        unidade=UNIDADE_PERCENTUAL,
        natureza_valor="zero real" if valor == 0 else "informado",
        estado_validacao="validado",
        fonte=FONTE_PERCENTUAL if nivel == "município" else f"{FONTE_PERCENTUAL}; razão das médias",
        edicao_fonte=edicao,
        atualizado_em=lote.coletado_em,
        versao_tratamento="1.0.0",
        conferencia=conferencia,
        municipios_na_media=n if nivel == "grupo" else None,
        aviso=aviso,
    )


def percentual_investimento(
    lote: LoteDespesa, receitas: list[Observacao], grupos: Mapping[str, object]
) -> tuple[list[Observacao], dict[str, object]]:
    """RN-ENT-12 (06/12/2026): investimento pago ÷ despesa paga total sem intraorçamentárias, em %.

    Para os 12, desde 2013, com a marca de conferência do investimento pago. Para a RI, a razão regional
    (soma sobre soma, RN-MOD-18), só no ano em que os 12 têm o par. Para os grupos (desde 2019): os da
    comparação da CFEM, com os mesmos membros (`grupos`, do relatório das médias), e todos os municípios do
    Pará e do Brasil com a DCA I-D; o percentual do grupo é a média do investimento sobre a média da despesa
    (razão das médias), com o número de municípios e o aviso abaixo de 5.
    """
    pares = {**lote.investimento_brasil, **lote.investimento_despesa}
    investimentos = [o for o in receitas if o.indicador == INDICADOR_INVESTIMENTO]
    marcas = {(o.municipio_id, o.ano): o.conferencia for o in investimentos}
    edicoes = {(o.municipio_id, o.ano): o.edicao_fonte for o in investimentos if o.edicao_fonte}
    saida: list[Observacao] = []
    ri_incompleta: list[int] = []
    for (codigo, ano), (investimento, despesa) in sorted(lote.investimento_despesa.items()):
        if codigo in MUNICIPIOS and (valor := percentual(investimento, despesa)) is not None:
            saida.append(
                _observacao_percentual(
                    lote,
                    ano,
                    valor,
                    "município",
                    codigo,
                    conferencia=marcas.get((codigo, ano)),
                    edicao=edicoes.get((codigo, ano)),
                )
            )
    for ano in sorted({a for c, a in lote.investimento_despesa if c in MUNICIPIOS}):
        da_ri = [lote.investimento_despesa.get((c, ano)) for c in MUNICIPIOS]
        if any(par is None for par in da_ri):
            ri_incompleta.append(ano)
            continue
        soma_inv = sum((par[0] for par in da_ri if par), ZERO)
        soma_desp = sum((par[1] for par in da_ri if par), ZERO)
        if (valor := percentual(soma_inv, soma_desp)) is not None:
            da_ri_edicoes = [e for c in MUNICIPIOS if (e := edicoes.get((c, ano)))]
            mais_recente = max(da_ri_edicoes, key=lambda e: e.rsplit(" ", 1)[-1], default=None)
            saida.append(_observacao_percentual(lote, ano, valor, "RI", edicao=mais_recente))
    membros: dict[tuple[str, int], list[str]] = {}
    for grupo, por_ano in grupos.items():
        if not isinstance(por_ano, dict):
            continue
        for ano, dados in por_ano.items():
            if isinstance(dados, dict) and isinstance(lista := dados.get("lista"), list) and lista:
                membros[(grupo, int(ano))] = [str(c) for c in lista]
    anos_medias = {a for _, a in pares if a >= PRIMEIRO_ANO_MEDIAS_INVESTIMENTO}
    uf = {c: "PA" for c, _ in lote.investimento_despesa}
    for grupo, so_uf in GRUPOS_TODOS.items():
        if so_uf is None and not lote.investimento_brasil:
            continue  # sem ciclo completo da coleta do Brasil
        for ano in anos_medias:
            membros[(grupo, ano)] = sorted(
                c for c, a in pares if a == ano and (so_uf is None or uf.get(c) == so_uf)
            )
    relatorio: dict[str, dict[str, object]] = defaultdict(dict)
    for (grupo, ano), lista in sorted(membros.items()):
        if ano < PRIMEIRO_ANO_MEDIAS_INVESTIMENTO:
            continue
        com_par = [pares[(c, ano)] for c in lista if (c, ano) in pares]
        relatorio[grupo][str(ano)] = {
            "municipios": len(com_par),
            "sem_dca_anexo_id": sorted(c for c in lista if (c, ano) not in pares),
        }
        if not com_par:
            continue
        media_inv = _media_simples([p[0] for p in com_par])
        media_desp = _media_simples([p[1] for p in com_par])
        if (valor := percentual(media_inv, media_desp)) is not None:
            saida.append(_observacao_percentual(lote, ano, valor, "grupo", grupo=grupo, n=len(com_par)))
    resumo: dict[str, object] = {
        "regra": (
            "RN-ENT-12 (06/12/2026): investimento pago ÷ despesa paga total sem intraorçamentárias (DCA Anexo "
            "I-D); RI pela soma sobre soma (RN-MOD-18); grupos pela razão das médias, desde 2019"
        ),
        "municipios": sum(1 for o in saida if o.nivel_territorial == "município"),
        "ri_incompleta": ri_incompleta,
        "medias_do_brasil": "informadas"
        if lote.investimento_brasil
        else "não informadas: sem ciclo completo",
        "grupos": dict(relatorio),
    }
    return saida, resumo


INDICADOR_ICMS_NA_RI = "participacao_icms_na_ri"  # RN-ENT-12, 19/12/2026
INDICADOR_RI_NO_ICMS_PA = "participacao_ri_no_icms_pa"
INDICADORES_ICMS = (INDICADOR_ICMS_NA_RI, INDICADOR_RI_NO_ICMS_PA)
FONTE_ICMS_NA_RI = "SICONFI, DCA Anexo I-C (cota-parte do ICMS do município ÷ soma dos municípios da RI)"
FONTE_RI_NO_ICMS_PA = (
    "SICONFI, DCA Anexo I-C (soma da cota-parte do ICMS da RI ÷ soma dos municípios do Pará)"
)
PARA = ("15", "Pará")


def divisao_icms(lote: LoteDespesa, receitas: list[Observacao]) -> tuple[list[Observacao], dict[str, object]]:
    """RN-ENT-12 (decisões de 19/12/2026): divisão do ICMS repassado entre os municípios da RI.

    `participacao_icms_na_ri`: a cota-parte do ICMS de cada município da RI dividida pela soma dos municípios da
    RI com DCA no ano, em %. `participacao_ri_no_icms_pa`: a soma da RI dividida pela soma dos municípios do Pará
    com DCA, no nível `estado` (RN-MOD-03, exceção de 19/12/2026). As duas usam a mesma conta e coluna da
    cota-parte publicada, só anos encerrados. Falta de DCA de algum dos 12: a divisão sai entre os que têm, com o
    aviso "N de 12 municípios da RI com DCA"; falta de municípios de fora da RI: a parte da RI sai com o aviso e
    o número dos que faltam. Sem conferência própria: a linha do município repete a marca da cota-parte dele, e a
    do Pará sai sem marca (os municípios de fora da RI não são conferidos).
    """
    icms = {
        (o.municipio_id, o.ano): o
        for o in receitas
        if o.indicador == INDICADOR_ICMS and o.municipio_id in MUNICIPIOS and o.valor is not None
    }
    anos_uf = {a for _, a in lote.icms_uf}
    saida: list[Observacao] = []
    relatorio: dict[str, object] = {}
    for ano in sorted({a for _, a in icms}):
        da_ri = {c: o for (c, a), o in icms.items() if a == ano}
        valores_ri = {c: Decimal(str(o.valor)) for c, o in da_ri.items()}
        soma_ri = sum(valores_ri.values(), ZERO)
        avisos_ri = (
            []
            if len(da_ri) == len(MUNICIPIOS)
            else [f"{len(da_ri)} de {len(MUNICIPIOS)} municípios da RI com DCA"]
        )
        edicoes = [o.edicao_fonte for o in da_ri.values() if o.edicao_fonte]
        mais_recente = max(edicoes, key=lambda e: e.rsplit(" ", 1)[-1], default=None)
        for codigo, o in sorted(da_ri.items()):
            if (valor := percentual(Decimal(str(o.valor)), soma_ri)) is None:
                continue
            saida.append(
                Observacao(
                    indicador=INDICADOR_ICMS_NA_RI,
                    municipio_id=codigo,
                    municipio_nome=MUNICIPIOS[codigo],
                    nivel_territorial="município",
                    ano=ano,
                    mes=None,
                    valor=valor,
                    unidade=UNIDADE_PERCENTUAL,
                    natureza_valor="zero real" if valor == 0 else "informado",
                    estado_validacao="validado",
                    fonte=FONTE_ICMS_NA_RI,
                    edicao_fonte=o.edicao_fonte,
                    atualizado_em=lote.coletado_em,
                    versao_tratamento="1.0.0",
                    conferencia=o.conferencia,
                    aviso="; ".join(avisos_ri) or None,
                )
            )
        faltam_ri = sorted(set(MUNICIPIOS) - valores_ri.keys())
        sem_apuracao = "cota-parte do ICMS não apurada neste lote"
        ausencias_ri = {
            c: lote.ausencias_receitas.get((c, ano, INDICADOR_ICMS), sem_apuracao) for c in faltam_ri
        }
        item: dict[str, object] = {
            "municipios_ri": len(da_ri),
            # Chave histórica preservada; os motivos precisos estão em ausencias_ri.
            "ri_sem_dca": faltam_ri,
            "ausencias_ri": ausencias_ri,
            "contribuicoes_ri": {c: str(v) for c, v in sorted(valores_ri.items())},
            "numerador_ri": str(soma_ri),
        }
        relatorio[str(ano)] = item
        if ano not in anos_uf:
            item["para"] = "não calculado: sem a DCA dos demais municípios do Pará neste lote"
            continue
        fora = [c for c in lote.municipios_uf if c not in MUNICIPIOS]
        cotas_fora = {c: lote.icms_uf.get((c, ano), sem_apuracao) for c in fora}
        ausencias_fora = {c: v for c, v in sorted(cotas_fora.items()) if isinstance(v, str)}
        valores_pa = valores_ri | {c: v for c, v in cotas_fora.items() if isinstance(v, Decimal)}
        soma_pa = sum(valores_pa.values(), ZERO)
        item.update(
            municipios_pa=len(valores_pa),
            pa_sem_valor=list(ausencias_fora),
            ausencias_pa=ausencias_ri | ausencias_fora,
            contribuicoes_pa={c: str(v) for c, v in sorted(valores_pa.items())},
            denominador_pa=str(soma_pa),
        )
        if (valor := percentual(soma_ri, soma_pa)) is None:
            continue
        avisos = [*avisos_ri]
        if ausencias_fora:
            avisos.append(f"{len(ausencias_fora)} município(s) do Pará sem DCA no ano")
        saida.append(
            Observacao(
                indicador=INDICADOR_RI_NO_ICMS_PA,
                municipio_id=None,
                municipio_nome=None,
                nivel_territorial="estado",
                territorio_id=PARA[0],
                territorio_nome=PARA[1],
                ano=ano,
                mes=None,
                valor=valor,
                unidade=UNIDADE_PERCENTUAL,
                natureza_valor="zero real" if valor == 0 else "informado",
                estado_validacao="validado",
                fonte=FONTE_RI_NO_ICMS_PA,
                edicao_fonte=mais_recente,
                atualizado_em=lote.coletado_em,
                versao_tratamento="1.0.0",
                aviso="; ".join(avisos) or None,
            )
        )
    resumo: dict[str, object] = {
        "regra": (
            "RN-ENT-12 (19/12/2026): cota-parte do ICMS da DCA Anexo I-C; parte de cada município na soma da RI "
            "e parte da RI na soma dos municípios do Pará (nível estado). As contagens consideram as cotas-partes "
            "apuráveis. Os valores e motivos de ausência são registrados por código IBGE; sem conferência própria"
        ),
        "municipios": sum(1 for o in saida if o.indicador == INDICADOR_ICMS_NA_RI),
        "para": sum(1 for o in saida if o.indicador == INDICADOR_RI_NO_ICMS_PA),
        "anos": relatorio,
    }
    return saida, resumo


def _conferir_despesa(
    lote: LoteDespesa, grupo: Grupo, chave: tuple[str, int, str], linhas_rreo: list[LinhaReferencia]
) -> tuple[str, str | None, list[str]]:
    """RN-FNT-04: a marca de um município, exercício e estágio, o motivo e as linhas que diferem da referência."""
    codigo, ano, estagio = chave
    if estagio == "paga":
        if not (msc := lote.msc.get((codigo, ano))):
            return "sem referência", "sem MSC de dezembro na API", []
        nome, diferencas = "MSC de dezembro", comparar(grupo, referencia_msc(msc, grupo))
    else:
        if not linhas_rreo:
            return "sem referência", "sem RREO Anexo 2 do 6º bimestre na API", []
        referencia, problemas = mapear_rreo(linhas_rreo, grupo)
        nome, diferencas = "RREO Anexo 2", problemas + comparar(grupo, referencia)
    if diferencas:
        return "divergente", f"diverge do {nome} em {len(diferencas)} linha(s)", diferencas
    return "conferido", None, []


INDICADOR_PERCENTUAL_IMPOSTOS = "percentual_impostos_na_receita_corrente"  # RN-IND-14, 26/12/2026
FONTE_PERCENTUAL_IMPOSTOS = "SICONFI, DCA Anexo I-C (impostos próprios ÷ receita corrente bruta)"
FONTE_IMPOSTOS_PA = "SICONFI, DCA Anexo I-C (soma dos impostos próprios dos municípios do Pará com DCA)"


def _marca_da_razao(*partes: str | None) -> str:
    """RN-IND-14: a razão só é `conferido` se os dois lados forem; um lado divergente a torna `divergente`."""
    marcas = set(partes)
    if "divergente" in marcas:
        return "divergente"
    return "conferido" if marcas == {"conferido"} else "sem referência"


def percentual_impostos(
    lote: LoteDespesa, receitas: list[Observacao]
) -> tuple[list[Observacao], dict[str, object]]:
    """RN-IND-14 (26/12/2026): impostos próprios ÷ receita corrente bruta, em %, só anos encerrados.

    Para cada município, a razão dele, com a marca dos dois lados. Para a RI e para o Pará (nível `estado`), a
    razão das somas dos municípios que têm os dois valores no ano (RN-MOD-18), com o aviso de quantos faltam. A
    soma dos impostos do Pará sai também em reais, como numerador do percentual do PIB (RN-MOD-17); a RI não
    precisa dela, porque os 12 já saem um a um.
    """
    por_chave = {(o.indicador, o.municipio_id, o.ano): o for o in receitas if o.municipio_id in MUNICIPIOS}
    pares: dict[int, dict[str, tuple[Observacao, Observacao]]] = defaultdict(dict)
    for (indicador, codigo, ano), o in por_chave.items():
        receita = por_chave.get((INDICADOR_BRUTA, codigo, ano))
        if indicador == INDICADOR_IMPOSTOS and codigo is not None and receita is not None:
            pares[ano][codigo] = (o, receita)

    def montar(indicador: str, ano: int, valor: Decimal, fonte: str, **campos: object) -> Observacao:
        base: dict[str, object] = {
            "indicador": indicador,
            "municipio_id": None,
            "municipio_nome": None,
            "ano": ano,
            "mes": None,
            "valor": valor,
            "unidade": UNIDADE_PERCENTUAL if indicador == INDICADOR_PERCENTUAL_IMPOSTOS else "BRL nominal",
            "natureza_valor": "zero real" if valor == 0 else "informado",
            "estado_validacao": "validado",
            "fonte": fonte,
            "atualizado_em": lote.coletado_em,
            "versao_tratamento": "1.0.0",
        }
        return Observacao.model_validate(base | campos)

    def montar_razao(
        ano: int, impostos: Decimal, receita: Decimal, fonte: str, marca: str, **campos: object
    ) -> Observacao | None:
        valor = percentual(impostos, receita)
        if valor is None:
            return None
        return montar(
            INDICADOR_PERCENTUAL_IMPOSTOS,
            ano,
            valor,
            fonte,
            conferencia=marca,
            natureza_valor=natureza_calculada(100 * impostos / receita, valor),
            **campos,
        )

    saida: list[Observacao] = []
    relatorio: dict[str, object] = {}
    anos_uf = {a for _, a in lote.impostos_uf}
    for ano, da_ri in sorted(pares.items()):
        for codigo, (impostos, receita) in sorted(da_ri.items()):
            linha = montar_razao(
                ano,
                Decimal(str(impostos.valor)),
                Decimal(str(receita.valor)),
                FONTE_PERCENTUAL_IMPOSTOS,
                _marca_da_razao(impostos.conferencia, receita.conferencia),
                nivel_territorial="município",
                municipio_id=codigo,
                municipio_nome=MUNICIPIOS[codigo],
                edicao_fonte=impostos.edicao_fonte,
            )
            if linha is not None:
                saida.append(linha)
        soma_impostos = sum((Decimal(str(i.valor)) for i, _ in da_ri.values()), ZERO)
        soma_receita = sum((Decimal(str(r.valor)) for _, r in da_ri.values()), ZERO)
        avisos = (
            []
            if len(da_ri) == len(MUNICIPIOS)
            else [f"{len(da_ri)} de {len(MUNICIPIOS)} municípios da RI com DCA"]
        )
        edicoes = [i.edicao_fonte for i, _ in da_ri.values() if i.edicao_fonte]
        edicao = max(edicoes, key=lambda e: e.rsplit(" ", 1)[-1], default=None)
        marca_ri = _marca_da_razao(*(o.conferencia for par in da_ri.values() for o in par))
        fonte_somas = f"{FONTE_PERCENTUAL_IMPOSTOS}; razão das somas"
        linha = montar_razao(
            ano,
            soma_impostos,
            soma_receita,
            fonte_somas,
            marca_ri,
            nivel_territorial="RI",
            edicao_fonte=edicao,
            aviso="; ".join(avisos) or None,
        )
        if linha is not None:
            saida.append(linha)
        item: dict[str, object] = {
            "municipios_ri": len(da_ri),
            "ri_sem_valor": sorted(set(MUNICIPIOS) - set(da_ri)),
        }
        relatorio[str(ano)] = item
        if ano not in anos_uf:
            item["para"] = "não calculado: sem a DCA dos demais municípios do Pará neste lote"
            continue
        fora = [c for c in lote.municipios_uf if c not in MUNICIPIOS]
        com_valor = {c: v for c in fora if isinstance(v := lote.impostos_uf.get((c, ano)), tuple)}
        faltam = sorted(c for c in fora if c not in com_valor)
        item.update(municipios_pa=len(com_valor) + len(da_ri), pa_sem_valor=faltam)
        if faltam:
            avisos.append(f"{len(faltam)} município(s) do Pará sem DCA no ano")
        total_impostos = soma_impostos + sum((v[0] for v in com_valor.values()), ZERO)
        total_receita = soma_receita + sum((v[1] for v in com_valor.values()), ZERO)
        estado: dict[str, object] = {
            "nivel_territorial": "estado",
            "territorio_id": PARA[0],
            "territorio_nome": PARA[1],
            "edicao_fonte": edicao,
            "aviso": "; ".join(avisos) or None,
        }
        saida.append(montar(INDICADOR_IMPOSTOS, ano, total_impostos, FONTE_IMPOSTOS_PA, **estado))
        # A coleta dos demais municípios do Pará dá os valores da DCA sem conferir cada lado da razão.
        marca_pa = _marca_da_razao(marca_ri, None) if com_valor else marca_ri
        linha = montar_razao(ano, total_impostos, total_receita, fonte_somas, marca_pa, **estado)
        if linha is not None:
            saida.append(linha)
    resumo: dict[str, object] = {
        "regra": (
            "RN-IND-14 (26/12/2026): impostos próprios ÷ receita corrente bruta (DCA Anexo I-C); RI e Pará pela "
            "razão das somas dos municípios com os dois valores (RN-MOD-18)"
        ),
        "municipios": sum(1 for o in saida if o.nivel_territorial == "município"),
        "anos": relatorio,
    }
    return saida, resumo


def partes_dos_mineradores_para(
    lote: LoteDespesa, aprovadas: Iterable[Observacao], indicadores: frozenset[str]
) -> tuple[list[Observacao], dict[str, object]]:
    """RN-TER-09, RN-IND-14 (28/12/2026): as receitas dos 8 mineradores do Pará, só para a soma do grupo.

    Marabá e Curionópolis entram com o valor já publicado e a marca dele. Os 6 de fora da RI entram com a DCA e, desde
    2019, com a CFEM da MSC que as médias da CFEM declarada já leem; eles não são publicados um a um. A CFEM deles é
    conferida com a DCA, como a dos 12; os itens da DCA ficam `sem referência`, porque a coleta não baixa o RREO deles.
    """
    fora_da_ri = {c: n for c, n in MINERADORES_DO_PARA_SEM_FOCO.items() if c not in MUNICIPIOS}
    partes = [
        o for o in aprovadas if o.municipio_id in MINERADORES_DO_PARA_SEM_FOCO and o.indicador in indicadores
    ]
    partes += [
        o.model_copy(update={"estado_validacao": "validado", "conferencia": "sem referência"})
        for o in lote.receitas_mineradores
        if o.indicador in indicadores
    ]
    for (codigo, ano), m in sorted(lote.comparacao.items()):
        if codigo not in fora_da_ri or (
            (codigo, ano, siconfi_cfem.INDICADOR_RECEITA) in lote.ausencias_mineradores
        ):
            continue
        valor = _dinheiro(m.identificacao.receita_cfem)
        partes.append(
            Observacao(
                indicador=siconfi_cfem.INDICADOR_RECEITA,
                municipio_id=codigo,
                municipio_nome=fora_da_ri[codigo],
                nivel_territorial="município",
                ano=ano,
                mes=None,
                valor=valor,
                unidade="BRL nominal",
                natureza_valor="zero real" if valor == 0 else "informado",
                estado_validacao=_estado(ano, lote),
                fonte=siconfi_cfem.FONTE,
                edicao_fonte=None,
                atualizado_em=lote.coletado_em,
                versao_tratamento=siconfi_cfem.VERSAO_TRATAMENTO,
                mes_referencia=m.identificacao.mes_referencia,
                conferencia=_conferencia(
                    _conferir(m.identificacao, m.receita_dca, m.totais_dca, m.funcoes_dca)
                ),
            )
        )
    relatorio: dict[str, object] = {
        "regra": (
            "RN-TER-09, RN-MOD-18, RN-IND-14 (28/12/2026): soma de cada parte ÷ soma da receita corrente bruta dos 8 "
            "mineradores do Pará, sem Parauapebas e Canaã dos Carajás; só sai a linha do grupo"
        ),
        "municipios": MINERADORES_DO_PARA_SEM_FOCO,
        "sem_valor_fora_da_ri": [
            {"chave": f"{c}:{a}:{i}", "motivo": motivo}
            for (c, a, i), motivo in sorted(lote.ausencias_mineradores.items())
            if i in indicadores
        ]
        + [
            {
                "chave": f"{c}:{a}:{siconfi_cfem.INDICADOR_RECEITA}",
                "motivo": "sem MSC de dezembro, novembro ou outubro",
            }
            for c in sorted(fora_da_ri if lote.comparacao else {})
            for a in lote.anos
            if a >= siconfi_cfem.PRIMEIRO_ANO_MSC
            and a < (lote.ano_corrente or a + 1)
            and (c, a) not in lote.comparacao
        ],
        "avisos_fora_da_ri": [
            {"chave": f"{c}:{a}:{i}", "aviso": aviso}
            for (c, a, i), aviso in sorted(lote.avisos_mineradores.items())
            if i in indicadores
        ],
    }
    return partes, relatorio


def validar(lote: LoteDespesa, anterior: dict[str, object] | None = None) -> Resultado:
    """RN-FNT-04, RN-VPU-07: tudo o que a DCA traz sai, com o resultado da conferência em `conferencia`."""
    erros: list[str] = []
    grupos: dict[tuple[str, int, str], list[Observacao]] = defaultdict(list)
    for o in lote.observacoes:
        assert o.municipio_id is not None
        grupos[(o.municipio_id, o.ano, o.indicador.removeprefix("despesa_funcao_"))].append(o)
    rreo: dict[tuple[str, int, str], list[LinhaReferencia]] = defaultdict(list)
    for linha in lote.rreo:
        rreo[(linha.municipio_id, linha.ano, linha.estagio)].append(linha)
    aprovadas: list[Observacao] = []
    conferidos: list[str] = []
    nao_conferidos: list[dict[str, object]] = []
    contagem: dict[str, Counter[str]] = {e: Counter() for e in ESTAGIOS}
    repetidas = 0
    for chave, observacoes in sorted(grupos.items()):
        codigo, ano, estagio = chave
        rotulo = f"{codigo}:{ano}:{estagio}"
        categorias = [o.categoria for o in observacoes]
        if len(categorias) != len(set(categorias)):
            repetidas += len(categorias) - len(set(categorias))
            erros.append(f"Linhas repetidas na DCA em {rotulo} (RN-VPU-11)")
            continue
        grupo = Grupo(observacoes)
        problema = fechamento(grupo)
        if problema:
            erros.append(f"Fechamento da DCA falhou em {rotulo}: {problema} (RN-FNT-04)")
            continue
        conferencia, motivo, diferencas = _conferir_despesa(lote, grupo, chave, rreo.get(chave, []))
        contagem[estagio][conferencia] += 1
        if conferencia == "conferido":
            conferidos.append(rotulo)
        else:
            nao_conferidos.append(
                {
                    "chave": rotulo,
                    "conferencia": conferencia,
                    "motivo": motivo,
                    **({"diferencas": diferencas[:20]} if diferencas else {}),
                }
            )
        aprovadas.extend(
            o.model_copy(update={"estado_validacao": "validado", "conferencia": conferencia})
            for o in observacoes
        )
    aprovadas_cfem, relatorio_cfem = conferir_cfem(lote)
    aprovadas.extend(aprovadas_cfem)
    aprovadas_receitas, relatorio_receitas = conferir_receitas(lote)
    aprovadas.extend(aprovadas_receitas)
    comparacao = relatorio_cfem.get("comparacao")
    grupos_cfem = comparacao.get("grupos") if isinstance(comparacao, dict) else None
    aprovadas_percentual, relatorio_percentual = percentual_investimento(
        lote, aprovadas_receitas, grupos_cfem if isinstance(grupos_cfem, dict) else {}
    )
    aprovadas.extend(aprovadas_percentual)
    relatorio_receitas["percentual_investimento"] = relatorio_percentual
    aprovadas_icms, relatorio_icms = divisao_icms(lote, aprovadas_receitas)
    aprovadas.extend(aprovadas_icms)
    relatorio_receitas["divisao_icms"] = relatorio_icms
    aprovadas_impostos, relatorio_impostos = percentual_impostos(lote, aprovadas_receitas)
    aprovadas.extend(aprovadas_impostos)
    relatorio_receitas["percentual_impostos"] = relatorio_impostos
    presentes = {(o.municipio_id, o.ano) for o in lote.observacoes}
    anos_com_dado = sorted({ano for _, ano in presentes})
    resumo = {
        estagio: {
            "com_dca": sum(1 for k in grupos if k[2] == estagio),
            "conferidos": contagem[estagio]["conferido"],
            "sem_referencia": contagem[estagio]["sem referência"],
            "divergentes": contagem[estagio]["divergente"],
        }
        for estagio in ESTAGIOS
    }
    valores = [Decimal(str(o.valor)) for o in aprovadas if o.valor is not None]
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros or not aprovadas else "aprovado",
        "indicadores": sorted(
            {o.indicador for o in (*lote.observacoes, *lote.cfem, *lote.receitas, *aprovadas)}
        ),
        "sha256_bruto": lote.sha256,
        "origem": lote.origem,
        "coletado_em": lote.coletado_em,
        "filtros": lote.filtros,
        "respostas": lote.respostas,
        "linhas_lidas": lote.linhas_lidas,
        "linhas_dca": len(lote.observacoes),
        "linhas_intraorcamentarias_fora": lote.intraorcamentarias,
        "duplicatas": repetidas,
        "anos": anos_com_dado,
        "municipios_presentes": sorted({c for c, _ in presentes if c}),
        "ausencias_municipais": [
            f"{c}:{a}"
            for a in lote.anos
            if a <= max(anos_com_dado, default=0)
            for c in MUNICIPIOS
            if (c, a) not in presentes
        ],
        "causa_ausencias": "DCA sem linhas na API; ausência não equivale a zero (RN-MOD-10)",
        "modo_da_conferencia": "informativa: não tira valor da publicação (RN-FNT-04, 26/12/2026)",
        "conferencia": resumo,
        "conferidos": conferidos,
        "nao_conferidos": nao_conferidos,
        "cfem": relatorio_cfem,
        "receitas": relatorio_receitas,
        "entregas": resumo_entregas(lote.entregas),
        "entregas_alteradas": entregas_alteradas(lote.entregas, anterior),
        "faixa_valores": {
            "minimo": str(min(valores)) if valores else None,
            "maximo": str(max(valores)) if valores else None,
        },
        "erros": erros,
    }
    aprovado = not erros and bool(aprovadas)
    return Resultado(aprovado, tuple(aprovadas) if aprovado else (), tuple(erros), relatorio)
