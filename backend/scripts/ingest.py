#!/usr/bin/env python3
"""
One-off ingestion run. From the backend directory:

    python scripts/ingest.py

Or from the repo root:

    python backend/scripts/ingest.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Backend root (directory that contains `app/`)
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def _bootstrap_env() -> None:
    from dotenv import load_dotenv

    env_path = BACKEND_ROOT / ".env"
    print(f"[ingest] Loading environment from {env_path}")
    load_dotenv(env_path)
    # Settings are cached; clear so .env is picked up after load_dotenv
    try:
        from app.config import get_settings

        get_settings.cache_clear()
    except Exception:
        pass


async def main() -> None:
    _bootstrap_env()

    from app.config import get_settings
    from app.database import close_db, init_db, pool_ready
    from app.pipeline.processor import run_ingestion_cycle

    settings = get_settings()
    if not settings.database_url:
        print("[ingest] ERROR: DATABASE_URL is not set in .env")
        sys.exit(1)

    print("[ingest] Initializing asyncpg pool (DATABASE_URL host is configured)…")
    pool = await init_db()
    if pool is None or not pool_ready():
        print("[ingest] ERROR: Could not create pool. Check DATABASE_URL and network/SSL.")
        sys.exit(1)

    print("[ingest] Pool ready — get_pool() is wired to this pool.")

    try:
        print("[ingest] Running ingestion cycle (fetch → extract → classify → embed → store)…")
        stats = await run_ingestion_cycle()
        print("[ingest] Cycle finished.")
        print(f"[ingest]   queued (unique URLs): {stats.get('queued', '—')}")
        print(f"[ingest]   attempted (capped):   {stats.get('attempted', '—')}")
        print(f"[ingest]   workers finished:      {stats.get('finished', '—')}")
        errs = stats.get("errors") or []
        if errs:
            print(f"[ingest]   worker errors ({len(errs)}):")
            for line in errs[:50]:
                print(f"[ingest]     - {line}")
            if len(errs) > 50:
                print(f"[ingest]     ... and {len(errs) - 50} more")
    finally:
        print("[ingest] Closing pool…")
        await close_db()
        print("[ingest] Done.")


if __name__ == "__main__":
    asyncio.run(main())
