from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

import asyncpg
from asyncpg.exceptions import UniqueViolationError

from app.models.schemas import ArticleOut


def _row_article(r: asyncpg.Record) -> ArticleOut:
    hashtags = r["hashtags"]
    if isinstance(hashtags, str):
        import json

        try:
            hashtags = json.loads(hashtags)
        except Exception:
            hashtags = []
    entities = r["entities"]
    if isinstance(entities, str):
        import json

        try:
            entities = json.loads(entities)
        except Exception:
            entities = []
    return ArticleOut(
        id=r["id"],
        title=r["title"],
        content=r.get("content"),
        summary=r.get("summary"),
        url=r["url"],
        image_url=r.get("image_url"),
        source_name=r.get("source_name"),
        category_slug=r.get("category_slug"),
        genre_slug=r.get("genre_slug"),
        author=r.get("author"),
        published_at=r.get("published_at"),
        hashtags=list(hashtags or []),
        entities=list(entities or []),
        sentiment=r.get("sentiment"),
        view_count=r.get("view_count") or 0,
    )


async def fetch_feed(
    conn: asyncpg.Connection,
    *,
    category_slug: Optional[str] = None,
    genre_slug: Optional[str] = None,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[ArticleOut], int]:
    base_from = """
        FROM articles a
        LEFT JOIN sources s ON s.id = a.source_id
        LEFT JOIN categories c ON c.id = a.category_id
        LEFT JOIN genres g ON g.id = a.genre_id
        WHERE TRUE
    """
    conds: list[str] = []
    args: list[Any] = []
    i = 1

    if category_slug == "trending":
        conds.append("a.published_at >= NOW() - INTERVAL '24 hours'")
    elif category_slug and category_slug not in ("all", "latest"):
        # "latest" in the UI = chronological home feed — do not require c.slug (many rows have NULL
        # category_id if seed categories were missing or ingest used an unknown slug).
        conds.append(f"c.slug = ${i}")
        args.append(category_slug)
        i += 1

    if genre_slug:
        conds.append(f"g.slug = ${i}")
        args.append(genre_slug)
        i += 1

    if from_date:
        conds.append(f"a.published_at >= ${i}")
        args.append(from_date)
        i += 1
    if to_date:
        conds.append(f"a.published_at <= ${i}")
        args.append(to_date)
        i += 1

    where_extra = ""
    if conds:
        where_extra = " AND " + " AND ".join(conds)

    count_sql = f"SELECT COUNT(*)::int {base_from}{where_extra}"
    total = await conn.fetchval(count_sql, *args)

    order = "a.published_at DESC NULLS LAST"
    if category_slug == "trending":
        order = "a.view_count DESC NULLS LAST, a.published_at DESC NULLS LAST"

    select_sql = f"""
        SELECT a.id, a.title, a.content, a.summary, a.url, a.image_url, a.author, a.published_at,
               a.hashtags, a.entities, a.sentiment, a.view_count,
               s.name AS source_name, c.slug AS category_slug, g.slug AS genre_slug
        {base_from}{where_extra}
        ORDER BY {order}
        LIMIT ${i} OFFSET ${i + 1}
    """
    args.extend([limit, offset])
    rows = await conn.fetch(select_sql, *args)
    return [_row_article(r) for r in rows], total or 0


async def fetch_article_by_id(conn: asyncpg.Connection, article_id: UUID) -> Optional[ArticleOut]:
    row = await conn.fetchrow(
        """
        SELECT a.id, a.title, a.content, a.summary, a.url, a.image_url, a.author, a.published_at,
               a.hashtags, a.entities, a.sentiment, a.view_count,
               s.name AS source_name, c.slug AS category_slug, g.slug AS genre_slug
        FROM articles a
        LEFT JOIN sources s ON s.id = a.source_id
        LEFT JOIN categories c ON c.id = a.category_id
        LEFT JOIN genres g ON g.id = a.genre_id
        WHERE a.id = $1
        """,
        article_id,
    )
    return _row_article(row) if row else None


async def increment_article_views(conn: asyncpg.Connection, article_id: UUID) -> None:
    await conn.execute(
        "UPDATE articles SET view_count = COALESCE(view_count,0) + 1 WHERE id = $1",
        article_id,
    )


