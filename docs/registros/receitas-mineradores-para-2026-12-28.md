# Composição da receita dos mineradores do Pará: cobertura e conferência, 28/12/2026

Indicador `percentual_na_receita_corrente_maiores_mineradores_para` (RN-TER-09, RN-IND-14, RN-MOD-18): as partes da receita corrente somadas nos 8 mineradores do Pará, sem Parauapebas e Canaã dos Carajás, divididas pela soma da receita corrente bruta dos 8. Os números vêm das respostas do SICONFI coletadas em 28/12/2026. O guia é o [pipeline-siconfi.md](../guias/pipeline-siconfi.md).

## Resultado, em % da receita corrente

| Ano | CFEM | ICMS | FPM | Impostos próprios | SUS | FUNDEB | Demais | IPTU | ISSQN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2013 | – | 14,71 | 14,51 | 14,52 | 8,20 | 27,29 | – | 0,70 | 11,55 |
| 2014 | – | 15,09 | 13,77 | 13,13 | 6,88 | 26,33 | – | 0,85 | 9,64 |
| 2015 | – | 16,02 | 13,53 | 11,06 | 6,59 | 27,57 | – | 0,63 | 8,57 |
| 2016 | – | aus. | aus. | aus. | aus. | aus. | – | aus. | aus. |
| 2017 | – | 18,09 | 12,80 | 10,93 | 6,74 | 25,64 | – | 0,65 | 8,03 |
| 2018 | – | 18,58 | 11,98 | 11,77 | aus. | 26,49 | – | 0,92 | 8,15 |
| 2019 | aus. | 18,46 | 11,36 | 10,83 | 6,28 | 26,62 | aus. | 0,96 | 7,37 |
| 2020 | 8,87 | 17,34 | 10,25 | 10,89 | 7,98 | 22,64 | 22,04 | 0,85 | 7,50 |
| 2021 | 10,84 | 17,75 | 11,83 | 13,00 | 6,36 | 25,99 | 14,22 | 1,00 | 9,02 |
| 2022 | 8,31 | 17,23 | 12,03 | 13,48 | 5,65 | 26,48 | 16,81 | 0,79 | 9,38 |
| 2023 | 7,09 | 15,82 | 11,82 | 13,87 | 6,06 | 25,80 | 19,55 | 0,81 | 9,38 |
| 2024 | 7,39 | 15,92 | 12,10 | 13,58 | 7,17 | 26,80 | 17,04 | 0,85 | 8,71 |
| 2025 | 8,54 | 14,62 | 11,93 | 13,75 | 6,40 | 26,95 | 17,81 | 0,93 | 8,87 |

IPTU e ISSQN já estão nos impostos próprios. "aus." é ausente; "–" é a parte que não existe antes de 2019 (RN-CFE-24). São 105 linhas: 95 com valor e 10 ausentes.

## O que falta

| Ano | Parte | Município | Motivo |
| --- | --- | --- | --- |
| 2016 | todas | Ipixuna do Pará | sem a DCA na API |
| 2018 | SUS | Terra Santa | a DCA não tem a conta de transferências da União |
| 2019 | CFEM e demais | Itaituba | a MSC de dezembro existe, mas só com contas de restos a pagar, sem nenhuma receita |

A DCA de Itaituba de 2019 declara R$ 11.162.498,75 de CFEM. Ler a MSC sem receita como zero daria 8,45% de CFEM no grupo, e estaria errado: por isso o ano fica ausente (RN-MOD-10).

### A alternativa não adotada

Se o município sem a parte saísse da conta, como na linha do Brasil, os três anos teriam valor com 7 municípios:

| Ano | CFEM | ICMS | FPM | Impostos próprios | SUS | FUNDEB |
| --- | --- | --- | --- | --- | --- | --- |
| 2016, sem Ipixuna do Pará | – | 13,78 | 10,91 | 9,34 | 5,39 | 21,19 |
| 2018, sem Terra Santa | – | 18,43 | 11,65 | 12,04 | 6,91 | 26,53 |
| 2019, sem Itaituba | 9,69 | 19,01 | 11,19 | 10,88 | 5,91 | 25,52 |

Nas partes que já têm valor com os 8 (2018 e 2019), a mudança vai de 0,04 a 1,10 ponto percentual.

## Conferência

- **Recálculo independente:** um script que não importa o produto leu as mesmas respostas do SICONFI e refez a conta. Os 95 valores são iguais, e as 10 ausências também. Foi ele que mostrou o caso de Itaituba, que a primeira versão do código lia como zero.
- **Marca:** nenhuma linha é `conferido`. O RREO dos 6 municípios de fora da RI não é baixado, e a linha leva a pior marca das partes.
- **Indicadores anteriores:** montados com os mesmos pacotes parciais, os 126 da branch da cota dos mineradores do Pará têm o mesmo conteúdo, salvo a data de coleta em 17 que usam a população.
- **Workflows:** numa branch de teste, com as 6.142 respostas guardadas da coleta de produção de 28/12/2026, os 144 municípios do Pará e o ciclo do Brasil de dezembro. A [primeira execução](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52433258544) publicou o parcial e o pacote (Releases `teste-l-*`); a [segunda](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52434491508) terminou em `sem_mudanca`. O parcial baixado tem as mesmas 105 linhas, e os outros 48 indicadores do SICONFI não mudaram.

## O que não foi verificado

- Uma coleta completa pela API com este código: os testes usaram respostas guardadas. As consultas são as mesmas de antes.
- A comparação das receitas dos 6 municípios de fora da RI com o RREO.
- Se Itaituba ou Ipixuna do Pará entregaram depois, por outro meio, o que falta na API.
