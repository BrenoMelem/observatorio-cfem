"""Inventário das rotas da API, com o caminho do contrato e um pedido de exemplo de cada uma."""

# (caminho no OpenAPI, URL de exemplo)
JSON = (
    ("/saude", "/saude"),
    ("/api/v1/indicadores/status", "/api/v1/indicadores/status"),
    ("/api/v1/indicadores/valor-real", "/api/v1/indicadores/valor-real"),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/social"),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/economica"),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/economica?periodicidade=anual"),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/ambiental"),
    ("/api/v1/dimensoes/{dimensao}", "/api/v1/dimensoes/institucional"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_arrecadada"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_recebida?agrupar=categoria"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_estimada?agrupar=categoria"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_estimada_regra_atual?agrupar=categoria"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_arrecadada?agrupar=titular"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_autuada?agrupar=municipio"),
    ("/api/v1/agregacoes/{indicador}", "/api/v1/agregacoes/cfem_autuada?agrupar=titular"),
    ("/api/v1/resumos/{indicador}", "/api/v1/resumos/cfem_arrecadada"),
    ("/api/v1/resumos/{indicador}", "/api/v1/resumos/despesa_funcao_paga?categoria=total"),
)
CSV = (
    "/api/v1/dimensoes/social.csv",
    "/api/v1/dimensoes/economica.csv",
    "/api/v1/dimensoes/ambiental.csv",
    "/api/v1/dimensoes/institucional.csv",
    "/api/v1/agregacoes/cfem_arrecadada.csv",
    "/api/v1/agregacoes/cfem_recebida.csv?agrupar=categoria",
    "/api/v1/agregacoes/cfem_autuada.csv?agrupar=municipio",
    "/api/v1/resumos/pib.csv",
)
TODAS = (*(url for _, url in JSON), *CSV)
