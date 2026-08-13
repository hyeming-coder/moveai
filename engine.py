# engine.py
# 미국향 KD 관세변경 사전확인 - 규칙 기반 엔진
# 규칙 계산만 담당한다. 같은 입력에는 항상 같은 결과가 나와야 하므로 규칙으로 처리한다.

import re
import pandas as pd
from pathlib import Path

# ── 시연 파라미터 (엑셀 Parameters 시트 기준) ──────────────────────
EFFECTIVE_DATE = pd.Timestamp("2025-11-01")   # 한국산 자동차부품 관세 시행일
NOTICE_DATE    = pd.Timestamp("2025-12-04")   # Federal Register 공지일
LOOKAHEAD_END  = pd.Timestamp("2025-12-18")   # 공지 후 향후 14일

SHEET_SHIPMENTS = "Synthetic_Shipments"
SHEET_HTS       = "HTS_Revision_Change"
SHEET_GLIST     = "Affected_HTS_G"
SHEET_ERRORS    = "Error_Cases"


# ══════════════════════════════════════════════════════════════
#  데이터 로딩 (엑셀은 진짜 헤더가 3번째 행이라 header=2)
# ══════════════════════════════════════════════════════════════
def load_shipments(xlsx_path: str) -> pd.DataFrame:
    df = pd.read_excel(xlsx_path, sheet_name=SHEET_SHIPMENTS, header=2)
    df = df.dropna(how="all").reset_index(drop=True)
    df["entry_date"] = pd.to_datetime(df["entry_date"], errors="coerce")
    return df

def load_hts_changes(xlsx_path: str) -> pd.DataFrame:
    df = pd.read_excel(xlsx_path, sheet_name=SHEET_HTS, header=2)
    return df.dropna(how="all").reset_index(drop=True)

def load_glist(xlsx_path: str) -> pd.DataFrame:
    df = pd.read_excel(xlsx_path, sheet_name=SHEET_GLIST, header=2)
    return df.dropna(how="all").reset_index(drop=True)

def load_errors(xlsx_path: str) -> pd.DataFrame:
    df = pd.read_excel(xlsx_path, sheet_name=SHEET_ERRORS, header=2)
    return df.dropna(how="all").reset_index(drop=True)


# ══════════════════════════════════════════════════════════════
#  신고건 분류 규칙
# ══════════════════════════════════════════════════════════════
def classify_one(row) -> dict:
    if row["origin_country"] != "Korea":
        return {"category": "변경 없음", "timing": "-", "reason": "한국산 조건에 해당하지 않음"}
    if row["code_in_g_list"] != "Y":
        return {"category": "변경 없음", "timing": "-", "reason": "대상 품목번호 목록에 포함되지 않음"}
    if row["in_review_window"] != "Y":
        return {"category": "변경 없음", "timing": "-", "reason": "시행일 이전 신고 또는 검토 기간 밖"}

    timing = "사후 확인" if row["entry_status"] == "신고완료" else "신고 전 확인"

    if row["origin_document"] == "누락":
        return {"category": "원산지 자료 확인", "timing": timing,
                "reason": "대상코드·시행일 조건은 맞지만 원산지 자료가 누락됨"}
    return {"category": "관세사 확인", "timing": timing,
            "reason": "시행일 이후 대상 화물이며 변경 범위와 일치"}

def classify_all(df: pd.DataFrame) -> pd.DataFrame:
    res = df.apply(classify_one, axis=1)
    df = df.copy()
    df["pred_category"] = res.apply(lambda d: d["category"])
    df["pred_timing"]   = res.apply(lambda d: d["timing"])
    df["pred_reason"]   = res.apply(lambda d: d["reason"])
    return df

def score(df: pd.DataFrame) -> dict:
    cat_ok = int((df["pred_category"] == df["ground_truth"]).sum())
    tim_ok = int((df["pred_timing"]   == df["review_timing"]).sum())
    n = len(df)
    return {"total": n, "cat_ok": cat_ok, "tim_ok": tim_ok,
            "cat_acc": cat_ok / n, "tim_acc": tim_ok / n}


