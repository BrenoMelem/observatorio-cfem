# CFEM declarada como o notebook e médias do Brasil em partes: decisões, implementação e teste (05/12/2026)

Leva ao produto o notebook `scripts/financas/cfem_siconfi_municipios.ipynb` nos pontos em que a RN-CFE-24 o contrariava e acrescenta as saídas da planilha padrão, as médias de produtores e não produtores e a coleta do Brasil em partes. Continua a fonte `siconfi`; as etapas anteriores estão em [siconfi-cfem-2026-11-28.md](siconfi-cfem-2026-11-28.md) e [siconfi-cfem-para-2026-11-29.md](siconfi-cfem-para-2026-11-29.md). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md).

## Decisões do mantenedor (05/12/2026)

As decisões de regra estão na RN-CFE-24 (itens "Revisão de 05/12/2026", "Ano corrente e mês de referência", "Saídas da planilha do notebook" e "Produtores e não produtores") e nas exceções de RN-CFE-06, RN-VPU-01, 07 e 10, RN-IND-12 e RN-TMP-02, em commits próprios (`docs(RN-CFE-24): ...`).

| Ponto | Decisão |
| --- | --- |
| Escopo | Só o notebook agora; receita corrente, ICMS e investimento (DCA I-C e I-D), per capita da despesa por função, RN-ENT-11 e o contrato com o front ficam para depois |
| Quem entra nas médias | Só `identificado`; nos demais da RI, também `sem_cfem`, com zero |
| Conferência com a DCA | Só informativa, com a marca no dado, apenas para a CFEM declarada |
| Natureza da CFEM | Pela descrição da conta na DCA I-C, com dicionário por ano |
| População | DCA do ano; senão a do ano mais próximo; senão o cadastro de entes |
| Ano corrente | MSC do último mês (acumulado, provisório, com o mês); ano encerrado sem dezembro usa novembro ou outubro |
| Saídas | Despesa total da área (três estágios, R$ e por habitante), % CFEM na área, receita total, % da despesa com CFEM, % executada; nas médias, percentual como razão das médias |
| Produtores | Médias de produtores e não produtores no Pará e no Brasil, desde 2019; produtor = ao menos 50% da CFEM da ANM como `Produtor`; grupo vazio sai ausente, com o motivo |

### Decisões de implementação

| Ponto | Decisão |
| --- | --- |
| Progresso do Brasil | Release própria por ciclo mensal, `cache-siconfi-brasil-AAAA-MM`, com `estado.tar.gz` e `progresso.json` |
| Agenda do Brasil | Workflow separado e diário, `coletar-siconfi-brasil.yml`, até 4 h por execução, até completar; ao completar, dispara `coletar-siconfi.yml` |
| Conferência no dado | Campo novo `conferencia` (`conferido`, `divergente`, `sem referência`) |
| Médias no dado | Campos novos `municipios_na_media` e `aviso` na observação de grupo; `mes_referencia` em todas as observações da CFEM declarada |

### Escolhas a revisar (sem decisão de regra por trás)

- Três diferenças pequenas seguem o notebook: a cobertura conta as fontes de saldo; há um alerta de "fonte típica da CFEM com receita de outra natureza"; a receita de CFEM sai como zero real quando a MSC existe e não traz CFEM.
- O alerta de fonte típica fez muito barulho no teste: 306 avisos, porque em 2019 a fonte típica foi a `9400000`, que muitos municípios usam também para outras receitas. Só informa, mas pode ser restringido ou retirado.
- `percentual_despesa_com_cfem_<estágio>` repete o `percentual_cfem_na_area_<estágio>` da categoria `total`, como as duas colunas da planilha do notebook.
- O dicionário de naturezas do Pará sai da DCA I-C do Pará, e o do Brasil, da DCA I-C de fora do Pará (o notebook junta as duas). No teste, as duas deram os mesmos códigos.
- A coleta do Brasil não guarda as respostas inteiras da API (seriam vários GB): cada município guarda a URL e o SHA-256 de cada resposta usada, e o resultado reduzido.
- Um município que falha em duas execuções deixa de segurar a etapa: na triagem, entra como candidato por precaução (como o notebook); na MSC, fica fora das médias, listado em `falhas`.
- A coleta mensal recoleta quando muda a distribuição da ANM (pelo SHA-256) ou o ciclo do Brasil usado, mesmo sem entrega nova no SICONFI.

