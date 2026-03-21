import asyncio
import hashlib
import traceback
from datetime import datetime, timezone
from typing import Any

from langdetect import LangDetectException, detect

from app.config import get_settings
from app.database import get_pool
from app.services import article_db
from app.services import gemini_svc
from app.ingestion.fetchers import extract_article_text, fetch_bing_rss_items, fetch_newsapi_items, fetch_rss_items


def _content_hash(title: str, url: str, body: str) -> str:
    raw = f"{url}|{title}|{body[:8000]}".encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()


def _is_english(text: str) -> bool:
    sample = (text or "")[:2000]
    if len(sample.strip()) < 40:
        return True
    try:
        return detect(sample) == "en"
    except LangDetectException:
        return True


def _url_short(url: str, n: int = 96) -> str:
    return (url[:n] + "…") if len(url) > n else url


async def _process_one(conn, item: dict[str, Any]) -> None:
    url = item["url"]
    label = _url_short(url)

    try:
        try:
            exists = await conn.fetchval("SELECT 1 FROM articles WHERE url = $1", url)
            if exists:
                return
        except Exception as e:
            print(f"[ingest] DB exists-check failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

        try:
            body, extracted_title = await extract_article_text(url)
        except Exception as e:
            print(f"[ingest] extract_article_text failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

        title = (extracted_title or item.get("title") or "Untitled").strip()
        text_for_lang = (body or "") + "\n" + title
        if not _is_english(text_for_lang):
            print(f"[ingest] skip non-English url={label}")
            return

        summary_hint = (item.get("summary") or "")[:1200]
        full_text = (body or summary_hint)[:15000]
        if not full_text.strip():
            full_text = summary_hint or title

        chash = _content_hash(title, url, full_text)
        try:
            if await article_db.exists_content_hash(conn, chash):
                return
        except Exception as e:
            print(f"[ingest] content_hash check failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

        try:
            meta = await gemini_svc.run_sync_embed(gemini_svc.classify_article, title, full_text)
        except Exception as e:
            print(f"[ingest] classify_article failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

        emb_text = f"{title}\n{meta.get('summary','')}\n{full_text[:6000]}"
        try:
            embedding = await gemini_svc.run_sync_embed(gemini_svc.embed_document, emb_text)
        except Exception as e:
            print(f"[ingest] embed_document failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

        if not embedding or len(embedding) != 768:
            print(f"[ingest] bad embedding url={label} len={len(embedding) if embedding else 0}")
            raise RuntimeError("Invalid embedding vector from Gemini")

        try:
            source_id = await article_db.get_or_create_source(conn, item["source_name"], None, "rss")
            category_slug = item.get("category_slug") or "latest"
            genre_slug = meta.get("genre_slug") or item.get("genre_slug") or "world"
            cid, gid = await article_db.resolve_category_genre_ids(conn, category_slug, genre_slug)
        except Exception as e:
            print(f"[ingest] source/category resolve failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

        try:
            new_id = await article_db.insert_article(
                conn,
                title=title[:500],
                content=full_text,
                summary=meta.get("summary"),
                url=url,
                image_url=item.get("image_url"),
                source_id=source_id,
                category_id=cid,
                genre_id=gid,
                author=None,
                published_at=item.get("published_at") or datetime.now(timezone.utc),
                content_hash=chash,
                language="en",
                sentiment=meta.get("sentiment"),
                entities=meta.get("entities") or [],
                hashtags=meta.get("hashtags") or [],
                embedding=embedding,
            )
            if new_id is None:
                print(f"[ingest] insert_article returned None (conflict?) url={label}")
            else:
                print(f"[ingest] saved article id={new_id} url={label}")
        except Exception as e:
            print(f"[ingest] insert_article failed url={label}: {type(e).__name__}: {e}")
            traceback.print_exc()
            raise

    except Exception as e:
        print(f"[ingest] _process_one FAILED url={label}: {type(e).__name__}: {e}")
        raise


async def run_ingestion_cycle() -> dict[str, Any]:
    try:
        pool = await get_pool()
    except RuntimeError:
        return {"skipped": 1, "queued": 0, "attempted": 0, "finished": 0, "errors": []}

    items: list[dict[str, Any]] = []
    items.extend(await fetch_rss_items())
    items.extend(await fetch_newsapi_items())
    items.extend(await fetch_bing_rss_items())
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for it in items:
        u = it.get("url")
        if not u or u in seen:
            continue
        seen.add(u)
        deduped.append(it)

    conc = max(1, get_settings().ingest_worker_concurrency)
    sem = asyncio.Semaphore(conc)
    processed = 0
    errors: list[str] = []

    async def worker(it: dict[str, Any]) -> None:
        nonlocal processed
        async with sem:
            async with pool.acquire() as conn:
                try:
                    await _process_one(conn, it)
                    processed += 1
                except Exception as e:
                    msg = f"{_url_short(it.get('url', ''))}: {type(e).__name__}: {e}"
                    errors.append(msg)
                    print(f"[ingest] worker caught: {msg}")
                    traceback.print_exc()

    await asyncio.gather(*(worker(it) for it in deduped[:120]))
    return {
        "queued": len(deduped),
        "attempted": min(len(deduped), 120),
        "finished": processed,
        "errors": errors,
    }
