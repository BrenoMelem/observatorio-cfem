# Plano de implantação: desempenho da API do produto

**Status:** proposta de plano de trabalho para o mantenedor (responsável pela API), escrita em 09/12/2026; não altera ADR nem regra de negócio. D1 a D3 são opções pendentes de escolha pelo mantenedor; as sugestões não são decisões.
**Diagnóstico:** [registro de 09/12/2026](../registros/desempenho-api-2026-12-09.md). A primeira requisição após iniciar a API leva ~11 a 13 s; três em paralelo, ~45 s cada; as seguintes, 120 a 190 ms cada.
**Front-end:** o que cabe à pessoa do front-end (guardar respostas no `api.ts`) está em F25 de [pendencias-implementacao-adr-019.md](pendencias-implementacao-adr-019.md).

## Objetivo

| Situação | Hoje | Meta |
| --- | --- | --- |
| Primeira requisição depois que `/saude` responde "pronto" | ~11 a 13 s | igual às seguintes |
| 3 requisições paralelas logo após iniciar | ~45 s cada | uma só conversão/validação do pacote por versão, com hashes ainda conferidos a cada requisição se D1(a) for escolhida |
| Requisição com o pacote já lido | 120 a 190 ms | meta a medir: ≤ 50 ms com D1(a); sem essa conferência, medir novamente antes de prometer poucos ms |
| Dimensão econômica pela rede | ~966 KiB | comprimida (gzip) |

Sem mudar o contrato da API (OpenAPI), as respostas nem as garantias de RN-ENT-01 (só o pacote publicado, com integridade conferida), RN-VPU-01 e RN-CFE-11.

## Etapas

### Etapa 1: carga única, com trava, ao iniciar a API (maior impacto)

Resolve as causas 1 e 2 do diagnóstico para quem abre o portal.

- **Trava:** um `threading.Lock` em `_observacoes_da_versao` (`api/services/dimensoes.py`), com conferência dupla: quem chega enquanto outra thread lê espera e reaproveita a leitura, em vez de ler o pacote de novo. A trava é de thread, e não do `asyncio`, porque as rotas são funções síncronas, que o FastAPI roda num pool de threads.
- **Pré-carga:** um `lifespan` em `api/main.py` chama `ler_pacote()` ao iniciar. Se o pacote for inválido (`PublicacaoInvalida`), a API sobe assim mesmo e `/saude` continua informando `publicacao_invalida`, como hoje; o erro vai para o log.
- **Efeito colateral:** o processo leva ~11 s para iniciar (~5 s com a etapa 3). O deploy deve esperar `/saude` responder antes de mandar tráfego; com `--reload`, cada recarga paga esse tempo, mas na partida, e não na primeira requisição.
- **Testes** (citando RN-ENT-01 e RN-VPU-01): (a) 8 threads chamam `ler_pacote` ao mesmo tempo, com `indicadores_publicados` substituído por uma versão que conta as chamadas e demora, e a leitura acontece uma vez; (b) o `TestClient` usado como gerenciador de contexto dispara a pré-carga; (c) pacote inválido na partida não impede a API de subir, e `/saude` responde `publicacao_invalida`.

### Etapa 2: guardar o `Pacote` montado, por versão

Resolve a causa 3: o custo fixo de ~150 ms por requisição.

- O cache passa a guardar o `Pacote` inteiro, com o índice `por_indicador`, o manifesto, a população e o `consumo_assistente.json`, e não só a lista de observações. A chave é a mesma de hoje: pasta resolvida e conteúdo do `pacote.json`. A troca de versão continua limpando o cache, para ficar só a versão em vigor na memória.
- O `Pacote` passa a ser compartilhado entre requisições: as funções de consulta (`consultar`, `agregar_anos`, `_status`) não podem alterar suas listas. Hoje elas criam listas novas, mas um teste deve garantir isso: duas consultas seguidas devolvem o mesmo resultado, e o objeto guardado não muda.
- Se D1(a) for escolhida, `resolver_pacote` continua lendo os bytes de **todos** os arquivos da versão, inclusive `populacao.json`, e recalculando os hashes a cada requisição (~45 ms no diagnóstico). O cache evita reler os parquets para conversão e validação e evita reconstruir o manifesto e o índice; não elimina a leitura necessária aos hashes.
- No pacote atual, `publicacao/pacote.py` põe `populacao.json` em `versoes/<versao>`; o `pacote.json` inclui o hash e `resolver_pacote` o confere. A leitura de `populacao.json` na raiz, sem `pacote.json`, é o **fallback legado da Fase 1**. Se esse modo também receber cache de `Pacote`, a chave precisa acompanhar alterações do manifesto e da população da raiz; tamanho e data de modificação, sozinhos, não dão a mesma garantia de integridade do pacote versionado.
- **Testes:** na segunda requisição, contar separadamente leituras de bytes para hash e conversões/validações dos parquets e do manifesto; com D1(a), as primeiras continuam e as segundas não se repetem. Trocar o `pacote.json` faz a requisição seguinte responder com a nova `versao_dados`; alterar um arquivo da versão, inclusive `populacao.json`, continua dando `publicacao_invalida`. Testar separadamente o fallback sem ponteiro e mudanças em seus arquivos.

### Etapa 3: primeira leitura mais rápida

Reduz o tempo de partida e de troca de versão. Não muda o que o leitor vê depois da etapa 1.

