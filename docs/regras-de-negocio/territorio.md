# Território

Regras sobre quais municípios o observatório cobre, como são identificados e como entram nas agregações regionais. Legenda de status e siglas das fontes: [README](README.md).

## Os 12 municípios da RI Carajás

A Região de Integração Carajás é um recorte do governo do Pará, não do IBGE. Esta é a lista que vale em toda agregação regional (fonte: FAPESPA, conferida contra a API de localidades do IBGE em out/2026).

| Município | Código IBGE |
| --- | --- |
| Bom Jesus do Tocantins | 1501576 |
| Brejo Grande do Araguaia | 1501758 |
| Canaã dos Carajás | 1502152 |
| Curionópolis | 1502772 |
| Eldorado do Carajás | 1502954 |
| Marabá | 1504208 |
| Palestina do Pará | 1505494 |
| Parauapebas | 1505536 |
| Piçarra | 1505635 |
| São Domingos do Araguaia | 1507151 |
| São Geraldo do Araguaia | 1507458 |
| São João do Araguaia | 1507508 |

Canaã dos Carajás e Parauapebas são os municípios de foco do observatório.

### RN-TER-01: Lista fixa dos 12 municípios da RI Carajás
- **Status:** DECIDIDA
- **Regra:** Toda agregação regional deve usar exatamente os 12 municípios da lista acima, mantida em configuração com a citação da FAPESPA, e não deve incluir nem excluir municípios por outro critério.
- **Motivo:** Sem uma lista oficial fechada, nenhum número regional é reproduzível e dois indicadores regionais podem somar territórios diferentes.
- **Exemplo:** A população da RI Carajás é a soma dos 12 códigos acima, incluindo Eldorado do Carajás (1502954).
- **Fonte:** DECISÕES §Municípios da RI Carajás; PLANO §Visão geral.
- **Relacionadas:** RN-TER-02, RN-TER-05, RN-TER-11

### RN-TER-02: Indicador regional é sempre agregado dos municípios
- **Status:** DECIDIDA
- **Regra:** Todo indicador da RI Carajás deve ser calculado a partir dos valores dos municípios da lista e não deve ser substituído por um valor regional pronto de outra fonte.
  - **Grupos de municípios (DECISÃO-MANTENEDOR de 28/12/2026):** nos valores das finanças e nos valores por habitante, o grupo só tem valor no ano em que todos os municípios dele têm o dado, como a RI; senão sai ausente, com o nome de quem falta no aviso. Vale para os maiores mineradores (RN-TER-09), os mineradores e os não mineradores da RI (RN-MOD-18) e a composição das receitas dos mineradores do Pará.
  - **Não vale para:** o Brasil, que usa os municípios que declararam (RN-MOD-18), nem as médias por município da CFEM, que têm denominador próprio (RN-CFE-24 e RN-CFE-27).
- **Motivo:** A RI não é um recorte do IBGE; só a agregação pela lista oficial garante que o número regional é reproduzível. Num grupo de 8 ou 10 municípios, a falta de um muda o valor, e a variação de um ano para outro poderia ser só efeito de quem faltou.
- **Exemplo:** A comparação "Canaã e Parauapebas versus RI Carajás" da dinâmica populacional usa a soma dos 12 municípios.
- **Exceções:** Indicadores compostos congelados citam o valor publicado pela entidade (ver RN-IND-01).
- **Fonte:** DECISÕES §Municípios da RI Carajás ("fixa quais municípios entram em toda agregação regional"); BLOCOS §Bloco 1; PLANO §Visão geral; DECISÃO-MANTENEDOR de 28/12/2026 (grupos de municípios).
- **Relacionadas:** RN-TER-01, RN-TER-09, RN-MOD-18, RN-IND-01

### RN-TER-03: Código IBGE de 7 dígitos identifica o município
- **Status:** DECIDIDA
- **Regra:** O município deve ser identificado pelo código IBGE de 7 dígitos, e fontes que usam outro código ou apenas o nome devem ser convertidas por uma tabela de equivalência.
- **Motivo:** O código é o único identificador estável entre as fontes; nomes variam e códigos de outros órgãos não coincidem.
- **Exemplo:** Canaã dos Carajás é 1502152 e Parauapebas é 1505536.
- **Exceção de 08/11/2026 (DECISÃO-MANTENEDOR):** a `obcefem_api` identifica o município pelo nome sem acento e em caixa alta, com a UF, e o mantenedor decidiu manter essa chave; o código IBGE é lido mas não identifica nada. Homônimos na mesma UF ou mudança de grafia na ANM não são detectados.
- **Fonte:** DECISÕES §Municípios da RI Carajás, §Rotas de coleta por fonte (SICONFI `id_ente` com o código IBGE de 7 dígitos).
- **Relacionadas:** RN-TER-04, RN-TER-06, RN-TER-08

