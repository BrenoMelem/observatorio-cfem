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
