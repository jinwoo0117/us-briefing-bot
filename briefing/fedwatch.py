"""금리 인상·인하 확률: 30일 연방기금금리 선물(야후 ZQ, 달마다 한 종목) 가격으로 회의마다 시장이 예상하는 금리를 계산.

선물 값 100 − 가격 = 그 달 하루하루 실효 기준금리(EFFR)의 평균 예상. 회의가 있는 달은 회의 전 금리와 회의 뒤 금리가 섞여 있어서,
회의가 없는 다음 달 값(그대로 회의 뒤 금리)부터 거꾸로 풀어요. 0.25%p 단위 두 가지 결과로 나눠 확률로 바꾸는 방식은
CME가 공개한 FedWatch 계산법과 같은 생각이에요. 마감 가격을 쓰고 반올림이 달라 CME 화면과 몇 %p 다를 수 있어요.
"""
from calendar import monthrange
from datetime import date, timedelta
from math import floor

from . import macro
from .calendar_events import FOMC

CODE = "FGHJKMNQUVXZ"  # 1월~12월 선물 기호
STEP = .25


def _next(ym):
    return (ym[0] + ym[1] // 12, ym[1] % 12 + 1)


def symbol(ym) -> str:
    return f"ZQ{CODE[ym[1] - 1]}{ym[0] % 100:02d}.CBT"


def path(day: date, fut: dict, effr: float, effr_day: date | None = None) -> list[dict]:
    """day 뒤 회의마다 {d, sep, e: 회의 뒤 예상 금리, dist: {지금보다 0.25%p 몇 번: 확률}, step: [인하, 동결, 인상]}.
    fut: {(년, 월): 예상 평균 금리}"""
    all_m = [date.fromisoformat(d) for d, (dec, _) in FOMC.items() if dec]
    ms = [m for m in all_m if m > day]
    by = {(m.year, m.month): m for m in all_m}
    # 방금 회의가 끝나 실효금리가 아직 예전 값이면, 이번 달 선물로 회의 뒤 금리를 풀어서 시작점으로 씀
    past = [m for m in all_m if m <= day]
    if past and effr_day and effr_day <= past[-1]:
        m, T = past[-1], monthrange(past[-1].year, past[-1].month)[1]
        nx = _next((m.year, m.month))
        if nx in fut and nx not in by:
            effr = fut[nx]
        elif (m.year, m.month) in fut and T > m.day:
            effr = (T * fut[(m.year, m.month)] - m.day * effr) / (T - m.day)
    post = {}
    for m in reversed(ms):  # 뒤에서부터: 다음 달에 회의가 없으면 다음 달 선물이 곧 회의 뒤 금리
        nx = _next((m.year, m.month))
        if nx not in fut:
            continue
        n = by.get(nx)
        if not n:
            post[m] = fut[nx]
        elif n in post and n.day >= 10:
            T = monthrange(*nx)[1]
            post[m] = (T * fut[nx] - (T - n.day) * post[n]) / n.day
    out, prev, dist = [], effr, {0: 1.0}
    for m in ms:
        if m not in post:  # 다음 달 값으로 못 풀면 그 달 선물로 앞에서부터
            T, ym = monthrange(m.year, m.month)[1], (m.year, m.month)
            if ym not in fut or T - m.day < 8:
                break
            post[m] = (T * fut[ym] - m.day * prev) / (T - m.day)
        s = (post[m] - prev) / STEP
        s = 0.0 if abs(s) < .005 else s
        k = floor(s)
        p = s - k
        one = {k: 1 - p, k + 1: p}
        new = {}
        for a, pa in dist.items():
            for b, pb in one.items():
                if pa * pb > 0:
                    new[a + b] = new.get(a + b, 0) + pa * pb
        dist = new
        out.append({"d": m.isoformat(), "sep": FOMC[m.isoformat()][1], "e": round(post[m], 3),
                    "dist": {str(a): round(v, 4) for a, v in sorted(dist.items()) if v >= .001},
                    "step": [round(sum(v for a, v in one.items() if f(a)), 4) for f in (lambda a: a < 0, lambda a: a == 0, lambda a: a > 0)]})
        prev = post[m]
    return out


def _closes(day: date):
    """선물 석 달 치 종가 표. 이번 달부터 14개월."""
    import yfinance as yf
    yms, ym = [], (day.year, day.month)
    for _ in range(14):
        yms.append(ym)
        ym = _next(ym)
    df = yf.download([symbol(x) for x in yms], period="3mo", interval="1d", progress=False, auto_adjust=False)["Close"]
    return {x: df[symbol(x)].dropna() for x in yms if symbol(x) in df}


def build(day: date, closes: dict, dff: list, target: list) -> dict:
    """closes: {(년,월): 날짜별 종가}, dff: [(날짜, 실효금리)], target: [하단, 상단]"""
    def at(cut: date):
        fut = {}
        for ym, s in closes.items():
            s = s[[x.date() <= cut for x in s.index]]
            if len(s) and (cut - s.index[-1].date()).days <= 7:  # 오래 멈춘 값은 쓰지 않음
                fut[ym] = 100 - float(s.iloc[-1])
        old = [(d, v) for d, v in dff if d <= cut.isoformat()]
        if not old or not fut:
            return []
        return path(cut, fut, old[-1][1], date.fromisoformat(old[-1][0]))
    now = at(day)
    if not now or any(not 0 <= m["e"] < 15 for m in now):
        raise RuntimeError("금리 선물 자료가 모자라거나 이상해요")
    ago = {}
    for k, n in (("w", 7), ("m", 30)):
        m = next((x for x in at(day - timedelta(days=n)) if x["d"] == now[0]["d"]), None)
        if m:
            ago[k] = m["step"]
    last = max(s.index[-1].date() for s in closes.values() if len(s))
    return {"asof": min(last, day).isoformat(), "rate": target, "effr": dff[-1][1], "meets": now[:8], "ago": ago}


def fetch(day: date) -> dict:
    dff = macro._series("DFF", 60)
    lo, hi = macro._series("DFEDTARL", 20)[-1][1], macro._series("DFEDTARU", 20)[-1][1]
    return build(day, _closes(day), dff, [lo, hi])