### RN-TER-04: Código tratado como texto
- **Status:** DECIDIDA
- **Regra:** O código IBGE deve ser tratado como texto, e não como número.
- **Motivo:** O código é um identificador, não uma quantidade. Como texto, o cruzamento entre fontes não falha em silêncio (uma fonte com o código em texto e outra em número deixam de casar sem erro), e fica explícita a conversão das fontes que usam o código de 6 dígitos, sem o dígito verificador.
- **Exemplo:** O laboratório de fontes e os scripts guardam os 12 códigos como texto.
- **Exceções:** O motivo original ("evita perda de dígitos à esquerda") foi substituído em 19/11/2026: nenhum código IBGE de município começa com zero, porque o prefixo da UF vai de 11 a 53.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta, com o motivo reescrito); NOTEBOOK (célula 1); SCRIPTS (`build_cfem_distribution_municipal`, `validate_anm_cfem`).
- **Relacionadas:** RN-TER-03

### RN-TER-05: Checagem dos nomes na largada
- **Status:** DECIDIDA
- **Regra:** Toda execução deve conferir os 12 códigos e nomes contra a API de localidades do IBGE e deve avisar se algum nome deixar de corresponder.
- **Motivo:** Detecta mudança de nome ou de código antes que ela contamine uma agregação.
- **Exemplo:** O nome oficial é "Eldorado do Carajás", não "Eldorado dos Carajás". O laboratório de 17/10/2026 registrou 12/12 códigos conferidos (transcrito do relatório LAB-19/10, não conferido no JSON).
- **Fonte:** DECISÕES §Municípios da RI Carajás; LAB-19/10 §4 (IBGE Localidades).
- **Relacionadas:** RN-TER-01, RN-TER-03

### RN-TER-06: Fonte que traz município só por nome exige tabela de equivalência
- **Status:** DECIDIDA
- **Regra:** Quando a fonte identificar o município apenas pelo nome, o registro deve ser ligado ao código IBGE por uma tabela de equivalência, e o registro que não puder ser ligado não deve entrar em nenhuma agregação municipal.
- **Motivo:** Nome sem código permite homônimos e grafias diferentes; sem a equivalência, o valor pode ser atribuído ao município errado.
- **Exemplo:** O arquivo de autuações da ANM traz a coluna `Município` por nome. Nos arquivos completos, 9 dos 12 municípios tiveram linhas de autuação; Canaã teve 11 linhas e Parauapebas 35 (transcrito do relatório VAL-15/10; reproduzido em 25/10/2026: arquivos da ANM).
- **Fonte:** BLOCOS §Bloco 3 (Autuações); DECISÕES §Autuações da CFEM; VAL-15/10 §Rodada adicional.
- **Relacionadas:** RN-TER-07, RN-CFE-13

### RN-TER-07: Comparação de nomes sem acento e sem diferença de caixa, apenas para o Pará
- **Status:** DECIDIDA
- **Regra:** A equivalência por nome deve ignorar acentos e diferença entre maiúsculas e minúsculas e deve considerar apenas registros da UF PA.
- **Motivo:** Há municípios homônimos em outros estados e a fonte pode variar a grafia.
- **Exemplo:** O validador dos arquivos da ANM compara "Canaã dos Carajás" e "CANAA DOS CARAJAS" como o mesmo município quando a UF é PA.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta); SCRIPTS (`validate_anm_cfem`, rotina de normalização e filtro de UF). Deduzida do código.
- **Relacionadas:** RN-TER-06

### RN-TER-08: Código do TSE exige tabela de equivalência
- **Status:** DECIDIDA
- **Regra:** Dados do TSE obtidos com o código do tribunal devem ser convertidos ao código IBGE antes de qualquer uso.
- **Motivo:** O TSE usa código próprio, diferente do IBGE.
- **Exemplo:** O eleitorado baixado do portal de dados abertos do TSE vem com código TSE, e o eleitorado obtido pela Base dos Dados já traz o código IBGE.
- **Fonte:** DECISÕES §Número de eleitores; BLOCOS §Bloco 1.
- **Relacionadas:** RN-TER-03

