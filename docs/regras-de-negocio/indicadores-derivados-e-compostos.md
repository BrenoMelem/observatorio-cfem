# Indicadores derivados e compostos

Regras sobre indicadores calculados pelo observatório a partir de outros (derivados) e sobre os índices publicados por terceiros que entram congelados (compostos). Legenda de status e siglas das fontes: [README](README.md).

## Indicadores compostos

| Indicador | Fonte | Estratégia | Promovível a recalculado? |
| --- | --- | --- | --- |
| Relação receita per capita × IDSC (grupos AA, AB, BA, BB) | IPEA, TD 3146 (2025) | Congelado | Sim, é candidato real |
| Barômetro da Sustentabilidade | FAPESPA | Congelado | Não |
| Ranking de competitividade | CLP | Congelado | Não |

Fonte: DECISÕES §Indicadores compostos; BLOCOS §Bloco 6.

### RN-IND-01: Compostos entram congelados, com citação e marca de promovível
- **Status:** DECIDIDA
- **Regra:** Os três indicadores compostos devem entrar congelados, com citação da fonte e do ano, e cada um deve ter no manifesto a marca de estratégia "congelado" e a marca "promovível" (sim ou não).
- **Motivo:** Congelar não é deixar de fora: o número aparece com fonte e ano; a diferença é se é uma foto, atualizada à mão a cada edição, ou um cálculo vivo. A marca impede que a ressalva se perca.
- **Exemplo:** O Barômetro da Sustentabilidade 2024 (FAPESPA) consta como congelado e não promovível.
- **Fonte:** DECISÕES §Indicadores compostos; BLOCOS §Bloco 6.
- **Relacionadas:** RN-MOD-25, RN-IND-02, RN-IND-04

### RN-IND-02: A relação do IPEA é a única candidata a recálculo
- **Status:** DECIDIDA
- **Regra:** A relação receita per capita × IDSC (IPEA, TD 3146) deve ser tratada como candidata a recalculado e só deve ser promovida depois que o SICONFI estiver rodando.
- **Motivo:** É uma classificação 2×2 simples que usa dados que o projeto já terá: receita per capita (SICONFI ÷ população) e nota do IDSC.
- **Exemplo:** Quatro quadrantes (AA, AB, BA, BB) conforme receita per capita e IDSC altos ou baixos.
- **Fonte:** DECISÕES §Indicadores compostos; BLOCOS §Bloco 6.
- **Relacionadas:** RN-IND-03, RN-FNT-04

### RN-IND-03: Corte do TD 3146
- **Status:** DECIDIDA
- **Regra:** A classificação receita per capita × IDSC segue o método do TD 3146: o corte de "alto" e "baixo" em cada eixo é a média nacional simples de 2022, isto é, R$ 6.880,37 de receita per capita e 46,925 de IDSC. Esses cortes ficam congelados em 2022: o IPEA não os atualiza, e a classificação só é comparável ao estudo para 2022. Qualquer outro ano é cálculo do projeto, deve ser identificado como tal e não é comparável ao IPEA.
- **Motivo:** Decisão do mantenedor, para que o resultado recalculado bata com o do IPEA. O corte vem da leitura do TD 3146 (média nacional simples de 2022).
- **Exemplo:** A faixa AB corresponde a receita per capita acima de R$ 6.880,37 e IDSC abaixo de 46,925.
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-IND-03.
- **Exceções:** Não foi verificado se a "receita bruta" do Finbra, usada pelo IPEA, coincide com a que o SICONFI (DCA) fornece ao projeto; o número recalculado pode divergir um pouco do do IPEA. A relação só pode ser publicada depois que o SICONFI estiver coletado. Se o projeto adotar um corte recalculado por ano, isso exige nova decisão.
- **Fonte:** DECISÃO-MANTENEDOR de 02/11/2026; IPEA, Texto para Discussão 3146 (29/07/2025); DECISÕES §Indicadores compostos, §Pré-requisitos e pendências.
- **Relacionadas:** RN-IND-02

### RN-IND-04: Barômetro e CLP ficam congelados sem previsão
- **Status:** DECIDIDA
- **Regra:** O Barômetro da Sustentabilidade e o ranking de competitividade da CLP devem ser tratados como dado que a entidade publica, e não como dado que o observatório calcula.
- **Motivo:** O Barômetro (metodologia Prescott-Allen) é pesado demais para um item anual; o ranking da CLP usa pesos proprietários, e reproduzi-lo sem a documentação completa é inviável.
- **Exemplo:** O ranking de competitividade de Canaã dos Carajás é reproduzido com citação, sem recálculo.
- **Fonte:** DECISÕES §Indicadores compostos; BLOCOS §Bloco 6.
- **Relacionadas:** RN-IND-01, RN-IND-08

