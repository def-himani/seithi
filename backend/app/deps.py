from typing import Annotated
from uuid import UUID

import httpx
from fastapi import Depends, Header, HTTPException, status

from app.config import get_settings


async def get_supabase_user_id(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> UUID | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        return None
    settings = get_settings()
    base = settings.supabase_url.rstrip("/")
    key = settings.supabase_anon_key or settings.supabase_service_key
    if not base or not key:
        return None
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(
            f"{base}/auth/v1/user",
            headers={"Authorization": f"Bearer {token}", "apikey": key},
        )
        if r.status_code != 200:
            return None
        data = r.json()
        uid = data.get("id")
        if not uid:
            return None
        return UUID(uid)


async def require_user(
    user_id: Annotated[UUID | None, Depends(get_supabase_user_id)],
) -> UUID:
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user_id
