# Retomada da dimensão econômica em 15/12/2026

## Estado da entrega

- O retrato do Obsidian de 14/12/2026 identificava a integração parcial e o acervo fiscal do professor. A consulta ao GitHub confirmou a [`develop` em `f421544`](https://github.com/BrenoMelem/observatorio-cfem/commit/f4215448a35b772e673933b8f8d8554092a9838b) e a [`main` em `a548a47`](https://github.com/BrenoMelem/observatorio-cfem/commit/a548a4719efde5f1dd5ae396a73caa9452029def). A release consolidada mais recente consultada foi [`pacote-2026-12-13-1215`](https://github.com/BrenoMelem/observatorio-cfem/releases/tag/pacote-2026-12-13-1215).
- Os PRs abertos eram [#99, desempenho da API](https://github.com/BrenoMelem/observatorio-cfem/pull/99), [#101, CI](https://github.com/BrenoMelem/observatorio-cfem/pull/101), [#102, evidência do TCM-PA](https://github.com/BrenoMelem/observatorio-cfem/pull/102) e [#103, rascunho das páginas de CFEM](https://github.com/BrenoMelem/observatorio-cfem/pull/103). A [issue #73](https://github.com/BrenoMelem/observatorio-cfem/issues/73) acompanha a captura das referências ANM Extra.
- O portal integra dados publicados de PIB municipal, preços de ferro e cobre, arrecadação de CFEM e finanças municipais. F22 segue parcial, conforme as [pendências do portal](../adr/pendencias-implementacao-adr-019.md). Pela RN-ENT-12, emprego e renda pertencem à dimensão social. [Regra de entrega dos dados](../regras-de-negocio/entrega-dos-dados.md#rn-ent-12-a-dimensão-econômica-é-a-primeira)
- A leitura dos Parquet da release confirmou 168 linhas de PIB municipal, com os 14 exercícios de 2010 a 2023 para cada polo. Os 55 arquivos conferiram com os hashes do manifesto da versão `93d9ee87a192c32f891093282a6ccd6130d23abb1daa5ef4a367cf16d570f0d0`. O SHA-256 do arquivo `publicado.tar.gz` é `13d6a00c9ec8ce48ca7b958b932071f7c0f0e72c058be085d6a7ed0e7cac39b5`.

## Conferência da planilha do professor

A edição `CFEM_comparacao_2026.xlsx` está na pasta `PLANILHA-DE-DADOS/CFEM planilhas [Full]` do acervo. Gerada em 27/11/2026 às 16h01, declara corte em setembro de 2026. Usa a MSC orçamentária do SICONFI e a DCA para identificação e conferência. Os valores estão em reais nominais e a despesa está no estágio liquidado. A aba `Leia-me`, células `A2:A12`, documenta o recorte.

| Município (IBGE) | Receita de CFEM declarada | Despesa liquidada com fonte CFEM | Despesa liquidada de outras fontes | Despesa liquidada total | Participação da CFEM na despesa |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parauapebas (1505536) | 374.112.037,24 | 498.696.387,63 | 1.332.056.140,69 | 1.830.752.528,32 | 27,24% |
| Canaã dos Carajás (1502152) | 592.189.465,14 | 505.682.863,46 | 803.822.788,09 | 1.309.505.651,55 | 38,62% |
| Dois municípios | 966.301.502,38 | 1.004.379.251,09 | 2.135.878.928,78 | 3.140.258.179,87 | 31,98% |

Os valores municipais vêm de `Resumo R$!B3:C7`. As somas por função no XLSX e por subfunção no CSV reproduziram os seis totais municipais de despesa ao centavo. No CSV de liquidação, a conferência usou as linhas de 2026 dos códigos IBGE 1505536 e 1502152, ambos com status `identificado`. O percentual conjunto usa a razão entre os dois totais de despesa.

No acumulado da edição, os dois municípios liquidaram cerca de R$ 1 bilhão em despesas com fonte CFEM. A participação dessa fonte na despesa total foi maior em Canaã. A despesa com fonte CFEM pode usar recursos recebidos em exercícios anteriores. Por isso, interpretar a diferença entre receita e despesa exige os saldos e a movimentação financeira. O CSV agrega por ano, de modo que o corte em setembro é o declarado pela edição. Uma comparação com 2025 exige o mesmo corte mensal, pois a planilha anual de 2025 cobre o exercício completo. A concordância entre o XLSX e o CSV verifica a consistência interna da edição.

No pacote da release, as observações de 2026 dos dois polos em `receita_cfem_declarada`, `despesa_cfem_liquidada` e `despesa_total_liquidada` têm `mes_referencia = 10` e status provisório. A receita de CFEM acumulada até outubro de 2026 é de R$ 413.827.117,87 em Parauapebas e R$ 655.119.681,85 em Canaã. Para conciliar os valores do acervo com os da API, é necessário obter a edição correspondente ao corte de setembro e conferir os filtros e o método da MSC.

| Arquivo no acervo | SHA-256 |
| --- | --- |
| `CFEM_comparacao_2026.xlsx` | `f720907aab9fe70db3633de9341be1c59f02e02916b598c656b5dcc132c2d007` |
| `CFEM_base_municipios_liquidado_2026.csv` | `7a5ffe20295591a0b05c1aa9c7dbe2c4cbba536e8b0bc58b41a850e86a83150e` |

## Cobertura do painel econômico

| Gráfico ou área | Série publicada ou trabalho pendente |
| --- | --- |
| PIB municipal e participação dos polos na RI | `pib_municipal` do SIDRA. O índice usa o primeiro ano comum com PIB positivo para ambos os polos. A participação de cada polo exige os 12 PIBs municipais no ano. |
| Participação da RI no Pará e no Brasil | Publicar o PIB do Pará e do Brasil com contrato territorial próprio e usar os 12 municípios no numerador do mesmo exercício. |
| PIB per capita | O gráfico ainda usa a referência do protótipo. Publicar a série oficial do IBGE com a ressalva sobre a referência populacional de 2022 para o ponto de 2023. |
| Composição setorial | O gráfico de protótipo separa a indústria extrativa. O `vab_industria` disponível mede a indústria total. Para manter a abertura do gráfico, é preciso definir fonte e método para a extração. |
| Preços de ferro e cobre | `preco_minerio_ferro_spot` e `preco_cobre`, do Pink Sheet. |
| Cota municipal estimada | Cálculo sobre `cfem_arrecadada` com percentuais legais por período. A CFEM recebida exige a série de distribuição da ANM. |
| Autuações de CFEM | A análise de autuações depende da publicação dos dados do auto de infração da ANM, prevista no rascunho do PR #103. |
| Composição das receitas e cota do ICMS | A composição de um exercício usa `receita_corrente_bruta`, `receita_cfem_declarada` e `cota_parte_icms`. A divisão da cota regional usa `cota_parte_icms`. A composição histórica de Canaã e a comparação de impostos próprios ainda usam a palestra do protótipo. |
| Peso da CFEM na receita corrente | Usa `receita_cfem_declarada` e `receita_corrente_bruta`. É preciso preservar as definições e a cobertura ao comparar com a planilha fiscal. |
| Despesas por função | O explorador tem integração para os estágios empenhado, liquidado e pago. O gráfico histórico de composição de Canaã ainda usa o protótipo. O pacote contém séries por habitante do recorte de CFEM declarada, como `despesa_total_liquidada_por_habitante`. Ainda é preciso verificar a equivalência de método e cobertura antes de usar essas séries nos gráficos de urbanismo e agricultura. |
| Investimento público | `percentual_investimento_na_despesa` e `investimento_pago` alimentam os gráficos. O segundo mostra valores totais enquanto falta população publicada para o cálculo per capita. |

## Próximas entregas em ordem

1. **PIB oficial por habitante.** Preparar a fonte a partir do TXT oficial do PIB dos Municípios e reaproveitar a validação e a publicação do PIB. Conferir os 12 municípios e os 14 exercícios de 2010 a 2023, conferir a unidade em R$ por habitante e expor edição e método na API. A tela deve mostrar a ressalva de 2023 junto ao dado. [Conferência de 09/12/2026](fontes-dinamica-economica-2026-12-09.md)
2. **Finanças municipais e F22.** Comparar a planilha com o pacote somente quando exercício, mês, estágio, fonte de recurso e território forem equivalentes. Registrar diferenças com a edição de cada fonte. Conectar as séries históricas com fonte e cobertura verificadas e incluir população oficial para os gráficos por habitante. Manter lacunas e a identificação do protótipo visíveis. [F22](../adr/pendencias-implementacao-adr-019.md)
3. **PIB regional em perspectiva.** Definir o contrato para UF e Brasil, publicar os dois denominadores do SIDRA 5938 e testar que o cálculo deixa a participação ausente quando falta qualquer município do numerador. [RN-IND-09](../regras-de-negocio/indicadores-derivados-e-compostos.md#rn-ind-09-pib-per-capita-e-participação-da-ri-no-pib-são-dois-indicadores)
4. **Composição industrial, CFEM recebida e autuações.** Para a indústria, decidir se a entrega mostra só VAB industrial total ou se aguarda uma fonte que identifique a extração. Para a CFEM, acompanhar as decisões do PR #103 antes de publicar a distribuição e as autuações e ligar as séries ao portal. [PR #103](https://github.com/BrenoMelem/observatorio-cfem/pull/103)
