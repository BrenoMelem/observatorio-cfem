# Desempenho da API: etapa 2 (pacote montado guardado), 09/12/2026

**O que é:** medição da etapa 2 do [plano de desempenho da API](../adr/plano-desempenho-api.md): o `Pacote` montado fica na memória por versão, e a conferência dos hashes continua a cada requisição (D1). Comparada com a etapa 1 ([registro](desempenho-api-etapa-1-2026-12-09.md)), no mesmo computador e com o mesmo pacote local (`output/observatorio/publicado`, 155.089 observações). Reproduzido em 09/12/2026 com os comandos da seção "Como medir" do plano, na porta 8765.

## Custo fixo de uma requisição, antes da etapa 2

Medido com o pacote já lido, média de 10 chamadas, chamando as funções diretamente:

| Parte | Tempo |
| --- | --- |
| `ler_pacote` inteiro | ~52 ms |
| Remontagem do `Pacote` e do índice `por_indicador` | ~38 ms |
| Conferência dos hashes (`resolver_pacote`) | ~14 ms |
| Manifesto | ~1 ms |

## Tempos pela API

| Situação | Etapa 1 | Etapa 2 |
| --- | --- | --- |
| API aceita conexões | ~0,9 s | ~1,0 s |
| 2 consultas da Home em paralelo, logo após a partida | 4,3 a 4,5 s | ~4,7 s |
| Consulta da Home (CFEM), com o pacote lido | ~70 ms | ~35 ms |
| Consulta da Home (despesa), com o pacote lido | ~72 ms | ~38 ms |
| Página econômica (9 indicadores, ~989 KB), com o pacote lido | ~87 ms | ~54 ms |
| `/saude`, com o pacote lido | ~55 ms | ~19 ms |

Os ~19 ms restantes do `/saude` são, em sua maior parte, a conferência dos hashes, mantida por decisão do mantenedor (D1).
