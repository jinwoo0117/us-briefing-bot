"""연준(Fed) 성명·연설, FRED 경제지표와 발표 일정."""
import os
from datetime import timedelta

import feedparser

from .util import http_get, now_utc

FED_FEEDS = {
    "성명·보도자료": "https://www.federalreserve.gov/feeds/press_all.xml",
    "연설": "https://www.federalreserve.gov/feeds/speeches.xml",
}
FRED = "https://api.stlouisfed.org/fred"


def _entry_time(e):
    import calendar
    from datetime import datetime, timezone
    t = e.get("published_parsed") or e.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), timezone.utc) if t else None


def fed_news(hours=36) -> list[dict]:
    """최근 hours시간 안의 연준 발표·연설."""
    cutoff = now_utc() - timedelta(hours=hours)
    out = []
    for kind, url in FED_FEEDS.items():
        feed = feedparser.parse(http_get(url).content)
        for e in feed.entries:
            t = _entry_time(e)
            if t and t >= cutoff:
                out.append({"kind": kind, "title": e.get("title", ""), "link": e.get("link", ""),
                            "summary": e.get("summary", "")[:600], "time": t.isoformat()})
    return out


def _key():
    k = os.environ.get("FRED_API_KEY")
    if not k:
        raise RuntimeError("FRED_API_KEY가 설정되지 않음")
    return k


def fred_latest(series: dict) -> list[dict]:
    out = []
    for sid, name in series.items():
        r = http_get(f"{FRED}/series/observations", params={
            "series_id": sid, "api_key": _key(), "file_type": "json",
            "sort_order": "desc", "limit": 16,
        })
        obs = [o for o in r.json()["observations"] if o["value"] not in (".", "")]
        if not obs:
            continue
        cur = float(obs[0]["value"])
        prev = float(obs[1]["value"]) if len(obs) > 1 else None
        row = {"id": sid, "name": name, "value": cur, "prev": prev, "date": obs[0]["date"]}
        if sid == "CPIAUCSL":
            # CPI는 지수라서 '1년 전보다 몇 % 올랐나'로 바꿔 보여 줌. 빠진 달(2025년 10월)이 있어서 날짜로 1년 전을 찾음
            by = {o["date"]: float(o["value"]) for o in obs}
            yoy = [(v / by[p] - 1) * 100 if (p := f"{int(dd[:4]) - 1}{dd[4:]}") in by else None for dd, v in list(by.items())[:2]]
            if yoy[0] is not None:
                row.update(name="CPI 물가상승률(전년비 %)", value=yoy[0], prev=yoy[1] if len(yoy) > 1 else None)
        out.append(row)
    return out


# 화면에 보일 금리: (FRED 기호, 이름, 짧은 이름, 야후 기호)
RATES = [("DGS2", "미국 2년물 금리", "2년물", None), ("DGS10", "미국 10년물 금리", "10년물", "^TNX"), ("DGS30", "미국 30년물 금리", "30년물", "^TYX")]


def rates(fred: list[dict], macro_q: list[dict]) -> list[dict]:
    """금리는 어디서나 같은 값을 쓰도록 여기서 한 번만 정함. FRED(공식 값) 우선, 없으면 야후.
    bp는 바로 앞 거래일과의 차이, src·date는 화면에 적을 출처와 기준 날짜."""
    fr, yq = {r.get("id"): r for r in fred or []}, {q["ticker"]: q for q in macro_q or []}
    out = []
    for sid, name, short, yt in RATES:
        if sid in fr:
            r = fr[sid]
            bp = (r["value"] - r["prev"]) * 100 if r.get("prev") is not None else None
            out.append({"id": sid, "name": name, "short": short, "value": r["value"], "bp": bp, "src": "FRED", "date": str(r["date"])})
        elif yt in yq:
            q = yq[yt]
            prev = q["price"] / (1 + q["chg_pct"] / 100)
            out.append({"id": sid, "name": name, "short": short, "value": q["price"], "bp": (q["price"] - prev) * 100, "src": "야후", "date": str(q["date"])})
    return out


def release_calendar(keywords: dict, days=7, back=0) -> list[dict]:
    """앞으로 days일(그리고 지난 back일) 안의 주요 지표 발표 일정."""
    start = now_utc().date() - timedelta(days=back)
    end = start + timedelta(days=days)
    # 하루에 발표가 수십 건이라 1000건씩 나눠 받음 (예전에는 첫 1000건만 받아서 3주 뒤 일정이 비었음)
    rows = []
    for page in range(12):
        r = http_get(f"{FRED}/releases/dates", params={
            "api_key": _key(), "file_type": "json",
            "realtime_start": start.isoformat(), "realtime_end": end.isoformat(),
            "include_release_dates_with_no_data": "true", "sort_order": "asc", "limit": 1000, "offset": page * 1000,
        })
        got = r.json().get("release_dates", [])
        rows += got
        if len(got) < 1000:
            break
    seen, out = set(), []
    for d in rows:
        for en, ko in keywords.items():
            if en.lower() in d.get("release_name", "").lower() and (ko, d["date"]) not in seen:
                seen.add((ko, d["date"]))
                out.append({"date": d["date"], "name": ko})
    return sorted(out, key=lambda x: x["date"])


