"""로깅 설정 모듈"""

from pathlib import Path
from loguru import logger
import sys


def setup_logger():
    """로거 설정"""
    # 기존 핸들러 제거
    logger.remove()

    # 콘솔 출력 (exe로 패키징 시 sys.stderr가 None일 수 있음)
    if sys.stderr is not None:
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
            level="INFO",
            colorize=True,
        )

    # 파일 출력 (exe면 exe 옆 logs/, 아니면 프로젝트 루트 logs/)
    if getattr(sys, 'frozen', False):
        logs_dir = Path(sys.executable).parent / "logs"
    else:
        logs_dir = Path(__file__).parent.parent.parent / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    logger.add(
        logs_dir / "app.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="10 MB",
        retention="1 week",
        encoding="utf-8",
    )

    return logger
