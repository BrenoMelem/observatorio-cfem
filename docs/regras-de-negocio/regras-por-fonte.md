# Regras por fonte

Regras e ressalvas específicas de uma fonte. As regras gerais de acesso, procedência e credenciais estão em [consumo-de-fontes.md](consumo-de-fontes.md). Legenda de status e siglas das fontes: [README](README.md).

Os códigos de agregado, de série e de tabela que aparecem aqui são identificadores citados nas fontes de decisão e fazem parte da regra.

### RN-FNT-01: População estimada pelo IBGE SIDRA
- **Status:** DECIDIDA
- **Regra:** A população anual deve ser obtida do IBGE SIDRA, agregado 6579 (estimativas), com a variável e a unidade fixadas, e não deve ser misturada com o Censo.
- **Motivo:** É a fonte primária por API, não exige credencial e prova a arquitetura inteira por ser o primeiro indicador ponta a ponta.
- **Exemplo:** Estimativa de 2025, variável 9324, unidade pessoas: Canaã dos Carajás 89.524 e Parauapebas 305.771; os 12 municípios retornaram valor (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: API do IBGE).
- **Exceções:** Cada nova edição deve ser comparada com tabela publicada pelo IBGE antes de alimentar um gráfico. Para 2025 e 2026, os 12 municípios foram reconciliados sem divergência em 30/10/2026, conforme referências em `data/referencia-populacao-2025.json` e `data/referencia-populacao-2026.json`. Em 26/12/2026 o mantenedor confirmou a conferência por trava, com tolerância zero: só é publicado o ano em que os 12 municípios são iguais aos da tabela oficial do IBGE (relação do Diário Oficial ou do TCU), e o ano que divergir fica fora com o motivo no relatório. Na mesma data, os 22 anos do agregado (2001 a 2006, 2008, 2009, 2011 a 2021 e 2024 a 2026) conferiram ([registro](../registros/populacao-2026-12-26.md)); as referências estão em `data/referencia-populacao-ibge.json`.
- **Fonte:** DECISÕES §Rotas de coleta por fonte, §Pré-requisitos e pendências (Ordem recomendada); BLOCOS §Bloco 1; VAL-15/10 §Matriz operacional, §Rodada adicional; DECISÃO-MANTENEDOR de 26/12/2026 (trava com tolerância zero).
- **Relacionadas:** RN-MOD-13, RN-FNT-19

### RN-FNT-02: PIB municipal pelo SIDRA, não pelo IPEADATA
- **Status:** DECIDIDA
- **Regra:** O PIB municipal deve vir do SIDRA, agregado 5938, que traz o valor adicionado bruto por setor, e não do IPEADATA.
- **Motivo:** O IPEADATA achata a informação por setor.
- **Exemplo:** PIB municipal 2010–2023, com VAB de Agropecuária, Indústria e Serviços.
- **PIB do Pará e do Brasil (DECISÃO-MANTENEDOR de 15/12/2026):** o mesmo agregado 5938, na mesma variável e unidade, também traz o PIB do Pará e do Brasil, denominadores da participação da RI no PIB (RN-IND-09). Eles são publicados no mesmo indicador do PIB dos municípios, que passa a se chamar `pib` (antes `pib_municipal`), nos níveis territoriais `estado` e `pais` (RN-MOD-03). A troca de nome muda o contrato da API e precisa ser avisada à equipe do front-end. Em 09/12/2026 o SIDRA tinha os dois totais de 2010 a 2023 ([registro](../registros/fontes-dinamica-economica-2026-12-09.md)).
- **Composição setorial (DECISÃO-MANTENEDOR de 15/12/2026):** a composição do valor adicionado usa os quatro setores que o IBGE publica por município: agropecuária, indústria, serviços e administração pública. A indústria é rotulada "Indústria (inclui extrativa)": o IBGE não separa a indústria extrativa por município, e nenhuma fatia "extrativa" municipal é publicada enquanto não houver fonte oficial (a CFEM não a substitui, RN-CFE-20). Os setores vão até 2021; em 2022 e 2023 o IBGE publicou só o PIB e o PIB per capita, e esses anos ficam sem setores, sem preenchimento (RN-MOD-15). Um indicador novo, `atividade_principal_vab`, traz as três atividades de maior valor adicionado de cada município e ano, como o IBGE as publica na base de dados do PIB dos Municípios (a mesma do PIB per capita, RN-IND-09): a posição (1, 2 ou 3) em `valor` e o nome da atividade em `categoria_nome` (RN-MOD-03). Ver as notas de evidência.
- **Tolerância das identidades (DECISÃO-MANTENEDOR de 27/11/2026, transferida de RN-VPU-12 em 28/11/2026):** a tolerância não se aplica a fonte homologada sem referência externa (modo sem referência de RN-VPU-07); as conferências internas do lote fecham com a tolerância do arredondamento da própria fonte, e nada além dela. No PIB municipal, cada valor do SIDRA é arredondado a mil reais, e a diferença aceita numa identidade é meia unidade por valor envolvido, arredondada para baixo: até 2 mil reais em "soma dos quatro setores = VAB total" (cinco valores) e até 1 mil reais em "VAB total + impostos = PIB" (três valores). Em 2010–2021, nos 12 municípios, 59 de 144 casos diferem em 1 e 2 em 2 na primeira identidade, e 33 diferem em 1 na segunda; com a base de dados do IBGE, em três casas, as duas fecham sem diferença (reproduzido em 27/11/2026 com `uv run python -m scripts.sondas.pib_municipal_ibge`). Município e ano fora da tolerância saem da publicação com o motivo no relatório.
- **Fonte:** DECISÕES §Rotas de coleta por fonte; BLOCOS §Bloco 2.
- **Relacionadas:** RN-FNT-09, RN-TMP-16

### RN-FNT-03: Censo 2022 pelos agregados do SIDRA
- **Status:** DECIDIDA
- **Regra:** O Censo 2022 deve ser obtido do SIDRA pelos agregados definidos: favelas 9900, entorno 6591, situação do domicílio 9923, saneamento 9922, rendimento 10296 e instrução 10061; "Infraestrutura" não tem agregado próprio e usa 6591 e 9922.
- **Motivo:** A Base dos Dados ainda não publicou o Censo 2022 nesse nível de detalhe.
- **Exemplo:** População residente em favelas vem do agregado 9900.
- **Fonte:** DECISÕES §Rotas de coleta por fonte; BLOCOS §Bloco 4.
- **Relacionadas:** RN-TMP-08

