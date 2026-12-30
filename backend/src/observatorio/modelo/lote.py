"""Contratos entre fonte e validação: RN-FON-13/14 e RN-VPU-06."""

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from observatorio.modelo.maiores_mineradores import GrupoMineradores
from observatorio.modelo.observacao import Observacao


@dataclass(frozen=True)
class AcumuladoNacional:
    """Soma da arrecadação de janeiro ao `mes` na RI (`RI`), no Pará (15) ou no Brasil (1) e os municípios com registro nela.

    Também nos mineradores do Pará (`maiores_mineradores_para`, RN-TER-09), que só existem sem o foco.
    Base das médias por município (RN-CFE-27). Só conta linha com município identificado. Com `substancia`, a soma e
    os municípios são só os dela (RN-CFE-28).
    """

    territorio_id: str
    ano: int
    mes: int
    sem_foco: bool
    total: Decimal
    municipios: int
    substancia: str | None = None
    municipios_novos: tuple[str, ...] = ()


@dataclass(frozen=True)
class PosicaoNoRanking:
    """A posição de um município da RI pela arrecadação de janeiro ao `mes`, no Pará (15) ou no Brasil (1).

    Empate tem a mesma posição (1, 1, 3). `municipios` é quantos têm registro no período, isto é, o tamanho do ranking.
    """

    territorio_id: str
    municipio_id: str
    ano: int
    mes: int
    total: Decimal
    posicao: int
    municipios: int


@dataclass(frozen=True)
class Lote:
    """Um arquivo da ANM lido: observações do recorte e as contagens nacionais da validação (RN-VPU-02/06).

    Na CFEM recebida (arquivo de distribuição, RN-CFE-10), `registros_mensais` e `registros_municipais` não
    contam as linhas com valor zero (RN-CFE-07, exceção de 19/12/2026); `totais_produtor` é o total nacional
    do tipo `Produtor` por ano, para o controle de escala (RN-CFE-12); `linhas_zeradas` e
    `repeticoes_entre_remessas` (linhas iguais salvo o número da distribuição e a data de criação, que não
    são duplicatas, RN-VPU-11) só informam.

    Na arrecadação, `totais_por_uf` é a soma do arquivo nacional por UF e ano (chave `UF:ano`, arredondada ao
    centavo só no fim, RN-CFE-11), base dos totais do Pará da estimativa pela lei (RN-CFE-26, exceção de
    20/12/2026), e `detalhe` abre cada município e mês por substância agrupada e titular (D4 de 23/12/2026).
    `acumulados` são as bases das médias da RI, do Pará e do Brasil (RN-CFE-27), e `sem_municipio`, a soma por ano das
    linhas sem código de município válido, que ficam fora delas. `acumulados_substancia` é o mesmo por substância, só
    das que têm registro em algum município da RI. `municipios_no_periodo` conta os municípios distintos de vários anos:
    (território, sem foco, ano inicial, ano final, mês final) → quantos. `posicoes` é o ranking dos 12 no Pará e no
    Brasil. Os três trazem dezembro de cada ano e, no último ano do arquivo, todos os meses, porque só a validação sabe
    até que mês ele está fechado (RN-CFE-06).
    """

    observacoes: tuple[Observacao, ...]
    bruto: Path
    sha256: str
    coletado_em: str
    origem: str
    linhas_lidas: int
    linhas_recorte: int
    duplicatas: int
    registros_municipais: dict[str, int]
    registros_mensais: dict[str, int]
    totais_nacionais: dict[str, str]
    filtros: dict[str, object]
    totais_produtor: dict[str, str] = field(default_factory=dict)
    linhas_zeradas: int = 0
    repeticoes_entre_remessas: int = 0
    totais_por_uf: dict[str, str] = field(default_factory=dict)
    detalhe: tuple[Observacao, ...] = ()
    acumulados: tuple[AcumuladoNacional, ...] = ()
    sem_municipio: dict[str, str] = field(default_factory=dict)
    acumulados_substancia: tuple[AcumuladoNacional, ...] = ()
    municipios_no_periodo: dict[tuple[str, bool, int, int, int], int] = field(default_factory=dict)
    posicoes: tuple[PosicaoNoRanking, ...] = ()
    # Bases brutas de arrecadação para aplicar as frações antes de arredondar (RN-CFE-11, RN-CFE-26).
    totais_municipais_exatos: dict[tuple[str, int, int], Decimal] = field(default_factory=dict)
    totais_nacionais_exatos: dict[str, Decimal] = field(default_factory=dict)
    totais_por_uf_exatos: dict[str, Decimal] = field(default_factory=dict)


