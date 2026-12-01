# Comparação do gasto da CFEM com o Pará e os demais da RI: decisões e primeira coleta (28 e 29/11/2026)

Leva ao produto a comparação que o notebook `scripts/financas/cfem_siconfi_municipios.ipynb` faz com os municípios do Pará (RN-CFE-24, decisão de 28/11/2026). Continua a fonte `siconfi`; a primeira parte, os 12 municípios, está em [siconfi-cfem-2026-11-28.md](siconfi-cfem-2026-11-28.md). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md), seção "Comparação com o Pará e os demais da RI".

## Decisões do mantenedor (28/11/2026)

| Ponto | Decisão | Onde ficou |
| --- | --- | --- |
| Grupos | Um grupo do Pará, os mineradores (receita de CFEM declarada, fonte própria, conferência aprovada). Produtor × não produtor fica de fora: desde 2023 o arquivo da ANM só traz `Produtor`, e no piloto 2023 a 2025 tinham 0 não produtores | RN-CFE-24 |
| Exposição | Nível territorial `grupo` e campo opcional `grupo` (`mineradores_pa`, `demais_ri`), nos mesmos indicadores dos municípios | RN-MOD-03 |
| Quem entra | Parauapebas e Canaã ficam fora das médias; a "Média RI" do notebook sai como "demais municípios da RI", que não é indicador da RI | RN-CFE-24, RN-TER-13 |
| Por habitante | População do cadastro do SICONFI que vem na DCA (exceção à RN-IND-12); média das razões municipais; também nos 12 municípios | RN-IND-12, RN-CFE-24 |
| Início | Desde 2019, todos os anos, sem número mínimo de municípios | RN-CFE-24 |
| Coleta | No mesmo `coletar-siconfi.yml`, com limite de 300 min | este registro |
| Indicadores | Os 7 atuais recebem as médias; 7 novos `*_por_habitante` (14 no total) | este registro |

Escolha de implementação sem regra por trás (a revisar): as médias de grupo ficam fora da trava de série que encolhe (RN-VPU-02), porque são recalculadas a cada coleta e mudam quando muda quem entra no grupo; as observações municipais continuam travadas.

## Piloto

Planilhas do notebook (144 municípios, 2019 a 2025): fonte própria em 3 a 7 municípios por ano de 2019 a 2021 e em 54 a 93 de 2022 a 2025; receita de CFEM conferindo com a DCA em 960 de 1.008 município-anos; classificação da ANM sem não produtores de 2023 em diante.

## Entrada

- API pública do SICONFI, coletada em 29/11/2026 13:40 UTC, partindo do parcial `fonte-siconfi-2026-11-26-1254`.
- 3.782 respostas e 2.016.051 linhas lidas; SHA-256 do conjunto de corpos: `f4706414538e20eed81fef364691154418ba75758940faf6e546959a250e89fd`.
- A primeira tentativa, na madrugada de 29/11/2026, parou em HTTP 429 depois de 133 respostas; a fonte passou a esperar e repetir (até 8 vezes), e a segunda tentativa terminou sem erro.

## Resultado

Lote aprovado. Os 12 municípios não mudaram (despesa por função: 44, 45 e 57 conferidos; CFEM declarada: 42 com a despesa e 55 com a receita).

| Ano | Mineradores do Pará na média | Demais da RI na média |
| --- | --- | --- |
| 2019 | 3 | 2 |
| 2020 | 1 | 0 |
| 2021 | 2 | 1 |
| 2022 | 48 | 5 |
| 2023 | 57 | 7 |
| 2024 | 75 | 8 |
| 2025 | 75 | 5 |

Fora das médias, em município-anos (144 municípios × 7 anos): 497 sem receita de CFEM declarada, 182 com a CFEM só em fonte misturada, 2 parciais, 23 divergentes da DCA, 11 sem DCA e 14 de Parauapebas e Canaã.

- **Conferência com o notebook:** as 39 médias conferidas (13 grupo-anos × receita, liquidado com CFEM e receita por habitante) coincidem, com até R$ 0,01 de diferença, com a média recalculada dos valores municipais das planilhas do notebook para a mesma lista de municípios. As médias publicadas não são as das planilhas: o notebook, no modo padrão, só põe na média os municípios `identificado` (e os sem CFEM, na RI) e não exige a conferência com a DCA; a regra inclui `receita_sem_despesa` e exige a conferência (em 2024, 8 demais da RI contra 6 no notebook).
- **Casos reconhecíveis (2024):**
  - Parauapebas: R$ 2.883,23 por habitante liquidados com fonte CFEM, igual à planilha do notebook;
  - demais da RI: R$ 653,52 por habitante (média de 8);
  - mineradores do Pará: R$ 113,54 por habitante (média de 75); receita média de R$ 5.349.983,88.
- **API local:** o filtro de Parauapebas traz as duas médias ao lado; o CSV tem a coluna `grupo`; o Swagger responde (HTTP 200).

## Teste do workflow em branch temporária

Duas rodadas em 29/11/2026 na branch `teste/siconfi-cfem-para` (com `push` no `on:` de `coletar-siconfi.yml`):

1. Execução 46276720342 (15:08 a 15:55 UTC, 46 min): `coletar` e `publicar` com sucesso, sem HTTP 429 que derrubasse a coleta. A Release `fonte-siconfi-2026-11-29-1554` trouxe os mesmos números da coleta local (3.782 respostas; 42 município-anos com a despesa, 55 com a receita; médias com 75 mineradores do Pará e 8 demais da RI em 2024), e o pacote `pacote-2026-11-29-1555` juntou 18 indicadores (CFEM arrecadada, despesa por função e os 14 da CFEM declarada).
2. Execução 46281240463 (commit vazio, 2 min): `sem_mudanca`, sem Release, com o job `publicar` pulado.

Depois, as duas Releases foram apagadas com as tags e a branch remota também (a rede caiu no meio da limpeza e os passos foram repetidos); a Latest (`anm-2026-11-29-1300`), as 34 Releases e as issues abertas (nenhuma) ficaram como antes.

## O que não foi verificado

- O gatilho `schedule` (só vale na `main`).
- A população do cadastro do SICONFI não foi comparada com a estimativa do IBGE.
- De 2019 a 2021 as médias têm de 1 a 3 municípios: são publicadas, como decidido, mas pouco representativas.

## O que continua pendente

- Produtor × não produtor, quando a ANM publicar a parcela de município afetado.
- A comparação com o Brasil.
- A causa das divergências entre MSC e DCA em funções do Executivo (registro de 28/11/2026).
