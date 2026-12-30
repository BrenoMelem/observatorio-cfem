# Pipeline do SICONFI: despesa por função, CFEM declarada e receitas da DCA, da coleta à API

Como rodar a despesa por função, a CFEM declarada e as receitas da DCA do SICONFI de ponta a ponta: a API do Tesouro entra, a API do observatório entrega as observações, com o resultado da conferência. O padrão que cada fonte segue está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md); o que cada execução encontrou fica em [registros/](../registros/). Este guia não traz resultados datados.

## O que é publicado

Três indicadores, um por estágio da despesa: `despesa_funcao_empenhada`, `despesa_funcao_liquidada` e `despesa_funcao_paga` (RN-FNT-04). Cada observação é um município, um exercício e uma categoria:

| `categoria` | O que é | Exemplo de `categoria_nome` |
| --- | --- | --- |
| `total` | Despesas exceto intraorçamentárias | Despesas Exceto Intraorçamentárias |
| `FF` | Função | Educação (`12`) |
| `FF.SSS` | Subfunção | Ensino Fundamental (`12.361`) |
| `FF.demais` | Subfunções que a DCA agrupa | Demais Subfunções |

Desde 26/12/2026 a conferência **só informa** (RN-FNT-04, RN-VPU-07): sai tudo o que a DCA traz, e o campo `conferencia` diz `conferido`, `divergente` ou `sem referência`, o mesmo em todas as linhas do município, exercício e estágio.

Na mesma coleta saem os indicadores da **CFEM declarada pelo município** (RN-CFE-24, revisões de 28/11 e 05/12/2026), de 2019 ao ano corrente, que são as saídas da planilha padrão do notebook do laboratório:

| Indicador | Categoria | Unidade |
| --- | --- | --- |
| `receita_cfem_declarada`, `receita_total_declarada` | nenhuma | BRL nominal |
| `despesa_cfem_<estágio>`, `despesa_nao_cfem_<estágio>`, `despesa_total_<estágio>` | `total`, `FF`, `FF.SSS`, `sem_funcao` | BRL nominal |
| os mesmos com `_por_habitante` (e `receita_cfem_declarada_por_habitante`) | idem | BRL nominal por habitante |
| `percentual_cfem_na_area_<estágio>` (CFEM ÷ total da categoria) | idem | % |
| `percentual_despesa_com_cfem_<estágio>` (CFEM ÷ total, categoria total) e `percentual_cfem_executada_<estágio>` (CFEM ÷ receita de CFEM) | nenhuma | % |

