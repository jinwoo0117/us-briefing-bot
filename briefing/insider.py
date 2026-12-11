"""openinsider.com: 최근 임원(내부자)의 큰 금액 자사주 매수·매도."""
from bs4 import BeautifulSoup

from .util import http_get

URL = "http://openinsider.com/screener"


def _fetch(kind: str, min_k: int, days: int):
    params = {
        "fd": days, "vl": min_k, "cnt": 40, "sortcol": 0, "page": 1,
        "xp": 1 if kind == "buy" else "", "xs": 1 if kind == "sell" else "",
        "grp": 0, "sic1": -1, "sicl": 100, "sich": 9999,
    }
    html = http_get(URL, params=params).text
    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table", class_="tinytable")
    if not table:
        return []
    heads = [th.get_text(strip=True).replace("\xa0", " ") for th in table.find("thead").find_all("th")]
    rows = []
    for tr in table.find("tbody").find_all("tr"):
        cells = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(cells) != len(heads):
            continue
        r = dict(zip(heads, cells))
        rows.append({
            "date": r.get("Filing Date", "")[:10],
            "ticker": r.get("Ticker", ""),
            "company": r.get("Company Name", ""),
            "insider": r.get("Insider Name", ""),
            "title": r.get("Title", ""),
            "price": r.get("Price", ""),
            "value": r.get("Value", ""),
            "own_chg": r.get("ΔOwn", ""),
        })
    return rows


def _usd(v: str) -> float:
    try:
        return abs(float(v.replace("$", "").replace(",", "").replace("+", "")))
    except ValueError:
        return 0.0


def insider_trades(min_buy_k: int, min_sell_k: int, days: int = 2) -> dict:
    buys = _fetch("buy", min_buy_k, days)
    sells = _fetch("sell", min_sell_k, days)
    buys.sort(key=lambda r: -_usd(r["value"]))
    sells.sort(key=lambda r: -_usd(r["value"]))
    # 같은 회사 임원 여러 명이 함께 산 경우(클러스터 매수)는 의미가 큼
    from collections import Counter
    cnt = Counter(r["ticker"] for r in buys)
    for r in buys:
        r["cluster"] = cnt[r["ticker"]] >= 2
    return {"buys": buys[:12], "sells": sells[:8]}
