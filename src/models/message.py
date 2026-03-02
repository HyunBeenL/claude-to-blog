"""메시지 모델"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(BaseModel):
    """대화 메시지"""
    role: MessageRole
    content: str
    timestamp: Optional[str] = None
    uuid: Optional[str] = None