@dataclass(frozen=True)
class LoteAutuacoes:
    """O arquivo de autuações da ANM lido (RN-CFE-13): os eventos da RI e as bases da série e das médias.

    `eventos`: uma observação por autuação da RI, ao centavo. `somas`: (código do município ou `RI`, ano) → soma com
    todas as casas do arquivo (RN-CFE-11). `acumulados`: a soma do ano na RI, no Pará e no Brasil e os municípios
    com autuação nela, base das médias (RN-CFE-27), com `mes` = 12. `fora_sem_ano`: linhas do arquivo nacional cujo
    processo não traz um ano válido (códigos 8888 e 9999); `repetidas`: linhas idênticas (RN-VPU-11).
    """

    eventos: tuple[Observacao, ...]
    somas: dict[tuple[str, int], Decimal]
    acumulados: tuple[AcumuladoNacional, ...]
    sha256: str
    coletado_em: str
    origem: str
    linhas_lidas: int
    repetidas: tuple[str, ...]
    fora_sem_ano: tuple[str, ...]
    fora_sem_ano_ri: tuple[str, ...]
    municipios_pa: tuple[str, ...]


@dataclass(frozen=True)
class Resultado:
    """Saída de uma validação: o que pode ser publicado e o relatório do lote (RN-VPU-06)."""

    aprovado: bool
    observacoes: tuple[Observacao, ...]
    erros: tuple[str, ...]
    relatorio: dict[str, object]


@dataclass(frozen=True)
class LinhaReferencia:
    """Uma linha de uma publicação de referência do SICONFI, na ordem em que a API a devolve (RN-VPU-07)."""

    municipio_id: str
    ano: int
    estagio: str
    conta: str
    valor: Decimal


@dataclass(frozen=True)
class Entrega:
    """Uma entrega do extrato do SICONFI: o que o município declarou e quando (RN-TMP-04)."""

    municipio_id: str
    ano: int
    entregavel: str
    periodo: int | None
    instituicao: str
    status: str | None
    data_status: str


@dataclass(frozen=True)
class IdentificacaoCfem:
    """Como a CFEM aparece na MSC de um município e ano (RN-CFE-24, revisão de 28/11/2026).

    `situacao`: `identificado` (fontes próprias e de saldo cobrem ao menos 95% da receita de CFEM, ou gasta
    saldo de CFEM de outro ano), `receita_sem_despesa` (fonte própria, mas quase nada saiu dela), `parcial` (parte da
    receita numa fonte misturada), `nao_identificavel` (só em fonte misturada) ou `sem_cfem`. `fontes` são
    as fontes de recursos tratadas como da CFEM, sem o dígito do exercício (`708`, `9400000`).
    `receita_total` é toda a receita realizada da MSC; `mes_referencia`, o mês da MSC usada (RN-CFE-24,
    05/12/2026); `receitas_por_fonte`, fonte → (receita sem rendimentos, parte de CFEM), para o alerta de
    fonte típica da CFEM com receita de outra natureza.
    """

    municipio_id: str
    ano: int
    situacao: str
    fontes: tuple[str, ...]
    receita_cfem: Decimal
    cobertura: Decimal | None
    despesa_liquidada_cfem: Decimal
    totais_msc: dict[str, Decimal]
    funcoes_msc: dict[tuple[str, str], Decimal] = field(default_factory=dict)
    receita_total: Decimal = Decimal(0)
    mes_referencia: int = 12
    receitas_por_fonte: dict[str, tuple[Decimal, Decimal]] = field(default_factory=dict)


@dataclass(frozen=True)
class ReceitaDca:
    """Receita de CFEM declarada na DCA, Anexo I-C, receitas brutas realizadas, e as contas usadas."""

    valor: Decimal
    contas: tuple[str, ...]


@dataclass(frozen=True)
class MunicipioComparacao:
    """Um município do Pará num ano, para a comparação do gasto da CFEM (RN-CFE-24, decisão de 28/11/2026).

    `categorias`: (estágio, categoria) → (nome, total da MSC, parte com fonte CFEM). `totais_dca` e
    `funcoes_dca` vêm da DCA, Anexo I-E, e `receita_dca` do Anexo I-C, para a mesma conferência dos 12.
    `populacao` é a do cadastro do SICONFI que vem na DCA do ano; se faltar, a do ano mais próximo e depois
    a do cadastro de entes (exceções de 28/11/2026 e 05/12/2026 à RN-IND-12).
    """

    municipio_id: str
    nome: str
    ano: int
    populacao: int | None
    identificacao: IdentificacaoCfem
    categorias: dict[tuple[str, str], tuple[str, Decimal, Decimal]]
    totais_dca: dict[str, Decimal]
    funcoes_dca: dict[tuple[str, str], Decimal]
    receita_dca: ReceitaDca | None
    uf: str = "PA"


