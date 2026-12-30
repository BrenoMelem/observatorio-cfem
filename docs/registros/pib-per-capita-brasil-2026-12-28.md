# PIB per capita do Brasil: primeira execução, 28/12/2026

Primeiro cálculo de `pib_per_capita_brasil` (RN-IND-09, RN-MOD-18), numa máquina local, com os dados reais do IBGE. Os guias dizem como rodar: [população](../guias/pipeline-populacao.md) e [PIB](../guias/pipeline-pib.md).

## Valores

PIB do Brasil (SIDRA 5938) dividido pela população do Brasil da RN-IND-12, em R$ correntes por habitante. As duas últimas colunas são o PIB per capita das Contas Nacionais (SIDRA 6784) e quanto o valor publicado difere dele.

| Ano | População do Brasil | PIB per capita | Contas Nacionais | Diferença |
| --- | --- | --- | --- | --- |
| 2010 | sem estimativa | ausente | 19.953,10 | |
| 2011 | 192.379.287 | 22.748,72 | 22.310,49 | +1,96% |
| 2012 | não confere | ausente | 24.357,57 | |
| 2013 | 201.032.714 | 26.521,15 | 26.761,66 | -0,90% |
| 2014 | 202.768.562 | 28.500,24 | 28.778,07 | -0,97% |
| 2015 | 204.450.049 | 29.326,42 | 29.623,01 | -1,00% |
| 2016 | 206.081.432 | 30.421,61 | 30.751,45 | -1,07% |
| 2017 | 207.660.929 | 31.712,65 | 32.091,26 | -1,18% |
| 2018 | 208.494.900 | 33.593,82 | 33.913,60 | -0,94% |
| 2019 | 210.147.125 | 35.161,70 | 35.541,76 | -1,07% |
| 2020 | 211.755.692 | 35.935,74 | 36.381,01 | -1,22% |
| 2021 | 213.317.639 | 42.247,52 | 42.893,92 | -1,51% |
| 2022 | 203.062.512 | 49.638,29 | 47.802,24 | +3,84% |
| 2023 | 203.080.756 | 53.886,67 | 51.693,92 | +4,24% |

A diferença vem só da população. O PIB é o mesmo nas duas publicações, em todos os anos, no arredondamento de R$ 1 milhão. As Contas Nacionais usam a projeção revista da população: 211,7 milhões em 2023, contra 203,1 milhões na relação enviada ao TCU.

## Conferência

- **Valor publicado pelo IBGE:** a apresentação "Produto Interno Bruto dos Municípios: 2023" traz R$ 53.886,67 para o Brasil, igual ao calculado. Os outros anos não foram conferidos com uma publicação que traga o valor pronto.
- **Denominador:** a base do PIB dos Municípios traz PIB e PIB per capita de todos os municípios. A divisão devolve a população que o IBGE usou. Somada no Brasil, ela difere da nossa em até 2 pessoas em 2011 e de 2015 a 2023. Em 2013 são 30.075 pessoas a mais na base, e em 2014, 30.954 (0,015%).
- **População estimada:** o total do Brasil no SIDRA é igual à soma de todos os municípios da tabela oficial em 18 dos 22 anos. Nos outros quatro, fica fora:

| Ano | Total do Brasil no SIDRA | Soma dos municípios na tabela oficial | Diferença |
| --- | --- | --- | --- |
| 2004 | 181.569.056 | 181.581.024 | 11.968 |
| 2008 | 189.605.006 | 189.612.814 | 7.808 |
| 2009 | 191.480.630 | 191.506.729 | 26.099 (Uruará, com população definida por decisão judicial) |
| 2012 | 193.904.015 | 193.946.886 | 42.871 |

- **2012:** a soma dos municípios no próprio SIDRA também dá 193.946.886, o total que o IBGE traz na série enviada ao TCU. A base do PIB implica 193.976.529 pessoas, a soma da edição do Diário Oficial de 28/08/2012 (193.976.530). Com qualquer uma das três populações, o PIB per capita de 2012 ficaria entre R$ 24.821 e R$ 24.831.
- **Conta:** um script à parte, sem o código do produto, refez os 12 valores a partir das respostas brutas do IBGE. São iguais aos que a API devolve.

## Efeito no que já existia

- **Linhas dos municípios:** as 288 da população são iguais às do parcial de produção de 28/12/2026, salvo a data da coleta. Entram 20 linhas do Brasil: 18 em `populacao_estimada` e 2 em `populacao_censitaria`.
- **Pacote com a população nova:** 114 indicadores. Nos 113 anteriores, nenhum valor mudou; em 14 deles, os da população e os que a usam, muda a data da coleta, e os dois da população ganham as linhas do Brasil.
- **Pacote com a população antiga:** os 113 arquivos são idênticos aos de referência, e `pib_per_capita_brasil` não sai.
- **API:** o indicador sai no JSON e no CSV da dimensão econômica, com 14 linhas (12 com valor), e o filtro de município o esconde.

## Teste do workflow

Em 28/12/2026 (horário de Brasília), numa branch de teste, com Releases de prefixo próprio (`teste-g-`), que a montagem de produção não lê:

- **Primeira execução** ([52412732859](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52412732859)): partiu do parcial de produção, viu a mudança, publicou e montou o pacote com os outros parciais de produção. `pib_per_capita_brasil` é igual ao da execução local. Dos 94 indicadores do pacote em produção, 93 ficaram iguais, salvo a data da coleta; `percentual_na_receita_corrente` mudou o nome da categoria `demais`, pelo PR #130, ainda sem merge. Nenhuma issue foi aberta.
- **Segunda execução** ([52412976338](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52412976338)): `sem_mudanca`, sem publicar nem montar.

## Conferência informativa (acréscimo de 28/12/2026)

Depois da execução acima, o mantenedor decidiu que a conferência do PIB per capita do Brasil é informativa (RN-VPU-07). O total do Brasil que diverge da soma dos municípios continua fora de `populacao_estimada`, mas vai para o relatório da população, e a montagem o usa com a marca `divergente`. O efeito é um só: 2012 passa de ausente a R$ 24.830,64, com 193.904.015 pessoas. 2010 continua ausente, e os demais anos não mudam. A mudança só aparece em produção depois de uma nova coleta da população.

## Acréscimo de 30/12/2026: população do Brasil em indicadores próprios

O mantenedor decidiu separar a população do Brasil da dos municípios (RN-IND-12). As 18 linhas do Brasil descritas acima em `populacao_estimada` passam a `populacao_estimada_brasil`, e as 2 de `populacao_censitaria`, a `populacao_censitaria_brasil`. A conferência, os valores e o PIB per capita do Brasil não mudam.
