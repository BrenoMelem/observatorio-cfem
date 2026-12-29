"""Publica somente lotes aprovados com ponteiro atômico (RN-VPU-01/03, ADR-014)."""

import hashlib
import io
import json
import re
import tempfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from observatorio.modelo.lote import Resultado
from observatorio.modelo.observacao import Observacao
from observatorio.modelo.pacote import RENOMEADOS, ArquivoIndicador, DescricaoPacote, calcular_versao


def publicar(
    resultado: Resultado,
    pasta: Path,
    manifesto: Path,
    consumo: Path | None = None,
    *,
    qualidade: str = "qualidade-cfem.json",
    retificados: frozenset[tuple[str, int]] = frozenset(),
    indicadores_da_fonte: frozenset[str] = frozenset(),
    podem_encolher: frozenset[str] = frozenset(),
    categoria_revisavel: frozenset[str] = frozenset(),
) -> str:
    """RN-VPU-03: monta tudo antes de trocar pacote.json; falha conserva a versão anterior.

    Cada indicador do resultado vira o seu parquet; os indicadores de outras fontes do pacote anterior são
    mantidos. `indicadores_da_fonte` são os que a fonte substitui por inteiro: um deles sem observação no
    resultado conta como série vazia. `retificados` são os pares (município, ano) cuja entrega mudou na
    fonte (RN-TMP-04): neles uma linha já publicada pode sair; fora deles, a série homologada não pode
    encolher (RN-VPU-02). `podem_encolher` são os indicadores isentos dessa checagem: as autuações, que saem do
    arquivo quando a ANM as cancela (RN-CFE-15). `categoria_revisavel` são aqueles em que a fonte pode trocar a
    categoria de um ponto numa edição nova (as atividades de maior valor adicionado, RN-FNT-02): neles o município e
    ano não pode sumir, mas a categoria pode mudar.
    """
    vazio_permitido = bool(indicadores_da_fonte) and indicadores_da_fonte <= podem_encolher
    if not resultado.aprovado or resultado.erros or (not resultado.observacoes and not vazio_permitido):
        raise ValueError("Lote reprovado ou vazio: publicação preservada")
    for indicador in {o.indicador for o in resultado.observacoes}:
        linhas = [o for o in resultado.observacoes if o.indicador == indicador]
        ultimo_ano = max(o.ano for o in linhas)
        if any(o.estado_validacao != "validado" and o.ano != ultimo_ano for o in linhas):
            # RN-CFE-06: só o último ano, ainda aberto, pode ter observações provisórias.
            raise ValueError(
                f"{indicador}: observações provisórias fora do último ano (ano aberto, RN-CFE-06)"
            )
    if not re.fullmatch(r"qualidade-[a-z]+(?:-[a-z]+)*\.json", qualidade):
        raise ValueError("Nome do relatório de qualidade inválido")
    pasta.mkdir(parents=True, exist_ok=True)
    trava = pasta / ".publicando"
    trava.open("x").close()
    try:
        substituidos = indicadores_da_fonte | {o.indicador for o in resultado.observacoes}
        return _montar(
            resultado,
            pasta,
            manifesto,
            consumo,
            qualidade,
            retificados,
            substituidos,
            podem_encolher,
            categoria_revisavel,
        )
    finally:
        trava.unlink(missing_ok=True)


def atualizar_nomes(arquivos: dict[str, bytes], indicadores: dict[str, ArquivoIndicador]) -> None:
    """RN-FNT-02 (15/12/2026): passa ao nome atual os indicadores de um pacote parcial anterior à troca de nome.

    Assim os dois nomes nunca convivem, a série antiga continua protegida contra encolher (RN-VPU-02) e a montagem
    segue servindo o dado enquanto a fonte não publica um parcial novo. Altera os dois dicionários recebidos.
    """
    for antigo, atual in RENOMEADOS.items():
        item = indicadores.pop(antigo, None)
        if item is None:
            continue
        if atual in indicadores:
            raise ValueError(f"Pacote com {antigo} e {atual}, o mesmo indicador com dois nomes")
        tabela = pl.read_parquet(io.BytesIO(arquivos.pop(item.arquivo)))
        buffer = io.BytesIO()
        tabela.with_columns(pl.lit(atual).alias("indicador")).write_parquet(buffer, compression="zstd")
        arquivo = f"{atual}.parquet"
        arquivos[arquivo] = buffer.getvalue()
        resumo = hashlib.sha256(arquivos[arquivo]).hexdigest()
        indicadores[atual] = item.model_copy(update={"arquivo": arquivo, "sha256": resumo})
        controle = json.loads(arquivos["consumo_assistente.json"])
        if isinstance(controle, dict) and antigo in controle:
            controle[atual] = controle.pop(antigo)
            arquivos["consumo_assistente.json"] = json.dumps(controle, ensure_ascii=False).encode()


