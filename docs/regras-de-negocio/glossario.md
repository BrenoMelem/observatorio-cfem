# Glossário

Termos e siglas usados nesta documentação. Os termos de domínio vêm de DECISÕES (§Glossário) e de BLOCOS (§Glossário); os termos próprios da documentação estão na segunda tabela. Legenda de status e siglas das fontes: [README](README.md).

## Termos próprios desta documentação

| Termo | Significado |
| --- | --- |
| RN | Regra de Negócio. Prefixo do identificador de cada regra, no formato `RN-<TEMA>-<NN>` (por exemplo, `RN-CFE-06`); o tema é o prefixo de três letras listado no índice do [README](README.md) |
| status da regra | Situação da regra nesta documentação: DECIDIDA, PROPOSTA ou EM ABERTO. Não se confunde com a natureza do valor nem com o estado de validação |
| DECIDIDA | Regra que vem de DECISÕES, BLOCOS, LAB-19/10 ou VAL-15/10, ou de decisão do mantenedor registrada em 24/10/2026 |
| PROPOSTA | Aguarda confirmação e consta em [pendencias.md](pendencias.md). Regra deduzida, vinda só de CONSUMO, MAPA-TEMAS, PESQUISA, PLANO ou do código, sem decisão registrada |
| EM ABERTO | Ponto sem decisão, ou com fontes em conflito; todos constam em [pendencias.md](pendencias.md) |
| dimensão | Cada um dos quatro agrupamentos de indicadores do produto: social, econômica, ambiental e institucional. É o termo do Product Backlog e das páginas do `obcefem`. A dimensão econômica é a primeira e tem a composição de RN-ENT-12; a correspondência das outras três está decidida em 15/11/2026, salvo a receita × IDSC ([pendencias.md](pendencias.md), seção 4). Não se confunde com bloco temático (a divisão em seis blocos de BLOCOS) |
| eixo | Só o eixo de um gráfico ou de uma classificação (RN-CFE-02, RN-TMP-13, RN-IND-03). Não é sinônimo de dimensão |
| DECISÃO-MANTENEDOR | Decisão do mantenedor, de 24/10/2026, dada nas respostas da Fase 1 |
| observação | Um valor de um indicador para um município e um período, com unidade, natureza, estado de validação, fonte e proveniência |
| natureza do valor | O que o valor é: informado, zero real, zero calculado, zero arredondado, ausente, não divulgado ou não aplicável (RN-MOD-06) |
| estado de validação | Se o valor já passou pelas validações e reconciliações: validado ou provisório (RN-MOD-07) |
| informado | Natureza do valor: a fonte informou um valor diferente de zero |
| zero real | Natureza do valor: a fonte informou explicitamente o valor zero |
| zero calculado | Natureza do valor: o resultado exato do cálculo é zero |
| zero arredondado | Natureza do valor: o resultado exato é diferente de zero e aparece como zero na precisão publicada |
| ausente | Natureza do valor: a fonte não tem o valor, ou não há linha para o município e o período. Não é zero |
| não divulgado | Natureza do valor: a fonte tem o valor, mas não o divulga. Não é zero |
| não aplicável | Natureza do valor: a medida não faz sentido para o município ou o período |
| provisório | Estado de validação de um valor publicado antes de o conjunto estar fechado ou reconciliado |
| validado | Estado de validação de um valor que passou pelas checagens e pela reconciliação exigidas |
| homologado | Dado que passou por validação e reconciliação e pode alimentar gráficos |
| lote | Conjunto de dados coletado e tratado numa execução, que é validado e publicado, ou barrado, como um todo |
| camada publicada | O conjunto de dados tratados e validados que o front-end, as exportações e o assistente consomem. É entregue por API própria (RN-ENT-02) |
| camada tratada | Os dados já padronizados e versionados entre as fontes e o consumo |
| proveniência | Origem do dado: URL, edição da fonte, checksum, data de coleta, filtros e versão do tratamento |
| tabela de equivalência (de-para) | Tabela que liga um identificador de uma fonte (nome de município, código do TSE) ao código IBGE |
| manifesto | Descrição única de cada indicador (identificação, bloco, fonte, método, frequência, estratégia) e da lista de municípios de comparação |
| congelado | Indicador composto que entra com o valor publicado pela entidade, com citação, atualizado à mão a cada edição |
| promovível | Marca de um indicador congelado que pode virar cálculo recalculado pelo observatório |
| derivado | Indicador calculado pelo observatório a partir de outros |
| evento | Registro individual guardado com todos os campos (como a autuação), do qual a série é derivada |
| modalidade de distribuição | Tipo de repasse da CFEM na coluna de tipo de distribuição do arquivo da ANM (por exemplo, `Produtor`) |
| reconciliação | Comparação de um total do arquivo da fonte com uma publicação independente da mesma fonte oficial |
| dado bruto | Arquivo baixado da fonte, antes do tratamento |
| ano fechado | Ano em que todos os períodos esperados (por exemplo, os 12 meses da CFEM) estão presentes na fonte |
| titular | Empresa ou pessoa a quem a autuação foi lançada (campo `NomeTitular` do arquivo da ANM) |
| ensaio de custo | Estimativa do processamento de uma consulta ao BigQuery sem executá-la (dry run) |
| issue | Registro de pendência aberto quando uma validação falha |
| ano de referência | Ano a que o dado se refere, distinto da data de coleta |

