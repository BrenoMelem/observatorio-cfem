# CFEM declarada pelo município no SICONFI: decisões e primeira coleta (28/11/2026)

Leva ao produto o notebook de laboratório `scripts/financas/cfem_siconfi_municipios.ipynb` (PR #62): receita de CFEM e despesa com e sem fonte CFEM, por município, ano, estágio, função e subfunção, pela MSC do SICONFI, conferidas com a DCA (RN-CFE-24, revisão de 28/11/2026). Faz parte da fonte `siconfi` (mesma coleta, mesmo pacote parcial e mesmo workflow da despesa por função). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md).

## Decisões do mantenedor nesta data

| Ponto | Decisão | Onde ficou |
| --- | --- | --- |
| Tolerância geral da conferência | RN-VPU-12 obsoleta; cada fonte decide a sua, sem mudar as que já valiam (CFEM e despesa por função ao centavo; Pink Sheet e PIB com os limites de 27/11/2026) | `validacao-e-publicacao.md`, RN-CFE-12, RN-FNT-02, RN-FNT-04, RN-FNT-05 |
| Regra da CFEM gasta | RN-CFE-24 revista conforme o notebook: fonte achada pela pureza da receita (95%), série desde 2019 (inclui a `9400000`), três estágios por função e subfunção, receita pela MSC conferida com a DCA I-C | RN-CFE-24, exceção "Revisão de 28/11/2026" |
| Tolerância da CFEM declarada | Até R$ 1 ou 0,5% do valor da DCA, o maior dos dois | RN-CFE-24 |
| Recorte | Só os 12 municípios da RI agora; o Pará (médias de produtores e não produtores, valor por habitante) num PR seguinte, depois das decisões de grupo | este registro |
| Onde mora | Na fonte `siconfi`, que já baixa a MSC de dezembro e a DCA: `fontes/siconfi_cfem.py`, mesmo subcomando e mesmo workflow | este registro |
| Exposição na API | `receita_cfem_declarada` e, por estágio, `despesa_cfem_<estágio>` e `despesa_nao_cfem_<estágio>`, ambas da MSC, com `categoria` (total, função, subfunção, `sem_funcao`) | `data/indicadores.json`, dimensão econômica |
| Situação da identificação | Só a fonte própria sai (`identificado` e `receita_sem_despesa`); parcial e fonte misturada ficam fora, com o motivo no relatório; sem campo novo no modelo | `validacao/siconfi.py` |
| Pilha de PRs | #58 ← #59 ← #61 ← #62 ← este | — |

Na revisão do PR, no mesmo dia, o mantenedor decidiu as escolhas que tinham ficado sem regra (registradas na RN-CFE-24):

| Ponto | Decisão |
| --- | --- |
| Limites do notebook | Ficam na regra: fonte de saldo com até R$ 1.000 ou 5% de receita de outra natureza; `receita_sem_despesa` com liquidado abaixo de 5% da receita de CFEM |
| Natureza da CFEM | Pelos códigos de cada período da RN-CFE-24; a descrição (critério do notebook) vira alerta no relatório (`cfem.alertas_natureza`). Os dois critérios acham as mesmas 67 contas de 2019 a 2025 |
| Divergências MSC × DCA | Continuam fora; o relatório aponta as funções da diferença e a causa conhecida (Câmara fora da MSC agregada) vai para a nota de evidência da RN-CFE-24 |

## Entrada

- API pública do SICONFI (`https://apidatalake.tesouro.gov.br/ords/siconfi/tt`), coletada em 29/11/2026 00:54 UTC (28/11/2026, horário de Brasília), partindo do pacote parcial `fonte-siconfi-2026-11-26-1254`.
- 600 respostas e 264.874 linhas lidas; SHA-256 do conjunto de corpos: `fc7b1cdc735d7f271c066a3a0d1ddac1ad40091db4e9e14ca12bd8295e422423`.

## Comando

```bash
OBS_DATA_DIR=<pasta> OBS_PUBLICADO_DIR=<parcial do SICONFI> uv run --project backend python -m observatorio.coleta siconfi
```

## Resultado

Lote aprovado. A despesa por função não mudou (44, 45 e 57 município-anos conferidos na empenhada, liquidada e paga, como em 25/11/2026).

CFEM declarada: 80 município-anos com MSC de dezembro (2019 a 2025; o ano corrente ainda não tem MSC de dezembro nem DCA).

| Ano | identificado | receita_sem_despesa | parcial | nao_identificavel | sem_cfem |
| --- | --- | --- | --- | --- | --- |
| 2019 | 1 | 3 | 0 | 3 | 4 |
| 2020 | 2 | 0 | 0 | 5 | 3 |
| 2021 | 3 | 0 | 0 | 5 | 4 |
| 2022 | 5 | 2 | 0 | 2 | 2 |
| 2023 | 5 | 5 | 0 | 1 | 1 |
| 2024 | 8 | 3 | 0 | 1 | 0 |
| 2025 | 7 | 3 | 1 | 1 | 0 |

- **Despesa com e sem fonte CFEM publicada em 42 município-anos.** Parauapebas e Canaã dos Carajás nos 7 anos, Curionópolis em 6; nenhum de São Geraldo do Araguaia.
- **Receita publicada em 55 município-anos.** Inclui 13 em que a despesa ficou fora (12 em fonte misturada e 1 parcial). Os 12 `sem_cfem` não declararam receita de CFEM.
- **Fora por divergência com a DCA (12) ou sem DCA (1):**
  - São Geraldo do Araguaia: 2019 e 2021 a 2024, com a MSC de 2% a 6% distante da DCA I-E (abaixo até 2023, acima em 2024);
  - São João do Araguaia: 2019 (MSC zerada), 2022 e 2025;
  - Bom Jesus do Tocantins: 2023;
  - Brejo Grande do Araguaia: 2025;
  - Marabá: 2021;
  - Palestina do Pará: 2024;
  - Bom Jesus do Tocantins 2025: sem DCA I-E.
- **Conferência com o notebook:** os 126 totais de despesa com fonte CFEM publicados (42 município-anos × 3 estágios) e as 55 receitas coincidem ao centavo com as planilhas do notebook (pasta `CFEM planilhas [Completo]`).
- **Casos reconhecíveis:**
  - Parauapebas 2024: receita de R$ 763.016.942,49, igual à DCA I-C, e paga com fonte CFEM de R$ 759.326.070,06 (o exemplo da RN-CFE-24 dá 759,3 milhões);
  - Canaã dos Carajás 2020 e Parauapebas 2020: fonte `9400000`, com 100% da receita de CFEM;
  - Marabá 2024: receita pela conta dos Estados (1.7.2.2.51), R$ 173.377.610,78.
- **API local** com o pacote novo: a dimensão econômica traz os sete indicadores, com o filtro `categoria`, o CSV e o Swagger (HTTP 200).

## Teste do workflow em branch temporária

Autorizado pelo mantenedor. Em 29/11/2026, 01:11 UTC, a branch `teste/siconfi-cfem` (com `push` no `on:` de `coletar-siconfi.yml`) rodou o workflow de verdade (execução 46209965936, 13 min): `coletar` e `publicar` com sucesso. Sem `forcar`, o `--somente-se-mudou` coletou porque o parcial publicado não tinha os indicadores da CFEM, como esperado. A Release `fonte-siconfi-2026-11-29-0123` trouxe os mesmos números da coleta local (42 município-anos com a despesa, 80 com MSC), e o pacote `pacote-2026-11-29-0124` juntou a CFEM arrecadada e os dez indicadores do SICONFI. Depois, as duas Releases foram apagadas com as tags, a branch remota também, e a Latest (`anm-2026-11-28-1641`), as 31 Releases e as issues (nenhuma) ficaram como antes.

## O que não foi verificado

- O gatilho `schedule` (só vale na `main`).
- A causa das divergências em funções do Executivo (sobretudo Educação) em São Geraldo do Araguaia, São João do Araguaia, Brejo Grande do Araguaia e Palestina do Pará. As da função 01 vêm da Câmara fora da MSC agregada (nota de evidência da RN-CFE-24).

## O que continua pendente

- Pará e Brasil: grupos de comparação, médias e valor por habitante (PR seguinte). A coleta dos 144 municípios do Pará deve levar de 2 a 3 horas.
- A parcela de município afetado no lado da ANM (RN-CFE-24, item em aberto).
