# Plano: páginas de análise da arrecadação e da distribuição da CFEM

**Status:** intenção de trabalho do mantenedor (responsável pela API), escrita em 14/12/2026. **Não é decisão.** Não altera ADR nem regra de negócio, e as decisões da seção 4 ainda precisam ser tomadas antes de qualquer implementação. O mantenedor vai conduzi-las.
**Modelo:** as páginas "Análise da arrecadação" e "Análise da distribuição" da `obcefem_api` (`victorsantiago/obcefem_api`, lida em 14/12/2026 no commit `57c592d`; painel em `obcefem-api.vercel.app`).
**Front-end:** a parte da pessoa do front-end está em F28 de [pendencias-implementacao-adr-019.md](pendencias-implementacao-adr-019.md).

## 1. O que se pretende

O plano é ter no portal algo como as duas páginas da `obcefem_api`, dentro da dimensão econômica (RN-ENT-12). O backend publica os números, e o front-end monta as páginas sem calcular nada por conta própria (RN-ENT-01).

| Página | O que a `obcefem_api` mostra |
| --- | --- |
| Análise da arrecadação | Manchete que se reescreve com os filtros. Cartões: total da RI, Parauapebas, Canaã, as duas somadas e a média por município da RI, do Pará e do Brasil. Evolução anual, participação na RI, ranking, série mensal com os meses incompletos, substâncias, maiores titulares, mapa de calor e tabela resumo. A base pode ser trocada para autuações. Filtros de período, meses, substância, titular e forma de calcular as médias. |
| Análise da distribuição | Estimativa da repartição: arrecadado × percentual da lei do ano (60/15/15/10 desde 2018 e 65/23/12 até 2017), com a opção de simular a regra atual em todos os anos. Diagrama de fluxo (Sankey) da origem até cada destino e parcela da União, destinos por ano, cota municipal × médias da RI, do Pará e do Brasil, peso das duas cidades na cota do Pará e na dos municípios afetados, ranking e tabelas. |

A `obcefem_api` monta uma rota por gráfico (`/api/v1/indicadores`, `/ranking`, `/substancias`, `/distribuicao/fluxo` etc.), calculadas na hora a partir dos CSVs da ANM. A distribuição dela é **estimativa pela lei**, e não o repasse creditado. Ela deixou de lado o arquivo `CFEM_Distribuicao.csv` porque, em 01/11/2026, a cota municipal desse arquivo somava cerca de 15% do esperado em 2023 a 2025.

## 2. O que a API do produto já tem (14/12/2026)

Medido no pacote `pacote-2026-12-13-1215`:

| Item das páginas | Na API do produto | Regra |
| --- | --- | --- |
| Arrecadação por município, ano e mês (total da RI, participação, ranking e mapa de calor saem dela) | **Sim**: `cfem_arrecadada`, 1.511 observações mensais de 2004 a 2026 em 11 municípios (São Domingos do Araguaia não tem linhas, RN-CFE-09), 47 delas provisórias | RN-CFE-04 a 07 |
| Média por município do Pará e do Brasil | Não | RN-CFE-27 |
| Arrecadação por substância | Não | RN-CFE-28 |
| Maiores titulares | Não | RN-CFE-18 |
| Autuações | Não (desde 25/12/2026, sim) | RN-CFE-13 a 17 |
| Estimativa da repartição pela lei | Não | RN-CFE-25 e 26 |
| CFEM recebida (repasse efetivo) | Não: o arquivo de distribuição é lido só para classificar produtor e não produtor (`fontes/anm_distribuicao.py`) | RN-CFE-03 e 10 a 12 |

As regras de negócio desses itens estão todas DECIDIDAS. O que falta são as decisões de implementação da seção 4.

## 3. Ordem pensada (sujeita às decisões)

