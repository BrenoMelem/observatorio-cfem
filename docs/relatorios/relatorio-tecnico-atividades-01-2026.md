> Versão em Markdown do PDF *Relatorios1_OBCFEM_30_11_2026.pdf* (Relatório Técnico de Atividades nº 01/2026, versão 1.0 de 29/11/2026), convertida em 05/12/2026. As figuras (capturas de tela, gráficos e diagramas) não foram reproduzidas: ficam só as legendas e as fontes. O sumário e as listas de ilustrações e de tabelas foram omitidos porque remetiam às páginas do PDF.

**UNIVERSIDADE FEDERAL DO PARÁ**

Laboratório de Engenharia de Software (LABES) Laboratório de Estudos em Governança de Municípios Mineradores (LAGEM) Laboratório de Modelagem Estatístico-Matemático (LAMEM)

# RELATÓRIO TÉCNICO DE ATIVIDADES

Nº 01/2026

_Monitoramento e análise da Compensação Financeira pela Exploração de Recursos Minerais em Parauapebas e Canaã dos Carajás (PA)_

**Período de referência:** outubro e novembro de 2026 (1º e 2º meses de execução)

**Apoio:** Vale S.A., Programa de Educação Ambiental (PEA)

**Belém (PA) Novembro de 2026**

## FICHA TÉCNICA DO RELATÓRIO

|**Projeto**|Observatório da CFEM: Monitoramento e análise da Compensação Financeira pela Exploração de Recursos Minerais em Parauapebas e Canaã dos Carajás (PA)|
|---|---|
|**Documento**|Relatório Técnico de Atividades nº 01/2026|
|**Período de referência**|outubro e novembro de 2026 (1º e 2º meses de execução)|
|**Instituição executora**|Universidade Federal do Pará (UFPA)|
|**Laboratórios**|LABES, LAGEM e LAMEM|
|**Apoio**|Vale S.A., no âmbito do Programa de Educação Ambiental (PEA)|
|**Instrumento**|Convênio entre VALE S/A e a UFPA com interveniência administrativa e financeira da FADESP|
|**Coordenação**|Prof. Dr. Victor Hugo S. C. Pinto e Profa. Dra. Maria Amélia Rodrigues da Silva Enríquez|
|**Equipe**|Docentes: Prof. Dr. João Marcelo Brazão Protázio, Profa. Dra. Maria Amélia Rodrigues da Silva Enríquez e Prof. Dr. Victor Hugo S. C. Pinto|
|**Municípios monitorados**|Parauapebas e Canaã dos Carajás (PA)|
|**Recorte de comparação**|12 municípios da Região de Integração (RI) do Carajás; média por município do Pará e do Brasil|
|**Produtos digitais**|Painel e API:<https://obcefem-api.vercel.app> Página de apresentação:<https://victorsantiago.github.io/obcefem> Repositórios:`victorsantiago/obcefem_api` e `victorsantiago/obcefem` (GitHub)|
|**Versão dos dados (ANM)**|`9e88fb66d14b` (gerada em 19/11/2026) + histórico `ad3297deb3ad`|
|**Versão do documento**|1.0 (29/11/2026)|

**Convenções usadas no documento**

- Valores em reais nominais, sem correção monetária, salvo indicação.

- _Arrecadação _ é o valor recolhido pelas mineradoras referente à produção do município; _ cota municipal_ é a parcela que, pela regra legal, deveria caber ao município produtor (60% desde 2018).

- Status dos módulos da plataforma: **Disponível**, **Protótipo** e **Em breve**; nos gráficos dos protótipos, o selo **real** ou **fictício** indica a natureza do dado.

## RESUMO EXECUTIVO

Este relatório apresenta as atividades realizadas nos dois primeiros meses do Observatório da CFEM (outubro e novembro de 2026). O período concentrou-se na construção da base técnica da plataforma e em uma primeira versão pública dos painéis da CFEM, alimentados exclusivamente por dados abertos da Agência Nacional de Mineração (ANM).

- **Fontes de dados.** Um laboratório de fontes testou, com 24 provas de acesso, 18 fontes candidatas (IBGE, Siconfi, ANM, IPEADATA, FRED, Base dos Dados, MapBiomas, entre outras), distinguindo o que já pode ser consumido do que depende de configuração ou tem limitação de recorte municipal.

- **Protótipo da plataforma.** Foi construída uma API em Python (FastAPI) que reproduz e amplia a lógica do painel exploratório inicial (Google Colab), com dois painéis web publicados: _Análise da arrecadação _ e _ Análise da distribuição_. A página de apresentação do Observatório foi reestruturada em torno da trilha “Siga o dinheiro” e das quatro dimensões de análise (social, econômica, ambiental e institucional).

- **Dados da ANM e trava de validação.** O tratamento dos arquivos da ANM revelou problemas que tornavam arriscada a publicação automática: regravação diária de todos os arquivos, alteração retroativa de meses passados, arquivos servidos de forma incompleta, falhas de certificado do portal e restrições de acesso a partir do exterior. Em resposta, foi implantada uma **trava de segurança** no fluxo automatizado (GitHub Actions): nenhum dado novo é incorporado ao protótipo sem antes passar por verificações de integridade contra a versão publicada.

- **Série histórica.** A arrecadação foi consolidada de maio de 2003 a 2026, permitindo comparar Parauapebas e Canaã dos Carajás com as médias da RI Carajás, do Pará e do Brasil. Entre 2022 e 2025, Parauapebas arrecadou cerca de R$ 5,09 bilhões e Canaã, R$ 4,73 bilhões, respectivamente 36 e 33 vezes a média por município do Pará.

- **Função e subfunção: um salto no projeto.** A equipe desenvolveu um _notebook_ (caderno de código em Python executado no Google Colab, ambiente do Google que roda o código na nuvem) que consulta automaticamente a API do Siconfi, do Tesouro Nacional, e baixa os dados contábeis oficiais dos municípios. Com esses dados, ele identifica, para cada município e ano de 2019 a 2026, quanto entrou de CFEM e em quais funções e subfunções foi gasto, separando o gasto com a CFEM do restante, e gera planilhas de comparação por ano e por município. A coleta verificou todos os municípios do país e processou os 4.678 que receberam CFEM em algum ano do período (todos os 144 do Pará e 4.534 dos demais estados), e a regra reproduz exatamente a receita de CFEM declarada na DCA por Parauapebas e Canaã dos Carajás. Em 2025, a despesa paga com a CFEM correspondeu a cerca de 26,5% da despesa liquidada de Parauapebas e 35,5% da de Canaã. O explorador de função e subfunção já está prototipado e receberá esses dados.

- **Inteligência artificial.** Foram feitos o protótipo da interface do assistente, um panorama de sistemas de análise conversacional de dados, que levou à diretriz “o modelo escolhe, não calcula”, e um pipeline inicial de RAG com modelos pequenos executados localmente, já submetido a testes preliminares.

- **Participação social.** Foi planejada a 1ª Oficina do Observatório, prevista para a última semana de janeiro de 2027 em Parauapebas, a ser conduzida por professores e parte da equipe da UFPA com os colegas da Vale. A oficina reúne juventude, comunidades e entidades em estações temáticas e deve formar um Grupo de Trabalho de acompanhamento da CFEM; os formulários e cartazes já estão prontos.

- **Dados socioeconômicos e ambientais.** As quatro dimensões ganharam protótipos navegáveis, com 30 de 73 gráficos já alimentados por dados reais.

Para o próximo período, as prioridades são: realizar a 1ª Oficina em Parauapebas; levar os dados do Siconfi gerados pelo notebook para a API, com o mesmo modelo de validação adotado para a ANM, e substituir os dados ilustrativos do explorador; construir a página _Repasse × gasto_ e definir o modelo e a arquitetura do assistente.

## LISTA DE ABREVIATURAS E SIGLAS

|ANM|Agência Nacional de Mineração|
|---|---|
|AMB|Anuário Mineral Brasileiro|
|API|Interface de Programação de Aplicações|
|CEAP|Centro de Educação Ambiental de Parauapebas|
|CETEM|Centro de Tecnologia Mineral|
|CDA|Análise Conversacional de Dados (_Conversational Data Analysis_)|
|CFEM|Compensação Financeira pela Exploração de Recursos Minerais|
|DCA|Declaração de Contas Anuais|
|FADESP|Fundação de Amparo e Desenvolvimento da Pesquisa|
|FAPESPA|Fundação Amazônia de Amparo a Estudos e Pesquisas|
|FRED|Federal Reserve Economic Data|
|GEE|Google Earth Engine|
|FLONA|Floresta Nacional|
|FMDS|Fundo Municipal de Desenvolvimento Sustentável|
|FNDCT|Fundo Nacional de Desenvolvimento Científico e Tecnológico|
|IBAMA|Instituto Brasileiro do Meio Ambiente e dos Recursos Naturais Renováveis|
|IBGE|Instituto Brasileiro de Geografia e Estatística|
|IDEB|Índice de Desenvolvimento da Educação Básica|
|IDSC-BR|Índice de Desenvolvimento Sustentável das Cidades do Brasil|
|LABES|Laboratório de Engenharia de Software|
|LAGEM|Laboratório de Estudos em Governança de Municípios Mineradores|
|LAMEM|Laboratório de Modelagem Estatístico-Matemático|
|LAI|Lei de Acesso à Informação|
|LGPD MSC|Lei Geral de Proteção de Dados Pessoais Matriz de Saldos Contábeis|

|PEA|Programa de Educação Ambiental|
|---|---|
|RAG|Geração Aumentada por Recuperação (_Retrieval-Augmented Generation_)|
|RI|Região de Integração|
|SIDRA|Sistema IBGE de Recuperação Automática|
|SLM|Modelo de linguagem pequeno (_Small Language Model_)|
|SQL|Linguagem de consulta estruturada|
|Siconfi|Sistema de Informações Contábeis e Fiscais do Setor Público Brasileiro|
|TCM-PA|Tribunal de Contas dos Municípios do Pará|
|TLS|Protocolo de segurança da camada de transporte|
|UFPA|Universidade Federal do Pará|
|VPM|Valor da Produção Mineral|

## 1 INTRODUÇÃO

A Compensação Financeira pela Exploração de Recursos Minerais (CFEM) é a contrapartida paga pelas mineradoras ao poder público pelo aproveitamento dos recursos minerais, que pertencem à União. Prevista no art. 20, § 1º, da Constituição Federal e regulada pelas Leis nº 7.990/1989 e nº 8.001/1990, a CFEM teve sua base de cálculo, suas alíquotas e sua repartição alteradas pela Lei nº 13.540/2017 (BRASIL, 1989; BRASIL, 1990; BRASIL, 2017). Desde 2018, 60% do valor arrecadado cabe ao município produtor, 15% ao estado, 15% aos municípios afetados pela atividade e 10% à União.

Parauapebas e Canaã dos Carajás, na Região de Integração (RI) do Carajás, estão entre os maiores arrecadadores de CFEM do país. Em 2025, Canaã ocupou o 1º lugar e Parauapebas o 2º no ranking nacional, com cerca de R$ 1,25 bilhão e R$ 1,10 bilhão arrecadados, respectivamente (AGÊNCIA NACIONAL DE MINERAÇÃO, 2026). A magnitude desses valores torna central a pergunta que orienta o Observatório: _para onde vai o dinheiro da mineração e o que ele muda nos municípios?_

### 1.1 O Observatório da CFEM

O Observatório da CFEM é uma plataforma digital, integrada ao Programa de Educação Ambiental (PEA) e apoiada pela Vale, dedicada a monitorar, analisar e tornar públicos os recursos da CFEM em Parauapebas e Canaã dos Carajás. O projeto é executado pela Universidade Federal do Pará, com a participação do LABES, do LAGEM e do LAMEM.

A plataforma acompanha o recurso em cinco degraus, apresentados na Figura 1: quanto a mineração gerou, quanto deveria chegar às prefeituras, quanto chegou de fato, onde foi gasto e o que mudou no município. Cada degrau corresponde a uma fonte de dados e a um módulo da plataforma.

**Figura 1 –** Trilha “Siga o dinheiro”: os cinco degraus acompanhados pelo Observatório e o status de cada módulo ao fim de novembro de 2026

Fonte: elaboração própria, a partir da página de apresentação do Observatório.

### 1.2 Objetivos do período

Os dois primeiros meses foram dedicados à fundação técnica da plataforma. Os objetivos do período foram:

- a) mapear as fontes de dados mais importantes para o Observatório e testar as formas de consumo de cada uma;

- b) construir o protótipo da plataforma, com API e painéis públicos para os degraus 1 e 2 (arrecadação e distribuição da CFEM);

- c) estruturar a ingestão automatizada dos dados abertos da ANM, com garantias de integridade antes da publicação;

- d) explorar a despesa municipal por função e subfunção como base para os degraus 3 e 4, com comparação entre Parauapebas, Canaã dos Carajás e as médias da RI Carajás, do Pará e do Brasil;

- e) planejar a 1ª Oficina do Observatório em Parauapebas, voltada à juventude, às comunidades e às organizações sociais;

- f) iniciar o trabalho de inteligência artificial para o assistente conversacional (levantamento, pipeline inicial e testes preliminares) e o levantamento dos dados socioeconômicos e ambientais das quatro dimensões de análise.

### 1.3 Cronograma executado

A Figura 2 resume as atividades do período. As datas de novembro seguem o histórico dos repositórios do projeto; as de outubro correspondem à fase exploratória, anterior à publicação dos repositórios.

### 1.4 Organização do relatório

O Capítulo 2 apresenta o mapeamento das fontes de dados e das formas de consumo. O Capítulo 3 descreve a arquitetura e os módulos do protótipo, e o Capítulo 4 apresenta suas telas. O Capítulo 5 trata dos dados da ANM, dos problemas encontrados e da trava de validação adotada. O Capítulo 6 apresenta o explorador da despesa por função e subfunção, e o Capítulo 7, os dados socioeconômicos e ambientais. O Capítulo 8 reúne o trabalho de inteligência artificial para o assistente conversacional. O Capítulo 9 apresenta o planejamento da 1ª Oficina em Parauapebas. O Capítulo 11 registra as reuniões do período, e o Capítulo 12 traz as considerações finais e os próximos passos.

**Figura 2 –** Cronograma das atividades executadas em outubro e novembro de 2026

Fonte: elaboração própria, com base no histórico dos repositórios.

## 2 MAPEAMENTO DAS FONTES E DAS FORMAS DE CONSUMO DOS DADOS

A missão inicial do projeto foi _entender quais fontes de dados importam e como cada uma pode ser consumida_. Antes de desenhar gráficos, era preciso saber se cada rota de coleta responde, se traz o recorte municipal necessário e quais credenciais ou tratamentos exige. Esse trabalho foi feito em outubro por meio de um **laboratório de fontes**: um notebook no Google Colab com provas pequenas e controladas para cada fonte candidata, documentado em relatório próprio da equipe (OBSERVATÓRIO DA CFEM, 2026c).

### 2.1 Método: provas de acesso

Cada prova testou uma única coisa: consultar uma API, ler o cabeçalho de um CSV, conferir a existência de uma coluna, importar uma biblioteca ou abrir a página de um portal. O resultado de cada prova recebeu um de quatro estados:

|**OK**|a prova passou (por exemplo, a API devolveu os 12 municípios esperados). Ainda podem faltar filtro, período, unidade, limpeza e validação.|
|---|---|
|**ATENÇÃO**|apareceu uma limitação real da fonte ou um erro de contexto, o que não significa que o dado não exista.|
|**PENDENTE**|a prova não pôde avançar sem uma ação manual, como cadastrar uma chave ou configurar um projeto em nuvem.|
|**FALHA**|a chamada da própria prova falhou. Nenhuma prova terminou nesse estado.|

A distinção é importante: uma prova aprovada confirma apenas o que testou e _não_ equivale a uma série histórica coletada, validada e pronta para publicação.

### 2.2 Resultados

A execução analisada ocorreu em 17 de outubro de 2026, com uma nova execução em 19 de outubro após a configuração da chave do FRED. Foram registradas 24 provas para 18 fontes (Figura 3).

A leitura correta é conservadora: das 16 provas “OK”, sete são apenas páginas de portais que abriram e três são cabeçalhos dos CSVs da CFEM. A Tabela 1 resume o que cada fonte já permite e o que ainda falta.

| (a) Provas por estado (24) | | (b) Nível alcançado por fonte (18) | |
|---|---|---|---|
| OK | 16 | Teste de portal | 8 |
| ATENÇÃO | 4 | Resposta de API | 4 |
| PENDENTE | 4 | Cabeçalho de CSV | 2 |
| FALHA | 0 | Biblioteca importada | 1 |
| | | Bloqueio de configuração | 3 |

**Figura 3 –** Resultado do laboratório de fontes (execução de 17/10/2026)

Fonte: OBSERVATÓRIO DA CFEM (2026c). Em (b), cada fonte é contada pela prova mais profunda que alcançou; o FRED, bloqueado em 17/10, foi liberado em 19/10.

**Tabela 1 –** Síntese do laboratório de fontes: forma de consumo e situação de cada fonte

| Fonte | Forma de consumo testada | Estado | O que significa na prática |
|---|---|---|---|
| **APIs e arquivos com recorte municipal** | | | |
| IBGE Localidades | API (12 códigos e nomes) | OK | Território da RI Carajás conferido (12/12). |
| IBGE SIDRA | API (8 agregados; valor no 6579) | OK (2) | API responde sem credencial; falta fixar variável, período e unidade. |
| Siconfi (DCA) | API, Anexo I-E de 2025 | OK | 337 linhas na 1ª página; faltam seleção de contas e paginação. |
| ANM (CFEM) | CSV (arrecadação, distribuição, autuação) | OK (3) | Estrutura legível; são três medidas distintas, que não podem ser somadas. |
| IPEADATA | API (série ADMISNC) | OK | Canaã e Parauapebas aparecem na série de admissões testada. |
| FRED | API com chave (ferro e cobre) | OK | Séries mensais de jan./1980 a jul./2026, liberadas em 19/10. |
| PySUS **Fontes com limitação ou dependência de configuração**| Biblioteca Python | OK | Pacote disponível; microdados do SUS ainda não coletados. |
| ANM (AMB/VPM) | CSV de produção bruta e beneficiada | ATENÇÃO (2) | Há UF e substância, mas não município: serve como contexto estadual, não como valor de Canaã ou Parauapebas. |
| Base dos Dados / BigQuery | Projeto, _dry run_ e população | PENDENTE (2), ATENÇÃO (1) | Sem projeto em nuvem configurado; nenhuma consulta real ou faturada. |
| MapBiomas / GEE | Configuração e _assets_ | PENDENTE | Depende de projeto no Google Earth Engine. |
| DETRAN-PA Frota **Portais de apoio (página acessível)**| Painel de frota | ATENÇÃO | Cadeia TLS incompleta; após o reparo, o servidor respondeu HTTP 502. |
| FAPESPA, Atlas da Violência, SEEG, World Bank Pink Sheet, IDSC, TSE, INEP Censo Escolar | Página do portal (HTTP 200) | OK (7) | O portal abre; ainda é preciso localizar o arquivo ou a exportação municipal, conferir ano, licença e colunas. |

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026c).

