# Seithi

Full-stack AI news platform: **Next.js 14** (App Router) + **FastAPI**, **Supabase** (Postgres + pgvector + Auth + Realtime), **Gemini** (embeddings + chat + lite tasks), **Upstash Redis** (search context cache), **APScheduler** ingestion every 15 minutes.

## Repo layout

| Path | Purpose |
|------|---------|
| `backend/` | FastAPI app (`app.main:app`), ingestion pipeline, RAG/chat/search |
| `frontend/` | Next.js UI — three-panel layout, Hin chat, feed, article, collections |
| `supabase/schema.sql` | Run once in Supabase SQL Editor |
| `.cursorrules` | Project memory for agents |
| `CHANGELOG.md` | Feature log |

## Prerequisites

- Python **3.12**
- Node **18+**
- Supabase project with SQL schema applied
- API keys: Gemini, NewsAPI (optional), Upstash (optional)

## 1. Database (Supabase)

1. Open **SQL Editor** in Supabase.
2. Paste and run `supabase/schema.sql`.
3. Enable **Realtime** for table `comments` (Database → Replication) so live comments work.
4. Create a public storage bucket for article images if you use uploads (optional); set `SUPABASE_STORAGE_URL` on the backend to the public object URL prefix.

If the auth trigger fails on your Postgres version, try replacing `execute function` with `execute procedure` in the trigger definition.

## 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Copy `backend/.env.example` → `backend/.env` and fill values (never commit real secrets).

Important env vars:

- `DATABASE_URL` — Supabase Postgres connection string (often append `?sslmode=require`).
- `CORS_ORIGINS` — comma-separated list of allowed browser origins (e.g. `http://localhost:3000`). Defaults are set in code for local dev; set this in production to your Next.js URL.
- `GEMINI_API_KEY`
- `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_ANON_KEY` (anon used to validate user JWTs on protected routes)
- `NEWSAPI_KEY`, `UPSTASH_REDIS_*` — optional but recommended

Run:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On startup, if `DATABASE_URL` is set, the scheduler runs ingestion on an interval (default **15 minutes**) and kicks off an initial ingest job.

**Manual ingest** (same pool wiring as the app — `get_pool()` works inside the pipeline):

```bash
cd backend
python scripts/ingest.py
```

## 3. Frontend

```bash
cd frontend
cp .env.example .env.local
# set NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY, NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## API surface (backend)

All under `/api/…` as in the product spec, including:

- `GET /api/feed` — category (`latest` | `trending`), genre, date range, pagination
- `POST /api/search` — semantic RAG answer (streamed `text/plain`)
- `POST /api/chat` — Hin (snippets + Gemini 2.5 Flash)
- `GET|POST /api/articles/...`, `POST .../summarise`, `GET .../related`, `POST .../answer` (in-article Q&A)
- Comments, collections (including `GET /api/collections/{id}/articles`), user articles, profile, trending, meta

## Design notes

- **Dark mode** default (`html.dark`).
- **Hin** chat is **stateless** on the server; messages live in Zustand and clear when the panel is closed.
- **Voice** uses the **Web Speech API** in the browser (TopBar search, Hin, article Q&A).
- Embeddings are **768-d** via **`gemini-embedding-001`** + `output_dimensionality=768` (pgvector `vector(768)`). Legacy `text-embedding-004` in env is remapped automatically.
- If ingest logs **`429 RESOURCE_EXHAUSTED`**, you’ve hit Gemini quota/rate limits (not a code bug). Lower **`INGEST_WORKER_CONCURRENCY`** (e.g. `1`), wait for quota reset, or enable billing / a higher tier. The API layer retries **429/503** with exponential backoff (`GEMINI_RETRY_*` in `.env.example`).

## Deployment

- **Frontend:** Vercel — project root `frontend/`, set env vars from `.env.example`.
- **Backend:** Render — root `backend/`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, same env as `.env.example`.

## License

Private / your choice — add a `LICENSE` file if needed.
