# Entrega dos dados

Regras sobre o que o consumidor dos dados (front-end, exportações CSV e assistente de IA) pode receber e como. Legenda de status e siglas das fontes: [README](README.md).

As fontes divergiam sobre a forma da entrega: DECISÕES e PLANO descrevem uma camada de arquivos JSON e CSV versionados; VAL-15/10 e CONSUMO preveem uma API própria. O mantenedor decidiu pela API própria em 30/10/2026 (RN-ENT-02, conflito 2). As regras abaixo foram escritas para valer nos dois casos; onde aparece "camada publicada", leia "API própria".

### RN-ENT-01: Camada tratada entre as fontes e o consumo
- **Status:** DECIDIDA
- **Regra:** O front-end, as exportações e o assistente de IA devem consumir apenas a camada publicada de dados tratados e nunca devem chamar a fonte externa diretamente. Nenhum dos três calcula: toda soma, média, percentual, índice, variação ou comparação sai pronta da camada publicada (decisão de 26/12/2026).
  - **O que o consumidor pode fazer:** só apresentar. Pode arredondar para exibir, mostrar o valor em mil, milhões ou bilhões, ordenar, filtrar ou esconder séries e desenhar.
  - **Conta que ainda não existe:** o número não aparece, ou aparece rotulado como protótipo (RN-ENT-11), até a camada publicada entregá-lo. O consumidor não o calcula no lugar dela.
- **Motivo:** O mesmo número sai igual no gráfico, no CSV e na resposta do assistente, com um só método e uma só marca de validação. Uma fonte fora do ar não quebra o consumidor, trocar a origem de um indicador não afeta o gráfico, e cache, credenciais, versionamento e falhas ficam centralizados.
- **Exemplo:** O gráfico de população lê a camada publicada e não a API do IBGE; o gráfico de CFEM não lê os CSVs nacionais da ANM. O peso da CFEM na receita corrente vem pronto, em percentual; o gráfico não divide uma série pela outra.
- **Fonte:** DECISÃO-MANTENEDOR de 26/12/2026 (o consumidor não calcula); DECISÕES §Arquitetura e padrões de dados; VAL-15/10 §Resposta ao orientador (item 3); PLANO §Arquitetura e fluxo geral; CONSUMO §Contrato de dados para o front-end.
- **Relacionadas:** RN-ENT-02, RN-ENT-06, RN-VPU-03, RN-VPU-10
- **Evidência:** leitura do front-end do PR #70 em 04/12/2026; ver as notas de evidência no fim do arquivo.

### RN-ENT-02: Forma de entrega da camada publicada
- **Status:** DECIDIDA
- **Regra:** A camada publicada é entregue por uma API própria, mantida pelo projeto, com endpoint de leitura e metadados. A obrigação de oferecer o CSV aberto (RN-ENT-03) continua valendo e deve ser atendida por essa mesma camada.
- **Motivo:** Decisão do mantenedor, entre as duas versões das fontes. A API permite consultas sob demanda; em contrapartida, exige um serviço em funcionamento.
- **Exemplo:** VAL-15/10 §Marco 1 prevê "endpoint de leitura" com metadados; o painel consulta a API e não lê arquivos publicados.
- **Exceções:** Esta decisão contraria DECISÕES e PLANO, que descrevem arquivos JSON e CSV versionados. Essas fontes devem ser atualizadas pelo mantenedor.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; Versão A (não adotada): DECISÕES §Arquitetura e padrões de dados (04/10/2026, última edição 20/10/2026); PLANO §Arquitetura e fluxo geral (30/09/2026). Versão B (adotada): VAL-15/10 §Marco 1, §Marco 4 (15/10/2026); CONSUMO §Contrato de dados para o front-end (02/10/2026).
- **Relacionadas:** RN-MOD-03, RN-ENT-01

