/**
 * Tradução de códigos internos, siglas de regras e termos técnicos
 * para linguagem clara voltada ao leitor do portal (F24 / RN-ENT-04 / RN-ENT-05).
 */

export const NOMES_MUNICIPIOS_RI: Record<string, string> = {
  "1501576": "Bom Jesus do Tocantins",
  "1501758": "Brejo Grande do Araguaia",
  "1502152": "Canaã dos Carajás",
  "1502772": "Curionópolis",
  "1502954": "Eldorado do Carajás",
  "1504208": "Marabá",
  "1505494": "Palestina do Pará",
  "1505536": "Parauapebas",
  "1505635": "Piçarra",
  "1507151": "São Domingos do Araguaia",
  "1507458": "São Geraldo do Araguaia",
  "1507508": "São João do Araguaia",
};

const NOMES_INDICADORES: Record<string, string> = {
  cfem_arrecadada: "CFEM arrecadada",
  preco_minerio_ferro_contrato: "Preço do minério de ferro (contrato)",
  preco_minerio_ferro_spot: "Preço do minério de ferro (spot)",
  preco_cobre: "Preço do cobre",
  pib: "PIB municipal",
  pib_impostos_liquidos: "Impostos líquidos sobre produtos (PIB)",
  vab_total: "Valor adicionado bruto total",
  vab_agropecuaria: "Valor adicionado — Agropecuária",
  vab_industria: "Valor adicionado — Indústria",
  vab_servicos: "Valor adicionado — Serviços",
  vab_administracao_publica: "Valor adicionado — Administração pública",
  despesa_funcao_empenhada: "Despesa por função (empenhada)",
  despesa_funcao_liquidada: "Despesa por função (liquidada)",
  despesa_funcao_paga: "Despesa por função (paga)",
  receita_cfem_declarada: "Receita de CFEM declarada",
  receita_cfem_declarada_dca: "Receita de CFEM declarada na DCA (2013 a 2018)",
  percentual_cfem_declarada_dca_na_receita_corrente: "CFEM declarada na DCA (% da receita corrente, 2013 a 2018)",
  receita_corrente_bruta: "Receita corrente bruta",
  receita_corrente_liquida_fundeb: "Receita corrente líquida do FUNDEB",
  cota_parte_icms: "Cota-parte do ICMS",
  investimento_pago: "Investimento público pago",
  percentual_investimento_na_despesa: "Investimentos (% da despesa total)",
  impostos_proprios: "Impostos próprios",
  iptu: "IPTU",
  issqn: "ISSQN",
  cota_parte_fpm: "Cota-parte do FPM",
  transferencias_sus: "Transferências do SUS",
  transferencias_fundeb: "Transferências do FUNDEB",
  percentual_impostos_na_receita_corrente: "Impostos próprios (% da receita corrente)",
  percentual_impostos_no_pib: "Impostos próprios (% do PIB)",
  populacao_estimada: "População estimada",
};

const MESES_CURTOS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

export function nomeMesCurto(mes: number): string {
  return MESES_CURTOS[mes - 1] ?? String(mes);
}

export function formatarDataPtBr(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? `${m[3]}/${m[2]}/${m[1]}` : null;
}

export function nomeIndicadorParaLeitor(codigo: string): string {
  if (NOMES_INDICADORES[codigo]) return NOMES_INDICADORES[codigo];
  const limpo = codigo.replace(/_/g, " ");
  return limpo.charAt(0).toUpperCase() + limpo.slice(1);
}

/**
 * Limpa termos de engenharia (códigos IBGE, RN-xxx, nomes de campos em crase,
 * "API", "camada publicada", "backend") preservando a informação útil ao leitor.
 */
export function formatarTextoParaLeitor(texto: string): string {
  let out = texto.trim();
  if (!out) return out;

  // Substitui "1505536/2026" por "Parauapebas (2026)"
  out = out.replace(/\b(\d{7})\/(\d{4})\b/g, (_m, cod: string, ano: string) => {
    const nome = NOMES_MUNICIPIOS_RI[cod];
    return nome ? `${nome} (${ano})` : `Município ${cod} (${ano})`;
  });

  // Substitui códigos IBGE soltos da RI pelo nome do município
  out = out.replace(/\b(\d{7})\b/g, (cod) => NOMES_MUNICIPIOS_RI[cod] ?? cod);

  // Remove referências entre parênteses a códigos internos de regras (RN-xxx)
  out = out.replace(/\s*\((?:[^()]*\bRN-[A-Z]+-\d+[^()]*)\)/g, "");
  out = out.replace(/\bRN-[A-Z]+-\d+\b/g, "");

  // Substitui expressões técnicas comuns em notas/motivos/lacunas
  out = out
    .replace(/\bpara esta camada\b/gi, "no portal")
    .replace(/\bnesta camada\b/gi, "no portal")
    .replace(/\bna camada publicada\b/gi, "no portal")
    .replace(/\bda camada publicada\b/gi, "dos dados oficiais")
    .replace(/\bda API CFEM\b/gi, "da CFEM")
    .replace(/\bpela API\b/gi, "nos dados oficiais")
    .replace(/\bda API\b/gi, "dos dados oficiais")
    .replace(/\bna API\b/gi, "nos dados oficiais")
    .replace(/\bbackend\b/gi, "servidor de dados")
    .replace(/filtre por `categoria` antes de somar/gi, "escolha o nível de detalhe antes de somar")
    .replace(/,\s*grupos `_br`/gi, "")
    .replace(/`nivel_territorial`\s*=\s*`grupo`/gi, "as médias de comparação")
    .replace(/`nivel_territorial`\s*=\s*`RI`/gi, "a região do Carajás")
    .replace(/`mes_referencia`/gi, "o mês de referência")
    .replace(/`conta_contabil`/gi, "o código contábil")
    .replace(/`conferencia`/gi, "a situação de conferência")
    .replace(/`municipios_na_media`/gi, "o número de municípios na média")
    .replace(/`aviso`/gi, "a nota de aviso")
    .replace(/`([^`]+)`/g, "$1");

  // Normaliza espaços e pontuação redundante
  out = out
    .replace(/\s{2,}/g, " ")
    .replace(/\s+([.,;:])/g, "$1")
    .trim();

  return out;
}
