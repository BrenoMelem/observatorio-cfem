# Média dos mineradores do Pará na cota municipal da CFEM, 28/12/2026

A coleta da CFEM passa a publicar a média por município dos mineradores do Pará (RN-TER-09), ao lado das médias da RI, do Pará e do Brasil (RN-CFE-27). Como usar: [consumo-da-api-pelo-frontend.md](../guias/consumo-da-api-pelo-frontend.md#a-média-dos-mineradores-do-pará-na-cfem).

**Municípios (8):** Marabá, Paragominas, Curionópolis, Oriximiná, Itaituba, Juruti, Terra Santa e Ipixuna do Pará, os 10 da RN-TER-09 sem Parauapebas e Canaã dos Carajás.

**Entrada:** `arrecadacao.csv.gz` da Release `anm-2026-12-27-1509`, com 2.320.691 linhas. Junho é o último mês fechado de 2026.

## O que saiu

Nove indicadores, com o nível `grupo` e `grupo` = `maiores_mineradores_para`:

| Medida | Do ano | `_acumulada` | `_periodo` |
| --- | --- | --- | --- |
| `cfem_arrecadada_media_maiores_mineradores_para` | 28 | 324 | 210 |
| `cfem_cota_municipal_media_maiores_mineradores_para` | 28 | 324 | 210 |
| `cfem_cota_municipal_regra_atual_media_maiores_mineradores_para` | 28 | 324 | 210 |

São 14 anos, de 2013 a 2026, com dois denominadores: os da lista com registro (`com_registro`) e os 8 (`todos`).

## Cota municipal média, em reais

| Ano | Mineradores do Pará, `com_registro` | Municípios | Mineradores do Pará, `todos` | Pará, `com_registro_sem_foco` | Municípios |
| --- | --- | --- | --- | --- | --- |
| 2013 | 5.739.105,31 | 7 | 5.021.717,15 | 696.530,05 | 62 |
| 2014 | 8.862.889,38 | 7 | 7.755.028,20 | 1.133.721,25 | 59 |
| 2015 | 13.542.689,29 | 8 | igual | 1.892.780,27 | 59 |
| 2016 | 16.848.037,48 | 8 | igual | 2.260.668,28 | 61 |
| 2017 | 16.402.285,89 | 8 | igual | 2.275.616,77 | 59 |
| 2018 | 20.053.501,32 | 8 | igual | 2.734.344,87 | 61 |
| 2019 | 23.902.068,97 | 8 | igual | 3.145.105,65 | 63 |
| 2020 | 26.613.568,99 | 8 | igual | 3.724.752,56 | 61 |
| 2021 | 34.593.524,07 | 8 | igual | 4.397.258,79 | 68 |
| 2022 | 32.738.772,80 | 8 | igual | 4.066.562,21 | 71 |
| 2023 | 32.371.304,72 | 8 | igual | 4.030.469,05 | 69 |
| 2024 | 36.905.812,56 | 8 | igual | 4.410.573,29 | 71 |
| 2025 | 51.306.591,58 | 8 | igual | 6.250.516,34 | 71 |
| 2026, até junho (provisório) | 30.315.730,29 | 8 | igual | 4.020.962,15 | 67 |

- **Município sem CFEM no ano:** Terra Santa em 2013 e Curionópolis em 2014. É a única causa da diferença entre os dois denominadores: `todos` fica 12,5% abaixo.
- **Curionópolis em 2013** tem só R$ 14.864 de arrecadação e conta em `com_registro`.
- **Os dois grupos não se confundem:** a última coluna conta todo município do Pará com CFEM no ano.

## Conferência

- **Tabela da ANM por município:** a soma dos 8 no arquivo é igual à da tabela em todos os anos de 2013 a 2025, sem diferença de centavo. O ano aberto sai como "sem referência".
- **Recálculo independente:** um script sem código do produto leu o arquivo da ANM e refez as nove séries. Todas as linhas são iguais.
- **Indicadores que já existiam:** os 117 indicadores do pacote de referência saíram iguais no pacote novo, de 126, exceto pela data de atualização.

- **API local:** a consulta do gráfico trouxe as 13 linhas dos mineradores do Pará e as da RI, do Pará e do Brasil. `comparar_media` trouxe a média por ano, em vários anos e de janeiro a junho; antes de 2013, veio nula.

## Workflow

Branch `teste/cota-mineradores-para`, com Releases de prefixo `teste-j-`. As execuções foram às 01h32 e 01h34 UTC de 29/12/2026, noite de 28/12/2026 no Brasil:

- **Primeira execução** ([52425944788](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52425944788), forçada): sucesso em 1 min 22 s. Publicou o parcial da CFEM (25 indicadores) e o pacote montado com os parciais de produção das outras fontes (116).
- **Segunda execução** ([52426152748](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52426152748), sem forçar): edição já processada, nenhuma Release, `publicar` pulado.
- **Release conferida:** as nove séries do parcial são iguais às do recálculo independente, e os 16 indicadores que já existiam não mudaram.
- **Não apagados:** as Releases `teste-j-fonte-cfem-2026-12-29-0133` e `teste-j-pacote-2026-12-29-0134` e a branch de teste. O prefixo as deixa fora da busca dos workflows de produção.

## Limites

- A média é estimativa pela lei (RN-CFE-26). Não foi comparada com a CFEM que os 8 receberam.
- O ano de 2026 não tem referência: a tabela anual da ANM só serve para ano fechado.
- Não há média desse grupo por substância.