### RN-ENT-03: CSV aberto
- **Status:** DECIDIDA
- **Regra:** Os dados tratados devem poder ser baixados por qualquer pessoa em CSV aberto.
- **Motivo:** O custo é quase zero, pois o dado já existe nesse formato na camada tratada, e aumenta a credibilidade do observatório como fonte reutilizável e citável.
- **Exemplo:** A série populacional dos 12 municípios disponível em CSV.
- **Exceções:** Nenhuma restrição de licença: as fontes são dados abertos (decisão do mantenedor de 07/11/2026; RN-PRI-05, RN-PRI-06 e RN-ENT-10 ficaram obsoletas).
- **Fonte:** DECISÕES §Publicação e extras; VAL-15/10 §Marco 4.
- **Relacionadas:** RN-ENT-05

### RN-ENT-04: Painel de status por indicador
- **Status:** DECIDIDA
- **Regra:** Deve existir um painel de status que mostre, para cada indicador, quando foi atualizado pela última vez e qual o ano de referência.
- **Motivo:** Serve de alarme de "fonte em silêncio": o visitante e a equipe percebem quando algo parou de atualizar.
- **Exemplo:** A população estimada de 2025 aparece com a data da última atualização e o ano de referência 2025.
- **Fonte:** DECISÕES §Publicação e extras; VAL-15/10 §Marco 4.
- **Relacionadas:** RN-MOD-21, RN-MOD-22, RN-TMP-02

### RN-ENT-05: Exportações levam os metadados junto dos valores
- **Status:** DECIDIDA
- **Regra:** Toda exportação, em CSV ou JSON, deve trazer em cada linha o identificador do indicador, a fonte, a edição da fonte, a data de coleta, a versão do tratamento, a natureza do valor e o estado de validação (RN-MOD-02). O método e as limitações do indicador vão no arquivo de metadados do indicador, o mesmo do catálogo (PB-09), entregue junto com o download.
- **Motivo:** Um valor exportado sem contexto perde a rastreabilidade.
- **Exemplo:** O CSV da CFEM recebida traz fonte ANM e a limitação de que distribuição não equivale a arrecadação.
- **Exceções:** Os CSVs da `obcefem_api` (`/api/v1/exportar.csv` e `/api/v1/distribuicao/exportar.csv`) trazem só as colunas de dados, sem fonte, edição nem limitações (conferido em `app/main.py` em 19/11/2026); ao portar, vale esta regra. Ver [divergências entre repositórios](divergencias-entre-repositorios.md), D14.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026; CONSUMO §Contrato de dados para o front-end.
- **Relacionadas:** RN-ENT-03, RN-MOD-02, RN-MOD-25
- **Evidência:** leitura do front-end do PR #70 em 04/12/2026; ver as notas de evidência no fim do arquivo.

