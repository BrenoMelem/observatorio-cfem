# Contas prontas na API: conferência de 26/12/2026

O mantenedor decidiu em 26/12/2026 que toda conta sai pronta da API (RN-ENT-01). Este registro guarda como as contas novas foram conferidas.

**Pacote usado:** montado localmente com os parciais de teste da CFEM, da CFEM recebida, das autuações, do SICONFI, do Pink Sheet, do PIB e da população. Não é o pacote publicado. Comando: `python -m observatorio.coleta montar`, com um `--parcial` por fonte. Versão `107aa92ac60f`.

| Conta | Observações | Conferência |
| --- | --- | --- |
| `participacao_municipio_no_pib_ri` | 168 | Recalculada a partir de `pib`: diferença máxima de 0,005 (arredondamento) |
| `pib_indice` | 210 | Base 2010 = 100. Em 2023: RI 265,53; Pará 307,85; Brasil 281,62; Canaã dos Carajás 784,00 |
| `pib_per_capita_ri` | 14 | 2021: R$ 147.761,72, igual à evidência de 19/11/2026 da RN-MOD-18 (R$ 147.762). 2010 ausente, sem população |
| `percentual_setor_no_vab` | 624 | Os quatro setores somam entre 99,99 e 100,01 em todos os territórios e anos |
| `percentual_na_receita_corrente` | 917 | `impostos_proprios` igual ao já publicado em `percentual_impostos_na_receita_corrente`, nas 152 linhas em comum |
| `despesa_funcao_*_percentual` | 22.142 | As funções somam entre 99,97 e 100,03 por município e ano; as subfunções, entre 99,98 e 100,02 por função |
| `preco_*_media_anual` | 43 | Recalculadas: diferença máxima de 0,005. 2026 fica fora, com 11 meses |
| `*_media_ri` | 35 | Recalculadas: diferença máxima de 0,005 |

Na API, com o mesmo pacote:

- As duas cidades somaram R$ 20.587.121.341,87 de CFEM arrecadada de 2015 a 2025, 90,41% da RI.
- Em 2025, Canaã dos Carajás arrecadou 4,92 vezes a média da RI entre os municípios com registro, e Parauapebas, 4,34 vezes.
- O PIB nominal de Canaã dos Carajás subiu 684,00% de 2010 a 2023, o mesmo que o índice mostra.

**Casos que o dado real mostrou:**

- A CFEM declarada de São Domingos do Araguaia em 2020 e de Piçarra em 2022 vai só até outubro e novembro. O percentual leva `mes_referencia`, a categoria `demais` não sai, e o ano fica fora das variações.
- A média de 2026 vai até junho. A comparação com a média usa a acumulada do mesmo mês da soma.

**Não verificado:** nenhuma dessas contas foi comparada com um número oficial publicado, salvo o PIB per capita da RI. O front-end não foi alterado (F29).
