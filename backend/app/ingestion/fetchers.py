import asyncio
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Optional
from urllib.parse import quote

import feedparser
import httpx
import trafilatura
from dateutil import parser as date_parser

from app.config import get_settings
from app.ingestion.feeds import BING_QUERIES, RSS_FEEDS


def _parse_dt(entry: dict[str, Any]) -> Optional[datetime]:
    for key in ("published", "updated", "created"):
        raw = entry.get(key) or entry.get(f"{key}_parsed")
        if not raw:
            continue
        if isinstance(raw, time.struct_time):
            try:
                return datetime(*raw[:6], tzinfo=timezone.utc)
            except Exception:
                continue
        if isinstance(raw, str):
            try:
                dt = parsedate_to_datetime(raw)
                if dt and dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except Exception:
                try:
                    dt = date_parser.parse(raw)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    return dt
                except Exception:
                    continue
    return None


async def fetch_rss_items() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for meta in RSS_FEEDS:
        try:

            def _parse():
                return feedparser.parse(meta["url"])

            parsed = await asyncio.to_thread(_parse)
        except Exception:
            continue
        for e in parsed.entries[:40]:
            link = e.get("link") or e.get("id")
            if not link:
                continue
            out.append(
                {
                    "title": (e.get("title") or "").strip(),
                    "url": link.strip(),
                    "summary": (e.get("summary") or e.get("description") or "")[:2000],
                    "published_at": _parse_dt(e),
                    "source_name": meta["name"],
                    "image_url": None,
                    "category_slug": meta.get("category"),
                    "genre_slug": meta.get("genre"),
                }
            )
    return out


async def fetch_newsapi_items() -> list[dict[str, Any]]:
    settings = get_settings()
    if not settings.newsapi_key:
        return []
    url = "https://newsapi.org/v2/top-headlines"
    params = {"language": "en", "pageSize": 50, "apiKey": settings.newsapi_key}
    out: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()
        except Exception:
            return []
    for a in data.get("articles") or []:
        link = a.get("url")
        if not link:
            continue
        pub = a.get("publishedAt")
        dt = None
        if pub:
            try:
                dt = date_parser.parse(pub)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
            except Exception:
                dt = None
        out.append(
            {
                "title": (a.get("title") or "").strip(),
                "url": link.strip(),
                "summary": (a.get("description") or "")[:2000],
                "published_at": dt,
                "source_name": (a.get("source") or {}).get("name") or "NewsAPI",
                "image_url": a.get("urlToImage"),
                "category_slug": "latest",
                "genre_slug": None,
            }
        )
    return out


async def fetch_bing_rss_items() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        for q in BING_QUERIES:
            u = f"https://www.bing.com/news/search?q={quote(q)}&format=rss"
            try:
                r = await client.get(u)
                r.raise_for_status()

                def _parse():
                    return feedparser.parse(r.text)

                parsed = await asyncio.to_thread(_parse)
            except Exception:
                continue
            for e in parsed.entries[:25]:
                link = e.get("link") or e.get("id")
                if not link:
                    continue
                out.append(
                    {
                        "title": (e.get("title") or "").strip(),
                        "url": link.strip(),
                        "summary": (e.get("summary") or "")[:2000],
                        "published_at": _parse_dt(e),
                        "source_name": "Bing News",
                        "image_url": None,
                        "category_slug": "latest",
                        "genre_slug": None,
                    }
                )
    return out


async def extract_article_text(url: str) -> tuple[Optional[str], Optional[str]]:
    def _run():
        try:
            downloaded = trafilatura.fetch_url(url)
            if not downloaded:
                return None, None
            text = trafilatura.extract(downloaded, include_comments=False, include_tables=False)
            meta = trafilatura.metadata.extract_metadata(downloaded)
            title = meta.title if meta else None
            return text, title
        except Exception:
            return None, None

    return await asyncio.to_thread(_run)
