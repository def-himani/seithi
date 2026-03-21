import asyncio
import json
import random
import re
import time
from typing import Any, AsyncIterator, Callable, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

T = TypeVar("T")

from app.config import get_settings

_client: genai.Client | None = None

# Legacy names that 404 on embedContent v1beta — map to a supported model.
_EMBED_LEGACY_ALIASES = frozenset(
    {
        "text-embedding-004",
        "models/text-embedding-004",
        "embedding-001",
        "models/embedding-001",
    }
)


def _retry_sync(call: Callable[[], T]) -> T:
    """Retry synchronous Gemini calls on rate limit / transient overload."""
    settings = get_settings()
    attempts = max(1, settings.gemini_retry_max_attempts)
    base = max(0.5, settings.gemini_retry_base_seconds)
    last: BaseException | None = None
    for i in range(attempts):
        try:
            return call()
        except Exception as e:
            last = e
            code = getattr(e, "code", None)
            retryable = isinstance(e, genai_errors.APIError) and code in (429, 503)
            if not retryable or i == attempts - 1:
                raise
            delay = min(base * (2**i) + random.uniform(0, 0.75), 90.0)
            time.sleep(delay)
    assert last is not None
    raise last


def _resolve_embed_model_id(raw: str) -> str:
    m = (raw or "").strip()
    if m.startswith("models/"):
        m = m[len("models/") :]
    if m in _EMBED_LEGACY_ALIASES or raw.strip() in _EMBED_LEGACY_ALIASES:
        return "gemini-embedding-001"
    return m or "gemini-embedding-001"


def _get_client() -> genai.Client | None:
    global _client
    settings = get_settings()
    if not settings.gemini_api_key:
        return None
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def _embedding_from_result(result: Any) -> list[float]:
    if not result or not getattr(result, "embeddings", None):
        return []
    emb0 = result.embeddings[0]
    vals = getattr(emb0, "values", None)
    if vals is None:
        return []
    return list(vals)


def embed_text(text: str) -> list[float]:
    settings = get_settings()
    if not settings.gemini_api_key:
        return [0.0] * 768
    client = _get_client()
    if not client:
        return [0.0] * 768
    text = (text or "")[:8000]
    model = _resolve_embed_model_id(settings.gemini_embed_model)
    result = _retry_sync(
        lambda: client.models.embed_content(
            model=model,
            contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=768,
            ),
        )
    )
    emb = _embedding_from_result(result)
    if not emb or len(emb) != 768:
        return [0.0] * 768
    return emb


def embed_document(text: str) -> list[float]:
    settings = get_settings()
    if not settings.gemini_api_key:
        return [0.0] * 768
    client = _get_client()
    if not client:
        return [0.0] * 768
    text = (text or "")[:12000]
    model = _resolve_embed_model_id(settings.gemini_embed_model)
    result = _retry_sync(
        lambda: client.models.embed_content(
            model=model,
            contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=768,
            ),
        )
    )
    emb = _embedding_from_result(result)
    if not emb or len(emb) != 768:
        return [0.0] * 768
    return emb


def classify_article(title: str, body: str) -> dict[str, Any]:
    settings = get_settings()
    default = {
        "genre_slug": "world",
        "entities": [],
        "hashtags": [],
        "sentiment": "neutral",
        "summary": (title or "")[:240],
    }
    if not settings.gemini_api_key:
        return default
    client = _get_client()
    if not client:
        return default
    prompt = f"""Analyze this news article. Return ONLY valid JSON with keys:
genre_slug (one of: technology, sports, finance, politics, health, science, entertainment, world),
entities (array of short strings),
hashtags (array of strings starting with #, max 8),
sentiment (one of: positive, negative, neutral),
summary (one concise sentence).

Title: {title[:500]}
Body: {(body or "")[:6000]}
"""
    try:
        response = _retry_sync(lambda: client.models.generate_content(model=settings.gemini_lite_model, contents=prompt))
        text = (response.text or "").strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        data = json.loads(text)
        if not isinstance(data, dict):
            return default
        slug = str(data.get("genre_slug", "world")).lower()
        allowed = {
            "technology",
            "sports",
            "finance",
            "politics",
            "health",
            "science",
            "entertainment",
            "world",
        }
        if slug not in allowed:
            slug = "world"
        ents = data.get("entities") or []
        tags = data.get("hashtags") or []
        if not isinstance(ents, list):
            ents = []
        if not isinstance(tags, list):
            tags = []
        sent = str(data.get("sentiment", "neutral")).lower()
        if sent not in ("positive", "negative", "neutral"):
            sent = "neutral"
        summary = str(data.get("summary") or default["summary"])[:500]
        return {
            "genre_slug": slug,
            "entities": [str(e) for e in ents[:20]],
            "hashtags": [str(t) for t in tags[:12]],
            "sentiment": sent,
            "summary": summary,
        }
    except Exception:
        return default


