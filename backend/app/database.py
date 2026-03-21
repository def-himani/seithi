import logging

import asyncpg
from pgvector.asyncpg import register_vector

from app.config import get_settings

log = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None


async def _init_connection(conn: asyncpg.Connection) -> None:
    await register_vector(conn)


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        raise RuntimeError("Database pool not initialized")
    return _pool


def pool_ready() -> bool:
    return _pool is not None


async def init_db() -> asyncpg.Pool | None:
    global _pool
    settings = get_settings()
    if not settings.database_url:
        log.warning("DATABASE_URL is not set — API data routes will return 503 until it is configured.")
        return None
    try:
        _pool = await asyncpg.create_pool(
            settings.database_url,
            min_size=1,
            max_size=10,
            statement_cache_size=0,
            init=_init_connection,
        )
        log.info("Connected to PostgreSQL.")
        return _pool
    except (OSError, TimeoutError, asyncpg.PostgresError) as e:
        _pool = None
        log.error(
            "Could not connect to PostgreSQL (%s: %s). "
            "Check DATABASE_URL (host must resolve; for Supabase use db.<project>.supabase.co and often append ?sslmode=require). "
            "Server will start; fix the URL and restart.",
            type(e).__name__,
            e,
        )
        return None
    except Exception as e:
        _pool = None
        log.exception("Unexpected error creating DB pool: %s", e)
        return None


async def close_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