`<estágio>` é `empenhada`, `liquidada` ou `paga`; `sem_funcao` é a linha da MSC sem função. Com e sem fonte CFEM somam o total da MSC do estágio; a MSC não agrupa subfunções em "Demais", então as categorias não são as mesmas da DCA. `percentual_despesa_com_cfem` repete o `percentual_cfem_na_area` da categoria total, como a planilha do notebook. Percentual com divisão por zero não sai. Ver a seção [CFEM declarada](#cfem-declarada-pelo-município).

Os níveis estão na mesma série. Some só categorias do mesmo nível: função com subfunção conta duas vezes. Os campos `categoria` e `categoria_nome` são a exceção de 25/11/2026 da RN-MOD-03.

Saem também quatro indicadores da DCA dos anos encerrados, desde 2013 (RN-ENT-12, decisões de 15/11, 20/11 e 05/12/2026), sem categoria e em BRL nominal: `receita_corrente_bruta`, `receita_corrente_liquida_fundeb`, `cota_parte_icms` e `investimento_pago`. Ver a seção [Receitas da DCA](#receita-corrente-cota-parte-do-icms-e-investimento). Desde 19/12/2026, a divisão do ICMS entre os municípios da RI (`participacao_icms_na_ri` e `participacao_ri_no_icms_pa`, ver [a seção](#divisão-do-icms-entre-os-municípios-da-ri)). Desde 26/12/2026, os impostos próprios, o IPTU, o ISSQN, o FPM e as proporções da receita corrente e do PIB (RN-IND-14, ver [a seção](#impostos-próprios-iptu-issqn-e-fpm)).

## A cadeia

```
API do SICONFI → fontes/siconfi.py → validacao/siconfi.py → publicacao/ → api/ → Swagger, CSV
```

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Para os 12 municípios, de 2013 ao ano corrente (RN-TMP-01), baixa a DCA Anexo I-E, o RREO Anexo 2 do 6º bimestre, a MSC de dezembro e o extrato de entregas, lendo todas as páginas. Guarda cada resposta comprimida, com o SHA-256 do corpo, e um `indice.json` (RN-FON-13, RN-TMP-18). Confere as chaves de cada linha e falha em layout novo (RN-VPU-04). Converte a DCA em observações com `Decimal`; a edição de cada observação é o status e a data da entrega da DCA (RN-TMP-04) | `backend/src/observatorio/fontes/siconfi.py` |
| Validação | Fechamento: a soma das funções tem de bater com o total; senão o lote é reprovado (RN-FNT-04). Conferência ao centavo (RN-FNT-04) de cada município, exercício e estágio: empenhada e liquidada com o RREO, paga com a MSC (conta 6.2.2.1.3.04, sem a modalidade 91). Tudo sai, com a marca em `conferencia`: `conferido` só se o total e todas as linhas coincidirem; o que não confere vai também para `nao_conferidos` no relatório, com o motivo | `backend/src/observatorio/validacao/siconfi.py` |
| Publicação | Um parquet por indicador no pacote imutável, mantendo os indicadores das outras fontes; a série homologada não pode encolher, salvo no município e exercício cuja entrega mudou (RN-VPU-02, RN-TMP-04) | `backend/src/observatorio/publicacao/pacote.py` |
| API | Rotas por dimensão com o filtro `categoria`; o CSV traz as duas colunas de categoria | `backend/src/observatorio/api/` |

### Como o RREO é casado com a DCA

O RREO não traz código de função nem de subfunção, só o nome. A validação reconhece a função pelo nome (sem acento nem pontuação: "Infra-Estrutura Urbana" e "Infraestrutura Urbana" coincidem), e "FUxx - Administração Geral" é a subfunção xx.122. O RREO lista às vezes mais subfunções que a DCA: as que a DCA agrupa em "Demais Subfunções" são somadas e comparadas com a linha `FF.demais` (em Marabá, 2015 e 2016, a DCA dá a essa linha o código `FF.999`). Subfunções que o Tesouro renomeou ("Assistência ao Idoso" e "Assistência à Pessoa Idosa") contam como a mesma. A MSC tem os códigos; "Demais" é a função menos as subfunções que a DCA lista.

## CFEM declarada pelo município

Leva ao produto o notebook de laboratório `scripts/financas/cfem_siconfi_municipios.ipynb`, com polars e `Decimal`, como o mantenedor decidiu em 05/12/2026 (RN-CFE-24). Usa a mesma MSC já baixada para a conferência da paga e mais uma consulta por município e ano: a DCA, Anexo I-C.

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Dicionário | As naturezas de receita da CFEM saem da **descrição** das contas da DCA I-C de cada ano, de todos os municípios coletados: transferência recebida (1.7) descrita como compensação financeira pela exploração de recursos minerais, sem ICMS, perdas, hídricos, petróleo, gás natural, FEP, ressarcimento, usurpação nem lavra ilegal. Ano sem DCA usa a união dos outros; sem DCA nenhuma, os códigos de referência. Código e descrição que discordam viram alerta | `backend/src/observatorio/fontes/siconfi_cfem.py` (`DicionarioCfem`) |
| Fonte | Reduz a MSC a receita realizada (6.2.1.2) por fonte de recursos e natureza e a despesa (empenhada 6.2.2.1.3.01 a .07; liquidada .03, .04 e .07; paga .04; sem a modalidade 91) por estágio, fonte, função e subfunção. A fonte sem o dígito do exercício (`1708` e `2708` são `708`). Em cada ano, a fonte da CFEM é a que recebe ao menos 95% da sua receita (sem rendimentos, 1.3.2.1) de naturezas de CFEM; fonte que foi da CFEM em outro ano e recebe até R$ 1.000 ou 5% de outra receita conta como gasto de saldo, e a cobertura conta essas fontes | idem |
| Mês | Ano encerrado: a MSC de dezembro; sem ela, a de novembro ou de outubro. Ano corrente: a MSC do último mês com entrega de Parauapebas (1505536), com o mesmo recuo; o valor é acumulado e sai `provisório`. O mês usado vai no campo `mes_referencia` | `backend/src/observatorio/fontes/siconfi.py` (`msc_com_recuo`, `ultimo_mes_msc`) |
| Situação | `identificado`, `receita_sem_despesa` (liquidado abaixo de 5% da receita), `parcial`, `nao_identificavel` (só em fonte misturada) e `sem_cfem` | `siconfi_cfem.py` |
| População | Cadastro do SICONFI que vem na DCA do ano; sem ela, a do ano mais próximo na DCA; por fim, a do cadastro de entes (exceções à RN-IND-12) | `siconfi.populacoes` |
| Validação | Receita de CFEM da MSC contra a DCA I-C e total de cada estágio contra a DCA I-E, até R$ 1 ou 0,5% do valor da DCA, o maior dos dois. A conferência **só informa** (exceção de 05/12/2026 às RN-VPU-01, 07 e 10): o resultado vai no campo `conferencia` (`conferido`, `divergente`, `sem referência`) e a divergência fica em `cfem.nao_conferidos`. A receita, a receita total e a despesa total saem sempre; a despesa com e sem fonte CFEM e os percentuais, só em `identificado` e `receita_sem_despesa` | `backend/src/observatorio/validacao/siconfi.py` |

### Médias de grupo

Decisões do mantenedor de 28/11, 30/11 e 05/12/2026 (RN-CFE-24). A coleta lê o cadastro de entes do SICONFI e, para os municípios do Pará fora da RI, de 2019 em diante, a MSC (com o mesmo recuo de mês) e a DCA (Anexos I-E e I-C). Cada município passa pela mesma identificação dos 12; nada deles é publicado individualmente.

| Grupo (`grupo`) | Quem entra |
| --- | --- |
| `mineradores_pa` | Municípios do Pará em `identificado` com receita de CFEM de pelo menos R$ 1 |
| `produtores_pa`, `nao_produtores_pa` | Os mineradores do Pará que a distribuição da ANM classifica como produtor (ao menos 50% da CFEM recebida como `Produtor`) ou não produtor; precisam de `--distribuicao-anm` |
| `mineradores_br`, `produtores_br`, `nao_produtores_br` | Os mesmos critérios no Brasil inteiro, Pará incluído; precisam de um ciclo completo da coleta do Brasil (`--cache-brasil`) |
| `demais_ri` | Os municípios da RI em `identificado` ou `sem_cfem` (com zero), não é indicador da RI |

Parauapebas e Canaã ficam fora de todas as médias. A média é simples, com zero para quem não tem a categoria; o valor por habitante é a média das razões municipais; os percentuais são a razão das médias (média da CFEM ÷ média do total), não a média dos percentuais. Cada linha de grupo traz `municipios_na_media` e, abaixo de 5 municípios, um `aviso`. Grupo de produtores ou não produtores vazio no ano sai como ausente, com o motivo no `aviso` (desde 2023 a ANM só traz `Produtor`). O campo `conferencia` diz quantos municípios do grupo não conferem com a DCA. O filtro `municipio_id` da API não esconde as linhas de grupo.

### Coleta do Brasil em partes

`python -m observatorio.coleta siconfi-brasil --cache-brasil PASTA --prazo SEGUNDOS` (`backend/src/observatorio/fontes/siconfi_brasil.py`) avança um ciclo por mês, em duas etapas:

1. **Triagem:** a DCA, Anexos I-C, I-D e I-E, de todos os municípios do país, em todos os anos encerrados desde 2013 (decisão de 28/12/2026; nenhum ano é congelado). Guarda as linhas da CFEM, os itens da receita, o investimento, a despesa total e a despesa por função.
2. **MSC:** só de quem declarou CFEM em algum ano desde 2019 (ou cuja triagem falhou). A despesa por função vem da triagem, sem nova consulta.

Faz 4 consultas em paralelo, no máximo 4 por segundo, e para de começar municípios novos no prazo. O estado (`progresso.json`, `triagem/`, `municipios/`) fica na pasta e passa de uma execução à outra; um município cuja triagem falha em duas execuções passa à MSC por precaução. Falha na etapa MSC mantém o ciclo em andamento até haver resultado para todos os candidatos. As respostas inteiras não são guardadas, por tamanho; cada município registra a URL e o SHA-256 de cada resposta usada.

O ciclo serve a duas coletas, e as duas só usam um ciclo `completo`:

| Quem usa | O que recebe |
| --- | --- |
| `siconfi`, médias `_br` | os municípios de fora do Pará, desde 2019, como antes (o Pará vem da coleta própria) |
| `financas-brasil`, linhas do Brasil | todos os municípios, desde 2013 |

**Versão do ciclo:** está em `VERSAO_CICLO` (3 desde 28/12/2026) e faz parte do nome da Release, `cache-siconfi-brasil-AAAA-MM-v3`. Assim, um ciclo novo não sobrescreve o completo de uma versão anterior, que continua valendo para as médias `_br` até o novo completar. Ao mudar o que o ciclo guarda, aumente a versão.

### Linhas do Brasil nas finanças

Investimento e despesa por função por habitante e a composição das receitas correntes do Brasil, desde 2013 (RN-ENT-12, RN-MOD-18).

```bash
uv run --project backend --extra coleta python -m observatorio.coleta financas-brasil --cache-brasil PASTA [--somente-se-mudou]
```

Não consulta o SICONFI: lê o ciclo completo e a população de todos os municípios (IBGE). O pacote parcial é próprio (`fonte-financas-brasil-*`), então uma falha aqui não atinge os outros indicadores. O código está em `financas_brasil.py`, em `fontes/`, `validacao/` e `publicacao/`.

- **Valores por habitante:** soma ÷ soma de quem declarou. Quem não tem a DCA do ano sai dos dois lados.
- **Função sem linha:** conta como zero se a soma das funções do município fecha com o total, como na RI (RN-MOD-10); se não fecha, ele sai dos dois lados naquela função.
- **Composição:** a base são os municípios com a receita corrente e todas as partes, com partes que não passam da receita. A CFEM vem da MSC de dezembro e conta como zero para quem não está entre os candidatos do ciclo. De 2013 a 2018 não há CFEM nem `demais`.
- **População:** a das linhas comparáveis (RN-IND-12). A soma dos municípios tem de ser igual ao total oficial do ano, senão o ano não sai. Em 2023 há uma diferença conhecida de 2.088 pessoas entre as duas tabelas do IBGE.
- **Brasília e Fernando de Noronha** ficam fora da conta e da contagem: não entregam a DCA como município (o Distrito Federal a entrega como estado).
- **Cobertura mínima:** o ano só tem valor quando os municípios que declararam o item somam ao menos 90% da população; senão sai `ausente`, com o motivo no `aviso` (RN-ENT-12, `COBERTURA_MINIMA`).
- **Relatório** (`qualidade-financas-brasil.json`): a cobertura por ano, os motivos de quem ficou fora e os valores por habitante a mais de 10 vezes da mediana, com o peso no total do país. Nada é excluído por ser extremo.


## Receita corrente, cota-parte do ICMS e investimento

Mais três consultas por município e ano encerrado (a DCA, Anexo I-D, e o RREO do 6º bimestre, Anexos 1 e 3), além da DCA, Anexo I-C, que passa a ser baixada desde 2013. O ano corrente não tem DCA e fica ausente.

| Indicador | Valor (DCA) | Referência informativa |
| --- | --- | --- |
| `receita_corrente_bruta` | Anexo I-C, receitas correntes, coluna "Receitas Brutas Realizadas" (2013: "Receitas Realizadas") | RREO Anexo 3, "RECEITAS CORRENTES (I)", total dos últimos 12 meses |
| `receita_corrente_liquida_fundeb` | a bruta menos a coluna "Deduções - FUNDEB" da mesma linha (2013 fica ausente: só há "Deduções da Receita") | RREO Anexo 1, receitas correntes, até o bimestre |
| `cota_parte_icms` | Anexo I-C, cota-parte do ICMS, coluna "Receitas Brutas Realizadas" | RREO Anexo 3, cota-parte do ICMS, total dos últimos 12 meses |
| `investimento_pago` | Anexo I-D, 4.4.00.00.00 Investimentos, coluna "Despesas Pagas" | RREO Anexo 1, investimentos, despesas pagas até o bimestre |

- **Códigos por período:** receita corrente 1.0.0.0.00.00.00 até 2017 e 1.0.0.0.00.0.0 desde 2018; ICMS 1.7.2.2.01.01.00 até 2017, 1.7.2.8.01.1.0 de 2018 a 2021 e 1.7.2.1.50.0.0 desde 2022; investimento, o mesmo código em todo o período. O código do ano vai no campo `conta_contabil`, e o ano em que ele muda leva o `aviso` "mudança na classificação contábil do Tesouro" (receita em 2018; ICMS em 2018 e 2022).
- **Casamento do RREO:** pelo nome exato da conta (`ReceitasCorrentes` não pode casar `ReceitasCorrentesIntra`) e, quando a linha vem repetida com o rótulo vazio e `Padrão` (RREO Anexo 1 de 2015 a 2017), vale a `Padrão`.
- **Sem RREO**, de 2019 em diante, a referência é a MSC de dezembro já baixada: receita realizada (6.2.1.2) nas naturezas que começam por 1, menos a conta 6.2.1.3.1.01 (dedução para o FUNDEB) na líquida; o ICMS pela natureza do ano (os dígitos do código sem o último); o investimento pela despesa paga (6.2.2.1.3.04) nas naturezas 4.4, sem a modalidade 91.
- **Conferência:** `conferido` quando a DCA difere da referência em até R$ 1 ou 0,5% da referência, o maior dos dois; `divergente` acima disso; `sem referência` sem RREO nem MSC. Só informa (exceção de 05/12/2026 às RN-VPU-01, 07 e 10): tudo sai, com o campo `conferencia`.
- **Ausências:** linha que falta na DCA, ou repetida com valores diferentes (RN-VPU-11), deixa só aquele indicador ausente, com o motivo em `receitas.ausentes` no relatório.

### Investimento como proporção da despesa

`percentual_investimento_na_despesa` (decisão de 06/12/2026, RN-ENT-12): investimento pago (4.4.00.00.00) ÷ despesa paga total sem intraorçamentárias (3.0 mais 4.0), as duas da DCA, Anexo I-D, em %, com duas casas.

| Nível | Quem | Desde | Como |
| --- | --- | --- | --- |
| `município` | os 12 | 2013 | razão do próprio município; `conferencia` repete a marca do investimento pago |
| `RI` | os 12 juntos | 2013 | soma sobre soma (RN-MOD-18), só no ano em que os 12 têm a DCA I-D (senão o ano vai para `ri_incompleta`) |
| `grupo` `municipios_pa` | todos os municípios do Pará com a DCA I-D | 2019 | média do investimento ÷ média da despesa |
| `grupo` `municipios_br` | todos os do Brasil, Pará incluído | 2019 | idem; só com um ciclo completo da coleta do Brasil |
| `grupo` da CFEM (`mineradores_pa`, `demais_ri`, `produtores_pa` etc.) | os mesmos membros das médias da CFEM declarada | 2019 | idem |

Para isso, a coleta do Pará baixa a DCA I-D dos outros 132 municípios nos anos encerrados desde 2019, e a triagem da coleta do Brasil baixa a I-D de todos os municípios de fora do Pará, guardando só o par investimento e despesa. Desde 28/12/2026 essa triagem inclui o Pará, mas as médias `_br` continuam a usar a coleta própria do Pará.

Código: `backend/src/observatorio/fontes/siconfi_receitas.py` (extração e referências) e `conferir_receitas` e `percentual_investimento` em `validacao/siconfi.py` (marca, percentual e médias).

### Divisão do ICMS entre os municípios da RI

Dois indicadores, decididos em 19/12/2026 (RN-ENT-12; nível `estado` pela exceção de 19/12/2026 da RN-MOD-03), em %, com duas casas, desde 2013, só anos encerrados, a partir da mesma conta e coluna da `cota_parte_icms`:

| Indicador | Nível | Valor |
| --- | --- | --- |
| `participacao_icms_na_ri` | `município` | cota-parte do município ÷ soma da cota-parte dos municípios da RI com DCA no ano |
| `participacao_ri_no_icms_pa` | `estado` (`territorio_id` 15, `territorio_nome` Pará) | soma da RI ÷ soma da cota-parte de todos os municípios do Pará com DCA no ano |

- **Município sem DCA:** se faltar algum dos 12, a divisão sai entre os que têm DCA e a parte da RI usa a soma deles, com o `aviso` "N de 12 municípios da RI com DCA" (em 2013 faltam Palestina do Pará e São João do Araguaia); se faltar algum município do Pará de fora da RI, a linha do Pará leva também "N município(s) do Pará sem DCA no ano". Ninguém entra como zero.
- **Conferência:** nenhuma própria. A linha do município repete no campo `conferencia` a marca da cota-parte dele; a do Pará sai sem marca, porque os municípios de fora da RI não são conferidos.
- **Coleta:** a coleta do Pará baixa a DCA, Anexo I-C, dos outros 132 municípios em todos os anos encerrados desde 2013 (de 2019 em diante ela já vinha para a CFEM declarada; os anos de 2013 a 2018 somam cerca de 790 consultas). Em 2013 o anexo se chama `Anexo I-C`.
- O relatório `receitas.divisao_icms` registra, por exercício, as contribuições em reais por município, o numerador da RI e o denominador estadual. `ausencias_ri` e `ausencias_pa` detalham os motivos, como DCA ausente, conta ausente e linhas conflitantes. Os municípios com zero declarado entram nas contagens de cotas-partes apuráveis. Os campos anteriores de contagem e de lista continuam no relatório.

Código: `cota_parte_icms` em `fontes/siconfi_receitas.py` e `divisao_icms` em `validacao/siconfi.py`.

### Impostos próprios, IPTU, ISSQN, FPM, SUS e FUNDEB

RN-IND-14, decisão de 26/12/2026. Usa a DCA I-C, o RREO e a MSC que a coleta já baixa; nenhuma consulta nova.

| Indicador | O que é | Onde é calculado |
| --- | --- | --- |
| `impostos_proprios` | Grupo "Impostos" da DCA I-C; no nível `estado`, a soma dos municípios do Pará com DCA | `fontes/siconfi_receitas.py`; a soma, em `validacao/siconfi.py` |
| `iptu`, `issqn`, `cota_parte_fpm` | As contas de cada um; de 2018 a 2021 o FPM é a soma de três contas, e `conta_contabil` lista as três | `fontes/siconfi_receitas.py` (`codigos_composicao`) |
| `percentual_impostos_na_receita_corrente` | Impostos ÷ receita corrente bruta: município, RI e Pará | `validacao/siconfi.py` (`percentual_impostos`) |
| `percentual_impostos_no_pib` | Impostos ÷ PIB do mesmo ano: município, RI e, com o PIB do Pará publicado, o Estado | `publicacao/impostos_no_pib.py`, na montagem do pacote |

- **Conferência:** informativa, como a das receitas: RREO Anexo 1 (impostos) ou Anexo 3 (os outros) e, sem RREO, de 2019 em diante, a MSC de dezembro.
- **PIB:** o cálculo usa `pib`; um parcial do IBGE anterior à troca de nome já entra na montagem como `pib`. O PIB está em mil reais; unidade diferente reprova a montagem.
- **RI e Pará:** razão das somas, com o `aviso` de quem falta. O Estado só tem o percentual do PIB no ano em que todos os municípios do Pará têm DCA.
- **Relatório:** `receitas.percentual_impostos`, por ano: `municipios_ri`, `ri_sem_valor`, `municipios_pa` e `pa_sem_valor`. O do PIB fica em `qualidade-derivados.json`, do pacote montado.

#### SUS e FUNDEB

`transferencias_sus` e `transferencias_fundeb` (RN-IND-14, decisão de 28/12/2026), em reais, desde 2013. Usam a DCA I-C que a coleta já baixa: nenhuma consulta nova. As contas de cada período estão em `PARTES_REPASSES`, em `fontes/siconfi_receitas.py`.

| Anos | SUS: União | SUS: Estado | FUNDEB: fundo | FUNDEB: complementação |
| --- | --- | --- | --- | --- |
| até 2017 | 1.7.2.1.33.00.00 | 1.7.2.2.33.00.00 | 1.7.2.4.01.00.00 | 1.7.2.4.02.00.00 |
| 2018 | 1.7.1.8.03.0.0 | 1.7.2.8.03.0.0 | 1.7.5.8.01.0.0 | já vem na conta do fundo |
| 2019 a 2021 | 1.7.1.8.03.0.0 e 1.7.1.8.04.0.0 | 1.7.2.8.03.0.0 | 1.7.5.8.01.0.0 | 1.7.1.8.09.0.0 |
| desde 2022 | 1.7.1.3.00.0.0 | 1.7.2.3.00.0.0 | 1.7.5.1.00.0.0 | 1.7.1.5.00.0.0 |

- **Contas de grupo:** só elas são somadas; as filhas já estão nelas. O código 1.7.1.8.04.0.0 era a assistência social em 2018 e passou a ser o bloco de investimentos do SUS em 2019.
- **`conta_contabil`:** as contas achadas naquele município e ano, e não a lista do período.
- **Parte que falta:** sem a conta da União ou do fundo (a primeira), o item fica ausente. Sem a outra, sai o que existe, e o `aviso` diz a conta que faltou.
- **Marabá, 2019 a 2021:** a complementação está em "Outras Transferências Multigovernamentais" (1.7.5.8.99.0.0). A conta entra, com `aviso`, só quando falta a da complementação.
- **Fora:** transferências de capital (contas 2.4) e convênios.
- **Conferência:** no FUNDEB, "Transferências do FUNDEB" do RREO Anexo 3 e, sem RREO, de 2019 em diante, a MSC. No SUS, só a MSC: os Anexos 1 e 3 não têm linha do SUS, e a API não devolve os Anexos 8 e 12.
- **Montagem:** as entradas são `opcionais` no derivador de `percentual_na_receita_corrente`. Com um parcial antigo, os dois itens não saem, `demais` se chama "Demais receitas correntes, com SUS e FUNDEB" e `qualidade-derivados.json` traz `sem_opcionais`.

### Composição da receita dos mineradores do Pará

`percentual_na_receita_corrente_maiores_mineradores_para` (RN-TER-09, RN-IND-14, decisão de 28/12/2026), desde 2013, no nível `grupo`: a conta da linha da RI de `percentual_na_receita_corrente`, para os 8 municípios de `MINERADORES_DO_PARA_SEM_FOCO`.

- **Coleta:** nenhuma consulta nova. A DCA I-C dos 144 municípios do Pará já é baixada desde 2013 para a divisão do ICMS, e a MSC deles, desde 2019 para as médias da CFEM.
- **Onde é calculado:** na coleta do SICONFI (`publicacao/receitas_mineradores_para.py`), e não na montagem, porque 6 dos 8 municípios são de fora da RI e não são publicados. Marabá e Curionópolis entram com o valor e a marca publicados.
- **Parte que falta:** sem o valor de algum dos 8, a parte sai ausente no ano, com o nome no `aviso`. `demais` exige todas as partes. A MSC entregue sem nenhuma linha de receita (Itaituba, dezembro de 2019) conta como falta, e não como CFEM zero.
- **Conferência:** a pior marca das partes. Nunca é `conferido`, porque o RREO dos 6 de fora da RI não é baixado. A CFEM deles é conferida com a DCA, como a da RI.
- **Retificação:** o extrato de entregas só é lido para os 12 municípios. Uma DCA corrigida de um dos 6 entra na coleta seguinte, mas não a dispara sozinha.
- **Relatório:** `receitas.mineradores_para`, com `municipios`, `sem_valor_fora_da_ri` (município, ano, parte e motivo), `avisos_fora_da_ri`, `linhas` e `sem_valor`.

### CFEM declarada na DCA, de 2013 a 2018

RN-CFE-24, decisão de 28/12/2026. É um indicador à parte: `receita_cfem_declarada` continua a vir da MSC e a começar em 2019, e a composição `percentual_na_receita_corrente` continua sem a CFEM nesses anos.

| Indicador | O que é | Onde é calculado |
| --- | --- | --- |
| `receita_cfem_declarada_dca` | Cota-parte da CFEM na DCA I-C, em reais | `cfem_declarada` em `fontes/siconfi_receitas.py` |
| `percentual_cfem_declarada_dca_na_receita_corrente` | CFEM ÷ `receita_corrente_bruta` do mesmo ano, em % | `cfem_da_dca_na_receita` em `publicacao/contas_prontas.py`, na montagem |

- **Coleta:** usa a DCA I-C que as receitas já baixam; nenhuma consulta nova.
- **Conta:** reconhecida pelo nome, com a mesma função da série da MSC (`receita_dca`). Hoje são a 1.7.2.1.22.20.00 até 2017 e, em 2018, a 1.7.1.8.02.2.0 (União) e a 1.7.2.8.02.2.0 (Estados). `conta_contabil` traz as usadas. Código e nome discordantes aparecem em `cfem.alertas_natureza`.
- **Conferência:** informativa, com a CFEM recebida da ANM, tipo Produtor, somada por ano a partir do `distribuicao.csv.gz` que a coleta já recebe em `--distribuicao-anm`. Sem o arquivo, ou sem registro do município no ano, sai `sem referência`. O percentual leva a pior marca entre a CFEM e a receita corrente.
- **Ausências:** sem conta com o nome da CFEM, o município fica ausente, com o motivo em `receitas.ausentes`. A linha da RI só sairia com os 12.
- **Montagem:** com um parcial anterior a 28/12/2026, o percentual não sai, e `qualidade-derivados.json` diz o que falta.

O indicador novo faz a primeira execução com `--somente-se-mudou` coletar mesmo sem entrega nova; as seguintes voltam a `sem_mudanca`.

## Rodar

Comandos a partir da raiz do repositório, em Bash. No PowerShell, troque `export NOME=valor` por `$env:NOME = "valor"`.

Para não perder a CFEM, parta do pacote publicado mais recente:

```bash
BASE=$(gh release list --limit 100 --json tagName -q '[.[] | select(.tagName | startswith("pacote-"))][0].tagName')
mkdir -p output/observatorio/publicado
gh release download "$BASE" --pattern publicado.tar.gz --dir tmp --clobber
tar -xzf tmp/publicado.tar.gz -C output/observatorio/publicado
```

Depois:

```bash
export OBS_DATA_DIR=output/observatorio
export OBS_PUBLICADO_DIR=output/observatorio/publicado
uv run --project backend python -m observatorio.coleta siconfi
```

A coleta faz cerca de 600 consultas para os 12 municípios e alguns milhares para a comparação com o Pará; leva de 1 a 3 horas, conforme o limite de ritmo da API. Erro de rede (inclusive conexão fechada sem resposta) é repetido até 5 vezes, com espera de 5 s dobrando; HTTP 429, até 8 vezes, com o `Retry-After`. A saída é um resumo em JSON com a situação, o caminho do relatório, a pasta do bruto e a contagem da conferência por estágio. Opções:

- `--distribuicao-anm CAMINHO`: o `distribuicao.csv.gz` da Release `anm-*` mais recente, para as médias de produtores e não produtores;
- `--cache-brasil PASTA`: a pasta de um ciclo completo da coleta do Brasil, para as médias `_br`;
- `--somente-se-mudou`: consulta só o extrato de entregas e para (`sem_mudanca`) se ele, a distribuição da ANM e o ciclo do Brasil forem os mesmos do relatório publicado.

O relatório de qualidade fica em `output/observatorio/qualidade/siconfi-<execução>.json` e dentro do pacote como `qualidade-siconfi.json`. O bruto fica em `output/observatorio/bruto/siconfi/<execução>/`.

Para servir e consultar a API, siga a seção correspondente de [pipeline-cfem.md](pipeline-cfem.md) (a API em execução não recarrega o código nem o pacote validado de novo; reinicie depois de mudar `api/`). Exemplo:

```bash
curl "http://127.0.0.1:8090/api/v1/dimensoes/economica?municipio_id=1505536&categoria=12"
curl -o despesa.csv "http://127.0.0.1:8090/api/v1/dimensoes/economica.csv?categoria=total"
```

## Workflow

`.github/workflows/coletar-siconfi.yml` roda no dia 5 de cada mês (RN-TMP-02, exceções de 25/11 e 05/12/2026). Ele baixa o pacote parcial anterior do SICONFI (`fonte-siconfi-*`), o `distribuicao.csv.gz` da Release `anm-*` mais recente e o ciclo completo mais recente da coleta do Brasil (`cache-siconfi-brasil-*`, se houver), roda a coleta com `--somente-se-mudou` e, se o lote for aprovado, cria a Release `fonte-siconfi-AAAA-MM-DD-HHMM` com o pacote parcial (`publicado.tar.gz`), `qualidade-siconfi.json` e `siconfi-bruto.tar.gz` (as respostas da API, com o SHA-256 de cada uma em `indice.json`). Falha abre ou comenta a issue "Coleta do SICONFI falhou". `workflow_dispatch` com `forcar` coleta mesmo sem entrega nova.

Uma retificação isolada da DCA de um município de fora da RI pode alterar o denominador estadual do ICMS sem aparecer no extrato de entregas dos 12 municípios. A proposta é registrar a data da última coleta estadual completa e aprovada e reutilizar a execução mensal existente para renovar os dados quando essa data ultrapassar um prazo a definir pelo mantenedor. A data só avançaria após a aprovação de uma varredura completa. A [documentação do Tesouro](https://apidatalake.tesouro.gov.br/docs/siconfi/) informa o limite de uma consulta por segundo.

`.github/workflows/coletar-siconfi-brasil.yml` roda todo dia: baixa o estado do ciclo do mês da Release `cache-siconfi-brasil-AAAA-MM-v3` (ou começa um ciclo novo), avança até 4 h e regrava `estado.tar.gz` e `progresso.json` na mesma Release. Um ciclo completo do mês não é refeito. São de 7 a 9 execuções por ciclo (estimativa de 28/12/2026); um ciclo que não completa no mês é abandonado, e o do mês seguinte começa do zero. Quando completa, dispara `coletar-siconfi.yml`, que publica as médias `_br`, e `coletar-financas-brasil.yml`. Falha abre ou comenta a issue "Coleta do SICONFI (Brasil) falhou".

`.github/workflows/coletar-financas-brasil.yml` publica as linhas do Brasil na Release `fonte-financas-brasil-*`. Roda quando o ciclo completa e no dia 16, caso a chamada falhe; sem ciclo completo com os dados desde 2013, termina sem erro e sem publicar. Falha abre ou comenta a issue "Coleta das finanças do Brasil falhou".

Depois da coleta aprovada, `coletar-siconfi.yml` chama `publicar-pacote.yml` (`workflow_call`), o único que monta o pacote servido pela API: junta o último pacote parcial de cada fonte (`python -m observatorio.coleta montar --parcial PASTA ...`) e cria a Release `pacote-AAAA-MM-DD-HHMM`. Cada fonte parte só do parcial dela, então uma não apaga a outra, e a montagem só roda com um parcial aprovado. Se a montagem reprova, o pacote anterior continua valendo (RN-VPU-03) e abre a issue "Montagem do pacote falhou". Também pode ser disparado à mão.

## O que o relatório diz

| Campo | O que é |
| --- | --- |
| `conferencia` | Por estágio: município-anos com DCA, conferidos, sem referência e divergentes |
| `modo_da_conferencia` | Informativa desde 26/12/2026 |
| `conferidos` | `município:ano:estágio` que coincidem com a referência |
| `nao_conferidos` | Os outros, também publicados: a marca (`divergente` ou `sem referência`), o motivo e até 20 linhas divergentes (`categoria: valor na DCA, valor na referência`) |
| `ausencias_municipais` | `município:ano` sem DCA na API (ausente, nunca zero) |
| `entregas` e `entregas_alteradas` | O extrato usado e o que mudou desde o pacote anterior (RN-TMP-04) |
| `linhas_intraorcamentarias_fora` | Linhas "Despesas Intraorçamentárias" da DCA, que não entram no indicador |
| `cfem` | CFEM declarada: `situacoes` (contagem), `conferidos` (conferem com a DCA), `nao_conferidos` (`divergente` ou `sem referência`, com as diferenças; continuam publicados), `so_receita` e `fora_da_publicacao` (despesa com fonte CFEM e percentuais não publicados, por situação) e `identificacao` (situação, fontes, receita da MSC e da DCA, contas da DCA, cobertura e mês de cada município e ano). Nas divergências de estágio, o motivo traz as funções com a maior diferença (DCA menos MSC); função 01 em primeiro lugar sugere a Câmara fora da MSC agregada. `dicionario_cfem` traz as naturezas reconhecidas por ano e as descrições recusadas; `alertas_natureza`, as contas em que o código e a descrição discordam; `alertas_fonte_tipica`, quem recebe na fonte típica da CFEM do ano receita de outra natureza. `comparacao` traz, por grupo e ano, quantos e quais municípios entraram na média e o aviso e, em `fora_das_medias`, quantos ficaram fora e por quê |
| `receitas` | Receita corrente, ICMS, investimento, impostos próprios, IPTU, ISSQN, FPM, SUS, FUNDEB e a CFEM da DCA até 2018: `conferencia` (por indicador, quantos conferidos, divergentes e sem referência, e quantos pela referência de cada origem), `divergentes` (DCA, referência, origem e diferença), `sem_referencia` e `ausentes` (indicador que a DCA não deu, com o motivo); `percentual_investimento`: municípios publicados, `ri_incompleta` (anos sem os 12), `medias_do_brasil` e, por grupo e ano, quantos entraram e quem ficou sem a DCA I-D; `divisao_icms`: linhas publicadas e, por ano, quem da RI e do Pará ficou sem a cota-parte |
| `filtros` | Inclui `mes_corrente`, `distribuicao_anm`, `cache_brasil` (com o SHA-256 do que foi usado) e `receitas` |