### RN-ENT-06: Arquivos integrais da ANM não vão ao consumidor
- **Status:** DECIDIDA
- **Regra:** Os CSVs nacionais da ANM não devem ser entregues integralmente ao navegador nem consumidos diretamente pelos gráficos.
- **Motivo:** Os arquivos têm centenas de MB e registros por linha, e a ausência de municípios ou de meses ficaria escondida.
- **Exemplo:** O arquivo de distribuição tem 2.238.877 linhas, das quais 11.847 são dos 12 municípios (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** VAL-15/10 §Resposta ao orientador (item 3), §Rodada adicional; CONSUMO §CFEM e receitas minerais, §Bypass seguro quando não houver API; MAPA-TEMAS §Tema central do Observatório: CFEM.
- **Relacionadas:** RN-ENT-01, RN-VPU-10

### RN-ENT-07: O assistente responde só com a camada publicada
- **Status:** DECIDIDA
- **Regra:** O assistente de IA deve responder apenas com dados da camada publicada, sempre com fonte, período e limitações, e quando não houver observação validada compatível deve dizer que não há dado validado e explicar a lacuna. O assistente não calcula: todo número da resposta vem pronto da camada publicada (RN-ENT-01), inclusive variações, participações e comparações.
- **Motivo:** Evita resposta inventada e mantém a mesma garantia de procedência do restante do observatório.
- **Exemplo:** Perguntado sobre o total anual de distribuição da CFEM de 2025, o assistente deve informar que o total publicado está incompleto, sem julho de 2025 (RN-CFE-08), e não apresentá-lo como total do ano.
- **Fonte:** DECISÃO-MANTENEDOR de 26/12/2026; CONSUMO §Contrato de dados para o front-end. VAL-15/10 §Resposta ao orientador (item 2) lista como critério de avaliação a "recusa de inventar número ausente", sem fixar a regra.
- **Relacionadas:** RN-ENT-01, RN-ENT-08, RN-CFE-05, RN-MOD-08

### RN-ENT-08: Critérios de avaliação do assistente
- **Status:** PROPOSTA
- **Regra:** O assistente deve ser avaliado por: taxa de respostas corretas com citação, recusa de inventar número ausente, latência (p50 e p95), disponibilidade, custo por consulta e cobertura de perguntas dos 12 municípios, com um conjunto de perguntas de respostas verificadas pela equipe.
- **Motivo:** Dá critério objetivo para aceitar o assistente.
- **Exemplo:** Conjunto de perguntas sobre população e CFEM de Canaã dos Carajás e Parauapebas com respostas verificadas.
- **Exceções:** As metas numéricas de cada critério estão **EM ABERTO**; não há evidência de que a avaliação tenha sido executada. Em 11/11/2026 o mantenedor definiu a prioridade: o assistente é etapa posterior ao tratamento dos dados, e os critérios e as metas só serão fixados quando essa etapa começar (a regra segue PROPOSTA; não é esquecimento, é ordem de trabalho).
- **Fonte:** VAL-15/10 §Resposta ao orientador (item 2). O próprio VAL-15/10 chama os critérios de "propostos".
- **Relacionadas:** RN-ENT-07

### RN-ENT-09: Primeiros dados entregues para os painéis
- **Status:** DECIDIDA
- **Regra:** Os primeiros dados que a API entrega para os painéis devem ser a CFEM arrecadada e a CFEM recebida, homologadas e como séries separadas. A população entra no início só como denominador dos indicadores per capita (RN-IND-09, RN-IND-12); a série própria de população vem com a dimensão social. Como e em que ordem o front-end monta os gráficos fica com a equipe do front-end; as contas, não (RN-ENT-01).
- **Motivo:** A dimensão econômica é a primeira (RN-ENT-12), a CFEM é o centro do projeto, e arrecadação e distribuição são medidas distintas.
- **Exemplo:** Séries separadas de CFEM arrecadada e de CFEM recebida de Canaã dos Carajás e Parauapebas, só com dado homologado (RN-VPU-10).
- **Exceções:** Contraria a recomendação do VAL-15/10 e BLOCOS §Bloco 1, que punham a população entre os primeiros (decisão de 19/11/2026). A primeira versão inclui as quatro dimensões (RN-ENT-12), então a população entra nela de qualquer forma.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026; VAL-15/10 §Resposta ao orientador (item 3); BLOCOS §Bloco 1.
- **Relacionadas:** RN-CFE-02, RN-VPU-10, RN-ENT-12

### RN-ENT-10: Licença de reuso das exportações
- **Status:** OBSOLETA
- **Obsoleta desde 07/11/2026:** decisão do mantenedor. As fontes do projeto são dados abertos, então o tema privacidade e licença não é necessário nesta documentação. O texto original fica abaixo, sem alteração, para o histórico.
- **Regra:** O CSV aberto inclui apenas as fontes cuja licença de redistribuição esteja confirmada. As demais ficam fora das exportações até o mantenedor verificar a licença; a licença de cada fonte continua pendente em RN-PRI-06.
- **Motivo:** Nenhuma licença de redistribuição foi confirmada nas fontes de decisão; publicar sem ela contraria RN-ENT-03.
- **Exemplo:** Enquanto a licença de FAPESPA e IDSC não for verificada, seus indicadores não entram no CSV aberto.
- **Fonte:** DECISÃO-MANTENEDOR de 28/10/2026; LAB-19/10 §4 (Portais de apoio); CONSUMO §Contrato de dados para o front-end; PESQUISA §Conclusões principais (item 4).
- **Relacionadas:** RN-ENT-03, RN-PRI-05, RN-PRI-06

### RN-ENT-11: Dado fictício ou não conferido aparece só rotulado
- **Status:** DECIDIDA
- **Regra:** Gráfico com dado fictício de demonstração deve trazer, em si mesmo, o rótulo visível "dados fictícios (protótipo)", e o rótulo só sai quando o dado for substituído por dado real.
  - **Referência, não conferido (DECISÃO-MANTENEDOR de 28/12/2026):** número real de terceiro que não passou pela validação do observatório leva o selo próprio "Referência, não conferido", com a origem citada. O selo é o mesmo na tela, na figura, no CSV e no PDF, e só sai quando o dado vier da API.
  - **Os outros dois:** "dados reais" fica só para o que vem da API, e "dados fictícios (protótipo)", só para o que foi inventado.
- **Motivo:** O mantenedor mandou manter o que o `obcefem` faz: nas páginas de dimensão, cada gráfico traz o selo "dados reais" ou "dados fictícios (protótipo)".
- **Exemplo:** As quatro páginas de dimensão do `obcefem` misturam os dois selos (conferido no código das páginas em 08/11/2026). Os números da palestra do LAGEM/UFPA (Curso Canaã, setembro de 2026) levam o selo "Referência, não conferido".
- **Exceções:** Não flexibiliza RN-VPU-10: dado fictício ou não conferido não é dado homologado e não entra na camada publicada.
- **Fonte:** DECISÃO-MANTENEDOR de 08/11/2026 e de 28/12/2026 (selo "Referência, não conferido"); `obcefem`, páginas `dimensao-*.html`.
- **Relacionadas:** RN-VPU-10, RN-ENT-04
- **Evidência:** leituras do front-end em 04/12/2026 (PR #70) e 28/12/2026; ver as notas de evidência no fim do arquivo.

### RN-ENT-12: A dimensão econômica é a primeira
- **Status:** DECIDIDA
- **Regra:** A dimensão econômica deve ser a primeira a ser feita, tanto na carga dos dados quanto nos painéis; as dimensões social, ambiental e institucional vêm depois, nessa ordem. A dimensão econômica reúne: a CFEM (arrecadação, distribuição e autuações), o PIB municipal e seus derivados, os preços do minério de ferro e do cobre, as finanças municipais e a despesa por função.
- **Motivo:** O projeto trata principalmente da CFEM e da economia e é um projeto da Vale; por ser um dos pontos principais, esse conteúdo deve ficar pronto antes dos demais.
- **Exemplo:** A página da dimensão econômica do `obcefem` tem quatro seções: dinâmica econômica (PIB), preços do minério e do cobre, finanças municipais, e investimento público e despesa por função; a página inicial lista "Distribuição da CFEM" nessa dimensão. A `obcefem_api` inteira (arrecadação, autuações e distribuição estimada) é CFEM e, portanto, pertence a ela (conferido no código dos dois repositórios em 13/11/2026).
- **Exceções:** (1) Emprego e renda ficam na dimensão social, como no `obcefem`, por decisão do mantenedor de 13/11/2026; isso contraria BLOCOS §Bloco 2, que junta economia e mercado de trabalho (04/10/2026, última edição 20/10/2026). BLOCOS não foi alterado. (2) A ordem não flexibiliza RN-VPU-10: só dado homologado alimenta os gráficos, e RN-ENT-11 continua valendo para dado fictício. (3) A ordem das outras três dimensões foi decidida em 15/11/2026 (social, ambiental, institucional). A composição delas segue o `obcefem` (decisão de 15/11/2026). A despesa por função é dividida entre as dimensões pela função de governo (decisão de 15/12/2026, que substitui a redação de 15/11/2026, pela qual ela ficava inteira na economia): social com as funções 06 Segurança Pública, 08 Assistência Social, 09 Previdência Social, 10 Saúde, 11 Trabalho, 12 Educação, 13 Cultura, 14 Direitos da Cidadania, 16 Habitação e 27 Desporto e Lazer; ambiental com 17 Saneamento e 18 Gestão Ambiental; institucional com 01 Legislativa, 02 Judiciária, 03 Essencial à Justiça, 04 Administração e 28 Encargos Especiais; econômica com 15 Urbanismo, 19 Ciência e Tecnologia, 20 Agricultura, 21 Organização Agrária, 22 Indústria, 23 Comércio e Serviços, 24 Comunicações, 25 Energia e 26 Transporte. As funções 05 Defesa Nacional e 07 Relações Exteriores não têm dimensão própria. As dimensões social, ambiental e institucional recebem só as suas funções, cada uma com as suas subfunções, nos três estágios (empenhado, liquidado e pago), e cada uma tem um explorador da despesa com essas funções. A dimensão econômica, além das suas, mantém o conjunto completo: todas as funções e subfunções presentes nos dados, inclusive as de outras dimensões e as sem dimensão própria, e o total, para o explorador da despesa e a composição da despesa total. Nas funções 06, 08, 10, 12, 17, 18, 04, 15 e 20 a divisão segue o `obcefem`; nas demais é proposta da sessão de 15/12/2026, aceita pelo mantenedor. A relação receita per capita × IDSC fica na dimensão institucional, como no `obcefem` (decisão de 15/11/2026). A receita corrente, a cota-parte do ICMS repassado e o investimento público vêm do SICONFI (Anexos I-C e I-D) de 2013 em diante (decisão de 15/11/2026, estendida em 20/11/2026), pelos códigos de cada período: receita corrente 1.0.0.0.00.00.00 (até 2017) e 1.0.0.0.00.0.0 (desde 2018); cota-parte do ICMS 1.7.2.2.01.01.00 (até 2017), 1.7.2.8.01.1.0 (2018 a 2021) e 1.7.2.1.50.0.0 (desde 2022); investimento, despesa paga 4.4.00.00.00, em todo o período. Cada valor guarda o código usado no ano, a série leva marca visível em 2018 e 2022 ("mudança na classificação contábil do Tesouro") e os anos sem DCA ficam ausentes (RN-MOD-10). A conferência desses três indicadores com o RREO do 6º bimestre (ou, sem RREO, de 2019 em diante, com a MSC) é informativa: o valor sai mesmo divergente ou sem referência, marcado no dado (decisão de 05/12/2026; exceção às RN-VPU-01, 07 e 10). A receita corrente sai em dois indicadores (decisão de 05/12/2026): a bruta (coluna "Receitas Brutas Realizadas"; em 2013, "Receitas Realizadas"), conferida com o total das receitas correntes dos últimos 12 meses do RREO Anexo 3; e a líquida do FUNDEB (bruta menos a coluna "Deduções - FUNDEB"), conferida com as receitas correntes até o bimestre do RREO Anexo 1; sem RREO, de 2019 em diante, a referência é a MSC. Nos quatro indicadores, o valor é marcado como conferido quando difere da referência em até R$ 1 ou 0,5% do valor da referência, o maior dos dois, e como divergente acima disso (decisão de 05/12/2026). O investimento como proporção da despesa total é o investimento pago dividido pela despesa paga total exceto intraorçamentárias (despesas correntes mais despesas de capital), as duas da DCA, Anexo I-D, por município e ano, desde 2013 (decisão de 06/12/2026). Ele sai também como média de dois conjuntos de municípios: os grupos da comparação do gasto da CFEM (RN-CFE-24: mineradores, produtores e não produtores do Pará e do Brasil e demais municípios da RI, sem Parauapebas e Canaã dos Carajás) e todos os municípios com DCA do Pará, do Brasil e da RI; as médias do Pará e do Brasil começam em 2019. O percentual de um grupo é a média do investimento dividida pela média da despesa, e não a média dos percentuais; para os 12 municípios da RI isso é a razão regional da RN-MOD-18 (decisão de 06/12/2026). A divisão do ICMS repassado entre os municípios da RI é a cota-parte do ICMS de cada um dos 12 dividida pela soma da cota-parte dos 12 no mesmo ano, e a parte da RI no ICMS do Pará é a soma da cota-parte dos 12 dividida pela soma da cota-parte dos municípios do Pará com DCA no ano, no nível territorial `estado` (RN-MOD-03); as duas usam a mesma conta e coluna da cota-parte do ICMS, desde 2013 (decisão de 19/12/2026). No ano em que faltar a DCA de algum município do Pará fora da RI, a parte da RI sai com aviso e com o número de municípios faltantes; se faltar a DCA de algum dos 12, a divisão sai entre os municípios da RI que têm DCA e a parte da RI no Pará usa a soma deles, as duas com o aviso "N de 12 municípios da RI com DCA" (decisão de 19/12/2026, na mesma sessão, que substitui a anterior, pela qual a divisão e a parte ficavam ausentes nesse ano; caso de 2013, em que faltam Palestina do Pará e São João do Araguaia). Os dois números são indicadores distintos: `participacao_icms_na_ri` (nível município, parte de cada um na soma da RI) e `participacao_ri_no_icms_pa` (nível `estado`, território 15, parte da RI na soma do Pará), em percentual (RN-MOD-03, exceção de 19/12/2026). Não há conferência própria: a linha de cada município repete a marca de conferência da cota-parte dele (conferência informativa de 05/12/2026), e a linha do Pará sai sem marca, porque os municípios de fora da RI não são conferidos (decisões de 19/12/2026). O dado da FAPESPA do protótipo não é usado (RN-FNT-17). O índice de participação dos municípios (IPM) publicado pela Secretaria da Fazenda do Pará fica anotado como fonte a testar, para conferência ou como segundo indicador (ver as notas de evidência). A fonte, o declarante e o nome da conta são os mesmos nos três períodos; a conferência foi feita em 20/11/2026 com `uv run python -m scripts.financas.codigos_dca output/financas/dca_anexos.csv` (os 12 municípios têm de 9 a 13 anos com os três indicadores). (4) A primeira versão, no ar até maio de 2027, reúne os itens PB-01 a PB-14 do [backlog](../produto/backlog.md) com as quatro dimensões completas, nesta ordem de trabalho; o PB-04 (perfis de acesso e login) fica fora dela e entra quando houver conteúdo a moderar e o conflito B1 estiver decidido (decisão de 19/11/2026). Ver [pendencias.md](pendencias.md), seção 4.
- **Linhas do Brasil nas finanças (DECISÃO-MANTENEDOR de 28/12/2026):** o investimento por habitante, a despesa por função por habitante e a composição das receitas correntes têm também a linha do Brasil, desde 2013. A cada mês, a coleta dos municípios do país refaz todos os anos, porque a declaração de um ano antigo pode ser corrigida; nenhum ano é congelado. O ano só tem valor quando os municípios que declararam somam ao menos 90% da população do país; abaixo disso sai ausente, com o motivo no aviso. O mínimo conta quem declarou, mesmo que falte ao município alguma parte da composição. Motivo: nos primeiros meses do ano, poucas prefeituras já entregaram as contas do exercício recém-encerrado, e elas não representam o país. A conta, os municípios que ficam fora e a base da composição estão na RN-MOD-18.
- **Fonte:** DECISÃO-MANTENEDOR de 28/12/2026 (linhas do Brasil nas finanças e mínimo de 90% da população), de 13/11/2026 (dimensão econômica), de 15/11/2026 (ordem e composição das demais, fonte da receita, do ICMS e do investimento), de 19/11/2026 (itens da primeira versão), de 20/11/2026 (série da receita, do ICMS e do investimento desde 2013) de 05/12/2026 (conferência informativa desses três, receita corrente bruta e líquida do FUNDEB e tolerância da marca), de 06/12/2026 (investimento como proporção da despesa total e suas médias), de 15/12/2026 (divisão da despesa por função entre as dimensões) e de 19/12/2026 (divisão do ICMS entre os municípios da RI e parte da RI no ICMS do Pará); `obcefem`, páginas `index.html` e `dimensao-economica.html`; `obcefem_api`. A composição corresponde a BLOCOS §Bloco 3 (Mineração e CFEM), §Bloco 6 (Finanças Públicas) e à parte de PIB e preços do §Bloco 2.
- **Relacionadas:** RN-ENT-09, RN-ENT-11, RN-VPU-10, RN-CFE-02, RN-CFE-25, RN-CFE-26, RN-FNT-02, RN-FNT-04, RN-FNT-05, RN-IND-09, RN-IND-10

## Notas de evidência

Evidência datada que sustenta ou qualifica as regras acima; nenhuma delas muda o status da regra. Ordem: a das regras.

#### RN-ENT-01: Camada tratada entre as fontes e o consumo

- **Evidência de 04/12/2026 (leitura do código do front-end do PR #70, commit `5e1f719`, incorporado à `develop` na mesma data):** nenhuma página chama a API do produto. O cliente `frontend/src/Services/api.ts` existe, mas não é importado; os gráficos das quatro dimensões vêm de arquivos copiados do protótipo `obcefem` (`frontend/src/Data/dados*.js`), e a página inicial tem valores da CFEM escritos no código (R$ 10,87 bi arrecadado por Parauapebas e Canaã de 2022 a 2026; R$ 1,25 bi e R$ 1,10 bi em 2025). O front-end ainda não cumpre a regra; as pendências F1, F2, F4 e F6 de [pendencias-implementacao-adr-019.md](../adr/pendencias-implementacao-adr-019.md) tratam disso.

#### RN-ENT-05: Exportações levam os metadados junto dos valores

- **Evidência de 04/12/2026 (mesma leitura):** o CSV de cada gráfico do front-end é montado no navegador, com uma coluna de fonte e outra com "dados reais" ou "dados ficticios (prototipo)"; faltam a edição da fonte, a data de coleta, a versão do tratamento, a natureza do valor e o estado de validação. A rota CSV da API já traz esses campos (pendência F5).

#### RN-ENT-11: Dado fictício ou não conferido aparece só rotulado

- **Evidência de 04/12/2026 (mesma leitura):** cada gráfico do front-end traz o selo "Dados reais" ou "Dados fictícios", e o PDF e o CSV repetem o rótulo, como no `obcefem`. Os gráficos com selo "Dados reais" usam números da "palestra do LAGEM/UFPA (Curso Canaã, set/2026)", escritos no código e não homologados, e não dados da camada publicada. Se esses números podem levar o selo "Dados reais" ficou em aberto até 28/12/2026, quando o mantenedor decidiu pelo selo próprio.
- **Evidência de 28/12/2026 (leitura do código do front-end):** na tela, os números da palestra já não levam o selo "Dados reais"; mostram "Referência (protótipo)". A figura, o CSV e o PDF chamam os mesmos números de "dados fictícios (protótipo)", e o texto de abertura do PDF diz que os "dados reais" são os da palestra. O ajuste é o item F30 de [pendencias-implementacao-adr-019.md](../adr/pendencias-implementacao-adr-019.md).

#### RN-ENT-12: A dimensão econômica é a primeira

- **Evidência de 17/12/2026 (divisão do ICMS; reproduzido com `uv run python -m scripts.sondas.icms_ri_para --anos 2023-2024`, que soma a cota-parte do ICMS da DCA, Anexo I-C, coluna "Receitas Brutas Realizadas", de cada município do Pará; saída em `output/sonda-icms-ri-para.json`, fora do Git):** em 2023, os 144 municípios têm DCA; a cota-parte somada é de R$ 5.242.867.558,75 no Pará e R$ 2.132.572.318,66 na RI, uma parte de 40,68%. Divisão entre os 12: Parauapebas 44,36%, Canaã dos Carajás 36,90%, Marabá 13,46%, Curionópolis 1,61% e os demais abaixo de 1% cada. Em 2024, 141 municípios têm DCA (faltam 1506609, 1507466 e 1508209, nenhum da RI); R$ 6.041.706.398,57 no Pará e R$ 1.958.753.749,94 na RI, 32,42% (Parauapebas 43,21%, Canaã 33,49%, Marabá 14,21%). O gráfico do protótipo (FAPESPA, via palestra) diz que a RI recebe 33% em 2023; a hipótese, não testada, é que ele use o IPM, apurado num ano e aplicado ao repasse do ano seguinte.
- **Consulta de 19/12/2026 (IPM e painel da SEFA-PA):** pela Agência Pará e pelo Diário do Pará, a Secretaria da Fazenda do Pará publica o IPM dos 144 municípios por decreto a cada ano (o de 2026 é o Decreto 4.896/2025) e mantém no seu site um "Painel de Participação Municipal" com os valores repassados; o Estado informa ter repassado mais de R$ 6,098 bilhões de ICMS aos municípios em 2024, perto da soma da DCA de 141 municípios. O site `www.sefa.pa.gov.br` não respondeu em 60 segundos nesta data (https e http), e não foi verificado se o painel permite baixar os dados. Base da decisão de 19/12/2026 de usar a DCA e deixar o IPM como fonte a testar.
