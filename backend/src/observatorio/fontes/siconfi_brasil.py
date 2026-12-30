"""Municípios de fora do Pará para as médias do Brasil, coletados em partes (RN-CFE-24, 30/11 e 05/12/2026).

Leva ao produto o passo 2 do notebook `scripts/financas/cfem_siconfi_municipios.ipynb`: a média dos mineradores
do Brasil (e a de produtores e não produtores) precisa da MSC de milhares de municípios, o que não cabe numa
execução. A coleta é um **ciclo** por mês, guardado numa pasta de estado que passa de uma execução à outra
(Release `cache-siconfi-brasil-*`), em duas etapas:

1. **triagem**: a DCA, Anexos I-C, I-D e I-E, de cada município do país, nos anos encerrados desde 2013. Guarda, das
   médias `_br`, as linhas que citam recursos minerais (o dicionário de naturezas e a receita de CFEM da DCA), a
   população e o par investimento pago e despesa paga total (RN-ENT-12, 06/12/2026); e, das linhas do Brasil
   (decisão de 28/12/2026), as receitas da composição, o investimento e a despesa por função nos três estágios;
2. **msc**: para quem declarou CFEM na DCA em algum ano (ou cuja triagem falhou, por precaução, como o notebook),
   a MSC de cada ano desde 2019 (com o recuo de mês e o mês corrente de Parauapebas), e guarda o município já
   reduzido ao que as médias usam (`MunicipioComparacao`).

As médias `_br` continuam como antes de 28/12/2026: só os anos desde 2019 escolhem os candidatos, e os municípios do
Pará, que a coleta do SICONFI já traz (`siconfi.coletar`), ficam de fora de `carregar` e `carregar_investimento`. Eles
estão no ciclo porque as linhas do Brasil precisam do país inteiro (`financas_brasil`).

O ciclo só fica `completo` quando todos os municípios passaram pelas duas etapas; só um ciclo completo entra nas
médias (decisão do mantenedor de 05/12/2026). As respostas da API não são guardadas inteiras, por tamanho: cada
município registra a URL e o SHA-256 de cada resposta usada (RN-FON-13). Dinheiro em `Decimal` (RN-CFE-11).
"""

import hashlib
import json
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from observatorio.fontes import siconfi, siconfi_cfem, siconfi_receitas
from observatorio.modelo.lote import IdentificacaoCfem, MunicipioComparacao, ReceitaDca

UF_EXCLUIDA = "PA"  # o Pará já vem da coleta mensal do SICONFI
ESTADO = "progresso.json"
TRIAGEM = "triagem"
MUNICIPIOS = "municipios"
ETAPAS = ("triagem", "msc", "completo")
MINIMO_TENTATIVAS = 2  # só a triagem pode avançar após duas falhas; a MSC exige resultado
TRABALHADORES = 4  # consultas em paralelo, como o notebook (MAX_WORKERS = 4)
RITMO = 4.0  # consultas por segundo, no máximo (o 429 ainda é tratado por `buscar_http`)
PRIMEIRO_ANO = 2013  # as linhas do Brasil começam em 2013 (decisão do mantenedor de 28/12/2026)
# 2: a triagem guarda o investimento (06/12/2026). 3: desde 2013, com o Pará, as receitas e a despesa por função
# (28/12/2026). Um ciclo de versão anterior recomeça, em outra Release (`etiqueta`).
VERSAO_CICLO = 3
VERSAO_COM_FINANCAS = 3
PREFIXO_ETIQUETA = "cache-siconfi-brasil-"


def etiqueta(agora: datetime | None = None) -> str:
    """A Release do ciclo do mês, com a versão: um ciclo novo nunca sobrescreve o completo de versão anterior.

    Enquanto o novo não completa, a publicação continua a usar o último completo (RN-VPU-03).
    """
    return f"{PREFIXO_ETIQUETA}{(agora or datetime.now(UTC)):%Y-%m}-v{VERSAO_CICLO}"