async def vector_search_articles(
    conn: asyncpg.Connection,
    embedding: list[float],
    limit: int = 10,
) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        SELECT a.id, a.title, a.summary, a.url, a.content, a.image_url,
               s.name AS source_name, g.slug AS genre_slug
        FROM articles a
        LEFT JOIN sources s ON s.id = a.source_id
        LEFT JOIN genres g ON g.id = a.genre_id
        WHERE a.embedding IS NOT NULL
        ORDER BY a.embedding <=> $1::vector
        LIMIT $2
        """,
        embedding,
        limit,
    )


async def related_by_embedding(
    conn: asyncpg.Connection,
    article_id: UUID,
    limit: int = 5,
) -> list[ArticleOut]:
    row = await conn.fetchrow("SELECT embedding FROM articles WHERE id = $1", article_id)
    if not row or row["embedding"] is None:
        rows = await conn.fetch(
            """
            SELECT a2.id, a2.title, a2.content, a2.summary, a2.url, a2.image_url, a2.author, a2.published_at,
                   a2.hashtags, a2.entities, a2.sentiment, a2.view_count,
                   s.name AS source_name, c.slug AS category_slug, g.slug AS genre_slug
            FROM articles a1
            JOIN genres g1 ON g1.id = a1.genre_id
            JOIN articles a2 ON a2.genre_id = a1.genre_id AND a2.id <> a1.id
            LEFT JOIN sources s ON s.id = a2.source_id
            LEFT JOIN categories c ON c.id = a2.category_id
            LEFT JOIN genres g ON g.id = a2.genre_id
            WHERE a1.id = $1
            ORDER BY a2.published_at DESC NULLS LAST
            LIMIT $2
            """,
            article_id,
            limit,
        )
        return [_row_article(r) for r in rows]
    emb = row["embedding"]
    rows = await conn.fetch(
        """
        SELECT a.id, a.title, a.content, a.summary, a.url, a.image_url, a.author, a.published_at,
               a.hashtags, a.entities, a.sentiment, a.view_count,
               s.name AS source_name, c.slug AS category_slug, g.slug AS genre_slug
        FROM articles a
        LEFT JOIN sources s ON s.id = a.source_id
        LEFT JOIN categories c ON c.id = a.category_id
        LEFT JOIN genres g ON g.id = a.genre_id
        WHERE a.id <> $1 AND a.embedding IS NOT NULL
        ORDER BY a.embedding <=> $2::vector
        LIMIT $3
        """,
        article_id,
        emb,
        limit,
    )
    return [_row_article(r) for r in rows]


async def list_trending(conn: asyncpg.Connection, limit: int = 20) -> list[ArticleOut]:
    rows = await conn.fetch(
        """
        SELECT a.id, a.title, a.content, a.summary, a.url, a.image_url, a.author, a.published_at,
               a.hashtags, a.entities, a.sentiment, a.view_count,
               s.name AS source_name, c.slug AS category_slug, g.slug AS genre_slug
        FROM articles a
        LEFT JOIN sources s ON s.id = a.source_id
        LEFT JOIN categories c ON c.id = a.category_id
        LEFT JOIN genres g ON g.id = a.genre_id
        WHERE a.published_at >= NOW() - INTERVAL '24 hours'
        ORDER BY a.view_count DESC NULLS LAST, a.published_at DESC NULLS LAST
        LIMIT $1
        """,
        limit,
    )
    return [_row_article(r) for r in rows]


async def list_sources(conn: asyncpg.Connection) -> list[dict[str, Any]]:
    rows = await conn.fetch("SELECT id, name, url, type, logo_url FROM sources ORDER BY name")
    return [dict(r) for r in rows]


async def list_genres(conn: asyncpg.Connection) -> list[dict[str, Any]]:
    rows = await conn.fetch("SELECT id, name, slug FROM genres ORDER BY name")
    return [dict(r) for r in rows]


async def list_categories(conn: asyncpg.Connection) -> list[dict[str, Any]]:
    rows = await conn.fetch("SELECT id, name, slug, icon FROM categories ORDER BY name")
    return [dict(r) for r in rows]


async def get_or_create_source(conn: asyncpg.Connection, name: str, url: str | None, stype: str) -> UUID:
    row = await conn.fetchrow("SELECT id FROM sources WHERE name = $1", name)
    if row:
        return row["id"]
    return await conn.fetchval(
        "INSERT INTO sources (name, url, type) VALUES ($1, $2, $3) RETURNING id",
        name,
        url,
        stype,
    )


async def resolve_category_genre_ids(
    conn: asyncpg.Connection,
    category_slug: str | None,
    genre_slug: str | None,
) -> tuple[Optional[UUID], Optional[UUID]]:
    cid = None
    gid = None
    if category_slug:
        cid = await conn.fetchval("SELECT id FROM categories WHERE slug = $1", category_slug)
    if genre_slug:
        gid = await conn.fetchval("SELECT id FROM genres WHERE slug = $1", genre_slug)
    return cid, gid


async def insert_article(
    conn: asyncpg.Connection,
    *,
    title: str,
    content: str | None,
    summary: str | None,
    url: str,
    image_url: str | None,
    source_id: UUID,
    category_id: UUID | None,
    genre_id: UUID | None,
    author: str | None,
    published_at: datetime | None,
    content_hash: str,
    language: str,
    sentiment: str | None,
    entities: list[Any],
    hashtags: list[str],
    embedding: list[float],
) -> UUID | None:
    try:
        import json
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
        entities_str = json.dumps(entities)
        hashtags_str = json.dumps(hashtags)
        return await conn.fetchval(
            """
            INSERT INTO articles (
              title, content, summary, url, image_url, source_id, category_id, genre_id,
              author, published_at, content_hash, language, sentiment, entities, hashtags, embedding
            ) VALUES (
              $1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14::jsonb,$15::jsonb,$16::text::vector
            )
            ON CONFLICT (url) DO NOTHING
            RETURNING id
            """,
            title,
            content,
            summary,
            url,
            image_url,
            source_id,
            category_id,
            genre_id,
            author,
            published_at,
            content_hash,
            language,
            sentiment,
            entities_str,
            hashtags_str,
            embedding_str,
        )
    except Exception as e:
        print(f"[insert_article] FAILED url={url} error={e}")
        return None


async def exists_content_hash(conn: asyncpg.Connection, content_hash: str) -> bool:
    v = await conn.fetchval("SELECT 1 FROM articles WHERE content_hash = $1 LIMIT 1", content_hash)
    return v is not None


async def list_comments(conn: asyncpg.Connection, article_id: UUID) -> list[dict[str, Any]]:
    rows = await conn.fetch(
        """
        SELECT c.id, c.content, c.created_at, c.user_id
        FROM comments c
        WHERE c.article_id = $1
        ORDER BY c.created_at DESC
        """,
        article_id,
    )
    return [
        {
            "id": str(r["id"]),
            "content": r["content"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "user_id": str(r["user_id"]),
        }
        for r in rows
    ]


async def insert_comment(
    conn: asyncpg.Connection,
    *,
    user_id: UUID,
    article_id: UUID,
    content: str,
) -> dict[str, Any]:
    row = await conn.fetchrow(
        """
        INSERT INTO comments (user_id, article_id, content)
        VALUES ($1, $2, $3)
        RETURNING id, content, created_at, user_id
        """,
        user_id,
        article_id,
        content,
    )
    return {
        "id": str(row["id"]),
        "content": row["content"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "user_id": str(row["user_id"]),
    }


async def delete_comment_if_owner(
    conn: asyncpg.Connection,
    *,
    comment_id: UUID,
    user_id: UUID,
) -> bool:
    r = await conn.execute(
        "DELETE FROM comments WHERE id = $1 AND user_id = $2",
        comment_id,
        user_id,
    )
    return r.split()[-1] != "0"


async def list_collections(conn: asyncpg.Connection, user_id: UUID) -> list[dict[str, Any]]:
    rows = await conn.fetch(
        """
        SELECT col.id, col.name, col.is_default, col.created_at,
               COUNT(ca.id)::int AS article_count
        FROM collections col
        LEFT JOIN collection_articles ca ON ca.collection_id = col.id
        WHERE col.user_id = $1
        GROUP BY col.id
        ORDER BY col.is_default DESC, col.created_at ASC
        """,
        user_id,
    )
    return [
        {
            "id": str(r["id"]),
            "name": r["name"],
            "is_default": r["is_default"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            "article_count": r["article_count"],
        }
        for r in rows
    ]


async def create_collection(conn: asyncpg.Connection, user_id: UUID, name: str) -> dict[str, Any]:
    row = await conn.fetchrow(
        """
        INSERT INTO collections (user_id, name, is_default)
        VALUES ($1, $2, false)
        RETURNING id, name, is_default, created_at
        """,
        user_id,
        name,
    )
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "is_default": row["is_default"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "article_count": 0,
    }


async def delete_collection_owned(conn: asyncpg.Connection, collection_id: UUID, user_id: UUID) -> bool:
    r = await conn.execute(
        "DELETE FROM collections WHERE id = $1 AND user_id = $2",
        collection_id,
        user_id,
    )
    return r.split()[-1] != "0"


async def save_article_to_collection(
    conn: asyncpg.Connection,
    *,
    collection_id: UUID,
    user_id: UUID,
    article_id: UUID | None,
    user_article_id: UUID | None,
) -> bool:
    ok = await conn.fetchval(
        "SELECT 1 FROM collections WHERE id = $1 AND user_id = $2",
        collection_id,
        user_id,
    )
    if not ok:
        return False
    if article_id:
        try:
            await conn.execute(
                """
                INSERT INTO collection_articles (collection_id, article_id)
                VALUES ($1, $2)
                """,
                collection_id,
                article_id,
            )
        except UniqueViolationError:
            pass
        return True
    if user_article_id:
        try:
            await conn.execute(
                """
                INSERT INTO collection_articles (collection_id, user_article_id)
                VALUES ($1, $2)
                """,
                collection_id,
                user_article_id,
            )
        except UniqueViolationError:
            pass
        return True
    return False


async def remove_article_from_collection(
    conn: asyncpg.Connection,
    *,
    collection_id: UUID,
    user_id: UUID,
    article_id: UUID,
) -> bool:
    r = await conn.execute(
        """
        DELETE FROM collection_articles ca
        USING collections c
        WHERE ca.collection_id = c.id AND ca.collection_id = $1 AND c.user_id = $2
          AND ca.article_id = $3
        """,
        collection_id,
        user_id,
        article_id,
    )
    return r.split()[-1] != "0"


async def list_user_articles(conn: asyncpg.Connection, user_id: UUID) -> list[dict[str, Any]]:
    rows = await conn.fetch(
        """
        SELECT id, title, content, image_url, published, share_token, view_count, created_at, updated_at
        FROM user_articles
        WHERE user_id = $1
        ORDER BY updated_at DESC
        """,
        user_id,
    )
    out: list[dict[str, Any]] = []
    for r in rows:
        out.append(
            {
                "id": str(r["id"]),
                "title": r["title"],
                "content": r["content"],
                "image_url": r["image_url"],
                "published": r["published"],
                "share_token": str(r["share_token"]),
                "view_count": r["view_count"],
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
                "updated_at": r["updated_at"].isoformat() if r["updated_at"] else None,
            }
        )
    return out


async def create_user_article(
    conn: asyncpg.Connection,
    user_id: UUID,
    title: str,
    content: str,
    image_url: str | None,
    published: bool,
) -> dict[str, Any]:
    rid = await conn.fetchval(
        """
        INSERT INTO user_articles (user_id, title, content, image_url, published)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id
        """,
        user_id,
        title,
        content,
        image_url,
        published,
    )
    row = await conn.fetchrow(
        "SELECT id, title, content, image_url, published, share_token, view_count, created_at, updated_at FROM user_articles WHERE id = $1",
        rid,
    )
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "content": row["content"],
        "image_url": row["image_url"],
        "published": row["published"],
        "share_token": str(row["share_token"]),
        "view_count": row["view_count"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
    }


async def update_user_article(
    conn: asyncpg.Connection,
    user_id: UUID,
    article_id: UUID,
    title: str | None = None,
    content: str | None = None,
    image_url: str | None = None,
    published: bool | None = None,
) -> dict[str, Any] | None:
    sets: list[str] = []
    args: list[Any] = []
    i = 1
    if title is not None:
        sets.append(f"title = ${i}")
        args.append(title)
        i += 1
    if content is not None:
        sets.append(f"content = ${i}")
        args.append(content)
        i += 1
    if image_url is not None:
        sets.append(f"image_url = ${i}")
        args.append(image_url)
        i += 1
    if published is not None:
        sets.append(f"published = ${i}")
        args.append(published)
        i += 1
    if sets:
        sets.append(f"updated_at = ${i}")
        args.append(datetime.now(timezone.utc))
        i += 1
        args.extend([article_id, user_id])
        await conn.execute(
            f"UPDATE user_articles SET {', '.join(sets)} WHERE id = ${i} AND user_id = ${i + 1}",
            *args,
        )
    row = await conn.fetchrow(
        "SELECT id, title, content, image_url, published, share_token, view_count, created_at, updated_at FROM user_articles WHERE id = $1 AND user_id = $2",
        article_id,
        user_id,
    )
    if not row:
        return None
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "content": row["content"],
        "image_url": row["image_url"],
        "published": row["published"],
        "share_token": str(row["share_token"]),
        "view_count": row["view_count"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
    }


async def delete_user_article(conn: asyncpg.Connection, user_id: UUID, article_id: UUID) -> bool:
    r = await conn.execute(
        "DELETE FROM user_articles WHERE id = $1 AND user_id = $2",
        article_id,
        user_id,
    )
    return r.split()[-1] != "0"


async def get_user_article_by_share(conn: asyncpg.Connection, share_token: str) -> dict[str, Any] | None:
    row = await conn.fetchrow(
        """
        SELECT id, user_id, title, content, image_url, published, share_token, view_count, created_at, updated_at
        FROM user_articles
        WHERE share_token = $1 AND published = true
        """,
        share_token,
    )
    if not row:
        return None
    await conn.execute(
        "UPDATE user_articles SET view_count = COALESCE(view_count,0) + 1 WHERE share_token = $1",
        share_token,
    )
    return {
        "id": str(row["id"]),
        "user_id": str(row["user_id"]),
        "title": row["title"],
        "content": row["content"],
        "image_url": row["image_url"],
        "published": row["published"],
        "share_token": str(row["share_token"]),
        "view_count": (row["view_count"] or 0) + 1,
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
    }


async def profile_stats(conn: asyncpg.Connection, user_id: UUID) -> dict[str, Any]:
    ua = await conn.fetchrow(
        "SELECT COUNT(*)::int AS n, COALESCE(SUM(view_count),0)::bigint AS v FROM user_articles WHERE user_id = $1",
        user_id,
    )
    col = await conn.fetchval(
        "SELECT COUNT(*)::int FROM collections WHERE user_id = $1",
        user_id,
    )
    return {
        "created_articles": ua["n"] if ua else 0,
        "total_views": int(ua["v"] if ua else 0),
        "collections": col or 0,
    }


async def collection_article_ids(conn: asyncpg.Connection, collection_id: UUID, user_id: UUID) -> list[UUID]:
    rows = await conn.fetch(
        """
        SELECT ca.article_id
        FROM collection_articles ca
        JOIN collections c ON c.id = ca.collection_id
        WHERE ca.collection_id = $1 AND c.user_id = $2 AND ca.article_id IS NOT NULL
        ORDER BY ca.saved_at DESC
        """,
        collection_id,
        user_id,
    )
    return [r["article_id"] for r in rows if r["article_id"]]


async def fetch_articles_by_ids(conn: asyncpg.Connection, ids: list[UUID]) -> list[ArticleOut]:
    if not ids:
        return []
    rows = await conn.fetch(
        """
        SELECT a.id, a.title, a.content, a.summary, a.url, a.image_url, a.author, a.published_at,
               a.hashtags, a.entities, a.sentiment, a.view_count,
               s.name AS source_name, c.slug AS category_slug, g.slug AS genre_slug
        FROM articles a
        LEFT JOIN sources s ON s.id = a.source_id
        LEFT JOIN categories c ON c.id = a.category_id
        LEFT JOIN genres g ON g.id = a.genre_id
        WHERE a.id = ANY($1::uuid[])
        ORDER BY array_position($1::uuid[], a.id)
        """,
        ids,
    )
    return [_row_article(r) for r in rows]
