# Workflows na `main`, execuções simultâneas e referências da ANM (07 e 08/12/2026)

Primeiro dia com todos os workflows na `main` (PR #81, merge em 07/12/2026). Este registro reúne o disparo manual de todos eles, a revisão do que acontece quando vários rodam ao mesmo tempo, a causa das issues #69 e #73 e o que foi feito com cada uma.

## Disparo de todos os workflows (08/12/2026, 01:30 UTC)

| Workflow | Resultado |
| --- | --- |
| Arquivar arquivos da ANM | sucesso |
| Coletar SICONFI | sucesso em 1h23: `fonte-siconfi-2026-12-08-0252`, pacote `pacote-2026-12-08-0253` com 49 indicadores |
| Coletar SICONFI (Brasil, em partes) | sucesso; primeira execução com prazo de 4 h: 3.366 de 5.426 entes triados, 47.129 respostas |
| Coletar PIB municipal | sucesso: primeira publicação, `fonte-pib-2026-12-08-0130` |
| Coletar Pink Sheet | coleta com sucesso (`fonte-pinksheet-2026-12-08-0130`); a montagem chamada por ela foi cancelada (abaixo) |
| Publicar pacote | sucesso |
| CI | sucesso |
| Coletar CFEM | reprovada: 4 divergências de reconciliação (#69) |
| Atualizar referências da ANM | falha: ANM Extra sem resposta (#73) |

## Execuções simultâneas

A montagem chamada pelo Pink Sheet foi cancelada porque o grupo de concorrência `publicar-pacote` mantém uma execução rodando e uma esperando: a montagem do PIB, que entrou na fila 2 s depois, tomou o lugar da do Pink Sheet. Nada se perdeu, porque a montagem lê o último parcial de cada fonte na hora em que roda, e o pacote seguinte tinha os três preços do Pink Sheet.

| Situação | Quebra? | Por quê |
| --- | --- | --- |
| Montagem na fila cancelada por outra | Não | A que fica na fila roda depois e lê o último parcial de cada fonte |
| Duas coletas da mesma fonte | Não | Cada fonte tem o seu grupo (`coletar-<fonte>`) |
| O SICONFI lê o cache do Brasil durante o `--clobber` | Não | `estado.tar.gz` sobe antes de `progresso.json`; no intervalo, o ciclo é só pulado |
| Escolher a última Release enquanto outra é criada | Podia | `gh release create` com arquivos cria um rascunho enquanto sobe os arquivos, e o rascunho aparece no `gh release list` |
| Duas publicações no mesmo minuto | Podia | Tags com minuto (`pacote-...-HHMM`); saíram `-0130` e `-0131`, por pouco |

Corrigido no PR #83: quem escolhe a última Release ignora rascunhos (12 lugares, 7 workflows), e uma tag `fonte-*` ou `pacote-*` que já exista ganha os segundos. Teste na branch temporária `teste/concorrencia` (gatilho `push` em `publicar-pacote.yml`, dois pushes seguidos): as duas montagens passaram, em minutos diferentes; o desvio da tag foi conferido à parte contra uma tag existente (`pacote-2026-12-08-1345` virou `pacote-2026-12-08-1345-37`). Releases de teste e branch apagadas, Releases e tags iguais às de antes.

Também se viu que o agendamento do GitHub falha sem aviso: a coleta do Brasil das 09:00 UTC de 08/12/2026 não rodou, e o arquivamento (a cada 4 h) rodou com intervalos de 6 a 10 h. Isso atrasa, não estraga dado.

## #69: coleta da CFEM reprovada desde 04/12/2026

A reconciliação com a ANM Extra divergia em 4 município-meses. A primeira hipótese (o CSV da ANM perdeu registros, como sugeria a trava de segurança do `victorsantiago/obcefem_api`, que não publica desde 19/11/2026) estava errada: quando a ANM Extra voltou, a captura mostrou que ela mudou exatamente esses 4 valores, com as mesmas diferenças. A ANM acrescentou arrecadação a meses antigos; a nossa referência era de 25/11/2026.

| Município-mês | Referência antiga | ANM Extra em 08/12/2026 | Diferença |
| --- | --- | --- | --- |
| 1504208, 11/2023 | 21.004.568,87 | 21.016.714,21 | 12.145,34 |
| 1502954, 01/2024 | 2.460,14 | 19.804,68 | 17.344,54 |
| 1504208, 01/2024 | 20.208.909,09 | 20.222.394,66 | 13.485,57 |
| 1505536, 01/2024 | 145.951.595,06 | 145.959.381,42 | 7.786,36 |

O total nacional também mudou em 2023 e 2024, e houve 2 células novas (PA 2026). A captura foi feita num computador no Brasil, com o comando do workflow, e foi para o PR #84. Com a referência nova, a edição `anm-2026-12-08-1012` foi aprovada sem erros (2.320.574 linhas; 47 meses provisórios e 6 aguardando volume). Depois do merge (#84 na `develop`, #86 na `main`), a coleta disparada à mão publicou `fonte-cfem-2026-12-08-1412` e `pacote-2026-12-08-1413`, e a #69 foi fechada.

## #73: a ANM Extra não responde ao GitHub

| Origem | `sistemas.anm.gov.br` (ANM Extra) | `dadosabertos.anm.gov.br` |
| --- | --- | --- |
| Runner do GitHub (workflow temporário em `teste/anm-extra`, 08/12/2026) | conexão TCP não abre; `curl` desiste em 135 s (código 28) | HTTP 200 em 0,9 s |
| Computador no Brasil (08/12/2026) | HTTP 200 em cerca de 1 s | |

Antes, em 07/12/2026, a ANM Extra também devolvia HTTP 500 de um computador no Brasil: houve uma indisponibilidade real somada ao bloqueio. As três execuções do workflow no GitHub falharam por tempo esgotado.

Decisão do mantenedor de 08/12/2026: a captura mensal fica local, à mão, e fica documentado que vamos precisar de um runner próprio no Brasil (ADR-011, nota de 08/12/2026; guia da CFEM, seção "Captura fora do GitHub"). A #73 fica aberta como lembrete até lá.

## Grupos da CFEM do Pará vazios até 2021

O registro de 06/12/2026 do percentual do investimento deixou como não verificado por que os grupos de mineradores e produtores do Pará só começam em 2021. Conferido em 08/12/2026 com o relatório de `fonte-siconfi-2026-12-08-0252` e com a aba "Municípios na conta" das planilhas que o notebook `scripts/financas/cfem_siconfi_municipios.ipynb` gerou em 27/11/2026 (`output/cfem_planilhas/CFEM_comparacao_AAAA.xlsx`, fora do repositório):

| Ano | Produtores do Pará na média: notebook | Produtores do Pará na média: produto | Demais da RI (notebook = produto) | Produtores do Pará `nao_identificavel` (notebook) |
| --- | --- | --- | --- | --- |
| 2019 | 0 | 0 | 4 | 30 |
| 2020 | 0 | 0 | 4 | 40 |
| 2021 | 1 | 1 | 5 | 41 |
| 2022 | 15 | 15 | 6 | 10 |
| 2023 | 16 | 16 | 4 | 8 |
| 2024 | 22 | 22 | 6 | 7 |
| 2025 | 19 | 19 | 5 | 8 |

Não é defeito: o produto reproduz o notebook. A causa é a fonte de recursos. Só a situação `identificado` entra nas médias (RN-CFE-24), e até 2021 quase todos os produtores do Pará não separavam a CFEM numa fonte própria. A fonte padronizada 708 (1708 nos dados), da Portaria STN 710/2021, só aparece a partir de 2022; nos 12 municípios da RI, a fonte identificada até 2021 era um código local (`9400000`). Para o front-end, as médias de comparação da CFEM só têm municípios suficientes de 2022 em diante; 2021 sai com o aviso de menos de 5 municípios, e 2019 e 2020 não têm média. O mesmo deve valer para as médias do Brasil.

## O que continua pendente

- O runner próprio no Brasil para `atualizar-referencias-anm.yml` (máquina e responsável: ADR de infraestrutura).
- O ciclo do Brasil da coleta do SICONFI, que ainda não fechou; quando fechar, a coleta do SICONFI publica as médias `_br`, a conferir com as planilhas do notebook em `output/cfem_planilhas/` (27/11/2026).
