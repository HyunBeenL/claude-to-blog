"""세션 목록 위젯"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem,
    QLabel, QLineEdit, QHBoxLayout, QComboBox
)
from PyQt6.QtCore import pyqtSignal, Qt
from loguru import logger

from src.utils.config import Config
from src.core.session_scanner import SessionScanner
from src.models.session import SessionInfo


class SessionListWidget(QWidget):
    """Claude Code 세션 목록 위젯"""

    session_selected = pyqtSignal(SessionInfo)  # 세션 선택 시그널

    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.scanner = SessionScanner()
        self.all_sessions: list[SessionInfo] = []
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 제목
        title = QLabel("📋 Claude Code 세션")
        title.setStyleSheet("font-size: 14px; font-weight: bold; padding: 4px;")
        layout.addWidget(title)

        # 검색 바
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("🔍 세션 검색...")
        self.search_box.textChanged.connect(self.filter_sessions)
        layout.addWidget(self.search_box)

        # 정렬 옵션
        sort_row = QHBoxLayout()
        sort_row.addWidget(QLabel("정렬:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["최신순", "오래된순", "이름순"])
        self.sort_combo.currentIndexChanged.connect(self.refresh)
        sort_row.addWidget(self.sort_combo)
        sort_row.addStretch()
        layout.addLayout(sort_row)

        # 세션 카운트 레이블
        self.count_label = QLabel("0개 세션")
        self.count_label.setStyleSheet("color: #666; font-size: 11px; padding: 2px 4px;")
        layout.addWidget(self.count_label)

        # 세션 리스트
        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.on_item_clicked)
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setStyleSheet("""
            QListWidget::item { padding: 6px; border-bottom: 1px solid #eee; }
            QListWidget::item:selected { background: #e3f2fd; color: #000; }
            QListWidget::item:hover { background: #f5f5f5; }
        """)
        layout.addWidget(self.list_widget)

        # 초기 로드
        self.refresh()

    def refresh(self):
        """세션 목록 새로고침"""
        logger.info("세션 목록 새로고침")
        self.list_widget.clear()

        sessions = self.scanner.scan_all_sessions()

        # 정렬 적용
        sort_idx = self.sort_combo.currentIndex()
        if sort_idx == 0:
            sessions.sort(key=lambda s: s.modified, reverse=True)
        elif sort_idx == 1:
            sessions.sort(key=lambda s: s.modified, reverse=False)
        elif sort_idx == 2:
            sessions.sort(key=lambda s: s.summary.lower())

        self.all_sessions = sessions

        for info in sessions:
            self._add_session_item(info)

        self.count_label.setText(f"{len(sessions)}개 세션")
        logger.info(f"{len(sessions)}개 세션 로드 완료")

        # 검색어가 있으면 다시 필터링
        if self.search_box.text():
            self.filter_sessions(self.search_box.text())

    def _add_session_item(self, info: SessionInfo):
        """세션 아이템 추가"""
        # 날짜 포맷: 2026-03-02T07:55:25.168Z → 2026-03-02
        date_str = info.modified[:10] if info.modified else ""

        title = info.summary or info.first_prompt[:60]
        msg_count = info.message_count

        display_text = f"{title}\n📅 {date_str}  💬 {msg_count}개"

        item = QListWidgetItem(display_text)
        item.setData(Qt.ItemDataRole.UserRole, info)  # SessionInfo 저장
        item.setToolTip(
            f"세션 ID: {info.session_id}\n"
            f"프로젝트: {info.project_path}\n"
            f"생성: {info.created[:19]}\n"
            f"수정: {info.modified[:19]}"
        )
        self.list_widget.addItem(item)

    def filter_sessions(self, text: str):
        """세션 필터링"""
        text_lower = text.lower()
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            info: SessionInfo = item.data(Qt.ItemDataRole.UserRole)
            searchable = (
                (info.summary or "") + " " +
                (info.first_prompt or "") + " " +
                (info.project_path or "")
            ).lower()
            item.setHidden(text_lower not in searchable)

    def on_item_clicked(self, item: QListWidgetItem):
        """아이템 클릭 이벤트"""
        info: SessionInfo = item.data(Qt.ItemDataRole.UserRole)
        if info:
            logger.info(f"세션 클릭: {info.session_id}")
            self.session_selected.emit(info)
