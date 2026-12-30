"""CLI de coleta: fonte → validação → publicação (RN-VPU-01/03/06).

Uso: python -m observatorio.coleta cfem --arquivo CSV --referencias referencias.json
O arquivo pode ser o `.csv.gz` de uma Release `anm-*`; nesse caso, `--origem` registra a URL dele.
Sem referência independente, gera relatório de reprovação e preserva publicação. Com o lote aprovado, publica
também a estimativa pela lei (`cfem_estimada` e `cfem_estimada_regra_atual`, RN-CFE-25 e RN-CFE-26), derivada da
arrecadação aprovada, no mesmo pacote parcial.

Uso: python -m observatorio.coleta siconfi [--somente-se-mudou] [--distribuicao-anm distribuicao.csv.gz]
         [--cache-brasil pasta-do-ciclo]
     python -m observatorio.coleta siconfi-brasil --cache-brasil pasta-do-ciclo [--prazo segundos]
Baixa a despesa por função da DCA e as referências (RREO, MSC) da API do SICONFI e publica tudo o que a DCA
traz, com a marca da conferência (RN-FNT-04), as receitas e os impostos próprios (RN-ENT-12, RN-IND-14) e a CFEM
declarada pelo município (receita e despesa com e sem fonte CFEM, RN-CFE-24), conferida com a DCA. Com `--somente-se-mudou`, para antes da coleta se o extrato de entregas for igual
ao do relatório publicado (RN-TMP-02, exceção de 25/11/2026).

Uso: python -m observatorio.coleta pinksheet [--somente-se-mudou]
Baixa as planilhas mensal e anual do Pink Sheet (World Bank), confere os preços de ferro e cobre com a anual
e publica o que passa (RN-FNT-05). Com `--somente-se-mudou`, termina sem publicar se as duas planilhas têm o
mesmo SHA-256 do relatório publicado (RN-TMP-02).

Uso: python -m observatorio.coleta pib [--somente-se-mudou]
Baixa o PIB, os impostos e o VAB dos 12 municípios e o PIB do Pará e do Brasil do SIDRA (agregado 5938), e o PIB per
capita oficial e as três atividades de maior valor adicionado da base 2010–2023; calcula a participação da RI no PIB
(RN-IND-09). Confere as identidades contábeis do SIDRA (RN-FNT-02; exceção de RN-VPU-07 de 27/11/2026). Com
`--somente-se-mudou`, só publica se as datas de modificação do SIDRA, os hashes dos brutos ou a versão do tratamento
mudaram (RN-TMP-02).

Uso: python -m observatorio.coleta populacao [--referencias REF.json] [--somente-se-mudou]
Baixa a população estimada (SIDRA 6579) e os denominadores de 2022 e 2023 (Censo 2022 e relação enviada ao TCU) e
publica só os anos iguais à tabela oficial do IBGE (RN-FNT-01, RN-VPU-07), capturada por
`observatorio.referencias_populacao`.

Uso: python -m observatorio.coleta maiores-mineradores --distribuicao-anm distribuicao.csv.gz [--somente-se-mudou]
Baixa o PIB, a população, a despesa por função e o investimento dos dez municípios que mais recebem CFEM, sem
Parauapebas e Canaã dos Carajás, e publica só os valores por habitante do grupo (RN-TER-09, RN-MOD-18). A lista é a de
`data/maiores-mineradores.json`, conferida com a distribuição da ANM.

Uso: python -m observatorio.coleta financas-brasil --cache-brasil pasta-do-ciclo [--somente-se-mudou]
Calcula as linhas do Brasil no investimento, na despesa por função e na composição da receita (RN-ENT-12, RN-MOD-18),
com um ciclo completo da coleta do Brasil e a população de todos os municípios. Não consulta o SICONFI.

Uso: python -m observatorio.coleta cfem-autuacoes --arquivo autuacao.csv.gz [--origem URL] [--somente-se-mudou]
Lê as autuações da CFEM (RN-CFE-13), sem referência externa, e publica os eventos, a série anual e as médias.

Uso: python -m observatorio.coleta cfem-recebida --arquivo distribuicao.csv.gz --referencias REF.json
         --referencias-nacionais REF.json --evidencias PASTA [--origem URL] [--somente-se-mudou]
Lê o arquivo de distribuição da ANM (da Release `anm-*`) e publica a CFEM recebida (`cfem_recebida`, RN-CFE-10):
a categoria `produtor` só onde confere ao centavo com a página da ANM, e a `afetado` sem referência (RN-VPU-07).
Com `--somente-se-mudou`, termina sem publicar se o arquivo e as referências são os do pacote publicado.

Uso: python -m observatorio.coleta ipca [--somente-se-mudou]
Baixa o número-índice do IPCA (SIDRA 1737) e o confere com a variação mensal do Banco Central (SGS 433). É ele que
permite o valor real de cada indicador em reais (RN-MOD-28).

Uso: python -m observatorio.coleta montar --parcial PASTA [--parcial PASTA ...]
Junta os pacotes parciais aprovados de cada fonte no pacote publicado (RN-VPU-03), sem coletar nada.
"""

import argparse
import gzip
import hashlib
import json
import sys
from csv import Error as ErroCsv
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from observatorio import config
from observatorio.fontes import (
    anm_autuacao,
    cfem_recebida,
    financas_brasil,
    ipca,
    maiores_mineradores,
    pib_ibge,
    pink_sheet,
    populacao_ibge,
    siconfi,
    siconfi_brasil,
    siconfi_cfem,
    siconfi_receitas,
)
from observatorio.fontes.cfem_arrecadacao import baixar, converter, hash_arquivo, sha256_csv
from observatorio.fontes.referencia_anm import (
    extrair_distribuicao_nacional,
    extrair_estado,
    ler_captura,
    ranking_municipal,
    total_dos_mineradores,
)
from observatorio.modelo.financas_brasil import INDICADORES as INDICADORES_FINANCAS_BRASIL
from observatorio.modelo.lote import LoteDespesa, Resultado
from observatorio.modelo.maiores_mineradores import INDICADORES as INDICADORES_MINERADORES
from observatorio.modelo.maiores_mineradores import GrupoMineradores
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import DescricaoPacote
from observatorio.modelo.referencia_populacao import ReferenciaPopulacao, ReferenciaPopulacaoGrupo
from observatorio.modelo.valor_real import INDICADOR as IPCA
from observatorio.publicacao import financas_brasil as contas_brasil
from observatorio.publicacao import maiores_mineradores as contas_mineradores
from observatorio.publicacao import receitas_mineradores_para
from observatorio.publicacao.montagem import montar
from observatorio.publicacao.pacote import publicar
from observatorio.validacao import cfem_autuacoes, cfem_detalhe, cfem_estimada, cfem_medias, cfem_posicao
from observatorio.validacao import cfem_recebida as validacao_recebida
from observatorio.validacao import financas_brasil as validacao_brasil
from observatorio.validacao import ipca as validacao_ipca
from observatorio.validacao import maiores_mineradores as validacao_mineradores
from observatorio.validacao import pib_ibge as validacao_pib
from observatorio.validacao import pink_sheet as validacao_pink_sheet
from observatorio.validacao import populacao_ibge as validacao_populacao
from observatorio.validacao import siconfi as validacao_siconfi
from observatorio.validacao.cfem import Referencia, ReferenciaNacional, validar

