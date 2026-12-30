# Product Backlog do Observatório da CFEM

Retrato de 30/12/2026 do Product Backlog da plataforma, lido na ferramenta de gestão do projeto (ClickUp, projeto "CFEM 3 · Produto – Plataforma Observatório", lista "Product Backlog"). São 51 itens, 3 entregas contratuais e 48 itens (PB-01 a PB-48), com 91 subtarefas. Entre os itens, 15 estão EM PROGRESSO (PB-01 a PB-03, PB-05 a PB-15 e PB-41) e 36 PENDENTES. Entre as subtarefas, 41 estão CONCLUÍDAS, 6 EM PROGRESSO e 44 PENDENTES.

O retrato anterior era de 19/11/2026. Em 30/12/2026 entraram 56 subtarefas do que já está no repositório ou falta nele, e 12 itens passaram a EM PROGRESSO (PB-05 a PB-15 e PB-41); o PB-03 já tinha mudado antes. As subtarefas de PB-31 a PB-36, antes só contadas, agora aparecem com nome. Nomes, datas de vencimento e prioridades de PB-01 a PB-48 não mudaram.

Como ler este arquivo:

- **A lista viva fica na ferramenta de gestão.** Aqui está a cópia de uma data. Ao exportar de novo, troque as tabelas das seções 1 e 2, a seção 6 e a data acima, e revise a seção 3.
- **O backlog diz o que o produto deve entregar e quando.** Ele não é fonte de regra de negócio: uma regra só nasce ou muda por decisão do mantenedor, como descreve o [README das regras](../regras-de-negocio/README.md).
- **As seções 1, 2 e 6 vêm da ferramenta de gestão, sem alteração de conteúdo.** A seção 6 traz os critérios de aceite, o épico, as dependências, as notas das subtarefas e o link de cada tarefa. As seções 3 a 5 são leitura feita neste repositório em 12/11/2026 e revista em 19/11/2026 e, em parte, em 30/12/2026 (PB-01, PB-02, PB-05, PB-14, PB-41 e prazos): ligam cada item às regras e decisões que já existem e apontam o que falta ou conflita.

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
| PB-09 | Como pesquisador, quero o catálogo de metadados e o dicionário de dados para entender a origem de cada variável | EM PROGRESSO | 31/03/2027 | Alta | 2 (1 concluída) |
| PB-10 | Como cidadão, quero consultar e baixar a base de dados (CSV/API) para fazer minhas próprias análises | EM PROGRESSO | 31/05/2027 | Alta | 5 (4 concluídas) |
| PB-11 | Como cidadão, quero ver um painel da arrecadação da CFEM ao longo do tempo para acompanhar quanto cada município recebe | EM PROGRESSO | 31/03/2027 | Alta | 4 (2 concluídas) |
| PB-12 | Como conselheiro, quero ver onde os recursos da CFEM e do orçamento foram aplicados (por área) para avaliar as prioridades | EM PROGRESSO | 30/04/2027 | Alta | 4 (2 concluídas) |
| PB-13 | Como gestor, quero ver o quadro de indicadores por dimensão para avaliar o desenvolvimento municipal | EM PROGRESSO | 30/04/2027 | Alta | 3 (0 concluídas) |
| PB-14 | Como usuário, quero filtrar painéis por período, município e dimensão | EM PROGRESSO | 31/05/2027 | Alta | 3 (2 concluídas) |
| PB-15 | Como usuário, quero comparar indicadores entre municípios e ao longo do tempo | EM PROGRESSO | 30/06/2027 | Normal | 2 (1 concluída) |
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
| PB-31 | Escolher o modelo de IA, o provedor e a arquitetura de busca em documentos (RAG) | PENDENTE | 30/09/2027 | Alta | 5 (1 concluída) |
| PB-32 | Indexar os dados validados e os conteúdos do Observatório como base de conhecimento do assistente | PENDENTE | 30/11/2027 | Alta | 4 (0 concluídas) |
| PB-33 | Como cidadão, quero perguntar ao assistente sobre a CFEM e os indicadores e receber respostas com as fontes | PENDENTE | 31/12/2027 | Alta | 5 (0 concluídas) |
| PB-34 | Como gestor, quero que o assistente resuma informações e aponte padrões nos indicadores | PENDENTE | 31/01/2028 | Normal | 3 (0 concluídas) |
| PB-35 | Aplicar salvaguardas ao assistente: escopo restrito, transparência, proteção de dados e registro de uso | PENDENTE | 31/01/2028 | Alta | 4 (1 concluída) |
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

## 6. Detalhes dos itens

Descrições lidas no ClickUp em 30/12/2026. Status, prazo e prioridade ficam só nas seções 1 e 2. O mês-alvo e a origem seguem a numeração do plano do projeto.

Ficam de fora os responsáveis e, nas subtarefas de PB-31 a PB-36, as listas "Decisões em aberto" e "Sub-subtarefas recomendadas": para lê-las, abra o link da subtarefa.

### Entregas contratuais

#### 1.5 Implementar a plataforma e a base de dados padronizada e documentada para consulta pública

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb82y)

- Meta 1 · Item 1.5 · Entrega contratual (acompanhamento).
- Prazo no plano: Mês 1 a Mês 18.
- Indicador físico: 1 aplicação funcional.
- Escopo: apresentação de informações, recebimento de conteúdo externo/comentários, módulos de gestão, IA e geração de relatórios customizados; base de dados padronizada e documentada (metadados) para consulta pública.
- O trabalho está quebrado nas histórias PB-01 a PB-40 desta lista (épicos E0 a E8). Esta tarefa serve para acompanhar a entrega contratual.

#### 1.6 Testes de software (funcional, carga e aceitação), implantação e sustentabilidade

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb82z)

- Meta 1 · Item 1.6 · Entrega contratual (acompanhamento).
- Prazo no plano: Mês 1 a Mês 18.
- Indicador físico: 2 relatórios.
- O trabalho está quebrado nas histórias PB-41 a PB-48 (épico E9). As subtarefas são os 2 relatórios; a divisão entre eles é sugestão, o plano não especifica.

Subtarefas:

