# Validação e publicação

Regras sobre o que um lote precisa cumprir para ser publicado e sobre o que fazer quando não cumpre. Legenda de status e siglas das fontes: [README](README.md). As regras de entrega ao consumidor estão em [entrega-dos-dados.md](entrega-dos-dados.md).

### RN-VPU-01: Publicar só lotes validados
- **Status:** DECIDIDA
- **Regra:** Somente lotes que passaram por todas as validações devem ser publicados, e uma execução cujo lote falhar não deve publicar nenhum dado novo desse indicador.
- **Motivo:** Publicar dado não validado transmite como certo um número que pode estar errado.
- **Exemplo:** O arquivo agregado da distribuição da CFEM de 2025 registra "pronto para publicar: não" e serve só a testes mensais, não a um total anual (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Exceção da CFEM declarada pelo município (DECISÃO-MANTENEDOR de 05/12/2026):** na receita e na despesa com e sem fonte CFEM declaradas pelo município (RN-CFE-24), a conferência entre a MSC e a DCA é informativa: o valor é publicado e alimenta os gráficos mesmo quando diverge da DCA ou não tem DCA, marcado como "não conferido com a DCA" e com o motivo no relatório de qualidade. A exceção segue o notebook `scripts/financas/cfem_siconfi_municipios.ipynb` e não vale para os demais indicadores do SICONFI (salvo as exceções seguintes) nem para as outras fontes.
- **Exceção da receita corrente, da cota-parte do ICMS e do investimento (DECISÃO-MANTENEDOR de 05/12/2026):** nesses três indicadores da DCA, Anexos I-C e I-D (RN-ENT-12), a conferência também é informativa: o valor é publicado e alimenta os gráficos mesmo quando diverge da referência ou não a tem, com o resultado marcado no dado (conferido, divergente ou sem referência) e o motivo no relatório de qualidade. A referência é o RREO do 6º bimestre e, onde não houver RREO, de 2019 em diante, a MSC.
- **Exceção da despesa por função e dos impostos próprios (DECISÃO-MANTENEDOR de 26/12/2026):** na despesa por função (RN-FNT-04) e nos impostos próprios, no IPTU, no ISSQN e na cota-parte do FPM (RN-IND-14), a conferência também é informativa, com o resultado marcado no dado e o motivo no relatório de qualidade. As conferências internas do lote continuam barrando.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados (Validação antes de publicar); VAL-15/10 §Marco 4, §Rodada adicional; DECISÃO-MANTENEDOR de 05/12/2026 (exceções da CFEM declarada e da receita corrente, do ICMS e do investimento) e de 26/12/2026 (exceção da despesa por função e dos impostos próprios).
- **Relacionadas:** RN-VPU-03, RN-VPU-08, RN-VPU-10

### RN-VPU-02: Checagens mínimas antes de publicar
- **Status:** DECIDIDA
- **Regra:** Todo lote deve ser checado quanto a: o município existe na lista oficial, o valor informado não é nulo, a série não encolheu em relação à versão anterior e o número está numa faixa plausível.
- **Motivo:** São as verificações simples que pegam a maior parte dos erros de fonte e de tratamento.
- **Exemplo:** Um valor de CFEM para um código que não está entre os 12 municípios não passa na checagem de existência.
- **Exceções:** (1) A checagem "série não encolheu" fica desligada para as autuações da CFEM (RN-CFE-15). (2) "Valor não nulo" vale para observações informadas; a ausência e a não divulgação são registradas pela natureza do valor (RN-MOD-11). (3) Na arrecadação da CFEM, "a série não encolheu" tem limites fixados em 19/11/2026, os mesmos da trava da `obcefem_api` (`scripts/gerar_dados.py`, conferido em 19/11/2026): em anos encerrados, uma queda de mais de 2% no total nacional em relação à versão publicada, ou qualquer perda de registros dos 12 municípios, bloqueia o lote. Publicar mesmo assim só por decisão manual registrada. A versão bloqueada continua baixada e arquivada (RN-TMP-18), marcada como reprovada, e não é publicada nem usada. Na CFEM recebida (arquivo de distribuição da ANM) valem os mesmos limites, sem contar as linhas com valor zero como registro (decisão de 20/12/2026, depois das versões truncadas que a ANM publicou de 05 a 17/11/2026; ver as notas de evidência de RN-CFE-10). (4) As médias de grupo da comparação do gasto da CFEM (RN-CFE-24, nível `grupo`) ficam fora da checagem "a série não encolheu", porque são recalculadas a cada coleta e mudam quando muda quem entra no grupo (uma retificação legítima de um município pode tirar a média de um ano). Quando uma média publicada antes some, ou o número de municípios de um grupo e ano cai, o relatório de qualidade aponta, sem bloquear o lote. As observações municipais continuam sujeitas à checagem. Decisão de 30/11/2026; o produto já deixava as médias fora desde 29/11/2026, mas ainda não aponta o sumiço no relatório.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados (Validação antes de publicar); DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 3) de 19/11/2026 (limites da arrecadação da CFEM) e de 30/11/2026 (médias de grupo da comparação do gasto da CFEM).
- **Relacionadas:** RN-MOD-11, RN-CFE-15, RN-TER-01, RN-CFE-12, RN-TMP-18, RN-CFE-24

