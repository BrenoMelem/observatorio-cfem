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
| As duas cidades somadas de 2015 a 2025, numa linha | `cfem_arrecadada?agrupar=periodo&ano_inicio=2015&ano_fim=2025&municipio_id=1505536&municipio_id=1502152` |
| Quantas vezes a média da RI, do Pará e do Brasil | `cfem_arrecadada?agrupar=ano&agrupar=municipio&comparar_media=com_registro` |
| O mesmo, com os anos de 2015 a 2025 somados | `cfem_arrecadada?agrupar=municipio&comparar_media=com_registro&ano_inicio=2015&ano_fim=2025` |
| O mesmo, por substância | `cfem_arrecadada?agrupar=ano&agrupar=municipio&comparar_media=com_registro&substancia=COBRE` |
| Ranking das autuações por município, de 2015 a 2026 | `cfem_autuada?agrupar=municipio&ano_inicio=2015&ano_fim=2026` |
| Dez maiores titulares autuados | `cfem_autuada?agrupar=titular&limite=10` |
| Pará menos a RI, por destino | `cfem_estimada?agrupar=periodo&agrupar=categoria&base=para&ano_inicio=2022&ano_fim=2025`, campo `resto_da_base` |

Todas começam com `/api/v1/agregacoes/`.

## Parâmetros