### RN-FNT-04: Despesa por função pelo SICONFI (DCA)
- **Status:** DECIDIDA
- **Regra:** A despesa por função deve vir só da DCA do SICONFI, Anexo I-E, filtrada pelo `id_ente` (código IBGE de 7 dígitos) e pelo exercício, com escopo em função e subfunção (campo `conta`). A série é 2013–2025: de 2014 em diante o anexo se chama `DCA-Anexo I-E` e em 2013, `Anexo I-E`; a leitura aceita os dois nomes. A linha "Despesas (Exceto Intraorçamentárias)" (em 2013, "Despesas (Exceto Intra-Orçamentárias)", com hífen) é o controle de fechamento: se a soma das funções não bater com ela num estágio, o lote bloqueia. A MSC orçamentária não é fonte deste indicador; ela é a fonte da despesa paga com fonte CFEM declarada pelo município (RN-CFE-24, decidida em 19/11/2026) e a referência da conferência da despesa paga, abaixo. Conferência independente (RN-VPU-07): a despesa empenhada e a liquidada são conferidas com o RREO Anexo 2 do 6º bimestre do mesmo município e exercício (despesas empenhadas e liquidadas até o bimestre), e a paga com a MSC de dezembro (saldo final da conta 6.2.2.1.3.04, crédito empenhado liquidado pago, sem a modalidade 91, intraorçamentária), ao centavo (tolerância abaixo). A unidade da conferência é o município, o exercício e o estágio: só é homologado quando o total e todas as linhas (funções, subfunções e "Demais Subfunções") coincidem. O que não coincide, ou não tem referência (RREO ou MSC ausentes; a paga antes de 2019, porque a API não tem MSC de dezembro de 2018 para nenhum dos 12 municípios), fica fora da publicação, com o motivo no relatório de qualidade (RN-VPU-06).
- **Motivo:** É a fonte primária por API para as finanças municipais de 2013 em diante. DCA, RREO e MSC são três declarações do próprio município, publicadas pelo Tesouro no SICONFI sem auditoria dos valores; não há outra publicação aberta da despesa municipal (o TCM-PA não tem dados abertos, nota de 19/11/2026). A conferência mostra que o município declarou o mesmo número em dois relatórios, não que o número está correto.
- **Exemplo:** O exercício 2025 retornou 337 linhas na primeira página, que é o tamanho da primeira página do teste e não a quantidade final (transcrito do relatório LAB-19/10, não conferido no JSON).
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-FNT-04.
- **Exceções:** O estágio da despesa está decidido: empenhada, liquidada e paga são publicadas como três indicadores separados (DECISÃO-MANTENEDOR de 30/10/2026). A paginação foi conferida na evidência abaixo. Em 2013, Palestina do Pará e São João do Araguaia não têm linhas no Anexo I-E (ausente, nunca zero, RN-MOD-10), e Eldorado do Carajás e São Geraldo do Araguaia não têm todas as colunas de restos a pagar, embora os três estágios fechem. As retificações seguem RN-TMP-04 (decidida em 20/11/2026).
- **Tolerância (DECISÃO-MANTENEDOR de 26/10/2026, transferida de RN-VPU-12 em 28/11/2026):** a diferença aceita entre a DCA e a referência (RREO ou MSC), em cada categoria, é zero centavos; qualquer diferença tira da publicação aquele município, exercício e estágio.
- **Fonte:** DECISÃO-MANTENEDOR de 11/11/2026 (só DCA; função e subfunção com controle de fechamento; 2013 entra pelo anexo antigo) e de 25/11/2026 (conferência com o RREO Anexo 2 e a MSC de dezembro, por município, exercício e estágio); DECISÕES §Rotas de coleta por fonte, §Pré-requisitos e pendências; BLOCOS §Bloco 6; LAB-19/10 §4 (SICONFI); VAL-15/10 §Matriz operacional.
- **Relacionadas:** RN-TMP-04, RN-TMP-15, RN-IND-02

### RN-FNT-05: Preços de commodities pelo Pink Sheet do World Bank
- **Status:** DECIDIDA
- **Regra:** Os preços de minério de ferro e de cobre devem vir do Pink Sheet do World Bank, como séries globais mensais (planilha `CMO-Historical-Data-Monthly`, colunas `Iron ore, cfr spot` e `Copper`). A coleta é mensal, localiza o endereço do arquivo na página do World Bank (o endereço traz um código que muda a cada edição) e guarda cada edição datada, com o endereço de origem e a identificação do arquivo. Se a coluna ou o endereço não forem achados, a coleta deve falhar com aviso e manter a edição anterior. O FRED (`PIORECRUSDM` e `PCOPPUSDM`) fica só como reserva: é usado apenas se o Pink Sheet não estiver disponível, com a fonte registrada em cada observação, e nunca emendado com o Pink Sheet numa mesma série.
- **Motivo:** O ferro do FRED só coincide com o Pink Sheet a partir de dez/2008 (RN-TMP-13), e o Pink Sheet traz as duas séries desde 1960 em uma fonte só.
- **Exemplo:** Em 10/11/2026 a página do World Bank (`worldbank.org/en/research/commodity-markets`) listava os arquivos anual e mensal; a planilha mensal baixou com HTTP 200 e User-Agent de navegador, e o cobre vai de jan/1960 a out/2026 (reproduzido em 10/11/2026). O relatório LAB-19/10 consultou o FRED (`PIORECRUSDM`, `PCOPPUSDM`) e dizia jan/1980; isso foi contradito em 25/10 e em 10/11/2026.
- **Exceções:** A unidade do ferro é `$/dmt` (RN-TMP-14); o cobre é `$/mt`. A planilha pode mudar de layout (a linha do cabeçalho é a 5 na mensal e a 8 na anual), por isso as colunas são achadas pelo nome. O Pink Sheet pode corrigir valores antigos; guardar cada edição permite ver a mudança. Contraria a decisão de 24/10/2026 (FRED como rota). O ferro do FRED só coincide com o Pink Sheet a partir de dez/2008 (RN-TMP-13); a reserva cobre só a série spot. No ferro, a mesma coluna da planilha contém duas medidas, separadas por período em duas séries (RN-TMP-13). O cobre coincide nas duas fontes desde 1995, nas datas testadas.
- **Referência independente (DECISÃO-MANTENEDOR de 27/11/2026):** a conferência (RN-VPU-07) usa a planilha anual `CMO-Historical-Data-Annual` da mesma edição, comparada com a média anual da mensal (o contrato do ferro, com o valor anual repetido), com a tolerância abaixo. Medição de 27/11/2026 (edição de nov/2026, `uv run python -m scripts.commodities.pink_sheet` e planilha anual): 64 séries-ano comparáveis, todas dentro de 1 unidade da última casa. As duas planilhas vêm do mesmo publicador; a conferência pega erro de leitura nosso, não erro do World Bank.
- **Tolerância (DECISÃO-MANTENEDOR de 27/11/2026, transferida de RN-VPU-12 em 28/11/2026):** a referência dos preços de ferro e cobre é a planilha anual da mesma edição do World Bank (RN-FNT-05), que arredonda de forma não uniforme (cobre a inteiro, ferro a 0,1; a média mensal de 2002 do cobre, 1559,58, aparece como 1559, e a de 2005, 3678,83, como 3679). Para essa fonte a diferença aceita é menor que 1 unidade da última casa que a anual publica (1 USD/t no cobre, 0,1 USD/dmt no ferro). Ano incompleto (spot de 2008, ano corrente) não é conferido. A exceção não vale para as demais fontes.
- **Reserva e rótulos (DECISÃO-MANTENEDOR de 27/11/2026):** o produto não implementa o FRED por ora (a reserva fica no laboratório); se o Pink Sheet estiver fora do ar, a API segue servindo a última edição publicada (RN-VPU-03). Nos identificadores e unidades da API, `$` é escrito `USD` (`USD/dmt`, `USD/t`; contrato em `¢/dmtu`), sem mudar a medida das regras. Uma edição nova que corrija valores já validados prevalece se passar na conferência; as mudanças vão para o relatório do lote (RN-VPU-06).
- **Guarda das edições e alerta (DECISÃO-MANTENEDOR de 12/11/2026):** cada edição mensal baixada é guardada fora do Git, datada e identificada, no mesmo arquivo de versões usado para os arquivos da ANM (Release do GitHub, RN-FON-15). A falha da coleta abre uma issue no repositório (RN-VPU-03), e o mantenedor é o responsável por acompanhá-la. Em 12/11/2026 a coleta ainda não é agendada: só existe o script de laboratório, e nenhuma edição foi arquivada.
- **Fonte:** DECISÃO-MANTENEDOR de 10/11/2026 (conflitos 8 e 17) e de 12/11/2026 (guarda das edições e alerta); LAB-19/10 §4 (FRED e World Bank Pink Sheet); DECISÕES §Rotas de coleta por fonte; BLOCOS §Bloco 2.
- **Relacionadas:** RN-FON-10, RN-FON-15, RN-MOD-19, RN-TMP-13, RN-FNT-06, RN-VPU-03

