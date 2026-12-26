# Finanças do SICONFI: despesa por função informativa e impostos próprios (26/12/2026)

Duas decisões do mantenedor de 26/12/2026 levadas ao produto:
- a conferência da despesa por função passa de trava a informativa (RN-FNT-04, RN-VPU-07);
- entram os impostos próprios, o IPTU, o ISSQN, a cota-parte do FPM e as proporções da receita corrente e do PIB (RN-IND-14).

Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md). Os números deste registro vêm da coleta feita no GitHub Actions em 26/12/2026 (execução 51982665513), salvo onde dito.

## Despesa por função: cobertura

Os 12 municípios têm 156 município-anos de 2013 a 2025, e 144 têm DCA. Faltam Palestina do Pará (2013 e 2016), São João do Araguaia (2013 a 2016), Eldorado do Carajás (2014 a 2016), São Geraldo do Araguaia (2015 e 2016) e Bom Jesus do Tocantins (2025).

| Estágio | Município-anos antes | Agora | Linhas antes | Linhas agora |
| --- | --- | --- | --- | --- |
| Empenhada | 44 | 144 | 2.405 | 7.547 |
| Liquidada | 45 | 144 | 2.484 | 7.523 |
| Paga | 57 | 144 | 3.094 | 7.504 |

"Antes" é o pacote parcial `fonte-siconfi-2026-12-10-0314`. Nenhum valor que já estava publicado na despesa por função mudou ou sumiu.

Marca por estágio e ano:

| Estágio, marca | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| empenhada, conferido | 0 | 0 | 0 | 0 | 1 | 5 | 3 | 8 | 5 | 7 | 8 | 6 | 6 | 49 |
| empenhada, divergente | 0 | 0 | 1 | 1 | 3 | 6 | 9 | 4 | 7 | 5 | 4 | 6 | 4 | 50 |
| empenhada, sem referência | 10 | 10 | 8 | 7 | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 45 |
| liquidada, conferido | 0 | 0 | 0 | 0 | 1 | 5 | 4 | 7 | 5 | 7 | 8 | 7 | 6 | 50 |
| liquidada, divergente | 0 | 0 | 1 | 1 | 3 | 6 | 8 | 5 | 7 | 5 | 4 | 5 | 4 | 49 |
| liquidada, sem referência | 10 | 10 | 8 | 7 | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 45 |
| paga, conferido | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 7 | 9 | 9 | 8 | 10 | 9 | 57 |
| paga, divergente | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 3 | 3 | 2 | 4 | 2 | 2 | 21 |
| paga, sem referência | 10 | 10 | 9 | 8 | 12 | 12 | 2 | 2 | 0 | 1 | 0 | 0 | 0 | 66 |

Marca por município (`c` conferido, `d` divergente, `s` sem referência, `·` sem DCA):

**empenhada**

| Município | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bom Jesus do Tocantins | s | s | s | s | d | d | d | c | c | c | c | d | · |
| Brejo Grande do Araguaia | s | s | s | s | s | d | d | c | d | d | d | d | d |
| Canaã dos Carajás | s | s | s | s | s | c | d | d | c | c | c | c | c |
| Curionópolis | s | s | s | s | s | c | d | c | d | c | c | c | s |
| Eldorado do Carajás | s | · | · | · | c | d | d | c | d | c | d | d | c |
| Marabá | s | s | d | d | d | d | d | c | d | d | c | c | c |
| Palestina do Pará | · | s | s | · | s | d | d | d | d | d | d | d | d |
| Parauapebas | s | s | s | s | s | c | d | d | c | c | c | c | c |
| Piçarra | s | s | s | s | d | c | c | c | c | c | c | c | d |
| São Domingos do Araguaia | s | s | s | s | s | c | c | c | c | c | c | c | c |
| São Geraldo do Araguaia | s | s | · | · | s | d | d | d | d | d | d | d | c |
| São João do Araguaia | · | · | · | · | s | s | c | c | d | d | c | d | d |

**liquidada**

| Município | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bom Jesus do Tocantins | s | s | s | s | d | d | d | c | c | c | c | d | · |
| Brejo Grande do Araguaia | s | s | s | s | s | d | d | d | d | d | d | d | d |
| Canaã dos Carajás | s | s | s | s | s | c | d | d | c | c | c | c | c |
| Curionópolis | s | s | s | s | s | c | d | c | d | c | c | c | s |
| Eldorado do Carajás | s | · | · | · | c | d | d | c | d | c | d | c | c |
| Marabá | s | s | d | d | d | d | d | c | d | d | c | c | c |
| Palestina do Pará | · | s | s | · | s | d | d | d | d | d | d | d | d |
| Parauapebas | s | s | s | s | s | c | c | d | c | c | c | c | c |
| Piçarra | s | s | s | s | d | c | c | c | c | c | c | c | d |
| São Domingos do Araguaia | s | s | s | s | s | c | c | c | c | c | c | c | c |
| São Geraldo do Araguaia | s | s | · | · | s | d | d | d | d | d | d | d | c |
| São João do Araguaia | · | · | · | · | s | s | c | c | d | d | c | d | d |