- **Indicadores:** `cfem_arrecadada`, `cfem_recebida`, `cfem_estimada`, `cfem_estimada_regra_atual` e `cfem_autuada` ([autuações](#autuações)). Outro indicador responde 404.
- **`agrupar`:** `ano` (padrão), `mes`, `municipio`, `categoria`, `substancia` e `titular`. Repita o parâmetro para combinar. `periodo` soma todos os anos numa linha e não combina com `ano` nem `mes`.
- **Filtros:** `municipio_id`, `substancia` e `titular_id` aceitam repetição. Há também `categoria`, `ano_inicio`, `ano_fim`, `mes_inicio` e `mes_fim`.
- **`tipo_titular`:** `fisica` ou `juridica`, como a ANM classifica o titular (RN-CFE-18), só na `cfem_arrecadada` e na `cfem_autuada`. O valor sem essa classificação fica fora dos dois, e também de `valor_base`; `notas` e `aviso` dizem quanto.
- **`base`:** o denominador de `participacao`, sempre no mesmo período e na mesma categoria.
  - `recorte` (padrão): tudo o que a consulta selecionou.
  - `ri`: o total da RI com os mesmos filtros, menos o de município.
  - `para` e `brasil`: os totais anuais da estimativa pela lei. Só valem para as estimativas, e só há base em ano fechado. Sem agrupar por ano, a base só sai se todos os anos somados forem fechados; uma nota avisa.
- **`comparar_media`:** acrescenta a média por município e quantas vezes o valor é cada uma (RN-CFE-27). A opção é o denominador: `com_registro`, `todos`, `com_registro_sem_foco` ou `todos_sem_foco`. Exige um município por linha, começar em janeiro e, na estimativa, `categoria=municipio`. A média usada depende da consulta ([vezes a média](#vezes-a-média)).
- **`limite`:** só os N maiores de cada período e categoria. A base não muda.
- **Ordem:** por período e categoria e, dentro deles, do maior para o menor valor. Valores iguais saem em ordem de código do município, substância e titular.

Respondem 422 os filtros que não combinam, por exemplo somar categorias diferentes ou pedir titular na CFEM recebida.

## Como ler a resposta

| Campo | O que diz |
| --- | --- |
| `participacao` | percentual de `valor` sobre `valor_base`, com 4 casas; nulo quando não há base |
| `posicao` | a posição pelo valor no mesmo período e categoria; empate tem a mesma posição (1, 1, 3), e `limite` não a muda. Com `base=ri` e agrupado por município, é a posição na RI, mesmo com filtro de município; senão, entre as linhas da consulta. Nula sem agrupar por município, substância ou titular |
| `resto_da_base` | `valor_base` menos `valor` |
| `conferencia` | a pior marca entre as observações somadas (RN-VPU-07); nula se não trazem marca |
| `media_*` e `vezes_media_*` | a média da RI, do Pará, do Brasil e dos mineradores do Pará (`maiores_mineradores_para`) e quantas vezes o valor é cada uma; no ano em aberto, a média vai até o mesmo mês |
| `estado_validacao` | o pior estado entre as observações somadas e as da base |
| `parcial` | algum mês pedido não tem publicação em nenhum município da RI, como no ano em aberto |
| `ultimo_mes` | o último mês publicado na RI no ano mais recente da soma |
| `aviso` | em texto, os meses que faltam e os municípios com meses ausentes |
| `meses_ausentes` | na resposta JSON, a lista de meses que faltam, por ano e município |

Um município sem linha num mês não conta como zero (RN-CFE-07). Um titular que não pagou num mês não é tratado como mês ausente.

## Vezes a média

`comparar_media` escolhe a média publicada que corresponde ao valor da linha:

| Consulta | Média usada |
| --- | --- |
| `agrupar=ano` | a do ano |
| `agrupar=ano` com `mes_fim`, ou ano em aberto | a de janeiro até o mesmo mês |
| sem `ano` em `agrupar` | a dos anos inteiros somados, do primeiro ao último pedido |
| `agrupar=ano` com uma `substancia`, ou com `agrupar=substancia` | a do ano, da mesma substância; só na `cfem_arrecadada` |

- **Vários anos:** a média é a soma do período dividida pelos municípios com registro em algum momento dele, cada um contado uma vez (RN-CFE-27). Não é a soma nem a média das anuais. De 2015 a 2025, no Brasil, são 3.590 municípios.
- **Período com ano em aberto:** a soma e a média vão até o mesmo mês, e a linha sai provisória.
- **Substância:** em `com_registro`, o denominador é o de municípios com registro dela no ano.
- **Respondem 422:** titular, `tipo_titular`, `agrupar=mes`, recorte que não começa em janeiro, `mes_fim` sem `agrupar=ano`, e substância em parte do ano ou em vários anos somados.
- **Mineradores do Pará (RN-TER-09):** `media_maiores_mineradores_para` é a média dos 8 municípios da lista fixa, sem Parauapebas e Canaã dos Carajás. Com `com_registro_sem_foco` e `todos_sem_foco`, é a mesma de `com_registro` e `todos`. Vem nula antes de 2013 e por substância.
- **Campos nulos:** sem a média publicada, `media_*` e `vezes_media_*` vêm nulos. Se o pacote for de uma coleta da CFEM anterior a 28/12/2026, uma nota diz qual indicador falta.

## Autuações

`cfem_autuada` soma cobranças, não receita (RN-CFE-17), e nunca se junta à arrecadada nem à recebida (RN-CFE-02). As diferenças em relação aos outros indicadores:

- **Ano:** o do processo de cobrança (RN-CFE-14, exceção). Não há mês: pedir mês responde 422, `ultimo_mes` vem nulo e `meses_ausentes`, vazio.
- **Participação:** sobre a soma dos municípios da RI nos mesmos anos. Com filtro de município, use `base=ri`; sem ela, a base é só o que foi pedido.
- **Ausência (RN-MOD-10):** ano ou município sem autuação não tem linha. O `aviso` lista o que falta em cada soma, e as `notas`, os anos e municípios que faltam na consulta inteira. Período sem nenhuma autuação responde 200, com `dados` vazio e uma nota. A `obcefem_api` mostra zero.
- **Valor zero ou nulo:** o zero informado tem linha; se a base for zero, `participacao` é nula. O nulo fica fora da soma, e uma nota diz quantos.
- **Ano da coleta:** sai `provisório` e com `parcial` verdadeiro, porque ainda pode receber autuações.
- **Substância e titular:** vêm das linhas de `cfem_autuacao`. Titular é o CPF/CNPJ: matriz e filial são linhas separadas.
- **Centavos (RN-CFE-11):** o pacote guarda valores já arredondados. A soma dos municípios, a das autuações e a linha da RI em `dimensoes` podem diferir em centavos.
- **Poucos eventos:** uma autuação pode decidir o ranking. Em 28/12/2026, as seis de 2026 são 77% do total da RI.
- **`comparar_media`** não vale aqui; as médias estão em `cfem_autuada_media`.

## Casos especiais

- **CFEM recebida em 2013, 2018, 2019, 2022 e 2023:** os meses não são somados, porque faltam meses no arquivo da ANM e, em 2022 e 2023, o mês é o do lançamento (RN-CFE-08). Uma nota avisa, e os meses aparecem ao agrupar por `ano` e `mes`. Com um recorte só de meses presentes, 2013, 2018 e 2019 são somados.
- **CFEM recebida em 2025:** o total sai com `parcial` verdadeiro, sem julho.
- **Estimativa pela lei:** a categoria `uniao` já contém as `uniao.*`; não some as duas.
- **Médias da RI, do Pará e do Brasil (RN-CFE-27):** a série delas não sai desta rota, só a comparação (`comparar_media`). A série está na rota por dimensão, nos indicadores `cfem_arrecadada_media`, `cfem_cota_municipal_media`, `cfem_cota_municipal_regra_atual_media`, nas versões `_acumulada` e `_periodo` e em `cfem_arrecadada_media_substancia` ([pipeline-cfem.md](pipeline-cfem.md)).
- **Posição no Pará e no Brasil:** esta rota só ordena os 12 municípios. A posição estadual e a nacional estão na rota por dimensão, em `cfem_arrecadada_posicao`.

## Valor real (`*_real`)

Todo indicador desta rota aceita o sufixo `_real` e os mesmos filtros: `agregacoes/cfem_arrecadada_real?agrupar=ano&agrupar=municipio`. Cada parcela é corrigida pelo IPCA antes da soma, e só a soma é arredondada (RN-MOD-28, RN-CFE-11).

- **Ano inteiro:** cada ano usa a média do índice no ano. O número é o mesmo de `dimensoes` com `periodicidade=anual` e de `resumos`.
- **Parte do ano, ou agrupado por `mes`:** cada mês usa o seu índice. A soma dos 12 meses não é igual ao ano inteiro.
- **Ano em aberto:** fica fora da soma por ano inteiro, com nota. Use `mes_fim` para somar os meses que já saíram.
- **`comparar_media`:** só com `agrupar=ano` e sem recorte de meses; nos outros casos, 422.
