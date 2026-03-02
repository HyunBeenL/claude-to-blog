"""요약 편집기 위젯"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLabel, QPushButton, QComboBox, QMessageBox, QProgressBar
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont
from loguru import logger

from src.utils.config import Config
from src.models.session import Session
from src.models.post import Post, PostVisibility


class SummarizeWorker(QThread):
    """Ollama 요약 작업 스레드"""
    token_ready = pyqtSignal(str)   # 토큰 수신
    finished = pyqtSignal(str)       # 완료 (전체 텍스트)
    error = pyqtSignal(str)          # 오류

    def __init__(self, ollama_client, session: Session):
        super().__init__()
        self.ollama_client = ollama_client
        self.session = session
        self._buffer = []

    def run(self):
        try:
            for token in self.ollama_client.summarize_stream(self.session):
                self._buffer.append(token)
                self.token_ready.emit(token)
            self.finished.emit("".join(self._buffer))
        except Exception as e:
            self.error.emit(str(e))


class SummaryEditorWidget(QWidget):
    """AI 요약 편집기 위젯"""

    publish_requested = pyqtSignal(Post)  # 게시 요청

    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.current_session: Session = None
        self.ollama_client = None
        self.worker = None
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 헤더
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("📝 요약 편집기")
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title)

        header_layout.addStretch()

        # 가시성 선택
        self.visibility_combo = QComboBox()
        self.visibility_combo.addItems(["초안 (Draft)", "공개 (Public)"])
        header_layout.addWidget(QLabel("게시 방식:"))
        header_layout.addWidget(self.visibility_combo)

        layout.addWidget(header)

        # 요약 텍스트 에디터
        self.editor = QTextEdit()
        self.editor.setPlaceholderText(
            "세션을 선택하고 '요약 생성' 버튼을 클릭하면 AI가 블로그 포스트를 작성합니다.\n\n"
            "생성 후 직접 편집할 수 있습니다."
        )
        font = QFont("Malgun Gothic", self.config.ui.font_size)
        self.editor.setFont(font)
        layout.addWidget(self.editor)

        # 진행 표시줄
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # indeterminate
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # 하단 버튼
        btn_widget = QWidget()
        btn_layout = QHBoxLayout(btn_widget)

        self.clear_btn = QPushButton("🗑️ 초기화")
        self.clear_btn.clicked.connect(self.clear_content)
        btn_layout.addWidget(self.clear_btn)

        btn_layout.addStretch()

        self.copy_btn = QPushButton("📋 복사")
        self.copy_btn.clicked.connect(self.copy_to_clipboard)
        btn_layout.addWidget(self.copy_btn)

        self.publish_btn = QPushButton("📤 Hashnode 게시")
        self.publish_btn.clicked.connect(self.on_publish_clicked)
        self.publish_btn.setStyleSheet(
            "QPushButton { background: #2962ff; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px; }"
            "QPushButton:hover { background: #1a46d6; }"
            "QPushButton:disabled { background: #9e9e9e; }"
        )
        btn_layout.addWidget(self.publish_btn)

        layout.addWidget(btn_widget)

    def set_ollama_client(self, client):
        """Ollama 클라이언트 설정"""
        self.ollama_client = client

    def set_session(self, session: Session):
        """현재 세션 설정"""
        self.current_session = session

    def start_summarize(self, session: Session = None):
        """요약 생성 시작"""
        if session:
            self.current_session = session

        if not self.current_session:
            QMessageBox.warning(self, "경고", "먼저 세션을 선택해주세요.")
            return

        if not self.ollama_client:
            QMessageBox.warning(self, "경고", "Ollama 클라이언트가 초기화되지 않았습니다.")
            return

        if not self.ollama_client.is_available():
            QMessageBox.critical(
                self, "오류",
                f"Ollama 서버에 연결할 수 없습니다.\n"
                f"URL: {self.ollama_client.url}\n\n"
                "Ollama가 실행 중인지 확인해주세요."
            )
            return

        # UI 상태 변경
        self.editor.clear()
        self.progress_bar.setVisible(True)
        self.publish_btn.setEnabled(False)

        # 작업 스레드 시작
        self.worker = SummarizeWorker(self.ollama_client, self.current_session)
        self.worker.token_ready.connect(self.on_token_ready)
        self.worker.finished.connect(self.on_summarize_finished)
        self.worker.error.connect(self.on_summarize_error)
        self.worker.start()

        logger.info(f"요약 시작: {self.current_session.session_id}")

    def on_token_ready(self, token: str):
        """토큰 수신 시 에디터에 추가"""
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(token)
        self.editor.setTextCursor(cursor)
        self.editor.ensureCursorVisible()

    def on_summarize_finished(self, full_text: str):
        """요약 완료"""
        self.progress_bar.setVisible(False)
        self.publish_btn.setEnabled(True)
        logger.info("요약 완료")

    def on_summarize_error(self, error_msg: str):
        """요약 오류"""
        self.progress_bar.setVisible(False)
        self.publish_btn.setEnabled(True)
        QMessageBox.critical(self, "요약 오류", f"요약 생성 중 오류가 발생했습니다:\n{error_msg}")
        logger.error(f"요약 오류: {error_msg}")

    def on_publish_clicked(self):
        """게시 버튼 클릭"""
        content = self.editor.toPlainText().strip()
        if not content:
            QMessageBox.warning(self, "경고", "게시할 내용이 없습니다.")
            return

        # visibility 결정
        if self.visibility_combo.currentIndex() == 0:
            visibility = PostVisibility.DRAFT
        else:
            visibility = PostVisibility.PUBLIC

        # OllamaClient로 Post 객체 파싱 (있는 경우)
        if self.ollama_client:
            post = self.ollama_client.parse_post_from_markdown(content, visibility)
        else:
            post = Post(title="Claude Code 대화 요약", content=content, visibility=visibility)

        self.publish_requested.emit(post)

    def clear_content(self):
        """편집기 내용 초기화"""
        self.editor.clear()

    def copy_to_clipboard(self):
        """클립보드에 복사"""
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self.editor.toPlainText())

    def get_content(self) -> str:
        """현재 에디터 내용 반환"""
        return self.editor.toPlainText()
