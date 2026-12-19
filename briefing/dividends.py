"""배당 시뮬레이션 자료: 배당을 주는 종목의 지난 1년 배당(배당락일·금액)과 다가오는 배당 일정.

야후파이낸스(yfinance) 무료 자료예요. 종목마다 배당 기록 한 번(+ 개별 주식은 공시된 다음 배당락·지급일 한 번)만 받아요.
받은 값은 state/dividends.json에 두고, 받기에 실패하면 지난번 값을 그대로 써요.
ETF는 다음 배당일을 미리 알려 주지 않는 경우가 많아서, 작년 같은 때 배당락일로 '예상' 날짜를 만들어요.
"""
import json
import time
from datetime import date, timedelta

import yfinance as yf

from .util import ROOT

FILE = ROOT / "state" / "dividends.json"
CATS = ("배당 ETF", "배당주", "커버드콜·월배당", "채권", "리츠")
EXTRA = {"SPY": "S&P500", "VOO": "S&P500 (뱅가드)", "QQQ": "나스닥100", "SPYD": "S&P500 고배당"}
AHEAD = 45  # 앞으로 며칠 안의 배당을 보여 줄지


def symbols(cfg: dict) -> dict:
    out = {}
    for k in CATS:
        out.update(((cfg.get("etf_categories") or {}).get(k) or {}).get("stocks") or {})
    for t, n in {**EXTRA, **(cfg.get("dividend_symbols") or {})}.items():
        out.setdefault(t, n)
    return out


def _load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _fetch(t: str, etf: bool) -> dict:
    T = yf.Ticker(t)
    s = T.dividends
    cut = date.today() - timedelta(days=430)
    h = [[i.date().isoformat(), round(float(v), 4)] for i, v in s.items() if i.date() >= cut and v > 0]
    out = {"h": h}
    if not etf:
        try:
            c = T.calendar or {}
            ex, pay = c.get("Ex-Dividend Date"), c.get("Dividend Date")
            out["cal"] = {"ex": ex.isoformat() if isinstance(ex, date) else None, "pay": pay.isoformat() if isinstance(pay, date) else None}
        except Exception:  # noqa: BLE001
            pass
    return out


def refresh(cfg: dict, uni: dict) -> dict:
    """하루 한 번 모든 배당 종목의 기록을 새로 받음."""
    cache, today = _load(), date.today().isoformat()
    for t in symbols(cfg):
        if (cache.get(t) or {}).get("day") == today:
            continue
        try:
            x = _fetch(t, (uni.get(t) or {}).get("etf", True) if t in uni else not t.isalpha() or len(t) > 3)
            if x["h"] or t not in cache:
                cache[t] = {**x, "day": today}
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.3)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(cache, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return cache


def _freq(n: int) -> str:
    return "월배당" if n >= 10 else "분기배당" if n >= 4 else "반기배당" if n >= 2 else "연배당" if n == 1 else ""


def build(cfg: dict, cache: dict, price: dict, today: date | None = None) -> dict:
    """화면용: 종목별 지난 1년 배당 지도와 앞으로 AHEAD일 안의 배당 일정."""
    today = today or date.today()
    names, info, up = symbols(cfg), {}, []
    for t, n in names.items():
        x = cache.get(t) or {}
        h = [(date.fromisoformat(a), v) for a, v in x.get("h") or []]
        # 지난 12개 달력 달 (이번 달 포함). 이번 달 배당이 아직이면 작년 이번 달 값으로 채움
        start = date(today.year - 1, today.month, 1)
        start = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
        yr = [(a, v) for a, v in h if a >= start]
        this = [(a, v) for a, v in h if a.year == today.year - 1 and a.month == today.month]
        if this and not any(a.year == today.year and a.month == today.month for a, _ in yr):
            yr = this + yr
        if not yr:
            continue
        m = [0.0] * 12
        for a, v in yr:
            m[a.month - 1] += v
        p, tot, last = price.get(t), sum(v for _, v in yr), yr[-1][1]
        info[t] = {"n": n, "f": _freq(len(yr)), "m": [round(v, 4) for v in m], "last": last, "p": p,
                   "y": round(tot / p * 100, 2) if p else None}
        cal = x.get("cal") or {}
        ann = [date.fromisoformat(cal[k]) if cal.get(k) else None for k in ("ex", "pay")]
        end = today + timedelta(days=AHEAD)
        if ann[0] and today <= ann[0] <= end:
            up.append({"d": ann[0].isoformat(), "k": "ex", "t": t, "a": last, "est": False})
        if ann[1] and today <= ann[1] <= end:
            up.append({"d": ann[1].isoformat(), "k": "pay", "t": t, "a": last, "est": False})
        for a, _ in yr:  # 작년 같은 때 배당락일 + 1년 = 예상 배당락일
            g = a + timedelta(days=364)  # 같은 요일
            if today <= g <= end and not (ann[0] and abs((ann[0] - g).days) < 12):
                up.append({"d": g.isoformat(), "k": "ex", "t": t, "a": last, "est": True})
    up.sort(key=lambda u: (u["d"], u["k"] != "pay", u["t"]))
    return {"info": info, "up": up}
