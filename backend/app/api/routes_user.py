from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps_api import db_conn
from app.deps import require_user
from app.models.schemas import UserArticleCreate, UserArticleUpdate
from app.services import article_db

router = APIRouter(tags=["user"])


@router.get("/api/user-articles")
async def list_ua(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    return {"items": await article_db.list_user_articles(conn, user_id)}


@router.post("/api/user-articles")
async def create_ua(
    payload: UserArticleCreate,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    return await article_db.create_user_article(
        conn,
        user_id,
        payload.title,
        payload.content,
        payload.image_url,
        payload.published,
    )


@router.put("/api/user-articles/{article_id}")
async def update_ua(
    article_id: UUID,
    payload: UserArticleUpdate,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    row = await article_db.update_user_article(
        conn,
        user_id,
        article_id,
        title=payload.title,
        content=payload.content,
        image_url=payload.image_url,
        published=payload.published,
    )
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.delete("/api/user-articles/{article_id}")
async def delete_ua(
    article_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    ok = await article_db.delete_user_article(conn, user_id, article_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"deleted": True}


@router.get("/api/user-articles/share/{share_token}")
async def share_ua(
    share_token: str,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    row = await article_db.get_user_article_by_share(conn, share_token)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    return row


@router.get("/api/profile")
async def profile(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    return await article_db.profile_stats(conn, user_id)
