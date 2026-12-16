---
name: cfem-indicadores-economicos
description: Valida e publica indicadores econômicos do Observatório CFEM. Use para retomar o PIB, PIB per capita e VAB do IBGE ou conciliar as séries fiscais com as planilhas do projeto.
---

# Indicadores econômicos do Observatório CFEM

1. Abra a memória `01_PROJETOS/observatorio-cfem/MEMORY.md` no vault `agents-brain`. Confira o SHA atual da `develop`, a Release consolidada mais recente da família `pacote-*` e as parciais de origem do manifesto. Siga o fluxo de branch e PR do `AGENTS.md`.
2. Para o PIB, siga [o guia da coleta](../../../docs/guias/pipeline-pib.md) e a decisão sobre [a edição do IBGE](../../../docs/registros/fontes-dinamica-economica-2026-12-09.md#população-e-pib-per-capita). O SIDRA 5938 entrega PIB nominal em mil reais. O TXT do IBGE entrega PIB per capita em reais por habitante. Registre edição, unidade, SHA-256, período, códigos IBGE e cobertura. Confira os valores pelas chaves município e ano, preservando centavos, zeros e lacunas.
3. Preserve a referência populacional de cada edição. O ponto de 2023 usa a relação enviada ao TCU em 2023, derivada do Censo 2022 com limites atualizados. A base do PIB per capita fornece o valor oficial e o PIB. Para publicar população, recorra à fonte populacional oficial correspondente.
4. Para conciliar despesa com planilhas, fixe edição da MSC, mês de referência, municípios, estágio, origem do recurso e unidade. Compare somas em reais ao centavo antes de calcular percentuais. As abas R$/hab dependem da população específica do recorte.
5. Rode a coleta e a validação em um diretório isolado. Na API, confira cobertura, unidade, edição, ressalvas e igualdade entre JSON e CSV. Registre separadamente o estado da branch, o resultado da Release parcial e consolidada e o ambiente de API que foi efetivamente consultado.
6. Atualize a memória do projeto com fontes, evidências, links e pendências. Se houver planilha ou apresentação, use o mesmo corte da API e identifique o pacote que sustenta cada número.
