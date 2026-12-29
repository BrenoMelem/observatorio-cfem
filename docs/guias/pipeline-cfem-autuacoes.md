# Pipeline das autuações da CFEM: do arquivo da ANM à API

Como rodar os indicadores das autuações (RN-CFE-13 a RN-CFE-18, decisões do mantenedor de 25/12/2026). É uma fonte
própria. O padrão das fontes está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md); o que cada
execução encontrou fica em [registros/](../registros/).

**Autuação é cobrança, não receita (RN-CFE-17).** O valor não é pago nem devido, a ANM pode alterá-lo ou cancelar a
autuação, e ele nunca se soma à CFEM arrecadada nem à recebida.

## O que é publicado

| Indicador | O que traz |
| --- | --- |
| `cfem_autuacao` | uma linha por autuação nos 12 municípios: valor, processo de cobrança, auto, processo minerário, substância, titular e, quando há, ano e mês de publicação |
| `cfem_autuada` | a soma do ano por município e na RI (`nivel_territorial` = `RI`) |
| `cfem_autuada_media` | a média do ano por município da RI, do Pará e do Brasil, nas quatro variantes da RN-CFE-27 (campo `categoria`) |

- **Ano:** o do número do processo de cobrança, de 1990 ao ano da coleta (RN-CFE-14 e RN-CFE-16, exceções). Processo
  sem ano válido (8888, 9999) fica fora e vai para o relatório.
- **Ano da coleta:** sai como `provisório`, porque a ANM ainda inclui autuações.
- **Ausência (RN-MOD-10):** ano ou município sem autuação no arquivo não tem linha. Não é zero nem falha.
- **Município (RN-TER-06):** o arquivo só traz o nome; ele é comparado sem acento, junto com a UF. O relatório lista
  todos os nomes do Pará, para achar uma grafia nova.
- **Titular (RN-CFE-18):** nome e CPF/CNPJ como a ANM os publica; o CPF já vem mascarado.
- **Centavos (RN-CFE-11):** o arquivo tem até 4 casas. A série é somada com todas e arredondada no fim, então pode
  diferir em centavos da soma das linhas de `cfem_autuacao`.

## Conferência

Não há referência externa (RN-VPU-07): tudo sai com `conferencia` = `sem referência`. A consulta da ANM por processo
só mostra a dívida em aberto, que muda com pagamento e inscrição em dívida ativa.

Reprovam o lote: coluna ou valor fora do formato (RN-VPU-04), linha idêntica (RN-VPU-11), autuação repetida na RI ou
nenhuma autuação na RI. A série pode diminuir (RN-CFE-15).

## Como rodar

Da raiz, com o arquivo da Release `anm-*` mais recente:

```bash
TAG=$(gh release list --limit 100 --json tagName --jq '[.[].tagName | select(startswith("anm-"))][0]')
gh release download "$TAG" --pattern autuacao.csv.gz --dir tmp/anm --clobber
OBS_DATA_DIR=tmp/obs OBS_PUBLICADO_DIR=tmp/obs/publicado \
uv run --project backend python -m observatorio.coleta cfem-autuacoes \
  --arquivo tmp/anm/autuacao.csv.gz \
  --origem "https://github.com/BrenoMelem/observatorio-cfem/releases/download/$TAG/autuacao.csv.gz"
```

Com `--somente-se-mudou`, termina em `sem_mudanca` se o arquivo é o do pacote publicado.

- **Consulta:** `/api/v1/dimensoes/economica?indicador=cfem_autuacao` (e `.csv`).
- **Total, participação e ranking por município, substância e titular:** `/api/v1/agregacoes/cfem_autuada`
  ([agregacoes-cfem.md](agregacoes-cfem.md#autuações)).

## No GitHub Actions

`coletar-cfem-autuacoes.yml` é chamado por `arquivar-anm.yml` quando a autuação muda, e roda à mão com `forcar`. O lote
aprovado vira a Release `fonte-cfem-autuacoes-*`, e `publicar-pacote.yml` monta o pacote. Falha abre ou comenta a
issue "Coleta das autuações da CFEM falhou".
