# Autuações da CFEM: diagnóstico, primeira execução real e teste do workflow (25/12/2026)

Leva ao produto a decisão D5 do [plano das páginas da CFEM](../adr/plano-paginas-cfem.md) (RN-CFE-13 a RN-CFE-18). Guia: [pipeline-cfem-autuacoes.md](../guias/pipeline-cfem-autuacoes.md).

## Entrada

Release `anm-2026-12-24-1529`, `autuacao.csv.gz`, SHA-256 do CSV `d093f47f3fb5dd9650fe194c298dbaae8100afa5cce2e365da5895c70ea76908`. Comando: o do guia.

## Resultado

- **Linhas:** 21.031 no país, nenhuma idêntica. Três têm ano inválido no processo (9999 e 8888), nenhuma na RI.
- **RI:** 176 autuações, R$ 15.202.112.329,86, em 9 dos 12 municípios. Bom Jesus do Tocantins, Piçarra e São Domingos do Araguaia não têm autuação no arquivo.
- **Publicado:** 176 linhas em `cfem_autuacao`, 65 em `cfem_autuada` e 220 em `cfem_autuada_media`. As de 2026 saem como provisórias.
- **Peso de 2026:** seis autuações somam R$ 11,72 bilhões, 77% do total da RI.
- **Sem ano de publicação:** 88 das 176, com 87% do valor.
- **Estabilidade:** nas sete edições comparadas, de 09/11 a 24/12/2026, as autuações da RI não mudaram.

## Comparação com a `obcefem_api`

A série da RI, a de cada município e as médias da RI e do Pará são iguais às do site, com os mesmos denominadores. A do Brasil difere em 2009, 2010, 2011, 2019, 2022 e 2026. O site usa os arquivos carregados em 19/11/2026, o que deve explicar a diferença; a causa não foi aberta linha a linha.

## Consulta da ANM por processo

A página `sistemas.anm.gov.br/arrecadacao/extra/Cobranca/consulta_Processo.aspx` mostra a dívida em aberto de um processo. Consultados os 176 em 25/12/2026, de um computador no Brasil:

| Situação na página | Processos | Valor no arquivo |
| --- | --- | --- |
| Valor histórico igual ao do arquivo (até 1 centavo) | 34 | R$ 12,10 bilhões |
| Valor histórico diferente | 63 | R$ 3,10 bilhões |
| Sem dívida em aberto | 79 | R$ 3,3 milhões |

Os seis processos de 2026 são iguais. O valor diferente aparece, em geral, em processo inscrito em dívida ativa. Por decisão do mantenedor, a página não virou referência. Ela mostra o CPF completo de pessoas físicas; nada dela foi gravado no repositório.

## Decisões do mantenedor nesta data

- **Ano:** o do processo de cobrança, como na `obcefem_api`.
- **Conferência:** nenhuma externa, como na `obcefem_api`.
- **Ano ou município sem autuação:** ausente, com aviso, e não zero.
- **Médias:** da RI, do Pará e do Brasil, como na `obcefem_api`.

## Escolhas de implementação, a revisar

- **Coleta:** chamada pelo arquivamento da ANM quando a autuação muda, como na CFEM recebida.
- **Ano da coleta:** sai como provisório.
- **Linha idêntica:** reprova o lote mesmo se for de fora da RI.

## Teste do workflow (branch temporária `teste/cfem-autuacoes`)

- **Primeira rodada (run 51806323831):** sucesso. O pacote foi de 49 para 52 indicadores, sem perder nenhum. A API local serviu esse pacote, com as 176 autuações no JSON e no CSV.
- **Segunda rodada (run 51806482763):** terminou sem publicar, com o job `publicar` pulado.
- **Limpeza:** as Releases `fonte-cfem-autuacoes-2026-12-25-1521` e `pacote-2026-12-25-1522` foram apagadas com as tags, e a branch também. As Releases, a Latest, as tags, as branches e as issues ficaram iguais ao estado anterior.
- **Não testado:** a chamada a partir de `arquivar-anm.yml`; só a sintaxe foi validada com o `actionlint`.

## O que continua pendente

- A rota de agregação não cobre as autuações: o ranking de titulares e o de substâncias precisam das linhas de `cfem_autuacao`.
- A média de um período de vários anos, que a `obcefem_api` mostra nos cartões, não é publicada.