LISTA_MINERADORES = Path("data/maiores-mineradores.json")
REFERENCIA_MINERADORES = Path("data/referencia-populacao-maiores-mineradores.json")

# Os indicadores que a fonte SICONFI publica: despesa por função, CFEM declarada e receitas da DCA.
INDICADORES_SICONFI = (
    frozenset(siconfi.INDICADORES.values())
    | siconfi_cfem.INDICADORES
    | frozenset(siconfi_receitas.INDICADORES)
    | {siconfi_receitas.INDICADOR_PERCENTUAL_INVESTIMENTO}
    | frozenset(validacao_siconfi.INDICADORES_ICMS)
    | {validacao_siconfi.INDICADOR_PERCENTUAL_IMPOSTOS, receitas_mineradores_para.INDICADOR}
)


def _hash_captura(pasta: Path, base: str) -> str | None:
    """SHA-256 da captura: do HTML original em `.html.gz` (corpo HTTP) ou do `.md` (extração antiga)."""
    comprimido = pasta / f"{base}.html.gz"
    if comprimido.is_file():
        try:
            return hashlib.sha256(gzip.decompress(comprimido.read_bytes())).hexdigest()
        except (OSError, EOFError) as erro:
            raise ValueError(f"Captura compactada ilegível: {comprimido.name}") from erro
    extracao = pasta / f"{base}.md"
    return hash_arquivo(extracao) if extracao.is_file() else None


def conferir_evidencias(
    referencias: list[Referencia],
    nacionais: list[ReferenciaNacional],
    pasta: Path,
    *,
    distribuicao: bool = False,
) -> None:
    """RN-VPU-07 e RN-CFE-12: confere a captura arquivada de cada referência antes de homologar.

    `distribuicao`: referências da CFEM recebida (decisão de 19/12/2026), em `anm-distribuicao-pa-AAAA` e numa
    única captura nacional, `anm-distribuicao-brasil`, com todos os anos.
    """
    esperados: dict[str, str] = {}
    municipal = "anm-distribuicao-pa-{}" if distribuicao else "anm-pa-{}"
    for base, sha256 in [(municipal.format(r.ano), r.sha256) for r in referencias] + [
        ("anm-distribuicao-brasil" if distribuicao else f"anm-brasil-{r.ano}", r.sha256) for r in nacionais
    ]:
        if base in esperados and esperados[base] != sha256:
            raise ValueError(f"SHA-256 conflitante para {base}")
        esperados[base] = sha256
    for base, esperado in esperados.items():
        if _hash_captura(pasta, base) != esperado:
            raise ValueError(f"Captura ausente ou SHA-256 divergente: {base}")


def referencias_estaduais(
    nacionais: list[ReferenciaNacional], pasta: Path, uf: str = "PA"
) -> list[cfem_estimada.ReferenciaEstadual]:
    """RN-CFE-26 (exceção de 20/12/2026), RN-VPU-07: a linha da UF na tabela da ANM por estado de cada ano.

    Lê a mesma captura `anm-brasil-AAAA` de onde veio o total nacional (o SHA-256 dela já foi conferido por
    `conferir_evidencias`), com a mesma data de consulta. Ano sem captura ou sem a linha da UF fica sem
    referência: a conferência do Pará é informativa.
    """
    saida: list[cfem_estimada.ReferenciaEstadual] = []
    for nacional in nacionais:
        captura = pasta / f"anm-brasil-{nacional.ano}.html.gz"
        if not captura.is_file():
            continue
        pagina = ler_captura(captura)
        if pagina.sha256 != nacional.sha256:
            raise ValueError(f"Captura com SHA-256 divergente: {captura.name}")
        try:
            valor = extrair_estado(pagina.html, nacional.ano, uf)
        except ValueError:
            # A referência do Pará é informativa; a conferência nacional já foi feita.
            continue
        if valor is None:
            continue
        saida.append(
            cfem_estimada.ReferenciaEstadual(
                uf=uf,
                ano=nacional.ano,
                valor=valor,
                documento=f"ANM Extra: Arrecadação CFEM por Ano/Estado, linha {uf}, {nacional.ano}",
                url=nacional.url,
                consultado_em=nacional.consultado_em,
                sha256=nacional.sha256,
            )
        )
    return saida


def rankings_do_para(referencias: list[Referencia], pasta: Path) -> cfem_posicao.RankingOficial:
    """RN-VPU-07: o ranking do Pará em cada tabela da ANM por município, a mesma captura das referências mensais."""
    saida: dict[int, tuple[dict[str, int], int]] = {}
    for ano, sha256 in sorted({(r.ano, r.sha256) for r in referencias}):
        captura = pasta / f"anm-pa-{ano}.html.gz"
        if not captura.is_file():
            continue
        pagina = ler_captura(captura)
        if pagina.sha256 != sha256:
            raise ValueError(f"Captura com SHA-256 divergente: {captura.name}")
        saida[ano] = ranking_municipal(pagina.html, ano)
    return saida


def referencias_dos_mineradores(
    referencias: list[Referencia], pasta: Path
) -> list[cfem_estimada.ReferenciaEstadual]:
    """RN-TER-09, RN-VPU-07: a soma dos 8 mineradores do Pará na tabela da ANM por município de cada ano.

    Lê a mesma captura das referências mensais, `anm-pa-AAAA`. Ano sem captura fica sem referência.
    """
    saida: list[cfem_estimada.ReferenciaEstadual] = []
    for ano, r in sorted({r.ano: r for r in referencias}.items()):
        captura = pasta / f"anm-pa-{ano}.html.gz"
        if not captura.is_file():
            continue
        pagina = ler_captura(captura)
        if pagina.sha256 != r.sha256:
            raise ValueError(f"Captura com SHA-256 divergente: {captura.name}")
        total = total_dos_mineradores(pagina.html, ano)
        if not total:
            continue
        saida.append(
            cfem_estimada.ReferenciaEstadual(
                uf="PA",
                ano=ano,
                valor=total,
                documento=f"ANM Extra: Arrecadação CFEM por Município, PA, {ano}, soma dos 8 mineradores do Pará",
                url=r.url,
                consultado_em=r.consultado_em,
                sha256=r.sha256,
            )
        )
    return saida


INDICADORES_CFEM = frozenset(
    {
        "cfem_arrecadada",
        cfem_detalhe.INDICADOR,
        *cfem_estimada.INDICADORES,
        *cfem_medias.INDICADORES,
        *cfem_posicao.INDICADORES,
    }
)
"""Os indicadores do pacote parcial da CFEM: a arrecadação e a estimativa pela lei derivada dela (RN-CFE-26)."""


