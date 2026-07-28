"""
Git Pull Request 자동화 지원 도구 (Windows Environment Support)
- Git User Config 검증 및 커밋 실패 시 자동 중단 안전장치 탑재
- Windows 파일 경로(Pathlib) 및 실행 후 창 닫힘 방지(Anti-Exit) 적용 완료
"""

import os
import sys
import subprocess
from pathlib import Path

# ==============================================================================
# ### [설정값 입력] ###
# ==============================================================================
# 1. GitHub 커밋 메시지
COMMIT_MESSAGE = "feat: EBSi GUI 지원, 가로 그리드 레이아웃 확장 및 자동 분류 기능 추가"

# 2. 푸시할 작업 브랜치 명칭
BRANCH_NAME = "feature/ebsi-crawler_gui"
# ==============================================================================


def run_git_command(command_list: list, ignore_error: bool = False) -> bool:
    """Subprocess를 통해 Git 명령어를 실행하고, 성공 여부를 반환합니다."""
    try:
        cmd_str = " ".join(command_list)
        print(f"[*] 실행 중: {cmd_str}")
        result = subprocess.run(
            command_list,
            check=True,
            text=True,
            capture_output=True
        )
        if result.stdout.strip():
            print(f"    └─ [Output]: {result.stdout.strip()}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"    └─ [Error]: {e.stderr.strip()}")
        if not ignore_error:
            return False
        return False


def check_git_config() -> bool:
    """Git 사용자 이름 및 이메일 설정 여부를 사전에 검사합니다."""
    try:
        user = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
        email = subprocess.run(["git", "config", "user.email"], capture_output=True, text=True).stdout.strip()
        if not user or not email:
            print("\n[경고] Git 사용자 정보(Name/Email)가 설정되어 있지 않습니다.")
            print("       커맨드 창(CMD)에서 아래 두 명령어를 먼저 실행해 주세요:")
            print('       1) git config --global user.name "본인_아이디"')
            print('       2) git config --global user.email "본인_이메일@example.com"\n')
            return False
        print(f"[*] Git 사용자 식별 완료: {user} <{email}>")
        return True
    except Exception:
        return False


def main():
    print("=" * 60)
    print(" Git PR Preparation & Push Helper Engine (Robust Ver.)")
    print("=" * 60)

    current_dir = Path(__file__).resolve().parent
    os.chdir(current_dir)
    print(f"[*] 현재 프로젝트 작업 디렉터리: {current_dir}\n")

    # 0. .git 폴더 및 사용자 설정 검증
    if not (current_dir / ".git").exists() and not (current_dir.parent / ".git").exists():
        print("[오류] Git 저장소가 아닙니다. 'git clone'을 수행한 디렉터리 내에서 실행해 주세요.")
        return

    if not check_git_config():
        return

    # 1. 브랜치 세팅
    print("\n[1/4] 작업 브랜치 세팅 중...")
    run_git_command(["git", "checkout", "-b", BRANCH_NAME], ignore_error=True)
    if not run_git_command(["git", "checkout", BRANCH_NAME]):
        print("[오류] 브랜치 전환에 실패했습니다.")
        return

    # 2. 파일 스테이징
    print("\n[2/4] 변경된 파일 스테이징 중 (git add .)...")
    if not run_git_command(["git", "add", "."]):
        print("[오류] 파일 스테이징(git add)에 실패했습니다.")
        return

    # 3. 원자적 커밋 생성 (실패 시 즉시 중단)
    print("\n[3/4] 로컬 커밋 작성 중 (git commit)...")
    commit_success = run_git_command(["git", "commit", "-m", COMMIT_MESSAGE])
    
    if not commit_success:
        # 이미 커밋되었는지 확인
        status_out = subprocess.run(["git", "status"], capture_output=True, text=True).stdout
        if "nothing to commit" in status_out or "working tree clean" in status_out:
            print("    └─ [알림] 추가로 커밋할 변경사항이 없거나 이미 커밋되었습니다. 다음 단계로 진행합니다.")
        else:
            print("\n[오류] 커밋 생성에 실패하여 진행을 중단합니다. 위 에러 메시지를 확인해 주세요.")
            return

    # 4. 원격 저장소 푸시
    print("\n[4/4] 원격 저장소(origin)로 푸시 중 (git push)...")
    push_success = run_git_command(["git", "push", "-u", "origin", BRANCH_NAME])

    print("\n" + "=" * 60)
    if push_success:
        print("🎉 Git Push 성공! 이제 깃허브 웹사이트로 이동해 주세요.")
        print("   1. 브라우저에서 포크한 내 레포지토리 주소로 이동합니다.")
        print("      (https://github.com/본인_아이디/ebsi-crawler)")
        print("   2. 상단에 새롭게 나타난 [Compare & pull request] 노란색 버튼을 클릭합니다.")
        print("   3. 변경 내용 요약을 작성한 후 [Create pull request]를 누르면 완료됩니다!")
    else:
        print("⚠️ Push 실패: Git 인증 설정이나 권한(PAT/SSH Key)을 확인해 주세요.")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"\n[Fatal Error]: {err}")
    finally:
        # Anti-Exit safety guard
        input("\n[실행 완료] 엔터(Enter) 키를 누르면 창이 닫힙니다...")
