# Desempenho da API: etapa 1 (leitura em segundo plano), 09/12/2026

**O que é:** medição da etapa 1 do [plano de desempenho da API](../adr/plano-desempenho-api.md) (trava na leitura do pacote e leitura em segundo plano na partida), comparada com a `develop` (commit `dde0f86`) no mesmo computador, com o mesmo pacote local (`output/observatorio/publicado`, 155.089 observações), duas rodadas cada. Reproduzido em 09/12/2026 com os comandos da seção "Como medir" do plano, na porta 8765.

| Situação | `develop` | Etapa 1 |
| --- | --- | --- |
| API aceita conexões | ~0,9 s | ~0,9 s |
| 2 consultas da Home em paralelo, logo após a partida | 9,1 a 9,2 s | 4,3 a 4,5 s |
| Consulta da Home (CFEM), com o pacote lido | ~71 ms | ~70 ms |
| Página econômica (9 indicadores, ~989 KB), com o pacote lido | ~89 ms | ~87 ms |
| `/saude`, com o pacote lido | ~58 ms | ~55 ms |

## Leitura

- Na `develop`, cada uma das 2 consultas lia o pacote inteiro por conta própria; com a trava, as duas esperam uma única leitura, que já começou na partida. Quem chegar depois do fim da leitura não espera nada.
- O custo por consulta com o pacote lido não mudou: ele vem da conferência dos hashes e da remontagem do `Pacote` a cada requisição (etapa 2 do plano).
- Os tempos absolutos ficaram abaixo dos do diagnóstico ([registro](desempenho-api-2026-12-09.md): ~11 a 13 s na primeira requisição, 120 a 190 ms nas seguintes), provavelmente por cache de disco e carga da máquina; a comparação vale porque as duas versões rodaram nas mesmas condições. Numa execução com a máquina mais carregada, a leitura em segundo plano levou ~10 s.
- A dimensão econômica sem filtro devolve 109.255.975 bytes e leva ~4 s por requisição mesmo com o pacote lido. O portal não faz essa consulta, mas o Swagger e scripts que pedirem a dimensão inteira, sim.
