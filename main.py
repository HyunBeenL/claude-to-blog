#!/usr/bin/env python3
"""
Claude-to-Blog - Python GUI Application
Claude Code 대화를 Hashnode 블로그로 변환하는 데스크톱 애플리케이션
"""

import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from PyQt6.QtWidgets import QApplication
from src.ui.main_window import MainWindow
from src.utils.logger import setup_logger
from src.utils.config import load_config

def main():
    """애플리케이션 메인 함수"""
    # 로거 설정
    logger = setup_logger()
    logger.info("Claude-to-Blog 애플리케이션 시작")

    # 설정 로드
    config = load_config()
    logger.info(f"설정 로드 완료: {config.app.name}")

    # Qt 애플리케이션 생성
    app = QApplication(sys.argv)
    app.setApplicationName("Claude-to-Blog")
    app.setOrganizationName("ClaudeBlog")

    # 메인 윈도우 생성
    window = MainWindow(config)
    window.show()

    # 이벤트 루프 시작
    logger.info("GUI 시작")
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
