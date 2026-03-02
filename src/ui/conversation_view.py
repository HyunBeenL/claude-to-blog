"""대화 내용 뷰 위젯"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTextBrowser, QLabel, QSplitter
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from loguru import logger

from src.utils.config import Config
from src.models.session import Session
from src.models.message import MessageRole


class ConversationViewWidget(QWidget):
    """대화 내용을 표시하는 위젯"""

    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.current_session: Session = None
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 제목
        self.title_label = QLabel("💬 대화 내용")
        self.title_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        layout.addWidget(self.title_label)

        # 대화 뷰어
        self.text_browser = QTextBrowser()
        self.text_browser.setOpenExternalLinks(True)
        font = QFont("Malgun Gothic", self.config.ui.font_size)
        self.text_browser.setFont(font)
        self.text_browser.setPlaceholderText("← 왼쪽에서 세션을 선택하세요.")
        layout.addWidget(self.text_browser)

    def load_session(self, session: Session):
        """세션 대화 내용 표시"""
        self.current_session = session
        self.title_label.setText(f"💬 {session.display_title}")

        html = self._session_to_html(session)
        self.text_browser.setHtml(html)

        # 맨 위로 스크롤
        scrollbar = self.text_browser.verticalScrollBar()
        scrollbar.setValue(0)

        logger.info(f"대화 내용 로드: {len(session.messages)}개 메시지")

    def clear(self):
        """내용 초기화"""
        self.current_session = None
        self.title_label.setText("💬 대화 내용")
        self.text_browser.clear()

    def _session_to_html(self, session: Session) -> str:
        """세션을 HTML로 변환"""
        parts = [
            """<html><head><style>
            body { font-family: 'Malgun Gothic', sans-serif; font-size: 13px; }
            .user-bubble { background: #e3f2fd; border-radius: 8px; padding: 10px 14px;
                           margin: 8px 40px 8px 8px; border-left: 4px solid #1976d2; }
            .assistant-bubble { background: #f3e5f5; border-radius: 8px; padding: 10px 14px;
                                margin: 8px 8px 8px 40px; border-left: 4px solid #7b1fa2; }
            .role-label { font-weight: bold; margin-bottom: 4px; font-size: 12px; }
            .user-label { color: #1565c0; }
            .assistant-label { color: #6a1b9a; }
            .content { white-space: pre-wrap; word-wrap: break-word; }
            code { background: #f5f5f5; padding: 1px 4px; border-radius: 3px;
                   font-family: 'Consolas', monospace; font-size: 12px; }
            pre { background: #263238; color: #cfd8dc; padding: 10px; border-radius: 6px;
                  overflow-x: auto; font-size: 12px; }
            hr { border: none; border-top: 1px solid #e0e0e0; margin: 4px 0; }
            </style></head><body>"""
        ]

        parts.append(f"<h3 style='color:#555;'>{self._escape(session.display_title)}</h3>")
        parts.append(f"<p style='color:#999; font-size:11px;'>세션 ID: {session.session_id} | 메시지 수: {len(session.messages)}개</p>")
        parts.append("<hr>")

        for i, msg in enumerate(session.messages):
            content = self._escape(msg.content)

            if msg.role == MessageRole.USER:
                parts.append(
                    f'<div class="user-bubble">'
                    f'<div class="role-label user-label">👤 사용자</div>'
                    f'<div class="content">{content}</div>'
                    f'</div>'
                )
            elif msg.role == MessageRole.ASSISTANT:
                parts.append(
                    f'<div class="assistant-bubble">'
                    f'<div class="role-label assistant-label">🤖 Claude</div>'
                    f'<div class="content">{content}</div>'
                    f'</div>'
                )

        parts.append("</body></html>")
        return "".join(parts)

    def _escape(self, text: str) -> str:
        """HTML 이스케이프"""
        return (text
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;"))