- [(1.6.1) Elaborar o relatório de testes (funcional, carga e aceitação)](https://app.clickup.com/t/1dfhfaqb848): Atividade sugerida · Mês 16 a 18. Entregável: 1 relatório. Base: PB-41, PB-42, PB-43.
- [(1.6.2) Elaborar o relatório de implantação e sustentabilidade](https://app.clickup.com/t/1dfhfaqb849): Atividade sugerida · Mês 18. Entregável: 1 relatório. Base: PB-46, PB-47, PB-48.

#### 4.2 Desenvolver o marketplace como um espaço na plataforma

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb830)

- Meta 4 · Item 4.2 · Entrega contratual (acompanhamento).
- Prazo no plano: Mês 12 a Mês 24.
- Indicador físico: 1 marketplace desenvolvido e disponibilizado.
- O trabalho está quebrado nas histórias PB-37 a PB-40 (épico E8).

### Épico E0 Fundação técnica

#### PB-01 Definir arquitetura e stack da plataforma (front-end, back-end, banco analítico, hospedagem)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb851)

- **Critérios de aceite:** documento de arquitetura aprovado pela coordenação; decisão registrada (ADR).
- **Tipo:** Spike. **Mês-alvo:** 1. **Origem no plano:** 1.5. **Depende de:** nenhum item.

Subtarefas:

- [Definir a arquitetura e a stack do front-end, incluindo a integração com a API.](https://app.clickup.com/t/1dfhfaqd0m1): Registrar as tecnologias escolhidas e como o front-end vai consumir a API e exibir os dados publicados.
- [Decidir hospedagem e implantação](https://app.clickup.com/t/1dfhfaqd0mv): Escolher onde a plataforma será hospedada e definir os ambientes, o processo de implantação e a gestão de segredos.
- [Consolidar as decisões e verificar pendências](https://app.clickup.com/t/1dfhfaqd0mx): Reunir as decisões aprovadas e listar o que ainda precisa ser definido ou aplicado para concluir a arquitetura.
- [Fazer frontend consumir a api](https://app.clickup.com/t/1dfhfaqggyt): Sem descrição.
- [Definir a stack do back-end (ADR-007, 008, 010 e 018)](https://app.clickup.com/t/1dfhfaqt1g4): Feito: Python 3.12 com uv, FastAPI e polars, em backend/. ADRs aceitos entre 11/11/2026 e 20/11/2026.
- [Definir o armazenamento dos dados publicados e dos dados de usuários (ADR-009 e 016)](https://app.clickup.com/t/1dfhfaqt1g5): Feito: arquivos para os dados do observatório e PostgreSQL para os dados de usuários. ADRs aceitos em 13/11/2026 e 19/11/2026.
- [Definir a execução e o agendamento das coletas (ADR-011)](https://app.clickup.com/t/1dfhfaqt1g6): Feito: ADR-011, aceito em 13/11/2026.
- [Aprovar o ADR-019 (arquitetura do front-end) com a coordenação](https://app.clickup.com/t/1dfhfaqt1g7): O ADR-019 continua como proposto em 30/12/2026. As pendências que bloqueavam a aprovação (F7 a F10) foram fechadas no PR #82.

#### PB-02 Configurar repositório, integração contínua e ambientes de desenvolvimento e homologação

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb852)

- **Critérios de aceite:** pipeline roda testes e publica em homologação a cada merge.
- **Tipo:** Técnica. **Mês-alvo:** 1–2. **Origem no plano:** 1.5 / 1.6. **Depende de:** PB-01.

Subtarefas:

- [Configurar e validar o workflow de CI](https://app.clickup.com/t/1dfhfaqd0nd): Criar o workflow para executar testes, lint e checagem de tipos em cada pull request, conforme o ADR-012, e confirmar que os resultados aparecem corretamente.
- [Aplicar a estrutura de código do ADR-013](https://app.clickup.com/t/1dfhfaqd0nn): Organizar o código conforme a arquitetura aprovada e configurar as regras que limitam as dependências entre os módulos.
- [Configurar os ambientes de desenvolvimento e homologação-Documentar e validar o fluxo de CI e dos ambientes](https://app.clickup.com/t/1dfhfaqd0nr): Definir e preparar os ambientes para desenvolver e validar mudanças antes de disponibilizá-las. Registrar como usar os ambientes e interpretar a CI; confirmar que o processo funciona de ponta a ponta.
- [Criar o job de CI do front-end](https://app.clickup.com/t/1dfhfaqggyu): Sem descrição.
- [Definir a organização do repositório, os testes e os padrões de código (ADR-012, 013 e 017)](https://app.clickup.com/t/1dfhfaqt1g8): Feito: ADRs aceitos em 17/11/2026 e 20/11/2026.
- [Montar o ambiente de desenvolvimento em Docker](https://app.clickup.com/t/1dfhfaqt1g9): Feito: docker-compose.yml com a API e o PostgreSQL (PR #41). Não é decisão de hospedagem.
- [Publicar em homologação a cada merge](https://app.clickup.com/t/1dfhfaqt1ga): Critério de aceite do PB-02. Não há workflow de publicação em homologação em 30/12/2026.

#### PB-03 Modelar o banco de dados analítico (CFEM, orçamento, indicadores, territórios)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb853)

- **Critérios de aceite:** modelo documentado; suporta série de 10 anos e os 2 municípios.
- **Tipo:** Técnica. **Mês-alvo:** 1–2. **Origem no plano:** 1.5. **Depende de:** PB-01.

Subtarefas:

- [Definir o esquema comum das observações e os territórios](https://app.clickup.com/t/1dfhfaqt1f5): Feito: modelo-de-dados.md e territorio.md (regras) e backend/src/observatorio/modelo/.
- [Definir o formato do pacote publicado (ADR-014)](https://app.clickup.com/t/1dfhfaqt1f6): Feito: ADR-014, aceito em 17/11/2026.

#### PB-04 Como administrador, quero perfis de acesso (público, gestor, administrador) para controlar quem publica e modera

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb854)

- **Critérios de aceite:** login funciona; cada perfil vê só o que lhe cabe; área pública não exige login.
- **Tipo:** História. **Mês-alvo:** 2–3. **Origem no plano:** 1.5 (módulos de gestão). **Depende de:** PB-02.

#### PB-05 Como cidadão, quero uma navegação simples e acessível para encontrar as informações do Observatório

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb855)

- **Critérios de aceite:** layout base, menu e identidade visual aprovados; funciona no celular.
- **Tipo:** História. **Mês-alvo:** 2–3. **Origem no plano:** 1.5. **Depende de:** PB-02.

Subtarefas:

- [Criar o portal com a página inicial e as 4 dimensões](https://app.clickup.com/t/1dfhfaqt1gb): Feito: PR #70.
- [Carregar páginas sob demanda e reduzir as imagens (F12 e F13)](https://app.clickup.com/t/1dfhfaqt1gc): Feito: PRs #96 e #107.
- [Trocar os textos técnicos por linguagem para o leitor (F24)](https://app.clickup.com/t/1dfhfaqt1gd): Feito: PR #106.
- [Confirmar os textos e o uso do logotipo da Vale no rodapé (F16)](https://app.clickup.com/t/1dfhfaqt1ge): Depende da coordenação. Ver docs/adr/pendencias-implementacao-adr-019.md.

### Épico E1 Dados e ingestão

#### PB-06 Carregar a série histórica de 10 anos de arrecadação e uso da CFEM dos dois municípios

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb856)

- **Critérios de aceite:** dados de 10 anos dos 2 municípios no banco; totais conferem com o relatório do item 1.1.
- **Tipo:** Técnica. **Mês-alvo:** 2–3. **Origem no plano:** 1.1 / 1.5. **Depende de:** PB-03.

Subtarefas:

- [Carregar a arrecadação da CFEM](https://app.clickup.com/t/1dfhfaqt1gf): Feito: coleta da ANM, conferida com as referências oficiais (PRs #47 e #49).
- [Carregar a CFEM recebida pelos municípios](https://app.clickup.com/t/1dfhfaqt1gg): Feito: distribuição da ANM (PR #112).
- [Carregar o uso da CFEM declarado pelos municípios desde 2019](https://app.clickup.com/t/1dfhfaqt1gh): Feito: receita e despesa com fonte CFEM, do SICONFI (PRs #63 e #76).
- [Carregar a CFEM declarada de 2013 a 2018](https://app.clickup.com/t/1dfhfaqt1gj): Feito na develop: receita declarada na DCA (PR #132).

#### PB-07 Carregar a base socioeconômica e socioambiental (dimensões social, econômica, ambiental e institucional)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb857)

- **Critérios de aceite:** base do item 1.2 carregada e vinculada a município e período.
- **Tipo:** Técnica. **Mês-alvo:** 4–5. **Origem no plano:** 1.2 / 1.5. **Depende de:** PB-03.

Subtarefas:

- [Carregar o PIB dos municípios, do Pará e do Brasil](https://app.clickup.com/t/1dfhfaqt1gk): Feito: PRs #61, #104, #105, #121 e #138.
- [Carregar a população e os valores por habitante](https://app.clickup.com/t/1dfhfaqt1gm): Feito: PR #123.
- [Carregar as finanças municipais (SICONFI)](https://app.clickup.com/t/1dfhfaqt1gn): Feito: despesa por função, receitas, investimento e impostos (PRs #53, #77, #78, #122 e #130).
- [Carregar os preços de ferro e cobre e o IPCA](https://app.clickup.com/t/1dfhfaqt1gp): Feito na develop: PRs #67 e #142.
- [Carregar os dados da dimensão social](https://app.clickup.com/t/1dfhfaqt1gq): Próxima dimensão na ordem decidida (RN-ENT-12). A população já está carregada.
- [Carregar os dados da dimensão ambiental](https://app.clickup.com/t/1dfhfaqt1gr): Depois da social (RN-ENT-12).
- [Carregar os dados da dimensão institucional](https://app.clickup.com/t/1dfhfaqt1gt): Depois da ambiental (RN-ENT-12).
- [Criar a conta de serviço do Google Cloud (Base dos Dados e Earth Engine)](https://app.clickup.com/t/1dfhfaqt1gu): Necessária para parte das fontes sociais e ambientais (RN-FON-09).

#### PB-08 Automatizar a atualização periódica das fontes (ANM, TCM-PA, orçamentos municipais)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb858)

- **Critérios de aceite:** rotina agendada atualiza os dados e registra a data da última carga.
- **Tipo:** Técnica. **Mês-alvo:** 6–8. **Origem no plano:** 1.5 / 1.6 (sustentabilidade). **Depende de:** PB-06.

Subtarefas:

- [Arquivar as versões dos dados da ANM automaticamente](https://app.clickup.com/t/1dfhfaqt1gv): Feito: PRs #15 e #72.
- [Automatizar a coleta por fonte e a montagem do pacote](https://app.clickup.com/t/1dfhfaqt1gw): Feito: um workflow por fonte e um que monta o pacote (PR #54 e seguintes).
- [Corrigir a falha de tag repetida na montagem do pacote (#146)](https://app.clickup.com/t/1dfhfaqt1gx): PR #152 aberto em 30/12/2026.
- [Automatizar a captura das referências da ANM fora do GitHub (#73)](https://app.clickup.com/t/1dfhfaqt1gy): O site da ANM Extra não aceita conexão dos servidores do GitHub. Até haver um runner próprio, a captura é manual.
- [Levar a develop à main e rodar as coletas novas](https://app.clickup.com/t/1dfhfaqt1gz): Os PRs #128 a #150 estão só na develop em 30/12/2026. Os agendamentos só valem a partir da main.

#### PB-09 Como pesquisador, quero o catálogo de metadados e o dicionário de dados para entender a origem de cada variável

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb859)

- **Critérios de aceite:** cada variável tem fonte, período, unidade e método; página pública.
- **Tipo:** História. **Mês-alvo:** 4–6. **Origem no plano:** 1.5 (base documentada). **Depende de:** PB-07.

Subtarefas:

- [Criar o manifesto de indicadores com fonte, unidade e método](https://app.clickup.com/t/1dfhfaqt1h0): Feito: data/indicadores.json, copiado para o pacote publicado.
- [Criar a página pública do catálogo e do dicionário de dados](https://app.clickup.com/t/1dfhfaqt1h1): Critério de aceite do PB-09. O portal não tem essa página em 30/12/2026.

#### PB-10 Como cidadão, quero consultar e baixar a base de dados (CSV/API) para fazer minhas próprias análises

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85a)

- **Critérios de aceite:** download em CSV e endpoint público documentados.
- **Tipo:** História. **Mês-alvo:** 6–8. **Origem no plano:** 1.5 (consulta pública). **Depende de:** PB-09.

Subtarefas:

- [Criar a consulta e o download em CSV por dimensão](https://app.clickup.com/t/1dfhfaqt1h2): Feito: PRs #23 e #89.
- [Entregar somas, rankings e variações prontos na API](https://app.clickup.com/t/1dfhfaqt1h3): Feito: agregações e resumos (PRs #115 e #126).
- [Documentar o contrato da API e testar todas as rotas](https://app.clickup.com/t/1dfhfaqt1h4): Feito: docs/api/openapi-producao.yaml e PR #119.
- [Melhorar o desempenho da API](https://app.clickup.com/t/1dfhfaqt1h5): Feito: PR #99.
- [Publicar a API em endereço público](https://app.clickup.com/t/1dfhfaqt1h6): Depende da decisão de hospedagem (PB-01), ainda não tomada.

### Épico E2 Painéis e visualizações

#### PB-11 Como cidadão, quero ver um painel da arrecadação da CFEM ao longo do tempo para acompanhar quanto cada município recebe

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85b)

- **Critérios de aceite:** gráfico da série de 10 anos por município; valores conferem com a base.
- **Tipo:** História. **Mês-alvo:** 4–6. **Origem no plano:** Obj. 1 / 1.5. **Depende de:** PB-06.

Subtarefas:

- [Mostrar o gráfico da arrecadação com dados da API](https://app.clickup.com/t/1dfhfaqt1h7): Feito: PRs #88 e #91.
- [Entregar na API médias, ranking, substâncias, titulares e autuações da CFEM](https://app.clickup.com/t/1dfhfaqt1h8): Feito na develop: PRs #114 a #118, #128 e #131.
- [Criar as páginas de arrecadação e de distribuição da CFEM (F28)](https://app.clickup.com/t/1dfhfaqt1h9): A API já entrega quase tudo. Ver docs/guias/consumo-da-api-pelo-frontend.md.
- [Criar o botão de valor nominal e real nos gráficos (F31)](https://app.clickup.com/t/1dfhfaqt1ha): O valor real já está na API, na develop (PR #142). O item F31 vem do PR #151, aberto em 30/12/2026.

#### PB-12 Como conselheiro, quero ver onde os recursos da CFEM e do orçamento foram aplicados (por área) para avaliar as prioridades

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85c)

- **Critérios de aceite:** painel por função/área (educação, saúde, saneamento…) e por ano.
- **Tipo:** História. **Mês-alvo:** 5–7. **Origem no plano:** Obj. 1 / 1.5. **Depende de:** PB-06.

Subtarefas:

- [Entregar a despesa por função na API](https://app.clickup.com/t/1dfhfaqt1hb): Feito: empenhada, liquidada e paga (PRs #53 e #122).
- [Ligar o explorador da despesa à API](https://app.clickup.com/t/1dfhfaqt1hc): Feito: PR #95.
- [Mostrar no explorador as funções e subfunções dos dados publicados (F26)](https://app.clickup.com/t/1dfhfaqt1hd): Ver docs/adr/pendencias-implementacao-adr-019.md.
- [Criar um explorador da despesa para cada dimensão (F27)](https://app.clickup.com/t/1dfhfaqt1he): Depende do F26.

#### PB-13 Como gestor, quero ver o quadro de indicadores por dimensão para avaliar o desenvolvimento municipal

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85d)

- **Critérios de aceite:** todos os indicadores do relatório 1.3 visíveis, com ficha (definição e fonte).
- **Tipo:** História. **Mês-alvo:** 5–7. **Origem no plano:** 1.3 / Obj. 3. **Depende de:** PB-07.

Subtarefas:

- [Ligar os gráficos das 4 dimensões à API (F22)](https://app.clickup.com/t/1dfhfaqt1hf): 25 gráficos ligados, segundo o PR #136. Os demais seguem com números do protótipo.
- [Tirar as contas do front-end (F29)](https://app.clickup.com/t/1dfhfaqt1hg): PRs #134 e #150 integrados. O assistente (motor.ts) ainda calcula variações e percentuais.
- [Criar o selo "Referência, não conferido" (F30)](https://app.clickup.com/t/1dfhfaqt1hh): O item vem do PR #151, aberto em 30/12/2026.

#### PB-14 Como usuário, quero filtrar painéis por período, município e dimensão

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85e)

- **Critérios de aceite:** filtros aplicam em todos os gráficos da página; a URL guarda o filtro.
- **Tipo:** História. **Mês-alvo:** 6–8. **Origem no plano:** Obj. 1. **Depende de:** PB-11.

Subtarefas:

- [Criar os filtros da API](https://app.clickup.com/t/1dfhfaqt1hj): Feito: filtro por indicador (PR #89) e por período e município.
- [Criar o filtro de período no portal](https://app.clickup.com/t/1dfhfaqt1hk): Feito: barra de filtros das páginas de dimensão.
- [Guardar os filtros na URL](https://app.clickup.com/t/1dfhfaqt1hm): Critério de aceite do PB-14.

#### PB-15 Como usuário, quero comparar indicadores entre municípios e ao longo do tempo

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85f)

- **Critérios de aceite:** comparativo lado a lado e evolução temporal de até 4 indicadores.
- **Tipo:** História. **Mês-alvo:** 7–9. **Origem no plano:** Obj. 6. **Depende de:** PB-13.

Subtarefas:

- [Entregar na API as médias e os grupos de comparação](https://app.clickup.com/t/1dfhfaqt1hn): Feito na develop: RI, Pará, Brasil e mineradores (PRs #116, #117, #133, #137, #140 e #141).
- [Criar a tela de comparação lado a lado de até 4 indicadores](https://app.clickup.com/t/1dfhfaqt1hp): Critério de aceite do PB-15.

#### PB-16 Publicar as visualizações das análises estatísticas e correlações (CFEM × indicadores)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85g)

- **Critérios de aceite:** gráficos do relatório 1.4 publicados com nota metodológica.
- **Tipo:** História. **Mês-alvo:** 8–9. **Origem no plano:** 1.4 / Obj. 2. **Depende de:** PB-13.

#### PB-27 Incorporar à plataforma os ajustes do quadro de indicadores validados nas oficinas

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85x)

- **Critérios de aceite:** indicadores incluídos/alterados conforme o relatório das oficinas (item 2.2).
- **Tipo:** História. **Mês-alvo:** 14–18. **Origem no plano:** 2.2 / Obj. 4. **Depende de:** PB-13.

### Épico E3 Conteúdo e gestão

#### PB-17 Como cidadão, quero ler artigos curtos sobre as análises dos indicadores

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85h)

- **Critérios de aceite:** artigos do item 2.1 publicados, compartilháveis e em versão para download.
- **Tipo:** História. **Mês-alvo:** 10–12. **Origem no plano:** 2.1. **Depende de:** PB-19.

#### PB-18 Como participante dos cursos, quero acessar cartilha, apresentação e guia de uso na plataforma

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85j)

- **Critérios de aceite:** materiais do item 3.2 disponíveis em página própria.
- **Tipo:** História. **Mês-alvo:** 8–12. **Origem no plano:** 3.2 / Obj. 9. **Depende de:** PB-19.

#### PB-19 Como equipe do projeto, quero um módulo de gestão de conteúdo para publicar textos e materiais sem depender dos desenvolvedores

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85k)

- **Critérios de aceite:** criar, editar, revisar e publicar conteúdo pelo painel administrativo.
- **Tipo:** História. **Mês-alvo:** 7–9. **Origem no plano:** 1.5 (módulos de gestão). **Depende de:** PB-04.

#### PB-20 Como cidadão, quero páginas que expliquem o que é a CFEM e o projeto

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85m)

- **Critérios de aceite:** páginas “Sobre a CFEM”, “Sobre o projeto” e “Metodologia” publicadas.
- **Tipo:** História. **Mês-alvo:** 7–9. **Origem no plano:** Obj. 9. **Depende de:** PB-19.

### Épico E4 Indicadores territoriais

#### PB-21 Como gestor, quero ver os indicadores num mapa por bairro/jurisdição para identificar desigualdades no território

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85n)

- **Critérios de aceite:** mapa interativo dos 2 municípios com indicador selecionável e legenda.
- **Tipo:** História. **Mês-alvo:** 9–11. **Origem no plano:** Obj. 3 e 6. **Depende de:** PB-22.

#### PB-22 Carregar os limites territoriais (bairros, distritos) dos dois municípios

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85p)

- **Critérios de aceite:** camadas geográficas carregadas e associadas aos indicadores.
- **Tipo:** Técnica. **Mês-alvo:** 8–9. **Origem no plano:** Obj. 3. **Depende de:** PB-07.

#### PB-23 Como usuário, quero clicar num bairro e ver sua ficha de indicadores

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85q)

- **Critérios de aceite:** a ficha mostra os indicadores do bairro e a comparação com a média municipal.
- **Tipo:** História. **Mês-alvo:** 10–12. **Origem no plano:** Obj. 6. **Depende de:** PB-21.

### Épico E5 Participação social

#### PB-24 Como cidadão, quero enviar informações e relatos ao Observatório (canal de escuta)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85r)

- **Critérios de aceite:** formulário com confirmação de recebimento; dados pessoais tratados conforme a LGPD.
- **Tipo:** História. **Mês-alvo:** 10–12. **Origem no plano:** Obj. 5 / 1.5 (conteúdo externo). **Depende de:** PB-04.

#### PB-25 Como cidadão, quero comentar indicadores e publicações, com moderação pela equipe

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85v)

- **Critérios de aceite:** comentários ficam pendentes até aprovação; moderador aprova ou rejeita.
- **Tipo:** História. **Mês-alvo:** 11–13. **Origem no plano:** 1.5 (comentários) / Obj. 5. **Depende de:** PB-19.

#### PB-26 Como equipe, quero abrir consultas públicas e mostrar os resultados

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85w)

- **Critérios de aceite:** criar consulta com prazo; resultados agregados publicados ao fim.
- **Tipo:** História. **Mês-alvo:** 12–14. **Origem no plano:** Obj. 5. **Depende de:** PB-24.

#### PB-28 Como cidadão, quero acompanhar o andamento das demandas que enviei

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85y)

- **Critérios de aceite:** cada demanda tem status público (recebida, em análise, respondida).
- **Tipo:** História. **Mês-alvo:** 13–15. **Origem no plano:** Obj. 5. **Depende de:** PB-24.

### Épico E6 Relatórios personalizados

#### PB-29 Como usuário, quero escolher indicadores e gerar um relatório em PDF

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb85z)

- **Critérios de aceite:** seleção de indicadores, período e município gera PDF com gráficos e fontes.
- **Tipo:** História. **Mês-alvo:** 12–14. **Origem no plano:** 1.5 / Obj. 7. **Depende de:** PB-13.

#### PB-30 Como conselheiro, gestor ou educador, quero modelos de relatório adequados ao meu público

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb860)

- **Critérios de aceite:** pelo menos 3 modelos (cidadão, gestor/conselho, educador).
- **Tipo:** História. **Mês-alvo:** 14–16. **Origem no plano:** Obj. 7. **Depende de:** PB-29.

### Épico E7 Assistente de IA

#### PB-31 Escolher o modelo de IA, o provedor e a arquitetura de busca em documentos (RAG)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb861)

- **Critérios de aceite:** decisão registrada com custo estimado de tokens dentro da rubrica de licença.
- **Tipo:** Spike. **Mês-alvo:** 11–12. **Origem no plano:** 1.5 (IA) / Obj. 8. **Depende de:** PB-09.

Subtarefas:

- [PB-31.1 Levantar requisitos, restrições e orçamento do assistente](https://app.clickup.com/t/1dfhfaqcxgb): *Objetivo:* Reunir tudo o que limita as escolhas do assistente antes de comparar soluções: perfis de usuário (cidadão e gestor), volume esperado de perguntas, latência aceitável, exigências sobre o provedor de IA, valor e cobertura da rubrica de licença e regras de contratação. *Entregável:* Documento de requisitos e restrições do assistente. *Critérios de aceite:* Requisitos aprovados pela coordenação; valor da rubrica e prazo de contratação registrados.
- [PB-31.2 Mapear alternativas de arquitetura e consolidar os testes iniciais](https://app.clickup.com/t/1dfhfaqcxgc): *Objetivo:* Registrar o que já foi testado com SLMs como baseline e mapear as alternativas de arquitetura para assistentes conversacionais sobre dados (consulta a indicadores e busca em documentos), sem decidir ainda qual será usada. *Entregável:* Relatório de alternativas de arquitetura e de baseline. *Critérios de aceite:* Relatório revisado pelo coordenador, com as alternativas selecionadas para protótipo e o motivo de cada exclusão.
- [PB-31.3 Prototipar e avaliar alternativas para perguntas sobre indicadores](https://app.clickup.com/t/1dfhfaqcxgd): *Objetivo:* Construir protótipos das alternativas selecionadas para responder perguntas sobre indicadores e compará-las no conjunto de perguntas de referência. *Entregável:* Relatório comparativo com as métricas de cada alternativa e código dos protótipos no repositório. *Critérios de aceite:* Todas as alternativas selecionadas avaliadas no mesmo conjunto de perguntas, com resultados reprodutíveis e recomendação registrada.
- [PB-31.4 Prototipar e avaliar alternativas para busca em documentos](https://app.clickup.com/t/1dfhfaqcxgf): *Objetivo:* Construir protótipos de busca e recuperação sobre os conteúdos do Observatório e compará-los no conjunto de perguntas de referência. *Entregável:* Relatório comparativo de recuperação e geração com fontes, com código dos protótipos no repositório. *Critérios de aceite:* Alternativas avaliadas com métricas de recuperação e de citação correta, com recomendação registrada.
- [PB-31.5 Consolidar a escolha de modelo, provedor e arquitetura com estimativa de custo de tokens](https://app.clickup.com/t/1dfhfaqcxgg): *Objetivo:* Comparar modelos de API sobre as arquiteturas recomendadas, estimar o custo de tokens por cenário de uso, encaminhar a contratação e registrar a decisão final. *Entregável:* Registro de decisão (modelo, provedor, arquitetura) com estimativa de custo de tokens e pedido de contratação encaminhado. *Critérios de aceite:* Decisão registrada com custo estimado de tokens dentro da rubrica de licença. Marco interno: decisão preliminar e pedido de contratação até o fim de julho.

#### PB-32 Indexar os dados validados e os conteúdos do Observatório como base de conhecimento do assistente

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb863)

- **Critérios de aceite:** só dados e conteúdos validados entram no índice; reindexação ao publicar.
- **Tipo:** Técnica. **Mês-alvo:** 12–14. **Origem no plano:** Obj. 8. **Depende de:** PB-31.

Subtarefas:

- [PB-32.1 Definir com a equipe de dados o escopo da base de conhecimento e o critério de validado](https://app.clickup.com/t/1dfhfaqcxkv): *Objetivo:* Acordar quais dados e conteúdos do Observatório o assistente usa, como cada um é marcado como validado e quais metadados de fonte acompanham cada item. *Entregável:* Inventário de conteúdos e acordo de dados com a equipe de dados. *Critérios de aceite:* Inventário e acordo aprovados pela coordenação e pela equipe de dados; todo item com fonte citável no Observatório.
- [PB-32.2 Construir a base de conhecimento com documentos e indicadores validados](https://app.clickup.com/t/1dfhfaqcxkw): *Objetivo:* Implementar a base que o assistente consulta, cobrindo documentos e indicadores validados. *Entregável:* Base de conhecimento em homologação, reconstruível por script e documentada. *Critérios de aceite:* Todos os conteúdos e indicadores validados do inventário consultáveis pelo assistente, com fonte associada.
  - [PB-32.2.1 Buscar como dados dinâmicos são atualizados em bases de dados vetoriais](https://app.clickup.com/t/1dfhfaqp7mt): Sem descrição.
- [PB-32.3 Garantir que só conteúdo validado entre na base e que ela se atualize ao publicar](https://app.clickup.com/t/1dfhfaqcxkx): *Objetivo:* Garantir no código que conteúdo não validado nunca entra na base e que publicações no Observatório atualizem a base sem intervenção manual. *Entregável:* Filtro de validação e atualização automática testados em homologação, com guia de operação. *Critérios de aceite:* Só dados e conteúdos validados entram no índice; reindexação ao publicar.

#### PB-33 Como cidadão, quero perguntar ao assistente sobre a CFEM e os indicadores e receber respostas com as fontes

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb864)

- **Critérios de aceite:** toda resposta cita a fonte no Observatório; sem fonte, o assistente diz que não sabe.
- **Tipo:** História. **Mês-alvo:** 13–15. **Origem no plano:** Obj. 8. **Depende de:** PB-32.

Subtarefas:

- [PB-33.1 Definir com o front o formato das respostas e da conversa](https://app.clickup.com/t/1dfhfaqcxra): *Objetivo:* Definir com a equipe de front a primeira versão do formato das respostas do assistente, para que a interface possa ser desenhada em paralelo. *Entregável:* Versão 1 do formato de resposta com exemplos, compartilhada com o front. *Critérios de aceite:* Formato aprovado pelo coordenador e recebido pelo front; prevê citação de fonte e o caso não sei.
- [PB-33.2 Construir o fluxo de respostas sobre indicadores](https://app.clickup.com/t/1dfhfaqcxrb): *Objetivo:* Levar para produção a abordagem escolhida para responder perguntas sobre CFEM e indicadores. *Entregável:* Fluxo de respostas sobre indicadores em homologação, avaliado no conjunto de perguntas. *Critérios de aceite:* Desempenho no conjunto de perguntas igual ou melhor que o do protótipo, com resultado registrado.
- [PB-33.3 Construir o fluxo de respostas sobre documentos](https://app.clickup.com/t/1dfhfaqcxrc): *Objetivo:* Levar para produção a abordagem escolhida para responder perguntas a partir dos conteúdos do Observatório. *Entregável:* Fluxo de respostas sobre documentos em homologação, avaliado no conjunto de perguntas. *Critérios de aceite:* Desempenho no conjunto de perguntas igual ou melhor que o do protótipo, com resultado registrado.
- [PB-33.4 Garantir citação de fontes e a resposta não sei](https://app.clickup.com/t/1dfhfaqcxrd): *Objetivo:* Garantir que toda resposta cite a fonte no Observatório e que, sem fonte, o assistente diga que não sabe. *Entregável:* Mecanismo de citação e de não sei nos dois fluxos, com testes. *Critérios de aceite:* Toda resposta do conjunto de perguntas cita fonte; perguntas sem fonte recebem não sei.
- [PB-33.5 Integrar à interface e validar com perguntas de cidadãos](https://app.clickup.com/t/1dfhfaqcxre): *Objetivo:* Integrar o assistente à interface com a equipe de front e validar com perguntas escritas como um cidadão perguntaria. *Entregável:* Assistente funcionando na interface em homologação e relatório de validação. *Critérios de aceite:* Toda resposta cita a fonte no Observatório; sem fonte, o assistente diz que não sabe.

#### PB-34 Como gestor, quero que o assistente resuma informações e aponte padrões nos indicadores

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb865)

- **Critérios de aceite:** resumo de um indicador ou município com os números usados visíveis.
- **Tipo:** História. **Mês-alvo:** 14–16. **Origem no plano:** Obj. 8. **Depende de:** PB-33.

Subtarefas:

- [PB-34.1 Levantar com especialistas e gestores os resumos e padrões úteis](https://app.clickup.com/t/1dfhfaqcxt7): *Objetivo:* Entender que resumos e padrões nos indicadores são úteis para gestores, aproveitando a validação participativa dos indicadores. *Entregável:* Lista priorizada de tipos de resumo e padrão, com exemplos de perguntas. *Critérios de aceite:* Lista aprovada pela coordenação.
- [PB-34.2 Construir resumos e detecção de padrões com os números visíveis](https://app.clickup.com/t/1dfhfaqcxt8): *Objetivo:* Implementar resumos de indicadores e municípios e a identificação de padrões, mostrando os números usados. *Entregável:* Funcionalidade de resumo e padrões em homologação. *Critérios de aceite:* Resumo de um indicador ou município com os números usados visíveis.
- [PB-34.3 Integrar o perfil gestor e validar com especialistas](https://app.clickup.com/t/1dfhfaqcxt9): *Objetivo:* Liberar resumos e padrões ao perfil gestor e validar o resultado com especialistas. *Entregável:* Perfil gestor integrado e registro da validação. *Critérios de aceite:* Resumo de um indicador ou município com os números usados visíveis.

#### PB-35 Aplicar salvaguardas ao assistente: escopo restrito, transparência, proteção de dados e registro de uso

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb866)

- **Critérios de aceite:** recusa perguntas fora do escopo; aviso de que é IA; sem dados pessoais nos logs.
- **Tipo:** Técnica. **Mês-alvo:** 13–16. **Origem no plano:** Obj. 8. **Depende de:** PB-33.

Subtarefas:

- [PB-35.1 Levantar exigências de LGPD, transparência e aprovações](https://app.clickup.com/t/1dfhfaqcxtv): *Objetivo:* Descobrir cedo que revisões e aprovações o assistente exige (UFPA, Fadesp, Vale), incluindo o envio de perguntas a um provedor externo de IA, e quanto tempo levam. *Entregável:* Nota com exigências, responsáveis e prazos. *Critérios de aceite:* Exigências e prazos registrados e repassados ao cronograma.
- [PB-35.2 Definir a política de uso do assistente: escopo, recusas, aviso de IA e registro](https://app.clickup.com/t/1dfhfaqcxtw): *Objetivo:* Definir o que o assistente responde e recusa, o texto do aviso de IA e o que é registrado sobre o uso. *Entregável:* Documento de política de uso. *Critérios de aceite:* Política aprovada pela coordenação.
- [PB-35.3 Implementar as salvaguardas e o registro de uso](https://app.clickup.com/t/1dfhfaqcxtx): *Objetivo:* Implementar a política de uso: recusa fora do escopo, aviso de IA, remoção de dados pessoais antes do envio ao provedor e dos logs, e registro de uso com consumo de tokens. *Entregável:* Salvaguardas e registro de uso ativos em homologação. *Critérios de aceite:* Recusa perguntas fora do escopo; aviso de que é IA; sem dados pessoais nos logs.
- [PB-35.4 Testar as salvaguardas com casos adversariais](https://app.clickup.com/t/1dfhfaqcxty): *Objetivo:* Testar as salvaguardas com perguntas fora do escopo, tentativas de manipular o assistente e dados pessoais fictícios. *Entregável:* Relatório de testes adversariais. *Critérios de aceite:* Recusa perguntas fora do escopo; aviso de que é IA; sem dados pessoais nos logs (critério de aceite da PB-35).

#### PB-36 Avaliar a qualidade das respostas do assistente com um conjunto de perguntas de teste

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb867)

- **Critérios de aceite:** conjunto de perguntas de referência e taxa de acerto registrada a cada versão.
- **Tipo:** Técnica. **Mês-alvo:** 15–17. **Origem no plano:** Obj. 8 / 1.6. **Depende de:** PB-33.

Subtarefas:

- [PB-36.1 Montar o conjunto inicial de perguntas e o protocolo de avaliação](https://app.clickup.com/t/1dfhfaqcxu1): *Objetivo:* Definir como o assistente será avaliado antes de construí-lo: conjunto inicial de perguntas com respostas esperadas e fontes, e as métricas. *Entregável:* Conjunto de perguntas v0 e protocolo de avaliação. *Critérios de aceite:* Conjunto e protocolo revisados pelo coordenador e versionados no repositório.
- [PB-36.2 Automatizar a avaliação e o registro de resultados por versão](https://app.clickup.com/t/1dfhfaqcxu2): *Objetivo:* Automatizar a execução do conjunto de perguntas contra qualquer versão ou protótipo do assistente e guardar os resultados. *Entregável:* Avaliação executável por script, com histórico de resultados. *Critérios de aceite:* Avaliação roda de ponta a ponta e registra o resultado de cada versão.
- [PB-36.3 Ampliar e validar o conjunto de perguntas com especialistas](https://app.clickup.com/t/1dfhfaqcxu3): *Objetivo:* Ampliar o conjunto para cobrir todas as áreas de indicadores, perguntas de gestor e casos fora do escopo, e validar as respostas esperadas com especialistas. *Entregável:* Conjunto de perguntas v1 validado. *Critérios de aceite:* Todas as áreas de indicadores representadas e respostas esperadas revisadas por especialistas.
- [PB-36.4 Avaliar a versão final e registrar a taxa de acerto](https://app.clickup.com/t/1dfhfaqcxu4): *Objetivo:* Avaliar a versão final do assistente no conjunto v1, corrigir as falhas prioritárias e registrar a taxa de acerto. *Entregável:* Relatório final de qualidade. *Critérios de aceite:* Conjunto de perguntas de referência e taxa de acerto registrada a cada versão.

### Épico E8 Marketplace

#### PB-37 Como responsável por uma iniciativa local, quero cadastrar meu projeto no marketplace

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb868)

- **Critérios de aceite:** formulário de cadastro com município, área, descrição e contato.
- **Tipo:** História. **Mês-alvo:** 13–16. **Origem no plano:** 4.2 / Obj. 10. **Depende de:** PB-04.

#### PB-38 Como visitante, quero buscar iniciativas por município e área

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb869)

- **Critérios de aceite:** vitrine com busca e filtros; só cadastros aprovados aparecem.
- **Tipo:** História. **Mês-alvo:** 15–18. **Origem no plano:** 4.2. **Depende de:** PB-39.

#### PB-39 Como moderador, quero aprovar ou recusar cadastros do marketplace

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86a)

- **Critérios de aceite:** fila de moderação com aprovar/recusar e motivo.
- **Tipo:** História. **Mês-alvo:** 14–17. **Origem no plano:** 4.2. **Depende de:** PB-37.

#### PB-40 Como visitante, quero ver a página de uma iniciativa e como entrar em contato

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86b)

- **Critérios de aceite:** página de detalhe com fotos, descrição e contato.
- **Tipo:** História. **Mês-alvo:** 16–20. **Origem no plano:** 4.2 / 4.1. **Depende de:** PB-38.

### Épico E9 Qualidade e implantação

#### PB-41 Criar testes funcionais automatizados das funcionalidades principais

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86c)

- **Critérios de aceite:** testes rodam no pipeline; cobertura dos fluxos principais.
- **Tipo:** Técnica. **Mês-alvo:** 3–18 (contínuo). **Origem no plano:** 1.6 (teste funcional). **Depende de:** PB-02.

Subtarefas:

- [Rodar os testes do back-end no CI](https://app.clickup.com/t/1dfhfaqt1hq): Feito: ci-backend.yml.
- [Rodar os testes do front-end no CI](https://app.clickup.com/t/1dfhfaqt1hr): Feito: npm test no ci-frontend.yml.
- [Testar os fluxos principais do portal](https://app.clickup.com/t/1dfhfaqt1ht): Critério de aceite do PB-41: cobertura dos fluxos principais.

#### PB-42 Executar testes de carga

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86d)

- **Critérios de aceite:** meta de usuários simultâneos definida e atingida; resultados no relatório 1.6.1.
- **Tipo:** Técnica. **Mês-alvo:** 15–17. **Origem no plano:** 1.6 (carga). **Depende de:** PB-46.

#### PB-43 Conduzir testes de aceitação com a Vale e representantes dos usuários

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86e)

- **Critérios de aceite:** roteiro de aceitação executado e aceite registrado.
- **Tipo:** Técnica. **Mês-alvo:** 16–18. **Origem no plano:** 1.6 (aceitação). **Depende de:** PB-42.

#### PB-44 Garantir acessibilidade e uso em celular

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86f)

- **Critérios de aceite:** páginas principais atendem WCAG 2.1 AA e funcionam em telas pequenas.
- **Tipo:** Técnica. **Mês-alvo:** 10–18. **Origem no plano:** Obj. 9 (diversidade regional). **Depende de:** PB-05.

#### PB-45 Revisar segurança e adequação à LGPD (política de privacidade, termos de uso)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86g)

- **Critérios de aceite:** política publicada; varredura de vulnerabilidades sem pendências críticas.
- **Tipo:** Técnica. **Mês-alvo:** 12–16. **Origem no plano:** Obj. 8 / 1.6. **Depende de:** PB-24.

#### PB-46 Implantar em produção (servidor, domínio, certificado)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86h)

- **Critérios de aceite:** plataforma acessível no domínio oficial com HTTPS.
- **Tipo:** Técnica. **Mês-alvo:** 8–10. **Origem no plano:** 1.6 (implantação). **Depende de:** PB-02 e da tarefa G9 (hospedagem/domínio).

#### PB-47 Configurar monitoramento, backup e documentação técnica

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86j)

- **Critérios de aceite:** alertas ativos, backup testado com restauração e manual de operação.
- **Tipo:** Técnica. **Mês-alvo:** 10–18. **Origem no plano:** 1.6 / Obj. 11. **Depende de:** PB-46.

#### PB-48 Preparar a sustentabilidade e replicabilidade (código documentado, guia para outros municípios, transferência)

[Abrir no ClickUp](https://app.clickup.com/t/1dfhfaqb86k)

- **Critérios de aceite:** guia de replicação e plano de manutenção entregues; base do relatório 1.6.2.
- **Tipo:** Técnica. **Mês-alvo:** 16–18. **Origem no plano:** 1.6 / Obj. 11. **Depende de:** PB-47.
