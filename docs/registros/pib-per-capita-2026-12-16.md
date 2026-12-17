# PIB per capita oficial da RI Carajás em 16/12/2026

O recorte da edição 2022–2023 do PIB dos Municípios contém 168 valores oficiais, com os 12 municípios da RI Carajás em todos os anos de 2010 a 2023. A unidade é real por habitante a preços correntes. O ZIP do TXT conferido tem SHA-256 `1179047b0bcc527a776f5479a534a4b2d99d362491331b0f6b465871f9164090`. [Base oficial do IBGE](https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/base_de_dados_2010_2023_txt.zip)

| Município | Código IBGE | PIB per capita de 2023 |
| --- | --- | ---: |
| Canaã dos Carajás | 1502152 | R$ 215.643,17 |
| Parauapebas | 1505536 | R$ 98.646,44 |

O PIB é de 2023. A população que o IBGE usou nesse ponto tem referência em 2022 e vem da relação enviada ao TCU em 2023 com atualização de limites territoriais. Em 2022, a fonte usou a primeira apuração do Censo. De 2011 a 2021, usou as estimativas populacionais municipais. O TXT contém os valores do PIB e do PIB per capita. [Notas técnicas do IBGE](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102250_notas_tecnicas.pdf)

Em 2010, o PIB dividido pela população dos primeiros resultados do Censo Demográfico 2010 reproduz o valor publicado ao centavo nos 12 municípios. Conferência de 17/12/2026. [Primeiros resultados do Censo 2010 no Pará](https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/resultados/tabelas_pdf/total_populacao_para.pdf)

## Conferência e demo

1. Extraímos as observações por código IBGE e ano, sem chaves repetidas, e conferimos os valores em decimal com centavos. Comparamos também o PIB nominal do TXT com a variável 37 do SIDRA 5938 nos 168 pares. O maior desvio foi de 0,499 mil reais em Palestina do Pará em 2014, dentro da tolerância de 0,5 mil reais do arredondamento.
2. Rodamos a coleta e a validação com as respostas oficiais e a parcial anterior do PIB. A coleta aprovou e a segunda execução com as mesmas entradas retornou `sem_mudanca`.
3. Montamos localmente o pacote com a nova parcial do PIB e as Releases `fonte-cfem-2026-12-16-1512`, `fonte-siconfi-2026-12-10-0314` e `fonte-pinksheet-2026-12-08-0130`. A montagem resultou em 50 indicadores e 56 arquivos conferidos com o manifesto.
4. A API local respondeu `pronto` em `/saude`. As rotas econômica JSON e CSV retornaram os 168 valores iguais ao TXT, com unidade, edição e ressalva populacional. A [planilha da reunião de 17/12/2026](https://docs.google.com/spreadsheets/d/17OhXY_dxBG1qFYXhL5zd1rqZ_MQMsxi7GFufljsMiDE/edit) usa o mesmo recorte.

Para reproduzir a coleta, a montagem e a consulta, siga o [guia do pipeline](../guias/pipeline-pib.md). O pacote oficial depende de uma versão da `main` cujo manifesto inclua `pib_per_capita`, pois o workflow de montagem verifica as definições dos indicadores de cada parcial antes de gravar uma nova versão.
