# Recorte da distribuição da CFEM (ANM)

`distribuicao.csv` tem 11 linhas reais do `CFEM_Distribuicao.csv` da ANM (o mesmo arquivado como
`distribuicao.csv.gz` nas Releases `anm-*`), mais o cabeçalho, em latin-1 e com vírgula decimal, como no original.
Foi recortado à mão em 05/12/2026 para o teste da classificação de produtores e não produtores (RN-CFE-24,
05/12/2026):

- uma linha de UF (Maranhão), que a leitura tem de descartar;
- Marabá (1504208), 2020: Produtor e Afetado, com um valor que começa pela vírgula (`,0023…`);
- Bom Jesus do Tocantins (1501576), 2020: só Afetado (não produtor);
- Piçarra (1505635), 2024, e Parauapebas (1505536), 2023: só Produtor.

Os valores são parciais (poucas linhas por município e ano) e não servem como total.

## CFEM recebida (20/12/2026)

`distribuicao-recebida.csv` tem 29 linhas reais do mesmo arquivo, na edição da Release `anm-2026-12-19-1355`
(SHA-256 do CSV `eddfc728…204f`), mais o cabeçalho, em latin-1 e com vírgula decimal, sem alteração de byte.
Recortado em 20/12/2026 para o teste da CFEM recebida (RN-CFE-10, exceção de 20/12/2026):

- todas as linhas de Canaã dos Carajás (1502152) e de Parauapebas (1505536) do tipo `Produtor` em janeiro e
  fevereiro de 2024 (17 linhas), para conferir ao centavo com a página da ANM;
- todas as linhas do tipo `Afetado` de Parauapebas em março de 2020 (7 linhas, afetados por ferrovias);
- as duas linhas de Palestina do Pará (1505494) em janeiro de 2018, ambas com valor zero (`,0000…`): o mês sai
  como zero real (RN-CFE-07, exceção de 19/12/2026);
- a única linha de Piçarra (1505635) em 2022, no mês 1 (RN-CFE-08, exceção de 19/12/2026);
- uma linha de UF (Minas Gerais, modalidade `-`) e uma de Abaetetuba (1500107), fora do recorte da RI, que só
  entram nas contagens nacionais.

Os totais nacionais do recorte não são os do arquivo; os testes que precisam do controle nacional (RN-CFE-12) usam
um total sintético igual ao do recorte, marcado como sintético no teste.

`anm-extra-distribuicao-pa-2024.html` é um recorte da página `distribuicao_cfem_muni.aspx?ano=2024&uf=PA` da ANM
Extra capturada em 20/11/2026 (`tmp/anm-pagina/pa2024.html`, fora do Git): só a tabela, com o cabeçalho, as linhas
de Abaetetuba, Canaã dos Carajás e Parauapebas e o rodapé, como vieram. `anm-extra-distribuicao-brasil.html` é um
recorte da página `distribuicao_cfem.aspx` capturada no mesmo dia (`tmp/anm-pagina/dist.html`): só a tabela, com
as linhas dos anos 2026 (em aberto), 2025, 2024 e 2022 e de todos os seus meses. Nos dois recortes, o total de cada
linha é o da página, que soma os valores sem arredondar: pode diferir da soma das células em meio centavo por mês.