**paga**

| Município | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bom Jesus do Tocantins | s | s | s | s | s | s | d | c | c | c | d | c | · |
| Brejo Grande do Araguaia | s | s | s | s | s | s | c | c | c | c | c | c | c |
| Canaã dos Carajás | s | s | s | s | s | s | c | d | c | c | c | d | c |
| Curionópolis | s | s | s | s | s | s | d | c | c | c | c | c | c |
| Eldorado do Carajás | s | · | · | · | s | s | c | c | c | c | c | c | c |
| Marabá | s | s | s | s | s | s | d | d | d | c | d | c | c |
| Palestina do Pará | · | s | s | · | s | s | s | s | d | d | d | c | d |
| Parauapebas | s | s | s | s | s | s | c | c | c | c | c | c | c |
| Piçarra | s | s | s | s | s | s | c | c | c | s | c | c | c |
| São Domingos do Araguaia | s | s | s | s | s | s | d | s | c | c | c | c | c |
| São Geraldo do Araguaia | s | s | · | · | s | s | d | d | d | d | d | d | c |
| São João do Araguaia | · | · | · | · | s | s | s | c | c | c | c | c | d |

"Sem referência" é a falta do RREO Anexo 2 do 6º bimestre (45 município-anos na empenhada e na liquidada) ou da MSC de dezembro (66 na paga, 61 deles antes de 2019).

## Causas das divergências

**Casamento nosso, corrigido.** A tolerância continua em zero centavos.
- O Tesouro renomeou subfunções, e a DCA e o RREO do mesmo ano às vezes usam nomes de épocas diferentes: "Assistência ao Idoso" e "Assistência à Pessoa Idosa"; "ao Portador de Deficiência" e "à Pessoa com Deficiência". Atingia Parauapebas (2024 e 2025), Canaã dos Carajás, Marabá e Eldorado do Carajás (2025), todos com o total igual.
- Em 2015 e 2016, a DCA de Marabá dá o código `FF.999` às "Demais Subfunções". O casamento foi corrigido, mas os dois anos continuam divergentes por outras linhas.

Com isso os conferidos foram de 44 para 49 na empenhada e de 45 para 50 na liquidada. A paga ficou em 57.

**Diferença entre as declarações do município.** São 120 divergências nos três estágios:

| Onde está a diferença | Empenhada | Liquidada | Paga |
| --- | --- | --- | --- |
| Só na função 01, Legislativa | 10 | 12 | 7 |
| Em uma outra função | 8 | 10 | 4 |
| Em várias funções | 18 | 13 | 5 |
| Total igual, funções diferentes | 0 | 0 | 1 |
| Total e funções iguais, só a abertura em subfunções | 14 | 14 | 4 |

Amostra:

| Município e ano | Diferença (DCA menos referência) |
| --- | --- |
| Canaã dos Carajás 2019 | R$ 443.611,14 na função 12, Educação (empenhada e liquidada) |
| Canaã dos Carajás 2020 | Na função 04: R$ 40.848,37 na empenhada e R$ 45.718,37 na liquidada. Na paga, R$ 2.774,14, em 04 e 17 |
| Canaã dos Carajás 2024 | R$ 310.156,80 na função 12 (paga) |
| Parauapebas 2019 | R$ 82.630,00 nas funções 04 e 15 (empenhada) |
| Parauapebas 2020 | R$ 6.939,62 na empenhada e R$ 134.594,90 a menos na liquidada |
| Marabá 2016 | R$ 20.860.566,97: a função 01 não está no RREO |
| Marabá 2021 | R$ 30.174.097,73 na empenhada: a função 01 não está no RREO nem na MSC |
| Marabá 2022 | R$ 40.239.347,24 na empenhada, mesma causa |

**Sem explicação:**
- Por que a Legislativa falta ou é menor em parte dos anos de Marabá, São Geraldo, Brejo Grande e Eldorado. A hipótese é a Câmara fora do relatório da prefeitura; não foi confirmada.
- As diferenças de valor em outras funções, como as de Canaã e de Parauapebas. A DCA é entregue depois do RREO e pode trazer ajustes; também é hipótese.
- Por que o RREO de Palestina do Pará junta em "Demais Subfunções", todos os anos, o que a DCA separa.

## Impostos próprios, IPTU, ISSQN e FPM

| Indicador | Linhas | Município-anos | Conferido | Divergente | Sem referência |
| --- | --- | --- | --- | --- | --- |
| `impostos_proprios` | 157 | 144 de 156 | 98 | 10 | 36 |
| `iptu` | 138 | 138 de 156 | 100 | 4 | 34 |
| `issqn` | 144 | 144 de 156 | 95 | 13 | 36 |
| `cota_parte_fpm` | 144 | 144 de 156 | 100 | 8 | 36 |
| `percentual_impostos_na_receita_corrente` | 170 | 144 de 156 | 84 | 24 | 36 |
| `percentual_impostos_no_pib` | 132 | 121 de 132 | (repete a dos impostos) | | |

