# Investimento como proporção da despesa total: decisões, implementação e teste (06/12/2026)

Leva ao produto o indicador `percentual_investimento_na_despesa` da RN-ENT-12 (exceção 3), com o valor dos 12 municípios, a razão da RI e as médias do Pará, do Brasil e dos grupos da comparação da CFEM. Continua a fonte `siconfi`; a etapa anterior está em [siconfi-receitas-2026-12-06.md](siconfi-receitas-2026-12-06.md). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md), seção "Investimento como proporção da despesa".

## Decisões do mantenedor (06/12/2026)

As decisões de regra estão na exceção 3 da RN-ENT-12, em commit próprio (`docs(RN-ENT-12): investimento como proporção da despesa total e suas médias`).

| Ponto | Decisão |
| --- | --- |
| Denominador | Despesa paga total exceto intraorçamentárias: despesas correntes (3.0) mais despesas de capital (4.0), coluna "Despesas Pagas" da DCA, Anexo I-D. Numerador: o investimento pago (4.4.00.00.00) do mesmo anexo |
| Municípios | Os 12 da RI, desde 2013 |
| Médias | Dois conjuntos: os grupos da comparação da CFEM declarada (RN-CFE-24, os mesmos membros) e todos os municípios com DCA do Pará, do Brasil e da RI |
| Período das médias | Pará e Brasil desde 2019 |
| Cálculo da média | Razão das médias (média do investimento ÷ média da despesa), não média dos percentuais; para os 12 da RI, a razão regional da RN-MOD-18 |

A população para os indicadores por habitante (per capita da despesa por função e do PIB) **não** foi decidida: o mantenedor espera a resposta da equipe de economia à pergunta da seção 6 do mapa de fontes (FT-08 e FT-09). Ver `pendencias.md`.

### Escolhas a revisar (sem decisão de regra por trás)

- A RI só tem valor no ano em que os 12 municípios têm a DCA I-D. Nos outros anos (2013 a 2016 e 2025 na execução real), o ano vai para `ri_incompleta` no relatório, em vez de somar só os que entregaram.
- Os grupos de "todos os municípios" (`municipios_pa`, `municipios_br`) incluem Parauapebas e Canaã dos Carajás, que os grupos da CFEM excluem.
- A RI tem valor desde 2013, como os municípios; só as médias do Pará e do Brasil começam em 2019.
- Fora dos 12, o percentual não é conferido com o RREO: entra o par da DCA como veio. O valor municipal leva na `conferencia` a marca do investimento pago (RN-ENT-12), já que o denominador não tem referência própria.
- Abaixo de 5 municípios, a média sai com o mesmo `aviso` das médias da CFEM declarada (RN-CFE-24).
- A triagem da coleta do Brasil passou a baixar também a DCA I-D, o que dobra as consultas do ciclo. A versão do ciclo subiu para 2: um ciclo gravado antes, sem a I-D, recomeça do zero.

## O que mudou no código

- `fontes/siconfi_receitas.py`: `investimento_e_despesa` extrai do Anexo I-D o investimento pago e a soma de 3.0 e 4.0.
- `fontes/siconfi.py`: o par entra no lote para os 12 municípios e, nos anos encerrados desde 2019, para os outros municípios do Pará (mais uma consulta por município e ano).
- `fontes/siconfi_brasil.py`: a triagem guarda o par de cada município e ano; `carregar_investimento` o lê de um ciclo completo; `VERSAO_CICLO = 2`.
- `validacao/siconfi.py`: `percentual_investimento` calcula o valor municipal, a RI e as médias, e grava a seção `receitas.percentual_investimento` do relatório (`municipios`, `ri_incompleta`, `grupos`, `medias_do_brasil`).
- Manifesto (1 entrada, unidade `%`), `DIMENSOES`, nota da API e `openapi-producao.yaml`; `coleta.py` conta o indicador novo entre os da fonte, o que obriga a primeira coleta depois do merge a trabalhar mesmo sem entrega nova.
- Fixture `dca-id.json` com as linhas reais de 3.0 e 4.0 de Piçarra 2024 (17,19%).

## Execução real (GitHub Actions, branch temporária)

