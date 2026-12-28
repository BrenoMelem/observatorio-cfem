# Front-end · Observatório da CFEM

Aplicação web em **React 19 + TypeScript + Vite 6 + Plotly.js + jsPDF** ([ADR-019](../docs/adr/ADR-019-arquitetura-frontend-e-integracao-api.md)). Os tokens CSS globais ficam em `src/Styles/GlobalVariables.css`, e os estilos específicos de cada página/componente (`HomePage.css`, `DimensaoPage.css`, `Assistente.css`) são injetados sob demanda com `?inline` pelo hook `useEstilo` (`src/Hooks/useEstilo.ts`).

## Pré-requisitos

- Node.js 20+ e npm (recomendado Node 22 LTS)
- Para rodar junto com a API local: `uv` e Python 3.12 (ou Docker), conforme `backend/README.md`

## Como executar localmente

A partir da raiz do repositório:

```bash
cd frontend
npm ci
npm run dev
```

A aplicação sobe em `http://localhost:5173`.

## Conectando à API local (`backend/`)

Em outro terminal, na raiz do repositório `observatorio-cfem`, suba a API FastAPI (com um pacote publicado válido em `output/observatorio/publicado/` ou no caminho definido em `OBS_PUBLICADO_DIR`):

```bash
uv run --project backend uvicorn observatorio.api.main:app --reload
```

Ou com Docker Compose (ambiente provisório do ADR-015), também da raiz. O compose exige um `.env` com `POSTGRES_PASSWORD`; crie-o a partir do exemplo e troque as senhas:

```bash
cp backend/.env.example .env
docker compose up --build
```

O compose sobe só a API (porta 8000) e o PostgreSQL; o front-end continua rodando com `npm run dev`. O pacote publicado entra por volume, de `output/observatorio/publicado/` ou do caminho em `OBS_PUBLICADO_HOST`.

O que cada tela consulta, como ler as respostas e o que a API ainda não entrega: [consumo-da-api-pelo-frontend.md](../docs/guias/consumo-da-api-pelo-frontend.md).

### Proxy local vs. `VITE_API_URL` (CORS)

- **Modo padrão (recomendado em desenvolvimento):** deixe `VITE_API_URL` vazio. O `vite.config.ts` redireciona automaticamente `/api` e `/saude` para `http://127.0.0.1:8000`, sem necessidade de configurar CORS.
- **Apontando para outra origem:** copie `.env.example` para `.env` dentro de `frontend/` e defina `VITE_API_URL` (por exemplo, `VITE_API_URL=http://127.0.0.1:8000`). Nesse caso, o backend precisa liberar a origem do navegador na variável de ambiente `OBS_CORS_ORIGENS` (por exemplo, `OBS_CORS_ORIGENS=http://localhost:5173`), conforme `backend/README.md`.

## Scripts disponíveis

- `npm run dev` — servidor de desenvolvimento (Vite)
- `npm run typecheck` — conferência estrita de tipos TypeScript (`tsc --noEmit`)
- `npm run build` — validação TypeScript (`tsc -b`) + build de produção em `dist/`
- `npm run preview` — pré-visualização local do build
