# Product Backlog do Observatório da CFEM

Retrato de 30/12/2026 do Product Backlog da plataforma, lido na ferramenta de gestão do projeto (ClickUp, projeto "CFEM 3 · Produto – Plataforma Observatório", lista "Product Backlog"). São 51 itens, 3 entregas contratuais e 48 itens (PB-01 a PB-48), com 91 subtarefas. Entre os itens, 15 estão EM PROGRESSO (PB-01 a PB-03, PB-05 a PB-15 e PB-41) e 36 PENDENTES. Entre as subtarefas, 41 estão CONCLUÍDAS, 6 EM PROGRESSO e 44 PENDENTES.

O retrato anterior era de 19/11/2026. Em 30/12/2026 entraram 56 subtarefas do que já está no repositório ou falta nele, e 12 itens passaram a EM PROGRESSO (PB-05 a PB-15 e PB-41); o PB-03 já tinha mudado antes. As subtarefas de PB-31 a PB-36, antes só contadas, agora aparecem com nome. Nomes, datas de vencimento e prioridades de PB-01 a PB-48 não mudaram.

Como ler este arquivo:

- **A lista viva fica na ferramenta de gestão.** Aqui está a cópia de uma data. Ao exportar de novo, troque as tabelas das seções 1 e 2 e a data acima, e revise a seção 3.
- **O backlog diz o que o produto deve entregar e quando.** Ele não é fonte de regra de negócio: uma regra só nasce ou muda por decisão do mantenedor, como descreve o [README das regras](../regras-de-negocio/README.md).
- **As seções 1 e 2 são a exportação, sem alteração de conteúdo.** As seções 3 a 5 são leitura feita neste repositório em 12/11/2026 e revista em 19/11/2026 e, em parte, em 30/12/2026 (PB-01, PB-02, PB-05, PB-14, PB-41 e prazos): ligam cada item às regras e decisões que já existem e apontam o que falta ou conflita.

## 1. Entregas contratuais

| ID | Nome | Tags | Data de vencimento | Prioridade |
| --- | --- | --- | --- | --- |
| [1.5] | ENTREGA – Implementar a plataforma e a base de dados padronizada e documentada para consulta pública | entrega-contratual, meta-1 | 31/03/2028 | Alta |
| [1.6] | ENTREGA – Testes de software (funcional, carga e aceitação), implantação e sustentabilidade | entrega-contratual, meta-1 | 31/03/2028 | Alta |
| [4.2] | ENTREGA – Desenvolver o marketplace como um espaço na plataforma | entrega-contratual, meta-4 | 30/09/2028 | Alta |

As três estão PENDENTES. A [1.6] tem duas subtarefas, listadas na seção 2.

## 2. Itens do backlog (PB-01 a PB-48)