### 2.3 Problemas de consumo encontrados

O laboratório registrou o processo de depuração em termos de sintoma, causa e correção. Os casos mais instrutivos foram:

- **CSV que parecia ter uma só coluna** (AMB): o leitor usava “;” como separador fixo, e o arquivo usa “,”. A correção foi detectar o delimitador antes de interpretar as colunas. Só depois disso foi possível constatar a limitação real: o arquivo não tem coluna municipal.

- **Chave que parecia ausente** (FRED): o código procurava o segredo na lista de nomes internos do Colab, em vez de lê-lo. Corrigido o código, a chave ainda precisava ser cadastrada. A chave é pessoal, guardada como segredo e nunca escrita no código.

- **Projeto de nuvem herdado** (BigQuery): o notebook de referência trazia o identificador de um projeto Google Cloud alheio, com risco de faturar consultas em terceiros e expor credenciais. O projeto passou a ficar vazio por padrão, com autenticação de quem executa e ensaio de custo antes de qualquer consulta.

- **Certificados incompletos** (DETRAN-PA e outros servidores públicos): servidores enviavam o certificado sem a autoridade intermediária. O laboratório montou a cadeia pelo endereço AIA _mantendo_ a verificação TLS. A mesma solução foi depois incorporada à API do Observatório para o portal da ANM (Capítulo 5).

### 2.4 Do teste ao consumo no produto

O laboratório deixou explícito o caminho entre uma prova de acesso e um indicador publicado (Figura 4). Em outubro, o projeto completou a primeira etapa para as 18 fontes. Em novembro, a CFEM da ANM percorreu as cinco etapas e passou a alimentar os painéis públicos, e o Siconfi chegou à etapa 4: coleta completa dos municípios do Pará e do Brasil, com validação contra a DCA (Seção 6.2).

As prioridades de consumo definidas pelo laboratório orientam as próximas etapas: (i) série de população pelo SIDRA para os 12 municípios; (ii) Siconfi com paginação e seleção de contas e estágios da despesa, já concluída em novembro (Seção 6.2); (iii) configuração de projetos próprios no Google Cloud e no Earth Engine para Base dos Dados (RAIS, IDEB, TSE, Censo Escolar) e MapBiomas, sempre com ensaio de custo; e (iv) um **manifesto de indicadores**, que registre origem, ano, unidade, frequência e método de cada medida, guarde dados brutos e tratados separadamente e impeça a publicação quando as validações falharem. Esse último ponto é o mesmo princípio da trava adotada para a ANM.

**Figura 4 –** Do teste de acesso ao consumo no produto Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026c).

## 3 DESENVOLVIMENTO DO PROTÓTIPO

O protótipo nasceu de um painel exploratório construído no Google Colab, usado em outubro, em paralelo ao laboratório de fontes (Capítulo 2), para conhecer os arquivos da ANM e validar o recorte de análise. Ao fim do mês, essa lógica foi transportada para uma API em Python, que passou a ser a fonte única dos números exibidos pela plataforma. A decisão permitiu separar o tratamento dos dados da sua apresentação e garantir que o mesmo número apareça igual em qualquer gráfico, tabela ou exportação.

### 3.1 Arquitetura

A Figura 5 apresenta os componentes do protótipo. O fluxo começa no portal de dados abertos da ANM e termina nas páginas acessadas pelo público. Entre esses pontos, a etapa de processamento e validação roda no GitHub Actions e publica apenas dados que passaram pela trava de segurança descrita no Capítulo 5.

**Figura 5 –** Arquitetura do protótipo do Observatório da CFEM

Fonte: elaboração própria.

Três escolhas de projeto merecem registro:

- **Dois modos de operação.** A API funciona em modo _servidor _ (baixa, processa e se atualiza sozinha todos os dias) ou em modo _ pré-processado_, no qual apenas lê os arquivos parquet já validados. O segundo foi necessário porque a Vercel executa a API como função sem servidor, com disco somente leitura e sem processo contínuo para baixar cerca de 100 MB da ANM. Nesse modo, a carga leva menos de 1 segundo.

- **Front sem etapa de compilação.** O painel é escrito em HTML, CSS e JavaScript puro, com Plotly incluído no próprio projeto (sem depender de CDN). Os filtros ficam na URL, de modo que qualquer link reabre o painel no mesmo estado.

- **Respostas padronizadas.** Todas as rotas devolvem os filtros efetivamente aplicados, a versão dos dados, notas de leitura (por exemplo, “2026 é parcial”) e valores numéricos sem formatação. Cada ano traz a indicação de parcialidade, para que o front marque os períodos incompletos.

As telas de cada módulo estão no Capítulo 4; esta seção resume o que cada um oferece.

### 3.2 Painel “Análise da arrecadação”

O primeiro painel mostra o valor recolhido pelas mineradoras, por município, ano, mês, substância e titular. Os filtros laterais incluem base (arrecadação ou autuações), período, meses, substâncias, tipo de titular, municípios da comparação e forma de calcular as médias. A página é organizada em nove seções:

1. evolução anual; 6. série mês a mês, com meses incompletos sombreados;

2. comparação com as médias do Pará e do Brasil;

 7. mapa de calor município × ano;

3. participação na região;

4. substâncias;

 8. maiores titulares;

5. ranking com linhas de média; 9. tabela-resumo.

Uma manchete no topo se reescreve a cada filtro e é acompanhada de seis indicadores-síntese. Em 31 de outubro foi incluída a **média dos municípios da RI Carajás** como terceira referência de comparação, ao lado das médias do Pará e do Brasil. Em 2 de novembro foi incluída a exportação dos gráficos em PNG e dos dados filtrados em CSV, este último já no formato brasileiro (ponto e vírgula e vírgula decimal).

### 3.3 Painel “Análise da distribuição”

O segundo painel, publicado em 1º de novembro, estima para onde vai a CFEM arrecadada aplicando ao valor de cada ano a regra de repartição vigente (Tabela 2). Ele reúne cinco cifras (arrecadado, município produtor, Governo do Pará, municípios afetados e União), um diagrama de fluxo (Sankey) da origem até cada destino, a cota municipal comparada às médias e o peso das duas cidades nos repasses estaduais e no fundo dos municípios afetados. Um filtro permite simular a regra atual aplicada a todos os anos.

**Tabela 2 –** Regras de repartição da CFEM aplicadas pelo painel de distribuição

|**Período e norma**|**Município produtor**|**Estado**|**Municípios afetados**|**União**|
|---|---|---|---|---|
|Até 2017: Lei 8.001/1990 (redação da Lei 9.993/2000)|65%|23%|não havia|12%|
|Desde 2018: Lei 13.540/2017|60%|15%|15%|10%|

Fonte: BRASIL (1990), BRASIL (2017). Desde 2018, a parcela da União se divide em ANM (7%), FNDCT (1%), CETEM (1,8%) e IBAMA (0,2%).

**Limite da estimativa**

A distribuição exibida é uma _estimativa_: valor arrecadado multiplicado pelo percentual legal. Ela não equivale ao valor efetivamente creditado pela ANM, que pode sair em outro mês, ser retificado ou, no caso dos municípios afetados, seguir critérios próprios de rateio. A comparação com o que chegou de fato será feita com as receitas declaradas no Siconfi (degrau 3).

### 3.4 Página de apresentação e dimensões

Entre 1º e 11 de novembro, a página de apresentação foi reestruturada. As principais mudanças foram:

- organização do conteúdo pela trilha “Siga o dinheiro” (Figura 1), com o status de cada módulo;

- novo menu, com acesso aos painéis da CFEM, à aplicação dos recursos (receitas, despesas por função e subfunção, repasse × gasto) e às dimensões;

- revisão de terminologia, com a adoção de “dimensões” (social, econômica, ambiental e institucional) como unidade de organização dos indicadores;

- criação de quatro páginas-protótipo de dimensão, cada uma com seções temáticas, filtros de comparação e período, exportação e selo **real** / **fictício** em cada gráfico;

- perguntas frequentes sobre a CFEM, inclusão dos laboratórios participantes e seção do parceiro estratégico.

### 3.5 Status dos módulos ao fim do período

**Tabela 3 –** Status dos módulos da plataforma em 29/11/2026

|**Módulo**|**Conteúdo**|**Status**|
|---|---|---|
|Análise da arrecadação|Valor recolhido por município, ano, mês, substância e titular|**Disponível**|
|Análise da distribuição|Repartição estimada entre município, estado, afetados e União|**Disponível**|
|Receitas|Composição da receita e peso da CFEM (Siconfi)|**Protótipo**|
|Despesas por função e subfunção|Explorador do gasto municipal (Capítulo6)|**Protótipo**|
|Repasse × gasto|Cota da CFEM comparada ao gasto de cada área|**Em breve**|
|Dimensões (4 páginas)|Indicadores de resultado (Capítulo7)|**Protótipo**|
|Assistente de IA|Conversa sobre os dados da página (Capítulo8)|**Protótipo**|
|Metodologia|Documentação de fontes e cálculos|**Em breve**|

Fonte: elaboração própria.

## 4 APRESENTAÇÃO DAS TELAS DA PLATAFORMA

Este capítulo apresenta as telas da plataforma ao fim do período, nos dois endereços públicos do projeto:

- **Painéis da CFEM** (<https://obcefem-api.vercel.app>): análise da arrecadação e análise da distribuição, alimentadas pela API com dados da ANM;

- **Página de apresentação e dimensões** (<https://victorsantiago.github.io/obcefem>): apresentação do Observatório, trilha “Siga o dinheiro” e os protótipos das quatro dimensões.

**Sobre as capturas**

As telas foram capturadas em 29/11/2026, em navegador de computador (1.440 pixels de largura) e de celular (390 pixels), a partir do mesmo código publicado nos dois endereços, com a versão de dados de 19/11/2026. Os valores visíveis nos painéis correspondem, portanto, ao período de janeiro de 2022 a novembro de 2026, filtro padrão do painel.

### 4.1 Painel “Análise da arrecadação”

A tela inicial do painel (Figura 6) tem três áreas. À esquerda ficam os **filtros**: base (arrecadação ou autuações), período, meses, substâncias com busca, tipo de titular, municípios da comparação e forma de calcular as médias. No topo, uma **manchete** escrita em linguagem simples se reescreve a cada filtro. No filtro padrão, ela informa que, de 2022 a 2026, as duas cidades recolheram R$ 10,87 bilhões, 87,8% do total da região. Logo abaixo, seis **cartões** trazem os totais e as médias de referência, com a relação “quantas vezes a média”. As abas no alto levam às demais páginas, mantendo os filtros em comum.

As seções seguintes da página respondem, cada uma, a uma pergunta. A **evolução anual** (Figura 7) mostra quanto cada cidade arrecadou por ano, com os demais municípios da região empilhados; o ano corrente é marcado como parcial. A **comparação com as médias** (Figura 8) usa escala logarítmica, porque a distância até a média brasileira chega a mais de 500 vezes, e traz uma tabela com os múltiplos por ano.

O **ranking da região** (Figura 9) ordena os 12 municípios da RI Carajás e sobrepõe, como linhas tracejadas, as três médias de referência. A **série mês a mês** (Figura 10) sombreia em cinza os meses que a ANM ainda não publicou por completo, uma das respostas aos problemas de dados descritos no Capítulo 5. O **mapa de calor** (Figura 11) cruza município e ano em escala logarítmica, deixando visível a concentração da arrecadação nas duas cidades.

Todas as seções têm, no rodapé, a fonte do dado e botões para baixar a imagem (PNG) e os dados do gráfico (CSV no padrão brasileiro). O painel foi desenhado também para o celular (Figura 12): os filtros passam para uma gaveta, as abas ficam roláveis e a manchete ganha destaque.

**Figura 6 –** Painel “Análise da arrecadação”: filtros, manchete e cartões-síntese Fonte: <https://obcefem-api.vercel.app>. Captura em 29/11/2026.

**Figura 7 –** Seção “Evolução anual” do painel de arrecadação

Fonte: <https://obcefem-api.vercel.app>. Captura em 29/11/2026.

**Figura 8 –** Seção “Comparação com as médias da região, do Pará e do Brasil”, com gráfico em escala logarítmica e tabela de múltiplos

Fonte: <https://obcefem-api.vercel.app>. Captura em 29/11/2026.

**Figura 9 –** Seção “Ranking da região”, com as médias de referência como linhas tracejadas

Fonte: <https://obcefem-api.vercel.app>. Captura em 29/11/2026.

**Figura 10 –** Seção “Mês a mês”; a faixa cinza marca os meses ainda incompletos na base da ANM Fonte: <https://obcefem-api.vercel.app>. Captura em 29/11/2026.

**Figura 11 –** Seção “Município × ano” (mapa de calor em escala logarítmica)

Fonte: <https://obcefem-api.vercel.app>. Captura em 29/11/2026.

**Figura 12 –** Painel no celular

**Figura 13 –** Seção “Substâncias”: ferro e cobre concentram a arrecadação

Fonte: <https://obcefem-api.vercel.app>. Capturas em 29/11/2026.

### 4.2 Painel “Análise da distribuição”

A segunda aba (Figura 14) mostra para onde vai a CFEM arrecadada. A manchete traduz a regra legal em valores: dos R$ 10,87 bilhões gerados pelas duas cidades de 2022 a 2026, R$ 6,52 bilhões (60%) ficam com as duas prefeituras. O filtro “Regra de distribuição”, exclusivo desta página, permite aplicar a lei vigente em cada ano ou simular a regra atual em todos os anos. Um quadro expansível (“Como a CFEM é distribuída?”) explica as regras e as restrições de uso dos recursos.

O diagrama de fluxo (Figura 15) é a peça central da página: cada faixa sai da origem da arrecadação (Parauapebas, Canaã, demais municípios da RI Carajás e demais municípios do Pará, sem sobreposição) e chega ao destino da repartição legal, com a largura proporcional ao valor. A parcela da União é aberta em ANM, FNDCT, CETEM e IBAMA.

**Figura 14 –** Painel “Análise da distribuição”: manchete, cifras por destino e quadro explicativo das regras Fonte: <https://obcefem-api.vercel.app/distribuicao.html>. Captura em 29/11/2026.

**Figura 15 –** Diagrama de fluxo (Sankey) da CFEM arrecadada no Pará até cada destino legal Fonte: <https://obcefem-api.vercel.app/distribuicao.html>. Captura em 29/11/2026.

**Figura 16 –** “Destinos ano a ano” (à esquerda) e cota municipal comparada às médias (à direita) Fonte: <https://obcefem-api.vercel.app/distribuicao.html>. Captura em 29/11/2026.

### 4.3 Página de apresentação

A página de apresentação (Figura 17) é a porta de entrada do público. O menu organiza o conteúdo em _O Observatório _, _ CFEM_, _Aplicação dos recursos _, _ Dimensões _ e _ Metodologia_, com um botão de acesso direto à plataforma. A abertura apresenta a missão e o lema “Participe. Acompanhe. Transforme.”, com indicadores do escopo do projeto.

**Figura 17 –** Página de apresentação do Observatório da CFEM: abertura e menu principal Fonte: <https://victorsantiago.github.io/obcefem>. Captura em 29/11/2026.

A seção “Siga o dinheiro” (Figura 18) transforma a trilha da Figura 1 em cartões, cada um com a pergunta, o número-chave, a fonte e o status do módulo. Os dois primeiros já mostram valores reais: R$ 10,87 bilhões arrecadados e R$ 6,52 bilhões de cota municipal estimada.

**Figura 18 –** Seção “Siga o dinheiro”: os cinco degraus com número-chave e status Fonte: <https://victorsantiago.github.io/obcefem>. Captura em 29/11/2026.

A seção de dimensões (Figura 19) apresenta as quatro dimensões de análise, seus temas e as fontes previstas, com acesso aos protótipos. A seção de funcionalidades (Figura 20) mostra o que a plataforma oferece e o que está previsto, cada item com seu selo de status. Por fim, a seção dos municípios (Figura 21) apresenta Parauapebas e Canaã dos Carajás com dados do Censo 2022 e da ANM.

### 4.4 Páginas das dimensões

As quatro páginas de dimensão seguem o mesmo modelo (Figura 22): um seletor no topo troca de dimensão; a barra _Comparar _ liga e desliga as séries (Parauapebas, Canaã dos Carajás e as médias de referência); o filtro de período vale para todos os gráficos; e as abas temáticas organizam o conteúdo. O botão _ Download _ exporta os dados, e o botão _ Assistente_ abre a conversa sobre a página.

O princípio de cada aba é colocar o **gasto ao lado do resultado**. Na aba Educação da dimensão social (Figura 23), a despesa per capita em educação (função 12) e sua divisão por subfunção aparecem acima das notas do IDEB e da distorção idade-série. Cada cartão traz o selo **real** ou **fictício**, a fonte, a exportação e o botão _Perguntar_.

A Figura 24 mostra o **explorador da despesa por função e subfunção**, detalhado no Capítulo 6. O usuário escolhe a etapa (empenhada, liquidada ou paga), a medida e o ano, e pode buscar por palavras do dia a dia. As colunas comparam as duas cidades com as três médias; ao clicar em uma função, o gráfico abaixo mostra sua evolução.

**Figura 19 –** Seção “Dimensões de análise”

Fonte: <https://victorsantiago.github.io/obcefem>. Captura em 29/11/2026.

**Figura 20 –** Seção “Funcionalidades da plataforma”, com o status de cada funcionalidade

Fonte: <https://victorsantiago.github.io/obcefem>. Captura em 29/11/2026.

**Figura 21 –** Seção “Área de atuação”: Parauapebas e Canaã dos Carajás

Fonte: <https://victorsantiago.github.io/obcefem>. Captura em 29/11/2026.

**Figura 22 –** Páginas-protótipo das quatro dimensões de análise

Fonte: <https://victorsantiago.github.io/obcefem>. Capturas em 29/11/2026.

**Figura 23 –** Aba Educação da dimensão social: gasto por função e subfunção ao lado dos indicadores de aprendizagem

Fonte: <https://victorsantiago.github.io/obcefem/dimensao-social.html>. Captura em 29/11/2026.

Por fim, a Figura 25 mostra o protótipo do assistente aberto na aba Educação. Ele identifica o que o usuário está vendo (“Vendo Educação, 1989–2026, 5 comparações”), responde com os números da própria página, sugere perguntas e avisa, no rodapé, que as respostas do protótipo são montadas a partir dos dados da página, sem IA. O trabalho de IA que vai substituir essa camada é tratado no Capítulo 8.

**Figura 24 –** Explorador da despesa por função e subfunção (valores ainda ilustrativos, conforme o selo) Fonte: <https://victorsantiago.github.io/obcefem/dimensao-economica.html>. Captura em 29/11/2026.

**Figura 25 –** Protótipo do assistente conversacional aberto sobre a aba Educação

Fonte: <https://victorsantiago.github.io/obcefem/dimensao-social.html>. Captura em 29/11/2026.

## 5 DADOS DA ANM E TRAVA DE VALIDAÇÃO

### 5.1 Fonte e recorte

Os dados da CFEM vêm do portal de dados abertos da ANM (AGÊNCIA NACIONAL DE MINERAÇÃO, 2026), que publica a arrecadação em arquivos CSV por período (`CFEM_Arrecadacao_2002_2006.csv` a `CFEM_Arrecadacao_2022_2026.csv`) e as autuações em um arquivo próprio (`CFEM_Autuacao.csv`). Somados, os arquivos de arrecadação ultrapassam 320 MB; o do período corrente tem cerca de 100 MB.

O recorte adotado tem três níveis:

- **foco**: Parauapebas e Canaã dos Carajás;

- **região**: os 12 municípios da RI Carajás (Bom Jesus do Tocantins, Brejo Grande do Araguaia, Canaã dos Carajás, Curionópolis, Eldorado do Carajás, Marabá, Palestina do Pará, Parauapebas, Piçarra, São Domingos do Araguaia, São Geraldo do Araguaia e São João do Araguaia);

- **referências**: média por município da RI Carajás, do Pará e do Brasil.

As médias podem ser calculadas sobre os municípios _com registro de CFEM_ no período (padrão) ou sobre _todos_ os municípios (12 na RI Carajás, 144 no Pará e 5.570 no Brasil, segundo o IBGE). Também é possível excluir as duas cidades-foco das médias, para evitar que elas puxem a própria referência para cima.

### 5.2 Problemas encontrados

O tratamento dos arquivos ao longo do período revelou um conjunto de problemas que, combinados, tornavam arriscado publicar os dados de forma automática e direta. A Tabela 4 resume cada problema e a solução adotada.

**Tabela 4 –** Problemas encontrados nos dados e no portal da ANM e soluções adotadas

|**Problema**|**Risco para o Observatório**|**Solução adotada**|
|---|---|---|
|**Arquivos servidos incompletos.** Em algumas execuções, o portal entregou arquivos com anos já encerrados faltando valores ou registros.|Publicar quedas falsas na arrecadação e induzir leituras erradas sobre os municípios.|**Trava de segurança** (Seção 5.3): o arquivo novo é comparado à versão publicada; se a diferença passar do limite, nada é publicado.|
|**Regravação diária de todos os arquivos.** A ANM regrava todo o diretório por volta das 6h, inclusive os períodos encerrados; a data de modificação muda mesmo sem mudança no conteúdo.|Reprocessar e republicar sem necessidade; impossibilidade de saber se algo mudou pela data.|Versão dos dados pelo **conteúdo** (SHA-256 de cada arquivo). Se o conteúdo é idêntico, nada é reprocessado.|
|**Alteração retroativa de meses passados.** Guias que chegam com atraso preenchem meses antes incompletos.|Uma atualização apenas incremental deixaria essas correções de fora.|**Recarga completa** do arquivo do período corrente a cada atualização (cerca de 5 s de processamento).|
|**Ano corrente parcial.** Em 19/11/2026, o volume de registros de 2026 só era completo até junho.|Comparar 2026 com anos completos subestimaria o ano corrente.|Ano marcado como parcial nas respostas da API; meses incompletos sombreados; filtro de meses para comparar períodos equivalentes (ex.: jan.–jun.).|
|**Cadeia de certificados incompleta.** O portal enviou, em alguns momentos, a cadeia TLS sem as autoridades intermediárias.|Falha do download automatizado, interrompendo a atualização.|Complemento automático das intermediárias pelo endereço _CA Issuers_(AIA) do certificado, sem desativar a verificação (resolvido em 09/11).|
|**Bloqueio de acesso externo.** Sites do governo podem recusar conexões de fora do Brasil, como as dos servidores do GitHub.|Impossibilidade de baixar os dados no ambiente automatizado.|Rota alternativa documentada: gerar os dados em máquina local e publicar o resultado. A série histórica foi gerada dessa forma.|
|**Hospedagem sem servidor.** A Vercel não permite gravar em disco nem manter um processo de atualização.|Inviabilidade de baixar e processar 100 MB a cada acesso.|Modo **pré-processado**: os dados validados (2,3 MB em parquet) são versionados no repositório e cada commit dispara um novo deploy.|
|**Inconsistências de nomenclatura.** A mesma substância aparece com nomes diferentes (ex.: “FERRO” e “MINÉRIO DE FERRO”); nomes de municípios variam em acentuação e caixa.|Rankings e somas fragmentados.|Agrupamento de substâncias (opcional) e normalização de nomes (maiúsculas, sem acento) antes do cruzamento com a lista da RI Carajás.|
|**Início da série em maio de 2003.** O arquivo 2002–2006 não traz os meses anteriores.|Comparação indevida de 2003 com anos completos.|Ano de 2003 rotulado como “desde mai.” e marcado como parcial.|

### 5.3 Trava de segurança no fluxo de atualização

O problema mais grave foi o primeiro da Tabela 4: um arquivo incompleto não gera erro, apenas números menores. Sem uma verificação, ele seria publicado automaticamente e exibido como se a arrecadação de anos passados tivesse caído. Por isso, o fluxo de atualização passou a ter uma etapa obrigatória de validação _antes_ de qualquer dado ser incorporado ao protótipo (Figura 26).

**Figura 26 –** Fluxo de atualização dos dados da ANM com a trava de validação Fonte: elaboração própria, a partir do workflow `atualizar-dados.yml` e do script `gerar_dados.py`.

As regras de validação, resumidas na Tabela 5, diferem entre a atualização diária e a carga única da série histórica.

**Tabela 5 –** Regras de validação aplicadas antes da incorporação dos dados

||**Atualização diária (2022–2026)**|**Carga da série histórica (2003–2021)**|
|---|---|---|
|Frequência|Duas vezes ao dia (a segunda como reserva, pois o agendador do GitHub pode atrasar ou pular execuções)|Uma única vez, por acionamento manual|
|Referência|Versão já publicada|Consistência interna de cada ano|
|Regra|Nenhum ano encerrado pode perder mais de 2% do valor; a região não pode perder registros|Cada ano precisa ter os 12 meses; nenhum mês pode ter menos de 35% da mediana de registros do próprio ano|
|Se reprovar|Nada é publicado; a execução termina com aviso (código 2)|Nada é gravado; o resumo mostra os meses com problema|
|Conferência|Resumo lista os anos que caíram e o tamanho dos arquivos|Tabela de totais por ano (Brasil, Pará, RI Carajás, Canaã + Parauapebas)|
|Exceção|Publicação forçada, quando a ANM corrige valores para menos de forma legítima|Gravação forçada, após conferência|

Fonte: elaboração própria.

Cada execução termina em um de três estados, visíveis na aba _Actions_ do repositório: **verde** (dados novos publicados ou nenhuma mudança), **verde com aviso amarelo** (a trava barrou um arquivo suspeito; quando a ANM corrigir, a execução seguinte publica sozinha) e **vermelho** (erro real, com aviso por e-mail). Separar a trava do erro evita alarmes falsos: um arquivo incompleto é um comportamento esperado do portal, não uma falha do Observatório.

**Princípio adotado**

Nenhum número chega ao público sem ter passado por uma verificação explícita. Esse princípio, consolidado com os dados da ANM, será estendido às próximas fontes (Siconfi e indicadores das dimensões) e é também a base do assistente conversacional, que só deverá responder a partir de dados validados.

### 5.4 Primeiros resultados

Com a série consolidada, o protótipo já permite comparar a arrecadação das duas cidades com as três referências. A Figura 27 mostra a evolução de 2018 a 2025, período sob a regra atual de repartição. A escala é logarítmica, porque a distância entre as cidades-foco e a média brasileira é de duas a três ordens de grandeza.

A Tabela 6 sintetiza o período 2022–2025. Somadas, as duas cidades arrecadaram R$ 9,82 bilhões, o que corresponde a 88,9% do total recolhido pelos 12 municípios da RI Carajás (R$ 11,05 bilhões). Pela regra vigente, a cota municipal estimada, isto é, o que deveria chegar às prefeituras, soma R$ 3,06 bilhões para Parauapebas e R$ 2,84 bilhões para Canaã dos Carajás. É esse o valor que servirá de ponto de partida para a análise do gasto (Capítulo 6).

**Figura 27 –** Arrecadação anual da CFEM: Parauapebas e Canaã dos Carajás × média por município da RI Carajás, do Pará e do Brasil (2018–2025) Fonte: AGÊNCIA NACIONAL DE MINERAÇÃO (2026); elaboração própria pela API do Observatório (versão dos dados `9e88fb66d14b`). Valores nominais. Médias calculadas sobre os municípios com registro no período.

**Tabela 6 –** Arrecadação da CFEM no período 2022–2025 e relação com as médias de referência

|**Município**|**Arrecadado (R$ bi)**|**× média RI Carajás**|**× média do Pará**|**× média do Brasil**|
|---|---|---|---|---|
|Parauapebas|5,09|5,1|36|555|
|Canaã dos Carajás|4,73|4,7|33|516|

Fonte: AGÊNCIA NACIONAL DE MINERAÇÃO (2026); elaboração própria. Valores nominais. Médias por município: RI Carajás R$ 1,00 bi (11 municípios com registro); Pará R$ 143,46 mi (84); Brasil R$ 9,18 mi (3.217). Múltiplos arredondados como no painel.

O ano de 2021 marca o pico da série recente, com R$ 2,46 bilhões em Parauapebas e R$ 1,86 bilhão em Canaã. Em 2024, os dois municípios ficam praticamente empatados (R$ 1,41 bilhão e R$ 1,38 bilhão), e em 2025 Canaã passa à frente. Em todo o período, a média da RI Carajás fica bem abaixo das duas cidades, o que mostra a concentração da arrecadação regional nelas.

## 6 EXPLORAÇÃO DA DESPESA POR FUNÇÃO E SUBFUNÇÃO

Saber quanto da CFEM deveria chegar às prefeituras é apenas o começo. A pergunta seguinte é _onde esse dinheiro foi gasto_. Como a CFEM não é uma receita vinculada a um programa específico, ela se mistura às demais receitas municipais. A forma mais consistente de observar o destino dos recursos é, então, a despesa municipal pela **classificação funcional**, comum a todos os entes da federação.

### 6.1 A classificação funcional

A Portaria MOG nº 42/1999 organiza a despesa pública em _funções _ (o maior nível de agregação das áreas de atuação do governo, como Saúde ou Educação) e _ subfunções_ (partes de cada função, como Atenção Básica ou Ensino Fundamental) (BRASIL. Ministério do Orçamento e Gestão, 1999). Os municípios declaram essa despesa anualmente ao Tesouro Nacional na Declaração de Contas Anuais (DCA), disponível no Siconfi. O Anexo I-E da DCA traz a despesa por função e subfunção (BRASIL. Secretaria do Tesouro Nacional, 2026).

A classificação também permite verificar as restrições legais de uso: a Lei nº 13.540/2017 veda a aplicação dos recursos da CFEM em pagamento de dívida e no quadro permanente de pessoal e determina que pelo menos 20% sejam destinados preferencialmente à diversificação econômica, ao desenvolvimento mineral sustentável e ao desenvolvimento científico e tecnológico (BRASIL, 2017). As funções e subfunções priorizadas no protótipo estão na Tabela 7.

**Tabela 7 –** Funções e subfunções priorizadas no explorador e sua relação com as dimensões

|**Função**|**Subfunções (código)**|**Dimensão**|
|---|---|---|
|04 Administração|Planejamento e Orçamento (121); Administração Geral (122); Tecnologia da Informação (126); Comunicação Social (131)|Institucional|
|06 Segurança Pública|Policiamento (181); Defesa Civil (182); Informação e Inteligência (183)|Social|
|08 Assistência Social|Assistência ao Idoso (241); à Criança e ao Adolescente (243); Comunitária (244)|Social|
|10 Saúde|Atenção Básica (301); Assistência Hospitalar e Ambulatorial (302); Suporte Profilático e Terapêutico (303); Vigilância Sanitária (304); Vigilância Epidemiológica (305)|Social|
|12 Educação|Ensino Fundamental (361); Ensino Médio (362); Ensino Superior (364); Educação Infantil (365); EJA (366); Educação Especial (367)|Social|
|15 Urbanismo|Infraestrutura Urbana (451); Serviços Urbanos (452); Transportes Coletivos Urbanos (453)|Econômica|
|16 Habitação|Habitação Rural (481); Habitação Urbana (482)|Social|
|17 Saneamento|Saneamento Básico Rural (511); Saneamento Básico Urbano (512)|Ambiental|
|18 Gestão Ambiental|Preservação e Conservação Ambiental (541); Controle Ambiental (542); Recuperação de Áreas Degradadas (543)|Ambiental|
|19 Ciência e Tecnologia|Desenvolvimento Científico (571); Difusão do Conhecimento Científico e Tecnológico (573)|Econômica|
|20 Agricultura|Abastecimento (605); Extensão Rural (606); Promoção da Produção Agropecuária (608)|Econômica|
|22 e 23 Indústria; Comércio e Serviços|Promoção Industrial (661); Promoção Comercial (691); Turismo (695)|Econômica|
|28 Encargos Especiais|Serviço da Dívida Interna (843); Outros Encargos Especiais (846)|Institucional|

Fonte: BRASIL. Ministério do Orçamento e Gestão (1999). O explorador inclui ainda as funções 01, 03, 09, 13, 26 e 27.

### 6.2 Coleta da despesa e da CFEM no Siconfi

O avanço mais importante do período nesta frente foi um notebook em Google Colab (OBSERVATÓRIO DA CFEM, 2026b) que baixa os dados contábeis oficiais dos municípios na API do Siconfi (Tesouro Nacional) e responde, para cada município e ano, a duas perguntas: **quanto entrou de CFEM** e **em quais funções e subfunções foi gasto**, separando o gasto feito com a fonte da CFEM do gasto feito com as demais receitas (“não CFEM”). Com ele, o projeto passa a ter dados reais para os degraus 3 e 4 da trilha “Siga o dinheiro” (Figura 1).

#### 6.2.1 Fontes e escopo

O notebook combina duas bases do Siconfi:

- a **Matriz de Saldos Contábeis (MSC) orçamentária**, disponível desde 2019, que permite cruzar a despesa por _fonte de recursos_, função e subfunção e, assim, isolar o que foi pago com a CFEM. Usa-se o saldo de dezembro; no ano corrente, o último mês publicado (setembro, para 2026);

- a **Declaração de Contas Anuais (DCA)**, cujo Anexo I-C (receitas) serve para reconhecer a natureza de receita da CFEM e para a conferência, e cujo Anexo I-E (despesa por função) serve para conferir o total da despesa.

A coleta cobre 2019 a 2026 e foi feita em dois níveis (Tabela 8). No Pará, foram processados os 144 municípios. No Brasil, a DCA de todos os municípios foi usada para uma triagem de quem recebeu CFEM e, em seguida, a MSC desses municípios foi baixada. Dos 5.570 municípios do país, 4.678 passaram para essa etapa: os 144 do Pará e 4.534 de outros estados que registraram receita de CFEM em pelo menos um ano. Os 892 restantes não receberam CFEM em nenhum ano do período e, por isso, não têm gasto com a CFEM a separar. A coleta é retomável e guarda cache: na primeira vez, o Brasil leva de 2 a 3 horas; com o cache, a reexecução completa leva cerca de 4,5 minutos. O ritmo de requisições se ajusta sozinho quando a API do Tesouro recusa por excesso de chamadas (HTTP 429).

**Tabela 8 –** Escopo da coleta do Siconfi realizada pelo notebook

|**Item**|**Quantidade**|
|---|---|
|Anos cobertos|2019–2026 (2026 até setembro)|
|Municípios do Pará processados (MSC)|144|
|Consultas à DCA para a triagem nacional (5.426 municípios fora do Pará × 7 anos)|37.982|
|Municípios fora do Pará com CFEM na DCA|4.534|
|Municípios com MSC processada: os 144 do Pará e os 4.534 de fora do Pará com CFEM|4.678|
|Municípios classificados pela ANM (produtor, não produtor, não recebe), 2007–2026|5.572|

Fonte: saídas do notebook OBSERVATÓRIO DA CFEM (2026b).

#### 6.2.2 Como o notebook garante que o valor é CFEM

A dificuldade central é que a CFEM entra no orçamento municipal como qualquer outra receita e os códigos mudam ao longo do tempo. O notebook resolve isso com quatro regras (Figura 28):

1. **A receita é reconhecida pelo nome oficial, e não por um código fixo.** Em cada ano, o notebook procura na DCA a natureza de receita descrita como cota-parte da compensação financeira pela exploração de recursos minerais. Isso resulta em `1.7.1.8.02.2` até 2021 e `1.7.1.2.51` a partir de 2022 (e as variantes `1.7.2.x`). Descrições parecidas são rejeitadas e listadas, com o motivo: receita patrimonial (`1.3.4.4`), compensação de perdas de ICMS ligada à CFEM (`1.7.1.9.63`), ressarcimento por lavra ilegal (`1.9.2.3.05`), receitas intraorçamentárias (`7.x`), recursos hídricos e petróleo.

2. **A fonte de recursos da CFEM é descoberta em cada município e ano**, pela fonte em que essa receita entrou, sem código fixo. Em Parauapebas e Canaã dos Carajás, por exemplo, a CFEM entrou na fonte 940 de 2019 a 2021 e na fonte 708 a partir de 2022.

3. **Só conta como CFEM a fonte “pura”**: pelo menos 95% da receita da fonte precisa ser CFEM. Se a prefeitura misturou a CFEM com outras receitas, o ano é marcado e não entra nas médias no modo estrito.

4. **Conferência com a DCA**: a receita de CFEM calculada pela MSC é comparada com a declarada no Anexo I-C, e o total da despesa liquidada com o Anexo I-E.

**Figura 28 –** Regras do notebook para separar a despesa paga com a CFEM

Fonte: elaboração própria, a partir de OBSERVATÓRIO DA CFEM (2026b).

As definições contábeis seguem o Anexo I-E da DCA: _empenhado _ corresponde às contas 6.2.2.1.3.01 a 07, _ liquidado _ às contas .03, .04 e .07, e _ pago_ à conta .04; despesas intraorçamentárias (modalidade 91) ficam de fora. O gasto “não CFEM” é a despesa total da função ou subfunção menos a parte paga com a fonte da CFEM. A população de cada município vem da própria DCA do ano, para o cálculo per capita.

#### 6.2.3 Validação

A regra reproduz o demonstrativo oficial: para Parauapebas e Canaã dos Carajás, a receita de CFEM calculada pela MSC é **idêntica** à declarada na DCA em todos os anos de 2019 a 2025, e a despesa liquidada total coincide com o Anexo I-E dentro da tolerância de 0,5% (Tabela 9). Esse resultado dá segurança para estender a mesma regra aos demais municípios.

#### 6.2.4 Situação dos municípios do Pará

A identificação da CFEM depende de como cada prefeitura registra a receita e a despesa. Por isso, o notebook atribui um _status _ a cada município e ano (Tabela 10). O quadro do Pará mostra a melhora da contabilidade a partir de 2022, com mais municípios separando a CFEM numa fonte própria, mas também um ponto de atenção: muitos municípios recebem CFEM e quase nada sai da fonte (_ receita sem despesa_), o que geralmente indica despesa lançada em recursos livres. O próprio caso de Parauapebas em 2019 é assim: a receita entrou na fonte 940, mas o gasto foi registrado em recursos livres.

**Tabela 9 –** Conferência do notebook com a DCA: Parauapebas e Canaã dos Carajás (R$ milhões)

|**Ano**|**Parauapebas: receita de CFEM**|**Parauapebas: despesa total do município (todas as fontes)**|**Parauapebas: DCA**|**Canaã dos Carajás: receita de CFEM**|**Canaã dos Carajás: despesa total do município (todas as fontes)**|**Canaã dos Carajás: DCA**|
|---|---|---|---|---|---|---|
|2019|679,4|1.513,9|ok|413,0|487,3|ok|
|2020|878,3|1.910,3|ok|676,1|839,8|ok|
|2021|1.486,0|2.407,5|ok|1.114,1|725,0|ok|
|2022|864,5|3.004,2|ok|662,0|1.143,9|ok|
|2023|713,4|2.723,7|ok|625,9|1.495,6|ok|
|2024|763,0|2.851,0|ok|745,1|1.895,1|ok|
|2025|683,7|2.448,6|ok|753,8|1.669,9|ok|

Fonte: saídas do notebook OBSERVATÓRIO DA CFEM (2026b). A despesa total inclui o gasto pago com todas as receitas do município, e não apenas com a CFEM; o gasto pago com a CFEM está na Figura 29. “ok”: receita de CFEM igual à da DCA (Anexo I-C) e despesa liquidada total, exceto intraorçamentária, igual à do Anexo I-E, com tolerância de 0,5%.

**Tabela 10 –** Status da identificação da CFEM nos 144 municípios do Pará, por ano

|**Ano**|**Identificado**|**Parcial**|**Não identificável**|**Receita sem despesa**|**Sem CFEM**|**Sem dados**|
|---|---|---|---|---|---|---|
|2019|1|1|34|6|96|6|
|2020|2|0|52|1|83|6|
|2021|4|0|53|1|86|0|
|2022|20|0|11|34|79|0|
|2023|22|0|9|40|73|0|
|2024|29|0|10|58|47|0|
|2025|28|1|13|65|37|0|
|2026|27|1|12|63|31|10|

Fonte: saídas do notebook OBSERVATÓRIO DA CFEM (2026b). _Identificado _: CFEM em fonte própria; _ parcial _: parte da CFEM em fonte misturada; _ não identificável _: CFEM só em fonte misturada; _ receita sem despesa_: despesa da fonte inferior a 5% da receita de CFEM.

#### 6.2.5 Unidades de comparação e produtos gerados

As comparações seguem as unidades do Observatório: Parauapebas, Canaã dos Carajás, média da RI Carajás e médias do Pará e do Brasil, com a opção de retirar as duas cidades das médias. Para que a média estadual e a nacional comparem municípios semelhantes, o notebook usa o arquivo de distribuição da CFEM da ANM para classificar cada município, em cada ano, como **produtor** (pelo menos 50% da CFEM recebida como produtor) ou **não produtor** (recebe principalmente como afetado). A ANM serve apenas para classificar; receita e despesa vêm sempre da contabilidade municipal. Parauapebas e Canaã são produtores em todos os anos.

A partir da coleta, o notebook gera, sem novos downloads:

- **planilhas de comparação por ano** (2019–2026), com função e subfunção e, para cada unidade, CFEM, não CFEM, total e percentual da CFEM, em R$ e em R$ por habitante, além da lista de municípios que entraram em cada média;

- **144 planilhas, uma por município do Pará**, com todos os anos, e uma base completa em CSV por ano;

- **planilhas de** 4.678 **municípios do Brasil** (todos os que receberam CFEM em algum ano de 2019 a 2026, além dos 144 do Pará), organizadas em um arquivo por UF (26 UFs);

- **a classificação ANM de** 5.572 **municípios** em 20 anos (2007–2026);

- as mesmas saídas nos estágios **empenhado** (critério do Painel Royalties do TCM-PA) e pago, além do liquidado;

- um **painel interativo** no próprio Colab, com filtros de unidade, ano, estágio, função e subfunção, métrica, agregação (média, mediana ou soma), modo estrito ou proporcional e exclusão das duas cidades das médias.

### 6.3 Primeiros resultados: quanto chegou e quanto foi gasto com a CFEM

A Figura 29 compara, para as duas cidades, a receita de CFEM registrada pela prefeitura com a despesa liquidada paga com a fonte da CFEM. Como o dinheiro é fungível dentro da fonte, a despesa de um ano pode usar saldo de anos anteriores; por isso há anos em que a despesa com a CFEM supera a receita (Parauapebas em 2022 e 2023, Canaã em 2022).

O peso da CFEM no gasto municipal é alto nas duas cidades. Em 2025, a despesa liquidada com a fonte da CFEM correspondeu a cerca de **26,5%** da despesa liquidada total de Parauapebas e a **35,5%** da de Canaã dos Carajás. Em Canaã, essa participação passou de 60% em quase todos os anos de 2019 a 2022.

O notebook também permite a primeira comparação entre o que _deveria _ chegar às prefeituras (cota de 60% estimada a partir da arrecadação da ANM, Capítulo 5) e o que _ chegou _ segundo a contabilidade municipal (Tabela 11). As diferenças são pequenas em 2022, 2023 e 2025 e maiores em 2024; elas são esperadas, porque o repasse é creditado nos meses seguintes ao recolhimento e pode ser retificado. Esse cruzamento será a base da página _ Repasse × gasto_.

**Figura 29 –** Receita de CFEM registrada pelas prefeituras e despesa liquidada com a fonte da CFEM (2019–2025)

Fonte: Siconfi (MSC e DCA); elaboração própria pelo notebook OBSERVATÓRIO DA CFEM (2026b). Valores nominais. Em 2019, Parauapebas registrou o gasto em recursos livres.

**Tabela 11 –** Cota municipal estimada (ANM) × receita de CFEM registrada pela prefeitura (Siconfi), em R$ milhões

|**Ano**|**Parauapebas: cota estimada (60%)**|**Parauapebas: receita no Siconfi**|**Canaã dos Carajás: cota estimada (60%)**|**Canaã dos Carajás: receita no Siconfi**|
|---|---|---|---|---|
|2022|831,1|864,5|636,4|662,0|
|2023|715,7|713,4|626,1|625,9|
|2024|847,8|763,0|826,9|745,1|
|2025|661,8|683,7|748,9|753,8|

Fonte: ANM (arrecadação, versão de dados `9e88fb66d14b`) e Siconfi (OBSERVATÓRIO DA CFEM, 2026b); elaboração própria. Comparação preliminar: a cota estimada não considera a defasagem entre recolhimento e repasse.

### 6.4 O explorador

O explorador, incorporado à página da dimensão econômica (Figura 24), permite ao usuário:

- escolher a **etapa da despesa** (empenhada, liquidada ou paga), a **medida** e o **ano**;

- abrir cada função para ver suas subfunções e clicar em uma linha para ver a evolução no tempo;

- comparar, lado a lado, **Parauapebas**, **Canaã dos Carajás**, a **média da RI Carajás**, a **média do Pará** e a **média do Brasil**;

- buscar funções por palavras do dia a dia (por exemplo, “posto de saúde” leva à Atenção Básica, “creche” à Educação Infantil e “guarda municipal” ao Policiamento), aproximando a classificação orçamentária do vocabulário do cidadão.

Além do explorador, as páginas das dimensões trazem séries de despesa _per capita_ por função (2013–2024) para Educação (12), Saúde (10), Segurança Pública (06), Urbanismo (15), Saneamento (17) e Gestão Ambiental (18), sempre ao lado de indicadores de resultado da mesma área, como o IDEB, a cobertura da atenção básica ou o acesso a esgoto adequado.

**Dados reais e ilustrativos**

Na versão publicada do protótipo, os valores do explorador ainda são **fictício**: o objetivo foi validar a navegação, a comparação com as médias e a linguagem. Os dados reais que vão substituí-los, com a despesa por função e subfunção, CFEM e não CFEM, para as duas cidades, a RI Carajás e as médias do Pará e do Brasil, **já foram gerados pelo notebook** da Seção 6.2; falta carregá-los na API e no explorador. Já as séries per capita de Educação (12), Saúde (10), Segurança Pública (06), Saneamento (17) e Agricultura (20), assim como a despesa de Canaã dos Carajás por função (2013–2025), usam dados **real**, a partir de levantamento do LAGEM com dados do Siconfi/FINBRA.

### 6.5 Questões metodológicas: o que foi resolvido e o que segue em aberto

O notebook respondeu à maior parte das questões levantadas na exploração inicial:

- **Etapa da despesa**: liquidado como padrão, com empenhado (critério do TCM-PA) e pago como alternativas, todos já gerados.

- **Normalização**: valores em R$ e em R$ por habitante, com a população declarada na DCA de cada ano.

- **Definição das médias**: média, mediana ou soma; com ou sem Parauapebas e Canaã; e grupos de comparação definidos pela ANM (produtores e não produtores do Pará e do Brasil), com a lista de municípios de cada média.

- **Cobertura e qualidade**: o _status_ de cada município e ano evita que ausência de dado ou CFEM misturada em recursos livres seja lida como gasto zero.

- **Ligação com a CFEM**: a separação CFEM × não CFEM por função e subfunção já existe, e o cruzamento com a cota estimada da ANM foi feito pela primeira vez (Tabela 11).

Seguem em aberto:

- a) **Valores reais**: as séries ainda são nominais; o deflator precisa ser definido e documentado.

- b) **Fungibilidade**: o notebook mostra quanto foi gasto com a fonte da CFEM em cada ano, e não de que ano veio cada real; a página precisa comunicar isso com clareza.