### RN-TER-09: Municípios de comparação são configuráveis
- **Status:** DECIDIDA
- **Regra:** A lista de municípios mineradores usada na comparação deve ser configurável e, por padrão, deve ser formada pelos N municípios com maior CFEM recebida segundo o arquivo de distribuição.
- **Motivo:** O arquivo da ANM é nacional, então a comparação com outros municípios mineradores não exige fonte nova, e a lista precisa mudar sem mudar regras.
- **Exemplo:** O ranking considera o valor recebido por ente no arquivo de distribuição, que traz o código IBGE do ente (`CodigoEnte`).
- **Padrão (DECISÃO-MANTENEDOR de 10/11/2026):** N = 10 e ranking do último ano fechado (com os 12 meses, RN-CFE-06), pela modalidade `Produtor` (RN-CFE-10). É só o padrão: o usuário pode configurar N, o período e a lista. Em 10/11/2026 o último ano fechado seria 2024, porque 2025 está bloqueado (RN-CFE-08); o ano muda quando o arquivo da ANM tiver os 12 meses de um ano novo.
- **Grupo dos valores por habitante (DECISÃO-MANTENEDOR de 28/12/2026):** na comparação do PIB per capita, do investimento pago e da despesa por função por habitante (RN-IND-10), o grupo é formado pelos 10 municípios que mais recebem CFEM pelo padrão acima, depois de retirar Parauapebas (1505536) e Canaã dos Carajás (1502152). A lista é fixa, a do último ano com os 12 meses, e vale para toda a série; não há um ranking por ano. Marabá, que é da RI Carajás, entra no grupo se estiver entre os 10.
  - **Lista em 28/12/2026 (ano de 2024):** Conceição do Mato Dentro, Congonhas, Itabirito, Itabira, Nova Lima, Mariana, São Gonçalo do Rio Abaixo, Ouro Preto e Belo Vale, em Minas Gerais, e Marabá, no Pará (reproduzido em 28/12/2026 no arquivo de distribuição de 27/12/2026).
  - **Troca da lista (DECISÃO-MANTENEDOR de 30/12/2026):** quando a distribuição da ANM completar um ano novo e a lista mudar, a troca só vale depois de revisão. O aviso diz quem entra e quem sai, e até a revisão continuam publicados os valores anteriores. Motivo: a lista vale para toda a série, e trocar um município muda todos os anos de uma vez.
  - **Não é** o grupo `mineradores_pa` nem o `mineradores_br` da CFEM declarada (RN-CFE-24), que são outros municípios e médias simples.
