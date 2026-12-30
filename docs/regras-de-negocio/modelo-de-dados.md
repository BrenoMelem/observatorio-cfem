# Modelo de dados

Regras sobre o que é uma observação, como o valor se classifica (natureza do valor e estado de validação), como a proveniência acompanha o dado e quais cuidados valem ao comparar e derivar valores. Legenda de status e siglas das fontes: [README](README.md).

Atenção a duas coisas que não se misturam:
- o **status da regra** (DECIDIDA, PROPOSTA, EM ABERTO) descreve a regra desta documentação;
- a **natureza do valor** e o **estado de validação** descrevem um valor publicado (RN-MOD-06 e RN-MOD-07).

## Requisitos semânticos e equivalência entre os dois esquemas

As fontes descrevem dois esquemas diferentes (conflito 1 em [pendencias.md](pendencias.md)). Esta documentação fixa os requisitos semânticos (RN-MOD-02) e os nomes de campo estão decididos em RN-MOD-03. A tabela abaixo mostra a equivalência entre as duas versões.

| Requisito semântico | Esquema de DECISÕES (04/10/2026, última edição 20/10/2026) | Esquema de CONSUMO (02/10/2026) e de VAL-15/10 §Marco 1 (15/10/2026) | Observação |
| --- | --- | --- | --- |
| Identificação do indicador | `indicador` | `indicator_id`, `definition` (CONSUMO) | CONSUMO exige também a definição (fórmula e universo) |
| Município (código) | `municipio_id` | `geo_id` | Nos dois casos o código IBGE de 7 dígitos |
| Município (nome) | `municipio_nome` | `geo_name` (CONSUMO) | VAL-15/10 §Marco 1 cita só `geo_id` |
| Nível territorial | sem campo | `geo_level` (CONSUMO) | Município ou RI |
| Período do fenômeno | `ano`, `mes` (opcional) | `reference_period`, `frequency` (CONSUMO) | O mês entra no esquema comum, vazio nos anuais (RN-MOD-04) |
| Valor | `valor` | `value` | |
| Unidade | `unidade` | `unit` | |
| Natureza e validação do valor | sem campo | `status` (lista única: validado, provisório, não divulgado, ausente, não aplicável) | Decidido nesta documentação em dois eixos (RN-MOD-06, RN-MOD-07) |
| Fonte | `fonte` | `source`, `source_url`, `source_locator` (CONSUMO) | CONSUMO exige também o local exato da busca |
| Edição da fonte | sem campo | `source_edition` | |
| Data de coleta | `atualizado_em` | `collected_at` | DECISÕES chama de "atualizado em" |
| Versão do pipeline | sem campo | `pipeline_version` | |
| Metodologia, limitações e licença | sem campo | `methodology`, `limitations`, `license` (CONSUMO) | |

Estado: decidido em 30/10/2026 (RN-MOD-03 e RN-MOD-27): nomes em português, a partir do esquema de DECISÕES, com os campos acrescentados em RN-MOD-03.

### RN-MOD-01: Esquema único de saída
- **Status:** DECIDIDA
- **Regra:** Todo indicador, qualquer que seja a origem, deve ser publicado no mesmo formato de observação.
- **Motivo:** Quem consome os dados lê sempre a mesma coisa, e trocar a origem de um indicador não afeta gráfico, exportação nem assistente.
- **Exemplo:** A população por SIDRA e o PIB por SIDRA saem no mesmo formato que a CFEM da ANM.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados ("Esquema único de saída"); PLANO §Visão geral.
- **Relacionadas:** RN-MOD-02, RN-MOD-03

### RN-MOD-02: Requisitos semânticos mínimos de uma observação
- **Status:** DECIDIDA
- **Regra:** Toda observação publicada deve identificar o indicador, o município, o período do fenômeno, o valor, a unidade, a natureza do valor, o estado de validação, a fonte e a proveniência (edição da fonte, data de coleta e versão do tratamento).
- **Motivo:** Sem esses elementos o valor não pode ser conferido, comparado nem refeito.
- **Exemplo:** População estimada de 2025 de Canaã dos Carajás (1502152): 89.524 pessoas, agregado 6579, variável 9324 (transcrito do relatório VAL-15/10, não conferido no JSON).
- **Exceções:** Os nomes de campo estão em RN-MOD-03.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados; VAL-15/10 §Marco 1; DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 2).
- **Relacionadas:** RN-MOD-03, RN-MOD-06, RN-MOD-07, RN-MOD-21, RN-MOD-22