# ── 금리·달러 그림판 ─────────────────────────
CURVE = [("DGS1MO", "1개월"), ("DGS3MO", "3개월"), ("DGS6MO", "6개월"), ("DGS1", "1년"), ("DGS2", "2년"),
         ("DGS5", "5년"), ("DGS10", "10년"), ("DGS30", "30년")]


def curve() -> dict:
    """미국 국채 금리 곡선: 만기별 최근 값과 한 달 전·1년 전 값 (FRED 공식 값)."""
    from datetime import date
    start = (now_utc().date() - timedelta(days=400)).isoformat()
    pts, asof = [], ""
    for sid, label in CURVE:
        r = http_get(f"{FRED}/series/observations", params={
            "series_id": sid, "api_key": _key(), "file_type": "json", "observation_start": start})
        obs = [(o["date"], float(o["value"])) for o in r.json()["observations"] if o["value"] not in (".", "")]
        if not obs:
            continue
        last_d, now = obs[-1]
        ld = date.fromisoformat(last_d)

        def ago(days):
            cut = (ld - timedelta(days=days)).isoformat()
            older = [v for dd, v in obs if dd <= cut]
            return older[-1] if older else None
        pts.append({"k": label, "id": sid, "now": now, "d1": obs[-2][1] if len(obs) > 1 else None, "m1": ago(30), "y1": ago(365)})
        asof = max(asof, last_d)
    if len(pts) < 4:
        raise RuntimeError("금리 곡선 자료가 모자라요")
    return {"asof": asof, "pts": pts}


def lines(frames: dict, tickers, n=252) -> dict:
    """달러·환율·유가·금·비트코인·10년물 금리의 1년 종가 (그림판의 작은 차트)."""
    out = {}
    for t in tickers:
        f = frames.get(t)
        if f is None or "Close" not in f:
            continue
        c = f["Close"].dropna().iloc[-n:]
        if len(c) < 5:
            continue
        out[t] = {"d": [x.strftime("%Y-%m-%d") for x in c.index], "c": [float(f"{v:.5g}") for v in c.values]}
    return out


# ── 시중 자금과 경기 신호 ─────────────────────────
def _series(sid: str, days: int) -> list[tuple]:
    r = http_get(f"{FRED}/series/observations", params={
        "series_id": sid, "api_key": _key(), "file_type": "json",
        "observation_start": (now_utc().date() - timedelta(days=days)).isoformat()})
    return [(o["date"], float(o["value"])) for o in r.json()["observations"] if o["value"] not in (".", "")]


def net_liquidity(assets: list, tga: list, rrp: list) -> list[dict]:
    """시중 자금(순유동성) = 연준 자산 − 재무부 통장(TGA) − 역레포. 단위는 모두 조 달러.
    자산·TGA는 백만 달러(수요일 값), 역레포는 십억 달러(매일)라 그 수요일이나 바로 앞 값을 씀."""
    tg, out, j, last = dict(tga), [], 0, None
    for d, a in sorted(assets):
        while j < len(rrp) and rrp[j][0] <= d:
            last = rrp[j][1]
            j += 1
        if d in tg and last is not None:
            a_, t_, r_ = a / 1e6, tg[d] / 1e6, last / 1e3
            out.append({"d": d, "a": round(a_, 3), "t": round(t_, 3), "r": round(r_, 4), "v": round(a_ - t_ - r_, 3)})
    return out


def money_signals() -> dict:
    """시중 자금(2년), 삼의 법칙(경기 침체 신호), 시카고 연은 금융여건지수."""
    liq = net_liquidity(_series("WALCL", 740), _series("WDTGAL", 740), _series("RRPONTSYD", 750))
    if len(liq) < 14 or not 1 < liq[-1]["v"] < 20:  # 단위가 바뀌었거나 자료가 비면 틀린 숫자 대신 실패로
        raise RuntimeError("시중 자금 자료가 이상해요")
    last = lambda s: [{"d": d, "v": v} for d, v in s]  # noqa: E731
    return {"liq": liq, "sahm": last(_series("SAHMREALTIME", 800)), "nfci": last(_series("NFCI", 740))}
