// Extraído diretamente de dimensao-institucional.html (protótipo original)
export function dadosInstitucional() {

    const rnd = (s) => { const x = Math.sin(s * 12.9898) * 43758.5453; return x - Math.floor(x); };
    const SER = [['Parauapebas', '#2a78d6', false], ['Canaã dos Carajás', '#eb6834', false], ['Média RI Carajás', '#6250d6', true],
      ['Média dos mineradores do PA', '#1baf7a', true], ['Média do Brasil', '#52514e', true]];
    const B5 = (mat) => SER.map(([nome, cor], k) => ({ nome, cor, valores: mat[k] }));
    const H5 = (vals) => SER.map(([nome, cor], k) => ({ nome, cor, valor: vals[k] }));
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
    // receita per capita (R$ mil) × IDSC: amostra de municípios brasileiros
    const amostra = Array.from({ length: 90 }, (_, i) => {
      const x = 3 + Math.pow(rnd(i + 3), 2.2) * 22;
      const y = 38 + rnd(i + 200) * 22 + (x - 3) * 0.35 - (rnd(i + 400) > 0.8 ? 9 : 0);
      return { x, y, cor: '#a3a29c', rotulo: 'Município ' + (i + 1) };
    });

    const secoes = [
      { id: 'sustentabilidade', titulo: 'Sustentabilidade e desenvolvimento', pergunta: 'Como os municípios se saem em índices compostos de sustentabilidade?', graficos: [
        G('barras', REAL(['P', 'C', 'RI'], { titulo: 'Barômetro da Sustentabilidade, 2022', sub: 'Escala de 0 a 100', fonte: 'FAPESPA (2022)', casas: 0,
          categorias: ['Bem-estar do ecossistema', 'Bem-estar humano'], series: RL(['P', 'C', 'RI'], [[81, 49], [77, 53], [62, 42]]) },
          'Os três ficam na faixa intermediária: o bem-estar humano puxa a nota para baixo.')),
        G('barrasH', REAL(['P', 'C'], { titulo: 'Índice de Desenvolvimento Sustentável das Cidades (IDSC), 2025', sub: 'Escala de 0 a 100', fonte: 'IDSC-BR (Instituto Cidades Sustentáveis)', casas: 2,
          itens: RH(['P', 'C'], [48.44, 48.31]) }, 'Os dois estão na faixa “baixo”. Posição no Brasil: Parauapebas 3.902º e Canaã 3.958º entre 5.570 municípios; no Pará, 8º e 10º entre 144.')),
        G('barras', { titulo: 'IDSC por objetivo de desenvolvimento sustentável, 2024', sub: 'Pontuação de 0 a 100 em ODS selecionados', fonte: 'IDSC-BR (Instituto Cidades Sustentáveis)', casas: 0,
          categorias: ['ODS 1 Pobreza', 'ODS 3 Saúde', 'ODS 4 Educação', 'ODS 6 Saneamento', 'ODS 8 Trabalho', 'ODS 11 Cidades', 'ODS 16 Instituições'],
          series: B5([[58, 61, 49, 32, 66, 41, 38], [63, 64, 52, 27, 71, 44, 40], [44, 52, 43, 25, 39, 37, 41], [42, 50, 42, 23, 37, 36, 40], [57, 60, 55, 54, 48, 50, 47]]) }, true),
      ] },
      { id: 'receita', cruzamento: true, titulo: 'Receita e desenvolvimento', pergunta: 'Receita alta por habitante garante desenvolvimento sustentável? (IPEA, Texto para Discussão 3146, 2025)', graficos: [
        G('dispersao', { titulo: 'Receita per capita e IDSC: grupos AA, AB, BA e BB', sub: 'Primeira letra: receita (A alta, B baixa); segunda: IDSC. As linhas tracejadas marcam as médias', fonte: 'IPEA (TD 3146, 2025), Siconfi e IDSC-BR',
          eixoX: { titulo: 'Receita corrente per capita (R$ mil)', casas: 0 }, eixoY: { titulo: 'IDSC (0 a 100)', casas: 0 },
          quadrantes: { x: 10, y: 50, supEsq: 'BA: receita baixa, IDSC alto', supDir: 'AA: receita alta, IDSC alto', infEsq: 'BB: receita baixa, IDSC baixo', infDir: 'AB: receita alta, IDSC baixo' },
          legenda: [{ nome: 'Parauapebas', cor: '#2a78d6' }, { nome: 'Canaã dos Carajás', cor: '#eb6834' }, { nome: 'Outros municípios brasileiros', cor: '#a3a29c' }],
          pontos: [...amostra, { x: 15.8, y: 47.2, cor: '#2a78d6', rotulo: 'Parauapebas', destaque: true }, { x: 23.1, y: 49.8, cor: '#eb6834', rotulo: 'Canaã dos Carajás', destaque: true }] }, true),
        G('barras', { titulo: 'Receita per capita alta e IDSC baixo (grupo AB), por faixa de receita', sub: 'Número de municípios acima e abaixo da média do IDSC em cada faixa', fonte: 'IPEA (TD 3146, 2025)', casas: 0,
          categorias: ['R$ 10–12 mil', 'R$ 12–15 mil', 'R$ 15–20 mil', 'Acima de R$ 20 mil'],
          series: [{ nome: 'IDSC acima da média', cor: '#0f8a72', valores: [118, 64, 31, 12] }, { nome: 'IDSC abaixo da média', cor: '#c0407a', valores: [86, 51, 27, 15] }] }),
        G('barras', { titulo: 'Ranking de competitividade dos municípios, 2025', sub: 'Posição por pilar entre os municípios avaliados (quanto menor, melhor)', fonte: 'CLP, Ranking de Competitividade dos Municípios', casas: 0,
          categorias: ['Instituições', 'Sustentabilidade fiscal', 'Capital humano', 'Saneamento', 'Segurança', 'Inovação'],
          series: [{ nome: 'Parauapebas', cor: '#2a78d6', valores: [212, 48, 301, 388, 341, 176] }, { nome: 'Canaã dos Carajás', cor: '#eb6834', valores: [187, 21, 265, 402, 298, 233] }] }),
      ] },
      { id: 'gestao', titulo: 'Gestão pública e transparência', pergunta: 'As prefeituras têm estrutura, controle social e transparência à altura dos recursos que recebem?', graficos: [
        G('barrasH', { titulo: 'Qualidade da informação contábil e fiscal no Siconfi, 2025', sub: 'Pontuação no ranking do Tesouro Nacional (0 a 100)', fonte: 'Tesouro Nacional, Ranking da Qualidade da Informação', casas: 0, itens: H5([86, 79, 71, 69, 78]) }),
        G('barrasH', { titulo: 'Conselhos municipais ativos, 2023', sub: 'Número de conselhos com reunião no último ano', fonte: 'IBGE, MUNIC', casas: 0, itens: H5([14, 12, 9, 8, 10]) }),
        G('barrasH', { titulo: 'Servidores com ensino superior, 2023', sub: '% do quadro de pessoal da prefeitura', fonte: 'IBGE, MUNIC', casas: 0, unidade: '%', itens: H5([41, 37, 28, 26, 39]) }),
        G('barrasH', { indicadorAlvo: 'despesa_pc_04', titulo: 'Administração geral: despesa per capita (função 04), 2024', sub: 'R$ por habitante', fonte: 'Siconfi (DCA, Anexo I-E)', casas: 0, prefixo: true, unidade: 'R$ ', itens: H5([690, 940, 310, 290, 260]) }),
      ] },
    ];



    return { SER, secoes };
}

