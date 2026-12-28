# CFEM arrecadada: média de vários anos, média por substância e posição no Pará e no Brasil, 28/12/2026

A coleta da CFEM passa a publicar seis indicadores a mais, e `comparar_media` passa a aceitar vários anos somados e uma substância por linha (RN-CFE-27, RN-CFE-28, RN-ENT-01). Como usar: [agregacoes-cfem.md](../guias/agregacoes-cfem.md#vezes-a-média) e [pipeline-cfem.md](../guias/pipeline-cfem.md). Nenhuma regra mudou.

## Entrada

Arquivos `arrecadacao.csv.gz` (2.320.691 linhas) e `autuacao.csv.gz` da Release `anm-2026-12-27-1509`. Junho é o último mês fechado de 2026.

## O que saiu

| Indicador | Linhas | Conferido | Sem referência |
| --- | --- | --- | --- |
| `cfem_arrecadada_media_periodo` | 3.312 | 3.128 | 184 |
| `cfem_cota_municipal_media_periodo` | 3.312 | 3.128 | 184 |
| `cfem_cota_municipal_regra_atual_media_periodo` | 3.312 | 3.128 | 184 |
| `cfem_arrecadada_media_substancia` | 5.118 | 0 | 5.118 |
| `cfem_arrecadada_posicao` | 324 | 153 | 171 |
| `cfem_arrecadada_municipios_no_ranking` | 46 | 22 | 24 |

- **Período:** 276 pares de primeiro e último ano, de 2004 a 2026, vezes três territórios e quatro denominadores. As linhas sem referência são as do Pará e do Brasil que terminam em 2026.
- **Substância:** 27 substâncias, as que algum dos 12 municípios teve em ano publicado. São 1.174 linhas da RI, 1.580 do Pará e 2.364 do Brasil.
- **Posição:** 162 linhas em cada ranking. Anos com posição, de 23 possíveis: Canaã dos Carajás, Eldorado do Carajás, Marabá e Parauapebas 23; São Geraldo do Araguaia 22; Palestina do Pará 14; Curionópolis 13; São João do Araguaia 9; Bom Jesus do Tocantins, Brejo Grande do Araguaia e Piçarra 4; São Domingos do Araguaia nenhum (RN-CFE-09).
- **Fora da publicação:** 2002 e 2003, com meses ausentes no arquivo.

## Exemplos

| Ano | Municípios no ranking do Brasil | Canaã dos Carajás | Parauapebas | Marabá | Curionópolis |
| --- | --- | --- | --- | --- | --- |
| 2024 | 2.805 | 2 | 1 | 10 | 17 |
| 2025 | 2.851 | 1 | 2 | 4 | 18 |
| 2026, até junho (provisório) | 2.718 | 1 | 2 | 3 | 15 |

De 2015 a 2025, Parauapebas arrecadou R$ 11.741.230.145,35: 5,67 vezes a média da RI, 42,96 vezes a do Pará e 723,06 vezes a do Brasil, com o denominador `com_registro`. No Brasil, 3.590 municípios tiveram registro em algum momento desses anos.

## Conferência

- **Recálculo independente:** um script sem código do produto refez, a partir do arquivo da ANM, todas as linhas dos seis indicadores. Todas iguais, no pacote local e na Release do teste.
- **Período de um ano só:** igual à média anual nas 276 linhas de cada medida.
- **Indicadores que já existiam:** os 10 da coleta anterior (`fonte-cfem-2026-12-28-2009`) saíram iguais, exceto a data de atualização.
- **Posição no Pará:** nos 22 anos fechados, de 2004 a 2025, a posição dos 12 e o número de municípios coincidem com a tabela da ANM por município.
- **Posição no Brasil:** sem referência para a ordem. Só o total nacional do ano é conferido.
- **Substância:** sem referência externa. Na RI, a soma das substâncias fecha com o total publicado em todos os anos.

## Tamanho e memória

- **Resposta:** com um denominador e um período, de 8 a 16 KB. A série inteira de `cfem_arrecadada_media_periodo` tem 3,1 MB, e a de `cfem_arrecadada_media_substancia`, 4,9 MB: o front-end deve pedir com `categoria`.
- **Coleta:** o arquivo continua a ser lido uma vez para as somas. Em duas medições de cada versão, no mesmo computador e com outros processos rodando, o pico foi de 499 e 557 MB antes da mudança e de 645 e 695 MB depois; o tempo, de 38 e 42 s para 48 e 57 s. No GitHub Actions, o job da coleta levou 32 s.

## Parcial antigo da CFEM

Com o parcial real `fonte-cfem-2026-12-28-2009`, a montagem passa e a API serve o resto. `comparar_media` por ano funciona como antes; com anos somados, os campos vêm nulos, com uma nota. `lacunas` diz o motivo de cada indicador que falta.

## Workflow

Branch temporária `teste/cfem-periodo-ranking`, com Releases de prefixo `teste-f-`:

- **Primeira execução** ([52401105988](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52401105988), forçada): sucesso em 1 min 7 s. Partiu de `fonte-cfem-2026-12-28-2009` e publicou o parcial da CFEM (16 indicadores) e o pacote montado com os parciais de produção das outras fontes (104).
- **Segunda execução** ([52404257739](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52404257739), sem forçar): edição já processada, nenhuma Release, `publicar` pulado.
- **Limpeza pendente:** as Releases `teste-f-fonte-cfem-2026-12-28-2240` e `teste-f-pacote-2026-12-28-2241` e a branch de teste ainda existiam quando este registro foi escrito. O prefixo as deixa fora da busca dos workflows de produção.

## Limites

- A ordem dos municípios no ranking do Brasil e as médias por substância não foram comparadas com publicação externa.
- Os números não foram comparados com respostas da `obcefem_api`; só a forma do cálculo foi conferida no código dela.
- Não há média por titular, de substância em vários anos somados ou em parte do ano, nem de recorte que não comece em janeiro.
