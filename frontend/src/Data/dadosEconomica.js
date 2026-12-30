// Extraído diretamente de dimensao-economica.html (protótipo original)
export function dadosEconomica() {

    const rnd = (s) => { const x = Math.sin(s * 12.9898) * 43758.5453; return x - Math.floor(x); };
    const SER = [['Parauapebas', '#2a78d6', false], ['Canaã dos Carajás', '#eb6834', false], ['Média RI Carajás', '#6250d6', true],
      ['Média dos mineradores do PA', '#1baf7a', true], ['Média do Brasil', '#52514e', true]];
    const anos = (a, b) => { const r = []; for (let x = a; x <= b; x++) r.push(String(x)); return r; };
    const trilha = (n, ini, fim, sem, amp) => Array.from({ length: n }, (_, i) => { const t = n > 1 ? i / (n - 1) : 0; return (ini + (fim - ini) * t) * (1 + (rnd(sem + i * 7.1) - 0.5) * 2 * (amp ?? 0.05)); });
    const L5 = (rot, faixas, sem, amp) => SER.map(([nome, cor, tr], k) => ({ nome, cor, tracejado: tr, valores: trilha(rot.length, faixas[k][0], faixas[k][1], sem + k * 31, amp) }));
    const B5 = (mat) => SER.map(([nome, cor], k) => ({ nome, cor, valores: mat[k] }));
    const H5 = (vals) => SER.map(([nome, cor], k) => ({ nome, cor, valor: vals[k] }));
    const C5 = (mat) => SER.map(([nome], k) => ({ nome, partes: mat[k] }));
    // série a partir de pontos-chave {ano: valor}, com ruído leve
    const curva = (a, b, chaves, sem, amp) => anos(a, b).map((s, i) => {
      const ano = Number(s), ks = Object.keys(chaves).map(Number).sort((x, y) => x - y);
      let k = 0; while (k < ks.length - 2 && ano > ks[k + 1]) k++;
      const a0 = ks[k], a1 = ks[k + 1], t = Math.min(1, Math.max(0, (ano - a0) / (a1 - a0)));
      return (chaves[a0] + (chaves[a1] - chaves[a0]) * t) * (1 + (rnd(sem + i) - 0.5) * 2 * (amp ?? 0.04));
    });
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
    const A13 = anos(2013, 2024), A10 = anos(2010, 2023);

    const secoes = [
      { id: 'crescimento', titulo: 'Dinâmica econômica', pergunta: 'Quanto a economia cresceu e quanto ela depende da indústria extrativa?', graficos: [
        G('linhas', { indicadorAlvo: 'pib', titulo: 'Dinâmica econômica: PIB, 2010–2023', sub: 'Índice 2010 = 100, PIB a preços correntes', fonte: 'IBGE, PIB dos Municípios', casas: 0,
          rotulos: A10, series: L5(A10, [[100, 560], [100, 1450], [100, 260], [100, 240], [100, 230]], 11, 0.06) }, true),
        G('linhas', { indicadorAlvo: 'participacao_pib_ri', titulo: 'Participação no PIB da RI Carajás, 2010–2023', sub: '% do PIB da região', fonte: 'IBGE, PIB dos Municípios', casas: 0, unidade: '%',
          rotulos: A10, series: [{ nome: 'Parauapebas', cor: '#2a78d6', valores: trilha(14, 52, 39, 5, 0.04) }, { nome: 'Canaã dos Carajás', cor: '#eb6834', valores: trilha(14, 6, 33, 9, 0.05) }] }),
        G('linhas', REAL(['P', 'C', 'RIm'], { indicadorAlvo: 'pib_per_capita', titulo: 'PIB per capita, 2010–2023', sub: 'R$ mil por habitante, preços correntes', fonte: 'IBGE, PIB dos Municípios', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A10, series: RL(['P', 'C', 'RIm'], [[97.3, 131.1, 114.7, 114.4, 84.9, 58.9, 64.4, 91.1, 78.8, 110.4, 178.0, 227.4, 95.0, 98.6],
            [79.3, 105.5, 110.2, 112.1, 86.6, 103.4, 68.7, 113.5, 197.1, 288.7, 590.6, 894.8, 208.4, 215.6], [20.2, 26.0, 25.7, 26.9, 23.0, 23.9, 23.6, 31.7, 37.7, 49.5, 80.8, 126.1, 49.9, 48.6]]) },
          'Em 2023 os 4 mineradores somavam 98% do PIB da RI Carajás (88% em 2010).')),
        G('composicao', { indicadorAlvo: 'percentual_setor_no_vab', titulo: 'Valor adicionado por setor, 2023', sub: '% do valor adicionado bruto', fonte: 'IBGE, PIB dos Municípios',
          categorias: ['Indústria extrativa', 'Transformação e construção', 'Serviços', 'Administração pública', 'Agropecuária'],
          linhas: C5([[71, 4, 16, 7, 2], [83, 3, 9, 4, 1], [22, 8, 38, 24, 8], [26, 7, 35, 23, 9], [2, 19, 59, 14, 6]]) }, true),
      ] },
      { id: 'precos', titulo: 'Preços do minério e do cobre', pergunta: 'Quanto a arrecadação local depende dos preços internacionais das commodities?', graficos: [
        G('linhas', { indicadorAlvo: 'preco_minerio_ferro_spot', titulo: 'Preço do minério de ferro, 1985–2025', sub: 'US$ por tonelada, média anual', fonte: 'Banco Mundial (Pink Sheet)', casas: 0, prefixo: true, unidade: 'US$ ',
          rotulos: anos(1985, 2025), series: [{ nome: 'Minério de ferro', cor: '#8a6d4b', valores: curva(1985, 2025, { 1985: 25, 2003: 32, 2008: 140, 2011: 168, 2015: 56, 2019: 94, 2021: 160, 2023: 120, 2025: 102 }, 3) }] }, true),
        G('linhas', { indicadorAlvo: 'preco_cobre', titulo: 'Preço do cobre, 2000–2026', sub: 'US$ por tonelada, média anual', fonte: 'Banco Mundial (Pink Sheet)', casas: 0, prefixo: true, unidade: 'US$ ',
          rotulos: anos(2000, 2026), series: [{ nome: 'Cobre', cor: '#b5651d', valores: curva(2000, 2026, { 2000: 1800, 2006: 6700, 2008: 7000, 2009: 5100, 2011: 8800, 2016: 4900, 2021: 9300, 2024: 9100, 2026: 10200 }, 13) }] }),
        G('linhas', { indicadorAlvo: 'cfem_arrecadada', titulo: 'Cota municipal da CFEM, 2013–2025', sub: 'R$ milhões por ano (estimativa pela regra da ANM)', fonte: 'ANM e Observatório da CFEM', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: anos(2013, 2025), series: L5(anos(2013, 2025), [[160, 660], [9, 750], [25, 150], [8, 30], [0.4, 0.8]], 31, 0.18) }),
      ] },
      { id: 'financas', titulo: 'Finanças municipais', pergunta: 'De onde vem o dinheiro das prefeituras e quanto ele depende da CFEM?', graficos: [
        G('composicao', { indicadorAlvo: 'composicao_receitas_canaa', real: true, titulo: 'Composição das receitas correntes de Canaã dos Carajás, 2013–2024', sub: '% da receita corrente, valores nominais', fonte: 'Siconfi/FINBRA (DCA), elaboração LAGEM/MPPA, via ' + PAL,
          categorias: ['CFEM', 'ICMS', 'IPTU', 'ISSQN', 'Outras'], cores: ['#0f8a72', '#b88400', '#7c914b', '#c0407a', '#8a8f96'],
          linhas: [{ nome: '2013', partes: [13.55, 25.22, 0.27, 29.97, 30.99] }, { nome: '2014', partes: [8.0, 26.94, 0.29, 37.84, 26.93] }, { nome: '2015', partes: [7.02, 20.44, 0.4, 47.41, 24.73] }, { nome: '2016', partes: [5.67, 18.78, 0.49, 45.93, 29.13] }, { nome: '2017', partes: [15.1, 20.03, 0.49, 27.2, 37.18] }, { nome: '2018', partes: [48.7, 12.99, 0.48, 11.75, 26.08] }, { nome: '2019', partes: [63.45, 11.08, 0.36, 6.93, 18.18] }, { nome: '2020', partes: [64.24, 15.64, 0.22, 4.34, 15.57] }, { nome: '2021', partes: [65.95, 16.43, 0.26, 3.52, 13.84] }, { nome: '2022', partes: [39.85, 29.0, 0.23, 13.79, 17.13] }, { nome: '2023', partes: [31.79, 39.98, 0.27, 13.98, 13.97] }, { nome: '2024', partes: [35.45, 31.21, 0.27, 18.2, 14.87] }],
          nota: 'A CFEM passou de 13,6% da receita corrente em 2013 para 35,5% em 2024; o IPTU nunca passou de 0,5%.' }, true),
        G('composicao', { indicadorAlvo: 'receita_corrente_bruta', titulo: 'Composição das receitas correntes, 2024', sub: '% da receita corrente', fonte: 'Siconfi (DCA, Anexo I-C)',
          categorias: ['CFEM', 'Cota-parte do ICMS', 'FPM', 'Impostos próprios', 'SUS e FUNDEB', 'Outras'],
          linhas: C5([[38, 24, 7, 9, 13, 9], [46, 21, 6, 8, 11, 8], [9, 14, 31, 6, 28, 12], [7, 13, 33, 5, 30, 12], [0.5, 19, 18, 21, 27, 14.5]]) }),
        G('barrasH', { indicadorAlvo: 'cota_parte_icms', real: true, titulo: 'Divisão do ICMS repassado aos municípios da RI Carajás, 2023', sub: '% do total recebido pela região', fonte: 'FAPESPA, via ' + PAL, casas: 0, unidade: '%',
          itens: [{ nome: 'Parauapebas', cor: '#2a78d6', valor: 45 }, { nome: 'Canaã dos Carajás', cor: '#eb6834', valor: 30 }, { nome: 'Marabá', cor: '#8a8f96', valor: 19 }, { nome: 'Outros 9 municípios', cor: '#8a8f96', valor: 6 }],
          nota: 'A RI Carajás recebe 33% de todo o ICMS repassado aos municípios do Pará.' }),
        G('barras', REAL(['P', 'C', 'RI', 'PA'], { indicadorAlvo: 'impostos_proprios', titulo: 'Impostos próprios, 2023', sub: 'Como proporção do PIB e da receita corrente (%)', fonte: 'Siconfi e IBGE', casas: 1, unidade: '%',
          categorias: ['% do PIB', '% da receita corrente'], series: RL(['P', 'C', 'RI', 'PA'], [[2.8, 14], [1.5, 12], [3.5, 13], [8.7, 49]]) },
          'PIB alto não vira arrecadação própria: os mineradores ficam muito abaixo da média do Pará.')),
        G('linhas', REAL(['C'], { indicadorAlvo: 'receita_cfem_declarada', titulo: 'Peso da CFEM na receita corrente, 2013–2024', sub: '% da receita corrente', fonte: 'Siconfi/FINBRA (DCA)', casas: 0, unidade: '%',
          rotulos: A13, series: RL(['C'], [[13.55, 8.00, 7.02, 5.67, 15.10, 48.70, 63.45, 64.24, 65.95, 39.85, 31.79, 35.45]]) })),
      ] },
      { id: 'gasto', titulo: 'Investimento público e despesa por função', pergunta: 'Em que as prefeituras gastam, por habitante, e quanto vira investimento?', cruzamento: true, graficos: [
        G('composicao', { indicadorAlvo: 'despesa_funcao_canaa', real: true, titulo: 'Canaã dos Carajás: despesa por função, 2013–2025', sub: '% da despesa total', fonte: 'Siconfi, via ' + PAL,
          categorias: ['Administração', 'Educação', 'Saúde', 'Urbanismo', 'Demais funções'], cores: ['#b88400', '#3d6fb0', '#0f8a72', '#c0407a', '#8a8f96'],
          linhas: [{ nome: '2013', partes: [12.23, 23.56, 23.36, 22.1, 18.75] }, { nome: '2014', partes: [19.62, 27.1, 22.49, 15.46, 15.33] }, { nome: '2015', partes: [18.51, 25.43, 25.03, 12.43, 18.6] }, { nome: '2016', partes: [16.92, 28.61, 25.92, 10.29, 18.26] }, { nome: '2017', partes: [18.9, 31.16, 26.82, 4.92, 18.2] }, { nome: '2018', partes: [33.23, 20.48, 20.96, 14.31, 11.02] }, { nome: '2019', partes: [31.79, 21.8, 20.02, 16.69, 9.7] }, { nome: '2020', partes: [27.06, 13.75, 18.29, 27.49, 13.41] }, { nome: '2021', partes: [28.18, 16.18, 22.82, 17.22, 15.6] }, { nome: '2022', partes: [7.78, 16.87, 15.85, 27.76, 31.74] }, { nome: '2023', partes: [7.96, 20.46, 14.02, 22.83, 34.73] }, { nome: '2024', partes: [4.99, 21.9, 15.47, 26.95, 30.69] }, { nome: '2025', partes: [7.31, 27.65, 22.09, 13.64, 29.31] }],
          nota: 'Demais funções obtidas por diferença. A fonte não traz essa divisão para os outros municípios.' }, true),
        G('linhas', { indicadorAlvo: 'despesa_pc_15', titulo: 'Urbanismo: despesa per capita (função 15), 2013–2024', sub: 'R$ por habitante', fonte: 'Siconfi (DCA, Anexo I-E)', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: L5(A13, [[480, 1450], [260, 2130], [180, 410], [160, 370], [260, 520]], 51, 0.1) }),
        G('linhas', REAL(['C', 'MIN', 'NMIN'], { indicadorAlvo: 'despesa_pc_20', titulo: 'Agricultura: despesa per capita (função 20), 2013–2024', sub: 'R$ por habitante', fonte: 'Siconfi', casas: 0, prefixo: true, unidade: 'R$ ',
          rotulos: A13, series: RL(['C', 'MIN', 'NMIN'], [[163, 23, 14, 13, 36, 49, 222, 410, 366, 463, 411, 603], [107, 108, 61, 55, 54, 58, 132, 123, 58, 64, 72, 64], [28, 72, 79, 47, 69, 51, 54, 54, 49, 72, 74, 65]]) })),
        G('linhas', { indicadorAlvo: 'percentual_investimento_na_despesa', titulo: 'Investimentos como % da despesa total, 2013–2024', sub: 'Obras, instalações e equipamentos (grupo 4.4)', fonte: 'Siconfi (DCA, Anexo I-D)', casas: 0, unidade: '%',
          rotulos: A13, series: L5(A13, [[9, 17], [7, 24], [6, 8], [6, 7], [7, 8]], 71, 0.15) }),
        G('barrasH', { indicadorAlvo: 'investimento_pago', titulo: 'Investimento per capita, 2024', sub: 'R$ por habitante', fonte: 'Siconfi (DCA, Anexo I-D)', casas: 0, prefixo: true, unidade: 'R$ ', itens: H5([1320, 2050, 290, 250, 360]) }),
      ] },
    ];


    // ---------- explorador da despesa por função e subfunção (dados fictícios até a DCA do Siconfi) ----------
    const FUNCOES = [
      ['01', 'Legislativa', [['031', 'Ação Legislativa'], ['032', 'Controle Externo']]],
      ['03', 'Essencial à Justiça', [['092', 'Representação Judicial e Extrajudicial']]],
      ['04', 'Administração', [['121', 'Planejamento e Orçamento'], ['122', 'Administração Geral'], ['123', 'Administração Financeira'], ['126', 'Tecnologia da Informação'], ['128', 'Formação de Recursos Humanos'], ['131', 'Comunicação Social']]],
      ['06', 'Segurança Pública', [['181', 'Policiamento'], ['182', 'Defesa Civil'], ['183', 'Informação e Inteligência']]],
      ['08', 'Assistência Social', [['241', 'Assistência ao Idoso'], ['242', 'Assistência ao Portador de Deficiência'], ['243', 'Assistência à Criança e ao Adolescente'], ['244', 'Assistência Comunitária']]],
      ['09', 'Previdência Social', [['272', 'Previdência do Regime Estatutário']]],
      ['10', 'Saúde', [['301', 'Atenção Básica'], ['302', 'Assistência Hospitalar e Ambulatorial'], ['303', 'Suporte Profilático e Terapêutico'], ['304', 'Vigilância Sanitária'], ['305', 'Vigilância Epidemiológica']]],
      ['12', 'Educação', [['361', 'Ensino Fundamental'], ['365', 'Educação Infantil'], ['362', 'Ensino Médio'], ['366', 'Educação de Jovens e Adultos'], ['367', 'Educação Especial'], ['364', 'Ensino Superior']]],
      ['13', 'Cultura', [['392', 'Difusão Cultural'], ['391', 'Patrimônio Histórico, Artístico e Arqueológico']]],
      ['15', 'Urbanismo', [['451', 'Infraestrutura Urbana'], ['452', 'Serviços Urbanos'], ['453', 'Transportes Coletivos Urbanos']]],
      ['16', 'Habitação', [['482', 'Habitação Urbana'], ['481', 'Habitação Rural']]],
      ['17', 'Saneamento', [['512', 'Saneamento Básico Urbano'], ['511', 'Saneamento Básico Rural']]],
      ['18', 'Gestão Ambiental', [['541', 'Preservação e Conservação Ambiental'], ['542', 'Controle Ambiental'], ['543', 'Recuperação de Áreas Degradadas']]],
      ['19', 'Ciência e Tecnologia', [['571', 'Desenvolvimento Científico'], ['573', 'Difusão do Conhecimento Científico e Tecnológico']]],
      ['20', 'Agricultura', [['606', 'Extensão Rural'], ['608', 'Promoção da Produção Agropecuária'], ['605', 'Abastecimento']]],
      ['22', 'Indústria', [['661', 'Promoção Industrial']]],
      ['23', 'Comércio e Serviços', [['695', 'Turismo'], ['691', 'Promoção Comercial']]],
      ['26', 'Transporte', [['782', 'Transporte Rodoviário']]],
      ['27', 'Desporto e Lazer', [['812', 'Desporto Comunitário'], ['813', 'Lazer'], ['811', 'Desporto de Rendimento']]],
      ['28', 'Encargos Especiais', [['843', 'Serviço da Dívida Interna'], ['846', 'Outros Encargos Especiais']]],
    ];
    // palavras do dia a dia que levam à função ou subfunção certa na busca
    const PALAVRAS = {
      '04': 'prefeitura gestao', '122': 'prefeitura secretarias custeio', '131': 'publicidade propaganda', '126': 'informatica sistemas',
      '06': 'guarda municipal violencia', '181': 'guarda municipal', '182': 'enchente desastre',
      '08': 'cras creas bolsa familia', '243': 'conselho tutelar crianca', '241': 'idosos', '244': 'cras',
      '09': 'aposentadoria pensao servidores', '10': 'sus', '301': 'posto de saude ubs postinho saude da familia psf', '302': 'hospital upa consultas exames',
      '303': 'remedios medicamentos farmacia vacinas', '305': 'dengue malaria vacinacao covid',
      '12': 'escola ensino', '361': 'escola fundamental merenda transporte escolar', '365': 'creche pre-escola pre escola',
      '362': 'escola ensino medio', '366': 'eja supletivo', '364': 'faculdade universidade',
      '13': 'cultura eventos festas', '15': 'obras cidade', '451': 'obras asfalto pavimentacao ruas pracas calcadas', '452': 'limpeza coleta de lixo iluminacao varricao',
      '453': 'onibus transporte publico', '16': 'casas moradia', '482': 'casas populares moradia', '17': 'agua esgoto', '512': 'esgoto agua tratamento drenagem',
      '18': 'meio ambiente', '541': 'parques floresta', '543': 'reflorestamento', '20': 'produtor rural', '606': 'assistencia tecnica produtor rural',
      '608': 'feira agricultura familiar', '23': 'turismo comercio', '26': 'estradas vicinais pontes', '782': 'estradas vicinais pontes',
      '27': 'esporte quadras', '812': 'quadras esporte', '28': 'dividas juros precatorios', '843': 'dividas juros emprestimos',
    };
    // peso de cada função na despesa e ajustes por localidade (P, C, RI, PA, BR)
    const PESO_F = { '01': 0.03, '03': 0.006, '04': 0.13, '06': 0.012, '08': 0.035, '09': 0.05, '10': 0.22, '12': 0.24, '13': 0.01, '15': 0.12, '16': 0.008,
      '17': 0.02, '18': 0.008, '19': 0.002, '20': 0.012, '22': 0.004, '23': 0.006, '26': 0.02, '27': 0.012, '28': 0.03 };
    const AJUSTE = { '06': [4, 4, 1, 1.2, 1], '15': [1.4, 1.9, 0.9, 0.9, 0.8], '17': [1.3, 3, 0.6, 0.7, 1.1], '20': [0.8, 2.5, 1.1, 1, 0.8], '19': [0.5, 0.5, 0.2, 0.3, 1.2] };
    const TOTAL_PC = [[3500, 7200], [4200, 15500], [2300, 4300], [2200, 4000], [2600, 4700]];   // R$/hab em 2013 e 2024
    const POP = [[176, 306], [31, 90], [51, 70], [38, 44], [34, 38]];                         // mil habitantes (médias por município)
    const ANOS_EXP = anos(2013, 2024).map(Number);
    const r2 = (a, b) => rnd(a * 7.31 + b * 13.17 + 0.5);
    const VAL = SER.map((s, k) => ANOS_EXP.map((ano, t) => {
      const total = TOTAL_PC[k][0] + (TOTAL_PC[k][1] - TOTAL_PC[k][0]) * (t / (ANOS_EXP.length - 1)) * (0.9 + 0.2 * r2(k, ano));
      const pesos = FUNCOES.map(([cod]) => PESO_F[cod] * ((AJUSTE[cod] || [1, 1, 1, 1, 1])[k]) * (0.78 + 0.44 * r2(k * 31 + Number(cod), t + 3)));
      const soma = pesos.reduce((a, b) => a + b, 0);
      const out = {};
      FUNCOES.forEach(([cod, , subs], f) => {
        const vf = total * pesos[f] / soma;
        const w = subs.map((sb, j) => (j === 0 ? 2.4 : 1) * (0.6 + 0.8 * r2(k * 11 + Number(sb[0]), t)));
        const sw = w.reduce((a, b) => a + b, 0);
        subs.forEach(([sc], j) => { out[sc] = vf * w[j] / sw; });
      });
      return out;
    }));
    const explorador = { tipo: 'explorador', largo: true, dados: {
      indicadorAlvo: 'despesa_funcao_liquidada',
      titulo: 'Explorador da despesa por função e subfunção', sub: 'Escolha a etapa, a medida e o ano; abra uma função para ver as subfunções e clique numa linha para ver a evolução',
      fonte: 'Siconfi (DCA, Anexo I-E)',
      nota: 'Lista de funções e subfunções conforme a Portaria 42/1999. Os valores ainda são fictícios: serão trocados pela despesa declarada pelos municípios na DCA do Siconfi.',
      funcoes: FUNCOES.map(([cod, nome, subs]) => ({ cod, nome, palavras: PALAVRAS[cod] || '', subs: subs.map(([c, n]) => ({ cod: c, nome: n, palavras: PALAVRAS[c] || '' })) })),
      anos: ANOS_EXP, pop: POP,
      // valor por habitante de uma subfunção (ou função, somando as subfunções) numa etapa
      valor(k, ano, cod, etapa) {
        const t = ANOS_EXP.indexOf(ano);
        const f = FUNCOES.find((x) => x[0] === cod);
        const liq = f ? f[2].reduce((a, [sc]) => a + VAL[k][t][sc], 0) : VAL[k][t][cod];
        const fator = etapa === 'empenhada' ? 1.05 + 0.07 * r2(k + 5, ano) : etapa === 'paga' ? 0.9 + 0.07 * r2(k + 9, ano) : 1;
        return liq * fator;
      },
    } };
    const temaGasto = secoes.find((s) => s.id === 'gasto');
    if (temaGasto) {
      temaGasto.graficos = [explorador, ...temaGasto.graficos.filter((g) => !/^Urbanismo: despesa per capita/.test(g.dados.titulo))];
    }

    return { SER, secoes };
}