## O que mudou no código

- `fontes/siconfi_cfem.py`: dicionário pela descrição (`DicionarioCfem`, `montar_dicionario`), receita total, despesa total da área e os três percentuais, receita por fonte para o alerta.
- `fontes/siconfi.py`: MSC com recuo de mês e do último mês do ano corrente (pela entrega de Parauapebas), população substituta, classes da ANM; paginação extraída para `ler_paginas` e `sondar_pagina`, reaproveitadas pela coleta do Brasil.
- `fontes/anm_distribuicao.py` (novo): produtor e não produtor por município e ano, pelo `distribuicao.csv.gz` da Release `anm-*`.
- `fontes/siconfi_brasil.py` (novo): ciclo da coleta do Brasil (triagem pela DCA I-C, MSC e DCA I-E dos candidatos), com 4 consultas em paralelo, no máximo 4 por segundo, e prazo por execução.
- `validacao/siconfi.py`: conferência informativa, quem entra em cada grupo, médias com aviso, grupos de produtores e do Brasil, percentuais como razão das médias.
- `coleta.py`: opções `--distribuicao-anm` e `--cache-brasil`, subcomando `siconfi-brasil`.
- Modelo, publicação e API: os quatro campos novos, 16 indicadores novos no manifesto e em `DIMENSOES`, `openapi-producao.yaml` regravado.

Dois defeitos achados no caminho, corrigidos com teste:

- **Queda de conexão derrubava a coleta inteira.** `buscar_http` repetia só `URLError` e 5xx; uma conexão fechada sem resposta (`RemoteDisconnected`, um `ConnectionResetError`) passava direto e reprovava o lote. Agora repete também queda de conexão e resposta incompleta, 5 vezes, com espera de 5 s dobrando.
- **Publicar sobre um parcial anterior à coluna `grupo` quebrava.** `_chaves_medias` completava a coluna `categoria` dos pacotes antigos, mas não a `grupo`. O defeito vinha de 28/11/2026 e só apareceu agora, na primeira publicação com médias sobre o parcial de 26/11/2026.

## Execução real (GitHub Actions, branch temporária)

Entrada: API do SICONFI em 05/12/2026; `distribuicao.csv.gz` da Release `anm-2026-12-04-2028` (SHA-256 `f46d9d599eb0ed9047ea831d2d51bd522c8c00cbf823072a07849cbe1f18a77c`); parcial de partida `fonte-siconfi-2026-11-26-1254`. Comando do workflow: `python -m observatorio.coleta siconfi --somente-se-mudou --distribuicao-anm .../distribuicao.csv.gz`.

| Medida | Valor |
| --- | --- |
| Respostas da API e linhas lidas | 3.906 e 527.775 |
| CFEM declarada dos 12 municípios (2019 a 2026) | 94 município-anos: 37 `identificado`, 21 `receita_sem_despesa`, 19 `nao_identificavel`, 16 `sem_cfem`, 1 `parcial` |
| Conferência com a DCA (informativa) | 67 conferidos; 14 divergentes e 13 sem referência (12 deles de 2026, ainda sem DCA), todos publicados com a marca |
| Dicionário pela descrição | `1718022` e `1728022` de 2019 a 2021; `171251` e `172251` de 2022 a 2025 (os mesmos códigos da referência); nenhuma descrição recusada |
| Mês do ano corrente | Outubro de 2026 (entrega de Parauapebas); 6 dos 12 municípios usaram agosto, pelo recuo |
| Recuo em ano encerrado | Piçarra 2022 (novembro) e São Domingos do Araguaia 2020 (outubro) |
| `mineradores_pa` | 1 município em 2021 (com aviso); 18 a 27 de 2022 a 2026; nenhum em 2019 e 2020 |
| `demais_ri` | 4 a 6 por ano (aviso nos anos com 4) |
| `produtores_pa` / `nao_produtores_pa` | 15 a 22 produtores de 2022 a 2026; não produtores só em 2022 (3, com aviso), ausentes nos outros anos |
| Pacote montado | `pacote-2026-12-05-2039`, 34 indicadores (antes eram 4; nenhum perdido): a CFEM declarada entra pela primeira vez, com os 30 indicadores |

