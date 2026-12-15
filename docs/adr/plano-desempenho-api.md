# Plano de implantação: desempenho da API do produto

**Status:** plano de trabalho para o mantenedor (responsável pela API), escrito em 09/12/2026; não altera ADR nem regra de negócio. D1 a D3 eram decisões pendentes na primeira versão do plano (PR #97), que trazia só as opções e uma sugestão; o mantenedor decidiu cada uma em 09/12/2026, item a item, e a escolha está na tabela "Decisões do mantenedor" e na seção de cada etapa.
**Situação em 09/12/2026:** etapas 1 (leitura em segundo plano) e 2 (pacote montado guardado, com D1 = manter os hashes) decididas e implementadas; etapa 3 descartada e D2 decidida (manter a validação completa); etapas 4 (gzip) e 5 (ETag) decididas e implementadas; D3 decidida (servir a versão anterior durante a troca) e implementada. Todos os itens do plano estão resolvidos.
**Diagnóstico:** [registro de 09/12/2026](../registros/desempenho-api-2026-12-09.md). A primeira requisição após iniciar a API leva ~11 a 13 s; três em paralelo, ~45 s cada; as seguintes, 120 a 190 ms cada.
**Front-end:** o que cabe à pessoa do front-end (juntar requisições iguais e revalidar pelo `ETag` no `api.ts`) está em F25 de [pendencias-implementacao-adr-019.md](pendencias-implementacao-adr-019.md).

## Objetivo

| Situação | Hoje | Meta |
| --- | --- | --- |
| Primeira requisição depois que `/saude` responde "pronto" | ~11 a 13 s | igual às seguintes |
| 3 requisições paralelas logo após iniciar | ~45 s cada | no máximo uma leitura do pacote (~11 s, ou ~5 s com a etapa 3), e uma só leitura por versão |
| Requisição com o pacote já lido | 120 a 190 ms | ≤ 50 ms com a conferência dos hashes (D1 mantida); poucos ms sem ela |
| Dimensão econômica pela rede | ~966 KiB | comprimida (gzip) |

Sem mudar o contrato da API (OpenAPI), as respostas nem a garantia da RN-ENT-01 (o consumo só da camada publicada), a conferência de integridade do pacote pelos hashes do `pacote.json` (ADR-014), RN-VPU-01 e RN-CFE-11. A etapa 5 acrescentou cabeçalhos (`ETag`, `Cache-Control`) e a resposta 304, sem mudar os esquemas.

## Etapas

### Etapa 1: carga única, com trava, ao iniciar a API (maior impacto)

Resolve as causas 1 e 2 do diagnóstico para quem abre o portal.

- **Trava:** um `threading.Lock` em `_observacoes_da_versao` (`api/services/dimensoes.py`), com conferência dupla: quem chega enquanto outra thread lê espera e reaproveita a leitura, em vez de ler o pacote de novo. A trava é de thread, e não do `asyncio`, porque as rotas são funções síncronas, que o FastAPI roda num pool de threads.
- **Leitura na partida, em segundo plano (decisão do mantenedor de 09/12/2026):** o `lifespan` de `api/main.py` começa a ler o pacote numa thread e a API aceita conexões na hora. Quem chega durante a leitura, inclusive `/saude`, espera a trava e usa a mesma leitura; assim, `/saude` só responde "pronto" com o pacote lido. Pacote inválido (`PublicacaoInvalida`) vai para o log, e `/saude` continua informando `publicacao_invalida`. Opção descartada: ler na partida com a API esperando a leitura terminar. Com um contêiner só e nada na frente da API (o ambiente do ADR-015 até haver a AWS), quem abrisse o portal durante a leitura veria erro; com a leitura em segundo plano, a pessoa espera e recebe os dados. Com balanceador, as duas funcionam, e a leitura em segundo plano prepara a D3.
- **Para o ADR da hospedagem de produção:** a verificação de saúde do serviço (balanceador ou orquestrador) deve usar `/saude` com tempo limite maior que a leitura do pacote (~5 a 13 s em 09/12/2026, com 155 mil observações), senão o contêiner novo é dado como doente enquanto lê.
- **Testes** (`backend/tests/test_carga_do_pacote.py`, citando RN-ENT-01 e RN-VPU-01): (a) 8 threads chamam `ler_pacote` ao mesmo tempo, com a leitura dos parquets trocada por uma que conta as chamadas e demora, e a leitura acontece uma vez; (b) com uma leitura de 1 s, a API sobe antes de ela terminar, e `/saude` espera e responde "pronto" sem ler de novo; (c) pacote inválido na partida não impede a API de subir, e `/saude` responde `publicacao_invalida`.
- **Situação:** feito em 09/12/2026. Com o pacote real, as 2 consultas da Home logo após a partida caíram de ~9,2 s para ~4,4 s; as consultas com o pacote lido ficaram em ~70 ms, sem mudança, porque esse custo é da etapa 2 ([registro](../registros/desempenho-api-etapa-1-2026-12-09.md)).

### Etapa 2: guardar o `Pacote` montado, por versão

Resolve a causa 3: o custo fixo por requisição (~150 ms no diagnóstico; ~52 ms medidos em 09/12/2026 neste computador, sendo ~38 ms de remontagem do `Pacote` e ~14 ms de conferência dos hashes).

**Decisão do mantenedor de 09/12/2026:** guardar o `Pacote` montado e manter a conferência dos hashes a cada requisição (D1, opção a).

- O cache (`_PACOTES` em `api/services/dimensoes.py`; desde a D3, o campo `em_vigor` de `_Memoria`) guarda o `Pacote` inteiro, com o índice `por_indicador`, o manifesto, a população e o `consumo_assistente.json`, e não só a lista de observações. A chave é a mesma de antes: pasta resolvida e conteúdo do `pacote.json`. A troca de versão limpa o cache, para ficar só a versão em vigor na memória, e a montagem passa pela trava da etapa 1.
- O `Pacote` é compartilhado entre requisições. As funções de consulta (`consultar`, `agregar_anos`, `_status`) criam listas novas e usam `model_copy`, sem alterar as do `Pacote` (conferido em 09/12/2026).
- A conferência dos hashes em `resolver_pacote` continua a cada requisição (D1). Ela ainda lê do disco os bytes de todos os arquivos da versão, inclusive os parquets, para recalcular o SHA-256 (~14 ms neste computador, ~45 ms no diagnóstico). O que a etapa 2 evita é convertê-los e validá-los de novo, e remontar o `Pacote`.
- `populacao.json`: a primeira versão do plano dizia que ele ficava fora da versão e sem hash, e previa pôr a data de modificação e o tamanho dele na chave. A premissa estava errada: `publicacao/pacote.py` (e a montagem, em `publicacao/montagem.py`) copia o `populacao.json` para `versoes/<versao>` e põe o SHA-256 dele nos arquivos que `resolver_pacote` confere. Ele já é conferido a cada requisição, como o resto, e a chave não precisa de mais nada. A leitura sem `pacote.json` é outro caso, um modo legado da Fase 1, sem hashes: é pequena e continua lida a cada requisição, sem cache. Como esse modo não ganhou cache, seu comportamento não mudou, e os testes dele (`backend/tests/api/test_api.py`, que usam `populacao.json` sem ponteiro) continuam valendo.
- **Testes** (`backend/tests/test_carga_do_pacote.py`): a segunda leitura devolve o mesmo objeto, sem converter os parquets nem validar o manifesto de novo, mas recalculando os hashes de todos os arquivos (D1); uma versão nova no ponteiro aparece na leitura seguinte, com o manifesto novo. A corrupção de um arquivo depois do cache continua dando 503 (`test_leitura_reaproveitada_confere_os_hashes`, já existente).
- **Situação:** feito em 09/12/2026. Com o pacote lido, a consulta da Home caiu de ~70 para ~35 ms, a página econômica de ~87 para ~54 ms e `/saude` de ~55 para ~19 ms ([registro](../registros/desempenho-api-etapa-2-2026-12-09.md)).

### Etapa 3: primeira leitura mais rápida (descartada)

**Decisão do mantenedor de 09/12/2026:** etapa descartada por falta de ganho medido; a API continua validando todas as observações (D2, opção a).

O plano previa duas opções: **3a**, validar cada parquet numa só chamada (`TypeAdapter(list[Observacao])`), e **3b**, conferir as regras de `conferir_valor` no polars e criar os objetos com `model_construct`. A medição de 09/12/2026 com o pacote real ([registro](../registros/desempenho-api-etapa-3-2026-12-09.md)) mostrou que nenhuma das duas acelera a leitura. O custo está em criar os 155 mil objetos (~2,8 s dos ~4,4 s), e não em validá-los: as regras de `conferir_valor` custam ~0,4 s, e criar os objetos sem validar (`model_construct`) foi até mais lento (~3,4 s). A 3a ficou dentro do ruído (3,28 contra 3,52 s e 2,88 contra 2,72 s), e o ganho de ~6,8 para ~5,2 s visto na sessão de diagnóstico não se reproduziu.

Depois das etapas 1 e 2, a leitura só pesa na partida, em segundo plano, e na troca de versão (D3). Um ganho real exigiria não criar os objetos: manter as observações em tabelas do polars e criá-los só para a resposta. Isso reescreveria a camada de serviços e não foi registrado como item; fica em "Fora deste plano".

### Etapa 4: compressão gzip

**Decisão do mantenedor de 09/12/2026:** compressão na própria API, com o `GZipMiddleware` do Starlette em `api/main.py`, nível 5, para respostas acima de 1 KB. Opções descartadas: o nível 9, padrão do Starlette, ~2 KB menor na página econômica com o dobro do processador (~19 contra ~10 ms); e deixar a compressão para a hospedagem de produção, porque não está conferido se o serviço da AWS comprimirá, e a homologação ficaria sem ela.

- **Por que não atrapalha** (conferido em 09/12/2026): comprimir custa ~10 ms na maior resposta do portal, e o Starlette comprime as respostas acima de 128 KiB numa thread à parte, sem travar as outras. O navegador, o `fetch` do front e o proxy do Vite descomprimem sozinhos, e o CSV baixado sai sem compressão. Quem não pede gzip recebe como antes. O ataque conhecido contra compressão (BREACH) depende de um segredo na resposta junto com texto do usuário e não se aplica a uma API pública sem login. Se um proxy entrar na frente da API, em geral ele não recomprime uma resposta já comprimida (não conferido para a AWS).
- **Testes** (`backend/tests/test_compressao.py`): com `Accept-Encoding: gzip`, o JSON e o CSV da dimensão vêm com `Content-Encoding: gzip` e, descomprimidos, iguais aos sem compressão; `/saude`, abaixo de 1 KB, vem sem compressão.
- **Situação:** feito em 09/12/2026. Com o pacote real: página econômica de 988.960 para 35.252 bytes (~49 para ~58 ms na mesma máquina); CFEM da Home de 154.548 para 9.636 bytes; CSV da CFEM de 103.788 para 2.846 bytes. O conteúdo descomprimido da página econômica é idêntico ao sem compressão (mesmo MD5).

### Etapa 5: revalidação barata pelo navegador

**Decisão do mantenedor de 09/12/2026:** `ETag` com `Cache-Control: no-cache`. O navegador guarda a resposta, mas sempre pergunta antes de usá-la; com o pacote igual, a API responde `304 Not Modified`, sem corpo, e um pacote novo aparece na hora. Opções descartadas: uma validade curta (o navegador nem perguntaria por alguns minutos, mas um pacote novo demoraria esse tempo para aparecer), descartar a etapa e adiá-la até o F25. A etapa complementa o F25 do front: o F25 cobre a navegação na mesma visita, e o `ETag` cobre recarregar a página e voltar depois, sem mudança no código do front.

- **Rotas:** as dimensões em JSON e CSV e a situação dos indicadores. `/saude` fica de fora, porque deve sempre refletir o estado atual.
- **Cálculo** (`api/controllers/dimensoes.py`): `ETag` fraco (`W/"..."`), resumo da versão do pacote, da rota, dos parâmetros e de um identificador gerado a cada partida da API. Esse identificador evita que, depois de um deploy que mude o formato da resposta, o navegador reaproveite a resposta antiga com o mesmo pacote; o custo é uma resposta inteira por consulta depois de cada reinício. Com várias instâncias, cada uma teria o seu `ETag`, o que só reduz o reaproveitamento.
- **Ordem:** os erros de filtro (404 e 422) saem antes do `ETag`, como antes. Depois, o pacote é lido com os hashes conferidos (D1) e, só então, o `ETag` é comparado: um arquivo corrompido dá 503, nunca 304. O mesmo pacote lido segue para `consultar` e `status_geral`, para não conferir os hashes duas vezes.
- **Contrato:** os esquemas não mudam. A rota de situação dos indicadores passou a declarar `response_model`, com o mesmo esquema, e a descrição da rota da dimensão cita o `ETag` (`docs/api/openapi-producao.yaml` atualizado).
- **Testes** (`backend/tests/test_etag.py`): 304 sem corpo com o mesmo `ETag` nas três rotas; `ETag` diferente para parâmetros diferentes; `ETag` novo e resposta inteira depois da troca de versão; 503, e não 304, com arquivo corrompido; 404 e 422 mantidos mesmo com `If-None-Match: *`.
- **Situação:** feito em 09/12/2026. Com o pacote real, na página econômica comprimida: resposta inteira ~60 ms e 35.252 bytes; repetição com o mesmo `ETag`, ~16 ms e 0 bytes.

Na revisão de 15/12/2026, o cálculo passou a preservar a ordem dos valores de um parâmetro repetido. Se essa ordem muda o valor usado pelo filtro, pode mudar a resposta. As rotas JSON e CSV conferem os indicadores obrigatórios da dimensão no manifesto antes de devolver 304. Um manifesto incompleto continua produzindo 503.

## Decisões do mantenedor

| # | Decisão | Opções | Sugestão da primeira versão | Escolha do mantenedor |
| --- | --- | --- | --- | --- |
| D1 | Conferência dos hashes a cada requisição | (a) manter, ~45 ms por requisição no diagnóstico; (b) conferir só quando o `pacote.json` muda (conteúdo, data de modificação e tamanho), confiando que a pasta `versoes/<versao>` é imutável | (a) nas etapas 1 e 2; reabrir (b) se os ~45 ms pesarem no servidor. Com (b), um arquivo alterado à mão dentro da versão passaria despercebido até a próxima troca de versão | **(a), em 09/12/2026**, junto com a etapa 2 |
| D2 | Revalidação das observações pela API | (a) manter o pydantic completo, com a etapa 3a; (b) conferir no polars (etapa 3b); (c) confiar na validação feita na publicação e conferir na API só hashes e esquema | (a). A publicação já valida o lote, mas a API é a última barreira antes do leitor, e a etapa 1 tira esse custo da frente do usuário | **(a), em 09/12/2026**, sem a etapa 3a, que não teve ganho medido |
| D3 | O que servir enquanto uma versão nova é lida | (a) quem chega espera a leitura (~11 s no diagnóstico); (b) servir a versão anterior até a nova estar pronta, lida numa thread à parte | (b), em PR separado e depois das etapas 1 e 2. A resposta já informa `versao_dados`, então o leitor nunca recebe dados misturados; o custo é a memória de duas versões durante a troca | **(b), em 09/12/2026**, e versão nova inválida responde 503; relação com a RN-ENT-01 na seção "D3", abaixo |

### D3: troca de versão com a API rodando

**Decisão do mantenedor de 09/12/2026:** quando o `pacote.json` passa a apontar para uma versão nova (o pacote entra por volume, ADR-015), a API continua servindo a versão anterior enquanto lê a nova em segundo plano, e troca quando a leitura termina. A versão anterior tem os hashes dela conferidos a cada requisição (D1), e a resposta traz a `versao_dados` dela, então nada sai misturado. Se a versão nova for inválida, a API passa a responder 503, e `/saude` informa `publicacao_invalida`, como antes: um ponteiro para um pacote inválido é erro de entrega que precisa aparecer (escolha do mantenedor, e não exigência de regra). Opções descartadas: esperar a leitura, como antes, e adiar até o ADR da hospedagem de produção. A outra variante, manter a anterior quando a nova é inválida, foi descartada por esconder o problema (`/saude` diria "pronto").

- **Relação com a RN-ENT-01:** a regra exige que o front-end, as exportações e o assistente consumam só a camada publicada, nunca a fonte externa; ela não diz qual versão publicada servir a cada instante. A versão anterior foi publicada (o ponteiro apontou para ela), é imutável (ADR-009, ADR-014), continua em `versoes/<versao>` depois da troca e tem os hashes conferidos a cada requisição contra a descrição com que foi carregada. Servi-la por alguns segundos depois da troca do ponteiro mantém o consumo dentro da camada publicada. O que a D3 muda é o momento em que a versão nova passa a valer: não ao trocar o ponteiro, mas quando a API termina de lê-la e conferi-la. Até lá, o `pacote.json` em disco e a `versao_dados` das respostas divergem, e quem quiser saber a versão servida deve olhar a `versao_dados` (ADR-014), e não o ponteiro.
- **Onde** (`api/services/dimensoes.py`): `_Memoria` guarda a versão em vigor, a leitura em andamento e as falhas; `_pacote_da_versao` decide entre devolver a versão em vigor, servir a anterior e começar a ler a nova, ou ler com a trava. `conferir_versao` (`api/repositories/publicacao.py`) confere os hashes de uma versão já conhecida.
- **Detalhes fixados na implementação, sem mudar a decisão:** (1) sem versão anterior (partida, ou pasta publicada diferente), a leitura é a da etapa 1: quem chega espera; (2) "anterior" só vale na mesma pasta publicada; (3) a falha da versão nova fica guardada, e as requisições respondem 503 na hora, sem reler o pacote inteiro a cada uma; uma nova tentativa acontece depois de 60 s (`NOVA_TENTATIVA_S`, valor proposto na implementação), para que um erro passageiro de disco não deixe a API em 503 até reiniciar; (4) a pasta da versão anterior continua no disco depois da troca, porque nem a publicação nem a extração apagam versões, e por isso os hashes dela podem ser conferidos.
- **Custo:** durante a troca, as duas versões ficam na memória (~720 MB com uma versão, medidos em 09/12/2026; o pico com duas é uma estimativa, de ~1,3 GB). Durante a leitura, as requisições ficam mais lentas (0,65 a 1,16 s no teste, contra ~35 ms), porque a leitura disputa o processador do mesmo processo Python (GIL); ninguém espera a leitura inteira, e ninguém recebe erro.
- **Testes:** `backend/tests/test_carga_do_pacote.py` (a anterior é servida sem espera durante a leitura de 1 s, com uma leitura por versão; anterior corrompida durante a troca dá 503; nova inválida dá 503 sem reler e, depois da nova tentativa, entra). Os testes que publicam duas versões na mesma pasta e consultam em seguida (`test_demo_contrato.py`, `test_siconfi.py`, `test_etag.py`) passaram a esperar a leitura da versão nova (`tests/apoio_api.py`). Cada teste começa com a memória da API limpa (`conftest.py`).
- **Situação:** feito em 09/12/2026. Numa cópia do pacote real, com uma versão nova posta no ponteiro, a API serviu a anterior por ~6 s e passou à nova sem erro ([registro](../registros/desempenho-api-d3-2026-12-09.md)).

Na revisão de 15/12/2026, a API passou a consultar o ponteiro ao concluir a montagem. A versão só entra em vigor se ainda estiver indicada para publicação. Se uma nova tentativa precisar montar o pacote, ela espera a montagem em andamento antes de prosseguir.

## Ordem e PRs

Cada PR sai da `develop` e volta para ela, com o CI do backend verde.

1. **PR A:** etapas 1, 2, 4 e 5, na branch `perf/api-carga-unica` (09/12/2026), empilhada sobre o PR #97 do plano. Mexem nos mesmos arquivos (`api/services/dimensoes.py` e `api/main.py`), e juntas resolvem o que o leitor sente.
2. **PR B:** etapa 3a. Descartada em 09/12/2026.
3. **D3**, decidida em 09/12/2026, entrou na mesma branch do PR A, que já tinha a leitura em segundo plano da etapa 1.

## Como medir

Antes e depois de cada PR, com o mesmo pacote do diagnóstico, usando as consultas que o portal faz. A dimensão econômica sem filtro devolve ~109 MB e leva ~4 s mesmo com o pacote lido (medido em 09/12/2026): não serve de medida do portal, que pede só os indicadores de que precisa (~989 KB na página econômica).

```
OBS_PUBLICADO_DIR=output/observatorio/publicado uv run --project backend uvicorn observatorio.api.main:app &
B=http://127.0.0.1:8000/api/v1/dimensoes/economica
# logo que a API aceitar conexões: as 2 consultas da Home, em paralelo
curl -s -o /dev/null -w "%{time_total}\n" "$B?periodicidade=anual&indicador=cfem_arrecadada&indicador=receita_cfem_declarada" & a=$!
curl -s -o /dev/null -w "%{time_total}\n" "$B?periodicidade=anual&indicador=despesa_funcao_liquidada&categoria=total" & b=$!
wait $a $b   # esperar só as consultas: um `wait` sem argumento esperaria também a API
curl -s -o /dev/null -w "%{time_total}\n" http://127.0.0.1:8000/saude
```

O resultado de cada medição vai para um registro novo em `docs/registros/`, sem alterar o de 09/12/2026.

## Fora deste plano

- Manter as observações em tabelas do polars e criar os objetos só para a resposta: único caminho medido com ganho real na leitura (etapa 3), mas reescreve a camada de serviços. Rever se o pacote crescer a ponto de a partida ou a troca de versão voltarem a pesar.
- Ler só os parquets pedidos em cada consulta, em vez do pacote inteiro: mudaria o modelo de leitura e a conferência do pacote como um todo, e a etapa 1 já tira esse custo da frente do leitor.
- Vários workers do uvicorn: cada um teria a própria cópia do pacote na memória, e a pré-carga se multiplicaria. O `Dockerfile` usa um worker; rever junto com a hospedagem definitiva (ADR-015).