### RN-VPU-03: Se a validação falha, manter o último dado bom
- **Status:** DECIDIDA
- **Regra:** Quando a validação falhar, o pipeline deve manter o último dado bom publicado e abrir uma issue (registro de pendência), e não deve publicar o lote com falha.
- **Motivo:** Uma fonte fora do ar ou um lote ruim não quebra o que o consumidor já vê, e a falha fica registrada.
- **Exemplo:** Se o arquivo da ANM mudar de colunas, o último lote validado continua publicado e a pendência é aberta.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados; PLANO §Arquitetura e fluxo geral.
- **Relacionadas:** RN-VPU-01, RN-VPU-04, RN-ENT-01

### RN-VPU-04: Mudança de colunas da fonte falha o lote
- **Status:** DECIDIDA
- **Regra:** A mudança de colunas ou de formato de um arquivo de fonte deve ser detectada e deve fazer o lote falhar de forma explícita, e nunca deve resultar em publicação silenciosa.
- **Motivo:** Uma mudança de layout pode quebrar o tratamento sem aviso e produzir números errados.
- **Exemplo:** O metadado da ANM para o AMB diz separador ponto e vírgula, mas o arquivo real usa vírgula (transcrito do relatório LAB-19/10, não conferido no JSON).
- **Fonte:** VAL-15/10 §Marco 2 ("testes de contrato para mudanças de coluna"); PLANO §Riscos e cuidados (Fonte muda o layout do arquivo); DECISÕES §Bloco 3 (VPM).
- **Relacionadas:** RN-VPU-03, RN-FON-18

### RN-VPU-05: Lote bloqueia quando falta mês esperado
- **Status:** DECIDIDA
- **Regra:** Quando um mês esperado estiver ausente, o lote não deve fechar o total do período e deve registrar se a falta é da fonte ou se o município realmente não recebeu.
- **Motivo:** Fechar um total com mês faltante produz um número que parece completo e não é.
- **Exemplo:** O arquivo de distribuição da CFEM tem linhas nacionais de janeiro a junho e de agosto a dezembro de 2025, e nenhuma em julho (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Exceções:** Os meses já presentes podem ser publicados como "provisório" (RN-CFE-06); o que fica bloqueado é o total anual.
- **Fonte:** VAL-15/10 §Marco 2; DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 5).
- **Relacionadas:** RN-CFE-05, RN-CFE-06, RN-CFE-07