## Termos de domínio

| Termo | Significado |
| --- | --- |
| agregado (SIDRA) | Tabela temática do SIDRA, identificada por número (por exemplo, 9900 = favelas) |
| AMB | Anuário Mineral Brasileiro (ANM), fonte do valor da produção mineral (VPM) |
| ANM | Agência Nacional de Mineração |
| arrecadação (CFEM) | Royalty gerado pela extração no município de origem; distinto da distribuição e da autuação |
| Atlas da Violência | Estudo do IPEA que publica a taxa de homicídio corrigida |
| autuação | Cobrança que a ANM lança por recolhimento a menor de CFEM; é acusação com valor, não dinheiro em caixa |
| `AVIOL12_THOMIC` | Código da série de taxa de homicídio no IPEADATA |
| Barômetro da Sustentabilidade | Índice de sustentabilidade da FAPESPA (metodologia Prescott-Allen) |
| Base dos Dados (BD) | Iniciativa que espelha dados públicos no BigQuery; nunca é fonte primária; o prefixo `br_` nas tabelas é dela |
| BigQuery | Banco de dados do Google onde a Base dos Dados hospeda as tabelas; exige credencial |
| CadÚnico / CECAD 2.0 | Cadastro Único e seu portal (MDS), fonte de pobreza, sem API |
| CAGED / Novo CAGED | Cadastro Geral de Empregados e Desempregados: admissões e demissões formais (fluxo) |
| Censo Escolar | Levantamento anual do INEP sobre escolas, matrículas, docentes e infraestrutura escolar |
| CFEM | Compensação Financeira pela Exploração de Recursos Minerais, o royalty da mineração |
| CLP | Centro de Liderança Pública; publica o ranking de competitividade |
| CNAE | Classificação Nacional de Atividades Econômicas |
| CODEC/SEGUP-PA | Estatísticas de segurança pública do Pará |
| Coleção 11 | Versão mais recente do MapBiomas (1985–2025) |
| DATASUS | Órgão de dados do Ministério da Saúde; mantém o SIM |
| DCA / Anexo I-E | Declaração de Contas Anuais do SICONFI; o Anexo I-E traz a despesa por função |
| DETRAN-PA | Departamento de Trânsito do Pará; alternativa estadual para a frota |
| distribuição (CFEM) | Parcela da CFEM repassada a cada município (CFEM recebida), distinta da arrecadada na origem |
| EECU | Earth Engine Compute Unit, cota de processamento do GEE |
| FAPESPA | Órgão estatístico do Pará; define a RI Carajás |
| fato gerador | Ano em que o débito de CFEM se originou (contraste com lavratura) |
| FINBRA | Base histórica de finanças municipais do Tesouro, organizada no IPEADATA |
| FRED | Federal Reserve Economic Data, API de séries econômicas; reserva das commodities desde 10/11/2026 (a fonte principal é o Pink Sheet) |
| GEE (Google Earth Engine) | Plataforma do Google para dados geoespaciais; rota do MapBiomas |
| `id_ente` | Parâmetro do SICONFI que recebe o código IBGE do município |
| IDEB | Índice de Desenvolvimento da Educação Básica |
| IDH-M | Índice de Desenvolvimento Humano Municipal |
| IDSC | Índice de Desenvolvimento Sustentável das Cidades |
| INEP | Instituto Nacional de Estudos e Pesquisas Educacionais |
| IPEA | Instituto de Pesquisa Econômica Aplicada |
| IPEADATA | Base de séries do IPEA; o ambiente Regional traz dados municipais |
| lavratura | Ano em que a ANM emitiu a autuação (contraste com fato gerador) |
| MapBiomas | Mapeamento anual de uso e cobertura do solo do Brasil |
| MSC | Matriz de Saldos Contábeis: declaração contábil mensal do município ao SICONFI, com fonte de recursos, função e subfunção |
| N6 | Parâmetro do SIDRA que recorta o resultado a nível municipal |
| Pink Sheet | Planilha mensal de preços de commodities do World Bank (só download); fonte do ferro e do cobre |
| PySUS | Biblioteca que baixa e converte microdados do DATASUS, citada por DECISÕES como rota de saúde |
| RAIS | Relação Anual de Informações Sociais: vínculos formais (estoque), com quebras por setor, sexo e escolaridade |
| RI Carajás | Região de Integração Carajás: 12 municípios do Pará |
| RREO | Relatório Resumido da Execução Orçamentária, bimestral (LRF, arts. 52 e 53); o Anexo 2 traz a despesa por função e subfunção |
| SEEG | Sistema de Estimativas de Emissões de Gases de Efeito Estufa |
| Senatran | Secretaria Nacional de Trânsito; frota de veículos |
| SICONFI | Sistema de Informações Contábeis e Fiscais do Setor Público |
| SIDRA | Sistema IBGE de Recuperação Automática; API de agregados do IBGE |
| SIM | Sistema de Informações sobre Mortalidade (DATASUS) |
| TD 3146 | Texto para Discussão 3146 do IPEA: relação receita per capita × IDSC |
| TSE | Tribunal Superior Eleitoral; fonte do número de eleitores |
| VAB | Valor Adicionado Bruto, componente setorial do PIB |
| VPM | Valor da Produção Mineral, base da CFEM, publicado pela ANM no AMB; só existe por UF |