@dataclass(frozen=True)
class ReferenciaReceita:
    """Referência da conferência informativa da receita corrente, do ICMS e do investimento (RN-ENT-12).

    `origem` é `RREO Anexo 1`, `RREO Anexo 3`, `MSC de dezembro` ou, na CFEM declarada na DCA de 2013 a 2018, a CFEM
    recebida da ANM (RN-CFE-24, 28/12/2026).
    """

    valor: Decimal
    origem: str


@dataclass(frozen=True)
class LoteDespesa:
    """Despesa por função da DCA com as referências do mesmo município e exercício (RN-FNT-04).

    `observacoes` traz todas as linhas da DCA, ainda sem conferência; `rreo` as linhas do RREO Anexo 2
    do 6º bimestre (empenhada e liquidada); `msc` a despesa paga da MSC de dezembro, somada por função
    e subfunção (chave `FF.SSS`).

    A CFEM declarada pelo município (RN-CFE-24, revisão de 28/11/2026), de 2019 em diante: `cfem` traz a
    receita e a despesa com e sem fonte CFEM, ainda `provisório`; `identificacao_cfem` diz como a CFEM foi
    achada em cada município e ano, com os totais da MSC por estágio; `receita_dca_cfem` é a referência da
    receita (DCA, Anexo I-C). Desde 05/12/2026: `populacao_cfem` (população de cada município e ano, com os
    substitutos da RN-IND-12), `classes_anm` (`produtor`, `nao_produtor` ou `sem_registro_anm`, pela
    distribuição da ANM), `dicionario_cfem` (as contas reconhecidas como CFEM pela descrição, por ano) e
    `ano_corrente` (o ano ainda aberto, publicado como provisório); `comparacao_brasil`, os municípios de fora
    do Pará de um ciclo completo da coleta do Brasil, para as médias `_br`.

    Receita corrente, cota-parte do ICMS e investimento (RN-ENT-12, 05/12/2026): `receitas` traz os valores
    da DCA, Anexos I-C e I-D, ainda `provisório`; `referencias_receitas`, o RREO ou a MSC de cada município,
    ano e indicador; `ausencias_receitas`, o motivo de cada valor que a DCA não deu. Para o investimento como
    proporção da despesa (06/12/2026): `investimento_despesa`, o par (investimento pago, despesa paga total sem
    intraorçamentárias) da DCA, Anexo I-D, dos 12 desde 2013 e dos demais municípios do Pará desde 2019; e
    `investimento_brasil`, o mesmo par dos municípios de fora do Pará, de um ciclo completo da coleta do Brasil.

    Divisão do ICMS (RN-ENT-12, 19/12/2026): `icms_uf`, a cota-parte do ICMS dos demais municípios do Pará em
    cada ano encerrado desde 2013, ou o motivo de não haver valor; `municipios_uf`, os municípios do Pará no
    cadastro de entes do SICONFI (os 12 incluídos), para contar os que faltam.

    Impostos próprios (RN-IND-14, 26/12/2026): `impostos_uf`, o par (impostos, receita corrente bruta) dos demais
    municípios do Pará em cada ano encerrado desde 2013, ou o motivo de não haver valor.

    Mineradores do Pará (RN-TER-09, RN-IND-14, 28/12/2026): `receitas_mineradores`, os valores da DCA, Anexo I-C, dos
    membros do grupo de fora da RI, que só entram na soma do grupo; `ausencias_mineradores` e `avisos_mineradores`, o
    motivo de cada valor que a DCA, ou a MSC no caso da CFEM, não deu e a conta que faltou.
    """

    observacoes: tuple[Observacao, ...]
    rreo: tuple[LinhaReferencia, ...]
    msc: dict[tuple[str, int], dict[str, Decimal]]
    entregas: tuple[Entrega, ...]
    anos: tuple[int, ...]
    bruto: Path
    sha256: str
    coletado_em: str
    origem: str
    respostas: int
    linhas_lidas: int
    intraorcamentarias: int
    filtros: dict[str, object]
    cfem: tuple[Observacao, ...] = ()
    identificacao_cfem: dict[tuple[str, int], IdentificacaoCfem] = field(default_factory=dict)
    receita_dca_cfem: dict[tuple[str, int], ReceitaDca] = field(default_factory=dict)
    alertas_natureza: dict[tuple[str, int], tuple[str, ...]] = field(default_factory=dict)
    comparacao: dict[tuple[str, int], MunicipioComparacao] = field(default_factory=dict)
    populacao_cfem: dict[tuple[str, int], int] = field(default_factory=dict)
    classes_anm: dict[tuple[str, int], str] = field(default_factory=dict)
    dicionario_cfem: dict[str, object] = field(default_factory=dict)
    ano_corrente: int | None = None
    comparacao_brasil: dict[tuple[str, int], MunicipioComparacao] = field(default_factory=dict)
    receitas: tuple[Observacao, ...] = ()
    referencias_receitas: dict[tuple[str, int, str], ReferenciaReceita] = field(default_factory=dict)
    ausencias_receitas: dict[tuple[str, int, str], str] = field(default_factory=dict)
    investimento_despesa: dict[tuple[str, int], tuple[Decimal, Decimal]] = field(default_factory=dict)
    investimento_brasil: dict[tuple[str, int], tuple[Decimal, Decimal]] = field(default_factory=dict)
    icms_uf: dict[tuple[str, int], Decimal | str] = field(default_factory=dict)
    municipios_uf: tuple[str, ...] = ()
    impostos_uf: dict[tuple[str, int], tuple[Decimal, Decimal] | str] = field(default_factory=dict)
    receitas_mineradores: tuple[Observacao, ...] = ()
    ausencias_mineradores: dict[tuple[str, int, str], str] = field(default_factory=dict)
    avisos_mineradores: dict[tuple[str, int, str], str] = field(default_factory=dict)


