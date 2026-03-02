"""메인 윈도우"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSplitter, QStatusBar, QMenuBar,
    QMenu, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction
from loguru import logger

from src.utils.config import Config
from src.ui.session_list import SessionListWidget
from src.ui.conversation_view import ConversationViewWidget
from src.ui.summary_editor import SummaryEditorWidget
from src.ui.settings_dialog import SettingsDialog
from src.core.session_scanner import SessionScanner
from src.core.ollama_client import OllamaClient
from src.api.hashnode_client import HashnodeClient
from src.models.session import SessionInfo, Session
from src.models.post import Post, PostVisibility


class SessionLoaderWorker(QThread):
    """세션 JSONL 로드 작업 스레드"""
    finished = pyqtSignal(object)  # Session 또는 None
    error = pyqtSignal(str)

    def __init__(self, scanner: SessionScanner, session_info: SessionInfo):
        super().__init__()
        self.scanner = scanner
        self.session_info = session_info

    def run(self):
        try:
            session = self.scanner.load_session(self.session_info)
            self.finished.emit(session)
        except Exception as e:
            self.error.emit(str(e))


class PublishWorker(QThread):
    """Hashnode 게시 작업 스레드"""
    finished = pyqtSignal(object)  # Post
    error = pyqtSignal(str)

    def __init__(self, client: HashnodeClient, post: Post):
        super().__init__()
        self.client = client
        self.post = post

    def run(self):
        try:
            published = self.client.publish(self.post)
            self.finished.emit(published)
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """메인 윈도우"""

    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.scanner = SessionScanner()
        self.ollama_client = OllamaClient(
            url=config.ollama.url,
            model=config.ollama.model,
            timeout=config.ollama.timeout,
        )
        self.hashnode_client = HashnodeClient(
            api_key=config.hashnode.api_key,
            publication_id=config.hashnode.publication_id,
            api_url=config.hashnode.api_url,
        )
        self.current_session: Session = None
        self._loader_worker = None
        self._publish_worker = None
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        self.setWindowTitle(f"{self.config.app.name} v{self.config.app.version}")
        self.resize(self.config.ui.window_width, self.config.ui.window_height)

        # 메뉴바 생성
        self.create_menu_bar()

        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 메인 레이아웃
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(4, 4, 4, 4)

        # 상단 툴바
        toolbar = self.create_toolbar()
        main_layout.addWidget(toolbar)

        # 스플리터 (좌우 분할)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 좌측: 세션 목록
        self.session_list = SessionListWidget(self.config)
        splitter.addWidget(self.session_list)

        # 우측 스플리터 (상하 분할)
        right_splitter = QSplitter(Qt.Orientation.Vertical)

        # 우측 상단: 대화 뷰
        self.conversation_view = ConversationViewWidget(self.config)
        right_splitter.addWidget(self.conversation_view)

        # 우측 하단: 요약 편집기
        self.summary_editor = SummaryEditorWidget(self.config)
        self.summary_editor.set_ollama_client(self.ollama_client)
        right_splitter.addWidget(self.summary_editor)

        splitter.addWidget(right_splitter)

        # 비율 설정 (좌:우 = 1:2)
        splitter.setSizes([350, 850])
        right_splitter.setSizes([400, 400])

        main_layout.addWidget(splitter)

        # 상태바
        self.statusBar().showMessage("준비")

        # 시그널 연결
        self.connect_signals()

        logger.info("메인 윈도우 초기화 완료")

    def create_menu_bar(self):
        """메뉴바 생성"""
        menubar = self.menuBar()

        # 파일 메뉴
        file_menu = menubar.addMenu("파일(&F)")

        refresh_action = QAction("새로고침(&R)", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_sessions)
        file_menu.addAction(refresh_action)

        file_menu.addSeparator()

        exit_action = QAction("종료(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 편집 메뉴
        edit_menu = menubar.addMenu("편집(&E)")

        settings_action = QAction("설정(&S)", self)
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self.show_settings)
        edit_menu.addAction(settings_action)

        # 도움말 메뉴
        help_menu = menubar.addMenu("도움말(&H)")

        about_action = QAction("정보(&A)", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def create_toolbar(self) -> QWidget:
        """툴바 생성"""
        toolbar = QWidget()
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(0, 0, 0, 4)

        # 제목
        title_label = QLabel("Claude-to-Blog")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #1976d2;")
        layout.addWidget(title_label)

        layout.addStretch()

        # 버튼들
        refresh_btn = QPushButton("🔄 새로고침")
        refresh_btn.setToolTip("세션 목록을 다시 스캔합니다 (F5)")
        refresh_btn.clicked.connect(self.refresh_sessions)
        layout.addWidget(refresh_btn)

        self.summarize_btn = QPushButton("🤖 요약 생성")
        self.summarize_btn.setToolTip("Ollama AI로 선택한 세션을 요약합니다")
        self.summarize_btn.clicked.connect(self.generate_summary)
        self.summarize_btn.setStyleSheet(
            "QPushButton { background: #4caf50; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px; }"
            "QPushButton:hover { background: #388e3c; }"
            "QPushButton:disabled { background: #9e9e9e; }"
        )
        layout.addWidget(self.summarize_btn)

        self.publish_btn = QPushButton("📤 Hashnode 게시")
        self.publish_btn.setToolTip("요약된 내용을 Hashnode에 게시합니다")
        self.publish_btn.clicked.connect(self.publish_post)
        self.publish_btn.setStyleSheet(
            "QPushButton { background: #2962ff; color: white; font-weight: bold; padding: 6px 14px; border-radius: 4px; }"
            "QPushButton:hover { background: #1a46d6; }"
            "QPushButton:disabled { background: #9e9e9e; }"
        )
        layout.addWidget(self.publish_btn)

        return toolbar

    def connect_signals(self):
        """시그널 연결"""
        self.session_list.session_selected.connect(self.on_session_selected)
        self.summary_editor.publish_requested.connect(self.on_publish_requested)

    def on_session_selected(self, session_info: SessionInfo):
        """세션 선택 이벤트 - JSONL 파일 로드"""
        logger.info(f"세션 선택: {session_info.session_id}")
        self.statusBar().showMessage(f"세션 로드 중: {session_info.summary or session_info.session_id}")

        # 백그라운드 로드
        self._loader_worker = SessionLoaderWorker(self.scanner, session_info)
        self._loader_worker.finished.connect(self.on_session_loaded)
        self._loader_worker.error.connect(self.on_session_load_error)
        self._loader_worker.start()

    def on_session_loaded(self, session: Session):
        """세션 로드 완료"""
        if session is None:
            self.statusBar().showMessage("세션 로드 실패")
            QMessageBox.warning(self, "오류", "세션 파일을 찾을 수 없습니다.")
            return

        self.current_session = session
        self.conversation_view.load_session(session)
        self.summary_editor.set_session(session)

        msg_count = len(session.messages)
        self.statusBar().showMessage(
            f"세션 로드 완료: {session.display_title} ({msg_count}개 메시지)"
        )

    def on_session_load_error(self, error_msg: str):
        """세션 로드 오류"""
        logger.error(f"세션 로드 오류: {error_msg}")
        self.statusBar().showMessage("세션 로드 실패")
        QMessageBox.critical(self, "로드 오류", f"세션 로드 중 오류:\n{error_msg}")

    def refresh_sessions(self):
        """세션 목록 새로고침"""
        logger.info("세션 목록 새로고침")
        self.statusBar().showMessage("세션 스캔 중...")
        self.session_list.refresh()
        self.statusBar().showMessage("세션 스캔 완료")

    def generate_summary(self):
        """AI 요약 생성"""
        if not self.current_session:
            QMessageBox.warning(self, "알림", "먼저 세션을 선택해주세요.")
            return

        self.summarize_btn.setEnabled(False)
        self.statusBar().showMessage("Ollama AI 요약 생성 중...")

        self.summary_editor.start_summarize(self.current_session)

        # 요약 완료 후 버튼 재활성화 (worker의 finished 시그널에서)
        self.summary_editor.worker.finished.connect(
            lambda _: self._on_summarize_done()
        )
        self.summary_editor.worker.error.connect(
            lambda _: self._on_summarize_done()
        )

    def _on_summarize_done(self):
        """요약 완료 후 처리"""
        self.summarize_btn.setEnabled(True)
        self.statusBar().showMessage("요약 생성 완료")

    def publish_post(self):
        """게시하기 버튼 클릭"""
        content = self.summary_editor.get_content().strip()
        if not content:
            QMessageBox.warning(self, "알림", "먼저 요약을 생성해주세요.")
            return

        # Post 객체 생성
        post = self.ollama_client.parse_post_from_markdown(
            content, PostVisibility.DRAFT
        )
        self.on_publish_requested(post)

    def on_publish_requested(self, post: Post):
        """게시 요청 처리"""
        if not self.hashnode_client.is_configured():
            reply = QMessageBox.question(
                self, "설정 필요",
                "Hashnode API 키와 Publication ID가 설정되지 않았습니다.\n설정 창을 열까요?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.show_settings()
            return

        # 게시 확인
        visibility_str = "초안(Draft)" if post.visibility == PostVisibility.DRAFT else "공개(Public)"
        reply = QMessageBox.question(
            self, "게시 확인",
            f"다음 포스트를 Hashnode에 게시할까요?\n\n"
            f"제목: {post.title}\n"
            f"태그: {', '.join(post.tags) or '없음'}\n"
            f"방식: {visibility_str}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        self.publish_btn.setEnabled(False)
        self.statusBar().showMessage("Hashnode에 게시 중...")

        self._publish_worker = PublishWorker(self.hashnode_client, post)
        self._publish_worker.finished.connect(self.on_publish_finished)
        self._publish_worker.error.connect(self.on_publish_error)
        self._publish_worker.start()

    def on_publish_finished(self, post: Post):
        """게시 완료"""
        self.publish_btn.setEnabled(True)
        self.statusBar().showMessage(f"게시 완료: {post.post_url}")

        msg = f"게시 완료!\n\n제목: {post.title}\nURL: {post.post_url or '(초안)'}"
        QMessageBox.information(self, "게시 완료", msg)
        logger.info(f"게시 완료: {post.post_url}")

    def on_publish_error(self, error_msg: str):
        """게시 오류"""
        self.publish_btn.setEnabled(True)
        self.statusBar().showMessage("게시 실패")
        QMessageBox.critical(self, "게시 오류", f"게시 중 오류가 발생했습니다:\n{error_msg}")
        logger.error(f"게시 오류: {error_msg}")

    def show_settings(self):
        """설정 다이얼로그 표시"""
        dialog = SettingsDialog(self.config, self)
        if dialog.exec():
            # 클라이언트 재초기화
            self.ollama_client = OllamaClient(
                url=self.config.ollama.url,
                model=self.config.ollama.model,
                timeout=self.config.ollama.timeout,
            )
            self.hashnode_client = HashnodeClient(
                api_key=self.config.hashnode.api_key,
                publication_id=self.config.hashnode.publication_id,
                api_url=self.config.hashnode.api_url,
            )
            self.summary_editor.set_ollama_client(self.ollama_client)
            logger.info("설정 적용 완료")
            self.statusBar().showMessage("설정이 저장되었습니다")

    def show_about(self):
        """정보 다이얼로그"""
        QMessageBox.about(
            self, "정보",
            f"""<h2>{self.config.app.name}</h2>
            <p>버전: {self.config.app.version}</p>
            <p>Claude Code 대화를 AI로 요약하여<br>
            Hashnode 블로그에 자동 게시하는 도구입니다.</p>
            <p><b>기술 스택:</b></p>
            <ul>
                <li>PyQt6 - GUI 프레임워크</li>
                <li>Ollama - 로컬 LLM</li>
                <li>Hashnode GraphQL API</li>
            </ul>
            <p>MIT License</p>
            """
        )
