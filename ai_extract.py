# ai_extract.py  (Gemini 버전)
# 생성형 AI로 관세 공지 원문에서 적용조건을 추출한다.
# 각 항목마다 근거 원문을 함께 반환하도록 강제해, 근거 없는 값 생성을 막는다.
# GEMINI_API_KEY 가 없으면 예시 결과를 반환하므로 앱은 키 없이도 돈다.

import os
import json

MODEL = "gemini-3.5-flash-lite"   # 추출 작업에 충분하고 가장 저렴한 GA 모델

# 키가 없을 때 보여줄 예시 결과 (2025-12-04 공지 기준으로 미리 만든 값)
FALLBACK = {
    "적용국가": {"값": "대한민국(South Korea)", "근거": "공지 원문의 국가 조건 절"},
    "대상품목": {"값": "승용차·경트럭용 자동차부품 (Passenger/Light Truck Parts)", "근거": "U.S. note 33 대상품목 정의"},
    "시행일": {"값": "2025-11-01", "근거": "Effective for entries on or after November 1, 2025"},
    "세율조건": {"값": "column 1 rate 기준 15% treatment", "근거": "9903.94.62~65 subdivision 조건"},
    "예외": {"값": "중복관세(stacking) 예외 조항 존재", "근거": "공지의 duty stacking 예외 절"},
    "_source": "예시 결과 (API 키 없음)",
}

PROMPT = """다음은 미국 자동차부품 관세 공지 원문이다.
아래 항목을 추출하고, 각 항목마다 그 값을 뒷받침하는 원문 문장을 '근거'로 함께 제시하라.
원문에서 찾을 수 없는 항목은 값을 "확인 필요"로 두고 근거를 비워라.
추측하거나 새로운 품목번호를 만들지 마라.

추출할 항목: 적용국가, 대상품목, 시행일, 세율조건, 예외

반드시 아래 JSON 형식으로만 답하라. 다른 설명은 절대 붙이지 마라.
{
  "적용국가": {"값": "...", "근거": "..."},
  "대상품목": {"값": "...", "근거": "..."},
  "시행일": {"값": "...", "근거": "..."},
  "세율조건": {"값": "...", "근거": "..."},
  "예외": {"값": "...", "근거": "..."}
}

공지 원문:
---
%s
---"""


def extract_notice(notice_text: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return FALLBACK

    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=MODEL,
            contents=PROMPT % notice_text,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",  # JSON만 뱉게 강제
            ),
        )
        raw = resp.text.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
        result["_source"] = "실제 AI 추출 (%s)" % MODEL
        return result
    except Exception as e:
        fb = dict(FALLBACK)
        fb["_source"] = "AI 호출 실패, 예시 결과 사용: %s" % e
        return fb


# ── 대응 브리핑 생성 (자유서술, JSON 아님) ──────────────────────
BRIEF_FALLBACK = """[예시 브리핑 - API 키 없음]

1. 무엇이 바뀌었나
2025년 12월 4일 미국은 한국산 자동차부품 관세를 25%에서 15%로 인하했고, 시행일을 11월 1일로 소급 적용했다. Column 1 세율이 15% 이상이면 추가 관세는 0(9903.94.62), 미만이면 합산 15%(9903.94.63)로 처리한다.

2. 글로비스 KD 업무 영향
시행일과 공지일 사이 25%로 신고된 화물은 15%로 정정하면 차액을 환급받을 수 있다(가정값 기준 추정). 반대로 62/63 분류를 틀리거나 원산지 자료가 없으면 인하 혜택을 못 받고 추징·지연 위험이 있다.

3. 대응 우선순위
첫째, 이미 신고된 환급 대상 건을 관세사에게 우선 전달해 정정 기한을 놓치지 않는다. 둘째, 원산지 자료가 누락된 건은 자료부터 보완해 혜택 요건을 충족시킨다. 셋째, 신고 예정 건은 처음부터 15% 구조로 분류해 과납을 예방한다.

(모든 금액은 가정값 기반 추정이며 법적·재무 확정이 아니다.)"""


def generate_brief(prompt: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {"text": BRIEF_FALLBACK, "_source": "예시 브리핑 (API 키 없음)"}
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(model=MODEL, contents=prompt)
        return {"text": resp.text.strip(), "_source": "실제 AI 브리핑 (%s)" % MODEL}
    except Exception as e:
        return {"text": BRIEF_FALLBACK, "_source": "AI 호출 실패, 예시 사용: %s" % e}
