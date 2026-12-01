"""Conferência da despesa por função com o RREO e a MSC, e relatório do lote (RN-FNT-04, RN-VPU-06/07/12).

Decisão do mantenedor de 25/11/2026 (RN-FNT-04): a empenhada e a liquidada da DCA são conferidas com o RREO
Anexo 2 do 6º bimestre, e a paga com a MSC de dezembro, ao centavo (tolerância da RN-FNT-04). A unidade é o município, o
exercício e o estágio: só é homologado o que coincide no total e em todas as linhas (funções, subfunções e
"Demais Subfunções"). O que não coincide, ou não tem referência, fica fora da publicação com o motivo, sem
reprovar o lote. O fechamento da DCA (soma das funções igual ao total) reprova o lote (RN-FNT-04).

CFEM declarada pelo município (RN-CFE-24, revisão de 28/11/2026): um município e ano só sai se a receita de
CFEM da MSC bater com a DCA, Anexo I-C, e o total de cada estágio da MSC com a DCA, Anexo I-E, até R$ 1 ou
0,5% do valor da DCA, o maior dos dois. A despesa com e sem fonte CFEM só sai quando a CFEM está numa fonte
própria (`identificado` ou `receita_sem_despesa`); o resto fica fora com o motivo, sem reprovar o lote.
"""

import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from decimal import Decimal

from observatorio.modelo.lote import (
    Entrega,
    IdentificacaoCfem,
    LinhaReferencia,
    LoteDespesa,
    MunicipioComparacao,
    ReceitaDca,
    Resultado,
)
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS

ESTAGIOS = ("empenhada", "liquidada", "paga")
ZERO = Decimal(0)
TOLERANCIA_CFEM = (Decimal(1), Decimal("0.005"))  # RN-CFE-24, revisão de 28/11/2026
SITUACOES_PUBLICADAS = frozenset({"identificado", "receita_sem_despesa"})
FOCO = frozenset({"1505536", "1502152"})  # Parauapebas e Canaã dos Carajás (RN-TER-13), fora das médias
GRUPOS = ("mineradores_pa", "demais_ri")
POR_HABITANTE = "_por_habitante"
UNIDADE_POR_HABITANTE = "BRL nominal por habitante"
CENTAVO = Decimal("0.01")