### RN-MOD-03: Nomes e campos do esquema
- **Status:** DECIDIDA
- **Regra:** Cada observação publicada leva os campos `indicador`, `municipio_id`, `municipio_nome`, `nivel_territorial` (município ou RI), `ano`, `mes` (vazio nos anuais), `valor`, `unidade`, `natureza_valor`, `estado_validacao`, `fonte`, `edicao_fonte`, `atualizado_em` (data de coleta) e `versao_tratamento`. Metodologia, limitações e licença ficam no manifesto de indicadores (RN-MOD-25), uma vez por indicador, e não em cada linha.
- **Motivo:** A lista parte do esquema de DECISÕES e acrescenta os campos que as regras decididas exigem (RN-MOD-02, RN-MOD-04, RN-MOD-06 e RN-MOD-07); pôr texto longo em cada linha repetiria o mesmo conteúdo muitas vezes.
- **Exemplo:** `municipio_id` com o código IBGE de 7 dígitos, como `1502152` (Canaã dos Carajás), e `mes` vazio na população anual do IBGE.
- **Exceções:** Os valores aceitos de `natureza_valor` e `estado_validacao` seguem RN-MOD-06 e RN-MOD-07. CONSUMO e VAL-15/10 exigem metodologia, limitações e licença em cada linha; essa parte não foi adotada. O local exato da busca na fonte (`source_locator` em CONSUMO) e a definição do indicador não entram na observação; se forem necessários, vão para o manifesto.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** a resposta da API tem duas camadas. O envelope da `obcefem_api` (`filtros`, `versao_dados`, `notas`) é mantido como está, e a parte `dados` deve ser uma lista de observações com os campos desta regra, uma por valor. Séries com cor e rótulo prontos para o painel podem acompanhar como campo extra opcional, sem substituir as observações. A `obcefem_api` atual ainda não faz isso (responde só com séries por rota); a mudança está por fazer.
- **Exceção de 25/11/2026 (DECISÃO-MANTENEDOR):** a observação pode levar dois campos opcionais, `categoria` (o código da categoria dentro do indicador, por exemplo `12` para a função Educação, `12.361` para a subfunção Ensino Fundamental e `12.demais` para "Demais Subfunções") e `categoria_nome` (o nome como a fonte o publica). Os dois ficam vazios nos indicadores sem categoria. O manifesto continua com uma entrada por indicador (RN-MOD-25). O primeiro uso é a despesa por função e subfunção (RN-FNT-04); a despesa paga com fonte CFEM por função (RN-CFE-24) usará os mesmos campos.
- **Exceção de 21/11/2026 (DECISÃO-MANTENEDOR):** séries internacionais sem recorte territorial, como os preços de minério de ferro e de cobre do Pink Sheet (RN-MOD-19), usam `nivel_territorial` = `global`, com `municipio_id` e `municipio_nome` vazios. Nenhuma outra série usa esse valor.
- **Exceção de 28/11/2026 (DECISÃO-MANTENEDOR):** médias de grupos de municípios que não são a RI, como as da comparação do gasto da CFEM (RN-CFE-24), usam `nivel_territorial` = `grupo`, com `municipio_id` e `municipio_nome` vazios e um campo opcional novo, `grupo`, com o identificador do grupo (`mineradores_pa`, `demais_ri`). As médias ficam nos mesmos indicadores dos valores municipais; o manifesto continua com uma entrada por indicador (RN-MOD-25). O campo `grupo` fica vazio nas demais observações.
- **Grupo de 28/12/2026 (DECISÃO-MANTENEDOR):** os valores por habitante dos maiores mineradores do país (RN-TER-09) usam o mesmo nível, com o identificador `maiores_mineradores`. Os municípios do grupo que não são da RI não são exibidos um a um.
- **Mineradores e não mineradores da RI (28/12/2026):** os dois grupos da RN-MOD-18 usam o mesmo nível. Os identificadores `mineradores_ri` e `nao_mineradores_ri` são escolha da implementação ([pendencias.md](pendencias.md), seção 4). Não são `mineradores_pa` nem `demais_ri`, que deixam de fora Parauapebas e Canaã dos Carajás.
- **Mineradores do Pará (28/12/2026):** a média da RN-TER-09 usa o mesmo nível. O identificador é `maiores_mineradores_para` (DECISÃO-MANTENEDOR de 30/12/2026, RN-CFE-27). Não é `mineradores_pa` nem `maiores_mineradores`.
- **Exceção de 15/12/2026 (DECISÃO-MANTENEDOR):** totais oficiais de um estado ou do país, publicados pela fonte e que não são soma nem média de municípios calculada pelo observatório, como o PIB do Pará e o do Brasil (RN-IND-09), usam `nivel_territorial` = `estado` ou `pais`, com `municipio_id` e `municipio_nome` vazios e dois campos opcionais novos, `territorio_id` (código IBGE do território: 15 para o Pará, 1 para o Brasil) e `territorio_nome`. Esses totais ficam no mesmo indicador dos valores municipais, diferenciados pelo nível: o PIB é um só indicador, `pib`, com município, Pará e Brasil. Os campos `territorio_id` e `territorio_nome` ficam vazios nas demais observações.
- **Exceção de 19/12/2026 (DECISÃO-MANTENEDOR):** o nível `estado` acolhe também a parte da RI na cota-parte do ICMS do Pará (`participacao_ri_no_icms_pa`, RN-ENT-12), embora seja uma razão calculada pelo observatório e não um total oficial: a soma da cota-parte dos municípios da RI dividida pela soma dos municípios do Pará com DCA, com `territorio_id` = 15. Nenhuma outra razão calculada usa esse nível, salvo a exceção de 26/12/2026, abaixo.
- **Exceção de 20/12/2026 (DECISÃO-MANTENEDOR):** os níveis `estado` e `pais` acolhem também os totais anuais da estimativa da CFEM pela lei no Pará e no Brasil (`cfem_estimada`, RN-CFE-26), somas calculadas pelo observatório a partir do arquivo nacional da arrecadação.
- **Exceção de 23/12/2026 (DECISÃO-MANTENEDOR, D4 do plano das páginas da CFEM):** a observação pode levar três campos opcionais, `substancia`, `titular_id` (o CNPJ, o CPF como a ANM o publica, já mascarado, ou "não informado") e `titular_nome`. Os três vêm sempre juntos e só na CFEM arrecadada detalhada (`cfem_arrecadada_detalhada`, RN-CFE-28); ficam vazios nas demais observações.
- **Exceção de 23/12/2026 (DECISÃO-MANTENEDOR, D3 do plano das páginas da CFEM):** os níveis `estado` e `pais` acolhem também as médias da CFEM arrecadada por município do Pará e do Brasil (RN-CFE-27), calculadas pelo observatório, com o número de municípios da média no mesmo campo usado nas médias de grupo.
- **Exceção de 25/12/2026 (DECISÃO-MANTENEDOR):** o nível `RI` acolhe também a média por município da RI, e os níveis `RI`, `estado` e `pais`, a média da cota municipal estimada (RN-CFE-27), com o número de municípios no mesmo campo.
- **Exceção de 25/12/2026 (DECISÃO-MANTENEDOR, D5 do plano das páginas da CFEM):** a autuação leva cinco campos opcionais, `processo_cobranca`, `numero_auto`, `processo_minerario`, `ano_publicacao` e `mes_publicacao`, além de `substancia`, `titular_id` e `titular_nome`, que deixam de ser só da arrecadação detalhada. Os cinco ficam vazios nas demais observações. A média das autuações usa os níveis `RI`, `estado` e `pais`, como as outras médias.
- **Exceção de 30/12/2026 (DECISÃO-MANTENEDOR):** a CFEM arrecadada detalhada e a autuação levam mais um campo opcional, `titular_tipo`, pessoa física ou jurídica, como a ANM declara (RN-CFE-18). Fica vazio quando ela não declara e nas demais observações.
- **Exceção de 26/12/2026 (consequência da RN-ENT-01, decisão do mantenedor da mesma data):** como o consumidor não calcula, as razões, os índices e as médias calculados pelo observatório usam o nível do território a que se referem (`município`, `RI`, `estado` ou `pais`), rotulados "calculado pelo observatório", com numerador e denominador descritos (RN-MOD-17).
- **Exceção de 30/12/2026 (DECISÃO-MANTENEDOR):** a população do Brasil usa o nível `pais`, mas não fica no mesmo indicador dos municípios, ao contrário do PIB (exceção de 15/12/2026): tem indicadores próprios (RN-IND-12).
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026, de 21/11/2026 (nível global), de 25/11/2026 (campos opcionais de categoria), de 28/11/2026 (nível grupo) de 15/12/2026 (níveis estado e país) e de 23/12/2026 (substância e titular); DECISÕES §Arquitetura e padrões de dados (04/10/2026, última edição 20/10/2026); CONSUMO §Contrato de dados para o front-end (02/10/2026); VAL-15/10 §Marco 1 (15/10/2026).
- **Relacionadas:** RN-MOD-02, RN-MOD-04, RN-MOD-19, RN-ENT-02

