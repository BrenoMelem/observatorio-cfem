"""Posição dos 12 municípios da RI no ranking da CFEM arrecadada do Pará e do Brasil, por ano (RN-ENT-01).

- `cfem_arrecadada_posicao`: uma linha por município, ano e ranking (`categoria` `para` ou `brasil`), com a posição em
  `valor`. Empate tem a mesma posição, e a seguinte é pulada (1, 1, 3), como no ranking da rota de agregação.
- `cfem_arrecadada_municipios_no_ranking`: quantos municípios têm registro no ano, no nível `estado` ou `pais`. É o
  mesmo número do denominador `com_registro` das médias (RN-CFE-27).

Só os 12 são publicados. Município sem registro no ano não tem posição (RN-MOD-10). No ano em aberto entram só os meses
fechados (RN-CFE-06), e a posição sai provisória.

Conferência (RN-VPU-07): a do Pará é refeita com a tabela da ANM por município, que traz todos os do estado, e só sai
se a posição e o tamanho do ranking coincidirem; o ano sem a tabela não sai, salvo o aberto, sem referência. A do Brasil
só sai no ano em que o total nacional confere com a ANM (RN-CFE-12), mas nenhuma tabela capturada traz os municípios de
todo o país: a ordem deles fica com `conferencia` = `sem referência`.
"""

from collections.abc import Mapping
from dataclasses import replace

from observatorio.modelo.lote import Lote, PosicaoNoRanking, Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.territorios import MUNICIPIOS
from observatorio.validacao.cfem_estimada import BASE, TERRITORIOS
from observatorio.validacao.cfem_medias import AnoPublicavel, anos_publicaveis

INDICADOR = "cfem_arrecadada_posicao"
INDICADOR_TAMANHO = "cfem_arrecadada_municipios_no_ranking"
INDICADORES = (INDICADOR, INDICADOR_TAMANHO)
RANKINGS = {"15": ("para", "Entre os municípios do Pará"), "1": ("brasil", "Entre os municípios do Brasil")}
"""Território → a categoria do ranking e o nome dela."""
VERSAO = "1.0.0"

RankingOficial = Mapping[int, tuple[Mapping[str, int], int]]
"""Ano → a posição de cada município da RI na tabela da ANM do Pará e quantos municípios ela traz com valor."""


def _observacao(
    lote: Lote, item: PosicaoNoRanking, base: AnoPublicavel, conferencia: str, **campos: object
) -> Observacao:
    return Observacao.model_validate(
        {
            "municipio_id": None,
            "municipio_nome": None,
            "ano": item.ano,
            "mes": None,
            "mes_referencia": item.mes if base.aberto else None,
            "natureza_valor": "informado",
            "estado_validacao": "provisório" if base.aberto else "validado",
            "fonte": f"Ranking calculado pelo observatório a partir de {BASE}",
            "edicao_fonte": lote.sha256,
            "atualizado_em": lote.coletado_em,
            "versao_tratamento": VERSAO,
            "conferencia": conferencia,
            "aviso": f"Ano em aberto: ranking da soma de janeiro ao mês {item.mes}." if base.aberto else None,
        }
        | campos
    )


def _conferir(itens: list[PosicaoNoRanking], oficial: tuple[Mapping[str, int], int] | None) -> str | None:
    """RN-VPU-07: o que não coincide com a tabela da ANM do Pará, ou nada."""
    if oficial is None:
        return "sem a tabela da ANM do Pará capturada para o ano"
    posicoes, tamanho = oficial
    if itens[0].municipios != tamanho:
        return f"{itens[0].municipios} municípios no arquivo e {tamanho} na tabela da ANM"
    if fora := [MUNICIPIOS[i.municipio_id] for i in itens if posicoes.get(i.municipio_id) != i.posicao]:
        return f"posição diferente da tabela da ANM: {', '.join(fora)}"
    return None


def acrescentar(resultado: Resultado, lote: Lote, oficial_para: RankingOficial) -> Resultado:
    """RN-ENT-01, RN-CFE-06, RN-VPU-07: junta as posições ao resultado que já tem as médias e as relata."""
    if not resultado.aprovado:
        return resultado
    observacoes: list[Observacao] = []
    anos: list[dict[str, object]] = []
    fora: list[str] = []
    for (territorio, ano), base in sorted(anos_publicaveis(resultado.relatorio).items()):
        itens = [
            p for p in lote.posicoes if (p.territorio_id, p.ano, p.mes) == (territorio, ano, base.ultimo_mes)
        ]
        if territorio not in RANKINGS or not itens:
            continue
        categoria, nome = RANKINGS[territorio]
        nivel, nome_territorio = TERRITORIOS[territorio]
        conferencia = "sem referência"
        if territorio == "15" and not base.aberto:
            if erro := _conferir(itens, oficial_para.get(ano)):
                fora.append(f"{nome_territorio} {ano}: {erro} (modo trava, RN-VPU-07)")
                continue
            conferencia = "conferido"
        observacoes.append(
            _observacao(
                lote,
                itens[0],
                base,
                conferencia,
                indicador=INDICADOR_TAMANHO,
                nivel_territorial=nivel,
                territorio_id=territorio,
                territorio_nome=nome_territorio,
                valor=itens[0].municipios,
                unidade="municípios",
            )
        )
        observacoes.extend(
            _observacao(
                lote,
                item,
                base,
                conferencia,
                indicador=INDICADOR,
                nivel_territorial="município",
                municipio_id=item.municipio_id,
                municipio_nome=MUNICIPIOS[item.municipio_id],
                valor=item.posicao,
                unidade="posição",
                categoria=categoria,
                categoria_nome=nome,
            )
            for item in itens
        )
        anos.append(
            {
                "ano": ano,
                "territorio_id": territorio,
                "ultimo_mes": base.ultimo_mes,
                "municipios": itens[0].municipios,
                "conferencia": conferencia,
            }
        )
    relatorio: dict[str, object] = {
        "observacoes": len(observacoes),
        "anos": anos,
        "fora_da_publicacao": fora,
    }
    return replace(
        resultado,
        observacoes=resultado.observacoes + tuple(observacoes),
        relatorio={**resultado.relatorio, "cfem_posicao": relatorio},
    )
