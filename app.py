# app.py
# 미국향 KD 관세변경 사전확인 - 의사결정 지원 서비스
# 공식 관세 문서를 읽고, 재검토가 필요한 미국향 KD 신고건을 근거와 함께 선별한다.
# 실행:  streamlit run app.py

from pathlib import Path
import pandas as pd
import streamlit as st

import engine, impact, realdata, fedreg
from ai_extract import extract_notice, generate_brief

st.set_page_config(page_title="미국향 KD 관세변경 사전확인", layout="wide",
                   initial_sidebar_state="expanded")

XLSX = Path(__file__).parent / "data" / "MOVE_AI_KD_관세변경_합성데이터_300건.xlsx"

# ── 스타일 ────────────────────────────────────────────────────
st.markdown("""
<style>
  .block-container { max-width: 940px; padding-top: 2rem; }
  h1 { font-weight: 800; letter-spacing: -0.02em; }
  .lead { color:#5b6472; font-size:0.96rem; line-height:1.6; margin:-6px 0 22px; }
  .step-eyebrow { font-size:0.72rem; font-weight:700; letter-spacing:0.14em;
    color:#c0392b; text-transform:uppercase; margin-bottom:2px; }
  .concl { background:#fbfcfd; border:1px solid #e6e9ee; border-left:4px solid #c0392b;
    border-radius:10px; padding:16px 20px; margin:10px 0 6px; line-height:1.6; }
  .concl b { color:#1a1f28; }
  .kpi { display:flex; gap:12px; margin:10px 0 2px; }
  .kpi .box { flex:1; background:#fff; border:1px solid #e6e9ee; border-radius:10px;
    padding:14px 12px; text-align:center; }
  .kpi .num { font-size:1.5rem; font-weight:800; color:#1a1f28; line-height:1.1; }
  .kpi .lab { font-size:0.72rem; color:#6b7280; margin-top:4px; }
  .kpi .sub { font-size:0.8rem; color:#c0392b; font-weight:700; margin-top:3px; }
  .srclink a { font-size:0.8rem; color:#4a6fa5; text-decoration:none; margin-right:14px; }
  .divider { height:1px; background:#eceff3; margin:30px 0 22px; }
  .muted { color:#8a929e; font-size:0.8rem; }
  .flow { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin:12px 0; }
  .node { background:#fff; border:1px solid #d9dee6; border-radius:8px; padding:8px 12px;
    font-size:0.82rem; text-align:center; }
  .node b { display:block; font-size:1.15rem; color:#c0392b; }
  .arrow { color:#b6bcc6; font-size:1.1rem; }
  .stagecard { background:#fff; border:1px solid #e6e9ee; border-radius:10px;
    padding:14px 16px; margin-bottom:10px; }
  .stagecard .st-title { font-weight:700; color:#1a1f28; font-size:0.92rem; }
  .stagecard .st-cnt { float:right; color:#c0392b; font-weight:800; }
  .stagecard .st-act { color:#5b6472; font-size:0.85rem; margin-top:5px; }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load():
    ship = engine.classify_all(engine.load_shipments(str(XLSX)))
    ship = engine.add_stages(ship)
    errs = engine.screen_errors(engine.load_errors(str(XLSX)))
    return ship, errs

ship, errs = load()
sc = engine.score(ship)
review = ship[ship["pred_category"] != "변경 없음"].copy()
n_err = int((errs["screen_result"] != "정상").sum())

# ── 사이드바: 역할 로그인 (명세서 DEMO-AUTH-01) ─────────────────
with st.sidebar:
    st.markdown("### 역할 선택")
    st.caption("비밀번호 없이 역할만 선택한다. 역할에 따라 보이는 검토 목록이 달라진다.")
    role = st.radio("로그인", ["KD 통상 담당자", "관세사", "원산지 담당자"], label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"현재 역할: **{role}**")

# 역할별로 볼 분류
ROLE_FILTER = {
    "KD 통상 담당자": ["관세사 확인", "원산지 자료 확인"],  # 전체
    "관세사": ["관세사 확인"],
    "원산지 담당자": ["원산지 자료 확인"],
}
my_cats = ROLE_FILTER[role]
my_review = review[review["pred_category"].isin(my_cats)].copy()

# ── 헤더 ──────────────────────────────────────────────────────
st.title("미국향 KD 관세변경 사전확인")
st.markdown('<div class="lead">공식 관세 문서를 읽고, 재검토가 필요한 미국향 KD 신고건을 '
            '근거와 함께 선별하는 의사결정 지원 서비스. 최종 판단은 담당자와 관세사가 내린다.</div>',
            unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  STEP 1 — 공지 실시간 검색 (FedReg API) → 결론
# ══════════════════════════════════════════════════════════════
st.markdown('<div class="step-eyebrow">STEP 1 · 공지 읽기</div>', unsafe_allow_html=True)
st.subheader("공식 관세 공지 확인")

if st.button("Federal Register에서 최신 공지 검색", type="primary"):
    with st.spinner("Federal Register API 조회 중..."):
        docs = fedreg.search_notices("South Korea automobile parts tariff")
    st.caption(f"데이터 출처: {docs[0].get('_source','')}")
    for d in docs[:3]:
        st.markdown(f"""<div class="concl">
        <b>{d['title']}</b><br>
        <span class="muted">{d.get('citation','')} · {d['publication_date']} · {d['type']}</span><br>
        <span class="srclink"><a href="{d['html_url']}" target="_blank">공지 원문 ↗</a>
        <a href="{d.get('pdf_url','')}" target="_blank">공식 PDF ↗</a></span>
        </div>""", unsafe_allow_html=True)

n = realdata.NOTICE
st.markdown(f"""<div class="concl">
<b>이번 공지 핵심 — 한국산 자동차부품 관세 25% → 15% 인하.</b>
시행일 <b>{n['시행일_자동차부품']}</b>가 공지일({n['공지일']})보다 앞서 소급된다.
Column 1 세율 15% 이상은 9903.94.62(추가관세 0), 미만은 9903.94.63(합산 15%).
<br><span class="muted">문서 {n['문서번호']} · {n['발행기관']}</span>
</div>""", unsafe_allow_html=True)

with st.expander("AI가 공지 원문에서 추출한 적용 조건 보기"):
    if st.button("공지 원문 읽기 (AI)"):
        with st.spinner("공지를 읽는 중..."):
            r = extract_notice(realdata.NOTICE_TEXT)
        st.caption(f"처리 방식: {r.pop('_source','')}")
        for k, v in r.items():
            st.markdown(f"**{k}** — {v['값']}  \n<span class='muted'>근거: {v['근거']}</span>",
                        unsafe_allow_html=True)

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  STEP 2 — 선별 결과 + 영향맵
# ══════════════════════════════════════════════════════════════
st.markdown('<div class="step-eyebrow">STEP 2 · 신고건 선별</div>', unsafe_allow_html=True)
st.subheader("지금 다시 확인해야 할 신고건")

n_refund = int((review["pred_timing"] == "사후 확인").sum())
n_prevent = int((review["pred_timing"] == "신고 전 확인").sum())
n_docs = int((review["pred_category"] == "원산지 자료 확인").sum())

# 영향맵: 공지 → 변경HTS → 영향 신고건 → 담당역할 (명세서 VIS-01)
st.markdown(f"""<div class="flow">
  <div class="node">공지<br><b>1</b></div><span class="arrow">→</span>
  <div class="node">변경 HTS<br><b>6</b></div><span class="arrow">→</span>
  <div class="node">영향 신고건<br><b>{len(review)}</b></div><span class="arrow">→</span>
  <div class="node">관세사<br><b>{int((review['pred_category']=='관세사 확인').sum())}</b></div>
  <div class="node">원산지<br><b>{n_docs}</b></div>
</div>""", unsafe_allow_html=True)

st.markdown(f"""<div class="concl">
전체 {sc['total']}건 중 <b>{len(review)}건</b>이 재검토 대상이다.
이미 신고돼 <b>환급 정정이 가능한 {n_refund}건</b>을 관세사에게 먼저 보내고,
<b>원산지 자료가 없는 {n_docs}건</b>은 자료부터 보완하며,
곧 신고할 <b>{n_prevent}건</b>은 처음부터 15% 구조로 신고한다.
</div>""", unsafe_allow_html=True)

st.caption(f"선별 규칙 정확도 {sc['cat_ok']}/{sc['total']} · "
           f"이상 입력 {n_err}건은 자동 분류에서 제외하고 '확인 필요'로 분리했다.")

st.markdown(f"**{role}** 에게 배정된 검토 대상: **{len(my_review)}건**")
with st.expander(f"{role} 검토 목록 보기", expanded=(role != "KD 통상 담당자")):
    vc = {"shipment_id":"신고건","approved_hts":"품목번호","origin_country":"원산지",
          "entry_date":"신고일","stage":"신고단계","pred_category":"분류","pred_reason":"근거"}
    show = my_review[list(vc)].rename(columns=vc)
    st.dataframe(show, use_container_width=True, hide_index=True)
    st.download_button("검토 목록 CSV", show.to_csv(index=False).encode("utf-8-sig"),
                       f"review_{role}.csv", "text/csv")

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  STEP 3 — 신고단계별 조치 보드 (명세서 VIS-02)
# ══════════════════════════════════════════════════════════════
st.markdown('<div class="step-eyebrow">STEP 3 · 신고단계별 조치</div>', unsafe_allow_html=True)
st.subheader("단계마다 필요한 조치가 다르다")

stage_order = ["신고 전", "반출 후 Entry Summary 전", "Entry Summary 제출 후"]
for stg in stage_order:
    grp = review[review["stage"] == stg]
    if len(grp) == 0:
        continue
    action = grp["stage_action"].iloc[0]
    impact_ = grp["stage_impact"].iloc[0]
    st.markdown(f"""<div class="stagecard">
      <span class="st-cnt">{len(grp)}건</span>
      <div class="st-title">{stg}</div>
      <div class="st-act">조치 후보: {action}<br>주요 영향: {impact_}</div>
    </div>""", unsafe_allow_html=True)
st.caption("시스템은 조치를 자동 제출하지 않는다. 단계별 조치 후보를 관세사 검토 대상으로 제시한다.")

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  STEP 4 — 재무 추정 + AI 대응 브리핑
# ══════════════════════════════════════════════════════════════
st.markdown('<div class="step-eyebrow">STEP 4 · 대응 제안</div>', unsafe_allow_html=True)
st.subheader("담당자가 지금 해야 할 일")

avg_val = st.slider("신고건당 평균 화물가액 (가정값)", 1_000_000, 100_000_000,
                    20_000_000, 1_000_000, format="%d원")
sim = impact.simulate(review, avg_val)
st.markdown(f"""<div class="kpi">
  <div class="box"><div class="num">{sim['refund_est']/1e8:.2f}억</div><div class="lab">환급 가능 (추정)</div></div>
  <div class="box"><div class="num">{sim['prevent_est']/1e8:.2f}억</div><div class="lab">과납 예방 (추정)</div></div>
  <div class="box"><div class="num">{sim['risk_est']/1e8:.2f}억</div><div class="lab">자료누락 노출 (추정)</div></div>
</div>""", unsafe_allow_html=True)
st.caption(f"금액은 건수 × 가정 화물가액({avg_val:,}원) × 공개 세율차 {int(sim['rate_gap']*100)}%p 추정값이다. "
           "실제 재무 효과가 아니며 도입 시 내부 데이터로 대체한다.")

if st.button("AI 대응 브리핑 생성", type="primary"):
    with st.spinner("브리핑 작성 중..."):
        brief = generate_brief(impact.build_ai_brief_prompt(sim))
    st.caption(f"처리 방식: {brief['_source']}")
    st.markdown(brief["text"])