### RN-FNT-06: Pink Sheet como fonte única de ferro e cobre
- **Status:** DECIDIDA
- **Regra:** O Pink Sheet do World Bank é a fonte única dos preços de ferro e cobre (RN-FNT-05), sem emenda com outra fonte; o FRED é só reserva (RN-FNT-05). O trecho do ferro que repete o valor anual em cada mês (até 2005) é a série de contrato, anual por natureza (RN-TMP-13), exibida como contrato em ¢/dmtu.
- **Motivo:** A emenda com o FRED criaria um salto artificial (razão de 2,31 de 1992 a 2005 entre as duas séries do ferro).
- **Exemplo:** No arquivo mensal, o ferro vale 26,6 em todos os meses de 1985 e 34,8 em todos os de 1991, e o mesmo ocorre em todos os anos até 2005 (reproduzido em 10/11/2026 pelo script de laboratório). A planilha anual coincide numericamente com o PDF de outubro de 2026 em 2023–2025.
- **Exceções:** O rótulo da unidade do ferro diverge entre a planilha (`$/dmtu`) e o PDF (`$/dmt`); vale `$/dmt` (RN-TMP-14). Substitui a decisão de 24/10/2026 (Pink Sheet só para anos anteriores a 1980).
- **Fonte:** DECISÃO-MANTENEDOR de 10/11/2026 (conflitos 8 e 17); LAB-19/10 §4; VAL-15/10 §Matriz operacional (Commodities); DECISÕES e BLOCOS (Pink Sheet 1985–1991).
- **Relacionadas:** RN-TMP-13, RN-TMP-14, RN-FNT-05

### RN-FNT-07: Saldo de emprego é derivado
- **Status:** DECIDIDA
- **Regra:** O saldo de emprego formal deve ser derivado como admissões menos desligamentos, e admissões e desligamentos também devem ser indicadores próprios.
- **Motivo:** Não há série municipal pronta de saldo, e derivar rende dois indicadores adicionais.
- **Exemplo:** `ADMISNC` (admissões) − `DESLIGNC` (demissões) do Novo CAGED.
- **Exceções:** A rota de obtenção está em RN-FNT-20 (Novo CAGED via Base dos Dados); `ADMISNC` e `DESLIGNC` são as séries do IPEADATA, rota alternativa.
- **Fonte:** DECISÕES §Estratégia de fontes e acesso (Emprego formal); BLOCOS §Bloco 2.
- **Relacionadas:** RN-FNT-20, RN-MOD-16

### RN-FNT-08: Taxa de homicídio
- **Status:** DECIDIDA
- **Regra:** A taxa de homicídio em geral vem da série `AVIOL12_THOMIC` (IPEADATA e Atlas da Violência), sem o rótulo "por arma de fogo". As mortes por arma de fogo, pedidas pela oficina, vêm do SIM via Base dos Dados, que é a rota primária para esse recorte; o IPEADATA é a rota reserva.
- **Motivo:** A série do IPEADATA mede homicídio em geral e não separa arma de fogo; o SIM, por trazer a causa do óbito, pode separá-la. Manter a taxa geral no Atlas respeita RN-FNT-15 (a taxa corrigida da causa indeterminada).
- **Exemplo:** DECISÕES indica `AVIOL12_THOMIC` municipal de 1989 a 2022 (IPEADATA e Atlas da Violência).
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-FNT-08.
- **Exceções:** Depende da conta do Google Cloud (RN-FON-09). Não foi verificado se a tabela do SIM na Base dos Dados traz o município e a causa que separa arma de fogo, nem como tratar a causa indeterminada nesse recorte; a série do IPEADATA não respondeu a consultas de valores em 30/10/2026 (tempo esgotado), e não se sabe se tem dados municipais.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; Versão A: DECISÕES §Rotas de coleta por fonte, §Estratégia de fontes e acesso; BLOCOS §Bloco 4 (IPEADATA/Atlas, 04/10/2026, última edição 20/10/2026). Versão C (arma de fogo): PLANO §Bloco 4 (SIM via Base dos Dados, 30/09/2026). Não adotada: CONSUMO §Sociedade (CODEC/SEGUP principal e SIM alternativa, 02/10/2026).
- **Relacionadas:** RN-FNT-15, RN-TMP-09, RN-FON-20

### RN-FNT-09: IPEADATA para PIB e população só como plano B
- **Status:** DECIDIDA
- **Regra:** Se o IPEADATA vier a servir de reserva para PIB e população, o código da série (`SERCODIGO`) não deve ser fixado, e a série deve ser resolvida em execução por nome, nível municipal e fim mais recente.
- **Motivo:** Os códigos mudam com o ano-base.
- **Exemplo:** O IPEADATA não é a rota primária de PIB e população; é só reserva.
- **Fonte:** DECISÕES §Rotas de coleta por fonte.
- **Relacionadas:** RN-FNT-02, RN-TMP-01

### RN-FNT-10: IDH-M fora do plano
- **Status:** DECIDIDA
- **Regra:** O IDH-M não deve ser tratado como indicador do plano; se for incluído, a fonte é o Atlas Brasil, por download.
- **Motivo:** O IDH-M é decenal (parado em 2010) e a série `ADH_IDHM` do IPEADATA não retornou recorte municipal.
- **Exemplo:** O IDH-M não aparece nas tabelas dos blocos de BLOCOS.
- **Fonte:** DECISÕES §Rotas de coleta por fonte, §Verificação de procedência.
- **Relacionadas:** RN-FNT-09