def executar(
    arquivo: Path | None,
    referencias: Path | None,
    consumo: Path | None = None,
    referencias_nacionais: Path | None = None,
    evidencias: Path | None = None,
    origem: str | None = None,
    autuacao: Path | None = None,
) -> dict[str, object]:
    """RN-VPU-06: relatório e pendência local em toda execução, inclusive falha de layout.

    `autuacao`: o arquivo de autuações da ANM, só para o nome dos titulares da arrecadação detalhada (D4 de
    23/12/2026); omitido, os titulares saem só com o CNPJ.
    """
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    try:
        if origem is not None and arquivo is None:
            raise ValueError(
                "--origem descreve um --arquivo local; sem --arquivo a origem é a ANM (RN-FON-13)"
            )
        entrada = arquivo or baixar(configuracao.dados_dir / "bruto" / "cfem", configuracao.certificado_anm)
        pasta_bruta = configuracao.dados_dir / "bruto" / "cfem"
        lote = converter(entrada, pasta_bruta, origem) if origem else converter(entrada, pasta_bruta)
        refs = (
            []
            if referencias is None
            else [Referencia.model_validate(r) for r in json.loads(referencias.read_text(encoding="utf-8"))]
        )
        if refs and referencias_nacionais is None:
            raise ValueError(
                "Referências nacionais obrigatórias para lote com referências municipais (RN-CFE-12)"
            )
        refs_nacionais = (
            []
            if referencias_nacionais is None
            else [
                ReferenciaNacional.model_validate(r)
                for r in json.loads(referencias_nacionais.read_text(encoding="utf-8"))
            ]
        )
        if refs and evidencias is None:
            raise ValueError("Pasta de capturas obrigatória para referências municipais (RN-VPU-07)")
        if evidencias is not None:
            conferir_evidencias(refs, refs_nacionais, evidencias)
        anterior = None
        ponteiro = configuracao.publicado_dir / "pacote.json"
        if ponteiro.exists():
            pacote = DescricaoPacote.model_validate_json(ponteiro.read_bytes())
            caminho = configuracao.publicado_dir / "versoes" / pacote.versao / "qualidade-cfem.json"
            if caminho.exists():
                anterior = json.loads(caminho.read_bytes())
        resultado = validar(lote, refs, anterior, refs_nacionais)
        # RN-CFE-26: a estimativa pela lei sai da arrecadação aprovada, no mesmo pacote parcial.
        estaduais = referencias_estaduais(refs_nacionais, evidencias) if evidencias is not None else []
        resultado = cfem_estimada.acrescentar(resultado, lote, refs_nacionais, estaduais)
        mineradores = referencias_dos_mineradores(refs, evidencias) if evidencias is not None else []
        resultado = cfem_medias.acrescentar(resultado, lote, refs_nacionais, estaduais, mineradores)
        rankings = rankings_do_para(refs, evidencias) if evidencias is not None else {}
        resultado = cfem_posicao.acrescentar(resultado, lote, rankings)
        nomes: dict[str, str] = {}
        relatorio["sha256_autuacao"] = None
        if autuacao is not None:
            try:
                nomes = anm_autuacao.nomes_por_cnpj(autuacao)
                relatorio["sha256_autuacao"] = sha256_csv(autuacao)
            except (ErroCsv, OSError, ValueError) as erro:
                relatorio["aviso_titulares"] = f"Nomes indisponíveis; usados só os identificadores: {erro}"
        resultado = cfem_detalhe.acrescentar(resultado, lote, nomes)
        relatorio.update(resultado.relatorio)
        if resultado.aprovado:
            versao = publicar(
                replace(resultado, relatorio={**relatorio, **resultado.relatorio}),
                configuracao.publicado_dir,
                configuracao.manifesto,
                consumo,
                indicadores_da_fonte=INDICADORES_CFEM,
                podem_encolher=frozenset({cfem_detalhe.INDICADOR}),
            )
            relatorio["versao_pacote"] = versao
        else:
            relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except PermissionError as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[
                (
                    f"Sem permissão de escrita em {erro.filename}. A pasta pode pertencer a outro usuário, por "
                    "exemplo o root, se o Docker a criou ao montá-la; devolva-a ao seu usuário ou aponte "
                    "OBS_PUBLICADO_DIR e OBS_DATA_DIR para outra pasta (docs/guias/pipeline-cfem.md)."
                )
            ],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"cfem-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "linhas": relatorio.get("linhas_lidas"),
        "duplicatas": relatorio.get("duplicatas"),
        "cfem_estimada": _resumo_estimada(relatorio.get("cfem_estimada")),
        "cfem_detalhada": _resumo_detalhada(relatorio.get("cfem_detalhada")),
        "cfem_medias": _resumo_medias(relatorio.get("cfem_medias")),
        "cfem_posicao": _resumo_medias(relatorio.get("cfem_posicao")),
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def _resumo_medias(medias: object) -> dict[str, object] | None:
    """Contagens das médias e do ranking para a saída da linha de comando (RN-CFE-27)."""
    if not isinstance(medias, dict):
        return None
    return {c: medias[c] for c in ("observacoes", "provisorias", "fora_da_publicacao") if c in medias}


def _resumo_detalhada(detalhada: object) -> dict[str, object] | None:
    """Contagens da arrecadação por substância e titular para a saída da linha de comando."""
    if not isinstance(detalhada, dict):
        return None
    campos = ("observacoes", "municipios_mes_conferidos", "titulares", "cnpjs", "cnpjs_com_nome")
    fora = detalhada.get("fora_da_publicacao")
    return {c: detalhada.get(c) for c in campos} | {
        "fora_da_publicacao": len(fora) if isinstance(fora, list) else None
    }


def _resumo_estimada(estimada: object) -> dict[str, object] | None:
    """Contagens da estimativa pela lei para a saída da linha de comando (o detalhe fica no relatório)."""
    if not isinstance(estimada, dict):
        return None
    return {
        "observacoes": estimada.get("observacoes"),
        "provisorias": estimada.get("provisorias"),
        "conferencia_para": estimada.get("conferencia_para"),
        "fora_da_publicacao": len(v) if isinstance(v := estimada.get("fora_da_publicacao"), list) else None,
    }


def _ler_referencias(
    referencias: Path | None, referencias_nacionais: Path | None
) -> tuple[list[Referencia], list[ReferenciaNacional]]:
    """As referências municipais e nacionais em JSON (RN-VPU-07, RN-CFE-12); arquivo omitido é lista vazia."""
    refs = (
        []
        if referencias is None
        else [Referencia.model_validate(r) for r in json.loads(referencias.read_text(encoding="utf-8"))]
    )
    nacionais = (
        []
        if referencias_nacionais is None
        else [
            ReferenciaNacional.model_validate(r)
            for r in json.loads(referencias_nacionais.read_text(encoding="utf-8"))
        ]
    )
    return refs, nacionais


def _sha256_referencias(*arquivos: Path | None) -> str:
    """SHA-256 do conteúdo das referências usadas, para saber se mudaram desde o pacote publicado (RN-TMP-02)."""
    resumo = hashlib.sha256()
    for arquivo in arquivos:
        resumo.update(arquivo.read_bytes() if arquivo is not None else b"")
        resumo.update(b"\0")
    return resumo.hexdigest()


