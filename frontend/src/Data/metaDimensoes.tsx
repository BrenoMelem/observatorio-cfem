import type { ReactNode } from "react";
import type { DadosDimensao, DimensaoId } from "../Types/dimensao";
import { dadosSocial } from "./dadosSocial";
import { dadosEconomica } from "./dadosEconomica";
import { dadosAmbiental } from "./dadosAmbiental";
import { dadosInstitucional } from "./dadosInstitucional";

export interface MetaDimensao {
  id: DimensaoId;
  titulo: string;
  titleDoc: string;
  metaDesc: string;
  cor: string;
  corFundo: string;
  descricao: string;
  icone: ReactNode;
  carregarDados: () => DadosDimensao;
}

export const META_DIMENSOES: Record<DimensaoId, MetaDimensao> = {
  social: {
    id: "social",
    titulo: "Social",
    titleDoc: "Dimensão Social · Observatório da CFEM",
    metaDesc:
      "Protótipo da dimensão social do Observatório da CFEM: indicadores de Parauapebas e Canaã dos Carajás comparados à RI Carajás, ao Pará e ao Brasil.",
    cor: "#0e7c86",
    corFundo: "#e2f4f5",
    descricao:
      "População, trabalho e renda, educação, saúde, pobreza, segurança e moradia. Em cada tema, o gasto da prefeitura (Siconfi) aparece ao lado dos indicadores de resultado.",
    icone: (
      <svg
        width="32"
        height="32"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <circle cx="9" cy="8" r="3.2" />
        <path d="M3.5 19c0-3 2.5-5.2 5.5-5.2s5.5 2.2 5.5 5.2" />
        <circle cx="17" cy="9" r="2.4" />
        <path d="M15.5 13.9c2.6-.4 5 1.4 5 4.6" />
      </svg>
    ),
    carregarDados: dadosSocial,
  },
  economica: {
    id: "economica",
    titulo: "Econômica",
    titleDoc: "Dimensão Econômica · Observatório da CFEM",
    metaDesc:
      "Protótipo da dimensão econômica do Observatório da CFEM: indicadores de Parauapebas e Canaã dos Carajás comparados à RI Carajás, ao Pará e ao Brasil.",
    cor: "#9a6a00",
    corFundo: "#fbf0d9",
    descricao:
      "Crescimento, dependência das commodities, finanças das prefeituras e em que elas gastam. A pergunta de fundo: a economia local está se preparando para depois da mineração?",
    icone: (
      <svg
        width="32"
        height="32"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M12 3v18" />
        <path d="M16.5 7.5c0-1.7-2-3-4.5-3s-4.5 1.3-4.5 3 1.6 2.6 4.5 3.2 4.5 1.6 4.5 3.3-2 3-4.5 3-4.5-1.3-4.5-3" />
      </svg>
    ),
    carregarDados: dadosEconomica,
  },
  ambiental: {
    id: "ambiental",
    titulo: "Ambiental",
    titleDoc: "Dimensão Ambiental · Observatório da CFEM",
    metaDesc:
      "Protótipo da dimensão ambiental do Observatório da CFEM: indicadores de Parauapebas e Canaã dos Carajás comparados à RI Carajás, ao Pará e ao Brasil.",
    cor: "#2f7d4f",
    corFundo: "#e3f2e8",
    descricao:
      "Uso do território, perda de floresta, emissões e saneamento. O gasto em saneamento e gestão ambiental aparece ao lado do acesso real aos serviços.",
    icone: (
      <svg
        width="32"
        height="32"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M12 21v-7" />
        <path d="M12 14c-4 0-6-3-6-6.5C6 5 8.5 3 12 3s6 2 6 4.5C18 11 16 14 12 14z" />
      </svg>
    ),
    carregarDados: dadosAmbiental,
  },
  institucional: {
    id: "institucional",
    titulo: "Institucional",
    titleDoc: "Dimensão Institucional · Observatório da CFEM",
    metaDesc:
      "Protótipo da dimensão institucional do Observatório da CFEM: indicadores de Parauapebas e Canaã dos Carajás comparados à RI Carajás, ao Pará e ao Brasil.",
    cor: "#4b5a78",
    corFundo: "#e8ebf1",
    descricao:
      "Sustentabilidade, capacidade de gestão e transparência. Receita alta garante desenvolvimento? Os índices compostos ajudam a responder.",
    icone: (
      <svg
        width="32"
        height="32"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <rect x="3.5" y="7.5" width="17" height="12" rx="2" />
        <path d="M9 7.5V5.5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5.5v2" />
        <path d="M9.5 7.5v12M14.5 7.5v12" />
      </svg>
    ),
    carregarDados: dadosInstitucional,
  },
};

export const ORDEM_DIMENSOES: DimensaoId[] = [
  "social",
  "economica",
  "ambiental",
  "institucional",
];
