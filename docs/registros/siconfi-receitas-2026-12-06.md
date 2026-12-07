# Receita corrente, cota-parte do ICMS e investimento pela DCA: decisões, implementação e teste (05 e 06/12/2026)

Leva ao produto os quatro indicadores da DCA da RN-ENT-12 (exceção 3): `receita_corrente_bruta`, `receita_corrente_liquida_fundeb`, `cota_parte_icms` e `investimento_pago`. Continua a fonte `siconfi`; a etapa anterior está em [siconfi-cfem-2026-12-05.md](siconfi-cfem-2026-12-05.md). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md), seção "Receita corrente, cota-parte do ICMS e investimento".

## Decisões do mantenedor (05/12/2026)

As decisões de regra estão na exceção 3 da RN-ENT-12 e nas exceções de RN-VPU-01, 07 e 10, em commits próprios (`docs(RN-ENT-12): ...`). O notebook `scripts/financas/cfem_siconfi_municipios.ipynb` não trata esses indicadores.

| Ponto | Decisão |
| --- | --- |
| Conferência | Informativa, como a da CFEM declarada: o valor sai mesmo divergente ou sem referência, marcado no dado |
| Referência | RREO do 6º bimestre; sem RREO, de 2019 em diante, a MSC de dezembro |
| Receita corrente | Dois indicadores: a bruta (conferida com o RREO Anexo 3, total dos últimos 12 meses) e a líquida do FUNDEB (bruta menos "Deduções - FUNDEB", conferida com o RREO Anexo 1, até o bimestre) |
| Tolerância da marca | Até R$ 1 ou 0,5% do valor da referência, o maior dos dois |
| Marca no dado | Campo `conferencia` e campo novo `conta_contabil` (código usado no ano); o ano da troca de código leva o `aviso` |

### Escolhas a revisar (sem decisão de regra por trás)

- O `aviso` "mudança na classificação contábil do Tesouro" sai só no ano em que o código do indicador muda: receita corrente em 2018, ICMS em 2018 e 2022, investimento em nenhum (o código é o mesmo em todo o período). A RN-ENT-12 fala em marca "em 2018 e 2022" para a série.
- A líquida do FUNDEB de 2013 fica ausente: a DCA de 2013 só tem "Deduções da Receita", com todas as deduções juntas. O mesmo acontece em seis município-anos de 2015 a 2017 sem a coluna "Deduções - FUNDEB" (lista abaixo).
- Linha da DCA que falta, ou que vem repetida com valores diferentes (RN-VPU-11), deixa ausente só aquele indicador, com o motivo no relatório (`receitas.ausentes`), sem reprovar o lote.
- Na referência da MSC, o ICMS é a natureza de receita que começa pelos dígitos do código do ano sem o último (`1721500` desde 2022, `1728011` de 2018 a 2021), e a dedução do FUNDEB é a conta 6.2.1.3.1.01. Conferido só em Piçarra 2024 (ao centavo nos quatro indicadores); de 2019 a 2021 não houve caso real.

## A sonda e o defeito do casamento

A sonda `scripts/sondas/siconfi_receita_investimento.py` (laboratório) mostrava divergências de centenas de milhões, que vinham do nosso casamento, não do dado:

- o nome da conta era casado pelo prefixo, e `ReceitasCorrentes` somava `ReceitasCorrentesIntra` (Marabá 2024: R$ 1.761.405.701,94 no RREO pela sonda, contra R$ 1.625.286.567,35 na linha certa; a DCA dá R$ 1.626.615.854,77, diferença de 0,08%);
- de 2015 a 2017, o RREO Anexo 1 repete cada linha com o rótulo vazio e `Padrão`.

O produto e a sonda passaram a casar o nome exato e preferir a linha `Padrão`. As divergências que restam são do RREO: há municípios que preencheram só parte dos meses no "TOTAL (ÚLTIMOS 12 MESES)" do Anexo 3 (Bom Jesus do Tocantins 2020: o total é a soma de dois meses, R$ 13.923.598,35, contra R$ 53.514.657,95 na DCA).

## O que mudou no código

- `fontes/siconfi_receitas.py` (novo): códigos de cada período, extração da DCA I-C e I-D, referências do RREO (nome exato, linha `Padrão`) e da MSC, observações com `conta_contabil` e `aviso`.
- `fontes/siconfi.py`: nos anos encerrados, mais três consultas por município e ano (DCA I-D, RREO Anexos 1 e 3), e a DCA I-C passa a ser baixada desde 2013 (antes, só de 2019 em diante).
- `validacao/siconfi.py`: `conferir_receitas`, com a marca e a seção `receitas` do relatório.
- Modelo (`conta_contabil`), leitura do pacote, CSV, manifesto (4 entradas), `DIMENSOES`, `MOTIVOS`, nota da API e `openapi-producao.yaml`; `coleta.py` conta os indicadores novos entre os da fonte, o que obriga a primeira coleta depois do merge a trabalhar mesmo sem entrega nova.
- Recorte real de Piçarra 2024 em `backend/tests/fixtures/siconfi/` (DCA I-D, RREO Anexos 1 e 3, dedução do FUNDEB na DCA I-C e na MSC), conferido ao centavo nos quatro indicadores entre a DCA, o RREO e a MSC.

