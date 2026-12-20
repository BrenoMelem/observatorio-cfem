# Pipeline da CFEM recebida: da distribuição da ANM à API

Como rodar o indicador `cfem_recebida` (RN-CFE-10, decisões do mantenedor de 19 e 20/12/2026): o arquivo de
distribuição da ANM entra, a API entrega a CFEM recebida por município, mês e categoria. É uma fonte própria,
separada da arrecadação ([pipeline-cfem.md](pipeline-cfem.md)), para que um arquivo de distribuição bloqueado não
segure a publicação da arrecadação. O padrão das fontes está em
[padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md); o que cada execução encontrou fica em
[registros/](../registros/). Este guia não traz resultados datados.

## O que é publicado

| Campo | Valor |
| --- | --- |
| Indicador | `cfem_recebida`, mensal, em `BRL nominal`, nível município (os 12 da RI), dimensão `economica` |
| `categoria` `produtor` | o tipo `Produtor` do arquivo: a CFEM recebida da RN-CFE-10 |
| `categoria` `afetado` | a soma dos subtipos de `Afetado` (2019 a 2022: estrutura de mineração, ferrovias, dutovias, operações portuárias e perda) |
| Fora | a modalidade `-` (só estados) e os demais municípios |

As duas categorias nunca se somam: não há total de categorias, e quem consome filtra por `categoria`.

| Categoria | Modo de conferência (RN-VPU-07) | O que acontece |
| --- | --- | --- |
| `produtor` | trava | cada município e mês confere com zero centavos com a tabela da ANM por município e mês do Pará (`distribuicao_cfem_muni.aspx`). O que diverge, ou não tem célula na página, fica fora com o motivo no relatório, sem reprovar o lote. O total nacional do tipo `Produtor` de cada ano fechado com referência municipal é comparado com a coluna Município da tabela nacional (`distribuicao_cfem.aspx`): diferença acima de 1% reprova o lote (RN-CFE-12). 2025 fica fora desse controle (RN-CFE-08). |
| `afetado` | sem referência | publicado com `conferencia` = `sem referência`; o relatório registra que a categoria não teve referência externa |

Calendário e zeros:

- **Ano aberto (RN-CFE-06):** os mesmos critérios da arrecadação. No último ano do arquivo, o mês com ao menos 50% da
  mediana de registros por mês dos anos anteriores sai `provisório`; o mês abaixo disso fica em `aguardando_volume`.
  Linhas com valor zero não contam como registro (RN-CFE-07, exceção de 19/12/2026).
- **Zeros (RN-CFE-07):** o mês de um município só com linhas zeradas sai como `zero real`. No `produtor`, confere com a
  página quando o ano foi capturado e a célula está vazia.
- **Ausência:** município sem linha no mês não tem linha publicada (ausente, nunca zero), como na arrecadação; o
  relatório lista os casos em `ausencias_municipais_produtor`.
- **2022 e 2023 (RN-CFE-08):** saem como vêm, com o `aviso` "mês do lançamento no arquivo da ANM, não o da
  competência: em 2022 tudo aparece em janeiro; em 2023 faltam meses e outubro reúne duas remessas". Sem total anual.
- **2025 (RN-CFE-08):** julho falta no arquivo e na página. Na periodicidade anual, o total de 2025 sai com os 11
  meses e o `aviso` de total incompleto. Se a ANM publicar julho, o total passa a ter 12 meses e a marca sai.
- **Total anual (RN-CFE-05):** a API soma por município, ano e categoria, só com os 12 meses validados (11 em 2025).
- **Repetições (RN-VPU-11):** linha igual em todas as colunas é somada e contada em `duplicatas`; linhas iguais salvo
  `NúmeroDeDistribuição` e `DataCriacao` são remessas diferentes e só aparecem em `repeticoes_entre_remessas`.
- **Truncamento (RN-VPU-02, exceção 3):** em ano encerrado, queda de mais de 2% no total nacional (todas as linhas do
  arquivo) em relação à versão publicada, ou perda de registros (sem contar zeros) de algum dos 12 municípios, reprova
  o lote e preserva a publicação anterior (RN-VPU-03).

## Referências da ANM (capturadas à mão)

A ANM Extra não aceita conexão do GitHub Actions (ADR-011, nota de 08/12/2026). As páginas da distribuição são
capturadas à mão todo mês, junto com as da arrecadação, num computador no Brasil:

```bash
git switch -c data/referencias-anm-AAAA-MM-DD origin/develop
OBS_ANM_CA=scripts/cfem/certificados/sectigo-ov-r36.pem \
uv run --project backend python -m observatorio.referencias \
  --pasta data/evidencias-anm \
  --mensal data/referencia-cfem-mensal-anm.json \
  --nacional data/referencia-cfem-nacional-anm.json \
  --distribuicao-mensal data/referencia-cfem-recebida-mensal-anm.json \
  --distribuicao-nacional data/referencia-cfem-recebida-nacional-anm.json \
  --resumo tmp/resumo-referencias.md
```

- Cada par (arrecadação ou distribuição) pode ser pedido sozinho; o arquivo de referência que ainda não existe começa
  vazio (primeira captura).
