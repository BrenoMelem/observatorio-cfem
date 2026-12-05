# Mineração e CFEM

Regras do Bloco 3 do observatório: CFEM arrecadada, CFEM recebida (distribuição), autuações e valor da produção mineral (VPM). Legenda de status e siglas das fontes: [README](README.md).

## As três medidas da CFEM

As três medidas vêm da ANM em CSVs nacionais, filtrados pelos municípios de interesse. São medidas distintas e nunca se somam.

| Medida | Arquivo da ANM | Chave municipal | O que representa |
| --- | --- | --- | --- |
| Arrecadação | `CFEM_Arrecadacao.csv` | `CodigoMunicipio` | Royalty gerado pela extração no município de origem |
| Distribuição (CFEM recebida) | `CFEM_Distribuicao.csv` | `CodigoEnte` | Repasse que cada município recebe |
| Autuação | `CFEM_Autuacao.csv` (separador `;`) | `Município`, por nome | Cobrança lançada pela fiscalização; acusação com valor, não dinheiro em caixa |

Fonte: DECISÕES §Rotas de coleta por fonte, §Glossário; BLOCOS §Bloco 3; LAB-19/10 §4 (ANM CFEM).

### RN-CFE-01: Fonte única, a ANM
- **Status:** DECIDIDA
- **Regra:** A CFEM arrecadada, a CFEM recebida e as autuações devem vir exclusivamente da ANM, dos arquivos nacionais de dados abertos, filtrados pelos municípios de interesse.
- **Motivo:** Uma só fonte evita divergência entre as três medidas e permite comparar com outros municípios mineradores sem fonte nova.
- **Exemplo:** Para Canaã dos Carajás (1502152), o arquivo de arrecadação 2022–2026 tem 251 linhas, o de distribuição 739 e o de autuação 11 (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3; VAL-15/10 §Rodada adicional.
- **Relacionadas:** RN-CFE-02, RN-TER-09

### RN-CFE-02: Arrecadada, recebida e autuação nunca se somam
- **Status:** DECIDIDA
- **Regra:** A CFEM arrecadada, a CFEM recebida e as autuações não devem ser somadas entre si nem exibidas no mesmo eixo sem aviso, e a arrecadada e a recebida devem aparecer como indicadores distintos.
- **Motivo:** São medidas de natureza diferente: o que a extração gerou, o repasse efetivo e uma cobrança ainda sujeita a recurso.
- **Exemplo:** Em maio de 2025, o repasse do tipo `Produtor` a Canaã foi R$ 60.776.801,44, e isso não é o que as empresas recolheram em Canaã naquele mês (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3; LAB-19/10 §4 (ANM CFEM); CONSUMO §CFEM e receitas minerais.
- **Relacionadas:** RN-CFE-03, RN-CFE-17, RN-ENT-09

### RN-CFE-03: Arrecadação é do município de origem; distribuição é do ente que recebe
- **Status:** DECIDIDA
- **Regra:** A arrecadação deve ser atribuída ao município onde ocorreu a extração, e a distribuição deve ser atribuída ao ente que recebe o repasse; uma não deve ser usada no lugar da outra.
- **Motivo:** O município que arrecada pode não ser o que recebe o valor, e dizer o contrário distorce a leitura da dependência fiscal.
- **Exemplo:** A arrecadação filtra por `CodigoMunicipio`; a distribuição, por `CodigoEnte`.
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3; CONSUMO §CFEM e receitas minerais.
- **Relacionadas:** RN-CFE-02

### RN-CFE-04: Guardar por mês, exibir por ano
- **Status:** DECIDIDA
- **Regra:** A CFEM deve ser guardada no detalhe mensal, e o gráfico deve agregá-la para o ano.
- **Motivo:** O arquivo vem por mês, e o detalhe mensal permite reconciliar e detectar mês ausente.
- **Exemplo:** A distribuição de 2025 é guardada por município, mês e modalidade e somada por ano só na exibição (quando o ano fecha).
- **Exceções:** O ano só fecha com os 12 meses (RN-CFE-06). O mês faz parte do esquema comum (RN-MOD-04).
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3.
- **Relacionadas:** RN-MOD-04, RN-MOD-05, RN-CFE-06

### RN-CFE-05: Não somar total anual com mês ausente
- **Status:** DECIDIDA
- **Regra:** O total anual da CFEM não deve ser calculado nem publicado quando algum mês do ano estiver ausente na fonte.
- **Motivo:** Somar com um mês faltando produz um total que parece completo e não é.
- **Exemplo:** O CSV de distribuição não tem nenhuma linha de julho de 2025, mas a ANM publicou que repassou R$ 478.839.591,45 em julho de 2025 aos estados e municípios produtores; por isso o total anual de distribuição de 2025 estava bloqueado; desde 19/11/2026 ele é publicado marcado como incompleto (RN-CFE-08) (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivo da ANM e notícia da ANM).
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** na `obcefem_api` o total anual do ano em curso é calculado e rotulado "(parcial)", e o mantenedor decidiu manter esse comportamento. A API não verifica meses ausentes no meio da série; esses meses entram como soma menor. Ver também RN-CFE-06.
- **Fonte:** VAL-15/10 §Resposta ao orientador (item 1), §Marco 2, §Rodada adicional; CONSUMO §Validação complementar de 15/10/2026.
- **Relacionadas:** RN-CFE-06, RN-CFE-08, RN-VPU-05, RN-MOD-08

### RN-CFE-06: O ano só fecha com os 12 meses; meses disponíveis saem como provisórios
- **Status:** DECIDIDA
- **Regra:** O ano de CFEM só deve ser considerado fechado quando o arquivo nacional tiver os 12 meses, e os meses já presentes podem ser publicados individualmente com o estado de validação "provisório".
- **Motivo:** Equilibra a regra de não somar com mês ausente com a utilidade de mostrar o que já existe.
- **Exemplo:** Em 2025, janeiro a junho e agosto a dezembro podem ser exibidos como provisórios. O total anual da distribuição de 2025 é a exceção decidida em 19/11/2026: sai marcado como incompleto, sem julho (RN-CFE-08).
- **Exceções:** O critério vale para "mês sem nenhuma linha no arquivo nacional". Ausência de um município específico num mês que existe no arquivo é tratada em RN-CFE-07.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** na `obcefem_api`, um mês do último ano é considerado completo quando tem ao menos 50% da mediana de registros por mês dos anos anteriores (a trava de publicação do histórico usa 35% da mediana do próprio ano), e o mantenedor decidiu manter esse critério de volume no lugar do critério de "mês sem nenhuma linha".
- **Fonte:** DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 5); VAL-15/10 §Marco 2 (que prevê bloquear a publicação do lote com mês ausente; esta decisão restringe o bloqueio ao total anual).
- **Relacionadas:** RN-CFE-05, RN-MOD-07, RN-TMP-12, RN-VPU-05

### RN-CFE-07: Ausência de um município num mês existente no arquivo
- **Status:** DECIDIDA
- **Regra:** Quando um município não tiver linha num mês em que o arquivo nacional tem linhas, o valor deve ficar como "ausente", nunca zero, com a causa marcada como "não confirmada"; a causa só deve passar a "lacuna da fonte" ou "não recebeu" quando uma publicação independente, como o PDF mensal da ANM, a confirmar.
- **Motivo:** O arquivo não diz por que falta a linha, e presumir uma das causas poderia esconder uma lacuna da extração como se fosse um fato. O relatório de qualidade de cada lote lista os casos (RN-VPU-06).
- **Exemplo:** A falta de julho de 2025 é da fonte (há repasse publicado pela ANM) e vale RN-CFE-06. A falta de São Domingos do Araguaia em todo o arquivo segue com causa não confirmada (RN-CFE-09).
- **Exceções:** Quando o mês inteiro está ausente do arquivo nacional, vale RN-CFE-06, e não esta regra.
- **Fonte:** DECISÃO-MANTENEDOR de 27/10/2026; VAL-15/10 §Marco 2 (cada lote registra qual das duas situações ocorreu).
- **Relacionadas:** RN-CFE-06, RN-CFE-09, RN-MOD-10, RN-VPU-06

### RN-CFE-08: Julho de 2025 ausente na distribuição
- **Status:** DECIDIDA
- **Regra:** Os meses de 2025 presentes no arquivo de distribuição da ANM são publicados; julho de 2025 fica "ausente" (RN-CFE-06). O total anual de 2025 da CFEM recebida é publicado marcado como incompleto (11 de 12 meses, sem julho) e não entra em comparações entre anos nem nos controles de escala (RN-CFE-12) e de diferença com o município (RN-CFE-24). Se a ANM publicar julho de 2025, o total é recalculado e a marca sai.
- **Motivo:** Em quatro checagens (31/10, 09/11, 12/11 e 19/11/2026) o arquivo não trouxe nenhuma linha de julho de 2025, e o PDF mensal da remessa não foi achado; bloquear o ano inteiro escondia onze meses válidos.
- **Exemplo:** A rota histórica de tabela municipal da ANM falhou com erro de banco de dados do próprio servidor; o PDF mensal da remessa 696 serviu de controle de maio de 2025 (transcrito do relatório VAL-15/10, não conferido no JSON). A ANM publicou repasse de R$ 478.839.591,45 em julho de 2025 a estados e municípios (RN-CFE-05), valor que falta no total marcado.
- **Exceções:** Contraria o bloqueio do total anual de RN-CFE-05 e RN-CFE-06 para este caso (decisão de 19/11/2026); antes, a regra mandava obter julho numa publicação oficial antes de liberar o total.
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-CFE-08.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026; VAL-15/10 §Marco 2, §Issues sugeridas (item 1).
- **Relacionadas:** RN-CFE-05, RN-CFE-06, RN-CFE-12, RN-CFE-24, RN-VPU-07

### RN-CFE-09: São Domingos do Araguaia sem linhas
- **Status:** DECIDIDA
- **Regra:** São Domingos do Araguaia (1507151) deve constar como ausente, nunca como zero, em todos os indicadores derivados dos arquivos da ANM, com a causa marcada como "não confirmada" (RN-CFE-07). Os totais da RI Carajás que somam esses indicadores devem informar a cobertura ("11 de 12 municípios"). Se a ANM responder e a causa for confirmada, a resposta entra como evidência e a marcação da causa é atualizada.
- **Motivo:** A causa não foi confirmada: pode ser lacuna da extração, ausência de repasse ou ausência de atividade.
- **Exemplo:** 11 dos 12 municípios têm linhas em arrecadação (2022–2026) e em distribuição (2007–2026); nas autuações, 9 dos 12 (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM). Em 27/10/2026, o arquivo completo de arrecadação (2002–2026, 2.433.916 linhas) não tinha nenhuma linha de São Domingos do Araguaia, nem pelo código 1507151 nem pelo nome; só aparece São Domingos do Capim (PA, 1507201), outro município, com 1 linha. Isso afasta uma troca de código ou de nome como causa nesse arquivo, mas não confirma a causa real (reproduzido em 27/10/2026: arquivo da ANM).
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-CFE-09.
- **Fonte:** DECISÃO-MANTENEDOR de 09/11/2026 (opção "ausente, causa não confirmada"); VAL-15/10 §Matriz operacional, §Rodada adicional, §Issues sugeridas (item 2).
- **Relacionadas:** RN-MOD-10, RN-CFE-07

### RN-CFE-10: Modalidades de distribuição que compõem a CFEM recebida
- **Status:** DECIDIDA
- **Regra:** A "CFEM recebida" do município é o valor do tipo `Produtor` do arquivo de distribuição da ANM. A modalidade `Afetado` é guardada e exibida em linha separada, sem entrar no total da "CFEM recebida"; a modalidade `-` (só estados) não se aplica a municípios. A estimativa pela repartição legal (RN-CFE-26) é outra medida e não substitui nem se mistura com a CFEM recebida.
- **Motivo:** O tipo `Produtor` é o único conferido contra o Tesouro: bate com a MSC em Canaã dos Carajás e Parauapebas e é o único existente de 2023 a 2026, o que mantém a série coerente. A diferença em Marabá fica registrada como evidência, não como parte da definição.
- **Exemplo:** A reconciliação de maio de 2025 foi feita com `Ano=2025`, `Mês=5` e tipo `Produtor` (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM). Em 27/10/2026, o arquivo de distribuição tinha três modalidades: `Produtor` (2007–2026, só municípios), `Afetado` (2019–2022, só municípios, com subtipos como estrutura de mineração, ferrovias e perda) e `-` (2019–2022, só estados). De 2023 a 2026 existe só `Produtor`, que somou R$ 1.556.820.292,67 nos 12 municípios em 2025; a soma é bruta e provisória (reproduzido em 27/10/2026: arquivo da ANM).
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-CFE-10.
- **Fonte:** DECISÃO-MANTENEDOR de 09/11/2026 (opção "só `Produtor`"); VAL-15/10 §Rodada adicional (escopo da reconciliação).
- **Relacionadas:** RN-VPU-07, RN-TER-09, RN-CFE-11, RN-CFE-26

### RN-CFE-11: Agregação por município, ano, mês e modalidade
- **Status:** DECIDIDA
- **Regra:** Os valores devem ser somados em precisão decimal por código IBGE, ano, mês e modalidade de distribuição, e só depois arredondados ao centavo, para cima a partir da metade.
- **Motivo:** Evita erro de arredondamento acumulado e preserva a modalidade.
- **Exemplo:** O primeiro importador gerou 75 linhas municipais agregadas de 2025, com código IBGE, município, ano, mês, modalidade, valor e contagem de linhas (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Exceções:** A `obcefem_api` soma em ponto flutuante e arredonda com o arredondamento ao par do Python (conferido em `app/distribuicao.py` e `scripts/gerar_historico.py` em 19/11/2026); por isso os totais podem diferir dela em até 1 centavo por linha agregada. Ao portar a lógica da CFEM (ADR-007), vale esta regra. Ver [divergências entre repositórios](divergencias-entre-repositorios.md), D13.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026; SCRIPTS (`build_cfem_distribution_municipal`), de onde a regra foi deduzida.
- **Relacionadas:** RN-CFE-04, RN-CFE-10, RN-CFE-12, RN-VPU-07

### RN-CFE-12: Controle de escala com o total nacional
- **Status:** DECIDIDA
- **Regra:** Em cada ano fechado para o qual a ANM tenha publicado o total, o total nacional calculado de uma medida deve ser comparado com esse total publicado, registrando o número publicado, o documento de onde veio e a data da consulta. Uma diferença acima de 1% do total publicado bloqueia o lote. O controle não substitui a conferência municipal (RN-VPU-07, com a tolerância abaixo).
- **Motivo:** Detecta erro grosseiro de leitura do arquivo.
- **Exemplo:** A soma nacional da arrecadação de 2025 foi R$ 7.910.581.327,56, que arredonda para os R$ 7,91 bilhões do Relatório de Gestão 2025 da ANM (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Tolerância da conferência municipal (DECISÃO-MANTENEDOR de 26/10/2026, transferida de RN-VPU-12 em 28/11/2026):** a diferença aceita entre o total do arquivo da ANM, arredondado ao centavo, e a publicação independente (tabela oficial da ANM por município e mês, notícia mensal da distribuição) é zero; qualquer diferença bloqueia a homologação daquele recorte. Uma tolerância percentual esconderia erros reais em valores altos.
- **Exceções:** A versão do arquivo que for bloqueada continua baixada e arquivada (RN-TMP-18), marcada como reprovada; não é publicada nem usada. A `obcefem_api` não faz esta comparação: a trava dela compara o arquivo novo com a versão já publicada (ver RN-VPU-02).
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (bloqueio acima de 1%); VAL-15/10 §Rodada adicional (apresentado como controle, não como regra).
- **Relacionadas:** RN-VPU-02, RN-VPU-07, RN-VPU-08, RN-VPU-12, RN-TMP-18

### RN-CFE-13: Autuação guardada como evento
- **Status:** DECIDIDA
- **Regra:** Cada autuação deve ser guardada como um evento (data de publicação, valor, processo, município e titular), e a série do gráfico deve ser derivada dos eventos.
- **Motivo:** O evento preserva o detalhe; a série é só uma visão.
- **Exemplo:** O arquivo completo tem 21.029 linhas; 176 estão no recorte dos 12 municípios (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3 (Autuações).
- **Relacionadas:** RN-CFE-14, RN-CFE-16, RN-TER-06

### RN-CFE-14: A série de autuações usa a data de lavratura
- **Status:** DECIDIDA
- **Regra:** A série de autuações deve usar a data de lavratura, que é a data de publicação trazida pelo arquivo, e não o fato gerador.
- **Motivo:** O arquivo não traz o fato gerador, e a data de lavratura é também a mais honesta para o observatório.
- **Exemplo:** O ano de lavratura é o ano em que a ANM emitiu a autuação; o fato gerador é o ano em que o débito se originou.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** na `obcefem_api` o ano da autuação é o do processo de cobrança, extraído do número do processo (descartados os códigos 8888 e 9999), e o mantenedor decidiu manter esse critério em vez da data de lavratura. Ver RN-CFE-16.
- **Fonte:** DECISÕES §Bloco 3 (Data da autuação), §Glossário (lavratura, fato gerador); BLOCOS §Bloco 3.
- **Relacionadas:** RN-CFE-13, RN-CFE-16

### RN-CFE-15: Autuações podem diminuir na série
- **Status:** DECIDIDA
- **Regra:** A validação "a série não encolheu" não deve ser aplicada às autuações.
- **Motivo:** As autuações diminuem legitimamente em recurso; é uma nota técnica, não uma decisão de negócio.
- **Exemplo:** Uma autuação cancelada em recurso reduz o total da série sem ser erro.
- **Fonte:** DECISÕES §Arquitetura e padrões de dados, §Bloco 3; BLOCOS §Bloco 3.
- **Relacionadas:** RN-VPU-02

### RN-CFE-16: Autuação sem ano de publicação
- **Status:** DECIDIDA
- **Regra:** As autuações sem ano de publicação aparecem numa faixa "sem ano", separada e visível, ao lado da série anual. A série anual contém só as autuações com ano, e o total de autuações inclui as duas partes. Nenhum ano é inferido por outro campo.
- **Motivo:** Decisão do mantenedor. As sem ano pesam muito: em 31/10/2026 são 87 de 171 linhas do recorte dos 12 municípios (51%) e 87,3% do valor (R$ 13,26 bi de R$ 15,20 bi); tirá-las da série subestimaria o total sem aviso, e o ano do número do processo é o ano de abertura, não o da publicação (contrária a RN-CFE-14).
- **Exemplo:** Em Canaã dos Carajás e Curionópolis, mais de 99% do valor das autuações do recorte está sem ano. 81 das 87 linhas sem ano têm número de processo de 2006 a 2011 e seis têm número de 2026 (R$ 11,7 bi, 88% do valor sem ano) (calculado em 31/10/2026 sobre o arquivo da ANM; só agregados; a interpretação do número do processo é hipótese não confirmada pela ANM).
- **Exceções:** RN-CFE-02 e RN-CFE-17 continuam valendo: autuação nunca se soma à arrecadada nem à recebida, e não é valor devido nem arrecadado. A contagem do recorte mudou de 176 (88 sem ano), em 25 e 27/10/2026, para 171 (87 sem ano), em 31/10/2026; a causa não foi investigada (hipótese: o arquivo da ANM foi atualizado). Só 7 dos 12 municípios têm autuação; o arquivo não traz código IBGE, só o nome do município.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** a `obcefem_api` remove as autuações sem ano e não mostra a faixa "sem ano"; o mantenedor decidiu manter esse comportamento. Isso contraria a regra acima, que proíbe inferir o ano por outro campo, e o total de autuações da API deixa de incluir as sem ano.
- **Fonte:** DECISÃO-MANTENEDOR de 31/10/2026; VAL-15/10 §Matriz operacional, §Rodada adicional; DECISÃO-MANTENEDOR de 24/10/2026 (resposta à pergunta 6: deixar em aberto, agora superada).
- **Relacionadas:** RN-CFE-13, RN-CFE-14, RN-CFE-17, RN-MOD-10

### RN-CFE-17: Autuação é cobrança, não receita
- **Status:** DECIDIDA
- **Regra:** A autuação não deve ser tratada como dinheiro em caixa, e como o arquivo não traz a situação do processo (pago, em recurso, cancelado), nenhum valor de autuação deve ser apresentado como valor devido ou arrecadado.
- **Motivo:** É uma acusação com valor, sujeita a recurso.
- **Exemplo:** O arquivo de autuação não tem coluna de situação do processo.
- **Fonte:** DECISÕES §Bloco 3, §Glossário (autuação); BLOCOS §Bloco 3.
- **Relacionadas:** RN-CFE-02, RN-CFE-18

### RN-CFE-18: Nome da empresa autuada: guardar e exibir
- **Status:** DECIDIDA
- **Regra:** O nome da empresa autuada (campo `NomeTitular`) deve ser guardado na tabela de eventos e pode ser exibido no site, junto do CPF/CNPJ, como a ANM os publica.
- **Motivo:** A ANM publica o nome e o CPF/CNPJ do titular como dado aberto, e o mantenedor decidiu em 07/11/2026 que privacidade e licença não são necessárias. A autuação é cobrança, não condenação (RN-CFE-17), e o valor muda ao longo do tempo (RN-CFE-15); a exibição deve informar isso.
- **Exemplo:** Cada evento de autuação guarda processo, titular, município, substância e valor.
- **Exceções:** Contraria DECISÕES §Bloco 3 e BLOCOS §Bloco 3 ("guardar agora, exibir depois, com revisão jurídica antes") e a decisão de 24/10/2026, que seguem nas fontes sem alteração. Não há parecer jurídico até 07/11/2026; o CPF de pessoa física segue como risco aceito pelo mantenedor.
- **Fonte:** DECISÃO-MANTENEDOR de 07/11/2026. Histórico: DECISÕES §Bloco 3, §Publicação e extras; BLOCOS §Bloco 3.
- **Relacionadas:** RN-CFE-13, RN-CFE-15, RN-CFE-17

### RN-CFE-19: O VPM só existe por UF
- **Status:** DECIDIDA
- **Regra:** O valor da produção mineral (VPM) não deve ser publicado como indicador de município nem prometido como municipal, e pode ser exibido apenas como contexto do estado do Pará.
- **Motivo:** Os arquivos do AMB (`Producao_Bruta.csv` e `Producao_Beneficiada.csv`) não têm coluna de município.
- **Exemplo:** O cabeçalho real tem ano base, UF, classe de substância, quantidades e valores, e nenhuma coluna municipal.
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3; LAB-19/10 §4 (ANM AMB e VPM).
- **Relacionadas:** RN-CFE-20, RN-FON-18

### RN-CFE-20: A CFEM como proxy da produção municipal
- **Status:** DECIDIDA
- **Regra:** A CFEM do município deve ser exibida e nomeada sempre como CFEM (arrecadada, recebida ou cobrada), e não deve ser apresentada como produção mineral nem como proxy dela. O VPM só pode aparecer como contexto do estado do Pará (RN-CFE-19). Se surgir fonte oficial de produção por município, a regra pode ser revista.
- **Motivo:** A CFEM é um repasse financeiro (base de cálculo × alíquota por substância), não uma medida de produção; dois municípios com a mesma produção podem ter CFEM diferente.
- **Exemplo:** A CFEM é base de cálculo derivada do VPM, mas é um repasse financeiro, não uma medida de produção.
- **Exceções:** Contraria DECISÕES §Bloco 3 e BLOCOS §Bloco 3, que diziam que a CFEM "serve de proxy da produção municipal"; essas fontes não foram reescritas. Segue LAB-19/10 §4 e VAL-15/10 §Matriz operacional.
- **Fonte:** DECISÃO-MANTENEDOR de 10/11/2026 (opção "só CFEM, sem rótulo de produção"). Versão A: DECISÕES §Bloco 3 e BLOCOS §Bloco 3 (04/10/2026, última edição 20/10/2026). Versão B: LAB-19/10 §4 (19/10/2026); VAL-15/10 §Matriz operacional (15/10/2026).
- **Relacionadas:** RN-CFE-19, RN-CFE-21

### RN-CFE-21: A CFEM vem pronta e não é recalculada
- **Status:** DECIDIDA
- **Regra:** O valor da CFEM arrecadada deve ser o do arquivo da ANM e não deve ser recalculado pela fórmula base de cálculo × alíquota.
- **Motivo:** A fórmula explica o indicador, mas o arquivo já traz o valor pronto.
- **Exemplo:** CFEM = base de cálculo (faturamento da venda menos tributos sobre a comercialização) × alíquota por substância, conforme a Lei 13.540/2017; para o minério de ferro a faixa é de cerca de 3,5%, a conferir na lei.
- **Fonte:** DECISÕES §Bloco 3 (Como a CFEM é calculada); BLOCOS §Bloco 3 (Cálculo).
- **Relacionadas:** RN-CFE-19

### RN-CFE-22: Arquivo e cobertura histórica da arrecadação
- **Status:** DECIDIDA
- **Regra:** A arrecadação da CFEM deve ser coletada do arquivo completo de arrecadação da ANM (`CFEM_Arrecadacao.csv`), com a série começando em 2003.
- **Motivo:** O arquivo completo é o citado em DECISÕES e já cobre todos os anos; o de 2022–2026, usado pelo validador, descartaria 20 anos de série. O ano 2002 tem só 10 linhas no país, o que sugere cobertura incompleta (dedução: a ANM não diz isso).
- **Exemplo:** Em 27/10/2026, o arquivo completo tinha 2.433.916 linhas, de 2002 a 2026; 2003 tem 30.559 linhas. A ANM publica também arquivos por faixa de anos (2002–2006, 2007–2011, 2012–2016, 2017–2021, 2022–2026), e as contagens por ano de 2022 a 2026 são iguais no arquivo completo e no de 2022–2026 (reproduzido em 27/10/2026: arquivos da ANM).
- **Exceções:** O validador atual usa o arquivo de 2022–2026 e precisa passar a usar o completo. A cobertura municipal dos anos anteriores a 2022 não foi verificada.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** a `obcefem_api` usa os arquivos de arrecadação por faixa de ano (2002–2006 a 2022–2026), com série desde 2002, e relê os períodos encerrados a cada 7 dias; o mantenedor decidiu manter esse arranjo.
- **Fonte:** DECISÃO-MANTENEDOR de 27/10/2026; DECISÕES §Rotas de coleta por fonte; SCRIPTS (`validate_anm_cfem`); VAL-15/10 §Rodada adicional; consulta ao servidor da ANM em 27/10/2026.
- **Relacionadas:** RN-CFE-01, RN-FNT-18

### RN-CFE-23: Cobertura parcial de Bom Jesus do Tocantins na arrecadação de 2025
- **Status:** OBSOLETA
- **Obsoleta desde 19/11/2026:** decisão do mantenedor. O caso está contido na RN-CFE-07 (mês sem linha de um município fica ausente, com causa não confirmada), e a premissa de "cobertura parcial de 2025" não se confirmou: Bom Jesus do Tocantins arrecada de forma esporádica em todos os anos, com o repasse no mês seguinte (ver Notas de evidência, RN-CFE-07). O texto original fica abaixo, sem alteração, para o histórico.
- **Regra:** Os meses sem linha de Bom Jesus do Tocantins (1501576) na arrecadação de 2025 devem ser registrados como `ausente`, nunca como zero; a causa e a completude municipal do ano dependem de publicação independente da ANM.
- **Motivo:** Ausência de linha não comprova arrecadação zero nem erro da fonte.
- **Exemplo:** O briefing de 30/10/2026 relata ausência em 2025; a leitura do CSV completo da ANM em 30/10/2026 encontrou janeiro, mas não fevereiro a dezembro. A causa da divergência ainda não foi confirmada.
- **Fonte:** Briefing operacional de 30/10/2026, §9; leitura local do `CFEM_Arrecadacao.csv` em 30/10/2026, relatório `output/observatorio/tratado/cfem/relatorio.json`.
- **Relacionadas:** RN-CFE-07, RN-CFE-22, RN-VPU-06

### RN-CFE-24: CFEM repassada, recebida e gasta, lado a lado e com a fonte de cada número
- **Status:** DECIDIDA
- **Regra:** Para cada município e ano, o observatório deve mostrar lado a lado três números, cada um com a sua fonte: (1) a CFEM repassada ao município como produtor, pelo arquivo de distribuição da ANM, rotulada "parcela de município produtor; não inclui a de município afetado nem o repasse estadual"; (2) a receita de CFEM que o município declara ter recebido, pela DCA do SICONFI, Anexo I-C, receitas brutas realizadas, somando todas as contas "Cota-parte da CFEM", de transferência da União e de transferência dos Estados, e registrando de qual código veio cada parte; (3) a despesa paga com fonte de recursos da CFEM (`1708` e `2708`, a fonte 708 da Portaria STN 710/2021) que o município declara, por função, pela MSC orçamentária do SICONFI. Os números (2) e (3) são rotulados como declarados pelo município, nunca como comprovados. O aviso de diferença entre a receita declarada (2) e a CFEM da ANM (1) acima de 1% fica suspenso até a parcela de município afetado entrar no lado da ANM. A despesa (3) não tem aviso próprio: gastar num ano diferente do recebimento é normal, e a diferença fica visível no próprio gráfico. Nenhum valor de "CFEM gasta em X" é estimado por proporção a partir de agregados.
- **Motivo:** A ANM registra o repasse e o SICONFI registra o que o município declara ter recebido e gasto por fonte de recursos; mostrar as três versões, com o rótulo do que cada uma cobre, diz quanto veio da CFEM e onde o município diz tê-la gasto, sem afirmar o que os dados não comprovam.
- **Exemplo:** Em 2024 (milhões de reais; ANM produtor, DCA e MSC): Parauapebas 761,9 repassados, 763,0 declarados como recebidos e 759,3 pagos com fonte CFEM; Canaã dos Carajás 744,9, 745,1 e 675,3; Marabá 137,6, 173,4 (código de transferência dos Estados) e 108,2; Bom Jesus do Tocantins 0,01, 13,1 e 26,0. Marabá e Bom Jesus estão na lista de municípios afetados pela Estrada de Ferro Carajás, parcela que o arquivo da ANM não traz. Reproduzido em 19/11/2026 e 20/11/2026 (ver Notas de evidência).
- **Exceções:** (1) A série de (3) começa em 2022: antes disso, os municípios do Pará não tinham ou não usavam um código de fonte próprio da CFEM (ver Notas de evidência; conflito B3, 20/11/2026). A de (2) começa em 2013 com a DCA, com os códigos de cada período: 1.7.2.1.22.20.00 (2013 a 2017); 1.7.1.8.02.2.0 ou 1.7.2.8.02.2.0 (2018 a 2021); 1.7.1.2.51.0.0 ou 1.7.2.2.51.0.0 (2022 em diante). (2) O mapeamento das contas de controle da MSC para os estágios (empenhada = 6.2.2.1.3.01 a .07; liquidada = .03, .04 e .07; paga = .04) foi conferido contra o total da DCA em 19/11/2026; se deixar de fechar, o lote bloqueia. (3) Marabá e São Geraldo do Araguaia declaram a CFEM no código de transferência dos Estados (1.7.2…), não no da União; isso não é ausência (corrige o registro de 19/11/2026, que dava Marabá como ausente). (4) Enquanto o arquivo de distribuição da ANM estiver incompleto num ano (2022 com 1 mês, 2023 com 7 meses e 2025 sem julho na versão de 19/11/2026; RN-CFE-08), a comparação com a ANM daquele ano não é exibida como diferença. (5) Em aberto: onde a ANM publica, por município, a parcela de município afetado, para reativar o aviso (ver [pendencias.md](pendencias.md), seção 2).
- **Revisão de 28/11/2026 (DECISÃO-MANTENEDOR):** a regra passa a seguir o notebook de laboratório `scripts/financas/cfem_siconfi_municipios.ipynb`, mantendo o núcleo (os três números lado a lado, cada um com a sua fonte; (2) e (3) rotulados como declarados pelo município; nenhum valor estimado por proporção). Mudam, e prevalecem sobre o texto acima: (1) a fonte de recursos da CFEM, em cada município e ano, é a que recebe pelo menos 95% da sua receita do ano de naturezas de CFEM (as contas "Cota-parte da CFEM" da DCA, Anexo I-C, com os códigos de cada período), e não só `1708`/`2708`; uma fonte que foi da CFEM em outro ano e não recebe receita de outra natureza continua contando, para o gasto de saldo; (2) a série da despesa começa em 2019, primeiro ano da MSC na API, e inclui a fonte `9400000` usada por Parauapebas e Canaã dos Carajás de 2019 a 2021 (substitui a exceção (1)); (3) a despesa com fonte CFEM é publicada nos três estágios (empenhada, liquidada e paga, pelo mapeamento da exceção (2)), por função e por subfunção, sem a intraorçamentária; (4) a receita de CFEM declarada (2) vem da MSC (receita realizada, contas 6.2.1.2, das naturezas de CFEM) e é conferida com a DCA, Anexo I-C; (5) um município e ano só é publicado se a receita de CFEM da MSC e o total de cada estágio da MSC baterem com a DCA (Anexos I-C e I-E) dentro da tolerância de até R$ 1 ou 0,5% do valor da DCA, o maior dos dois (RN-VPU-12, obsoleta desde a mesma data); o que não bate sai da publicação com o motivo no relatório, sem reprovar o lote (substitui o bloqueio do lote da exceção (2)). Cada município e ano registra como a CFEM foi identificada (fonte própria, parcial, só em fonte misturada, receita sem despesa, sem CFEM), e só a fonte própria entra como "despesa com fonte CFEM".
- **Comparação com outros municípios (DECISÃO-MANTENEDOR de 28/11/2026):** a receita e a despesa com e sem fonte CFEM dos municípios são comparadas com a média de dois grupos: (a) os mineradores do Pará, municípios do Pará que declararam receita de CFEM no ano (pelo menos R$ 1), com a CFEM em fonte própria (situações `identificado` e `receita_sem_despesa`) e com a conferência com a DCA aprovada; (b) os demais municípios da RI Carajás com as mesmas condições, rotulados "demais municípios da RI", que não são um indicador da RI (RN-TER-01 e RN-TER-02 continuam valendo para a RI). Parauapebas e Canaã dos Carajás ficam fora das duas médias. A média é simples entre os municípios do grupo, e quem não gastou numa categoria entra com zero. O valor por habitante é calculado em cada município (valor ÷ população do cadastro do SICONFI que vem na DCA do mesmo ano, exceção à RN-IND-12) e depois tirada a média entre os municípios. As médias saem desde 2019, em todos os anos; o número e a lista de municípios de cada média ficam no relatório de qualidade. Desde 30/11/2026 (DECISÃO-MANTENEDOR), a média de um grupo com menos de 5 municípios no ano continua publicada, mas com um aviso de pouca representatividade e com o número de municípios exibido junto do valor; vale para os três grupos. Na coleta de 29/11/2026, isso marca 2019 a 2021 nos dois grupos do Pará (1 a 3 municípios). A divisão entre produtores e não produtores do notebook fica de fora: desde 2023 o arquivo de distribuição da ANM só traz a modalidade `Produtor` (RN-CFE-10), e a divisão volta a ser discutida quando a parcela de município afetado estiver disponível (item em aberto acima). O Brasil, adiado nesta data, entrou em 30/11/2026 (item seguinte).
- **Comparação com o Brasil (DECISÃO-MANTENEDOR de 30/11/2026):** a comparação ganha um terceiro grupo, (c) os mineradores do Brasil: todos os municípios do país, inclusive os do Pará, com os mesmos critérios do grupo (a) (receita de CFEM declarada de pelo menos R$ 1 no ano, CFEM em fonte própria e conferência com a DCA aprovada), com Parauapebas e Canaã dos Carajás fora, a mesma média simples, o mesmo valor por habitante e a mesma série desde 2019. Como a coleta do país inteiro não cabe numa execução (ver Notas de evidência), ela é feita em partes, ao longo de várias execuções, guardando o que já foi baixado; a média do Brasil de um ano só é publicada quando todas as partes estiverem completas, e depois disso só se baixam as entregas novas dos municípios.
- **Limites e natureza (DECISÃO-MANTENEDOR de 28/11/2026, complemento da revisão):** os limites do notebook passam a fazer parte da regra: uma fonte de saldo (item 1) pode receber até R$ 1.000 ou 5% da sua receita de CFEM, o maior dos dois, de receita de outra natureza no ano; a situação "receita sem despesa" é a despesa liquidada com fonte CFEM abaixo de 5% da receita de CFEM do ano. A natureza da CFEM é reconhecida pelos códigos de cada período listados nas exceções acima, e não pela descrição da conta; uma conta da DCA, Anexo I-C, em que o código e a descrição discordam é apontada no relatório de qualidade, sem mudar o cálculo (um código novo exige atualizar esta regra). Nos 12 municípios, de 2019 a 2025, os dois critérios acham as mesmas 67 contas (reproduzido em 28/11/2026). Município e ano em que a MSC diverge da DCA continuam fora da publicação; a causa conhecida está nas notas de evidência.
- **Revisão de 05/12/2026 (DECISÃO-MANTENEDOR): seguir o notebook.** O mantenedor decidiu que a regra segue o notebook `scripts/financas/cfem_siconfi_municipios.ipynb` também nos cinco pontos em que a revisão de 28/11/2026 e a comparação de 28 e 30/11/2026 tinham escolhido outro caminho; o que segue prevalece sobre o texto acima e sobre os itens anteriores. (1) Nas médias dos grupos entram só os municípios na situação `identificado`; a situação `receita_sem_despesa` fica fora das médias (continua publicada no próprio município). (2) O grupo dos demais municípios da RI reúne os municípios da RI, sem Parauapebas e Canaã dos Carajás, nas situações `identificado` ou `sem_cfem`; quem não recebeu CFEM entra com zero. Os grupos dos mineradores do Pará e do Brasil continuam exigindo receita de CFEM declarada de pelo menos R$ 1 no ano. (3) A conferência entre a MSC e a DCA (Anexos I-C e I-E, com a tolerância de até R$ 1 ou 0,5%) passa a ser informativa: todo município e ano com MSC é publicado, no próprio município e nas médias, e o que diverge da DCA ou não tem DCA sai marcado como "não conferido com a DCA", com o motivo no relatório de qualidade. É exceção, só para a CFEM declarada pelo município, a RN-VPU-01, RN-VPU-07 e RN-VPU-10. (4) A natureza da CFEM é reconhecida pelo nome da conta, e não pelo código: conta de transferência recebida (natureza 1.7) descrita como cota-parte ou compensação financeira pela exploração de recursos minerais, excluídas as descritas como compensação de perdas de ICMS, recursos hídricos, petróleo, gás natural, FEP, ressarcimento, usurpação e lavra ilegal. A lista de contas de cada ano sai da DCA, Anexo I-C, dos municípios coletados naquele ano; num ano sem DCA vale a união dos outros anos e, sem nenhuma DCA, os códigos de referência das exceções acima. Substitui o reconhecimento pelo código do item "Limites e natureza"; a divergência entre código e descrição continua apontada no relatório. (5) A população do valor por habitante é a da DCA do mesmo município e ano; se faltar, a da DCA do ano mais próximo; se faltar de novo, a do cadastro de entes do SICONFI (exceção da RN-IND-12). Os demais pontos (pureza de 95%, fonte de saldo, três estágios, série desde 2019, Parauapebas e Canaã fora das médias, média simples com zero, grupo do Brasil e aviso nas médias com menos de 5 municípios) não mudam.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026, de 20/11/2026 e de 28/11/2026 (revisão conforme o notebook; limites, natureza e divergências; comparação com o Pará e os demais da RI) de 30/11/2026 (comparação com o Brasil; aviso nas médias com menos de 5 municípios) e de 05/12/2026 (seguir o notebook nos cinco pontos da revisão de 05/12/2026) (revisão: códigos da União e dos Estados, rótulo da parcela de produtor, aviso suspenso); Lei 7.990/1989, art. 9º (repasse de 25% da parcela estadual aos municípios); Portaria STN 710/2021 (fonte 708); orientação da CNM sobre a natureza 1.7.1.2.51.0.0 (reproduzida pela AMM, consultada em 19/11/2026); briefing operacional de 30/10/2026, §9.
- **Evidência datada:** no fim deste arquivo, em [Notas de evidência](#notas-de-evidência), sob RN-CFE-24.
- **Relacionadas:** RN-FNT-04, RN-CFE-08, RN-CFE-12, RN-CFE-25, RN-CFE-26, RN-FON-05, RN-FON-06

### RN-CFE-25: Percentuais legais da repartição da CFEM
- **Status:** DECIDIDA
- **Regra:** A repartição legal da CFEM arrecadada deve seguir os percentuais abaixo, aplicados conforme o ano de referência da arrecadação.
  - Até 2017 (Lei 8.001/1990, art. 2º, § 2º, redação da Lei 9.993/2000): 65% para os municípios, 23% para os Estados e o Distrito Federal, 2% para o FNDCT e 10% para o Ministério de Minas e Energia, repassados ao DNPM, que destinava 2% dessa cota ao Ibama. Em pontos percentuais do total: DNPM 9,8, FNDCT 2 e Ibama 0,2, ou seja, 12% para a União. Não havia cota para municípios afetados.
  - Desde 2018 (Lei 13.540/2017, que deu nova redação ao mesmo parágrafo): 60% para o município onde ocorre a produção, 15% para o Estado e o Distrito Federal onde ocorre a produção, 15% para os municípios afetados e 10% para a União (ANM 7%, FNDCT 1%, Cetem 1,8% e Ibama 0,2%).
- **Motivo:** O mantenedor mandou seguir os percentuais usados na `obcefem_api`, e o texto das duas leis confere com eles.
- **Exemplo:** Para R$ 100,00 arrecadados em 2019, o município produtor corresponde a R$ 60,00 e a União a R$ 10,00 (conta ilustrativa, não é dado da ANM).
- **Exceções:** (1) A Lei 13.540/2017, publicada em 19/12/2017, diz no art. 4º, III, que os demais dispositivos entram em vigor em 01/08/2017. Por decisão do mantenedor de 12/11/2026, a estimativa segue a `obcefem_api`: 65/23/12 em todo o ano de 2017 e 60/15/15/10 a partir de 2018; os meses de agosto a dezembro de 2017 ficam na repartição antiga, contra a letra do art. 4º, III. (2) Por decisão do mantenedor de 12/11/2026, a estimativa atribui os 15% a "afetados" em todos os anos desde 2018, como a `obcefem_api`, com esta ressalva junto do valor: na inexistência das hipóteses do inciso VII, a lei dá outro destino à parcela. Pela redação da Lei 13.540/2017 do § 3º do art. 2º, ela ia ao Estado onde ocorre a produção, também enquanto o decreto não fosse editado; pela redação da Lei 14.514/2022, um decreto distribui a parcela aos municípios limítrofes aos produtores ou ao Estado onde ocorre a produção (texto lido no Planalto em 12/11/2026). A observação da `obcefem_api` diz que os repasses a afetados só começaram depois do Decreto 9.407/2018; no arquivo de distribuição da ANM a modalidade `Afetado` só aparece a partir de julho de 2019 (conferido em 12/11/2026, Release `anm-2026-11-12-1638`). (3) O art. 2º, § 6º, prevê que, preferencialmente, ao menos 20% das cotas de Estados e municípios produtores sejam usados em diversificação econômica, desenvolvimento mineral sustentável e ciência e tecnologia; não é percentual de repartição.
- **Fonte:** DECISÃO-MANTENEDOR de 08/11/2026 (seguir a `obcefem_api`) e de 12/11/2026 (início em 2018 e cota dos afetados); Lei 8.001/1990, art. 2º, § 2º, com as redações das Leis 9.993/2000 e 13.540/2017 (texto lido em 08/11/2026 nos arquivos `L8001.html` e `L13540.html` do Planalto, fornecidos pelo mantenedor).
- **Relacionadas:** RN-CFE-02, RN-CFE-03, RN-CFE-26

### RN-CFE-26: Estimativa pela lei é análise derivada, separada da CFEM recebida
- **Status:** DECIDIDA
- **Regra:** O valor calculado pela repartição legal (arrecadação × percentual de RN-CFE-25) pode ser exibido como "estimativa" e deve ser tratado como análise derivada; não substitui a CFEM recebida do arquivo de distribuição da ANM, que continua sendo a medida de RN-CFE-03, e as duas não devem aparecer no mesmo eixo sem aviso.
- **Motivo:** A estimativa responde "quanto caberia pela lei" e a distribuição responde "quanto o ente recebeu"; a `obcefem_api` já prevê mostrar o repasse efetivo ao lado da estimativa quando a ANM normalizar o arquivo.
- **Exemplo:** A `obcefem_api` afirma que o arquivo de distribuição de 01/11/2026 tinha a cota municipal de 2023 a 2025 em cerca de 15% do arrecadado (não reproduzido aqui). A nota de 31/10/2026 em RN-CFE-10 mostra o tipo `Produtor` batendo com a MSC em Canaã dos Carajás e Parauapebas; as duas leituras precisam ser conciliadas antes de usar a estimativa como substituta da recebida.
- **Fonte:** DECISÃO-MANTENEDOR de 08/11/2026; `obcefem_api`, README §Distribuição; RN-IND-05.
- **Relacionadas:** RN-CFE-02, RN-CFE-03, RN-CFE-10, RN-CFE-25, RN-IND-05

### RN-CFE-27: Comparação com a média por município do Pará e do Brasil
- **Status:** DECIDIDA
- **Regra:** A CFEM dos municípios pode ser comparada com a média por município do Pará e do Brasil, calculada com os mesmos filtros de período, substância e titular. O denominador padrão é o número de municípios com registro no período; a alternativa é o total de municípios (144 no Pará, 5.570 no Brasil, segundo o IBGE). Há opção de excluir os dois municípios em foco da média.
- **Motivo:** O mantenedor mandou manter o que a `obcefem_api` faz.
- **Exemplo:** Reproduzido do README da `obcefem_api` (não conferido nos dados): o parâmetro `denominador` aceita `com_registro` (padrão) ou `todos`.
- **Exceções:** O denominador "com registro" ignora os municípios sem CFEM e dá uma média maior que a de "todos"; o gráfico deve declarar qual está em uso. Os totais de 144 e 5.570 estão fixos no código da API. RN-TER-09 (comparação com N municípios mineradores, padrão N = 10 decidido em 10/11/2026) é outra comparação.
- **Fonte:** DECISÃO-MANTENEDOR de 08/11/2026; `obcefem_api`, README §Filtros e `app/dominio.py`.
- **Relacionadas:** RN-TER-09, RN-MOD-18

### RN-CFE-28: Substâncias agrupadas pelo nome sem o prefixo "MINÉRIO DE"
- **Status:** DECIDIDA
- **Regra:** Por padrão, as substâncias da CFEM são agrupadas retirando o prefixo "MINÉRIO DE" do nome, de modo que "MINÉRIO DE FERRO" e "FERRO" somam juntas; o agrupamento pode ser desligado.
- **Motivo:** O mantenedor mandou manter o que a `obcefem_api` faz; quem declara só "FERRO" e quem declara "MINÉRIO DE FERRO" é a mesma substância.
- **Exemplo:** Reproduzido do código da `obcefem_api` (não conferido nos dados): "MINÉRIO DE FERRO" vira "FERRO".
- **Exceções:** Só o prefixo "MINÉRIO DE" é tratado; outros nomes equivalentes não são agrupados.
- **Fonte:** DECISÃO-MANTENEDOR de 08/11/2026; `obcefem_api`, README §Filtros e `app/leitura.py`.
- **Relacionadas:** RN-CFE-21

## Notas de evidência

Evidência datada que sustenta ou qualifica as regras acima. Cada nota é o texto original, movido sem alteração das regras; nenhuma delas muda o status da regra. Ordem: a das regras.

#### RN-CFE-07: Ausência de um município num mês existente no arquivo

- **Evidência de 19/11/2026 (arquivos de arrecadação e de distribuição arquivados na Release `anm-2026-11-19-1236`; reproduzido em 19/11/2026 com `uv run python -m scripts.cfem.meses_por_municipio tmp/anm-2026-11-19`; só contagem de meses):** meses com linha de arrecadação e de distribuição de 2022 a 2026. Bom Jesus do Tocantins (1501576) tem arrecadação só em fev/2023; fev, abr e jun/2024; e jan/2025, e nenhuma em 2022 e 2026; a distribuição aparece no mês seguinte a cada arrecadação (jan/2022; mar, mai e jul/2024; fev/2025). A falta de linha é, portanto, um padrão de arrecadação esporádica, não um buraco de 2025 (motivo da obsolescência de RN-CFE-23). O mesmo padrão aparece em outros municípios pequenos em 2025: Palestina do Pará (3 meses de arrecadação), São Geraldo do Araguaia (4), São João do Araguaia (2), Brejo Grande do Araguaia (1); São Domingos do Araguaia não tem linha em nenhum ano desde 2022 (RN-CFE-09). Canaã dos Carajás, Curionópolis, Eldorado do Carajás, Marabá e Parauapebas têm os 12 meses de arrecadação de 2022 a 2025. A causa dos meses sem linha continua "não confirmada" até publicação independente, como manda esta regra.

#### RN-CFE-08: Julho de 2025 ausente na distribuição

- **Evidência de 31/10/2026 (arquivo de distribuição da ANM baixado em 31/10/2026; só agregados):** julho de 2025 continua ausente: não há linha com `Ano=2025` e `Mês=7`, e o arquivo não foi corrigido desde 24 e 27/10/2026. Os meses de 2025 presentes são 1 a 6 e 8 a 12. O campo `Mês` do CSV é o mês de emissão do repasse: os totais nacionais dos meses 5, 6, 8 e 10 batem com os relatórios de distribuição em PDF da ANM de maio, junho, agosto e outubro de 2025 (por exemplo, junho: R$ 354.438.110,65 no CSV contra R$ 354.438.102,78 no PDF; Canaã dos Carajás e Parauapebas batem ao centavo em junho e agosto). O PDF de julho de 2025 não foi encontrado: dez nomes de arquivo tentados deram 404. A MSC orçamentária do SICONFI registra receita de CFEM (natureza 17125101, fonte 1708) em julho de 2025: Canaã dos Carajás R$ 63,2 milhões, Parauapebas R$ 46,0 milhões e Marabá R$ 17,6 milhões (consulta de 31/10/2026, sem conciliação com a ANM). Hipótese, não verificada: o repasse de julho foi omitido da extração do CSV, possivelmente por troca do processo de geração dos relatórios (a numeração das remessas e o nome dos arquivos mudam entre junho e agosto de 2025). Não se deve afirmar que a ANM não distribuiu em julho. O arquivo tem outras lacunas de mês, nacionalmente: 2013 (mês 6), 2018 (meses 3 e 5), 2019 (mês 9), 2022 (meses 2 a 12) e 2023 (meses 1 a 4 e 6).
- **Evidência de 09/11/2026 (arquivo de distribuição da ANM baixado em 09/11/2026 com TLS verificado; 2.000.816 linhas; só agregados):** julho de 2025 continua ausente: não há linha com `Ano=2025` e `Mês=7`. Linhas por mês de 2025: 1.892 (jan), 1.984 (fev), 1.987 (mar), 2.384 (abr), 1.912 (mai), 1.648 (jun), 2.070 (ago), 2.052 (set), 2.184 (out), 1.799 (nov) e 2.552 (dez). O arquivo tem o mesmo número de linhas da coleta anterior de 09/11/2026. O total anual de 2025 segue bloqueado e a regra continua EM ABERTO.
- **Evidência de 12/11/2026 (arquivo de distribuição da ANM arquivado na Release `anm-2026-11-12-1638`; 2.190.740 linhas de dados; só agregados):** julho de 2025 continua ausente: não há linha com `Ano=2025` e `Mês=7`. O arquivo mudou desde 09/11/2026: os meses de janeiro a maio de 2025 têm mais linhas. Linhas por mês de 2025: 4.958 (jan), 5.987 (fev), 5.904 (mar), 7.432 (abr), 4.901 (mai), 1.648 (jun), 2.070 (ago), 2.052 (set), 2.184 (out), 1.799 (nov) e 2.552 (dez). A causa do aumento e o efeito nos valores dos 12 municípios não foram verificados. O PDF de julho de 2025 não foi procurado de novo. Em 12/11/2026 o mantenedor decidiu adiar: a regra continua EM ABERTO, o total anual de 2025 segue bloqueado e o canal da pergunta à ANM continua sem definição.
- **Evidência de 19/11/2026 (arquivo de distribuição da ANM arquivado na Release `anm-2026-11-19-1236`; só contagem de linhas por mês):** julho de 2025 continua ausente: 2025 tem linhas de janeiro a junho e de agosto a dezembro (de 4.794 a 7.432 por mês) e nenhuma de julho; 2024 tem os 12 meses (de 4.744 a 9.592 linhas).

#### RN-CFE-09: São Domingos do Araguaia sem linhas

- **Evidência de 31/10/2026 (arquivos da ANM e API do SICONFI; só agregados):** não há nenhuma linha de São Domingos do Araguaia (1507151) nos arquivos de arrecadação (2.434.016 linhas), distribuição (2.238.876) e autuação (21.029), nem por código nem por nome, com ou sem acento, em nenhum ano; Curionópolis, usada como controle, aparece nos três. O município está cadastrado no SICONFI (população 21.555 em 2026). A MSC orçamentária registra receita de CFEM (natureza 17125101, fonte 1708) desde 2024, em valor pequeno: R$ 31.703,11 em 2024 (meses 2 e 5), R$ 58.851,88 em 2025 (meses 11 e 12) e R$ 22.570,78 em 2026 (janeiro a agosto), e nada em 2022 e 2023; a título de comparação, a MSC de Curionópolis soma R$ 47,8 milhões em 2025. Isso afasta "sem repasse nenhum" desde 2024 e afasta troca de código ou de nome, mas não prova falha do arquivo: a situação é indeterminada, com indício de divergência entre o Tesouro e a ANM. Hipóteses, não verificadas: o valor vem de uma modalidade ou beneficiário que a ANM não publica por município, ou de outra via de repasse, ou de lacuna da extração. Só a ANM pode confirmar a causa.

#### RN-CFE-10: Modalidades de distribuição que compõem a CFEM recebida

- **Evidência de 31/10/2026 (distribuição da ANM contra a MSC orçamentária, receita realizada da fonte 1708; só agregados):** o tipo `Produtor` reproduz a receita registrada em Canaã dos Carajás (diferença de 0,03% a 0,04% por ano, 2024 a 2026) e em Parauapebas (0,14% a 0,38%), mas não em Marabá, onde a receita registrada é maior que o `Produtor` em 7% a 26% (2024 a 2026); Marabá usa a natureza 17225101, enquanto os outros dois usam a 17125101. A modalidade `-` só existe para entes estaduais (2019 a 2022) e não tem linha em nenhum dos três municípios. `Afetado` só existe no arquivo até 2022 e só pôde ser testado nesse ano, de forma anual e inconclusiva (em Marabá, `Produtor` mais `Afetado` aproxima a MSC; em Canaã e Parauapebas não muda o resultado). O arquivo da ANM tem defeitos de calendário que impedem a comparação mensal em 2022 (todo o `Produtor` está no mês 1) e em 2023 (faltam os meses 1 a 4 e 6), e julho de 2025 é ausente (RN-CFE-08). A natureza 17125101 da fonte 1708 não é só CFEM: a fonte tem valores pequenos de outras naturezas. Causas da diferença em Marabá e da pequena diferença em Parauapebas não foram verificadas. A comparação de 2019 a 2021 não foi feita porque a MSC usa outra estrutura de fonte e natureza nesses anos.
- **Evidência de 09/11/2026 (leitura da `obcefem_api`, sem coleta nova):** a `obcefem_api` não lê as modalidades do arquivo de distribuição; ela estima a repartição pela lei (arrecadação × percentual) porque, segundo o README dela, o arquivo de 01/11/2026 estava incompleto (cota municipal de 2023 a 2025 em cerca de 15% do arrecadado, quando deveria ser 60%; cotas estadual e de afetados só em 2019 a 2022; sem a parcela da União). Transcrito do README da `obcefem_api`, não conferido neste repositório. Se o `Produtor` de 2023 a 2025 estiver de fato incompleto, a definição da CFEM recebida continua valendo, mas o valor deve ser tratado com a ressalva de RN-CFE-26.

#### RN-CFE-24: CFEM repassada, recebida e gasta, lado a lado e com a fonte de cada número

- **Evidência de 30/11/2026 (tamanho da coleta do Brasil; base da decisão de 30/11/2026):** nas saídas do notebook `scripts/financas/cfem_siconfi_municipios.ipynb` com `INCLUIR_BRASIL = True` (cópia em `output/notebooks/`, fora do Git), a triagem pela DCA, Anexo I-C, de cada município fora do Pará em cada ano (cerca de 38 mil consultas) levou a lista a 4.678 municípios processados ("Municípios processados: 4678"), todos coletados pela MSC de 2019 a 2026. A coleta completa leva cerca de 10 horas (informado pelo mantenedor, não medido nesta data); uma nova rodada com o cache cheio levou 4,5 min. Na coleta do produto de 29/11/2026, os 144 municípios do Pará deram 3.782 respostas da API em 46 min ([registro](../registros/siconfi-cfem-para-2026-11-29.md)); na mesma proporção, o Brasil passaria de 100 mil respostas, acima do limite de 300 min do workflow. O tempo vem do limite da API do SICONFI (HTTP 429 acima de cerca de 4 consultas por segundo), não do processamento; mais paralelismo não reduz. Uma triagem pelo arquivo de distribuição da ANM evitaria as cerca de 38 mil consultas da triagem, mas desde 2023 o arquivo só traz `Produtor` (RN-CFE-10) e deixaria de fora municípios afetados que declaram receita de CFEM.
- **Evidência de 28/11/2026 (por que a MSC diverge da DCA; bruto da coleta do produto de 28/11/2026, SHA-256 do conjunto `fc7b1cdc…`, comparação por função da despesa empenhada):** dos 12 município-anos que divergem além da tolerância, em São Geraldo do Araguaia 2021 e 2023, Bom Jesus do Tocantins 2023 e Marabá 2021 a diferença está toda, ou quase, na função 01 (Legislativa), e a MSC agregada não tem linhas do Legislativo (`poder_orgao` 20231) em São Geraldo 2021, 2022 e 2024 nem em Marabá 2021 (R$ 30,2 milhões): a Câmara não entrou na MSC agregada do município. Nos outros (São Geraldo 2019, 2022 e 2024; São João do Araguaia 2022 e 2025; Brejo Grande do Araguaia 2025; Palestina do Pará 2024) a diferença está em funções do Executivo, sobretudo Educação (12), com a MSC ora acima, ora abaixo da DCA; causa não investigada. São João do Araguaia 2019 tem MSC de dezembro sem nenhuma conta de despesa. Por decisão do mantenedor de 28/11/2026, todos continuam fora da publicação.

- **Evidência de 28/11/2026 (saídas do notebook `scripts/financas/cfem_siconfi_municipios.ipynb`, rodado no Colab até 27/11/2026 com a MSC e a DCA da API do SICONFI; planilhas por município do Pará, só agregados; comparação reproduzida em 28/11/2026 contra o pacote `pacote-2026-11-27-1526`):** identificando a fonte da CFEM pela receita (pureza de 95%), Canaã dos Carajás e Parauapebas usam a fonte `9400000` de 2019 a 2021 e a `708` de 2022 em diante. Nos 12 municípios, de 2022 a 2025 (48 município-anos), a CFEM está numa fonte própria em 25, recebida sem despesa na fonte em 13, só em fonte misturada em 5 (São Geraldo do Araguaia nos quatro anos), ausente em 4 e parcial em 1. A despesa paga total da MSC coincide ao centavo com a despesa paga publicada pelo produto (DCA conferida com a MSC, RN-FNT-04) nos 57 município-anos publicados; a liquidada total coincide em 33 de 39, difere menos de 0,1% em 2 e mais em 4 (São João do Araguaia 2019, MSC zerada; São Domingos do Araguaia 2020, -77%; Piçarra 2022, -9%; Bom Jesus do Tocantins 2023, -0,7%). A receita de CFEM da MSC confere com a DCA, Anexo I-C, até R$ 1 ou 0,5% em 80 de 84 município-anos de 2019 a 2025. Base da revisão de 28/11/2026.

- **Evidência de 20/11/2026 (onde está a parcela de município afetado; ponto adiado pelo mantenedor nesta data, com o aviso de diferença suspenso):** a página "Distribuição CFEM" do sistema de arrecadação da ANM (`sistemas.anm.gov.br/arrecadacao/extra/Relatorios/distribuicao_cfem.aspx`) traz totais mensais para "Estado" e "Município" na proporção de 15 para 60 (2025: R$ 1.069.605.200,56 e R$ 4.278.420.802,25), isto é, só a parcela de produtor; nela 2025 também não tem julho (de junho passa a agosto; RN-CFE-08). A parcela de município afetado aparece em listas de percentuais em PDF, em notícias da ANM e num painel "Distribuição da CFEM – Municípios Afetados" citado no dados.gov.br, cuja página é montada por JavaScript e não teve os recursos listados. Nenhum arquivo de dados com o valor de afetado por município foi encontrado. Tarefa futura: conferir os recursos do conjunto `sistema-arrecadacao` no dados.gov.br (API com cadastro) ou pedir os valores à ANM.
- **Evidência de 20/11/2026 (receita de CFEM declarada e parcelas da ANM; reproduzido com `uv run python -m scripts.financas.codigos_dca output/financas/dca_anexos.csv --municipio <código>` e `uv run python -m scripts.financas.conferir_fonte_cfem tmp/msc_ri_2022_2026.csv output/financas/dca_anexos.csv tmp/anm-2026-11-19/distribuicao.csv.gz`):** (a) Códigos da receita "Cota-parte da CFEM" na DCA: 1.7.2.1.22.20.00 de 2013 a 2017; 1.7.1.8.02.2.0 (Parauapebas) ou 1.7.2.8.02.2.0 (Marabá) de 2018 a 2021; 1.7.1.2.51.0.0 ou 1.7.2.2.51.0.0 de 2022 em diante. Em 2024, dez municípios usam o código da União e Marabá (R$ 173,38 milhões) e São Geraldo do Araguaia (R$ 0,27 milhão), o dos Estados. (b) O arquivo de distribuição da ANM de 2024 tem 70.146 linhas, todas de `Ente` = Município e `TipoDistribuição` = Produtor; a página de distribuição por município da ANM (`sistemas.anm.gov.br/arrecadacao/extra/relatorios/distribuicao_cfem_muni.aspx?ano=2024&uf=PA`, consultada em 20/11/2026) traz os mesmos totais (Marabá R$ 137.610.449,76; Parauapebas R$ 761.923.449,12; Bom Jesus do Tocantins R$ 7.236,80). A parcela de município afetado (15% desde 2018) não está em nenhum dos dois. (c) A lista provisória retificada de municípios afetados por ferrovias da ANM (ciclo de maio de 2024 a abril de 2025) inclui Marabá (cerca de 13,79%) e Bom Jesus do Tocantins (cerca de 4,82%) na Estrada de Ferro Carajás, no minério de cobre (transcrito do documento, não conferido no PDF completo). (d) A Lei 7.990/1989, art. 9º, manda os Estados transferirem aos Municípios 25% da sua parcela da compensação financeira, pelos critérios do art. 158, IV, da Constituição; o STF a declarou constitucional em 2019 (notícia da Migalhas). Não foi conferido se o Pará faz esse repasse na prática; a LC estadual 133/2020 trata da destinação da CFEM e não foi lida. (e) Conclusão: a diferença de Bom Jesus do Tocantins, de Marabá e provavelmente de Piçarra entre a receita declarada e o arquivo da ANM vem, ao menos em parte, da parcela de município afetado, ausente do arquivo; não é erro de registro comprovado.
- **Evidência de 20/11/2026 (fontes de recursos antes de 2022; tabela "Anexo II - Fonte Destinação de Recursos" da documentação do e-Contas do TCM-PA, versões 2020 e 2021, baixadas do site do tribunal; MSC orçamentária de Parauapebas de 2019 a 2021 coletada com `uv run python -m scripts.financas.msc_despesa_fonte --inicio 2019 --fim 2021 --municipio 1505536 --saida tmp/msc_parauapebas_2019_2021.csv`; só agregados):** a tabela de 2020 não tem código de fonte específico da CFEM; a de 2021 traz `15700001` ("Compensação Financeira pela Exploração de Recursos Minerais") e `25700001` (exercícios anteriores). `19400000` é "Outras vinculações de transferências", fonte genérica, nas duas versões. Parauapebas não usou `15700001` em 2021; pagou R$ 737,32 milhões (2020) e R$ 857,94 milhões (2021) com `19400000`, e em 2019 não há despesa nessa fonte. A escala é compatível com a CFEM, mas a fonte genérica pode incluir outras transferências, e por isso não é usada como CFEM. A receita de CFEM declarada na DCA (Anexo I-C) de Parauapebas usa a natureza 1.7.1.8.02.2.0 antes de 2022: R$ 679,40 milhões (2019), R$ 878,35 milhões (2020) e R$ 1.486,00 milhões (2021).
- **Evidência de 19/11/2026 (MSC orçamentária e DCA do SICONFI baixadas em 02/11/2026, arquivo de distribuição da ANM da Release `anm-2026-11-19-1236`; reproduzido em 19/11/2026 com `uv run python -m scripts.financas.conferir_fonte_cfem tmp/msc_ri_2022_2026.csv output/financas/dca_anexos.csv tmp/anm-2026-11-19/distribuicao.csv.gz`; só agregados):** (a) Estágios: a soma do movimento (crédito menos débito) da conta 6.2.2.1.3.04 da MSC, em todas as fontes, fecha com as despesas pagas do "Total Geral da Despesa" da DCA, Anexo I-D, com razão 1,0000 em Parauapebas, Canaã dos Carajás, Marabá e Curionópolis de 2022 a 2025; as diferenças aparecem em municípios com meses faltando na MSC (Piçarra 2022: 0,86; Palestina do Pará 2024 e 2025: 0,95 e 0,91; São Geraldo do Araguaia 2022 a 2024: cerca de 0,97). (b) Em 2024, único ano com os 12 meses no arquivo de distribuição: CFEM repassada (ANM), receita declarada (DCA 1.7.1.2.51) e pago com fonte 1708/2708 (MSC), em milhões de reais: Parauapebas 761,92 / 763,02 / 759,33; Canaã dos Carajás 744,93 / 745,14 / 675,29; Curionópolis 45,44 / 47,54 / 46,01; Marabá 137,60 / 0 / 108,22; Bom Jesus do Tocantins 0,01 / 13,07 / 26,03; Piçarra 0,03 / 10,03 / 8,55. A causa das diferenças de Bom Jesus, Piçarra e Marabá não foi verificada. (c) Palestina do Pará, São Geraldo do Araguaia e Brejo Grande do Araguaia recebem CFEM da ANM e não pagam despesa com fonte 1708 em nenhum ano de 2022 a 2025. (d) O arquivo de distribuição da ANM tem 1 mês de 2022 e 7 de 2023 para os 12 municípios (contagem com `scripts.cfem.meses_por_municipio` na mesma data).
- **Nota de evidência de 31/10/2026 (sem mudar o status):** a MSC orçamentária do SICONFI (classe 6, 2022–2026, 12 municípios) traz o código de fonte de recursos com 4 dígitos em todas as linhas (nenhum com 7 ou 8 dígitos), e a fonte `1708` aparece nas despesas de 10 dos 12 municípios (detalhes em RN-FNT-04). A observação de que a `1708` identifica a CFEM recebida e bate com a distribuição da ANM (Canaã dos Carajás, 2026, abril e junho idênticos ao centavo) foi relatada na sessão de 31/10/2026 e não foi reproduzida nesta consulta. A cobertura de meses é incompleta em alguns meses truncados e em 2026, o mapeamento de estágios não foi feito e a conciliação com a DCA não foi feita; a regra continua `PROPOSTA`.
