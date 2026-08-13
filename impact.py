# impact.py
# 관세 인하의 재무 영향 추정 (가정기반).
# 금액은 "가정 화물가액 × 공개 세율차"로만 계산한다. 세율차는 realdata의 실제 공개값.

import realdata

RATE_GAP = realdata.TARIFF["세율차"]   # 0.10 (25%->15%, 실제 공개 공지값)


def simulate(review_df, avg_value_per_shipment_krw: float) -> dict:
    df = review_df.copy()
    refund_cases  = df[df["pred_timing"] == "사후 확인"]       # 이미 25% 신고 -> 환급 대상
    prevent_cases = df[df["pred_timing"] == "신고 전 확인"]    # 앞으로 15% 신고 -> 과납 예방
    risk_cases    = df[df["pred_category"] == "원산지 자료 확인"]  # 자료 없으면 혜택 못 받음

    n_refund, n_prevent, n_risk = len(refund_cases), len(prevent_cases), len(risk_cases)
    V = avg_value_per_shipment_krw

    return {
        "n_refund": n_refund, "n_prevent": n_prevent, "n_risk": n_risk,
        "refund_est":  n_refund  * V * RATE_GAP,
        "prevent_est": n_prevent * V * RATE_GAP,
        "risk_est":    n_risk    * V * RATE_GAP,
        "avg_value": V, "rate_gap": RATE_GAP,
    }


def build_ai_brief_prompt(sim: dict) -> str:
    return f"""당신은 현대글로비스 KD 통상 담당자를 돕는 분석가다.
2025-12-04 미국 공지로 한국산 자동차부품 관세가 25%에서 15%로 인하됐고 시행일은 11월 1일로 소급됐다.

재검토 대상 선별 결과(가정 화물가액 기준 추정):
- 환급 가능(이미 25%로 신고 완료): {sim['n_refund']}건, 약 {sim['refund_est']:,.0f}원
- 과납 예방(앞으로 신고 예정): {sim['n_prevent']}건, 약 {sim['prevent_est']:,.0f}원
- 원산지 자료 누락 리스크: {sim['n_risk']}건, 약 {sim['risk_est']:,.0f}원
- 신고건당 가정 화물가액: {sim['avg_value']:,.0f}원, 세율차 {sim['rate_gap']*100:.0f}%p

아래 세 부분으로 짧고 명확한 한국어 브리핑을 써라. 금액은 반드시 "가정값 기준 추정"임을 밝히고 법적 확정으로 단정하지 마라.

담당자가 지금 해야 할 일 (우선순위 순서대로, 각 항목 한 줄 근거)
놓치면 안 되는 기한이나 리스크
한 문장 요약

표 없이 문장으로. 군더더기 없이."""
