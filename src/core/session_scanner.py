"""Claude Code 세션 스캐너"""

import json
from pathlib import Path
from typing import List, Optional
from loguru import logger

from src.models.session import Session, SessionInfo
from src.models.message import Message, MessageRole


class SessionScanner:
    """Claude Code 세션 디렉토리를 스캔하고 파싱하는 클래스"""

    def __init__(self, sessions_base_dir: Optional[str] = None):
        if sessions_base_dir:
            self.base_dir = Path(sessions_base_dir).expanduser()
        else:
            self.base_dir = Path.home() / ".claude" / "projects"

    def get_all_project_dirs(self) -> List[Path]:
        """모든 프로젝트 디렉토리 반환"""
        if not self.base_dir.exists():
            logger.warning(f"Claude 프로젝트 디렉토리가 없습니다: {self.base_dir}")
            return []
        return [p for p in self.base_dir.iterdir() if p.is_dir()]

    def get_sessions_index(self, project_dir: Path) -> List[SessionInfo]:
        """sessions-index.json에서 세션 목록 로드"""
        index_file = project_dir / "sessions-index.json"
        if not index_file.exists():
            return []

        try:
            with open(index_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            sessions = []
            for entry in data.get("entries", []):
                info = SessionInfo(
                    session_id=entry.get("sessionId", ""),
                    full_path=entry.get("fullPath", ""),
                    first_prompt=entry.get("firstPrompt", ""),
                    summary=entry.get("summary", ""),
                    message_count=entry.get("messageCount", 0),
                    created=entry.get("created", ""),
                    modified=entry.get("modified", ""),
                    project_path=entry.get("projectPath", ""),
                )
                sessions.append(info)
            return sessions
        except Exception as e:
            logger.error(f"세션 인덱스 로드 실패 ({project_dir}): {e}")
            return []

    def scan_all_sessions(self) -> List[SessionInfo]:
        """모든 프로젝트의 세션 목록 반환 (수정일 내림차순)"""
        all_sessions = []
        for project_dir in self.get_all_project_dirs():
            sessions = self.get_sessions_index(project_dir)
            all_sessions.extend(sessions)

        # 수정일 내림차순 정렬
        all_sessions.sort(key=lambda s: s.modified, reverse=True)
        logger.info(f"총 {len(all_sessions)}개 세션 스캔 완료")
        return all_sessions

    def scan_current_project(self) -> List[SessionInfo]:
        """현재 프로젝트(C--claude-to-blog)의 세션만 반환"""
        for project_dir in self.get_all_project_dirs():
            if "claude-to-blog" in project_dir.name.lower():
                sessions = self.get_sessions_index(project_dir)
                sessions.sort(key=lambda s: s.modified, reverse=True)
                return sessions
        return []

    def load_session(self, session_info: SessionInfo) -> Optional[Session]:
        """JSONL 파일에서 전체 세션 데이터 로드"""
        jsonl_path = Path(session_info.full_path)

        # Windows 경로를 현재 OS에 맞게 변환
        if not jsonl_path.exists():
            # 대체 경로 시도 (projects 디렉토리에서 검색)
            for project_dir in self.get_all_project_dirs():
                candidate = project_dir / f"{session_info.session_id}.jsonl"
                if candidate.exists():
                    jsonl_path = candidate
                    break

        if not jsonl_path.exists():
            logger.warning(f"JSONL 파일 없음: {session_info.full_path}")
            return None

        try:
            messages = self._parse_jsonl(jsonl_path)
            return Session(
                session_id=session_info.session_id,
                title=session_info.summary or session_info.first_prompt[:50],
                summary=session_info.summary,
                created=session_info.created,
                modified=session_info.modified,
                project_path=session_info.project_path,
                messages=messages,
            )
        except Exception as e:
            logger.error(f"세션 로드 실패 ({session_info.session_id}): {e}")
            return None

    def _parse_jsonl(self, jsonl_path: Path) -> List[Message]:
        """JSONL 파일에서 메시지 추출 (타임스탬프 순 정렬)"""
        raw_lines = []
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    raw_lines.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

        messages = []
        for entry in raw_lines:
            entry_type = entry.get("type", "")
            if entry_type not in ("user", "assistant"):
                continue

            # 사이드체인(branched) 메시지 제외
            if entry.get("isSidechain", False):
                continue

            msg_data = entry.get("message", {})
            role_str = msg_data.get("role", "")
            if role_str not in ("user", "assistant"):
                continue

            content = self._extract_content(msg_data.get("content", ""))
            if not content:
                continue

            try:
                role = MessageRole(role_str)
            except ValueError:
                continue

            messages.append(Message(
                role=role,
                content=content,
                timestamp=entry.get("timestamp"),
                uuid=entry.get("uuid"),
            ))

        # 타임스탬프 오름차순 정렬
        messages.sort(key=lambda m: m.timestamp or "")
        return messages

    def _extract_content(self, content) -> str:
        """content 필드에서 텍스트 추출 (str 또는 list)"""
        if isinstance(content, str):
            return content.strip()
        elif isinstance(content, list):
            texts = []
            for block in content:
                if isinstance(block, dict):
                    block_type = block.get("type", "")
                    if block_type == "text":
                        texts.append(block.get("text", ""))
                    elif block_type == "thinking":
                        pass  # thinking 블록은 건너뜀
                    # tool_use, tool_result 등은 건너뜀
            return "\n".join(t for t in texts if t).strip()
        return ""

