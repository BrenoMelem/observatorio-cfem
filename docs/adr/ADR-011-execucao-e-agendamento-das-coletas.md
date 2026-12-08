# ADR-011 — Execução e agendamento das coletas

**Status:** aceito pelo mantenedor em 13/11/2026
**Data:** 13/11/2026
**Área:** Dados e coleta
**Depende de:** ADR-008, ADR-009

## Contexto

Com as camadas guardadas em arquivos e o pacote publicado acompanhando a implantação (ADR-009), falta decidir onde e quando rodam as coletas que geram esse pacote, e como uma falha vira issue. É a decisão 5 do mapa e faz parte do item PB-01 do [Product Backlog](../produto/backlog.md).

Restrições que pesam:

- Cada fonte tem agenda própria: mensal para CAGED, veículos, commodities e CFEM; anual para Censo, PIB, SICONFI, INEP, MapBiomas e SEEG (RN-TMP-02). O ano mais recente é descoberto em tempo de execução (RN-TMP-01).
- Se o lote falhar na validação, fica o último dado bom e abre-se uma issue (RN-VPU-01, RN-VPU-03); cada execução gera um relatório de qualidade (RN-VPU-06).
- A coleta fica fora do ciclo da requisição: a API só lê o pacote publicado (RN-ENT-01, ADR-009).
- O arquivamento das versões da ANM já roda no GitHub Actions a cada 4 horas (RN-TMP-18, `.github/workflows/arquivar-anm.yml`); a `obcefem_api` gera os dados dela por GitHub Actions todo dia (README da `obcefem_api`, lido em 11/11/2026).
- As escolhas devem funcionar em plano gratuito; equipe de 1 a 2 pessoas (restrições do mantenedor de 11/11/2026). O repositório é público (conferido em 13/11/2026).

## Alternativas consideradas

1. **GitHub Actions agendado, por fonte ou grupo de agenda.** Cada execução coleta, valida e, se passar, gera o pacote novo; se falhar, abre a issue. Vantagem: já é usado aqui e na `obcefem_api`, a issue nasce no mesmo lugar e os segredos ficam no GitHub. Custo: os limites de tempo e de disco do executor não foram conferidos em 13/11/2026; o arquivamento da ANM, com arquivos de centenas de MB, já cabe neles.
2. **Agendador dentro do servidor da API.** Recusada: exige servidor sempre ligado com disco durável, o que conflita com o pacote imutável do ADR-009 e com o plano gratuito.
3. **Agendador da plataforma de hospedagem.** Recusada: prende a coleta à hospedagem, ainda não decidida (decisão 6), e a abertura de issue exigiria um token à parte.

## Decisão

As coletas rodam em GitHub Actions agendado, por fonte ou grupo de agenda. A falha de uma coleta ou da validação abre uma issue.

Motivo: é o que a equipe já opera no arquivamento da ANM e na `obcefem_api`, e não cria dependência com a hospedagem.

Fica de fora: como o pacote novo chega à implantação (decisão 6) e quais fontes têm as versões brutas arquivadas em Release. Este último ponto segue as regras em vigor (RN-TMP-18, RN-FNT-05, RN-FNT-14, RN-FON-15: ANM, Pink Sheet e SEEG; IBGE, SICONFI e FRED não, por enquanto) e só muda por decisão sobre a regra.

## Consequências

- Destrava a decisão 6 (hospedagem e segredos).
- Os segredos das fontes (chave do FRED, credencial do Google Cloud) passam a ser necessários no GitHub; onde e como ficam é parte da decisão 6.
- Antes de implementar a primeira coleta de produção, conferir na documentação oficial os limites de tempo, disco e agendamento do GitHub Actions e anotar a data.
- Rever se uma coleta deixar de caber nos limites do executor ou se o repositório deixar de ser público.
- Voltar atrás custa pouco: os coletores são programas Python comuns, que rodam em qualquer agendador.

## Nota de 19/11/2026

O [ADR-015](ADR-015-hospedagem-provisoria-e-segredos.md) fixou, como provisório, que o pacote novo sai do GitHub Actions como Release do GitHub e que os segredos das fontes ficam nos Secrets do GitHub (coletas) e num `.env` fora do Git (máquina local). Como o pacote chega à produção fica para o ADR do serviço da AWS.

## Nota de 25/11/2026

Primeira coleta de produção agendada: `.github/workflows/coletar-cfem.yml` (arrecadação da CFEM; ver o [guia](../guias/pipeline-cfem.md)). Como pedem as consequências acima, os limites do GitHub Actions foram conferidos na documentação oficial em 25/11/2026:

- **Tempo:** até 6 horas por job e 35 dias por execução de workflow ([Limits](https://docs.github.com/en/actions/reference/limits)).
- **Executor `ubuntu-latest` em repositório público:** 4 CPUs, 16 GB de memória e 14 GB de disco, sem custo ([GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)).
- **Agendamento:** intervalo mínimo de 5 minutos; a execução pode atrasar ou ser descartada em momentos de carga alta; roda só na branch padrão; num repositório público, o agendamento é desligado após 60 dias sem atividade no repositório ([Events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), seção `schedule`).
- **Encadeamento:** eventos criados com o `GITHUB_TOKEN`, como a Release do arquivamento da ANM, não iniciam outros workflows, exceto `workflow_dispatch` e `repository_dispatch` (mesma página). Por isso a coleta é agendada uma vez por dia e só trabalha quando há edição nova.

A coleta da CFEM com o arquivo de 25/11/2026 (310 MB descompactado) levou menos de um minuto numa máquina local, bem abaixo desses limites. A seção `schedule` foi lida por um resumo da página, não na íntegra; convém conferi-la de novo na próxima revisão. A decisão não muda.

Segundo workflow, também de 25/11/2026: `.github/workflows/atualizar-referencias-anm.yml` captura uma vez por mês as tabelas oficiais da ANM que servem de referência à validação e, quando algo muda, abre um PR para revisão em vez de aplicar a mudança (decisão do mantenedor de 25/11/2026). São 45 requisições por mês ao servidor da ANM, uma por vez.

Terceiro workflow, também de 25/11/2026: `.github/workflows/coletar-siconfi.yml` coleta a despesa por função do SICONFI no dia 5 de cada mês e só trabalha quando o extrato de entregas mudou (RN-TMP-02, exceção de 25/11/2026; [guia](../guias/pipeline-siconfi.md)). Decisão de implementação do mantenedor nesta data: o bruto da API (respostas da DCA, do RREO, da MSC e do extrato) vai como anexo `siconfi-bruto.tar.gz` da Release do pacote, o que aplica ao SICONFI a exceção de 25/11/2026 da RN-TMP-18 e muda o "SICONFI não, por enquanto" do parágrafo "Fica de fora" acima. Também de 25/11/2026, decisão do mantenedor: um workflow por fonte (`coletar-cfem.yml`, `coletar-siconfi.yml`), cada um partindo só do pacote parcial anterior da própria fonte (Release `fonte-*`), e um workflow geral, `.github/workflows/publicar-pacote.yml`, que monta o pacote servido pela API (Release `pacote-*`) a partir do último parcial de cada fonte. O geral é chamado por `workflow_call` ao fim de uma coleta aprovada, não por evento de Release (que o `GITHUB_TOKEN` não dispara), e também roda à mão. Isso substitui o encadeamento provisório (todas as coletas partindo do pacote mais recente e dividindo o grupo `publicar-pacote`). A decisão não muda.

## Nota de 26/11/2026

Os workflows por fonte e o geral (`publicar-pacote.yml`) entraram na `develop` em 26/11/2026 (PR #54). Como o agendamento e o disparo manual só valem na branch padrão, eles só funcionam quando chegarem à `main`. Até lá não há Release `fonte-*` nem `pacote-*`: a única Release de pacote é `pacote-cfem-2026-11-25-1253`, criada pela versão anterior de `coletar-cfem.yml`, que está na `main`. Ver [pipeline-cfem-2026-11-26.md](../registros/pipeline-cfem-2026-11-26.md).

## Nota de 05/12/2026

O encadeamento do arquivamento da ANM com a coleta da CFEM passou a ser por `workflow_call`, o mesmo mecanismo já usado entre cada coleta e `publicar-pacote.yml`: `arquivar-anm.yml` chama `coletar-cfem.yml` quando a arrecadação mudou, e a coleta perdeu o agendamento diário das 05:30 UTC (continua disparável à mão). A edição nova é validada e publicada logo depois de arquivada, e não até um dia depois. Na mesma alteração, o arquivamento dos CSV saiu do laboratório (`scripts/cfem/arquivar_anm.py`) para o produto (`python -m observatorio.arquivamento`), com o mesmo formato de manifesto; os documentos avulsos (`scripts/cfem/arquivar_documentos.py`) continuam no laboratório. A decisão não muda.

## Nota de 08/12/2026

A ANM Extra (`sistemas.anm.gov.br`), de onde `atualizar-referencias-anm.yml` captura as referências da validação da CFEM, não aceita conexão dos runners hospedados do GitHub: num workflow de teste, a conexão TCP não abriu em 135 s, enquanto `dadosabertos.anm.gov.br`, da mesma faixa de endereços, respondeu em 0,9 s; de um computador no Brasil, a ANM Extra respondeu em cerca de 1 s ([registro](../registros/workflows-e-referencias-2026-12-08.md)). As três execuções do workflow (05/12 e duas em 08/12/2026) falharam assim.

Decisão do mantenedor de 08/12/2026: por enquanto, a captura mensal é feita à mão num computador no Brasil, com o mesmo comando, e vai para revisão num PR como o que o workflow abriria ([guia](../guias/pipeline-cfem.md), seção "Captura fora do GitHub"); a primeira foi o PR #84. **Vamos precisar de um runner próprio** (self-hosted, numa máquina no Brasil) para essa captura voltar a ser automática; até lá, o workflow agendado falha todo dia 5 e comenta a issue #73, que fica aberta como lembrete. A escolha da máquina e de quem a mantém fica para o ADR de infraestrutura. As demais coletas não são afetadas: as fontes delas respondem aos runners do GitHub.

Na mesma data, uma revisão de execuções simultâneas (PR #83) fez quem escolhe a última Release ignorar rascunhos, porque `gh release create` com arquivos cria um rascunho enquanto sobe os arquivos, e fez a tag `fonte-*` ou `pacote-*` que já exista no mesmo minuto ganhar os segundos. O cancelamento de uma montagem que esperava na fila do grupo `publicar-pacote` não perde dado: a montagem que fica na fila lê o último parcial de cada fonte. A decisão não muda.
