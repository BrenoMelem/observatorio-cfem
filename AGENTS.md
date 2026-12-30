# Instruções para agentes de IA

Este arquivo orienta agentes de IA (Claude Code, Codex e similares) que trabalham neste repositório.

## O projeto

Observatório CFEM / RI Carajás: dados públicos sobre a Compensação Financeira pela Exploração de Recursos Minerais (CFEM) e indicadores dos 12 municípios da Região de Integração Carajás, no Pará. O repositório tem a pesquisa, as regras de negócio, o laboratório (`scripts/`), o produto em `backend/` (Python 3.12 com `uv`; [ADR-007](docs/adr/ADR-007-onde-mora-o-produto.md), [ADR-008](docs/adr/ADR-008-linguagem-e-ambiente.md)) e o portal em `frontend/` ([ADR-019](docs/adr/ADR-019-arquitetura-frontend-e-integracao-api.md), ainda proposto). As decisões técnicas estão no [mapa de decisões](docs/adr/README.md).

Cada fonte do produto é coletada pela linha de comando `observatorio.coleta` num workflow próprio, publica só o seu pacote parcial numa Release `fonte-<fonte>-*`, e `publicar-pacote.yml`, chamado ao fim de cada coleta aprovada, monta o pacote servido pela API numa Release `pacote-*`. Os agendamentos só valem a partir da `main`. O padrão está em [padrao-de-pipeline-de-fonte.md](docs/guias/padrao-de-pipeline-de-fonte.md).

| Fonte | Workflow | Guia |
| --- | --- | --- |
| Arrecadação da CFEM (ANM), a abertura dela por substância e titular (`cfem_arrecadada_detalhada`, RN-CFE-28), as médias por município da RI, do Pará e do Brasil (`cfem_arrecadada_media`, `cfem_cota_municipal_media`, `cfem_cota_municipal_regra_atual_media`, as acumuladas, as de vários anos somados e as por substância, RN-CFE-27; as dos mineradores do Pará, `*_media_maiores_mineradores_para*`, RN-TER-09), a posição dos 12 no Pará e no Brasil (`cfem_arrecadada_posicao`) e a estimativa pela lei derivada dela (`cfem_estimada` e `cfem_estimada_regra_atual`, RN-CFE-26), chamada pelo arquivamento da ANM (`arquivar-anm.yml`) quando a arrecadação muda; referências da validação em `atualizar-referencias-anm.yml` | `coletar-cfem.yml` | [pipeline-cfem.md](docs/guias/pipeline-cfem.md) |
| CFEM recebida (distribuição da ANM, `cfem_recebida`, RN-CFE-10), chamada pelo arquivamento quando a distribuição muda; referências capturadas à mão com `observatorio.referencias` | `coletar-cfem-recebida.yml` | [pipeline-cfem-recebida.md](docs/guias/pipeline-cfem-recebida.md) |
| Autuações da CFEM (ANM, `cfem_autuacao`, `cfem_autuada` e `cfem_autuada_media`, RN-CFE-13), sem referência externa, chamada pelo arquivamento quando a autuação muda | `coletar-cfem-autuacoes.yml` | [pipeline-cfem-autuacoes.md](docs/guias/pipeline-cfem-autuacoes.md) |
| SICONFI: despesa por função, CFEM declarada (RN-CFE-24), receita corrente, cota-parte do ICMS e investimento (RN-ENT-12), impostos próprios, IPTU, ISSQN e FPM (RN-IND-14; a proporção do PIB é calculada na montagem), composição da receita dos mineradores do Pará (RN-TER-09); médias do Brasil em `coletar-siconfi-brasil.yml` | `coletar-siconfi.yml` | [pipeline-siconfi.md](docs/guias/pipeline-siconfi.md) |
| Preços de ferro e cobre (Pink Sheet do World Bank) | `coletar-pinksheet.yml` | [pipeline-pinksheet.md](docs/guias/pipeline-pinksheet.md) |
| PIB dos municípios, do Pará e do Brasil (`pib`), participação da RI (`participacao_pib_para` e `participacao_pib_brasil`, RN-IND-09), VAB, PIB per capita e atividades de maior VAB (`atividade_principal_vab`, RN-FNT-02) (IBGE, SIDRA 5938 e base TXT) | `coletar-pib.yml` | [pipeline-pib.md](docs/guias/pipeline-pib.md) |
| População do IBGE (`populacao_estimada`, SIDRA 6579, e `populacao_censitaria`, 2022 e 2023; RN-FNT-01), base dos valores por habitante calculados na montagem (RN-IND-12); referências capturadas à mão com `observatorio.referencias_populacao` | `coletar-populacao.yml` | [pipeline-populacao.md](docs/guias/pipeline-populacao.md) |
| Maiores mineradores: PIB per capita, investimento e despesa por função por habitante do grupo dos 10 municípios que mais recebem CFEM, sem Parauapebas e Canaã (`*_maiores_mineradores`, RN-TER-09), com as consultas do IBGE e do SICONFI acima; lista e referência regravadas à mão com `observatorio.referencias_mineradores` | `coletar-maiores-mineradores.yml` | [pipeline-maiores-mineradores.md](docs/guias/pipeline-maiores-mineradores.md) |
| Linhas do Brasil: investimento, despesa por função por habitante e composição da receita (`*_brasil`, RN-ENT-12), com o ciclo de `coletar-siconfi-brasil.yml` e a população do IBGE | `coletar-financas-brasil.yml` | [pipeline-siconfi.md](docs/guias/pipeline-siconfi.md) |
| IPCA (IBGE, SIDRA 1737), conferido com o Banco Central: índice dos valores reais `*_real`, que a API calcula na consulta (RN-MOD-28) | `coletar-ipca.yml` | [pipeline-ipca.md](docs/guias/pipeline-ipca.md) |