## Execução real (GitHub Actions, branch temporária)

Entrada: API do SICONFI em 06/12/2026; `distribuicao.csv.gz` da Release `anm-2026-12-04-2028`; parcial de partida `fonte-siconfi-2026-11-26-1254`. Comando do workflow: `python -m observatorio.coleta siconfi --somente-se-mudou --distribuicao-anm .../distribuicao.csv.gz`. Duração: 56 min.

| Medida | Valor |
| --- | --- |
| Respostas da API e linhas lidas | 4.446 e 617.169 (eram 3.906 e 527.775 em 05/12/2026) |
| Pacote montado | `pacote-2026-12-06-0218`, 38 indicadores (eram 34; nenhum perdido) |
| Município-anos com valor | 144 em cada indicador (12 municípios, 2013 a 2025), salvo a líquida do FUNDEB, com 128 |

Conferência informativa (município-anos):

| Indicador | Conferido | Divergente | Sem referência | Referência usada |
| --- | --- | --- | --- | --- |
| `receita_corrente_bruta` | 87 | 21 | 36 | RREO Anexo 3: 107; MSC: 1 |
| `receita_corrente_liquida_fundeb` | 95 | 13 | 20 | RREO Anexo 1: 107; MSC: 1 |
| `cota_parte_icms` | 101 | 7 | 36 | RREO Anexo 3: 107; MSC: 1 |
| `investimento_pago` | 95 | 13 | 36 | RREO Anexo 1: 107; MSC: 1 |

- **Sem referência:** quase todos de 2013 a 2017, anos em que a API não tem o RREO de boa parte dos municípios (2013: 30; 2014: 40; 2015: 18; 2016: 15; 2017: 21; 2018: 4, somando os quatro indicadores). A MSC só serviu de referência num município-ano.
- **Divergentes:** 54 no total, espalhados de 2015 a 2025 (mais em 2018 a 2020 e 2023). Parauapebas diverge na receita corrente de 2016 a 2018 (DCA acima do RREO em R$ 5,1 milhões a R$ 13,0 milhões, de 0,5% a 1,2%).
- **Ausentes (líquida do FUNDEB):** 16 município-anos, todos pela falta da coluna "Deduções - FUNDEB": os 10 municípios com DCA em 2013 e Brejo Grande do Araguaia (2015 a 2017), Palestina do Pará (2015 e 2017) e São Geraldo do Araguaia (2017).
- **Aviso da troca:** receita corrente bruta e líquida em 2018; ICMS em 2018 e 2022.

Parauapebas 2024, conferido no pacote baixado: receita corrente bruta R$ 2.884.854.237,01, líquida do FUNDEB R$ 2.675.324.875,14, cota-parte do ICMS R$ 846.463.957,93 e investimento pago R$ 634.471.320,52, os quatro `conferido`, com `conta_contabil` `1.0.0.0.00.0.0`, `1.7.2.1.50.0.0` e `4.4.00.00.00.00`.

## Teste do workflow em branch temporária

Branch `teste/siconfi-receitas`, criada da branch do PR com o gatilho `push` em `coletar-siconfi.yml` (decisão de 28/11/2026: passo obrigatório).

| Rodada | `Coletar SICONFI` |
| --- | --- |
| 1 | Coleta e validação aprovadas; publicou `fonte-siconfi-2026-12-06-0218`; `publicar` montou `pacote-2026-12-06-0218` (38 indicadores) |
| 2 (commit vazio) | Coletou de novo, como previsto: a ANM publicou `anm-2026-12-06-1257` entre as rodadas, e a distribuição nova obriga a recoletar. Publicou `fonte-siconfi-2026-12-06-1544` e `pacote-2026-12-06-1545`, com a mesma conferência das receitas da rodada 1 (4.443 respostas) |
| 3 (commit vazio) | `sem_mudanca`, sem Release, `publicar` pulado |

Depois do teste, as quatro Releases de teste foram apagadas com as tags e a branch remota foi apagada. A Latest continuou a `anm-2026-12-06-1257` (Release real, do agendamento da `main`, criada entre as rodadas 1 e 2), e as issues abertas continuaram #73 e #69 (a #69 recebeu em 06/12/2026 um comentário da coleta agendada da CFEM, não do teste).

## O que não foi verificado

- A referência pela MSC de 2019 a 2021 (código do ICMS de 2018 a 2021) com dado real: na execução, a MSC só foi usada num município-ano.
- As divergências uma a uma: as causas descritas acima vêm de casos olhados à mão (Marabá, Bom Jesus do Tocantins), não de todas as 54.

## O que continua pendente

- Denominador do investimento (por habitante ou pela receita), per capita da despesa por função, RN-ENT-11, contrato gráfico × rota com o front, decisão 9a.
- O merge `develop` → `main`, que liga os agendamentos.
