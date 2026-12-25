# Somas, participação e ranking da CFEM na RI Carajás

A rota `GET /api/v1/agregacoes/{indicador}` soma, na hora, as observações da CFEM já publicadas dos 12 municípios. O front-end usa o resultado como vem, sem calcular (RN-ENT-01). O mesmo caminho com `.csv` baixa as mesmas linhas, com fonte, método e limitações (RN-ENT-05).

Decisões: D1, D2, D4 e D9 do [plano das páginas da CFEM](../adr/plano-paginas-cfem.md) e a exceção de 24/12/2026 da RN-CFE-05.

## O que pedir para cada gráfico

| Gráfico | Consulta |
| --- | --- |
| Total da RI por ano | `cfem_arrecadada` |
| Ranking e participação dos municípios em 2025 | `cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2025&ano_fim=2025` |
| Todos os anos de janeiro a junho | `cfem_arrecadada?mes_fim=6` |
| Peso de Parauapebas e Canaã na RI | `cfem_arrecadada?municipio_id=1505536&municipio_id=1502152&base=ri` |
| Substâncias de um município | `cfem_arrecadada?agrupar=substancia&municipio_id=1504208` |
| Dez maiores titulares por ano | `cfem_arrecadada?agrupar=ano&agrupar=titular&limite=10` |
| Mapa de calor | `cfem_arrecadada?agrupar=ano&agrupar=mes&agrupar=municipio` |
| Peso das duas cidades na cota do Pará | `cfem_estimada?categoria=estado&municipio_id=1505536&municipio_id=1502152&base=para` |
| Peso das duas na parcela dos afetados | a mesma, com `categoria=afetados` |

Todas começam com `/api/v1/agregacoes/`.

## Parâmetros

- **Indicadores:** `cfem_arrecadada`, `cfem_recebida`, `cfem_estimada` e `cfem_estimada_regra_atual`. Outro indicador responde 404.
- **`agrupar`:** `ano` (padrão), `mes`, `municipio`, `categoria`, `substancia` e `titular`. Repita o parâmetro para combinar.
- **Filtros:** `municipio_id`, `substancia` e `titular_id` aceitam repetição. Há também `categoria`, `ano_inicio`, `ano_fim`, `mes_inicio` e `mes_fim`.
- **`base`:** o denominador de `participacao`, sempre no mesmo período e na mesma categoria.
  - `recorte` (padrão): tudo o que a consulta selecionou.
  - `ri`: o total da RI com os mesmos filtros, menos o de município.
  - `para` e `brasil`: os totais anuais da estimativa pela lei. Só valem para as estimativas, e só há base em ano fechado.
- **`limite`:** só os N maiores de cada período e categoria. A base não muda.
- **Ordem:** por período e categoria e, dentro deles, do maior para o menor valor.

Respondem 422 os filtros que não combinam, por exemplo somar categorias diferentes ou pedir titular na CFEM recebida.

## Como ler a resposta

| Campo | O que diz |
| --- | --- |
| `participacao` | percentual de `valor` sobre `valor_base`, com 4 casas; nulo quando não há base |
| `estado_validacao` | o pior estado entre as observações somadas e as da base |
| `parcial` | algum mês pedido não tem publicação em nenhum município da RI, como no ano em aberto |
| `ultimo_mes` | o último mês publicado na RI no ano mais recente da soma |
| `aviso` | em texto, os meses que faltam e os municípios com meses ausentes |
| `meses_ausentes` | na resposta JSON, a lista de meses que faltam, por ano e município |

Um município sem linha num mês não conta como zero (RN-CFE-07). Um titular que não pagou num mês não é tratado como mês ausente.

## Casos especiais

- **CFEM recebida em 2013, 2018, 2019, 2022 e 2023:** os meses não são somados, porque faltam meses no arquivo da ANM e, em 2022 e 2023, o mês é o do lançamento (RN-CFE-08). Uma nota avisa, e os meses aparecem ao agrupar por `ano` e `mes`. Com um recorte só de meses presentes, 2013, 2018 e 2019 são somados.
- **CFEM recebida em 2025:** o total sai com `parcial` verdadeiro, sem julho.
- **Estimativa pela lei:** a categoria `uniao` já contém as `uniao.*`; não some as duas.
- **Médias da RI, do Pará e do Brasil (RN-CFE-27):** não saem desta rota. Estão na rota por dimensão, nos indicadores `cfem_arrecadada_media`, `cfem_cota_municipal_media`, `cfem_cota_municipal_regra_atual_media` e nas versões `_acumulada` ([pipeline-cfem.md](pipeline-cfem.md)).
