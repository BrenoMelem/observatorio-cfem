# ADR-019 — Arquitetura do front-end e integração com a API

**Status:** proposto em 04/12/2026 (aguardando aprovação da coordenação)
**Data:** 04/12/2026
**Área:** Front-end
**Depende de:** ADR-007, ADR-010, ADR-013, ADR-015, ADR-017

## Contexto

É a decisão 14 do [mapa](README.md) e atende à subtarefa de front-end do item **PB-01** do [Product Backlog](../produto/backlog.md). As decisões do backend, armazenamento, API e organização de `backend/` já foram registradas (ADR-007 a ADR-018), mas faltava definir a arquitetura do front-end neste repositório e o modo como ele consome a API de produção.

Restrições que pesam:

- O produto mora neste repositório (`observatorio-cfem`), sem depender de alterações diretas no repositório `obcefem` do professor (ADR-007).
- O visual, a navegação e o comportamento das 5 páginas (Início e as 4 dimensões: Social, Econômica, Ambiental e Institucional) devem permanecer fiéis ao protótipo validado em `obcefem` (gráficos Plotly, filtros de período e município, Explorador de Despesas, exportações em CSV/PNG/PDF e painel do Assistente).
- A entrega de dados ao navegador ocorre apenas pela API própria do projeto, lendo a camada publicada (RN-ENT-01, RN-ENT-02, ADR-010). As rotas da Fase 1 em `docs/api/openapi-producao.yaml` são `/api/v1/dimensoes/{dimensao}`, `/api/v1/indicadores/status` e `/saude`.
- A equipe tem uma pessoa dedicada ao front-end (restrição do mantenedor de 19/11/2026). A hospedagem provisória está definida no ADR-015 (Docker local). A AWS é o destino provável da produção, sem serviço escolhido: o serviço será decidido num ADR novo quando houver acesso à conta, e, se não houver acesso até 31/03/2027, o mantenedor volta a decidir a hospedagem de produção, considerando também a máquina da universidade.
- Os indicadores reais serão publicados de forma gradual no backend conforme cada fonte for homologada (RN-VPU-07), portanto o front-end precisa suportar a convivência entre indicadores reais e dados de protótipo sem quebrar a interface.

## Alternativas consideradas

1. **SPA em React + TypeScript + Vite em `frontend/`, com `plotly.js-dist-min` e `jspdf`.**
   - *Vantagem:* componentização limpa, tipagem estrita (`tsc --noEmit`), build estático simples de hospedar no ambiente provisório em Docker ou na hospedagem de produção que vier a ser decidida (ADR-015), reaproveitamento direto do motor Plotly e das exportações do protótipo com fidelidade visual integral.
   - *Custo:* exige etapa de build Node.js/Vite.
2. **Manter páginas HTML/CSS/JS estáticas sem framework (como no `obcefem`).**
   - *Vantagem:* zero etapa de build.
   - *Recusada:* dificulta compartilhar estado entre páginas, tipar o contrato da API, evoluir o portal (painel de status de indicadores, novas seções, futuras áreas autenticadas do ADR-016) e manter o código sem duplicação entre as 4 dimensões.
3. **Framework full-stack / SSR (Next.js ou Remix).**
   - *Vantagem:* renderização no servidor pronta.
   - *Recusada:* complexidade operacional desnecessária para uma equipe com uma pessoa no front-end; o backend já é servido em FastAPI (ADR-010) e um bundle estático desacoplado facilita a futura hospedagem (ADR-015).

## Decisão

O front-end do produto mora na pasta `frontend/` na raiz do repositório — **complementando o ADR-013**, que define `backend/` como a pasta do produto Python —, construído como SPA em **React 19 + TypeScript (`strict: true`) + Vite 6 + React Router 7**, utilizando **`plotly.js-dist-min` (4.1.1)** para gráficos e **`jspdf`** para geração de relatórios PDF.

Fica fixado:

- **Estrutura de pastas em `frontend/` (uma pasta por página/componente com seu `.tsx` e `.css`, mais variáveis globais centralizadas):**
  ```text
  frontend/
    index.html, package.json, tsconfig.json, vite.config.ts
    public/img/                   imagens e logotipos institucionais
    src/
      Styles/GlobalVariables.css  tokens CSS globais (cores, eixos, raios, tipografia)
      Routes/AppRoutes.tsx        rotas da aplicação e redirecionamentos de compatibilidade
      Pages/
        Home/                     HomePage.tsx + HomePage.css
        Dimensao/                 DimensaoPage.tsx + DimensaoPage.css
      Components/
        Assistente/               Assistente.tsx + Assistente.css + motor.ts
        BarraFiltros/             BarraFiltros.tsx (chips de séries, período, ações)
        CabecalhoDimensao/        CabecalhoDimensao.tsx (topo, breadcrumb, pílulas de eixos)
        CartaoGrafico/            CartaoGrafico.tsx (cartão reutilizável com Plotly + CSV/PNG)
        ExploradorDespesa/        ExploradorDespesa.tsx (explorador hierárquico SICONFI)
        HeroCanvas/               HeroCanvas.tsx (canvas animado da página inicial)
        RodapeDimensao/           RodapeDimensao.tsx
      Data/                       dados de referência do protótipo, descrições e metadados
      Hooks/                      useEstilo.ts (injeção isolada de CSS por página)
      Services/api.ts             cliente HTTP centralizado para a API FastAPI
      Types/                      api.ts (OpenAPI) e dimensao.ts (contratos internos)
      Utils/                      figuras.ts (motor Plotly) e exportacao.ts (CSV/PNG/PDF)
  ```
- **Convenção de nomes no front-end:** enquanto o ADR-017 padroniza o `backend/` Python, o `frontend/` adota pastas estruturais em PascalCase em inglês (`Components/`, `Pages/`, `Routes/`, `Services/`, `Styles/`, `Types/`, `Utils/`, `Data/`, `Hooks/`) — seguindo a convenção de arquitetura React/Vite adotada pela equipe de front-end — e nomes de componentes, páginas, tipos e funções de domínio em português (`DimensaoPage`, `CartaoGrafico`, `BarraFiltros`, `ExploradorDespesa`, `Assistente`, `buscarDimensao`).
- **Isolamento visual:** as variáveis globais ficam em `src/Styles/GlobalVariables.css`, enquanto as folhas de estilo específicas da Home (`HomePage.css`) e das dimensões (`DimensaoPage.css`) são carregadas sob demanda por rota para preservar 100% da aparência do protótipo sem conflitos globais.
- **Integração com a API:**
  - Toda comunicação HTTP passa por `src/Services/api.ts`.
  - Em desenvolvimento (`npm run dev`), o proxy do Vite encaminha `/api` e `/saude` para `http://127.0.0.1:8000` (backend FastAPI local).
  - Em produção, o endereço da API é configurado via variável de ambiente `VITE_API_URL`.
  - Os gráficos, filtros, exportações e o Assistente operam sobre um formato interno padronizado (`{ anos, series, titulo, fonte, real }`). A substituição dos dados do protótipo pelos dados reais da API (`/api/v1/dimensoes/{dimensao}`) ocorre de forma **híbrida e incremental por indicador**: indicadores já homologados no backend sobrescrevem a série correspondente com `real: true`, enquanto os demais mantêm o *fallback* do protótipo sem interromper a navegação.
- **Assistente de IA:** permanece operando no cliente com o motor do protótipo até que a Decisão 9 (escopo, contrato e hospedagem do assistente de IA) seja definida. **Nota de 26/12/2026:** o motor calcula variações e fatias no navegador, o que a RN-ENT-01 não permite mais; os números passam a vir da API.

Motivo: mantém fidelidade visual total ao protótipo validado pela coordenação, desacopla o front-end da camada de dados para permitir integração gradual indicador por indicador e gera artefatos estáticos (`dist/`) compatíveis com qualquer decisão futura de hospedagem.

Fica de fora: a hospedagem de produção do bundle estático (ADR novo previsto pelo ADR-015, com a AWS como destino provável e revisão em 31/03/2027 se não houver acesso), o contrato final do Assistente de IA (decisão 9) e o fluxo de autenticação/conteúdo de usuários (ADR-016).

## Consequências

- Destrava a integração progressiva dos gráficos reais da Dimensão Econômica (CFEM, PIB, população e despesa) assim que os indicadores forem publicados pelo `backend/`.
- O `frontend/` permanece independente do `backend/` no repositório (com seu próprio `package.json` e build), sem afetar o pipeline Python nem o CI atual do `backend/`.
- Quando o contrato da API em `docs/api/openapi-producao.yaml` for finalizado, eventuais ajustes ficam concentrados em `src/Types/api.ts`, `src/Services/api.ts` e no adaptador de séries de cada dimensão.
- Voltar atrás na stack de front-end teria custo moderado após o início da integração dos indicadores reais; manter o formato interno desacoplado reduz o acoplamento entre os gráficos Plotly e o formato bruto de resposta da API.
