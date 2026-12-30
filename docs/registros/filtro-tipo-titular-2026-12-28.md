# Filtro de pessoa física ou jurídica na CFEM: conferência de 28/12/2026

Este registro guarda como foi conferido o filtro `tipo_titular` das rotas `agregacoes/cfem_arrecadada` e `agregacoes/cfem_autuada`. A API deduz o tipo pelo `titular_id`: 14 dígitos é CNPJ; 11 caracteres, só com dígitos e asteriscos, é CPF.

**Arquivos da ANM** (SHA-256 do CSV; são as edições usadas no pacote):

- Arrecadação: 2.320.691 linhas, `178bdebd404ef41cd6d3c04cacf6ed6bf8bee5c2eb6a12e7714d20c56f8a3892`.
- Autuações: 21.031 linhas, `d093f47f3fb5dd9650fe194c298dbaae8100afa5cce2e365da5895c70ea76908`.

**Pacote usado:** montado localmente, com 117 indicadores. Não é o pacote publicado.

## O documento e a coluna `Tipo_PF_PJ`

| Arquivo | Tipo na ANM | CPF/CNPJ | Linhas no país | Linhas na RI | Valor na RI (R$) |
| --- | --- | --- | --- | --- | --- |
| Arrecadação | `PJ` | CNPJ | 2.255.875 | 10.374 | 27.154.907.600,59 |
| Arrecadação | `PF` | CPF mascarado | 64.689 | 366 | 153.177,35 |
| Arrecadação | `PJ` | vazio | 92 | 6 | 18.761.146,35 |
| Arrecadação | `-` | `-` | 35 | 0 | 0 |
| Autuações | `J` | CNPJ | 20.303 | 168 | 15.202.036.160,40 |
| Autuações | `F` | CPF mascarado | 718 | 8 | 76.169,47 |
| Autuações | `F` | CNPJ | 10 | 0 | 0 |

- **Com documento, na RI:** o tipo deduzido é igual ao da ANM em todas as linhas (10.740 da arrecadação e 176 das autuações).
- **Sem documento, na RI:** 6 linhas, todas de Parauapebas, FERRO, uma por mês de janeiro a junho de 2004. A ANM as marca como `PJ`. O pacote só tem "não informado", e a API as deixa fora dos dois tipos, com o valor em `notas` e no `aviso`. A `obcefem_api`, que usa a coluna, as soma às pessoas jurídicas.
- **No país:** as 10 autuações marcadas `F` têm CNPJ. Nenhuma é da RI, e a API não as publica.

## A API e o arquivo da ANM

Um script que não importa o código do produto somou o arquivo pela coluna `Tipo_PF_PJ`, tirando as 6 linhas sem documento, e comparou todos os municípios e anos com a API:

| Consulta | Linhas da API | Iguais ao centavo | Diferença |
| --- | --- | --- | --- |
| Arrecadação, física, por município e ano | 30 | 30 | nenhuma |
| Arrecadação, física, por município e mês | 68 | 68 | nenhuma |
| Arrecadação, jurídica, por município e ano | 157 | 155 | Parauapebas e Marabá em 2026: o arquivo tem meses, a partir de julho, que ainda não são publicados |
| Arrecadação, jurídica, por município e mês | 1.494 | 1.494 | nenhuma |
| Autuações, física, por município e ano | 5 | 5 | nenhuma |
| Autuações, jurídica, por município e ano | 49 | 34 | até R$ 0,02, porque cada autuação é arredondada ao centavo antes da soma |

O arquivo tem ainda 28 somas mensais de pessoas jurídicas que a API não traz: as de 2003 e as de 2026 a partir de julho, fora do pacote.

Exemplos, em reais:

| Município e ano | Física | Jurídica | Sem documento |
| --- | --- | --- | --- |
| Marabá, 2025 | 11.153,77 | 358.096.206,95 | 0 |
| Curionópolis, 2024 | 43.803,15 | 74.164.331,61 | 0 |
| Parauapebas, 2004 | sem linha | 30.232.388,87 | 18.761.146,35 |

## Respostas sem o filtro

24 consultas de `agregacoes` (19 em JSON e 5 em CSV) foram feitas na versão anterior e na nova, com o mesmo pacote. As respostas são iguais; a única mudança é o campo `tipo_titular`, nulo, em `filtros` do JSON.

## O que não foi verificado

- Nenhum número foi comparado com a página ou com a API da `obcefem_api` no ar; só o código dela foi lido.
- O tipo que a ANM declara não foi conferido com a Receita Federal.

## Acréscimo de 30/12/2026: vale o tipo que a ANM declara

O mantenedor decidiu que o filtro segue a coluna `Tipo_PF_PJ`, e não mais o CPF/CNPJ (RN-CFE-18). A coleta grava o tipo em `titular_tipo`; num pacote sem esse campo, a API continua usando o documento.

A conversão do arquivo de arrecadação, a mesma edição deste registro, foi comparada com a soma direta da coluna, nos 12 municípios: 5.653 linhas, nenhuma sem tipo, e os 191 pares de município, ano e tipo iguais, com tolerância de R$ 0,05 pelo arredondamento mensal. Parauapebas em 2004 passa a somar R$ 48.993.535,22 em pessoa jurídica.

**Não verificado:** não foi encontrada documentação da ANM que defina a coluna; a leitura vem do próprio arquivo. O novo valor só aparece em produção depois de uma nova coleta da CFEM.
