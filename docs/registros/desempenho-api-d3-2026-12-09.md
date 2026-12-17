# Desempenho da API: troca de versão com a API rodando (D3), 09/12/2026

**O que é:** medição da decisão D3 do [plano de desempenho da API](../adr/plano-desempenho-api.md): a API serve a versão anterior enquanto lê a nova em segundo plano. Feita numa cópia do pacote local (`output/observatorio/publicado`, 155.089 observações), para não alterar o original. A versão nova é a atual com outro texto de limitações no manifesto da CFEM, com `pacote.json` e versão recalculados pelo próprio código (`calcular_versao`), e o ponteiro trocado de uma vez (escrita num arquivo temporário seguida de `rename`). Uma requisição da Home (CFEM) a cada ~0,5 s, a partir da troca do ponteiro.

| Tempo depois da troca do ponteiro | Versão na resposta | Tempo da requisição |
| --- | --- | --- |
| 0,7 s | anterior (`b9a02f80da4e…`) | 0,66 s |
| 2,3 s | anterior | 1,06 s |
| 4,0 s | anterior | 1,16 s |
| 5,6 s | anterior | 1,13 s |
| 6,2 s em diante (8 requisições) | nova (`9118c9aee787…`) | 34 a 48 ms |

## Leitura

- Nenhuma requisição recebeu erro nem esperou a leitura inteira (~6 s nesta execução); a versão nova entrou sozinha quando ficou pronta.
- Durante a leitura, as requisições ficaram mais lentas (0,66 a 1,16 s): a leitura em segundo plano disputa o processador do mesmo processo Python (GIL).
- Na primeira tentativa, a versão de teste tinha um nome fora do padrão (a versão precisa ser o resumo dos arquivos). O ponteiro foi recusado na conferência de integridade, e todas as requisições seguintes responderam 503 ("Integridade do pacote publicado inválida"), o comportamento decidido para um pacote inválido. Reiniciada com esse ponteiro, a API subiu assim mesmo e registrou no log "Pacote publicado não carregado na partida".