class Leitor:
    """Consulta a API de várias threads com um ritmo máximo e registra o SHA-256 de cada página lida."""

    def __init__(self, buscar: siconfi.Buscar, ritmo: float = RITMO) -> None:
        self.buscar = buscar
        self.intervalo = 1 / ritmo if ritmo > 0 else 0.0
        self._trava = threading.Lock()
        self._proxima = 0.0
        self.respostas = 0
        self._local = threading.local()

    def _buscar(self, url: str) -> bytes:
        with self._trava:
            agora = time.monotonic()
            espera = self._proxima - agora
            self._proxima = max(agora, self._proxima) + self.intervalo
            self.respostas += 1
        if espera > 0:
            time.sleep(espera)
        return self.buscar(url)

    def _guardar(self, rota: str, url: str, corpo: bytes) -> None:
        registro: list[list[str]] | None = getattr(self._local, "registro", None)
        if registro is not None:
            registro.append([url, hashlib.sha256(corpo).hexdigest()])

    def registrar(self) -> list[list[str]]:
        """Começa o registro de proveniência da thread atual e o devolve (RN-FON-13)."""
        self._local.registro = []
        registro: list[list[str]] = self._local.registro
        return registro

    def consultar(self, rota: str, parametros: dict[str, object]) -> list[dict[str, Any]]:
        return siconfi.ler_paginas(self._buscar, rota, parametros, self._guardar)

    def sondar(self, rota: str, parametros: dict[str, object]) -> bool:
        return siconfi.sondar_pagina(self._buscar, rota, parametros, self._guardar)


@dataclass
class Progresso:
    """O estado de um ciclo da coleta do Brasil (`progresso.json`)."""

    ciclo: str
    iniciado_em: str
    ano_corrente: int
    mes_corrente: int | None
    anos: list[int]
    entes: dict[str, list[str]]  # código → [nome, UF]; até a versão 2, só fora do Pará
    cadastro: dict[str, int]  # população do cadastro de entes (RN-IND-12, último substituto)
    etapa: str = "triagem"
    candidatos: list[str] = field(default_factory=list)
    falhas: dict[str, str] = field(default_factory=dict)
    tentativas: dict[str, int] = field(default_factory=dict)  # execuções em que o município falhou
    falhas_triagem: list[str] = field(default_factory=list)  # entraram como candidatos por precaução
    dicionario: dict[str, object] = field(default_factory=dict)
    respostas: int = 0
    execucoes: int = 0
    atualizado_em: str = ""
    versao: int = 1  # ciclos gravados antes do campo são da versão 1

    @property
    def anos_triagem(self) -> list[int]:
        """Anos encerrados desde 2013: os que já têm DCA."""
        return list(range(PRIMEIRO_ANO, self.ano_corrente))

    def do_para(self, codigo: str) -> bool:
        """Município que as médias `_br` recebem da coleta do SICONFI, e não daqui."""
        return self.entes[codigo][1] == UF_EXCLUIDA

    def resumo(self, pasta: Path) -> dict[str, object]:
        triados = len(list((pasta / TRIAGEM).glob("*.json")))
        feitos = len(list((pasta / MUNICIPIOS).glob("*.json")))
        return {
            "ciclo": self.ciclo,
            "etapa": self.etapa,
            "completo": self.etapa == "completo",
            "municipios": len(self.entes),
            "triados": triados,
            "candidatos": len(self.candidatos),
            "com_msc": feitos,
            "falhas": len(self.falhas),
            "falhas_detalhe": dict(sorted(self.falhas.items())[:20]),
            "falhas_triagem": len(self.falhas_triagem),
            "respostas": self.respostas,
            "execucoes": self.execucoes,
            "ano_corrente": self.ano_corrente,
            "mes_corrente": self.mes_corrente,
        }


def ler_progresso(pasta: Path) -> Progresso | None:
    caminho = pasta / ESTADO
    if not caminho.exists():
        return None
    return Progresso(**json.loads(caminho.read_text(encoding="utf-8")))


def _gravar_json(caminho: Path, dados: object) -> None:
    """Grava por troca de nome: uma execução interrompida não deixa arquivo pela metade."""
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    temporario.replace(caminho)


