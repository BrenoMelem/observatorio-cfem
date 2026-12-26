# Contrato da API: limites e medições de 26/12/2026

**O que é:** tamanho e latência das rotas da API antes e depois dos testes de contrato (`backend/tests/contrato/`), e os limites que o mantenedor aprovou em 26/12/2026.

**Como foi medido:** uvicorn local com um worker e pacote já lido; 64 indicadores e 388.472 observações, do pacote `pacote-2026-12-24-1533` mais parciais locais das rotas ainda não publicadas (sem `populacao_estimada` e `pib_per_capita`). Mediana de 9 chamadas (3 acima de 5 MB; uma só acima de 50 MB). É uma medição de teste, não uma garantia de produção.

## Antes e depois

| Consulta | Antes | Depois |
| --- | --- | --- |
| Dimensão econômica sem filtro, JSON | 346,6 MiB, 6,6 s | 422, 119 bytes, 50 ms |
| Dimensão econômica sem filtro, CSV | 1.117,5 MiB, 72,8 s | 422, 119 bytes, 60 ms |
| Página de demonstração, 2023 a 2025 | 150,9 MiB, 3,9 s | 199 KiB, 28 ms (pede só a `cfem_arrecadada`) |
| Status dos indicadores | 142 KiB, 1.115 ms | 142 KiB, 21 ms (342 ms no primeiro pedido depois da leitura do pacote) |
| Página econômica do front-end | 1,3 MiB (38 KiB com gzip), 65 ms | igual, 55 ms |
| Pico de memória da API na medição | 5.055 MiB | 1.886 MiB |

O pico de memória não inclui os CSVs de um indicador inteiro: com eles, chega a 2.156 MiB. As outras rotas devolvem o mesmo número de bytes de antes.

## Limites aprovados

"Maior medido" é a chamada mais lenta e a resposta maior, que podem ser de consultas diferentes.

| Limite | Maior medido | Aprovado |
| --- | --- | --- |
| Linhas por resposta | 17.294 (`despesa_total_empenhada`) | 25.000 |
| JSON | 15,6 MiB; 1,3 s (`cfem_estimada` com todos os agrupamentos) | 25 MiB, 3 s |
| CSV | 53,2 MiB; 4,0 s | 90 MiB, 8 s |
| Qualquer resposta com gzip | 679 KiB | 1 MiB |
| Consultas do front-end | 1,3 MiB (38 KiB com gzip), 0,2 s | 2 MiB (100 KiB com gzip), 0,5 s |
| Status dos indicadores | 142 KiB, 1,1 s | 256 KiB, 0,5 s |
| `/saude` e resposta 304 | 0,13 s | 0,25 s |
| Recusa e corpo de erro | não existia | 0,5 s e 2 KiB |

Só o limite de linhas é aplicado pela API, que responde 422 acima dele; os demais são conferidos pelos testes, com dados sintéticos do mesmo volume. Todo indicador continua disponível inteiro em CSV (RN-ENT-03): quem baixava a dimensão econômica inteira passa a baixar por indicador. Na econômica, filtrar só por município ou por ano não basta: as médias de grupo continuam no recorte (274.413 linhas com `municipio_id=1505536`; 57.985 só com 2025). Quando um indicador se aproximar de 25.000 linhas, o limite precisa ser revisto.
