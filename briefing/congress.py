"""미국 의회 의원(상원·하원)의 주식 거래 신고.

- 거래 자료: Bargo Congress Trades API (무료, 하원 서기·상원 eFD 공식 신고서 기반)
  키 없이 하루 100건까지, 무료 키(BARGO_API_KEY)를 넣으면 하루 1,000건까지 받을 수 있어요.
  이용 조건: 화면에 Bargo 출처를 잘 보이게 표시해야 하고, 원자료를 통째로 재배포하면 안 돼요.
- 정당: 공개 의원 명단(unitedstates/congress-legislators)에서 이름·주(state)로 맞춰 붙여요.
"""
import os
import re
import unicodedata

from .util import PROBLEMS, http_get

API = "https://www.bargo.ai/free-apis/congress/v1/trades"
LEGIS = "https://unitedstates.github.io/congress-legislators/legislators-current.json"
PARTY_KO = {"Democrat": "민주당", "Republican": "공화당", "Independent": "무소속"}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z ]", "", s.lower()).strip()


def _legislators() -> list[dict]:
    out = []
    for p in http_get(LEGIS).json():
        term = p["terms"][-1]
        n = p["name"]
        out.append({"last": _norm(n.get("last", "")), "first": _norm(n.get("first", "")),
                    "nick": _norm(n.get("nickname", "")), "state": term.get("state", ""),
                    "party": PARTY_KO.get(term.get("party", ""), term.get("party", "")),
                    "chamber": "상원" if term.get("type") == "sen" else "하원",
                    "full": n.get("official_full") or f"{n.get('first', '')} {n.get('last', '')}"})
    return out


def _match(member: str, state: str, legis: list[dict]):
    m = _norm(member)
    words = m.split()
    cands = [p for p in legis if p["last"] and p["last"] in words]
    if state:
        cands = [p for p in cands if p["state"] == state] or cands
    if len(cands) > 1:
        cands = [p for p in cands if p["first"] in words or (p["nick"] and p["nick"] in words)] or cands
    return cands[0] if cands else None


def trades(max_rows: int = 250) -> list[dict]:
    key = os.environ.get("BARGO_API_KEY")
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    limit = 250 if key else 100
    rows, page = [], 0
    while len(rows) < max_rows:
        r = http_get(API, params={"limit": limit, "page": page}, headers=headers, retries=1)
        got = r.json().get("trades", [])
        rows += got
        if len(got) < limit or not key:
            break
        page += 1
    try:
        legis = _legislators()
    except Exception as e:  # noqa: BLE001
        PROBLEMS.append(f"의원 명단(정당 정보): {str(e)[:80]}")
        legis = []
    out = []
    for t in rows[:max_rows]:
        p = _match(t.get("member", ""), t.get("state", ""), legis) if legis else None
        ch = (t.get("chamber") or "").lower()
        typ = (t.get("type") or "").lower()
        out.append({
            "member": p["full"] if p else t.get("member", ""), "party": p["party"] if p else "",
            "chamber": "상원" if "sen" in ch else ("하원" if "house" in ch else (p["chamber"] if p else "")),
            "state": t.get("state", ""), "ticker": (t.get("ticker") or "").upper(), "asset": t.get("asset", ""),
            "type": "매수" if "purchase" in typ or "buy" in typ else ("매도" if "sale" in typ or "sell" in typ else typ),
            "amount": t.get("amount_range", ""), "tx": t.get("transaction_date", ""), "disc": t.get("disclosure_date", ""),
            "perf": t.get("perf_pct"), "link": t.get("filing_portal", ""),
        })
    return out


def summary(rows: list[dict]) -> dict:
    from collections import Counter
    buys, sells, by_party = Counter(), Counter(), Counter()
    for r in rows:
        if not r["ticker"]:
            continue
        (buys if r["type"] == "매수" else sells if r["type"] == "매도" else Counter())[r["ticker"]] += 1
        by_party[(r["party"] or "기타", r["type"])] += 1
    return {"buys": buys.most_common(10), "sells": sells.most_common(10),
            "party": {f"{p} {t}": n for (p, t), n in by_party.items()}}
