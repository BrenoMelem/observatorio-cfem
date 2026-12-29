"""CLI que atualiza as referências oficiais da ANM usadas pela validação da CFEM (RN-VPU-07, RN-CFE-12).

Uso (da raiz):
    python -m observatorio.referencias --pasta data/evidencias-anm \\
        --mensal data/referencia-cfem-mensal-anm.json --nacional data/referencia-cfem-nacional-anm.json \\
        --distribuicao-mensal data/referencia-cfem-recebida-mensal-anm.json \\
        --distribuicao-nacional data/referencia-cfem-recebida-nacional-anm.json

Com `--distribuicao-mensal` e `--distribuicao-nacional` (decisão de 19/12/2026), captura também as páginas da
distribuição, que conferem a CFEM recebida: a do Pará por município e mês (`anm-distribuicao-pa-AAAA.html.gz`,
de 2008 em diante, porque em 2007 o arquivo da ANM fica 7% abaixo da página nacional) e a nacional, uma página
com todos os anos (`anm-distribuicao-brasil.html.gz`). Cada par (arrecadação ou distribuição) pode ser pedido
sozinho.

Captura, ano a ano, as tabelas da ANM Extra e compara com a referência versionada. Um ano cujos valores
não mudaram fica como está, com a captura e o SHA-256 antigos; só um ano com célula nova, valor
alterado ou célula removida ganha captura e referência novas. A mudança não é aplicada à produção aqui:
o workflow abre um PR para revisão humana (decisão do mantenedor de 25/11/2026). No ano corrente entram
só os meses já fechados, e o total nacional só existe para ano fechado (RN-CFE-06, RN-CFE-12).
"""

import argparse
import json
import os
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import cast

from observatorio import config
from observatorio.fontes.referencia_anm import (
    URL_DISTRIBUICAO_NACIONAL,
    Pagina,
    ReferenciaMensal,
    ReferenciaNacional,
    baixar,
    referencia_nacional,
    referencias_distribuicao_nacionais,
    referencias_municipais,
    url_distribuicao_municipal,
    url_municipal,
    url_nacional,
)

PRIMEIRO_ANO = 2004  # 2003 não tem janeiro a abril no arquivo nacional (registro de 25/11/2026)
PRIMEIRO_ANO_DISTRIBUICAO = 2008
"""O arquivo de distribuição começa em 2007, mas nesse ano soma 7% menos que a página nacional (nota de evidência
de 19/12/2026 em RN-CFE-10); com referência, 2007 reprovaria o lote no controle de RN-CFE-12."""


@dataclass
class Resumo:
    """O que mudou em relação à referência versionada; vazio quando nada mudou."""

    anos_atualizados: list[str] = field(default_factory=list)
    celulas_novas: list[str] = field(default_factory=list)
    valores_alterados: list[str] = field(default_factory=list)
    celulas_removidas: list[str] = field(default_factory=list)
    capturas: dict[Path, bytes] = field(default_factory=dict, repr=False)

    @property
    def mudou(self) -> bool:
        return bool(self.anos_atualizados)

    def markdown(self) -> str:
        linhas = [
            f"- Anos com captura nova: {', '.join(self.anos_atualizados) or 'nenhum'}",
            f"- Células novas: {len(self.celulas_novas)}",
            f"- Valores alterados: {len(self.valores_alterados)}",
            f"- Células removidas: {len(self.celulas_removidas)}",
        ]
        for titulo, itens in (
            ("Valores alterados (revisar com atenção)", self.valores_alterados),
            ("Células removidas", self.celulas_removidas),
        ):
            if itens:
                linhas += ["", f"### {titulo}", "", *(f"- {i}" for i in itens[:200])]
        return "\n".join(linhas) + "\n"


def _valores_mensais(referencias: Sequence[ReferenciaMensal]) -> dict[str, str]:
    return {f"{r['municipio_id']}:{r['ano']}:{r['mes']:02d}": r["valor"] for r in referencias}


