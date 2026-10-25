"""EBSi 기출문제 다운로더 — 터미널 UI / 진입점."""

import os

import requests
from InquirerPy import inquirer
from InquirerPy.base.control import Choice
from InquirerPy.separator import Separator
from rich.console import Console
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TransferSpeedColumn,
)

from crawler import PAPER_TYPES, download, fetch_years, search_exam
from subjects import SUBJECTS

GRADE_MAP = {1: "고1", 2: "고2", 3: "고3"}
VALID_MONTHS = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]

console = Console()


def load_subjects(grade: str):
    """해당 학년의 과목 목록을 메뉴용 ``(idx, code, name, category)``로 변환한다."""
    entries = []
    for i, (category, _, code, name) in enumerate(
        (r for r in SUBJECTS if r[1] == grade), start=1
    ):
        entries.append((i, code, name, category))

    return entries


def main():
    console.rule("[bold]EBSi 기출문제 다운로더[/bold]")

    with console.status("연도 목록을 불러오는 중..."):
        valid_years = fetch_years()

    years = inquirer.checkbox(
        message="연도 선택 (시행연도 기준) (Space: 토글, Ctrl+A: 전체 선택/해제):",
        choices=[Choice(y, str(y)) for y in valid_years],
        validate=lambda x: len(x) > 0,
        invalid_message="최소 하나 이상 선택해 주세요.",
        transformer=lambda x: ", ".join(str(y) for y in sorted(x)),
    ).execute()

    grade_str = inquirer.select(
        message="학년 선택:",
        choices=list(GRADE_MAP.values()),
    ).execute()
    grade = {v: k for k, v in GRADE_MAP.items()}[grade_str]

    months = inquirer.checkbox(
        message="월 선택 (시행월 기준) (Space: 토글, Ctrl+A: 전체 선택/해제):",
        choices=[Choice(m, f"{m}월") for m in VALID_MONTHS],
        validate=lambda x: len(x) > 0,
        invalid_message="최소 하나 이상 선택해 주세요.",
        transformer=lambda x: ", ".join(m for m in sorted(x)),
    ).execute()

    subjects_entries = load_subjects(grade_str)
    subject_choices = []
    current_cat = None

    for idx, _code, name, category in subjects_entries:
        if category != current_cat:
            subject_choices.append(Separator(f"── {category} ──"))
            current_cat = category
        subject_choices.append(Choice(idx, name))

    selected_indices = inquirer.checkbox(
        message="과목 선택 (Space: 토글, Ctrl+A: 전체 선택/해제):",
        choices=subject_choices,
        validate=lambda x: len(x) > 0,
        invalid_message="최소 하나 이상 선택해 주세요.",
        transformer=lambda x: f"{len(x)}개 선택됨",
    ).execute()
    selected_entries = [e for e in subjects_entries if e[0] in set(selected_indices)]

    paper_types = inquirer.checkbox(
        message="자료 종류 선택 (Space: 토글, Ctrl+A: 전체 선택/해제):",
        choices=[Choice(k, v, enabled=True) for k, v in PAPER_TYPES.items()],
        validate=lambda x: len(x) > 0,
        invalid_message="최소 하나 이상 선택해 주세요.",
        transformer=lambda x: ", ".join(x),
    ).execute()

    console.print("\n[bold]데이터를 검색하는 중입니다...[/bold]")
    try:
        results = search_exam(
            years, grade, months, selected_entries, paper_types
        )
    except requests.RequestException as e:
        console.print(f"[red]네트워크 오류가 발생했습니다: {e}[/red]")
        return

    if not results:
        console.print(
            "[yellow]조건에 맞는 시험지가 없습니다. 검색 조건을 확인해 주세요.[/yellow]"
        )
        return

    console.rule(f"검색 결과 [bold]{len(results)}개[/bold]")
    for idx, (name, _) in enumerate(results, start=1):
        if idx > 10 and len(results) > 15:
            if idx == 11:
                console.print(f"  [dim]... 외 {len(results) - 10}개 파일[/dim]")

            continue

        console.print(f"  {idx:03d}. {name}")

    if not inquirer.confirm(
        message="다운로드를 진행하시겠습니까?", default=True
    ).execute():
        console.print("[yellow]다운로드를 취소했습니다.[/yellow]")
        return

    save_dir = inquirer.text(
        message="저장 위치:",
        default="downloads",
    ).execute()

    abs_save_dir = os.path.abspath(save_dir)
    console.print(f"\n저장 위치: [bold]{abs_save_dir}[/bold]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        console=console,
    ) as progress:
        total_count = len(results)
        for i, (name, url) in enumerate(results, start=1):
            task_id = progress.add_task(f"[{i}/{total_count}] {name}", total=None)
            download(name, url, save_dir, progress, task_id)

    console.print("\n[green bold]모든 파일 다운로드가 완료되었습니다![/green bold]")


if __name__ == "__main__":
    main()
