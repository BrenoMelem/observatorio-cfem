# Valor real pelo IPCA: desenho, medições e conferência, 28/12/2026

Implementação da RN-MOD-28. O guia é o [pipeline-ipca.md](../guias/pipeline-ipca.md). As medições usam um pacote montado com 126 indicadores e 487.225 observações, num computador com teto de 3,6 GB para o processo.

## A forma escolhida

O pacote grava só o índice; a API calcula o valor real na consulta. O front-end recebe o número pronto (RN-ENT-01).

| | Gravar os reais no pacote | Calcular na consulta (escolhida) |
| --- | --- | --- |
| Observações a mais | 403.023 | 287 |
| Memória com o pacote lido | 3.608 MB | 2.193 MB (2.190 MB sem o IPCA) |
| Tempo de leitura a mais | 21,7 s | nenhum perceptível |
| Pico da montagem | não medido | 373 MB (372 MB sem o IPCA) |
| Maior consulta por indicador, em JSON | igual à nominal | 1,3 s, contra 0,4 s da nominal (`despesa_funcao_paga`) |

## O que a regra não cobre

São escolhas da implementação, a confirmar pelo mantenedor.

| Caso | Escolha | Alternativa |
| --- | --- | --- |
| Médias `*_acumulada` e `*_periodo` da CFEM (12 indicadores) | sem versão real | refazer a média com cada parcela corrigida, na coleta |
| Soma de parte do ano em `agregacoes` | cada mês pelo seu índice | média do índice nos meses pedidos |
| Ano em aberto, em valor anual | ausente, com o motivo | média dos meses já publicados, que mudaria todo mês |
| Autuação, que não tem mês | média do ano do processo | nenhuma no dado publicado |
| Valor por habitante | parte do nominal arredondado ao centavo | refazer a razão com o total corrigido |
| CFEM recebida de 2025, com 11 meses | total incompleto corrigido pela média do ano, com o aviso que já tinha | ausente |

Diferença entre a soma dos 12 meses corrigidos e o total anual, na CFEM arrecadada da RI: 0,81% em 2013, −0,59% em 2020 e no máximo 0,35% nos outros anos de 2014 a 2025.

## A fonte e a conferência

- SIDRA, tabela 1737, variável 2266: 287 meses, de janeiro de 2003 a novembro de 2026, sem lacuna. Dezembro de 2025 é 7.403,29, e a média de 2025 é 7.300,84, como na regra.
- Banco Central, série 433: 286 variações mensais iguais às refeitas do índice, em duas casas. A maior diferença sem arredondar foi de 0,000231 ponto.

## Conferência dos valores

- **Os 126 indicadores anteriores não mudaram:** os arquivos têm o mesmo SHA-256 com e sem o IPCA. Sem o IPCA, o manifesto do pacote é igual ao do repositório, byte a byte.
- **Recálculo independente:** um script que não usa o código do produto refez as 392.331 observações reais servidas pela API, a partir do pacote anterior e da resposta bruta do SIDRA. Nenhuma diferença. São 79 indicadores com dados.
- **Ausentes:** 61.685 dessas observações não têm valor: 13.375 já não tinham no nominal, e 48.310 são anuais de 2026, sem a média do índice.
- **Totais anuais e agregações:** os da CFEM arrecadada e da recebida e 638 dos 934 da estimativa pela lei, refeitos pela soma dos meses, não têm diferença. As somas por ano e de janeiro a junho também não.
- **Por habitante:** em 6.167 valores de `despesa_funcao_paga_por_habitante_real`, a maior diferença para a razão exata foi de R$ 0,0142.
- **Linhas do Brasil nas finanças:** os quatro indicadores em reais já têm versão real, ainda sem dados, e o status traz o mesmo motivo do nominal.

**Calculadora do cidadão do Banco Central**, R$ 1.000.000 até dezembro de 2025. Ela inclui a inflação do mês inicial; por isso a comparação usa o índice do mês anterior.

| Mês inicial | Calculadora | Pelo número-índice |
| --- | --- | --- |
| abril de 2020 | 1.384.179,50 | 1.384.183,20 |
| janeiro de 2013 | 2.055.070,40 | 2.055.065,15 |
| julho de 2022 | 1.146.757,30 | 1.146.756,82 |

A diferença, abaixo de 0,0003%, vem de a calculadora acumular variações arredondadas em duas casas.

## O catálogo dos pares

A rota `indicadores/valor-real` é separada de `indicadores/status`. Com o par dentro do status, a resposta iria a 274.138 bytes e passaria do limite de 256 KiB aprovado em 26/12/2026. Sem ele, são 255.760 bytes, com folga de 6 KB: três ou quatro indicadores novos já podem passar do limite.

## Teste do workflow

Na branch `teste/valor-real-ipca`, com tags `teste-m-*`, em 28/12/2026 (29/12/2026 em UTC):

- A [primeira execução](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52433766089) coletou, publicou `teste-m-fonte-ipca-2026-12-29-0232` e montou `teste-m-pacote-2026-12-29-0232`, com os hashes conferidos depois de baixar.
- A [segunda](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52434016709) partiu dessa Release, terminou em `sem_mudanca` e não publicou.
- O alerta do dia 16 e a issue de falha não foram exercitados.
