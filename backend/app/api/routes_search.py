from typing import Annotated, AsyncIterator

import asyncpg
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps_api import db_conn
from app.config import get_settings
from app.models.schemas import SearchRequest
from app.services import gemini_svc
from app.services.article_db import vector_search_articles
from app.services.cache import cache_get_json, cache_set_json, search_cache_key

router = APIRouter(tags=["search"])


@router.post("/api/search")
async def semantic_search(
    payload: SearchRequest,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    settings = get_settings()
    key = search_cache_key(payload.query)
    cached = await cache_get_json(key)
    context_blocks: list[str] = []
    if cached and isinstance(cached.get("blocks"), list):
        context_blocks = [str(b) for b in cached["blocks"]]
    else:
        qemb = await gemini_svc.run_sync_embed(gemini_svc.embed_text, payload.query)
        rows = await vector_search_articles(conn, qemb, limit=10)
        for r in rows:
            title = r["title"] or ""
            summary = (r["summary"] or "")[:800]
            src = r["source_name"] or ""
            context_blocks.append(f"{title} ({src})\n{summary}\nURL: {r['url']}")
        await cache_set_json(key, {"blocks": context_blocks}, settings.search_cache_ttl_seconds)

    async def gen() -> AsyncIterator[bytes]:
        async for chunk in gemini_svc.stream_answer_rag(payload.query, context_blocks):
            yield chunk.encode("utf-8")

    return StreamingResponse(gen(), media_type="text/plain; charset=utf-8")
