# SUS e FUNDEB na composição da receita corrente (28/12/2026)

O mantenedor decidiu em 28/12/2026 que SUS e FUNDEB saem de `demais` como dois itens somados: SUS, União mais Estado; FUNDEB, fundo mais complementação da União. Cada valor informa as contas usadas (RN-IND-14). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md).

**Entrada:** 6.144 respostas da API do SICONFI coletadas em 26/12/2026 (Release de teste daquela data, já apagada), reprocessadas localmente com o código novo. Nenhuma consulta nova: todas as respostas pedidas pelo código já estavam guardadas. O levantamento das contas usou também a Release `fonte-siconfi-2026-12-10-0314`.

## Cobertura e conferência

Há 144 município-anos com DCA, dos 156 possíveis de 2013 a 2025.

| Indicador | Linhas | Conferido | Divergente | Sem referência | Com aviso de parte que falta ou em outra conta |
| --- | --- | --- | --- | --- | --- |
| `transferencias_sus` | 143 | 73 | 3 | 67 | 40 |
| `transferencias_fundeb` | 144 | 95 | 11 | 38 | 8 |

`percentual_na_receita_corrente` passa de 917 para 1.218 linhas: 150 do SUS e 152 do FUNDEB, com a RI, e uma a menos de `demais`.

Marca por município (`c` conferido, `d` divergente, `s` sem referência, `–` ausente com DCA, `·` sem DCA):

**transferencias_sus**

| Município | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bom Jesus do Tocantins | s | s | s | s | s | s | – | c | c | c | c | c | · |
| Brejo Grande do Araguaia | s | s | s | s | s | s | c | c | c | c | c | c | c |
| Canaã dos Carajás | s | s | s | s | s | s | c | c | c | c | c | c | c |
| Curionópolis | s | s | s | s | s | s | c | c | c | c | c | c | c |
| Eldorado do Carajás | s | · | · | · | s | s | c | c | c | c | c | c | c |
| Marabá | s | s | s | s | s | s | c | c | d | c | c | c | c |
| Palestina do Pará | · | s | s | · | s | s | s | s | c | c | c | c | c |
| Parauapebas | s | s | s | s | s | s | c | c | c | c | c | c | c |
| Piçarra | s | s | s | s | s | s | c | c | c | s | c | c | c |
| São Domingos do Araguaia | s | s | s | s | s | s | s | s | c | c | c | c | c |
| São Geraldo do Araguaia | s | s | · | · | s | s | c | c | d | c | c | d | c |
| São João do Araguaia | · | · | · | · | s | s | s | c | c | c | c | c | c |

**transferencias_fundeb**

| Município | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bom Jesus do Tocantins | s | s | s | s | c | c | c | d | c | c | c | c | · |
| Brejo Grande do Araguaia | s | s | s | s | s | c | c | c | c | c | c | c | c |
| Canaã dos Carajás | s | s | s | s | s | c | c | d | c | c | c | c | c |
| Curionópolis | s | s | c | c | c | c | c | c | c | c | c | c | c |
| Eldorado do Carajás | s | · | · | · | c | c | c | d | c | c | d | c | c |
| Marabá | s | s | c | c | c | c | c | c | d | c | c | c | c |
| Palestina do Pará | · | s | s | · | s | c | c | c | c | c | c | c | c |
| Parauapebas | s | s | d | d | c | c | c | c | c | c | c | c | c |
| Piçarra | s | s | c | c | c | c | c | c | c | c | c | c | c |
| São Domingos do Araguaia | s | s | s | s | s | c | s | s | c | c | d | c | c |
| São Geraldo do Araguaia | s | s | · | · | s | c | d | d | c | c | c | c | d |
| São João do Araguaia | · | · | · | · | s | s | c | c | c | c | c | c | c |

O SUS não tem referência até 2018: a MSC começa em 2019, os Anexos 1 e 3 do RREO não têm linha dele, e a API não devolveu nada para os Anexos 8 e 12 em 20 consultas (Marabá e Canaã dos Carajás, 2015, 2018, 2020, 2022 e 2024).

## Conferências do valor

- **Parauapebas, 2024:** SUS de R$ 74.730.081,52 (72,3 da União e 2,5 do Estado, em milhões) e FUNDEB de R$ 327.531.313,95 (215,2 do fundo e 112,4 da complementação).
- **Cabe na receita:** nos 144 município-anos, a soma de CFEM declarada, ICMS, FPM, impostos, SUS e FUNDEB não passa da receita corrente bruta. O menor resto é de 3,80%, em Canaã dos Carajás em 2019. Nenhum `demais` é negativo.
- **Soma das parcelas:** entre 99,98 e 100,01 nas 81 linhas de município ou RI e ano com todas as partes.
- **Parcial antigo:** com um parcial do SICONFI sem os dois itens, o pacote tem os mesmos valores de antes. Só muda o nome de `demais`, que passa a "Demais receitas correntes, com SUS e FUNDEB".

