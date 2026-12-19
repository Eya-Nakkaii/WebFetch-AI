# ResearchFlow AI — frontend

React + TypeScript + Vite, plain CSS (no UI framework). Talks to the existing FastAPI backend (`../api.py`) over HTTP; the Streamlit app (`../app.py`) still works unchanged as a fallback.

## Run locally

```bash
npm install
npm run dev
```

The dev server proxies `/api/*` to `http://localhost:8000` with the prefix stripped (see `vite.config.ts`), so start the backend separately:

```bash
# from the repo root
python -m uvicorn api:app --reload --port 8000
```

Open `http://localhost:5173`.

## Production

Build with `npm run build` (outputs to `dist/`). Set `VITE_API_BASE_URL` to the deployed API's full URL (e.g. `https://researchflow-api.onrender.com`) at build time — there is no dev proxy in a static production build. See `.env.example`.

The backend must allow the frontend's origin via `ALLOWED_ORIGINS` (see the repo root's `.env.example`); no cookies are used; the API is reached with a CORS-enabled `fetch`, so if you deploy the frontend on its own origin (Vercel, Netlify, Render static site...), set that origin there instead of `*`.

## Session

Each browser tab generates a random id on first load, kept in `sessionStorage`, sent as `X-Session-Id` on every request. It scopes uploaded documents and search to that session — the same mechanism the Streamlit app uses.