def summarise_bullets(title: str, body: str) -> list[str]:
    settings = get_settings()
    if not settings.gemini_api_key:
        lines = (body or "").split(". ")[:5]
        return [s.strip() for s in lines if s.strip()][:5] or [title]
    client = _get_client()
    if not client:
        return [title]
    prompt = f"""Summarize this article as exactly 4-5 short bullet points (each one line, no numbering prefix).

Title: {title}
Article:
{(body or '')[:8000]}
"""
    try:
        response = _retry_sync(lambda: client.models.generate_content(model=settings.gemini_lite_model, contents=prompt))
        text = (response.text or "").strip()
        bullets = [b.strip().lstrip("-•* ").strip() for b in text.split("\n") if b.strip()]
        return bullets[:5] if bullets else [title]
    except Exception:
        return [title]


def chat_with_context(user_message: str, history: list[dict[str, str]], snippets: list[dict[str, str]]) -> str:
    settings = get_settings()
    if not settings.gemini_api_key:
        return "Configure GEMINI_API_KEY for Hin responses."
    client = _get_client()
    if not client:
        return "Configure GEMINI_API_KEY for Hin responses."
    ctx = "\n".join(
        f"[{i+1}] {s.get('title','')}\n{s.get('gist','')}\nURL: {s.get('url','')}"
        for i, s in enumerate(snippets)
    )
    hist = "\n".join(f"{m.get('role','user')}: {m.get('content','')}" for m in history[-8:])
    prompt = f"""You are Hin, a concise news assistant. Use only the provided article snippets to ground answers.
If the user asks to elaborate on "the first one" or by number, refer to that snippet index.

Snippets:
{ctx}

Recent conversation:
{hist}

User: {user_message}

Reply in 2-4 short paragraphs. Mention snippet numbers when citing. Suggest follow-ups when helpful.
"""
    try:
        response = _retry_sync(lambda: client.models.generate_content(model=settings.gemini_chat_model, contents=prompt))
        return (response.text or "").strip() or "I could not generate a reply."
    except Exception:
        return "Sorry, I hit an error answering that."


async def stream_answer_rag(query: str, context_blocks: list[str]) -> AsyncIterator[str]:
    settings = get_settings()
    if not settings.gemini_api_key:
        yield "Set GEMINI_API_KEY to enable semantic search answers."
        return
    joined = "\n\n".join(context_blocks[:10])
    prompt = f"""Answer the user's question using the news excerpts below. Cite titles inline when relevant.
Be factual and concise.

Excerpts:
{joined}

Question: {query}
"""

    def _generate() -> str:
        client = _get_client()
        if not client:
            return "No Gemini client."
        response = _retry_sync(
            lambda: client.models.generate_content(model=settings.gemini_chat_model, contents=prompt)
        )
        return (response.text or "").strip() or "No answer generated."

    text = await asyncio.get_event_loop().run_in_executor(None, _generate)
    step = 160
    for i in range(0, len(text), step):
        yield text[i : i + step]


async def run_sync_embed(fn, *args, **kwargs):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, lambda: fn(*args, **kwargs))
