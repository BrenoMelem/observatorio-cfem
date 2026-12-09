# Pendências de implementação do ADR-019 (front-end)

**Status:** lista de trabalho da revisão do PR #70, para a pessoa do front-end; não altera o ADR-019 nem cria regra de negócio.
**Data:** 04/12/2026; atualização de F17 a F22 em 09/12/2026. F7 a F11 fechados em 08/12/2026 (PR #82); F1 a F6 implementados em 08/12/2026 (PRs #88, #89 e #91). F12 feito e F15 em andamento em 09/12/2026 (PR #96). F23 a F25 acrescentados em 09/12/2026.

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

**Situação em 08/12/2026:** F1 a F6 foram implementados nos PRs #88 e #91 e conferidos nas telas com o pacote `pacote-2026-12-08-1413` ([registro](../registros/frontend-integracao-api-2026-12-08.md)). Seis gráficos estão ligados à API: PIB, preço do ferro, preço do cobre, CFEM arrecadada, investimento como % da despesa e população (esta sem lote publicado, então fica no protótipo). Os demais continuam com os números do protótipo, sem o selo "Dados reais". A revisão deixou os problemas F17 a F22, abaixo; F17 contraria uma regra e deve ser resolvido antes de publicar a Home.

| # | Pendência | O que está no código | Pronto quando | Regras |
| --- | --- | --- | --- | --- |
| F17 | Cota municipal da Home com 60% em todos os anos | `extrairResumoCfemHome` em `src/Utils/integracaoApi.ts` calcula `total * 0.6` sobre 2004 a 2025 (R$ 14,12 bi em 08/12/2026) | A cota segue a repartição de cada ano (65% até 2017, 60% desde 2018) ou vem da distribuição publicada pela API | RN-CFE-25 |
| F18 | Card da CFEM mudou de assunto | Na aba "Preços do minério e do cobre", o card "Cota municipal da CFEM" é ligado a `cfem_arrecadada` (o total) e o título vira "CFEM arrecadada", sem explicação | A pessoa do front-end decide se o card mostra a arrecadação ou a cota, e o título e o texto dizem o que o número é | RN-CFE-25 |
| F19 | Período do "Arrecadado" da Home | O card soma todos os anos fechados da API (2004 a 2025, R$ 23,53 bi nominais); o protótipo falava de 2022 a 2026 | O período é escolhido de propósito e escrito no card | RN-CFE-05 |
| F20 | Gráfico de investimento | A nota do gráfico repete o `metodo` da API inteiro, com nomes de campo e RN-xxx; o gráfico mostra só Parauapebas e Canaã, embora a API traga a razão da RI e as médias de grupo | Nota em linguagem do leitor (o método completo fica no CSV e no catálogo) e linhas de comparação com a RI e as médias | RN-ENT-05, RN-MOD-18 |
| F21 | Gráficos ligados à API pelo título | `aplicarEconomica` e `aplicarSocial` reconhecem o gráfico por `titulo.startsWith(...)`; mudar um título em `dados*.js` desliga o gráfico da API sem aviso | Cada gráfico do protótipo declara o indicador da API que o alimenta, e um gráfico sem correspondência é visível na revisão | RN-ENT-01 |
| F22 | SICONFI quase todo fora do front | Só `percentual_investimento_na_despesa` é usado. A API já publica a despesa por função (empenhada, liquidada e paga), a receita corrente (bruta e líquida do FUNDEB), a cota-parte do ICMS, o investimento pago e a CFEM declarada (receita, despesa com e sem fonte CFEM e percentuais), que alimentariam o explorador da despesa, a composição das receitas, o investimento per capita, o peso da CFEM na receita e os cards 3 e 4 da Home | Cada um desses gráficos lê a API com o filtro `indicador`, ou fica marcado como protótipo com o motivo | RN-ENT-01, RN-ENT-12, RN-CFE-24 |

**Situação em 09/12/2026:** F17 a F21 foram implementados no PR #93, que entrou na `develop` em 09/12/2026. O corte da cota em 2017/2018 recebeu teste de regressão no PR #95; só considerar essas pendências fechadas depois da integração conferida na `develop`. F22 foi iniciado no PR #94, que o PR #95 incorpora e substitui. Na revisão com o pacote `pacote-2026-12-08-1413`, apareceram ausências por ano e município nas três etapas do explorador, apenas duas das cinco comparações disponíveis e nenhuma população adequada ao cálculo por habitante. O PR #94, sem correção, mostra zero em vez de ausência nesses casos e permite reescolher “por habitante”. A composição das receitas também podia tratar CFEM/ICMS ausentes como zero, e o gráfico de ICMS podia mostrar município focal ausente como 0%. Estes casos foram corrigidos e testados no PR #95 (branch `codex/revisao-siconfi-v2-2026-12-09`); a situação de F22 continua **parcial**, pois investimento e despesa por habitante dependem de população publicada, e os demais indicadores/gráficos do escopo ainda precisam de correspondência explícita ou motivo de protótipo. Evidência: [conferência da dinâmica econômica](../registros/fontes-dinamica-economica-2026-12-09.md).

**Revisão de 09/12/2026:** dois problemas de apresentação, apontados pelo mantenedor, valem para todos os gráficos ligados à API. F23 contraria RN-CFE-06 na forma de mostrar o dado; F24 é de linguagem.

| # | Pendência | O que está no código | Pronto quando | Regras |
| --- | --- | --- | --- | --- |
| F23 | Provisório marcado no gráfico inteiro, e não nos pontos provisórios | A API marca cada observação com `estado_validacao`, e só o último ano publicado (o ano em aberto) pode ser `provisório`; o backend recusa um pacote com provisório em outro ano. O front reduz isso a um booleano por gráfico (`temProvisorio` em `src/Utils/integracaoApi.ts`), e `CartaoGrafico.tsx` mostra o selo "Provisório" no cartão, sem dizer quais anos ou meses são provisórios: o leitor não distingue o consolidado do provisório. O selo usa a classe `ficticio`, a mesma de "Dados fictícios", e o booleano olha todas as observações do indicador, inclusive de municípios e anos que o gráfico não mostra | Em cada gráfico, só os pontos provisórios ficam diferenciados (trecho tracejado ou barra mais clara, por exemplo), com legenda "Provisório" e, no texto ao passar o mouse, o motivo ("ano em aberto", e "acumulado até <mês>" quando houver `mes_referencia`, como na CFEM declarada; a API já manda o campo, mas o tipo `Observacao` de `src/Types/api.ts` ainda não o declara); os demais pontos aparecem como consolidados, sem marca. O selo do cartão só aparece quando há ponto provisório visível, com estilo próprio, e diz quais períodos são provisórios (por exemplo, "2026 provisório"). Para o leitor, `validado` aparece como "consolidado". Sugestão: guardar o estado de cada ponto na série (hoje só há os valores por rótulo) | RN-CFE-06, RN-TMP-12, RN-ENT-04 |
| F24 | Textos técnicos na tela | O leitor vê termos de quem desenvolve o sistema: em `StatusApiDimensao.tsx`, "API conectada", "API indisponível… sem resposta do backend", "Notas de leitura da API", "Consultando camada publicada da API" e os 8 primeiros caracteres do hash da versão; em `HomePage.tsx`, os selos "API publicada", "Via API", "Estimativa API" e "Consulte na API" e os textos "dados validados via API da camada publicada" e "CFEM arrecadada (camada publicada)"; em `CartaoGrafico.tsx`, "RN-CFE-06" no texto do selo e "Baixar CSV da API"; em `ExploradorDespesa.tsx`, "aguarda a publicação da população estimada na API" e "Baixar CSV oficial da API". O painel de situação mostra cruas as `notas`, `lacunas` e o `motivo` de cada indicador, escritos pela API com códigos RN-xxx e códigos IBGE (por exemplo, "1505536/2026: ano incompleto, sem total anual homologado") | Nenhum texto visível ao leitor cita "API", "backend", "camada publicada", hash, nome de campo ou RN-xxx. A origem é dita na linguagem do leitor ("Dados oficiais conferidos", "Fonte: ANM, atualizado em 08/12/2026", "Baixar dados (CSV)"), e a falha de conexão vira um aviso simples ("Os dados atualizados não puderam ser carregados; os gráficos mostram valores de demonstração"). Lacunas e motivos aparecem com o nome do município e frases do leitor; o texto técnico completo continua no CSV e na documentação. Se for preciso que a API mande um texto próprio para o leitor, o pedido vai ao mantenedor. Junto com o F20, que trata da nota do gráfico de investimento | RN-ENT-04, RN-ENT-05 |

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
| F12 | Pacote inicial de 5,3 MB (1,6 MB comprimido): Plotly, jsPDF e html2canvas carregam já na Home | Páginas carregadas sob demanda por rota e PDF por importação dinâmica; a Home não carrega Plotly nem jsPDF. **Feito no PR #96** (conferido no build de 09/12/2026): a Home carrega o núcleo (267 kB) e a própria página (79 kB); Plotly fica no bloco da página de dimensão (4,95 MB) e jsPDF (391 kB) e html2canvas (202 kB) só no clique em exportar |
| F13 | Imagens pesadas: `public/img/mineracao.jpg` (4,6 MB) e `brazilian-amazon-banner.jpg` (1,3 MB) | Cada imagem com menos de 500 KB |
| F14 | Ajustes de código: ano do explorador fixo (`exp.ano: 2024` em `DimensaoPage.tsx`, linha 54); `esc()` duplicado em `motor.ts` e `figuras.ts`; dados em `.js` com `.d.ts` escritos à mão, fora do modo estrito; o parâmetro `?sem=` da URL usa a posição da série, e links antigos quebram se a ordem mudar | Os quatro pontos resolvidos ou justificados |
| F15 | O assistente põe HTML na tela com `dangerouslySetInnerHTML`, inclusive o guardado no navegador. Hoje o texto do usuário passa por `esc()` e o risco é baixo | Revisto quando o assistente passar a usar dados da API (decisão 9 do [mapa](README.md)). **Em andamento no PR #96** (09/12/2026): o HTML passa por uma lista de tags e atributos permitidos, inclusive o guardado no navegador, mas a lista remove `data-pagina`, `data-texto`, `data-ref` e os ícones `<svg>` que o próprio assistente gera (`motor.ts`), e os cartões de sugestão e o botão "Ver gráfico" deixam de funcionar; corrigir antes de fechar |
| F25 | Respostas da API não são guardadas | `src/Services/api.ts` faz uma requisição nova a cada visita: trocar de dimensão e voltar repete a consulta, e a dimensão econômica devolve ~966 KiB. Diagnóstico da lentidão em [desempenho-api-2026-12-09.md](../registros/desempenho-api-2026-12-09.md): a causa principal é a API, e a correção dela está no [plano do mantenedor](plano-desempenho-api.md); a parte do front é esta | `api.ts` guarda cada resposta por URL enquanto `versao_dados` não muda, e requisições iguais feitas ao mesmo tempo (Home e Explorador) viram uma só. Onde um gráfico usa poucos indicadores, a consulta usa o filtro `indicador` em vez de baixar a dimensão inteira |

## 5. Para a coordenação

| # | Pendência |
| --- | --- |
| F16 | O rodapé diz "Uma iniciativa Vale" e "© 2025 PEA / Vale", com o logotipo da Vale. Confirmar se o texto, o ano e o uso da marca estão autorizados |

## Ordem sugerida

F1 a F6 antes de qualquer publicação do front-end com dado real (feito em 08/12/2026), e F17 antes de publicar a Home; F23 e F24 antes de publicar o portal para o público; F7 a F10 antes da aprovação do ADR-019; F11 junto com F1, para que a integração já entre conferida. O resto pode vir depois.
