"""
EBSi 기출문제 다운로더 (Windows Mouse-Controlled Desktop GUI Version)
- 다운로드 시점에 "해설지", "정답지", "문제지" 하위 폴더로 다이렉트 분류 및 저장 로직 구현
- 교육과정별 연도 3단계 분할 배치 (22개정: 20~26년 / 15개정: 13~19년 / 이전: 06~12년)
- 시행월 10개(3월~12월) 한 가로줄 배치 완벽 구현
- 예시 이미지의 초기 체크 상태 (고3 / 2026년 / 3~12월 / 물리학 I) 유지
- IDLE / VS Code / PyCharm 등에서 F5 키로 즉시 실행 지원
- 스레딩(Threading) 기반 다운로드 처리로 '응답 없음' 백화 현상 방지
- Windows 경로(Pathlib) 및 Anti-Exit 안전장치 내장
"""

import os
import re
import sys
import shutil
import threading
from pathlib import Path
from typing import List, Tuple, Dict

import requests
from bs4 import BeautifulSoup

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ==============================================================================
# ### [설정값 입력 및 글로벌 상수 정의] ###
# ==============================================================================
# F5 키 실행 및 터미널 실행 시 현재 스크립트 위치를 기준으로 저장 경로 자동 설정
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_SAVE_DIR = SCRIPT_DIR / "downloads"

# EBSi 서버 엔드포인트 URLs
MAIN_URL = "https://www.ebsi.co.kr/ebs/xip/xipc/previousPaperList.ebs"
API_URL = "https://www.ebsi.co.kr/ebs/xip/xipc/previousPaperListAjax.ajax"
BASE_DOWNLOAD_URL = "https://wdown.ebsi.co.kr/W61001/01exam"

# 키워드 기반 하위 폴더 자동 분류 규칙 (우선순위 순서대로 검사)
CATEGORY_RULES = {
    "해설지": ["해설", "해설지"],
    "정답지": ["정답", "정답지", "정답표"],
    "문제지": ["문제", "문제지"]
}

# 창 기본 크기 설정 (한 화면에 넉넉하게 들어오도록 최적화)
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 880

# 교육과정별 연도 그룹 정의 [그룹명, 연도 리스트]
CURRICULUM_YEAR_GROUPS = [
    ("22개정 (20~26년)", [2026, 2025, 2024, 2023, 2022, 2021, 2020]),
    ("15개정 (13~19년)", [2019, 2018, 2017, 2016, 2015, 2014, 2013]),
    ("이전 (06~12년)",   [2012, 2011, 2010, 2009, 2008, 2007, 2006]),
]

# 과목 카테고리 -> API arOrd 매핑 테이블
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

GRADE_MAP = {1: "고1", 2: "고2", 3: "고3"}
VALID_MONTHS = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]