# ══════════════════════════════════════════════════════════════
#  오류·예외 처리 (빈 HTS, 잘못된 날짜, 형식오류, 원산지누락, 중복)
# ══════════════════════════════════════════════════════════════
HTS_PATTERN = re.compile(r"^\d{4}\.\d{2}(\.\d{2,4})?$")

def valid_hts(code) -> bool:
    if pd.isna(code):
        return False
    return bool(HTS_PATTERN.match(str(code).strip()))

def valid_date(raw) -> bool:
    if pd.isna(raw):
        return False
    try:
        pd.to_datetime(raw, errors="raise")
        return True
    except Exception:
        return False

def screen_errors(err_df: pd.DataFrame) -> pd.DataFrame:
    """오류 케이스를 검사해 '확인 필요' 사유를 붙이고, 중복 신고건번호를 표시한다."""
    df = err_df.copy()
    dup_ids = df["shipment_id"][df["shipment_id"].duplicated(keep=False)].unique().tolist()

    flags = []
    for _, r in df.iterrows():
        problems = []
        if not valid_hts(r["approved_hts"]):
            problems.append("HTS 누락/형식오류")
        if not valid_date(r["entry_date_raw"]):
            problems.append("신고일 형식오류")
        if pd.isna(r["origin_country"]):
            problems.append("원산지 누락")
        if r["shipment_id"] in dup_ids:
            problems.append("신고건번호 중복")
        flags.append("확인 필요: " + ", ".join(problems) if problems else "정상")
    df["screen_result"] = flags
    return df


# ══════════════════════════════════════════════════════════════
#  HTS 판본 diff (Rev30 → Rev32 변경 행 탐지)
# ══════════════════════════════════════════════════════════════
def hts_diff(hts_df: pd.DataFrame) -> pd.DataFrame:
    """엑셀에 정리된 Rev30->Rev32 변경 근거를 그대로 변경목록으로 반환한다.
    실서비스에서는 USITC 공식 CSV 두 판을 직접 비교하지만,
    데모에서는 검증된 변경행을 근거와 함께 보여준다."""
    df = hts_df.copy()
    df = df.rename(columns={
        "Revision": "판본", "Release date": "공개일", "Item changed": "변경항목",
        "Nature": "변경유형", "Effective date": "시행일",
        "프로젝트 해석": "해석", "Source URL": "출처",
    })
    return df


# ══════════════════════════════════════════════════════════════
#  신고 단계 판정 (명세서 2.5 신고단계별 조치)
# ══════════════════════════════════════════════════════════════
def declare_stage(row) -> dict:
    """신고일·상태로 미국 수입신고 단계를 파생하고 단계별 조치 후보를 만든다.
    실제로는 ACE Entry Summary 제출·liquidation 상태가 필요하지만,
    데모에서는 신고일과 시행일·공지일 관계로 근사한다."""
    status = row["entry_status"]
    edate = row["entry_date"]

    # 신고 예정 = 아직 신고 전
    if status == "신고예정":
        return {"stage": "신고 전", "action": "신고 전 관세사 사전 확인 · 15% 구조로 신고 준비",
                "impact": "견적·통관 준비"}

    # 신고 완료 = 이미 신고됨. 시행일 이후 신고분은 소급 정정 대상
    if pd.notna(edate) and edate >= EFFECTIVE_DATE:
        # 공지일 이후면 이미 알고 신고, 이전이면 소급 정정 필요
        if edate < NOTICE_DATE:
            return {"stage": "Entry Summary 제출 후", "action": "Post Summary Correction 검토 · 25%→15% 차액 환급 신청",
                    "impact": "관세 환급·감사이력"}
        return {"stage": "반출 후 Entry Summary 전", "action": "신규 세율·원산지 조건을 Entry Summary에 반영 확인",
                "impact": "신고라인·납부액"}

    # 시행일 이전 신고 = 이번 조치 대상 아님
    return {"stage": "해당 없음", "action": "조치 불필요", "impact": "-"}


def add_stages(df: pd.DataFrame) -> pd.DataFrame:
    res = df.apply(declare_stage, axis=1)
    df = df.copy()
    df["stage"]        = res.apply(lambda d: d["stage"])
    df["stage_action"] = res.apply(lambda d: d["action"])
    df["stage_impact"] = res.apply(lambda d: d["impact"])
    return df
