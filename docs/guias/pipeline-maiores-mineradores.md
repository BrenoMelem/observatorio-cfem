# Pipeline dos maiores mineradores

Como sai o valor por habitante do grupo dos municípios que mais recebem CFEM, para comparar com Parauapebas, Canaã dos Carajás e a RI Carajás (RN-TER-09, RN-IND-10, RN-MOD-18). O padrão das coletas está em [padrao-de-pipeline-de-fonte.md](padrao-de-pipeline-de-fonte.md). Os resultados da primeira execução estão no [registro de 28/12/2026](../registros/maiores-mineradores-2026-12-28.md).

## O que publica

Cinco indicadores anuais, em `BRL nominal por habitante`, com `nivel_territorial` = `grupo`, `grupo` = `maiores_mineradores` e `municipios_na_media` = 10:

| Indicador | Anos possíveis |
| --- | --- |
| `pib_per_capita_maiores_mineradores` | desde 2010 (2010 sai ausente, sem população) |
| `investimento_pago_por_habitante_maiores_mineradores` | desde 2013 |
| `despesa_funcao_empenhada_por_habitante_maiores_mineradores`, `despesa_funcao_liquidada_por_habitante_maiores_mineradores`, `despesa_funcao_paga_por_habitante_maiores_mineradores` | desde 2013, por função, subfunção e total |

- Cada valor é a soma dos 10 municípios dividida pela soma da população deles, com a população do IBGE (RN-IND-12), e não a média das razões.
- Os municípios não são publicados um a um. A parcela de cada um está em `partes`, no relatório de qualidade.
- Ano sem algum dos 10 sai `ausente`, com o nome no `aviso`. Função sem linha conta como zero nas condições da RI (RN-MOD-10); subfunção sem linha é falta. O zero foi decidido em 28/12/2026; o ano ausente é escolha a confirmar ([pendências](../regras-de-negocio/pendencias.md), seção 4).

## O grupo

`data/maiores-mineradores.json` guarda o ano, os 10 municípios, quanto cada um recebeu e o SHA-256 do arquivo da ANM. São os que mais receberam CFEM como `Produtor` no último ano com os 12 meses, sem Parauapebas e Canaã dos Carajás.

A cada coleta, o ranking é refeito com a distribuição mais recente da ANM. Se o ano ou algum município mudou, a coleta reprova, diz quem entra e quem sai, e o pacote anterior continua. É de propósito: trocar o grupo muda a série inteira e pede revisão.

**Quando mudar**, regrave a lista e a referência da população, confira o `git diff`, troque os nomes e o ano no `metodo` e os códigos em `municipios_comparacao` dos cinco indicadores em `data/indicadores.json` (um teste compara os dois arquivos) e abra o PR:

```
uv run --project backend --extra coleta python -m observatorio.referencias_mineradores --distribuicao distribuicao.csv.gz --fonte "Release anm-AAAA-MM-DD-HHMM"
```

**Todo ano, depois da estimativa da população (fim de agosto):** rode o mesmo comando para capturar o ano novo da referência. Sem ela, o ano fica sem valor e o workflow abre uma issue.

## A cadeia

| Etapa | O que faz | Onde está |
| --- | --- | --- |
| Fonte | Consulta o SIDRA, o FTP do IBGE e o SICONFI para os 10 municípios, com os leitores do PIB, da população e do SICONFI | `fontes/maiores_mineradores.py` |
| Validação | As regras de cada fonte: PIB contra a base do IBGE, população com trava contra a tabela oficial, despesa e investimento com conferência informativa contra o RREO e a MSC | `validacao/maiores_mineradores.py` |
| Cálculo | A conta da RI, com os municípios do grupo | `publicacao/maiores_mineradores.py`, `publicacao/contas_prontas.py` |
| Publicação e montagem | Pacote parcial próprio; a montagem só o junta aos demais | `publicacao/` |
| API | Dimensão `economica` | `api/` |

A coleta é separada das do PIB, da população e do SICONFI para não alterar os pacotes delas nem repetir a coleta longa do SICONFI. Sem este parcial, o pacote monta sem os cinco indicadores.

## Rodar

```
uv run --project backend --extra coleta python -m observatorio.coleta maiores-mineradores --distribuicao-anm distribuicao.csv.gz [--somente-se-mudou]
```

São cerca de 750 consultas. Com `--somente-se-mudou`, termina em `sem_mudanca`, antes das consultas das finanças, quando o grupo, as edições do IBGE, a referência e as entregas do SICONFI são os do pacote publicado.

## Agenda

`coletar-maiores-mineradores.yml` roda no dia 25 de cada mês, às 07:30 UTC, depois do SICONFI, do PIB e da população, e aceita disparo manual com `forcar=true`. Publica a Release `fonte-maiores-mineradores-*`, com os brutos, e chama `publicar-pacote.yml`. Falha abre ou comenta uma issue. O agendamento só vale a partir da `main`.

## Limites conhecidos

- A lista é a dos maiores de 2024 aplicada a toda a série: não diz quem eram os maiores em 2013.
- Marabá está no grupo e na RI, e os dois não são conjuntos separados.
- O grupo pesa os municípios pela população: Marabá, o mais populoso, puxa o resultado.
- Uma retificação no SICONFI entre as duas coletas pode deixar Marabá, por alguns dias, com valor diferente aqui e na RI.