O idioma do projeto é o português do Brasil. Use datas absolutas (por exemplo, 30/10/2026), nunca "ontem" ou "semana passada".

## Estrutura

- `docs/regras-de-negocio/`: as regras de negócio (o quê e por quê, nunca o como). É a parte central.
- `docs/`: o índice está em [docs/README.md](docs/README.md). `docs/guias/` diz como rodar as coletas; `docs/registros/` guarda resultados datados de execuções; `docs/adr/` e `docs/api/` têm decisões técnicas e o esboço da API.
- `docs/produto/`: o [Product Backlog](docs/produto/backlog.md), retrato datado do que o produto deve entregar e quando, com a correspondência de cada item com as regras. Não é fonte de regra: um item do backlog não cria nem muda regra sem decisão do mantenedor, e os conflitos com as regras ficam na seção 6 de `pendencias.md`.
- `docs/regras-de-negocio/fontes/`: documentos de origem (decisões, blocos, plano, relatórios de laboratório e a pesquisa). São material histórico: não os reescreva sem pedido explícito.
- `backend/`: o produto (ver "Código do produto", abaixo, e [backend/README.md](backend/README.md)).
- `frontend/`: o portal (ver "Código do front-end", abaixo, e [frontend/README.md](frontend/README.md)).
- `scripts/`: o laboratório, em Python gerenciado com `uv` (coleta, validação, protótipo local da API, notebook e testes). **Apenas testes e laboratório**: não vão para produção e não são a implementação do sistema. O mapa está em [scripts/README.md](scripts/README.md).
- `output/` e `tmp/` não são versionados (ver `.gitignore`).

## Código do produto (`backend/`)

Projeto `uv` com o pacote `observatorio` em `backend/src/` ([ADR-013](docs/adr/ADR-013-organizacao-do-repositorio.md)). Cada subpacote tem uma responsabilidade, ligada às regras:

| Subpacote | Responsabilidade | Regras |
| --- | --- | --- |
| `modelo/` | esquema comum da observação, territórios e unidades | RN-MOD, RN-TER |
| `fontes/` | um módulo por fonte: baixa o bruto e o converte em observações do modelo comum | RN-FNT, RN-FON |
| `validacao/` | qualidade e relatório de cada lote | RN-VPU |
| `publicacao/` | pacote imutável, trocado só quando o lote passa; montagem do pacote a partir do parcial de cada fonte | RN-VPU-01, RN-VPU-03 |
| `api/` | FastAPI em camadas (`controllers`, `services`, `repositories`, `dtos`) | RN-ENT |
| `config.py` | único lugar que lê variáveis de ambiente | |

Ao escrever código do produto:

- **Dependências entre subpacotes:** `modelo` não importa nenhum outro; `api` lê só o pacote publicado e nunca importa `fontes`, `validacao` ou `publicacao` (RN-ENT-01). O produto não importa nada de `scripts/`; o que vier do laboratório é portado de propósito.
- **Padrões ([ADR-017](docs/adr/ADR-017-padroes-de-codigo.md)):** nomes do domínio em português; tipos em todas as funções, inclusive nos testes, conferidos pelo mypy `--strict` no CI; configuração só em `config.py`, sem calcular caminho com `Path(__file__).parents[n]`; o código que implementa uma regra cita o RN-xxx na docstring, e um teste cita a mesma regra.
- **Fontes:** cada fonte tem um teste com uma amostra pequena do arquivo real e a lista das colunas esperadas (RN-VPU-04); registra a proveniência e os filtros usados (RN-FON-13, RN-FON-14).
- **Dados ([ADR-018](docs/adr/ADR-018-biblioteca-de-processamento-de-dados.md)):** polars, com `Decimal` para dinheiro (RN-CFE-11); arquivos latin-1 são convertidos para UTF-8 antes da leitura. Os critérios de conferência do primeiro PR de fonte estão em [pendencias-implementacao-adr-017-018.md](docs/adr/pendencias-implementacao-adr-017-018.md).
- **Comandos:** dentro de `backend/`, rode o mesmo que o CI do backend (`.github/workflows/ci-backend.yml`): `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run lint-imports` e `uv run pytest`. Da raiz, os testes do produto rodam com `uv run --project backend pytest backend`. O ambiente Docker está em [backend/README.md](backend/README.md).
- **CI:** cada pull request, e cada push na `develop` e na `main`, roda pelo `ci-backend.yml` as conferências acima no `backend/`. Desde 14/12/2026 o laboratório (`scripts/`) não passa pelo CI, salvo a conferência dos totais das regras (`ci-regras.yml`), que roda quando o PR mexe em `docs/regras-de-negocio/`. Quem mexe em `scripts/` roda à mão `uv run ruff check scripts` e `uv run pytest` na raiz. Um PR com o CI vermelho não está pronto.

## Código do front-end (`frontend/`)

SPA em React 19, TypeScript (`strict`), Vite 6 e Plotly, com `package.json` próprio ([ADR-019](docs/adr/ADR-019-arquitetura-frontend-e-integracao-api.md), proposto). Quem responde pelo front-end é a pessoa do front-end; o mantenedor responde pela API.

- **Dados:** o front-end lê só a API do produto (RN-ENT-01) e não calcula: toda conta sai pronta da API, para ele e para o assistente (decisão de 26/12/2026). A leitura passa por `src/Services/api.ts`; em desenvolvimento, o proxy do Vite leva `/api` e `/saude` a `http://127.0.0.1:8000`, e em outra origem vale `VITE_API_URL` (o backend precisa de `OBS_CORS_ORIGENS`). Parte dos gráficos já lê a API; os demais ainda vêm de `src/Data/dados*.js`, copiados do protótipo `obcefem`. Não acrescente número escrito no código com o selo "dados reais" (RN-ENT-11: número real ainda não conferido leva o selo "Referência, não conferido").
- **Exportações:** o CSV de dado real é o da API, com os metadados de RN-ENT-05.
- **Comandos:** dentro de `frontend/`, `npm ci`, `npm run typecheck` e `npm run build`. O CI do front-end (`.github/workflows/ci-frontend.yml`, desde 08/12/2026) roda os três em todo pull request e em cada push na `develop` e na `main`, como o do backend; rode-os também antes de commitar.
- **Pendências:** a lista de trabalho (itens F), com os critérios de pronto, está em [pendencias-implementacao-adr-019.md](docs/adr/pendencias-implementacao-adr-019.md). Ao fechar um item, atualize essa lista.

## Regras de negócio: como escrever

Os arquivos de `docs/regras-de-negocio/` seguem um formato fixo. Antes de editar, leia o [README](docs/regras-de-negocio/README.md) e o [glossário](docs/regras-de-negocio/glossario.md).

- **Sem implementação:** nada de código, pseudocódigo, rotas HTTP, nomes de função, bibliotecas ou escolha de stack. Nomes de campo, códigos IBGE e identificadores citados nas fontes podem aparecer.
- **Não invente regra.** Cada regra cita arquivo e seção da fonte. O que for dedução é `PROPOSTA`; o que tiver fonte conflitante ou falta de decisão é `EM ABERTO`. Na dúvida, pergunte ao mantenedor.
- **Status:** `DECIDIDA` só vem de decisão do mantenedor ou dos documentos de decisão (DECISÕES, BLOCOS, LAB-19/10, VAL-15/10, DECISÃO-MANTENEDOR). Não promova uma regra sem essa base.
- **Identificador:** `RN-<TEMA>-<NN>` (RN = Regra de Negócio). Temas: TER, MOD, FON, FNT, TMP, VPU, ENT, CFE, IND, PRI. Siglas das fontes: use as da tabela do README.
- **Exemplos:** marque como "transcrito do relatório X, não conferido no JSON" ou "reproduzido em DD/MM/AAAA". Não apresente como verificado o que não foi.
- **Evidência nova** que não decide nada entra na seção "Notas de evidência" no fim do arquivo do tema, sob o identificador da regra (a regra continua `EM ABERTO`), e a regra ganha só um ponteiro; não a transforme em decisão. Resultados de execuções (de coletas, não de regras) vão para `docs/registros/`.

