// Extraído diretamente de dimensao-social.html (protótipo original)
export function dadosSocial() {

    // ---------- gerador de dados fictícios (determinístico) ----------
    const rnd = (s) => { const x = Math.sin(s * 12.9898) * 43758.5453; return x - Math.floor(x); };
    const SER = [['Parauapebas', '#2a78d6', false], ['Canaã dos Carajás', '#eb6834', false], ['Média RI Carajás', '#6250d6', true],
      ['Média dos mineradores do PA', '#1baf7a', true], ['Média do Brasil', '#52514e', true]];
    const anos = (a, b) => { const r = []; for (let x = a; x <= b; x++) r.push(String(x)); return r; };
    const trilha = (n, ini, fim, sem, amp) => Array.from({ length: n }, (_, i) => { const t = n > 1 ? i / (n - 1) : 0; return (ini + (fim - ini) * t) * (1 + (rnd(sem + i * 7.1) - 0.5) * 2 * (amp ?? 0.05)); });
    const L5 = (rot, faixas, sem, amp) => SER.map(([nome, cor, tr], k) => ({ nome, cor, tracejado: tr, valores: faixas[k] ? trilha(rot.length, faixas[k][0], faixas[k][1], sem + k * 31, amp) : [] }));
    const B5 = (mat) => SER.map(([nome, cor], k) => ({ nome, cor, valores: mat[k] }));
    const H5 = (vals) => SER.map(([nome, cor], k) => ({ nome, cor, valor: vals[k] }));
    const C5 = (mat) => SER.map(([nome], k) => ({ nome, partes: mat[k] }));
    const DISP = (sem, xr, yr, inc, P, C) => [
      ...Array.from({ length: 42 }, (_, i) => { const x = xr[0] + rnd(sem + i) * (xr[1] - xr[0]); const y = yr[0] + (yr[1] - yr[0]) * Math.min(1, Math.max(0, inc * (x - xr[0]) / (xr[1] - xr[0]) + rnd(sem + i + 77) * (1 - inc))); return { x, y, cor: '#a3a29c', rotulo: 'Município minerador ' + (i + 1) }; }),
      { x: P[0], y: P[1], cor: '#2a78d6', rotulo: 'Parauapebas', destaque: true },
      { x: C[0], y: C[1], cor: '#eb6834', rotulo: 'Canaã dos Carajás', destaque: true },
    ];
    const LEG_DISP = [{ nome: 'Parauapebas', cor: '#2a78d6' }, { nome: 'Canaã dos Carajás', cor: '#eb6834' }, { nome: 'Outros municípios mineradores do PA', cor: '#a3a29c' }];
    const G = (tipo, dados, largo) => ({ tipo, dados, largo: Boolean(largo) });
    // ---------- dados reais: palestra "Indicadores" do LAGEM/UFPA (Curso Canaã, set/2026) ----------
    const PAL = 'palestra do LAGEM/UFPA (Curso Canaã, set/2026)';
    const RS = {
      P: ['Parauapebas', 0, '#2a78d6', false], C: ['Canaã dos Carajás', 1, '#eb6834', false],
      RIm: ['Média RI Carajás (12 municípios)', 2, '#6250d6', true], RI: ['RI Carajás (região)', 2, '#6250d6', true],
      PA: ['Pará (estado)', 3, '#1baf7a', true], MIN: ['Média dos mineradores da RI Carajás', 3, '#1baf7a', true],
      NMIN: ['Média dos não mineradores da RI Carajás', -1, '#8a8f96', true],
    };
    const rs = (k) => { const [nome, g, cor, tracejado] = RS[k]; return { nome, grupo: g >= 0 ? SER[g][0] : null, cor, tracejado }; };
    const NOTAS_RS = { RIm: 'Média RI = média simples dos 12 municípios, calculada com os dados da palestra.', PA: 'A fonte traz o Pará como um todo, no lugar da média dos municípios mineradores.',
      MIN: 'Mineradores da RI: Parauapebas, Canaã, Marabá e Curionópolis.' };
    const falta = (ks) => { const tem = new Set(ks.map((k) => RS[k][1])); const f = SER.filter((s, i) => !tem.has(i)).map((s) => s[0]);
      return [...ks.map((k) => NOTAS_RS[k]).filter(Boolean), f.length ? 'Sem dado na fonte para: ' + f.join(', ') + '.' : ''].filter(Boolean).join(' '); };
    const RL = (ks, mat) => ks.map((k, i) => ({ ...rs(k), valores: mat[i] }));
    const RH = (ks, vals) => ks.map((k, i) => ({ ...rs(k), valor: vals[i] }));
    const RC = (ks, mat) => ks.map((k, i) => ({ ...rs(k), partes: mat[i] }));
    const REAL = (ks, d, extra) => ({ ...d, real: true, fonte: d.fonte + ', via ' + PAL, nota: [extra, falta(ks)].filter(Boolean).join(' ') });
    const A13 = anos(2013, 2024);

    const secoes = [
      { id: 'populacao', titulo: 'Dinâmica populacional', pergunta: 'Quanto e como as cidades cresceram com a mineração? (Censo 2022)', graficos: [
        G('linhas', REAL(['P', 'C', 'RIm'], { indicadorAlvo: 'populacao_estimada', titulo: 'Evolução da população, 2000–2025', sub: 'Mil habitantes', fonte: 'IBGE, Censos e estimativas', casas: 1, unidade: ' mil',
          rotulos: anos(2000, 2025), series: RL(['P', 'C', 'RIm'], [[71.6, 75.5, 78.3, 81.4, 88.5, 91.6, 95.2, 133.3, 145.3, 152.8, 153.9, 160.2, 166.3, 176.6, 183.4, 189.9, 196.3, 202.4, 202.9, 208.3, 213.6, 218.8, 266.4, null, null, 305.8], [10.9, 11.4, 11.8, 12.2, 13.0, 13.4, 13.9, 23.8, 26.1, 27.7, 26.7, 27.9, 29.1, 31.1, 32.4, 33.6, 34.9, 36.0, 36.0, 37.1, 38.1, 39.1, 77.1, null, null, 89.5], [33.4, 34.4, 35.3, 36.2, 38.2, 39.1, 40.1, 41.5, 43.3, 44.3, 47.4, 48.5, 49.5, 51.3, 52.4, 53.5, 54.6, 55.6, 56.2, 57.1, 58.0, 58.9, 63.5, null, null, 70.3]]) },
          'Até 2021 e em 2025 são estimativas do IBGE; 2022 é o Censo, por isso o salto de Canaã. A fonte não traz 2023 e 2024.'), true),
        G('barrasH', REAL(['P', 'C', 'RI'], { titulo: 'Crescimento médio anual da população, 2010–2022', sub: '% ao ano', fonte: 'IBGE', casas: 1, unidade: '%',
          itens: RH(['P', 'C', 'RI'], [4.7, 9.2, 2.5]) }, 'Calculado com a população de 2010 e o Censo 2022. O IPEA (TD 3146) também aponta 9,2% ao ano para Canaã.')),
        G('barras', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Estrutura etária da população, 2022', sub: 'Idosos em % da população; demais indicadores por 100 pessoas', fonte: 'IBGE, Censo 2022', casas: 1,
          categorias: ['Proporção de idosos', 'Razão de dependência', 'Índice de envelhecimento'],
          series: RL(['P', 'C', 'RI', 'PA'], [[3.40, 42.43, 12.89], [3.15, 43.50, 11.60], [5.05, 44.97, 19.43], [7.25, 46.57, 29.59]]) },
          'Razão de dependência = jovens e idosos por 100 pessoas em idade ativa; índice de envelhecimento = idosos por 100 jovens.')),
        G('piramide', { titulo: 'Pirâmide etária de Parauapebas, 2022', sub: '% da população por faixa de idade', fonte: 'IBGE, Censo 2022',
          faixas: ['80+', '70–79', '60–69', '50–59', '40–49', '30–39', '20–29', '10–19', '0–9'], homens: [0.5, 1.3, 2.7, 4.6, 7.1, 9.2, 9.6, 8.4, 8.6], mulheres: [0.7, 1.5, 2.8, 4.3, 6.6, 8.7, 9.1, 8.1, 8.3],
          nota: 'Base larga e mais homens em idade ativa: perfil de cidade que recebe migrantes.' }),
        G('piramide', { titulo: 'Pirâmide etária de Canaã dos Carajás, 2022', sub: '% da população por faixa de idade', fonte: 'IBGE, Censo 2022',
          faixas: ['80+', '70–79', '60–69', '50–59', '40–49', '30–39', '20–29', '10–19', '0–9'], homens: [0.4, 1.0, 2.2, 4.1, 7.4, 10.3, 10.9, 7.9, 8.4], mulheres: [0.5, 1.1, 2.1, 3.6, 6.0, 8.4, 9.2, 7.6, 8.1],
          nota: 'Concentração ainda maior de homens entre 20 e 49 anos.' }),
      ] },
      { id: 'trabalho', titulo: 'Emprego e renda', pergunta: 'A riqueza da mineração vira emprego formal e renda para quem mora na cidade?', graficos: [
        G('linhas', { titulo: 'Evolução do emprego formal (Novo CAGED), 2020–2026', sub: 'Estoque de vínculos, índice jan/2020 = 100', fonte: 'MTE, Novo CAGED', casas: 0,
          rotulos: ['2020', '2021', '2022', '2023', '2024', '2025', '2026'], series: L5(anos(2020, 2026), [[100, 131], [100, 168], [100, 118], [100, 114], [100, 110]], 11, 0.03) }, true),
        G('barrasH', REAL(['P', 'C', 'RIm', 'PA'], { titulo: 'Emprego formal como % da população, 2025', sub: 'Vínculos formais ÷ população residente', fonte: 'MTE, Novo CAGED', casas: 0, unidade: '%',
          itens: RH(['P', 'C', 'RIm', 'PA'], [27, 40, 13.4, 13]) }, 'Os mineradores têm cerca do dobro do emprego formal da média do Pará.')),
        G('composicao', REAL(['P', 'C', 'RIm', 'PA'], { titulo: 'Emprego formal por setor, 2025', sub: '% dos vínculos formais', fonte: 'MTE, Novo CAGED',
          categorias: ['Agropecuária', 'Indústria e construção', 'Comércio', 'Serviços'], cores: ['#7c914b', '#b88400', '#c0407a', '#3d6fb0'],
          linhas: RC(['P', 'C', 'RIm', 'PA'], [[1, 42, 20, 38], [1, 56, 10, 32], [25.9, 26.6, 20.1, 27.5], [6, 25, 27, 43]]) })),
        G('barras', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Remuneração média do trabalhador formal, total e por sexo, 2023', sub: 'R$ por mês', fonte: 'MTE-RAIS / FAPESPA', casas: 0, prefixo: true, unidade: 'R$ ',
          categorias: ['Total', 'Homens', 'Mulheres'], series: RL(['P', 'C', 'RI', 'PA'], [[3756, 3796, 3675], [3737, 3899, 3414], [2623, 2589, 2607], [2761, 2799, 2705]]) },
          'Nos mineradores a remuneração é maior que a média do estado, mas as mulheres recebem menos.')),
        G('composicao', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Vínculos por escolaridade do trabalhador formal, 2023', sub: '% dos vínculos', fonte: 'MTE-RAIS / FAPESPA',
          categorias: ['Analfabeto', 'Fundamental completo', 'Médio completo', 'Superior completo', 'Outras situações'], cores: ['#8a6d4b', '#b88400', '#3d6fb0', '#0f8a72', '#8a8f96'],
          linhas: RC(['P', 'C', 'RI', 'PA'], [[0, 8, 68, 12, 12], [0, 11, 63, 12, 14], [1, 9, 62, 13, 15], [2, 9, 54, 20, 15]]) },
          'Outras situações = demais níveis (fundamental ou médio incompleto, por exemplo), obtidas por diferença.')),
        G('barrasH', { titulo: 'Rendimento domiciliar mensal per capita, 2022', sub: 'R$ por pessoa', fonte: 'IBGE, Censo 2022', casas: 0, prefixo: true, unidade: 'R$ ', itens: H5([1620, 1540, 980, 910, 1640]) }),
        G('barras', { titulo: 'Nível de instrução por sexo, 2022', sub: '% de pessoas com 25 anos ou mais com ensino superior completo', fonte: 'IBGE, Censo 2022', casas: 1, unidade: '%',
          categorias: ['Homens', 'Mulheres'], series: B5([[10.2, 15.8], [8.9, 14.1], [6.4, 10.9], [5.9, 9.8], [15.3, 20.1]]) }),
        G('barras', { real: true, titulo: 'Canaã dos Carajás: trabalho por sexo, 2022', sub: '% da população em idade de trabalhar', fonte: 'IBGE, Censo 2022, MTE-RAIS e PNAD Contínua, via ' + PAL, casas: 1, unidade: '%',
          categorias: ['Taxa de emprego', 'Taxa de informalidade (aprox.)'], series: [{ nome: 'Mulheres', cor: '#c0407a', valores: [38.2, 61.5] }, { nome: 'Homens', cor: '#3d6fb0', valores: [60.1, 54.2] }],
          nota: 'A fonte só traz Canaã dos Carajás. Renda média: mulheres R$ 2.456 e homens R$ 2.770; jornada de 36,7 e 40,9 horas por semana.' }),
      ] },
      { id: 'educacao', cruzamento: true, titulo: 'Educação', pergunta: 'O gasto da prefeitura com educação acompanha a cota da CFEM? O aprendizado melhora?', graficos: [
        G('linhas', REAL(['C', 'MIN', 'NMIN'], { indicadorAlvo: 'despesa_pc_12', titulo: 'Despesa per capita em educação (função 12), 2013–2024', sub: 'R$ por habitante, valores nominais', fonte: 'Siconfi', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: RL(['C', 'MIN', 'NMIN'], [[2498, 3905, 4135, 4146, 3468, 2888, 4094, 4139, 3723, 2937, 4453, 5125], [2030, 2127, 1933, 1718, 1801, 1956, 2241, 2088, 2063, 2560, 2763, 2602], [1455, 1617, 1661, 1650, 1631, 1629, 1744, 1601, 1668, 2448, 2571, 2727]]) }, 'Os mineradores gastam mais por habitante, mas a diferença diminuiu depois do Censo 2022.')),
        G('composicao', { titulo: 'Despesa em educação por subfunção, 2024', sub: '% da despesa liquidada na função 12', fonte: 'Siconfi (DCA, Anexo I-E)',
          categorias: ['Ensino fundamental', 'Educação infantil', 'Ensino médio e EJA', 'Educação especial', 'Outras'],
          linhas: C5([[52, 28, 4, 3, 13], [47, 33, 5, 4, 11], [58, 24, 3, 2, 13], [57, 25, 3, 2, 13], [49, 29, 6, 3, 13]]) }),
        G('barras', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Notas do IDEB, 2023', sub: 'Rede pública, escala de 0 a 10', fonte: 'INEP / FAPESPA', casas: 1,
          categorias: ['Anos iniciais (5º ano)', 'Anos finais (9º ano)'], series: RL(['P', 'C', 'RI', 'PA'], [[5.2, 4.5], [5.2, 4.4], [4.9, 4.32], [4.8, 4.2]]) }, 'A nota cai entre os anos iniciais e os finais em todos.')),
        G('barras', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Distorção idade-série, 2023', sub: '% de alunos com dois anos ou mais de atraso', fonte: 'INEP / FAPESPA', casas: 1, unidade: '%',
          categorias: ['Ensino fundamental', 'Ensino médio'], series: RL(['P', 'C', 'RI', 'PA'], [[11.7, 22.0], [15.6, 25.1], [21.0, 35.0], [23.0, 32.3]]) }, 'Os mineradores têm menos distorção que a média do Pará.')),
        G('dispersao', { titulo: 'Gasto por aluno × IDEB dos anos iniciais, 2023', sub: 'Cada ponto é um município minerador do Pará; as linhas tracejadas marcam as medianas', fonte: 'Siconfi, INEP (Censo Escolar e IDEB)',
          eixoX: { titulo: 'Gasto em educação por aluno da rede municipal (R$ mil por ano)', casas: 0 }, eixoY: { titulo: 'IDEB, anos iniciais', casas: 1 },
          quadrantes: { supEsq: 'Gasta menos, resultado melhor', supDir: 'Gasta mais, resultado melhor', infEsq: 'Gasta menos, resultado pior', infDir: 'Gasta mais, resultado pior' },
          legenda: LEG_DISP, pontos: DISP(301, [5, 19], [3.6, 6.2], 0.35, [14.8, 5.2], [18.1, 5.5]) }, true),
      ] },
      { id: 'saude', cruzamento: true, titulo: 'Saúde', pergunta: 'Quanto as prefeituras investem em saúde e como estão os indicadores?', graficos: [
        G('linhas', REAL(['C', 'MIN', 'NMIN'], { indicadorAlvo: 'despesa_pc_10', titulo: 'Despesa per capita em saúde (função 10), 2013–2024', sub: 'R$ por habitante, valores nominais', fonte: 'Siconfi', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: RL(['C', 'MIN', 'NMIN'], [[2477, 3241, 4070, 3755, 2984, 2954, 3760, 5506, 5250, 2759, 3051, 3620], [1200, 1320, 1129, 1129, 1179, 1334, 1388, 1595, 1641, 1688, 1650, 1539], [715, 744, 785, 792, 739, 827, 826, 1106, 1085, 1352, 1311, 1550]]) })),
        G('barrasH', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Mortalidade em menores de 5 anos, 2023', sub: 'Óbitos por mil nascidos vivos', fonte: 'FAPESPA', casas: 1,
          itens: RH(['P', 'C', 'RI', 'PA'], [14.31, 21.12, 17.06, 18.15]) })),
        G('barrasH', { titulo: 'Cobertura da atenção primária à saúde, 2023', sub: '% da população coberta', fonte: 'Ministério da Saúde (e-Gestor AB)', casas: 0, unidade: '%', itens: H5([71, 84, 78, 80, 76]) }),
        G('dispersao', { titulo: 'Gasto per capita em saúde × mortalidade infantil, 2023', sub: 'Municípios mineradores do Pará', fonte: 'Siconfi e DATASUS',
          eixoX: { titulo: 'Despesa per capita em saúde (R$ mil)', casas: 1 }, eixoY: { titulo: 'Mortalidade infantil por mil', casas: 0 },
          quadrantes: { supEsq: 'Gasta menos, mortalidade maior', supDir: 'Gasta mais, mortalidade maior', infEsq: 'Gasta menos, mortalidade menor', infDir: 'Gasta mais, mortalidade menor' },
          legenda: LEG_DISP, pontos: DISP(401, [0.6, 2.4], [9, 22], -0.3, [1.9, 13.4], [2.2, 12.1]) }),
      ] },
      { id: 'pobreza', titulo: 'Pobreza e vulnerabilidade', pergunta: 'Quantas famílias seguem em situação de pobreza nos municípios que mais arrecadam?', graficos: [
        G('barras', REAL(['P', 'C', 'RIm', 'PA'], { titulo: 'Famílias pobres no CadÚnico, julho de 2026', sub: '% das famílias inscritas, por renda per capita', fonte: 'Observatório do CadÚnico (MDS)', casas: 1, unidade: '%',
          categorias: ['Até R$ 218', 'Até ½ salário mínimo'], series: RL(['P', 'C', 'RIm', 'PA'], [[34.8, 61.9], [43.1, 64.5], [46.9, 65.0], [54.8, 72.8]]) },
          'Canaã tem mais famílias pobres do que Parauapebas e Marabá.')),
        G('barras', REAL(['P', 'C', 'RIm', 'PA'], { titulo: 'CadÚnico e Bolsa Família, 2026', sub: '% da população', fonte: 'Observatório do CadÚnico (MDS)', casas: 1, unidade: '%',
          categorias: ['Inscritos no CadÚnico', 'Recebem Bolsa Família'], series: RL(['P', 'C', 'RIm', 'PA'], [[44.0, 21.2], [64.5, 32.2], [70.1, 41.7], [65, 41]]) })),
        G('linhas', { titulo: 'Pobreza, 2018–2026', sub: '% da população em famílias pobres no CadÚnico', fonte: 'Observatório do CadÚnico (MDS)', casas: 1, unidade: '%',
          rotulos: anos(2018, 2026), series: L5(anos(2018, 2026), [[24, 19], [22, 16], [33, 29], [35, 31], [22, 18]], 51, 0.08) }),
        G('linhas', { indicadorAlvo: 'despesa_pc_08', titulo: 'Despesa per capita em assistência social (função 08), 2013–2024', sub: 'R$ por habitante', fonte: 'Siconfi (DCA, Anexo I-E)', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: L5(A13, [[95, 260], [80, 310], [70, 140], [65, 130], [85, 170]], 61) }, true),
      ] },
      { id: 'seguranca', cruzamento: true, titulo: 'Segurança e violência', pergunta: 'O crescimento trazido pela mineração veio acompanhado de mais violência?', graficos: [
        G('linhas', { titulo: 'Taxa de homicídio por arma de fogo, 1989–2022', sub: 'Por 100 mil habitantes', fonte: 'Atlas da Violência (IPEA) e DATASUS (SIM)', casas: 0,
          rotulos: anos(1989, 2022), series: L5(anos(1989, 2022), [[22, 31], [14, 26], [18, 29], [16, 27], [17, 19]], 71, 0.25) }, true),
        G('barras', REAL(['P', 'C', 'RI', 'PA'], { titulo: 'Violência, 2023', sub: 'Mortes por 100 mil habitantes', fonte: 'FAPESPA', casas: 1,
          categorias: ['Homicídios de jovens', 'Mortes no trânsito'], series: RL(['P', 'C', 'RI', 'PA'], [[55.27, 20.91], [37.59, 22.06], [70.12, 26.08], [55.65, 19.43]]) })),
        G('linhas', REAL(['MIN', 'NMIN'], { indicadorAlvo: 'despesa_pc_06', titulo: 'Despesa per capita em segurança pública (função 06), 2013–2024', sub: 'R$ por habitante', fonte: 'Siconfi', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: RL(['MIN', 'NMIN'], [[34, 143, 99, 84, 113, 131, 156, 168, 262, 398, 304, 274], [5, 4, 2, null, null, 0, 0, 1, 1, 1, 0, null]]) }, 'Os não mineradores praticamente não gastam com segurança pública.')),
      ] },
      { id: 'moradia', titulo: 'Moradia e infraestrutura urbana', pergunta: 'Como vive a população: acesso a serviços, entorno dos domicílios e favelas (Censo 2022).', graficos: [
        G('barras', REAL(['P', 'C', 'PA'], { titulo: 'Infraestrutura dos domicílios, 2022', sub: '% dos domicílios', fonte: 'IBGE, Panorama do Censo 2022', casas: 0, unidade: '%',
          categorias: ['Rede de esgoto', 'Água da rede geral', 'Banheiro exclusivo', 'Coleta de lixo'],
          series: RL(['P', 'C', 'PA'], [[28.34, 70.83, 98.94, 95.37], [59.78, 66.83, 98.77, 92.87], [19.99, 48.9, 91.08, 78.08]]) }), true),
        G('barrasH', { titulo: 'População residente em favelas e comunidades urbanas, 2022', sub: '% da população', fonte: 'IBGE, Plataforma do Censo 2022', casas: 1, unidade: '%', itens: H5([14.8, 9.6, 6.1, 5.4, 8.1]) }),
        G('barras', { titulo: 'Características do entorno dos domicílios, 2022', sub: '% de moradores em vias com', fonte: 'IBGE, Plataforma do Censo 2022', casas: 0, unidade: '%',
          categorias: ['Iluminação pública', 'Pavimentação', 'Calçada', 'Arborização'], series: B5([[91, 68, 42, 31], [88, 61, 37, 28], [79, 44, 25, 33], [76, 41, 23, 35], [94, 82, 66, 63]]) }),
        G('composicao', { titulo: 'População por situação do domicílio, 2022', sub: '% da população', fonte: 'IBGE, Plataforma do Censo 2022', categorias: ['Urbana', 'Rural'], cores: ['#3d6fb0', '#7c914b'],
          linhas: C5([[91, 9], [82, 18], [63, 37], [66, 34], [87, 13]]) }),
        G('barrasH', REAL(['P', 'C', 'RI'], { titulo: 'Número de veículos, 2023', sub: 'Veículos por 100 habitantes (frota de 2023 ÷ população do Censo 2022)', fonte: 'FAPESPA e IBGE', casas: 1,
          itens: RH(['P', 'C', 'RI'], [52.1, 41.3, 48.7]) }, 'Frota em 2023: Parauapebas 138.840 e Canaã 31.822 veículos.')),
      ] },
    ];



    return { SER, secoes };
}

