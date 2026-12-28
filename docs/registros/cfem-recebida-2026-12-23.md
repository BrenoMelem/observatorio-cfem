# CFEM recebida: capturas da ANM, execução com todos os anos e teste do workflow (23/12/2026)

Continua [cfem-recebida-2026-12-20.md](cfem-recebida-2026-12-20.md). Guia: [pipeline-cfem-recebida.md](../guias/pipeline-cfem-recebida.md).

## Decisões do mantenedor (23/12/2026)

As quatro eram "escolhas a revisar" do PR. O mantenedor pediu antes uma comparação com o `obcefem_api` (commit `57c592d`, lido em 23/12/2026). Esse projeto não usa o arquivo de distribuição da ANM (a estimativa sai do arrecadado vezes o percentual da lei), não confere com a página da ANM e, no histórico, bloqueia a geração quando falta um mês.

| Ponto | Decisão |
| --- | --- |
| 2007 | Fica fora: o arquivo fica 7% abaixo da página nacional, e a série do `produtor` começa em 2008. A estimativa pela lei (`cfem_estimada`, RN-CFE-26) cobre 2007 |
| Célula da página da ANM sem observação no arquivo | Vai para o relatório de qualidade, sem reprovar o lote; o município e mês fica ausente (RN-CFE-07). Na captura de 23/12/2026 não houve nenhum caso |
| Meses que faltam no arquivo inteiro (junho de 2013, março e maio de 2018, setembro de 2019) | Ficam ausentes, o ano fica sem total anual, e as limitações do manifesto listam os meses. O resto do ano é publicado |

## Captura das páginas (23/12/2026)

- **Comando:** `observatorio.referencias` com `--distribuicao-mensal` e `--distribuicao-nacional` (guia, passo 1), num computador no Brasil.
- **Resultado:** páginas do Pará de 2008 a 2026 e a página nacional; 1.190 células novas, nenhum valor alterado.
- **Falha corrigida:** a primeira tentativa falhou em 2018. A página lista Palestina do Pará com todas as células vazias, inclusive o total, e o leitor exigia que a soma dos meses fechasse com o total. A linha toda vazia passou a ser aceita (commit `fix(referencias): aceita linha toda vazia na página da ANM`), com teste.

## Execução com o arquivo real (23/12/2026)

- **Entrada:** `distribuicao.csv.gz` da Release `anm-2026-12-23-1114`.
- **Resultado:** lote aprovado; 2.348.356 linhas lidas, nenhuma duplicata.
  - **Publicadas:** 1.172 do `produtor` e 106 do `afetado`.
  - **Fora:** 63 do `produtor`, todas com o motivo "sem referência: ano sem captura da página da ANM" (2007).
  - **Aguardando volume:** 6 meses de 2026.
- **Controle nacional:** 17 anos (2008 a 2024; 2025 fica fora do controle). 2008 tem diferença zero, e a maior diferença é a de 2024, de 0,024%.

## Teste do workflow (branch temporária `teste/cfem-recebida`, 23/12/2026)

- **Primeira rodada (run 51410303061):** sucesso.
  - **Coleta:** os mesmos números da execução local.
  - **Pacote:** `publicar-pacote.yml` montou um pacote de 50 indicadores, contra 49 no anterior (`pacote-2026-12-22-1857`). Entrou a `cfem_recebida` e nenhum foi perdido.
- **Segunda rodada (run 51430787851, commit vazio):** terminou em `sem_mudanca`, com o job `publicar` pulado.
- **Limpeza:**
  - as Releases `pacote-2026-12-23-1846` e `fonte-cfem-recebida-2026-12-23-1845` foram apagadas com as tags, e a branch temporária também;
  - as Releases, a Latest (`anm-2026-12-23-1114`), as tags e as issues abertas ficaram iguais ao estado guardado antes do teste.

## O que não foi verificado

- **Correção de 24/12/2026:** o `actionlint` 1.7.12 está instalado; rodado nesta data, não apontou erro nos workflows da cadeia.
- A categoria `afetado` continua sem conferência externa.

## O que continua pendente

- A primeira execução na `main` depois do merge. O push das referências na `main` dispara o workflow.
