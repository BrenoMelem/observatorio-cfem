# PIB do Pará e do Brasil, participação da RI e atividades principais — 26/12/2026

Primeira execução local da coleta do PIB com as decisões do mantenedor de 15/12/2026 (RN-FNT-02, RN-IND-09, RN-MOD-03). O indicador `pib_municipal` passou a se chamar `pib`.

## Entrada

| Arquivo | Edição | SHA-256 |
| --- | --- | --- |
| SIDRA, agregado 5938, sete variáveis, 12 municípios, Pará (N3) e Brasil (N1), 2010 a 2023 | modificação de 2021 a 2023 em 19/12/2025 | `1511fee25c8028803945cd3abe307cf0e47824cf488c5fcdbea296d9776bfc58` |
| [Base TXT do PIB dos Municípios 2010–2023](https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/base_de_dados_2010_2023_txt.zip) | 2022–2023 | `1179047b0bcc527a776f5479a534a4b2d99d362491331b0f6b465871f9164090` |

Ponto de partida: o parcial de produção `fonte-pib-2026-12-08-0130`, que tem `pib_municipal` e é anterior ao PIB per capita. Comando: `python -m observatorio.coleta pib --somente-se-mudou`, duas vezes.

## Resultado

A primeira execução publicou; a segunda, com os mesmos brutos, terminou em `sem_mudanca`. O pacote novo não tem `pib_municipal`, e nenhum valor municipal mudou (`anos_alterados` vazio).

| Indicador | Observações | Cobertura |
| --- | ---: | --- |
| `pib` | 196 | 168 de 168 municípios e anos; Pará e Brasil, 14 de 14 anos cada |
| `participacao_pib_para` | 14 | 14 de 14 anos |
| `participacao_pib_brasil` | 14 | 14 de 14 anos |
| `atividade_principal_vab` | 456 | 432 posições em 144 de 168 municípios e anos; 24 ausentes (2022 e 2023) |
| `pib_per_capita` | 168 | 168 de 168 |
| `pib_impostos_liquidos`, `vab_total` e os quatro setores | 168 cada | 144 de 168; 24 ausentes (2022 e 2023) |

Em 2023, Pará 254.546.511 e Brasil 10.943.345.439 mil reais, iguais aos do [registro de 09/12/2026](fontes-dinamica-economica-2026-12-09.md). O PIB do Pará e o do Brasil no SIDRA também são a soma de todos os municípios da base TXT nos 28 casos, com diferença de até 0,478 mil reais (tolerância de 0,5).

A participação da RI no PIB do Pará coincide, em duas casas, com a que a FAPESPA publica para a RI Carajás:

| Ano | Observatório | FAPESPA | Documento |
| --- | ---: | ---: | --- |
| 2021 | 39,75% | 39,75% | [PIB Municipal 2022](https://www.fapespa.pa.gov.br/wp-content/uploads/2026/01/PIB-MUNICIPAL-2022_publicacao.pdf) |
| 2022 | 24,63% | 24,63% | os dois |
| 2023 | 22,39% | 22,39% | [PIB Municipal 2023](https://www.fapespa.pa.gov.br/wp-content/uploads/2026/01/PIB-MUNICIPAL-2023-1.pdf) |

No PIB do Brasil, a RI passou de 0,55% em 2010 para 1,16% em 2021 e 0,52% em 2023; não há referência externa comparada.

A montagem com os parciais de produção da CFEM (`fonte-cfem-2026-12-24-1532`), do SICONFI (`fonte-siconfi-2026-12-10-0314`) e do Pink Sheet (`fonte-pinksheet-2026-12-08-0130`) deu 53 indicadores. Na API local, a rota da dimensão econômica e o CSV trouxeram as contagens acima, e `?indicador=pib_municipal` responde 422. Com o parcial antigo do PIB, a montagem também passa e serve os 168 valores municipais como `pib`.

## Teste do workflow

Na branch temporária `teste/pib-regional`, com Releases de prefixo `teste-`:

1. [Execução 51980654479](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/51980654479): partiu de `fonte-pib-2026-12-08-0130`, publicou o parcial (11 indicadores) e o pacote montado (53), sem `pib_municipal` e com as contagens acima.
2. [Execução 51980782919](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/51980782919): `sem_mudanca`, sem Release e com `publicar` pulado.

A limpeza ficou pendente ao fim desta execução: as Releases `teste-fonte-pib-2026-12-26-1712` e `teste-pacote-2026-12-26-1712`, com as suas tags, e a branch remota `teste/pib-regional`. Nenhuma delas é a Latest, e as coletas da `main` não as leem.

Mais tarde, em 26/12/2026, com autorização do mantenedor, as duas Releases, as suas tags e a branch remota foram apagadas. Conferido depois: a lista de Releases, a Latest (`anm-2026-12-24-1529`) e as issues abertas são as de antes do teste.

## Achado

Guamaré (RN) tem PIB negativo na base em 2012 (-19.046,434 mil reais). O número entra na soma do Brasil; a exigência de valor positivo vale só para os 12 municípios.

## Escolhas de implementação a revisar

- O código da atividade em `categoria` é derivado do nome (o IBGE não publica código).
- As participações saem com duas casas, o limite do pacote; no Brasil, isso são dois algarismos significativos na maior parte da série.
- Se o PIB do Pará ou do Brasil divergir da soma da base na mesma edição, o lote reprova, como já ocorre com os municípios.

## Não verificado

- A tela do portal com o pacote novo; o front-end foi conferido com testes, verificação de tipos e build.
- O comportamento com uma edição nova do IBGE (dados de 2024), ainda não publicada no SIDRA em 26/12/2026.