# 전체 과목 데이터 세트 (Category, Grade, Code, Name)
SUBJECTS: List[Tuple[str, str, str, str]] = [
    ('국어', '고3', '140117', '화법과 작문'),
    ('국어', '고3', '140118', '언어와 매체'),
    ('국어', '고3', 'korPast', '국어 이전과목'),
    ('수학', '고3', '140119', '확률과 통계'),
    ('수학', '고3', '140120', '미적분'),
    ('수학', '고3', '140121', '기하'),
    ('수학', '고3', 'mathPast', '수학 이전과목'),
    ('영어', '고3', '80003', '영어'),
    ('한국사', '고3', '63004', '한국사'),
    ('사회탐구', '고3', '63002', '생활과 윤리'),
    ('사회탐구', '고3', '63003', '윤리와 사상'),
    ('사회탐구', '고3', '141', '한국지리'),
    ('사회탐구', '고3', '142', '세계지리'),
    ('사회탐구', '고3', '63001', '동아시아사'),
    ('사회탐구', '고3', '146', '세계사'),
    ('사회탐구', '고3', '140112', '정치와 법'),
    ('사회탐구', '고3', '66002', '경제'),
    ('사회탐구', '고3', '66001', '사회·문화'),
    ('사회탐구', '고3', 'socPast', '사탐 이전과목'),
    ('과학탐구', '고3', '140115', '물리학 I'),
    ('과학탐구', '고3', '140116', '물리학 II'),
    ('과학탐구', '고3', '156', '화학 I'),
    ('과학탐구', '고3', '157', '화학 II'),
    ('과학탐구', '고3', '158', '생명과학 I'),
    ('과학탐구', '고3', '159', '생명과학 II'),
    ('과학탐구', '고3', '154', '지구과학 I'),
    ('과학탐구', '고3', '155', '지구과학 II'),
    ('과학탐구', '고3', 'sciPast', '과탐 이전과목'),
    ('직업탐구', '고3', '174', '농업 기초 기술'),
    ('직업탐구', '고3', '60005', '공업 일반'),
    ('직업탐구', '고3', '182', '상업 경제'),
    ('직업탐구', '고3', '60007', '수산·해운 산업 기초'),
    ('직업탐구', '고3', '187', '인간 발달'),
    ('직업탐구', '고3', '140122', '성공적인 직업 생활'),
    ('직업탐구', '고3', 'jobPast', '직탐 이전과목'),
    ('제2외국어·한문', '고3', '191', '독일어 I'),
    ('제2외국어·한문', '고3', '192', '프랑스어 I'),
    ('제2외국어·한문', '고3', '193', '스페인어 I'),
    ('제2외국어·한문', '고3', '194', '중국어 I'),
    ('제2외국어·한문', '고3', '195', '일본어 I'),
    ('제2외국어·한문', '고3', '196', '러시아어 I'),
    ('제2외국어·한문', '고3', '197', '아랍어 I'),
    ('제2외국어·한문', '고3', '60009', '베트남어 I'),
    ('제2외국어·한문', '고3', '198', '한문 I'),
    ('국어', '고2', '17022', '국어'),
    ('수학', '고2', '140111', '수학'),
    ('영어', '고2', '120013', '영어'),
    ('한국사', '고2', '50612', '한국사'),
    ('사회탐구', '고2', '140220', '통합사회'),
    ('사회탐구', '고2', '50615', '생활과 윤리'),
    ('사회탐구', '고2', '50616', '윤리와 사상'),
    ('사회탐구', '고2', '17029', '한국지리'),
    ('사회탐구', '고2', '50618', '세계지리'),
    ('사회탐구', '고2', '50613', '동아시아사'),
    ('사회탐구', '고2', '50617', '세계사'),
    ('사회탐구', '고2', '140109', '정치와 법'),
    ('사회탐구', '고2', '17037', '경제'),
    ('사회탐구', '고2', '17038', '사회·문화'),
    ('사회탐구', '고2', 'socPast', '사탐 이전과목'),
    ('과학탐구', '고2', '140221', '통합과학'),
    ('과학탐구', '고2', '140113', '물리학 I'),
    ('과학탐구', '고2', '17042', '화학 I'),
    ('과학탐구', '고2', '17043', '생명과학 I'),
    ('과학탐구', '고2', '17041', '지구과학 I'),
    ('과학탐구', '고2', 'sciPast', '과탐 이전과목'),
    ('직업탐구', '고2', '17078', '농업 기초 기술'),
    ('직업탐구', '고2', '50620', '공업 일반'),
    ('직업탐구', '고2', '17049', '상업 경제'),
    ('직업탐구', '고2', '50622', '수산·해운 산업 기초'),
    ('직업탐구', '고2', '17054', '인간 발달'),
    ('직업탐구', '고2', '140110', '성공적인 직업 생활'),
    ('직업탐구', '고2', 'jobPast', '직탐 이전과목'),
    ('제2외국어·한문', '고2', '17058', '독일어 I'),
    ('제2외국어·한문', '고2', '17059', '프랑스어 I'),
    ('제2외국어·한문', '고2', '17060', '스페인어 I'),
    ('제2외국어·한문', '고2', '17061', '중국어 I'),
    ('제2외국어·한문', '고2', '17062', '일본어 I'),
    ('제2외국어·한문', '고2', '17063', '러시아어 I'),
    ('제2외국어·한문', '고2', '17065', '한문 I'),
    ('국어', '고1', '17012', '국어'),
    ('수학', '고1', '110001', '수학'),
    ('영어', '고1', '17014', '영어'),
    ('한국사', '고1', '17020', '한국사'),
    ('사회탐구', '고1', '140072', '통합사회'),
    ('사회탐구', '고1', 'socPast', '사탐 이전과목'),
    ('과학탐구', '고1', '140073', '통합과학'),
    ('과학탐구', '고1', 'sciPast', '과탐 이전과목'),
]