### RN-FNT-11: Tabelas da Base dos Dados usadas pelo projeto
- **Status:** DECIDIDA
- **Regra:** O projeto deve usar as tabelas da Base dos Dados já conferidas: `br_ibge_populacao.municipio`, `br_ibge_pib.municipio`, `br_me_caged.microdados_movimentacao`, `br_me_rais.microdados_vinculos`, `br_inep_ideb.municipio`, `br_ms_sim.municipio_causa`, `br_tse_eleicoes.perfil_eleitorado_municipio_zona` (eleitorado; o total municipal é a soma das zonas eleitorais), `br_inep_censo_escolar.escola` e `br_me_siconfi` (com demonstrativo escolhido). A coluna de município é `id_municipio` (código IBGE de 7 dígitos) em todas; o eleitorado traz também `id_municipio_tse`. A tabela `microdados_antigos` do CAGED, que vai só até cerca de 2019, não deve ser usada para dados atuais.
- **Motivo:** Os nomes completos e os anos mais recentes foram conferidos no catálogo em out/2026.
- **Exemplo:** RAIS (vínculos), ano mais recente 2025; Novo CAGED, 2026-08 (conforme DECISÕES).
- **Exceções:** A via Base dos Dados para RAIS, IDEB e eleitorado foi decidida em RN-FNT-21, com a credencial decidida em RN-FON-09. DECISÕES grafa a tabela do CAGED como `microdados_movimentacoes` (plural), nome que não existe no catálogo; vale o do catálogo, `microdados_movimentacao`. Não há dataset próprio de eleitorado: ele está em `br_tse_eleicoes`. Os nomes e as colunas vêm do catálogo público; nenhuma linha de dado foi consultada, o que segue dependendo da credencial (RN-FON-09).
- **Fonte:** DECISÃO-MANTENEDOR de 11/11/2026 (nomes e colunas conferidos no catálogo); DECISÕES §Tabelas da Base dos Dados confirmadas, §Pré-requisitos e pendências; BLOCOS §Bloco 4.
- **Relacionadas:** RN-FON-03, RN-FON-19, RN-TMP-03, RN-TER-08

### RN-FNT-12: Frota de veículos
- **Status:** DECIDIDA
- **Regra:** A fonte primária da frota de veículos é a Senatran. O DETRAN-PA é fonte reserva e só entra se tiver exportação municipal confirmada. A forma de obter os dados da Senatran ainda deve ser verificada.
- **Motivo:** Três documentos indicam a Senatran; o painel do DETRAN-PA não tem exportação municipal confirmada.
- **Exemplo:** Em 17/10/2026, após reparo da cadeia de certificados, o painel do DETRAN-PA devolveu HTTP 502 (transcrito do relatório LAB-19/10, não conferido no JSON).
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-FNT-12.
- **Fonte:** DECISÃO-MANTENEDOR de 28/10/2026; Versão A: DECISÕES §Rotas de coleta por fonte e BLOCOS §Bloco 4 (Senatran via dados.gov.br, com DETRAN-PA como alternativa a avaliar; PLANO §Bloco 4 também; 04/10/2026, última edição 20/10/2026). Versão B: MAPA-TEMAS §Sociedade; CONSUMO §Sociedade, serviços e segurança (DETRAN-PA, 02/10/2026).
- **Relacionadas:** RN-TMP-02, RN-FON-20

### RN-FNT-13: Uso do solo pelo MapBiomas
- **Status:** DECIDIDA
- **Regra:** O uso do solo do MapBiomas, tanto os números por município quanto os mapas, é obtido pelo Google Earth Engine. O download das estatísticas municipais da Coleção 11 fica como alternativa para os números. A coleta depende da criação da conta e do cadastro de uso não comercial (RN-FON-09 e RN-PRI-09).
- **Motivo:** O mantenedor quer exibir mapas, e as planilhas de estatística trazem só números; o Earth Engine fornece o dado de imagem e permite recortar por município, numa única rota.
- **Exemplo:** O Earth Engine ficou PENDENTE em 17/10/2026 por falta de `GEE_PROJECT` (transcrito do relatório LAB-19/10, não conferido no JSON).
- **Exceções:** Vale RN-TMP-05 (nome do asset não fixado). A credencial está decidida (RN-FON-09), mas a conta e o projeto ainda não foram criados, e o asset ainda não foi testado. As classes estão em RN-IND-11, e o denominador e o limite municipal em RN-IND-13.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026 (substitui a decisão do mesmo dia pelo download primário); Versão adotada: DECISÕES §Rotas de coleta por fonte e BLOCOS §Bloco 5 (Google Earth Engine, com download como alternativa; 04/10/2026, última edição 20/10/2026). Versão como alternativa: MAPA-TEMAS §Meio ambiente e CONSUMO §Meio ambiente (download das estatísticas da Coleção 11; 02/10/2026); PLANO §Bloco 5 (30/09/2026).
- **Relacionadas:** RN-TMP-05, RN-TMP-07, RN-PRI-09, RN-FON-20

### RN-FNT-14: Emissões do SEEG por download
- **Status:** DECIDIDA
- **Regra:** As emissões de CO₂ do SEEG devem ser obtidas por download de planilha por edição, porque a fonte não tem API confirmada.
- **Motivo:** Não há rota automatizável.
- **Exemplo:** Série municipal do SEEG, com gás, setor e edição.
- **Planilha no repositório (decidido em 10/11/2026):** a planilha bruta do SEEG fica fora do Git. Cada edição baixada pode ser arquivada numa Release do GitHub, com tag própria (por exemplo, `seeg-14.0`), como se faz com a ANM (RN-TMP-18). No Git ficam só o recorte dos 12 municípios e os metadados: edição, endereço de origem, data do download, SHA-256 e a citação pedida pelo SEEG ("Fonte: SEEG – Sistema de Estimativa de Emissões e Remoções de Gases de Efeito Estufa, Observatório do Clima, acessado em [data] – seeg.eco.br").
- **Exceções:** Contraria BLOCOS §Bloco 5 (planilha "guardada no repositório"). Na planilha municipal, a coluna `ID Território` traz "1" antes do código IBGE de 7 dígitos (por exemplo, `14104428` para Candói/PR, IBGE 4104428); o código do município deve ser reconstituído, não copiado (evidência de 10/11/2026, ver Notas de evidência).
- **Fonte:** DECISÕES §Rotas de coleta por fonte; BLOCOS §Bloco 5; DECISÃO-MANTENEDOR de 24/10/2026 (conflito 16 em aberto) e de 10/11/2026 (conflito 16 decidido).
- **Relacionadas:** RN-FON-15, RN-TMP-11