def _chaves(tabela: pl.DataFrame) -> set[tuple[object, ...]]:
    """Chave de cada linha publicada: município, grupo, território, ano, mês e categoria.

    As colunas de categoria, de grupo e de território são nulas nos pacotes anteriores a elas. O território
    separa o Pará do Brasil nos níveis `estado` e `pais` (RN-MOD-03), como na leitura da API. As médias de
    grupo (RN-CFE-24, nível `grupo`) ficam fora: são recalculadas a cada coleta e mudam quando muda quem entra
    no grupo.

    A substância e o titular da arrecadação detalhada também ficam fora: a ANM pode corrigir o CNPJ ou a substância
    de um registro antigo sem mudar o total, e isso não é a série encolher. O município e mês não pode sumir.
    """
    for coluna in ("categoria", "grupo", "territorio_id"):
        if coluna not in tabela.columns:
            tabela = tabela.with_columns(pl.lit(None, dtype=pl.String).alias(coluna))
    tabela = tabela.filter(pl.col("nivel_territorial") != "grupo")
    return set(tabela.select("municipio_id", "grupo", "territorio_id", "ano", "mes", "categoria").iter_rows())


def _chaves_medias(tabela: pl.DataFrame) -> set[tuple[object, ...]]:
    """RN-VPU-02: médias de grupo publicadas antes, para avisar quando alguma desaparecer.

    Pacote anterior à coluna de categoria (25/11/2026) ou de grupo (28/11/2026) não tem médias: as colunas
    entram nulas, como em `_chaves`.
    """
    for coluna in ("categoria", "grupo"):
        if coluna not in tabela.columns:
            tabela = tabela.with_columns(pl.lit(None, dtype=pl.String).alias(coluna))
    return set(
        tabela.filter(pl.col("nivel_territorial") == "grupo")
        .select("grupo", "ano", "mes", "categoria")
        .iter_rows()
    )


def _tamanhos_grupos(relatorio: dict[str, object]) -> dict[tuple[str, int], int]:
    """RN-VPU-02: número de participantes por grupo e ano no relatório do SICONFI."""
    cfem = relatorio.get("cfem")
    comparacao = cfem.get("comparacao") if isinstance(cfem, dict) else None
    grupos = comparacao.get("grupos") if isinstance(comparacao, dict) else None
    if not isinstance(grupos, dict):
        return {}
    tamanhos: dict[tuple[str, int], int] = {}
    for grupo, anos in grupos.items():
        if not isinstance(grupo, str) or not isinstance(anos, dict):
            continue
        for ano, resumo in anos.items():
            if not isinstance(ano, str) or not ano.isdigit() or not isinstance(resumo, dict):
                continue
            municipios = resumo.get("municipios")
            if type(municipios) is int:
                tamanhos[(grupo, int(ano))] = municipios
    return tamanhos