Participação na receita corrente da RI, em % (só anos com os 12 municípios):

| Ano | SUS | FUNDEB | Demais |
| --- | --- | --- | --- |
| 2017 | 5,10 | 20,09 |  |
| 2018 | 5,09 | 17,98 |  |
| 2019 |  | 15,20 |  |
| 2020 | 4,29 | 11,98 |  |
| 2021 | 2,84 | 11,13 | 8,00 |
| 2022 | 3,15 | 13,57 |  |
| 2023 | 3,18 | 13,22 | 12,87 |
| 2024 | 3,84 | 14,59 | 11,55 |

## O que o dado real mostrou

- **Marabá, 2019 a 2021:** a complementação do FUNDEB está em "Outras Transferências Multigovernamentais". A evidência está nas notas da RN-IND-14. O valor a inclui, com aviso.
- **2018:** a conta 1.7.1.8.04.0.0, que de 2019 em diante é do SUS, era da assistência social, e não entra. A complementação do FUNDEB já vem na conta do fundo.
- **Bom Jesus do Tocantins, 2019 a 2021:** quase todo o SUS foi lançado como transferência de capital (R$ 6,0, R$ 7,2 e R$ 9,1 milhões). O item fica ausente em 2019, e com isso o `demais` do município nesse ano deixou de sair.
- **FUNDEB sem conta da complementação e sem lançamento em outra conta:** cinco casos de 2019 a 2021 (Canaã dos Carajás em 2019, Palestina do Pará em 2020 e 2021 e São Domingos do Araguaia em 2019 e 2020). Nos três que têm RREO, a conta do fundo sozinha coincide com ele, o que indica que a complementação já está nela.

## Divergências

- **FUNDEB:** em sete das onze, o "total dos últimos 12 meses" do RREO tem só de 2 a 6 meses preenchidos (Bom Jesus do Tocantins 2020, Canaã dos Carajás 2020, Eldorado do Carajás 2020, São Domingos do Araguaia 2023 e São Geraldo do Araguaia 2019, 2020 e 2025). Em Marabá em 2021, o RREO traz só a conta do fundo. Nas outras três (Parauapebas 2015 e 2016 e Eldorado do Carajás 2023), a diferença é de 1,7% a 3,3%, com os 12 meses no RREO, e a causa não foi achada.
- **SUS:** em Marabá em 2021, a MSC tem R$ 3.116.000,00 no bloco de investimentos do SUS que a DCA não tem. Em São Geraldo do Araguaia, em 2021 e 2024, a DCA e a MSC diferem nas contas-filhas do bloco de manutenção. As duas são declarações do município, e não se verificou qual está certa.

## Workflow

Branch temporária `teste/sus-fundeb`, com Releases e issues de prefixo `teste-`:

- **Primeira execução** ([52375889422](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52375889422)): sucesso em 1 h 46 min, com 6.142 respostas da API, o mesmo número da coleta de 26/12/2026. Partiu de `fonte-siconfi-2026-12-10-0314` e publicou `teste-fonte-siconfi-2026-12-28-2154` (47 indicadores) e `teste-pacote-2026-12-28-2155` (96). Os 45 indicadores que o parcial de teste de 26/12/2026 tinha saíram com os mesmos valores, marcas e avisos; os dois novos têm as contagens da tabela acima.
- **Segunda execução** ([52394002918](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52394002918), commit vazio): `sem_mudanca`, nenhuma Release, `publicar` pulado.
- **Limpeza:** as duas Releases `teste-*` e a branch foram apagadas; a Latest (`anm-2026-12-27-1509`) e as issues abertas continuaram as mesmas.

## Limites

- A falta da conta do Estado no SUS (40 casos) não prova que não houve repasse.
- Em 2014, Parauapebas tem R$ 4,1 milhões em outras transferências multigovernamentais além da complementação declarada. Podem ser do FUNDEB, mas não há referência, e ficam em `demais`.
- Os valores não foram comparados com publicação do FNDE, do Tesouro ou do Fundo Nacional de Saúde.
- A CFEM declarada continua a começar em 2019, e por isso `demais` também.
