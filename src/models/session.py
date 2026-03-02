"""세션 모델"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from .message import Message


class SessionInfo(BaseModel):
    """세션 인덱스 항목 (가벼운 메타데이터)"""
    session_id: str
    full_path: str
    first_prompt: str
    summary: str
    message_count: int
    created: str
    modified: str
    project_path: str


class Session(BaseModel):
    """전체 세션 데이터"""
    session_id: str
    title: str
    summary: str
    created: str
    modified: str
    project_path: str
    messages: List[Message] = []

    @property
    def display_title(self) -> str:
        """표시용 제목: summary가 있으면 사용, 없으면 first_prompt 앞부분"""
        if self.summary and self.summary.strip():
            return self.summary
        if self.messages:
            first = self.messages[0].content
            return first[:50] + ("..." if len(first) > 50 else "")
        return self.session_id

    @property
    def user_messages(self) -> List[Message]:
        from .message import MessageRole
        return [m for m in self.messages if m.role == MessageRole.USER]

    @property
    def assistant_messages(self) -> List[Message]:
        from .message import MessageRole
        return [m for m in self.messages if m.role == MessageRole.ASSISTANT]

    def to_markdown(self) -> str:
        """대화를 Markdown 형식으로 변환"""
        lines = [f"# {self.display_title}", ""]
        lines.append(f"**세션 ID**: `{self.session_id}`")
        lines.append(f"**생성일**: {self.created}")
        lines.append("")

        for msg in self.messages:
            if msg.role.value == "user":
                lines.append("## 👤 사용자")
            elif msg.role.value == "assistant":
                lines.append("## 🤖 Claude")
            else:
                continue
            lines.append("")
            lines.append(msg.content)
            lines.append("")

        return "\n".join(lines)
