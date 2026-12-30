# Linhas do Brasil nas finanças: diagnóstico e teste, 28/12/2026

Investimento e despesa por função por habitante e composição das receitas correntes do Brasil (RN-ENT-12, RN-MOD-18). O ciclo nacional completo **não foi rodado**: os números abaixo vêm de uma amostra, do ciclo de dezembro (versão 2) e de um teste com 17 municípios. O guia é o [pipeline-siconfi.md](../guias/pipeline-siconfi.md).

## Cobertura da DCA por ano

Amostra de 170 municípios sorteados entre os 5.570 (3%). População de cada ano; em 2022 e 2023, a de 2021.

| Ano | Municípios com DCA | Parte da população da amostra |
| --- | --- | --- |
| 2013 | 166 de 170 | 98,8% |
| 2014 | 159 | 90,9% |
| 2015 | 163 | 98,6% |
| 2016 | 164 | 98,2% |
| 2017 | 167 | 99,3% |
| 2018 | 169 | 99,9% |
| 2019 | 168 | 98,9% |
| 2020 a 2025 | 167 a 170 | 99,3% a 100% |

- Nenhum ano antigo é muito incompleto. O pior é 2014.
- Os 40 maiores municípios, com 28,5% da população e sem contar Brasília, têm a DCA de todos os anos de 2013 a 2018 (consulta à API na mesma data).
- De 2019 em diante, o ciclo de dezembro, que é nacional, confirma: mais de 99% dos municípios.

## Custo do ciclo

| | Ciclo de dezembro (versão 2) | Ciclo novo (versão 3), estimado |
| --- | --- | --- |
| Consultas | 148 mil | 259 mil |
| Tempo | 19,7 h, em 5 execuções | 26 a 35 h, em 7 a 9 execuções |

A estimativa usa 5.570 municípios × 13 anos × 3 anexos, mais as consultas à MSC do ciclo de dezembro. O ritmo foi de 2,1 consultas por segundo em dezembro e de 2,8 na amostra (6.557 consultas). Com uma execução de 4 h por dia, o ciclo completa entre os dias 7 e 9. Se for preciso antes, duas execuções por dia o completam por volta do dia 5.

Não há caminho mais barato automatizável: a API exige o código do município, e a exportação nacional do Finbra, no site do SICONFI, pede captcha.

## Investimento por habitante, desde 2019

O ciclo de dezembro já guardava o investimento de cada município de fora do Pará. Com o do Pará, da coleta do SICONFI, sai a série quase completa:

| Ano | Municípios | Parte da população | R$ por habitante |
| --- | --- | --- | --- |
| 2019 | 5.543 | 99,8% | 161,02 |
| 2020 | 5.546 | 99,8% | 242,04 |
| 2021 | 5.559 | 99,9% | 187,77 |
| 2022 | 5.557 | 99,9% | 357,55 |
| 2023 | 5.558 | 99,9% | 445,79 |
| 2024 | 5.545 | 99,8% | 566,27 |
| 2025 | 5.515 | 99,4% | 394,60 |

São valores de teste, não publicados. O ciclo novo pode mudá-los, se algum município corrigir a declaração.

## Efeito das escolhas

- **Função sem linha como zero (RN-MOD-10).** A soma das funções fecha com o total em todos os 4.650 a 4.690 municípios por ano medidos de 2019 a 2025. Na amostra, só 2 municípios não têm o fechamento, os dois em 2013. O efeito é quase nulo nas funções que todos declaram (saúde e educação: 0,0% em 2024) e grande nas outras. Sem o zero, a despesa paga por habitante de 2024 seria 24% maior em segurança pública, 33% maior em agricultura e quase o triplo no Judiciário (13,05 contra 37,99).
- **Base comum da composição.** Por falta de alguma parte, sem contar a CFEM, ficam fora de 0 a 13 municípios por ano entre os 101 a 244 medidos; a CFEM tira até 8 a mais, em 2020. A base guarda de 95,2% a 100% da receita, e mais de 99% desde 2020. Contra a conta item por item, a maior diferença é de 0,7 ponto percentual (FPM em 2014) e, desde 2020, de 0,1 ponto.
- **CFEM zero para quem não é candidato.** De 40 municípios nessa condição, com a MSC de dezembro de 2023, um tem CFEM: R$ 16.059,78.

## Valores extremos

Mais de 10 vezes acima, ou abaixo de um décimo, da mediana nacional por habitante. Nenhum foi excluído.

- **Varginha (MG), 2022 e 2023:** declarou R$ 7,11 bilhões de despesa paga, idêntica nos dois anos, contra R$ 0,54 bilhão em 2021 e R$ 0,85 bilhão em 2024. Parece erro de declaração. Pesa 0,83% da soma medida em 2022 e 0,73% em 2023.
- **Municípios pequenos e ricos:** São Gonçalo do Rio Abaixo (MG), Alto Horizonte (GO), Canaã dos Carajás. São altos em vários anos e pesam pouco no país.
- **Funções raras:** em organização agrária, relações exteriores, defesa nacional e direitos da cidadania, um só município pode passar de 20% do total nacional.

## População

A soma dos municípios é igual ao total oficial em 2013 a 2021, 2022, 2024 e 2025. Em 2023, a relação enviada ao TCU soma 203.078.668 pessoas, e a tabela do Brasil e das UFs traz 203.080.756. A diferença, de 2.088, é a de Vitória de Santo Antão (PE): 134.084 na relação e 136.172 por decisão judicial, na nota 29 da mesma tabela.

## Conferência

- **Recálculo independente:** um script que não importa o produto refez 1.222 pontos a partir dos mesmos arquivos do ciclo e das tabelas do IBGE. Todos iguais, no valor e no número de municípios. Ele confere a conta, não a leitura das respostas do SICONFI.
- **Indicadores anteriores:** montado com os pacotes de produção, o pacote novo tem os 101 arquivos de antes sem mudança e 5 novos.
- **Workflows:** numa branch de teste, com 17 municípios e Releases `teste-k-*`: sem ciclo e com ciclo incompleto, nada é publicado e a execução não falha; o ciclo continua de uma execução para a outra e completa; as linhas saem e o pacote é montado; a execução seguinte termina em `sem_mudanca`.
- **Memória:** 132 MB no cálculo com os arquivos dos 5.570 municípios, a maioria menor que a do ciclo novo.

## O que não foi verificado

- O ciclo nacional completo da versão 3, e os valores do Brasil na despesa por função, na composição e nos anos de 2013 a 2018.
- O disparo das duas coletas pelo ciclo, que só funciona com os workflows na `main`.
- Uma comparação com o Finbra exportado à mão.

## Cobertura mínima (acréscimo de 28/12/2026)

Depois da execução acima, o mantenedor decidiu que o ano só tem valor quando os municípios que declararam somam ao menos 90% da população do país (RN-ENT-12). O mínimo conta quem declarou o item, e não a base da composição, que é menor. Na amostra, o ano mais fraco é 2014, com 90,9%: o primeiro ciclo completo dirá se ele passa.
