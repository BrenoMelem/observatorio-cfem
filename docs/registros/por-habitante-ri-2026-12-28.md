# Investimento e despesa por habitante da RI: conferência de 28/12/2026

Este registro guarda como foram conferidos os quatro indicadores `*_por_habitante_ri`: soma dos 12 municípios da RI Carajás dividida pela soma da população deles, com a população do IBGE (RN-MOD-18, RN-IND-12).

**Pacote usado:** montado localmente com os parciais de teste da CFEM, da CFEM recebida, das autuações, do SICONFI, do Pink Sheet, do PIB e da população, os mesmos do [registro das contas prontas](contas-prontas-2026-12-26.md). Não é o pacote publicado. São 98 indicadores; os 94 anteriores não mudaram.

> As seções até "Município sem linha na função" descrevem a primeira versão, em que a função sem linha contava como falta. A decisão do mesmo dia mudou isso: veja "Decisão do mantenedor nesta data".

## Linhas e cobertura

Os anos possíveis são 13, de 2013 a 2025. Uma linha existe quando ao menos um município tem valor no ano; só tem valor a que reúne os 12 (RN-TER-02).

| Indicador | Linhas | Com valor | Funções com valor | Anos com valor no total |
| --- | --- | --- | --- | --- |
| `investimento_pago_por_habitante_ri` | 13 | 8 | não tem categoria | 2017 a 2024 |
| `despesa_funcao_empenhada_por_habitante_ri` | 1.552 | 111 | 55 de 321 | 2017 a 2024 |
| `despesa_funcao_liquidada_por_habitante_ri` | 1.548 | 110 | 55 de 321 | 2017 a 2024 |
| `despesa_funcao_paga_por_habitante_ri` | 1.548 | 109 | 55 de 321 | 2017 a 2024 |

De 2013 a 2016 faltam de dois a quatro municípios na DCA; em 2025, falta Bom Jesus do Tocantins.

Nas funções usadas pelos gráficos do portal, na despesa liquidada:

| Função | Anos com valor |
| --- | --- |
| 04 Administração, 08 Assistência Social, 10 Saúde, 12 Educação, 18 Gestão Ambiental, 20 Agricultura | 2017 a 2024 |
| 15 Urbanismo | 2018, 2019 e 2021 a 2024 |
| 06 Segurança Pública, 17 Saneamento | nenhum |

## Valores

Em R$ por habitante, correntes:

| Ano | Investimento pago | Urbanismo, liquidada | Agricultura, liquidada |
| --- | --- | --- | --- |
| 2017 | 187,05 | ausente | 35,06 |
| 2018 | 418,55 | 411,79 | 34,89 |
| 2019 | 760,88 | 519,72 | 46,59 |
| 2020 | 1.273,05 | ausente | 57,89 |
| 2021 | 1.073,93 | 702,50 | 68,56 |
| 2022 | 1.603,32 | 1.043,14 | 101,54 |
| 2023 | 1.480,25 | 1.082,20 | 106,78 |
| 2024 | 1.749,77 | 1.355,24 | 126,62 |

**Conferência:** as 4.661 linhas foram refeitas por um script à parte, que lê os parquets de origem e não usa o código do produto. Nenhuma diferença, nem nos valores nem nos anos ausentes.

## Município sem linha na função

A DCA não traz linha para a função em que o município não lançou despesa. Nos 144 município-anos da despesa paga, a soma das funções fecha com o total, sem diferença, o que sugere que a falta de linha é despesa nula. Nenhuma regra autoriza ler assim, e a RN-MOD-10 diz que falta de linha não é zero. Por isso o ano fica ausente.

Medida do efeito, na despesa liquidada: contando a falta de linha como zero nos anos em que os 12 têm a DCA, as funções com valor iriam de 55 para 202 de 321, e todas as categorias, de 110 para 995 de 1.548. Segurança pública e saneamento passariam a ter 2017 a 2024.

## Decisão do mantenedor nesta data

O mantenedor aprovou contar como zero, só no valor da RI, a função sem linha de um município que tem a DCA do ano e cuja soma das funções fecha com o total declarado (RN-MOD-10, exceção de 28/12/2026). Subfunção sem linha e município sem DCA continuam como falta.

A condição foi conferida nos três estágios: a soma das funções fecha ao centavo nos 144 município-anos com DCA, de 2013 a 2025. O total vem da linha "Despesas (Exceto Intraorçamentárias)" da própria DCA.

| Indicador | Linhas | Com valor | Funções com valor |
| --- | --- | --- | --- |
| `despesa_funcao_empenhada_por_habitante_ri` | 1.552 | 258 | 202 de 321 |
| `despesa_funcao_liquidada_por_habitante_ri` | 1.548 | 257 | 202 de 321 |
| `despesa_funcao_paga_por_habitante_ri` | 1.548 | 256 | 202 de 321 |

Na despesa liquidada, em R$ por habitante, correntes:

| Ano | Segurança pública | Urbanismo | Saneamento |
| --- | --- | --- | --- |
| 2017 | 48,35 | 255,20 | 78,63 |
| 2018 | 58,45 | 411,79 | 83,66 |
| 2019 | 72,44 | 519,72 | 121,25 |
| 2020 | 81,31 | 781,40 | 312,39 |
| 2021 | 136,72 | 702,50 | 338,68 |
| 2022 | 238,76 | 1.043,14 | 517,36 |
| 2023 | 189,87 | 1.082,20 | 525,75 |
| 2024 | 182,62 | 1.355,24 | 643,09 |

Em saneamento, 2024, contaram como zero Curionópolis, Eldorado do Carajás e São Geraldo do Araguaia. As linhas dos três estágios foram refeitas por um script que não usa o código do produto, sem diferença. O investimento não muda.

## Workflow

`publicar-pacote.yml` rodou uma vez, com sucesso, numa branch temporária e com Releases `teste-*` ([execução](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52372023987)). Os parciais da CFEM, do Pink Sheet e do PIB eram os de produção; os do SICONFI e da população, os de teste. O pacote baixado tinha os quatro indicadores, com os arquivos idênticos aos da montagem local. A montagem não tem o caso "sem mudança", e por isso não houve segunda execução. As Releases e a branch de teste foram apagadas. Essa execução é anterior à decisão sobre a função sem linha; depois dela, só a montagem local foi refeita.

## Não verificado

- Nenhum valor foi comparado com um número oficial por habitante da RI: não conhecemos um publicado.
- `conferencia` herda a pior marca entre os 12 municípios, e quase toda linha sai `divergente` ou `sem referência`.
- O front-end não foi alterado.
