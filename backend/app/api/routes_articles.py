from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps_api import db_conn
from app.deps import require_user
from app.models.schemas import CommentCreate
from app.services import article_db
from app.services import gemini_svc

router = APIRouter(tags=["articles"])


class ArticleAnswerRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@router.get("/api/articles/{article_id}")
async def get_article(
    article_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    row = await article_db.fetch_article_by_id(conn, article_id)
    if not row:
        raise HTTPException(status_code=404, detail="Article not found")
    await article_db.increment_article_views(conn, article_id)
    row.view_count += 1
    return row.model_dump(mode="json")


@router.post("/api/articles/{article_id}/summarise")
async def summarise(
    article_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    row = await article_db.fetch_article_by_id(conn, article_id)
    if not row:
        raise HTTPException(status_code=404, detail="Article not found")
    bullets = await gemini_svc.run_sync_embed(
        gemini_svc.summarise_bullets,
        row.title,
        row.content or row.summary or "",
    )
    return {"bullets": bullets}


@router.post("/api/articles/{article_id}/answer")
async def answer_within_article(
    article_id: UUID,
    payload: ArticleAnswerRequest,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    row = await article_db.fetch_article_by_id(conn, article_id)
    if not row:
        raise HTTPException(status_code=404, detail="Article not found")
    body = f"{row.title}\n\n{row.content or row.summary or ''}"[:12000]
    reply = await gemini_svc.run_sync_embed(
        gemini_svc.chat_with_context,
        payload.question,
        [],
        [
            {
                "title": row.title,
                "gist": (row.summary or body[:500]),
                "url": row.url,
            }
        ],
    )
    return {"answer": reply}


@router.get("/api/articles/{article_id}/related")
async def related(
    article_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    items = await article_db.related_by_embedding(conn, article_id, limit=5)
    return {"items": [i.model_dump(mode="json") for i in items]}


@router.get("/api/articles/{article_id}/comments")
async def comments_list(
    article_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    return {"items": await article_db.list_comments(conn, article_id)}


@router.post("/api/articles/{article_id}/comments")
async def comments_post(
    article_id: UUID,
    payload: CommentCreate,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    return await article_db.insert_comment(conn, user_id=user_id, article_id=article_id, content=payload.content)


@router.delete("/api/articles/{article_id}/comments/{comment_id}")
async def comments_delete(
    article_id: UUID,
    comment_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    ok = await article_db.delete_comment_if_owner(conn, comment_id=comment_id, user_id=user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Comment not found")
    return {"deleted": True}
