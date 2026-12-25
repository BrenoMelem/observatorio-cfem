# Médias da RI e da cota municipal estimada: primeira execução real e teste do workflow (25/12/2026)

Amplia as médias de [cfem-medias-2026-12-24.md](cfem-medias-2026-12-24.md) com as duas que a `obcefem_api` mostra e que estavam pendentes (RN-CFE-27, exceção de 25/12/2026). Guia: [pipeline-cfem.md](../guias/pipeline-cfem.md).

## Entrada

Release `anm-2026-12-24-1529`, `arrecadacao.csv.gz`, SHA-256 do CSV `64bec5b18b0f8cd0a1cf37a0a1a064ff4ee3a11d2e7e30fd7b5c8253cea74bbf`. Comando: o do guia.

## Resultado

- **Médias publicadas:** 10.548 observações nos seis indicadores, 252 delas provisórias (2026, até junho).
- **RI:** de 2004 a 2026. Em todos os anos a soma do arquivo é igual à da CFEM arrecadada publicada, e a média sai como conferida.
- **Pará e Brasil:** as médias da arrecadação não mudaram.

Média por município em 2025, denominador `com_registro`:

| Média | RI (11) | Pará (73) | Brasil (2.851) |
| --- | --- | --- | --- |
| CFEM arrecadada | R$ 253.946.791,19 | R$ 42.339.617,83 | R$ 2.774.489,12 |
| Cota municipal estimada | R$ 152.368.074,72 | R$ 25.403.770,70 | R$ 1.664.693,47 |

## Comparação com a `obcefem_api`

Os valores da RI são iguais em 2004, 2006 a 2010, 2013, 2015 a 2018, 2020 e 2025. Nos outros dez anos há diferença, quase sempre pequena, porque o site usa os arquivos carregados em 19/11/2026. A maior é a de 2024: lá, fevereiro está em dobro em Canaã, Parauapebas e Marabá e quase em dobro em Curionópolis, e a média sai R$ 312,6 milhões, contra R$ 288,3 milhões aqui. O valor daqui é o que confere com a página da ANM. A causa foi aberta por município e mês só em 2024.

## Decisões do mantenedor nesta data

- Publicar a média por município da RI e a da cota municipal estimada, como na `obcefem_api`. A das autuações também foi pedida e sai com a fonte das autuações.

## Escolhas de implementação, a revisar

- A média da cota sai também para a simulação pela regra atual, porque a página da distribuição oferece as duas.
- A média da RI só fica "sem referência" se o arquivo trouxer valor de município e mês que não foi publicado.

## Teste do workflow (branch temporária `teste/cfem-medias-ri`)

- **Primeira rodada (run 51805352057), forçada:** sucesso. O pacote foi de 49 para 58 indicadores, sem perder nenhum.
- **Segunda rodada (run 51805744796), sem forçar:** terminou sem publicar, com o job `publicar` pulado.
- **Limpeza:** as Releases `fonte-cfem-2026-12-25-1514` e `pacote-2026-12-25-1514` foram apagadas com as tags, e a branch também. As Releases, a Latest, as tags e as issues ficaram iguais ao estado anterior.

## O que continua pendente

- As médias são por ano. A média de um período de vários anos, que a `obcefem_api` calcula a cada filtro, não é publicada.
