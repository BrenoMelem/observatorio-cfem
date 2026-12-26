# População do IBGE e valores por habitante em 26/12/2026

Primeira execução do pipeline da população no produto ([guia](../guias/pipeline-populacao.md); RN-FNT-01, RN-IND-12), numa máquina local, com as origens reais.

## Conferência com as tabelas oficiais (RN-VPU-07)

O agregado 6579 tem 22 anos (2001 a 2006, 2008, 2009, 2011 a 2021 e 2024 a 2026) e valor para os 12 municípios em todos. Cada ano foi comparado com a relação municipal publicada pelo IBGE no FTP (Diário Oficial ou TCU):

| Anos | Resultado |
| --- | --- |
| 21 anos, todos menos 2011 | iguais nos 12 municípios em todas as edições lidas |
| 2011 | igual nos 12 na edição enviada ao TCU, a usada como referência; na do Diário Oficial, cinco municípios têm uma pessoa a menos (Bom Jesus do Tocantins, Canaã dos Carajás, Curionópolis, Eldorado do Carajás e Parauapebas) |

Nenhum ano ficou fora. A referência, com URL, edição e SHA-256 de cada tabela, é `data/referencia-populacao-ibge.json`.

## O denominador de 2022 e 2023 (RN-IND-12)

| Município | Censo 2022, 1ª apuração (28/06/2023) | Censo 2022, 2ª apuração (27/10/2023) | Relação de 2023 (TCU) |
| --- | ---: | ---: | ---: |
| Marabá | 266.536 | 266.533 | 266.533 |
| Parauapebas | 266.424 | 267.836 | 267.836 |
| São João do Araguaia | 13.465 | 13.664 | 13.664 |

Nos outros nove, as três são iguais. A população implícita na base oficial do PIB dos Municípios (PIB ÷ PIB per capita) é a da 1ª apuração em 2022 e a da relação em 2023, nos 12 municípios de cada ano. O produto usa essas duas.

## Execução de ponta a ponta

1. A coleta aprovou 288 observações: 264 de `populacao_estimada` e 24 de `populacao_censitaria`. A segunda, com `--somente-se-mudou`, terminou em `sem_mudanca`.
2. O pacote foi montado com os parciais das Releases `fonte-cfem-2026-12-24-1532`, `fonte-siconfi-2026-12-10-0314`, `fonte-pib-2026-12-08-0130` e `fonte-pinksheet-2026-12-08-0130`. A CFEM recebida não tinha parcial publicado; foi coletada localmente do bruto da Release `anm-2026-12-24-1529`.
3. Um cálculo à parte, direto dos parquets, reproduziu todos os valores por habitante.
4. A API local serviu os indicadores em JSON e CSV, com o mesmo número de linhas nos dois.

| Indicador | Linhas | Municípios e anos com valor | Municípios e anos na origem |
| --- | ---: | ---: | ---: |
| `cfem_arrecadada_por_habitante` | 93 (6 ausentes) | 87 | 162, contando anos sem os 12 meses validados |
| `cfem_recebida_por_habitante` | 58 (3 ausentes) | 53 | 148, contando anos sem os 12 meses validados |
| `despesa_funcao_empenhada_por_habitante` | 2.405 | 44 | 44 |
| `despesa_funcao_liquidada_por_habitante` | 2.484 | 45 | 45 |
| `despesa_funcao_paga_por_habitante` | 3.094 | 57 | 57 |
| `investimento_pago_por_habitante` | 144 | 144 | 144 |

As linhas ausentes são de 2007 e 2010, anos sem população do IBGE.

| Município | Ano | CFEM arrecadada por habitante (R$) | Despesa paga total por habitante (R$) | Investimento pago por habitante (R$) |
| --- | ---: | ---: | ---: | ---: |
| Canaã dos Carajás | 2023 | 13.538,21 | 18.763,80 | 4.915,62 |
| Canaã dos Carajás | 2025 | 13.942,66 | 18.068,43 | 1.950,87 |
| Parauapebas | 2023 | 4.453,66 | 9.931,22 | 1.870,88 |
| Parauapebas | 2025 | 3.607,09 | 7.909,00 | 982,64 |

Em Canaã dos Carajás a CFEM arrecadada por habitante cai de 47.490,99 em 2021 para 13.760,80 em 2022. Parte da queda vem do denominador, que passa de 39.103 (estimativa) para 77.079 pessoas (Censo): é a quebra que o `aviso` marca.
