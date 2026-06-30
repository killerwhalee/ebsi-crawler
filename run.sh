#!/usr/bin/env sh
# EBSi 기출문제 다운로더 실행 스크립트 (macOS / Linux)
set -e

# 스크립트가 위치한 디렉터리로 이동
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# uv 설치 확인 (없으면 안내 후 종료)
if ! command -v uv >/dev/null 2>&1; then
  echo "오류: uv가 설치되어 있지 않습니다." >&2
  echo "아래 명령으로 설치한 뒤 다시 실행해 주세요:" >&2
  echo "  curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
  echo "자세한 내용: https://docs.astral.sh/uv/" >&2
  exit 1
fi

# 의존성 동기화 후 실행 (필요한 Python 버전은 uv가 자동으로 준비)
uv run main.py
