# Recortes do PIB dos Municípios do IBGE

- `sidra-5938-recorte.json`: resposta real do SIDRA (baixada em 26/12/2026, edição de dezembro de 2025)
  ao pedido de 2010 a 2023, das variáveis 37, 543, 498, 513, 517, 6575 e 525, para os 12 municípios da
  RI Carajás, o Pará (N3) e o Brasil (N1). Os valores não foram alterados; o JSON só foi regravado sem espaços. 2012 traz os quatro VAB da
  indústria negativos; 2022 e 2023 trazem só o PIB (`...` nos componentes).
- `periodos-recorte.json`: a lista real de períodos do agregado 5938, baixada em 16/12/2026. A coleta
  filtra os anos anteriores a 2010 (RN-TMP-16).
- `base-ibge-2010-2023-recorte.txt.gz`: 168 linhas da [base TXT 2010–2023, edição 2022–2023](https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/base_de_dados_2010_2023_txt.zip), baixada em 16/12/2026, para os 12 municípios da RI Carajás em 2010–2023. O recorte mantém o texto latin-1, as larguras fixas e as quebras de linha originais. O layout do IBGE indica ano na posição 1, código municipal na 47, nome na 55, PIB em mil reais na 935 e PIB per capita em reais por habitante na 954. Traz também as três atividades de maior valor adicionado, nas posições 973, 1068 e 1163. Os testes montam um ZIP com essas linhas, um layout de teste e linhas fictícias que fecham a soma dos municípios do Pará e do Brasil.
- `fonte-pib-2026-12-08-0130.tar.gz`: o `publicado.tar.gz` da Release `fonte-pib-2026-12-08-0130`, sem alteração: o parcial em produção quando `pib_municipal` passou a se chamar `pib`.