- A página municipal da distribuição (`anm-distribuicao-pa-AAAA.html.gz`) é capturada de 2008 em diante: em 2007 o
  arquivo da ANM fica 7% abaixo da página nacional (nota de evidência de 19/12/2026 em RN-CFE-10) e o controle de
  RN-CFE-12 reprovaria o lote. 2007 fica, por isso, sem referência e fora da publicação do `produtor`.
- A página nacional é uma só, com todos os anos (`anm-distribuicao-brasil.html.gz`). Os totais dos anos fechados são
  comparados juntos: qualquer mudança regrava a captura e todas as referências nacionais da distribuição.
- Como na arrecadação, um ano cujos valores não mudaram fica com a captura, a data e o SHA-256 antigos; o SHA-256 é o do
  HTML, não o do `.html.gz`; no ano corrente entram só os meses fechados.
- O total de cada linha da página é a soma dos valores sem arredondar: a leitura aceita meio centavo por mês de
  diferença entre a soma das células e o total, só para conferir o layout. A conferência com o arquivo continua com
  zero centavos, célula a célula.

Revise o resumo, valide a CFEM recebida com a referência nova sem publicar (o comando abaixo, com `OBS_DATA_DIR` e
`OBS_PUBLICADO_DIR` numa pasta temporária) e abra o PR para a `develop` com `data/`. Enquanto os dois arquivos
`data/referencia-cfem-recebida-*.json` não existirem na branch, o workflow de coleta termina com um aviso, sem
publicar nada.

## Rodar

Da raiz, com o `distribuicao.csv.gz` da Release `anm-*` mais recente:

```bash
TAG=$(gh release list --limit 100 --json tagName -q '[.[] | select(.tagName | startswith("anm-"))][0].tagName')
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
gh release download "$TAG" --pattern distribuicao.csv.gz --dir tmp/anm --clobber
export OBS_DATA_DIR=output/observatorio
export OBS_PUBLICADO_DIR=output/observatorio/publicado
uv run --project backend python -m observatorio.coleta cfem-recebida \
  --arquivo tmp/anm/distribuicao.csv.gz \
  --origem "https://github.com/$REPO/releases/download/$TAG/distribuicao.csv.gz" \
  --referencias data/referencia-cfem-recebida-mensal-anm.json \
  --referencias-nacionais data/referencia-cfem-recebida-nacional-anm.json \
  --evidencias data/evidencias-anm
```

- `--arquivo` é obrigatório (a Release é a entrada reproduzível); aceita o `.csv.gz` ou o CSV, e o SHA-256 registrado
  é sempre o do CSV.
- `--somente-se-mudou` termina em `sem_mudanca` se o SHA-256 do CSV e o das referências são os do relatório
  publicado (RN-TMP-02).
- A saída é um resumo JSON com `situacao`, `publicadas` por categoria, `fora_por_motivo` e a versão do pacote. O
  relatório completo fica em `$OBS_DATA_DIR/qualidade/cfem-recebida-<data>-<id>.json`, e o do pacote publicado em
  `qualidade-cfem-recebida.json`. O código de saída é 0 só com `aprovado` ou `sem_mudanca`.

A API e o CSV são os da arrecadação ([pipeline-cfem.md](pipeline-cfem.md), passo 3):
`/api/v1/dimensoes/economica?indicador=cfem_recebida&categoria=produtor` e, para os totais,
`&periodicidade=anual`.

## Coleta no GitHub Actions

`.github/workflows/coletar-cfem-recebida.yml` não tem agenda própria:

- `arquivar-anm.yml` o chama (`workflow_call`) quando a distribuição muda (saída `distribuicao_mudou` de
  `observatorio.arquivamento`);
- um push na `main` que mude `data/referencia-cfem-recebida-*.json` o dispara, para a referência nova valer logo;
- também roda à mão (`workflow_dispatch`, com `forcar`).

Ele parte do último pacote parcial da própria fonte (`fonte-cfem-recebida-*`), roda a coleta com
`--somente-se-mudou` e, com lote aprovado, cria a Release `fonte-cfem-recebida-AAAA-MM-DD-HHMM` (nunca Latest) com
`publicado.tar.gz` e `qualidade-cfem-recebida.json` e chama `publicar-pacote.yml`, que junta a fonte às demais.
Falha ou reprovação abre a issue "Coleta da CFEM recebida falhou", ou comenta na aberta; a publicação anterior
continua valendo (RN-VPU-03). As tags são `fonte-<fonte>-AAAA-...`: os workflows reconhecem a fonte pelo dígito
depois do nome, para `fonte-cfem-*` não pegar `fonte-cfem-recebida-*`.

## Limites conhecidos

- Só o `produtor` conferido ao centavo é publicado; ano sem captura da página fica fora. O `afetado` não tem
  conferência externa.
- A página da ANM vem do mesmo banco do arquivo e repete o seu calendário (RN-CFE-12): ela não corrige 2022, 2023 nem
  julho de 2025.
- A leitura `fontes/anm_distribuicao.py`, que classifica produtores e não produtores nas médias da CFEM declarada
  (RN-CFE-24), continua separada e não usa este indicador.