# ==============================================================================
# ### [코어 비즈니스 로직] ###
# ==============================================================================
def fetch_years() -> List[int]:
    """EBSi 메인 페이지 DOM에서 조회 가능한 연도 목록을 수집합니다."""
    try:
        response = requests.get(MAIN_URL, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        years = [
            int(inp["value"])
            for inp in soup.find_all("input", {"name": "year", "type": "checkbox"})
            if inp.get("value", "").isdigit()
        ]
        return sorted(years, reverse=True)
    except Exception:
        # 네트워크 오류 시 기본 연도 스펙트럼 반환 (2026 ~ 2006)
        return list(range(2026, 2005, -1))


def search_exam(
    years: List[int], grade: int, months: List[int], selected_entries: List
) -> List[Tuple[str, str]]:
    """EBSi Search API로 Form Data를 전송하고 다운로드 대상 URL을 파싱합니다."""
    by_category: Dict[str, List[str]] = {}
    for _, code, _, category in selected_entries:
        by_category.setdefault(category, []).append(code)

    year_strs = [str(y) for y in sorted(years, reverse=True)]
    month_strs = [f"{month:02d}" for month in months]

    ar_ords = [
        str(ar_ord) for cat_name, ar_ord in CATEGORY_CONFIG if cat_name in by_category
    ]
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


def determine_subfolder(filename: str) -> str:
    """
    [핵심 추가 함수] 파일명 내 키워드를 검사하여 /해설지, /정답지, /문제지 중 저장할 하위 폴더명을 결정합니다.
    - 우선순위: 해설지 -> 정답지 -> 문제지
    - 매칭되는 키워드가 없는 경우 빈 문자열("") 반환 (기본 폴더에 저장)
    """
    for cat_name, keywords in CATEGORY_RULES.items():
        if any(kw in filename for kw in keywords):
            return cat_name
    return ""


# ==============================================================================
# ### [Windows GUI 애플리케이션 클래스] ###
# ==============================================================================
class EBSIApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EBSi 기출문제 다운로더 (Win GUI)")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.resizable(True, True)

        self.year_vars: Dict[int, tk.BooleanVar] = {}
        self.month_vars: Dict[int, tk.BooleanVar] = {}
        self.subject_vars: Dict[Tuple, tk.BooleanVar] = {}
        self.grade_var = tk.IntVar(value=3)  # 기본 고3

        self.search_results: List[Tuple[str, str]] = []
        self.save_dir_path = DEFAULT_SAVE_DIR

        self._build_ui()
        self._load_years_async()

    def _build_ui(self):
        """GUI 전체 레이아웃을 생성합니다."""
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 1. 학년 선택 (Radio Buttons)
        grade_frame = ttk.LabelFrame(main_frame, text=" 1. 학년 선택 ", padding=8)
        grade_frame.pack(fill=tk.X, pady=3)

        for g_num, g_name in GRADE_MAP.items():
            rb = ttk.Radiobutton(
                grade_frame,
                text=g_name,
                value=g_num,
                variable=self.grade_var,
                command=self._on_grade_changed,
            )
            rb.pack(side=tk.LEFT, padx=15)

        # 2. 연도 선택 (개정 교육과정별 3단계 분할 프레임)
        self.year_frame = ttk.LabelFrame(main_frame, text=" 2. 연도 선택 ", padding=8)
        self.year_frame.pack(fill=tk.X, pady=3)

        # 3. 월 선택 (Checkboxes Grid - 10개 한 가로줄 전면 배치)
        month_frame = ttk.LabelFrame(main_frame, text=" 3. 시행월 선택 ", padding=8)
        month_frame.pack(fill=tk.X, pady=3)

        m_btn_frame = ttk.Frame(month_frame)
        m_btn_frame.pack(anchor=tk.W, pady=2)
        ttk.Button(m_btn_frame, text="월 전체 선택", command=lambda: self._toggle_all(self.month_vars, True)).pack(side=tk.LEFT, padx=2)
        ttk.Button(m_btn_frame, text="월 전체 해제", command=lambda: self._toggle_all(self.month_vars, False)).pack(side=tk.LEFT, padx=2)

        m_grid_frame = ttk.Frame(month_frame)
        m_grid_frame.pack(fill=tk.X, pady=3)

        # 3월 ~ 12월 (10개) 항목을 1개의 가로줄에 배치
        for idx, m in enumerate(VALID_MONTHS):
            var = tk.BooleanVar(value=True)
            self.month_vars[m] = var
            cb = ttk.Checkbutton(m_grid_frame, text=f"{m}월", variable=var)
            cb.grid(row=0, column=idx, sticky=tk.W, padx=10, pady=2)

        # 4. 과목 선택 (EBSi 스타일 정렬 영역)
        self.subject_frame = ttk.LabelFrame(main_frame, text=" 4. 과목 선택 ", padding=8)
        self.subject_frame.pack(fill=tk.BOTH, expand=True, pady=3)

        s_btn_frame = ttk.Frame(self.subject_frame)
        s_btn_frame.pack(anchor=tk.W, pady=2)
        ttk.Button(s_btn_frame, text="과목 전체 선택", command=lambda: self._toggle_all(self.subject_vars, True)).pack(side=tk.LEFT, padx=2)
        ttk.Button(s_btn_frame, text="과목 전체 해제", command=lambda: self._toggle_all(self.subject_vars, False)).pack(side=tk.LEFT, padx=2)

        self.subject_container = ttk.Frame(self.subject_frame)
        self.subject_container.pack(fill=tk.BOTH, expand=True, pady=3)

        # 5. 저장 위치 및 실행 섹션
        bottom_frame = ttk.Frame(main_frame, padding=3)
        bottom_frame.pack(fill=tk.X, pady=3)

        ttk.Label(bottom_frame, text="저장 폴더:").pack(side=tk.LEFT, padx=5)
        self.dir_entry = ttk.Entry(bottom_frame)
        self.dir_entry.insert(0, str(self.save_dir_path))
        self.dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        ttk.Button(bottom_frame, text="폴더 변경...", command=self._select_folder).pack(side=tk.LEFT, padx=5)

        # Action Buttons
        btn_action_frame = ttk.Frame(main_frame)
        btn_action_frame.pack(fill=tk.X, pady=3)

        self.btn_search = ttk.Button(btn_action_frame, text="🔍  기출문제 검색", command=self._start_search_thread)
        self.btn_search.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        self.btn_download = ttk.Button(btn_action_frame, text="⬇  다운로드 시작", command=self._start_download_thread, state=tk.DISABLED)
        self.btn_download.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        # Progress Bar & Status
        self.status_var = tk.StringVar(value="준비됨")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, anchor=tk.W, font=("Malgun Gothic", 9, "bold"))
        self.status_label.pack(fill=tk.X, pady=2)

        self.progress = ttk.Progressbar(main_frame, orient=tk.HORIZONTAL, mode='determinate')
        self.progress.pack(fill=tk.X, pady=2)

        # 초기 과목 목록 로딩
        self._update_subject_list()

    def _toggle_all(self, target_dict: dict, state: bool):
        for var in target_dict.values():
            var.set(state)

    def _select_folder(self):
        folder = filedialog.askdirectory(initialdir=str(self.save_dir_path))
        if folder:
            self.save_dir_path = Path(folder)
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, str(self.save_dir_path))

    def _load_years_async(self):
        def task():
            years = fetch_years()
            self.after(0, lambda: self._render_years(years))
        threading.Thread(target=task, daemon=True).start()

    def _render_years(self, years: List[int]):
        """교육과정 3단계 분할 및 가로 배치"""
        for widget in self.year_frame.winfo_children():
            widget.destroy()

        y_btn_frame = ttk.Frame(self.year_frame)
        y_btn_frame.pack(anchor=tk.W, pady=2)
        ttk.Button(y_btn_frame, text="연도 전체 선택", command=lambda: self._toggle_all(self.year_vars, True)).pack(side=tk.LEFT, padx=2)
        ttk.Button(y_btn_frame, text="연도 전체 해제", command=lambda: self._toggle_all(self.year_vars, False)).pack(side=tk.LEFT, padx=2)

        y_main_container = ttk.Frame(self.year_frame)
        y_main_container.pack(fill=tk.X, pady=3)

        self.year_vars.clear()
        available_years_set = set(years)

        for row_idx, (group_label, group_years) in enumerate(CURRICULUM_YEAR_GROUPS):
            row_frame = ttk.Frame(y_main_container)
            row_frame.pack(fill=tk.X, expand=True, pady=2, anchor=tk.W)

            # 1. 좌측 교육과정 라벨
            lbl = ttk.Label(
                row_frame, 
                text=group_label, 
                font=("Malgun Gothic", 9, "bold"), 
                width=16, 
                anchor=tk.W
            )
            lbl.pack(side=tk.LEFT, padx=(5, 5))

            ttk.Separator(row_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

            # 2. 우측 연도 체크박스 가로 정렬
            cb_container = ttk.Frame(row_frame)
            cb_container.pack(side=tk.LEFT, fill=tk.X, expand=True)

            for col_idx, y in enumerate(group_years):
                is_latest_year = (y == 2026)
                var = tk.BooleanVar(value=is_latest_year)
                self.year_vars[y] = var

                cb = ttk.Checkbutton(cb_container, text=f"{y}년", variable=var)
                cb.grid(row=0, column=col_idx, sticky=tk.W, padx=8, pady=2)

            if row_idx < len(CURRICULUM_YEAR_GROUPS) - 1:
                ttk.Separator(y_main_container, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=2)

    def _on_grade_changed(self):
        self._update_subject_list()

    def _update_subject_list(self):
        """EBSi 웹사이트 스타일 정렬 레이아웃 및 가로 확장 그리드 로직"""
        for widget in self.subject_container.winfo_children():
            widget.destroy()

        grade_str = GRADE_MAP[self.grade_var.get()]
        filtered = [r for r in SUBJECTS if r[1] == grade_str]

        # 스크롤 가능한 캔버스 영역 구축
        canvas = tk.Canvas(self.subject_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.subject_container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.subject_vars.clear()

        # 과목 데이터를 카테고리별로 그룹화
        grouped_subjects: Dict[str, List[Tuple]] = {}
        for item in filtered:
            category = item[0]
            grouped_subjects.setdefault(category, []).append(item)

        for row_idx, (cat_name, items) in enumerate(grouped_subjects.items()):
            row_frame = ttk.Frame(scrollable_frame)
            row_frame.pack(fill=tk.X, expand=True, pady=3, anchor=tk.W)

            cat_label = ttk.Label(
                row_frame, 
                text=cat_name, 
                font=("Malgun Gothic", 9, "bold"), 
                width=14, 
                anchor=tk.W
            )
            cat_label.pack(side=tk.LEFT, padx=(5, 8))

            ttk.Separator(row_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))

            items_frame = ttk.Frame(row_frame)
            items_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            MAX_SUBJ_COLS = 5
            for i, item in enumerate(items):
                _, _, code, name = item
                
                is_default_checked = (name == '물리학 I')
                var = tk.BooleanVar(value=is_default_checked)
                self.subject_vars[item] = var

                cb = ttk.Checkbutton(items_frame, text=name, variable=var)
                cb.grid(row=i // MAX_SUBJ_COLS, column=i % MAX_SUBJ_COLS, sticky=tk.W, padx=8, pady=2)

            if row_idx < len(grouped_subjects) - 1:
                ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=2)

    def _start_search_thread(self):
        selected_years = [y for y, var in self.year_vars.items() if var.get()]
        selected_months = [m for m, var in self.month_vars.items() if var.get()]
        
        raw_selected_items = [entry for entry, var in self.subject_vars.items() if var.get()]
        selected_entries = [
            (idx, item[2], item[3], item[0])  # (index, code, name, category)
            for idx, item in enumerate(raw_selected_items, start=1)
        ]

        if not selected_years:
            messagebox.showwarning("선택 오류", "최소 하나 이상의 연도를 선택해 주세요.")
            return
        if not selected_months:
            messagebox.showwarning("선택 오류", "최소 하나 이상의 월을 선택해 주세요.")
            return
        if not selected_entries:
            messagebox.showwarning("선택 오류", "최소 하나 이상의 과목을 선택해 주세요.")
            return

        self.btn_search.config(state=tk.DISABLED)
        self.btn_download.config(state=tk.DISABLED)
        self.status_var.set("EBSi 서버에서 데이터를 검색하고 있습니다...")
        self.progress.config(mode='indeterminate')
        self.progress.start(10)

        def task():
            try:
                results = search_exam(
                    selected_years,
                    self.grade_var.get(),
                    selected_months,
                    selected_entries
                )
                self.after(0, lambda: self._on_search_completed(results))
            except Exception as e:
                self.after(0, lambda: self._on_search_failed(str(e)))

        threading.Thread(target=task, daemon=True).start()

    def _on_search_completed(self, results: List[Tuple[str, str]]):
        self.progress.stop()
        self.progress.config(mode='determinate', value=0)
        self.btn_search.config(state=tk.NORMAL)

        self.search_results = results
        count = len(results)

        if count == 0:
            self.status_var.set("검색 결과가 없습니다. 조건을 다르게 변경해 보세요.")
            messagebox.showinfo("검색 결과", "조건에 맞는 시험지가 존재하지 않습니다.")
        else:
            self.status_var.set(f"검색 완료! 총 {count}개의 기출문제를 발견했습니다.")
            self.btn_download.config(state=tk.NORMAL)
            messagebox.showinfo("검색 성공", f"총 {count}개의 시험지 및 해설지를 찾았습니다.\n'다운로드 시작' 버튼을 눌러주세요.")

    def _on_search_failed(self, error_msg: str):
        self.progress.stop()
        self.progress.config(mode='determinate', value=0)
        self.btn_search.config(state=tk.NORMAL)
        self.status_var.set("검색 중 오류가 발생했습니다.")
        messagebox.showerror("네트워크 오류", f"EBSi 서버 통신 실패:\n{error_msg}")

    def _start_download_thread(self):
        save_dir = Path(self.dir_entry.get().strip()).resolve()
        save_dir.mkdir(parents=True, exist_ok=True)

        self.btn_search.config(state=tk.DISABLED)
        self.btn_download.config(state=tk.DISABLED)

        def task():
            total = len(self.search_results)
            success_count = 0

            # [핵심 개선 구역] 각 파일별로 하위 폴더(/해설지, /정답지, /문제지)를 즉시 결정하여 다이렉트 저장
            for idx, (filename, url) in enumerate(self.search_results, start=1):
                # 1. 파일명 기반 목적지 하위 폴더 결정
                subfolder_name = determine_subfolder(filename)
                
                if subfolder_name:
                    target_dir = save_dir / subfolder_name
                    status_text = f"[{idx}/{total}] [{subfolder_name}] 다운로드 중: {filename}"
                else:
                    target_dir = save_dir
                    status_text = f"[{idx}/{total}] 다운로드 중: {filename}"

                # 2. 하위 폴더 생성 보장
                target_dir.mkdir(parents=True, exist_ok=True)

                self.after(0, lambda st=status_text: self.status_var.set(st))
                self.after(0, lambda i=idx: self.progress.config(value=(i / total) * 100))

                filepath = target_dir / filename

                # 3. 파일 중복 시 이름 보정 (덮어쓰기 방지)
                if filepath.exists():
                    stem = filepath.stem
                    suffix = filepath.suffix
                    counter = 1
                    while filepath.exists():
                        filepath = target_dir / f"{stem}_{counter}{suffix}"
                        counter += 1

                # 4. 다이렉트 스트리밍 저장
                try:
                    res = requests.get(url, stream=True, timeout=15)
                    res.raise_for_status()
                    with open(filepath, "wb") as fp:
                        for chunk in res.iter_content(chunk_size=8192):
                            fp.write(chunk)
                    success_count += 1
                except Exception as e:
                    print(f"Failed to download {filename}: {e}")

            self.after(0, lambda: self._on_download_completed(success_count, total, save_dir))

        threading.Thread(target=task, daemon=True).start()

    def _on_download_completed(self, success: int, total: int, save_dir: Path):
        self.btn_search.config(state=tk.NORMAL)
        self.btn_download.config(state=tk.NORMAL)
        self.status_var.set(f"다운로드 완료! (성공: {success}/{total})")
        messagebox.showinfo(
            "완료", 
            f"모든 다운로드 및 하위 폴더 분류 저장이 완료되었습니다!\n\n"
            f"- 성공: {success}개 / 전체: {total}개\n"
            f"- 저장 기본 폴더: {save_dir}\n"
            f"- 생성된 하위 폴더: /해설지, /정답지, /문제지"
        )


# ==============================================================================
# ### [메인 엔트리포인트] ###
# ==============================================================================
if __name__ == "__main__":
    try:
        app = EBSIApp()
        app.mainloop()
    except Exception as err:
        print(f"GUI 실행 오류: {err}")
    finally:
        # Anti-Exit safety guard
        print("\n[프로그램 종료] 작업이 완료되었습니다.")
        input("\n[실행 완료] 엔터(Enter) 키를 누르면 창이 닫힙니다...")