def _montar(
    resultado: Resultado,
    pasta: Path,
    manifesto: Path,
    consumo: Path | None,
    qualidade: str,
    retificados: frozenset[tuple[str, int]],
    substituidos: frozenset[str],
    podem_encolher: frozenset[str],
    categoria_revisavel: frozenset[str],
) -> str:
    arquivos: dict[str, bytes] = {}
    indicadores: dict[str, ArquivoIndicador] = {}
    alertas_grupos: list[dict[str, object]] = []
    ponteiro = pasta / "pacote.json"
    if ponteiro.exists():
        anterior = DescricaoPacote.model_validate_json(ponteiro.read_bytes())
        indicadores.update(anterior.indicadores)
        for nome, resumo in anterior.arquivos.items():
            conteudo = (pasta / "versoes" / anterior.versao / nome).read_bytes()
            if hashlib.sha256(conteudo).hexdigest() != resumo:
                raise ValueError("Pacote anterior corrompido; publicação interrompida")
            arquivos[nome] = conteudo
        atualizar_nomes(arquivos, indicadores)
        # Não remover uma chave homologada já publicada ao restringir a referência (RN-VPU-02).
        for indicador in sorted(substituidos):
            if f"{indicador}.parquet" not in arquivos:
                continue
            antigas = pl.read_parquet(io.BytesIO(arquivos[f"{indicador}.parquet"])).filter(
                pl.col("estado_validacao") == "validado"
            )
            novas_medias = {
                (o.grupo, o.ano, o.mes, o.categoria)
                for o in resultado.observacoes
                if o.indicador == indicador and o.nivel_territorial == "grupo"
            }
            for grupo, ano, mes, categoria in sorted(_chaves_medias(antigas) - novas_medias, key=str):
                alertas_grupos.append(
                    {
                        "tipo": "media_ausente",
                        "indicador": indicador,
                        "grupo": grupo,
                        "ano": ano,
                        "mes": mes,
                        "categoria": categoria,
                    }
                )
            # Um mês provisório pode sair se a fonte o revisar; só o que já foi validado não pode sumir,
            # salvo no município e ano cuja entrega foi retificada (RN-TMP-04).
            novas = {
                (o.municipio_id, o.grupo, o.territorio_id, o.ano, o.mes, o.categoria)
                for o in resultado.observacoes
                if o.indicador == indicador
            }
            publicadas = _chaves(antigas)
            if indicador in categoria_revisavel:
                com_valor = {
                    (o.municipio_id, o.grupo, o.territorio_id, o.ano, o.mes, o.categoria)
                    for o in resultado.observacoes
                    if o.indicador == indicador and o.valor is not None and o.estado_validacao == "validado"
                }
                antigas_com_valor = _chaves(antigas.filter(pl.col("valor").is_not_null()))
                qtde_antiga = Counter(c[:-1] for c in antigas_com_valor)
                qtde_nova: Counter[tuple[object, ...]] = Counter(c[:-1] for c in com_valor)
                revisadas = {c for c, n in qtde_antiga.items() if qtde_nova[c] >= n}
                preservadas = {c[:-1] for c in novas}
                publicadas = {
                    c
                    for c in publicadas
                    if c[:-1] not in revisadas and (c in antigas_com_valor or c[:-1] not in preservadas)
                }
                novas = (novas - antigas_com_valor) | com_valor
            sumidas = {c for c in publicadas if c not in novas and (c[0], c[3]) not in retificados}
            if sumidas and indicador not in podem_encolher:
                raise ValueError(
                    f"Série homologada de {indicador} encolheu; publicação preservada (RN-VPU-02)"
                )
            if not novas:  # todas as linhas saíram por retificação: o indicador deixa o pacote
                del arquivos[f"{indicador}.parquet"]
                indicadores.pop(indicador, None)
        if qualidade in arquivos:
            antigos_tamanhos = _tamanhos_grupos(json.loads(arquivos[qualidade]))
            novos_tamanhos = _tamanhos_grupos(resultado.relatorio)
            for (grupo, ano), antes in sorted(antigos_tamanhos.items()):
                agora = novos_tamanhos.get((grupo, ano), 0)
                if agora < antes:
                    alertas_grupos.append(
                        {
                            "tipo": "municipios_reduzidos",
                            "grupo": grupo,
                            "ano": ano,
                            "antes": antes,
                            "agora": agora,
                        }
                    )
    elif (pasta / "populacao.json").exists():
        arquivos["populacao.json"] = (pasta / "populacao.json").read_bytes()
    if "populacao_estimada" in substituidos:
        arquivos.pop("populacao.json", None)  # o formato da Fase 1 dá lugar ao parquet (RN-FNT-01)
    arquivos["indicadores.json"] = manifesto.read_bytes()
    definicoes = json.loads(arquivos["indicadores.json"])
    publicados = sorted({o.indicador for o in resultado.observacoes})
    if not isinstance(definicoes, dict) or any(i not in definicoes for i in publicados):
        raise ValueError("Manifesto sem algum indicador publicado (RN-MOD-25)")
    if any(
        not isinstance(v, dict)
        or any(not isinstance(v.get(c), str) for c in ("fonte", "metodo", "limitacoes"))
        for v in definicoes.values()
    ):
        raise ValueError("Manifesto inválido")
    if consumo:
        arquivos["consumo_assistente.json"] = consumo.read_bytes()
    controle = json.loads(arquivos.get("consumo_assistente.json", b"{}"))
    if isinstance(controle, dict) and any(i not in controle for i in publicados):
        for indicador in publicados:
            controle.setdefault(
                indicador, {"habilitado": True, "motivo": "Somente recortes oficialmente reconciliados"}
            )
        arquivos["consumo_assistente.json"] = json.dumps(controle, ensure_ascii=False).encode()
    if not isinstance(controle, dict) or any(
        not isinstance(v, dict)
        or type(v.get("habilitado")) is not bool
        or not isinstance(v.get("motivo"), str)
        for v in controle.values()
    ):
        raise ValueError("Controle de consumo do assistente inválido")
    for indicador in publicados:
        arquivos[f"{indicador}.parquet"] = escrever_parquet(
            [o for o in resultado.observacoes if o.indicador == indicador]
        )
    relatorio = dict(resultado.relatorio)
    if alertas_grupos:
        relatorio["alertas_grupos"] = alertas_grupos
    arquivos[qualidade] = json.dumps(relatorio, ensure_ascii=False, sort_keys=True).encode()
    hashes = {nome: hashlib.sha256(conteudo).hexdigest() for nome, conteudo in arquivos.items()}
    for indicador in publicados:
        linhas_indicador = [o for o in resultado.observacoes if o.indicador == indicador]
        indicadores[indicador] = ArquivoIndicador(
            arquivo=f"{indicador}.parquet",
            sha256=hashes[f"{indicador}.parquet"],
            ano_referencia=max(o.ano for o in linhas_indicador),
            atualizado_em=max(o.atualizado_em or "" for o in linhas_indicador),
        )
    return gravar_versao(pasta, arquivos, hashes, indicadores)


