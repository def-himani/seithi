import asyncio
import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_articles import router as articles_router
from app.api.routes_chat import router as chat_router
from app.api.routes_collections import router as collections_router
from app.api.routes_feed import router as feed_router
from app.api.routes_meta import router as meta_router
from app.api.routes_search import router as search_router
from app.api.routes_user import router as user_router
from app.config import get_settings
from app.database import close_db, init_db, pool_ready
from app.pipeline.processor import run_ingestion_cycle

log = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    pool = await init_db()
    if pool is not None:
        scheduler.add_job(
            run_ingestion_cycle,
            "interval",
            minutes=max(1, settings.ingest_interval_minutes),
            id="ingest_news",
            replace_existing=True,
        )
        scheduler.start()
        asyncio.create_task(run_ingestion_cycle())
    elif settings.database_url:
        log.warning("DATABASE_URL is set but connection failed — scheduler and ingest are disabled until DB is reachable.")
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)
    await close_db()


app = FastAPI(title="Seithi API", version="1.0.0", lifespan=lifespan)

_settings = get_settings()
_cors_raw = (_settings.cors_origins or "").strip()
if _cors_raw:
    _cors_list = [o.strip() for o in _cors_raw.split(",") if o.strip()]
else:
    _cors_list = ["http://localhost:3000", "http://127.0.0.1:3000"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(feed_router)
app.include_router(search_router)
app.include_router(chat_router)
app.include_router(articles_router)
app.include_router(meta_router)
app.include_router(collections_router)
app.include_router(user_router)


@app.get("/health")
async def health():
    return {"status": "ok", "database": "up" if pool_ready() else "down"}
