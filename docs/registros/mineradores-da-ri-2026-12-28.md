# Despesa por habitante dos mineradores e dos não mineradores da RI: conferência de 28/12/2026

Este registro guarda como foram conferidos os três indicadores `despesa_funcao_<etapa>_por_habitante_grupos_ri` (RN-MOD-18) e a comparação com os números da página do `obcefem`.

**Grupos:** `mineradores_ri` são Parauapebas, Canaã dos Carajás, Marabá e Curionópolis; `nao_mineradores_ri`, os outros 8 municípios da RI. O valor é a soma da despesa do grupo dividida pela soma da população do IBGE.

**Pacote usado:** montado localmente com os parciais de produção e os do teste de 28/12/2026 (CFEM, SICONFI e maiores mineradores). Não é o pacote publicado. São 116 indicadores; os arquivos dos 113 anteriores são idênticos aos do pacote de referência.

## Linhas e cobertura

Uma linha existe quando ao menos um município do grupo tem valor na categoria e no ano; só tem valor a que reúne o grupo inteiro (RN-TER-02).

| Etapa | Linhas | Mineradores: com valor | Não mineradores: com valor |
| --- | --- | --- | --- |
| Empenhada | 2.568 | 499 de 1.425 | 245 de 1.143 |
| Liquidada | 2.562 | 497 de 1.421 | 245 de 1.141 |
| Paga | 2.560 | 497 de 1.420 | 244 de 1.140 |

Anos com valor no total da despesa, iguais nas três etapas: 2013 a 2025 nos mineradores; 2017 a 2024 nos não mineradores. Sem DCA entre os 8:

| Ano | Municípios sem declaração |
| --- | --- |
| 2013 | Palestina do Pará, São João do Araguaia |
| 2014 | Eldorado do Carajás, São João do Araguaia |
| 2015 | Eldorado do Carajás, São Geraldo do Araguaia, São João do Araguaia |
| 2016 | Eldorado do Carajás, Palestina do Pará, São Geraldo do Araguaia, São João do Araguaia |
| 2025 | Bom Jesus do Tocantins |

### Função sem linha (RN-MOD-10)

A exceção de 28/12/2026 foi decidida para a RI; nos dois grupos, é escolha da implementação. "Funções" conta cada função de governo em cada ano, e os números são iguais nas três etapas:

| Grupo | Funções | Com valor, sem a exceção | Com valor, com a exceção |
| --- | --- | --- | --- |
| Mineradores | 306 | 129 | 306 |
| Não mineradores | 268 | 55 | 168 |

- **Agricultura, educação e saúde:** a exceção não muda nada, porque todos os municípios com DCA têm linha.
- **Segurança pública:** sem a exceção, nenhum ano teria valor em nenhum dos dois grupos.
- **Subfunções:** a exceção não vale para elas. Na liquidada, 178 de 1.102 têm valor nos mineradores e 69 de 860 nos não mineradores.
- **Função sem linha em nenhum município do grupo:** a observação não existe, nem como zero. São 15 funções por ano nos mineradores e 53 nos não mineradores, entre elas segurança pública em 2016, 2017 e 2024.

## Valores

Despesa liquidada, em R$ por habitante, correntes. M é a linha dos mineradores; N, a dos não mineradores.

| Ano | Agricultura M | Agricultura N | Educação M | Educação N | Segurança M | Segurança N |
| --- | --- | --- | --- | --- | --- | --- |
| 2013 | 65,56 | ausente | 1.010,39 | ausente | 17,70 | ausente |
| 2014 | 66,13 | ausente | 1.167,74 | ausente | 62,43 | ausente |
| 2015 | 42,15 | ausente | 1.195,00 | ausente | 49,64 | ausente |
| 2016 | 40,92 | ausente | 1.127,95 | ausente | 44,87 | sem linha |
| 2017 | 35,79 | 32,31 | 1.159,17 | 1.023,18 | 61,11 | sem linha |
| 2018 | 37,11 | 26,61 | 1.214,35 | 1.050,72 | 74,14 | 0,00 |
| 2019 | 50,49 | 31,79 | 1.499,18 | 1.182,50 | 91,55 | 0,01 |
| 2020 | 64,22 | 33,47 | 1.486,42 | 1.096,59 | 102,40 | 0,06 |
| 2021 | 77,88 | 32,04 | 1.604,48 | 1.271,84 | 171,62 | 0,03 |
| 2022 | 110,07 | 60,69 | 1.922,93 | 1.989,19 | 288,59 | 0,03 |
| 2023 | 117,57 | 55,08 | 2.272,33 | 2.210,13 | 229,48 | 0,02 |
| 2024 | 140,80 | 54,49 | 2.327,66 | 2.486,21 | 218,54 | sem linha |
| 2025 | 67,92 | ausente | 2.465,59 | ausente | 123,77 | ausente |

Em segurança pública, só Palestina do Pará declarou despesa entre os 8 de 2020 a 2023, de R$ 2.640 a R$ 8.100 por ano. O valor de 2018 é menor que meio centavo, e o `aviso` diz isso.

**Conferência:** as 7.690 linhas foram refeitas por um script à parte, que lê os parquets de origem e não usa o código do produto. Nenhuma diferença, nem nos valores nem nos anos ausentes. A soma dos dois grupos, ponderada pela população, também recompõe os 771 valores da linha da RI, com diferença de até R$ 0,02 pelo arredondamento.

