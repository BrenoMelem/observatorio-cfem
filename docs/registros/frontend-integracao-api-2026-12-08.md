# Front-end lendo a API publicada: conferência das telas (08/12/2026)

Conferência dos PRs #88 (integração do front-end com a API, itens F1 a F6 do [ADR-019](../adr/pendencias-implementacao-adr-019.md)), #89 (filtro por indicador na API) e #91 (o front usa o filtro), empilhados nesta ordem sobre a `develop`. As telas foram abertas num navegador sem interface, com a API e o Vite locais e o pacote `pacote-2026-12-08-1413` (versão `b9a02f80`, 49 indicadores). Os números dos gráficos foram conferidos no JSON da API.

## O que chega da API

| Dimensão | Gráfico | Indicador | Situação |
| --- | --- | --- | --- |
| Econômica | Dinâmica econômica: PIB (índice 2010 = 100) | `pib_municipal` | dado real |
| Econômica | Preço do minério de ferro (spot) | `preco_minerio_ferro_spot` | dado real, ano corrente provisório |
| Econômica | Preço do cobre | `preco_cobre` | dado real, ano corrente provisório |
| Econômica | CFEM arrecadada | `cfem_arrecadada` | dado real, só anos com 12 meses |
| Econômica | Investimentos como % da despesa total | `percentual_investimento_na_despesa` | dado real, só Parauapebas e Canaã |
| Social | Evolução da população | `populacao_estimada` | sem lote publicado: fica no protótipo |
| Home | Arrecadado e cota municipal | `cfem_arrecadada` | dado real; a cota é calculada no navegador (F17) |

Conferência de valores: CFEM arrecadada de 2021, R$ 2.458 mi em Parauapebas e R$ 1.857 mi em Canaã; índice do PIB de Canaã em 2021, 1.650. Os demais gráficos continuam com números do protótipo, marcados "Dados fictícios" ou "Referência (protótipo)". Do SICONFI, só o investimento como % da despesa é usado (F22).

## Tamanho e tempo da resposta

Com o #88 sozinho, o front baixava a dimensão inteira: a econômica tinha 108 MB (cerca de 155 mil observações, quase todas despesa do SICONFI e médias de grupo) e a API relia os parquets a cada requisição.

| Página | #88 | #88 + #89 + #91 |
| --- | --- | --- |
| Dimensão econômica | 108 MB; 28 s na API e 51 s no navegador | 0,61 MB; 6,5 s na primeira chamada da versão, 0,09 s nas seguintes |
| Dimensão social | 4,7 MB, 12 s | menos de 0,01 MB, 1,4 s |
| Dimensões ambiental e institucional | dimensão inteira | 0,03 MB, menos de 2 s |
| Home | 108 MB, 29 s | 0,06 MB, 0,8 s |

Os 6,5 s da primeira chamada são a leitura dos parquets, feita uma vez por versão do pacote (#89). Nenhuma página teve erro de JavaScript. O rodapé dos gráficos passou a mostrar "atualizado em 08/12/2026" no lugar do SHA-256 da edição (#91); o campo `metadados.edicao` da API continua sendo o identificador de proveniência.

## Problemas encontrados

- **Abertos:** F17 a F22, na [lista do ADR-019](../adr/pendencias-implementacao-adr-019.md). F17 (cota municipal com 60% em todos os anos) contraria RN-CFE-25.
- **Resolvidos na pilha:** tamanho e tempo da resposta (#89 e #91); hash da edição exibido como fonte (#91).
- **Ambiente local:** extraído com `sudo`, o `publicado.tar.gz` deixa os arquivos com o dono do runner (UID 1001) e o `pacote.json` só legível por ele, e a API responde 503 "Pacote publicado ilegível". Extraia sem `sudo`, ou com `tar --no-same-owner --no-same-permissions`.