### RN-MOD-04: Campo de mês
- **Status:** DECIDIDA
- **Regra:** O mês deve fazer parte do esquema comum de todos os indicadores, preenchido quando a fonte é mensal e vazio nos indicadores anuais.
- **Motivo:** Um esquema único evita dois formatos para consumir, e o mês é necessário para a CFEM (guardar mensal, exibir anual) e para outras séries mensais, como os preços de commodities do Pink Sheet.
- **Exemplo:** A distribuição da CFEM de maio de 2025 só pôde ser reconciliada porque o mês foi preservado. Os preços de ferro e cobre do Pink Sheet são mensais, e a população do IBGE é anual, com o mês vazio.
- **Exceções:** O nome do campo é `mes` (RN-MOD-03).
- **Fonte:** DECISÃO-MANTENEDOR de 27/10/2026; DECISÕES §Arquitetura e padrões de dados, §Pré-requisitos e pendências; VAL-15/10 §Marco 2; LAB-19/10 §7 (Próximos passos, item 2).
- **Relacionadas:** RN-MOD-03, RN-MOD-05, RN-CFE-04

### RN-MOD-05: Granularidade mais fina da fonte
- **Status:** DECIDIDA
- **Regra:** O dado deve ser guardado na granularidade mais fina que a fonte oferece e só deve ser agregado na saída.
- **Motivo:** Permite reagregar e reconciliar sem nova coleta, e evita perder o detalhe que a validação precisa.
- **Exemplo:** A CFEM é guardada por mês e exibida por ano; o eleitorado guarda total e gênero.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados; BLOCOS §Bloco 3.
- **Relacionadas:** RN-CFE-04, RN-MOD-23

### RN-MOD-06: Natureza do valor
- **Status:** DECIDIDA
- **Regra:** Todo valor publicado deve indicar sua natureza: informado, zero real, zero calculado, zero arredondado, ausente, não divulgado ou não aplicável.
- **Motivo:** Ausência, não divulgação e zero são situações diferentes e uma não pode ser lida como outra.

  | Natureza | Significado |
  | --- | --- |
  | informado | valor diferente de zero na precisão publicada |
  | zero real | a fonte informou explicitamente o valor zero |
  | zero calculado | o resultado do cálculo é exatamente zero antes do arredondamento |
  | zero arredondado | o resultado do cálculo é diferente de zero e aparece como zero na precisão publicada |
  | ausente | a fonte não tem o valor, ou não há linha para o município e o período |
  | não divulgado | a fonte tem o valor, mas não o divulga (por exemplo, participação insuficiente) |
  | não aplicável | a medida não faz sentido para o município ou o período |

- **Exemplo:** A nota do IDEB 2023 de um município sem divulgação por participação insuficiente é "não divulgado", não zero. Julho de 2025 sem nenhuma linha no arquivo de distribuição da CFEM é "ausente", não zero.
- **Fonte:** DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 3); VAL-15/10 §Marco 1; CONSUMO §Sociedade, §Contrato de dados para o front-end; solicitação do mantenedor sobre centavos e natureza do valor na revisão dos PRs de 28/12/2026.
- **Relacionadas:** RN-MOD-07, RN-MOD-08, RN-MOD-09, RN-MOD-10, RN-MOD-11

### RN-MOD-07: Estado de validação
- **Status:** DECIDIDA
- **Regra:** Todo valor publicado deve ter, separado da natureza, um estado de validação: validado ou provisório.
- **Motivo:** O estado de validação diz se o número já passou pelas checagens e reconciliações; a natureza diz o que o valor é. Juntar os dois numa lista única esconderia um deles.
- **Exemplo:** Os meses de 2025 já presentes no arquivo de distribuição são publicados como "provisório" até o ano fechar com os 12 meses (RN-CFE-06).
- **Exceções:** O estado de validação não se confunde com o status da regra desta documentação.
- **Fonte:** DECISÃO-MANTENEDOR de 24/10/2026 (respostas às perguntas 3 e 5); VAL-15/10 §Resposta 3 ("estado de validação").
- **Relacionadas:** RN-MOD-06, RN-VPU-10, RN-CFE-06

