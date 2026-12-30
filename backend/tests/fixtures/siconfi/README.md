# Recorte real do SICONFI para os testes (RN-VPU-04)

Respostas da API pública do SICONFI (`https://apidatalake.tesouro.gov.br/ords/siconfi/tt/`) para **Piçarra (`1505635`), exercício 2024**, baixadas em 25/11/2026. Cada arquivo guarda só as linhas que o produto usa; os campos de cada linha são os da API, sem alteração de valor.

| Arquivo | Consulta | Recorte |
| --- | --- | --- |
| `dca.json` | `dca?an_exercicio=2024&id_ente=1505635&no_anexo=DCA-Anexo I-E` | 156 de 225 linhas: colunas Despesas Empenhadas, Liquidadas e Pagas (sem as de restos a pagar) |
| `rreo.json` | `rreo?an_exercicio=2024&nr_periodo=6&co_tipo_demonstrativo=RREO&no_anexo=RREO-Anexo 02&id_ente=1505635` | 106 de 575 linhas: empenhadas e liquidadas até o bimestre |
| `msc.json` | `msc_orcamentaria?id_ente=1505635&an_referencia=2024&me_referencia=12&co_tipo_matriz=MSCC&classe_conta=6&id_tv=ending_balance` | 691 de 1.978 linhas (baixadas de novo em 28/11/2026; as 10 da conta 6.2.1.3.1.01, dedução para o FUNDEB, acrescentadas em 05/12/2026): contas 6.2.1.2 (receita realizada), 6.2.1.3.1.01 e 6.2.2.1.3.xx (despesa); só os campos que o produto lê, inclusive `fonte_recursos` e `natureza_receita` |
| `dca-ic.json` | `dca?an_exercicio=2024&id_ente=1505635&no_anexo=DCA-Anexo I-C` | 87 de 99 linhas (28/11/2026): coluna Receitas Brutas Realizadas; em 05/12/2026, também a coluna Deduções - FUNDEB das receitas correntes e do ICMS |
| `dca-id.json` | `dca?an_exercicio=2024&id_ente=1505635&no_anexo=DCA-Anexo I-D` | 15 de 133 linhas (05 e 06/12/2026): Despesas Correntes (3.0), Despesas de Capital (4.0) e Investimentos (4.4.00.00.00), todas as colunas |
| `rreo-anexo01.json` | `rreo?...&no_anexo=RREO-Anexo 01&id_ente=1505635` (6º bimestre) | 20 de 263 linhas (05/12/2026): `ReceitasCorrentes`, `ReceitasCorrentesIntra` e `Investimentos`; em 26/12/2026, 3 linhas de `Impostos` |
| `rreo-anexo03.json` | `rreo?...&no_anexo=RREO-Anexo 03&id_ente=1505635` (6º bimestre) | 39 de 324 linhas (05/12/2026): receitas correntes (I), cota-parte do ICMS e outras receitas correntes; em 26/12/2026, 8 linhas de IPTU, ISS, IRRF e cota-parte do FPM (total e previsão); em 28/12/2026, as 2 de Transferências do FUNDEB |
| `dca-ic-periodos.json` | `dca?...&no_anexo=DCA-Anexo I-C` (em 2013, `Anexo I-C`) | Outros municípios e anos: Canaã dos Carajás (`1502152`) de 2013, 2017, 2020, 2022 e 2023 e Parauapebas (`1505536`) de 2023, só as contas da receita corrente, dos impostos, do IPTU, do ISSQN e do FPM (26/12/2026, das respostas guardadas na Release `fonte-siconfi-2026-12-10-0314`) |
| `dca-ic-sus-fundeb.json` | `dca?...&no_anexo=DCA-Anexo I-C` (em 2013, `Anexo I-C`) | Parauapebas (`1505536`) de 2013, 2016, 2018, 2021 e 2024, Marabá (`1504208`) de 2016, 2020 e 2021 e Bom Jesus do Tocantins (`1501576`) de 2019, só a coluna bruta das contas do SUS e do FUNDEB, da receita corrente e das transferências de capital do SUS até 2021 (28/12/2026, das respostas guardadas na Release `fonte-siconfi-2026-12-10-0314`) |
| `dca-ic-cfem.json` | `dca?...&no_anexo=DCA-Anexo I-C` (em 2013, `Anexo I-C`) | Marabá (`1504208`) de 2013 e 2018, Parauapebas (`1505536`) de 2016 e 2018, Bom Jesus do Tocantins (`1501576`) de 2013, Palestina do Pará (`1505494`) de 2014 e São João do Araguaia (`1507508`) de 2017, só a coluna bruta da receita corrente e do grupo da compensação financeira por recursos naturais (28/12/2026, das respostas coletadas em 26/12/2026) |
| `dca-ic-mineradores-para.json` | `dca?...&no_anexo=DCA-Anexo I-C` | Os 8 mineradores do Pará da RN-TER-09 (sem Parauapebas e Canaã dos Carajás), exercícios 2018 e 2024, só a coluna bruta das contas da composição da receita corrente: 157 linhas (28/12/2026, das respostas coletadas no mesmo dia). Em 2018, Terra Santa não tem a conta do SUS da União |
| `msc-sem-receita.json` | `msc_orcamentaria?...&me_referencia=12` | Itaituba, dezembro de 2019: 2 das 265 linhas. A MSC existe, mas só com contas 6.3 (restos a pagar), sem receita (28/12/2026) |
| `extrato.json` | `extrato_entregas?id_ente=1505635&an_referencia=2024` | 4 de 39 entregas: DCA, RREO do 6º bimestre e MSC de dezembro |

Em 28/11/2026 a receita de CFEM da MSC (fonte `1708`, R$ 10.027.214,86) coincidiu com a conta 1.7.1.2.51.0.0 da DCA I-C, e a empenhada total da MSC com a DCA I-E (R$ 130.725.615,10).

Em 25/11/2026 a DCA de Piçarra 2024 coincidiu ao centavo com o RREO (empenhada e liquidada) e com a MSC (paga), nas sondas `scripts/sondas/siconfi_rreo_dca.py` e `scripts/sondas/siconfi_msc_dca_paga.py`.

Em 05/12/2026 a receita corrente bruta (R$ 107.232.310,12), a líquida do FUNDEB (R$ 101.020.724,69), a cota-parte do ICMS (R$ 15.657.160,27) e o investimento pago (R$ 19.713.458,43) de Piçarra 2024 coincidiram ao centavo entre a DCA, o RREO (Anexos 3 e 1) e a MSC de dezembro (RN-ENT-12).

Em 26/12/2026 os impostos próprios (R$ 3.207.814,07), o IPTU (R$ 93.696,16), o ISSQN (R$ 1.356.921,71) e a cota-parte do FPM (R$ 19.095.798,58) de Piçarra 2024 coincidiram ao centavo entre a DCA, o RREO (Anexos 1 e 3) e a MSC de dezembro (RN-IND-14).
