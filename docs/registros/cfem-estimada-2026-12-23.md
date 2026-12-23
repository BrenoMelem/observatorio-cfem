# Estimativa da CFEM pela lei: primeira execução com o arquivo real (23/12/2026)

Guia: [pipeline-cfem.md](../guias/pipeline-cfem.md#estimativa-pela-lei-rn-cfe-25-e-rn-cfe-26). Regras: RN-CFE-25 e
RN-CFE-26 (exceções de 20/12/2026 e de 23/12/2026); plano: D6 e D7 de [plano-paginas-cfem.md](../adr/plano-paginas-cfem.md).

## Decisões do mantenedor que valem nesta execução

Estão nas regras; nenhuma é nova nesta data.

| Data | Decisão | Onde |
| --- | --- | --- |
| 12/11/2026 | 2017 inteiro na repartição antiga (65/23/12); 15% aos afetados desde 2018, com ressalva | RN-CFE-25, exceções 1 e 2 |
| 20/12/2026 | `cfem_estimada` mensal por município com categorias por destino e parcela da União; totais anuais do Pará (informativo) e do Brasil (trava), com a base conferida em 1% com a tabela da ANM por estado; lei do ano no campo `fonte`; ressalva dos afetados no `aviso` | RN-CFE-26, exceção de 20/12/2026 |
| 23/12/2026 | `cfem_estimada_regra_atual`: simulação da Lei 13.540/2017 em todos os anos, mesmo recorte e mesma conferência | RN-CFE-26, exceção de 23/12/2026 |

## Onde mora

Dentro da coleta da CFEM arrecadada (`observatorio.coleta cfem`), em `validacao/cfem_estimada.py`, publicada no
mesmo pacote parcial `fonte-cfem-*`. A estimativa só existe sobre a arrecadação aprovada (RN-VPU-01) e usa o
arquivo nacional que essa coleta já lê (somado por UF numa só passada, `Lote.totais_por_uf`). Uma fonte própria
leria o mesmo arquivo de novo e teria de esperar a coleta da arrecadação. Sem workflow novo: `coletar-cfem.yml` e
`publicar-pacote.yml` não mudaram, porque o parcial da CFEM passa a levar os três indicadores.

## Entrada

- **Arquivo:** `arrecadacao.csv.gz` da Release `anm-2026-12-23-1114`.
  - SHA-256 do CSV descompactado (a edição da ANM): `b6ae864594902c666783b1a917015833498646bdfde8dce11fbff96dabd23ac9`.
  - SHA-256 do `.csv.gz`: `b2c09ebe9f2b40a5202cf34414e62913b759eb988bd68be51edff72f8a152aef`.
- **Referências:** `data/referencia-cfem-mensal-anm.json`, `data/referencia-cfem-nacional-anm.json` e as capturas
  `data/evidencias-anm/anm-brasil-2004` a `anm-brasil-2025` (consultadas em 25/11/2026 e depois), de onde sai a
  linha do Pará.

## Comando

Da raiz da worktree, com `OBS_DATA_DIR=tmp/obs` e `OBS_PUBLICADO_DIR=tmp/obs/publicado`:

```bash
uv run --project backend python -m observatorio.coleta cfem \
  --arquivo tmp/anm/arrecadacao.csv.gz \
  --origem "https://github.com/<repo>/releases/download/anm-2026-12-23-1114/arrecadacao.csv.gz" \
  --referencias data/referencia-cfem-mensal-anm.json \
  --referencias-nacionais data/referencia-cfem-nacional-anm.json \
  --evidencias data/evidencias-anm
```

Depois, a API foi servida sobre o pacote local (`uvicorn observatorio.api.main:app`), e as rotas JSON e CSV da
dimensão econômica foram consultadas com `indicador=cfem_estimada&indicador=cfem_estimada_regra_atual`.

## Resultado

- **Lote:** aprovado, em 1 min 24 s; 2.320.681 linhas lidas, 28 repetições integrais. A arrecadação continua com
  1.511 meses de 11 municípios (2004 a 2026), 47 deles provisórios.
- **Observações:** 10.614 de `cfem_estimada` (10.318 municipais, 148 do Pará e 148 do Brasil) e 12.440 de
  `cfem_estimada_regra_atual`; 376 provisórias em cada uma (os 47 meses de 2026 × 8 categorias).
- **Totais:** de 2004 a 2025, nos dois territórios. 2002 e 2003 ficam sem total, por meses ausentes no arquivo
  nacional (2003 não tem janeiro a abril), e 2026 por ser o ano aberto. Nenhum total ficou fora pela trava.
- **Conferência da base do Brasil (trava, 1%):** os 22 anos conferem. A maior diferença é a de 2008, com 0,44%
  (R$ 857.697.994,30 no arquivo contra R$ 853.946.574,48 na tabela). Em 2024, a diferença é de 0,006%
  (R$ 7.447.186.008,66 contra R$ 7.446.732.818,10).
- **Conferência da base do Pará (informativa):** os 22 anos saem `conferido`, todos com diferença zero; em 2024,
  R$ 3.089.823.515,13 no arquivo e na linha do Pará da tabela.
- **Arredondamento:** em `cfem_estimada`, 518 meses municipais têm a soma dos destinos diferente da arrecadação,
  e 572, a soma das parcelas da União diferente da cota da União. Em `cfem_estimada_regra_atual`, são 751 e 652.
  A maior diferença é de R$ 0,02. Doze parcelas (5 na estimativa e 7 na simulação) ficaram abaixo de meio
  centavo e saíram como zero, com aviso. Todas são do mesmo mês: Canaã dos Carajás em dezembro de 2004, quando
  a arrecadação foi de R$ 0,02.

### Números para conferir

| Recorte | Valor |
| --- | --- |
| Parauapebas, 2024, cota municipal estimada (60% de R$ 1.295.641.625,98) | R$ 777.384.975,59 |
| Canaã dos Carajás, 2024, cota municipal estimada (60% de R$ 1.272.264.049,89) | R$ 763.358.429,91 |
| Parauapebas, 2024, CFEM recebida `produtor` (soma dos 12 meses de `data/referencia-cfem-recebida-mensal-anm.json`) | R$ 761.923.449,12 (98,0% da estimada) |
| Canaã dos Carajás, 2024, CFEM recebida `produtor` (mesma fonte) | R$ 744.926.681,61 (97,6% da estimada) |
| Brasil, 2024, base (arrecadação do arquivo) | R$ 7.447.186.008,66 |
| Brasil, 2024, estimada: municípios, estado, afetados, União | R$ 4.468.311.605,20; R$ 1.117.077.901,30; R$ 1.117.077.901,30; R$ 744.718.600,87 |
| Pará, 2024, estimada: municípios, estado | R$ 1.853.894.109,08; R$ 463.473.527,27 |
| Brasil, 2017, municípios: pela lei do ano (65%) e na simulação (60%) | R$ 1.195.021.315,03 e R$ 1.103.096.598,49 |
| Pará, municípios: 2017 (65%) e 2018 (60%) | R$ 442.761.484,72 e R$ 776.438.120,36 |

A cota municipal estimada de 2024 ficou cerca de 2% acima da CFEM recebida `produtor` nos dois municípios. A
diferença não foi investigada. Pode vir do calendário: o repasse de um mês sai da arrecadação de um mês anterior,
como a ANM publica na distribuição (RN-CFE-08). As duas medidas não se somam nem se substituem (RN-CFE-26).

### API

`/saude` responde `pronto`. A dimensão econômica serve as duas séries, com o status `publicado`, a nota da
estimativa e os metadados do manifesto. No anual de 2024 saem o Brasil, o Pará e os municípios com os 12 meses
validados (Parauapebas, R$ 777.384.975,59, igual à soma acima). O CSV traz a lei no `fonte`, a ressalva no `aviso`
da categoria `afetados` e as colunas `territorio_id` e `territorio_nome`.

## Comparação com a `obcefem_api` (commit `57c592d`)

`app/dominio.py` (linhas 73 a 98) e `app/distribuicao.py` usam os mesmos percentuais, com 2017 na regra antiga e a
simulação com 60/15/15/10 em todos os anos. Há três diferenças, nenhuma contra RN-CFE-25:

- Até 2017, a `obcefem_api` chama a parcela de 9,8% de `anm` e diz na observação que era do DNPM. Aqui ela é
  `uniao.dnpm`, como manda a RN-CFE-26.
- Ela guarda `afetados` e `cetem` com 0% até 2017. Aqui essas categorias não existem nesses anos: a regra diz
  "desde 2018".
- Ela multiplica linha a linha em ponto flutuante, sem arredondar. Aqui o cálculo é em `Decimal` sobre o mês
  publicado, com arredondamento ao centavo (RN-CFE-11).

## Decisões de implementação do mantenedor (23/12/2026)

Eram as escolhas a revisar desta execução.

| Ponto | Decisão |
| --- | --- |
| Arredondamento | Cada parcela é arredondada ao centavo por conta própria (RN-CFE-11). A soma dos destinos pode diferir da arrecadação em até R$ 0,02, e o relatório conta esses meses |
| Parcela que arredonda a zero | Sai como `zero real`, com aviso. Só ocorre em Canaã dos Carajás, em dezembro de 2004 |
| Referência do Pará | A linha "PA" é lida da mesma captura da página nacional, sem arquivo de referência próprio |
| Conferência do Pará | Revista depois desta execução, em que os 22 anos conferiram com diferença zero: continua informativa (RN-CFE-26) |
| Nome da cota municipal nos totais | "Municípios produtores" nos totais do Pará e do Brasil; "Município produtor" na linha de cada município |

## Teste do workflow (branch temporária `teste/cfem-estimada`, 23/12/2026)

- **Preparação:** além do gatilho `push`, a branch forçou a coleta (`FORCAR`), porque a edição da ANM em vigor já tinha o parcial da CFEM.
- **Primeira rodada (run 51437421869):** sucesso.
  - **Coleta:** lote aprovado, com 2.320.681 linhas; 10.614 observações de `cfem_estimada` e 12.440 de `cfem_estimada_regra_atual`, 376 provisórias em cada; os 22 anos do Pará saíram `conferido`.
  - **Pacote:** `publicar-pacote.yml` montou um pacote de 51 indicadores, contra 49 no anterior (`pacote-2026-12-22-1857`). Entraram as duas séries, e nenhum indicador foi perdido.
- **Segunda rodada (run 51438093289, sem forçar):** parou em "já processada", com o job `publicar` pulado.
- **Limpeza:**
  - as Releases `pacote-2026-12-23-2104` e `fonte-cfem-2026-12-23-2103` foram apagadas com as tags, e a branch temporária também;
  - as Releases, a Latest (`anm-2026-12-23-1114`), as tags e as issues abertas ficaram iguais ao estado anterior.

## O que não foi verificado

- A diferença de cerca de 2% entre a cota municipal estimada e a CFEM recebida de 2024 não foi explicada.
- A linha do Pará é lida da mesma captura do total nacional. A extração foi conferida, nos 22 anos, só contra a soma dos meses da própria linha.

## O que continua pendente

- **Primeira execução na `main`:** depois do merge, precisa de `forcar` (`workflow_dispatch`), porque a edição da ANM em vigor já tem o parcial da CFEM.
- **Front-end:** o F17 (cota municipal com 60% em todos os anos) pode passar a ler `cfem_estimada`. É trabalho da pessoa do front-end.
