# Desempenho da API: medição da etapa 3 (validação), 09/12/2026

**O que é:** medição das opções da etapa 3 do [plano de desempenho da API](../adr/plano-desempenho-api.md), feita para a decisão do mantenedor de 09/12/2026 (etapa descartada; D2 = manter a validação completa). Pacote local `output/observatorio/publicado`, 155.089 observações, commit `63d3b27`. Reproduzido em 09/12/2026, duas rodadas.

## Resultados

| Medida | Rodada 1 | Rodada 2 |
| --- | --- | --- |
| `indicadores_publicados` inteiro (ler, converter, validar e conferir) | 4,57 s | 4,36 s |
| Converter as linhas do polars (`iter_rows`) | 1,11 s | 1,18 s |
| Converter com `to_dicts` | 1,11 s | 1,09 s |
| Validar linha a linha (`Observacao.model_validate`, como hoje) | 3,28 s | 2,88 s |
| Validar em lote (`TypeAdapter(list[Observacao])`, etapa 3a) | 3,52 s | 2,72 s |

Numa terceira execução, separando as partes: `model_validate` de todas as linhas levou 2,82 s; só o validador `conferir_valor`, chamado de novo sobre os objetos prontos, 0,37 s; e criar os objetos sem validar (`model_construct`), 3,44 s.

## Leitura

- O custo está em criar os objetos Python, e não em validá-los: criar sem validar não foi mais rápido.
- A validação em lote ficou dentro do ruído e deu objetos iguais aos da validação linha a linha. O ganho de ~6,8 para ~5,2 s da sessão de diagnóstico ([registro](desempenho-api-2026-12-09.md)) não se reproduziu.
- Conferir as regras no polars e criar os objetos com `model_construct` (etapa 3b) não ganharia nada, pela mesma razão.

## Roteiro usado

Rodado com `OBS_PUBLICADO_DIR=output/observatorio/publicado uv run --project backend python -I <roteiro>.py`:

```python
"""Compara, no pacote real, a validação linha a linha com a validação em lote (TypeAdapter)."""
import io, time
import polars as pl
from pydantic import TypeAdapter
from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.repositories.publicacao import resolver_pacote, indicadores_publicados

pasta, desc = resolver_pacote()
t = time.perf_counter(); obs = indicadores_publicados(pasta, desc); total = time.perf_counter() - t
tabelas = [pl.read_parquet(io.BytesIO((pasta / i.arquivo).read_bytes())) for i in desc.indicadores.values()]
t = time.perf_counter(); linhas = [r for tb in tabelas for r in tb.iter_rows(named=True)]; t_iter = time.perf_counter() - t
t = time.perf_counter(); dicts = [r for tb in tabelas for r in tb.to_dicts()]; t_dicts = time.perf_counter() - t
t = time.perf_counter(); a = [Observacao.model_validate(r) for r in linhas]; t_uma = time.perf_counter() - t
ad = TypeAdapter(list[Observacao])
t = time.perf_counter(); b = ad.validate_python(dicts); t_lote = time.perf_counter() - t
print(f"observações {len(obs)} | indicadores_publicados inteiro {total:.2f}s")
print(f"iter_rows {t_iter:.2f}s | to_dicts {t_dicts:.2f}s")
print(f"validação linha a linha {t_uma:.2f}s | em lote {t_lote:.2f}s | iguais: {a == b}")
```

Para separar as partes:

```python
"""Separa o custo da validação do pydantic: núcleo (tipos) e o validador `conferir_valor`."""
import io, time
import polars as pl
from observatorio.api.dtos.publicacao import Observacao
from observatorio.api.repositories.publicacao import resolver_pacote

pasta, desc = resolver_pacote()
linhas = [r for i in desc.indicadores.values() for r in pl.read_parquet(io.BytesIO((pasta / i.arquivo).read_bytes())).iter_rows(named=True)]
t = time.perf_counter(); obs = [Observacao.model_validate(r) for r in linhas]; t_total = time.perf_counter() - t
t = time.perf_counter()
for o in obs: o.conferir_valor()
t_conf = time.perf_counter() - t
t = time.perf_counter(); _ = [Observacao.model_construct(**r) for r in linhas]; t_constr = time.perf_counter() - t
print(f"model_validate total {t_total:.2f}s | só conferir_valor {t_conf:.2f}s | model_construct (sem validar) {t_constr:.2f}s")
```