- c) **Municípios com CFEM em recursos livres**: no modo estrito, eles ficam fora das médias; o modo proporcional, que rateia as fontes mistas, precisa ser avaliado antes de ser oferecido ao público.

- d) **Grupo de não produtores**: a partir de 2023, a classificação pelo arquivo da ANM deixa de identificar não produtores (e cresce o número de municípios sem registro na ANM), o que deixa vazias algumas colunas de comparação; é preciso revisar o critério para esses anos.

- e) **Restrições legais de uso**: verificar, com a despesa por natureza, a vedação de uso da CFEM em dívida e quadro permanente de pessoal e a destinação mínima de 20% à diversificação econômica.

- f) **Multas e débitos em aberto**: autuações da ANM e débitos de CFEM de exercícios anteriores ainda não quitados pelas mineradoras representam recursos que deveriam chegar aos municípios e não aparecem na receita registrada; é preciso dimensioná-los e decidir como apresentá-los ao lado da cota estimada.

**Próximo passo**

Levar os dados do notebook para a API do Observatório, com o mesmo modelo de validação usado para a ANM (Capítulo 5): atualização periódica, conferência com a DCA antes da publicação e versão dos dados visível. Em seguida, substituir os valores ilustrativos do explorador e construir a página _Repasse × gasto_.

## 7 DADOS SOCIOECONÔMICOS E AMBIENTAIS

O último degrau da trilha “Siga o dinheiro” pergunta _o que mudou no município_. Para respondê-lo, o Observatório organiza os indicadores de resultado em quatro dimensões (social, econômica, ambiental e institucional), e cada dimensão cruza o gasto das prefeituras por função e subfunção (Capítulo 6) com indicadores da mesma área. No período, foram feitos o levantamento das fontes, a definição dos temas de cada dimensão e a incorporação de uma primeira leva de dados reais aos protótipos.

### 7.1 Temas e fontes por dimensão

A Tabela 12 apresenta os temas e as fontes de cada dimensão. As comparações seguem o mesmo padrão do restante da plataforma: Parauapebas e Canaã dos Carajás ao lado das médias da RI Carajás, do Pará e do Brasil.

**Tabela 12 –** Temas e fontes das quatro dimensões de análise

|**Dimensão**|**Temas**|**Fontes levantadas**|
|---|---|---|
|**Social**|População; trabalho e renda; educação; saúde; pobreza e vulnerabilidade; segurança e violência; moradia|IBGE (Censo 2022 e estimativas); MTE (RAIS e Novo CAGED); PNAD Contínua; INEP (Censo Escolar e IDEB); Ministério da Saúde (e-Gestor AB, DATASUS/SIM); Observatório do CadÚnico (MDS); Atlas da Violência (IPEA); FAPESPA; Siconfi|
|**Econômica**|Atividades produtivas; crescimento econômico; finanças municipais; distribuição da CFEM; investimento público|IBGE (PIB dos Municípios); FAPESPA; Siconfi/FINBRA (DCA, Anexos I-C, I-D e I-E); ANM e Observatório da CFEM; Banco Mundial (_Pink Sheet_, preços de commodities)|
|**Ambiental**|Uso do território; emissões de gases de efeito estufa; saneamento básico; cobertura vegetal; gestão de resíduos|MapBiomas (coleção 9); SEEG (Observatório do Clima); IBGE (Censo 2022, saneamento); SNIS; Siconfi|
|**Institucional**|Organização da gestão pública; legislação sobre a CFEM; capacidade administrativa; conselhos e participação; transparência fiscal|IBGE (MUNIC); Tesouro Nacional (Ranking da Qualidade da Informação); IDSC-BR (Instituto Cidades Sustentáveis); CLP (Ranking de Competitividade dos Municípios); IPEA; FAPESPA; legislação municipal|

Fonte: elaboração própria.

### 7.2 Situação dos protótipos

As quatro páginas de dimensão foram publicadas como protótipos navegáveis (Figura 22). As fontes levantadas aqui partem do mapeamento feito no laboratório de fontes (Capítulo 2). Cada gráfico traz o selo **real** ou **fictício**, para que o usuário saiba exatamente o que já é dado e o que ainda é ilustração. A Tabela 13 resume o estado de cada página.

**Tabela 13 –** Situação dos protótipos das dimensões ao fim de novembro de 2026

|**Dimensão**|**Gráficos**|**Com dados reais**|**Exemplos de gráficos com dados reais**|
|---|---|---|---|
|Social|34|19|Evolução da população (2000–2025); emprego formal por setor (2025); notas do IDEB e distorção idade-série (2023); mortalidade em menores de 5 anos (2023); famílias pobres no CadÚnico (jul./2026); despesa per capita em educação, saúde e segurança pública (2013–2024)|
|Econômica|17|7|PIB per capita (2010–2023); composição das receitas correntes de Canaã dos Carajás (2013–2024); peso da CFEM na receita corrente (2013–2024); divisão do ICMS na RI Carajás (2023); despesa de Canaã dos Carajás por função (2013–2025)|
|Ambiental|12|2|Saneamento nos domicílios (2022); despesa per capita em saneamento (2013–2024)|
|Institucional|10|2|Barômetro da Sustentabilidade (2022); Índice de Desenvolvimento Sustentável das Cidades, IDSC (2025)|
|**Total**|**73**|**30**||

Fonte: elaboração própria, a partir dos selos das páginas-protótipo.

Parte dos dados reais veio do levantamento já realizado pelo LAGEM/UFPA, apresentado no Curso Canaã (setembro de 2026), o que permitiu antecipar a validação da linguagem e dos gráficos com dados efetivos dos municípios.

### 7.3 Próximas etapas

- substituir progressivamente os gráficos **fictício** por dados reais, priorizando os que se ligam diretamente às funções de despesa (educação, saúde, saneamento, segurança e gestão ambiental);

- automatizar a ingestão das fontes com atualização periódica (IBGE, INEP, DATASUS, MapBiomas, SEEG), com as mesmas regras de validação antes da publicação;

- documentar, na página de metodologia, a origem, o período, a unidade e o cálculo de cada indicador;

- avaliar a espacialização por bairro e por jurisdição, prevista para os mapas interativos.

## 8 INTELIGÊNCIA ARTIFICIAL: ASSISTENTE CONVERSACIONAL

O assistente de inteligência artificial é uma das funcionalidades previstas para aproximar os dados da CFEM de cidadãos, conselheiros, gestores e educadores pouco familiarizados com painéis e tabelas. O compromisso assumido pelo Observatório é de uma **IA ética e explicável, alimentada por dados validados**. No período, o trabalho seguiu quatro frentes: o protótipo da interface, um levantamento sobre sistemas de análise conversacional de dados, a elaboração de um pipeline inicial e os primeiros testes com modelos de linguagem pequenos executados localmente.

### 8.1 Protótipo da interface

Em 11 de novembro, o assistente foi incluído nas quatro páginas de dimensão (Figura 25). O protótipo:

- abre um painel de conversa persistente (janela flutuante no computador e folha inferior no celular), que continua aberto ao navegar entre as dimensões;

- “vê” o estado da página (aba, período, comparações e dados de cada gráfico) por meio de uma interface exposta pela própria página;

- age sobre a página: troca de aba, altera período e comparações e leva o usuário até o gráfico que responde à pergunta;

- oferece botões _Perguntar_ nos gráficos e sugestões de perguntas.

Nesta versão, as respostas são montadas no navegador a partir dos dados da página, _sem_ modelo de linguagem. O objetivo foi validar a experiência de uso e o contrato entre assistente e página antes de escolher o modelo. Na versão final, a resposta virá de uma rota da API do Observatório (prevista como `POST /api/v1/assistente`).

### 8.2 Panorama de análise conversacional de dados

Em 12 de novembro, a equipe apresentou um panorama sobre sistemas de _Conversational Data Analysis_ (CDA) (OBSERVATÓRIO DA CFEM, 2026d). Os objetivos foram entender como esses sistemas são estruturados, decidir entre as estratégias “texto para SQL” e “texto para métricas” e listar cuidados para o projeto. Quatro tipos de sistema foram comparados (Tabela 14).

A literatura revisada, restrita a trabalhos publicados em periódicos e anais com revisão por pares, reforça a escolha por uma camada semântica (Tabela 15). Em bancos de dados empresariais, o GPT-4 acertou 16,7% das perguntas escrevendo SQL diretamente e 54,2% quando a pergunta foi respondida sobre um grafo de conhecimento do mesmo banco (SEQUEDA; ALLEMANG; JACOB, 2024). Outros achados relevantes: os modelos quase nunca percebem quando uma pergunta é ambígua (SAPARINA; LAPATA, 2024); em bancos reais com centenas de colunas, os melhores agentes resolviam uma pequena fração das tarefas no lançamento do Spider 2.0 (LEI et al., 2025); e a injeção de SQL pelo prompt funcionou em todos os modelos testados (PEDRO et al., 2025). Para o português, a tradução do Spider avaliada no SBSI 2025 oferece uma linha de base para comparar modelos na língua do Observatório (PEDROSO; PEREIRA; PEREIRA, 2025).

**Tabela 14 –** Tipos de sistemas de análise conversacional de dados

