"""설정 관리 모듈"""

from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class AppConfig(BaseModel):
    """애플리케이션 설정"""
    name: str = "Claude-to-Blog"
    version: str = "2.0.0"
    language: str = "ko"


class ClaudeConfig(BaseModel):
    """Claude Code 설정"""
    sessions_dir: str = "~/.claude/sessions"
    auto_scan: bool = True


class OllamaConfig(BaseModel):
    """Ollama 설정"""
    url: str = "http://localhost:11434"
    model: str = "qwen2.5:14b"
    timeout: int = 300
    temperature: float = 0.7


class HashnodeConfig(BaseModel):
    """Hashnode 설정"""
    api_url: str = "https://gql.hashnode.com"
    api_key: str = ""
    publication_id: str = ""
    blog_url: str = ""
    default_visibility: str = "draft"


class PathsConfig(BaseModel):
    """경로 설정"""
    data_dir: str = "./data"
    conversations_dir: str = "./data/conversations"
    drafts_dir: str = "./data/drafts"
    logs_dir: str = "./logs"


class UIConfig(BaseModel):
    """UI 설정"""
    theme: str = "light"
    window_width: int = 1200
    window_height: int = 800
    font_size: int = 12


class LoggingConfig(BaseModel):
    """로깅 설정"""
    level: str = "INFO"
    format: str = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}"
    rotation: str = "10 MB"
    retention: str = "1 week"


class Config(BaseModel):
    """전체 설정"""
    app: AppConfig = Field(default_factory=AppConfig)
    claude: ClaudeConfig = Field(default_factory=ClaudeConfig)
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    hashnode: HashnodeConfig = Field(default_factory=HashnodeConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    ui: UIConfig = Field(default_factory=UIConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)


def load_yaml(file_path: Path) -> Dict[str, Any]:
    """YAML 파일 로드"""
    if not file_path.exists():
        return {}

    with open(file_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def merge_dicts(base: Dict, override: Dict) -> Dict:
    """딕셔너리 병합 (재귀적)"""
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value

    return result


def _get_base_dir() -> Path:
    """실행 환경에 따라 기준 경로 반환 (일반 실행 vs PyInstaller exe)"""
    import sys
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS)
    return Path(__file__).parent.parent.parent


def load_config() -> Config:
    """설정 로드 (default.yaml + user.yaml)"""
    config_dir = _get_base_dir() / "config"

    # 기본 설정 로드
    default_config = load_yaml(config_dir / "default.yaml")

    # 사용자 설정 로드 (exe 옆 또는 프로젝트 루트의 config/user.yaml)
    import sys
    if getattr(sys, 'frozen', False):
        user_config_path = Path(sys.executable).parent / "config" / "user.yaml"
    else:
        user_config_path = config_dir / "user.yaml"
    user_config = load_yaml(user_config_path)

    # 병합
    merged_config = merge_dicts(default_config, user_config)

    # Pydantic 모델로 변환
    return Config(**merged_config)


def save_user_config(config: Config) -> None:
    """사용자 설정 저장"""
    import sys
    if getattr(sys, 'frozen', False):
        config_dir = Path(sys.executable).parent / "config"
    else:
        config_dir = Path(__file__).parent.parent.parent / "config"
    config_dir.mkdir(parents=True, exist_ok=True)

    user_config_path = config_dir / "user.yaml"

    # 사용자가 변경할 수 있는 설정만 저장
    user_data = {
        "hashnode": config.hashnode.model_dump(exclude_none=True),
        "ollama": config.ollama.model_dump(exclude_none=True),
        "ui": config.ui.model_dump(exclude_none=True),
    }

    with open(user_config_path, 'w', encoding='utf-8') as f:
        yaml.dump(user_data, f, allow_unicode=True, default_flow_style=False)
