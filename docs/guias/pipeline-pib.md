# Pipeline do PIB: municípios, Pará e Brasil, da coleta à API

Como rodar o PIB dos Municípios do IBGE de ponta a ponta. O padrão que cada fonte segue está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md). Os resultados de execução ficam em [registros/](../registros/).

## O que é publicado

Sete indicadores anuais (`mes` vazio), por município da RI Carajás, desde 2010 (RN-FNT-02, RN-TMP-16), em `BRL mil nominal`. São mil reais inteiros, como o SIDRA publica, sem conversão:

| Indicador | Variável do SIDRA |
| --- | --- |
| `pib` | 37, PIB a preços correntes; também do Pará e do Brasil |
| `pib_impostos_liquidos` | 543, impostos líquidos de subsídios sobre produtos |
| `vab_total` | 498, VAB total |
| `vab_agropecuaria` | 513, VAB da agropecuária |
| `vab_industria` | 517, "Indústria (inclui extrativa)": o IBGE não separa a extrativa por município (pode ser negativo) |
| `vab_servicos` | 6575, VAB dos serviços, exceto administração pública |
| `vab_administracao_publica` | 525, VAB da administração, defesa, educação, saúde e seguridade públicas |

O `pib` traz, além dos municípios, o total do Pará (`nivel_territorial` = `estado`, `territorio_id` 15) e o do Brasil (`pais`, `territorio_id` 1): filtre pelo nível antes de somar. Até dezembro de 2026 ele se chamava `pib_municipal` e só tinha os municípios (RN-FNT-02, decisão de 15/12/2026).

`participacao_pib_para` e `participacao_pib_brasil` são a soma do PIB dos 12 municípios dividida pelo PIB da base no mesmo ano, em %, com duas casas, no nível `RI` (RN-IND-09, RN-MOD-18). Sem o PIB de algum dos 12, o ano é ausente e o `aviso` diz quem faltou (RN-TER-02).

`atividade_principal_vab` traz as três atividades de maior valor adicionado de cada município e ano, da base TXT: a posição em `valor` e o nome em `categoria_nome` (RN-FNT-02). O código em `categoria` é derivado do nome pelo observatório (por exemplo, `industrias_extrativas`). Em 2022 e 2023 o IBGE não publicou as atividades: há uma observação ausente por município e ano, sem categoria.

Nos anos em que faltam componentes, o pacote registra as lacunas (`natureza_valor = ausente`, RN-MOD-10).

O indicador anual `pib_per_capita` vem do [TXT oficial do IBGE, edição 2022–2023](https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/base_de_dados_2010_2023_txt.zip), em reais por habitante a preços correntes. A série cobre os 12 municípios de 2010 a 2023. Em 2010, o denominador corresponde aos primeiros resultados do Censo Demográfico 2010. De 2011 a 2021, o IBGE usou as estimativas municipais de população. Para 2022, usou a primeira apuração do Censo Demográfico. Para o ponto de 2023, usou a relação enviada ao TCU em 2023, derivada do Censo 2022 com limites territoriais atualizados. A API e o CSV incluem a edição e o aviso de método por observação. [Notas técnicas da edição](https://biblioteca.ibge.gov.br/visualizacao/livros/liv102250_notas_tecnicas.pdf)

O IBGE não publica no SIDRA o PIB per capita do Brasil com essa população. A montagem do pacote o calcula em `pib_per_capita_brasil`, com o `pib` do nível `pais` e a população do Brasil da [coleta da população](pipeline-populacao.md) (RN-IND-09).

## A cadeia

```
SIDRA 5938 e base TXT do IBGE → fontes/ → validacao/ → publicacao/ → API e CSV
```

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Baixa os períodos e as sete variáveis do SIDRA, além do ZIP com o PIB per capita. Guarda os brutos com URL e SHA-256 em `indice.json` (RN-FON-13, RN-FON-14). Confere layout, unidades e municípios (RN-VPU-04, RN-FNT-19, RN-TER-07). No SIDRA, `...` é ausente, `..` não se aplica, `X` não divulgado e `-` zero | `backend/src/observatorio/fontes/` |
| Validação | Confere "soma dos setores = VAB total" (até 2 mil reais) e "VAB total + impostos = PIB" (até 1 mil reais). Fora disso, exclui os valores do SIDRA do município e ano com motivo no relatório. Confere também a cobertura e o PIB que acompanha o indicador per capita com o PIB do SIDRA, considerando o arredondamento, e o PIB do Pará e do Brasil com a soma de todos os municípios da base. Calcula as participações sobre os valores aprovados. Município e ano sem três atividades distintas fica fora de `atividade_principal_vab`. O IBGE é a fonte oficial das duas bases (RN-FNT-02, exceção de RN-VPU-07) | `backend/src/observatorio/validacao/pib_ibge.py` |
| Publicação | Um parquet por indicador no pacote parcial da fonte; a série validada não pode encolher (RN-VPU-02), mas a atividade de um ano pode ser trocada pelo IBGE. Um parcial anterior à troca de nome é lido com o nome novo (`RENOMEADOS`), na publicação e na montagem | `backend/src/observatorio/publicacao/pacote.py` |
| API | Dimensão `economica`, com `valor` como texto decimal | `backend/src/observatorio/api/` |

## Rodar

Da raiz do repositório:

```
uv run --project backend python -m observatorio.coleta pib
uv run --project backend python -m observatorio.coleta pib --somente-se-mudou
```

Com `--somente-se-mudou`, termina em `sem_mudanca` quando datas, hashes de origem e versão do tratamento coincidem com o relatório publicado. Ao mudar o que a coleta tira dos mesmos arquivos, suba `VERSAO_TRATAMENTO` em `fontes/pib_ibge.py`, para ela publicar uma vez. O resumo sai em JSON. O relatório completo fica em `output/observatorio/qualidade/pib-*.json` e os brutos em `output/observatorio/bruto/pib/`.

Depois de apontar `OBS_PUBLICADO_DIR` para o pacote e iniciar a API, confira o indicador:

```text
GET /api/v1/dimensoes/economica?indicador=pib_per_capita&periodicidade=anual
GET /api/v1/dimensoes/economica.csv?indicador=pib_per_capita&periodicidade=anual
```

## Agenda

`coletar-pib.yml` verifica uma vez por mês, no dia 15, às 07:30 UTC, e publica após detectar mudança nas origens ou por disparo manual com `forcar=true`. A publicação vai para uma Release `fonte-pib-*` com os brutos e chama `publicar-pacote.yml`. Falha abre ou comenta uma issue. O agendamento roda a partir da `main`.

## Limites conhecidos

- As séries do SIDRA usam mil reais inteiros. Uma soma de vários municípios acumula até 0,5 mil reais de arredondamento por parcela. O PIB per capita do TXT usa reais por habitante com centavos.
- A validação compara duas saídas do mesmo órgão e aplica as identidades contábeis. Se uma edição mais recente do SIDRA revisar o passado, a série per capita já homologada pode ser mantida com o mesmo SHA-256 do ZIP e os 196 pares comparáveis (12 municípios, Pará e Brasil em 14 anos). O relatório identifica as diferenças.
- A coleta depende da disponibilidade do ZIP oficial. Se o IBGE retirar o arquivo ou alterar seu layout, a coleta falha e o pacote anterior permanece publicado até nova verificação.
- O intervalo de PIB per capita depende da edição da base TXT.