def _valores_nacionais(referencias: Sequence[ReferenciaNacional]) -> dict[str, str]:
    return {f"Brasil:{r['ano']}": r["valor"] for r in referencias}


def _comparar(antes: dict[str, str], depois: dict[str, str], resumo: Resumo) -> bool:
    """Registra no resumo as diferenças de um ano; devolve se houve alguma."""
    if antes == depois:
        return False
    resumo.celulas_novas += sorted(depois.keys() - antes.keys())
    resumo.celulas_removidas += sorted(antes.keys() - depois.keys())
    resumo.valores_alterados += [
        f"{k}: {antes[k]} → {depois[k]}"
        for k in sorted(antes.keys() & depois.keys())
        if antes[k] != depois[k]
    ]
    return True


def atualizar(
    pasta: Path,
    mensais: list[ReferenciaMensal],
    nacionais: list[ReferenciaNacional],
    hoje: date,
    obter: Callable[[str], Pagina],
    primeiro_ano: int = PRIMEIRO_ANO,
    *,
    gravar_capturas: bool = True,
) -> tuple[list[ReferenciaMensal], list[ReferenciaNacional], Resumo]:
    """RN-VPU-07: refaz as referências dos anos que mudaram; os demais ficam intactos."""
    resumo = Resumo()
    consultado_em = hoje.isoformat()
    novas_mensais = [r for r in mensais if not primeiro_ano <= r["ano"] <= hoje.year]
    novas_nacionais = [r for r in nacionais if not primeiro_ano <= r["ano"] <= hoje.year]
    for ano in range(primeiro_ano, hoje.year + 1):
        ate_mes = hoje.month - 1 if ano == hoje.year else 12
        atuais_m = [r for r in mensais if r["ano"] == ano]
        if ate_mes > 0:
            pagina = obter(url_municipal(ano))
            capturadas = referencias_municipais(pagina, ano, consultado_em, ate_mes)
            if _comparar(_valores_mensais(atuais_m), _valores_mensais(capturadas), resumo):
                resumo.capturas[pasta / f"anm-pa-{ano}.html.gz"] = pagina.comprimido
                resumo.anos_atualizados.append(f"PA {ano}")
                atuais_m = capturadas
        novas_mensais += atuais_m
        atuais_n = [r for r in nacionais if r["ano"] == ano]
        if ano < hoje.year:
            pagina = obter(url_nacional(ano))
            capturada = [referencia_nacional(pagina, ano, consultado_em)]
            if _comparar(_valores_nacionais(atuais_n), _valores_nacionais(capturada), resumo):
                resumo.capturas[pasta / f"anm-brasil-{ano}.html.gz"] = pagina.comprimido
                resumo.anos_atualizados.append(f"Brasil {ano}")
                atuais_n = capturada
        novas_nacionais += atuais_n
    novas_mensais.sort(key=lambda r: (r["ano"], r["municipio_id"], r["mes"]))
    novas_nacionais.sort(key=lambda r: r["ano"])
    if gravar_capturas:
        _gravar_artefatos(resumo.capturas)
    return novas_mensais, novas_nacionais, resumo


