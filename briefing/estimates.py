"""실적 예상치(컨센서스): 곧 실적을 발표하는 회사의 예상 EPS·매출, 예상치 변화, 지난 4분기 서프라이즈.

야후파이낸스(yfinance) 무료 자료예요. 요청이 많으면 막힐 수 있어서
'앞으로 DAYS_AHEAD일 안에 발표하는 회사'와 '최근 DAYS_BACK일 안에 발표한 회사'만, 하루 MAX_PER_DAY개까지 받아요.
받은 값은 state/estimates.json에 두고 하루 한 번만 새로 받아요.
"""
import json
import math
import time
from datetime import date, timedelta

import yfinance as yf

from .util import ROOT

FILE = ROOT / "state" / "estimates.json"
DAYS_AHEAD = 14
DAYS_BACK = 3
MAX_PER_DAY = 150


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else f


def _row(df, key):
    """yfinance 표에서 한 줄(예: '0q' = 이번 분기)을 dict로."""
    try:
        if df is None or df.empty or key not in df.index:
            return {}
        return {k: _num(v) for k, v in df.loc[key].items()}
    except Exception:  # noqa: BLE001
        return {}


def fetch_one(sym: str) -> dict:
    t = yf.Ticker(sym)
    out = {}
    e = _row(t.earnings_estimate, "0q")
    if e.get("avg") is not None:
        out["eps"] = {"avg": e.get("avg"), "lo": e.get("low"), "hi": e.get("high"), "n": e.get("numberOfAnalysts"),
                      "ya": e.get("yearAgoEps"), "g": e.get("growth")}
    r = _row(t.revenue_estimate, "0q")
    if r.get("avg") is not None:
        out["rev"] = {"avg": r.get("avg"), "lo": r.get("low"), "hi": r.get("high"), "n": r.get("numberOfAnalysts"),
                      "ya": r.get("yearAgoRevenue"), "g": r.get("growth")}
    tr = _row(t.eps_trend, "0q")
    if tr.get("current") is not None and tr.get("30daysAgo"):
        out["trend"] = {"now": tr["current"], "d30": tr["30daysAgo"], "d90": tr.get("90daysAgo")}
    try:
        h = t.earnings_history
        if h is not None and not h.empty:
            out["hist"] = [{"q": str(idx)[:10], "act": _num(x.get("epsActual")), "est": _num(x.get("epsEstimate")),
                            "sp": _num(x.get("surprisePercent"))} for idx, x in h.tail(4).iterrows()]
            for x in out["hist"]:
                if x["sp"] is not None and abs(x["sp"]) <= 5:  # yfinance는 0.05처럼 비율로 줌 → %로
                    x["sp"] = round(x["sp"] * 100, 1)
    except Exception:  # noqa: BLE001
        pass
    return out


def refresh(fund_cache: dict, today: date) -> dict:
    """곧 발표하거나 막 발표한 회사의 예상치를 받아 {티커: {...}} 로 돌려줌 (저장된 것 포함)."""
    try:
        cache = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    lo, hi = today - timedelta(days=DAYS_BACK), today + timedelta(days=DAYS_AHEAD)
    want = []
    for t, c in fund_cache.items():
        try:
            d = date.fromisoformat(c.get("earn") or "")
        except ValueError:
            continue
        if lo <= d <= hi:
            want.append((d, t))
    want.sort()
    done, fails = 0, 0
    for d, t in want:
        if done >= MAX_PER_DAY or fails >= 8:
            break
        old = cache.get(t) or {}
        if old.get("upd") == today.isoformat() and old.get("earn") == d.isoformat():
            continue
        try:
            x = fetch_one(t)
            fails = 0
        except Exception:  # noqa: BLE001
            fails += 1
            continue
        done += 1
        if x:
            cache[t] = {**x, "upd": today.isoformat(), "earn": d.isoformat()}
        time.sleep(0.4)
    # 발표가 60일 넘게 지난 것은 지움
    keep = (today - timedelta(days=60)).isoformat()
    cache = {t: v for t, v in cache.items() if (v.get("earn") or "") >= keep}
    FILE.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return cache