def _normalizar(texto: str) -> str:
    """Sem acento, caixa, espaço nem pontuação, para casar nomes de publicações diferentes."""
    return "".join(c for c in unicodedata.normalize("NFKD", texto).lower() if c.isalnum())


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
    "Infraestrutura" coincidem); "FUxx - Administração Geral" é a subfunção xx.122. O que o RREO lista
    e a DCA agrupa em "Demais Subfunções" soma no resíduo `FF.demais` da função.
    """
    por_nome_funcao = {_normalizar(grupo.nomes[f]): f for f in grupo.funcoes()}
    por_nome_sub = {f: {_normalizar(grupo.nomes[s]): s for s in grupo.subfuncoes(f)} for f in grupo.funcoes()}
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
            resto = _normalizar(conta.split(" - ", 1)[1])
            destino = por_nome_sub.get(atual, {}).get(resto, f"{atual}.demais")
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
        saida[por_nome_sub.get(atual, {}).get(chave, f"{atual}.demais")] += linha.valor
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


def _por_habitante(o: Observacao, populacao: int) -> Observacao:
    """O mesmo valor dividido pela população do cadastro do SICONFI (RN-IND-12, exceção de 28/11/2026)."""
    valor = _dinheiro(Decimal(str(o.valor)) / populacao)
    return o.model_copy(
        update={
            "indicador": o.indicador + POR_HABITANTE,
            "valor": valor,
            "unidade": UNIDADE_POR_HABITANTE,
            "natureza_valor": "zero real" if valor == 0 else "informado",
            "estado_validacao": "validado",
        }
    )


def _media(
    indicador: str,
    grupo: str,
    ano: int,
    valores: list[Decimal],
    unidade: str,
    lote: LoteDespesa,
    categoria: str | None = None,
    nome: str | None = None,
) -> Observacao:
    """Média simples entre os municípios do grupo, ao centavo (RN-CFE-24, decisão de 28/11/2026)."""
    valor = _dinheiro(sum(valores, ZERO) / len(valores))
    return Observacao(
        indicador=indicador,
        municipio_id=None,
        municipio_nome=None,
        nivel_territorial="grupo",
        grupo=grupo,
        ano=ano,
        mes=None,
        valor=valor,
        unidade=unidade,
        natureza_valor="zero real" if valor == 0 else "informado",
        estado_validacao="validado",
        fonte="SICONFI, MSC e DCA dos municípios do grupo (média; conferência: DCA Anexos I-C e I-E)",
        edicao_fonte=f"média de {len(valores)} município(s)",
        atualizado_em=lote.coletado_em,
        versao_tratamento="1.0.0",
        categoria=categoria,
        categoria_nome=nome,
    )


def _membro(m: MunicipioComparacao) -> str | None:
    """Motivo para o município e ano ficar fora das médias; `None` se entra (RN-CFE-24, 28/11/2026)."""
    if m.municipio_id in FOCO:
        return "Parauapebas e Canaã ficam fora das médias"
    if m.identificacao.receita_cfem < 1:
        return "sem receita de CFEM declarada"
    if m.identificacao.situacao not in SITUACOES_PUBLICADAS:
        return f"CFEM fora de fonte própria ({m.identificacao.situacao})"
    diferencas = _conferir(m.identificacao, m.receita_dca, m.totais_dca, m.funcoes_dca)
    if isinstance(diferencas, str):
        return diferencas
    return "diverge da DCA além da tolerância" if diferencas else None


def medias_dos_grupos(lote: LoteDespesa) -> tuple[list[Observacao], dict[str, object]]:
    """RN-CFE-24 (decisão de 28/11/2026): médias dos mineradores do Pará e dos demais municípios da RI.

    Entram os municípios com receita de CFEM declarada, a CFEM em fonte própria e a conferência com a DCA
    aprovada, sem Parauapebas e Canaã. A média é simples, com zero para quem não tem a categoria; o valor por
    habitante é a média das razões municipais de quem tem população no cadastro do SICONFI.
    """
    membros: dict[tuple[str, int], list[MunicipioComparacao]] = defaultdict(list)
    motivos: dict[str, int] = defaultdict(int)
    for (codigo, ano), m in sorted(lote.comparacao.items()):
        motivo = _membro(m)
        if motivo is not None:
            motivos[motivo] += 1
            continue
        membros[("mineradores_pa", ano)].append(m)
        if codigo in MUNICIPIOS:
            membros[("demais_ri", ano)].append(m)
    saida: list[Observacao] = []
    relatorio: dict[str, dict[str, object]] = {g: {} for g in GRUPOS}
    for (grupo, ano), lista in sorted(membros.items()):
        com_populacao = [m for m in lista if m.populacao]
        relatorio[grupo][str(ano)] = {
            "municipios": len(lista),
            "com_populacao": len(com_populacao),
            "lista": [m.municipio_id for m in lista],
            "sem_populacao": [m.municipio_id for m in lista if not m.populacao],
        }
        receita = "receita_cfem_declarada"
        saida.append(
            _media(receita, grupo, ano, [m.identificacao.receita_cfem for m in lista], "BRL nominal", lote)
        )
        if com_populacao:
            razoes = [m.identificacao.receita_cfem / (m.populacao or 1) for m in com_populacao]
            saida.append(_media(receita + POR_HABITANTE, grupo, ano, razoes, UNIDADE_POR_HABITANTE, lote))
        chaves = sorted({c for m in lista for c in m.categorias})
        for estagio, categoria in chaves:
            nome = next(
                m.categorias[(estagio, categoria)][0] for m in lista if (estagio, categoria) in m.categorias
            )
            for parte in ("cfem", "nao_cfem"):
                indicador = f"despesa_{parte}_{estagio}"
                valores = []
                for m in lista:
                    _, total, cfem = m.categorias.get((estagio, categoria), (nome, ZERO, ZERO))
                    valores.append(cfem if parte == "cfem" else total - cfem)
                saida.append(_media(indicador, grupo, ano, valores, "BRL nominal", lote, categoria, nome))
                if com_populacao:
                    razoes = [
                        v / (m.populacao or 1) for v, m in zip(valores, lista, strict=True) if m.populacao
                    ]
                    saida.append(
                        _media(
                            indicador + POR_HABITANTE,
                            grupo,
                            ano,
                            razoes,
                            UNIDADE_POR_HABITANTE,
                            lote,
                            categoria,
                            nome,
                        )
                    )
    resumo: dict[str, object] = {
        "municipios_da_uf": len({c for c, _ in lote.comparacao}),
        "grupos": relatorio,
        "fora_das_medias": dict(sorted(motivos.items())),
        "regra": (
            "média simples entre municípios, zero para quem não tem a categoria; por habitante, média das razões "
            "com a população do cadastro do SICONFI; sem Parauapebas e Canaã (RN-CFE-24, 28/11/2026)"
        ),
    }
    return saida, resumo


def conferir_cfem(lote: LoteDespesa) -> tuple[list[Observacao], dict[str, object]]:
    """RN-CFE-24 (revisão de 28/11/2026): o que sai da CFEM declarada e a parte dela no relatório."""
    por_chave: dict[tuple[str, int], list[Observacao]] = defaultdict(list)
    for o in lote.cfem:
        assert o.municipio_id is not None
        por_chave[(o.municipio_id, o.ano)].append(o)
    aprovadas: list[Observacao] = []
    conferidos: list[str] = []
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
        }
        diferencas = _diferencas_cfem(lote, ident)
        if isinstance(diferencas, str) or diferencas:
            fora.append(
                {"chave": rotulo, "motivo": diferencas}
                if isinstance(diferencas, str)
                else {
                    "chave": rotulo,
                    "motivo": f"diverge da DCA em {len(diferencas)} valor(es) além da tolerância",
                    "diferencas": diferencas,
                }
            )
            continue
        observacoes = por_chave.get(chave, [])
        publicadas = [o for o in observacoes if o.indicador == "receita_cfem_declarada"]
        if ident.situacao in SITUACOES_PUBLICADAS:
            publicadas = observacoes
            conferidos.append(rotulo)
        else:
            so_receita.append(rotulo)
            fora.append(
                {
                    "chave": rotulo,
                    "motivo": f"despesa com fonte CFEM não publicada: situação {ident.situacao}",
                }
            )
        aprovadas.extend(o.model_copy(update={"estado_validacao": "validado"}) for o in publicadas)
        dados = lote.comparacao.get(chave)
        if dados is not None and dados.populacao:
            aprovadas.extend(_por_habitante(o, dados.populacao) for o in publicadas)
    medias, relatorio_comparacao = medias_dos_grupos(lote)
    aprovadas.extend(medias)
    situacoes: dict[str, int] = defaultdict(int)
    for ident in lote.identificacao_cfem.values():
        situacoes[ident.situacao] += 1
    relatorio: dict[str, object] = {
        "municipio_anos": len(lote.identificacao_cfem),
        "situacoes": dict(sorted(situacoes.items())),
        "conferidos": conferidos,
        "so_receita": so_receita,
        "fora_da_publicacao": fora,
        "identificacao": identificacao,
        "comparacao": relatorio_comparacao,
        "alertas_natureza": {
            f"{c}:{a}": list(alertas) for (c, a), alertas in sorted(lote.alertas_natureza.items())
        },
        "tolerancia": "até R$ 1 ou 0,5% do valor da DCA, o maior dos dois (RN-CFE-24, revisão de 28/11/2026)",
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


def validar(lote: LoteDespesa, anterior: dict[str, object] | None = None) -> Resultado:
    """RN-FNT-04, RN-VPU-07/12: só sai o município-exercício-estágio que coincide com a referência."""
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
    fora: list[dict[str, object]] = []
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
        if estagio == "paga":
            msc = lote.msc.get((codigo, ano))
            if not msc:
                fora.append({"chave": rotulo, "motivo": "sem MSC de dezembro na API (sem referência)"})
                continue
            referencia, problemas = referencia_msc(msc, grupo), list[str]()
            nome_referencia = "MSC de dezembro"
        else:
            linhas = rreo.get(chave)
            if not linhas:
                fora.append(
                    {"chave": rotulo, "motivo": "sem RREO Anexo 2 do 6º bimestre na API (sem referência)"}
                )
                continue
            referencia, problemas = mapear_rreo(linhas, grupo)
            nome_referencia = "RREO Anexo 2"
        diferencas = problemas + comparar(grupo, referencia)
        if diferencas:
            fora.append(
                {
                    "chave": rotulo,
                    "motivo": f"diverge do {nome_referencia} em {len(diferencas)} linha(s)",
                    "diferencas": diferencas[:20],
                }
            )
            continue
        conferidos.append(rotulo)
        aprovadas.extend(o.model_copy(update={"estado_validacao": "validado"}) for o in observacoes)
    aprovadas_cfem, relatorio_cfem = conferir_cfem(lote)
    aprovadas.extend(aprovadas_cfem)
    presentes = {(o.municipio_id, o.ano) for o in lote.observacoes}
    anos_com_dado = sorted({ano for _, ano in presentes})
    resumo: dict[str, dict[str, int]] = {}
    for estagio in ESTAGIOS:
        resumo[estagio] = {
            "com_dca": sum(1 for k in grupos if k[2] == estagio),
            "conferidos": sum(1 for c in conferidos if c.endswith(":" + estagio)),
            "sem_referencia": sum(
                1 for f in fora if str(f["chave"]).endswith(":" + estagio) and "sem " in str(f["motivo"])
            ),
            "divergentes": sum(
                1 for f in fora if str(f["chave"]).endswith(":" + estagio) and "diverge" in str(f["motivo"])
            ),
        }
    valores = [Decimal(str(o.valor)) for o in aprovadas if o.valor is not None]
    relatorio: dict[str, object] = {
        "situacao": "reprovado" if erros or not aprovadas else "aprovado",
        "indicadores": sorted({o.indicador for o in (*lote.observacoes, *lote.cfem, *aprovadas)}),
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
        "conferencia": resumo,
        "conferidos": conferidos,
        "fora_da_publicacao": fora,
        "cfem": relatorio_cfem,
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
