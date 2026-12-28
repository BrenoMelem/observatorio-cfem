# Médias da CFEM por município do Pará e do Brasil: primeira execução real e teste do workflow (24/12/2026)

Leva ao produto a decisão D3 do [plano das páginas da CFEM](../adr/plano-paginas-cfem.md) (RN-CFE-27, exceção de 23/12/2026). Guia: [pipeline-cfem.md](../guias/pipeline-cfem.md), seção "Médias por município do Pará e do Brasil".

## Entrada

Release `anm-2026-12-24-1529`, `arrecadacao.csv.gz`, SHA-256 do CSV `64bec5b18b0f8cd0a1cf37a0a1a064ff4ee3a11d2e7e30fd7b5c8253cea74bbf`. Comando: o do guia.

## Resultado

- **Observações:** 2.344, de 2004 a 2026, 56 delas provisórias (2026, até junho).
- **Fora da publicação:** 2002 e 2003, porque faltam meses no arquivo nacional.
- **Conferência:** o numerador dos 22 anos fechados confere com a tabela da ANM no Pará e no Brasil; a maior diferença é de 0,0007%.
- **Linhas sem município identificado:** R$ 7,6 milhões de 2008 a 2026, fora das médias. O maior ano é 2008, com R$ 3,75 milhões (0,4% do total do país).
- **Outros indicadores:** `cfem_arrecadada`, `cfem_arrecadada_detalhada`, `cfem_estimada` e `cfem_estimada_regra_atual` não mudaram.

Média por município em 2025:

| Denominador | Pará | Brasil |
| --- | --- | --- |
| Com registro | R$ 42.339.617,83 (73) | R$ 2.774.489,12 (2.851) |
| Todos | R$ 21.463.834,04 (144) | R$ 1.420.120,02 (5.570) |
| Com registro, sem Parauapebas e Canaã | R$ 10.417.527,23 (71) | R$ 1.951.183,16 (2.849) |
| Todos, sem Parauapebas e Canaã | R$ 5.208.763,61 (142) | R$ 998.369,40 (5.568) |

Um cálculo independente, feito linha a linha sobre o CSV, deu os mesmos 336 valores da média acumulada em 2004, 2017, 2025 e 2026, com os mesmos denominadores.

## Escolhas de implementação, a revisar

- **Dois indicadores:** a média anual e a acumulada ficam separadas, para o mês de uma não ser lido como valor mensal.
- **Ano em aberto:** sai com `conferencia` "sem referência", inclusive no Brasil, porque a tabela anual da ANM inclui meses ainda em lançamento.
- **Linhas sem município:** ficam fora do numerador e do denominador.

## Teste do workflow (branch temporária `teste/cfem-medias`)

- **Primeira rodada (run 51652811327), forçada:** sucesso, com os mesmos números. O pacote foi de 49 para 54 indicadores, sem perder nenhum.
- **Segunda rodada (run 51653010439), sem forçar:** parou em "já processada", com o job `publicar` pulado.
- **Limpeza:** as Releases `pacote-2026-12-24-1928` e `fonte-cfem-2026-12-24-1928` foram apagadas com as tags, e a branch também. As Releases, a Latest, as tags e as issues ficaram iguais ao estado anterior.

## O que continua pendente

- A média por município da própria RI, que a `obcefem_api` mostra nos cartões, não foi pedida na D3 e não é publicada.
- A média da cota municipal estimada, que a `obcefem_api` mostra na página da distribuição, também não é publicada.
