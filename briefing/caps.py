"""시가총액 = 주가 × 발행주식수. 주식수는 SEC 공식 자료(dei:EntityCommonStockSharesOutstanding)에서
가져와 30일 동안 저장해 둡니다 (state/seen.json의 'shares')."""
import time
from datetime import date

from . import sec
from .util import http_get

REFRESH_DAYS = 30
MAX_PER_RUN = 700


def _shares(cik: int):
    time.sleep(0.12)
    url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/dei/EntityCommonStockSharesOutstanding.json"
    facts = http_get(url, sec=True, retries=0).json()["units"]["shares"]
    last = max(facts, key=lambda f: (f.get("filed", ""), f["end"]))
    # 같은 보고서·같은 날짜의 값을 모두 더함 (알파벳 A·C주처럼 주식 종류가 여러 개인 경우)
    same = [f["val"] for f in facts if f.get("accn") == last.get("accn") and f["end"] == last["end"]]
    return float(sum(same) or last["val"])


def market_caps(uni: dict, last_price: dict, state: dict) -> dict:
    cache = state.setdefault("shares", {})
    today = date.today()
    stocks = [t for t, u in uni.items() if not u.get("etf")]
    need = []
    for t in stocks:
        c = cache.get(t)
        if not c or (today - date.fromisoformat(c[1])).days > REFRESH_DAYS:
            need.append(t)
    by_cik: dict[int, list[str]] = {}
    for t in stocks:
        cik = sec.ticker_to_cik(t)
        if cik:
            by_cik.setdefault(cik, []).append(t)
    done_cik = set()
    for t in need[:MAX_PER_RUN]:
        cik = sec.ticker_to_cik(t)
        if not cik or cik in done_cik:
            continue
        done_cik.add(cik)
        try:
            total = _shares(cik)
        except Exception:  # noqa: BLE001
            cache[t] = [None, today.isoformat()]
            continue
        group = by_cik.get(cik, [t])
        for g in group:  # 같은 회사의 여러 종목(GOOGL·GOOG)은 나눠 가짐
            cache[g] = [total / len(group), today.isoformat()]
    caps = {}
    for t in stocks:
        sh = (cache.get(t) or [None])[0]
        if sh and t in last_price:
            caps[t] = sh * last_price[t]
    return caps