Entrada: API do SICONFI em 06/12/2026; `distribuicao.csv.gz` da Release `anm-2026-12-06-1257` (SHA-256 `efa6cb776825d3a9c524cf0e9aef1038e42b63554cd0cd1597fed1480a5660dd`). Comando do workflow: `python -m observatorio.coleta siconfi --somente-se-mudou --distribuicao-anm .../distribuicao.csv.gz`. Duração: 56 min.

| Medida | Valor |
| --- | --- |
| Respostas da API | 5.367 (eram 4.446 sem a DCA I-D dos outros municípios do Pará) |
| Pacote montado | 39 indicadores (eram 38; nenhum perdido) |
| Município-anos com o percentual | 144 (12 municípios, 2013 a 2025) |
| RI | 8 anos; sem valor em 2013 a 2016 e 2025 (`ri_incompleta`) |
| `municipios_pa` | de 133 (2025) a 144 municípios por ano, 2019 a 2025 |
| Grupos da CFEM | `mineradores_pa` e `produtores_pa` de 2021 a 2025, `demais_ri` de 2019 a 2025, `nao_produtores_pa` só em 2022 (3 municípios, com aviso) |
| Médias do Brasil | não informadas: o ciclo do Brasil ainda não estava completo (o esperado na primeira execução) |

O ano corrente (2026) não entra nos grupos: nenhum município tem a DCA de um ano aberto. O município 1508209 aparece em `sem_dca_anexo_id` no grupo dos mineradores do Pará em 2024.

Valores de 2024, conferidos no pacote baixado (percentual do investimento pago na despesa paga total):

| Território | % | Observação |
| --- | --- | --- |
| Canaã dos Carajás | 27,13 | conferido |
| Parauapebas | 22,79 | conferido |
| Curionópolis | 22,52 | conferido |
| Piçarra | 17,19 | conferido; igual ao da fixture |
| Marabá | 11,41 | conferido |
| São Geraldo do Araguaia | 6,80 | divergente (o investimento pago diverge do RREO) |
| RI (os 12) | 19,62 | soma sobre soma |
| Todos do Pará | 12,27 | 141 municípios |
| Demais da RI | 12,18 | 6 municípios |
| Mineradores do Pará | 10,19 | 26 municípios |
| Produtores do Pará | 10,14 | 21 municípios |

A coleta do Brasil, com o prazo reduzido a 15 min na branch de teste, triou 248 entes na primeira rodada e 499 na segunda (de 5.426), com o par investimento e despesa em 1.704 dos 1.708 município-anos triados na primeira rodada; o `progresso.json` mostrou `versao` 2.

## Teste do workflow em branch temporária

Branch `teste/siconfi-investimento`, criada da branch do PR com o gatilho `push` em `coletar-siconfi.yml` e `coletar-siconfi-brasil.yml` e o prazo do Brasil em 900 s (só nessa branch).

| Rodada | `Coletar SICONFI` | `Coletar SICONFI (Brasil, em partes)` |
| --- | --- | --- |
| 1 | Coleta e validação aprovadas; publicou `fonte-siconfi-2026-12-06-1759`; `publicar` montou `pacote-2026-12-06-1759` (39 indicadores) | Criou `cache-siconfi-brasil-2026-12`, ciclo na versão 2, etapa triagem |
| 2 (commit vazio) | `sem_mudanca`, sem Release, `publicar` pulado | Continuou a triagem (2 execuções, 6.991 respostas) |

Depois do teste, as três Releases de teste foram apagadas com as tags e a branch remota foi apagada. A Latest continuou a `anm-2026-12-06-1257`, as tags voltaram a 44 e as issues abertas continuaram #73 e #69.

## O que não foi verificado

- As médias do Brasil (`municipios_br` e os grupos do Brasil da CFEM) com dado real: exigem um ciclo completo da coleta do Brasil, que no agendamento leva vários dias. Foram testadas só com dados sintéticos.
- O denominador fora dos 12 municípios não tem conferência independente.
- Por que os grupos dos mineradores e produtores do Pará só começam em 2021: eles herdam os membros da comparação da CFEM declarada, que depende da fonte CFEM na MSC; não foi investigado aqui.

## O que continua pendente

- População para os indicadores por habitante, à espera da equipe de economia (mapa de fontes, seção 6).
- RN-ENT-11, contrato gráfico × rota com o front e decisão 9a, que dependem de outras pessoas.
- O merge `develop` → `main`, que liga os agendamentos.
