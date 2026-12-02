#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-10-21 - 클로드 스마트 보카 - 경로와 고정 설정값 (exe 실행 시 exe 옆 폴더 기준)
# 파일 위치: src/config.py

import os
import sys
from pathlib import Path

APP_TITLE = "스마트 보카"

# 날짜 기준: 한국 표준시 (UTC+9)
KST_OFFSET_HOURS = 9

# 일일 과제
DAILY_ASSIGNMENT_SIZE = 20
REVIEW_RATIO_MIN = 0.10
REVIEW_RATIO_MAX = 0.50
PASS_RATE = 0.80

# 시험
EXAM_QUESTION_DEFAULT = 20
EXAM_QUESTION_MIN = 5
EXAM_QUESTION_MAX = 50
EXAM_QUESTION_STEP = 5
# 낱말 퍼즐: 단어 개수 (1개 단위)
CROSSWORD_MIN = 5
CROSSWORD_MAX = 12
CROSSWORD_DEFAULT = 5
DISTRACTOR_COUNT = 3
DISTRACTOR_CANDIDATE_LIMIT = 10

# 보고서
TOP_WRONG_WORDS = 10

# 복습 단어 중 자주 틀린 단어가 차지하는 비율 (VOCA-FR-013: 전날 단어와 섞는다)
REVIEW_ERROR_SHARE = 0.5

# 시험 가중 출제 (VOCA-FR-022): 안 본 단어, 오답률이 높은 단어, 오래 안 본 단어를 더 자주 고른다
TEST_WEIGHT_BASE = 1.0
TEST_WEIGHT_NEVER_ASKED = 2.0
TEST_WEIGHT_ERROR_RATE = 2.0
TEST_WEIGHT_STALE = 1.0
TEST_STALE_DAYS = 7

# 단어 CSV 가져오기 (VOCA-FR-003)
IMPORT_MAX_LINES = 5000
IMPORT_MAX_CHARS = 2_000_000
IMPORT_ERROR_SHOW = 20

# 계정별 학습 설정 (VOCA-FR-061): 하루 학습량과 복습 비율 상한 (퍼센트)
PREF_DAILY_SIZE_CHOICES = [5, 10, 15, 20, 25, 30]
PREF_REVIEW_MAX_CHOICES = [10, 20, 30, 40, 50]
RUN_REPORT_LIMIT = 20   # 보고서에 보여 줄 최근 회차 수 (VOCA-FR-032)
RUN_KEEP_LIMIT = 500    # 계정 상태에 보관하는 회차 수

# 품사 표시 순서 (키: noun, verb, adj, adv, other)
POS_DEFAULT_ORDER = ["noun", "verb", "adj", "adv", "other"]

# 계정
USERNAME_PATTERN = r"^[0-9A-Za-z가-힣]{1,20}$"

# 과제 상태
STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"
STATUS_MISSED = "missed"

# 기록 구분
RECORD_MEMORIZE = "암기"
RECORD_TEST = "시험"
RECORD_ASSIGNMENT_TEST = "과제시험"

# 기록 결과
RESULT_OPENED = "열람"
RESULT_CORRECT = "정답"
RESULT_WRONG = "오답"

# 시험으로 치는 기록 구분 (보고서·정답률 집계에 쓴다)
TEST_RECORD_KINDS = frozenset({RECORD_TEST, RECORD_ASSIGNMENT_TEST})


DATA_DIR_ENV = "SMARTVOCA_DATA_DIR"


def resolve_base_dir():
    """데이터 폴더를 정한다.

    환경 변수 SMARTVOCA_DATA_DIR이 있으면 그 폴더를 쓴다 (웹 서버 등에서 지정).
    없으면 exe 실행이면 exe 옆 폴더, 개발 실행이면 프로젝트의 data 폴더를 쓴다.
    """
    custom_dir = os.environ.get(DATA_DIR_ENV, "").strip()
    if custom_dir:
        return Path(custom_dir).resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1] / "data"


BASE_DIR = resolve_base_dir()
# 단어 파일 경로. 환경 변수 VOCA_PATH가 있으면 그 파일을 쓴다 (컨테이너에서 읽기 전용 이미지 안의 파일을 가리킬 때 쓴다).
VOCA_PATH = Path(os.environ.get("VOCA_PATH", "").strip() or BASE_DIR / "voca.csv")

def resource_path(relative_path):
    """코드와 함께 들어가는 읽기 전용 자원(아이콘 등)의 경로.

    exe로 빌드하면 PyInstaller가 푼 임시 폴더(_MEIPASS)에 들어 있다.
    사용자 데이터(voca.csv, 이력 등)는 이 함수를 쓰지 않고 BASE_DIR을 쓴다.
    """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path


# 앱 아이콘: 제목 표시줄·작업표시줄 아이콘으로 쓴다. exe 파일 아이콘은 빌드 시 --icon으로 넣는다.
APP_ICON_PATH = resource_path("assets/SmartVoca.ico")
# 작업표시줄에서 이 앱을 파이썬과 별개의 앱으로 묶는 식별자 (Windows 전용)
APP_USER_MODEL_ID = "SmartVoca.Desktop"
REPORTS_DIR = BASE_DIR / "reports"
# 사용자 데이터(계정, 단어, 이력, 상태, 옵션)를 담는 SQLite 파일. 환경 변수 DB_PATH가 있으면 그 경로를 쓴다.
DB_PATH = Path(os.environ.get("DB_PATH", "").strip() or BASE_DIR / "voca.db")

# 처리되지 않은 오류 기록. exe 옆에 파일을 늘리지 않으려고 사용자 로컬 앱 데이터 폴더에 둔다.
ERROR_LOG_PATH = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SmartVoca" / "error.log"
