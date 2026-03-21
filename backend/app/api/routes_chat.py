import re
from typing import Annotated, Any

import asyncpg
from fastapi import APIRouter, Depends

from app.api.deps_api import db_conn
from app.models.schemas import ChatRequest
from app.services import gemini_svc
from app.services.article_db import vector_search_articles

router = APIRouter(tags=["chat"])


def _gist(text: str) -> str:
    text = (text or "").strip()
    parts = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(parts[:2])[:400]


@router.post("/api/chat")
async def hin_chat(
    payload: ChatRequest,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    qemb = await gemini_svc.run_sync_embed(gemini_svc.embed_text, payload.message)
    rows = await vector_search_articles(conn, qemb, limit=10)
    snippets: list[dict[str, Any]] = []
    for r in rows[:5]:
        body = r["summary"] or (r["content"] or "")[:1200]
        snippets.append(
            {
                "article_id": str(r["id"]),
                "title": r["title"],
                "gist": _gist(body),
                "url": r["url"],
            }
        )
    if not snippets:
        snippets.append(
            {"article_id": "", "title": "No articles yet", "gist": "Run ingestion or check your database.", "url": ""}
        )
    reply = await gemini_svc.run_sync_embed(
        gemini_svc.chat_with_context,
        payload.message,
        payload.history,
        snippets,
    )
    return {"assistant": reply, "snippets": snippets}