### RN-MOD-08: Ausência não é zero
- **Status:** DECIDIDA
- **Regra:** Um valor ausente não deve ser publicado, somado nem exibido como zero.
- **Motivo:** Zero afirma um fato; a ausência apenas informa que não se sabe. Esconder a lacuna como zero distorce totais e comparações.
- **Exemplo:** O arquivo de distribuição da CFEM não tem julho de 2025, embora a ANM tenha publicado repasse de R$ 478.839.591,45 naquele mês aos estados e municípios produtores (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivo da ANM e notícia da ANM).
- **Fonte:** VAL-15/10 §Marco 1, §Resposta 3, §Rodada adicional; CONSUMO §Contrato de dados para o front-end.
- **Relacionadas:** RN-MOD-06, RN-MOD-10, RN-CFE-05

### RN-MOD-09: Não divulgado não é zero
- **Status:** DECIDIDA
- **Regra:** Um resultado não divulgado pela fonte não deve ser publicado como zero, e o contrato deve distinguir ausência, não divulgação e zero.
- **Motivo:** A fonte pode ter o dado e escolher não divulgá-lo; tratá-lo como zero inverte o sentido.
- **Exemplo:** O INEP não divulga a nota municipal do IDEB 2023 em certos casos de participação insuficiente.
- **Fonte:** VAL-15/10 §Marco 1; MAPA-TEMAS §Sociedade (IDEB); CONSUMO §Sociedade.
- **Relacionadas:** RN-MOD-06, RN-MOD-12

### RN-MOD-10: Ausência de linha municipal não é zero
- **Status:** DECIDIDA
- **Regra:** Quando um município não tem linha no arquivo da fonte, a observação deve ser "ausente" e não deve ser convertida em zero.
- **Motivo:** A falta de linha pode ser lacuna da extração, falta de repasse, ou município sem a atividade; só a investigação diz qual.
- **Exemplo:** São Domingos do Araguaia (1507151) não teve linha no arquivo de arrecadação 2022–2026 nem no de distribuição 2007–2026; 11 dos 12 municípios tiveram linha (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Exceção de 28/12/2026 (DECISÃO-MANTENEDOR), função sem linha na despesa por habitante da RI:** no valor da RI Carajás da despesa por função por habitante (RN-MOD-18), o município sem linha numa função de governo conta como zero, desde que duas condições valham no ano e no estágio da despesa: ele entregou a DCA, e a soma das funções que declarou é igual, ao centavo, ao total de despesa declarado por ele. O aviso do valor da RI diz quais municípios contaram como zero.
  - **Por quê:** o total vem declarado na própria DCA; se a soma das funções o alcança, a função sem linha não esconde despesa. Nos 144 município-anos com DCA de 2013 a 2025, a soma fecha nos três estágios (reproduzido em 28/12/2026).
  - **O que não muda:** a observação do próprio município continua ausente. Subfunção sem linha e município sem a DCA do ano continuam como falta, e o valor da RI fica ausente (RN-TER-02).
  - **Limite:** o zero quer dizer que o município não declarou despesa naquela função; ele pode ter classificado o gasto em outra.
  - **Grupos e Brasil (DECISÃO-MANTENEDOR de 28/12/2026):** o mesmo tratamento vale, com as mesmas duas condições, nos valores do grupo dos maiores mineradores (RN-TER-09), dos mineradores e dos não mineradores da RI e do Brasil (RN-MOD-18), para as linhas serem comparáveis entre si. No Brasil, o aviso diz quantos municípios contaram como zero, e não quais.
  - **Função sem linha em nenhum município do grupo (DECISÃO-MANTENEDOR de 30/12/2026):** nos mineradores e nos não mineradores da RI, o ano sai com zero e aviso se todos os municípios do grupo cumprem as duas condições; senão sai ausente, com o motivo. Só vale para a função que outro município da RI declarou no ano. Exemplo: em segurança pública, os não mineradores têm R$ 0,00 em 2017 e em 2024 e ausente em 2016 (reproduzido em 30/12/2026).
- **Fonte:** VAL-15/10 §Matriz operacional (CFEM autuações), §Rodada adicional; CONSUMO §Validação complementar de 15/10/2026; DECISÃO-MANTENEDOR de 28/12/2026 (exceção da despesa por função por habitante da RI, estendida na mesma data aos grupos e ao Brasil) e de 30/12/2026 (função sem linha em nenhum município do grupo).
- **Relacionadas:** RN-MOD-06, RN-MOD-18, RN-TER-02, RN-FNT-04, RN-CFE-09

### RN-MOD-11: Valor nulo só para ausente e não divulgado
- **Status:** DECIDIDA
- **Regra:** A checagem de "valor não nulo" deve valer para observações informadas; a ausência e a não divulgação devem ser registradas pela natureza do valor, e não por um valor nulo sem classificação.
- **Motivo:** Resolve a tensão entre a checagem "valor não nulo" de DECISÕES e a existência de valores ausentes (conflito 11).
- **Exemplo:** Um mês sem repasse conhecido é "ausente" e não passa como valor nulo desconhecido.
- **Fonte:** DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 3); DECISÕES §Arquitetura e padrões de dados (Validação antes de publicar).
- **Relacionadas:** RN-MOD-06, RN-VPU-02

### RN-MOD-12: Preservar o motivo da não divulgação
- **Status:** DECIDIDA
- **Regra:** Quando a fonte explicar por que não divulga um valor, o motivo, a etapa, a rede e a edição devem ser preservados com a observação.
- **Motivo:** O motivo muda a leitura: insuficiência de participação é diferente de dado inexistente.
- **Exemplo:** IDEB 2023 de um município sem nota municipal por participação insuficiente.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta); CONSUMO §Sociedade (IDEB). Não consta em DECISÕES, BLOCOS, LAB-19/10 ou VAL-15/10.
- **Relacionadas:** RN-MOD-09

