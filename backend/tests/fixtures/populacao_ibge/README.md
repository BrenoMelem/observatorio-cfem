# Recortes da população do IBGE

Baixados do SIDRA e do FTP do IBGE em 26/12/2026. Nenhum valor foi alterado.

- `periodos.json` e `sidra-6579.json`: respostas reais e inteiras do agregado 6579 (variável 9324) para os 12
  municípios, com os 22 anos.
- `2001-UF_Municipio.zip`, `2011-tab_Municipios_TCU.zip`, `POP2026_20261029.xlsx` e
  `POP_TCU_2023_Municipios_POP2022_Malha2023.xls`: as planilhas de `Estimativas_<ano>/` e da relação de 2023, regravadas
  só com o título, o cabeçalho, uma linha de RO, uma do RS e as linhas dos 12 municípios. A de 2001 traz o código do
  município sem o dígito verificador e a grafia "Eldorado dos Carajás".
- `censo-2022-1a-apuracao-pa.zip`: só as planilhas do Pará e do Brasil (`tabela_2_1_PA.xlsx` e `tabela_2_1_BR_GR_UF.xlsx`,
  inteiras) do zip da primeira apuração do Censo 2022.
- `sidra-6579-brasil.json` e `POP_TCU_2023_Brasil_e_UFs_POP2022_Malha2023.xls`: a estimativa no nível do Brasil e a tabela do
  Brasil e das UFs da relação de 2023, inteiras, baixadas em 28/12/2026.
- `ftp-2026.html`: as linhas de arquivos da listagem de `Estimativas_2026/`.

O recorte da base do PIB, que confere os denominadores de 2022 e 2023, é o de `../pib_ibge/`.
