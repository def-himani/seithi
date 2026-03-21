from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps_api import db_conn
from app.deps import require_user
from app.models.schemas import CollectionCreate, SaveArticleRequest
from app.services import article_db

router = APIRouter(tags=["collections"])


@router.get("/api/collections/{collection_id}/articles")
async def collection_items(
    collection_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    ids = await article_db.collection_article_ids(conn, collection_id, user_id)
    items = await article_db.fetch_articles_by_ids(conn, ids)
    return {"items": [i.model_dump(mode="json") for i in items]}


@router.get("/api/collections")
async def list_cols(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    return {"items": await article_db.list_collections(conn, user_id)}


@router.post("/api/collections")
async def create_col(
    payload: CollectionCreate,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    return await article_db.create_collection(conn, user_id, payload.name.strip())


@router.delete("/api/collections/{collection_id}")
async def delete_col(
    collection_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    ok = await article_db.delete_collection_owned(conn, collection_id, user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Collection not found")
    return {"deleted": True}


@router.post("/api/collections/{collection_id}/articles")
async def save_article(
    collection_id: UUID,
    payload: SaveArticleRequest,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    if not payload.article_id and not payload.user_article_id:
        raise HTTPException(status_code=400, detail="article_id or user_article_id required")
    ok = await article_db.save_article_to_collection(
        conn,
        collection_id=collection_id,
        user_id=user_id,
        article_id=payload.article_id,
        user_article_id=payload.user_article_id,
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Collection not found")
    return {"saved": True}


@router.delete("/api/collections/{collection_id}/articles/{article_id}")
async def remove_article(
    collection_id: UUID,
    article_id: UUID,
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    user_id: Annotated[UUID, Depends(require_user)],
):
    ok = await article_db.remove_article_from_collection(
        conn, collection_id=collection_id, user_id=user_id, article_id=article_id
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"deleted": True}
