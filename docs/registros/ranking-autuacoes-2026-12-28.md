# Ranking e participação das autuações na API: conferência de 28/12/2026

`agregacoes/cfem_autuada` passa a entregar total, participação e posição das autuações da CFEM por município, substância e titular (RN-ENT-01, RN-CFE-13). Como usar: [agregacoes-cfem.md](../guias/agregacoes-cfem.md#autuações).

## Entrada

- **Arquivo:** `autuacao.csv.gz` da Release `anm-2026-12-27-1509`. SHA-256 do CSV: `d093f47f3fb5dd9650fe194c298dbaae8100afa5cce2e365da5895c70ea76908`, o mesmo da edição de 24/12/2026.
- **Pacote:** montado localmente com esse arquivo e os parciais das outras fontes, 72 indicadores, versão `bd9af5c13385`. Não é o pacote publicado.
- **Linhas:** 176 em `cfem_autuacao`, 65 em `cfem_autuada` (49 de municípios e 16 da RI) e 220 em `cfem_autuada_media`.
- **Cobertura:** 9 dos 12 municípios e 16 dos 21 anos de 2006 a 2026. São 49 dos 252 pares de município e ano. Não há autuação em 2020 nem de 2022 a 2025.

## Conferência

O ranking foi recalculado a partir do CSV da ANM, sem importar o código do produto e sem arredondar, e comparado com a API em 512 consultas (3.269 linhas), por ano e por período, com e sem filtro de município, por município, titular e os dois juntos.

| O que se comparou | Resultado |
| --- | --- |
| Linhas presentes, posição e estado de validação | iguais em todas |
| `valor` e `valor_base` | diferença máxima de R$ 0,04, pelo arredondamento de cada parcela |
| `participacao` | diferença máxima de 0,00005 ponto, o arredondamento da quarta casa |
| JSON e CSV | iguais em todas |

**A série anual e a soma dos eventos não dão exatamente o mesmo total.** O valor exato é R$ 15.202.112.329,8643. A linha da RI em `cfem_autuada` soma R$ 15.202.112.329,86; a dos municípios, R$ 15.202.112.329,84; e a dos eventos, R$ 15.202.112.329,89. Em 9 dos 16 anos há diferença, de até 2 centavos no ano, porque o arquivo tem 4 casas e cada linha publicada é arredondada (RN-CFE-11).

## Resultado

| Posição | Município | Autuado, 2006 a 2026 (R$) | Participação | Posição até 2025 |
| --- | --- | --- | --- | --- |
| 1 | Parauapebas | 10.083.228.132,92 | 66,3278% | 1 |
| 2 | Canaã dos Carajás | 4.687.536.211,22 | 30,8348% | 3 |
| 3 | Marabá | 261.267.705,79 | 1,7186% | 2 |
| 4 | Curionópolis | 166.770.038,05 | 1,0970% | 7 |
| 5 | São Geraldo do Araguaia | 2.398.658,35 | 0,0158% | 4 |
| 6 | Palestina do Pará | 477.840,12 | 0,0031% | 5 |
| 7 | Eldorado do Carajás | 431.705,23 | 0,0028% | 6 |
| 8 | Brejo Grande do Araguaia | 1.298,79 | 0,0000% | 8 |
| 9 | São João do Araguaia | 739,37 | 0,0000% | 9 |

As seis autuações de 2026, provisórias, mudam a ordem. A Vale S.A. responde por 98,05% do valor autuado. É cobrança sujeita a recurso, não dívida confirmada (RN-CFE-17).

## Escolhas de implementação, a revisar

- **Base:** com filtro de município, a participação é sobre a RI só com `base=ri`; o padrão da rota continua sendo o recorte.
- **Empate:** mesma posição, e a seguinte é pulada (1, 1, 3).
- **Total da RI:** soma dos municípios publicados, e não a linha da RI, para as partes fecharem com o total. Pode diferir dela em centavos.
- **Ano da coleta:** `parcial` verdadeiro, porque ainda pode receber autuações.

## Teste do workflow (branch temporária `teste/ranking-autuacoes`)

- **Primeira execução ([52374326603](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52374326603)):** sucesso. Coletou as autuações e montou um pacote de 61 indicadores, com os três das autuações. A produção ainda não tem parcial de autuações, da CFEM recebida nem de população.
- **Pacote baixado:** servido pela API local e conferido do mesmo modo, em 176 consultas (1.906 linhas), com o mesmo resultado.
- **Segunda execução ([52374572222](https://github.com/BrenoMelem/observatorio-cfem/actions/runs/52374572222)):** `sem_mudanca`, com `publicar` pulado. A montagem em si não tem esse conceito; a coleta tem.
- **Limpeza:** apagadas as Releases `teste-pacote-2026-12-28-2001` e `teste-fonte-cfem-autuacoes-2026-12-28-2000`, com as tags, e a branch. Releases, Latest e issues abertas ficaram iguais ao estado anterior.

## Não verificado

- Nenhuma comparação com número oficial: as autuações não têm referência externa (RN-VPU-07).
- Os números não foram comparados com a `obcefem_api` em execução, só a lógica.
- Titulares com CPF mascarado igual seriam somados juntos. Neste arquivo não há caso com nomes diferentes.
