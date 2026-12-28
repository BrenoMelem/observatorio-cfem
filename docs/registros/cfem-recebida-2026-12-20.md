# CFEM recebida: primeira execução local em 20/12/2026

Primeira execução da fonte `cfem-recebida` (indicador `cfem_recebida`, RN-CFE-10, decisões do mantenedor de 19 e
20/12/2026), feita localmente, sem workflow e sem Release. Guia: [pipeline-cfem-recebida.md](../guias/pipeline-cfem-recebida.md).

## Entrada

- Arquivo: `distribuicao.csv.gz` da Release `anm-2026-12-19-1355`, baixado para `tmp/diag-distribuicao/bruto/`
  (fora do Git). SHA-256 do `.csv.gz`: `6e7aee5cabd4fe805fa4decf8371df4b4634c7122c00d9e5f5a6c39feadb5410`; do CSV,
  que é o registrado no relatório: `eddfc728997377d1376809ce1d38edb960c16c78b4d620406683438d8073204f`.
- Referências: as únicas capturas disponíveis, de 20/11/2026 (`tmp/anm-pagina/pa2024.html`, página
  `distribuicao_cfem_muni.aspx?ano=2024&uf=PA`, e `tmp/anm-pagina/dist.html`, página `distribuicao_cfem.aspx`), fora
  do Git. A ANM Extra respondeu HTTP 500 em 19/12/2026, e não houve captura nova. As referências foram montadas com
  as funções do produto (`referencias_municipais(..., distribuicao=True)` e `referencias_distribuicao_nacionais`)
  num script de teste em `tmp/cfem-recebida-real/` (fora do Git): 82 células municipais de 2024 e os totais
  nacionais de 2008 a 2025.

## Comando

```bash
OBS_DATA_DIR=tmp/cfem-recebida-real/dados OBS_PUBLICADO_DIR=tmp/cfem-recebida-real/dados/publicado \
uv run --project backend python -m observatorio.coleta cfem-recebida \
  --arquivo tmp/diag-distribuicao/bruto/distribuicao.csv.gz \
  --referencias tmp/cfem-recebida-real/mensal.json \
  --referencias-nacionais tmp/cfem-recebida-real/nacional.json \
  --evidencias tmp/cfem-recebida-real/evidencias
```

## Resultado

- `aprovado`, em cerca de 26 s. Segunda execução com `--somente-se-mudou`: `sem_mudanca`.
- Linhas lidas: 2.348.356; no recorte dos 12 municípios: 12.426. Linhas com valor zero no arquivo: 66.569.
  Repetições integrais no recorte: 0; linhas iguais salvo o número da distribuição e a data de criação: 286
  (remessas diferentes, somadas).
- Observações agregadas: 1.347 (1.241 do `produtor`, 5 delas zero real em 2017 e 2018; 106 do `afetado`, de 2019 a
  2022).
- Publicadas: 82 do `produtor` (todas de 2024, as 82 células da página, conferidas ao centavo) e 106 do `afetado`
  (`conferencia` = `sem referência`).
- Fora da publicação: 1.153 do `produtor`, todas por "sem referência: ano sem captura da página da ANM" (2007 a 2023,
  2025 e 2026); nenhuma divergência. 6 meses de 2026 (agosto a dezembro de Marabá e agosto de Parauapebas) ficaram em
  `aguardando_volume` (RN-CFE-06): de agosto a dezembro de 2026 o arquivo nacional tem de 229 a 1.322 registros, abaixo
  do limite de 2.664,5 (50% da mediana de 5.329).
- Controle nacional (RN-CFE-12), só 2024 (o único ano com referência municipal): arquivo R$ 4.425.897.130,36,
  página R$ 4.426.949.766,31, diferença de −0,024%, dentro de 1%.
- Meses ausentes no arquivo nacional: junho de 2013; março e maio de 2018; setembro de 2019; fevereiro a dezembro de
  2022; janeiro a abril e junho de 2023; julho de 2025. A página nacional repete o mesmo calendário.
- Página municipal de 2024: 10 dos 12 municípios da RI (sem Brejo Grande do Araguaia e São Domingos do Araguaia).
- Comparação com a página de 2024: Canaã dos Carajás soma R$ 744.926.681,61 nos 12 meses publicados, com cada mês igual
  à página; o total da linha na página é R$ 744.926.681,62, porque a página soma os valores sem arredondar.
  Parauapebas soma R$ 761.923.449,12, igual ao total da página.
- API local (pacote só com esta fonte): `/saude` `pronto`; na periodicidade anual, 8 totais: o `produtor` de 2024 de
  Canaã, Curionópolis, Eldorado do Carajás, Marabá e Parauapebas (os municípios com os 12 meses) e o `afetado` de
  2020 de Bom Jesus do Tocantins, Marabá e Parauapebas. O CSV traz 188 linhas mais o cabeçalho.

## Escolhas de implementação a revisar

- Capturas da distribuição a partir de 2008 (2007 fica sem referência), porque o controle de 1% reprovaria o lote
  inteiro em 2007 (−7%).
- A célula vazia na página de um ano capturado confere com o mês só com linhas zeradas (zero real).
- Célula da página sem observação no arquivo vai para o relatório (`referencias_sem_observacao`) sem reprovar o lote;
  na arrecadação, isso reprova.
- Volume do ano aberto e truncamento contam todas as linhas não zeradas do arquivo nacional (produtor, afetado e
  estados); o controle de RN-CFE-12 usa só o `Produtor`.
- Sem `data/referencia-cfem-recebida-*.json` na branch, o workflow termina com aviso, sem falhar nem abrir issue.
- Um push na `main` que mude essas referências dispara a coleta.

## O que não foi verificado

- O workflow `coletar-cfem-recebida.yml`, a chamada pelo `arquivar-anm.yml` e a montagem com as outras fontes no
  GitHub (sem push nem branch de teste nesta tarefa); `actionlint` não estava instalado.
- A captura pela linha de comando `observatorio.referencias` contra a ANM Extra de verdade (só por fixture).
- Os anos fora de 2024: sem captura, nenhum foi conferido nesta execução.

## O que continua pendente

- Capturar à mão as páginas da distribuição de 2008 a 2026 e versionar as referências e as capturas (PR de `data/`).
- Atualizar `atualizar-referencias-anm.yml` para pedir também a distribuição, se o mantenedor quiser (ele falha no
  GitHub de qualquer forma, ADR-011).
