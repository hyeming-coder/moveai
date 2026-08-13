# realdata.py
# 실제 공개데이터 상수. Federal Register 2025-21940 공지 원문에서 직접 확인한 값.
# 출처: https://www.federalregister.gov/d/2025-21940 (90 FR 55964)

NOTICE = {
    "제목": "Implementing Certain Tariff-Related Elements of the U.S.-Korea Strategic Trade and Investment Deal",
    "문서번호": "2025-21940 (90 FR 55964)",
    "공지일": "2025-12-04",
    "시행일_자동차부품": "2025-11-01",   # Part A: 자동차/부품 소급 시행일
    "시행일_기타": "2025-11-14",         # Part B: 상호관세/목재 등
    "발행기관": "미국 상무부(ITA) · USTR",
    "공식PDF": "https://www.govinfo.gov/content/pkg/FR-2025-12-04/pdf/2025-21940.pdf",
    "공지URL": "https://www.federalregister.gov/d/2025-21940",
}

# 실제 원문 발췌 (AI 추출 입력으로 사용, 공지 SUMMARY/DATES/Annex에서 인용)
NOTICE_TEXT = """Implementing Certain Tariff-Related Elements of the U.S.-Korea
Strategic Trade and Investment Deal. Federal Register 2025-12-04, 90 FR 55964.

The modifications set forth in Part A of the Annex are effective with respect to
automobiles and automobile parts entered for consumption on or after 12:01 a.m.
eastern time on November 1, 2025.

For automobiles and automobile parts of the ROK (South Korea) with a column 1
duty rate less than 15 percent, the sum of the column 1 duty rate and the
additional ad valorem rate pursuant to Proclamation 10908 will be 15 percent.
For such ROK goods with a column 1 duty rate that is at least 15 percent, the
additional ad valorem rate will be zero percent.

New headings 9903.94.62 and 9903.94.63 set forth the ordinary customs duty
treatment for certain parts of passenger vehicles and light trucks that are
products of South Korea. Any automotive part admitted into a US foreign trade
zone on or after the notice publication date must be admitted as privileged
foreign status."""

# 실제 세율 구조 (원문 Annex 확인값)
TARIFF = {
    "이전_상호관세율": 0.25,   # 인하 이전 (25%)
    "인하후_상한": 0.15,       # column1 < 15% 이면 합산 15%로 맞춤
    "세율차": 0.10,            # 소급 정정 시 환급 대상 차액 (25%-15%)
    "규칙_15이상": "column 1 세율 >= 15% : 추가 232 관세 0% (heading 9903.94.62)",
    "규칙_15미만": "column 1 세율 < 15% : column1 + 추가관세 합산 15% (heading 9903.94.63)",
}

# 근거 출처 목록 (화면에 링크로 노출)
SOURCES = [
    {"label": "Federal Register 공지 원문 (2025-12-04)", "url": NOTICE["공지URL"]},
    {"label": "공식 PDF (govinfo.gov)", "url": NOTICE["공식PDF"]},
    {"label": "USITC 2025 HTS Rev32 (부품 신설 조문)", "url": "https://www.usitc.gov/2025_hts_revision_32"},
    {"label": "관세청 한-미 품목번호 연계표", "url": "https://www.customs.go.kr/kcs/na/ntt/selectNttInfo.do?bbsId=1362&mi=2891&nttSn=10136894"},
]