### RN-IND-05: Composto ou classificação é marcado como análise derivada
- **Status:** DECIDIDA
- **Regra:** Todo indicador composto ou classificação deve ser marcado como análise derivada e não como indicador oficial contínuo, guardando o ano de referência, os cortes, o deflator e a regra de classificação. Os derivados simples (per capita e participações, como em RN-IND-09 e RN-IND-10) são séries normais, rotuladas "calculado pelo observatório a partir de" suas fontes, com numerador e denominador registrados (RN-MOD-17).
- **Motivo:** Evita que uma conclusão de estudo seja lida como série oficial.
- **Exemplo:** A relação do TD 3146 guarda o ano de referência, os cortes de receita e de IDSC e a regra de classificação.
- **Fonte:** DECISÃO-MANTENEDOR de 20/11/2026 (proposta confirmada e restrita a compostos e classificações); CONSUMO §Finanças públicas e índices (receita per capita e IDSC). Não consta em DECISÕES, BLOCOS, LAB-19/10 ou VAL-15/10.
- **Exceções:** A proposta original valia para "todo indicador composto ou derivado"; em 20/11/2026 o mantenedor restringiu a marca aos compostos e classificações.
- **Relacionadas:** RN-IND-01, RN-IND-09, RN-IND-10, RN-MOD-17

### RN-IND-06: Mineração × cobertura florestal é derivado próprio
- **Status:** DECIDIDA
- **Regra:** A área de mineração versus cobertura florestal deve ser calculada pelo observatório, por município e ano, a partir das classes de mineração e de floresta do MapBiomas, sem fonte nova.
- **Motivo:** Mostra o avanço da mineração sobre a floresta, pertinente para Canaã dos Carajás e Parauapebas, com dados que o bloco ambiental já tem.
- **Exemplo:** Mineração e floresta de Canaã dos Carajás (1502152), por ano, de 1985 a 2025.
- **Exceções:** As classes que formam "floresta", "mineração" e "área urbana" estão decididas em RN-IND-11; o denominador e o limite municipal estão em RN-IND-13.
- **Fonte:** DECISÕES §Área de mineração × cobertura florestal; BLOCOS §Bloco 5.
- **Relacionadas:** RN-IND-11, RN-TMP-07

### RN-IND-07: Denominador do emprego formal como proporção da população
- **Status:** DECIDIDA
- **Regra:** O emprego formal é publicado como dois indicadores separados, sem misturar os denominadores: (1) emprego formal ÷ população total, com a estimativa anual de população do IBGE, em toda a série; e (2) emprego formal ÷ população em idade ativa, de 15 a 64 anos, pelo Censo 2022, só para 2022. A mesma regra vale para todos os territórios. A idade ativa de outros anos fica fora até haver uma fonte decidida.
- **Motivo:** O mantenedor orientou, em 27/10/2026, incluir a população em idade ativa. A estimativa anual do IBGE traz só o total por município, e o Censo 2022 traz a população por idade. Dois indicadores atendem à orientação sem deixar a série anual vazia, no mesmo padrão de RN-IND-09 e RN-IND-12.
- **Exemplo:** A RAIS mede vínculos formais (estoque). Pelo Censo 2022, Canaã dos Carajás tem 77.079 habitantes, dos quais 53.714 (69,7%) têm de 15 a 64 anos (consulta ao SIDRA, tabela 9514, em 02/11/2026). Na RI Carajás são 526.378 de 763.106 (69,0%).
- **Exceções:** O Censo e a estimativa anual não se misturam numa mesma série sem identificar a origem (RN-MOD-13); a população total de 2022 do Censo difere da estimativa anual, e o indicador (2) usa a do Censo. O indicador (2) não existe para os demais anos. Estimativas por idade do Ministério da Saúde (DATASUS) não foram adotadas: não foram verificadas e, segundo a documentação do pacote brpop e a nota técnica do PROADESS, a divisão por idade de 2016 a 2020 extrapola a distribuição de 2015. Não foi verificado se o Censo 2010 serve de segundo ponto. Não foi decidido o nome final de cada indicador no manifesto.
- **Fonte:** DECISÃO-MANTENEDOR de 02/11/2026 (faixa de 15 a 64 anos e dois indicadores); DECISÃO-MANTENEDOR de 27/10/2026 (orientação de usar a população em idade ativa); BLOCOS §Bloco 4 (04/10/2026, última edição 20/10/2026); PLANO §Bloco 2 (30/09/2026); CONSUMO §Economia e mercado de trabalho (02/10/2026); consulta ao SIDRA em 02/11/2026.
- **Relacionadas:** RN-MOD-13, RN-MOD-16, RN-MOD-17, RN-IND-12

### RN-IND-08: Não recalcular o Barômetro sem reproduzir o método
- **Status:** PROPOSTA
- **Regra:** O Barômetro da Sustentabilidade não deve ser recalculado nem atualizado sem reproduzir o método, com fórmula, edição, componentes e valores ausentes.
- **Motivo:** Um recálculo parcial gera um número que a FAPESPA não publicou.
- **Exemplo:** O Barômetro 2024 entra como publicado pela FAPESPA.
- **Fonte:** CONSUMO §Finanças públicas e índices (Barômetro da Sustentabilidade 2024). Não consta em DECISÕES, BLOCOS, LAB-19/10 ou VAL-15/10.
- **Relacionadas:** RN-IND-04