def short(x: dict) -> dict:
    """일정 화면에 붙일 짧은 요약: 예상 EPS·매출, 지난 4분기 중 예상보다 잘 나온 횟수."""
    out = {}
    if x.get("eps"):
        out["eps"] = x["eps"]["avg"]
    if x.get("rev"):
        out["rev"] = x["rev"]["avg"]
    hist = [h for h in x.get("hist") or [] if h.get("act") is not None and h.get("est") is not None]
    if hist:
        out["beat"] = f'{sum(1 for h in hist if h["act"] >= h["est"])}/{len(hist)}'
        out["bs"] = "".join("1" if h["act"] >= h["est"] else "0" for h in hist)  # 오래된 것부터, 1 = 예상 넘음
    return out


SEASON_FILE = ROOT / "state" / "earn_season.json"
WHEN = {"BMO": "장 전", "AMC": "장 후"}


def season(uni: set, today: date, back=95, ahead=21) -> dict:
    """야후 실적 달력(한 번에 100개씩)으로 지난 분기 실적 결과와 다가오는 발표를 한꺼번에 받음.
    {티커: {"last": {d, when, est, act, sp}, "next": {d, when, est}}}. 우리 종목 목록(uni)에 있는 것만 남김."""
    import pandas as pd
    from .util import NY
    cal = yf.Calendars()
    pages = []
    for i in range(40):
        df = cal.get_earnings_calendar(market_cap=2e9, filter_most_active=False, start=(today - timedelta(days=back)).isoformat(),
                                       end=(today + timedelta(days=ahead)).isoformat(), limit=100, offset=i * 100, force=True)
        if df is None or df.empty:
            break
        pages.append(df)
        time.sleep(0.3)
    if not pages:
        raise RuntimeError("실적 달력이 비어 있어요")
    df = pd.concat(pages)
    out = {}
    for sym, r in df.iterrows():
        if sym not in uni:
            continue
        try:
            ts = pd.Timestamp(r["Event Start Date"]).tz_convert(NY)
        except Exception:  # noqa: BLE001
            continue
        d = ts.date().isoformat()
        # 'TAS'(시간 미정)이면 발표 시각으로 장 전·장 후를 가늠함
        when = WHEN.get(r.get("Timing")) or ("장 전" if ts.hour < 9 or (ts.hour == 9 and ts.minute < 30) else "장 후" if ts.hour >= 16 else "")
        x = {"d": d, "when": when, "est": _num(r.get("EPS Estimate")),
             "act": _num(r.get("Reported EPS")), "sp": _num(r.get("Surprise(%)"))}
        o = out.setdefault(sym, {})
        if x["act"] is not None:
            if d <= today.isoformat() and (not o.get("last") or d > o["last"]["d"]):
                o["last"] = x
        elif d >= today.isoformat() and (not o.get("next") or d < o["next"]["d"]):
            o["next"] = {k: x[k] for k in ("d", "when", "est")}
    out = {k: v for k, v in out.items() if v}
    SEASON_FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


def reaction(season_: dict, series: dict) -> None:
    """발표 뒤 첫 거래일 주가 반응(%)을 last["rx"]에 넣음. 장 전 발표는 그날 종가/전날 종가, 장 후(또는 모름)는 다음 날 종가/그날 종가."""
    for t, v in season_.items():
        la, sr = v.get("last"), series.get(t)
        if not la or not sr:
            continue
        ds, cs = sr["d"], sr["c"]
        try:
            i = next(k for k, x in enumerate(ds) if x >= la["d"])
        except StopIteration:
            continue
        if la.get("when") == "장 전" and ds[i] == la["d"]:
            a, b = i - 1, i
        else:
            a, b = (i, i + 1) if ds[i] == la["d"] else (i - 1, i)
        if a >= 0 and b < len(cs) and cs[a]:
            la["rx"] = round((cs[b] / cs[a] - 1) * 100, 2)
