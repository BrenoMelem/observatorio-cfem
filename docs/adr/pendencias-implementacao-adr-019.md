# Pendências de implementação do ADR-019 (front-end)

**Status:** lista de trabalho da revisão do PR #70, para a pessoa do front-end; não altera o ADR-019 nem cria regra de negócio.
**Data:** 04/12/2026; F7 a F11 fechados em 08/12/2026 (PR #82).

O PR #70 trouxe a pasta `frontend/` (React 19, TypeScript, Vite 6, Plotly) e o ADR-019, ainda proposto. Ele entrou na `develop` em 04/12/2026, por decisão do mantenedor, com as pendências abaixo. Na revisão, `npm ci`, `npm run typecheck` e `npm run build` passaram, e `npm audit` não achou vulnerabilidades. Desde 08/12/2026 (PR #82), o workflow `ci-frontend.yml` confere `frontend/`.

As subtarefas vão para a ferramenta de gestão (de onde vem o [Product Backlog](../produto/backlog.md)), nos itens indicados. Os números de linha são da versão do PR #70 (commit `5e1f719`).

## 1. Bloqueiam o uso do front-end com dado real

Sem elas, o front-end não cumpre RN-ENT-01 e RN-ENT-05. Item: PB-01, subtarefa "Definir a arquitetura e a stack do front-end, incluindo a integração com a API".

| # | Pendência | O que está no código | Pronto quando | Regras |
| --- | --- | --- | --- | --- |
| F1 | Ler a dimensão econômica pela API | `src/Services/api.ts` não é importado em lugar nenhum; `DimensaoPage` monta os gráficos só com `src/Data/dados*.js`, copiados do protótipo `obcefem`. A integração "híbrida e incremental por indicador" do ADR-019 não existe no código | O gráfico da CFEM arrecadada mostra o dado de `GET /api/v1/dimensoes/economica`, convertido para o formato interno, e volta ao protótipo, sem quebrar a página, quando o indicador não está publicado | RN-ENT-01, RN-ENT-02 |
| F2 | Mostrar situação, lacunas e notas da API | Os campos `status`, `lacunas` e `notas` da resposta não são usados | Indicador `sem_dado_validado` aparece com o motivo, nunca com valor inventado; ausência não vira zero; mês do ano em aberto aparece como provisório | RN-ENT-04, RN-CFE-07, RN-CFE-06 |
| F3 | Selo "Dados reais" só no que vem da API | Os blocos `REAL(...)` de `dadosEconomica.js`, `dadosSocial.js`, `dadosAmbiental.js` e `dadosInstitucional.js` trazem números da "palestra do LAGEM/UFPA (Curso Canaã, set/2026)", escritos no código e não validados, com o selo "Dados reais" | O selo "Dados reais" só aparece em série vinda da API. O rótulo dos números da palestra depende do ponto em aberto de RN-ENT-11 ([pendencias.md](../regras-de-negocio/pendencias.md), seção 2) | RN-ENT-01, RN-ENT-11, RN-VPU-10 |
| F4 | Números da página inicial pela API | Valores fixos em `src/Pages/Home/HomePage.tsx` (R$ 10,87 bi arrecadado, R$ 6,52 bi de cota municipal, R$ 1,25 bi e R$ 1,10 bi em 2025; por volta das linhas 696, 707, 1252, 1280 e 1589) | Nenhum valor monetário da Home está escrito no código: vem da API ou sai até o indicador ser publicado | RN-ENT-01 |
| F5 | CSV pela API | O CSV de cada gráfico é montado no navegador (`src/Utils/exportacao.ts`), sem edição da fonte, data de coleta, versão do tratamento, natureza do valor e estado de validação | O CSV de um gráfico com dado real é o de `/api/v1/dimensoes/{dimensao}.csv` (função `urlCsvDimensao`, já escrita e não usada) | RN-ENT-03, RN-ENT-05 |
| F6 | Links para a `obcefem-api.vercel.app` | Cerca de 15 links da Home e de `CabecalhoDimensao.tsx` levam ao protótipo antigo | Nenhum link para `obcefem-api.vercel.app`; "Dados abertos" aponta para o CSV da API do produto | ADR-007 |

## 2. Bloqueiam a aprovação do ADR-019

Fechados em 08/12/2026 pelo PR #82; o ADR-019 continua proposto, aguardando a aprovação da coordenação.

Item: PB-01, mesma subtarefa.

| # | Pendência | Pronto quando | Situação |
| --- | --- | --- | --- |
| F7 | Hospedagem: o ADR diz que ela "ainda será decidida (ADR-015)" e cita "decisão 6 / ADR futuro" e a Vercel; a decisão 6 é o próprio ADR-015, aceito em 19/11/2026 como provisório (Docker local, AWS provável). O comentário de `src/Services/api.ts` (linha 13) também cita a Vercel | O ADR-019 e o código não contradizem o ADR-015 | **Fechado** (PR #82): o ADR-019 segue o ADR-015 e o comentário do `api.ts` não cita mais a Vercel; os links para `obcefem-api.vercel.app` ficam para o F6 |
| F8 | Relação com o ADR-013: `frontend/` é uma pasta nova na raiz, que o ADR-013 não prevê | O ADR-019 diz que complementa o ADR-013 | **Fechado** (PR #82) |
| F9 | Convenção de nomes: as pastas estão em PascalCase e parte em inglês (`Components/`, `Pages/`, `Utils/`); o ADR-017, escrito para o backend, pede nomes do domínio em português | O ADR-019 registra a convenção adotada no front-end | **Fechado** (PR #82): pastas estruturais em PascalCase e em inglês; componentes, páginas, tipos e funções do domínio em português |
| F10 | `frontend/README.md`: diz "CSS Modules", mas o CSS é injetado com `?inline` pelo hook `useEstilo`; blocos de comando em `powershell`; não avisa que, com `VITE_API_URL` em outra origem, o backend precisa de `OBS_CORS_ORIGENS` | Dá para rodar o front e a API seguindo só o README | **Fechado** (PR #82) |

## 3. Integração contínua

Item: PB-02, subtarefa "Configurar e validar o workflow de CI".

| # | Pendência | Pronto quando | Situação |
| --- | --- | --- | --- |
| F11 | Job do front-end no CI: `npm ci`, `npm run typecheck` e `npm run build` em `frontend/`, só quando o PR mexer na pasta | Um PR com erro de tipo no front-end fica com o CI vermelho | **Fechado** (PR #82): workflow próprio, `ci-frontend.yml`, separado do `ci-backend.yml`. Desde 08/12/2026, por decisão do mantenedor, ele roda em todo pull request, e não só quando o PR mexe em `frontend/` |

## 4. Melhorias

Sem item próprio no backlog; sugestão: PB-05 (navegação simples e acessível).

| # | Pendência | Pronto quando |
| --- | --- | --- |
| F12 | Pacote inicial de 5,3 MB (1,6 MB comprimido): Plotly, jsPDF e html2canvas carregam já na Home | Páginas carregadas sob demanda por rota e PDF por importação dinâmica; a Home não carrega Plotly nem jsPDF |
| F13 | Imagens pesadas: `public/img/mineracao.jpg` (4,6 MB) e `brazilian-amazon-banner.jpg` (1,3 MB) | Cada imagem com menos de 500 KB |
| F14 | Ajustes de código: ano do explorador fixo (`exp.ano: 2024` em `DimensaoPage.tsx`, linha 54); `esc()` duplicado em `motor.ts` e `figuras.ts`; dados em `.js` com `.d.ts` escritos à mão, fora do modo estrito; o parâmetro `?sem=` da URL usa a posição da série, e links antigos quebram se a ordem mudar | Os quatro pontos resolvidos ou justificados |
| F15 | O assistente põe HTML na tela com `dangerouslySetInnerHTML`, inclusive o guardado no navegador. Hoje o texto do usuário passa por `esc()` e o risco é baixo | Revisto quando o assistente passar a usar dados da API (decisão 9 do [mapa](README.md)) |

## 5. Para a coordenação

| # | Pendência |
| --- | --- |
| F16 | O rodapé diz "Uma iniciativa Vale" e "© 2025 PEA / Vale", com o logotipo da Vale. Confirmar se o texto, o ano e o uso da marca estão autorizados |

## Ordem sugerida

F1 a F6 antes de qualquer publicação do front-end com dado real; F7 a F10 antes da aprovação do ADR-019; F11 junto com F1, para que a integração já entre conferida. O resto pode vir depois.
