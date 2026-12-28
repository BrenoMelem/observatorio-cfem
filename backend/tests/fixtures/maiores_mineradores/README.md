# Recortes reais dos dez maiores mineradores (RN-VPU-04)

Baixados em 28/12/2026 pela coleta `maiores-mineradores`, para os dez municípios de `data/maiores-mineradores.json`. Nenhum valor foi alterado.

| Arquivo | Origem | Recorte |
| --- | --- | --- |
| `distribuicao-recorte.csv.gz` | `CFEM_Distribuicao.csv` da ANM, Release `anm-2026-12-27-1509`, em latin-1 | os dez, Parauapebas, Canaã dos Carajás, Itatiaiuçu e Brumadinho: em 2024, todas as linhas de `Produtor` e uma por município e mês das outras modalidades; em 2023, 2025 e 2026, uma linha de `Produtor` por município e mês. Só os totais de 2024 são os reais |
| `sidra-5938.json` | SIDRA 5938, 2010 a 2023 | a resposta inteira: os dez, o Pará e o Brasil |
| `base-ibge-2010-2023-recorte.txt.gz` | base TXT do PIB dos Municípios, edição 2022–2023 | as 140 linhas dos dez, em latin-1. O teste acrescenta linhas fictícias que fecham a soma do Pará e do Brasil |
| `sidra-6579.json` | SIDRA 6579 | a resposta inteira, só com os dez |
| `censo-2022-1a-apuracao-mg-pa.zip` | Censo 2022, primeira apuração | as tabelas de Minas Gerais e do Pará, inteiras |
| `relacao-tcu-2023-recorte.xlsx` | Relação da População enviada ao TCU em 2023 (`.xls`) | o cabeçalho, os dez e Belo Horizonte, regravados em `.xlsx` |
| `siconfi-recorte.json.gz` | API do SICONFI, exercícios de 2014 e 2024 | por consulta (`rota\|município\|ano\|anexo`): da DCA I-E, as três colunas da despesa, só as funções, os totais e as subfunções 10.301 e 12.361; da DCA I-D e do RREO Anexo 1, só os investimentos; do extrato, só a entrega da DCA. Consulta fora do arquivo responde sem linhas, também as que a API tem (RREO Anexo 2 e MSC) |
