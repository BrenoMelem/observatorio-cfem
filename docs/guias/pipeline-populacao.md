# Pipeline da população do IBGE e dos valores por habitante

Como rodar a população do IBGE de ponta a ponta e como os valores por habitante saem dela. O padrão que cada fonte segue está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md). Os resultados de execução ficam em [registros/](../registros/).

## O que a fonte publica

Dois indicadores anuais (`mes` vazio), em pessoas, para os 12 municípios da RI Carajás:

| Indicador | Origem | Anos |
| --- | --- | --- |
| `populacao_estimada` | SIDRA, agregado 6579, variável 9324 (RN-FNT-01) | Todos os do agregado, descobertos em cada coleta. Em 26/12/2026: 2001 a 2006, 2008, 2009, 2011 a 2021 e 2024 a 2026 |
| `populacao_censitaria` | Censo 2022, primeira apuração (28/06/2023), e Relação da População dos Municípios enviada ao TCU em 2023 | 2022 e 2023 |

O IBGE não tem estimativa municipal de 2007, 2010, 2022 e 2023 no agregado. Esses anos ficam ausentes em `populacao_estimada`, sem interpolação. Os dois últimos têm os denominadores que o IBGE usa no PIB per capita (RN-IND-12), num indicador próprio, porque Censo e estimativa não formam uma série (RN-MOD-13). O `aviso` de cada ponto diz a natureza dele.

O Censo 2022 teve duas apurações. A segunda, de 27/10/2023, mudou três dos 12 municípios (Marabá, Parauapebas e São João do Araguaia). A de 2022 é a primeira, porque é ela que reproduz o PIB per capita oficial de 2022; a relação de 2023 já traz a segunda. A diferença entre 2022 e 2023 nesses municípios é revisão, não crescimento.

### O total do Brasil

O total do Brasil sai em indicadores próprios, `populacao_estimada_brasil` e `populacao_censitaria_brasil`, com `nivel_territorial` = `pais` e `territorio_id` = `1` (RN-IND-12). Ele é o denominador de `pib_per_capita_brasil` (RN-IND-09), calculado na montagem com o `pib` do mesmo nível.

| Anos | Origem | Conferência |
| --- | --- | --- |
| Os da estimativa | SIDRA 6579, nível N1, num pedido à parte (`sidra-6579-brasil.json`) | Igual à soma de todos os municípios da mesma tabela oficial |
| 2022 | Tabela do Brasil no zip da primeira apuração do Censo 2022 | Igual, na margem do arredondamento do PIB per capita ao centavo (34 pessoas em 2022 e 30 em 2023), à população implícita na base do PIB, somada em todos os municípios |
| 2023 | Planilha do Brasil e das UFs da relação enviada ao TCU | A mesma de 2022 |

- O ano que não confere fica fora só no Brasil, com o motivo em `conferencia.brasil` do relatório, e não abre issue. Em 28/12/2026 são 2004, 2008, 2009 e 2012, em que o total do SIDRA difere da soma dos municípios. Esses totais vão para `conferencia.brasil.divergentes`, e o PIB per capita do Brasil os usa com a marca `divergente` (RN-VPU-07).
- Um parcial da população sem o Brasil continua valendo: a montagem só não publica `pib_per_capita_brasil`.
- A coleta dos maiores mineradores não pede o Brasil.

## Os valores por habitante

A montagem do pacote calcula seis indicadores anuais, em `BRL nominal por habitante`, só dos municípios (RN-IND-10, RN-IND-12):

| Indicador | Numerador |
| --- | --- |
| `cfem_arrecadada_por_habitante` | total anual de `cfem_arrecadada` |
| `cfem_recebida_por_habitante` | total anual de `cfem_recebida`, por categoria (`produtor`, `afetado`) |
| `despesa_funcao_empenhada_por_habitante`, `despesa_funcao_liquidada_por_habitante`, `despesa_funcao_paga_por_habitante` | a despesa de cada função, subfunção e do total |
| `investimento_pago_por_habitante` | `investimento_pago` |

- O total anual da CFEM só existe com os 12 meses validados (RN-CFE-05, RN-CFE-06), como na API. O de 2025 da CFEM recebida sai com 11 meses e o aviso (RN-CFE-08).
- O `aviso` traz a população usada, com o número de pessoas, e marca a quebra de 2022 e 2023. Ano sem população sai `ausente`, com o motivo.
- `conferencia`, categoria e avisos da origem são herdados. A divisão usa o valor cheio e o arredondamento ao centavo vem no fim (RN-CFE-11).
- Cada um é um derivador independente: se faltar o parcial de uma fonte, só o indicador dela não sai, e `qualidade-derivados.json` diz o que faltou.
- Os indicadores por habitante da CFEM declarada (`despesa_total_por_habitante`, `despesa_cfem_por_habitante` e os demais do SICONFI) usam a população da DCA, por exceção de 28/11/2026 à RN-IND-12. Não são comparáveis com estes.

Outros quatro indicadores trazem o valor da **RI Carajás inteira** (RN-MOD-18): `investimento_pago_por_habitante_ri` e `despesa_funcao_<estágio>_por_habitante_ri`, com `nivel_territorial` = `RI`.

