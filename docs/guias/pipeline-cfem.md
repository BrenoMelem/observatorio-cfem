# Pipeline da CFEM: da coleta à API

Como rodar a fatia da arrecadação da CFEM de ponta a ponta: o arquivo bruto da ANM entra, a API
entrega as observações validadas e a estimativa pela lei derivada delas (ver
[Estimativa pela lei](#estimativa-pela-lei-rn-cfe-25-e-rn-cfe-26)). O padrão que cada fonte segue está em
[padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md); o que cada execução encontrou fica
em [registros/](../registros/). Este guia não traz resultados datados. A CFEM recebida (distribuição da ANM) é
outra fonte, com guia próprio: [pipeline-cfem-recebida.md](pipeline-cfem-recebida.md).

## A cadeia em uma linha

```
ANM (CSV) → Release anm-* → fontes/ → modelo/ → validacao/ → publicacao/ → api/ → Swagger, CSV, demo
```

| Etapa | O que faz | Onde está | O que produz |
| --- | --- | --- | --- |
| 1. Arquivamento | A cada 4 horas guarda o CSV da ANM numa Release, com o relatório de diferenças entre edições | `backend/src/observatorio/fontes/arquivo_anm.py`, `.github/workflows/arquivar-anm.yml`, [arquivo-anm.md](arquivo-anm.md) | Release `anm-AAAA-MM-DD-HHMM` com `arrecadacao.csv.gz` |
| 2. Fonte | Lê o CSV (latin-1, vírgula decimal), confere as colunas, recorta os 12 municípios e converte cada linha em observação do modelo comum, com URL, data e SHA-256 do bruto | `backend/src/observatorio/fontes/cfem_arrecadacao.py` | `Lote` de observações |
| 3. Modelo | Os 14 campos da observação (RN-MOD-03), dinheiro em `Decimal`, ausente nunca vira zero | `backend/src/observatorio/modelo/` | contrato entre as etapas |
| 4. Validação | Soma as repetições integrais e as registra (RN-VPU-11), compara cada município/mês com a tabela oficial da ANM com tolerância zero (RN-CFE-12) e o total nacional com limite de 1% (RN-CFE-12); no ano aberto, marca os meses como provisórios (RN-CFE-06) | `backend/src/observatorio/validacao/cfem.py` | relatório de qualidade JSON e `aprovado` ou `reprovado` |
| 5. Publicação | Só com lote aprovado: grava parquet e manifestos numa versão imutável e troca o ponteiro `pacote.json` por último; reprovação conserva a versão anterior (RN-VPU-01, RN-VPU-03, ADR-014) | `backend/src/observatorio/publicacao/pacote.py` | `publicado/pacote.json` e `publicado/versoes/<hash>/` |
| 6. API | Lê só o pacote publicado (RN-ENT-01), confere os hashes e serve JSON, CSV e status | `backend/src/observatorio/api/` | rotas `/api/v1/...`, Swagger em `/docs` |

As etapas 2 a 5 rodam juntas pela linha de comando `observatorio.coleta`. No GitHub Actions, a etapa 1
roda a cada 4 horas (`arquivar-anm.yml`) e, quando a arrecadação mudou, chama as etapas 2 a 5 (`coletar-cfem.yml`, abaixo).

## Rodar

Comandos a partir da raiz do repositório, em Bash. No PowerShell, troque `export NOME=valor` por
`$env:NOME = "valor"`.

### 1. Obter o arquivo da Release mais recente

O download direto da ANM costuma falhar na verificação TLS (a cadeia do servidor está incompleta; ver
`OBS_ANM_CA` abaixo). A Release arquivada é a entrada reproduzível:

```bash
TAG=$(gh release list --limit 100 --json tagName -q '[.[] | select(.tagName | startswith("anm-"))][0].tagName')
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
gh release download "$TAG" --pattern arrecadacao.csv.gz --pattern autuacao.csv.gz --dir tmp/anm --clobber
```

`tmp/` e `output/` não são versionados.

### 2. Coletar, validar e publicar

```bash
export OBS_DATA_DIR=output/observatorio
export OBS_PUBLICADO_DIR=output/observatorio/publicado
uv run --project backend python -m observatorio.coleta cfem \
  --arquivo tmp/anm/arrecadacao.csv.gz \
  --origem "https://github.com/$REPO/releases/download/$TAG/arrecadacao.csv.gz" \
  --referencias data/referencia-cfem-mensal-anm.json \
  --referencias-nacionais data/referencia-cfem-nacional-anm.json \
  --evidencias data/evidencias-anm
```

A coleta lê o `.csv.gz` direto e calcula o SHA-256 do CSV descompactado, que identifica a edição da ANM
igual a um download direto. `--origem` registra no relatório de onde vieram os bytes (RN-FON-13); sem
ele, a origem registrada é a URL da ANM. Um CSV já descompactado também é aceito em `--arquivo`.

A saída é um resumo JSON com `situacao` (`aprovado` ou `reprovado`), a versão do pacote e o caminho
do relatório. O código de saída é 0 só quando o lote é aprovado. O relatório completo fica em
`$OBS_DATA_DIR/qualidade/cfem-<data>-<id>.json`.

Sem `--arquivo`, a coleta faz GET na ANM com User-Agent de navegador. Para isso, aponte
`OBS_ANM_CA` para o certificado intermediário versionado
(`scripts/cfem/certificados/sectigo-ov-r36.pem`); não desligue a verificação.

### 3. Subir a API

```bash
export OBS_CORS_ORIGENS=http://127.0.0.1:8765        # só se a demo for aberta
uv run --project backend uvicorn observatorio.api.main:app
```

| Endereço | O que mostra |
| --- | --- |
| `http://127.0.0.1:8000/saude` | `pronto`, `sem_publicacao` ou `publicacao_invalida` com o motivo |
| `http://127.0.0.1:8000/docs` | Swagger: as rotas, os filtros e os esquemas de resposta, com botão para testar |
| `http://127.0.0.1:8000/openapi.json` | a especificação OpenAPI gerada pela aplicação |
| `/api/v1/dimensoes/economica?indicador=cfem_arrecadada&periodicidade=anual` | CFEM anual (só anos com 12 meses validados) |
| `/api/v1/dimensoes/economica.csv?indicador=cfem_arrecadada&periodicidade=anual` | o mesmo recorte em CSV, com fonte, método e limitações em cada linha. Sem `indicador`, a dimensão econômica passa do limite de 25.000 linhas por resposta e a API responde 422 |
| `/api/v1/agregacoes/cfem_arrecadada` | total da RI por ano, participação e ranking; ver [agregacoes-cfem.md](agregacoes-cfem.md) |
| `/api/v1/indicadores/status` | situação de cada indicador do manifesto |

O contrato que o front consome é o Swagger gerado pela aplicação. A cópia versionada fica em
[../api/openapi-producao.yaml](../api/openapi-producao.yaml); `../api/openapi.yaml` é do protótipo
do laboratório e não descreve esta API. Um teste do backend falha quando a cópia diverge da API; depois
de mudar uma rota ou um esquema, regrave-a de dentro de `backend/` com
`uv run pytest tests/api/test_openapi.py --atualizar-openapi` e versione o arquivo junto.

### 4. Abrir a demo (opcional)

```bash
python -m http.server 8765 --directory backend/demo
```

Abra `http://127.0.0.1:8765/grafico-cfem.html?api=http://127.0.0.1:8000`, trocando o valor de `api` pelo
endereço da API. Sem `?api=`, a demo usa o último endereço consultado naquele navegador ou o padrão
`http://127.0.0.1:8000`. A origem da demo precisa estar em `OBS_CORS_ORIGENS`. A demo é separada do
front oficial e serve para conferir a cadeia no navegador.

### Com Docker

O `docker compose` sobe a API com o pacote montado só para leitura a partir de `OBS_PUBLICADO_HOST`
(ver [backend/README.md](../../backend/README.md)). O contêiner roda com UID 1000, sem root, e não grava
no pacote; a coleta continua sendo rodada fora dele.

```bash
cp backend/.env.example .env      # defina POSTGRES_PASSWORD; ajuste OBS_API_PORTA e OBS_CORS_ORIGENS
docker compose up -d --build
```

`OBS_API_PORTA` escolhe a porta do computador (padrão 8000; use outra se ela estiver ocupada) e
`OBS_CORS_ORIGENS` libera a demo ou o front. Crie a pasta do pacote antes de subir o contêiner: se ela
não existir, o Docker a cria com dono root no Linux, e a coleta seguinte falha por falta de permissão
(o relatório diz qual pasta e o que fazer).

## Atualizar as referências oficiais

A validação compara a arrecadação com duas tabelas da ANM, independentes do CSV: a do Pará por município
e mês (`arrecadacao_cfem_muni.aspx`) e a do Brasil por estado, cujo rodapé dá o total nacional
(`arrecadacao_cfem_ano.aspx`). As páginas capturadas ficam em `data/evidencias-anm/`, com o HTML original
comprimido, e as referências em `data/referencia-cfem-mensal-anm.json` e
`data/referencia-cfem-nacional-anm.json`.

```bash
OBS_ANM_CA=scripts/cfem/certificados/sectigo-ov-r36.pem \
uv run --project backend python -m observatorio.referencias \
  --pasta data/evidencias-anm \
  --mensal data/referencia-cfem-mensal-anm.json \
  --nacional data/referencia-cfem-nacional-anm.json \
  --resumo tmp/resumo-referencias.md
```

- Captura cada ano de 2004 até o corrente. 2003 fica de fora, porque o arquivo da ANM não tem janeiro a
  abril no país inteiro.
- Um ano cujos valores não mudaram fica como está, com a captura, a data e o SHA-256 antigos. O HTML da
  ANM muda a cada requisição, e regravá-lo sem mudança de valor só geraria ruído.
- Um ano com mês novo, valor revisto ou célula removida ganha captura e referência novas, e o resumo lista
  cada diferença.
- No ano corrente entram só os meses já fechados, e o total nacional só existe para ano fechado.
- O SHA-256 de cada referência é o do HTML, e não o do `.html.gz`. Em cada linha, a soma dos meses tem de
  fechar com o total da tabela, senão a captura falha.

O workflow `.github/workflows/atualizar-referencias-anm.yml` roda isso no dia 5 de cada mês, às 09:00 UTC,
ou à mão. Quando algo muda, ele valida a arrecadação com a referência nova sem publicar e abre um PR para
a `develop` com as capturas, os JSON, o resumo e o resultado da validação. A referência nova só passa a
valer para a coleta diária depois do merge. Valor revisto pela ANM merece atenção na revisão. Falha na
captura abre a issue "Atualização das referências da ANM falhou". Um PR aberto por workflow não dispara o
CI sozinho: o GitHub pede que alguém com acesso de escrita aprove a execução na página do PR.

### Captura fora do GitHub (enquanto não há runner próprio)

A ANM Extra (`sistemas.anm.gov.br`) não aceita conexão dos runners do GitHub Actions: a conexão TCP não
abre, enquanto o `dadosabertos.anm.gov.br`, usado pelo arquivamento, responde normalmente (teste de
08/12/2026, [registro](../registros/workflows-e-referencias-2026-12-08.md)). Por isso o workflow acima
falha e comenta a issue "Atualização das referências da ANM falhou" (#73). Até haver um runner próprio
no Brasil ([ADR-011](../adr/ADR-011-execucao-e-agendamento-das-coletas.md), nota de 08/12/2026), a
captura mensal é feita à mão, num computador no Brasil, a partir do dia 5:

```bash
git switch -c data/referencias-anm-AAAA-MM-DD origin/develop
uv run --project backend python -m observatorio.referencias \
  --pasta data/evidencias-anm \
  --mensal data/referencia-cfem-mensal-anm.json \
  --nacional data/referencia-cfem-nacional-anm.json \
  --resumo tmp/resumo-referencias.md
```

Se algo mudou (`"situacao": "mudou"`), valide a arrecadação da Release `anm-*` mais recente com a
referência nova, sem publicar, como faz o workflow (`python -m observatorio.coleta cfem --arquivo
.../arrecadacao.csv.gz --referencias ... --referencias-nacionais ... --evidencias data/evidencias-anm`,
com `OBS_DATA_DIR` e `OBS_PUBLICADO_DIR` numa pasta temporária). Depois faça o commit de `data/`
(`data(cfem): referências oficiais da ANM capturadas em DD/MM/AAAA`) e abra o PR para a `develop` com o
resumo e o resultado da validação, como em #84. Sem mudança, não há PR. A coleta diária da CFEM reprova
a edição nova enquanto a referência estiver atrasada em relação a uma revisão da ANM (foi o caso da #69).

O script de laboratório `scripts/cfem/referencias_anm.py` gerou a primeira versão (registro de
25/11/2026) e continua disponível para experimentos.

## Ano aberto (RN-CFE-06)

No último ano do arquivo, enquanto os 12 meses não tiverem volume suficiente (ao menos 50% da mediana de
registros por mês dos anos anteriores, exceção de 08/11/2026 da RN-CFE-06), o ano está aberto:

- mês conferido ao centavo com a tabela oficial sai como **provisório**, sem total anual;
- mês abaixo do volume, que a ANM ainda está lançando, fica fora da publicação, listado em
  `aguardando_volume` no relatório, sem reprovar o lote;
- meses posteriores ao último mês com registro ainda não aconteceram e não contam como ausentes.

A demo desenha os meses provisórios com linha pontilhada.

## Arrecadação por substância e titular (RN-CFE-28)

A mesma coleta publica `cfem_arrecadada_detalhada`: a arrecadação de cada município da RI e mês aberta por substância
agrupada (sem `MINÉRIO DE`) e titular, nos campos `substancia`, `titular_id` e `titular_nome` (RN-MOD-03, exceção de
23/12/2026).

- **Conferência:** só sai o município e mês publicado em `cfem_arrecadada`, e só se a soma do detalhe fechar ao
  centavo com ele. O que não fecha vai para `cfem_detalhada.fora_da_publicacao`, no relatório de qualidade.
- **Nome do titular:** passe `--autuacao tmp/anm/autuacao.csv.gz`. Sem a opção, os titulares saem só com o CNPJ. O
  workflow sempre a passa. O relatório registra o SHA-256 do arquivo e quantos CNPJs têm nome. Os nomes só são
  atualizados quando a arrecadação é coletada de novo.
- **Total anual:** por substância e titular, quando o município tem os 12 meses validados. Quem não pagou num mês não
  torna o ano incompleto.
- **Correção na fonte:** se a ANM corrigir o CNPJ ou a substância de um registro antigo, a publicação segue; se um
  município e mês já publicado sumir, ela para (RN-VPU-02).

## Médias por município da RI, do Pará e do Brasil (RN-CFE-27)

A mesma coleta publica as médias nos níveis `RI`, `estado` (Pará) e `pais` (Brasil):

- **`cfem_arrecadada_media`:** a do ano. No ano em aberto, só os meses fechados, até `mes_referencia`, como provisória.
- **`cfem_arrecadada_media_acumulada`:** a da soma de janeiro até o mês do campo `mes`. Serve para comparar o mesmo período entre os anos. Os meses não se somam.
- **`cfem_cota_municipal_media`:** a da cota do município produtor pela lei do ano (65% até 2017, 60% desde 2018). É estimativa, não repasse.
- **`cfem_cota_municipal_regra_atual_media`:** a mesma cota com 60% em todos os anos (simulação).

- **`cfem_arrecadada_media_periodo`:** a de vários anos somados. `ano` é o último, e o primeiro vem na `categoria`, depois do denominador (`com_registro.2015`). Há uma linha para cada par de anos.
- **`cfem_arrecadada_media_substancia`:** a do ano, por substância (`com_registro.FERRO`), com o nome agrupado como na RN-CFE-28. Só as substâncias com registro em algum dos 12 municípios.

As duas da cota também têm as versões `_acumulada` e `_periodo`.

| `categoria` | Denominador |
| --- | --- |
| `com_registro` | municípios com CFEM no período |
| `todos` | 12 na RI, 144 no Pará, 5.570 no Brasil |
| `com_registro_sem_foco` | com registro, sem Parauapebas e Canaã dos Carajás |
| `todos_sem_foco` | todos, sem Parauapebas e Canaã dos Carajás |

- **Conferência:** o numerador do ano fechado é comparado com a tabela da ANM por estado, em 1%. No Brasil, o ano que não confere fica fora; no Pará, sai marcado no campo `conferencia`. O ano em aberto desses dois sai como "sem referência". Na RI, a média é conferida quando a soma do arquivo iguala a da `cfem_arrecadada` publicada; se incluir valor sem conferência, sai como "sem referência".
- **Conferência do período:** só sai se todos os anos dele saem, e leva a pior marca entre eles. O denominador é contado no arquivo: cada município entra uma vez, mesmo com registro em vários anos.
- **Conferência por substância:** sai como "sem referência", porque nenhuma tabela da ANM por substância foi capturada. Na RI, o ano só sai se a soma das substâncias fechar com o total publicado.
- **Relatório:** a seção `cfem_medias` traz o numerador e os denominadores de cada ano, o que ficou fora e a soma das linhas sem município identificado.
- **Consulta:** `/api/v1/dimensoes/economica?indicador=cfem_arrecadada_media&categoria=com_registro`.

### Mineradores do Pará (RN-TER-09)

As mesmas médias saem para os 8 mineradores do Pará, sem Parauapebas e Canaã dos Carajás, em nove indicadores próprios: `cfem_arrecadada_media_maiores_mineradores_para`, `cfem_cota_municipal_media_maiores_mineradores_para` e `cfem_cota_municipal_regra_atual_media_maiores_mineradores_para`, cada um também com `_acumulada` e `_periodo`.

- **Lista:** fixa, em `MINERADORES_DO_PARA` (`modelo/territorios.py`), o único lugar em que ela está. Mudá-la muda também os mineradores da RI (`GRUPOS_DA_RI`); o texto do `metodo` no manifesto é editado à mão.
- **Nível:** `grupo`, com `grupo` = `maiores_mineradores_para`. A `categoria` é `com_registro` ou `todos` (8).
- **Início:** 2013 (`ANO_INICIAL_MINERADORES`, em `validacao/cfem_medias.py`).
- **Conferência:** no ano fechado, a soma dos 8 é comparada, em 1%, com a tabela da ANM do Pará por município, a mesma captura das referências mensais. Só informa, como na média do Pará.
- **Relatório:** as linhas de `cfem_medias.bases` com `territorio_id` = `maiores_mineradores_para`.

## Posição no ranking do Pará e do Brasil (RN-ENT-01)

- **`cfem_arrecadada_posicao`:** a posição de cada um dos 12 no ano. A `categoria` diz o ranking, `para` ou `brasil`. Empate tem a mesma posição (1, 1, 3).
- **`cfem_arrecadada_municipios_no_ranking`:** quantos municípios têm registro no ano, no nível `estado` ou `pais`.
- **Ausência:** município sem registro no ano não tem posição. Os outros municípios do Pará e do Brasil não são publicados.
- **Ano em aberto:** só os meses fechados, até `mes_referencia`, como provisória (RN-CFE-06).
- **Conferência no Pará:** a posição dos 12 e o tamanho do ranking são refeitos com a tabela da ANM por município, guardada em `data/evidencias-anm`. O ano que diverge, ou sem a tabela, não sai. O ano aberto sai como "sem referência".
- **Conferência no Brasil:** só sai o ano em que o total nacional confere com a ANM. A ordem dos municípios sai como "sem referência", porque nenhuma tabela capturada traz os de todo o país.
- **Relatório:** seção `cfem_posicao`.
- **Consulta:** `/api/v1/dimensoes/economica?indicador=cfem_arrecadada_posicao&categoria=brasil`.

## Estimativa pela lei (RN-CFE-25 e RN-CFE-26)

A mesma coleta publica, no mesmo pacote parcial (`fonte-cfem-*`), dois indicadores derivados da arrecadação
aprovada, sem workflow nem fonte própria: a estimativa usa o arquivo nacional que a coleta já lê e só existe
sobre a arrecadação aprovada.

| Indicador | Repartição | Rótulo |
| --- | --- | --- |
| `cfem_estimada` (série padrão) | a lei vigente no ano: até 2017 (o ano inteiro, exceção 1 de RN-CFE-25), 65% município, 23% estado e 12% União (DNPM 9,8, FNDCT 2, Ibama 0,2 pontos); desde 2018, 60% município, 15% estado, 15% afetados e 10% União (ANM 7, FNDCT 1, CETEM 1,8, Ibama 0,2) | estimativa pela lei, calculada pelo observatório a partir da CFEM arrecadada |
| `cfem_estimada_regra_atual` | a de 2018 em todos os anos | simulação: a regra atual (Lei 13.540/2017) aplicada também aos anos anteriores a 2018 |

- **Recorte:** por município da RI e mês, para cada mês publicado da CFEM arrecadada, com o mesmo estado de
  validação (provisório no ano aberto). Por ano, o Pará (`nivel_territorial` = `estado`, `territorio_id` 15) e o
  Brasil (`pais`, `territorio_id` 1), a partir da soma do arquivo nacional, só em ano fechado (sem mês ausente no
  arquivo e fora do ano aberto).
- **Categorias:** `municipio`, `estado`, `afetados` (desde 2018; na simulação, em todos os anos) e `uniao`, e as
  parcelas da União (`uniao.anm`, `uniao.fndct`, `uniao.cetem`, `uniao.ibama` desde 2018; `uniao.dnpm`,
  `uniao.fndct`, `uniao.ibama` até 2017). O campo `fonte` cita a lei do ano; a categoria `afetados` leva no
  `aviso` a ressalva da exceção 2 de RN-CFE-25.
- **Arredondamento:** cada parcela é a base vezes o percentual em decimal exato, arredondada ao centavo, metade
  para cima (RN-CFE-11), uma a uma e sem ajuste. A soma dos destinos pode diferir da base, e a das parcelas da
  União da cota da União, em até 2 centavos; o relatório conta esses meses. Parcela menor que meio centavo sai
  como zero, com aviso.
- **Conferência da base dos totais (RN-CFE-12, RN-VPU-07):** a soma do Brasil é comparada com o rodapé da tabela
  da ANM por estado (`data/referencia-cfem-nacional-anm.json`) em modo trava: ano sem referência ou com diferença
  acima de 1% fica fora, com o motivo no relatório. A soma do Pará é comparada com a linha do Pará da mesma
  tabela, lida da captura `data/evidencias-anm/anm-brasil-AAAA.html.gz` (a mesma do total nacional, com o SHA-256
  já conferido), em modo informativo: tudo é publicado, com `conferencia` = `conferido`, `divergente` ou
  `sem referência`. Não há arquivo de referência novo: a atualização mensal das referências já recaptura essa
  página.
- **Relatório:** a seção `cfem_estimada` do relatório de qualidade da CFEM traz as contagens, as diferenças de
  arredondamento, a conferência de cada total (base, referência, diferença, percentual, documento) e o que ficou
  fora; a saída da linha de comando traz um resumo em `cfem_estimada`.

A estimativa é análise derivada (RN-IND-05) e nunca se soma à CFEM recebida (`cfem_recebida`), que continua
sendo a medida do que o ente recebeu. Na API, as duas séries ficam na dimensão econômica; o total anual por
município só sai com os 12 meses validados, e o filtro de município esconde os totais do Pará e do Brasil.

## Coleta no GitHub Actions

`.github/workflows/coletar-cfem.yml` (ADR-011) não tem agendamento próprio desde 05/12/2026: `arquivar-anm.yml`
o chama (`workflow_call`) logo depois de arquivar uma edição em que a arrecadação mudou. Também pode ser
disparado à mão (`workflow_dispatch`, com a opção `forcar`):

1. Escolhe a Release `anm-*` mais recente. Se o último pacote parcial da CFEM (`fonte-cfem-*`; na falta dele, `pacote-cfem-*`) já cita essa edição, termina sem fazer nada.
2. Baixa `arrecadacao.csv.gz` dessa Release e o pacote parcial anterior da CFEM (`publicado.tar.gz` da última
   Release `fonte-cfem-*`; na falta dela, do antigo `pacote-cfem-*`), para a publicação conferir que a série não
   encolheu.
3. Roda a coleta com `--origem` apontando para a Release e guarda o relatório de qualidade como artefato
   `qualidade-cfem` da execução.
4. Lote aprovado: cria a Release `fonte-cfem-AAAA-MM-DD-HHMM` com o pacote parcial da CFEM (`publicado.tar.gz`)
   e `qualidade-cfem.json`, sem marcá-la como Latest, e chama `publicar-pacote.yml`, que junta o último parcial
   de cada fonte no pacote servido pela API (Release `pacote-AAAA-MM-DD-HHMM`, ADR-015; decisão de 25/11/2026).
   Como o pacote chega à hospedagem fica para o ADR do serviço da AWS.
5. Falha ou reprovação: abre a issue "Coleta da CFEM falhou" com os erros do relatório, ou comenta na que
   já estiver aberta. A publicação anterior continua valendo (RN-VPU-03).

Para servir um pacote da Release na máquina local:

```bash
gh release download <tag pacote-AAAA-MM-DD-HHMM> --pattern publicado.tar.gz --dir tmp
mkdir -p output/observatorio/publicado && tar -xzf tmp/publicado.tar.gz -C output/observatorio/publicado
```

O agendamento do arquivamento só vale depois que o arquivo chega à branch padrão do repositório (`main`): o
GitHub roda `schedule` e lista `workflow_dispatch` só a partir dela. Uma Release criada por um workflow com o
`GITHUB_TOKEN` não dispara outro workflow; por isso o arquivamento chama a coleta por `workflow_call`, em vez
de a coleta esperar o evento da Release. Até 05/12/2026 a coleta era agendada todo dia às 05:30 UTC e
conferia se havia edição nova, o que atrasava a publicação em até um dia.

## Variáveis de ambiente

Todas são lidas só em `backend/src/observatorio/config.py` (ADR-017).

| Variável | Padrão | Para quê |
| --- | --- | --- |
| `OBS_DATA_DIR` | `output/observatorio` | bruto e relatórios de qualidade |
| `OBS_PUBLICADO_DIR` | `output/observatorio/publicado` | pacote publicado, lido pela API |
| `OBS_MANIFESTO` | `data/indicadores.json` | manifesto de indicadores copiado para o pacote |
| `OBS_ANM_CA` | vazio | certificado intermediário para o GET direto na ANM |
| `OBS_CORS_ORIGENS` | vazio | origens aceitas pela API, separadas por vírgula |

## Limites conhecidos

- Só é publicada a observação conferida ao centavo com a tabela oficial da ANM. 2003 fica de fora (o
  arquivo não tem janeiro a abril no país inteiro); no ano aberto, os meses saem provisórios e os que
  ainda estão sendo lançados ficam de fora (ver "Ano aberto").
  Ausência de publicação não significa arrecadação zero (RN-CFE-07, RN-CFE-09).
- A edição do CSV muda quando a ANM republica o arquivo; o SHA-256 do bruto fica no relatório e a
  Release identifica a edição.
- As pendências abertas e a recomendação para cada uma estão no registro mais recente da fatia em
  [registros/](../registros/).
