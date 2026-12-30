# O que o front-end consome da API

Este guia diz, tela por tela, qual consulta da API alimenta cada gráfico, como ler a resposta e o que a API ainda não entrega. Ele cobre:

- o portal ([protótipo](https://victorsantiago.github.io/obcefem/), as mesmas telas de `frontend/`): página inicial e as quatro dimensões;
- as páginas de arrecadação e de distribuição da CFEM, hoje na `obcefem_api` (F28 das [pendências do front-end](../adr/pendencias-implementacao-adr-019.md)).

O contrato completo, com todos os campos, é o [openapi-producao.yaml](../api/openapi-producao.yaml). As telas foram lidas em 26/12/2026.

**Em resumo:** dos 73 gráficos do portal, 26 têm dado na API, no todo ou em parte: 17 na dimensão econômica, 6 na social, 2 na ambiental e 1 na institucional. O explorador da despesa também tem. Os outros 47 seguem sem dado. As duas páginas da CFEM podem ser montadas quase inteiras com a API; o que falta está [no fim](#o-que-a-api-não-entrega).

**Antes de usar:** as séries descritas aqui só existem depois que três coisas acontecerem, nesta ordem:

1. a fila de PRs, do #109 até o que traz as contas prontas, entrar na `develop` e na `main`;
2. rodarem as coletas da CFEM, da CFEM recebida, das autuações, do SICONFI, do PIB e da população;
3. `publicar-pacote.yml` montar um pacote novo.

Com um pacote válido anterior às contas prontas, as séries disponíveis continuam acessíveis. O JSON da dimensão informa as lacunas, e o cabeçalho `X-Indicadores-Ausentes` identifica as séries que ainda não existiam no pacote, inclusive no CSV.

## Convenções deste guia

- As consultas começam com `/api/v1/`. O mesmo caminho com `.csv` antes do `?` baixa as mesmas linhas, com fonte, método e limitações (RN-ENT-05).
- Um CSV vazio de `/agregacoes` traz apenas os nomes das colunas. O cabeçalho HTTP `Link` indica o JSON do mesmo recorte com `rel="alternate"`, para consultar as notas de leitura e a cobertura, como `meses_ausentes`. Resolva o endereço relativo à URL da resposta CSV.
- `{foco}` é `municipio_id=1505536&municipio_id=1502152` (Parauapebas e Canaã dos Carajás).
- `{demais}` são os outros dez municípios da RI: `municipio_id=` com 1501576, 1501758, 1502772, 1502954, 1504208, 1505494, 1505635, 1507151, 1507458 e 1507508, repetido para cada um.
- Os anos nas consultas são exemplos; troque pelos do filtro da tela.

| Situação | O que quer dizer |
| --- | --- |
| **Pronto** | a consulta traz tudo o que o gráfico mostra |
| **Parcial** | falta parte das séries, dos anos ou das comparações |
| **Sem dado** | nada publicado; o gráfico continua com o rótulo de dados fictícios (RN-ENT-11) |

## Como ler as respostas

### As rotas

| Rota | Para quê |
| --- | --- |
| `dimensoes/{dimensao}` | séries por município, ano ou mês, e médias já calculadas |
| `agregacoes/{indicador}` | somas, participação e ranking da CFEM na RI, com filtros livres ([guia](agregacoes-cfem.md)) |
| `resumos/{indicador}` | variação entre anos, soma, maior e menor valor de cada série ([como usar](#nenhuma-conta-fica-no-front-end)) |
| `indicadores/valor-real` | quais indicadores têm versão real, e qual é ela ([botão nominal e real](#o-botão-nominal-e-real)) |
| `indicadores/status` | o que está publicado, com fonte, método e limitações |
| `/saude` (sem `/api/v1`) | se há pacote válido no ar |

### Filtros

- **Peça sempre `indicador`.** A dimensão econômica inteira passa de 25.000 linhas e responde 422. O parâmetro pode ser repetido.
- **Em `dimensoes`, só `indicador` se repete.** Dois `municipio_id` não dão erro: vale o último. Para as duas cidades, peça sem o filtro e separe as linhas, ou faça duas consultas. Em `agregacoes`, `municipio_id`, `substancia` e `titular_id` se repetem.
- **`categoria` é exata.** `categoria=12` traz só a função Educação, sem as subfunções.
- **`municipio_id` não tira as médias de grupo**, que continuam na resposta. Filtre por `nivel_territorial`.
- **Parâmetro desconhecido é ignorado, sem erro.** Um nome digitado errado devolve o total sem filtro.
- **`periodicidade=anual`:** a CFEM por município exige o ano fechado e os meses validados. A edição da distribuição de 2025 sem julho admite os demais 11 meses, com aviso de cobertura. Os preços continuam na série mensal.
- **`agrupar` substitui o padrão.** Sem ele, `agregacoes` separa por ano. Com `agrupar=municipio` e sem `ano`, a soma é a do período inteiro.

### Valores

| Campo | Cuidado |
| --- | --- |
| `valor` | vem como texto decimal (`"305771.00"`), ou nulo. Nulo e linha que falta são lacuna, nunca zero (RN-MOD-12) |
| `unidade` | o PIB e o valor adicionado vêm em **mil reais** (`BRL mil nominal`); o resto do dinheiro, em reais correntes, sem correção pela inflação. Nos `*_real`, a unidade traz a data-base (`BRL de dezembro de 2025 (IPCA)`) |
| `nivel_territorial` | `município`, `RI`, `grupo`, `estado`, `pais` ou `global`. **Filtre antes de desenhar:** o indicador `pib` tem municípios, Pará e Brasil juntos |
| `grupo` | qual média é, quando o nível é `grupo`; `municipios_na_media` diz quantos municípios entraram |
| `categoria` e `categoria_nome` | função ou subfunção da despesa, destino da CFEM ou tipo de média. Para mostrar na tela, use `categoria_nome` |
| `estado_validacao` | marque como provisório só o ponto que vem `provisório` (F23) |
| `mes_referencia` | último mês incluído num ano ainda aberto: diga "até outubro" |
| `conferencia` | `conferido`, `divergente` ou `sem referência`; nas médias de grupo, um texto. `divergente` é publicado: mostre a marca, não esconda o dado |
| `aviso` | ressalva daquela observação; deve ficar junto do dado |
| `parcial` | só em `agregacoes`: a soma não cobre todos os meses pedidos |

As médias de `grupo` da CFEM declarada (`demais_ri` a `nao_produtores_br`, na tabela) não incluem Parauapebas nem Canaã dos Carajás; `municipios_pa` e `municipios_br` incluem. Os anos variam, e o grupo pode ser pequeno: em 2021, `mineradores_pa` tem um só município. Mostre o `aviso` e o número de municípios.

| `grupo` | Quem é | Anos na despesa por habitante |
| --- | --- | --- |
| `demais_ri` | os outros municípios da RI | 2019 a 2026 |
| `mineradores_pa` / `mineradores_br` | municípios mineradores do Pará / do Brasil | 2021 a 2026 / 2019 a 2026 |
| `produtores_pa` / `produtores_br` | os que recebem CFEM como produtores | 2021 a 2026 / 2019 a 2026 |
| `nao_produtores_pa` / `nao_produtores_br` | os demais | só 2022 / 2019 a 2022 |
| `municipios_pa` / `municipios_br` | todos os que têm a DCA; só no investimento sobre a despesa, de 2019 a 2025 | não há |
| `maiores_mineradores` | os 10 municípios do Brasil que mais recebem CFEM, sem as duas cidades; só nos indicadores `*_maiores_mineradores`, e é razão das somas, não média ([nota](#a-linha-dos-maiores-mineradores)) | 2013 a 2025, sem 2014 (na paga, também sem 2020) |
| `maiores_mineradores_para` | os 10 municípios do Pará que mais geraram CFEM de 2015 a 2024, sem as duas cidades: 8; nas médias da CFEM `*_media_maiores_mineradores_para` ([nota](#a-média-dos-mineradores-do-pará-na-cfem)) e na composição da receita corrente, que é razão das somas, não média ([nota](#os-mineradores-do-pará-na-composição-da-receita)) | não há; na CFEM, 2013 a 2026; na composição, 2013 a 2025, sem 2016 |
| `mineradores_ri` / `nao_mineradores_ri` | Parauapebas, Canaã dos Carajás, Marabá e Curionópolis / os outros 8 da RI; só nos indicadores `despesa_funcao_<etapa>_por_habitante_grupos_ri`, e é razão das somas, não média ([nota](#mineradores-e-não-mineradores-da-ri)) | 2013 a 2025 / 2017 a 2024 |

### O botão nominal e real

O portal terá um botão para alternar entre o valor nominal e o valor real, corrigido pelo IPCA (RN-MOD-28). O front-end só troca o nome do indicador; a conta fica na API.

1. Ao abrir, leia `indicadores/valor-real` uma vez. Cada item traz o par e o rótulo:

   ```json
   {"indicador_nominal": "pib", "indicador_real": "pib_real", "indice": "IPCA", "data_base": "2025-12",
    "rotulo": "em poder de compra de dezembro de 2025 (IPCA), não é o crescimento real do IBGE"}
   ```

2. Se o indicador do gráfico está num par, ative o botão. Se não está, desative.
3. No clique, repita a mesma consulta com o outro nome do par. Rota, filtros e formato não mudam, inclusive no CSV:

   ```
   dimensoes/economica?indicador=cfem_arrecadada&periodicidade=anual&municipio_id=1505536
   dimensoes/economica?indicador=cfem_arrecadada_real&periodicidade=anual&municipio_id=1505536
   ```

   Vale também em `agregacoes/cfem_arrecadada_real?...` e `resumos/cfem_arrecadada_real?...`.
4. Mostre o `rotulo` no eixo ou no título. No PIB, ele é obrigatório por inteiro (RN-MOD-28). O par também vem em cada resposta, em `status[].valor_real` (`status.valor_real` nas agregações e nos resumos).

Não monte o nome com o sufixo, nem escreva a data-base no código: ela muda sozinha todo mês de janeiro. Não ponha o nominal e o real no mesmo eixo.

**O gráfico abre no nominal** (decisão de 28/12/2026, RN-MOD-28), com o botão do valor real visível e o rótulo dizendo qual visão está ativa.

#### Quando não há versão real

Desative o botão nos indicadores que não estão em nenhum par. Pedir o real deles responde 422, com o motivo.

- Percentuais, participações, posições, população e contagens.
- Preços de ferro e cobre, que são em dólar.
- O próprio `ipca`, que é um índice.
- As médias da CFEM `*_acumulada` (de janeiro até o mês) e `*_periodo` (vários anos somados).

Enquanto o pacote não trouxer o IPCA, a lista vem vazia: desative o botão em tudo.

#### Onde as duas visões diferem

| Caso | O que a versão real faz |
| --- | --- |
| Ano em aberto, em valor anual | vem com `valor` nulo e o motivo no `aviso`; em `agregacoes`, fica fora, com nota. Mensal e parte do ano (`mes_fim`) têm valor |
| Soma dos 12 meses | não é igual ao total anual: o mês usa o índice do mês, e o ano, a média do ano. Peça o total anual pronto |
| `comparar_media` em `agregacoes` | só por ano inteiro (`agrupar=ano`, sem recorte de meses); nos outros casos, 422 |
| Dimensão sem o filtro `indicador` | traz só os nominais: o real precisa ser pedido pelo nome |
| Participações (`participacao`) | podem mudar pouco numa soma de vários anos, porque cada ano pesa pelo seu índice |

#### Não compare com os números do `obcefem`

Os valores do `obcefem` são reais **a preços de abril de 2026**, corrigidos pelo índice de dezembro de cada ano. Os da API são de dezembro do último ano fechado, corrigidos pela média do ano. Os números não batem, e isso não é erro. Troque a série inteira; não misture as duas no mesmo gráfico.

### Erros e cache

| Resposta | O que fazer |
| --- | --- |
| 404 | dimensão inexistente, ou indicador sem agregação |
| 422 | filtro inválido ou recorte grande; `detail` pode ser texto ou lista |
| 503 | pacote indisponível ou inválido. Exiba o aviso de indisponibilidade. Identifique os dados de demonstração com seu próprio rótulo |
| 304 | nada mudou. O navegador já trata, pelo `ETag` |

## Página inicial

| Elemento | Consulta | Situação |
| --- | --- | --- |
| Arrecadado pelas duas cidades | `agregacoes/cfem_arrecadada?ano_inicio=2022&agrupar=periodo&{foco}` | **Pronto.** Com o ano aberto, vem `parcial` |
| Cota municipal (60%) | `agregacoes/cfem_estimada?categoria=municipio&agrupar=categoria&ano_inicio=2022&{foco}` | **Pronto.** É estimativa pela lei, não repasse. Com o ano aberto, vem `parcial` |
| Receita declarada pelas duas cidades | `resumos/receita_cfem_declarada?somar_municipios=true&{foco}` | **Pronto** (campo `soma`), desde 2019. Só anos fechados. Não some com a de 2013 a 2018 |
| Despesa das duas cidades | `resumos/despesa_funcao_liquidada?somar_municipios=true&categoria=total&{foco}` | **Pronto** (campo `valor_final`; o ano está em `ano_final`) |
| Resultados | | **Sem dado** (ver a dimensão social) |
| Cartões: CFEM no ano | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2025&ano_fim=2025&{foco}` | **Pronto** |
| Cartões: percentual por substância | `agregacoes/cfem_arrecadada?agrupar=substancia&municipio_id=1505536&ano_inicio=2025&ano_fim=2025` | **Pronto** (campo `participacao`) |
| Cartões: população do Censo 2022 | `dimensoes/social?indicador=populacao_censitaria&ano_inicio=2022&ano_fim=2023` | **Pronto.** 2022 é a primeira apuração e 2023, a relação enviada ao TCU: escolha uma e cite |
| Cartões: posição no Brasil em CFEM | `dimensoes/economica?indicador=cfem_arrecadada_posicao&categoria=brasil&ano_inicio=2025&ano_fim=2025&{foco}` | **Pronto:** `valor` é a posição e vem como texto decimal (`1.00`); mostre como inteiro. Com `categoria=para`, a posição no Pará. O total de municípios está em `cfem_arrecadada_municipios_no_ranking`, sem filtro de município nem de categoria |
| Receita declarada × execução (em breve) | `dimensoes/economica?indicador=percentual_cfem_executada_liquidada&indicador=receita_cfem_declarada` | **Pronto** desde 2019, com lacunas em município e ano com a CFEM em fonte misturada. O repasse da ANM é uma série própria, `cfem_recebida` |

Quando a cota estimada e a CFEM recebida aparecerem juntas, diga qual é qual. Elas não se somam (RN-CFE-26).

## Página de arrecadação da CFEM

| Elemento | Consulta | Situação |
| --- | --- | --- |
| Total da região por ano | `agregacoes/cfem_arrecadada?ano_inicio=2015&ano_fim=2025` | **Pronto** |
| As duas cidades somadas e o peso delas | `agregacoes/cfem_arrecadada?base=ri&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| Evolução anual: Parauapebas e Canaã | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| As duas cidades somadas no período inteiro | `agregacoes/cfem_arrecadada?agrupar=periodo&base=ri&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto**, numa linha só |
| Evolução anual: demais municípios | `agregacoes/cfem_arrecadada?ano_inicio=2015&ano_fim=2025&{demais}` | **Pronto** |
| Participação na região | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&base=ri&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto** |
| Médias da RI, do Pará e do Brasil | `dimensoes/economica?indicador=cfem_arrecadada_media&categoria=com_registro` | **Pronto** por ano |
| As mesmas, de janeiro até um mês | `dimensoes/economica?indicador=cfem_arrecadada_media_acumulada&categoria=com_registro` | **Pronto:** use a linha com `mes` igual ao último mês; os meses não se somam |
| "Quantas vezes a média" | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&comparar_media=com_registro&ano_inicio=2015&ano_fim=2025&{foco}` | **Pronto:** `vezes_media_ri`, `vezes_media_para`, `vezes_media_brasil` e `vezes_media_maiores_mineradores_para`. Com `mes_fim`, usa a média de janeiro até aquele mês. Para os anos somados numa linha por município, tire `agrupar=ano` |
| Substâncias | `agregacoes/cfem_arrecadada?agrupar=substancia&agrupar=municipio&ano_inicio=2025&ano_fim=2025` | **Pronto** |
| Ranking dos municípios | `agregacoes/cfem_arrecadada?agrupar=municipio&ano_inicio=2015&ano_fim=2025` | **Pronto**, já em ordem |
| Série mensal | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=mes&agrupar=municipio&ano_inicio=2024&{foco}` | **Pronto.** Mês em lançamento não é publicado; destaque os `provisório` |
| Município × ano (calor) e tabela | `agregacoes/cfem_arrecadada?agrupar=ano&agrupar=municipio&ano_inicio=2015&ano_fim=2025` | **Pronto.** A linha de total é a primeira consulta desta tabela |
| Maiores titulares | `agregacoes/cfem_arrecadada?agrupar=titular&limite=10&ano_inicio=2025&ano_fim=2025&municipio_id=1505536` | **Pronto.** `titular_nome` pode faltar; mostre então o CNPJ |
| Autuações por ano, total da RI | `agregacoes/cfem_autuada?ano_inicio=2015&ano_fim=2026` | **Pronto.** Ano sem autuação não tem linha: deixe o vazio, sem zero |
| Autuações: ranking dos municípios | `agregacoes/cfem_autuada?agrupar=municipio&ano_inicio=2015&ano_fim=2026` | **Pronto:** `posicao`, `participacao` e `valor_base` (o total). Município sem autuação não aparece na lista; `notas` diz quais |
| Autuações: participação na região, por ano | `agregacoes/cfem_autuada?agrupar=ano&agrupar=municipio&base=ri&ano_inicio=2015&ano_fim=2026&{foco}` | **Pronto** |
| Autuações: maiores titulares | `agregacoes/cfem_autuada?agrupar=titular&limite=10&ano_inicio=2015&ano_fim=2026&{foco}` | **Pronto.** Diga que é cobrança sujeita a recurso (RN-CFE-17) |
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
| Titular pessoa física ou jurídica | `tipo_titular=fisica` ou `tipo_titular=juridica`; para os dois, omita. Vale em todas as consultas de `agregacoes/cfem_arrecadada` e `agregacoes/cfem_autuada` desta página, com os outros filtros. Exceção: com `comparar_media` responde 422, porque não há média por tipo; esconda as médias e o "quantas vezes a média" |
| O que o filtro de tipo deixa fora | o valor sem tipo declarado pela ANM não é de nenhum dos dois. Nos 12 municípios não há esse caso depois da próxima coleta da CFEM; até ela, ficam fora R$ 18.761.146,35 de Parauapebas, de janeiro a junho de 2004. `notas` e o `aviso` da linha dizem quanto. Ano ou município sem linha não tem registro do tipo: não mostre zero |
| Filtros nas autuações | período em anos, `municipio_id`, `substancia`, `titular_id` e `tipo_titular`. Autuação não tem mês: `mes_inicio`, `mes_fim` e `agrupar=mes` respondem 422 |
| Filtros nas médias | anos somados: `cfem_arrecadada_media_periodo` com `categoria=com_registro.2015&ano_inicio=2025&ano_fim=2025` (de 2015 a 2025). Uma substância, por ano: `cfem_arrecadada_media_substancia` com `categoria=com_registro.FERRO`. Não há média por titular nem por tipo de titular, de substância em vários anos ou em parte do ano, nem de recorte que não comece em janeiro |

Valor autuado é o do auto de cobrança, não é pagamento, e a ANM pode alterá-lo. Não some com a arrecadação.

## Página de distribuição da CFEM

Tudo aqui é estimativa pela lei. Para a chave "regra atual simulada", troque `cfem_estimada` por `cfem_estimada_regra_atual`, e `cfem_cota_municipal_media` por `cfem_cota_municipal_regra_atual_media` (nos mineradores do Pará, `cfem_cota_municipal_regra_atual_media_maiores_mineradores_para`).

| Elemento | Consulta | Situação |
| --- | --- | --- |
| Destinos por ano, região | `agregacoes/cfem_estimada?agrupar=ano&agrupar=categoria&ano_inicio=2015&ano_fim=2025` | **Pronto.** O mesmo com `{foco}` ou uma cidade |
| Percentuais da regra | texto: até 2017, 65% município, 23% estado e 12% União; desde 2018, 60%, 15%, 15% afetados e 10% União | **Pronto**, como texto (RN-CFE-25) |
| Fluxo: Parauapebas e Canaã | `agregacoes/cfem_estimada?agrupar=municipio&agrupar=categoria&ano_inicio=2022&ano_fim=2025&{foco}` | **Pronto** |
| Fluxo: demais da região | `agregacoes/cfem_estimada?agrupar=categoria&ano_inicio=2022&ano_fim=2025&{demais}` | **Pronto** |
| Fluxo: demais do Pará | `agregacoes/cfem_estimada?agrupar=periodo&agrupar=categoria&base=para&ano_inicio=2022&ano_fim=2025` | **Pronto:** `resto_da_base` é o Pará menos a região. Só anos fechados |
| Cota municipal × médias | `dimensoes/economica?indicador=cfem_cota_municipal_media&categoria=com_registro` | **Pronto.** Para a linha dos mineradores do Pará, acrescente `indicador=cfem_cota_municipal_media_maiores_mineradores_para` ([nota](#a-média-dos-mineradores-do-pará-na-cfem)) |
| Cota: quantas vezes a média | `agregacoes/cfem_estimada?categoria=municipio&agrupar=ano&agrupar=municipio&comparar_media=com_registro&ano_inicio=2022&ano_fim=2025&{foco}` | **Pronto** |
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
| Dinâmica econômica: PIB | `dimensoes/economica?indicador=pib_indice` | **Pronto:** 2010 = 100, até 2023; municípios, RI, Pará e Brasil. O ano-base está em `unidade` |
| Participação no PIB da RI Carajás | `dimensoes/economica?indicador=participacao_municipio_no_pib_ri` | **Pronto** |
| Participação da RI no Pará e no Brasil (novo) | `dimensoes/economica?indicador=participacao_pib_para&indicador=participacao_pib_brasil` | **Pronto** |
| PIB per capita | `dimensoes/economica?indicador=pib_per_capita&indicador=pib_per_capita_ri&indicador=pib_per_capita_maiores_mineradores&indicador=pib_per_capita_brasil` | **Pronto** para os municípios (valor do IBGE), a RI, os [maiores mineradores](#a-linha-dos-maiores-mineradores) e o [Brasil](#a-linha-do-brasil-no-pib-per-capita) (calculados pelo observatório; 2010 ausente; no Brasil, 2012 vem com `conferencia` = `divergente`). Mostre o `aviso` de 2023, cujo denominador é o Censo 2022 |
| Valor adicionado por setor | `dimensoes/economica?indicador=percentual_setor_no_vab&ano_inicio=2021&ano_fim=2021` | **Parcial:** vai até 2021, municípios e RI, e a indústria extrativa não vem separada |
| Atividades de maior valor adicionado (novo) | `dimensoes/economica?indicador=atividade_principal_vab` | **Pronto** até 2021: as três maiores. `valor` é a posição; o nome está em `categoria_nome` |
| Preço do minério de ferro | `dimensoes/economica?indicador=preco_minerio_ferro_spot_media_anual` | **Parcial:** desde 2009, só anos com os 12 meses; o ano aberto está na mensal, `preco_minerio_ferro_spot`. A série de 1985 a 2005, `preco_minerio_ferro_contrato`, tem outra unidade; não emende as duas |
| Preço do cobre | `dimensoes/economica?indicador=preco_cobre_media_anual` | **Pronto.** Desde 2000; o ano aberto está na mensal, `preco_cobre` |
| Cota municipal da CFEM | `agregacoes/cfem_estimada?categoria=municipio&agrupar=ano&agrupar=municipio&ano_inicio=2013&ano_fim=2025&{foco}` | **Pronto.** As médias da RI e do Brasil estão em `cfem_cota_municipal_media`, e a dos mineradores do Pará, em `cfem_cota_municipal_media_maiores_mineradores_para` ([consulta e rótulo](#a-média-dos-mineradores-do-pará-na-cfem)) |
| Composição das receitas correntes de Canaã dos Carajás | `dimensoes/economica?indicador=percentual_na_receita_corrente&municipio_id=1502152` | **Parcial:** a CFEM declarada começa em 2019. De 2013 a 2018 não a acrescente à pilha: ver [a nota](#cfem-declarada-antes-e-depois-de-2019) |
| Composição das receitas correntes | `dimensoes/economica?indicador=percentual_na_receita_corrente&indicador=percentual_na_receita_corrente_maiores_mineradores_para&indicador=percentual_na_receita_corrente_brasil&ano_inicio=2024&ano_fim=2024` | **Pronto.** Empilhe `cfem_declarada`, `cota_parte_icms`, `cota_parte_fpm`, `transferencias_sus`, `transferencias_fundeb`, `impostos_proprios` e `demais`; `iptu` e `issqn` já estão em `impostos_proprios`. Use o `categoria_nome` de `demais`: enquanto o pacote tiver uma coleta do SICONFI anterior a 28/12/2026, SUS e FUNDEB não saem e ele diz que os inclui. Mostre o `aviso`, que diz a conta que o município não declarou. Em reais, `transferencias_sus` e `transferencias_fundeb`. Linha do Brasil desde 2013, quando completar o primeiro ciclo mensal da coleta nacional: ver [a nota](#as-linhas-do-brasil-nas-finanças) |
| Divisão do ICMS repassado aos municípios da RI Carajás | `dimensoes/economica?indicador=participacao_icms_na_ri&ano_inicio=2023&ano_fim=2023` | **Pronto.** A parte da RI no Pará é `participacao_ri_no_icms_pa` |
| Impostos próprios | `dimensoes/economica?indicador=percentual_impostos_no_pib&indicador=percentual_impostos_na_receita_corrente&ano_inicio=2023&ano_fim=2023` | Municípios, RI e Pará conforme a cobertura de cada série. O percentual estadual sobre o PIB exige DCA de todo o universo coberto pelo PIB estadual. A disponibilidade da razão sobre a receita é independente |
| Peso da CFEM na receita corrente | `dimensoes/economica?indicador=percentual_na_receita_corrente&categoria=cfem_declarada` e, de 2013 a 2018, `dimensoes/economica?indicador=percentual_cfem_declarada_dca_na_receita_corrente` | **Pronto** em duas séries separadas; ver [a nota](#cfem-declarada-antes-e-depois-de-2019) |
| Canaã dos Carajás: despesa por função | `dimensoes/economica?indicador=despesa_funcao_liquidada_percentual&municipio_id=1502152` | **Pronto.** Função ÷ total; subfunção ÷ função |
| Urbanismo: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&indicador=despesa_funcao_liquidada_por_habitante_maiores_mineradores&indicador=despesa_funcao_liquidada_por_habitante_brasil&categoria=15` | **Parcial:** municípios, RI (2017 a 2024) e maiores mineradores (2013 a 2025, sem 2014). Linha do Brasil desde 2013, quando completar o primeiro ciclo mensal da coleta nacional: ver [a nota](#as-linhas-do-brasil-nas-finanças). Ver também [as médias de comparação](#despesa-por-habitante-e-as-médias-de-comparação) |
| Agricultura: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&indicador=despesa_funcao_liquidada_por_habitante_grupos_ri&indicador=despesa_funcao_liquidada_por_habitante_maiores_mineradores&indicador=despesa_funcao_liquidada_por_habitante_brasil&categoria=20` | **Parcial:** idem, e [mineradores (2013 a 2025) e não mineradores da RI (2017 a 2024)](#mineradores-e-não-mineradores-da-ri) |
| Investimentos como % da despesa total | `dimensoes/economica?indicador=percentual_investimento_na_despesa` | **Pronto:** municípios, RI (2017 a 2024) e grupos |
| Investimento per capita | `dimensoes/economica?indicador=investimento_pago_por_habitante&indicador=investimento_pago_por_habitante_ri&indicador=investimento_pago_por_habitante_maiores_mineradores&indicador=investimento_pago_por_habitante_brasil&ano_inicio=2024&ano_fim=2024` | **Parcial:** municípios, RI (2017 a 2024) e maiores mineradores (2013 a 2025, sem 2014 e 2020). Linha do Brasil desde 2013, quando completar o primeiro ciclo mensal da coleta nacional: ver [a nota](#as-linhas-do-brasil-nas-finanças) |
| Explorador da despesa por função e subfunção | `dimensoes/economica?indicador=despesa_funcao_liquidada&municipio_id=1505536` | **Pronto** para as cidades; troque `liquidada` por `empenhada` ou `paga`, e acrescente `_por_habitante` para a outra medida |

### CFEM declarada antes e depois de 2019

São duas fontes, e por isso duas séries:

| Anos | Em reais | Peso na receita corrente | Fonte |
| --- | --- | --- | --- |
| 2013 a 2018 | `receita_cfem_declarada_dca` | `percentual_cfem_declarada_dca_na_receita_corrente` | DCA |
| 2019 em diante | `receita_cfem_declarada` | `percentual_na_receita_corrente`, categoria `cfem_declarada` | MSC (a receita corrente é da DCA) |

- **Consulta em reais:** `dimensoes/economica?indicador=receita_cfem_declarada_dca&indicador=receita_cfem_declarada&municipio_id=1505536`.
- **Consulta do peso:** duas chamadas, as da tabela acima, porque o filtro `categoria=cfem_declarada` esconde o indicador da DCA, que não tem categoria.
- **No gráfico:** duas séries, cada uma com o seu nome e a sua fonte, sem linha entre 2018 e 2019, sem soma e sem variação entre os dois períodos. O percentual já vem pronto.
- **Ausências:** só de 4 a 6 municípios têm valor em cada ano de 2013 a 2018. Mostre lacuna, nunca zero. Não há valor da RI: não some os municípios para fazer um.
- **`conferencia` até 2018:** compara com a CFEM recebida da ANM, e não com outra declaração do município.

### Despesa por habitante e as médias de comparação

Há duas famílias, com populações diferentes:

| Família | Anos | População | Médias |
| --- | --- | --- | --- |
| `despesa_funcao_<etapa>_por_habitante` | 2013 a 2025 | IBGE: estimativa, e o Censo em 2022 e 2023; o `aviso` diz qual | a razão da RI, em `despesa_funcao_<etapa>_por_habitante_ri`, no máximo de 2017 a 2024, e a dos maiores mineradores, em `despesa_funcao_<etapa>_por_habitante_maiores_mineradores`, de 2013 a 2025 |
| `despesa_total_<etapa>_por_habitante` | 2019 em diante | a declarada na DCA | grupos `demais_ri`, `mineradores_pa`, `mineradores_br` e outros |

**Não misture as duas no mesmo gráfico.** Para comparar com os grupos `mineradores_*`, `produtores_*` e `demais_ri`, use a segunda inteira, por exemplo `dimensoes/economica?indicador=despesa_total_liquidada_por_habitante&categoria=20`. Para a série longa das cidades, use a primeira, com as linhas da RI e dos maiores mineradores. As duas estão só na dimensão econômica, mesmo para saúde ou educação.

**A linha da RI (`*_por_habitante_ri`, da despesa e do investimento) é uma razão, não uma média de municípios:** a soma do valor dos 12 dividida pela soma da população dos 12 (RN-MOD-18). No gráfico, use o rótulo "RI Carajás (total por habitante)", e não "média da RI".

- O ano só tem valor com os 12 municípios (RN-TER-02). Sem algum deles, a linha vem com `valor` nulo, e o `aviso` diz quem falta: mostre a lacuna.
- Município que declarou o ano mas não tem linha naquela função conta como zero na conta da RI, se a soma das suas funções fecha com o total declarado (RN-MOD-10, exceção de 28/12/2026). O `aviso` diz quais: mostre-o junto do valor. Na série do próprio município, a função continua sem linha: não desenhe zero.
- Na subfunção, a falta de linha continua sendo falta, e quase todas ficam sem valor da RI.
- `conferencia` é a pior marca entre os 12; quase sempre vem `divergente`.
- O filtro `municipio_id` esconde a linha da RI.

#### A linha dos maiores mineradores

`pib_per_capita_maiores_mineradores`, `investimento_pago_por_habitante_maiores_mineradores` e `despesa_funcao_<etapa>_por_habitante_maiores_mineradores` seguem a conta da RI: a soma dos 10 municípios dividida pela soma da população dos 10. Vêm com `nivel_territorial` = `grupo` e `grupo` = `maiores_mineradores`. No gráfico, use o rótulo "Maiores mineradores do Brasil (total por habitante)", e não "média dos mineradores".

- **Quem é:** Conceição do Mato Dentro, Congonhas, Itabirito, Itabira, Nova Lima, Mariana, São Gonçalo do Rio Abaixo, Ouro Preto e Belo Vale, em Minas Gerais, e Marabá, no Pará. São os que mais receberam CFEM em 2024, sem Parauapebas e Canaã dos Carajás, e a lista é a mesma em todos os anos. Leia-a em `metadados.<indicador>.metodo`, não a escreva no código: ela pode mudar.
- **Não é** `mineradores_br` nem `mineradores_pa`, que são outros municípios, em média simples e com outra população. Não ponha as duas no mesmo gráfico.
- Marabá está também na RI: as duas linhas não são conjuntos separados.
- Valem as mesmas leituras da linha da RI: ano sem algum dos 10 vem nulo, função sem linha conta como zero com aviso, e quase todas as subfunções ficam sem valor.
- O filtro `municipio_id` **não** esconde a linha do grupo.

#### A linha do Brasil no PIB per capita

`pib_per_capita_brasil` é o PIB do Brasil dividido pela população do Brasil, com `nivel_territorial` = `pais` e `territorio_id` = `1`. Usa a mesma população das outras três linhas, e por isso é comparável com elas.

- **Não é o número das Contas Nacionais**, que divide o mesmo PIB por outra população: em 2023, R$ 53.886,67 aqui e R$ 51.693,92 lá. Se alguém perguntar pela diferença, o `aviso` a explica.
- 2010 vem com `valor` nulo: mostre a lacuna.
- 2012 vem com valor e `conferencia` = `divergente`: mostre a marca e o `aviso`. A população do Brasil no SIDRA difere 0,02% da soma dos municípios (RN-VPU-07).
- O filtro `municipio_id` esconde a linha do Brasil.
- A população do Brasil está em `populacao_estimada_brasil` e, em 2022 e 2023, em `populacao_censitaria_brasil`, na dimensão social. `populacao_estimada` e `populacao_censitaria` têm só municípios.

#### As linhas do Brasil nas finanças

Cinco indicadores, com `nivel_territorial` = `pais` e `territorio_id` = `1`: `investimento_pago_por_habitante_brasil`, `despesa_funcao_<etapa>_por_habitante_brasil` (três etapas) e `percentual_na_receita_corrente_brasil`.

- **Ainda sem dados.** Saem depois do primeiro ciclo completo da coleta do Brasil com os anos desde 2013. Até lá, `indicadores/status` traz `sem_dado_validado` com o motivo, e a consulta devolve só as outras linhas.
- **É a soma dos municípios que declararam ÷ a soma da população (ou da receita) deles**, não a média dos municípios. Rótulo sugerido: "Brasil (total dos municípios por habitante)".
- **Mostre o `aviso`:** ele diz quantos municípios entraram, quantos ficaram fora e, nos valores por habitante, a parte da população coberta. `municipios_na_media` traz o número de municípios.
- A função usa a mesma `categoria` da RI (`total` e o código da função). Não há subfunções do Brasil.
- Na composição, as categorias são as de `percentual_na_receita_corrente`, e somam 100% desde 2019. De 2013 a 2018 não há `cfem_declarada` nem `demais`, como na RI.
- O ano só tem valor quando os municípios que declararam somam ao menos 90% da população (RN-ENT-12). No começo do ano, o último ano pode vir com `valor` nulo: mostre a lacuna e o `aviso`.
- São valores nominais, sem conferência com outra publicação (`conferencia` = `sem referência`).
- O filtro `municipio_id` esconde estas linhas.

#### Os mineradores do Pará na composição da receita

`percentual_na_receita_corrente_maiores_mineradores_para` traz a linha "Mineradores do Pará" do gráfico "Composição das receitas correntes", com `nivel_territorial` = `grupo` e `grupo` = `maiores_mineradores_para`. São os [mesmos 8 municípios da CFEM](#a-média-dos-mineradores-do-pará-na-cfem).

- **É a soma da parte nos 8 ÷ a soma da receita corrente dos 8**, como nas linhas da RI e do Brasil, e não a média dos percentuais. Rótulo sugerido: "Mineradores do Pará (total de 8 municípios)".
- **Categorias:** as de `percentual_na_receita_corrente`. `iptu` e `issqn` já estão em `impostos_proprios`: não os empilhe.
- **Anos:** 2013 a 2025. De 2013 a 2018 não há `cfem_declarada` nem `demais`, como na RI.
- **Ausentes, com `valor` nulo e o nome do município no `aviso`:** todas as partes em 2016 (Ipixuna do Pará não entregou a DCA), `transferencias_sus` em 2018 (Terra Santa) e `cfem_declarada` e `demais` em 2019 (Itaituba). Não os mostre como zero nem complete a pilha.
- Marabá e Curionópolis estão nesta linha e na da RI.
- Os outros 6 municípios não têm valor próprio na API.
- **Não é `maiores_mineradores`**, que são 10 municípios do Brasil.
- Enquanto não houver uma coleta do SICONFI posterior ao merge, `indicadores/status` traz `sem_dado_validado` com o motivo.
- O filtro `municipio_id` não esconde esta linha.

#### Mineradores e não mineradores da RI

`despesa_funcao_<etapa>_por_habitante_grupos_ri` traz duas linhas no mesmo indicador, com `nivel_territorial` = `grupo`. Separe-as pelo campo `grupo`:

| `grupo` | Rótulo no gráfico | Municípios | Anos com valor |
| --- | --- | --- | --- |
| `mineradores_ri` | "Mineradores da RI (total por habitante)" | Parauapebas, Canaã dos Carajás, Marabá e Curionópolis | 2013 a 2025 |
| `nao_mineradores_ri` | "Não mineradores da RI (total por habitante)" | os outros 8 | 2017 a 2024 |

- **Quem é minerador:** os 10 municípios do Pará que mais geraram CFEM de 2015 a 2024, pela ANM (RN-TER-09); quatro deles são da RI.
- **É razão das somas, não média** (RN-MOD-18): não use o rótulo "média dos mineradores", que é o do `obcefem`.
- **Os valores não são os do `obcefem`.** Os de lá são médias simples a preços de abril de 2026, e a linha dos mineradores não inclui Canaã dos Carajás ([registro](../registros/mineradores-da-ri-2026-12-28.md)). Os da API são nominais, ou reais de dezembro de 2025 nos `*_real`, com outro método ([nota](#não-compare-com-os-números-do-obcefem)). Troque a série inteira, inclusive a de Canaã; não misture as duas no gráfico.
- **Não confunda com os outros grupos:** `mineradores_pa` e `demais_ri` deixam de fora Parauapebas e Canaã dos Carajás e são médias simples, com outra população; `maiores_mineradores` são 10 municípios do Brasil, quase todos de Minas Gerais.
- Valem as leituras da linha da RI: ano sem algum município do grupo vem nulo, função sem linha conta como zero com aviso, e quase todas as subfunções ficam sem valor.
- Se nenhum município do grupo tem linha na função, o ano vem com zero e `aviso`, ou nulo com o motivo. Em segurança pública, os não mineradores têm zero em 2017 e 2024 e nulo em 2016.
- O filtro `municipio_id` **não** esconde estas linhas.

#### A média dos mineradores do Pará na CFEM

Para o gráfico "Cota municipal da CFEM, 2013–2025", peça as médias numa consulta só:

`dimensoes/economica?indicador=cfem_cota_municipal_media&indicador=cfem_cota_municipal_media_maiores_mineradores_para&categoria=com_registro&ano_inicio=2013&ano_fim=2025`

| Linha | Como achar | Rótulo |
| --- | --- | --- |
| Média da RI | `nivel_territorial` = `RI` | "Média da RI Carajás" |
| Média dos mineradores do Pará | `grupo` = `maiores_mineradores_para` | "Média dos mineradores do Pará (8 municípios)" |
| Média do Brasil | `nivel_territorial` = `pais` | "Média dos municípios do Brasil com CFEM" |

A consulta traz também o Pará (`nivel_territorial` = `estado`), que não está nesse gráfico. Parauapebas e Canaã dos Carajás vêm de `agregacoes/cfem_estimada`.

- **Quem é:** Marabá, Paragominas, Curionópolis, Oriximiná, Itaituba, Juruti, Terra Santa e Ipixuna do Pará. São os 10 do Pará que mais geraram CFEM de 2015 a 2024, sem Parauapebas e Canaã dos Carajás (RN-TER-09). A lista é a mesma em todos os anos e está em `metadados.<indicador>.metodo`.
- **É média por município**, como as outras médias da cota: a soma da cota dos 8 dividida pelo número deles. É estimativa pela lei, não repasse.
- **`categoria`:** `com_registro` ou `todos`. Não há `_sem_foco`, porque as duas cidades nunca entram. As duas opções só diferem em 2013 e 2014, quando um dos 8 não teve CFEM; o `aviso` diz.
- **A média da RI em `com_registro` inclui as duas cidades.** Para tirá-las também dela, peça a RI com `com_registro_sem_foco`, em outra consulta.
- **Não é a média do Pará `com_registro_sem_foco`** (`nivel_territorial` = `estado`): essa conta todo município do estado com CFEM, 71 em 2024, vários só com areia, argila ou água mineral, e é bem menor.
- **Não é `mineradores_pa`**, da CFEM declarada: são os municípios que declararam CFEM ao SICONFI no ano, e a lista muda de um ano para outro.
- **Não é `maiores_mineradores`**, que são 10 municípios do Brasil, em valores por habitante.
- **Versões:** `_acumulada` (de janeiro até o mês) e `_periodo` (vários anos somados, com o primeiro ano em `categoria`). As mesmas existem para a CFEM arrecadada (`cfem_arrecadada_media_maiores_mineradores_para`) e para a regra atual. Não há por substância.
- O filtro `municipio_id` **não** esconde esta linha, embora esconda as médias da RI, do Pará e do Brasil.

### Funções e subfunções

- Monte a lista a partir de `categoria` e `categoria_nome`, não de uma lista fixa (F26).
- Código de dois dígitos é função (`12`); com ponto, subfunção (`12.361`). Há também `12.999` e `12.demais`, os restos da função.
- `total` é a despesa inteira. Não some funções com subfunções.

## Dimensão social

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Evolução da população | `dimensoes/social?indicador=populacao_estimada&indicador=populacao_censitaria&indicador=populacao_estimada_media_ri` | **Parcial:** desde 2001, municípios e a média da RI. Não há 2007 nem 2010; 2022 e 2023 são do Censo, em outro indicador. Mostre a quebra, sem ligar a linha |
| Despesa per capita em educação | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&indicador=despesa_funcao_liquidada_por_habitante_grupos_ri&categoria=12` | **Parcial:** municípios, RI (2017 a 2024) ([médias](#despesa-por-habitante-e-as-médias-de-comparação)) e [mineradores (2013 a 2025) e não mineradores da RI (2017 a 2024)](#mineradores-e-não-mineradores-da-ri); sem Brasil |
| Despesa em educação por subfunção | `dimensoes/economica?indicador=despesa_funcao_liquidada_percentual&ano_inicio=2024&ano_fim=2024` | **Pronto:** use as categorias `12.*` |
| Despesa per capita em saúde | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&indicador=despesa_funcao_liquidada_por_habitante_grupos_ri&categoria=10` | **Parcial:** idem |
| Despesa per capita em assistência social | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&categoria=08` | **Parcial:** municípios e RI (2017 a 2024); os dois grupos da RI também existem, com `_grupos_ri` |
| Despesa per capita em segurança pública | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&indicador=despesa_funcao_liquidada_por_habitante_grupos_ri&categoria=06` | **Parcial:** idem, mas os não mineradores só de 2017 a 2024, com zero ou centavos: quase nenhum declara despesa nesta função |

**Sem dado:**

- **População:** Crescimento médio anual da população; Estrutura etária da população; Pirâmide etária de Parauapebas; Pirâmide etária de Canaã dos Carajás.
- **Emprego e renda:** Evolução do emprego formal (Novo CAGED); Emprego formal como % da população; Emprego formal por setor; Remuneração média do trabalhador formal; Vínculos por escolaridade do trabalhador formal; Rendimento domiciliar mensal per capita; Nível de instrução por sexo; Canaã dos Carajás: trabalho por sexo.
- **Educação e saúde:** Notas do IDEB; Distorção idade-série; Gasto por aluno × IDEB dos anos iniciais; Mortalidade em menores de 5 anos; Cobertura da atenção primária à saúde; Gasto per capita em saúde × mortalidade infantil.
- **Pobreza e segurança:** Famílias pobres no CadÚnico; CadÚnico e Bolsa Família; Pobreza; Taxa de homicídio por arma de fogo; Violência.
- **Moradia:** Infraestrutura dos domicílios; População residente em favelas e comunidades urbanas; Características do entorno dos domicílios; População por situação do domicílio; Número de veículos.

## Dimensão ambiental

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Saneamento: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&categoria=17` | **Parcial:** municípios e RI (2017 a 2024) ([médias](#despesa-por-habitante-e-as-médias-de-comparação)) |
| Gestão ambiental: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&categoria=18` | **Parcial:** municípios e RI (2017 a 2024) |

**Sem dado:**

- **Uso do solo:** Cobertura florestal na RI Carajás em 1985; Cobertura florestal na RI Carajás em 2023; Uso da terra: floresta; Uso do solo: área urbana; Percentual de uso da terra; Dinâmica de uso do solo em Canaã dos Carajás.
- **Emissões e saneamento:** Emissão de CO2 equivalente; Emissões por setor; Saneamento nos domicílios; Despesa em saneamento × domicílios com esgoto adequado.

## Dimensão institucional

| Gráfico | Consulta | Situação |
| --- | --- | --- |
| Administração geral: despesa per capita | `dimensoes/economica?indicador=despesa_funcao_liquidada_por_habitante&indicador=despesa_funcao_liquidada_por_habitante_ri&categoria=04&ano_inicio=2024&ano_fim=2024` | **Parcial:** municípios e RI (2017 a 2024) ([médias](#despesa-por-habitante-e-as-médias-de-comparação)) |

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

### Nenhuma conta fica no front-end

Decisão do mantenedor de 26/12/2026 (RN-ENT-01): o front-end e o assistente não calculam. Podem arredondar, mostrar em milhões, ordenar, esconder séries e desenhar. Se faltar uma conta, peça à API; não a faça no portal.

| Conta | Onde está pronta |
| --- | --- |
| Soma do período inteiro, da CFEM | `agregacoes/...?agrupar=periodo` |
| Quantas vezes a média, por ano, por substância ou com vários anos somados | `agregacoes/...&comparar_media=com_registro` ([casos](agregacoes-cfem.md#vezes-a-média)) |
| Posição na CFEM do Pará e do Brasil | `cfem_arrecadada_posicao` |
| Posição no ranking e participação, também das autuações | `posicao` e `participacao`, em `agregacoes/...?agrupar=municipio`. Com `base=ri`, a posição é na RI mesmo filtrando as duas cidades |
| Pará menos a RI | `resto_da_base`, em `agregacoes/...?base=para` |
| Índice do PIB, parte no PIB da RI, PIB per capita da RI e do Brasil | `pib_indice`, `participacao_municipio_no_pib_ri`, `pib_per_capita_ri`, `pib_per_capita_brasil` |
| Média anual dos preços | `preco_minerio_ferro_spot_media_anual`, `preco_cobre_media_anual` |
| Setor ÷ valor adicionado total | `percentual_setor_no_vab` |
| Item ÷ receita corrente | `percentual_na_receita_corrente`, `percentual_na_receita_corrente_maiores_mineradores_para` |
| Função ÷ despesa; subfunção ÷ função | `despesa_funcao_<etapa>_percentual` |
| Média por município da RI | `populacao_estimada_media_ri`, `investimento_pago_media_ri` |
| Investimento e despesa por habitante da RI inteira | `investimento_pago_por_habitante_ri`, `despesa_funcao_<etapa>_por_habitante_ri` |
| Despesa por habitante dos mineradores e dos não mineradores da RI | `despesa_funcao_<etapa>_por_habitante_grupos_ri` |
| Variação entre anos, diferença, maior, menor, soma | `resumos/{indicador}` |

**A rota `resumos`** dá uma linha por município e categoria, com as contas entre anos. Serve aos cartões e ao assistente:

- Variação do PIB das duas cidades: `resumos/pib?ano_inicio=2010&ano_fim=2023&{foco}`
- CFEM declarada pelas duas cidades, somada: `resumos/receita_cfem_declarada?somar_municipios=true&{foco}`
- Despesa total das duas cidades em 2025: `resumos/despesa_funcao_liquidada?somar_municipios=true&categoria=total&ano_inicio=2025&ano_fim=2025&{foco}`

Como ler:

- Mostre `ano_inicial` e `ano_final`: são os anos de fato comparados, que podem não ser os pedidos. Só entram anos fechados e completos.
- `variacao_percentual` é nula quando a série já é `%`. Use `diferenca`, em pontos percentuais.
- Mostre o `aviso`: ele diz, por exemplo, que a população mudou de método entre os dois anos.

### Dados que faltam no que já existe

- Valor do Brasil para o investimento e a despesa por habitante com a população do IBGE: no plano do backend (plano de 28/12/2026 em [pendencias.md](../regras-de-negocio/pendencias.md)).
- Despesa por habitante dos não mineradores da RI de 2013 a 2016 e em 2025: faltam de um a quatro dos 8 municípios na DCA, e o `aviso` diz quais.
- Versão real das médias da CFEM acumuladas no ano ou somadas em vários anos ([casos](#quando-não-há-versão-real)).
- Despesa por habitante da RI e dos maiores mineradores na maioria das subfunções, porque algum dos municípios não tem linha nelas.
- Médias da CFEM por titular ou por tipo de titular (pessoa física ou jurídica), de uma substância em vários anos ou em parte do ano, ou para um recorte que não comece em janeiro.
- Filtro de titular pessoa física ou jurídica na página de distribuição: a estimativa pela lei não é aberta por titular.
- CFEM declarada antes de 2013, e a dos municípios que não a declararam em conta própria de 2013 a 2018.

O que vai entrar, e em que ordem, é decisão do mantenedor; os itens com prazo estão no [backlog](../produto/backlog.md).

## O que ajustar em `frontend/`

| Onde | Ajuste |
| --- | --- |
| `src/Services/api.ts` | Não há função para `agregacoes`, de que dependem as duas páginas da CFEM |
| `src/Utils/integracaoApi.ts`, contas | Trocar `mediaAnualGlobal`, o índice e a parte no PIB, os percentuais da receita e do ICMS, as médias da RI, a cota com 0,65 e 0,6 e as somas da página inicial pelas consultas acima |
| `src/Components/Assistente/motor.ts` | Trocar variações, fatias e pontos percentuais por `resumos` e pelos indicadores em percentual |
| `src/Types/api.ts` | Faltam em `Observacao`: `conferencia`, `aviso`, `municipios_na_media`, `territorio_id`, `territorio_nome`, `conta_contabil`, `substancia`, `titular_id`, `titular_nome` e os campos do auto de infração. Falta o tipo da resposta de `agregacoes` |
| `src/Utils/integracaoApi.ts`, `filtrosApiPorDimensao` | Pedir os indicadores novos: `pib_per_capita`, impostos, `_por_habitante`, `_por_habitante_ri`, `populacao_censitaria`. A resposta fica maior: confira o limite de 2 MB dos testes de contrato |
| `src/Utils/integracaoApi.ts`, investimento | O texto "per capita aguarda população publicada" fica desatualizado: há `investimento_pago_por_habitante` |
| `ExploradorDespesa.tsx` | O texto diz que a medida por habitante aguarda dados; ela já existe. A lista de funções e o código das subfunções estão em F26 |
| `StatusApiDimensao.tsx` e `HomePage.tsx` | "Dados oficiais conferidos" não vale para tudo: parte da despesa é `divergente` ou `sem referência` |
| Números com o selo "Dados reais" vindos da palestra | Troque pela API onde a tabela diz **Pronto**. O resto depende da decisão em aberto sobre o selo ([pendências](../regras-de-negocio/pendencias.md), seção 2) |

Quando um indicador é acrescentado à consulta do portal, `backend/tests/contrato/test_contrato_frontend.py` confere se a API o conhece.