def escrever_parquet(observacoes: list[Observacao]) -> bytes:
    """ADR-014: as observações de um indicador no parquet do pacote, com valor em `Decimal(38, 2)` (RN-CFE-11)."""
    linhas = [o.model_dump() for o in observacoes]
    esquema = {nome: pl.String for nome in linhas[0]}
    tabela = pl.DataFrame(
        linhas,
        schema_overrides={
            **esquema,
            "ano": pl.Int64,
            "mes": pl.Int64,
            "valor": pl.Decimal(38, 2),
            "municipios_na_media": pl.Int64,
            "mes_referencia": pl.Int64,
            "ano_publicacao": pl.Int64,
            "mes_publicacao": pl.Int64,
        },
    )
    buffer = io.BytesIO()
    tabela.write_parquet(buffer, compression="zstd")
    return buffer.getvalue()


def gravar_versao(
    pasta: Path,
    arquivos: dict[str, bytes],
    hashes: dict[str, str],
    indicadores: dict[str, ArquivoIndicador],
) -> str:
    """RN-VPU-03: grava a versão imutável e só então troca o ponteiro, de forma atômica."""
    ponteiro = pasta / "pacote.json"
    versao = calcular_versao(hashes, indicadores)
    descricao = DescricaoPacote(
        versao=versao, gerado_em=datetime.now(UTC).isoformat(), arquivos=hashes, indicadores=indicadores
    )
    versoes = pasta / "versoes"
    versoes.mkdir(exist_ok=True)
    destino = versoes / versao
    # A versão só fica visível após a troca do ponteiro. Evita renomear diretórios
    # abertos por indexadores/OneDrive no Windows; arquivos existentes não mudam.
    destino.mkdir(exist_ok=True)
    for nome, conteudo in arquivos.items():
        caminho = destino / nome
        if caminho.exists():
            if caminho.read_bytes() != conteudo:
                raise ValueError("Versão imutável alterada")
        else:
            with caminho.open("xb") as saida_arquivo:
                saida_arquivo.write(conteudo)
    with tempfile.NamedTemporaryFile(dir=pasta, suffix=".json.tmp", delete=False) as saida:
        temporario = Path(saida.name)
        saida.write(descricao.model_dump_json(indent=2).encode())
    try:
        temporario.replace(ponteiro)
    finally:
        temporario.unlink(missing_ok=True)
    return versao