1. **Estimativa pela lei (RN-CFE-25 e 26).** Sai da arrecadação já publicada e dos percentuais de cada ano. Substitui o cálculo do front-end com 60% em todos os anos (F17), errado antes de 2018.
2. **Médias por município do Pará e do Brasil (RN-CFE-27).** O arquivo da ANM já é nacional. É a comparação dos cartões e da manchete das duas páginas.
3. **CFEM recebida (RN-CFE-03).** É o PB-06 (vence em 31/12/2026) e o PB-11.
4. **Substâncias, titulares e autuações.** Ampliam a página da arrecadação, mas não são urgentes.

## 4. Decisões que faltam

Nenhuma destas estava tomada em 14/12/2026. As decisões estão registradas em cada item, com a data. D10 e D11 cabem à pessoa do front-end e à coordenação.

### Contrato da API

- **D1. Como a API entrega as análises.** Uma opção é seguir a `obcefem_api`, com uma rota por gráfico calculada pela API. A outra é manter só as observações por indicador e deixar a soma e o ranking para o front-end. Uma terceira é publicar no pacote indicadores já agregados (total da RI, médias). RN-ENT-01 limita a API ao pacote publicado: cálculo na hora só sobre o que está nele.
  - **Decidida em 23/12/2026: mistura, com um critério.**
    - **No pacote:** vai o número que precisa de dado não publicado (o arquivo nacional, por exemplo) ou que tem referência independente para conferir. É calculado e validado na coleta e servido pela rota `/dimensoes`, com o CSV. É o caso das médias e dos totais do Pará e do Brasil, nos recortes anual e acumulado até o mês.
    - **Na hora:** é calculado, numa rota de agregação genérica e não numa rota por gráfico, o que só soma, divide ou ordena observações já publicadas: total da RI, participação, ranking, recorte de meses ou de substância e peso das duas cidades. O resultado herda o pior estado de validação das partes e a versão do pacote.
    - **Por que não tudo no pacote:** com recortes fixos, o pacote ficaria em poucos MB, mas os filtros livres de meses, substância e titular (D2) não caberiam.
    - **Por que não tudo na hora:** as médias exigiriam guardar no pacote a arrecadação nacional, de 20 a 40 MB.
  - **Ampliada em 26/12/2026 (RN-ENT-01):** o front-end e o assistente não fazem conta nenhuma. O critério acima passa a valer para todos os indicadores: a conta fixa vai no pacote, e a que depende do filtro é feita na hora pela API.
  - **Implementada em 24/12/2026, com a D2 e o peso das cidades da D9:** rota `GET /api/v1/agregacoes/{indicador}`, descrita em [agregacoes-cfem.md](../guias/agregacoes-cfem.md). Na mesma data, o mantenedor decidiu que o município com meses ausentes entra na soma com aviso e que o ano em aberto sai como parcial (RN-CFE-05, exceção de 24/12/2026).
- **D2. Filtros dinâmicos.** Faltam os filtros de substância, titular, período e meses (por exemplo, comparar todos os anos de janeiro a junho). Calcular as médias com qualquer combinação desses filtros exige guardar no pacote a arrecadação por município, mês, substância e titular, do país inteiro. Isso mexe no tamanho do pacote e no tempo de leitura (ver o [plano de desempenho](plano-desempenho-api.md)). A alternativa é publicar só alguns recortes fixos.
  - **Decidida em 23/12/2026, com a D1:** os filtros livres de período, meses, substância e titular valem para as contas sobre a RI, que são feitas na hora. As médias do Pará e do Brasil têm recortes fixos: anual e acumulado de janeiro até o mês.

### Arrecadação

