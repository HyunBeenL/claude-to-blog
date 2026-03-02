"""Ollama API 클라이언트"""

import json
import requests
from typing import Generator, Optional
from loguru import logger

from src.models.session import Session
from src.models.post import Post, PostVisibility


SYSTEM_PROMPT = """당신은 기술 블로그 작성 전문가입니다.
Claude Code와의 대화 내용을 분석하여 유익한 기술 블로그 포스트를 작성해주세요.

## 출력 형식 (반드시 준수)
---
title: (흥미롭고 SEO 친화적인 제목)
tags: (태그1, 태그2, 태그3 - 최대 5개, 영어 소문자)
---

# (제목)

## 들어가며
(이 글에서 다루는 내용을 간략히 소개)

## (주요 내용 섹션들)
(대화에서 다룬 핵심 기술 내용을 체계적으로 정리)

## 마치며
(핵심 내용 요약 및 결론)

## 규칙
- 한국어로 작성
- 코드 블록은 언어 지정 (```python, ```java 등)
- 실용적이고 따라하기 쉽게 작성
- 단순히 대화를 요약하지 말고 독자에게 유용한 콘텐츠로 재구성
"""


class OllamaClient:
    """Ollama REST API 클라이언트"""

    def __init__(self, url: str = "http://localhost:11434", model: str = "qwen2.5:14b", timeout: int = 300):
        self.url = url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def is_available(self) -> bool:
        """Ollama 서버 가용성 확인"""
        try:
            resp = requests.get(f"{self.url}/api/tags", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False

    def get_available_models(self) -> list:
        """사용 가능한 모델 목록"""
        try:
            resp = requests.get(f"{self.url}/api/tags", timeout=5)
            resp.raise_for_status()
            data = resp.json()
            return [m["name"] for m in data.get("models", [])]
        except Exception as e:
            logger.error(f"모델 목록 로드 실패: {e}")
            return []

    def summarize_stream(self, session: Session) -> Generator[str, None, None]:
        """세션을 요약하여 스트리밍으로 반환"""
        conversation_text = self._format_conversation(session)

        user_prompt = f"""다음 Claude Code 대화를 기술 블로그 포스트로 변환해주세요:

---
{conversation_text}
---

위 대화를 분석하여 독자에게 유용한 기술 블로그 포스트를 작성해주세요."""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "stream": True,
        }

        logger.info(f"Ollama 요약 시작 (model={self.model})")

        try:
            with requests.post(
                f"{self.url}/api/chat",
                json=payload,
                stream=True,
                timeout=self.timeout,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line.decode("utf-8"))
                        token = chunk.get("message", {}).get("content", "")
                        if token:
                            yield token
                        if chunk.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue
        except requests.RequestException as e:
            logger.error(f"Ollama API 호출 실패: {e}")
            raise

    def summarize(self, session: Session) -> str:
        """세션을 요약하여 전체 문자열로 반환"""
        return "".join(self.summarize_stream(session))

    def parse_post_from_markdown(self, markdown: str, visibility: PostVisibility = PostVisibility.DRAFT) -> Post:
        """Ollama가 생성한 Markdown에서 Post 객체 파싱"""
        title = ""
        tags = []
        content = markdown

        lines = markdown.split("\n")
        if lines and lines[0].strip() == "---":
            # front matter 파싱
            end_idx = -1
            for i in range(1, len(lines)):
                if lines[i].strip() == "---":
                    end_idx = i
                    break

            if end_idx > 0:
                front_matter = lines[1:end_idx]
                content = "\n".join(lines[end_idx + 1:]).strip()

                for fm_line in front_matter:
                    if fm_line.startswith("title:"):
                        title = fm_line[6:].strip()
                    elif fm_line.startswith("tags:"):
                        raw_tags = fm_line[5:].strip()
                        tags = [t.strip() for t in raw_tags.split(",") if t.strip()]

        # title이 없으면 첫 번째 H1에서 추출
        if not title:
            for line in content.split("\n"):
                if line.startswith("# "):
                    title = line[2:].strip()
                    break

        if not title:
            title = "Claude Code 대화 요약"

        return Post(
            title=title,
            content=content,
            tags=tags,
            visibility=visibility,
        )

    def _format_conversation(self, session: Session) -> str:
        """세션을 Ollama 프롬프트용 텍스트로 변환"""
        lines = []
        for msg in session.messages:
            role_label = "사용자" if msg.role.value == "user" else "Claude"
            # 너무 긴 메시지는 자름 (토큰 제한 방지)
            content = msg.content
            if len(content) > 3000:
                content = content[:3000] + "\n... (이하 생략)"
            lines.append(f"[{role_label}]\n{content}")
        return "\n\n".join(lines)
