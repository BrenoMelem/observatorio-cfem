# Rota de agregação da CFEM: decisões e conferência com dado real (24/12/2026)

Rota `GET /api/v1/agregacoes/{indicador}` (D1, D2, D4 e D9 do [plano das páginas da CFEM](../adr/plano-paginas-cfem.md)). Guia: [agregacoes-cfem.md](../guias/agregacoes-cfem.md).

## Decisões do mantenedor nesta data

- **Município com meses ausentes:** entra na soma da RI, com aviso de quais são e de quantos meses faltam.
- **Ano em aberto:** os meses disponíveis são somados, com a marca de parcial e o estado provisório.

As duas estão na RN-CFE-05 (exceção de 24/12/2026).

## Conferência

Pacote local com a arrecadação da Release `anm-2026-12-24-1529` e pacote de teste do workflow da D4 (os mesmos dados):

- **Conta independente:** as somas da rota são iguais, ao centavo, às feitas direto nos arquivos do pacote, por ano, ano e município, ano e titular (janeiro a junho), ano e substância, e ano e categoria da estimativa.
- **CFEM recebida:** conferida com um pacote local de 23/12/2026, porque ela ainda não está no pacote publicado. 2025 soma R$ 1.556.820.292,64, 3 centavos abaixo da soma sem arredondamento mensal citada em RN-CFE-10.

| Consulta | Resultado |
| --- | --- |
| Total da RI em 2024 | R$ 2.883.363.983,99 |
| Total da RI em 2026, de janeiro a junho | R$ 1.333.228.336,18, parcial e provisório |
| Peso de Parauapebas e Canaã na RI, janeiro a junho de 2026 | 78,3774% |
| Peso das duas no total estimado do Pará em 2025 | 76,0694% |

## Escolhas de implementação, a revisar

- **CFEM recebida em 2013, 2018 e 2019:** ficam fora da soma, porque a decisão de 23/12/2026 deixa sem total anual o ano com mês ausente no arquivo inteiro. A decisão de 24/12/2026 foi sobre a arrecadação.
- **Categoria obrigatória:** na CFEM recebida e na estimativa, a consulta precisa filtrar ou agrupar por categoria, para não somar partes que se sobrepõem.
- **Participação:** sai em percentual, com 4 casas.

## O que continua pendente

- As médias do Pará e do Brasil (D3).
- O uso da rota no portal (F28), com a pessoa do front-end.