| ID | Nome | Status | Data de vencimento | Prioridade | Subtarefas |
| --- | --- | --- | --- | --- | --- |
| PB-01 | Definir arquitetura e stack da plataforma (front-end, back-end, banco analítico, hospedagem) | EM PROGRESSO | 31/10/2026 | Alta | 8 (5 concluídas) |
| PB-02 | Configurar repositório, integração contínua e ambientes de desenvolvimento e homologação | EM PROGRESSO | 30/11/2026 | Alta | 7 (5 concluídas) |
| PB-03 | Modelar o banco de dados analítico (CFEM, orçamento, indicadores, territórios) | EM PROGRESSO | 30/11/2026 | Alta | 2 (2 concluídas) |
| PB-04 | Como administrador, quero perfis de acesso (público, gestor, administrador) para controlar quem publica e modera | PENDENTE | 31/12/2026 | Alta | — |
| PB-05 | Como cidadão, quero uma navegação simples e acessível para encontrar as informações do Observatório | EM PROGRESSO | 31/12/2026 | Alta | 4 (3 concluídas) |
| PB-06 | Carregar a série histórica de 10 anos de arrecadação e uso da CFEM dos dois municípios | EM PROGRESSO | 31/12/2026 | Alta | 4 (4 concluídas) |
| PB-07 | Carregar a base socioeconômica e socioambiental (dimensões social, econômica, ambiental e institucional) | EM PROGRESSO | 28/02/2027 | Alta | 8 (4 concluídas) |
| PB-08 | Automatizar a atualização periódica das fontes (ANM, TCM-PA, orçamentos municipais) | EM PROGRESSO | 31/05/2027 | Normal | 5 (2 concluídas) |
| PB-09 | Como pesquisador, quero o catálogo de metadados e o dicionário de dados para entender a origem de cada variável | EM PROGRESSO | 31/03/2027 | Alta | 2 (1 concluídas) |
| PB-10 | Como cidadão, quero consultar e baixar a base de dados (CSV/API) para fazer minhas próprias análises | EM PROGRESSO | 31/05/2027 | Alta | 5 (4 concluídas) |
| PB-11 | Como cidadão, quero ver um painel da arrecadação da CFEM ao longo do tempo para acompanhar quanto cada município recebe | EM PROGRESSO | 31/03/2027 | Alta | 4 (2 concluídas) |
| PB-12 | Como conselheiro, quero ver onde os recursos da CFEM e do orçamento foram aplicados (por área) para avaliar as prioridades | EM PROGRESSO | 30/04/2027 | Alta | 4 (2 concluídas) |
| PB-13 | Como gestor, quero ver o quadro de indicadores por dimensão para avaliar o desenvolvimento municipal | EM PROGRESSO | 30/04/2027 | Alta | 3 (0 concluídas) |
| PB-14 | Como usuário, quero filtrar painéis por período, município e dimensão | EM PROGRESSO | 31/05/2027 | Alta | 3 (2 concluídas) |
| PB-15 | Como usuário, quero comparar indicadores entre municípios e ao longo do tempo | EM PROGRESSO | 30/06/2027 | Normal | 2 (1 concluídas) |
| PB-16 | Publicar as visualizações das análises estatísticas e correlações (CFEM × indicadores) | PENDENTE | 30/06/2027 | Alta | — |
| PB-17 | Como cidadão, quero ler artigos curtos sobre as análises dos indicadores | PENDENTE | 30/09/2027 | Alta | — |
| PB-18 | Como participante dos cursos, quero acessar cartilha, apresentação e guia de uso na plataforma | PENDENTE | 30/09/2027 | Normal | — |
| PB-19 | Como equipe do projeto, quero um módulo de gestão de conteúdo para publicar textos e materiais sem depender dos desenvolvedores | PENDENTE | 30/06/2027 | Alta | — |
| PB-20 | Como cidadão, quero páginas que expliquem o que é a CFEM e o projeto | PENDENTE | 30/06/2027 | Normal | — |
| PB-21 | Como gestor, quero ver os indicadores num mapa por bairro/jurisdição para identificar desigualdades no território | PENDENTE | 31/08/2027 | Alta | — |
| PB-22 | Carregar os limites territoriais (bairros, distritos) dos dois municípios | PENDENTE | 30/06/2027 | Alta | — |
| PB-23 | Como usuário, quero clicar num bairro e ver sua ficha de indicadores | PENDENTE | 30/09/2027 | Normal | — |
| PB-24 | Como cidadão, quero enviar informações e relatos ao Observatório (canal de escuta) | PENDENTE | 30/09/2027 | Alta | — |
| PB-25 | Como cidadão, quero comentar indicadores e publicações, com moderação pela equipe | PENDENTE | 31/10/2027 | Alta | — |
| PB-26 | Como equipe, quero abrir consultas públicas e mostrar os resultados | PENDENTE | 30/11/2027 | Normal | — |
| PB-27 | Incorporar à plataforma os ajustes do quadro de indicadores validados nas oficinas | PENDENTE | 31/03/2028 | Alta | — |
| PB-28 | Como cidadão, quero acompanhar o andamento das demandas que enviei | PENDENTE | 31/12/2027 | Baixa | — |
| PB-29 | Como usuário, quero escolher indicadores e gerar um relatório em PDF | PENDENTE | 30/11/2027 | Alta | — |
| PB-30 | Como conselheiro, gestor ou educador, quero modelos de relatório adequados ao meu público | PENDENTE | 31/01/2028 | Normal | — |
| PB-31 | Escolher o modelo de IA, o provedor e a arquitetura de busca em documentos (RAG) | PENDENTE | 30/09/2027 | Alta | 5 (1 concluídas) |
| PB-32 | Indexar os dados validados e os conteúdos do Observatório como base de conhecimento do assistente | PENDENTE | 30/11/2027 | Alta | 4 (0 concluídas) |
| PB-33 | Como cidadão, quero perguntar ao assistente sobre a CFEM e os indicadores e receber respostas com as fontes | PENDENTE | 31/12/2027 | Alta | 5 (0 concluídas) |
| PB-34 | Como gestor, quero que o assistente resuma informações e aponte padrões nos indicadores | PENDENTE | 31/01/2028 | Normal | 3 (0 concluídas) |
| PB-35 | Aplicar salvaguardas ao assistente: escopo restrito, transparência, proteção de dados e registro de uso | PENDENTE | 31/01/2028 | Alta | 4 (1 concluídas) |
| PB-36 | Avaliar a qualidade das respostas do assistente com um conjunto de perguntas de teste | PENDENTE | 29/02/2028 | Normal | 4 (0 concluídas) |
| PB-37 | Como responsável por uma iniciativa local, quero cadastrar meu projeto no marketplace | PENDENTE | 31/01/2028 | Alta | — |
| PB-38 | Como visitante, quero buscar iniciativas por município e área | PENDENTE | 31/03/2028 | Alta | — |
| PB-39 | Como moderador, quero aprovar ou recusar cadastros do marketplace | PENDENTE | 29/02/2028 | Alta | — |
| PB-40 | Como visitante, quero ver a página de uma iniciativa e como entrar em contato | PENDENTE | 31/05/2028 | Normal | — |
| PB-41 | Criar testes funcionais automatizados das funcionalidades principais | EM PROGRESSO | 31/03/2028 | Alta | 3 (2 concluídas) |
| PB-42 | Executar testes de carga | PENDENTE | 29/02/2028 | Alta | — |
| PB-43 | Conduzir testes de aceitação com a Vale e representantes dos usuários | PENDENTE | 31/03/2028 | Alta | — |
| PB-44 | Garantir acessibilidade e uso em celular | PENDENTE | 31/03/2028 | Normal | — |
| PB-45 | Revisar segurança e adequação à LGPD (política de privacidade, termos de uso) | PENDENTE | 31/01/2028 | Alta | — |
| PB-46 | Implantar em produção (servidor, domínio, certificado) | PENDENTE | 31/07/2027 | Alta | — |
| PB-47 | Configurar monitoramento, backup e documentação técnica | PENDENTE | 31/03/2028 | Alta | — |
| PB-48 | Preparar a sustentabilidade e replicabilidade (código documentado, guia para outros municípios, transferência) | PENDENTE | 31/03/2028 | Alta | — |