### RN-VPU-06: Relatório de qualidade por execução
- **Status:** DECIDIDA
- **Regra:** Cada execução de coleta deve produzir um relatório de qualidade com linhas lidas, municípios presentes, anos, nulos, duplicatas, faixas de valores e divergência com a fonte primária.
- **Motivo:** Permite ver, sem abrir o dado, se o lote cobre o que deveria.
- **Exemplo:** O manifesto da distribuição de 2025 registra o hash da origem, 11 dos 12 municípios presentes e os meses ausentes (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** VAL-15/10 §Marco 3; LAB-19/10 §7 (Próximos passos, item 5).
- **Relacionadas:** RN-MOD-21, RN-VPU-11

### RN-VPU-07: Conferência com publicação independente antes de homologar
- **Status:** DECIDIDA
- **Regra:** Todo indicador tem um modo de conferência com publicação independente da fonte oficial, definido na regra do tema; a reconciliação de um mês e de uma modalidade não homologa o ano nem as demais modalidades, e a tolerância da diferença é a da regra de cada fonte (RN-CFE-12, RN-FNT-02, RN-FNT-04, RN-FNT-05, RN-CFE-24 e RN-IND-14). Os modos são três:

  | Modo | O que acontece | Indicadores |
  | --- | --- | --- |
  | **Trava** | Só é homologado e publicado o recorte que confere com a publicação independente; o que não confere fica fora, com o motivo no relatório de qualidade | CFEM arrecadada e CFEM recebida, categoria `produtor` (RN-CFE-12); CFEM arrecadada detalhada, pela soma ao centavo com a CFEM arrecadada (RN-CFE-28, 23/12/2026); totais do Brasil da estimativa pela lei e da simulação pela regra atual, pela base conferida com a tabela da ANM (RN-CFE-26, 20 e 23/12/2026); médias por município do Brasil, pelo numerador (RN-CFE-27, 23/12/2026); preços do Pink Sheet (RN-FNT-05); população estimada, inclusive o total do Brasil, pela soma dos municípios da mesma tabela oficial; número-índice do IPCA, pela variação mensal que o Banco Central publica, igual em duas casas (RN-MOD-28, escolha da implementação de 28/12/2026, a confirmar) |
  | **Informativa** | Tudo é publicado e alimenta os gráficos, com o resultado no campo `conferencia` (conferido, divergente ou sem referência) e o motivo no relatório | CFEM declarada pelo município (RN-CFE-24, 05/12/2026); CFEM declarada na DCA de 2013 a 2018, com a CFEM recebida da ANM, tipo `Produtor` (RN-CFE-24, 28/12/2026); despesa por função, com o RREO e a MSC (RN-FNT-04, trava até 26/12/2026); impostos próprios, IPTU, ISSQN e FPM, com o RREO e, sem RREO, a MSC, e as proporções da receita corrente e do PIB, que herdam a marca (RN-IND-14, 26/12/2026); SUS, só com a MSC, e FUNDEB, com o RREO e, sem ele, a MSC (RN-IND-14, 28/12/2026); receita corrente, cota-parte do ICMS e investimento, com o RREO do 6º bimestre e, sem RREO, de 2019 em diante, a MSC (RN-ENT-12, 05/12/2026); divisão do ICMS, que herda a marca da cota-parte (RN-ENT-12, 19/12/2026); totais do Pará da estimativa pela lei e da simulação, pela linha do estado na tabela da ANM (RN-CFE-26, 20 e 23/12/2026); médias por município do Pará, pelo numerador (RN-CFE-27, 23/12/2026); médias por município da RI, pela soma da CFEM arrecadada publicada (RN-CFE-27, 25/12/2026); médias dos mineradores do Pará, pela soma dos 8 na tabela da ANM por município (RN-TER-09, 28/12/2026); PIB per capita do Brasil, pelos dois termos: o PIB e a população, cada um com a soma dos municípios (RN-IND-09, 28/12/2026). Nos municípios, a estimativa e a simulação herdam o estado de validação da CFEM arrecadada (RN-CFE-26) |
  | **Sem referência** | Publicado só com as conferências internas do lote (identificação dos municípios, valores numéricos e identidades contábeis, quando houver); o relatório de qualidade registra que o lote não teve referência externa | PIB municipal do SIDRA 5938, porque a fonte oficial é a única publicadora (27/11/2026; o arquivo de base do IBGE traz o mesmo dado com três casas e não é referência independente); CFEM recebida, categoria `afetado`, porque a página da ANM não a traz (20/12/2026, RN-CFE-10); autuações da CFEM, porque a consulta da ANM por processo só mostra a dívida em aberto (25/12/2026, RN-CFE-13); médias da CFEM por substância, sem publicação oficial comparável encontrada (28/12/2026, RN-CFE-27); linhas do Brasil nas finanças (investimento, despesa por função e composição da receita), porque a exportação nacional do Tesouro exige captcha; valor extremo fica na conta e vai para o relatório (28/12/2026, RN-ENT-12) |

  Indicador novo começa no modo trava; só passa a outro modo por decisão do mantenedor registrada na regra do tema e nesta tabela.
- **Motivo:** O arquivo oficial pode ter lacunas que só aparecem na comparação com outra publicação. Nem todo dado tem uma segunda publicação, e em parte deles a conferência compara duas declarações do mesmo ente, o que mostra consistência e não justifica barrar a publicação.
- **Exemplo:** A distribuição de maio de 2025, do tipo `Produtor`, bateu com o PDF da remessa 696 da ANM (emitida em 07/05/2025): Canaã R$ 60.776.801,44, Parauapebas R$ 42.951.670,43 e Marabá R$ 17.289.067,88 (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Exceções:** Nenhuma fora da tabela. A tabela substitui, em 20/12/2026, as exceções que a regra acumulava: a da tolerância de cada fonte (RN-VPU-12 ficou obsoleta em 28/11/2026), a da fonte oficial única (27/11/2026), a da CFEM declarada pelo município (05/12/2026) e a da receita corrente, da cota-parte do ICMS e do investimento (05/12/2026). O conteúdo delas não mudou; só a forma.
- **Fonte:** VAL-15/10 §Marco 2, §Rodada adicional; CONSUMO §Ordem recomendada para prova de consumo; DECISÃO-MANTENEDOR de 27/11/2026 (fonte oficial única), de 05/12/2026 (CFEM declarada; receita corrente, ICMS e investimento), de 19/12/2026 (divisão do ICMS), de 20/12/2026 (reescrita em três modos, CFEM recebida `afetado` e estimativa pela lei) e de 23/12/2026 (simulação pela regra atual, médias por município e arrecadação por substância e titular) e de 26/12/2026 (despesa por função passa de trava a informativa; impostos próprios, IPTU, ISSQN e FPM) e de 28/12/2026 (PIB per capita do Brasil, SUS e FUNDEB, CFEM declarada de 2013 a 2018, médias dos mineradores do Pará, médias por substância e linhas do Brasil nas finanças).
- **Relacionadas:** RN-VPU-08, RN-VPU-10, RN-VPU-12, RN-CFE-10, RN-CFE-12

### RN-VPU-08: Somas brutas são provisórias
- **Status:** DECIDIDA
- **Regra:** Somas calculadas sobre o arquivo bruto devem ser tratadas como provisórias e não homologadas até a reconciliação com a fonte oficial.
- **Motivo:** O total do arquivo pode divergir do total oficial publicado.
- **Exemplo:** A soma nacional da arrecadação de 2025 foi R$ 7.910.581.327,56, que arredonda para os R$ 7,91 bilhões do Relatório de Gestão 2025 da ANM; é um controle de escala nacional e arredondado, não uma conferência municipal (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** VAL-15/10 §Rodada adicional.
- **Relacionadas:** RN-VPU-07, RN-CFE-12

### RN-VPU-09: Cada ponto exibido leva seus metadados
- **Status:** DECIDIDA
- **Regra:** Cada ponto exibido ao público deve mostrar fonte, unidade, ano de referência, data de atualização e estado de validação, e a ausência não deve aparecer como zero.
- **Motivo:** O leitor precisa julgar o número sem abrir a fonte.
- **Exemplo:** População municipal e CFEM, em painéis separados, mostram os cinco metadados.
- **Fonte:** VAL-15/10 §Resposta ao orientador (item 3).
- **Relacionadas:** RN-MOD-07, RN-MOD-08, RN-MOD-20

### RN-VPU-10: Só dados homologados alimentam os gráficos
- **Status:** DECIDIDA
- **Regra:** Os gráficos devem consumir apenas dados homologados da camada publicada, e não devem consumir os arquivos nacionais da ANM diretamente.
- **Motivo:** O arquivo bruto pode ter lacunas e campos identificadores.
- **Exemplo:** O CSV de distribuição de 2025 sem julho não pode alimentar um gráfico anual.
- **Exceção da CFEM declarada pelo município (DECISÃO-MANTENEDOR de 05/12/2026):** na receita e na despesa com e sem fonte CFEM declaradas pelo município (RN-CFE-24), a conferência entre a MSC e a DCA é informativa: o valor é publicado e alimenta os gráficos mesmo quando diverge da DCA ou não tem DCA, marcado como "não conferido com a DCA" e com o motivo no relatório de qualidade. A exceção segue o notebook `scripts/financas/cfem_siconfi_municipios.ipynb` e não vale para os demais indicadores do SICONFI (salvo as exceções seguintes) nem para as outras fontes.
- **Exceção da receita corrente, da cota-parte do ICMS e do investimento (DECISÃO-MANTENEDOR de 05/12/2026):** nesses três indicadores da DCA, Anexos I-C e I-D (RN-ENT-12), a conferência também é informativa: o valor é publicado e alimenta os gráficos mesmo quando diverge da referência ou não a tem, com o resultado marcado no dado (conferido, divergente ou sem referência) e o motivo no relatório de qualidade. A referência é o RREO do 6º bimestre e, onde não houver RREO, de 2019 em diante, a MSC.
- **Exceção da despesa por função e dos impostos próprios (DECISÃO-MANTENEDOR de 26/12/2026):** na despesa por função (RN-FNT-04) e nos impostos próprios, no IPTU, no ISSQN e na cota-parte do FPM (RN-IND-14), a conferência também é informativa, com o resultado marcado no dado e o motivo no relatório de qualidade. As conferências internas do lote continuam barrando.
- **Fonte:** VAL-15/10 §Resposta ao orientador (item 3); DECISÃO-MANTENEDOR de 05/12/2026 (exceções da CFEM declarada e da receita corrente, do ICMS e do investimento) e de 26/12/2026 (exceção da despesa por função e dos impostos próprios).
- **Relacionadas:** RN-ENT-06, RN-VPU-01

### RN-VPU-11: Tratamento de duplicidades
- **Status:** DECIDIDA
- **Regra:** Uma linha duplicada é a que repete todos os campos de outra linha da fonte; quando houver, o lote deve registrar a contagem de repetições no relatório de qualidade e ficar bloqueado até revisão, sem apagar linhas automaticamente.
- **Motivo:** Descartar sozinho pode eliminar um registro real que por acaso repita valor e data, e publicar sem aviso pode inflar o total. Bloquear não custa nada hoje, porque não há linhas idênticas no arquivo de autuações.
- **Exemplo:** Em 27/10/2026, o arquivo de autuações tinha 21.029 linhas, nenhuma idêntica a outra, e a combinação número do auto + processo de cobrança era única em todas. O mesmo vale para as 176 linhas do recorte dos 12 municípios (reproduzido em 27/10/2026: arquivo da ANM).
- **Exceções:** A arrecadação completa foi verificada em 30/10/2026 e novamente em 03/11/2026: 129 linhas do recorte dos 12 municípios repetem os 14 campos de uma ocorrência anterior, e o lote permanece bloqueado. Nas 129, `DataCriacao` também coincide. A distribuição ainda não foi verificada por esse critério. Repetir apenas parte dos campos (por exemplo, o mesmo processo de cobrança em duas linhas) não é duplicata e não bloqueia o lote.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** o mantenedor decidiu manter o que a `obcefem_api` faz: a arrecadação é publicada somando as 129 linhas repetidas, sem bloquear o lote. Nenhuma linha é apagada, e a contagem de repetições segue devendo constar do relatório de qualidade. O efeito em reais das 129 linhas nos totais não foi medido.
- **Fonte:** DECISÃO-MANTENEDOR de 27/10/2026; VAL-15/10 §Matriz operacional (CFEM autuações).
- **Relacionadas:** RN-VPU-06, RN-CFE-13
- **Evidência:** efeito em reais das repetições medido em 25/11/2026; ver as notas de evidência no fim do arquivo.

### RN-VPU-12: Tolerância da reconciliação
- **Status:** OBSOLETA
- **Obsoleta desde 28/11/2026:** decisão do mantenedor. A tolerância da conferência deixa de ser uma regra geral e passa a ser decidida fonte a fonte, na regra de cada uma, sem mudar os valores que já valiam: zero centavos na CFEM (RN-CFE-12) e na despesa por função do SICONFI (RN-FNT-04); menos de 1 unidade da última casa da planilha anual no Pink Sheet (RN-FNT-05); meia unidade por valor nas identidades do PIB municipal (RN-FNT-02); até R$ 1 ou 0,5% na receita e na despesa com fonte CFEM declaradas pelo município (RN-CFE-24, revisão de 28/11/2026) e, desde 05/12/2026, na marca de conferência da receita corrente, da cota-parte do ICMS e do investimento (RN-ENT-12) e, desde 26/12/2026, na dos impostos próprios, do IPTU, do ISSQN e do FPM (RN-IND-14). Na despesa por função, a diferença de zero centavos, desde 26/12/2026, decide a marca e não a publicação. O texto original fica abaixo, sem alteração, para o histórico.
- **Regra:** A diferença aceita entre o total do arquivo da fonte, arredondado ao centavo, e a publicação independente deve ser zero; qualquer diferença deve bloquear a homologação daquele recorte.
- **Motivo:** Nos casos conferidos os totais coincidiram ao centavo, e uma tolerância percentual esconderia erros reais em valores altos.
- **Exemplo:** Em maio de 2025, os três totais coincidiram ao centavo (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM). Uma diferença de R$ 0,01 seria tratada como erro e investigada.
- **Exceções:** Se um caso real mostrar diferença só de arredondamento do PDF, a regra pode ser revista pelo mantenedor.
- **Exceção do Pink Sheet (DECISÃO-MANTENEDOR de 27/11/2026):** a referência dos preços de ferro e cobre é a planilha anual da mesma edição do World Bank (RN-FNT-05), que arredonda de forma não uniforme (cobre a inteiro, ferro a 0,1; a média mensal de 2002 do cobre, 1559,58, aparece como 1559, e a de 2005, 3678,83, como 3679). Para essa fonte a diferença aceita é menor que 1 unidade da última casa que a anual publica (1 USD/t no cobre, 0,1 USD/dmt no ferro). Ano incompleto (spot de 2008, ano corrente) não é conferido. A exceção não vale para as demais fontes.
- **Fonte oficial única (DECISÃO-MANTENEDOR de 27/11/2026):** a tolerância não se aplica a fonte homologada sem referência externa (modo sem referência de RN-VPU-07); as conferências internas do lote fecham com a tolerância do arredondamento da própria fonte, e nada além dela. No PIB municipal, cada valor do SIDRA é arredondado a mil reais, e a diferença aceita numa identidade é meia unidade por valor envolvido, arredondada para baixo: até 2 mil reais em "soma dos quatro setores = VAB total" (cinco valores) e até 1 mil reais em "VAB total + impostos = PIB" (três valores). Em 2010–2021, nos 12 municípios, 59 de 144 casos diferem em 1 e 2 em 2 na primeira identidade, e 33 diferem em 1 na segunda; com a base de dados do IBGE, em três casas, as duas fecham sem diferença (reproduzido em 27/11/2026 com `uv run python -m scripts.sondas.pib_municipal_ibge`). Município e ano fora da tolerância saem da publicação com o motivo no relatório.
- **Fonte:** DECISÃO-MANTENEDOR de 26/10/2026; VAL-15/10 §Rodada adicional.
- **Relacionadas:** RN-VPU-07

## Notas de evidência

Evidência datada que sustenta ou qualifica as regras acima; nenhuma nota muda o status da regra.

#### RN-VPU-11: Tratamento de duplicidades

- **Evidência de 25/11/2026** (arquivo de arrecadação da Release `anm-2026-11-25-0325`, SHA-256 `54b112be…` do CSV; reproduzido em 25/11/2026 com `uv run python -m scripts.cfem.analisar_duplicatas`). Na edição republicada pela ANM em 23/11/2026, o recorte dos 12 municípios tem 28 linhas que repetem os 14 campos de outra, todas com a mesma `DataCriacao` da original. Somadas, as repetições acrescentam **R$ 22.973,97** a toda a série, em Eldorado do Carajás (2011 e 2022), Marabá (2012, 2014, 2020, 2022, 2023 e 2026) e Parauapebas (2019 a 2021 e 2025). O maior efeito num município e ano é R$ 13.956,81, em Parauapebas, 2020. Com as repetições somadas, as 1.463 células de 2004 a 2025 da tabela oficial da ANM por município e mês coincidem ao centavo com o arquivo (RN-VPU-12; [registro de 25/11/2026](../registros/pipeline-cfem-2026-11-25-referencias.md)). Isso sugere que a própria tabela publicada pela ANM conta as linhas repetidas. A ANM não confirmou a causa das repetições.