- **D3. Médias (RN-CFE-27).**
  - **Denominador:** a regra deixa como padrão "com registro" e como alternativa "todos" (144 no Pará, 5.570 no Brasil). Falta decidir se a API publica uma das duas ou ambas.
  - **Foco:** se as médias excluem Parauapebas e Canaã.
  - **Validação:** como conferir as médias com uma referência independente (RN-VPU-07).
  - **Ano parcial:** como tratar o ano em aberto (RN-CFE-06).
  - **Decidida em 23/12/2026:**
    - **Variantes:** o pacote publica as quatro combinações (com registro e todos; com e sem Parauapebas e Canaã), separadas pelo campo `categoria`.
    - **Validação:** confere-se o numerador, como na `cfem_estimada`: o total do Brasil com o total nacional da ANM, em modo trava, com 1%; o do Pará com a linha do estado na tabela da ANM, em modo informativo. O denominador vai para o relatório.
    - **Ano aberto:** a média usa só os meses fechados pelo critério de volume (RN-CFE-06) e sai provisória. O acumulado até o mês permite comparar o mesmo período entre os anos.
  - **Ampliada em 25/12/2026:** média da própria RI e média da cota municipal estimada (`cfem_cota_municipal_media` e `cfem_cota_municipal_regra_atual_media`, com as acumuladas), como na `obcefem_api`.
  - **Implementada em 24/12/2026:** indicadores `cfem_arrecadada_media` e `cfem_arrecadada_media_acumulada` ([pipeline-cfem.md](../guias/pipeline-cfem.md)).
- **D4. Substâncias (RN-CFE-28) e titulares (RN-CFE-18).**
  - **Granularidade:** em que nível guardar no pacote.
  - **Recorte:** se a API devolve os N maiores ou todos.
  - **Titulares:** se o CPF/CNPJ sai junto do nome. A exibição está permitida desde 07/11/2026, mas a forma não foi decidida.
  - **Decidida em 23/12/2026:**
    - **Granularidade:** uma tabela única no pacote, com município, mês, substância agrupada (RN-CFE-28), titular e valor; na RI são cerca de 6 mil linhas, medidas em 23/12/2026. A soma de cada município e mês é conferida ao centavo com a `cfem_arrecadada`.
    - **Recorte:** a API devolve todos os itens, ordenados pelo valor, com limite opcional.
    - **Titular:** como na `obcefem_api`. O arquivo de arrecadação não traz o nome, só `CPF_CNPJ`, com o CPF já mascarado pela ANM. O nome vem do arquivo de autuações quando o CNPJ aparece lá, acompanhado do CNPJ formatado; pessoa física aparece como "Pessoa física (CPF mascarado)".
  - **Implementada em 24/12/2026:** indicador `cfem_arrecadada_detalhada`; a ordenação e o limite estão na rota de agregação ([agregacoes-cfem.md](../guias/agregacoes-cfem.md)).
- **D5. Autuações (RN-CFE-13 a 17).** É uma fonte nova no produto, com a pendência da referência independente, a da agenda e a do arquivamento (skill `adicionar-fonte`). Falta decidir também se entra nesta leva.
  - **Decidida em 23/12/2026:** fica para depois desta leva, como fonte própria pela skill `adicionar-fonte`. Até lá, o arquivo de autuações serve só para dar os nomes dos titulares (D4).
  - **Decidida em 25/12/2026, pela comparação com a `obcefem_api`:** ano do processo de cobrança, como lá; sem conferência externa, como lá; ano ou município sem autuação fica ausente, com aviso, e não zero; médias da RI, do Pará e do Brasil, como lá.
  - **Implementada em 25/12/2026:** indicadores `cfem_autuacao`, `cfem_autuada` e `cfem_autuada_media` ([pipeline-cfem-autuacoes.md](../guias/pipeline-cfem-autuacoes.md)).

### Distribuição

- **D6. Forma da estimativa (RN-CFE-25 e 26).**
  - **Recorte:** se a estimativa sai por destino (município, estado, afetados, União) e por parcela da União (ANM, FNDCT, Cetem, Ibama), por município e ano.
  - **Marca:** a marca de análise derivada (RN-IND-05).
  - **Aviso:** o que acompanha a estimativa quando aparece perto da CFEM recebida.
  - **Decidida em 20/12/2026** (RN-CFE-26, exceção de 20/12/2026; RN-MOD-03): `cfem_estimada` mensal por município, com categoria por destino e por parcela da União; totais anuais do Pará (nível `estado`, conferência informativa) e do Brasil (nível `pais`, trava) com a base conferida com a tabela da ANM por estado em 1%; série derivada simples com a lei do ano no campo `fonte`; ressalva dos afetados no `aviso`. A conferência do Pará será revista depois da primeira execução real.
