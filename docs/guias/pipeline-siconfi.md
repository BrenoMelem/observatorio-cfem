# Pipeline do SICONFI: despesa por função e CFEM declarada, da coleta à API

Como rodar a despesa por função do SICONFI de ponta a ponta: a API do Tesouro entra, a API do observatório entrega as observações conferidas. O padrão que cada fonte segue está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md); o que cada execução encontrou fica em [registros/](../registros/). Este guia não traz resultados datados.

## O que é publicado

Três indicadores, um por estágio da despesa: `despesa_funcao_empenhada`, `despesa_funcao_liquidada` e `despesa_funcao_paga` (RN-FNT-04). Cada observação é um município, um exercício e uma categoria:

| `categoria` | O que é | Exemplo de `categoria_nome` |
| --- | --- | --- |
| `total` | Despesas exceto intraorçamentárias | Despesas Exceto Intraorçamentárias |
| `FF` | Função | Educação (`12`) |
| `FF.SSS` | Subfunção | Ensino Fundamental (`12.361`) |
| `FF.demais` | Subfunções que a DCA agrupa | Demais Subfunções |

Na mesma coleta saem sete indicadores da **CFEM declarada pelo município** (RN-CFE-24, revisão de 28/11/2026), de 2019 em diante: `receita_cfem_declarada` (anual, sem categoria) e, por estágio, `despesa_cfem_<estágio>` e `despesa_nao_cfem_<estágio>`, com as categorias `total`, `FF`, `FF.SSS` e `sem_funcao` (linha da MSC sem função). Com e sem fonte CFEM somam o total da MSC do estágio; a MSC não agrupa subfunções em "Demais", então as categorias não são as mesmas da DCA. Ver a seção [CFEM declarada](#cfem-declarada-pelo-município).

Os níveis estão na mesma série. Some só categorias do mesmo nível: função com subfunção conta duas vezes. Os campos `categoria` e `categoria_nome` são a exceção de 25/11/2026 da RN-MOD-03.

## A cadeia

```
API do SICONFI → fontes/siconfi.py → validacao/siconfi.py → publicacao/ → api/ → Swagger, CSV
```

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Para os 12 municípios, de 2013 ao ano corrente (RN-TMP-01), baixa a DCA Anexo I-E, o RREO Anexo 2 do 6º bimestre, a MSC de dezembro e o extrato de entregas, lendo todas as páginas. Guarda cada resposta comprimida, com o SHA-256 do corpo, e um `indice.json` (RN-FON-13, RN-TMP-18). Confere as chaves de cada linha e falha em layout novo (RN-VPU-04). Converte a DCA em observações com `Decimal`; a edição de cada observação é o status e a data da entrega da DCA (RN-TMP-04) | `backend/src/observatorio/fontes/siconfi.py` |
| Validação | Fechamento: a soma das funções tem de bater com o total; senão o lote é reprovado (RN-FNT-04). Conferência ao centavo (RN-FNT-04) de cada município, exercício e estágio: empenhada e liquidada com o RREO, paga com a MSC (conta 6.2.2.1.3.04, sem a modalidade 91). Só sai o que coincide no total e em todas as linhas; o resto vai para `fora_da_publicacao` no relatório, com o motivo | `backend/src/observatorio/validacao/siconfi.py` |
| Publicação | Um parquet por indicador no pacote imutável, mantendo os indicadores das outras fontes; a série homologada não pode encolher, salvo no município e exercício cuja entrega mudou (RN-VPU-02, RN-TMP-04) | `backend/src/observatorio/publicacao/pacote.py` |
| API | Rotas por dimensão com o filtro `categoria`; o CSV traz as duas colunas de categoria | `backend/src/observatorio/api/` |

### Como o RREO é casado com a DCA

O RREO não traz código de função nem de subfunção, só o nome. A validação reconhece a função pelo nome (sem acento nem pontuação: "Infra-Estrutura Urbana" e "Infraestrutura Urbana" coincidem), e "FUxx - Administração Geral" é a subfunção xx.122. O RREO lista às vezes mais subfunções que a DCA: as que a DCA agrupa em "Demais Subfunções" são somadas e comparadas com a linha `FF.demais`. A MSC tem os códigos; "Demais" é a função menos as subfunções que a DCA lista.

## CFEM declarada pelo município

Leva ao produto o notebook de laboratório `scripts/financas/cfem_siconfi_municipios.ipynb`, com polars e `Decimal`. Usa a mesma MSC de dezembro já baixada para a conferência da paga e mais uma consulta por município e ano: a DCA, Anexo I-C.

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Reduz a MSC a receita realizada (6.2.1.2) por fonte de recursos e natureza e a despesa (6.2.2.1.3.01 a .07, sem a modalidade 91) por estágio, fonte, função e subfunção. A fonte sem o dígito do exercício (`1708` e `2708` são `708`). Em cada ano, a fonte da CFEM é a que recebe ao menos 95% da sua receita (sem rendimentos, 1.3.2.1) de naturezas de CFEM (1.7.1.8.02.2 e 1.7.2.8.02.2 até 2021; 1.7.1.2.51 e 1.7.2.2.51 desde 2022); fonte que foi da CFEM em outro ano e recebe até R$ 1.000 ou 5% de outra receita conta como gasto de saldo. Lê a receita de CFEM da DCA I-C pelas mesmas contas | `backend/src/observatorio/fontes/siconfi_cfem.py` |
| Situação | `identificado` (fonte própria com ao menos 95% da receita de CFEM, ou gasto de saldo), `receita_sem_despesa` (fonte própria, liquidado abaixo de 5% da receita), `parcial`, `nao_identificavel` (só em fonte misturada) e `sem_cfem` | idem |
| Validação | Receita de CFEM da MSC contra a DCA I-C e total de cada estágio da MSC contra a DCA I-E, até R$ 1 ou 0,5% do valor da DCA, o maior dos dois. Passou: sai a receita; a despesa com e sem fonte CFEM só sai em `identificado` e `receita_sem_despesa`. Não passou: o município e ano fica fora, com o motivo em `cfem.fora_da_publicacao`, sem reprovar o lote | `backend/src/observatorio/validacao/siconfi.py` |

O ano corrente não sai: ainda não tem DCA para conferir.

### Comparação com o Pará e os demais da RI

Decisão do mantenedor de 28/11/2026 (RN-CFE-24). A coleta lê o cadastro de entes do SICONFI e, para os 132 municípios do Pará fora da RI, de 2019 em diante, a MSC de dezembro e a DCA (Anexos I-E e I-C). Cada município passa pela mesma identificação e conferência dos 12; nada deles é publicado individualmente.

| Grupo (`grupo`) | Quem entra | Onde aparece |
| --- | --- | --- |
| `mineradores_pa` | Municípios do Pará com receita de CFEM declarada no ano (pelo menos R$ 1), CFEM em fonte própria e conferência aprovada, sem Parauapebas e Canaã | Nos mesmos indicadores dos municípios, com `nivel_territorial` = `grupo` |
| `demais_ri` | Os municípios da RI nas mesmas condições, sem Parauapebas e Canaã ("demais municípios da RI", não é indicador da RI) | idem |

A média é simples entre os municípios do grupo, com zero para quem não tem a categoria. Os sete indicadores `*_por_habitante` dividem cada valor municipal pela população do cadastro do SICONFI que vem na DCA (exceção à RN-IND-12); a média do grupo é a média dessas razões. As médias saem desde 2019, sem número mínimo de municípios (em 30/11/2026 o mantenedor decidiu um aviso nas médias com menos de 5 municípios e a média do Brasil, coletada em partes; RN-CFE-24, ainda não implementados); produtor × não produtor fica de fora (a ANM só traz `Produtor` desde 2023). O filtro `municipio_id` da API não esconde as linhas de grupo. A coleta passa a fazer cerca de 3 mil consultas a mais; o SICONFI responde HTTP 429 quando o ritmo passa do limite, e a fonte espera o `Retry-After` (ou 15 s, dobrando) e tenta até 8 vezes.

## Rodar

Comandos a partir da raiz do repositório, em Bash. No PowerShell, troque `export NOME=valor` por `$env:NOME = "valor"`.

Para não perder a CFEM, parta do pacote publicado mais recente:

```bash
BASE=$(gh release list --limit 100 --json tagName -q '[.[] | select(.tagName | startswith("pacote-"))][0].tagName')
mkdir -p output/observatorio/publicado
gh release download "$BASE" --pattern publicado.tar.gz --dir tmp --clobber
tar -xzf tmp/publicado.tar.gz -C output/observatorio/publicado
```

Depois:

```bash
export OBS_DATA_DIR=output/observatorio
export OBS_PUBLICADO_DIR=output/observatorio/publicado
uv run --project backend python -m observatorio.coleta siconfi
```

A coleta faz cerca de 600 consultas para os 12 municípios e cerca de 3 mil para a comparação com o Pará; leva de 1 a 3 horas, conforme o limite de ritmo da API. A saída é um resumo em JSON com a situação, o caminho do relatório, a pasta do bruto e a contagem da conferência por estágio. Com `--somente-se-mudou`, ela consulta só o extrato de entregas e para (`sem_mudanca`) se ele for igual ao do relatório publicado.

O relatório de qualidade fica em `output/observatorio/qualidade/siconfi-<execução>.json` e dentro do pacote como `qualidade-siconfi.json`. O bruto fica em `output/observatorio/bruto/siconfi/<execução>/`.

Para servir e consultar a API, siga a seção correspondente de [pipeline-cfem.md](pipeline-cfem.md) (a API em execução não recarrega o código nem o pacote validado de novo; reinicie depois de mudar `api/`). Exemplo:

```bash
curl "http://127.0.0.1:8090/api/v1/dimensoes/economica?municipio_id=1505536&categoria=12"
curl -o despesa.csv "http://127.0.0.1:8090/api/v1/dimensoes/economica.csv?categoria=total"
```

## Workflow

`.github/workflows/coletar-siconfi.yml` roda no dia 5 de cada mês (RN-TMP-02, exceção de 25/11/2026). Ele baixa o pacote parcial anterior do SICONFI (`fonte-siconfi-*`), roda a coleta com `--somente-se-mudou` e, se o lote for aprovado, cria a Release `fonte-siconfi-AAAA-MM-DD-HHMM` com o pacote parcial (`publicado.tar.gz`), `qualidade-siconfi.json` e `siconfi-bruto.tar.gz` (as respostas da API, com o SHA-256 de cada uma em `indice.json`). Falha abre ou comenta a issue "Coleta do SICONFI falhou". `workflow_dispatch` com `forcar` coleta mesmo sem entrega nova.

Depois, o workflow chama `publicar-pacote.yml` (`workflow_call`), o único que monta o pacote servido pela API: junta o último pacote parcial de cada fonte (`python -m observatorio.coleta montar --parcial PASTA ...`) e cria a Release `pacote-AAAA-MM-DD-HHMM`. Cada fonte parte só do parcial dela, então uma não apaga a outra, e a montagem só roda com um parcial aprovado. Se a montagem reprova, o pacote anterior continua valendo (RN-VPU-03) e abre a issue "Montagem do pacote falhou". Também pode ser disparado à mão.

## O que o relatório diz

| Campo | O que é |
| --- | --- |
| `conferencia` | Por estágio: município-anos com DCA, conferidos, sem referência e divergentes |
| `conferidos` | `município:ano:estágio` publicados |
| `fora_da_publicacao` | O que ficou de fora, com o motivo e até 20 linhas divergentes (`categoria: valor na DCA, valor na referência`) |
| `ausencias_municipais` | `município:ano` sem DCA na API (ausente, nunca zero) |
| `entregas` e `entregas_alteradas` | O extrato usado e o que mudou desde o pacote anterior (RN-TMP-04) |
| `linhas_intraorcamentarias_fora` | Linhas "Despesas Intraorçamentárias" da DCA, que não entram no indicador |
| `cfem` | CFEM declarada: `situacoes` (contagem), `conferidos` (despesa publicada), `so_receita` (só a receita, por situação), `fora_da_publicacao` (com o motivo e os valores) e `identificacao` (situação, fontes, receita da MSC e da DCA, contas da DCA e cobertura de cada município e ano). Nas divergências de estágio, o motivo traz as funções com a maior diferença (DCA menos MSC); função 01 em primeiro lugar sugere a Câmara fora da MSC agregada. `alertas_natureza` lista as contas da DCA I-C em que o código e a descrição discordam sobre ser CFEM. `comparacao` traz, por grupo e ano, quantos e quais municípios entraram na média e, em `fora_das_medias`, quantos ficaram fora e por quê |
