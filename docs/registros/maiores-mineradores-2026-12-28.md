# Maiores mineradores por habitante: primeira execução, 28/12/2026

Primeira coleta dos cinco indicadores `*_maiores_mineradores` (RN-TER-09, RN-IND-10, RN-MOD-18), numa máquina local, com as origens reais. O [guia](../guias/pipeline-maiores-mineradores.md) diz como rodar.

## O grupo

Distribuição da ANM da Release `anm-2026-12-27-1509`, modalidade `Produtor`. O último ano com os 12 meses é 2024: 2025 não tem julho e 2026 está em curso.

| Município | Recebido em 2024 (R$) | População em 2024 |
| --- | --- | --- |
| Conceição do Mato Dentro (MG) | 240.164.990,34 | 24.254 |
| Congonhas (MG) | 212.685.974,68 | 54.986 |
| Itabirito (MG) | 197.454.274,99 | 55.877 |
| Itabira (MG) | 195.876.839,09 | 117.747 |
| Nova Lima (MG) | 163.256.211,79 | 119.142 |
| Mariana (MG) | 159.470.100,02 | 64.058 |
| São Gonçalo do Rio Abaixo (MG) | 157.909.669,08 | 12.353 |
| Marabá (PA) | 137.610.449,76 | 288.513 |
| Ouro Preto (MG) | 83.910.200,82 | 77.601 |
| Belo Vale (MG) | 71.669.418,44 | 8.946 |

O seguinte da lista é Itatiaiuçu (MG), com R$ 67 milhões. Marabá tem 35% da população do grupo.

## Cobertura

| Indicador | Linhas | Com valor | Funções com valor | Anos com valor |
| --- | --- | --- | --- | --- |
| `pib_per_capita_maiores_mineradores` | 14 | 13 | não tem categoria | 2011 a 2023 |
| `investimento_pago_por_habitante_maiores_mineradores` | 13 | 11 | não tem categoria | 2013, 2015 a 2019, 2021 a 2025 |
| `despesa_funcao_empenhada_por_habitante_maiores_mineradores` | 1.708 | 432 | 300 de 325 | 2013, 2015 a 2025 |
| `despesa_funcao_liquidada_por_habitante_maiores_mineradores` | 1.707 | 431 | 300 de 325 | 2013, 2015 a 2025 |
| `despesa_funcao_paga_por_habitante_maiores_mineradores` | 1.699 | 393 | 275 de 325 | 2013, 2015 a 2019, 2021 a 2025 |

"Funções" conta cada função de governo em cada ano.

- **2014:** a API do SICONFI devolve vazia a DCA de São Gonçalo do Rio Abaixo, embora o extrato registre a entrega.
- **2020:** a DCA de Nova Lima traz empenhada e liquidada, sem a coluna da paga.
- **2010:** o IBGE não tem estimativa municipal da população.
- **Subfunções:** 120 de 1.370 têm valor na empenhada, 119 de 1.369 na liquidada e 107 de 1.361 na paga, porque a falta de linha conta como falta.

**Função sem linha.** A cobertura acima conta como zero a função sem linha do município cuja soma das funções fecha com o total declarado, como na RI (RN-MOD-10). Sem isso, as funções com valor seriam 111 de 325 na empenhada e na liquidada e 101 na paga. A soma fecha ao centavo em todos os 129 município-anos com despesa empenhada e liquidada e nos 128 com paga.

## Valores

Em R$ por habitante, correntes. Entre parênteses, a RI Carajás.

| Ano | PIB per capita | Investimento pago | Urbanismo, liquidada | Agricultura, liquidada |
| --- | --- | --- | --- | --- |
| 2011 | 52.022,40 (49.544,74) | fora da série | fora da série | fora da série |
| 2017 | 52.909,12 (50.533,18) | 146,47 (187,05) | 284,20 | 15,84 |
| 2019 | 62.251,69 (69.940,27) | 341,22 (760,88) | 508,78 | 28,49 |
| 2021 | 132.107,00 (147.761,72) | 431,28 (1.073,93) | 578,71 | 38,98 |
| 2023 | 81.186,70 (74.680,43) | 1.348,33 (1.480,25) | 1.444,37 | 75,58 |
| 2024 | sem PIB ainda | 1.931,41 (1.749,77) | 1.762,12 | 74,42 |
| 2025 | sem PIB ainda | 976,74 (ausente) | 1.224,33 | 63,13 |

## Conferência

- **Conta:** as 5.141 linhas foram refeitas por um script à parte, a partir das respostas brutas do IBGE e do SICONFI, sem usar o código do produto. Nenhuma diferença, nem nos valores nem nos anos ausentes.
- **Lista:** um script à parte, sobre o arquivo da ANM de 19/11/2026, dá os mesmos dez municípios.
- **PIB e população:** conferidos com a base do IBGE e com as tabelas oficiais, sem exclusão.
- **Despesa dos municípios contra o RREO e a MSC (informativa):** na liquidada, 28 município-anos conferidos, 42 divergentes e 59 sem referência; no investimento, 88, 13 e 27. O valor do grupo leva a pior marca, e por isso quase todo ano da despesa sai `divergente`.
- **Marabá:** nos 90 pontos por ano e indicador, o valor usado no grupo é igual ao já publicado para o município.
- **Montagem:** com e sem o parcial novo, os arquivos dos outros 98 indicadores do pacote local são idênticos. Muda só o resumo para o assistente, que lista os indicadores.

## Teste do workflow

Em 28/12/2026, numa branch de teste, com Releases de prefixo próprio (`teste-d-`), que a montagem de produção não lê:

- **Primeira execução** ([52404629399](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52404629399)): aprovada em 13 minutos. As 5.141 linhas da Release são iguais às do recálculo feito a partir dos brutos dela. A montagem juntou o parcial novo aos sete de produção: 103 indicadores. Dos 94 do pacote em produção, 93 ficaram idênticos; `percentual_na_receita_corrente` só mudou o nome da categoria `demais`, mudança que vem do PR #130.
- **Segunda execução** ([52406772196](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52406772196)): `sem_mudanca` em pouco mais de um minuto, sem publicar nem montar.
