// Extraído diretamente de dimensao-ambiental.html (protótipo original)
export function dadosAmbiental() {

    const rnd = (s) => { const x = Math.sin(s * 12.9898) * 43758.5453; return x - Math.floor(x); };
    const SER = [['Parauapebas', '#2a78d6', false], ['Canaã dos Carajás', '#eb6834', false], ['Média RI Carajás', '#6250d6', true],
      ['Média dos mineradores do PA', '#1baf7a', true], ['Média do Brasil', '#52514e', true]];
    const anos = (a, b) => { const r = []; for (let x = a; x <= b; x++) r.push(String(x)); return r; };
    const trilha = (n, ini, fim, sem, amp) => Array.from({ length: n }, (_, i) => { const t = n > 1 ? i / (n - 1) : 0; return (ini + (fim - ini) * t) * (1 + (rnd(sem + i * 7.1) - 0.5) * 2 * (amp ?? 0.03)); });
    const L5 = (rot, faixas, sem, amp) => SER.map(([nome, cor, tr], k) => ({ nome, cor, tracejado: tr, valores: trilha(rot.length, faixas[k][0], faixas[k][1], sem + k * 31, amp) }));
    const B5 = (mat) => SER.map(([nome, cor], k) => ({ nome, cor, valores: mat[k] }));
    const C5 = (mat) => SER.map(([nome], k) => ({ nome, partes: mat[k] }));
    const DISP = (sem, xr, yr, inc, P, C) => [
      ...Array.from({ length: 42 }, (_, i) => { const x = xr[0] + rnd(sem + i) * (xr[1] - xr[0]); const y = yr[0] + (yr[1] - yr[0]) * Math.min(1, Math.max(0, inc * (x - xr[0]) / (xr[1] - xr[0]) + rnd(sem + i + 77) * (1 - inc))); return { x, y, cor: '#a3a29c', rotulo: 'Município minerador ' + (i + 1) }; }),
      { x: P[0], y: P[1], cor: '#2a78d6', rotulo: 'Parauapebas', destaque: true },
      { x: C[0], y: C[1], cor: '#eb6834', rotulo: 'Canaã dos Carajás', destaque: true },
    ];
    const LEG_DISP = [{ nome: 'Parauapebas', cor: '#2a78d6' }, { nome: 'Canaã dos Carajás', cor: '#eb6834' }, { nome: 'Outros municípios mineradores do PA', cor: '#a3a29c' }];
    const USO = ['Floresta', 'Pastagem', 'Agricultura', 'Mineração', 'Área urbana', 'Água e outros'];
    const CORES_USO = ['#2f7d4f', '#e3c66b', '#d9a35f', '#8a6d4b', '#c0407a', '#3d6fb0'];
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
    const A13 = anos(2013, 2024), A85 = anos(1985, 2024);

    const secoes = [
      { id: 'uso', titulo: 'Uso do solo e cobertura florestal', pergunta: 'Quanto de floresta a região perdeu desde 1985, e para quê?', graficos: [
        G('mapa', { titulo: 'Cobertura florestal na RI Carajás em 1985', sub: 'Ilustração da classificação por satélite', fonte: 'MapBiomas, coleção 9', floresta: 0.88, urbano: 0.8, mineracao: true, semente: 7 }),
        G('mapa', { titulo: 'Cobertura florestal na RI Carajás em 2023', sub: 'Mesma área, 38 anos depois', fonte: 'MapBiomas, coleção 9', floresta: 0.43, urbano: 2.6, mineracao: true, semente: 7 }),
        G('linhas', { titulo: 'Uso da terra: floresta, 1985–2024', sub: '% do território coberto por floresta', fonte: 'MapBiomas, coleção 9', casas: 0, unidade: '%',
          rotulos: A85, series: L5(A85, [[78, 45], [88, 38], [82, 36], [70, 40], [62, 58]], 11, 0.015) }, true),
        G('linhas', { titulo: 'Uso do solo: área urbana, 1985–2024', sub: '% do território', fonte: 'MapBiomas, coleção 9', casas: 1, unidade: '%',
          rotulos: A85, series: L5(A85, [[0.2, 2.1], [0.05, 1.4], [0.1, 0.6], [0.1, 0.5], [0.3, 0.9]], 21, 0.04) }),
        G('composicao', { titulo: 'Percentual de uso da terra, 2025', sub: '% do território', fonte: 'MapBiomas', categorias: USO, cores: CORES_USO,
          linhas: C5([[45, 38, 3, 3, 2, 9], [38, 46, 4, 4, 1.5, 6.5], [36, 55, 3, 0.5, 0.6, 4.9], [40, 50, 4, 0.8, 0.5, 4.7], [58, 21, 9, 0.1, 0.9, 11]]) }),
        G('composicao', { titulo: 'Dinâmica de uso do solo em Canaã dos Carajás, 1985–2024', sub: '% do território municipal', fonte: 'MapBiomas, coleção 9', categorias: USO, cores: CORES_USO,
          linhas: [{ nome: '1985', partes: [88, 8, 0.5, 0.2, 0.1, 3.2] }, { nome: '1995', partes: [74, 21, 1, 0.3, 0.3, 3.4] }, { nome: '2005', partes: [58, 35, 2, 1.2, 0.6, 3.2] },
            { nome: '2015', partes: [46, 43, 3, 2.6, 1, 4.4] }, { nome: '2024', partes: [38, 47, 4, 4, 1.5, 5.5] }] }, true),
      ] },
      { id: 'emissoes', titulo: 'Emissões de gases de efeito estufa', pergunta: 'Quanto a região emite e de onde vêm as emissões?', graficos: [
        G('linhas', { titulo: 'Emissão de CO2 equivalente, 2000–2023', sub: 'Toneladas por habitante por ano', fonte: 'SEEG (Observatório do Clima)', casas: 0, unidade: ' t',
          rotulos: anos(2000, 2023), series: L5(anos(2000, 2023), [[60, 24], [140, 38], [95, 52], [80, 47], [12, 11]], 31, 0.12) }),
        G('composicao', { titulo: 'Emissões por setor, 2023', sub: '% das emissões brutas', fonte: 'SEEG (Observatório do Clima)',
          categorias: ['Mudança de uso da terra', 'Agropecuária', 'Energia', 'Processos industriais', 'Resíduos'],
          linhas: C5([[41, 22, 24, 8, 5], [52, 26, 14, 5, 3], [58, 31, 7, 1, 3], [55, 33, 8, 1, 3], [38, 28, 23, 5, 6]]) }),
      ] },
      { id: 'saneamento', cruzamento: true, titulo: 'Saneamento', pergunta: 'O gasto em saneamento se converte em água e esgoto nas casas?', graficos: [
        G('barras', REAL(['P', 'C', 'PA'], { titulo: 'Saneamento nos domicílios, 2022', sub: '% dos domicílios', fonte: 'IBGE, Panorama do Censo 2022', casas: 0, unidade: '%',
          categorias: ['Rede de esgoto', 'Água da rede geral', 'Banheiro exclusivo', 'Coleta de lixo'],
          series: RL(['P', 'C', 'PA'], [[28.34, 70.83, 98.94, 95.37], [59.78, 66.83, 98.77, 92.87], [19.99, 48.9, 91.08, 78.08]]) })),
        G('linhas', REAL(['C', 'MIN', 'NMIN'], { indicadorAlvo: 'despesa_pc_17', titulo: 'Saneamento: despesa per capita (função 17), 2013–2024', sub: 'R$ por habitante', fonte: 'Siconfi', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: RL(['C', 'MIN', 'NMIN'], [[558, 448, 1032, 828, 593, 666, 696, 2377, 1751, 2163, 2802, 2841], [429, 272, 445, 251, 146, 146, 218, 479, 519, 545, 432, 535], [60, 61, 52, 93, 29, 33, 51, 42, 46, 64, 82, 92]]) },
          'Canaã gasta muito mais que os demais e tem a maior cobertura de esgoto (60% dos domicílios), contra 28% em Parauapebas.')),
        G('dispersao', { titulo: 'Despesa em saneamento × domicílios com esgoto adequado', sub: 'Média 2013–2024 da despesa e situação em 2022; municípios mineradores do Pará', fonte: 'Siconfi e IBGE (Censo 2022)',
          eixoX: { titulo: 'Despesa per capita média em saneamento (R$)', casas: 0 }, eixoY: { titulo: '% de domicílios com esgoto adequado', casas: 0 },
          quadrantes: { supEsq: 'Gasta menos, mais acesso', supDir: 'Gasta mais, mais acesso', infEsq: 'Gasta menos, menos acesso', infDir: 'Gasta mais, menos acesso' },
          legenda: LEG_DISP, pontos: DISP(501, [10, 160], [5, 55], 0.45, [118, 41], [150, 33]) }),
        G('linhas', { indicadorAlvo: 'despesa_pc_18', titulo: 'Gestão ambiental: despesa per capita (função 18), 2013–2024', sub: 'R$ por habitante', fonte: 'Siconfi (DCA, Anexo I-E)', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: L5(A13, [[22, 95], [15, 130], [6, 18], [5, 16], [9, 21]], 51, 0.15) }),
      ] },
    ];


    // ---------- cobertura e uso da terra de Canaã dos Carajás (MapBiomas), no lugar dos dois mapas ilustrativos ----------
    const COR_MB = { 'Floresta': '#1f8d49', 'Agropecuária': '#e8d27a', 'Vegetação herbácea e arbustiva': '#a89358', 'Área não vegetada': '#d4271e', "Corpo d'água": '#2532e4' };
    const CLASSES = (pares) => pares.map(([nome, ha]) => ({ nome, ha, cor: COR_MB[nome] }));
    const FONTE_MB = 'MapBiomas, cobertura e uso da terra (30 m)';
    const rosca1985 = { tipo: 'rosca', span: 3, dados: { real: true, ano: '1985', titulo: 'Cobertura da terra em Canaã dos Carajás, 1985', sub: 'Hectares por classe', fonte: FONTE_MB,
      classes: CLASSES([['Floresta', 281735], ['Agropecuária', 19182], ['Vegetação herbácea e arbustiva', 11005], ['Área não vegetada', 2189], ["Corpo d'água", 570]]) } };
    const rosca2025 = { tipo: 'rosca', span: 3, dados: { real: true, ano: '2025', titulo: 'Cobertura da terra em Canaã dos Carajás, 2025', sub: 'Hectares por classe', fonte: FONTE_MB,
      classes: CLASSES([['Floresta', 157833], ['Agropecuária', 135324], ['Área não vegetada', 11717], ['Vegetação herbácea e arbustiva', 8887], ["Corpo d'água", 920]]) } };
    // Série anual: só 1985 e 2025 são valores reais; os anos intermediários seguem o formato da curva e são fictícios
    const curvaHa = (pontos) => anos(1985, 2025).map((a) => {
      const ks = Object.keys(pontos).map(Number).sort((x, y) => x - y);
      const j = ks.findIndex((k) => k >= Number(a));
      if (ks[j] === Number(a)) return pontos[a] / 1000;
      const k0 = ks[j - 1], k1 = ks[j], t = (Number(a) - k0) / (k1 - k0), s = t * t * (3 - 2 * t);
      return (pontos[k0] + (pontos[k1] - pontos[k0]) * s) / 1000;
    });
    const evolucao = { tipo: 'linhas', span: 6, dados: { titulo: 'Evolução da cobertura da terra em Canaã dos Carajás, 1985–2025', sub: 'Mil hectares por classe', fonte: FONTE_MB,
      casas: 1, unidade: ' mil ha', altura: 430, rotulos: anos(1985, 2025),
      nota: 'Os valores de 1985 e 2025 são reais (os mesmos dos gráficos ao lado); os anos intermediários ainda são ilustrativos e serão trocados pela série anual do MapBiomas.',
      series: [
        { nome: 'Floresta', cor: COR_MB['Floresta'], valores: curvaHa({ 1985: 281735, 1991: 232000, 1997: 190000, 2003: 160000, 2009: 156000, 2015: 163000, 2021: 158000, 2025: 157833 }) },
        { nome: 'Agropecuária', cor: '#c9a93a', valores: curvaHa({ 1985: 19182, 1991: 70000, 1997: 110000, 2003: 132000, 2009: 136000, 2015: 128000, 2021: 132000, 2025: 135324 }) },
        { nome: 'Área não vegetada', cor: COR_MB['Área não vegetada'], valores: curvaHa({ 1985: 2189, 2003: 4000, 2015: 8000, 2025: 11717 }) },
        { nome: 'Vegetação herbácea e arbustiva', cor: COR_MB['Vegetação herbácea e arbustiva'], valores: curvaHa({ 1985: 11005, 2003: 9500, 2025: 8887 }) },
        { nome: "Corpo d'água", cor: COR_MB["Corpo d'água"], valores: curvaHa({ 1985: 570, 2025: 920 }) },
      ] } };
    const temaUso = secoes.find((s) => s.id === 'uso');
    if (temaUso) {
      temaUso.graficos.splice(0, 2, rosca1985, evolucao, rosca2025);
      // a dinâmica ilustrativa de Canaã dava números diferentes dos reais acima
      temaUso.graficos = temaUso.graficos.filter((g) => !/^Dinâmica de uso do solo em Canaã/.test(g.dados.titulo));
    }

    return { SER, secoes };
}