### RN-FNT-15: Não calcular homicídio a partir do SIM cru
- **Status:** DECIDIDA
- **Regra:** A taxa de homicídio não deve ser calculada a partir dos microdados crus do SIM, e os demais indicadores de saúde devem vir dos microdados do DATASUS (SIM, SINASC, SIH, SIA e CNES), agregados por município.
- **Motivo:** Muitas mortes entram como "causa indeterminada"; o Atlas da Violência redistribui essas mortes e publica a taxa corrigida.
- **Exemplo:** O SIM serve a indicadores de saúde, mas a taxa de homicídio usa a série corrigida do Atlas.
- **Exceções:** A taxa em geral segue o Atlas, como esta regra diz; só o recorte por arma de fogo usa o SIM, conforme RN-FNT-08, e a causa indeterminada nesse recorte ainda deve ser tratada.
- **Fonte:** DECISÕES §Estratégia de fontes e acesso (Homicídios); BLOCOS §Bloco 4.
- **Relacionadas:** RN-FNT-08, RN-TMP-10, RN-TER-12

### RN-FNT-16: CadÚnico sem rota automatizada
- **Status:** DECIDIDA
- **Regra:** Os dados de pobreza do CadÚnico (CECAD 2.0) devem ser obtidos por download manual, e o observatório não deve tentar automatizar a obtenção.
- **Motivo:** Não há API.
- **Exemplo:** Pobreza e percentual de famílias pobres, com data-base e definição registradas.
- **Fonte:** DECISÕES §Rotas de coleta por fonte; BLOCOS §Bloco 4.
- **Relacionadas:** nenhuma ativa (RN-PRI-08 ficou obsoleta)

### RN-FNT-17: FAPESPA, IDSC e CLP
- **Status:** PROPOSTA
- **Regra:** Dados da FAPESPA obtidos por PDF não devem ser a única via de um indicador que possa ser recalculado das fontes federais, e IDSC e ranking da CLP devem ser tomados como arquivo da edição publicada, com cobertura dos municípios confirmada.
- **Motivo:** Depender de PDF estadual é o elo mais frágil da cadeia.
- **Exemplo:** O Barômetro da FAPESPA e o ranking da CLP entram congelados (RN-IND-04).
- **Fonte:** PLANO §Riscos e cuidados, §Bloco 6; CONSUMO §Finanças públicas e índices.
- **Relacionadas:** RN-IND-04, RN-FON-06

### RN-FNT-18: Ler cada arquivo da ANM conforme seu formato real
- **Status:** DECIDIDA
- **Regra:** Cada arquivo da ANM deve ser lido conforme o formato real: a autuação com separador `;` e município por nome, a arrecadação com `CodigoMunicipio`, a distribuição com `CodigoEnte` e o AMB com separador vírgula.
- **Motivo:** O metadado da ANM nem sempre corresponde ao arquivo real.
- **Exemplo:** O metadado do AMB diz ponto e vírgula, mas o arquivo usa vírgula.
- **Fonte:** DECISÕES §Rotas de coleta por fonte, §Autuações da CFEM, §Bloco 3; BLOCOS §Bloco 3; LAB-19/10 §4 (ANM CFEM; ANM AMB).
- **Relacionadas:** RN-FON-18, RN-CFE-22

### RN-FNT-19: Conferir que a resposta identifica o município pedido
- **Status:** DECIDIDA
- **Regra:** Consultas ao SIDRA podem ser feitas em lote. Cada valor só é aceito se o código do município devolvido estiver entre os pedidos; se faltar ou sobrar município na resposta, o lote bloqueia. O nome devolvido é conferido contra a lista oficial sem acento e sem diferença de caixa (RN-TER-07).
- **Motivo:** Garante que o valor pertence ao município esperado.
- **Exemplo:** Em 19/11/2026, três pedidos com os 12 municípios juntos (tabelas 5938, 6579 e 9923) devolveram 12 séries cada, com o código em `localidade.id` (reproduzido com `uv run python -m scripts.sondas.pib_per_capita_ri` e `uv run python -m scripts.sondas.ibge_bairros`). O relatório VAL-15/10 registrava que um pedido em lote de dois municípios retornou HTTP 500 (transcrito, não conferido); isso não se repetiu.
- **Fonte:** DECISÃO-MANTENEDOR de 20/11/2026 (regra reescrita a partir da proposta); SCRIPTS (`probe_ibge_sidra`); VAL-15/10 §Rodada adicional.
- **Relacionadas:** RN-FNT-01, RN-TER-05, RN-TER-07

### RN-FNT-20: Rota do emprego formal
- **Status:** DECIDIDA
- **Regra:** O emprego formal (admissões e desligamentos, base do saldo de RN-FNT-07) é obtido pelo Novo CAGED via Base dos Dados. O IPEADATA e os microdados do MTE são alternativas.
- **Motivo:** Decisão do mantenedor entre três rotas das fontes; usa a mesma via da RAIS (RN-FNT-21) e evita baixar a série inteira do IPEADATA, cujo filtro não limitou a resposta.
- **Exemplo:** Uma consulta ao IPEADATA com filtro de município e limite de uma linha anunciou 63.685.034 bytes e começou por outro município (transcrito do relatório VAL-15/10, não conferido no JSON).
- **Exceções:** Depende da credencial e da conta do Google Cloud (RN-FON-09). A coluna de município e as tabelas do Novo CAGED ainda não foram conferidas. As séries `ADMISNC` e `DESLIGNC` do IPEADATA só valem se essa rota for usada como alternativa.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; Versão adotada: PLANO §Bloco 2 (Novo CAGED via Base dos Dados; 30/09/2026). Versões como alternativa: DECISÕES §Estratégia de fontes e acesso e BLOCOS §Bloco 2 (IPEADATA; 04/10/2026, última edição 20/10/2026); MAPA-TEMAS §Economia e CONSUMO §Economia (microdados MTE/PDET; 02/10/2026). Evidência: VAL-15/10 §Matriz operacional, §Rodada adicional (15/10/2026); LAB-19/10 §4 (só `ADMISNC` testado; 19/10/2026).
- **Relacionadas:** RN-FNT-07, RN-FON-20

### RN-FNT-21: Base dos Dados ou arquivo oficial para RAIS, IDEB, TSE e Censo Escolar
- **Status:** DECIDIDA
- **Regra:** RAIS, IDEB, eleitorado (TSE) e Censo Escolar são obtidos pela Base dos Dados, sempre citados com a origem (RN-FON-03). O arquivo oficial do órgão fica como alternativa.
- **Motivo:** Decisão do mantenedor entre as duas versões das fontes; a Base dos Dados já traz as tabelas padronizadas.
- **Exemplo:** O IDEB é consumido como `br_inep_ideb.municipio` (DECISÕES), e não como arquivo do INEP por edição (CONSUMO).
- **Exceções:** Essa via usa a credencial decidida em RN-FON-09 e o escopo mínimo de RN-PRI-10; enquanto a conta e o projeto do Google Cloud não forem criados, nenhuma dessas quatro bases pode ser coletada por ela. Nenhuma das quatro foi testada de ponta a ponta por nenhuma das vias.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; Versão adotada: DECISÕES §Estratégia de fontes e acesso e BLOCOS §Bloco 4 (04/10/2026, última edição 20/10/2026). Versão como alternativa: CONSUMO §Sociedade, §Economia e MAPA-TEMAS §Sociedade (02/10/2026).
- **Relacionadas:** RN-FON-03, RN-FON-20