### RN-MOD-13: Não misturar Censo e estimativa
- **Status:** DECIDIDA
- **Regra:** Valores do Censo e estimativas anuais de população não devem ser combinados numa mesma série sem identificar a origem de cada ponto e a quebra metodológica.
- **Motivo:** Os dois têm métodos diferentes e a mistura cria saltos que parecem fenômeno.
- **Exemplo:** A estimativa de 2025 do agregado 6579 (variável 9324) não se mistura com o Censo 2022.
- **Fonte:** VAL-15/10 §Matriz operacional (População estimada 2025); LAB-19/10 §4 (IBGE SIDRA); CONSUMO §Dinâmica populacional.
- **Relacionadas:** RN-MOD-14, RN-TER-10

### RN-MOD-14: Não misturar projeção
- **Status:** PROPOSTA
- **Regra:** Projeções de população não devem ser combinadas com Censo ou estimativa sem identificar a série e a quebra metodológica.
- **Motivo:** É a mesma razão da regra anterior, estendida às projeções.
- **Exemplo:** Uma projeção municipal não deve completar a série 1980–2022 sem marcação.
- **Fonte:** CONSUMO §Dinâmica populacional. Não consta em DECISÕES, BLOCOS, LAB-19/10 ou VAL-15/10.
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-MOD-14. Adiada pelo mantenedor em 19/11/2026: o observatório não usa projeção e não há projeção oficial por município.
- **Relacionadas:** RN-MOD-13

### RN-MOD-15: Não interpolar anos sem dado
- **Status:** DECIDIDA
- **Regra:** Anos sem observação não devem ser preenchidos por interpolação nem apresentados como se fossem observados.
- **Motivo:** O valor interpolado parece dado oficial e não é.
- **Exemplo:** Rendimento domiciliar per capita só tem pontos nos anos censitários. Quem consulta 2010–2020 de um indicador com dados só de 2014 a 2017 recebe só 2014 a 2017 (exemplo do mantenedor, 19/11/2026). Anos que a fonte mede, mas em que falta a linha do município, continuam como "ausente" (RN-MOD-10).
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta); MAPA-TEMAS §Economia e mercado de trabalho; CONSUMO §Economia e mercado de trabalho.
- **Relacionadas:** RN-MOD-08, RN-MOD-10, RN-MOD-13

### RN-MOD-16: Fluxo e estoque não se somam
- **Status:** DECIDIDA
- **Regra:** Medidas de fluxo (admissões e desligamentos do CAGED) e de estoque (vínculos da RAIS) não devem ser somadas nem tratadas como a mesma medida.
- **Motivo:** O fluxo mede movimento num período e o estoque mede o total num ponto no tempo.
- **Exemplo:** O saldo do CAGED (ADMISNC − DESLIGNC) não substitui os vínculos da RAIS.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta); CONSUMO §Economia e mercado de trabalho; VAL-15/10 §Matriz operacional (RAIS, CAGED, emprego: "validar fluxo versus estoque").
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-MOD-16.
- **Relacionadas:** RN-IND-07, RN-FNT-20

### RN-MOD-17: Razões registram numerador, denominador e ano
- **Status:** DECIDIDA
- **Regra:** Todo indicador derivado como razão deve registrar o numerador, o denominador e o ano de cada um, e não deve usar denominadores de anos diferentes ao comparar territórios.
- **Motivo:** Razões com denominadores de anos distintos não são comparáveis e não são reproduzíveis.
- **Exemplo:** PIB per capita da RI e de Canaã deve usar a população do mesmo ano para os dois.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta); CONSUMO §Economia e mercado de trabalho, §Finanças públicas e índices. Não consta em DECISÕES, BLOCOS, LAB-19/10 ou VAL-15/10.
- **Relacionadas:** RN-MOD-18, RN-IND-09, RN-IND-10

### RN-MOD-18: Razão regional como soma sobre soma
- **Status:** DECIDIDA
- **Regra:** A razão da RI deve ser calculada somando os numeradores e somando os denominadores dos 12 municípios do mesmo ano, e não pela média das razões municipais.
- **Motivo:** A média das razões dá o mesmo peso a municípios de tamanhos muito diferentes.
- **Exemplo:** Despesa per capita da RI = soma da despesa dos 12 municípios ÷ soma das populações dos 12.
- **Grupo dos maiores mineradores (DECISÃO-MANTENEDOR de 28/12/2026):** os valores por habitante do grupo da RN-TER-09 seguem a mesma conta, soma dos valores dividida pela soma das populações dos municípios do grupo, e não a média simples dos valores municipais.
- **Brasil (DECISÃO-MANTENEDOR de 28/12/2026):** o valor por habitante do Brasil também é soma sobre soma: no PIB per capita, o PIB do país dividido pela população do país (RN-IND-09).
  - **Investimento e despesa por função:** a soma do valor dos municípios que declararam no ano, dividida pela soma da população deles, com o aviso de quantos ficaram fora. Município que não declarou não entra em nenhum dos dois lados.
  - **Subfunção (DECISÃO-MANTENEDOR de 30/12/2026):** a despesa do Brasil sai só no total e por função, sem subfunções.
  - **Composição da receita (DECISÃO-MANTENEDOR de 30/12/2026):** a soma de cada parte dividida pela soma da receita corrente bruta, só nos municípios que têm todas as partes no ano, para elas somarem 100%. O município sem CFEM declarada na DCA em nenhum ano desde 2019 conta com CFEM zero, sem consulta à MSC. Risco aceito: a CFEM lançada só na MSC conta como zero.
  - **Quem fica fora (DECISÃO-MANTENEDOR de 30/12/2026):** Brasília e Fernando de Noronha não entram na conta nem na contagem, porque não entregam a DCA como município.
  - **População de 2023 (DECISÃO-MANTENEDOR de 30/12/2026):** o ano é aceito com a diferença de 2.088 pessoas entre as duas tabelas do IBGE, que vem da decisão judicial sobre Vitória de Santo Antão (PE). Nos outros anos, a soma dos municípios tem de ser igual ao total oficial.