O PIB municipal vai até 2023, e por isso o último tem 132 município-anos possíveis. As outras linhas são da RI e, em `impostos_proprios` e na proporção da receita, também do Pará.

O IPTU falta em 6 município-anos com DCA porque a linha não foi declarada: Eldorado do Carajás (2013, 2021 e 2022), São João do Araguaia (2018 e 2020) e São Geraldo do Araguaia (2021).

**Valores de 2023, iguais aos da consulta direta à DCA:**

| | Canaã dos Carajás | Parauapebas |
| --- | --- | --- |
| Impostos próprios | R$ 231.090.934,09 | R$ 399.008.982,49 |
| IPTU | R$ 5.405.262,90 | R$ 7.347.748,89 |
| ISSQN | R$ 187.253.197,82 | R$ 252.034.917,68 |
| FPM | R$ 45.185.394,51 | R$ 141.904.713,07 |
| Proporção da receita corrente | 11,74% | 14,28% |
| Proporção do PIB | 1,39% | 1,51% |

**RI e Pará, em % (razão das somas):**

| Ano | RI, receita | RI, PIB | Pará, receita | Municípios do Pará com DCA |
| --- | --- | --- | --- | --- |
| 2013 | 15,97 | 1,18 | 11,05 | 127 |
| 2014 | 17,16 | 1,54 | 11,04 | 120 |
| 2015 | 18,77 | 1,88 | 10,68 | 114 |
| 2016 | 17,33 | 1,65 | 10,25 | 114 |
| 2017 | 13,28 | 0,98 | 9,66 | 139 |
| 2018 | 12,07 | 1,03 | 10,13 | 141 |
| 2019 | 10,36 | 0,83 | 10,12 | 143 |
| 2020 | 10,64 | 0,67 | 9,49 | 143 |
| 2021 | 10,61 | 0,66 | 10,23 | 144 |
| 2022 | 12,81 | 1,46 | 10,95 | 144 |
| 2023 | 12,95 | 1,64 | 11,73 | 144 |
| 2024 | 14,56 | | 12,05 | 141 |
| 2025 | 15,34 | | 11,21 | 134 |

A RI tem 10 municípios em 2013 e 2014, 9 em 2015, 8 em 2016 e 11 em 2025. Os anos com municípios faltando não são estritamente comparáveis.

**Divergências que chamam atenção:**
- **Curionópolis, 2023 e 2024:** a DCA traz ISSQN de R$ 1.376.594,93 e R$ 989.833,50; o RREO, R$ 30.230.611,19 e R$ 29.738.155,42. A proporção publicada desses anos usa a DCA e sai baixa (0,91% da receita em 2023), marcada `divergente`. Não foi verificado qual está certo.
- **IPTU, ISSQN e FPM:** em alguns anos o "total dos últimos 12 meses" do RREO Anexo 3 cobre só parte do ano (Canaã dos Carajás 2020, cerca de metade), o que sugere meses em branco na referência.

**Protótipo `obcefem`:** mostra 2,8% do PIB em Parauapebas, 1,5% em Canaã, 3,5% do PIB e 13% da receita na RI, e 8,7% do PIB e 49% da receita no Pará. A receita da RI coincide; os outros não, e não foram ajustados. Ver a nota de evidência da RN-IND-14.

## Execuções

- **Workflow, primeira execução** ([51982665513](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/51982665513), branch `teste/financas-municipais`): sucesso em 1 h 46 min, com o recorte inteiro, inclusive os demais municípios do Pará e as médias do Brasil. Partiu de `fonte-siconfi-2026-12-10-0314` e publicou `teste-fonte-siconfi-2026-12-26-1913` e `teste-pacote-2026-12-26-1914` (57 indicadores). Nenhum indicador nem linha do parcial anterior se perdeu; na amostra conferida, os valores que mudaram são de 2026, com entregas novas, e uma média de 2025.
- **Workflow, segunda execução** ([51995630708](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/51995630708), commit vazio): `sem_mudanca`, nenhuma Release, `publicar` pulado.
- **Local:** as respostas guardadas em 10/12/2026 foram reprocessadas com o código novo, com as mesmas contagens nos 12 municípios. O pacote do workflow foi servido pela API na porta 8103: as rotas, o CSV e os valores de 2023 conferem.

## Limites e o que não foi verificado

- **Tamanho das respostas:** com a despesa completa, as dimensões social, ambiental e institucional sem filtro passaram a 22.574 linhas; o limite é 25.000 (RN-ENT-03). Mais indicadores nelas podem fazer a rota sem filtro responder 422, como já faz a econômica.
- A proporção do PIB do Pará não saiu: o pacote ainda não tem o PIB do Estado. O cálculo foi testado só com dado de exemplo.
- A fonte dos números do protótipo não foi localizada.
