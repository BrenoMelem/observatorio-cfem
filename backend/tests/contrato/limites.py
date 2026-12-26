"""Limites de tamanho e de latência da API (RN-ENT-03), num lugar só.

Aprovados pelo mantenedor em 26/12/2026, a partir das medições desse dia. Mudar um número aqui é mudar o
contrato.
"""

KIB = 1024
MIB = 1024 * KIB

# Tamanho.
MAX_LINHAS = 25_000
"""Linhas em `dados` numa resposta aceita. O maior indicador sozinho tem 17.294 linhas."""
MAX_BYTES_JSON = 25 * MIB
MAX_BYTES_CSV = 90 * MIB
"""O CSV repete método e limitações em cada linha (RN-ENT-05): o maior indicador mediu 53,2 MiB."""
MAX_BYTES_GZIP = 1 * MIB
MAX_BYTES_FRONT = 2 * MIB
"""Consultas que o front-end faz hoje: a maior mediu 1,3 MiB."""
MAX_BYTES_GZIP_FRONT = 100 * KIB
MAX_BYTES_STATUS = 256 * KIB
MAX_BYTES_ERRO = 2 * KIB

# Latência, em segundos: mediana de 5 chamadas com o pacote já lido, no processo (sem rede), com o volume de
# referência. Folga para o runner do CI, mais lento que o computador das medições.
MAX_S_SAUDE = 0.25
MAX_S_304 = 0.25
MAX_S_FRONT = 0.5
MAX_S_STATUS = 0.5
MAX_S_RECUSA = 0.5
"""Pedido grande demais: a recusa não pode montar a resposta antes."""
MAX_S_JSON = 3.0
MAX_S_CSV = 8.0
