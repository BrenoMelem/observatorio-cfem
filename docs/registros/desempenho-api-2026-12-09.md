# Desempenho da API do produto: diagnóstico de 09/12/2026

**O que é:** retrato da lentidão do portal ao ler a API, medida em 09/12/2026 com o pacote local `output/observatorio/publicado` (155.089 observações) e conferida com o código da `develop` (commit `dde0f86`). Medições da sessão de diagnóstico, informadas pelo mantenedor; não foram repetidas neste registro. O plano de correção está em [plano-desempenho-api.md](../adr/plano-desempenho-api.md); as pendências do front-end, em [pendencias-implementacao-adr-019.md](../adr/pendencias-implementacao-adr-019.md) (F25).

## Conclusão

A lentidão vem da API, não do front-end. O pior caso acontece logo depois que a API inicia.

| Situação | Tempo |
| --- | --- |
| Primeira requisição após iniciar a API | ~11 a 13 s |
| 3 requisições paralelas após iniciar a API (o que o portal faz) | ~45 s cada |
| Requisições seguintes, com o pacote já lido | 120 a 190 ms cada, mesmo as de 1 KiB |

## Causas

1. **A primeira leitura do pacote é cara.** `indicadores_publicados` (`backend/src/observatorio/api/repositories/publicacao.py`) lê todos os parquets do pacote, não só os pedidos, e valida as 155 mil linhas uma a uma com `Observacao.model_validate`. No perfil, converter as linhas do polars em objetos Python (`iter_rows`) custa ~6 s, e validar cada linha com o pydantic (inclusive `conferir_valor`) custa ~7 s. O resultado só fica em memória depois da primeira requisição (`_LIDOS` em `api/services/dimensoes.py`); a cada reinício da API (`--reload`, deploy ou pacote novo), alguém espera esses ~11 s.
2. **Requisições paralelas repetem a leitura.** Não há trava na carga. A Home dispara 2 consultas ao mesmo tempo e o Explorador, 2 por etapa. Com a API recém-iniciada, cada consulta encontra a memória vazia e lê o pacote inteiro por conta própria. As rotas são funções síncronas, que o FastAPI roda em threads do mesmo processo; as leituras disputam o mesmo interpretador e uma atrasa a outra, o que dá os ~45 s.
3. **Custo fixo de ~150 ms por requisição, mesmo com o pacote lido.** Em toda requisição, `ler_pacote` recalcula o SHA-256 de todos os arquivos da versão (`resolver_pacote`, ~45 ms), inclusive `populacao.json` quando presente, e reconstrói o objeto `Pacote`, com o índice `por_indicador` sobre as 155 mil observações (~110 ms). No pacote versionado, `populacao.json` fica em `versoes/<versao>` e seu hash consta em `pacote.json`; a leitura da raiz é um fallback legado sem esse ponteiro. Só a lista de observações é guardada entre requisições. Por isso até `/saude` e a consulta da população (1 KiB) levam mais de 100 ms. Conferido no código: a cada requisição, `ler_pacote` também relê e valida o manifesto, `populacao.json` e `consumo_assistente.json`.
4. **O front-end pesa pouco.** A dimensão econômica devolve ~966 KiB de JSON sem compressão (a API não tem gzip): não faz diferença na máquina local, mas faz num servidor remoto. O `src/Services/api.ts` não guarda respostas, e trocar de dimensão e voltar repete a consulta. O carregamento por rota do PR #96 não é a causa: ele só adia o JavaScript.

## Teste feito na sessão

Validar o pacote inteiro numa só chamada ao pydantic (`TypeAdapter(list[Observacao])`) baixou a validação de ~6,8 s para ~5,2 s.