|**Tipo**|**Como funciona**|**Uso no Observatório**|
|---|---|---|
|RAG em texto|Recupera trechos de documentos, sem processamento numérico|Leis, FAQ, metodolo- gia e relatórios|
|Texto para SQL|O modelo lê o esquema, escreve e executa consultas; alta cobertura, pouca confiabilidade|Não recomendado como rota principal|
|Texto para métricas|Camada semântica com as métricas definidas em código (ex.: MetricFlow, LookML); o modelo só escolhe a métrica e os filtros|Rota preferencial para valores e compa- rações|
|Consultas parametri- záveis|O modelo devolve uma consulta pronta e seus parâmetros; baixa cobertura, alta previsibilidade|Perguntas recorren- tes (ex.: “quanto Canaã arrecadou em 2024?”)|

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026d).

**Tabela 15 –** Literatura sobre análise conversacional de dados considerada no panorama

|**Referência**|**Veículo**|**Destaque para o Observatório**|
|---|---|---|
|Quamar et al.(2022)|Foundations and Trends in Databases|Compara interfaces por regras, texto para SQL e híbridas; o BI conversacional usa modelos de consulta prontos|
|Sequeda, Allemang e Jacob(2024)|GRADES-NDA (ACM SIGMOD)|Acerto de 16,7% com SQL direto e 54,2% com grafo de conhecimento|
|Saparina e Lapata (2024)|NeurIPS|Modelos raramente reconhecem perguntas ambíguas|
|Lei et al.(2025)|ICLR|Bancos empresariais reais continuam difíceis para os melhores agentes|
|Pedro et al.(2025)|ICSE|Injeção de SQL pelo prompt em aplicações com LLM|
|Yao et al.(2026)|Findings of ACL|Um modelo aberto de 7 bilhões de parâmetros chega a 68,5% no benchmark BIRD|
|Pedroso, Pereira e Pereira(2025)|SBSI|Avaliação de LLMs em texto para SQL em português|

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026d).

**Aprendizados adotados como diretrizes**

- **Recusar é melhor que errar**: algumas perguntas não têm dados, e o sistema deve reconhecer isso.

- **O modelo escolhe, não calcula**: as contas ficam no código (na API do Observatório) e o modelo só descreve resultados já calculados.

- **Confirmar o tema antes de responder**, como fazem sistemas em produção (Uber e Pinterest), que identificam o assunto e confirmam as tabelas com o usuário.

- **Segurança**: a injeção de instruções pelo prompt continua sendo um problema e precisa ser tratada no desenho do sistema.

### 8.3 Pipeline inicial

A partir do panorama, a equipe montou um pipeline básico de recuperação aumentada por geração (RAG), executado localmente, para os primeiros testes (Figura 30). Ele combina duas entradas:

- um **corpus documental** de 35 documentos (30 PDFs e 5 páginas HTML), lidos com pyPDF e HTMLParser e divididos em 1.289 trechos de até 1.500 caracteres;

- **dados econômicos** da ANM, do World Bank Pink Sheet e do Banco Central do Brasil, organizados numa tabela mensal (12 municípios, 6 indicadores, 4.591 linhas) e resumidos em 8 “fichas de dados” textuais (correlações, volume × preço, perfil dos municípios).

Os 1.297 itens (1.289 trechos de lei e 8 fichas de dados) foram convertidos em vetores de 768 dimensões com o modelo de _embeddings_ EmbeddingGemma (300 milhões de parâmetros), formando um índice local. Para cada pergunta, o pipeline busca os 4 itens mais próximos por similaridade de cosseno, monta o prompt com instruções, trechos e pergunta e o envia a modelos de linguagem pequenos (SLMs) executados localmente.

### 8.4 Testes preliminares

Os primeiros testes usaram um conjunto de 15 perguntas de referência, cada uma com a resposta esperada, contendo 6 perguntas sobre a legislação relacionada a CFEM, 5 sobre os dados econômicos, 2 sem resposta na base e 2 fora do escopo do Observatório. As quatro últimas medem se o sistema recusa adequadamente, em vez de inventar uma resposta.

Foram testados três SLMs executados localmente, sendo estes o Qwen3.5-4B, o Granite 4.1 3B e o Ministral 3 3B. Todos possuem uma janela de contexto de 8.192 tokens e três temperaturas (0; 0,5; e 1), para observar o efeito da aleatoriedade na estabilidade das respostas, para um total de 135 execuções. Cada resposta foi classificada em relação à resposta esperada usando uma estratégia de “LLM como juiz”, usando o modelo Claude Sonnet 5.5, acessado via API, contando como acerto as respostas completas ou parciais que contenham o dado principal, conforme mostra a Tabela 16.

**Figura 30 –** Pipeline inicial de recuperação aumentada por geração (RAG) com modelos locais Fonte: elaboração própria, a partir da apresentação da equipe em reunião do projeto (Figura 55).

**Tabela 16 –** Testes preliminares com modelos de linguagem pequenos executados localmente

|Modelo|Parâmetros|Acertos em lei (em 6|Acertos em dados|Recusas (em 4|
|---|---|---|---|---|
|||perguntas e 3|(em 5 perguntas e 3|perguntas e 3|
|||temperaturas)|temperaturas)|temperaturas)|
|Qwen3.5-4B|4 bilhões|14 de 18|13 de 15|12 de 12|
|Granite 4.1 3B|3 bilhões|11 de 18|15 de 15|12 de 12|
|Ministral 3 3B|3 bilhões|14 de 18|14 de 15|12 de 12|

Fonte: elaboração própria. Configuração: EmbeddingGemma 300M, top-4 por similaridade de cosseno, contexto de 8.192 tokens, temperaturas 0; 0,5 e 1.

Nas perguntas relacionadas à legislação, Qwen e Ministral acertaram 14 das 18 respostas, enquanto Granite acertou 11. Nas relacionadas aos dados, Granite acertou todas as 15, enquanto Ministral e Qwen acertaram 14 e 13, respectivamente. Nas perguntas sem resposta na base e fora do escopo, as 36 respostas foram recusadas corretamente e nenhum modelo inventou informação. Porém, em 12 delas, a recusa veio com o motivo errado, ao responder “não encontrei essa informação” a uma pergunta que está fora do escopo da plataforma, sendo 3 no Qwen, 5 no Granite e 4 no Ministral.

Entre as temperaturas 0 e 0,5, os acertos quase não mudaram e não houve resposta com erro. As 5 respostas com erro ocorreram todas com temperatura 1, com Qwen e Ministral. O modelo Granite foi o mais estável, com praticamente o mesmo texto nas três temperaturas.

Os testes demonstraram a viabilidade de usar modelos locais para responder a perguntas sobre a CFEM, embora tenham ocorrido sem concorrência de requisições e com um escopo reduzido de perguntas, instruções e porte dos modelos. Outra observação importante é a estabilidade das respostas para configurações de temperatura entre 0 e 0,5, o que indica que respostas objetivas e apoiadas em dados, da forma como o observatório exige, podem ser alcançadas com uma temperatura fixa e baixa, onde foi decidido pela equipe usar o valor de 0.

### 8.5 Requisitos e arquitetura-alvo

Os resultados do período consolidaram os requisitos do assistente:

- R1. **Fidelidade aos dados**: nenhum número é gerado pelo modelo; todo valor vem da API ou dos dados da página, com fonte, período e selo **real** / **fictício**.

- R2. **Uso de ferramentas**: o modelo escolhe métricas e filtros de um catálogo fechado (texto para métricas), em vez de escrever consultas.

- R3. **Português do Brasil** claro, adequado a públicos sem formação técnica.

- R4. **Explicabilidade**: a resposta mostra de onde veio cada número e o que ele significa (por exemplo, arrecadação × cota municipal).

- R5. **Recusa adequada** de perguntas sem dados ou fora do escopo.

- R6. **Execução local ou em infraestrutura própria**, com custo compatível com uso público e aderência à LGPD.

- R7. **Proteção contra injeção de instruções** vindas do usuário ou de documentos.

A arquitetura-alvo (Figura 31) combina as duas rotas: o **RAG em texto** do pipeline inicial responde a perguntas conceituais e jurídicas, e uma **camada de métricas** sobre a API do Observatório responde a perguntas sobre valores, sempre com números calculados pelo código.

**Figura 31 –** Arquitetura-alvo do assistente conversacional

Fonte: elaboração própria.

Os próximos passos são registrar e comparar os resultados dos SLMs testados, ampliar o conjunto de perguntas de referência, definir o catálogo de métricas a partir das rotas já existentes da API e implementar a rota `/assistente`, substituindo as respostas montadas no navegador.

## 9 PLANEJAMENTO DA 1ª OFICINA DO OBSERVATÓRIO EM PARAUAPEBAS

Uma plataforma de transparência só cumpre sua função quando há pessoas e organizações que a usam. Por isso, além do trabalho técnico, o período incluiu o planejamento da **1ª Oficina do Observatório da CFEM: Transparência, Orçamento e Diagnóstico Participativo**, com o tema “Quem acompanha a CFEM? Juventude, comunidades e organizações sociais no acompanhamento dos royalties da mineração” (OBSERVATÓRIO DA CFEM, 2026a).

|**Dados da oficina**||
|---|---|
|**Local**|Parauapebas (PA),[local a confirmar]|
|**Data prevista**|Última semana de janeiro de 2027 (25 a 29), das 8h às 18h|
|**Temas**|(1) Emprego, trabalho, renda, diversificação e desenvolvimento econômico; (2) Educação e cultura; (3) Meio ambiente|
|**Execução**|Professores e parte da equipe da UFPA, com os colegas da Vale, que indicaram os participantes|

### 9.1 Objetivos

O objetivo geral é **iniciar a construção de uma rede de acompanhamento da CFEM** em Parauapebas e Canaã dos Carajás, articulando juventude, comunidades, empresa, governo e organizações sociais em torno dos dados do Observatório. Por ser a primeira oficina, o foco é a apresentação e a escuta, e não a pactuação de metas:

- conhecer o perfil dos participantes e suas percepções sobre os principais problemas dos municípios e onde eles ocorrem;

- apresentar os indicadores socioeconômicos da RI Carajás, os fundamentos legais da CFEM e os mecanismos de controle social;

- apresentar a plataforma do Observatório, suas fontes e a forma como está sendo construída;

- levantar, nos três temas, os problemas percebidos, onde ocorrem e que informações seriam necessárias para acompanhá-los;

- mapear os grupos presentes e formar um **Grupo de Trabalho**, com atividades assíncronas para os jovens.

### 9.2 Público e circuitos

O público reúne quem atua na educação ambiental e no entorno da Floresta Nacional (FLONA) de Carajás. Os participantes se organizam em dois circuitos paralelos, para garantir linguagem adequada e um espaço seguro para os jovens (Tabela 17).

**Tabela 17 –** Público da oficina por circuito

|**Circuito**|**Quem participa**|**Condução e cuidados**|
|---|---|---|
|Juventude|Estudantes do 8º ano de escolas de Parauapebas; Centro de Educação Ambiental de Parauapebas (CEAP) e projeto “Jovem Ambientalista”; três conselhos de jovens ambientalistas|Mediação pelo Comitê de Educação Ambiental, com apoio da UFPA; linguagem simples e pictogramas; autorização dos responsáveis para participação e uso de imagem|
|Comunidades e En- tidades|Representantes de comunidades locais e urbanas; entidades no contexto da FLONA (OAB, CREA, extrativistas)|Condução pela equipe UFPA, com postura neutra; acordos de convivência e Mural de Demandas para debates mais acalorados|
|Abertura e plenária|Vale; Prefeitura de Parauapebas (Secretaria de Educação/CEAP)|Falas de abertura; escuta e respostas na plenária|

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026a).

### 9.3 Metodologia

A oficina acontece em um único dia, em três partes: (1) apresentação e nivelamento; (2) dinâmica em estações temáticas; e (3) plenária, mapeamento dos atores e formação do Grupo de Trabalho. O fio condutor liga a percepção dos participantes aos dados da plataforma (Figura 32).

**Figura 32 –** Fio condutor da 1ª Oficina

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026a).

#### 9.3.1 Formulário de diagnóstico

Aplicado no credenciamento, por QR code ou em papel (cerca de 8 minutos), em duas versões: adultos e juventude. O formulário levanta quem são os participantes, os principais problemas em cada tema e onde ocorrem, o que sabem sobre a CFEM e os canais de transparência, como se informam e o interesse em participar do Grupo de Trabalho. Para estudantes menores de idade não se coletam nome nem contato, e os contatos de adultos só são registrados com autorização expressa, nos termos da LGPD. Os resultados são apresentados ao vivo na sessão da plataforma e servem de linha de base para as próximas oficinas.

#### 9.3.2 Transparência e canais de participação

A sessão sobre transparência apresenta os canais pelos quais a população pode saber quanto o município recebe, como o recurso é aplicado e como influenciar o orçamento (Tabela 18). Os mesmos canais são avaliados depois, na dinâmica, no “semáforo” de acompanhamento.

**Tabela 18 –** Canais de transparência e de participação no orçamento trabalhados na oficina

|**Canal**|**O que se encontra ou se faz**|**Base**|
|---|---|---|
|Arrecadação e distribui- ção da CFEM (ANM)|Quanto foi arrecadado e repassado a cada município, mês a mês|Lei nº 13.540/2017|
|Portal da Transparência municipal|Receitas e despesas da prefeitura|LC nº 101/2000, arts. 48 e 48-A; LC nº 131/2009|
|Audiências do PPA, LDO e LOA|Participar da elaboração do plano plurianual e do orçamento|LC nº 101/2000, art. 48, § 1º, I|
|Audiências de metas fis- cais|Acompanhar, a cada quadrimestre, as metas fiscais na Câmara|LC nº 101/2000, art. 9º, § 4º|
|Pedido de acesso à infor- mação|Perguntar formalmente onde a CFEM foi aplicada (20 dias, prorrogáveis por mais 10)|Lei nº 12.527/2011|
|Siconfi e TCM-PA|Relatórios fiscais, balanços e prestações de contas|RREO, RGF e contas anuais|
|Câmara e conselhos mu- nicipais|Sessões, comissões de orçamento, conselhos setoriais|Leis orgânicas e mu- nicipais|
|Legislação municipal so- bre a CFEM|Leis, fundos ou conselhos específicos (ex.: FMDS de Canaã dos Carajás)|Lei municipal nº 834/2018 (Canaã)|

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026a).

#### 9.3.3 Estações temáticas

Em cada circuito, três grupos de 5 a 8 pessoas percorrem três estações (uma por tema), com 40 minutos cada e rodízio entre as rodadas. Cada estação tem um anfitrião fixo, da equipe UFPA ou do Comitê, e cada grupo encontra o painel iniciado pelo grupo anterior para complementá-lo ou contestá-lo. O roteiro de cada estação tem cinco momentos (Tabela 19).

As fichas-síntese de cada tema reúnem o valor da CFEM recebida, o que a lei diz e os dados de partida: empregos formais por setor (RAIS/Novo CAGED) e peso da indústria no PIB (IBGE), no tema emprego e renda; IDEB, matrículas e infraestrutura escolar (INEP) e equipamentos culturais (MUNIC/IBGE), no tema educação e cultura; desmatamento (PRODES/INPE), queimadas, cobertura vegetal (MapBiomas), saneamento (Censo 2022) e barragens de mineração (SIGBM/ANM), no tema meio ambiente. Em todos os temas entra a despesa municipal correspondente (Siconfi). Essas fontes coincidem em grande parte com as levantadas no laboratório de fontes (Capítulo 2) e nas dimensões (Capítulo 7).

**Tabela 19 –** Roteiro de cada estação temática (40 minutos)

|**Momento**|**Pergunta orienta- dora**|**Como fazer**|**Produto**|
|---|---|---|---|
|1. Olhar o dado (8 min)|O que os dados mos- tram?|Ficha-síntese do tema, com dados da plataforma e a CFEM recebida|Leitura co- mum do dado|
|2. O problema que eu vejo (10 min)|Qual é o principal problema?|Cada pessoa escreve em post-it; o grupo agrupa e complementa|Painel de pro- blemas|
|3. Onde acontece (7 min)|Onde o problema é mais forte?|Adesivos vermelhos no mapa dos dois municípios e da FLONA|Mapa de pro- blemas|
|4. Como acompa- nhar (10 min)|Por qual canal eu fico sabendo ou co- bro?|Classificação dos canais no semáforo: verde, amarelo ou vermelho|Painel de ca- nais|
|5. Pergunta ao Ob- servatório (5 min)|Que dado eu quero ver na plataforma?|Cartões “Eu quero saber...”|Demandas para a plata- forma|

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026a).

#### 9.3.4 Programação

### 9.4 Materiais produzidos

Foram elaborados os impressos para a execução da dinâmica: seis cartazes A3 com as fichas-síntese (três para o circuito Comunidades e Entidades e três para o circuito Juventude, este com linguagem simples e o jogo “Adivinhe quanto a sua cidade recebe”), o cartaz do semáforo de canais e o cartaz dos acordos de convivência (Figura 33). Também foram preparados os formulários de diagnóstico, o termo de autorização para estudantes menores de idade e a lista de presença (Figura 34).

### 9.5 Ligação com a plataforma e continuidade

A oficina foi desenhada para alimentar o próprio Observatório:

- os valores das fichas-síntese serão atualizados a partir da plataforma na semana da oficina, o que exige que os painéis estejam com os dados mais recentes da ANM e, se possível, com os primeiros dados reais do Siconfi;

- os cartões “Eu quero saber. . . ” serão convertidos em demandas de dados e de indicadores para a plataforma;

**Tabela 20 –** Programação prevista da oficina

|**Horário**|**Atividade**|
|---|---|
|**Parte 1: Aprese**|**ntação e nivelamento**|
|08h00–08h30|Recepção e formulário de diagnóstico|
|08h30–09h10|Abertura: UFPA/Observatório, Prefeitura de Parauapebas (Educação/CEAP) e Vale|
|09h10–11h10|CFEM: de onde vem, para onde vai e como a população acompanha, com a Profa. Dra. Maria Amélia Rodrigues da Silva Enríquez (UFPA)|
|11h10–12h10|O Observatório da CFEM: fontes, construção e primeiros resultados, com o Prof. Dr. Victor Hugo S. C. Pinto e Prof. Dr. João Marcelo Brazão Protázio (UFPA)|
|**Parte 2: Estaçõ**|**es temáticas (dois circuitos paralelos)**|
|13h10–13h20|Orientação, acordos de convivência e divisão nos circuitos|
|13h20–15h40|Três rodadas de 40 minutos nas estações, com intervalo|
|15h40–16h00|Galeria: os participantes percorrem os painéis do outro circuito|
|**Parte 3: Síntese**|**e Grupo de Trabalho**|
|16h00–16h50|Plenária: juventude e, em seguida, comunidades e entidades; leitura cruzada com os dados da plataforma|
|16h50–17h35|Mapa de Atores, formação do Grupo de Trabalho e missões assíncronas|
|17h35–17h50|Encerramento e avaliação rápida|

Fonte: adaptado de OBSERVATÓRIO DA CFEM (2026a).

- o painel de canais (semáforo) será um diagnóstico da transparência como percebida pela população;

- as respostas ao formulário serão a linha de base para as próximas oficinas.

