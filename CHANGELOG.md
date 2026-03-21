# Changelog

## 2026-03-20

- **Backend:** Full FastAPI app with asyncpg + pgvector, modular routes (feed, search, chat, articles, comments, collections, user articles, profile, meta).
- **AI:** Gemini `text-embedding-004`, `gemini-2.5-flash`, `gemini-2.5-flash-lite` for classification, summaries, chat, and streamed RAG answers.
- **Ingestion:** RSS (configured feeds), NewsAPI, Bing News RSS, Trafilatura extraction, English filter, dedupe, scheduled ingest (APScheduler).
- **Cache:** Upstash Redis for search context snippets (5-minute TTL).
- **Database:** `supabase/schema.sql` with partial unique indexes for `collection_articles`.
- **Frontend:** Next.js 14 App Router, Tailwind + shadcn-style UI, TanStack Query, Zustand, three-panel shell, feed with filters + infinite scroll, article page (summary, Q&A, voice, related, comments + Realtime), collections + save modal, create/profile/login, shared user articles.
- **Tooling:** `.env.example` files, `.gitignore`, ESLint for Next, production build verified.
