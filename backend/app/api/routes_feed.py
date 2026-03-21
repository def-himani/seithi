from datetime import datetime
from typing import Annotated, Optional

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps_api import db_conn
from app.services import article_db

router = APIRouter(tags=["feed"])


@router.get("/api/feed")
async def feed(
    conn: Annotated[asyncpg.Connection, Depends(db_conn)],
    category: Optional[str] = None,
    genre: Optional[str] = None,
    from_date: Optional[str] = Query(default=None, alias="from"),
    to_date: Optional[str] = Query(default=None, alias="to"),
    limit: int = Query(default=20, le=100),
    offset: int = 0,
):
    fd = None
    td = None
    if from_date:
        try:
            fd = datetime.fromisoformat(from_date.replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid from date") from exc
    if to_date:
        try:
            td = datetime.fromisoformat(to_date.replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid to date") from exc
    items, total = await article_db.fetch_feed(
        conn,
        category_slug=category,
        genre_slug=genre,
        from_date=fd,
        to_date=td,
        limit=limit,
        offset=offset,
    )
    return {"items": [i.model_dump(mode="json") for i in items], "total": total}