def executar_cfem_recebida(
    arquivo: Path,
    referencias: Path | None,
    referencias_nacionais: Path | None,
    evidencias: Path | None,
    origem: str | None = None,
    somente_se_mudou: bool = False,
) -> dict[str, object]:
    """RN-CFE-10 (exceção de 20/12/2026), RN-VPU-06: coleta, confere e publica a CFEM recebida.

    Fonte própria, separada da arrecadação, para que um arquivo de distribuição bloqueado não segure a publicação
    da arrecadação. Parte do pacote parcial anterior da própria fonte, cujo relatório alimenta a checagem "a série
    não encolheu" (RN-VPU-02, exceção 3). Com `somente_se_mudou`, termina em `sem_mudanca` se o SHA-256 do CSV e o
    das referências são os do relatório publicado (RN-TMP-02).
    """
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    try:
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-cfem-recebida.json")
        sha_referencias = _sha256_referencias(referencias, referencias_nacionais)
        if (
            somente_se_mudou
            and anterior is not None
            and anterior.get("sha256_bruto") == sha256_csv(arquivo)
            and anterior.get("sha256_referencias") == sha_referencias
            and anterior.get("versao_tratamento") == cfem_recebida.VERSAO_TRATAMENTO
        ):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Arquivo de distribuição e referências iguais aos do pacote publicado (RN-TMP-02)",
            )
        else:
            refs, refs_nacionais = _ler_referencias(referencias, referencias_nacionais)
            anos_abertos: frozenset[int] = frozenset()
            if refs and referencias_nacionais is None:
                raise ValueError(
                    "Referências nacionais obrigatórias para lote com referências municipais (RN-CFE-12)"
                )
            if refs and evidencias is None:
                raise ValueError("Pasta de capturas obrigatória para referências municipais (RN-VPU-07)")
            if evidencias is not None:
                conferir_evidencias(refs, refs_nacionais, evidencias, distribuicao=True)
                captura = evidencias / "anm-distribuicao-brasil.html.gz"
                if refs_nacionais and captura.is_file():
                    anos = extrair_distribuicao_nacional(ler_captura(captura).html)
                    anos_abertos = frozenset(a for a, referencia in anos.items() if referencia.aberto)
            pasta_bruta = configuracao.dados_dir / "bruto" / "cfem-recebida"
            lote = (
                cfem_recebida.converter(arquivo, pasta_bruta, origem)
                if origem
                else cfem_recebida.converter(arquivo, pasta_bruta)
            )
            resultado = validacao_recebida.validar(
                lote, refs, anterior, refs_nacionais, anos_abertos_anm=anos_abertos
            )
            relatorio.update(resultado.relatorio)
            relatorio["sha256_referencias"] = sha_referencias
            relatorio["versao_tratamento"] = cfem_recebida.VERSAO_TRATAMENTO
            if resultado.aprovado:
                resultado = replace(resultado, relatorio=relatorio)
                versao = publicar(
                    resultado,
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-cfem-recebida.json",
                    indicadores_da_fonte=frozenset({cfem_recebida.INDICADOR}),
                )
                relatorio["versao_pacote"] = versao
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (ErroCsv, OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"cfem-recebida-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    publicadas = relatorio.get("publicadas")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "linhas": relatorio.get("linhas_lidas"),
        "duplicatas": relatorio.get("duplicatas"),
        "publicadas": publicadas,
        "fora_por_motivo": relatorio.get("fora_por_motivo"),
        "aguardando_volume": len(v) if isinstance(v := relatorio.get("aguardando_volume"), list) else None,
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def executar_cfem_autuacoes(
    arquivo: Path, origem: str | None = None, somente_se_mudou: bool = False
) -> dict[str, object]:
    """RN-CFE-13, RN-VPU-06: lê, confere e publica as autuações da CFEM, fonte própria (D5 de 25/12/2026).

    Com `somente_se_mudou`, termina em `sem_mudanca` se o SHA-256 do CSV é o do relatório publicado (RN-TMP-02).
    """
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    try:
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-cfem-autuacoes.json")
        if somente_se_mudou and anterior is not None and anterior.get("sha256_bruto") == sha256_csv(arquivo):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Arquivo de autuações igual ao do pacote publicado (RN-TMP-02)",
            )
        else:
            lote = anm_autuacao.converter(arquivo, origem or anm_autuacao.URL)
            resultado = cfem_autuacoes.validar(lote)
            relatorio.update(resultado.relatorio)
            if resultado.aprovado:
                indicadores = frozenset(cfem_autuacoes.INDICADORES)
                relatorio["versao_pacote"] = publicar(
                    replace(resultado, relatorio=dict(relatorio)),
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-cfem-autuacoes.json",
                    indicadores_da_fonte=indicadores,
                    podem_encolher=indicadores,
                )
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"cfem-autuacoes-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    campos = ("situacao", "linhas_lidas", "autuacoes_na_ri", "valor_na_ri", "publicadas", "versao_pacote")
    return {c: relatorio.get(c) for c in campos} | {"relatorio": str(caminho_relatorio)}


def _relatorio_publicado(publicado: Path, nome: str) -> dict[str, object] | None:
    """O relatório de qualidade da versão publicada, para comparar a coleta nova com a anterior."""
    ponteiro = publicado / "pacote.json"
    if not ponteiro.exists():
        return None
    pacote = DescricaoPacote.model_validate_json(ponteiro.read_bytes())
    caminho = publicado / "versoes" / pacote.versao / nome
    if not caminho.exists():
        return None
    dados = json.loads(caminho.read_bytes())
    return dados if isinstance(dados, dict) else None


