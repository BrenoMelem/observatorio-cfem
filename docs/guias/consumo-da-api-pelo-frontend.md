# O que o front-end consome da API

Este guia diz, tela por tela, qual consulta da API alimenta cada gráfico, como ler a resposta e o que a API ainda não entrega. Ele cobre:

- o portal ([protótipo](https://victorsantiago.github.io/obcefem/), as mesmas telas de `frontend/`): página inicial e as quatro dimensões;
- as páginas de arrecadação e de distribuição da CFEM, hoje na `obcefem_api` (F28 das [pendências do front-end](../adr/pendencias-implementacao-adr-019.md)).

O contrato completo, com todos os campos, é o [openapi-producao.yaml](../api/openapi-producao.yaml). As telas foram lidas em 26/12/2026.

**Em resumo:** dos 73 gráficos do portal, 26 têm dado na API, no todo ou em parte: 17 na dimensão econômica, 6 na social, 2 na ambiental e 1 na institucional. O explorador da despesa também tem. Os outros 47 seguem sem dado. As duas páginas da CFEM podem ser montadas quase inteiras com a API; o que falta está [no fim](#o-que-a-api-não-entrega).

**Antes de usar:** as séries descritas aqui só existem depois que três coisas acontecerem, nesta ordem:

1. a fila de PRs #109, #103 e #111 a #123 entrar na `develop` e na `main`;
2. rodarem as coletas da CFEM, da CFEM recebida, das autuações, do SICONFI, do PIB e da população;
3. `publicar-pacote.yml` montar um pacote novo.

A API nova com o pacote antigo responde 503 na dimensão econômica. Publique os dois juntos.

## Convenções deste guia

- As consultas começam com `/api/v1/`. O mesmo caminho com `.csv` antes do `?` baixa as mesmas linhas, com fonte, método e limitações (RN-ENT-05).
- `{foco}` é `municipio_id=1505536&municipio_id=1502152` (Parauapebas e Canaã dos Carajás).
- `{demais}` são os outros dez municípios da RI: `municipio_id=` com 1501576, 1501758, 1502772, 1502954, 1504208, 1505494, 1505635, 1507151, 1507458 e 1507508, repetido para cada um.
- Os anos nas consultas são exemplos; troque pelos do filtro da tela.

| Situação | O que quer dizer |
| --- | --- |
| **Pronto** | a consulta traz tudo o que o gráfico mostra |
| **Conta** | os dados existem, mas falta uma conta que a API não entrega ([lista](#contas-que-a-api-não-entrega)) |
| **Parcial** | falta parte das séries, dos anos ou das comparações |
| **Sem dado** | nada publicado; o gráfico continua com o rótulo de dados fictícios (RN-ENT-11) |

## Como ler as respostas

### As rotas

| Rota | Para quê |
| --- | --- |
| `dimensoes/{dimensao}` | séries por município, ano ou mês, e médias já calculadas |
| `agregacoes/{indicador}` | somas, participação e ranking da CFEM na RI, com filtros livres ([guia](agregacoes-cfem.md)) |
| `indicadores/status` | o que está publicado, com fonte, método e limitações |
| `/saude` (sem `/api/v1`) | se há pacote válido no ar |

### Filtros

- **Peça sempre `indicador`.** A dimensão econômica inteira passa de 25.000 linhas e responde 422. O parâmetro pode ser repetido.
- **Em `dimensoes`, só `indicador` se repete.** Dois `municipio_id` não dão erro: vale o último. Para as duas cidades, peça sem o filtro e separe as linhas, ou faça duas consultas. Em `agregacoes`, `municipio_id`, `substancia` e `titular_id` se repetem.
- **`categoria` é exata.** `categoria=12` traz só a função Educação, sem as subfunções.
- **`municipio_id` não tira as médias de grupo**, que continuam na resposta. Filtre por `nivel_territorial`.
- **Parâmetro desconhecido é ignorado, sem erro.** Um nome digitado errado devolve o total sem filtro.
- **`periodicidade=anual`:** a CFEM por município só tem total anual com os 12 meses validados. Nos preços, o parâmetro não muda nada: a série é mensal.
- **`agrupar` substitui o padrão.** Sem ele, `agregacoes` separa por ano. Com `agrupar=municipio` e sem `ano`, a soma é a do período inteiro.

### Valores

| Campo | Cuidado |
| --- | --- |
| `valor` | vem como texto decimal (`"305771.00"`), ou nulo. Nulo e linha que falta são lacuna, nunca zero (RN-MOD-12) |
| `unidade` | o PIB e o valor adicionado vêm em **mil reais** (`BRL mil nominal`); o resto do dinheiro, em reais correntes, sem correção pela inflação |
| `nivel_territorial` | `município`, `RI`, `grupo`, `estado`, `pais` ou `global`. **Filtre antes de somar:** o indicador `pib` tem municípios, Pará e Brasil juntos |
| `grupo` | qual média é, quando o nível é `grupo`; `municipios_na_media` diz quantos municípios entraram |
| `categoria` e `categoria_nome` | função ou subfunção da despesa, destino da CFEM ou tipo de média. Para mostrar na tela, use `categoria_nome` |
| `estado_validacao` | marque como provisório só o ponto que vem `provisório` (F23) |
| `mes_referencia` | último mês incluído num ano ainda aberto: diga "até outubro" |
| `conferencia` | `conferido`, `divergente` ou `sem referência`; nas médias de grupo, um texto. `divergente` é publicado: mostre a marca, não esconda o dado |
| `aviso` | ressalva daquela observação; deve ficar junto do dado |
| `parcial` | só em `agregacoes`: a soma não cobre todos os meses pedidos |

As médias de `grupo` da CFEM declarada não incluem Parauapebas nem Canaã dos Carajás; `municipios_pa` e `municipios_br` incluem. Os anos variam, e o grupo pode ser pequeno: em 2021, `mineradores_pa` tem um só município. Mostre o `aviso` e o número de municípios.

| `grupo` | Quem é | Anos na despesa por habitante |
| --- | --- | --- |
| `demais_ri` | os outros municípios da RI | 2019 a 2026 |
| `mineradores_pa` / `mineradores_br` | municípios mineradores do Pará / do Brasil | 2021 a 2026 / 2019 a 2026 |
| `produtores_pa` / `produtores_br` | os que recebem CFEM como produtores | 2021 a 2026 / 2019 a 2026 |
| `nao_produtores_pa` / `nao_produtores_br` | os demais | só 2022 / 2019 a 2022 |
| `municipios_pa` / `municipios_br` | todos os que têm a DCA; só no investimento sobre a despesa, de 2019 a 2025 | não há |

### Erros e cache

| Resposta | O que fazer |
| --- | --- |
| 404 | dimensão inexistente, ou indicador sem agregação |
| 422 | filtro inválido ou recorte grande; `detail` pode ser texto ou lista |
| 503 | não há pacote válido, ou o pacote não tem as séries da dimensão. Avise que os dados estão indisponíveis; não troque por números do protótipo sem o rótulo |
| 304 | nada mudou. O navegador já trata, pelo `ETag` |

## Página inicial

| Elemento | Consulta | Situação |
| --- | --- | --- |
| Arrecadado pelas duas cidades | `agregacoes/cfem_arrecadada?ano_inicio=2022&agrupar=municipio&{foco}` | **Conta** (somar as duas linhas) |
| Cota municipal (60%) | `agregacoes/cfem_estimada?categoria=municipio&agrupar=categoria&ano_inicio=2022&{foco}` | **Pronto.** É estimativa pela lei, não repasse. Com o ano aberto, vem `parcial` |
| Receita declarada | `dimensoes/economica?indicador=receita_cfem_declarada` | **Pronto** desde 2019. O ano aberto vem acumulado até `mes_referencia` |
| Despesa por função | `dimensoes/economica?indicador=despesa_funcao_liquidada&categoria=total` | **Pronto** |
| Resultados | | **Sem dado** (ver a dimensão social) |
| Cartões: CFEM no ano | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2025&ano_fim=2025&{foco}` | **Pronto** |
| Cartões: percentual por substância | `agregacoes/cfem_arrecadada?agrupar=substancia&municipio_id=1505536&ano_inicio=2025&ano_fim=2025` | **Pronto** (campo `participacao`) |
| Cartões: população do Censo 2022 | `dimensoes/social?indicador=populacao_censitaria&ano_inicio=2022&ano_fim=2023` | **Pronto.** 2022 é a primeira apuração e 2023, a relação enviada ao TCU: escolha uma e cite |
| Cartões: posição no Brasil em CFEM | | **Sem dado:** a API só tem ranking dentro da RI |
| Menu "Repasse × gasto" (em breve) | `dimensoes/economica?indicador=percentual_cfem_executada_liquidada&indicador=receita_cfem_declarada` | **Pronto** desde 2019, com lacunas: município e ano com a CFEM em fonte misturada fica fora |

Quando a cota estimada e a CFEM recebida aparecerem juntas, diga qual é qual. Elas não se somam (RN-CFE-26).

## Página de arrecadação da CFEM

| Elemento | Consulta | Situação |
| --- | --- | --- |
| Total da região por ano | `agregacoes/cfem_arrecadada?ano_inicio=2015&ano_fim=2025` | **Pronto** |
| As duas cidades somadas e o peso delas | `agregacoes/cfem_arrecadada?base=ri&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| Evolução anual: Parauapebas e Canaã | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| Evolução anual: demais municípios | `agregacoes/cfem_arrecadada?ano_inicio=2015&ano_fim=2025&{demais}` | **Pronto** |
| Participação na região | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&base=ri&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| Médias da RI, do Pará e do Brasil | `dimensoes/economica?indicador=cfem_arrecadada_media&categoria=com_registro` | **Pronto** por ano |
| As mesmas, de janeiro até um mês | `dimensoes/economica?indicador=cfem_arrecadada_media_acumulada&categoria=com_registro` | **Pronto:** use a linha com `mes` igual ao último mês; os meses não se somam |
| "Quantas vezes a média" | as duas consultas acima | **Conta** |
| Substâncias | `agregacoes/cfem_arrecadada?agrupar=substancia&agrupar=municipio&ano_inicio=2025&ano_fim=2025` | **Pronto** |
| Ranking dos municípios | `agregacoes/cfem_arrecadada?agrupar=municipio&ano_inicio=2015&ano_fim=2025` | **Pronto**, já em ordem |
| Série mensal | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=mes&agrupar=municipio&ano_inicio=2024&{foco}` | **Pronto.** Mês em lançamento não é publicado; destaque os `provisório` |
| Município × ano (calor) e tabela | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2015&ano_fim=2025` | **Pronto.** A linha de total é a primeira consulta desta tabela |
| Maiores titulares | `agregacoes/cfem_arrecadada?agrupar=titular&limite=10&ano_inicio=2025&ano_fim=2025&municipio_id=1505536` | **Pronto.** `titular_nome` pode faltar; mostre então o CNPJ |
| Autuações por ano | `dimensoes/economica?indicador=cfem_autuada` | **Parcial:** município e RI por ano, sem ranking nem participação |
| Autuações: médias | `dimensoes/economica?indicador=cfem_autuada_media&categoria=com_registro` | **Pronto** |
| Autuações: cada auto, com substância e titular | `dimensoes/economica?indicador=cfem_autuacao` | **Pronto** como lista |

**Filtros da página:**

| Filtro | Como fazer |
| --- | --- |
| Período e meses | `ano_inicio`, `ano_fim`, `mes_inicio`, `mes_fim` |
| Municípios, substâncias | `municipio_id` e `substancia`, repetidos. As listas vêm de `agregacoes/cfem_arrecadada?agrupar=substancia` |
| Média com registro ou com todos; tirar as duas cidades | `categoria`: `com_registro`, `todos`, `com_registro_sem_foco` ou `todos_sem_foco` |
| Itens no ranking | `limite` |
| Somar "minério de X" com "X" | já vem somado; não há como separar |
| Titular pessoa física ou jurídica | não existe na API |
| Filtros nas médias e nas autuações | não existem: as médias não separam substância, titular nem recorte que não comece em janeiro |

Valor autuado é o do auto de cobrança, não é pagamento, e a ANM pode alterá-lo. Não some com a arrecadação.

## Página de distribuição da CFEM

Tudo aqui é estimativa pela lei. Para a chave "regra atual simulada", troque `cfem_estimada` por `cfem_estimada_regra_atual`, e `cfem_cota_municipal_media` por `cfem_cota_municipal_regra_atual_media`.

| Elemento | Consulta | Situação |
| --- | --- | --- |
| Destinos por ano, região | `agregacoes/cfem_estimada?agrupar=ano&agrupar=categoria&ano_inicio=2015&ano_fim=2025` | **Pronto.** O mesmo com `{foco}` ou uma cidade |
| Percentuais da regra | texto: até 2017, 65% município, 23% estado e 12% União; desde 2018, 60%, 15%, 15% afetados e 10% União | **Pronto**, como texto (RN-CFE-25) |
| Fluxo: Parauapebas e Canaã | `agregacoes/cfem_estimada?agrupar=municipio&agrupar=categoria&ano_inicio=2022&ano_fim=2025&{foco}` | **Pronto** |
| Fluxo: demais da região | `agregacoes/cfem_estimada?agrupar=categoria&ano_inicio=2022&ano_fim=2025&{demais}` | **Pronto** |
| Fluxo: demais do Pará | `dimensoes/economica?indicador=cfem_estimada&periodicidade=anual&ano_inicio=2022&ano_fim=2025` | **Conta:** linhas de nível `estado` menos a região. Só anos fechados |
| Cota municipal × médias | `dimensoes/economica?indicador=cfem_cota_municipal_media&categoria=com_registro` | **Pronto** |
| Peso na cota do Governo do Pará | `agregacoes/cfem_estimada?categoria=estado&base=para&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| Peso nos municípios afetados do país | `agregacoes/cfem_estimada?categoria=afetados&base=brasil&ano_inicio=2018&ano_fim=2025&{foco}` | **Pronto**, só desde 2018 |
| Ranking pela cota | `agregacoes/cfem_estimada?categoria=municipio&agrupar=municipio&ano_inicio=2022&ano_fim=2025` | **Pronto** |
| Município × destino | `agregacoes/cfem_estimada?agrupar=municipio&agrupar=categoria&ano_inicio=2022&ano_fim=2025` | **Pronto** |
| Cota por ano (tabela) | `agregacoes/cfem_estimada?categoria=municipio&agrupar=ano&agrupar=municipio&ano_inicio=2015&ano_fim=2025` | **Pronto** |

- A categoria `uniao` já contém as `uniao.*` (ANM, FNDCT, CETEM, Ibama). No fluxo, use as parcelas numa coluna depois da União, sem somar as duas.
- `estado` e `afetados` são o que a CFEM gerada ali rende ao Governo do Pará e ao conjunto dos afetados, não o que o município recebe.
- Os destinos somados podem diferir do arrecadado em até 2 centavos por mês e município, por arredondamento.

A página pode mostrar também o que a prefeitura **recebeu** de fato, que a `obcefem_api` não tem: `agregacoes/cfem_recebida?categoria=produtor&agrupar=ano&agrupar=municipio&ano_inicio=2024&ano_fim=2025`. Em 2013, 2018, 2019, 2022 e 2023 não há soma anual, porque faltam meses no arquivo da ANM ou o mês é o do lançamento (RN-CFE-08).

## Dimensão econômica

O portal compara cinco séries: Parauapebas, Canaã dos Carajás, média da RI, média dos mineradores do Pará e média do Brasil. Nem todo indicador tem as três médias; a tabela diz quais faltam.

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Dinâmica econômica: PIB | `dimensoes/economica?indicador=pib` | **Conta** (índice 2010 = 100). 2010 a 2023; municípios, Pará e Brasil |
| Participação no PIB da RI Carajás | `dimensoes/economica?indicador=pib` | **Conta** (cidade ÷ soma dos 12) |
| Participação da RI no Pará e no Brasil (novo) | `dimensoes/economica?indicador=participacao_pib_para&indicador=participacao_pib_brasil` | **Pronto** |
| PIB per capita | `dimensoes/economica?indicador=pib_per_capita` | **Parcial:** só municípios, sem média da RI. Mostre o `aviso` de 2023, cujo denominador é o Censo 2022 |
| Valor adicionado por setor | `dimensoes/economica?indicador=vab_total&indicador=vab_agropecuaria&indicador=vab_industria&indicador=vab_servicos&indicador=vab_administracao_publica&ano_inicio=2021&ano_fim=2021` | **Conta** (% do total) e **Parcial:** vai até 2021, só municípios, e a indústria extrativa não vem separada |
| Atividades de maior valor adicionado (novo) | `dimensoes/economica?indicador=atividade_principal_vab` | **Pronto** até 2021: as três maiores. `valor` é a posição; o nome está em `categoria_nome` |
| Preço do minério de ferro | `dimensoes/economica?indicador=preco_minerio_ferro_spot` | **Conta** (média anual) e **Parcial:** desde 2009. A série de 1985 a 2005, `preco_minerio_ferro_contrato`, tem outra unidade; não emende as duas |
| Preço do cobre | `dimensoes/economica?indicador=preco_cobre` | **Conta** (média anual). Desde 2000 |
| Cota municipal da CFEM | `agregacoes/cfem_estimada?categoria=municipio&agrupar=ano&agrupar=municipio&ano_inicio=2013&ano_fim=2025&{foco}` | **Pronto.** Médias em `cfem_cota_municipal_media`; não há média dos mineradores |
| Composição das receitas correntes de Canaã dos Carajás | `dimensoes/economica?indicador=receita_corrente_bruta&indicador=receita_cfem_declarada&indicador=cota_parte_icms&indicador=iptu&indicador=issqn&municipio_id=1502152` | **Conta** (% da receita) e **Parcial:** a CFEM declarada começa em 2019 |
| Composição das receitas correntes | `dimensoes/economica?indicador=receita_corrente_bruta&indicador=receita_cfem_declarada&indicador=cota_parte_icms&indicador=cota_parte_fpm&indicador=impostos_proprios&ano_inicio=2024&ano_fim=2024` | **Conta** e **Parcial:** sem SUS e FUNDEB, que ficam em "Outras"; sem médias |
| Divisão do ICMS repassado aos municípios da RI Carajás | `dimensoes/economica?indicador=participacao_icms_na_ri&ano_inicio=2023&ano_fim=2023` | **Pronto.** A parte da RI no Pará é `participacao_ri_no_icms_pa` |
| Impostos próprios | `dimensoes/economica?indicador=percentual_impostos_no_pib&indicador=percentual_impostos_na_receita_corrente&ano_inicio=2023&ano_fim=2023` | **Pronto:** municípios, RI e Pará |
| Peso da CFEM na receita corrente | `dimensoes/economica?indicador=receita_cfem_declarada&indicador=receita_corrente_bruta` | **Conta** e **Parcial:** desde 2019 |
| Canaã dos Carajás: despesa por função | `dimensoes/economica?indicador=despesa_funcao_liquidada&municipio_id=1502152` | **Conta** (% da categoria `total`) |
| Urbanismo: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=15` | **Parcial:** ver a nota das médias, abaixo |
| Agricultura: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=20` | **Parcial:** idem |
| Investimentos como % da despesa total | `dimensoes/economica?indicador=percentual_investimento_na_despesa` | **Pronto:** municípios, RI (2017 a 2024) e grupos |
| Investimento per capita | `dimensoes/economica?indicador=investimento_pago_por_habitante&ano_inicio=2024&ano_fim=2024` | **Parcial:** só municípios |
| Explorador da despesa por função e subfunção | `dimensoes/economica?indicador=despesa_funcao_liquidada&municipio_id=1505536` | **Pronto** para as cidades; troque `liquidada` por `empenhada` ou `paga`, e acrescente `_por_habitante` para a outra medida |

### Despesa por habitante e as médias de comparação

Há duas famílias, com populações diferentes:

| Família | Anos | População | Médias |
| --- | --- | --- | --- |
| `despesa_funcao_<etapa>_por_habitante` | 2013 a 2025 | IBGE: estimativa, e o Censo em 2022 e 2023; o `aviso` diz qual | não tem |
| `despesa_total_<etapa>_por_habitante` | 2019 em diante | a declarada na DCA | grupos `demais_ri`, `mineradores_pa`, `mineradores_br` e outros |

**Não misture as duas no mesmo gráfico.** Para comparar com médias, use a segunda inteira, por exemplo `dimensoes/economica?indicador=despesa_total_liquidada_por_habitante&categoria=20`. Para a série longa das cidades, use a primeira, sem as médias. As duas estão só na dimensão econômica, mesmo para saúde ou educação.

### Funções e subfunções

- Monte a lista a partir de `categoria` e `categoria_nome`, não de uma lista fixa (F26).
- Código de dois dígitos é função (`12`); com ponto, subfunção (`12.361`). Há também `12.999` e `12.demais`, os restos da função.
- `total` é a despesa inteira. Não some funções com subfunções.

## Dimensão social

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Evolução da população | `dimensoes/social?indicador=populacao_estimada&indicador=populacao_censitaria` | **Parcial:** desde 2001, só municípios. Não há 2007 nem 2010; 2022 e 2023 são do Censo, em outro indicador. Mostre a quebra, sem ligar a linha |
| Despesa per capita em educação | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=12` | **Parcial** ([médias](#despesa-por-habitante-e-as-médias-de-comparação)) |
| Despesa em educação por subfunção | `dimensoes/social?indicador=despesa_funcao_liquidada&ano_inicio=2024&ano_fim=2024` | **Conta** (subfunções `12.*` ÷ `12`) |
| Despesa per capita em saúde | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=10` | **Parcial** |
| Despesa per capita em assistência social | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=08` | **Parcial** |
| Despesa per capita em segurança pública | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=06` | **Parcial** |

**Sem dado:**

- **População:** Crescimento médio anual da população; Estrutura etária da população; Pirâmide etária de Parauapebas; Pirâmide etária de Canaã dos Carajás.
- **Emprego e renda:** Evolução do emprego formal (Novo CAGED); Emprego formal como % da população; Emprego formal por setor; Remuneração média do trabalhador formal; Vínculos por escolaridade do trabalhador formal; Rendimento domiciliar mensal per capita; Nível de instrução por sexo; Canaã dos Carajás: trabalho por sexo.
- **Educação e saúde:** Notas do IDEB; Distorção idade-série; Gasto por aluno × IDEB dos anos iniciais; Mortalidade em menores de 5 anos; Cobertura da atenção primária à saúde; Gasto per capita em saúde × mortalidade infantil.
- **Pobreza e segurança:** Famílias pobres no CadÚnico; CadÚnico e Bolsa Família; Pobreza; Taxa de homicídio por arma de fogo; Violência.
- **Moradia:** Infraestrutura dos domicílios; População residente em favelas e comunidades urbanas; Características do entorno dos domicílios; População por situação do domicílio; Número de veículos.

## Dimensão ambiental

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Saneamento: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=17` | **Parcial** ([médias](#despesa-por-habitante-e-as-médias-de-comparação)) |
| Gestão ambiental: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=18` | **Parcial** |

**Sem dado:**

- **Uso do solo:** Cobertura florestal na RI Carajás em 1985; Cobertura florestal na RI Carajás em 2023; Uso da terra: floresta; Uso do solo: área urbana; Percentual de uso da terra; Dinâmica de uso do solo em Canaã dos Carajás.
- **Emissões e saneamento:** Emissão de CO2 equivalente; Emissões por setor; Saneamento nos domicílios; Despesa em saneamento × domicílios com esgoto adequado.

## Dimensão institucional

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Administração geral: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&categoria=04&ano_inicio=2024&ano_fim=2024` | **Parcial** ([médias](#despesa-por-habitante-e-as-médias-de-comparação)) |

**Sem dado:**

- **Índices:** Barômetro da Sustentabilidade; Índice de Desenvolvimento Sustentável das Cidades (IDSC); IDSC por objetivo de desenvolvimento sustentável; Receita per capita e IDSC: grupos AA, AB, BA e BB; Receita per capita alta e IDSC baixo (grupo AB), por faixa de receita; Ranking de competitividade dos municípios.
- **Gestão:** Qualidade da informação contábil e fiscal no Siconfi; Conselhos municipais ativos; Servidores com ensino superior.

## Exploradores da despesa por dimensão

Pela RN-ENT-12, cada dimensão terá um explorador só com as suas funções (F27). Hoje a API manda todas as funções às quatro dimensões, e `categoria` aceita um valor por vez. Até haver um filtro por função, peça a despesa do município e do ano, por exemplo `dimensoes/ambiental?indicador=despesa_funcao_liquidada&municipio_id=1505536&ano_inicio=2024&ano_fim=2024` (84 linhas em 26/12/2026), e separe pelos dois primeiros dígitos de `categoria`:

| Dimensão | Funções |
| --- | --- |
| Social | 06, 08, 09, 10, 11, 12, 13, 14, 16, 27 |
| Ambiental | 17, 18 |
| Institucional | 01, 02, 03, 04, 28 |
| Econômica | todas, mais o `total` |

## O que a API não entrega

### Contas que a API não entrega

O portal já faz algumas destas contas em `src/Utils/integracaoApi.ts`. F28 pede que as páginas da CFEM não tenham cálculo próprio. Em 26/12/2026 o mantenedor decidiu que toda conta sai pronta da API (RN-ENT-01): o front-end só arredonda, ordena, filtra e desenha. Até a API entregar uma conta desta lista, não a acrescente ao portal.

| Conta | Onde aparece |
| --- | --- |
| Soma de duas cidades no período inteiro, numa linha só | Página inicial (na arrecadação) |
| Quantas vezes a média | Arrecadação e distribuição |
| Pará menos a RI, por destino | Fluxo da distribuição |
| Índice 2010 = 100 e participação da cidade no PIB da RI | Econômica |
| Média anual dos preços mensais | Econômica |
| Setor ÷ valor adicionado total | Econômica |
| Item ÷ receita corrente | Econômica |
| Função ÷ despesa total; subfunção ÷ função | Econômica e social |

### Dados que faltam no que já existe

- Médias da RI e dos mineradores para o PIB per capita, o investimento por habitante e a despesa por habitante com a população do IBGE.
- Médias da CFEM por substância, por titular ou para um recorte que não comece em janeiro.
- Ranking e participação das autuações; filtro de titular pessoa física ou jurídica.
- Posição do município no ranking nacional da CFEM.
- CFEM declarada antes de 2019; transferências do SUS e do FUNDEB.

O que vai entrar, e em que ordem, é decisão do mantenedor; os itens com prazo estão no [backlog](../produto/backlog.md).

## O que ajustar em `frontend/`

| Onde | Ajuste |
| --- | --- |
| `src/Services/api.ts` | Não há função para `agregacoes`, de que dependem as duas páginas da CFEM |
| `src/Types/api.ts` | Faltam em `Observacao`: `conferencia`, `aviso`, `municipios_na_media`, `territorio_id`, `territorio_nome`, `conta_contabil`, `substancia`, `titular_id`, `titular_nome` e os campos do auto de infração. Falta o tipo da resposta de `agregacoes` |
| `src/Utils/integracaoApi.ts`, `filtrosApiPorDimensao` | Pedir os indicadores novos: `pib_per_capita`, impostos, `_por_habitante`, `populacao_censitaria`. A resposta fica maior: confira o limite de 2 MB dos testes de contrato |
| `src/Utils/integracaoApi.ts`, investimento | O texto "per capita aguarda população publicada" fica desatualizado: há `investimento_pago_por_habitante` |
| `ExploradorDespesa.tsx` | O texto diz que a medida por habitante aguarda dados; ela já existe. A lista de funções e o código das subfunções estão em F26 |
| `StatusApiDimensao.tsx` e `HomePage.tsx` | "Dados oficiais conferidos" não vale para tudo: parte da despesa é `divergente` ou `sem referência` |
| Números com o selo "Dados reais" vindos da palestra | Troque pela API onde a tabela diz **Pronto**. O resto depende da decisão em aberto sobre o selo ([pendências](../regras-de-negocio/pendencias.md), seção 2) |

Quando um indicador é acrescentado à consulta do portal, `backend/tests/contrato/test_contrato_frontend.py` confere se a API o conhece.