def atualizar_distribuicao(
    pasta: Path,
    mensais: list[ReferenciaMensal],
    nacionais: list[ReferenciaNacional],
    hoje: date,
    obter: Callable[[str], Pagina],
    primeiro_ano: int = PRIMEIRO_ANO_DISTRIBUICAO,
    resumo: Resumo | None = None,
    *,
    gravar_capturas: bool = True,
) -> tuple[list[ReferenciaMensal], list[ReferenciaNacional], Resumo]:
    """RN-VPU-07, RN-CFE-12 (decisão de 19/12/2026): as referências da CFEM recebida, só onde os valores mudaram.

    A página municipal é uma por ano, como na arrecadação. A nacional é uma só, com todos os anos: os totais
    dos anos fechados são comparados juntos, e qualquer mudança regrava a captura e todas as referências
    nacionais, que passam a citar o SHA-256 novo. O ano corrente (aberto) não entra.
    """
    resumo = resumo or Resumo()
    consultado_em = hoje.isoformat()
    novas_mensais = [r for r in mensais if not primeiro_ano <= r["ano"] <= hoje.year]
    for ano in range(primeiro_ano, hoje.year + 1):
        ate_mes = hoje.month - 1 if ano == hoje.year else 12
        atuais = [r for r in mensais if r["ano"] == ano]
        if ate_mes > 0:
            pagina = obter(url_distribuicao_municipal(ano))
            capturadas = referencias_municipais(pagina, ano, consultado_em, ate_mes, distribuicao=True)
            antes = {f"distribuicao:{k}": v for k, v in _valores_mensais(atuais).items()}
            depois = {f"distribuicao:{k}": v for k, v in _valores_mensais(capturadas).items()}
            if _comparar(antes, depois, resumo):
                resumo.capturas[pasta / f"anm-distribuicao-pa-{ano}.html.gz"] = pagina.comprimido
                resumo.anos_atualizados.append(f"Distribuição PA {ano}")
                atuais = capturadas
        novas_mensais += atuais
    pagina = obter(URL_DISTRIBUICAO_NACIONAL)
    capturadas_n = referencias_distribuicao_nacionais(pagina, consultado_em, range(primeiro_ano, hoje.year))
    antes_n = {f"distribuicao:{k}": v for k, v in _valores_nacionais(nacionais).items()}
    depois_n = {f"distribuicao:{k}": v for k, v in _valores_nacionais(capturadas_n).items()}
    novas_nacionais = nacionais
    if _comparar(antes_n, depois_n, resumo):
        resumo.capturas[pasta / "anm-distribuicao-brasil.html.gz"] = pagina.comprimido
        resumo.anos_atualizados.append("Distribuição Brasil")
        novas_nacionais = capturadas_n
    novas_mensais.sort(key=lambda r: (r["ano"], r["municipio_id"], r["mes"]))
    if gravar_capturas:
        _gravar_artefatos(resumo.capturas)
    return novas_mensais, sorted(novas_nacionais, key=lambda r: r["ano"]), resumo


def _temporario(destino: Path, conteudo: bytes) -> Path:
    with NamedTemporaryFile(dir=destino.parent, delete=False, suffix=".tmp") as arquivo:
        caminho = Path(arquivo.name)
        try:
            arquivo.write(conteudo)
            arquivo.close()
        except OSError:
            arquivo.close()
            caminho.unlink(missing_ok=True)
            raise
    return caminho


def _gravar_artefatos(arquivos: dict[Path, bytes]) -> None:
    """RN-VPU-07: prepara referências e evidências juntas, com restauração se uma troca falhar."""
    preparados: dict[Path, Path] = {}
    anteriores: dict[Path, Path | None] = {}
    trocados: list[Path] = []
    try:
        for destino, conteudo in arquivos.items():
            preparados[destino] = _temporario(destino, conteudo)
            anteriores[destino] = _temporario(destino, destino.read_bytes()) if destino.exists() else None
        for destino, arquivo in preparados.items():
            os.replace(arquivo, destino)
            trocados.append(destino)
    except OSError:
        for destino in reversed(trocados):
            anterior = anteriores[destino]
            if anterior is None:
                destino.unlink()
            else:
                os.replace(anterior, destino)
        raise
    finally:
        for temporario in (*preparados.values(), *anteriores.values()):
            if temporario is not None:
                temporario.unlink(missing_ok=True)