def executar_siconfi(
    somente_se_mudou: bool = False,
    buscar: siconfi.Buscar = siconfi.buscar_http,
    distribuicao_anm: Path | None = None,
    cache_brasil: Path | None = None,
) -> dict[str, object]:
    """RN-FNT-04, RN-VPU-02/06: coleta e publica, incluindo alertas de grupo no relatório.

    `distribuicao_anm`: o `distribuicao.csv.gz` da Release `anm-*`, que classifica produtores e não produtores
    nas médias da CFEM declarada (RN-CFE-24, 05/12/2026). Uma distribuição diferente da usada no pacote
    publicado obriga a coletar mesmo sem entrega nova. `cache_brasil`: a pasta de um ciclo completo da coleta do
    Brasil (`siconfi_brasil`), para as médias `_br`; um ciclo diferente do usado também obriga a coletar.
    """
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "siconfi" / execucao
    try:
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-siconfi.json")
        brasil, resumo_brasil = siconfi_brasil.carregar(cache_brasil) if cache_brasil else ({}, None)
        investimento_brasil = siconfi_brasil.carregar_investimento(cache_brasil) if cache_brasil else {}
        filtro_brasil = (
            f"ciclo {resumo_brasil['ciclo']}, {len(brasil)} município-anos, SHA-256 {resumo_brasil['sha256']}; "
            f"investimento de {len(investimento_brasil)} município-anos"
            if resumo_brasil
            else "não informado: sem médias do Brasil"
        )
        anos = siconfi.anos_da_serie()
        arquivo_entregas = siconfi.Arquivo(pasta_bruta / "entregas", buscar)
        entregas = siconfi.consultar_entregas(arquivo_entregas, anos)
        arquivo_entregas.gravar_indice(datetime.now(UTC).isoformat())
        if (
            somente_se_mudou
            and anterior is not None
            and anterior.get("entregas") == validacao_siconfi.resumo_entregas(entregas)
            # Indicador novo da fonte (a CFEM declarada, 28/11/2026; as receitas da DCA, 05/12/2026; os impostos
            # próprios, 26/12/2026, com a despesa por função no modo informativo) obriga a coletar mesmo sem
            # entrega nova.
            and set(_lista(anterior.get("indicadores"))) >= INDICADORES_SICONFI
            and _mesma_distribuicao(anterior, distribuicao_anm)
            and _filtro(anterior, "cache_brasil") in (filtro_brasil, None if resumo_brasil else filtro_brasil)
        ):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Extrato de entregas igual ao do pacote publicado; nada a coletar (RN-TMP-04)",
            )
        else:
            lote = siconfi.coletar(
                pasta_bruta, buscar, anos, entregas=entregas, distribuicao_anm=distribuicao_anm
            )
            lote = replace(
                lote,
                comparacao_brasil=brasil,
                investimento_brasil=investimento_brasil,
                filtros={**lote.filtros, "cache_brasil": filtro_brasil},
            )
            resultado = _com_mineradores_do_para(lote, validacao_siconfi.validar(lote, anterior))
            relatorio.update(resultado.relatorio)
            relatorio["bruto"] = str(pasta_bruta)
            if resultado.aprovado:
                retificados = frozenset(
                    (chave.split(":")[0], int(chave.split(":")[1]))
                    for chave in validacao_siconfi.entregas_alteradas(lote.entregas, anterior)
                )
                versao = publicar(
                    resultado,
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-siconfi.json",
                    retificados=retificados,
                    indicadores_da_fonte=INDICADORES_SICONFI,
                )
                relatorio.update(
                    _relatorio_publicado(configuracao.publicado_dir, "qualidade-siconfi.json") or {}
                )
                relatorio["versao_pacote"] = versao
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"siconfi-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
        "linhas": relatorio.get("linhas_lidas"),
        "conferencia": relatorio.get("conferencia"),
        "cfem": _resumo_cfem(relatorio.get("cfem")),
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def _com_mineradores_do_para(lote: LoteDespesa, resultado: Resultado) -> Resultado:
    """RN-TER-09, RN-IND-14 (28/12/2026): junta ao lote aprovado a composição da receita dos mineradores do Pará.

    Usa a DCA e a MSC que a coleta do Pará já baixou. Dos 8 municípios, os 6 de fora da RI só entram na soma.
    """
    if not resultado.aprovado:
        return resultado
    partes, relatorio = validacao_siconfi.partes_dos_mineradores_para(
        lote, resultado.observacoes, receitas_mineradores_para.ENTRADAS
    )
    do_grupo = tuple(receitas_mineradores_para.calcular(partes))
    receitas = resultado.relatorio["receitas"]
    assert isinstance(receitas, dict)
    relatorio["linhas"] = len(do_grupo)
    relatorio["sem_valor"] = [f"{o.ano}:{o.categoria}" for o in do_grupo if o.valor is None]
    return replace(
        resultado,
        observacoes=(*resultado.observacoes, *do_grupo),
        relatorio=resultado.relatorio
        | {
            "receitas": receitas | {"mineradores_para": relatorio},
            # Entra mesmo sem linha: diz que esta coleta já calcula o indicador, e a próxima pode parar em
            # `sem_mudanca` (RN-TMP-02).
            "indicadores": sorted(
                {*_lista(resultado.relatorio["indicadores"]), receitas_mineradores_para.INDICADOR}
            ),
        },
    )


def _filtro(anterior: dict[str, object], nome: str) -> object:
    """Um filtro registrado no relatório do pacote publicado (RN-FON-14); `None` se o pacote é anterior a ele."""
    filtros = anterior.get("filtros")
    return filtros.get(nome) if isinstance(filtros, dict) else None


def executar_siconfi_brasil(
    estado: Path, prazo: float, buscar: siconfi.Buscar = siconfi.buscar_http
) -> dict[str, object]:
    """RN-CFE-24 (30/11 e 05/12/2026): avança o ciclo da coleta do Brasil até o prazo, em segundos."""
    try:
        return siconfi_brasil.avancar(estado, buscar, prazo)
    except (OSError, ValueError) as erro:
        return {"situacao": "reprovado", "erros": [str(erro)], "estado": str(estado)}


def _mesma_distribuicao(anterior: dict[str, object], distribuicao_anm: Path | None) -> bool:
    """A distribuição da ANM é a mesma do pacote publicado (pelo SHA-256 registrado nos filtros, RN-FON-14)."""
    filtros = anterior.get("filtros")
    registrada = filtros.get("distribuicao_anm") if isinstance(filtros, dict) else None
    if distribuicao_anm is None:
        return registrada is None or (isinstance(registrada, str) and registrada.startswith("não informada"))
    return (
        isinstance(registrada, str)
        and hashlib.sha256(distribuicao_anm.read_bytes()).hexdigest() in registrada
    )


def _lista(valor: object) -> list[str]:
    """Lista de textos de um relatório JSON; outro tipo vira lista vazia."""
    return [str(v) for v in valor] if isinstance(valor, list) else []


def _resumo_cfem(cfem: object) -> dict[str, object] | None:
    """Contagens da CFEM declarada para a saída da linha de comando (o detalhe fica no relatório)."""
    if not isinstance(cfem, dict):
        return None
    listas = ("conferidos", "nao_conferidos", "so_receita", "fora_da_publicacao")
    return {
        "municipio_anos": cfem.get("municipio_anos"),
        "situacoes": cfem.get("situacoes"),
        **{nome: len(cfem[nome]) for nome in listas if isinstance(cfem.get(nome), list)},
        "comparacao": _resumo_comparacao(cfem.get("comparacao")),
    }


def _resumo_comparacao(comparacao: object) -> dict[str, object] | None:
    """Municípios da UF e quantos entraram em cada média, por ano."""
    if not isinstance(comparacao, dict) or not isinstance(comparacao.get("grupos"), dict):
        return None
    grupos = comparacao["grupos"]
    return {
        "municipios_da_uf": comparacao.get("municipios_da_uf"),
        **{
            grupo: {ano: dados.get("municipios") for ano, dados in anos.items() if isinstance(dados, dict)}
            for grupo, anos in grupos.items()
            if isinstance(anos, dict)
        },
    }


