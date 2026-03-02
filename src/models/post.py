"""블로그 포스트 모델"""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class PostVisibility(str, Enum):
    DRAFT = "draft"
    PUBLIC = "public"


class Post(BaseModel):
    """블로그 포스트"""
    title: str
    content: str
    tags: List[str] = []
    visibility: PostVisibility = PostVisibility.DRAFT
    cover_image_url: Optional[str] = None
    # 게시 후 채워지는 필드
    post_id: Optional[str] = None
    post_url: Optional[str] = None
    published_at: Optional[str] = None
