# Frontend · Observatório da CFEM

Aplicação web em **React + TypeScript + Vite** com **CSS Modules** e **Plotly.js**, consumindo exclusivamente a camada publicada pela API do Observatório (`docs/api/openapi-producao.yaml`).

## Como executar localmente

```powershell
cd frontend
npm install
npm run dev
```

A aplicação sobe em `http://localhost:5173`.

### Conectando à API local (`backend/`)

Em outro terminal na raiz do repositório `observatorio-cfem`:

```powershell
uv run --project backend uvicorn observatorio.api.main:app --reload
```

O `vite.config.ts` já redireciona `/api` e `/saude` para `http://127.0.0.1:8000` automaticamente durante o `npm run dev`. Para apontar para outra URL (ex.: produção), copie `.env.example` para `.env` e defina `VITE_API_URL`.

## Scripts disponíveis

- `npm run dev` — servidor de desenvolvimento (Vite)
- `npm run typecheck` — conferência estrita de tipos TypeScript (`tsc --noEmit`)
- `npm run build` — validação TypeScript + build de produção em `dist/`
- `npm run preview` — pré-visualização local do build
