"""주간 리포트: 이번 주(월요일~마지막 거래일) 성적표와 다음 주 일정.

매일 계산해서 주중에는 '이번 주 지금까지', 금요일 장이 끝난 뒤(한국 토요일 아침)에는 한 주 전체가 돼요.
가격은 매일 브리핑이 받은 1년 일봉(frames)으로 계산하고, 따로 야후에 다시 묻지 않아요.
"""
from datetime import date, timedelta

import pandas as pd

MACRO = [("^TNX", "10년물 금리", "bp"), ("DX-Y.NYB", "달러인덱스", "%"), ("KRW=X", "원/달러", "%"),
         ("CL=F", "WTI 유가", "%"), ("GC=F", "금", "%"), ("BTC-USD", "비트코인", "%")]
WD = "월화수목금"


def _close(frames, t):
    f = frames.get(t)
    if f is None or "Close" not in f:
        return None
    c = f["Close"].dropna()
    c.index = pd.to_datetime(c.index).tz_localize(None).normalize()
    return c[~c.index.duplicated(keep="last")]


def _week_ch(c, base_day, end_day):
    """base_day(지난주 마지막 거래일) 종가 → end_day 종가 변화율. 하루하루 종가도 함께."""
    if c is None:
        return None
    a = c[c.index <= base_day]
    b = c[(c.index > base_day) & (c.index <= end_day)]
    if a.empty or b.empty:
        return None
    p0 = float(a.iloc[-1])
    days = [{"d": x.strftime("%Y-%m-%d"), "c": round(float(v), 4)} for x, v in b.items()]
    return {"ch": (float(b.iloc[-1]) / p0 - 1) * 100, "p0": p0, "last": float(b.iloc[-1]), "days": days}


def _streak(c, end_day):
    """주간 종가 기준으로 몇 주 연속 올랐는지(+) 내렸는지(-)."""
    if c is None or len(c) < 15:
        return 0
    w = c[c.index <= end_day].resample("W-FRI").last().dropna()
    ch = w.pct_change().dropna()
    if ch.empty:
        return 0
    sign = 1 if ch.iloc[-1] > 0 else -1
    n = 0
    for v in reversed(ch.values):
        if (v > 0) == (sign > 0) and v != 0:
            n += 1
        else:
            break
    return sign * n


