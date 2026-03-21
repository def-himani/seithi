from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ArticleOut(BaseModel):
    id: UUID
    title: str
    content: Optional[str] = None
    summary: Optional[str] = None
    url: str
    image_url: Optional[str] = None
    source_name: Optional[str] = None
    category_slug: Optional[str] = None
    genre_slug: Optional[str] = None
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    hashtags: list[str] = Field(default_factory=list)
    entities: list[Any] = Field(default_factory=list)
    sentiment: Optional[str] = None
    view_count: int = 0


class ChatRequest(BaseModel):
    message: str
    history: list[dict[str, str]] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str


class CollectionCreate(BaseModel):
    name: str


class SaveArticleRequest(BaseModel):
    article_id: Optional[UUID] = None
    user_article_id: Optional[UUID] = None


class CommentCreate(BaseModel):
    content: str


class UserArticleCreate(BaseModel):
    title: str
    content: str
    image_url: Optional[str] = None
    published: bool = False


class UserArticleUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    image_url: Optional[str] = None
    published: Optional[bool] = None
