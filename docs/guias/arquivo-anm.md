# Arquivo das versões da ANM

Guarda cada versão dos arquivos de CFEM da ANM (arrecadação, distribuição e autuação) e registra o que mudou entre uma versão e a seguinte (regra RN-TMP-18). A ANM pode republicar um arquivo com conteúdo diferente, sem aviso e sem histórico; só a versão mais recente fica disponível. O `Last-Modified` da ANM não prova mudança; vale o SHA-256.

## Como funciona

O fluxo `.github/workflows/arquivar-anm.yml` roda a cada 4 horas (às 00, 04, 08, 12, 16 e 20 UTC), e sob demanda (Actions > Arquivar arquivos da ANM > Run workflow). Agendamentos só rodam a partir da branch padrão do repositório. Desde 05/12/2026 o arquivamento dos CSV roda no produto (`python -m observatorio.arquivamento`, `backend/src/observatorio/fontes/arquivo_anm.py`), portado do laboratório com o mesmo formato de manifesto; os documentos avulsos (passo 5) continuam no laboratório.

1. Baixa a Release mais recente (`anm-AAAA-MM-DD-HHMM`; só a primeira, `anm-2026-11-09`, não tem hora), se houver, como versão anterior.
2. Baixa os 3 arquivos da ANM e calcula tamanho, SHA-256, linhas e o total do recorte dos 12 municípios por ano.
3. Se nenhuma impressão digital mudou desde a última entrada do manifesto, termina sem fazer nada.
4. Se algo mudou, cria a Release com os arquivos brutos (`.csv.gz`) e o relatório `diferencas.md`, e grava a nova entrada no manifesto.
5. Arquiva os documentos avulsos listados em `scripts/cfem/documentos.json` (Releases `doc-AAAA-MM-DD`). O endereço dos PDFs mensais não é previsível, então a inclusão de um documento novo é manual (`nome`, `url`, `descricao`).
6. Se a arrecadação mudou, chama a coleta da CFEM (`coletar-cfem.yml`, por `workflow_call`), que valida e publica a edição nova logo em seguida ([pipeline-cfem.md](pipeline-cfem.md)). Se a distribuição mudou, chama a coleta da CFEM recebida (`coletar-cfem-recebida.yml`, [pipeline-cfem-recebida.md](pipeline-cfem-recebida.md)). Se a autuação mudou, chama a coleta das autuações (`coletar-cfem-autuacoes.yml`, [pipeline-cfem-autuacoes.md](pipeline-cfem-autuacoes.md)).

## Como ler o relatório de diferenças

O `diferencas.md` conta, por arquivo, as linhas adicionadas, removidas e modificadas, e soma o valor no recorte dos 12 municípios por ano e município.

- **Modificada:** uma linha que sumiu e outra que apareceu, iguais em todas as colunas menos na do valor. A tabela mostra o valor antes, o valor depois e a diferença.
- **Adicionada e removida:** as demais. Uma linha que mudou em outra coluna (por exemplo, na data de criação) conta como uma removida e uma adicionada.
- As Releases anteriores a esta mudança (até `anm-2026-11-11-2233`) usam o formato antigo, em que toda linha modificada aparecia como uma removida e uma adicionada.

## Onde ficam as coisas

- **Arquivos brutos:** nas Releases deste repositório, não no Git.
- **Manifestos** (`manifesto.json` e `manifesto-documentos.json`): na branch de dados `arquivo-anm`, sem relação com a `main` nem com a `develop`. O fluxo grava nela; assim não há commit automático nas branches de trabalho.
- **Certificado:** a ANM não envia o certificado intermediário (Sectigo). `scripts/cfem/certificados/` o traz e a verificação TLS fica sempre ligada (ver o README da pasta); o produto o recebe pela variável `OBS_ANM_CA`.

## Rodar à mão

```bash
OBS_ANM_CA=scripts/cfem/certificados/sectigo-ov-r36.pem uv run --project backend python -m observatorio.arquivamento \
  --pasta ~/anm/novo --anterior ~/anm/anterior --manifesto ~/anm/manifesto.json
uv run python -m scripts.cfem.comparar_versoes_anm arrecadacao ANTIGO.csv NOVO.csv  # comparação avulsa, no laboratório
```

## O que não é arquivado

APIs (SICONFI, IBGE/SIDRA, FRED), por decisão do mantenedor de 08/11/2026; a frota da Senatran (sem endereço confirmado, RN-FNT-12); o dicionário de dados da ANM (o servidor derrubava a conexão em 08/11/2026).

## Dados pessoais

Os arquivos brutos têm CPF/CNPJ e nome de titulares. Este repositório é público; por decisão do mantenedor de 07/11/2026 privacidade não é requisito do projeto. O relatório de diferenças e os manifestos não trazem identificadores.