- **Mineradores e não mineradores da RI (DECISÃO-MANTENEDOR de 28/12/2026):** a despesa por função por habitante é publicada também para dois grupos que dividem a RI: os mineradores (Parauapebas, 1505536; Canaã dos Carajás, 1502152; Marabá, 1504208; e Curionópolis, 1502772) e os não mineradores (os outros 8 da RN-TER-01). O valor de cada grupo é a soma da despesa dividida pela soma da população dos seus municípios, e não a média simples. Os mineradores são os da RI que estão entre os 10 mineradores do Pará da RN-TER-09, lista fixa em toda a série; coincidem com os que a página do `obcefem` cita.
  - **Identificadores (DECISÃO-MANTENEDOR de 30/12/2026):** `mineradores_ri` e `nao_mineradores_ri`.
  - "Não minerador" é o nome do grupo, e não quer dizer sem CFEM: 7 dos 8 têm arrecadação de 2022 a 2025, que soma 0,03% da arrecadação dos 12 (reproduzido em 28/12/2026).
- **Fonte:** DECISÃO-MANTENEDOR de 30/12/2026 (Brasil: base da composição da receita, CFEM zero, Brasília e Fernando de Noronha, população de 2023 e ausência de subfunções), de 28/12/2026 (grupo dos maiores mineradores; mineradores e não mineradores da RI; Brasil) e de 19/11/2026 (confirmação da proposta); Dedução, por coerência com DECISÕES §Municípios da RI Carajás e RN-MOD-17. Nenhuma fonte fixa essa fórmula.
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-MOD-18. A fórmula reproduz o PIB per capita da RI Carajás publicado pela FAPESPA.
- **Relacionadas:** RN-TER-02, RN-TER-09, RN-MOD-17

### RN-MOD-19: Preço internacional não é atribuído a município
- **Status:** DECIDIDA
- **Regra:** Preços de commodities são séries globais e não devem ser atribuídos a um município nem apresentados como preço realizado numa empresa ou no Pará.
- **Motivo:** São preços de referência internacionais; atribuí-los a um município seria afirmar o que a fonte não diz.
- **Exemplo:** O preço do minério de ferro é uma série global e não aparece no recorte de Canaã dos Carajás. Na observação, o nível territorial dessas séries é `global` (RN-MOD-03, exceção de 21/11/2026).
- **Fonte:** BLOCOS §Bloco 2 ("séries globais (sem recorte municipal)"); VAL-15/10 §Matriz operacional (World Bank Pink Sheet); LAB-19/10 §4 (FRED e World Bank Pink Sheet); CONSUMO §Economia.
- **Relacionadas:** RN-FNT-05, RN-MOD-03

### RN-MOD-20: Ano de referência sempre exibido
- **Status:** DECIDIDA
- **Regra:** Todo número exibido deve vir acompanhado do seu ano (ou período) de referência.
- **Motivo:** Evita anunciar dado mais novo do que o existente e torna a defasagem visível.
- **Exemplo:** Um gráfico de PIB municipal mostra 2023 como último ano, mesmo que a fonte publique outro ano mais tarde.
- **Fonte:** VAL-15/10 §Resposta ao orientador (item 3); PLANO §Riscos e cuidados.
- **Relacionadas:** RN-TMP-01, RN-VPU-09