**API:** servida localmente com esse pacote, devolve as duas linhas pelas consultas do [guia do front-end](../guias/consumo-da-api-pelo-frontend.md), na rota, no CSV e em `resumos`. O filtro `municipio_id` não as esconde.

## Comparação com a página do `obcefem`

A página traz, com números da palestra do LAGEM e fonte "Siconfi", a "média dos mineradores" e a "média dos não mineradores" da RI, de 2013 a 2024, em agricultura, educação, saúde e segurança pública. Os números não são os da API, por três razões:

| | Página do `obcefem` | API |
| --- | --- | --- |
| Conta | média simples dos valores municipais, dos municípios que têm valor no ano | soma ÷ soma, só com o grupo inteiro |
| Preços | de abril de 2026, pelo IPCA | correntes |
| Mineradores | três: sem Canaã dos Carajás | quatro |

**Como se chegou a isso:** com a despesa liquidada e a população deste pacote e o número-índice do IPCA (SIDRA, tabela 1737, variável 2266, consulta de 28/12/2026), foram testados as três etapas, as duas contas, valores nominais e corrigidos, e vários meses de referência. Fechou a média simples da liquidada, corrigida do índice de dezembro do ano ao de abril de 2026. Na linha dos mineradores, foram testadas todas as combinações dos 12 municípios em agricultura e educação: só Parauapebas, Marabá e Curionópolis fecha. Saúde e segurança não entraram nessa busca e também fecharam.

| Gráfico | Maior diferença, mineradores (3) | Maior diferença, não mineradores (8) |
| --- | --- | --- |
| Agricultura | R$ 0,50 | R$ 0,50 |
| Educação | R$ 4,70 | R$ 4,90 |
| Saúde | R$ 3,60 | R$ 1,90 |
| Segurança pública | R$ 2,30 | R$ 0,50 |

As diferenças acima do arredondamento estão todas em 2022; a causa não foi investigada. A série de Canaã dos Carajás da página, em agricultura, educação e saúde, fecha em todos os anos com a mesma correção. Os anos nulos da página em segurança pública (2016, 2017 e 2024) são os mesmos sem linha na DCA.

Com os quatro mineradores, a média simples da página não fecha: em 2024, a agricultura seria R$ 199, e não R$ 64.

**O que a página diz:** a nota do gráfico lista os quatro mineradores, com Canaã, e os gráficos de educação e de saúde trazem "valores nominais". Nenhuma das duas coisas confere com os números. O LAGEM não confirmou o método: a conclusão vem da reprodução.

## Não verificado

- Nenhum valor foi comparado com um número oficial desses grupos: não conhecemos um publicado.
- `conferencia` herda a pior marca do grupo; na liquidada, das 742 linhas com valor, 551 saem `divergente` e 112 `sem referência`.
- O workflow de publicação não foi executado com esta mudança, que não altera coleta nem workflow; só a montagem local.
- O front-end não foi alterado.

## Critério dos mineradores (acréscimo de 28/12/2026)

Depois da conferência acima, o mantenedor decidiu o critério (RN-TER-09): minerador é cada um dos 10 municípios do Pará que mais geraram CFEM na soma de 2015 a 2024. Na RI, são os mesmos quatro, e nenhum valor mudou. Canaã dos Carajás continua no grupo.

| Município | CFEM gerada, 2015 a 2024 (R$) | Parte do Pará |
| --- | --- | --- |
| Parauapebas | 10.638.285.466,49 | 48,85% |
| Canaã dos Carajás | 7.597.688.206,93 | 34,89% |
| Marabá | 1.379.064.207,09 | 6,33% |
| Paragominas | 493.081.387,54 | 2,26% |
| Curionópolis | 357.974.405,38 | 1,64% |
| Oriximiná | 283.211.621,10 | 1,30% |
| Itaituba | 262.970.691,78 | 1,21% |
| Juruti | 235.330.347,48 | 1,08% |
| Terra Santa | 214.462.427,59 | 0,98% |
| Ipixuna do Pará | 112.199.626,45 | 0,52% |
| Água Azul do Norte (11º, fora) | 35.180.292,15 | 0,16% |

Arquivo da arrecadação da ANM, SHA-256 do CSV sem compressão `178bdebd404ef41cd6d3c04cacf6ed6bf8bee5c2eb6a12e7714d20c56f8a3892`; soma por `CodigoMunicipio` com `UF` = PA, feita por script fora do produto.

## Acréscimo de 30/12/2026: função sem linha em nenhum município do grupo

O mantenedor decidiu que esses anos saem com zero e aviso, ou ausentes com o motivo, em vez de não aparecer (RN-MOD-10). Na despesa liquidada, com o mesmo pacote deste registro, as linhas dos dois grupos passam de 2.562 a 2.630. Nenhuma das 2.562 mudou. As 68 novas:

| Grupo | Com zero | Ausentes |
| --- | --- | --- |
| Mineradores | 15 | 0 |
| Não mineradores | 34 | 19 |

Em segurança pública, os não mineradores têm R$ 0,00 em 2017 e 2024. Em 2016 saem ausentes, porque quatro dos oito municípios não têm valor publicado no ano.