def executar_pinksheet(
    somente_se_mudou: bool = False, buscar: pink_sheet.Buscar = pink_sheet.buscar_http
) -> dict[str, object]:
    """RN-FNT-05 e RN-VPU-06: coleta, confere e publica os preços de ferro e cobre; relatório sempre gravado."""
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "pinksheet" / execucao
    try:
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-pinksheet.json")
        lote = pink_sheet.coletar(pasta_bruta, buscar)
        if (
            somente_se_mudou
            and anterior is not None
            and anterior.get("arquivo_sha256") == lote.sha256
            and anterior.get("referencia_sha256") == lote.sha256_anual
        ):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Planilhas iguais às do pacote publicado; nada a publicar (RN-TMP-02)",
                arquivo_sha256=lote.sha256,
            )
        else:
            resultado = validacao_pink_sheet.validar(lote, anterior)
            relatorio.update(resultado.relatorio)
            relatorio["bruto"] = str(pasta_bruta)
            if resultado.aprovado:
                versao = publicar(
                    resultado,
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-pinksheet.json",
                    indicadores_da_fonte=frozenset(pink_sheet.INDICADORES),
                )
                relatorio["versao_pacote"] = versao
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"pinksheet-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
        "linhas": relatorio.get("linhas_lidas"),
        "conferencia": relatorio.get("conferencia"),
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def executar_ipca(
    somente_se_mudou: bool = False, buscar: ipca.Buscar = pib_ibge.buscar_http
) -> dict[str, object]:
    """RN-MOD-28, RN-VPU-06/07: coleta, confere e publica o número-índice do IPCA; relatório sempre gravado."""
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "ipca" / execucao
    try:
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-ipca.json")
        resultado = validacao_ipca.validar(ipca.coletar(pasta_bruta, buscar))
        relatorio.update(resultado.relatorio)
        relatorio["bruto"] = str(pasta_bruta)
        if not resultado.aprovado:
            relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
        elif (
            somente_se_mudou
            and anterior is not None
            and anterior.get("valores_sha256") == resultado.relatorio["valores_sha256"]
        ):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Os meses conferidos são os do pacote publicado; nada a publicar (RN-TMP-02)",
            )
        else:
            relatorio["versao_pacote"] = publicar(
                resultado,
                configuracao.publicado_dir,
                configuracao.manifesto,
                qualidade="qualidade-ipca.json",
                indicadores_da_fonte=frozenset({IPCA}),
            )
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"ipca-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
        "linhas": relatorio.get("linhas_lidas"),
        "conferencia": relatorio.get("conferencia"),
        "data_base": relatorio.get("data_base"),
        "mes_esperado": validacao_ipca.mes_esperado(datetime.now(UTC).date()),
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def executar_pib(
    somente_se_mudou: bool = False, buscar: pib_ibge.Buscar = pib_ibge.buscar_http
) -> dict[str, object]:
    """RN-FNT-02, RN-IND-09 e RN-VPU-06: coleta, confere e publica o PIB e os derivados; relatório sempre gravado."""
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "pib" / execucao
    try:
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-pib.json")
        lote = pib_ibge.coletar(pasta_bruta, buscar)
        edicao = validacao_pib.resumo_edicao(lote)
        if somente_se_mudou and anterior is not None and all(anterior.get(k) == v for k, v in edicao.items()):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Datas do SIDRA, hashes dos dois brutos e versão do tratamento iguais aos publicados (RN-TMP-02)",
                **edicao,
            )
        else:
            resultado = validacao_pib.validar(lote, anterior)
            relatorio.update(resultado.relatorio)
            relatorio["bruto"] = str(pasta_bruta)
            if resultado.aprovado:
                versao = publicar(
                    resultado,
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-pib.json",
                    indicadores_da_fonte=frozenset(pib_ibge.INDICADORES),
                    categoria_revisavel=frozenset({pib_ibge.INDICADOR_ATIVIDADE}),
                )
                relatorio["versao_pacote"] = versao
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"pib-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
        "linhas": relatorio.get("linhas_lidas"),
        "conferencia": relatorio.get("conferencia"),
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def executar_maiores_mineradores(
    distribuicao_anm: Path,
    somente_se_mudou: bool = False,
    buscar: pib_ibge.Buscar = pib_ibge.buscar_http,
    buscar_siconfi: siconfi.Buscar = siconfi.buscar_http,
    lista: Path = LISTA_MINERADORES,
    referencia: Path = REFERENCIA_MINERADORES,
) -> dict[str, object]:
    """RN-TER-09, RN-MOD-18, RN-VPU-06: coleta os dez maiores mineradores e publica só os valores do grupo.

    Para, sem publicar, se a lista versionada não for a do arquivo da ANM. Com `somente_se_mudou`, termina em
    `sem_mudanca`, antes das consultas das finanças, se o grupo, o IBGE, a referência e as entregas são os publicados.
    """
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "maiores-mineradores" / execucao
    try:
        grupo = GrupoMineradores.model_validate_json(lista.read_bytes())
        corpo = referencia.read_bytes()
        oficiais = ReferenciaPopulacaoGrupo.model_validate_json(corpo)
        validacao_mineradores.conferir_referencia(grupo, oficiais)
        sha_anm = sha256_csv(distribuicao_anm)
        atual = maiores_mineradores.ranking(distribuicao_anm, grupo.municipios(), sha_anm, grupo.fonte)
        maiores_mineradores.conferir_grupo(grupo, atual)
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-maiores-mineradores.json")
        corrente = datetime.now(UTC).year
        ibge = maiores_mineradores.coletar_ibge(pasta_bruta, buscar, grupo)
        entregas = maiores_mineradores.consultar_entregas(pasta_bruta, buscar_siconfi, grupo, corrente)
        edicao = validacao_mineradores.resumo_edicao(
            grupo, *ibge, entregas, hashlib.sha256(corpo).hexdigest()
        )
        if somente_se_mudou and anterior is not None and anterior.get("edicao") == edicao:
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Grupo, edições do IBGE, referência e entregas iguais aos publicados (RN-TMP-02)",
            )
        else:
            lote = maiores_mineradores.coletar(pasta_bruta, grupo, ibge, entregas, buscar_siconfi, corrente)
            resultado = validacao_mineradores.validar(lote, oficiais, anterior)
            relatorio.update(resultado.relatorio)
            relatorio.update(edicao=edicao, sha256_distribuicao=sha_anm, bruto=str(pasta_bruta))
            if resultado.aprovado:
                do_grupo = tuple(contas_mineradores.calcular(resultado.observacoes, grupo))
                relatorio["publicadas"] = _contagem(do_grupo)
                relatorio["versao_pacote"] = publicar(
                    replace(resultado, observacoes=do_grupo, relatorio=dict(relatorio)),
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-maiores-mineradores.json",
                    indicadores_da_fonte=frozenset(INDICADORES_MINERADORES),
                )
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"maiores-mineradores-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    campos = ("situacao", "linhas_lidas", "publicadas", "conferencia", "versao_pacote")
    return {c: relatorio.get(c) for c in campos} | {
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
    }