Após a oficina, durante quatro a seis semanas, os jovens realizam **missões assíncronas** mediadas pelos educadores do CEAP e do Comitê de Educação Ambiental, com apoio da equipe do Observatório: _Detetive da Transparência _ (comparar o valor da ANM com o do Portal da Transparência), _ Repórter do Bairro _ (registrar um problema com foto e localização, sem identificar pessoas), _ Pergunta Oficial _ (redigir um pedido de acesso à informação) e _ Audiência_ (acompanhar uma audiência do orçamento ou sessão da Câmara). O Grupo de Trabalho reunirá representantes juvenis, educadores ambientais, comunidades e entidades, com a UFPA na coordenação técnica e o poder público e a Vale como convidados.

Os produtos esperados são: perfil e percepções dos participantes; mapa de problemas por tema e localidade; painel de canais; cartões “Eu quero saber”; Mapa de Atores e composição do Grupo de Trabalho; agenda de missões; e relatório devolutivo aos participantes e às instituições em até 30 dias, com o encaminhamento do Mural de Demandas.

**Pendências para a execução**

- Confirmar a data e o local, e divulgá-los nos impressos e no termo de autorização.

**Figura 33 –** Cartazes A3: fichas-síntese do circuito Comunidades e Entidades (acima), do circuito Juventude (abaixo), semáforo de canais e acordos de convivência (à direita) Fonte: equipe do Observatório da CFEM. Os campos destacados em amarelo serão preenchidos com os valores da plataforma na semana da oficina.

- Gerar o QR code e o link do formulário de diagnóstico.

- Preencher os valores das fichas-síntese com os dados da plataforma (CFEM dos últimos 12 meses e indicadores de cada tema).

- Revisar o termo de autorização com a assessoria jurídica da Vale e distribuí-lo às escolas com antecedência.

- Completar os endereços de acesso no cartaz de canais.

- Alinhar o roteiro com os mediadores do Comitê de Educação Ambiental e com a equipe da Vale.

**Figura 34 –** Impressos A4: chamada para o formulário, formulários de diagnóstico (adultos e juventude), termo de autorização para menores de idade e lista de presença

Fonte: equipe do Observatório da CFEM. O termo de autorização é um modelo a ser revisado pela assessoria jurídica da UFPA.

## 10 EVOLUÇÃO DOS INDICADORES DE DESENVOLVIMENTO SUSTENTÁVEL DE PARAUAPEBAS E CANAÃ DOS CARAJÁS (PA), 2015–2025

Prof. Dr. João Marcelo Brazão Protázio (ICEN-UFPA) Profa. Dra. Maria Amélia Rodrigues da Silva Enriquez (ICSA-UFPA) Prof. Dr. Victor Hugo Santiago Costa Pinto (ICEN-UFPA)

**Resumo do capítulo**

Este capítulo descreve a evolução, entre 2015 e 2025, dos indicadores municipais associados aos Objetivos de Desenvolvimento Sustentável (ODS) para Parauapebas e Canaã dos Carajás, dois municípios vizinhos do sudeste paraense cuja dinâmica socioeconômica é fortemente condicionada pela mineração na Província Mineral de Carajás. A partir da base `ODSB-2015-2025.csv`, construída segundo o Índice de Desenvolvimento Sustentável das Cidades – Brasil (IDSC-BR), foram identificados 65 indicadores com pelo menos três anos de observação comum aos dois municípios, apresentados como séries temporais comparativas. A tendência de cada série foi estimada pelo estimador de Theil–Sen, com significância avaliada pelo teste de Mann–Kendall. Os resultados apontam avanços expressivos na segurança pública, na atenção básica à saúde e em indicadores educacionais de fluxo e infraestrutura escolar, contrastando com a deterioração de indicadores ambientais (desmatamento, emissões) e com déficits persistentes de saneamento, especialmente em Parauapebas.

### 10.1 Introdução

Parauapebas e Canaã dos Carajás integram o principal polo de extração de minério de ferro do país. Canaã, emancipado de Parauapebas em 1994, experimentou crescimento populacional e econômico acelerado após a implantação do complexo S11D, o que torna a comparação entre os dois municípios particularmente informativa: ambos compartilham contexto geográfico e econômico, mas diferem em escala (cerca de 267 mil e 77 mil habitantes, respectivamente, segundo o Censo 2022) e em trajetória de urbanização. O objetivo deste capítulo é descrever a evolução dos indicadores disponíveis no período 2015–2025 e comparar as trajetórias dos dois municípios nos indicadores em que essa comparação é possível.

### 10.2 Dados e Métodos

#### 10.2.1 IDSC-BR

A base contém 100 indicadores para os 5.570 municípios brasileiros, com a coluna `ANO` indicando o ano de referência do dado. Os códigos seguem a estrutura do IDSC-BR, desenvolvido pela _Sustainable Development Solutions Network_ (SDSN) e pelo Instituto Cidades Sustentáveis (INSTITUTO CIDADES SUSTENTÁVEIS; SUSTAINABLE DEVELOPMENT SOLUTIONS NETWORK, [s.d.]), que agrega indicadores de fontes oficiais (DATASUS, IBGE, INEP, SNIS, SICONFI, entre outras). Foram selecionados os municípios de Parauapebas (código IBGE 1505536) e Canaã dos Carajás (1502152) no intervalo 2015–2025. Na prática, a maior parte das séries termina em 2023 ou 2024, em função da defasagem de publicação das fontes primárias.

#### 10.2.2 Critério de comparabilidade

Um indicador foi considerado _comparável_ quando apresenta, para ambos os municípios, valores não ausentes em pelo menos três anos comuns. Dos 100 indicadores, 65 atendem ao critério; os 35 restantes estão listados na Seção 10.5.

#### 10.2.3 Tendência

Para cada município e indicador comparável, a inclinação da tendência foi estimada pelo estimador de Theil–Sen (mediana das inclinações entre todos os pares de pontos), robusto a valores extremos, e sua significância avaliada pelo teste não paramétrico de Mann–Kendall (_τ_ de Kendall entre o valor e o ano). Dado o tamanho reduzido das séries (_n ≤_ 10), o teste tem baixo poder e os resultados devem ser lidos como descritivos.

#### 10.2.4 Referenciais normativos

Nos gráficos, a linha tracejada verde indica o _limiar verde_ do IDSC-BR, isto é, o valor a partir do qual se considera que o município atingiu a meta do ODS correspondente. Quando o limiar está muito distante dos valores observados, ele é apenas anotado no gráfico. As setas no título indicam a direção desejável: ↑ (maior é melhor) e ↓ (menor é melhor). Taxas de Canaã dos Carajás, por se basearem em populações menores, estão sujeitas a maior variabilidade aleatória.

### 10.3 Síntese comparativa

A Tabela 21 resume, para cada indicador comparável, o valor no primeiro e no último ano comum, a inclinação de Theil–Sen (unidades por ano) e o município com melhor desempenho no último ano comum, segundo a direção normativa do indicador.

**Tabela 21 –** Síntese dos indicadores comparáveis. Inic./Final: valores no primeiro e último ano comum; Tend.: inclinação de Theil–Sen por ano (\* : _p <_ 0,05 no teste de Mann–Kendall); Melhor: município com melhor valor no último ano comum (P = Parauapebas; C = Canaã dos Carajás).

|Indicador|Período|Parauapebas: Inic.|Parauapebas: Final|Parauapebas: Tend.|Canaã dos Carajás: Inic.|Canaã dos Carajás: Final|Canaã dos Carajás: Tend.|Melhor|
|---|---|---|---|---|---|---|---|---|
|**ODS 1 – Erradicação da pobreza**|||||||||
|Famílias inscritas no CadÚnico|2015–2024|82,0|61,8|−1,13\*|86,6|66,9|−0,53\*|C|
|Inscritos no CadÚnico que recebem Bolsa Família|2015–2024|57,7|52,4|−0,55|64,8|59,0|−0,93|C|
|**ODS 2 – Fome zero e agricultura sustentável**|||||||||
|Obesidade infantil|2015–2024|2,95|2,68|+0,006|6,49|2,53|−0,45\*|C|
|Baixo peso ao nascer|2015–2023|7,09|8,42|+0,17\*|5,78|7,39|+0,21|C|
|Desnutrição infantil|2015–2024|1,14|0,51|−0,047|2,54|0,47|−0,24\*|C|
|**ODS 3 – Saúde e bem-estar**|||||||||
|Mortalidade por suicídio|2015–2023|4,21|5,94|+0,16|5,95|4,95|−0,12|C|
|Mortalidade infantil (< 1 ano)|2015–2023|14,3|12,6|−0,26|17,3|19,3|−1,00|P|
|Mortalidade materna|2015–2023|1,39|0,62|+0,004|0,00|0,00|0,00|C|
|Mortalidade na infância (< 5 anos)|2015–2023|15,7|14,3|−0,27|18,0|21,1|−0,96|P|
|Mortalidade neonatal (0–27 dias)|2015–2023|10,6|8,92|−0,33|11,3|11,2|−1,06\*|P|
|Mortalidade por Aids|2015–2023|11,6|4,89|−0,49|8,92|6,19|+0,13|P|
|Cobertura vacinal|2015–2022|63,9|71,7|+3,71\*|101,5|89,1|+0,62|C|
|Mortalidade prematura por DCNT|2015–2023|149,5|171,4|+5,33\*|148,7|192,7|+8,26|P|
|Orçamento municipal para a saúde|2016–2023|951,1|2.213|+188,6\*|2.322|5.362|+444,6|C|
|População atendida por equipes de Saúde da Família|2015–2023|33,9|100,0|+8,62\*|95,9|100,0|+0,23\*|–|
|Incidência de dengue|2015–2024|236,4|306,5|−4,86|544,1|243,6|−0,76|C|
|Unidades Básicas de Saúde|2015–2024|0,074|0,097|+0,003|0,21|0,15|−0,005|C|
|Detecção de hepatites (A, B, C)|2015–2023|17,9|5,59|−0,77|14,9|17,3|−0,21|P|
|Pré-natal insuficiente|2015–2023|39,7|27,7|−1,28\*|49,9|17,3|−4,42\*|C|
|Idade média ao morrer<sup>†</sup>|2015–2023|49,7|56,2|+0,79\*|47,0|50,3|+1,30\*|P|
|Gravidez na adolescência|2015–2023|22,0|14,1|−0,99\*|23,5|15,5|−1,06\*|P|
|Incidência de tuberculose|2015–2024|25,3|39,8|+1,62|68,4|25,4|−4,63\*|C|
|**ODS 4 – Educação de qualidade**|||||||||
|Escolas com dependências adequadas a PcD|2015–2024|27,2|80,2|+5,51\*|34,5|100,0|+8,15\*|C|
|Escolas com recursos para AEE<sup>†</sup>|2015–2024|0,65|0,60|−0,005|0,30|1,12|+0,095\*|C|
| IDEB – anos finais|2015–2023|4,60|4,50|−0,006|4,00|4,40|+0,075|P|
|IDEB – anos iniciais|2015–2023|5,60|5,20|−0,063|4,70|5,20|+0,042|–|
|Professores com nível superior – Ed. Infantil|2015–2024|54,0|96,0|+5,79\*|81,7|100,0|+0,41|C|
|Professores com nível superior – Ens. Fundamental|2015–2024|83,2|95,4|+1,49|79,8|100,0|+0,22\*|C|
|Escolas públicas com acesso à internet|2015–2024|86,7|59,3|−1,04|85,7|77,8|+1,04|C|
|Relação alunos/docente – pré-escola<sup>†</sup>|2015–2024|44,5|31,4|−3,08\*|289,7|24,1|−16,2\*|C|

|Indicador|Período|Inic.|Final|Tend.|Inic.|Final|Tend.|Melhor|
|---|---|---|---|---|---|---|---|---|
|Relação alunos/docente – Ens. Fundamental<sup>†</sup>|2015–2024|55,0|34,5|−3,42|53,8|26,0|−3,33\*|C|
|Distorção idade-série no EF (rede pública) |2015–2024|22,7|13,1|−1,13\*|30,8|14,9|−1,90\*|P|
|Crianças atendidas em creche<sup>†</sup>|2015–2024|3,92|15,1|+1,25\*|8,05|15,5|+0,39|C|
|Crianças e jovens de 4 a 17 anos na escola|2015–2022|100,0|93,8|−1,14|100,0|94,6|0,00|C|
|**ODS 5 – Igualdade de gênero**|||||||||
|Presença de vereadoras na Câmara|2016–2024|26,7|17,6|−1,13|15,4|6,67|−1,09|P|
|Razão salarial mulheres/homens|2015–2023|0,71|0,97|+0,036\*|0,67|0,88|+0,020|P|
|Taxa de feminicídio **ODS 6 – Água potável e saneam**|2015–2023 **ento**|28,3|5,63|−2,68|24,1|2,56|−2,81|C|
|Doenças por saneamento inadequado|2015–2024|41,6|61,2|−3,65|208,1|228,6|−12,1|P|
|Perda de água tratada na distribuição|2016–2023|81,9|62,5|−3,60|0,00|74,5|−0,25|P|
|População atendida com abastecimento de água|2016–2024|84,8|79,6|−1,44|100,0|80,5|−2,90\*|C|
|População atendida com esgotamento sanitário|2016–2023|13,1|20,8|+0,38|55,0|47,6|−0,030|C|
|Tratamento/coleta de esgoto<sup>†</sup>|2016–2023|81,7|68,2|−0,27|100,0|0,060|−16,3\*|P|
|**ODS 8 – Trabalho decente e crescimento econômico**|||||||||
|PIB per capita|2016–2021|64.432|227.450|+30.786|68.750|894.806|+162.213\*|C|
|Taxa de ocupação formal<sup>†</sup>|2015–2024|38,5|31,6|+0,028|96,6|49,0|−1,30|C|
|**ODS 9 – Indústria, inovação e infraestrutura**|||||||||
|Investimento público em infraestrutura urbana|2015–2023|2.756|13,5|−360,0\*|3.801|7.971|+107,5|C|
|Empregos formais intensivos em conhecimento|2015–2024|7,04|8,87|+0,086|2,67|3,89|+0,035|P|
|**ODS 10 – Redução das desigualdades**|||||||||
|Desigualdade na mortalidade infantil<sup>†</sup>|2015–2023|-3,08|-30,4|−2,56\*|12,2|-24,8|−3,52|–|
|Desigualdade na gravidez na adolescência<sup>†</sup>|2015–2023|-1,90|5,92|+0,47|5,00|1,93|−0,44|–|
|Razão de distorção idade-série – anos iniciais<sup>†</sup>|2015–2024|1,22|2,30|+0,11|1,39|1,60|+0,023|C|
|Distorção idade-série – anos finais (desigualdade)<sup>†</sup>|2021–2024|6,30|5,90|−0,067|9,50|6,80|−0,60|–|
|Violência contra a população LGBTQIA+|2015–2024|0,00|0,00|0,00|0,00|7,78|0,00|P|
|Risco relativo de homicídios<sup>†</sup>|2015–2023|76,9|32,1|−4,93|101,1|26,6|−9,19\*|–|
|Pessoas negras na Câmara Municipal<sup>†</sup>|2016–2024|26,7|88,2|+7,70|84,6|60,0|−3,08|–|
|**ODS 11 – Cidades e comunidades sustentáveis**|||||||||
|Mortes no trânsito|2015–2023|32,1|26,1|+1,17|44,6|35,0|−1,59|P|
|**ODS 12 – Consumo e produção responsáveis**|||||||||
|Resíduos domiciliares coletados per capita|2015–2023|1,01|0,59|−0,003|3,02|1,38|+0,017|P|
|**ODS 13 – Ação contra a mudança global do clima**|||||||||
|Emissões de CO2e per capita|2015–2023|1,83|2,81|+0,16|20,3|11,6|−1,01|P|
|Concentração de focos de calor|2015–2024|0,45|1,90|+0,13|0,60|0,50|−0,035|C|
|Percentual do município desflorestado|2015–2023|0,18|0,53|+0,028|0,30|0,92|+0,060|P|
|**ODS 15 – Vida terrestre**|||||||||
|Áreas florestadas e naturais|2015–2023|3,11|2,14|−0,080\*|5,13|2,08|−0,17\*|P|
|Unidades de conservação|2018–2025|41,3|42,4|+0,16|44,3|44,3|−0,003|C|
|**ODS 16 – Paz, justiça e instituições eficazes**|||||||||
|Homicídio juvenil masculino|2015–2023|352,9|135,9|−11,9|560,0|81,0|−59,7\*|C|
|Mortes por armas de fogo|2015–2023|33,8|22,0|−1,91\*|51,6|14,3|−7,17\*|C|
|Taxa de homicídio|2015–2023|62,1|37,0|−2,50\*|82,0|22,1|−8,44\*|C|
|**ODS 17 – Parcerias e meios de implementação**|||||||||
|Investimento público|2015–2023|1.116|2.381|+266,6\*|1.107|9.901|+728,4\*|C|
|Receitas municipais arrecadadas|2015–2023|14,1|14,5|+0,060|50,2|12,7|−4,26\*|P|

Considerando apenas os indicadores com direção normativa definida, Canaã dos Carajás apresenta o melhor valor no último ano comum em 35 indicadores e Parauapebas em 23. Essa contagem é apenas indicativa, pois não pondera a relevância dos indicadores nem a incerteza associada às taxas de municípios pequenos.

### 10.4 Séries temporais por ODS

#### 10.4.1 ODS 1 – Erradicação da pobreza

A cobertura de famílias no Cadastro Único caiu de forma estatisticamente significativa nos dois municípios (Parauapebas: de 82,0% para 61,8%; Canaã dos Carajás: de 86,6% para 66,9%), com queda mais acentuada a partir de 2023, possivelmente associada ao processo nacional de revisão cadastral do programa Bolsa Família. Canaã mantém, em todo o período, níveis superiores aos de Parauapebas, tanto no cadastramento quanto na proporção de inscritos que recebem o benefício, mas ambos permanecem abaixo do limiar verde (80,5%) neste último indicador.

**Figura 35 –** Séries temporais dos indicadores do ODS 1 – Erradicação da pobreza. Linha tracejada verde: limiar verde do IDSC-BR

#### 10.4.2 ODS 2 – Fome zero e agricultura sustentável

Canaã dos Carajás apresentou reduções significativas da obesidade infantil (6,5% _→_ 2,5%) e da desnutrição infantil (2,5% _→_ 0,5%), convergindo para os níveis de Parauapebas, que se manteve relativamente estável. Em sentido contrário, o baixo peso ao nascer cresceu nos dois municípios (Parauapebas: 7,1% _→_ 8,4%, tendência significativa; Canaã: 5,8% _→_ 7,4%), situando-se acima do limiar verde de 6%.

**Figura 36 –** Séries temporais dos indicadores do ODS 2 – Fome zero e agricultura sustentável. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.3 ODS 3 – Saúde e bem-estar