Subtarefas, na situação de 30/12/2026. "Concluído" quer dizer integrado à `develop`, não publicado em produção: os PRs #128 a #150 ainda não estavam na `main` nessa data.

| Item | Subtarefa | Status | Data de vencimento | Prioridade |
| --- | --- | --- | --- | --- |
| [1.6] | [1.6.1] Elaborar o relatório de testes (funcional, carga e aceitação) | PENDENTE | 31/03/2028 | — |
| [1.6] | [1.6.2] Elaborar o relatório de implantação e sustentabilidade | PENDENTE | 31/03/2028 | — |
| PB-01 | Definir a arquitetura e a stack do front-end, incluindo a integração com a API. | CONCLUÍDO | — | — |
| PB-01 | Fazer frontend consumir a api | CONCLUÍDO | — | — |
| PB-01 | Decidir hospedagem e implantação | PENDENTE | — | — |
| PB-01 | Consolidar as decisões e verificar pendências | PENDENTE | — | — |
| PB-01 | Definir a stack do back-end (ADR-007, 008, 010 e 018) | CONCLUÍDO | — | — |
| PB-01 | Definir o armazenamento dos dados publicados e dos dados de usuários (ADR-009 e 016) | CONCLUÍDO | — | — |
| PB-01 | Definir a execução e o agendamento das coletas (ADR-011) | CONCLUÍDO | — | — |
| PB-01 | Aprovar o ADR-019 (arquitetura do front-end) com a coordenação | PENDENTE | — | — |
| PB-02 | Configurar e validar o workflow de CI | CONCLUÍDO | — | Alta |
| PB-02 | Aplicar a estrutura de código do ADR-013 | CONCLUÍDO | — | Alta |
| PB-02 | Configurar os ambientes de desenvolvimento e homologação-Documentar e validar o fluxo de CI e dos ambientes | EM PROGRESSO | — | Alta |
| PB-02 | Criar o job de CI do front-end | CONCLUÍDO | — | — |
| PB-02 | Definir a organização do repositório, os testes e os padrões de código (ADR-012, 013 e 017) | CONCLUÍDO | — | — |
| PB-02 | Montar o ambiente de desenvolvimento em Docker | CONCLUÍDO | — | — |
| PB-02 | Publicar em homologação a cada merge | PENDENTE | — | — |
| PB-03 | Definir o esquema comum das observações e os territórios | CONCLUÍDO | — | — |
| PB-03 | Definir o formato do pacote publicado (ADR-014) | CONCLUÍDO | — | — |
| PB-05 | Criar o portal com a página inicial e as 4 dimensões | CONCLUÍDO | — | — |
| PB-05 | Carregar páginas sob demanda e reduzir as imagens (F12 e F13) | CONCLUÍDO | — | — |
| PB-05 | Trocar os textos técnicos por linguagem para o leitor (F24) | CONCLUÍDO | — | — |
| PB-05 | Confirmar os textos e o uso do logotipo da Vale no rodapé (F16) | PENDENTE | — | — |
| PB-06 | Carregar a arrecadação da CFEM | CONCLUÍDO | — | — |
| PB-06 | Carregar a CFEM recebida pelos municípios | CONCLUÍDO | — | — |
| PB-06 | Carregar o uso da CFEM declarado pelos municípios desde 2019 | CONCLUÍDO | — | — |
| PB-06 | Carregar a CFEM declarada de 2013 a 2018 | CONCLUÍDO | — | — |
| PB-07 | Carregar o PIB dos municípios, do Pará e do Brasil | CONCLUÍDO | — | — |
| PB-07 | Carregar a população e os valores por habitante | CONCLUÍDO | — | — |
| PB-07 | Carregar as finanças municipais (SICONFI) | CONCLUÍDO | — | — |
| PB-07 | Carregar os preços de ferro e cobre e o IPCA | CONCLUÍDO | — | — |
| PB-07 | Carregar os dados da dimensão social | PENDENTE | — | — |
| PB-07 | Carregar os dados da dimensão ambiental | PENDENTE | — | — |
| PB-07 | Carregar os dados da dimensão institucional | PENDENTE | — | — |
| PB-07 | Criar a conta de serviço do Google Cloud (Base dos Dados e Earth Engine) | PENDENTE | — | — |
| PB-08 | Arquivar as versões dos dados da ANM automaticamente | CONCLUÍDO | — | — |
| PB-08 | Automatizar a coleta por fonte e a montagem do pacote | CONCLUÍDO | — | — |
| PB-08 | Corrigir a falha de tag repetida na montagem do pacote (#146) | EM PROGRESSO | — | — |
| PB-08 | Automatizar a captura das referências da ANM fora do GitHub (#73) | PENDENTE | — | — |
| PB-08 | Levar a develop à main e rodar as coletas novas | PENDENTE | — | — |
| PB-09 | Criar o manifesto de indicadores com fonte, unidade e método | CONCLUÍDO | — | — |
| PB-09 | Criar a página pública do catálogo e do dicionário de dados | PENDENTE | — | — |
| PB-10 | Criar a consulta e o download em CSV por dimensão | CONCLUÍDO | — | — |
| PB-10 | Entregar somas, rankings e variações prontos na API | CONCLUÍDO | — | — |
| PB-10 | Documentar o contrato da API e testar todas as rotas | CONCLUÍDO | — | — |
| PB-10 | Melhorar o desempenho da API | CONCLUÍDO | — | — |
| PB-10 | Publicar a API em endereço público | PENDENTE | — | — |
| PB-11 | Mostrar o gráfico da arrecadação com dados da API | CONCLUÍDO | — | — |
| PB-11 | Entregar na API médias, ranking, substâncias, titulares e autuações da CFEM | CONCLUÍDO | — | — |
| PB-11 | Criar as páginas de arrecadação e de distribuição da CFEM (F28) | PENDENTE | — | — |
| PB-11 | Criar o botão de valor nominal e real nos gráficos (F31) | PENDENTE | — | — |
| PB-12 | Entregar a despesa por função na API | CONCLUÍDO | — | — |
| PB-12 | Ligar o explorador da despesa à API | CONCLUÍDO | — | — |
| PB-12 | Mostrar no explorador as funções e subfunções dos dados publicados (F26) | PENDENTE | — | — |
| PB-12 | Criar um explorador da despesa para cada dimensão (F27) | PENDENTE | — | — |
| PB-13 | Ligar os gráficos das 4 dimensões à API (F22) | EM PROGRESSO | — | — |
| PB-13 | Tirar as contas do front-end (F29) | EM PROGRESSO | — | — |
| PB-13 | Criar o selo "Referência, não conferido" (F30) | PENDENTE | — | — |
| PB-14 | Criar os filtros da API | CONCLUÍDO | — | — |
| PB-14 | Criar o filtro de período no portal | CONCLUÍDO | — | — |
| PB-14 | Guardar os filtros na URL | PENDENTE | — | — |
| PB-15 | Entregar na API as médias e os grupos de comparação | CONCLUÍDO | — | — |
| PB-15 | Criar a tela de comparação lado a lado de até 4 indicadores | PENDENTE | — | — |
| PB-31 | PB-31.1 Levantar requisitos, restrições e orçamento do assistente | CONCLUÍDO | 17/12/2026 | Urgente |
| PB-31 | PB-31.2 Mapear alternativas de arquitetura e consolidar os testes iniciais | EM PROGRESSO | 14/01/2027 | Alta |
| PB-31 | PB-31.3 Prototipar e avaliar alternativas para perguntas sobre indicadores | PENDENTE | 20/05/2027 | Alta |
| PB-31 | PB-31.4 Prototipar e avaliar alternativas para busca em documentos | PENDENTE | 17/06/2027 | Alta |
| PB-31 | PB-31.5 Consolidar a escolha de modelo, provedor e arquitetura com estimativa de custo de tokens | PENDENTE | 09/09/2027 | Alta |
| PB-32 | PB-32.1 Definir com a equipe de dados o escopo da base de conhecimento e o critério de validado | PENDENTE | 22/04/2027 | Urgente |
| PB-32 | PB-32.2 Construir a base de conhecimento com documentos e indicadores validados | PENDENTE | 09/09/2027 | Alta |
| PB-32 | PB-32.2.1 Buscar como dados dinâmicos são atualizados em bases de dados vetoriais | PENDENTE | 07/01/2027 | Alta |
| PB-32 | PB-32.3 Garantir que só conteúdo validado entre na base e que ela se atualize ao publicar | PENDENTE | 11/11/2027 | Alta |
| PB-33 | PB-33.1 Definir com o front o formato das respostas e da conversa | PENDENTE | 25/02/2027 | Alta |
| PB-33 | PB-33.2 Construir o fluxo de respostas sobre indicadores | PENDENTE | 12/08/2027 | Alta |
| PB-33 | PB-33.3 Construir o fluxo de respostas sobre documentos | PENDENTE | 14/10/2027 | Alta |
| PB-33 | PB-33.4 Garantir citação de fontes e a resposta não sei | PENDENTE | 11/11/2027 | Alta |
| PB-33 | PB-33.5 Integrar à interface e validar com perguntas de cidadãos | PENDENTE | 16/12/2027 | Alta |
| PB-34 | PB-34.1 Levantar com especialistas e gestores os resumos e padrões úteis | PENDENTE | 01/04/2027 | Alta |
| PB-34 | PB-34.2 Construir resumos e detecção de padrões com os números visíveis | PENDENTE | 30/12/2027 | Alta |
| PB-34 | PB-34.3 Integrar o perfil gestor e validar com especialistas | PENDENTE | 13/01/2028 | Normal |
| PB-35 | PB-35.1 Levantar exigências de LGPD, transparência e aprovações | CONCLUÍDO | 10/12/2026 | Urgente |
| PB-35 | PB-35.2 Definir a política de uso do assistente: escopo, recusas, aviso de IA e registro | PENDENTE | 06/05/2027 | Alta |
| PB-35 | PB-35.3 Implementar as salvaguardas e o registro de uso | PENDENTE | 16/12/2027 | Alta |
| PB-35 | PB-35.4 Testar as salvaguardas com casos adversariais | PENDENTE | 13/01/2028 | Alta |
| PB-36 | PB-36.1 Montar o conjunto inicial de perguntas e o protocolo de avaliação | EM PROGRESSO | 14/01/2027 | Alta |
| PB-36 | PB-36.2 Automatizar a avaliação e o registro de resultados por versão | PENDENTE | 11/02/2027 | Alta |
| PB-36 | PB-36.3 Ampliar e validar o conjunto de perguntas com especialistas | PENDENTE | 11/11/2027 | Normal |
| PB-36 | PB-36.4 Avaliar a versão final e registrar a taxa de acerto | PENDENTE | 10/02/2028 | Alta |
| PB-41 | Rodar os testes do back-end no CI | CONCLUÍDO | — | — |
| PB-41 | Rodar os testes do front-end no CI | CONCLUÍDO | — | — |
| PB-41 | Testar os fluxos principais do portal | PENDENTE | — | — |

A PB-32.2.1 é subtarefa da PB-32.2.

Resumo por prioridade dos 51 itens: 39 Alta (36 do backlog e as 3 entregas), 11 Normal (PB-08, 15, 18, 20, 23, 26, 30, 34, 36, 40 e 44) e 1 Baixa (PB-28).

## 3. Correspondência com a documentação

Leitura de 12/11/2026, revista em 19/11/2026. O agrupamento por assunto é deste arquivo, não da exportação. A coluna "Situação" usa quatro valores:

| Situação | Significado |
| --- | --- |
| **Com regra** | As regras vigentes já dizem o que o item deve garantir |
| **Parcial** | As regras cobrem a parte de dados do item; o restante não tem regra |
| **Sem regra** | Nenhum documento do repositório trata do item |
| **Conflito** | O texto do item contradiz uma regra; o conflito está registrado em [pendencias.md, seção 6](../regras-de-negocio/pendencias.md#6-conflitos-com-o-product-backlog), sem decisão. Conflito já decidido sai do valor entre parênteses |

"Decisão N do mapa" é a linha N do [mapa de decisões técnicas](../adr/README.md). Em 19/11/2026 estão aceitas as decisões 1 a 8, 10 e 11 (ADR-007 a ADR-016), a 6 (hospedagem e segredos) como provisória, em Docker local até haver acesso à AWS; a 9 (assistente de IA) está pendente.

### Fundação

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-01 Arquitetura e stack | Em progresso desde o retrato de 19/11/2026. Decisões 1 a 10 do mapa: aceitas a 1 e a 2 em 11/11/2026 ([ADR-007](../adr/ADR-007-onde-mora-o-produto.md), [ADR-008](../adr/ADR-008-linguagem-e-ambiente.md)), a 3 a 5 em 13/11/2026 ([ADR-009](../adr/ADR-009-armazenamento-das-camadas.md) a [ADR-011](../adr/ADR-011-execucao-e-agendamento-das-coletas.md)), a 7, 8 e 10 em 17/11/2026 ([ADR-012](../adr/ADR-012-testes-lint-e-ci.md) a [ADR-014](../adr/ADR-014-formato-do-pacote-publicado.md)) e a 6, como provisória, em 19/11/2026 ([ADR-015](../adr/ADR-015-hospedagem-provisoria-e-segredos.md): Docker local, AWS provável, revisão em 31/03/2027); a 9 está pendente. Em 30/12/2026 o mantenedor registrou que a hospedagem ainda não foi decidida: a subtarefa continua PENDENTE, e o ADR-015 vale só como ambiente provisório. O front-end entrou no mapa em 04/12/2026 como decisão 14 ([ADR-019](../adr/ADR-019-arquitetura-frontend-e-integracao-api.md), proposto: React, TypeScript e Vite em `frontend/`, PR #70), com pendências de integração com a API em [pendencias-implementacao-adr-019.md](../adr/pendencias-implementacao-adr-019.md); o serviço de produção da AWS ainda será decidido | Parcial |
| PB-02 Repositório, integração contínua e ambientes | Em progresso desde o retrato de 19/11/2026. Decisões 7 (qualidade) e 8 (organização do repositório) do mapa, aceitas em 17/11/2026 ([ADR-012](../adr/ADR-012-testes-lint-e-ci.md), [ADR-013](../adr/ADR-013-organizacao-do-repositorio.md)): as subtarefas de CI e de estrutura do código aplicam esses ADRs. A subtarefa dos ambientes de desenvolvimento e homologação aplica o [ADR-015](../adr/ADR-015-hospedagem-provisoria-e-segredos.md) (19/11/2026): imagem Docker na máquina de cada pessoa e, se for possível, numa máquina da universidade. Em 30/12/2026 há CI do backend, do front-end e das regras e o ambiente de desenvolvimento em Docker; falta a homologação. Já existe o fluxo de branches do `AGENTS.md` e o arquivamento da ANM a cada 4 horas ([guia](../guias/arquivo-anm.md)) | Parcial |
| PB-03 Modelo do banco analítico | [modelo-de-dados.md](../regras-de-negocio/modelo-de-dados.md) (esquema único, RN-MOD-01 a 04; manifesto, RN-MOD-25) e [territorio.md](../regras-de-negocio/territorio.md). O armazenamento é a decisão 3 do mapa, pendente em 12/11/2026 e depois aceita: arquivos ([ADR-009](../adr/ADR-009-armazenamento-das-camadas.md)), em parquet por indicador com manifestos JSON ([ADR-014](../adr/ADR-014-formato-do-pacote-publicado.md)). Não há banco de dados para os dados do observatório: "banco analítico" é o nome do item no backlog, e na prática o PB-03 modela o pacote publicado (nota de 19/11/2026) | Com regra |
| PB-04 Perfis de acesso (público, gestor, administrador) | Nenhuma regra; RN-ENT-02 descreve só leitura e metadados. O armazenamento é a decisão 11 do mapa, aceita em 19/11/2026 ([ADR-016](../adr/ADR-016-armazenamento-dos-dados-de-usuarios.md): PostgreSQL); o método de login não foi decidido. Os dados pessoais seguem RN-PRI-11 (conflito B1 decidido em 19/11/2026); fora da primeira versão (RN-ENT-12) | Sem regra |
| PB-05 Navegação simples e acessível | Nenhuma regra. O portal existe em `frontend/` desde 04/12/2026 ([ADR-019](../adr/ADR-019-arquitetura-frontend-e-integracao-api.md), proposto), com pendências em [pendencias-implementacao-adr-019.md](../adr/pendencias-implementacao-adr-019.md) | Sem regra |

### Dados

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-06 Série de 10 anos de arrecadação e uso da CFEM dos dois municípios | [mineracao-cfem.md](../regras-de-negocio/mineracao-cfem.md): arrecadação desde 2003 (RN-CFE-22), nos 12 municípios (RN-TER-01); "os dois municípios" são os de foco (RN-TER-13, conflito B2 decidido em 17/11/2026). O "uso" é a despesa paga com fonte CFEM declarada pelo município, desde 2019 (RN-CFE-24, revisão de 28/11/2026). Os 10 anos são o mínimo: a série inteira disponível é mostrada (conflito B3 decidido em 20/11/2026). As repetições integrais da arrecadação são somadas, como na `obcefem_api` (RN-VPU-11, exceção de 08/11/2026): 129 na edição de 30/10/2026 e 28, somando R$ 22.973,97, na de 23/11/2026 | Com regra |
| PB-07 Base socioeconômica e socioambiental por dimensão | [regras-por-fonte.md](../regras-de-negocio/regras-por-fonte.md), [indicadores-derivados-e-compostos.md](../regras-de-negocio/indicadores-derivados-e-compostos.md) e o manifesto (RN-MOD-25). As regras organizam os indicadores em blocos temáticos. A dimensão econômica é a primeira e tem composição decidida (RN-ENT-12, 13/11/2026); a correspondência das outras três dimensões com os blocos não está definida | Parcial |
| PB-08 Atualização automática (ANM, TCM-PA, orçamentos municipais) | Agenda por fonte (RN-TMP-01, RN-TMP-02), publicação só de lote validado (RN-VPU-01, RN-VPU-03) e a decisão 5 do mapa, aceita em 13/11/2026 ([ADR-011](../adr/ADR-011-execucao-e-agendamento-das-coletas.md)). "TCM-PA e orçamentos municipais" são lidos como finanças municipais pelo SICONFI (RN-FNT-04; conflito B4 decidido em 19/11/2026); o TCM-PA não entra como fonte | Com regra |
| PB-09 Catálogo de metadados e dicionário de dados | Manifesto único (RN-MOD-25), proveniência (RN-MOD-21, RN-FON-13) e o [glossário](../regras-de-negocio/glossario.md) | Com regra |
| PB-10 Consulta e download (CSV/API) | API própria e CSV aberto (RN-ENT-02, RN-ENT-03), metadados nas exportações (RN-ENT-05, decidida em 19/11/2026), arquivos integrais da ANM fora do consumidor (RN-ENT-06) | Com regra |
| PB-22 Limites territoriais (bairros, distritos) dos dois municípios | Nada abaixo do município; "os dois municípios" são os de foco (RN-TER-13, conflito B2 decidido em 17/11/2026) | Conflito (B5) |

### Painéis e análises

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-11 Painel da arrecadação da CFEM no tempo | Primeiros dados entregues para os painéis (RN-ENT-09, decidida em 19/11/2026), só dado homologado (RN-VPU-10). Atenção ao texto: "quanto cada município recebe" é a CFEM recebida (distribuição), que não se confunde com a arrecadada (RN-CFE-02, RN-CFE-03) | Com regra |
| PB-12 Onde a CFEM e o orçamento foram aplicados, por área | Despesa por função pelo SICONFI (RN-FNT-04). CFEM repassada como produtor (ANM), receita declarada na MSC e conferida com a DCA, e despesa com fonte CFEM por função e subfunção nos três estágios (MSC), lado a lado; o aviso de diferença está suspenso até a parcela de município afetado entrar (RN-CFE-24, revisão de 28/11/2026, desde 2019) | Com regra |
| PB-13 Quadro de indicadores por dimensão | Manifesto (RN-MOD-25), regras dos derivados e compostos (RN-IND-01 a 13), painel de status (RN-ENT-04); a dimensão econômica é a primeira (RN-ENT-12) | Com regra |
| PB-14 Filtros por período, município e dimensão | Nada específico; os metadados de cada ponto seguem RN-VPU-09. Em 30/12/2026 a API filtra os dados e o portal tem o filtro de período, que ainda não fica guardado na URL | Sem regra |
| PB-15 Comparar municípios e períodos | Municípios de comparação (RN-TER-09), agregação regional (RN-TER-02) e as regras de comparabilidade de [modelo-de-dados.md](../regras-de-negocio/modelo-de-dados.md) (RN-MOD-13 a 19) | Com regra |
| PB-16 Análises estatísticas e correlações (CFEM × indicadores) | Só a marca de análise derivada (RN-IND-05, PROPOSTA). Não há regra sobre método, publicação ou ressalvas de correlações | Parcial |

### Conteúdo

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-17 Artigos curtos sobre as análises | Nada | Sem regra |
| PB-18 Cartilha, apresentação e guia de uso | Nada | Sem regra |
| PB-19 Módulo de gestão de conteúdo | Nada | Sem regra |
| PB-20 Páginas sobre a CFEM e o projeto | Nada como regra; o [glossário](../regras-de-negocio/glossario.md) e [mineracao-cfem.md](../regras-de-negocio/mineracao-cfem.md) servem de insumo | Sem regra |

### Mapa por bairro

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-21 Indicadores num mapa por bairro/jurisdição | Nada abaixo do município | Conflito (B5) |
| PB-23 Ficha de indicadores do bairro | Nada abaixo do município | Conflito (B5) |

### Participação

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-24 Canal de escuta (envio de relatos) | Nada | Sem regra |
| PB-25 Comentários com moderação | Nada | Sem regra |
| PB-26 Consultas públicas | Nada | Sem regra |
| PB-27 Ajustes do quadro de indicadores validados nas oficinas | Nada sobre o processo; a mudança entraria pelo manifesto (RN-MOD-25) | Sem regra |
| PB-28 Acompanhar demandas enviadas | Nada | Sem regra |

### Relatórios

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-29 Relatório em PDF com indicadores escolhidos | Exportações levam os metadados (RN-ENT-05, decidida em 19/11/2026) e leem só a camada publicada (RN-ENT-01) | Parcial |
| PB-30 Modelos de relatório por público | Nada | Sem regra |

### Assistente de IA

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-31 Modelo, provedor e arquitetura de busca (RAG) | Decisão 9 do mapa, pendente em 19/11/2026 | Sem regra |
| PB-32 Indexar dados validados e conteúdos | O assistente lê só a camada publicada (RN-ENT-01; RN-ENT-07). Não há regra sobre indexar conteúdos editoriais | Parcial |
| PB-33 Perguntas com respostas e fontes | RN-ENT-07: responder só com a camada publicada, com fonte, período e limitações, sem calcular | Com regra |
| PB-34 Resumos e padrões nos indicadores | Só o limite de RN-ENT-07 | Parcial |
| PB-35 Salvaguardas (escopo, transparência, proteção de dados, registro de uso) | Escopo e transparência em RN-ENT-07. Proteção de dados em RN-PRI-11 (conflito B1 decidido em 19/11/2026); o registro de uso não tem regra | Parcial |
| PB-36 Avaliação com perguntas de teste | RN-ENT-08 (PROPOSTA): critérios listados, metas numéricas em aberto. Em 11/11/2026 o mantenedor definiu que o assistente vem depois do tratamento dos dados | Com regra |

### Marketplace

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-37 Cadastro de iniciativa | Nada | Sem regra |
| PB-38 Busca por município e área | Nada | Sem regra |
| PB-39 Moderação dos cadastros | Nada | Sem regra |
| PB-40 Página da iniciativa e contato | Nada | Sem regra |

### Qualidade e operação

| Item | O que a documentação já tem | Situação |
| --- | --- | --- |
| PB-41 Testes funcionais automatizados | Decisão 7 do mapa, aceita em 17/11/2026 ([ADR-012](../adr/ADR-012-testes-lint-e-ci.md): CI com testes, lint e tipos). Em 30/12/2026 os testes do backend e do front-end rodam no CI; faltam os dos fluxos principais do portal | Sem regra |
| PB-42 Testes de carga | Nada | Sem regra |
| PB-43 Testes de aceitação com a Vale e representantes dos usuários | Nada | Sem regra |
| PB-44 Acessibilidade e uso em celular | Nada | Sem regra |
| PB-45 Segurança e adequação à LGPD | Credenciais (RN-FON-08, RN-PRI-10). A privacidade deixou de ser requisito em 07/11/2026 para os dados das fontes; os dados de usuários seguem a LGPD, e a política de privacidade e os termos de uso são exigidos antes de abrir cadastros (RN-PRI-11, conflito B1 decidido em 19/11/2026). Prazo de guarda e encarregado em aberto | Parcial |
| PB-46 Implantação em produção | Decisão 6 do mapa: o [ADR-015](../adr/ADR-015-hospedagem-provisoria-e-segredos.md) (19/11/2026) registra a AWS como destino provável, sem serviço escolhido, e a revisão em 31/03/2027 se não houver acesso | Sem regra |
| PB-47 Monitoramento, backup e documentação técnica | Relatório de qualidade por execução (RN-VPU-06) e painel de status (RN-ENT-04) cobrem só o monitoramento dos dados | Parcial |
| PB-48 Sustentabilidade e replicabilidade | Nada. A lista de municípios é fixa nos 12 da RI Carajás (RN-TER-01); um guia para outros municípios não está previsto | Sem regra |

### Totais

| Situação | Itens | Quantos |
| --- | --- | ---: |
| Com regra | PB-03, 06, 08, 09, 10, 11, 12, 13, 15, 33, 36 | 11 |
| Parcial | PB-01, 02, 07, 16, 29, 32, 34, 35, 45, 47 | 10 |
| Sem regra | PB-04, 05, 14, 17 a 20, 24 a 28, 30, 31, 37 a 44, 46, 48 | 24 |
| Conflito | PB-21, 22, 23 | 3 |

## 4. Conflitos e lacunas

Os cinco conflitos (B1 a B5) estão em [pendencias.md, seção 6](../regras-de-negocio/pendencias.md#6-conflitos-com-o-product-backlog), com as duas versões e as datas. Em 19/11/2026 estão decididos o B2 (recorte territorial), desde 17/11/2026, o B1 (dados de usuários e LGPD) e o B4 (fontes do orçamento), em 19/11/2026, e o B3 (série de 10 anos), em 20/11/2026; o B5 (bairros) foi adiado pelo mantenedor em 19/11/2026. No B5, a sonda de 19/11/2026 mostrou que o IBGE não tem bairros para nenhum dos 12 municípios, só setores censitários do Censo 2022.

As lacunas maiores, que nenhuma regra cobre:

- **Escrita na plataforma.** Perfis de acesso, gestão de conteúdo, canal de escuta, comentários, consultas públicas e marketplace (PB-04, PB-19, PB-24 a 26, PB-28, PB-37 e PB-39) exigem que a plataforma receba e guarde dados de usuários. As regras só descrevem coleta de fontes públicas e leitura da camada publicada. Onde guardar esses dados é a decisão 11 do [mapa](../adr/README.md), aceita em 19/11/2026: PostgreSQL ([ADR-016](../adr/ADR-016-armazenamento-dos-dados-de-usuarios.md)). Os dados pessoais seguem a LGPD (RN-PRI-11, 19/11/2026); o prazo de guarda, o encarregado e os dados de cada função seguem em aberto.
- **Front-end e conteúdo.** Navegação, filtros, artigos, materiais dos cursos, páginas explicativas, acessibilidade (PB-05, PB-14, PB-17, PB-18, PB-20, PB-44). As regras são do backend.
- **Dimensões do backlog × blocos das regras.** O backlog fala em quatro dimensões (social, econômica, ambiental e institucional); as regras, em blocos temáticos. Em 13/11/2026 o mantenedor decidiu a composição da dimensão econômica (RN-ENT-12: CFEM, PIB, preços, finanças municipais e despesa por função; emprego e renda ficam na social); em 15/11/2026, que a composição das outras três segue o `obcefem` (RN-ENT-12, Exceções).
- **Operação.** Testes de carga e de aceitação, backup e transferência (PB-42, PB-43, PB-47, PB-48).

## 5. Prazos

- **Já vencidos em 30/12/2026:** PB-01 (31/10/2026), PB-02 e PB-03 (30/11/2026), os três em progresso. No PB-01 faltam decidir a hospedagem, aprovar o ADR-019 e consolidar as decisões; a decisão 9 (assistente) também segue pendente. No PB-02 falta a homologação. No PB-03 as duas subtarefas estão concluídas, e falta decidir se o item pode ser fechado.
- **Vencem em 31/12/2026:** PB-04 (pendente), PB-05 e PB-06 (em progresso). As quatro cargas do PB-06 estão concluídas, mas o critério de aceite pede conferência com o relatório do item 1.1, pendente na ferramenta de gestão em 30/12/2026. O PB-04 ficou fora da primeira versão (19/11/2026). Os conflitos do PB-06 (B2 e B3) estão decididos; o "uso da CFEM" cobre de 2019 em diante (RN-CFE-24, revisão de 28/11/2026).
- **Primeira versão no ar.** Em 11/11/2026 o mantenedor informou o prazo de até maio de 2027 (restrição registrada no [mapa de decisões](../adr/README.md)). No backlog, a implantação em produção (PB-46) vence em 31/07/2027, e os itens que vencem até 31/05/2027 são PB-01 a PB-14. Em 19/11/2026 o mantenedor decidiu que a primeira versão reúne PB-01 a PB-14 com as quatro dimensões completas, exceto o PB-04 (perfis de acesso e login), que entra quando houver conteúdo a moderar e o conflito B1 estiver decidido (RN-ENT-12).
- **Ordem de trabalho.** Em 13/11/2026 o mantenedor decidiu que a dimensão econômica é a primeira, na carga dos dados e nos painéis (RN-ENT-12). Dentro de PB-07 e PB-13, a parte econômica vem antes das partes social, ambiental e institucional; as datas de vencimento dos itens não mudaram. A ordem das outras três é social, ambiental e institucional (15/11/2026).
- **Entregas contratuais:** [1.5] e [1.6] em 31/03/2028; [4.2] em 30/09/2028.
