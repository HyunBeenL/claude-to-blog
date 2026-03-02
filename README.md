# Claude-to-Blog (Python GUI)

Claude Code 대화 내용을 AI로 요약하여 Hashnode 블로그에 자동 게시하는 데스크톱 애플리케이션입니다.

## 기능

- 🖥️ **현대적인 GUI**: PyQt6 기반 직관적인 사용자 인터페이스
- 📝 **Claude Code 연동**: 세션 자동 스캔 및 대화 불러오기
- 🤖 **AI 요약**: Ollama를 사용한 로컬 LLM 요약
- 📤 **Hashnode 게시**: 블로그 자동 게시 기능
- 💾 **대화 관리**: JSON/Markdown 형식으로 저장

## 요구사항

- Python 3.10 이상
- Ollama (로컬 LLM)
- Hashnode 계정 및 API 키

## 설치

```bash
# 가상환경 생성 (권장)
python -m venv venv

# 가상환경 활성화
# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate

# 의존성 설치
pip install -r requirements.txt
```

## 초기 설정

### 1. Ollama 설치

```bash
# https://ollama.ai 에서 다운로드 후 설치

# 모델 다운로드
ollama pull qwen2.5:14b
```

### 2. Hashnode API 키 발급

1. https://hashnode.com 로그인
2. Settings > Developer > Personal Access Tokens
3. Publication ID는 Publication 설정에서 확인

## 사용법

### GUI 실행

```bash
python main.py
```

또는

```bash
python -m src.main
```

### 기능 설명

1. **세션 불러오기**: Claude Code 세션 목록에서 선택
2. **대화 보기**: 선택한 세션의 대화 내용 확인
3. **AI 요약**: Ollama로 블로그 글 생성
4. **초안 편집**: 생성된 글 수정
5. **게시**: Hashnode에 공개/비공개 게시

## 프로젝트 구조

```
claude-to-blog/
├── src/
│   ├── __init__.py
│   ├── main.py                 # 애플리케이션 진입점
│   ├── ui/                     # GUI 관련
│   │   ├── __init__.py
│   │   ├── main_window.py      # 메인 윈도우
│   │   ├── session_list.py     # 세션 목록 위젯
│   │   ├── conversation_view.py # 대화 뷰어
│   │   ├── summary_editor.py   # 요약 편집기
│   │   └── settings_dialog.py  # 설정 다이얼로그
│   ├── core/                   # 핵심 로직
│   │   ├── __init__.py
│   │   ├── claude_importer.py  # Claude Code 임포트
│   │   ├── conversation.py     # 대화 관리
│   │   ├── summarizer.py       # AI 요약
│   │   └── publisher.py        # Hashnode 게시
│   ├── api/                    # 외부 API
│   │   ├── __init__.py
│   │   ├── ollama.py           # Ollama API 클라이언트
│   │   └── hashnode.py         # Hashnode API 클라이언트
│   ├── models/                 # 데이터 모델
│   │   ├── __init__.py
│   │   ├── session.py
│   │   ├── message.py
│   │   └── post.py
│   └── utils/                  # 유틸리티
│       ├── __init__.py
│       ├── config.py           # 설정 관리
│       └── logger.py           # 로깅
├── config/
│   └── default.yaml            # 기본 설정
├── data/                       # 데이터 저장
│   ├── conversations/          # 대화 저장
│   └── drafts/                 # 초안 저장
├── tests/                      # 테스트
│   └── __init__.py
├── requirements.txt            # Python 의존성
├── .gitignore
├── README.md
└── 프로젝트_요약.md
```

## 기술 스택

- **GUI**: PyQt6
- **HTTP**: requests, httpx
- **JSON**: pydantic
- **설정**: pyyaml
- **로깅**: loguru

## 개발

### 가상환경 설정

```bash
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 테스트 실행

```bash
pytest tests/
```

## 라이선스

MIT License