A saúde concentra o maior número de indicadores comparáveis. Destacam-se como avanços: a universalização da cobertura da Estratégia Saúde da Família em Parauapebas (33,9% em 2015 para 100% a partir de 2022), a queda significativa do pré-natal insuficiente (Canaã: 49,9% _→_ 17,3%; Parauapebas: 39,7% _→_ 27,7%) e da gravidez na adolescência (ambos de _≈_ 22–23% para _≈_ 14–15%), além do forte crescimento do gasto municipal em saúde per capita, que em Canaã chega a mais que o dobro do de Parauapebas. A cobertura vacinal de Canaã é sistematicamente superior. Entre os pontos de atenção, a mortalidade prematura por doenças crônicas não transmissíveis aumentou nos dois municípios, com pico em 2020–2021 (período da pandemia de COVID-19), e a incidência de dengue exibe picos epidêmicos sincronizados (2019). Os indicadores de mortalidade infantil, neonatal e materna de Canaã oscilam fortemente por efeito de pequenos números (poucos óbitos sobre um número reduzido de nascidos vivos), o que recomenda cautela na leitura de variações anuais.

**Figura 37 –** Séries temporais dos indicadores do ODS 3 – Saúde e bem-estar. Linha tracejada verde: limiar verde do IDSC-BR.

**Figura 38 –** Séries temporais dos indicadores do ODS 3 – Saúde e bem-estar. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.4 ODS 4 – Educação de qualidade

Os dois municípios ampliaram fortemente a proporção de escolas com dependências adequadas a pessoas com deficiência (Canaã atinge 100% em 2024; Parauapebas, 80,2%) e a proporção de docentes com formação superior, que já supera os limiares verdes. A distorção idade-série no Ensino Fundamental caiu de maneira significativa (Parauapebas: 22,7% _→_ 13,1%; Canaã: 30,8% _→_ 14,9%), com quebra nítida em 2021, compatível com as políticas de aprovação adotadas durante a pandemia. No IDEB, Canaã apresenta trajetória ascendente e alcança Parauapebas nos anos iniciais em 2023 (5,2), enquanto Parauapebas mostra leve declínio; ambos permanecem abaixo dos limiares verdes. A queda abrupta do acesso à internet nas escolas de Parauapebas em 2024 (de 98,4% para 59,3%) deve ser verificada junto à fonte, pois pode refletir mudança de base ou de denominador.

**Figura 39 –** Séries temporais dos indicadores do ODS 4 – Educação de qualidade. Linha tracejada verde: limiar verde do IDSC-BR.

**Figura 40 –** Séries temporais dos indicadores do ODS 4 – Educação de qualidade. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.5 ODS 5 – Igualdade de gênero

A razão salarial entre mulheres e homens aproximou-se da paridade em Parauapebas (0,71 _→_ 0,97, tendência significativa) e melhorou também em Canaã (0,67 _→_ 0,88). A presença de vereadoras, medida apenas nos anos eleitorais (2016, 2020 e 2024), recuou em ambos os municípios. A taxa de feminicídio é muito volátil em Canaã, refletindo o pequeno contingente populacional.

**Figura 41 –** Séries temporais dos indicadores do ODS 5 – Igualdade de gênero. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.6 ODS 6 – Água potável e saneamento

O saneamento é a dimensão em que as diferenças estruturais entre os municípios são mais evidentes. O esgotamento sanitário de Parauapebas permanece muito baixo (13–21% da população), bem abaixo de Canaã (35–68%) e do limiar verde (70%). O abastecimento de água oscila em torno de 80% nos dois casos, e as perdas na distribuição são elevadas (40– 83%). Em contrapartida, as internações/doenças relacionadas ao saneamento inadequado são substancialmente maiores em Canaã. A série SDG6_8_CLT_DML de Canaã apresenta uma ruptura (100% até 2018 e _≈_ 2% a partir de 2020) que sugere inconsistência no preenchimento do SNIS e deve ser interpretada com reservas.

**Figura 42 –** Séries temporais dos indicadores do ODS 6 – Água potável e saneamento. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.7 ODS 8 – Trabalho decente e crescimento econômico

O PIB per capita evidencia o efeito da expansão mineral na região: em Canaã dos Carajás saltou de R$ 68,7 mil (2016) para R$ 894,8 mil (2021), associado à entrada em operação do complexo S11D, enquanto em Parauapebas passou de R$ 64,4 mil para R$ 227,4 mil. A taxa de ocupação formal é superior em Canaã, embora com tendência de queda desde 2015.

**Figura 43 –** Séries temporais dos indicadores do ODS 8 – Trabalho decente e crescimento econômico. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.8 ODS 9 – Indústria, inovação e infraestrutura

O investimento público em infraestrutura urbana per capita de Canaã é elevado e crescente no final do período (R$ 7.971 em 2023). Em Parauapebas, a série cai para valores próximos de zero a partir de 2021, o que provavelmente reflete reclassificação contábil das despesas e não uma interrupção efetiva dos investimentos. A participação de empregos intensivos em conhecimento e tecnologia é maior em Parauapebas (6–10%) do que em Canaã (3–8%), ambas abaixo do limiar verde de 14,3%.

**Figura 44 –** Séries temporais dos indicadores do ODS 9 – Indústria, inovação e infraestrutura. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.9 ODS 10 – Redução das desigualdades

Vários indicadores deste ODS foram reformulados nas edições recentes do IDSC-BR (desagregações por raça/cor) e não dispõem de dicionário no arquivo recebido; por isso são apresentados sem direção normativa. A razão de distorção idade-série nos anos iniciais aumentou em Parauapebas a partir de 2021. O indicador de risco relativo de homicídios cai nos dois municípios. Os registros de violência contra a população LGBTQIA+ são esparsos (majoritariamente zero), com eventos isolados em Canaã.

**Figura 45 –** Séries temporais dos indicadores do ODS 10 – Redução das desigualdades. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.10 ODS 11 – Cidades e comunidades sustentáveis

A mortalidade no trânsito é persistentemente mais alta em Canaã (média de 38,6 por 100 mil habitantes, contra 22,7 em Parauapebas), e ambos os municípios permanecem muito acima do limiar verde (6,8).

**Figura 46 –** Séries temporais dos indicadores do ODS 11 – Cidades e comunidades sustentáveis. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.11 ODS 12 – Consumo e produção responsáveis

A geração per capita de resíduos domiciliares coletados é maior em Canaã (de 3,0 para _≈_ 1,1–1,4 kg/hab./dia), enquanto Parauapebas se mantém abaixo de 1 kg/hab./dia; há lacunas nas séries de 2020–2021.

**Figura 47 –** Séries temporais dos indicadores do ODS 12 – Consumo e produção responsáveis. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.12 ODS 13 – Ação contra a mudança global do clima

As emissões de CO2e per capita de Canaã (12–31 t/hab.) são de cinco a dez vezes superiores às de Parauapebas (2–5 t/hab.). O percentual do município desflorestado cresce em ambos, com pico em 2022 (Canaã: 1,51%; Parauapebas: 0,61%), valores muito acima do limiar verde (0,05%). A concentração de focos de calor aumentou em Parauapebas em 2024.

**Figura 48 –** Séries temporais dos indicadores do ODS 13 – Ação contra a mudança global do clima. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.13 ODS 15 – Vida terrestre

A taxa de áreas florestadas e naturais por habitante declina de modo significativo nos dois municípios. A queda mais acentuada em 2022–2023 combina perda de cobertura com a atualização populacional do Censo 2022 (denominador). A Floresta Nacional de Carajás e as demais unidades de conservação mantêm a proporção de área protegida em torno de 42–44% nos dois casos (o valor de Parauapebas em 2024 destoa da série e deve ser conferido).

**Figura 49 –** Séries temporais dos indicadores do ODS 15 – Vida terrestre. Linha tracejada verde: limiar verde do IDSC-BR.

#### 10.4.14 ODS 16 – Paz, justiça e instituições eficazes

Os indicadores de violência mostram a melhoria mais consistente do período. A taxa de homicídio caiu de 82,0 para 22,1 por 100 mil habitantes em Canaã e de 62,1 para 37,0 em Parauapebas, ambas com tendência significativa; movimento semelhante se observa nas mortes por armas de fogo e no homicídio juvenil masculino. Ainda assim, os níveis permanecem muito acima dos limiares verdes.

**Figura 50 –** Séries temporais dos indicadores do ODS 16 – Paz, justiça e instituições eficazes. Linha tracejada verde: limiar verde do IDSC-BR; ∗ no título: descrição/unidade a confirmar.

#### 10.4.15 ODS 17 – Parcerias e meios de implementação

**Figura 51 –** Séries temporais dos indicadores do ODS 17 – Parcerias e meios de implementação. Linha tracejada verde: limiar verde do IDSC-BR.

### 10.5 Indicadores sem comparação possível

Os indicadores abaixo não atendem ao critério de comparabilidade (pelo menos três anos com dados para ambos os municípios), por ausência total de dados no período ou por disponibilidade em apenas um ou dois anos (tipicamente indicadores censitários ou de pesquisas pontuais, como a MUNIC).

**Tabela 22 –** Indicadores não comparáveis no período 2015–2025. _nP_, _nC_: número de anos com dados em Parauapebas e Canaã dos Carajás.

|Código|Indicador|_nP_|_nC_|Anos com dados|
|---|---|---|---|---|
|`SDG1_4_PBF`|Pessoas abaixo da linha da pobreza no CadÚnico pós-BF|2|2|2023, 2024|
|`SDG1_4_R_1_4_SM`|Pessoas com renda de até 1/4 do salário mínimo|0|0|–|
|`SDG2_8_AGR_FAM`|Agricultura familiar com apoio do PRONAF|1|1|2017|
|`SDG2_9_AGR_ORG`|Estabelecimentos com agricultura orgânica|1|1|2017|
|`SDG4_17_JV_EM`|Jovens com ensino médio concluído até 19 anos|1|1|2022|
|`SDG4_5_T_AN_15A`|Analfabetismo (15 anos ou mais)|1|1|2022|
|`SDG4_6_EQP_CUL`|Centros e espaços de cultura|2|2|2018, 2021|
|`SDG5_3_M_JV_NENT`|Mulheres jovens que não estudam nem trabalham|0|0|–|
|`SDG5_7_JV_NENT`|Diferença mulheres-homens jovens nem-nem|0|0|–|
|`SDG7_2_ENRG`|Domicílios com energia elétrica|0|0|–|
|`SDG7_3_VNLENER`|Vulnerabilidade energética|2|2|2017, 2019|
|`SDG8_2_OCP_INF`|População ocupada entre 10 e 17 anos|0|0|–|
|`SDG8_3_T_DSC`|Desemprego|0|0|–|
|`SDG8_4_T_DSC_JV`|Desemprego de jovens|0|0|–|
|`SDG8_7_P_JV_NENT`|Jovens que não estudam nem trabalham|0|0|–|
|`SDG10_1_PREN20`|Renda apropriada pelos 20% mais pobres|0|0|–|
|`SDG10_2_GINI`|Coeficiente de Gini|0|0|–|
|`SDG10_4_ACEQP`|Acesso a equipamentos da atenção básica<sup>†</sup>|1|1|2019|
|`SDG10_6_RND_NGR`|Razão de rendimento (negros/não negros)<sup>†</sup>|0|0|–|
|`SDG10_DIF_FEM_NNN`|Diferença de feminicídio (negras/não negras)<sup>†</sup>|2|2|2022, 2023|
|`SDG10_HM_JUV_NNN`|Homicídio juvenil (negros/não negros)<sup>†</sup>|2|2|2022, 2023|
|`SDG11_3_VN1H`|Baixa renda com deslocamento_>_1 h|0|0|–|
|`SDG11_4_P_P_SUBN`|População em aglomerados subnormais|1|1|2022|
|`SDG11_5_DMC_FVL`|Domicílios em favelas|2|2|2019, 2022|
|`SDG11_5_EQP_ESP`|Equipamentos esportivos|2|2|2018, 2021|
|`SDG11_6_NGR_SUBN`|População negra em assentamentos subnormais|1|0|2022|
|`SDG12_3_RSUREC`|Recuperação de RSU de coleta seletiva|0|3|2019, 2022, 2023|
|`SDG12_9_CLT_SEL`|População atendida com coleta seletiva|0|1|2023|
|`SDG13_4_PREV`|Estratégias de gestão de riscos e desastres|2|2|2017, 2020|
|`SDG13_PDAR`|Indicador de prevenção/adaptação (PDAR)<sup>†</sup>|1|1|2018|
|`SDG14_1_ESGT`| Esgoto tratado antes de chegar aos corpos d’água|0|0|–|
|`SDG15_PRTAMB`|Maturidade do financiamento da proteção ambiental|1|1|2020|
|`SDG16_CRP`|Estruturação do controle interno e anticorrupção|1|1|2019|
|`SDG16_DRTHMN`|Estruturação de políticas de direitos humanos|1|1|2019|
|`SDG16_TRANSP`|Estruturação das políticas de transparência|1|1|2019|

### 10.6 Síntese e recomendações

A comparação entre Parauapebas e Canaã dos Carajás ao longo de 2015–2025 revela três padrões principais.

Primeiro, houve **avanços sociais consistentes** em ambos os municípios, sobretudo na redução da violência letal, na ampliação da atenção básica (cobertura da Saúde da Família, pré-natal adequado, queda da gravidez na adolescência) e em indicadores educacionais de fluxo e infraestrutura (distorção idade-série, acessibilidade escolar, formação docente).

Segundo, a **expansão da mineração** se expressa de forma muito mais intensa em Canaã dos Carajás, que apresenta PIB per capita, gasto em saúde e investimento público per capita bem superiores aos de Parauapebas, mas também maior dependência de transferências, emissões de CO2e per capita muito mais altas e taxas mais elevadas de mortes no trânsito e de doenças relacionadas ao saneamento inadequado.

Terceiro, persistem **déficits estruturais e ambientais** comuns: esgotamento sanitário insuficiente (crítico em Parauapebas), perdas elevadas na distribuição de água, aumento do desmatamento e da mortalidade por doenças crônicas, e indicadores de aprendizagem (IDEB) abaixo das metas.

Recomenda-se, para análises subsequentes, (i) conferir os indicadores marcados com † e as rupturas de série apontadas no texto junto às fontes primárias; (ii) trabalhar com contagens absolutas e modelos para eventos raros (por exemplo, modelos de Poisson ou binomial negativa com suavização bayesiana empírica) nos indicadores de mortalidade de Canaã, de modo a reduzir a instabilidade decorrente de pequenos números; e (iii) incorporar municípios de controle da mesma região para separar os efeitos locais da mineração de tendências estaduais e nacionais.

### 10.7 Dicionário dos indicadores utilizados

**Tabela 23 –** Códigos, descrição atribuída, unidade, direção desejável e limiar verde (IDSC-BR) dos indicadores comparáveis.<sup>†</sup> : descrição/unidade a confirmar no dicionário da fonte.

|Código|Indicador|Unidade|Dir.|Limiar|
|---|---|---|---|---|
|`SDG1_1_P_F_CU`|Famílias inscritas no CadÚnico|%|↑|87,0|
|`SDG1_3_COBBF`|Inscritos no CadÚnico que recebem Bolsa Família|%|↑|80,5|
|`SDG2_1_OBS_INF`|Obesidade infantil|%|↓|5,00|
|`SDG2_2_P_NV_BPN`|Baixo peso ao nascer|%|↓|6,00|
|`SDG2_3_DSNT_INF`|Desnutrição infantil|%|↓|1,00|
|`SDG3_13_SCD`|Mortalidade por suicídio|por 100 mil hab.|↓|2,44|
|`SDG3_15_T_M_INF`|Mortalidade infantil (< 1 ano)|por mil NV|↓|12,0|
|`SDG3_16_M_MAT`|Mortalidade materna|por mil NV|↓|0,61|
|`SDG3_17_T_M_5A`|Mortalidade na infância (< 5 anos)|por mil NV|↓|25,0|
|`SDG3_18_T_M_NT`|Mortalidade neonatal (0–27 dias)|por mil NV|↓|12,0|
|`SDG3_19_T_M_AIDS`|Mortalidade por Aids|por 100 mil hab.|↓|6,00|
|`SDG3_1_C_VCN`|Cobertura vacinal|%|↑|95,0|
|`SDG3_22_T_M_DC`|Mortalidade prematura por DCNT|por 100 mil hab.|↓|236,0|
|`SDG3_27_DSP_SAU`|Orçamento municipal para a saúde|R$ per capita|↑|1.300|
|`SDG3_29_SF`|População atendida por equipes de Saúde da Família|%|↑|86,0|
|`SDG3_2_INC_DNG`|Incidência de dengue|por 100 mil hab.|↓|138,4|
|`SDG3_32_UBS`|Unidades Básicas de Saúde|por mil hab.|↑|0,080|
|`SDG3_3_HPT`|Detecção de hepatites (A, B, C)|por 100 mil hab.|↓|10,0|
|`SDG3_3_P_NV_7PN`|Pré-natal insuficiente|%|↓|10,0|
|`SDG3_6_ID_MD_M`|Idade média ao morrer<sup>†</sup>|anos|↑|–|
|`SDG3_8_GRV`|Gravidez na adolescência|%|↓|9,98|
|`SDG3_9_INC_TRB`|Incidência de tuberculose|por 100 mil hab.|↓|6,00|
|`SDG4_13_P_E_ACS`|Escolas com dependências adequadas a PcD|%|↑|60,0|
|`SDG4_14B_P_E_AEE`|Escolas com recursos para AEE<sup>†</sup>|unid. da base|↑|–|
|`SDG4_15_IDEB_AF`|IDEB – anos finais|índice|↑|5,25|
|`SDG4_16_IDEB_AI`|IDEB – anos iniciais|índice|↑|6,65|
|`SDG4_18_D_SUP_EI`|Professores com nível superior – Ed. Infantil|%|↑|90,0|
|`SDG4_19_D_SUP_EF`|Professores com nível superior – Ens. Fundamental|%|↑|96,0|
|`SDG4_1_P_EF_INT`|Escolas públicas com acesso à internet|%|↑|95,0|
|`SDG4_26_R_M_D_PE`|Relação alunos/docente – pré-escola<sup>†</sup>|unid. da base|↓|–|
|`SDG4_27_R_M_D_EF`|Relação alunos/docente – Ens. Fundamental<sup>†</sup>|unid. da base|↓|–|
|`SDG4_3_TDI_EF_RP`|Distorção idade-série no EF (rede pública)|%|↓|12,0|
|`SDG4_4_PCT_CRECHE`|Crianças atendidas em creche<sup>†</sup>|%|↑|–|
|`SDG4_7_FR_E_4A17_AJ`|Crianças e jovens de 4 a 17 anos na escola|%|↑|95,0|
|`SDG5_4_P_VRDR`|Presença de vereadoras na Câmara|%|↑|50,0|
|`SDG5_6_RND_GEN`|Razão salarial mulheres/homens|razão|↑|0,90|
|`SDG5_8_TX_FMNC`|Taxa de feminicídio|por 100 mil mulheres|↓|1,00|
|`SDG6_1_IN_DRSAI`|Doenças por saneamento inadequado|por 100 mil hab.|↓|136,2|
|`SDG6_4_PRD_AG`|Perda de água tratada na distribuição|%|↓|12,1|
|`SDG6_6_SERV_AG`|População atendida com abastecimento de água|%|↑|85,0|
|`SDG6_7_ESG_SAN`|População atendida com esgotamento sanitário|%|↑|70,0|
|`SDG6_8_CLT_DML`|Tratamento/coleta de esgoto<sup>†</sup>|%|↑|–|
|`SDG8_2_PIB_CPT`|PIB per capita|R$ per capita|↑|38.000|
|`SDG8_9_T_OCUP_FORM`|Taxa de ocupação formal<sup>†</sup>|%|↑|–|
|`SDG9_1_INFRA`| Investimento público em infraestrutura urbana|R$ per capita|↑|3.382|
|`SDG9_2_EMP_INT`|Empregos formais intensivos em conhecimento|%|↑|14,3|
|`SDG10_20_MINF`|Desigualdade na mortalidade infantil<sup>†</sup>|unid. da base|–|–|
|`SDG10_21_GRV`|Desigualdade na gravidez na adolescência<sup>†</sup>|unid. da base|–|–|
|`SDG10_22_ADER`|Razão de distorção idade-série – anos iniciais<sup>†</sup>|razão|↓|1,00|
|`SDG10_23_ADER`|Distorção idade-série – anos finais (desigualdade)<sup>†</sup>|unid. da base|–|–|
|`SDG10_35_VLC_LGBT`|Violência contra a população LGBTQIA+|por 100 mil hab.|↓|0,50|
|`SDG10_3_RZHOM`|Risco relativo de homicídios<sup>†</sup>|unid. da base|–|–|
|`SDG10_PVCM_NNN`|Pessoas negras na Câmara Municipal<sup>†</sup>|%|–|–|
|`SDG11_33_M_TRNS`|Mortes no trânsito|por 100 mil hab.|↓|6,80|
|`SDG12_2_RSD_SLD`|Resíduos domiciliares coletados per capita|kg/hab./dia|↓|1,50|
|`SDG13_2_CO2`|Emissões de CO2e per capita|t CO2e/hab.|↓|2,00|
|`SDG13_3_FCCLR`|Concentração de focos de calor|por mil|↓|0,18|
|`SDG13_6_TRNS_SL`|Percentual do município desflorestado|%|↓|0,050|
|`SDG15_2_FLOR`|Áreas florestadas e naturais|ha/hab.|↑|25,2|
|`SDG15_8_UNI_CNS`|Unidades de conservação|%|↑|28,7|
|`SDG16_1_OB_HM`|Homicídio juvenil masculino|por 100 mil hab.|↓|0,50|
|`SDG16_3_M_ARM_FG`|Mortes por armas de fogo|por 100 mil hab.|↓|0,25|
|`SDG16_4_TX_HMC`|Taxa de homicídio|por 100 mil hab.|↓|1,50|
|`SDG17_1_INVST_PB`|Investimento público|R$ per capita|↑|563,3|
|`SDG17_3_P_RC_TRB`|Receitas municipais arrecadadas|%|↑|19,7|

