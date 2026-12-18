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
            "sort_order": "desc", "limit": 15,
        })
        obs = [o for o in r.json()["observations"] if o["value"] not in (".", "")]
        if not obs:
            continue
        cur = float(obs[0]["value"])
        prev = float(obs[1]["value"]) if len(obs) > 1 else None
        row = {"id": sid, "name": name, "value": cur, "prev": prev, "date": obs[0]["date"]}
        if sid == "CPIAUCSL" and len(obs) >= 13:
            # CPI는 지수라서 '1년 전보다 몇 % 올랐나'로 바꿔 보여 줌
            row["name"] = "CPI 물가상승률(전년비 %)"
            row["value"] = (cur / float(obs[12]["value"]) - 1) * 100
            row["prev"] = (float(obs[1]["value"]) / float(obs[13]["value"]) - 1) * 100 if len(obs) >= 14 else None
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
