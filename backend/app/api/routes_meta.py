from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends

from app.api.deps_api import db_conn
from app.services import article_db

router = APIRouter(tags=["meta"])


@router.get("/api/trending")
async def trending(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    items = await article_db.list_trending(conn, limit=20)
    return {"items": [i.model_dump(mode="json") for i in items]}


@router.get("/api/sources")
async def sources(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    return {"items": await article_db.list_sources(conn)}


@router.get("/api/genres")
async def genres(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    return {"items": await article_db.list_genres(conn)}


@router.get("/api/categories")
async def categories(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
):
    return {"items": await article_db.list_categories(conn)}