### RN-MOD-21: Proveniência acompanha o dado
- **Status:** DECIDIDA
- **Regra:** Todo dado tratado deve carregar quando foi gerado, de qual fonte e de qual ano-base, e a edição e a data de coleta da fonte.
- **Motivo:** Permite exibir "atualizado em" e torna evidente quando uma fonte parou.
- **Exemplo:** O manifesto de qualidade da distribuição da CFEM de 2025 registra o hash da origem, 11/12 municípios presentes e a ausência de julho em todo o arquivo (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026 com arquivos da ANM (o hash é o do arquivo de 24/10/2026).
- **Fonte:** DECISÕES §Arquitetura e padrões de dados ("Proveniência embutida"); VAL-15/10 §Marco 1, §Marco 2.
- **Relacionadas:** RN-FON-13, RN-ENT-04

### RN-MOD-22: Período do fenômeno separado da data de coleta
- **Status:** DECIDIDA
- **Regra:** O período a que o dado se refere não deve ser confundido com a data em que ele foi coletado ou atualizado.
- **Motivo:** Um dado coletado numa data pode se referir a um ano anterior.
- **Exemplo:** A população de 2025 coletada em out/2026 tem período 2025 e data de coleta out/2026.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados (`ano` e `atualizado_em`); VAL-15/10 §Marco 1.
- **Relacionadas:** RN-MOD-21

### RN-MOD-23: Eleitorado guarda total e gênero
- **Status:** DECIDIDA
- **Regra:** O número de eleitores deve ser guardado como total e por gênero, e a escolha do que exibir deve ser feita na apresentação.
- **Motivo:** Segue o princípio de guardar no detalhe e decidir na saída.
- **Exemplo:** Eleitorado por município e zona, agregado por município.
- **Fonte:** DECISÕES §Número de eleitores; BLOCOS §Bloco 1.
- **Relacionadas:** RN-MOD-05, RN-TER-08

### RN-MOD-24: Valor real e índice de correção
- **Status:** DECIDIDA
- **Regra:** A data-base do valor real é dezembro do último ano fechado: hoje, dezembro de 2025. Ela é atualizada automaticamente quando o IPCA de dezembro de um novo ano for publicado (dezembro de 2025 vale até sair o IPCA de dezembro de 2026); a cada troca, todos os valores reais são recalculados e o manifesto registra a nova data-base. Dentro de um ano, a data-base não acompanha o mês mais recente do índice. O índice e a forma de publicação estão decididos em RN-MOD-28.
- **Motivo:** Sem a data-base, o valor real não pode ser calculado nem rotulado. A escolha define só a escala dos números, não a forma da série; trocar uma vez por ano mantém os valores em dinheiro recente sem mudá-los a cada mês.
- **Exemplo:** Despesa per capita por função, 2013–2025: o valor nominal continua publicado, e o valor real da mesma série fica expresso em reais de dezembro de 2025, com o índice de dezembro de 2025 igual a 7.403,29 (consulta de 02/11/2026, RN-MOD-28).
- **Exceções:** Em 09/11/2026 a data-base tinha sido fixada em dezembro de 2025 sem atualização; em 20/11/2026 o mantenedor decidiu que ela acompanha dezembro do último ano fechado. Valores reais citados fora do observatório mudam a cada troca anual; a data-base fica sempre visível no rótulo e no manifesto.
- **Fonte:** CONSUMO §Finanças públicas e índices (despesa per capita); DECISÃO-MANTENEDOR de 26/10/2026 (o valor real fica para uma etapa futura); DECISÃO-MANTENEDOR de 02/11/2026 (índice e forma decididos); DECISÃO-MANTENEDOR de 09/11/2026 (data-base em dezembro de 2025) e de 20/11/2026 (atualização anual da data-base).
- **Relacionadas:** RN-MOD-17, RN-MOD-26, RN-MOD-28

### RN-MOD-25: Manifesto único de indicadores
- **Status:** DECIDIDA
- **Regra:** Deve existir um manifesto único que descreva cada indicador (identificação, nome, bloco, fonte, método, frequência e estratégia, congelado ou recalculado) e a lista de municípios de comparação.
- **Motivo:** É a fonte da verdade: documentação, agenda e configuração no mesmo lugar.
- **Exemplo:** O Barômetro da Sustentabilidade consta como "congelado, não promovível".
- **Exceções:** Nome, formato e local do arquivo ficam fora desta documentação. Por decisão do mantenedor de 21/11/2026, o manifesto também traz o nível de acesso de cada indicador (A, B, C ou D), com o texto que explica que o nível não é juízo de qualidade (RN-FON-01).
- **Fonte:** DECISÕES §Arquitetura e padrões de dados ("Manifesto"), §Indicadores compostos; LAB-19/10 §7 (Próximos passos, item 5); DECISÃO-MANTENEDOR de 21/11/2026 (nível de acesso).
- **Relacionadas:** RN-IND-01, RN-TER-09, RN-TMP-02, RN-FON-01

### RN-MOD-26: Valores monetários em valor nominal por enquanto
- **Status:** DECIDIDA
- **Regra:** Os valores monetários devem ser publicados em valor nominal, como a fonte os informou, sem correção por índice de preços, até a publicação do valor real (RN-MOD-24, RN-MOD-28).
- **Motivo:** Quando a regra foi decidida, nenhum indicador exigia valor real. Desde 28/12/2026 o valor real está implementado (índice em RN-MOD-28, data-base em RN-MOD-24), e esta regra deixa de limitar os indicadores que têm a versão real publicada; ela segue valendo enquanto o pacote publicado não trouxer o IPCA e para os que não têm versão real.
- **Exemplo:** Despesa per capita por função, 2013–2025, em valor nominal.
- **Exceções:** O valor real é um pedido do projeto e entra como indicador à parte (RN-MOD-28), com índice e data-base explícitos; a data-base é dezembro do último ano fechado, hoje dezembro de 2025 (RN-MOD-24); enquanto o valor real não for publicado, só o valor nominal é publicado.
- **Fonte:** DECISÃO-MANTENEDOR de 26/10/2026; CONSUMO §Finanças públicas e índices (despesa per capita).
- **Relacionadas:** RN-MOD-24, RN-MOD-28, RN-MOD-17

### RN-MOD-27: Idioma dos campos
- **Status:** DECIDIDA
- **Regra:** Os nomes dos campos da observação são em português.
- **Motivo:** Decisão do mantenedor entre as duas versões das fontes; os dados de origem (IBGE, ANM) e a documentação já estão em português, e os nomes serão a interface pública da API (RN-ENT-02).
- **Exemplo:** `municipio_id`, como em DECISÕES, e não `geo_id`, como em CONSUMO e VAL-15/10.
- **Exceções:** Os nomes exatos e a lista de campos estão em RN-MOD-03.
- **Fonte:** DECISÃO-MANTENEDOR de 30/10/2026; Versão adotada: DECISÕES §Arquitetura e padrões de dados (04/10/2026, última edição 20/10/2026). Versão não adotada: CONSUMO §Contrato de dados para o front-end (02/10/2026); VAL-15/10 §Marco 1 (15/10/2026).
- **Relacionadas:** RN-MOD-03, RN-ENT-02

### RN-MOD-28: Índice e forma do valor real
- **Status:** DECIDIDA
- **Regra:** O valor real é calculado com o IPCA e publicado como indicador à parte, ao lado do valor nominal, que continua publicado. O dado mensal é corrigido pelo índice do próprio mês, e o dado anual, pela média anual do índice. O índice e a data-base ficam explícitos no manifesto de indicadores (RN-MOD-25). A data-base é dezembro do último ano fechado, hoje dezembro de 2025 (RN-MOD-24).
  - **Visão inicial (DECISÃO-MANTENEDOR de 28/12/2026):** no portal, os gráficos em reais abrem no valor nominal, com o botão do valor real visível e o rótulo dizendo qual visão está ativa. Motivo: o nominal é o número que o leitor encontra na fonte oficial.
- **Motivo:** Decisão do mantenedor. Sem correção, a inflação aparece como crescimento nas séries longas. O IPCA é oficial, aberto e vem do mesmo serviço do IBGE que o projeto já usa para a população. A média anual combina com valores de fluxo, como despesa e CFEM, que se acumulam ao longo do ano; essa justificativa é raciocínio do projeto, não vem de uma fonte de decisão.
- **Exemplo:** O IPCA tem número-índice mensal (base dezembro de 1993 = 100), por exemplo 7.695,82 em setembro de 2026. Em 02/11/2026, a consulta à tabela 1737, variável 2266, do SIDRA devolveu 285 meses de janeiro de 2003 a setembro de 2026, sem valores vazios; a média de 2025 foi 7.300,84 e dezembro de 2025, 7.403,29 (consulta de 02/11/2026).
- **Exceções:** Enquanto o valor real não for publicado, vale RN-MOD-26. Implementado em 28/12/2026; os casos que esta regra não cobre estão em `pendencias.md`, seção 4, a confirmar pelo mantenedor. O valor real se aplica a todos os indicadores em reais: CFEM arrecadada, recebida e declarada pelo município, autuações, despesa por função, receita corrente, ICMS, investimento e os per capita derivados deles; e ao PIB municipal, rotulado "em poder de compra de dezembro de 2025 (IPCA), não é o crescimento real do IBGE". Preços em dólar (ferro e cobre) não são corrigidos pelo IPCA (decisão de 20/11/2026). Não se publica o mesmo dado anual com dois métodos de correção; um segundo método entraria como definição explícita à parte. O IGP-M, da FGV, não foi avaliado.
- **Fonte:** DECISÃO-MANTENEDOR de 02/11/2026, de 20/11/2026 (indicadores a que se aplica) e de 28/12/2026 (visão inicial no portal); CONSUMO §Finanças públicas e índices (despesa per capita); consulta ao SIDRA em 02/11/2026.
- **Relacionadas:** RN-MOD-24, RN-MOD-25, RN-MOD-26, RN-MOD-17

## Notas de evidência

Evidência datada que sustenta ou qualifica as regras acima. Nenhuma nota muda o status da regra. Ordem: a das regras.

#### RN-MOD-14: Não misturar projeção

- **Evidência de 19/11/2026 (consulta às publicações do IBGE):** as Projeções da População do IBGE (revisão de 2024, que incorpora o Censo 2022) cobrem só o Brasil e as unidades da federação, de 2000 a 2070; não há projeção oficial por município. As estimativas municipais anuais (a série usada pelo observatório, RN-FNT-01) partem da projeção do estado e repartem entre os municípios pela tendência entre os censos de 2010 e 2022 (nota metodológica das estimativas de 2024). Fontes: IBGE, "Projeções da população: Brasil e unidades da federação", Relatórios Metodológicos v. 40, 3ª ed.; IBGE, nota metodológica das Estimativas da População 2024. O observatório não usa projeção em 19/11/2026; a regra segue PROPOSTA.

#### RN-MOD-16: Fluxo e estoque não se somam

- **Evidência de 19/11/2026 (catálogo público da Base dos Dados, sem credencial, só nomes de colunas; reproduzido com `uv run python -m scripts.sondas.basedosdados_colunas microdados_movimentacao microdados_vinculos`; e páginas do MTE):** `caged.microdados_movimentacao` tem 25 colunas por movimentação (entre elas `id_municipio`, `ano`, `mes`, `cnae_2_subclasse`, `cbo_2002`, `idade`, `sexo`, `raca_cor`, `grau_instrucao`, `salario_mensal`, `saldo_movimentacao`, `tipo_movimentacao` e `indicador_fora_prazo`); `rais.microdados_vinculos` tem 67 colunas por vínculo (entre elas `vinculo_ativo_3112`, `tipo_vinculo`, `natureza_juridica`, `tempo_emprego`, remuneração de cada mês e `motivo_desligamento`). Segundo o comparativo RAIS × CAGED do MTE, a RAIS abrange estatutários, celetistas, temporários e avulsos e é anual, com o estoque em 31/12; o CAGED cobre só celetistas e é mensal, com admissões e desligamentos. A Nota Técnica MTE 082/11 (2011, anterior ao Novo CAGED) dava cobertura de cerca de 97% dos estabelecimentos para a RAIS e de 85% para o CAGED; não foi conferido se isso mudou com o eSocial. A Nota Técnica da RAIS 2023 registra a reclassificação de contratos por lei municipal como estatutários a partir do ano-base 2023 e subdeclaração de estatutários na transição para o eSocial. Conclusão: o CAGED é mais recente e mensal; a RAIS tem cobertura maior (inclui o setor público) e mais variáveis; uma não substitui a outra.

#### RN-MOD-18: Razão regional como soma sobre soma

- **Evidência de 19/11/2026 (SIDRA, tabelas 5938, variável 37, e 6579, variável 9324, ano 2021, os 12 municípios; reproduzido com `uv run python -m scripts.sondas.pib_per_capita_ri`):** o PIB per capita da RI Carajás em 2021 calculado como soma dos PIBs ÷ soma das populações dá R$ 147.762; como média dos 12 PIBs per capita, R$ 126.101. A FAPESPA publica R$ 147.782 para a RI Carajás em 2021 (Relatório "PIB dos Municípios Paraenses 2021", transcrito, não conferido na tabela da FAPESPA): a soma sobre soma reproduz o número oficial com diferença de 0,014%; a média das razões fica 15% abaixo. O relatório da FAPESPA não descreve a fórmula; a conclusão vem da reprodução.
- **Evidência de 28/12/2026 (gráficos da página publicada do `obcefem` com as médias dos mineradores e dos não mineradores da RI; IPCA da tabela 1737 do SIDRA):** os números da página, de 2013 a 2024, em agricultura, educação, saúde e segurança, foram reproduzidos a partir da despesa liquidada da DCA e da população do IBGE, com diferença máxima de R$ 4,90 por habitante, e só do arredondamento fora de 2022. A conta que os reproduz não é a desta regra: é a média simples dos valores municipais, corrigida pelo IPCA de dezembro de cada ano até abril de 2026, e a linha dos mineradores só fecha com três municípios, sem Canaã dos Carajás, embora a página cite quatro. O LAGEM não confirmou o método; a conclusão vem da reprodução. Detalhes no [registro](../registros/mineradores-da-ri-2026-12-28.md).