def gravar_progresso(pasta: Path, progresso: Progresso) -> None:
    progresso.atualizado_em = datetime.now(UTC).isoformat()
    _gravar_json(pasta / ESTADO, progresso.__dict__)


def iniciar(pasta: Path, leitor: Leitor, agora: datetime) -> Progresso:
    """Novo ciclo: cadastro dos municípios do país e o último mês da MSC do ano corrente."""
    for subpasta in (TRIAGEM, MUNICIPIOS):
        (pasta / subpasta).mkdir(parents=True, exist_ok=True)
        for antigo in (pasta / subpasta).glob("*.json"):
            antigo.unlink()
    entes: dict[str, list[str]] = {}
    cadastro: dict[str, int] = {}
    for item in leitor.consultar("entes", {}):
        if item["esfera"] != "M":
            continue
        codigo = str(item["cod_ibge"])
        entes[codigo] = [str(item["ente"]), str(item["uf"])]
        if isinstance(item.get("populacao"), int) and item["populacao"] > 0:
            cadastro[codigo] = int(item["populacao"])
    ano = agora.year
    return Progresso(
        ciclo=agora.strftime("%Y-%m"),
        iniciado_em=agora.isoformat(),
        ano_corrente=ano,
        mes_corrente=siconfi.ultimo_mes_msc(leitor, ano),
        anos=list(range(siconfi_cfem.PRIMEIRO_ANO_MSC, ano + 1)),
        entes=entes,
        cadastro=cadastro,
        versao=VERSAO_CICLO,
    )