- São a soma dos 12 municípios dividida pela soma da população deles, e não a média das razões municipais.
- Ficam fora da série dos municípios, como `pib_per_capita_ri`, para não entrar em soma ou ranking.
- O ano sem algum dos 12 sai `ausente`, com quem falta no `aviso` (RN-TER-02). O município com declaração mas sem linha na função conta como zero se a soma das suas funções fecha com o total, com o nome no `aviso`; na subfunção, conta como falta (RN-MOD-10, exceção de 28/12/2026).
- O cálculo está em `publicacao/contas_prontas.py` (`por_habitante_da_ri`), usado também pelo grupo dos [maiores mineradores](pipeline-maiores-mineradores.md), que tem coleta própria.

Três indicadores dividem a RI em **mineradores e não mineradores** (RN-MOD-18, 28/12/2026): `despesa_funcao_<estágio>_por_habitante_grupos_ri`, com `nivel_territorial` = `grupo`.

- O campo `grupo` separa as linhas: `mineradores_ri` (Parauapebas, Canaã dos Carajás, Marabá e Curionópolis) e `nao_mineradores_ri` (os outros 8). A lista está em `modelo/territorios.py`.
- A conta e o tratamento das faltas são os da RI, com os municípios do grupo; `municipios_na_media` traz 4 ou 8.
- Saem na montagem, sem coleta própria, dos parciais do SICONFI e da população.

## A cadeia

```
SIDRA 6579 e FTP do IBGE → fontes/ → validacao/ (contra a tabela oficial) → publicacao/ → montagem (por habitante) → API e CSV
```

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Baixa os períodos e os valores do SIDRA, a tabela do Pará do Censo 2022 e a relação de 2023; guarda os brutos com URL e SHA-256 em `indice.json` (RN-FON-13, RN-FON-14). Confere layout, unidade e municípios (RN-VPU-04, RN-FNT-19, RN-TER-07) | `fontes/populacao_ibge.py`, `fontes/tabela_populacao.py` |
| Validação | Trava de tolerância zero (RN-VPU-07): um ano só sai se os 12 municípios forem iguais aos da referência. 2022 e 2023 são conferidos com a população implícita na base oficial do PIB dos Municípios (PIB ÷ PIB per capita). O ano que não confere fica fora, com os valores no relatório | `validacao/populacao_ibge.py` |
| Publicação | Um parquet por indicador no pacote parcial. Ano já publicado que deixe de conferir reprova a coleta, e o pacote anterior continua (RN-VPU-02, RN-VPU-03) | `publicacao/pacote.py` |
| Montagem | Junta os parciais e calcula os valores por habitante | `publicacao/derivados.py`, `publicacao/por_habitante.py` |
| API | População na dimensão `social`; valores por habitante na `economica` | `api/` |

O `populacao.json` da Fase 1 continua legível em pacote antigo, mas sai do pacote (e é ignorado pela API) quando há `populacao_estimada.parquet`, para o mesmo ponto não aparecer duas vezes.

## Rodar

Da raiz do repositório (o extra `coleta` traz os leitores de planilha):

```
uv run --project backend --extra coleta python -m observatorio.coleta populacao
uv run --project backend --extra coleta python -m observatorio.coleta populacao --somente-se-mudou
```

Com `--somente-se-mudou`, termina em `sem_mudanca` quando as datas do SIDRA, os brutos e o arquivo de referências são os do pacote publicado. O relatório completo fica em `output/observatorio/qualidade/populacao-*.json`.

```text
GET /api/v1/dimensoes/social?indicador=populacao_estimada&periodicidade=anual
GET /api/v1/dimensoes/economica.csv?indicador=cfem_arrecadada_por_habitante&periodicidade=anual
```

## Referências

`data/referencia-populacao-ibge.json` guarda, por ano, os valores dos 12 municípios e a soma de todos os municípios (`brasil`) na tabela oficial (relação do Diário Oficial ou do TCU), com URL, edição, SHA-256 e data da captura. É regravado por:

```
uv run --project backend --extra coleta python -m observatorio.referencias_populacao --saida data/referencia-populacao-ibge.json
```

O comando procura as tabelas na pasta `Estimativas_<ano>/` do FTP do IBGE e mantém sem mudança o ano cujos valores são os mesmos. Confira o `git diff` antes de commitar.

**Todo ano, depois da divulgação (fim de agosto):** a coleta seguinte traz o ano novo do SIDRA, que fica fora por falta de referência, e o workflow abre a issue "População do IBGE com ano fora da publicação". Rode a captura, confira e abra o PR; com a referência nova na `main`, a coleta seguinte publica o ano.

## Agenda

`coletar-populacao.yml` verifica uma vez por mês, no dia 20, às 07:30 UTC, e aceita disparo manual com `forcar=true`. A publicação vai para uma Release `fonte-populacao-*`, com os brutos, e chama `publicar-pacote.yml`. Falha abre ou comenta uma issue. O agendamento só vale a partir da `main`.

## Limites conhecidos

- A trava compara duas publicações do mesmo órgão: garante que o SIDRA traz os números oficiais, não que a estimativa esteja certa.
- Em 2011, a relação do Diário Oficial traz uma pessoa a menos que o SIDRA em cinco municípios. A referência desse ano é a edição enviada ao TCU, igual ao SIDRA nos 12.
- As mudanças de patamar da população (de 2006 para 2008 e de 2021 para 2022, sobretudo em Canaã dos Carajás, de 39.103 para 77.079 pessoas) mudam o valor por habitante. A estimativa anterior ao Censo não foi revista pelo IBGE no agregado.
- A coleta depende dos arquivos do Censo 2022 e da relação de 2023 no FTP do IBGE. Se mudarem de endereço, ela falha e o pacote anterior continua publicado.
