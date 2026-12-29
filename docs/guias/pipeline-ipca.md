# Pipeline do IPCA: do índice ao valor real

Como rodar a coleta do IPCA e como ele vira o valor real dos indicadores em reais (RN-MOD-24, RN-MOD-28). O padrão que cada fonte segue está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md). As medições e as alternativas descartadas estão no [registro de 28/12/2026](../registros/valor-real-ipca-2026-12-28.md).

## O que é publicado

- **`ipca`**: o número-índice mensal do Brasil (dezembro de 1993 = 100), desde janeiro de 2003, nível `pais`. É o único dado gravado.
- **`<indicador>_real`**: a versão real de cada indicador em reais nominais. O pacote traz só a descrição; a API calcula o valor na consulta.

## A cadeia

```
IBGE (SIDRA 1737) e Banco Central (SGS 433) → fontes/ipca.py → validacao/ipca.py → publicacao/ → montagem → api/
```

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Baixa o número-índice (variável 2266) e a variação mensal do Banco Central, sem chave, e guarda os dois brutos com URL e SHA-256. Nome, unidade ou formato novo falha (RN-VPU-04) | `backend/src/observatorio/fontes/ipca.py` |
| Validação | Refaz a variação de cada mês a partir do índice e exige que seja igual à do Banco Central em duas casas (RN-VPU-07, trava). Mês divergente ou lacuna reprova o lote; mês final sem referência espera a próxima coleta | `backend/src/observatorio/validacao/ipca.py` |
| Montagem | Se há parcial do IPCA, grava no manifesto do pacote a data-base e a definição de cada `*_real`. Sem ele, o pacote sai como antes, só com os nominais | `backend/src/observatorio/publicacao/valor_real.py` |
| API | Corrige na consulta, em `dimensoes`, `agregacoes` e `resumos`, e lista os pares em `indicadores/valor-real` | `backend/src/observatorio/api/services/valor_real.py` |

## Como o valor é corrigido

`valor real = valor nominal × índice da data-base ÷ índice do período`

- **Mês:** o índice do próprio mês. **Ano:** a média dos 12 índices do ano.
- **Data-base:** dezembro do último ano com os 12 meses. Troca sozinha quando sai o IPCA de dezembro, e todos os valores mudam com ela.
- **Arredondamento:** ao centavo, só no fim da conta (RN-CFE-11).
- **Sem índice no período:** o valor sai ausente, com o motivo no `aviso`.

## Quem tem versão real

Quem decide é a unidade no manifesto: começa com `BRL` e é `nominal`. **Um indicador novo em reais ganha a versão real sem mudar código**, mesmo antes de ter dados. Percentual, índice, posição, contagem e preço em dólar ficam fora. As médias `*_acumulada` e `*_periodo` também, porque já somam vários períodos numa linha.

## Rodar

Da raiz do repositório:

```
uv run --project backend --extra coleta python -m observatorio.coleta ipca
uv run --project backend --extra coleta python -m observatorio.coleta ipca --somente-se-mudou
```

Com `--somente-se-mudou`, termina em `sem_mudanca` se os meses conferidos são os do pacote publicado. O relatório fica em `output/observatorio/qualidade/ipca-*.json` e os brutos em `output/observatorio/bruto/ipca/`.

## Agenda

`coletar-ipca.yml` tenta uma vez por dia nos dias 8 a 16 de cada mês, às 15:00 UTC, três horas depois do horário de divulgação do IBGE. O lote aprovado vai para uma Release `fonte-ipca-*` e chama `publicar-pacote.yml`. No dia 16, se o mês anterior ainda não saiu, abre uma issue. Só vale a partir da `main`.

## Limites conhecidos

- O Banco Central republica o IPCA do IBGE. A conferência pega erro de leitura ou de transcrição, não de apuração.
- O nível da série (dezembro de 1993 = 100) não é conferido. Ele não muda o valor real, que é uma razão entre dois índices.
- É a inflação do Brasil, não a da região.