## Notas de evidência

#### RN-FNT-02: PIB municipal pelo SIDRA, não pelo IPEADATA

- **Evidência de 15/12/2026 (composição setorial; leitura da base de dados TXT do PIB dos Municípios 2010–2023 do IBGE, baixada em `tmp/pib/txt/`, fora do Git, e do pacote publicado em `output/observatorio/publicado/`):** a base traz, por município e ano, o VAB da agropecuária, da indústria, dos serviços e da administração pública, o VAB total, os impostos, o PIB, o PIB per capita e, como texto, as três atividades com maior valor adicionado; não há valor da indústria extrativa. Em 2021, Parauapebas e Canaã dos Carajás têm "Indústrias extrativas" como primeira atividade (segunda, "Demais serviços"; terceira, "Construção" em Canaã e "Administração, defesa, educação e saúde públicas e seguridade social" em Parauapebas). Nas linhas de 2022 e 2023 dos dois municípios só o PIB e o PIB per capita vêm preenchidos, e o `vab_industria` publicado está vazio nesses anos nos dois polos. O gráfico do protótipo (`frontend/src/Data/dadosEconomica.js`, "Valor adicionado por setor, 2023") mostra uma fatia "Indústria extrativa" de 71% em Parauapebas e 83% em Canaã sem fonte que o produto possa reproduzir. Base da decisão de 15/12/2026.

Evidência datada que sustenta ou qualifica as regras acima. Cada nota é o texto original, movido sem alteração das regras; nenhuma delas muda o status da regra. Ordem: a das regras.

#### RN-FNT-04: Despesa por função pelo SICONFI (DCA)

