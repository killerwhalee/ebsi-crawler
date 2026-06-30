"""EBSi 기출문제 검색·다운로드 로직 (네트워크 / HTML 파싱)."""

import os
import re

import requests
from bs4 import BeautifulSoup

MAIN_URL = "https://www.ebsi.co.kr/ebs/xip/xipc/previousPaperList.ebs"
API_URL = "https://www.ebsi.co.kr/ebs/xip/xipc/previousPaperListAjax.ajax"
BASE_DOWNLOAD_URL = "https://wdown.ebsi.co.kr/W61001/01exam"

# 카테고리 → API arOrd 값
CATEGORY_CONFIG = [
    ("국어", 1),
    ("수학", 2),
    ("영어", 3),
    ("한국사", 4),
    ("사회탐구", 5),
    ("과학탐구", 6),
    ("직업탐구", 7),
    ("제2외국어·한문", 8),
]


def fetch_years() -> list[int]:
    """EBSi 메인 페이지에서 선택 가능한 시행연도 목록을 가져온다."""
    response = requests.get(MAIN_URL, timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    return [
        int(inp["value"])
        for inp in soup.find_all("input", {"name": "year", "type": "checkbox"})
        if inp.get("value", "").isdigit()
    ]


def search_exam(
    years: list[int], grade: int, months: list[int], selected_entries: list
) -> list[tuple[str, str]]:
    """조건에 맞는 시험지를 검색해 ``(파일명, 다운로드 URL)`` 목록을 반환한다.

    네트워크 오류 시 ``requests.RequestException``을 그대로 전파한다.
    """
    by_category: dict[str, list[str]] = {}
    for _, code, _, category in selected_entries:
        by_category.setdefault(category, []).append(code)

    year_strs = [str(y) for y in sorted(years, reverse=True)]
    month_strs = [f"{month:02d}" for month in months]

    ar_ords = []
    for cat_name, ar_ord in CATEGORY_CONFIG:
        if cat_name in by_category:
            ar_ords.append(str(ar_ord))

    subj_ids = []
    for cat_name, *_ in CATEGORY_CONFIG:
        if cat_name in by_category:
            subj_ids.extend(by_category[cat_name])

    data = {
        "targetCd": f"D{grade}00",
        "yearList": ",".join(year_strs),
        "monthList": ",".join(month_strs),
        "arOrd": ",".join(ar_ords),
        "subjIdList": ",".join(subj_ids),
        "sort": "recent",
        "paperId": "",
        "paperNo": "",
        "lvl": "",
        "currentPage": "1",
        "pageSize": "10000",
    }

    response = requests.post(API_URL, data=data, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    questions = soup.find_all("div", class_="qus_box")
    if not questions:
        return []

    url_regex = re.compile(r"goDownLoad[PJH]\s*\(\s*(['])(.*?)\1")
    result = []

    for question in questions:
        flag = question.find("div", class_="qus_flag")
        year = (
            flag.find("span", class_="flag_subject_col_basic").text.strip()
            if flag
            else ""
        )
        title = question.find("div", class_="qus_tit").text.strip().replace("\xa0", " ")
        dl = question.find("dl", class_="btn_dwonload")

        if not dl:
            continue

        for button in dl.find_all("button"):
            ptype = button.span.text if button.span else "기타"
            onclick = button.get("onclick", "")

            if not (match := re.search(url_regex, onclick)):
                continue

            button_url = match.group(2)
            download_url = (
                BASE_DOWNLOAD_URL + button_url
                if button_url.startswith("/")
                else button_url
            )
            _, ext = os.path.splitext(download_url)
            safe_title = re.sub(r'[\\/*?:"<>|]', "", f"{year}년 시행 {title}".strip())
            result.append((f"{safe_title} {ptype}{ext}", download_url))

    return result


def download(filename, url, save_dir, progress, task_id):
    """파일을 스트리밍 다운로드하고 ``progress``로 진행 상황을 보고한다."""
    os.makedirs(save_dir, exist_ok=True)
    filepath = os.path.join(save_dir, filename)

    try:
        response = requests.get(url, stream=True, timeout=15)
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0)) or None
        progress.update(task_id, total=total)

        with open(filepath, "wb") as fp:
            for chunk in response.iter_content(chunk_size=8192):
                fp.write(chunk)
                progress.update(task_id, advance=len(chunk))

        progress.console.print(f"[green]✓[/green] {filename}")

    except Exception as e:
        progress.console.print(f"[red]✗ 다운로드 실패 ({filename}): {e}[/red]")

    finally:
        progress.remove_task(task_id)
