"""설정 다이얼로그"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox,
    QLabel, QPushButton, QTabWidget, QWidget,
    QMessageBox, QGroupBox
)
from PyQt6.QtCore import Qt
from loguru import logger

from src.utils.config import Config, save_user_config


class SettingsDialog(QDialog):
    """설정 다이얼로그"""

    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("설정")
        self.setMinimumWidth(500)
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        layout = QVBoxLayout(self)

        # 탭 위젯
        tabs = QTabWidget()

        # Ollama 탭
        tabs.addTab(self._create_ollama_tab(), "🤖 Ollama")

        # Hashnode 탭
        tabs.addTab(self._create_hashnode_tab(), "📝 Hashnode")

        # UI 탭
        tabs.addTab(self._create_ui_tab(), "🎨 화면")

        layout.addWidget(tabs)

        # 버튼
        btn_layout = QHBoxLayout()

        test_btn = QPushButton("🔌 연결 테스트")
        test_btn.clicked.connect(self.test_connections)
        btn_layout.addWidget(test_btn)

        btn_layout.addStretch()

        cancel_btn = QPushButton("취소")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("저장")
        save_btn.setDefault(True)
        save_btn.setStyleSheet(
            "QPushButton { background: #2962ff; color: white; font-weight: bold; padding: 6px 20px; border-radius: 4px; }"
            "QPushButton:hover { background: #1a46d6; }"
        )
        save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _create_ollama_tab(self) -> QWidget:
        """Ollama 설정 탭"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("Ollama 설정")
        form = QFormLayout(group)

        self.ollama_url = QLineEdit(self.config.ollama.url)
        self.ollama_url.setPlaceholderText("http://localhost:11434")
        form.addRow("서버 URL:", self.ollama_url)

        self.ollama_model = QLineEdit(self.config.ollama.model)
        self.ollama_model.setPlaceholderText("qwen2.5:14b")
        form.addRow("모델:", self.ollama_model)

        self.ollama_timeout = QSpinBox()
        self.ollama_timeout.setRange(30, 3600)
        self.ollama_timeout.setValue(self.config.ollama.timeout)
        self.ollama_timeout.setSuffix(" 초")
        form.addRow("타임아웃:", self.ollama_timeout)

        self.ollama_temperature = QDoubleSpinBox()
        self.ollama_temperature.setRange(0.0, 2.0)
        self.ollama_temperature.setSingleStep(0.1)
        self.ollama_temperature.setValue(self.config.ollama.temperature)
        form.addRow("Temperature:", self.ollama_temperature)

        layout.addWidget(group)
        layout.addWidget(QLabel(
            "💡 Ollama가 실행 중이어야 요약 기능을 사용할 수 있습니다.\n"
            "   추천 모델: qwen2.5:14b, llama3.1:8b, mistral:7b"
        ))
        layout.addStretch()

        return widget

    def _create_hashnode_tab(self) -> QWidget:
        """Hashnode 설정 탭"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("Hashnode API 설정")
        form = QFormLayout(group)

        self.hashnode_api_key = QLineEdit(self.config.hashnode.api_key)
        self.hashnode_api_key.setPlaceholderText("Hashnode Personal Access Token")
        self.hashnode_api_key.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("API 키:", self.hashnode_api_key)

        self.hashnode_publication_id = QLineEdit(self.config.hashnode.publication_id)
        self.hashnode_publication_id.setPlaceholderText("Publication ID (Hashnode 대시보드에서 확인)")
        form.addRow("Publication ID:", self.hashnode_publication_id)

        self.hashnode_blog_url = QLineEdit(self.config.hashnode.blog_url)
        self.hashnode_blog_url.setPlaceholderText("yourblog.hashnode.dev")
        form.addRow("블로그 URL:", self.hashnode_blog_url)

        self.hashnode_visibility = QComboBox()
        self.hashnode_visibility.addItems(["draft", "public"])
        idx = 0 if self.config.hashnode.default_visibility == "draft" else 1
        self.hashnode_visibility.setCurrentIndex(idx)
        form.addRow("기본 게시 방식:", self.hashnode_visibility)

        layout.addWidget(group)
        layout.addWidget(QLabel(
            "💡 Hashnode API 키는 hashnode.com → 계정 설정 → Developer에서 발급받을 수 있습니다."
        ))
        layout.addStretch()

        return widget

    def _create_ui_tab(self) -> QWidget:
        """UI 설정 탭"""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        group = QGroupBox("화면 설정")
        form = QFormLayout(group)

        self.font_size = QSpinBox()
        self.font_size.setRange(8, 24)
        self.font_size.setValue(self.config.ui.font_size)
        self.font_size.setSuffix(" pt")
        form.addRow("글꼴 크기:", self.font_size)

        self.window_width = QSpinBox()
        self.window_width.setRange(800, 3840)
        self.window_width.setValue(self.config.ui.window_width)
        self.window_width.setSuffix(" px")
        form.addRow("창 너비:", self.window_width)

        self.window_height = QSpinBox()
        self.window_height.setRange(600, 2160)
        self.window_height.setValue(self.config.ui.window_height)
        self.window_height.setSuffix(" px")
        form.addRow("창 높이:", self.window_height)

        layout.addWidget(group)
        layout.addStretch()

        return widget

    def save_settings(self):
        """설정 저장"""
        # Ollama 설정 업데이트
        self.config.ollama.url = self.ollama_url.text().strip()
        self.config.ollama.model = self.ollama_model.text().strip()
        self.config.ollama.timeout = self.ollama_timeout.value()
        self.config.ollama.temperature = self.ollama_temperature.value()

        # Hashnode 설정 업데이트
        self.config.hashnode.api_key = self.hashnode_api_key.text().strip()
        self.config.hashnode.publication_id = self.hashnode_publication_id.text().strip()
        self.config.hashnode.blog_url = self.hashnode_blog_url.text().strip()
        self.config.hashnode.default_visibility = self.hashnode_visibility.currentText()

        # UI 설정 업데이트
        self.config.ui.font_size = self.font_size.value()
        self.config.ui.window_width = self.window_width.value()
        self.config.ui.window_height = self.window_height.value()

        # 파일에 저장
        try:
            save_user_config(self.config)
            logger.info("설정 저장 완료")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "저장 실패", f"설정 저장 중 오류가 발생했습니다:\n{e}")

    def test_connections(self):
        """연결 테스트"""
        from src.core.ollama_client import OllamaClient
        from src.api.hashnode_client import HashnodeClient

        results = []

        # Ollama 테스트
        url = self.ollama_url.text().strip()
        ollama = OllamaClient(url=url)
        if ollama.is_available():
            models = ollama.get_available_models()
            results.append(f"✅ Ollama 연결 성공\n   사용 가능한 모델: {', '.join(models[:5]) or '없음'}")
        else:
            results.append(f"❌ Ollama 연결 실패 ({url})")

        # Hashnode 테스트
        api_key = self.hashnode_api_key.text().strip()
        pub_id = self.hashnode_publication_id.text().strip()
        if api_key and pub_id:
            hashnode = HashnodeClient(api_key=api_key, publication_id=pub_id)
            if hashnode.test_connection():
                results.append("✅ Hashnode 연결 성공")
            else:
                results.append("❌ Hashnode 연결 실패 (API 키 확인 필요)")
        else:
            results.append("⚠️ Hashnode: API 키 또는 Publication ID가 없음")

        QMessageBox.information(self, "연결 테스트 결과", "\n\n".join(results))