Conferido na API local sobre o pacote baixado: Parauapebas tem receita de CFEM declarada de R$ 763.016.942,49 em 2024 (`validado`, `conferido`) e R$ 413.827.117,87 em 2026 (`provisório`, `sem referência`, `mes_referencia` = 10); a média `mineradores_pa` de 2024 é R$ 14.142.406,35, com 27 municípios e 2 sem conferência com a DCA; `nao_produtores_pa` de 2024 sai ausente, com o motivo; o CSV traz as quatro colunas novas.

Coleta do Brasil, com o prazo reduzido a 15 min só na branch de teste: a primeira execução triou 294 de 5.426 municípios (2.063 respostas, cerca de 2,2 por segundo) e a seguinte continuou o mesmo ciclo até 636. A essa velocidade, a triagem leva perto de 5 h e o ciclo inteiro, de 2 a 3 execuções diárias. O ciclo completo, a carga nas médias `_br` e o disparo de `coletar-siconfi.yml` ao completar foram provados só nos testes automáticos, não no GitHub.

## Teste do workflow em branch temporária

Branch `teste/siconfi-notebook`, criada da branch do PR com o gatilho `push` nos dois workflows (decisão de 28/11/2026: passo obrigatório) e o prazo do Brasil reduzido a 15 min só nela. Quatro rodadas:

| Rodada | `Coletar SICONFI` | `Coletar SICONFI (Brasil, em partes)` |
| --- | --- | --- |
| 1 | Coleta e validação aprovadas; quebrou na publicação (coluna `grupo` ausente no parcial de 26/11/2026; corrigido); abriu a issue #75 | Coletou; quebrou ao gravar a Release (`gh release` sem `--repo` depois do `cd`; corrigido); abriu a issue #74 |
| 2 | Mesma quebra (coletou de novo, porque nada tinha sido publicado) | Criou `cache-siconfi-brasil-2026-12` (novo ciclo) |
| 3 | Publicou `fonte-siconfi-2026-12-05-2039`; `publicar` montou `pacote-2026-12-05-2039` | Continuou o ciclo (de 294 para 636 triados) |
| 4 (commit vazio) | `sem_mudanca`, sem Release, `publicar` pulado | Continuou o ciclo |

Depois do teste, as Releases de teste (`fonte-siconfi-2026-12-05-2039`, `pacote-2026-12-05-2039` e `cache-siconfi-brasil-2026-12`) foram apagadas com as tags, a branch remota foi apagada e as issues #74 e #75 foram fechadas; a Latest continuou `anm-2026-12-04-2028`, e as issues abertas voltaram a ser #73 e #69.

## O que não foi verificado

- Um ciclo completo da coleta do Brasil com dado real e as médias `_br` publicadas: só começa a rodar sozinho depois do merge na `main` (os agendamentos só valem lá).
- A coleta local completa: a rede da máquina do mantenedor levava de 5 a 8 s por consulta e perdia o DNS; a execução real foi a do GitHub.
- Os valores das médias contra o notebook rodado na mesma data.

## O que continua pendente

- Receita corrente, cota-parte do ICMS e investimento (DCA I-C e I-D), com a sonda `scripts/sondas/siconfi_receita_investimento.py` e o piloto contra o RREO; per capita da despesa por função; denominador do investimento; RN-ENT-11; contrato gráfico × rota com o front; decisão 9a.
- O merge `develop` → `main`, que liga os agendamentos (inclusive a coleta diária do Brasil).
