@echo off
REM EBSi 기출문제 다운로더 실행 스크립트 (Windows)
setlocal
cd /d "%~dp0"

REM uv 설치 확인 (없으면 안내 후 종료)
where uv >nul 2>nul
if errorlevel 1 (
  echo 오류: uv가 설치되어 있지 않습니다.
  echo 아래 명령으로 설치한 뒤 다시 실행해 주세요:
  echo   irm https://astral.sh/uv/install.ps1 ^| iex
  echo 자세한 내용: https://docs.astral.sh/uv/
  pause
  exit /b 1
)

REM 의존성 동기화 후 실행 (필요한 Python 버전은 uv가 자동으로 준비)
uv run main.py

pause