## 11 REUNIÕES E ACOMPANHAMENTO

O projeto é acompanhado por uma rotina de reuniões em três níveis (Tabela 24). As reuniões técnicas são semanais e tratam de questões pontuais do desenvolvimento da plataforma; as reuniões gerais são mensais e reúnem todo o grupo, com docentes e discentes de graduação e de pós-graduação; e as reuniões de acompanhamento com a Vale alinham o andamento do projeto com o parceiro.

**Tabela 24 –** Rotina de reuniões do projeto

|**Tipo**|**Frequência**|**Participantes**|**Finalidade**|
|---|---|---|---|
|Reunião técnica|Semanal|Equipe de desenvolvi- mento (docentes e dis- centes envolvidos em cada frente)|Questões pontuais da plataforma: dados, API, painéis, protótipos e testes de IA|
|Reunião geral do grupo|Mensal|Todo o grupo: docentes e discentes de gradua- ção e pós-graduação|Apresentação de resultados de cada frente, integração entre as equipes e definição de prioridades|
|Acompanhamento com a Vale|Conforme agenda|Coordenação UFPA, Vale (Gestão de Territó- rios Norte) e, quando necessário, FADESP|Alinhamento do andamento do projeto e das ações com o parceiro, como a 1ª Oficina em Parauapebas|

Fonte: elaboração própria.

A Tabela 25 lista as principais reuniões do período com registro, e as figuras seguintes trazem os registros fotográficos. As reuniões técnicas semanais não são listadas individualmente.

**Tabela 25 –** Reuniões gerais e de acompanhamento realizadas em outubro e novembro de 2026

|**Data**|**Tipo**|**Formato**|**Pauta principal**|
|---|---|---|---|
|05/10/2026|Reunião geral do grupo|Presencial|Início das atividades, apresentação da Profa. Amélia sobre dados/fontes e organização das frentes. (Figura52)|
|19/10/2026|Acompanhamento com a Vale|Remota|Treinamento oferecido pela Vale: Prestação de Contas e Relatórios, com participação da FADESP (Figura53)|
|30/10/2026|Acompanhamento com a Vale|Remota|Discussão sobre os dados da Plataforma, informações sobre o território e primeira Oficina (Figura54)|
|12/11/2026|Discussões internas|Remota|Panorama de análise conversacional de dados (Capítulo8, organização das fontes e mecanismos para automação)|
|19/11/2026|Reunião técnica|Remota|Pipeline inicial de IA e testes preliminares (Figura55)|
|26/11/2026|Reunião geral do grupo|Presencial|Apresentação dos avanços do projeto em termos da plataforma e dados (ANM e SICONFI) pelo Prof. Victor, incluindo marcos e prazos de entrega. Discussão sobre a análise e modelagem de dados pelo Prof. Protázio. Apresentação de dados de diversas fontes pela Profa. Amélia (TCM-PA, CAGEG e etc). Designação de missões para os alunos tanto para compor dados da plataforma quanto para o material da Oficina (Figura56)|

Fonte: elaboração própria.

**Figura 52 –** Reunião geral do grupo, presencial, em 05/10/2026, com docentes e discentes de graduação e pós-graduação

Fonte: acervo do projeto.

**Figura 53 –** Reunião remota de acompanhamento com a Vale (Gestão de Territórios Norte) e a FADESP, em 19/10/2026

Fonte: acervo do projeto.

**Figura 54 –** Reunião remota de acompanhamento com a Vale (Gestão de Territórios Norte), em 30/10/2026

Fonte: acervo do projeto.

**Figura 55 –** Reunião técnica remota de apresentação do pipeline inicial de IA (19/11/2026) Fonte: acervo do projeto.

**Figura 56 –** Reunião geral do grupo, presencial, em 26/11/2026, com docentes e discentes de graduação e pós-graduação

Fonte: acervo do projeto.

## 12 CONSIDERAÇÕES FINAIS E PRÓXIMOS PASSOS

Os dois primeiros meses do Observatório da CFEM estabeleceram a base técnica sobre a qual os demais módulos serão construídos. Os degraus 1 e 2 da trilha “Siga o dinheiro”, que mostram quanto a mineração gerou e quanto deveria chegar às prefeituras, já estão disponíveis ao público com dados oficiais da ANM de maio de 2003 a novembro de 2026, atualizados automaticamente.

O principal aprendizado do período foi que **dados abertos não são, por si, dados confiáveis para publicação**. O portal da ANM regrava os arquivos diariamente, alterava meses anteriores e, em alguns momentos, disponibilizava arquivos incompletos ou com falhas de certificado. A trava de validação, que impede a incorporação de qualquer dado ao protótipo sem verificação prévia, passou a ser um princípio do projeto e será estendida às próximas fontes.

### 12.1 Entregas do período

- laboratório de fontes, com 24 provas de acesso sobre 18 fontes e o caminho de consumo de cada uma;

- API pública da CFEM, com documentação interativa e respostas padronizadas;

- painéis _Análise da arrecadação _ e _ Análise da distribuição_, com exportação em PNG e CSV;

- série histórica da arrecadação de 2003 a 2026, com verificação de integridade;

- fluxo automatizado de atualização diária com trava de segurança;

- página de apresentação reestruturada e quatro protótipos de dimensão, com 73 gráficos, dos quais 30 já com dados reais;

- notebook de coleta do Siconfi, com receita de CFEM e despesa por função e subfunção (CFEM e não CFEM) de 2019 a 2026 para os 4.678 municípios do país que receberam CFEM no período (incluindo os 144 do Pará), validado contra a DCA, e planilhas de comparação por ano e por município;

- protótipo do explorador da despesa por função e subfunção;

- plano da 1ª Oficina em Parauapebas, com formulários de diagnóstico, cartazes das estações, termo de autorização e lista de presença;

- protótipo da interface do assistente conversacional, panorama de análise conversacional de dados, pipeline inicial de RAG com modelos locais e primeiros testes.

### 12.2 Pontos de atenção

- **Dependência do portal da ANM**: instabilidades do portal podem atrasar as atualizações, embora não comprometam a integridade do que está publicado.

- **Dados ilustrativos nos protótipos**: enquanto houver gráficos com selo **fictício**, a comunicação pública deve deixar claro o caráter de protótipo dessas páginas.

- **Nome e domínio do Observatório**: a ANM mantém uma iniciativa com nome semelhante, voltada à arrecadação, o que pode gerar confusão; o domínio “observatoriodacfem.com.br” está disponível para registro; equipe avalia alternativas.

- **Ambiente de produção**: a hospedagem atual (Vercel e GitHub) atende ao protótipo, mas a versão de produção, com atualização periódica dos dados do Siconfi e o assistente de IA, exigirá infraestrutura própria. A opção em estudo é a Amazon Web Services (AWS), cuja cobrança é mensal e proporcional ao uso, o que requer um cartão de crédito vinculado à conta para manter o serviço ativo. O modelo de pagamento está em tratativa com a FADESP. Definida essa questão, a plataforma poderá ser implantada em versões incrementais, com acompanhamento dos custos e da evolução tecnológica.

- **Logo da plataforma**: uma logo foi gerada para o projeto considerando alguns aspectos. Olho/arco superior: representa observação, acompanhamento e transparência. A ideia é mostrar que o Observatório “enxerga” os dados, acompanha a aplicação dos recursos e torna essas informações mais acessíveis à sociedade. Barras verticais: remetem a dados, indicadores e análise. Fazem referência aos painéis, séries históricas e demais instrumentos usados para acompanhar arrecadação, distribuição e aplicação da CFEM. Camadas onduladas do território: representam o território de Carajás, os municípios e as diferentes dimensões do desenvolvimento. Também podem ser associadas às camadas social, econômica, ambiental e institucional que estruturam o Observatório. Linha com dois pontos: simboliza Parauapebas e Canaã dos Carajás, os dois municípios inicialmente acompanhados. A linha sugere conexão, comparação territorial e acompanhamento ao longo do tempo; a equipe avalia alternativas.

### 12.3 Próximos passos (dezembro de 2026 em diante)

1. Realizar a 1ª Oficina em Parauapebas na última semana de janeiro de 2027, com a plataforma atualizada para alimentar as fichas-síntese; incorporar os cartões “Eu quero saber” ao planejamento da plataforma e entregar o relatório devolutivo em até 30 dias.

2. Levar à API os dados do Siconfi gerados pelo notebook (receita de CFEM e despesa por função e subfunção, CFEM e não CFEM), com validação contra a DCA antes da publicação, e substituir os valores ilustrativos do explorador.

3. Fechar as questões metodológicas do Capítulo 6 (etapa da despesa, per capita, deflação, definição das médias e cobertura da DCA).

4. Construir a página _Repasse × gasto_, que liga a cota estimada da CFEM ao gasto por área.

5. Comparar a cota estimada com a receita de CFEM efetivamente declarada pelas prefeituras (degrau 3).

6. Consolidar os testes com SLMs locais, definir o catálogo de métricas do assistente e implementar a rota `/assistente`.

7. Configurar projetos próprios no Google Cloud e no Earth Engine para avançar Base dos Dados e MapBiomas, e criar o manifesto de indicadores.

8. Ampliar os dados reais das quatro dimensões e publicar a página de metodologia.

9. Integrar a página de apresentação e os painéis em um menu comum.

## REFERÊNCIAS

AGÊNCIA NACIONAL DE MINERAÇÃO. **Dados abertos: Compensação Financeira pela Exploração de Recursos Minerais (CFEM)**. 2026. Brasília: ANM. Disponível em: <https://dadosabertos.anm.gov.br/CFEM/>. Acesso em: 19 nov. 2026.

BRASIL. **Lei nº 7.990, de 28 de dezembro de 1989**. 1989. Institui, para os Estados, Distrito Federal e Municípios, compensação financeira pelo resultado da exploração de petróleo ou gás natural, de recursos hídricos para fins de geração de energia elétrica, de recursos minerais [...]. Diário Oficial da União, Brasília. Disponível em: <https://www.planalto.gov.br/ccivil_03/leis/l7990.htm>.

BRASIL. **Lei nº 8.001, de 13 de março de 1990**. 1990. Define os percentuais da distribuição da compensação financeira de que trata a Lei nº 7.990, de 28 de dezembro de 1989, e dá outras providências. Diário Oficial da União, Brasília. Disponível em: <https://www.planalto.gov.br/ccivil_03/leis/l8001.htm>.

BRASIL. **Lei nº 13.540, de 18 de dezembro de 2017**. 2017. Altera as Leis nº 7.990, de 28 de dezembro de 1989, e 8.001, de 13 de março de 1990, para dispor sobre a Compensação Financeira pela Exploração de Recursos Minerais (CFEM). Diário Oficial da União, Brasília. Disponível em: <https://www.planalto.gov.br/ccivil _03/_ ato2015-2018/2017/lei/l13540.ht m>.

BRASIL. Ministério do Orçamento e Gestão. **Portaria nº 42, de 14 de abril de 1999**. 1999. Atualiza a discriminação da despesa por funções [...] e estabelece os conceitos de função, subfunção, programa, projeto, atividade e operações especiais. Diário Oficial da União, Brasília.

BRASIL. Secretaria do Tesouro Nacional. **Siconfi: Sistema de Informações Contábeis e Fiscais do Setor Público Brasileiro**. 2026. Brasília: STN. Disponível em: <https: //siconfi.tesouro.gov.br/>. Acesso em: 29 nov. 2026.

INSTITUTO CIDADES SUSTENTÁVEIS; SUSTAINABLE DEVELOPMENT SOLUTIONS NETWORK. **Índice de Desenvolvimento Sustentável das Cidades – Brasil (IDSC-BR): metodologia**. [s.d.]. Disponível em: <https://www.cidadessustentaveis.org.br/arquivos/id sc-br/Metodologia.pdf>. Acesso em: 30 nov. 2026.

LEI, F. et al. Spider 2.0: Evaluating language models on real-world enterprise text-to-SQL workflows. In: **International Conference on Learning Representations (ICLR)**. Singapura: OpenReview, 2025.

OBSERVATÓRIO DA CFEM. **1ª Oficina do Observatório da CFEM: Transparência, Orçamento e Diagnóstico Participativo. Plano da oficina**. 2026. Documento interno. Belém: UFPA.

OBSERVATÓRIO DA CFEM. **CFEM nos municípios: o que entrou e para onde foi (SICONFI/MSC)**. 2026. Notebook Google Colab (CFEM_SICONFI_municipios.ipynb). Belém: UFPA. Dados consultados na API do Siconfi até nov. 2026.

OBSERVATÓRIO DA CFEM. **Laboratório de fontes de dados: Região de Integração Carajás (PA). Relatório de evidências**. Belém, 2026. Relatório interno da equipe, 19 out. 2026. Execuções do notebook em 17 e 19 out. 2026.

OBSERVATÓRIO DA CFEM. **Panorama de Conversational Data Analysis para o OBCFEM**. 2026. Apresentação interna da equipe. Belém: UFPA. 12 nov. 2026.

PEDRO, R. et al. Prompt-to-SQL injections in LLM-integrated web applications: Risks and defenses. In: **International Conference on Software Engineering (ICSE)**. Ottawa: IEEE/ACM, 2025.

PEDROSO, B. C.; PEREIRA, M. R.; PEREIRA, D. A. Performance evaluation of LLMs in the text-to-SQL task in Portuguese. In: **Anais do XXI Simpósio Brasileiro de Sistemas de Informação (SBSI)**. Porto Alegre: SBC, 2025. p. 260–269.

QUAMAR, A. et al. Natural language interfaces to data. **Foundations and Trends in Databases**, v. 11, n. 4, p. 319–414, 2022.

SAPARINA, I.; LAPATA, M. AMBROSIA: A benchmark for parsing ambiguous questions into database queries. In: **Advances in Neural Information Processing Systems (NeurIPS)**. Vancouver: Curran Associates, 2024.

SEQUEDA, J.; ALLEMANG, D.; JACOB, B. A benchmark to understand the role of knowledge graphs on large language model’s accuracy for question answering on enterprise SQL databases. In: **Proceedings of the 7th Joint Workshop on Graph Data Management Experiences & Systems (GRADES) and Network Data Analytics (NDA)**. Santiago, Chile: ACM, 2024. p. 5:1–5:12.

YAO, Z. et al. Arctic-Text2SQL-R1: Simple rewards, strong reasoning in text-to-SQL. In: **Findings of the Association for Computational Linguistics: ACL 2026**. San Diego: Association for Computational Linguistics, 2026. p. 26966–26995.

## APÊNDICE A – ROTAS DA API DO OBSERVATÓRIO

Endereço base: <https://obcefem-api.vercel.app>. Documentação interativa em `/docs`.

**Tabela 26 –** Rotas da API do Observatório

|**Rota**|**Uso no front**|
|---|---|
|`GET /saude`|Estado da carga e versão dos dados|
|`GET /meta`|Monta os filtros: anos, substâncias, municípios, cores, cobertura do último ano, fontes|
|`GET /indicadores`|Cartões: total da região, Parauapebas, Canaã, soma, médias PA e BR|
|`GET /evolucao-anual`|Barras empilhadas por ano|
|`GET /comparacao-medias`|Cidades-foco × médias da RI Carajás, do PA e do BR|
|`GET /participacao`|Participação no total da região, por ano|
|`GET /ranking`|Municípios da região ordenados por valor, com linhas de média|
|`GET /serie-mensal`|Série mensal, com indicação dos meses incompletos|
|`GET /substancias`|Principais substâncias|
|`GET /mapa-calor`|Matriz município × ano|
|`GET /titulares`|Maiores titulares nas cidades-foco|
|`GET /tabela-resumo`|Município × ano, com linhas de média|
|`GET /painel`|Todas as anteriores em uma chamada|
|`GET /exportar.csv`|Linhas filtradas em CSV (padrão brasileiro)|
|`GET /distribuicao/...`|Regras, indicadores, fluxo (Sankey), destinos por ano, cota municipal × médias, peso nos repasses, ranking, tabelas e exportação|

Todas as rotas de visualização aceitam os mesmos filtros: `base`, `ano _inicio`, `ano_ fim`, `mes _inicio`, `mes_ fim`, `substancias`, `agrupar _substancias`, `tipo_ titular`, `municipios`, `denominador`, `excluir _foco_ das _medias` e `top_ n`. Valores inválidos retornam o código 422 com a lista de opções válidas.