def executar_financas_brasil(
    ciclo: Path,
    somente_se_mudou: bool = False,
    buscar: pib_ibge.Buscar = pib_ibge.buscar_http,
    referencia: Path | None = None,
) -> dict[str, object]:
    """RN-ENT-12, RN-MOD-18, RN-VPU-06: as linhas do Brasil nas finanças, a partir de um ciclo completo.

    Com `somente_se_mudou`, termina em `sem_mudanca` se o ciclo, a população e a referência são os publicados.
    """
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "financas-brasil" / execucao
    try:
        progresso = financas_brasil.abrir_ciclo(ciclo)
        corpo = (referencia or REFERENCIA_POPULACAO).read_bytes()
        oficiais = ReferenciaPopulacao.model_validate_json(corpo)
        populacao = financas_brasil.coletar_populacao(pasta_bruta, siconfi_brasil.PRIMEIRO_ANO, buscar)
        edicao: dict[str, object] = {
            "versao_tratamento": contas_brasil.VERSAO_TRATAMENTO,
            "ciclo": progresso.ciclo,
            "ciclo_iniciado_em": progresso.iniciado_em,
            "ciclo_atualizado_em": progresso.atualizado_em,
            "populacao": dict(populacao.arquivos),
            "referencia": hashlib.sha256(corpo).hexdigest(),
        }
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-financas-brasil.json")
        if somente_se_mudou and anterior is not None and anterior.get("edicao") == edicao:
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Ciclo, população e referência iguais aos publicados (RN-TMP-02)",
            )
        else:
            conferidos, fora = validacao_brasil.conferir_populacao(populacao, oficiais)
            somas = contas_brasil.Somas(
                replace(populacao, municipios={a: populacao.municipios[a] for a in conferidos})
            )
            for codigo, anos in financas_brasil.ler_municipios(ciclo, progresso):
                somas.acrescentar(codigo, {a: f for a, f in anos.items() if a in conferidos})
            somas.fechar()
            observacoes = tuple(
                contas_brasil.calcular(
                    somas, f"SICONFI, ciclo {progresso.ciclo} da coleta do Brasil", progresso.atualizado_em
                )
            )
            erros = [f"{i}: nenhum ano publicável" for i in INDICADORES_FINANCAS_BRASIL]
            erros = [e for e in erros if not any(e.startswith(f"{o.indicador}:") for o in observacoes)]
            relatorio.update(
                situacao="reprovado" if erros else "aprovado",
                indicadores=list(INDICADORES_FINANCAS_BRASIL),
                edicao=edicao,
                ciclo=progresso.resumo(ciclo),
                conferencia={"populacao": {"anos_conferidos": conferidos, "anos_fora": fora}},
                cobertura=contas_brasil.cobertura(somas, observacoes),
                falhas_da_triagem=progresso.falhas_triagem,
                extremos=contas_brasil.extremos(somas),
                publicadas=_contagem(observacoes),
                bruto=str(pasta_bruta),
                erros=erros,
            )
            if not erros:
                relatorio["versao_pacote"] = publicar(
                    Resultado(True, observacoes, (), dict(relatorio)),
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-financas-brasil.json",
                    indicadores_da_fonte=frozenset(INDICADORES_FINANCAS_BRASIL),
                )
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Cálculo falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"financas-brasil-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    campos = ("situacao", "publicadas", "conferencia", "cobertura", "erros", "versao_pacote")
    return {c: relatorio.get(c) for c in campos} | {
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
    }


def _contagem(observacoes: tuple[Observacao, ...]) -> dict[str, dict[str, int]]:
    """RN-VPU-06: por indicador, quantos pontos têm valor e quantos saem ausentes."""
    saida: dict[str, dict[str, int]] = {}
    for o in observacoes:
        contagem = saida.setdefault(o.indicador, {"com_valor": 0, "ausentes": 0})
        contagem["ausentes" if o.valor is None else "com_valor"] += 1
    return saida


REFERENCIA_POPULACAO = Path("data/referencia-populacao-ibge.json")


