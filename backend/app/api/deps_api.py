from typing import AsyncIterator

import asyncpg
from fastapi import HTTPException

from app.database import get_pool


async def db_conn() -> AsyncIterator[asyncpg.Connection]:
    try:
        pool = await get_pool()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    async with pool.acquire() as conn:
        yield conn