def _ler_json(caminho: Path) -> list[dict[str, object]]:
    """Referências versionadas; arquivo ainda inexistente começa vazio (primeira captura)."""
    if not caminho.exists():
        return []
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(dados, list):
        raise TypeError(f"Referências inválidas em {caminho}")
    return dados


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--pasta", type=Path, required=True, help="Pasta das capturas .html.gz")
    parser.add_argument("--mensal", type=Path, help="Arrecadação: referência mensal por município (JSON)")
    parser.add_argument("--nacional", type=Path, help="Arrecadação: totais nacionais anuais (JSON)")
    parser.add_argument(
        "--distribuicao-mensal", type=Path, help="CFEM recebida: referência mensal por município (JSON)"
    )
    parser.add_argument(
        "--distribuicao-nacional", type=Path, help="CFEM recebida: totais nacionais anuais (JSON)"
    )
    parser.add_argument("--resumo", type=Path, help="Grava o resumo das mudanças em Markdown (corpo do PR)")
    parser.add_argument("--hoje", type=date.fromisoformat, default=date.today(), help="Data de referência")
    args = parser.parse_args()
    arrecadacao = (args.mensal, args.nacional)
    distribuicao = (args.distribuicao_mensal, args.distribuicao_nacional)
    for par, nome in ((arrecadacao, "--mensal e --nacional"), (distribuicao, "--distribuicao-*")):
        if (par[0] is None) != (par[1] is None):
            parser.error(f"{nome} vêm juntos")
    if arrecadacao[0] is None and distribuicao[0] is None:
        parser.error(
            "informe --mensal e --nacional, --distribuicao-mensal e --distribuicao-nacional, ou os dois"
        )
    certificado = config.carregar().certificado_anm

    def obter(url: str) -> Pagina:
        time.sleep(1)  # uma requisição por vez: o servidor da ANM é público e lento
        return baixar(url, certificado)

    resumo = Resumo()
    gravar: list[tuple[Path, list[ReferenciaMensal] | list[ReferenciaNacional]]] = []
    try:
        args.pasta.mkdir(parents=True, exist_ok=True)
        if args.mensal is not None and args.nacional is not None:
            mensais = json.loads(args.mensal.read_text(encoding="utf-8"))
            nacionais = json.loads(args.nacional.read_text(encoding="utf-8"))
            novas_m, novas_n, resumo_arrecadacao = atualizar(
                args.pasta, mensais, nacionais, args.hoje, obter, gravar_capturas=False
            )
            if resumo_arrecadacao.mudou:
                gravar += [(args.mensal, novas_m), (args.nacional, novas_n)]
            resumo = resumo_arrecadacao
        if args.distribuicao_mensal is not None and args.distribuicao_nacional is not None:
            antes = len(resumo.anos_atualizados)
            dist_m, dist_n, resumo = atualizar_distribuicao(
                args.pasta,
                cast(list[ReferenciaMensal], _ler_json(args.distribuicao_mensal)),
                cast(list[ReferenciaNacional], _ler_json(args.distribuicao_nacional)),
                args.hoje,
                obter,
                resumo=resumo,
                gravar_capturas=False,
            )
            if len(resumo.anos_atualizados) > antes:
                gravar += [(args.distribuicao_mensal, dist_m), (args.distribuicao_nacional, dist_n)]
        arquivos = {
            **resumo.capturas,
            **{
                caminho: (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
                for caminho, dados in gravar
            },
        }
        if args.resumo:
            arquivos[args.resumo] = resumo.markdown().encode("utf-8")
        _gravar_artefatos(arquivos)
    except (OSError, TypeError, ValueError) as erro:
        print(json.dumps({"situacao": "falhou", "erro": str(erro)}, ensure_ascii=False))
        return 1
    print(
        json.dumps(
            {
                "situacao": "mudou" if resumo.mudou else "sem_mudanca",
                "anos_atualizados": resumo.anos_atualizados,
                "celulas_novas": len(resumo.celulas_novas),
                "valores_alterados": len(resumo.valores_alterados),
                "celulas_removidas": len(resumo.celulas_removidas),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
