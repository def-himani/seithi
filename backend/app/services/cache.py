import asyncio
import hashlib
import json
from typing import Any

from upstash_redis import Redis

from app.config import get_settings

_redis: Redis | None = None


def _client() -> Redis | None:
    global _redis
    settings = get_settings()
    if not settings.upstash_redis_rest_url or not settings.upstash_redis_rest_token:
        return None
    if _redis is None:
        _redis = Redis(url=settings.upstash_redis_rest_url, token=settings.upstash_redis_rest_token)
    return _redis


def search_cache_key(query: str) -> str:
    h = hashlib.sha256(query.strip().lower().encode()).hexdigest()[:48]
    return f"search:{h}"


async def cache_get_json(key: str) -> Any | None:
    client = _client()
    if not client:
        return None
    try:
        raw = await asyncio.to_thread(client.get, key)
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode()
        return json.loads(raw)
    except Exception:
        return None


async def cache_set_json(key: str, value: Any, ttl_seconds: int) -> None:
    client = _client()
    if not client:
        return
    try:
        await asyncio.to_thread(client.set, key, json.dumps(value), ex=ttl_seconds)
    except Exception:
        pass