@dataclass(frozen=True)
class LotePib:
    """PIB e VAB do SIDRA 5938 e PIB per capita da base 2010–2023, ainda `provisórios` (RN-FNT-02).

    Sem referência externa (exceção de RN-VPU-07 de 27/11/2026): `periodos` traz a data de modificação de
    cada ano no SIDRA, que mostra se há edição nova (RN-TMP-02). O PIB em mil reais da base 2010–2023 é
    usado apenas na conferência com o SIDRA, por ano e município; as chaves `15` e `1` são as somas de todos os
    municípios do Pará e do Brasil. `atividades` são as três de maior valor adicionado, da mesma base.
    """

    observacoes: tuple[Observacao, ...]
    periodos: dict[str, str]
    bruto: Path
    sha256: str
    coletado_em: str
    origem: str
    filtros: dict[str, object]
    pib_per_capita: tuple[Observacao, ...]
    atividades: tuple[Observacao, ...]
    pib_base_ibge: dict[tuple[str, int], Decimal]
    origem_per_capita: str
    sha256_per_capita: str


@dataclass(frozen=True)
class LotePopulacao:
    """População do IBGE, ainda `provisória` (RN-FNT-01, RN-IND-12).

    `estimadas`: a série do SIDRA 6579; `censitarias`: o Censo 2022 e a relação enviada ao TCU em 2023, que não são
    estimativas e ficam em indicador próprio (RN-MOD-13). `periodos` traz a data de modificação de cada ano no
    SIDRA (RN-TMP-02); `arquivos`, o SHA-256 de cada bruto de dados. `brasil`: os dois indicadores no nível `pais`
    (RN-MOD-03), vazio na coleta do grupo dos maiores mineradores.
    """

    estimadas: tuple[Observacao, ...]
    censitarias: tuple[Observacao, ...]
    periodos: dict[str, str]
    arquivos: dict[str, str]
    bruto: Path
    coletado_em: str
    origem: str
    filtros: dict[str, object]
    brasil: tuple[Observacao, ...] = ()


@dataclass(frozen=True)
class LotePinkSheet:
    """Preços de ferro e cobre da planilha mensal e a média anual da planilha anual da mesma edição.

    `observacoes` traz todos os pontos lidos, ainda `provisório`; `referencia` traz o valor anual
    publicado pelo World Bank, por (indicador, ano), para a conferência (RN-FNT-05, RN-VPU-07).
    """

    observacoes: tuple[Observacao, ...]
    referencia: dict[tuple[str, int], Decimal]
    bruto: Path
    sha256: str
    sha256_anual: str
    coletado_em: str
    origem: str
    origem_anual: str
    filtros: dict[str, object]


@dataclass(frozen=True)
class LoteIpca:
    """Número-índice mensal do IPCA e a variação mensal do Banco Central que o confere (RN-MOD-28, RN-VPU-07)."""

    observacoes: tuple[Observacao, ...]
    variacao: dict[tuple[int, int], Decimal]
    arquivos: dict[str, dict[str, str]]
    bruto: Path
    coletado_em: str
    filtros: dict[str, object]


@dataclass(frozen=True)
class LoteMineradores:
    """O que se coleta do grupo dos maiores mineradores (RN-TER-09): PIB, população e finanças dos membros.

    Cada parte é o lote da própria fonte, com os membros no lugar dos 12 da RI. Os valores municipais só servem à conta
    do grupo e ao relatório: não são publicados.
    """

    grupo: GrupoMineradores
    pib: LotePib
    populacao: LotePopulacao
    financas: LoteDespesa
    bruto: Path
    coletado_em: str