### RN-IND-09: PIB per capita e participação da RI no PIB são dois indicadores
- **Status:** DECIDIDA
- **Regra:** O indicador "% PIB RI-Carajás per capita" do Bloco 2 deve ser separado em indicadores derivados: o PIB per capita (`pib_per_capita`, "PIB per capita", PIB municipal ÷ população do mesmo ano) e a participação da RI Carajás no PIB, calculada nas duas bases, como dois indicadores no manifesto: `participacao_pib_para` ("Participação da RI Carajás no PIB do Pará") e `participacao_pib_brasil` ("Participação da RI Carajás no PIB do Brasil"). A participação é a soma do PIB dos 12 municípios dividida pelo PIB da base (RN-MOD-18), com todos os valores do mesmo ano; o PIB do Pará e o do Brasil saem do mesmo agregado do SIDRA, nos níveis UF e Brasil. Desde 15/12/2026, o PIB do Pará e o do Brasil são publicados como observações do indicador `pib`, nos níveis territoriais `estado` e `pais` (RN-MOD-03), e as duas participações são calculadas sobre eles; num ano em que falte o PIB de algum dos 12 municípios, a participação fica ausente (RN-TER-02).
- **Motivo:** O nome original mistura porcentagem e per capita; a fórmula de BLOCOS ("PIB ÷ população") corresponde ao PIB per capita, e CONSUMO lista os dois itens separados.
- **Exemplo:** CONSUMO lista "PIB per capita e participação da RI Carajás" como dois itens.
- **Exceções:** O PIB per capita é o valor oficial calculado pelo IBGE na base do PIB dos Municípios (2010 a 2023), e não uma divisão feita pelo observatório (decisão de 09/12/2026). Nessa base, o IBGE usa a estimativa de população nos anos anteriores a 2022, o Censo 2022 em 2022 e, em 2023, a relação censitária com referência em 01/07/2022, ajustada a mudanças de limites. O ponto de 2023 sai com a ressalva explícita de que a população de referência é de 2022, sem rotular a relação censitária como estimativa de 2023, e cada ponto traz a edição e o método (RN-MOD-13, RN-MOD-17). A RN-IND-12 segue o mesmo critério nos demais indicadores por habitante (decisão de 15/12/2026). BLOCOS ainda traz um só indicador no Bloco 2 e precisa ser atualizado.
- **Exceção de 26/12/2026 (DECISÃO-MANTENEDOR), PIB per capita da RI Carajás:** o IBGE não publica esse valor para a RI. O observatório o calcula pela soma do PIB dos 12 municípios dividida pela soma da população deles no mesmo ano (RN-MOD-18), com o rótulo "calculado pelo observatório". A população é a da RN-IND-12. O ano em que falte o PIB ou a população de algum dos 12 fica ausente (RN-TER-02). Os municípios continuam com o valor oficial do IBGE.
- **Exceção de 28/12/2026 (DECISÃO-MANTENEDOR), PIB per capita do Brasil:** para comparar com as linhas dos municípios, da RI e dos maiores mineradores (RN-TER-09), o observatório calcula o PIB do Brasil dividido pela população do Brasil no mesmo ano (RN-MOD-18), com o rótulo "calculado pelo observatório". A população é a da RN-IND-12, a mesma das outras linhas, e não a projeção revista que o IBGE usa nas Contas Nacionais. O ano sem população do Brasil fica ausente. A conferência é informativa (decisão da mesma data, RN-VPU-07): o ano em que o total do Brasil no SIDRA não é igual à soma dos municípios da tabela oficial, como 2012, é publicado com a marca "divergente". A população do Brasil, publicada em indicadores próprios (RN-IND-12), continua em trava. Ver as [Notas de evidência](#notas-de-evidência).
- **Fonte:** DECISÃO-MANTENEDOR de 27/10/2026 (dois indicadores), de 11/11/2026 (bases Pará e Brasil; nomes no manifesto) de 09/12/2026 (PIB per capita oficial do IBGE, com ressalva em 2023; [registro](../registros/fontes-dinamica-economica-2026-12-09.md)) de 15/12/2026 (PIB do Pará e do Brasil publicados nos níveis `estado` e `pais`) e de 28/12/2026 (PIB per capita do Brasil); BLOCOS §Bloco 2; PLANO §Bloco 2; CONSUMO §Economia e mercado de trabalho.
- **Relacionadas:** RN-MOD-17, RN-IND-10, RN-IND-12

### RN-IND-10: CFEM per capita e comparação com mineradores são derivados
- **Status:** DECIDIDA
- **Regra:** A CFEM per capita (CFEM ÷ população) e a comparação com outros municípios mineradores devem ser derivadas das fontes já existentes e não devem ter fonte própria.
- **Motivo:** Evita fonte nova para algo que se calcula do arquivo nacional da ANM e da população.
- **Exemplo:** A comparação usa o mesmo arquivo nacional de distribuição, com os N maiores recebedores como padrão.
- **Exceções:** Qual CFEM e qual população entram na razão está decidido em RN-IND-12.
- **Comparação dos valores por habitante (DECISÃO-MANTENEDOR de 28/12/2026):** o PIB per capita, o investimento pago por habitante e a despesa por função por habitante são comparados também com o grupo dos maiores mineradores (RN-TER-09), pela razão das somas (RN-MOD-18). Os valores saem das fontes já usadas, consultadas também para os municípios do grupo.
- **Fonte:** BLOCOS §Bloco 3 (tabela: CFEM per capita e comparação); DECISÃO-MANTENEDOR de 28/12/2026 (valores por habitante).
- **Relacionadas:** RN-TER-09, RN-MOD-17, RN-MOD-18, RN-IND-12

### RN-IND-11: Definição das classes de uso do solo
- **Status:** DECIDIDA
- **Regra:** Na Coleção 11 do MapBiomas, "floresta" é o grupo 1 inteiro (classes 3, 4, 5, 6, 7 e 49), "mineração" é a classe 30 e "área urbana" é a classe 24. A classe 7 (savana alagada) é beta e deve ser registrada como tal. O denominador e o limite municipal estão em RN-IND-13.
- **Motivo:** Segue a hierarquia oficial da legenda. A silvicultura (classe 9) fica fora de "floresta", pois pertence ao grupo Agropecuária.
- **Exemplo:** A Coleção 11 do MapBiomas classifica o uso do solo em classes numeradas por ano, de 1985 a 2025; a legenda de 13/08/2026 lista 1 Floresta, com 3 Formação Florestal, 4 Formação Savânica, 5 Mangue, 6 Floresta Alagável, 7 Savana Alagada (beta) e 49 Restinga Arbórea; 24 Área Urbanizada; 30 Mineração. Reproduzido em 30/10/2026: PDF de códigos da legenda da Coleção 11, publicado pelo MapBiomas.
- **Exceções:** Os códigos valem para a Coleção 11; uma coleção nova pode mudar a legenda e deve ser conferida (RN-TMP-06).
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; MapBiomas, "Códigos das classes da legenda da Coleção 11" (13/08/2026); CONSUMO §Meio ambiente e saneamento; BLOCOS §Bloco 5.
- **Relacionadas:** RN-IND-06, RN-IND-13, RN-TMP-06

### RN-IND-12: Qual CFEM e qual população no per capita
- **Status:** DECIDIDA
- **Regra:** A CFEM per capita é publicada como dois indicadores separados: um com a CFEM arrecadada e outro com a CFEM recebida, sem somar nem misturar (RN-CFE-02). O denominador de ambos é a estimativa anual de população do IBGE. A despesa por função e o investimento por habitante usam o mesmo denominador (decisão de 15/12/2026). Nos anos sem estimativa municipal do IBGE, o denominador destes indicadores é o que o IBGE usa no PIB per capita: em 2022, a população do Censo 2022; em 2023, a relação da população dos municípios publicada pelo IBGE para o TCU, com referência em 01/07/2022. Cada ponto identifica a população usada (estimativa, Censo ou relação censitária) e a quebra metodológica, como pede a RN-MOD-13.
- **Motivo:** CFEM arrecadada e recebida são medidas distintas e respondem a perguntas diferentes: o que a extração gerou por morador e o que a prefeitura recebeu por morador. A estimativa existe para todo ano e combina com a CFEM anual; o Censo não se mistura com a estimativa (RN-MOD-13).
- **Exemplo:** A população estimada de 2025 de Parauapebas foi 305.771 pessoas (agregado 6579, variável 9324) (transcrito do relatório VAL-15/10, não conferido no JSON).
- **Exceções:** A redação de 30/10/2026 dizia que, nos anos de Censo, a série seguia identificada como estimativa, sem trocar de fonte no meio. Como o IBGE não publicou estimativa municipal de 2022 nem de 2023, o mantenedor decidiu em 15/12/2026 completar esses dois anos com o Censo 2022 e a relação censitária, marcados ponto a ponto (Regra, acima), para a CFEM per capita, a despesa por função e o investimento por habitante, em coerência com o PIB per capita oficial (RN-IND-09). Os nomes no manifesto seguem o padrão do indicador de origem com o sufixo `_por_habitante`, apresentado ao mantenedor em 26/12/2026 sem objeção: `cfem_arrecadada_por_habitante`, `cfem_recebida_por_habitante`, `despesa_funcao_empenhada_por_habitante`, `despesa_funcao_liquidada_por_habitante`, `despesa_funcao_paga_por_habitante` e `investimento_pago_por_habitante`. O denominador de 2022 e 2023 é publicado também como indicador próprio, `populacao_censitaria`, separado da estimativa (RN-MOD-13); nome confirmado pelo mantenedor em 30/12/2026. A população de 2022 é a da primeira apuração do Censo (28/06/2023), a que reproduz o PIB per capita oficial (ver Notas de evidência).
- **População do Brasil (DECISÃO-MANTENEDOR de 30/12/2026):** o total do país fica em dois indicadores próprios, separados dos municipais: `populacao_estimada_brasil` (a estimativa) e `populacao_censitaria_brasil` (2022 e 2023). Censo e estimativa continuam separados (RN-MOD-13).
- **Exceção de 28/11/2026 (DECISÃO-MANTENEDOR):** na comparação do gasto da CFEM declarado pelo município (RN-CFE-24), o valor por habitante usa a população do cadastro do SICONFI que vem na DCA do mesmo município e ano, e não a estimativa do IBGE, porque a comparação abrange os 144 municípios do Pará e o produto não coleta a população do IBGE deles. A CFEM per capita desta regra continua com a estimativa do IBGE. Em 30/11/2026 (DECISÃO-MANTENEDOR), medida a diferença, a exceção foi mantida, com a limitação declarada no manifesto dos indicadores por habitante da comparação: a população da DCA é a estimativa do IBGE do ano anterior até 2022, repete a de 2022 em 2023 e, desde 2024, é um valor de origem não identificada (ver Notas de evidência). Em 05/12/2026 (DECISÃO-MANTENEDOR), seguindo o notebook `scripts/financas/cfem_siconfi_municipios.ipynb`: se a DCA do ano não trouxer a população, vale a da DCA do ano mais próximo e, se faltar de novo, a do cadastro de entes do SICONFI.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026, de 28/11/2026 (exceção da comparação do gasto da CFEM), de 05/12/2026 (população substituta), de 15/12/2026 (despesa por função e investimento por habitante; 2022 e 2023 pelo Censo e pela relação censitária) e de 30/12/2026 (população do Brasil em indicadores próprios); IBGE, notas técnicas do PIB dos Municípios 2022–2023 e calendário das estimativas, consultados em 09/12/2026 ([registro](../registros/fontes-dinamica-economica-2026-12-09.md)); BLOCOS §Bloco 3; RN-CFE-02 e RN-MOD-13 (restrições aplicáveis); padrão dos nomes apresentado ao mantenedor em 26/12/2026, sem objeção.
- **Relacionadas:** RN-IND-09, RN-IND-10, RN-CFE-02, RN-MOD-13, RN-ENT-12

### RN-IND-13: Denominador e limite municipal do uso do solo
- **Status:** DECIDIDA
- **Regra:** As porcentagens de uso do solo têm como denominador a área total do município, isto é, a soma de todas as classes mapeadas dentro do limite municipal. O limite municipal é a malha que o MapBiomas usa na Coleção 11, e a edição exata deve ser registrada na proveniência (RN-MOD-02).
- **Motivo:** Decisão do mantenedor: o total mapeado é simples e comparável entre municípios e anos, e a malha do MapBiomas mantém os números compatíveis com as estatísticas publicadas.
- **Exemplo:** A porcentagem de área urbana de Canaã dos Carajás em um ano é a área da classe de área urbana dividida pela soma de todas as classes do município nesse ano.
- **Exceções:** Essa área pode diferir levemente da área territorial oficial do IBGE. As classes que formam "floresta", "mineração" e "área urbana" estão em RN-IND-11. A edição da malha ainda não foi conferida.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; CONSUMO §Meio ambiente e saneamento; BLOCOS §Bloco 5.
- **Relacionadas:** RN-IND-11, RN-FNT-13, RN-TMP-07

### RN-IND-14: Impostos próprios e a proporção da receita corrente e do PIB
- **Status:** DECIDIDA
- **Regra:** Da receita que cada município declara na DCA do SICONFI, Anexo I-C, são publicados em reais, por município e ano, desde 2013: os impostos próprios (o grupo "Impostos": IPTU, ISSQN, ITBI e o imposto de renda retido na fonte pelo município), o IPTU, o ISSQN e a cota-parte do Fundo de Participação dos Municípios (FPM), com a cota mensal e as cotas extras de 1%. Vale a receita bruta realizada, antes das deduções. Com eles saem duas proporções, em percentual: os impostos próprios sobre a receita corrente bruta (RN-ENT-12) e os impostos próprios sobre o PIB a preços correntes do mesmo ano (RN-FNT-02).
  - **Códigos de cada período:** impostos 1.1.1.0.00.00.00 (até 2017) e 1.1.1.0.00.0.0 (desde 2018); IPTU 1.1.1.2.02.00.00 (até 2017), 1.1.1.8.01.1.0 (2018 a 2021) e 1.1.1.2.50.0.0 (desde 2022); ISSQN 1.1.1.3.05.00.00, 1.1.1.8.02.3.0 e 1.1.1.4.51.1.0, nos mesmos períodos; FPM 1.7.2.1.01.02.00 (até 2017), a soma de 1.7.1.8.01.2.0, 1.7.1.8.01.3.0 e 1.7.1.8.01.4.0 (2018 a 2021, porque a conta que as reúne inclui outros repasses, como o ITR) e 1.7.1.1.51.0.0 (desde 2022). Cada valor guarda o código usado no ano, e o ano em que ele muda leva a marca "mudança na classificação contábil do Tesouro".
  - **SUS e FUNDEB (28/12/2026):** na composição da receita corrente, os dois saem de `demais` e viram itens próprios, cada um a soma das suas transferências correntes: o SUS, as da União mais as do Estado; o FUNDEB, as do fundo mais a complementação da União. Cada valor informa as contas da DCA que usou.
    - **SUS:** 1.7.2.1.33.00.00 (União) e 1.7.2.2.33.00.00 (Estado) até 2017; 1.7.1.8.03.0.0 (União) e 1.7.2.8.03.0.0 (Estado) de 2018 a 2021, com a 1.7.1.8.04.0.0 (bloco de investimentos do SUS, da União) de 2019 a 2021, porque em 2018 esse código era o da assistência social; 1.7.1.3.00.0.0 (União) e 1.7.2.3.00.0.0 (Estado) desde 2022.
    - **FUNDEB:** 1.7.2.4.01.00.00 (fundo) e 1.7.2.4.02.00.00 (complementação) até 2017; 1.7.5.8.01.0.0 em 2018, ano em que a complementação não tem conta própria e já vem nela; 1.7.5.8.01.0.0 e 1.7.1.8.09.0.0 (complementação) de 2019 a 2021; 1.7.5.1.00.0.0 e 1.7.1.5.00.0.0 desde 2022.
    - **Fora da soma:** as transferências de capital, porque a composição é da receita corrente, e os convênios do SUS, que não são transferências regulares do sistema; os convênios correntes continuam em `demais`.
  - **CFEM na composição (28/12/2026):** de 2013 a 2018 a composição sai sem a CFEM declarada e, por isso, sem o item das demais receitas. O peso da CFEM declarada na DCA nesses anos é um indicador à parte (RN-CFE-24).
  - **Mineradores do Pará (DECISÃO-MANTENEDOR de 28/12/2026):** a composição da receita corrente sai também para os mineradores do Pará da RN-TER-09, sem Parauapebas e Canaã dos Carajás (8 municípios), desde 2013. Só a linha do grupo é publicada.
    - **Conta (DECISÃO-MANTENEDOR de 30/12/2026):** a da RI, soma de cada parte nos 8 dividida pela soma da receita corrente bruta dos 8 (RN-MOD-18), e não a média dos percentuais.
    - **Conferência (DECISÃO-MANTENEDOR de 30/12/2026):** a receita dos 6 municípios de fora da RI não é comparada com o RREO. A linha do grupo leva a pior marca das partes e, por isso, nunca sai como "conferido".
    - **Retificação (DECISÃO-MANTENEDOR de 30/12/2026):** a conta corrigida por um desses 6 entra na coleta seguinte, sem provocar uma coleta.
  - **Conferência:** informativa (RN-VPU-07). A referência é o RREO do 6º bimestre (Anexo 1 nos impostos, Anexo 3 no IPTU, no ISSQN e no FPM) e, sem ele, de 2019 em diante, a MSC de dezembro. O valor sai sempre, marcado `conferido` quando difere da referência em até R$ 1 ou 0,5% dela, o maior dos dois, `divergente` acima disso, ou `sem referência`. A proporção da receita só é `conferido` quando os dois lados são, e é `divergente` quando um deles é; a do PIB repete a marca dos impostos.
  - **RI e Pará:** as proporções são a razão das somas (RN-MOD-18) dos municípios que têm os dois valores no ano, com aviso quando faltar algum. O Pará, no nível territorial `estado`, é a soma dos seus municípios com DCA, com o número dos que faltam no aviso, e não a receita do governo do Estado.
  - **Ausências:** só anos encerrados. Município sem DCA, ou sem a linha do imposto na DCA, fica ausente, nunca zero (RN-MOD-10). No SUS e no FUNDEB, a conta obrigatória é a da União e a do fundo: sem ela o item fica ausente; sem a outra, o valor sai com a parte que existe e o aviso diz qual conta faltou. A proporção do PIB vai até o último ano com PIB municipal.
- **Motivo:** Mostra quanto o município depende de arrecadação própria e quanto de repasses. As duas proporções medem coisas diferentes: a parte dos impostos no orçamento e o esforço de arrecadação diante do tamanho da economia.
- **Exemplo:** Em 2023, Parauapebas declarou R$ 399.008.982,49 de impostos próprios, R$ 7.347.748,89 de IPTU e R$ 252.034.917,68 de ISSQN: 14,28% da receita corrente bruta (R$ 2.794.673.090,41) e 1,51% do PIB (R$ 26.421.067 mil). Canaã dos Carajás declarou R$ 231.090.934,09 de impostos: 11,74% da receita corrente bruta (R$ 1.968.647.258,58) e 1,39% do PIB (R$ 16.621.560 mil) (reproduzido em 26/12/2026: API do SICONFI e SIDRA 5938).
- **Exceções:** (1) A proporção do PIB do Pará só sai no ano em que todos os municípios do Estado têm DCA, porque o PIB do Estado inclui os que faltam e a razão sairia menor do que é (escolha da implementação de 26/12/2026, confirmada pelo mantenedor em 30/12/2026; com os dados desta data, 2021 a 2023). (2) Os números do protótipo `obcefem` diferem e não são ajustados; ver as [Notas de evidência](#notas-de-evidência). (3) No SUS e no FUNDEB, escolhas da implementação de 28/12/2026 confirmadas pelo mantenedor em 30/12/2026: a conta obrigatória e o aviso da que falta; a inclusão da 1.7.1.8.04.0.0 no SUS; e, de 2019 a 2021, a soma da conta "Outras Transferências Multigovernamentais" (1.7.5.8.99.0.0) ao FUNDEB, com aviso, só quando o município não tem a conta da complementação (Marabá, nos três anos; ver as notas de evidência). A conferência informativa dos dois foi decidida em 28/12/2026 (RN-VPU-07): o RREO Anexo 3 no FUNDEB; no SUS, só a MSC, porque a API não tem linha comparável no RREO.
- **Fonte:** DECISÃO-MANTENEDOR de 26/12/2026 (indicadores, modo informativo, RI e Pará pela razão das somas com aviso); DECISÃO-MANTENEDOR de 28/12/2026 (SUS e FUNDEB como dois itens somados, com as contas usadas, fora de `demais`; CFEM de antes de 2019 fora da composição; composição dos mineradores do Pará desde 2013); DECISÃO-MANTENEDOR de 30/12/2026 (conta, conferência e retificação dos mineradores do Pará; conta obrigatória, bloco de investimentos do SUS e complementação de Marabá; proporção do PIB do Pará só com todos os municípios).
- **Relacionadas:** RN-ENT-12, RN-TER-09, RN-VPU-07, RN-MOD-03, RN-MOD-10, RN-MOD-17, RN-MOD-18, RN-FNT-02, RN-FNT-04, RN-IND-05

## Notas de evidência

Evidência datada que sustenta ou qualifica as regras acima. Cada nota é o texto original, movido sem alteração das regras; nenhuma delas muda o status da regra. Ordem: a das regras.

#### RN-IND-03: Corte do TD 3146

- **Evidência de 02/11/2026 (leitura do TD 3146, baixado do repositório do IPEA):** o Texto para Discussão 3146, "Capacidade fiscal e desenvolvimento no território: bases para a articulação federativa" (Mendes, Vasconcellos, Colombo, Araujo e Arantes; IPEA; 29/07/2025; DOI 10.38116/td3146-port), classifica os municípios comparando a receita bruta per capita (Finbra/STN) e o IDSC-BR, ambos de 2022, com as **médias nacionais**: receita per capita de R$ 6.880,37 e IDSC de 46,925. Acima da média é "alto" e abaixo é "baixo"; os grupos são AA, BB, AB e BA. Na tabela 7 a média é identificada como média simples entre os municípios (os grupos AA e BB têm receita média de R$ 10.772,76 e R$ 4.869,36). O estudo observa que a média brasileira do IDSC (46,9) é "baixa" na escala original do índice (40 a 49,99). Não encontrei no texto menção a atualização do estudo nem a repetir a classificação em outros anos; qualquer outro ano seria cálculo do projeto. Ficam por decidir: se os cortes de 2022 são congelados ou se a média nacional é recalculada a cada ano, e se a "receita bruta" do Finbra coincide com o que o SICONFI (DCA) fornece para o projeto (não verificado). O método de Jenks citado no estudo serve a outra parte do estudo e não foi usado como corte dos quatro grupos, segundo o que li (não conferi todas as ocorrências).

#### RN-IND-09: PIB per capita e participação da RI no PIB são dois indicadores

- **Evidência de 28/12/2026 (PIB per capita do Brasil; [registro](../registros/pib-per-capita-brasil-2026-12-28.md)):** com a população da RN-IND-12, o PIB per capita do Brasil de 2023 é R$ 53.886,67, igual ao que o IBGE publica na apresentação do PIB dos Municípios de 2023. As Contas Nacionais (SIDRA 6784) trazem R$ 51.693,92 no mesmo ano, com o mesmo PIB e outra população, a projeção revista. A diferença é de +2,0% em 2011, de -0,9% a -1,5% de 2013 a 2021, de +3,8% em 2022 e de +4,2% em 2023. A população implícita na base do PIB dos Municípios, somada em todos os municípios, difere da usada em até 2 pessoas em 2011 e de 2015 a 2023, e em cerca de 30 mil (0,015%) em 2013 e 2014.
- **Evidência de 28/12/2026 (população do Brasil no SIDRA 6579):** em 2004, 2008, 2009 e 2012, o total do Brasil difere da soma dos municípios da tabela oficial. Em 2012 são 193.904.015 pessoas no total do SIDRA e 193.946.886 na soma dos municípios, tanto no SIDRA quanto na tabela enviada ao TCU.

#### RN-IND-12: Qual CFEM e qual população no per capita

- **Evidência de 30/11/2026 (população da DCA × estimativa do IBGE; reproduzido com `uv run python -m scripts.sondas.populacao_siconfi_ibge --anos 2019-2025`, que consulta a DCA, Anexo I-C, de cada município do Pará e ano, a SIDRA 6579/9324 e o Censo 2022 na SIDRA 4709/93; saída em `output/sonda-populacao-siconfi-ibge.json`, fora do Git):** o campo `populacao` da DCA veio em 132 a 144 dos 144 municípios por ano. De 2019 a 2022 ele é igual, em todos os municípios, à estimativa do IBGE do ano anterior (143, 143, 144 e 144 iguais); em 2023 repete o valor de 2022 (o IBGE não publicou estimativa municipal de 2022 nem de 2023 na tabela 6579). Contra a estimativa do mesmo ano, a diferença absoluta mediana é de 0,93% a 0,98% de 2019 a 2021 (máxima de 9,2%). Em 2024 e 2025 a DCA traz o mesmo número nos dois anos, que não é a estimativa de nenhum ano nem o Censo 2022 (contra o Censo, 2 iguais e mediana de 2,3%); contra a estimativa do mesmo ano, a mediana é de 5,7% (2024, 140 municípios) e 5,9% (2025, 132), com máxima de 46%. Exemplos de 2024: Ulianópolis 56.562 na DCA e 39.576 no IBGE (+42,9%); Santana do Araguaia 44.526 e 31.683 (+40,5%); Rondon do Pará 35.182 e 56.593 (−37,8%). Parauapebas tem 271.577 na DCA em 2024 e 2025. A origem do número de 2024 e 2025 (talvez a prévia do Censo de dez/2022) não foi conferida. Base da decisão de 30/11/2026 de manter a exceção.
- **Evidência de 26/12/2026 (qual população do Censo 2022; [registro](../registros/populacao-2026-12-26.md)):** o IBGE divulgou duas apurações municipais do Censo 2022, em 28/06/2023 e em 27/10/2023. Nos 12 municípios da RI elas diferem em três: Marabá (266.536 e 266.533), Parauapebas (266.424 e 267.836) e São João do Araguaia (13.465 e 13.664). A população implícita na base oficial do PIB dos Municípios (PIB ÷ PIB per capita) é a da primeira apuração em 2022 e a da relação enviada ao TCU em 2023, nos 12 municípios em cada ano. A relação de 2023 traz os valores da segunda apuração. A regra cita 01/07/2022 como referência da relação; fontes secundárias citam 01/08/2022 para o Censo, o que não foi conferido num documento do IBGE, e o produto escreve só "referência de 2022".

#### RN-IND-14: Impostos próprios e a proporção da receita corrente e do PIB

- **Evidência de 26/12/2026 (diferença para o protótipo `obcefem`).** O protótipo mostra os impostos em 2,8% do PIB em Parauapebas e 1,5% em Canaã dos Carajás; em 3,5% do PIB e 13% da receita na RI; e em 8,7% do PIB e 49% da receita no Pará. Com a DCA de 2023 e o PIB do IBGE saem 1,51% e 1,39% do PIB; na RI, 1,64% do PIB e 12,95% da receita corrente bruta; no Pará, 11,73% da receita corrente bruta dos seus 144 municípios. A receita da RI coincide com a do protótipo; o PIB, não. No Pará, os números do protótipo sugerem as finanças do governo do Estado (com o ICMS), e não a soma dos municípios; é hipótese, não confirmada, porque a fonte do protótipo não foi localizada. A regra não foi ajustada a esses números.
- **Evidência de 28/12/2026 (contas do SUS e do FUNDEB; respostas da API guardadas na Release `fonte-siconfi-2026-12-10-0314`, 12 municípios, 2013 a 2025, 144 município-anos com DCA; [registro](../registros/sus-fundeb-2026-12-28.md)).** Em Marabá, de 2019 a 2021, a DCA não tem a conta da complementação e tem R$ 98,6 milhões, R$ 70,3 milhões e R$ 101,8 milhões em "Outras Transferências Multigovernamentais" (1.7.5.8.99.0.0). São a complementação: em 2019 e 2020 a linha "Transferências do FUNDEB" do RREO Anexo 3 é a soma das duas contas; em 2019 a MSC as registra nas fontes de recursos 1114 e 1115, na proporção de 60% e 40%, e em 2021 na 1112, a mesma do fundo (em 2020, na 1001, de recursos ordinários); e a razão para a conta do fundo (0,85 em 2019) é a mediana dos municípios do Pará que declaram a complementação (0,85). Em 2021 o RREO de Marabá traz só a conta do fundo, e o valor sai `divergente`. Em 2014, Parauapebas tem R$ 4,1 milhões na conta equivalente (1.7.2.4.99.00.00) além da complementação; sem referência naquele ano, ela fica fora da soma. Em 2018, a conta 1.7.5.8.01.0.0 coincide com a linha do FUNDEB no RREO dos 11 municípios que o têm. Bom Jesus do Tocantins lança quase todo o SUS como transferência de capital de 2019 a 2021 (R$ 6,0 milhões, R$ 7,2 milhões e R$ 9,1 milhões): na receita corrente não declara nada em 2019, R$ 3,6 milhões em 2020 e R$ 0,3 milhão em 2021, e por isso o item fica ausente em 2019 e baixo em 2021.