- **3a (recomendada):** em `indicadores_publicados`, validar cada parquet numa só chamada, com `TypeAdapter(list[Observacao]).validate_python(tabela.to_dicts())`, no lugar do `model_validate` linha a linha. As regras continuam as mesmas, no mesmo `Observacao`. No teste da sessão de diagnóstico, a validação caiu de ~6,8 s para ~5,2 s. O teste de cada recusa que já existe (valor não finito, zero informado, chave duplicada, provisório fora do último ano) tem de continuar passando sem mudança.
- **3b (só se ainda for preciso):** conferir as regras de `conferir_valor` em expressões do polars, sobre a tabela inteira, e criar os objetos com `model_construct`, sem validar de novo. O ganho é maior, mas a mesma regra passa a ter duas implementações, que podem divergir. Só vale com um teste que rode as duas sobre o pacote real e sobre casos inválidos e exija o mesmo resultado. Depende de D2.

### Etapa 4: compressão gzip

- `GZipMiddleware` do Starlette em `api/main.py`, com `minimum_size` de 1 KiB, para o JSON e o CSV das dimensões. Se a hospedagem definitiva (ADR-015) puser um proxy que já comprime, a compressão na aplicação pode sair; até lá, ela não atrapalha.
- **Teste:** com `Accept-Encoding: gzip`, a dimensão econômica volta com `Content-Encoding: gzip` e o mesmo conteúdo depois de descomprimido; sem o cabeçalho, volta sem compressão.

### Etapa 5 (opcional): revalidação barata pelo navegador

Complementa o F25 do front-end. As respostas passam a levar `ETag` (versão do pacote mais os parâmetros da consulta) e `Cache-Control: no-cache`. O navegador pergunta de novo, mas recebe `304 Not Modified`, sem corpo, enquanto a versão não mudar. Só depois das etapas 1 e 2, porque o `ETag` depende da versão já resolvida.

## Escolhas pendentes do mantenedor

| # | Ponto a decidir | Opções | Sugestão, ainda não aprovada |
| --- | --- | --- | --- |
| D1 | Conferência dos hashes a cada requisição (RN-ENT-01) | (a) manter, ~45 ms por requisição; (b) conferir só quando o `pacote.json` muda (conteúdo, data de modificação e tamanho), confiando que a pasta `versoes/<versao>` é imutável | (a) nas etapas 1 e 2; reabrir (b) se os ~45 ms pesarem no servidor. Com (b), um arquivo alterado à mão dentro da versão passaria despercebido até a próxima troca de versão |
| D2 | Revalidação das observações pela API | (a) manter o pydantic completo, com a etapa 3a; (b) conferir no polars (etapa 3b); (c) confiar na validação feita na publicação e conferir na API só hashes e esquema | (a). A publicação já valida o lote, mas a API é a última barreira antes do leitor, e a etapa 1 tira esse custo da frente do usuário |
| D3 | O que servir enquanto uma versão nova é lida | (a) quem chega espera a leitura (~11 s, ou ~5 s com 3a); (b) servir temporariamente a versão anterior, já validada e imutável, até a nova estar pronta, lida numa thread à parte | Avaliar (b) em PR separado, depois das etapas 1 e 2. Exige manter duas versões na memória durante a troca, identificar `versao_dados` em cada resposta e decidir o limite temporal e o comportamento se a nova versão for inválida |

D3(b) depende de interpretação explícita do mantenedor sobre RN-ENT-01: a versão anterior veio da camada publicada, mas após a troca do `pacote.json` já não é a versão apontada como atual. Se RN-ENT-01 exigir apenas a versão corrente, adotar D3(a). Se o mantenedor admitir a versão anterior durante uma janela limitada de troca, só servi-la enquanto sua integridade continuar conferida, sem misturar observações de versões, e identificar a versão efetivamente servida. Uma falha de validação da versão nova não deve transformar essa janela em atendimento antigo sem prazo.

## Ordem e PRs

Cada PR sai da `develop` e volta para ela, com o CI do backend verde.

1. **PR A:** etapas 1, 2 e 4. Mexem nos mesmos arquivos (`api/services/dimensoes.py` e `api/main.py`), e juntas resolvem o que o leitor sente.
2. **PR B:** etapa 3a, em `api/repositories/publicacao.py`. Independente do PR A, pode correr em paralelo.
3. **PR C**, somente após as escolhas correspondentes: D3(b), etapa 3b ou etapa 5.

## Como medir

Antes e depois de cada PR, com o mesmo pacote do diagnóstico:

```
OBS_PUBLICADO_DIR=output/observatorio/publicado uv run --project backend uvicorn observatorio.api.main:app
# em outro terminal, logo que a API aceitar conexões:
for i in 1 2 3; do curl -s -o /dev/null -w "%{time_total}\n" http://127.0.0.1:8000/api/v1/dimensoes/economica & done; wait
curl -s -o /dev/null -w "%{time_total}\n" http://127.0.0.1:8000/saude
curl -s -o /dev/null -H "Accept-Encoding: gzip" -w "%{size_download}\n" http://127.0.0.1:8000/api/v1/dimensoes/economica
```

O resultado de cada medição vai para um registro novo em `docs/registros/`, sem alterar o de 09/12/2026.

## Fora deste plano

- Ler só os parquets pedidos em cada consulta, em vez do pacote inteiro: mudaria o modelo de leitura e a conferência do pacote como um todo, e a etapa 1 já tira esse custo da frente do leitor.
- Vários workers do uvicorn: cada um teria a própria cópia do pacote na memória, e a pré-carga se multiplicaria. O `Dockerfile` usa um worker; rever junto com a hospedagem definitiva (ADR-015).
