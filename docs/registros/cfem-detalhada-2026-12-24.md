# CFEM arrecadada por substância e titular: primeira execução real e teste do workflow (24/12/2026)

Leva ao produto a decisão D4 do [plano das páginas da CFEM](../adr/plano-paginas-cfem.md): o indicador `cfem_arrecadada_detalhada` (RN-CFE-28, exceção de 23/12/2026). Guia: [pipeline-cfem.md](../guias/pipeline-cfem.md), seção "Arrecadação por substância e titular".

## Entrada

Release `anm-2026-12-24-1529`:
- `arrecadacao.csv.gz`, SHA-256 do CSV `64bec5b18b0f8cd0a1cf37a0a1a064ff4ee3a11d2e7e30fd7b5c8253cea74bbf`;
- `autuacao.csv.gz`, SHA-256 do CSV `d093f47f3fb5dd9650fe194c298dbaae8100afa5cce2e365da5895c70ea76908`, só para o nome dos titulares.

Comando: o do guia, com `--autuacao`.

## Resultado

- **Lote:** aprovado, com 2.320.687 linhas lidas.
- **Detalhe:** 5.607 observações, 189 delas provisórias (2026), em 27 substâncias.
- **Conferência:** os 1.511 municípios e meses publicados em `cfem_arrecadada` fecham ao centavo com a soma do detalhe; nenhum ficou fora. Os 93 totais anuais por município também são iguais.
- **Titulares:** 126 CNPJs, 50 com nome nas autuações, que respondem por 99,51% do valor. Há 6 observações sem titular informado no arquivo da ANM.
- **Tamanho:** o arquivo do indicador tem 44 KB.

Parauapebas em 2024, os três maiores:

| Substância | Titular | Valor |
| --- | --- | --- |
| Ferro | VALE S.A. (33.592.510/0001-54) | R$ 1.288.228.522,32 |
| Ferro | LIGGA S.A. (13.732.348/0001-15) | R$ 3.871.324,54 |
| Níquel | 48.256.824/0001-53 (sem nome nas autuações) | R$ 2.845.665,06 |

## Escolhas de implementação, a revisar

- **Correção de CNPJ ou de substância na fonte:** não conta como a série encolher (RN-VPU-02), porque o total do município e mês continua conferido. Um município e mês que suma continua barrando a publicação.
- **Total anual:** por substância e titular, quando o município tem os 12 meses validados, mesmo que o titular não tenha pago em todos.
- **CNPJ com mais de um nome nas autuações:** vale o mais frequente, como na `obcefem_api`. Não houve nenhum caso na RI.

## Teste do workflow (branch temporária `teste/cfem-detalhe`)

- **Primeira rodada (run 51649364514), forçada:** sucesso em cerca de 1 minuto, com os mesmos números. O pacote foi de 49 para 52 indicadores, sem perder nenhum: o detalhe e as duas séries da estimativa, que ainda não estavam na `main`.
- **Segunda rodada (run 51649616645), sem forçar:** parou em "já processada", com o job `publicar` pulado.
- **Limpeza:** as Releases `pacote-2026-12-24-1905` e `fonte-cfem-2026-12-24-1904` foram apagadas com as tags, e a branch também. As Releases, a Latest, as tags e as issues ficaram iguais ao estado anterior.
- **`actionlint` 1.7.12:** sem erros.

## O que não foi verificado

- Os nomes dos titulares não foram conferidos com outra base, como a da Receita Federal.

## O que continua pendente

- A ordenação, o limite e os filtros por substância e titular ficam para a rota de agregação (D1, D2 e D4 do plano).
- A primeira execução na `main` precisa de `forcar`, porque a edição da ANM em vigor já tem o parcial da CFEM.