def executar_populacao(
    referencias: Path = REFERENCIA_POPULACAO,
    somente_se_mudou: bool = False,
    buscar: pib_ibge.Buscar = populacao_ibge.buscar_http,
) -> dict[str, object]:
    """RN-FNT-01, RN-VPU-06/07: coleta, confere com a tabela oficial e publica a população; relatório sempre gravado."""
    configuracao = config.carregar()
    qualidade = configuracao.dados_dir / "qualidade"
    qualidade.mkdir(parents=True, exist_ok=True)
    execucao = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid4().hex[:8]
    relatorio: dict[str, object] = {"execucao": execucao, "situacao": "reprovado"}
    pasta_bruta = configuracao.dados_dir / "bruto" / "populacao" / execucao
    try:
        corpo = referencias.read_bytes()
        oficiais = ReferenciaPopulacao.model_validate_json(corpo)
        anterior = _relatorio_publicado(configuracao.publicado_dir, "qualidade-populacao.json")
        lote = populacao_ibge.coletar(pasta_bruta, buscar)
        edicao = validacao_populacao.resumo_edicao(lote, hashlib.sha256(corpo).hexdigest())
        if somente_se_mudou and anterior is not None and all(anterior.get(k) == v for k, v in edicao.items()):
            relatorio.update(
                situacao="sem_mudanca",
                motivo="Datas do SIDRA, brutos, referências e tratamento iguais aos publicados (RN-TMP-02)",
                **edicao,
            )
        else:
            resultado = validacao_populacao.validar(lote, oficiais)
            relatorio.update(resultado.relatorio)
            relatorio.update(edicao)
            relatorio["bruto"] = str(pasta_bruta)
            if resultado.aprovado:
                relatorio["versao_pacote"] = publicar(
                    replace(resultado, relatorio=resultado.relatorio | edicao),
                    configuracao.publicado_dir,
                    configuracao.manifesto,
                    qualidade="qualidade-populacao.json",
                    indicadores_da_fonte=frozenset(populacao_ibge.INDICADORES),
                )
            else:
                relatorio["pendencia"] = "Revisar erros; publicação anterior preservada (RN-VPU-03)"
    except (OSError, ValueError) as erro:
        relatorio.update(
            situacao="reprovado",
            erros=[str(erro)],
            pendencia="Coleta falhou; publicação anterior preservada (RN-VPU-03)",
        )
    finally:
        caminho_relatorio = qualidade / f"populacao-{execucao}.json"
        caminho_relatorio.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "situacao": relatorio["situacao"],
        "relatorio": str(caminho_relatorio),
        "bruto": str(pasta_bruta),
        "linhas": relatorio.get("linhas_lidas"),
        "conferencia": relatorio.get("conferencia"),
        "versao_pacote": relatorio.get("versao_pacote"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "fonte",
        choices=[
            "cfem",
            "cfem-recebida",
            "cfem-autuacoes",
            "siconfi",
            "siconfi-brasil",
            "pinksheet",
            "pib",
            "populacao",
            "maiores-mineradores",
            "financas-brasil",
            "ipca",
            "montar",
        ],
    )
    parser.add_argument(
        "--arquivo",
        type=Path,
        help="CFEM: CSV ou .csv.gz local; omitido: GET na ANM. cfem-recebida: o distribuicao.csv.gz (obrigatório)",
    )
    parser.add_argument(
        "--origem", help="CFEM: de onde veio o --arquivo, por exemplo a URL na Release anm-* (RN-FON-13)"
    )
    parser.add_argument("--referencias", type=Path, help="CFEM: valores de publicação oficial independente")
    parser.add_argument(
        "--referencias-nacionais", type=Path, help="CFEM: totais nacionais oficiais por ano fechado"
    )
    parser.add_argument("--evidencias", type=Path, help="CFEM: capturas da ANM com SHA-256 declarado")
    parser.add_argument("--consumo-assistente", type=Path, help="CFEM: controle a incorporar na nova versão")
    parser.add_argument(
        "--somente-se-mudou",
        action="store_true",
        help="SICONFI: não coleta se o extrato de entregas for igual ao do pacote publicado; "
        "IPCA: não publica se os meses conferidos forem os publicados; "
        "Pink Sheet: não publica se as planilhas forem iguais às do pacote publicado; "
        "PIB e população: não publica se as datas de modificação do SIDRA e os brutos forem iguais; "
        "cfem-recebida: não publica se o arquivo e as referências forem os do pacote publicado",
    )
    parser.add_argument(
        "--parcial", type=Path, action="append", default=[], help="montar: pasta publicada de uma fonte"
    )
    parser.add_argument(
        "--cache-brasil",
        type=Path,
        help="SICONFI: pasta de um ciclo completo da coleta do Brasil, para as médias _br (RN-CFE-24); "
        "siconfi-brasil: a pasta do ciclo a avançar; financas-brasil: a de um ciclo completo",
    )
    parser.add_argument(
        "--prazo", type=float, default=4 * 3600, help="siconfi-brasil: segundos de coleta nesta execução"
    )
    parser.add_argument(
        "--distribuicao-anm",
        type=Path,
        help="SICONFI: distribuicao.csv.gz da Release anm-*, para as médias de produtores (RN-CFE-24); "
        "maiores-mineradores: o mesmo arquivo, que confere a lista do grupo (RN-TER-09)",
    )
    parser.add_argument(
        "--autuacao",
        type=Path,
        help="CFEM: autuacao.csv.gz da Release anm-*, só para o nome dos titulares (D4 de 23/12/2026)",
    )
    args = parser.parse_args()
    if args.fonte == "montar":
        configuracao = config.carregar()
        try:
            versao = montar(args.parcial, configuracao.publicado_dir, configuracao.manifesto)
        except (OSError, ValueError) as erro:
            print(json.dumps({"situacao": "reprovado", "erro": str(erro)}, ensure_ascii=False))
            return 1
        print(json.dumps({"situacao": "aprovado", "versao_pacote": versao}, ensure_ascii=False))
        return 0
    if args.parcial:
        parser.error("--parcial vale só para montar")
    if args.distribuicao_anm is not None and args.fonte not in ("siconfi", "maiores-mineradores"):
        parser.error("--distribuicao-anm vale só para o SICONFI e os maiores mineradores")
    if args.autuacao is not None and args.fonte != "cfem":
        parser.error("--autuacao vale só para a CFEM arrecadada")
    if args.cache_brasil is not None and args.fonte not in ("siconfi", "siconfi-brasil", "financas-brasil"):
        parser.error("--cache-brasil vale só para o SICONFI e as finanças do Brasil")
    if args.fonte == "siconfi-brasil":
        if args.cache_brasil is None:
            parser.error("siconfi-brasil exige --cache-brasil (a pasta do ciclo)")
        resumo_brasil = executar_siconfi_brasil(args.cache_brasil, args.prazo)
        print(json.dumps(resumo_brasil, ensure_ascii=False))
        return 0 if resumo_brasil["situacao"] in ("completo", "em_andamento", "sem_mudanca") else 1
    if args.fonte == "populacao":
        if any(
            v is not None
            for v in (args.arquivo, args.origem, args.referencias_nacionais, args.evidencias)
            + (args.consumo_assistente,)
        ):
            parser.error("a população só aceita --referencias e --somente-se-mudou")
        resumo = executar_populacao(args.referencias or REFERENCIA_POPULACAO, args.somente_se_mudou)
        print(json.dumps(resumo, ensure_ascii=False))
        return 0 if resumo["situacao"] in {"aprovado", "sem_mudanca"} else 1
    if args.fonte == "financas-brasil":
        if args.cache_brasil is None:
            parser.error("financas-brasil exige --cache-brasil (a pasta de um ciclo completo)")
        resumo = executar_financas_brasil(
            args.cache_brasil, args.somente_se_mudou, referencia=args.referencias
        )
        print(json.dumps(resumo, ensure_ascii=False))
        return 0 if resumo["situacao"] in {"aprovado", "sem_mudanca"} else 1
    if args.fonte == "maiores-mineradores":
        if any(
            v is not None
            for v in (args.arquivo, args.origem, args.referencias, args.referencias_nacionais)
            + (args.evidencias, args.consumo_assistente)
        ):
            parser.error("os maiores mineradores só aceitam --distribuicao-anm e --somente-se-mudou")
        if args.distribuicao_anm is None:
            parser.error(
                "maiores-mineradores exige --distribuicao-anm (o distribuicao.csv.gz da Release anm-*)"
            )
        resumo = executar_maiores_mineradores(args.distribuicao_anm, args.somente_se_mudou)
        print(json.dumps(resumo, ensure_ascii=False))
        return 0 if resumo["situacao"] in {"aprovado", "sem_mudanca"} else 1
    if args.fonte == "cfem-autuacoes":
        if args.arquivo is None:
            parser.error("cfem-autuacoes exige --arquivo (o autuacao.csv.gz da Release anm-*)")
        resumo = executar_cfem_autuacoes(args.arquivo, args.origem, args.somente_se_mudou)
        print(json.dumps(resumo, ensure_ascii=False))
        return 0 if resumo["situacao"] in {"aprovado", "sem_mudanca"} else 1
    if args.fonte == "cfem-recebida":
        if args.arquivo is None:
            parser.error("cfem-recebida exige --arquivo (o distribuicao.csv.gz da Release anm-*)")
        if args.consumo_assistente is not None:
            parser.error("--consumo-assistente vale só para a CFEM arrecadada")
        resumo = executar_cfem_recebida(
            args.arquivo,
            args.referencias,
            args.referencias_nacionais,
            args.evidencias,
            args.origem,
            args.somente_se_mudou,
        )
    elif args.fonte in ("siconfi", "pinksheet", "pib", "ipca"):
        if any(
            v is not None
            for v in (
                args.arquivo,
                args.origem,
                args.referencias,
                args.referencias_nacionais,
                args.evidencias,
                args.consumo_assistente,
            )
        ):
            parser.error("as opções da CFEM não valem para esta fonte")
        if args.fonte == "siconfi":
            resumo = executar_siconfi(
                args.somente_se_mudou, distribuicao_anm=args.distribuicao_anm, cache_brasil=args.cache_brasil
            )
        else:
            executores = {"pinksheet": executar_pinksheet, "pib": executar_pib, "ipca": executar_ipca}
            resumo = executores[args.fonte](args.somente_se_mudou)
    else:
        if args.somente_se_mudou:
            parser.error("--somente-se-mudou vale só para a CFEM recebida, o SICONFI, o Pink Sheet e o PIB")
        resumo = executar(
            args.arquivo,
            args.referencias,
            args.consumo_assistente,
            args.referencias_nacionais,
            args.evidencias,
            args.origem,
            args.autuacao,
        )
    print(json.dumps(resumo, ensure_ascii=False))
    return 0 if resumo["situacao"] in ("aprovado", "sem_mudanca") else 1


if __name__ == "__main__":
    sys.exit(main())