- **D7. Simulação pela regra atual em todos os anos.** A `obcefem_api` oferece; as regras não falam disso. **Decidida em 23/12/2026:** publicar como a `obcefem_api`, no indicador `cfem_estimada_regra_atual`, rotulado "simulação", com a regra da Lei 13.540/2017 aplicada a todos os anos e o mesmo recorte de `cfem_estimada`, que continua sendo a série padrão (RN-CFE-26, exceção de 23/12/2026).
- **D8. CFEM recebida.** Falta conciliar a leitura da `obcefem_api` (cerca de 15% da cota em 2023 a 2025) com a nota de 31/10/2026 em RN-CFE-10, em que o tipo `Produtor` bate com a MSC em Canaã e Parauapebas. O exemplo de RN-CFE-26 já pede essa conciliação. Faltam também a referência independente, julho de 2025 (RN-CFE-08) e o controle com o total nacional (RN-CFE-12). **Decidida em 19 e 20/12/2026** (implementação no PR da CFEM recebida):
  - **Conciliação:** os "cerca de 15%" vieram de versões truncadas do arquivo, publicadas pela ANM de 05 a 17/11/2026; o arquivo atual concorda com a MSC (nota de evidência de 19/12/2026 em RN-CFE-10).
  - **Indicador:** `cfem_recebida`, mensal, com `categoria` `produtor` (conferida, modo trava) e `afetado` (sem referência), que nunca se somam (RN-CFE-10). A RN-VPU-07 foi reescrita em três modos de conferência (20/12/2026).
  - **Referência:** a página da ANM por município e mês, com zero centavos, e a nacional por ano e mês, com 1%, capturadas à mão todo mês com as da arrecadação (RN-CFE-12).
  - **Calendário:** 2022 e 2023 saem como vêm, com aviso de mês do lançamento (RN-CFE-08); julho de 2025 segue ausente.
  - **Zeros:** linhas com valor 0 não contam no volume; o mês só com zeros é zero real (RN-CFE-07).
  - **Truncamento:** os limites da arrecadação na checagem "a série não encolheu" (RN-VPU-02).
  - **Coleta:** fonte própria, chamada pelo arquivamento da ANM quando a distribuição muda.
- **D9. Fluxo e peso nos repasses.** O Sankey e o peso das duas cidades na cota do Pará e na dos afetados pedem totais do Pará e do Brasil por destino. Depende de D1 e D3.
  - **Decidida em 23/12/2026, pelo critério da D1:** o fluxo usa os totais do Pará e do Brasil por destino que a `cfem_estimada` já publica. O peso de Parauapebas e Canaã na cota do Pará e na dos afetados é calculado na hora, com o pior estado de validação das partes.

### Portal

- **D10. Onde as páginas ficam.** Podem ser abas próprias, como na `obcefem_api`, ou seções da página da dimensão econômica. Isso é com a pessoa do front-end e a coordenação, depois que a API publicar os dados.
- **D11. Textos.** A manchete e as notas devem ser escritas para quem lê, sem termos da API. Na `obcefem_api`, a nota "use `mes_fim=6`" é texto técnico na tela (F24).

## 5. Próximos passos

1. O mantenedor toma as decisões D1 a D9, uma por vez, e as registra neste plano e, quando forem regra nova (D7), nas regras de negócio.
2. Cada item da seção 3 vira um PR próprio a partir da `develop`, com o CI verde.
3. Quando a API publicar os dados, a pessoa do front-end monta as páginas (F28).