def build(frames: dict, d: dict, cfg: dict) -> dict:
    md = d.get("market_date")
    if not md or not frames:
        return {}
    end = pd.Timestamp(md)
    monday = end - pd.Timedelta(days=end.weekday())
    base = monday - pd.Timedelta(days=1)  # 그 전 마지막 거래일은 _week_ch가 찾음
    out = {"from": monday.strftime("%Y-%m-%d"), "to": md, "full": end.weekday() == 4}

    idx = []
    for t, n in cfg["us_indices"].items():
        w = _week_ch(_close(frames, t), base, end)
        if w:
            prev = w["p0"]
            daily = []
            for x in w["days"]:
                daily.append({"d": x["d"], "ch": round((x["c"] / prev - 1) * 100, 2)})
                prev = x["c"]
            idx.append({"t": t, "n": n, "ch": round(w["ch"], 2), "last": w["last"], "daily": daily,
                        "streak": _streak(_close(frames, t), end)})
    if not idx:
        return {}
    out["idx"] = idx

    secs = []
    for t, v in cfg["sectors"].items():
        w = _week_ch(_close(frames, t), base, end)
        if w:
            secs.append({"t": t, "n": v["name"], "ch": round(w["ch"], 2)})
    out["sectors"] = sorted(secs, key=lambda x: -x["ch"])

    stocks = []
    for r in d.get("uni_rows") or []:
        if r.get("etf") or r.get("dup") or (r.get("c") or 0) < 1e10:
            continue
        w = _week_ch(_close(frames, r["t"]), base, end)
        if w:
            stocks.append({"t": r["t"], "n": r.get("n") or "", "ch": round(w["ch"], 2), "c": r.get("c")})
    stocks.sort(key=lambda x: -x["ch"])
    out["top"], out["bottom"] = stocks[:6], stocks[::-1][:6]
    out["n_stocks"] = len(stocks)
    out["n_up"] = sum(1 for s in stocks if s["ch"] > 0)

    th = [x for x in d.get("themes") or [] if x.get("w") is not None]
    th.sort(key=lambda x: -x["w"])
    out["themes"] = [{"n": x["name"], "w": round(x["w"], 2), "lead": x["lead"]["t"]} for x in th[:4]]
    out["themes_low"] = [{"n": x["name"], "w": round(x["w"], 2), "lead": x["lead"]["t"]} for x in th[::-1][:3]]

    mac = []
    for t, n, unit in MACRO:
        c = _close(frames, t)
        w = _week_ch(c, base, end)
        if not w:
            continue
        v = (w["last"] - w["p0"]) * 100 if unit == "bp" else w["ch"]
        mac.append({"t": t, "n": n, "unit": unit, "v": round(v, 2), "last": w["last"]})
    out["macro"] = mac

    mood = {}
    fg = d.get("fg") or {}
    if fg.get("score") is not None:
        mood["fg"] = {"now": fg["score"], "rating": fg.get("rating"), "week": fg.get("week_ago")}
    vw = _week_ch(_close(frames, "^VIX"), base, end)
    if vw:
        mood["vix"] = {"now": round(vw["last"], 2), "prev": round(vw["p0"], 2)}
    hist = (d.get("breadth") or {}).get("hist") or []
    if hist:
        old = [h for h in hist if h["d"] <= base.strftime("%Y-%m-%d") and h.get("a200") is not None]
        mood["a200"] = {"now": hist[-1].get("a200"), "prev": old[-1]["a200"] if old else None}
    out["mood"] = mood

    # 다음 주 (월~금) 중요한 일정
    nmon = monday + pd.Timedelta(days=7)
    days = [(nmon + pd.Timedelta(days=i)).strftime("%Y-%m-%d") for i in range(5)]
    caps = {r["t"]: r.get("c") or 0 for r in d.get("uni_rows") or []}
    nxt = []
    for i, day in enumerate(days):
        evs = [x for x in d.get("events") or [] if x["d"] == day]
        earn = sorted([x for x in evs if x["type"] == "earn"], key=lambda x: -(caps.get(x.get("t")) or 0))
        other = [x for x in evs if x["type"] != "earn" and (x["imp"] >= 2 or x["type"] in ("fed", "holiday", "opex"))]
        nxt.append({"d": day, "wd": WD[i],
                    "ev": [{"type": x["type"], "title": x["title"], "time": x.get("time"), "imp": x["imp"]} for x in other[:5]],
                    "earn": [x.get("t") for x in earn[:5] if x.get("t")], "earn_n": len(earn)})
    out["next"] = nxt
    return out


def say(w: dict) -> str:
    """한 줄 요약 (텔레그램·화면 맨 위)."""
    if not w.get("idx"):
        return ""
    sp = next((x for x in w["idx"] if x["t"] == "^GSPC"), w["idx"][0])
    nq = next((x for x in w["idx"] if x["t"] == "^IXIC"), None)
    s = f"{sp['n']} {sp['ch']:+.2f}%"
    if nq:
        s += f", {nq['n']} {nq['ch']:+.2f}%"
    st = sp.get("streak") or 0
    if abs(st) >= 2:
        s += f" · {abs(st)}주 연속 {'상승' if st > 0 else '하락'}"
    if w.get("sectors"):
        s += f" · 가장 강한 섹터 {w['sectors'][0]['n']} {w['sectors'][0]['ch']:+.1f}%"
    return s


def is_week_end(d: dict) -> bool:
    """이번 실행이 그 주 마지막 거래일 기준인지 (보통 금요일, 금요일 휴장이면 목요일)."""
    md = d.get("market_date")
    if not md:
        return False
    day = date.fromisoformat(md)
    if day.weekday() == 4:
        return True
    hol = {x["d"] for x in d.get("events") or [] if x["type"] == "holiday"}
    nxt = day + timedelta(days=1)
    while nxt.weekday() < 5:
        if nxt.isoformat() not in hol:
            return False
        nxt += timedelta(days=1)
    return True