### Ao mudar o status de uma regra

Atualize, na mesma alteração:
1. a regra no arquivo do tema;
2. `pendencias.md` (remova a linha da seção 1 e ajuste divergências e referências cruzadas);
3. o total no `README.md`;
4. os textos de outras regras que ainda dizem "em aberto" sobre o mesmo ponto.

Confira os totais antes de commitar:

```
cd docs/regras-de-negocio
grep -h "^- \*\*Status:\*\* DECIDIDA" *.md | wc -l
grep -h "^- \*\*Status:\*\* PROPOSTA" *.md | wc -l
grep -h "^- \*\*Status:\*\* EM ABERTO" *.md | wc -l
grep -n "Total:" README.md
```

O `README.md` tem um exemplo de regra com título `### RN-`, então a contagem de títulos fica 1 acima do número de regras.

## Segurança e dados

- Os arquivos brutos da ANM (`dadosabertos.anm.gov.br`) têm colunas de CPF/CNPJ e do nome do titular. São dados abertos e, por decisão do mantenedor de 07/11/2026, privacidade e licença não são requisito do projeto (RN-PRI-01 a 06 e RN-PRI-08 ficaram obsoletas; RN-CFE-18 permite exibir o titular). Pode citar nome e CPF/CNPJ de um titular quando o exemplo ou a análise precisar. Para tabelas e respostas, prefira agregados a despejar linhas dos arquivos. Os arquivos brutos continuam fora do repositório (próxima linha).
- Nunca grave chave de API, token ou credencial no repositório. Chaves entram por variável de ambiente. Se o usuário colar uma chave na conversa, não a copie para arquivos e avise que ela deve ser trocada.
- Dados baixados vão para uma pasta fora do repositório ou para `output/`/`tmp/`. Não versione dados brutos: por tamanho (centenas de MB), não por sigilo.

## Fontes externas: o que já se sabe

- **ANM (CSV):** o servidor devolve 403 sem um User-Agent de navegador e em requisições HEAD; com GET e User-Agent responde 200. Os arquivos são latin-1, com vírgula decimal no campo de valor da distribuição.
- **ANM Extra (`sistemas.anm.gov.br`, referências da validação da CFEM):** não aceita conexão dos runners do GitHub Actions (teste de 08/12/2026); de um computador no Brasil responde. A captura mensal é feita à mão até haver um runner próprio (ADR-011, nota de 08/12/2026).
- **SICONFI:** API pública do Tesouro Nacional, sem chave. A DCA (Anexo I-E) dá a despesa por função e subfunção, mas **não** tem a origem do recurso. A MSC orçamentária (classe 6) tem `fonte_recursos`, função e subfunção; a fonte 708 (1708 nos dados) é a CFEM transferida pela União, conforme a Portaria STN 710/2021. De 2014 em diante o anexo se chama `DCA-Anexo I-E`; em 2013 é `Anexo I-E`.
- **FRED:** exige chave por variável de ambiente; a série de ferro tem valores vazios (".") até 12/1991.
- **Base dos Dados e Earth Engine:** dependem de conta do Google Cloud. A conta de serviço e o projeto ainda não foram criados.
- **Senatran (frota):** o arquivo por município traz só o nome do município, sem código IBGE.

Os detalhes e as datas das verificações estão nas notas de evidência das regras em `docs/regras-de-negocio/`.

## Fluxo de trabalho

- Toda mudança vai numa branch nova criada a partir da `develop` (não da `main` nem da branch em que a sessão estiver), com um PR para a `develop` preparado ao final. Decisão do mantenedor de 07/11/2026. Commit, push e PR seguem as regras acima. Nunca faça push direto na `develop` nem na `main`.
- Fora desse fluxo (merge do PR, apagar branch, forçar push, reescrever histórico), pergunte e não presuma.
- Scripts novos vão em `scripts/<tema>/`, em Python, com docstring que diga o que fazem e que são de teste. Dependências entram pelo `uv add` (e o `uv.lock` é versionado); rode `uv run pytest` antes de commitar e, se mexeu em `backend/`, também `uv run --project backend pytest backend`. A saída fica fora do repositório.
- Decisões que contrariam os documentos de origem devem ser anotadas na regra (campo Exceções) e em `pendencias.md`, não apagadas das fontes.

## Pendências conhecidas do projeto

Os documentos DECISÕES, BLOCOS e PLANO ainda não foram atualizados com as decisões de 24 a 30/10/2026; algumas as contrariam (entrega por API, Earth Engine para o uso do solo). Até o mantenedor atualizá-los, as regras citam DECISÃO-MANTENEDOR como fonte. A lista viva está em [pendencias.md](docs/regras-de-negocio/pendencias.md).