def _linhas_cfem(itens: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Só as linhas da DCA, Anexo I-C, que citam recursos minerais: bastam para o dicionário e a receita."""
    campos = ("coluna", "cod_conta", "conta", "valor")
    return [
        {c: item.get(c) for c in campos}
        for item in itens
        if siconfi_cfem.DESCRICAO_CFEM.search(str(item.get("conta", "")))
    ]


def triar(leitor: Leitor, progresso: Progresso, codigo: str) -> dict[str, object]:
    """A DCA, Anexos I-C, I-D e I-E, de um município em cada ano encerrado (RN-CFE-24, triagem do notebook).

    `linhas`, `populacao` e `investimento` servem às médias `_br`; `linhas` só existe no ano em que a DCA I-C veio, para
    não fingir uma DCA sem CFEM. `financas` serve às linhas do Brasil.
    """
    registro = leitor.registrar()
    anos: dict[str, object] = {}
    for ano in progresso.anos_triagem:
        ic, id_, ie = (
            leitor.consultar(
                "dca",
                {"an_exercicio": ano, "id_ente": codigo, "no_anexo": siconfi_receitas.anexo_dca(anexo, ano)},
            )
            for anexo in ("I-C", "I-D", "I-E")
        )
        entrada: dict[str, object] = {}
        if ic:
            entrada = {"linhas": _linhas_cfem(ic), "populacao": siconfi_cfem.populacao_dca(ic)}
        if (par := siconfi_receitas.investimento_e_despesa(id_)) is not None:
            entrada["investimento"] = [str(par[0]), str(par[1])]
        if ic or id_ or ie:
            entrada["financas"] = _financas(ic, id_, ie, ano, codigo)
            anos[str(ano)] = entrada
    return {"anos": anos, "respostas": registro}


def _financas(
    ic: list[dict[str, Any]], id_: list[dict[str, Any]], ie: list[dict[str, Any]], ano: int, codigo: str
) -> dict[str, object]:
    """RN-ENT-12, RN-IND-14, RN-FNT-04: as receitas, o investimento e a despesa por função, com as contas da RI.

    Um valor ilegível tira só o município e ano das linhas do Brasil, com o motivo em `erro` (RN-VPU-04): não pode
    derrubar a triagem, que também alimenta as médias `_br`.
    """
    try:
        valores = siconfi_receitas.extrair_dca(ic, id_, ano).valores
        totais, funcoes, populacao = siconfi_cfem.totais_dca(ie, f"{codigo}/{ano}")
    except ValueError as erro:
        return {"erro": str(erro)[:300]}
    return {
        "receitas": {i: str(v) for i, v in valores.items()},
        "despesa": {
            "total": {e: str(v) for e, v in totais.items()},
            "funcoes": [[e, f, str(v)] for (e, f), v in funcoes.items()],
        },
        "populacao_ie": populacao,
    }


def _ler_triagem(pasta: Path, codigo: str) -> dict[str, Any]:
    """A triagem de um município; vazia se ela falhou e ele entrou na MSC por precaução."""
    caminho = pasta / TRIAGEM / f"{codigo}.json"
    if not caminho.exists():
        return {}
    dados: dict[str, Any] = json.loads(caminho.read_text(encoding="utf-8"))
    return dados


def ler_triagem(pasta: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    """Um município por vez: a triagem do país inteiro não cabe com folga na memória."""
    for caminho in sorted((pasta / TRIAGEM).glob("*.json")):
        yield caminho.stem, _ler_triagem(pasta, caminho.stem)


def fechar_triagem(pasta: Path, progresso: Progresso) -> None:
    """Dicionário de naturezas pela descrição e lista de candidatos (CFEM na DCA em algum ano, ou falha).

    Só olha os anos da MSC, desde 2019. O dicionário sai dos municípios de fora do Pará, como antes de 28/12/2026.
    """
    todas = {
        (codigo, int(ano)): dados["linhas"]
        for codigo, t in ler_triagem(pasta)
        for ano, dados in t["anos"].items()
        if "linhas" in dados and int(ano) >= siconfi_cfem.PRIMEIRO_ANO_MSC
    }
    dca_ic = {chave: linhas for chave, linhas in todas.items() if not progresso.do_para(chave[0])}
    dicionario = siconfi_cfem.montar_dicionario(dca_ic)
    candidatos = {
        codigo
        for (codigo, ano), linhas in todas.items()
        if (receita := siconfi_cfem.receita_dca(linhas, f"{codigo}/{ano}")) is not None and receita.valor > 0
    }
    progresso.falhas_triagem = sorted(progresso.falhas)
    progresso.candidatos = sorted(candidatos | set(progresso.falhas))
    progresso.falhas, progresso.tentativas = {}, {}
    progresso.dicionario = {
        "por_ano": {str(a): list(p) for a, p in dicionario.por_ano.items()},
        "todos": list(dicionario.todos),
    }
    progresso.etapa = "msc"


def dicionario(progresso: Progresso) -> siconfi_cfem.DicionarioCfem:
    dados = progresso.dicionario
    por_ano = dados.get("por_ano")
    todos = dados.get("todos")
    if not isinstance(por_ano, dict) or not isinstance(todos, list):
        return siconfi_cfem.DicionarioCfem.referencia()
    return siconfi_cfem.DicionarioCfem({int(a): tuple(p) for a, p in por_ano.items()}, tuple(todos))


def processar(
    leitor: Leitor, progresso: Progresso, codigo: str, triagem: dict[str, Any]
) -> dict[str, object]:
    """MSC (com recuo de mês) de um candidato, reduzida ao que as médias usam, com a DCA da triagem.

    A DCA, Anexo I-E, já veio na triagem; só é pedida aqui se a triagem do município falhou ou não a leu.
    """
    registro = leitor.registrar()
    msc: dict[int, siconfi_cfem.MscReduzida] = {}
    dca_ie: dict[int, list[dict[str, Any]]] = {}
    anos_dca = {a: d for a, d in triagem.get("anos", {}).items() if int(a) >= siconfi_cfem.PRIMEIRO_ANO_MSC}
    lidas = {
        int(a): d["financas"] for a, d in anos_dca.items() if "erro" not in d.get("financas", {"erro": ""})
    }
    for ano in progresso.anos:
        mes = progresso.mes_corrente if ano == progresso.ano_corrente else 12
        if mes is not None and (tabela := siconfi.msc_com_recuo(leitor, codigo, ano, mes)) is not None:
            msc[ano] = tabela
            if ano < progresso.ano_corrente and ano not in lidas:
                dca_ie[ano] = leitor.consultar(
                    "dca", {"an_exercicio": ano, "id_ente": codigo, "no_anexo": "DCA-Anexo I-E"}
                )
    receitas = {
        int(ano): receita
        for ano, dados in anos_dca.items()
        if "linhas" in dados
        and (receita := siconfi_cfem.receita_dca(dados["linhas"], f"{codigo}/{ano}")) is not None
    }
    pop_dca = {(codigo, int(ano)): int(d["populacao"]) for ano, d in anos_dca.items() if d.get("populacao")}
    for ano, itens in dca_ie.items():
        if (codigo, ano) not in pop_dca and (habitantes := siconfi_cfem.populacao_dca(itens)) is not None:
            pop_dca[(codigo, ano)] = habitantes
    for ano, financas in lidas.items():
        if ano in msc and (codigo, ano) not in pop_dca and financas["populacao_ie"]:
            pop_dca[(codigo, ano)] = int(financas["populacao_ie"])
    cadastro = {codigo: progresso.cadastro[codigo]} if codigo in progresso.cadastro else {}
    populacao = {
        a: v for (_, a), v in siconfi.populacoes(pop_dca, cadastro, [(codigo, a) for a in msc]).items()
    }
    nome, uf = progresso.entes[codigo]
    comparacao = siconfi_cfem.comparacao(
        codigo, nome, msc, dca_ie, receitas, dicionario(progresso), populacao, uf
    )
    for ano in comparacao.keys() & lidas.keys():
        despesa = lidas[ano]["despesa"]
        comparacao[ano] = replace(
            comparacao[ano],
            totais_dca={e: Decimal(v) for e, v in despesa["total"].items()},
            funcoes_dca={(e, f): Decimal(v) for e, f, v in despesa["funcoes"]},
        )
    return {"anos": {str(a): para_json(m) for a, m in comparacao.items()}, "respostas": registro}


def avancar(
    pasta: Path,
    buscar: siconfi.Buscar = siconfi.buscar_http,
    prazo: float = 4 * 3600,
    agora: datetime | None = None,
    trabalhadores: int = TRABALHADORES,
    ritmo: float = RITMO,
) -> dict[str, object]:
    """Avança o ciclo até o prazo (em segundos) e grava o estado; recomeça o ciclo num mês novo.

    Um ciclo completo do mesmo mês não é refeito. O que não terminar no prazo fica para a próxima execução.
    """
    momento = agora or datetime.now(UTC)
    fim = time.monotonic() + prazo
    pasta.mkdir(parents=True, exist_ok=True)
    leitor = Leitor(buscar, ritmo)
    progresso = ler_progresso(pasta)
    if (
        progresso is not None
        and progresso.etapa == "completo"
        and progresso.ciclo == momento.strftime("%Y-%m")
        and progresso.versao == VERSAO_CICLO
    ):
        return {**progresso.resumo(pasta), "situacao": "sem_mudanca"}
    if progresso is None or progresso.ciclo != momento.strftime("%Y-%m") or progresso.versao != VERSAO_CICLO:
        progresso = iniciar(pasta, leitor, momento)
    progresso.execucoes += 1
    gravar_progresso(pasta, progresso)
    try:
        if progresso.etapa == "triagem":
            feitos = {c.stem for c in (pasta / TRIAGEM).glob("*.json")}
            pendentes = [c for c in sorted(progresso.entes) if c not in feitos]
            _em_paralelo(
                pendentes,
                lambda c: triar(leitor, progresso, c),
                pasta / TRIAGEM,
                progresso,
                fim,
                trabalhadores,
            )
            if _etapa_fechada(progresso, progresso.entes, pasta / TRIAGEM):
                fechar_triagem(pasta, progresso)
        if progresso.etapa == "msc":
            feitos = {c.stem for c in (pasta / MUNICIPIOS).glob("*.json")}
            pendentes = [c for c in progresso.candidatos if c not in feitos]
            _em_paralelo(
                pendentes,
                lambda c: processar(leitor, progresso, c, _ler_triagem(pasta, c)),
                pasta / MUNICIPIOS,
                progresso,
                fim,
                trabalhadores,
            )
            if all((pasta / MUNICIPIOS / f"{c}.json").exists() for c in progresso.candidatos):
                progresso.etapa = "completo"
    finally:
        progresso.respostas += leitor.respostas
        gravar_progresso(pasta, progresso)
    situacao = "completo" if progresso.etapa == "completo" else "em_andamento"
    return {**progresso.resumo(pasta), "situacao": situacao}


def _etapa_fechada(progresso: Progresso, codigos: Iterable[str], pasta: Path) -> bool:
    """Na triagem, duas falhas levam o município à MSC por precaução; a MSC exige resultado de todos."""
    return all(
        (pasta / f"{c}.json").exists() or progresso.tentativas.get(c, 0) >= MINIMO_TENTATIVAS for c in codigos
    )


def _em_paralelo(
    codigos: list[str],
    tarefa: Callable[[str], dict[str, object]],
    destino: Path,
    progresso: Progresso,
    fim: float,
    trabalhadores: int,
) -> None:
    """Roda a tarefa de cada município até o prazo; grava cada resultado assim que fica pronto.

    Erro num município (SICONFI fora do ar depois das tentativas, layout alterado) não para o ciclo: fica em
    `falhas`, com o motivo (RN-VPU-04), e é tentado de novo na próxima execução; na triagem, quem falha em duas
    execuções passa à MSC por precaução (`_etapa_fechada`). Uma falha na MSC impede concluir o ciclo.
    """
    trava = threading.Lock()
    destino.mkdir(parents=True, exist_ok=True)

    def rodar(codigo: str) -> None:
        if time.monotonic() >= fim:
            return
        try:
            resultado = tarefa(codigo)
        except (OSError, ValueError) as erro:
            with trava:
                progresso.falhas[codigo] = str(erro)[:300]
                progresso.tentativas[codigo] = progresso.tentativas.get(codigo, 0) + 1
            return
        _gravar_json(destino / f"{codigo}.json", resultado)
        with trava:
            progresso.falhas.pop(codigo, None)

    with ThreadPoolExecutor(max(1, trabalhadores)) as executor:
        list(executor.map(rodar, codigos))


# Serialização de `MunicipioComparacao` no estado do ciclo (JSON com Decimal em texto e chaves compostas).


def _d(valor: Decimal) -> str:
    return str(valor)


def para_json(m: MunicipioComparacao) -> dict[str, object]:
    i = m.identificacao
    return {
        "municipio_id": m.municipio_id,
        "nome": m.nome,
        "ano": m.ano,
        "uf": m.uf,
        "populacao": m.populacao,
        "identificacao": {
            "situacao": i.situacao,
            "fontes": list(i.fontes),
            "receita_cfem": _d(i.receita_cfem),
            "cobertura": None if i.cobertura is None else _d(i.cobertura),
            "despesa_liquidada_cfem": _d(i.despesa_liquidada_cfem),
            "totais_msc": {e: _d(v) for e, v in i.totais_msc.items()},
            "funcoes_msc": [[e, f, _d(v)] for (e, f), v in i.funcoes_msc.items()],
            "receita_total": _d(i.receita_total),
            "mes_referencia": i.mes_referencia,
            "receitas_por_fonte": {f: [_d(t), _d(c)] for f, (t, c) in i.receitas_por_fonte.items()},
        },
        "categorias": [[e, c, n, _d(t), _d(f)] for (e, c), (n, t, f) in m.categorias.items()],
        "totais_dca": {e: _d(v) for e, v in m.totais_dca.items()},
        "funcoes_dca": [[e, f, _d(v)] for (e, f), v in m.funcoes_dca.items()],
        "receita_dca": None
        if m.receita_dca is None
        else {"valor": _d(m.receita_dca.valor), "contas": list(m.receita_dca.contas)},
    }


def de_json(dados: dict[str, Any]) -> MunicipioComparacao:
    i = dados["identificacao"]
    identificacao = IdentificacaoCfem(
        municipio_id=dados["municipio_id"],
        ano=int(dados["ano"]),
        situacao=i["situacao"],
        fontes=tuple(i["fontes"]),
        receita_cfem=Decimal(i["receita_cfem"]),
        cobertura=None if i["cobertura"] is None else Decimal(i["cobertura"]),
        despesa_liquidada_cfem=Decimal(i["despesa_liquidada_cfem"]),
        totais_msc={e: Decimal(v) for e, v in i["totais_msc"].items()},
        funcoes_msc={(e, f): Decimal(v) for e, f, v in i["funcoes_msc"]},
        receita_total=Decimal(i["receita_total"]),
        mes_referencia=int(i["mes_referencia"]),
        receitas_por_fonte={f: (Decimal(t), Decimal(c)) for f, (t, c) in i["receitas_por_fonte"].items()},
    )
    receita = dados["receita_dca"]
    return MunicipioComparacao(
        municipio_id=dados["municipio_id"],
        nome=dados["nome"],
        ano=int(dados["ano"]),
        populacao=dados["populacao"],
        identificacao=identificacao,
        categorias={(e, c): (n, Decimal(t), Decimal(f)) for e, c, n, t, f in dados["categorias"]},
        totais_dca={e: Decimal(v) for e, v in dados["totais_dca"].items()},
        funcoes_dca={(e, f): Decimal(v) for e, f, v in dados["funcoes_dca"]},
        receita_dca=None
        if receita is None
        else ReceitaDca(Decimal(receita["valor"]), tuple(receita["contas"])),
        uf=dados["uf"],
    )


def carregar(pasta: Path) -> tuple[dict[tuple[str, int], MunicipioComparacao], dict[str, object]]:
    """Os municípios de fora do Pará de um ciclo completo, para as médias do Brasil, e o resumo do ciclo.

    Ciclo incompleto falha de forma explícita: só um ciclo completo entra nas médias (05/12/2026).
    """
    progresso = ler_progresso(pasta)
    if progresso is None or progresso.etapa != "completo":
        raise ValueError(
            "Ciclo da coleta do Brasil incompleto: as médias do Brasil não podem sair (RN-CFE-24)"
        )
    comparacao: dict[tuple[str, int], MunicipioComparacao] = {}
    resumo_sha = hashlib.sha256()
    for caminho in sorted((pasta / TRIAGEM).glob("*.json")):
        resumo_sha.update(caminho.read_bytes())
    for caminho in sorted((pasta / MUNICIPIOS).glob("*.json")):
        conteudo = caminho.read_bytes()
        resumo_sha.update(conteudo)
        if progresso.do_para(caminho.stem):
            continue
        for dados in json.loads(conteudo)["anos"].values():
            m = de_json(dados)
            comparacao[(m.municipio_id, m.ano)] = m
    return comparacao, {**progresso.resumo(pasta), "sha256": resumo_sha.hexdigest()}


def carregar_investimento(pasta: Path) -> dict[tuple[str, int], tuple[Decimal, Decimal]]:
    """Investimento pago e despesa paga total de cada município e ano de fora do Pará (RN-ENT-12, 06/12/2026).

    Vem da triagem de um ciclo completo; um ciclo de versão anterior, sem o Anexo I-D, dá um dicionário vazio
    (sem médias do Brasil do investimento). Ciclo incompleto falha como em `carregar`.
    """
    progresso = ler_progresso(pasta)
    if progresso is None or progresso.etapa != "completo":
        raise ValueError(
            "Ciclo da coleta do Brasil incompleto: as médias do Brasil não podem sair (RN-ENT-12)"
        )
    saida: dict[tuple[str, int], tuple[Decimal, Decimal]] = {}
    for codigo, dados in ler_triagem(pasta):
        if progresso.do_para(codigo):
            continue
        for ano, entrada in dados["anos"].items():
            if "investimento" in entrada and int(ano) >= siconfi_cfem.PRIMEIRO_ANO_MSC:
                investimento, despesa = entrada["investimento"]
                saida[(codigo, int(ano))] = (Decimal(investimento), Decimal(despesa))
    return saida