- **Evidência de 30/10/2026 (consulta à API do SICONFI para Canaã dos Carajás, `id_ente` 1502152, só agregados):** o exercício 2025 retornou 337 linhas e o 2024 retornou 329, ambos com `hasMore` falso e limite de 5.000, ou seja, a resposta veio completa em uma página; a nota acima sobre a "primeira página" não se confirmou para essa consulta. Cada linha traz `exercicio`, `instituicao`, `cod_ibge`, `uf`, `anexo`, `rotulo`, `coluna`, `cod_conta`, `conta`, `valor` e `populacao` (75.433 nos dois anos). As colunas são cinco: despesas empenhadas, liquidadas e pagas, e inscrição de restos a pagar processados e não processados, de modo que o estágio da despesa está disponível na própria resposta. A `conta` traz 17 funções (por exemplo, "12 - Educação" e "10 - Saúde"), subfunções (por exemplo, "10.301 - ...") e a linha "Despesas Exceto Intraorçamentárias". Em 2025 a soma das 17 funções fecha com essa linha nos três estágios (pagas: R$ 1.617.558.438,04; empenhadas: R$ 1.962.905.755,76; liquidadas: R$ 1.669.925.792,85), e o mesmo ocorre em 2024. Não há linhas duplicadas por coluna e conta. A resposta não traz campo de retificação, então RN-TMP-04 ainda não pode ser conferida. Os exercícios de 2014 a 2025 retornaram dados com o nome de anexo `DCA-Anexo I-E`. O exercício de 2013 retornou 0 linhas com esse nome; sem filtro de anexo, ele trouxe o `Anexo I-E` (171 linhas), sem o rótulo e sem a linha "Despesas Exceto Intraorçamentárias", com colunas de restos a pagar nomeadas de outro modo. A seleção de contas e a abrangência função/subfunção continuam em aberto.
- **Evidência de 31/10/2026 (MSC orçamentária, classe 6, movimento mensal, API pública do SICONFI, 12 municípios da RI Carajás, 2022–2026, só agregados; coleta de teste):** a coleta gravou 299.635 linhas, lendo todas as páginas da resposta (a primeira coleta, que lia só a primeira página, gravou 294.512). Cobertura de meses: 12 meses em todos os municípios de 2023 a 2025 e em 2022, exceto Piçarra em 2022 (11 meses, de janeiro a novembro); em 2026 há dados até agosto em 7 municípios (Brejo Grande do Araguaia, Curionópolis, Eldorado do Carajás, Piçarra, São Domingos do Araguaia, São Geraldo do Araguaia e São João do Araguaia), até setembro em 3 (Canaã dos Carajás, Marabá e Parauapebas), até junho em Palestina do Pará e até maio em Bom Jesus do Tocantins. O código de fonte tem 4 dígitos em todas as linhas, de 2022 a 2026, no mesmo padrão (2022 também usa 1xxx e 2xxx; o campo `ano_fonte_recursos` vale 1 ou 2 e não é o ano do exercício). A fonte `1708` aparece em 2022 em Bom Jesus do Tocantins, Canaã dos Carajás, Curionópolis, Eldorado do Carajás, Marabá e Parauapebas; em 2023 não aparece em Brejo Grande do Araguaia; Piçarra tem `1708` desde 2024, São João do Araguaia desde 2024 e São Domingos do Araguaia desde 2025; Brejo Grande do Araguaia tem `1708` desde 2024. A `2708` só aparece em Brejo Grande do Araguaia em 2026. Palestina do Pará e São Geraldo do Araguaia não têm `1708` nem `2708` em nenhum ano; Brejo Grande do Araguaia em 2022 tem `1707` e `2707`, e Piçarra em 2023 tem `1707` (o significado desses códigos não foi verificado). A ausência da `1708` nesses casos pode indicar que o município não registrou a CFEM com esse código, que a recebeu sob outro código ou que o valor foi nulo; a causa não foi verificada. Fatia da fonte `1708` sobre o total de cada par (conta contábil, natureza D ou C), sem somar D com C e sem escolher qual conta corresponde a qual estágio (o mapeamento das contas contábeis para empenhada, liquidada e paga não foi confirmado): por exemplo, na conta `622110000` natureza D, a fatia de 2022 a 2026 foi de 73,6%, 45,0%, 44,1%, 42,8% e 44,8% em Canaã dos Carajás; 43,8%, 38,0%, 30,9%, 31,1% e 30,9% em Parauapebas; 12,0%, 9,4%, 7,4%, 10,7% e 13,7% em Marabá ; e 18,0%, 14,0%, 18,1%, 21,5% e 18,3% em Curionópolis (valores calculados sobre o CSV local em `tmp/`, não versionado; as demais contas variam bastante entre si e entre anos). Limites: o mapeamento de estágios e a conciliação com a DCA não foram feitos, e a leitura de que `1708` identifica a CFEM vem da Portaria STN 710/2021 (citada em AGENTS.md), não de verificação nesta consulta. O demonstrativo e as contas continuam em aberto; o status da regra não mudou. Os números desta nota foram refeitos em 02/11/2026 com a coleta completa; as fatias e a presença da fonte `1708` por município e ano não mudaram em relação à primeira coleta.
- **Evidência de 03/11/2026 (nova consulta à API, sem dados pessoais):** a DCA de 2024 retornou 2.537 linhas para os 12 municípios. Em 2025, foram lidas 2.534 linhas; Bom Jesus do Tocantins (`1501576`) retornou zero linhas para o Anexo I-E, bloqueando a cobertura do lote. Essas contagens são da resposta completa com as cinco colunas e não representam valores homologados.
- **Evidência de 11/11/2026 (API pública do SICONFI, exercício 2013, os 12 municípios, só agregados):** o anexo de 2013 chama-se `Anexo I-E` e tem as mesmas cinco colunas de 2014 em diante, com os mesmos nomes (Despesas Empenhadas, Liquidadas e Pagas, Inscrição de RP Processados e Não Processados); a nota de 30/10/2026, que dizia que 2013 vinha sem a linha de controle e com colunas de restos nomeadas de outro modo, não se confirmou: a linha existe, grafada "Despesas (Exceto Intra-Orçamentárias)" (com hífen), e a soma das funções fecha ao centavo com ela nos três estágios em todos os 10 municípios com dados; as subfunções estão presentes (por exemplo, Canaã com 171 linhas e 103 subfunções). Palestina do Pará e São João do Araguaia retornaram 0 linhas; Eldorado do Carajás tem 4 colunas e São Geraldo do Araguaia tem 3 (faltam colunas de RP), com os três estágios fechando.
- **Evidência de 19/11/2026 (site do TCM-PA, conflito B4; reproduzido em 19/11/2026 com `uv run python -m scripts.sondas.tcmpa`, saída em `output/sonda-tcmpa.json`):** o TCM-PA não tem portal de dados abertos nem API: `www.tcm.pa.gov.br` redireciona para `www.tcmpa.tc.br`; os nomes `dadosabertos.tcm.pa.gov.br`, `api.tcm.pa.gov.br`, `dados.tcmpa.tc.br` e `api.tcmpa.tc.br` não existem no DNS; a busca do site por "dados abertos" devolve só 2 notícias. O orçamento e a despesa dos municípios não são publicados: a página do e-Contas oferece só os instaladores do programa de envio (2015 a 2026) e os leiautes (2020 a 2026), e a página "Orçamento, Planejamento e Prestação de Contas" é a do próprio tribunal. O dado municipal publicado é: o Mural de Licitações (grade de licitações e contratos de todos os municípios, com exportação em CSV, JSON, XLS e PDF por sessão do sistema da grade, sem endereço fixo), o Raio-X dos Municípios (painéis Power BI de transição 2024–2025 e de saneamento) e o GEO-OBRAS (sistema de obras). Uma busca na web na mesma data também não achou API do TCM-PA. Por isso o SICONFI segue como a única fonte do orçamento (conflito B4, decidido em 19/11/2026).
- **Evidência de 25/11/2026 (API pública do SICONFI, os 12 municípios; reproduzido com `uv run python -m scripts.sondas.siconfi_rreo_dca --anos 2013-2024` e `uv run python -m scripts.sondas.siconfi_msc_dca_paga --anos 2018-2024`, saídas em `output/`, só agregados):** a DCA foi comparada, ao centavo, com o RREO Anexo 2 do 6º bimestre (empenhada e liquidada) e com a MSC `MSCC` de dezembro, saldo final da conta 6.2.2.1.3.04 sem a modalidade 91 (paga). As linhas do RREO têm os mesmos valores das da DCA, inclusive as de "FUxx - Demais Subfunções", mas sem o código da função ou da subfunção no nome. RREO: dos 133 município-anos de 2013 a 2024 com DCA, 36 não têm RREO na API (todos os de 2013 e 2014, 10 em cada ano, e 16 de 2015 a 2018); dos 97 restantes, na empenhada 45 coincidem no total e em todas as linhas, 11 coincidem no total com alguma linha diferente e 41 têm total diferente (liquidada: 46, 11 e 40). Exemplos: Canaã dos Carajás 2024 coincide por inteiro; Marabá 2022 tem empenhada de R$ 1.266.913.264,85 na DCA e R$ 1.226.673.917,61 no RREO. MSC: dos 84 município-anos de 2018 a 2024 com DCA, 16 não têm MSC de dezembro (os 12 de 2018 e 4 de 2019 a 2022); dos 68 restantes, 48 coincidem em todas as funções, subfunções e "Demais Subfunções", e 20 diferem, a maioria em uma ou duas linhas (Canaã dos Carajás 2024: só Educação, R$ 409.502.707,72 na DCA e R$ 409.192.550,92 na MSC; a diferença não vem da modalidade 91). O RREO não tem a coluna de despesa paga. Em 25/11/2026 a DCA de 2025 de Bom Jesus do Tocantins continuava com 0 linhas. Esta nota sustenta a decisão de 25/11/2026 sobre a conferência.
- **Evidência de 14/12/2026 (Painel Royalties do TCM-PA; transcrito dos arquivos de saída do projeto externo `cfem_projeto`, recebido pelo mantenedor em 14/12/2026, com extração datada de 03/12/2026, e não reproduzido pelo projeto; só agregados):** o TCM-PA publica a despesa municipal de royalties num painel público, o [Painel Royalties](https://www.tcmpa.tc.br/raio-x-dos-municipios/painel-royalties/), embora não como dado aberto. Isso qualifica a nota de 19/11/2026. O painel é um relatório Power BI publicado na web, sem login. O projeto externo lê os dados pelo mesmo endpoint interno que o painel usa (`querydata`), com a chave pública que vem no link; não é um portal de dados abertos nem uma API documentada.
  - **Origem e recorte:** os dados vêm do e-Contas (arquivo anual "Balanço Geral") e cobrem só as fontes que o TCM classifica como royalties; CFEM lançada em outra fonte não aparece. No grupo Mineral, as fontes são 1.708.0000 e 2.708.0000 (CFEM transferida pela União; 208.785 linhas), 1.550.0000 ("Transferência da União Referente a Royalties de Recursos Minerais"; 65.771) e 1.570.0001 ("Compensação Financeira pela Exploração de Recursos Minerais"; 45.322).
  - **Volume:** a despesa vem lançamento a lançamento: 319.878 linhas de 2019 a 2025 em 67 municípios do Pará (107.103 empenhos, 104.528 liquidações e 108.247 pagamentos). Cada linha traz data, unidade gestora, função, subfunção, programa, ação, natureza da despesa, fonte, evento contábil e, nos empenhos, o histórico descritivo do gasto, que o SICONFI não tem.
  - **Cobertura na RI:** Canaã dos Carajás de 2019 a 2025; Parauapebas, Curionópolis e Bom Jesus do Tocantins de 2020 a 2025; Marabá de 2022 a 2025; Eldorado do Carajás, Piçarra, São João do Araguaia e Brejo Grande do Araguaia em 2024 e 2025; São Domingos do Araguaia só em 2025. São Geraldo do Araguaia e Palestina do Pará não aparecem.
  - **Receita:** o painel tem também a receita e os repasses do Tesouro Nacional. A receita do painel coincide com o repasse do Tesouro em 209 dos 642 município-anos comparados pelo projeto. Por exemplo, Canaã dos Carajás em 2023 tem R$ 649,59 milhões no painel e R$ 625,86 milhões no Tesouro; Parauapebas em 2021 tem R$ 1.493,25 milhões e R$ 1.486,00 milhões. A causa não foi investigada.
  - **Situação:** não muda a decisão de 19/11/2026 (conflito B4 de [pendencias.md](pendencias.md)); o TCM-PA continua fora das fontes. Fica registrado como **possível fonte futura**, sem decisão, para dois usos: uma terceira conferência da despesa com fonte CFEM (RN-CFE-24), ao lado da MSC e da DCA, no critério do TCM, que é o empenhado; e o detalhe de onde a CFEM foi gasta (PB-12), pelo histórico dos empenhos. Antes de qualquer uso, falta decidir: se um endpoint interno do Power BI, que pode mudar sem aviso, é aceitável como rota de coleta; a referência independente (RN-VPU-07); o que é a fonte 1.550 e se ela conta como CFEM; e os termos de uso do painel.

#### RN-FNT-08: Taxa de homicídio

- **Evidência de 28/10/2026:** os metadados do IPEADATA para `AVIOL12_THOMIC` dão o nome "Taxa de homicídios (100.000 Habitantes)", fonte MS/SVS/CGIAE (SIM), atualização de 08/07/2026, sem menção a arma de fogo. O comentário da série cita códigos CID de lesões autoprovocadas (X60-X84), o que parece inconsistente com o nome; a causa não foi confirmada. A decisão de fonte e conceito segue em aberto.

#### RN-FNT-11: Tabelas da Base dos Dados usadas pelo projeto

- **Evidência de 11/11/2026 (API GraphQL pública do catálogo da Base dos Dados, sem credencial; só nomes de tabela e coluna, nenhuma linha de dado):** `br_me_caged` tem `microdados_movimentacao` (25 colunas, com `id_municipio`), `microdados_antigos`, `microdados_movimentacao_excluida` e `microdados_movimentacao_fora_prazo`; não existe `microdados_movimentacoes`. `br_inep_ideb.municipio` tem 13 colunas, com `id_municipio`, `ano`, `rede`, `ensino`, `anos_escolares`, `ideb`, notas do Saeb e `projecao`. Não há dataset de eleitorado à parte: `br_tse_eleicoes` traz `perfil_eleitorado_municipio_zona` (13 colunas, com `id_municipio` e `id_municipio_tse`, por zona eleitoral), além de `perfil_eleitorado_secao` e `perfil_eleitorado_local_votacao`. `br_inep_censo_escolar` tem `escola` (455 colunas, com `id_municipio`), `matricula`, `docente` e `turma`. Conferidos também `br_me_rais.microdados_vinculos`, `br_ms_sim.municipio_causa`, `br_ibge_populacao.municipio` e `br_ibge_pib.municipio`, que existem com esses nomes.

#### RN-FNT-12: Frota de veículos

- **Evidência de 28/10/2026:** o arquivo "Frota por município e tipo" de setembro de 2026, baixado da página da Senatran no gov.br, tem 5.572 linhas de município em 27 UFs, uma linha por UF e município (sem repetição), e a soma dos municípios (133.337.839) fecha com o total do cabeçalho. A frota é um estoque mensal por tipo de veículo (`AUTOMOVEL`, `MOTOCICLETA`, `CAMINHAO` e outros). O Pará tem 144 municípios, entre eles Parauapebas, Canaã dos Carajás, Marabá e Curionópolis. O arquivo não traz código IBGE: o município vem só como nome em maiúsculas e sem acento, com um erro de grafia ("BARAO D0 MONTE ALTO"). A identificação por código IBGE exigiria cruzar o nome com a lista oficial de municípios, e essa regra de cruzamento ainda não foi decidida. A Senatran publica arquivos até setembro de 2026.

#### RN-FNT-14: Emissões do SEEG por download

- **Evidência de 10/11/2026 (links indicados pelo mantenedor; arquivos baixados com User-Agent de navegador):** a edição 14.0 do SEEG, com última atualização em 09/11/2026, tem dois arquivos principais: `Dados-municipais-resumido-CO2e-GWP-AR5-14.0.xlsx` (229.073.857 bytes) e `Dados-nacionais-14.0.xlsx` (206.691.462 bytes), em `seeg.obass.haus/wp-content/uploads/2026/11/`; o mantenedor indicou também uma pasta no Google Drive (`drive.google.com/drive/folders/1Au51aKx2jjiVQ1dSKFl3CaUW4tAhtxxh`), que não foi aberta. O servidor respondeu HTTP 200 sem `Content-Length` e com tipo `text/plain`. A planilha municipal tem as abas `Leia antes`, `Consulta Ranking` e `Dados`; a aba `Dados` tem 65 colunas: emissão/remoção/bunker, setor, categoria, subcategoria, recorte, atividade geral, estado, município, `ID Território` e uma coluna por ano, de 1970 a 2025. Ler a aba com 229 MB leva mais de um minuto só para abrir. O tamanho de 229 MB é maior que o limite de 100 MB do `git push` comum, o que sustenta a decisão de deixar a planilha fora do Git.
- **Evidência de 10/11/2026 (leitura completa da planilha municipal 14.0 pelo script de laboratório, só agregados):** SHA-256 `5db2501042bcfdd177b913e2c724e7a30469e2c98454bf2a2749512e3b0bbdee`; a aba `Dados` tem 334.339 linhas de dados, das quais 778 são dos 12 municípios da RI Carajás (os 12 foram achados e os nomes batem com RN-TER-01); anos de 1970 a 2025; o campo de emissão/remoção tem os valores `Emissão`, `Emissão NCI` e `Remoção` (sem `Bunker` nos 12 municípios); setores: Agropecuária, Energia, Mudança de Uso da Terra e Floresta, Processos Industriais e Resíduos. Agregando por município, tipo, setor e ano saem 4.704 linhas. Exemplo: Parauapebas, 2023, `Emissão`, Mudança de Uso da Terra e Floresta, 1.066.347 (unidade não confirmada: a aba `Leia antes` não trouxe texto na leitura). A confirmação da unidade e do significado de `Emissão NCI` (não contabilizada no inventário, segundo a busca de 10/11/2026) continua pendente.
