# fedreg.py
# Federal Register 공식 API로 관세 공지를 실시간 검색·조회한다.
# 공개 API, 인증 불필요 (https://www.federalregister.gov/developers/documentation/api/v1).
# 네트워크가 막히면 확인된 실데이터로 폴백하므로 데모는 항상 돈다.

import json
import urllib.request
import urllib.parse

API = "https://www.federalregister.gov/api/v1/documents.json"
HEADERS = {"User-Agent": "KD-Tariff-Demo/1.0"}

# 2025-12-04 공지의 확인된 실데이터 (API 폴백용, fetch로 검증한 값)
FALLBACK_DOC = {
    "document_number": "2025-21940",
    "title": "Implementing Certain Tariff-Related Elements of the U.S.-Korea Strategic Trade and Investment Deal",
    "publication_date": "2025-12-04",
    "type": "Notice",
    "agencies": ["International Trade Administration", "Office of the United States Trade Representative"],
    "html_url": "https://www.federalregister.gov/d/2025-21940",
    "pdf_url": "https://www.govinfo.gov/content/pkg/FR-2025-12-04/pdf/2025-21940.pdf",
    "citation": "90 FR 55964",
    "_source": "확인된 실데이터 (네트워크 폴백)",
}


def search_notices(term="South Korea automobile parts tariff", per_page=5):
    """공지를 실시간 검색한다. 실패하면 확인된 실데이터 1건을 돌려준다."""
    params = {
        "conditions[term]": term,
        "conditions[type][]": "NOTICE",
        "per_page": per_page,
        "order": "newest",
        "fields[]": ["document_number", "title", "publication_date", "type",
                     "html_url", "pdf_url", "citation", "agencies"],
    }
    # fields[]가 리스트라 doseq 필요
    qs = urllib.parse.urlencode(params, doseq=True)
    url = f"{API}?{qs}"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.load(r)
        docs = []
        for d in data.get("results", []):
            docs.append({
                "document_number": d.get("document_number", ""),
                "title": d.get("title", ""),
                "publication_date": d.get("publication_date", ""),
                "type": d.get("type", ""),
                "html_url": d.get("html_url", ""),
                "pdf_url": d.get("pdf_url", ""),
                "citation": d.get("citation", ""),
                "agencies": [a.get("name", "") for a in d.get("agencies", [])],
                "_source": "실시간 API",
            })
        return docs if docs else [FALLBACK_DOC]
    except Exception:
        return [FALLBACK_DOC]


def get_document(document_number="2025-21940"):
    """문서번호로 단건 조회. 실패 시 확인된 실데이터."""
    url = f"https://www.federalregister.gov/api/v1/documents/{document_number}.json"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.load(r)
        d["_source"] = "실시간 API"
        return d
    except Exception:
        return FALLBACK_DOC