- **Mineradores do Pará (DECISÃO-MANTENEDOR de 28/12/2026):** é minerador do Pará cada um dos 10 municípios do estado que mais geraram CFEM na soma dos anos de 2015 a 2024, pela arrecadação da ANM (município de origem da produção, RN-CFE-03), e não pela CFEM recebida. A lista é fixa e vale para toda a série, inclusive antes de 2015.
  - **Lista:** Parauapebas (1505536), Canaã dos Carajás (1502152), Marabá (1504208), Paragominas (1505502), Curionópolis (1502772), Oriximiná (1505304), Itaituba (1503606), Juruti (1503903), Terra Santa (1507979) e Ipixuna do Pará (1503457).
  - **Na média do Pará,** Parauapebas e Canaã dos Carajás ficam fora, porque a linha serve para compará-los com os demais (como na RN-TER-13): são 8 municípios.
  - **Na RI Carajás,** os mineradores são os que estão na lista, os 4 com Parauapebas e Canaã dos Carajás incluídos; os não mineradores são os outros 8 da RI (RN-MOD-18).
  - **Motivo:** não há definição oficial de "município minerador". A lei fala em município onde ocorre a produção, sem valor mínimo, e contar todo município com arrecadação daria 73 em 2024, vários só com areia, argila ou água mineral. Ver as [Notas de evidência](#notas-de-evidência).
  - **Não é** o grupo `mineradores_pa` da CFEM declarada (RN-CFE-24), que continua só na comparação do gasto da CFEM.
- **Fonte:** DECISÕES §Bloco 3; BLOCOS §Bloco 3; DECISÃO-MANTENEDOR de 10/11/2026 (padrão de N e do período) e de 28/12/2026 (grupo dos valores por habitante; mineradores do Pará) e de 30/12/2026 (troca da lista só após revisão).
- **Relacionadas:** RN-CFE-10, RN-IND-10, RN-MOD-18, RN-TER-13

### RN-TER-10: Nota sobre a criação de Canaã dos Carajás em 1994
- **Status:** DECIDIDA
- **Regra:** A série populacional "desde 1980" deve trazer nota informando que Canaã dos Carajás foi criada em 1994 e que antes disso o território pertencia a Parauapebas e Marabá.
- **Motivo:** Sem a nota, a ausência ou o salto de valores antes de 1994 parece erro de dado.
- **Exemplo:** Série populacional 1980–2022 de Canaã dos Carajás (1502152).
- **Fonte:** BLOCOS §Bloco 1 ("Série longa precisa de nota de rodapé"); PLANO §Bloco 1.
- **Relacionadas:** RN-MOD-13, RN-MOD-15

### RN-TER-11: Guardar a composição territorial usada
- **Status:** DECIDIDA
- **Regra:** Cada publicação deve registrar a composição da RI usada na agregação.
- **Motivo:** Permite reproduzir um número regional antigo se a lista oficial mudar.
- **Exemplo:** Um total regional de 2025 registra os 12 códigos vigentes em out/2026.
- **Fonte:** DECISÃO-MANTENEDOR de 19/11/2026 (confirmação da proposta); CONSUMO §Contrato de dados para o front-end (campos `geo_id`, `geo_level`).
- **Relacionadas:** RN-TER-01, RN-MOD-02

### RN-TER-12: Declarar se o indicador usa residência ou ocorrência
- **Status:** PROPOSTA
- **Regra:** Indicadores de saúde e de violência devem declarar se o município é o de residência ou o de ocorrência, e não devem misturar os dois conceitos numa mesma série.
- **Motivo:** O mesmo óbito pode cair em municípios diferentes conforme o critério.
- **Exemplo:** Para uma amostra do SIM, o filtro municipal deve seguir a definição escolhida do indicador.
- **Fonte:** VAL-15/10 §Como repetir os testes (item sobre PySUS); CONSUMO §Sociedade (localidade de referência). Dedução: nenhuma das duas fontes fixa a regra.
- **Relacionadas:** RN-FNT-15

### RN-TER-13: Parauapebas e Canaã dos Carajás em foco
- **Status:** DECIDIDA
- **Regra:** Parauapebas (1505536) e Canaã dos Carajás (1502152) são os municípios em destaque nas análises de CFEM, comparados com os demais municípios da RI Carajás, o Pará e o Brasil.
- **Motivo:** O mantenedor mandou manter o que a `obcefem_api` faz, e as duas cidades concentram a CFEM da região.
- **Exemplo:** Reproduzido do README da `obcefem_api`: a evolução anual mostra Parauapebas, Canaã e "demais municípios da região".
- **Exceções:** Não muda RN-TER-01 nem RN-TER-02: os indicadores regionais continuam somando os 12 municípios. A comparação do gasto da CFEM (RN-CFE-24, decisão de 28/11/2026) publica a média dos "demais municípios da RI", sem Parauapebas e Canaã, com esse rótulo e com o nível territorial `grupo` (RN-MOD-03): não é um indicador da RI. Quando o Product Backlog fala em "os dois municípios" (PB-06, PB-22), refere-se a este destaque, não a um recorte da carga (DECISÃO-MANTENEDOR de 17/11/2026, conflito B2 de [pendencias.md](pendencias.md)).
- **Fonte:** DECISÃO-MANTENEDOR de 08/11/2026 e de 17/11/2026 (leitura do backlog); `obcefem_api`, README e `app/dominio.py`.
- **Relacionadas:** RN-TER-01, RN-TER-02, RN-CFE-27

## Notas de evidência

Evidência datada que sustenta ou qualifica as regras acima. Nenhuma nota muda o status da regra. Ordem: a das regras.

#### RN-TER-09: Municípios de comparação são configuráveis

- **Evidência de 28/12/2026 (arrecadação da ANM, soma de 2015 a 2024 dos municípios do Pará; reproduzido em 28/12/2026):** 90 municípios tiveram arrecadação no período, e os 10 da lista somam 99,06% do valor. O 10º, Ipixuna do Pará, tem 0,52% (R$ 112,2 milhões) e o 11º, Água Azul do Norte, 0,16% (R$ 35,2 milhões). Os mesmos 10 saem somando 2014 a 2023 ou 2016 a 2025. Dos 10, os da RI Carajás são os 4 que a página do `obcefem` cita.
- **Como outros tratam (consulta de 28/12/2026):** a Lei 8.001/1990, art. 2º, § 2º, distribui a parcela de 60% aos municípios "onde ocorrer a produção". Enríquez e Ferraz (*Mineração: dinâmicas socioeconômicas no Pará*, 2023) contam como minerador todo município com recolhimento de CFEM, 63 em 2020, e analisam os 10 maiores, com 99,3% da arrecadação daquele ano. A FAPESPA (Boletim da Mineração Paraense 2025) lista os 10 principais de 2024, com Água Azul do Norte no lugar de Ipixuna do Pará.
