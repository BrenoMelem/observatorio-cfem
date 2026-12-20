# Divisão do ICMS entre os municípios da RI: decisões, implementação e teste (19 e 20/12/2026)

Leva ao produto dois indicadores da RN-ENT-12 (decisões de 19/12/2026):
- `participacao_icms_na_ri`: no nível município, a cota-parte do ICMS de cada município dividida pela soma da RI;
- `participacao_ri_no_icms_pa`: no nível `estado`, com o território 15, a soma da RI dividida pela soma dos municípios do Pará com DCA.

Continua a fonte `siconfi`; a etapa anterior está em [siconfi-investimento-2026-12-06.md](siconfi-investimento-2026-12-06.md). Guia: [pipeline-siconfi.md](../guias/pipeline-siconfi.md), seção "Divisão do ICMS entre os municípios da RI".

## Decisões do mantenedor (19/12/2026)

As decisões de regra estão na RN-ENT-12 e na RN-MOD-03, num commit próprio (`docs(RN-ENT-12): publica a divisão do ICMS com aviso quando falta DCA da RI`).

| Ponto | Decisão |
| --- | --- |
| Município da RI sem DCA | A divisão sai entre os que têm DCA, e a parte da RI usa a soma deles, as duas com o aviso "N de 12 municípios da RI com DCA". Substitui a decisão anterior do mesmo dia, pela qual o ano ficava ausente |
| Indicadores | São dois. A parte da RI no Pará fica no nível `estado`, pela exceção de 19/12/2026 da RN-MOD-03, embora seja uma razão calculada pelo observatório |
| Conferência | Não há conferência própria. A linha do município repete a marca da cota-parte dele, e a do Pará sai sem marca. O painel da SEFA-PA fica como referência a testar |
| Coleta de 2013 a 2018 (implementação) | A coleta mensal do SICONFI passou a baixar a DCA, Anexo I-C, dos outros 132 municípios do Pará desde 2013, sem workflow nem Release novos |

## Piloto e execução local (19 e 20/12/2026)

- **Piloto:** a sonda `scripts/sondas/icms_ri_para.py`, corrigida fora do Git para usar o nome `Anexo I-C` em 2013, rodou para 2013, 2017 e 2018. Em 2013, Palestina do Pará e São João do Araguaia não têm DCA (0 linhas na API).
- **Execução local:** `siconfi.coletar` com a API real, anos 2013 e 2024, os 12 municípios e a comparação do Pará. Foram 859 respostas da API em 17,5 minutos, e o lote foi aprovado.

| Ano | Parte da RI no Pará | Parauapebas na RI | Canaã na RI | Marabá na RI | Avisos |
| --- | --- | --- | --- | --- | --- |
| 2013 | 29,64% | 69,58% | 8,58% | 16,66% | 10 de 12 da RI; 15 do Pará sem DCA |
| 2024 | 32,42% | 43,21% | 33,49% | 14,21% | 3 do Pará sem DCA |

Os números conferem com o piloto (2013) e com a sonda de 17/12/2026 (2024). As linhas de 2013 saem com a marca `sem referência`, porque não há RREO nesse ano; as de 2024 saem com `conferido`.

## Teste do workflow (GitHub Actions, branch temporária `teste/divisao-icms`, 20/12/2026)

- **Primeira rodada (run 50572370417):** sucesso em 70 minutos, disparada por push. Os indicadores novos obrigam a coletar mesmo sem entrega nova.
  - **Pacote:** a Release `pacote-2026-12-20-0359` tinha 51 indicadores, contra 49 no pacote anterior (`pacote-2026-12-19-1407`); nenhum foi perdido.
  - **Relatório:** a Release `fonte-siconfi-2026-12-20-0359` trazia, em `receitas.divisao_icms`, 144 linhas de município e 13 linhas do Pará (2013 a 2025).

  | Ano | Municípios da RI com DCA | Municípios do Pará com cota-parte |
  | --- | --- | --- |
  | 2013 | 10 | 127 |
  | 2014 | 10 | 120 |
  | 2015 | 9 | 114 |
  | 2016 | 8 | 114 |
  | 2017 | 12 | 139 |
  | 2018 | 12 | 141 |
  | 2019 | 12 | 143 |
  | 2020 | 12 | 142 |
  | 2021 | 12 | 144 |
  | 2022 | 12 | 144 |
  | 2023 | 12 | 144 |
  | 2024 | 12 | 141 |
  | 2025 | 11 | 134 |

- **Segunda rodada (run 50578609618, commit vazio):** terminou em `sem_mudanca`, com o job `publicar` pulado e nenhuma Release criada.
- **Limpeza:**
  - as duas Releases de teste foram apagadas com as tags, e a branch temporária também;
  - as Releases, a Latest (`anm-2026-12-19-1355`), as tags e as issues abertas ficaram iguais ao estado guardado antes do teste.

## O que não foi verificado

- Nenhuma publicação da SEFA-PA (painel ou decreto do IPM) foi comparada: o site não respondeu em 19/12/2026.
- Os anos de 2014 a 2016 e 2025 saem com o aviso de municípios da RI sem DCA. As partes desses anos não são comparáveis às dos anos completos.

## O que continua pendente

- A primeira execução na `main` depois do merge, disparada à mão ou pela agenda do dia 5.
- O teste do painel da SEFA-PA como referência.
