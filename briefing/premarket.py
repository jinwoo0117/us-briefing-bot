"""개장 전 리포트: 지수 선물, 프리마켓 급등락, 오늘 밤 일정을 텔레그램으로 짧게.

    python -m briefing.premarket                          # 평일 한국시간 22시쯤 자동 실행
    python -m briefing.premarket --dry                    # 보내지 않고 글자만 확인
    python -m briefing.premarket --dry --at 2026-12-11T08:00   # 그 시각(미 동부)인 것처럼 확인
"""
import sys
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

from . import lite, market
from .main import page_url
from .telegram import _arrow, _e, send_telegram
from .util import DISCLAIMER, KST, NY, load_config, redact, safe

MIN_DV = 3e8      # 하루 평균 거래대금 3억 달러 이상인 종목만 (거래가 적으면 프리마켓 가격이 튐)
MIN_MOVE = 2.0    # 2% 이상 움직인 종목만
TOP = 5


def _bars(tickers):
    """장 시작 전·후를 포함한 5분봉."""
    out = {}
    for i in range(0, len(tickers), 60):
        part = tickers[i:i + 60]
        df = yf.download(part, period="5d", interval="5m", prepost=True, group_by="ticker", auto_adjust=False, progress=False, threads=4)
        for t in part:
            try:
                s = (df[t] if isinstance(df.columns, pd.MultiIndex) else df)["Close"].dropna()
            except KeyError:
                continue
            if len(s):
                out[t] = s.tz_convert(NY)
    return out


def move(s: pd.Series, now: datetime, close=None, close_date=None):
    """전날 정규장 종가 대비 지금 프리마켓 등락률(%). 최근 한 시간 거래가 없으면 None."""
    s = s[s.index <= now]
    pre = s[(s.index.date == now.date())].between_time("04:00", "09:29")
    pre = pre[pre.index >= now - timedelta(hours=1)] if now.hour * 60 + now.minute < 570 else pre[-12:]
    reg = s[s.index.date < now.date()].between_time("09:30", "15:59")
    if len(pre) < 2 or not len(reg):
        return None
    prev = float(reg.iloc[-1])
    # 브리핑이 저장한 공식 종가가 같은 날 것이면 그것을 씀 (크게 다르면 액면분할 등이므로 쓰지 않음)
    if close and close_date == reg.index[-1].date().isoformat() and abs(close / prev - 1) < 0.1:
        prev = close
    return (float(pre[-3:].median()) / prev - 1) * 100  # 한 번 튄 값에 속지 않게 마지막 세 값의 가운데 값


def build(now: datetime, cfg: dict, data: dict) -> str:
    stocks, today = data["stocks"], now.date().isoformat()
    L = [f"<b>🌙 개장 전 리포트</b> ({now.month}/{now.day} 장)"]
    open_, close = lite.session(now)
    if now >= open_:
        L.append("⚠️ 자동 실행이 늦어져 장이 이미 열렸어요.")
    else:
        L.append(f"정규장은 한국시간 {open_.astimezone(KST):%H:%M}에 열려요." + (" 오늘은 조기 폐장이에요." if close.hour == 13 else ""))

    fut = safe("선물", market.get_quotes, {**cfg["futures"], "CL=F": "WTI 유가", "BTC-USD": "비트코인"}, default=[]) or []
    L.append("\n<b>선물</b>")
    L += [f"{_arrow(q['chg_pct'])} {_e(q['name'])} {q['price']:,.2f} ({q['chg_pct']:+.2f}%)" for q in fut] or ["• 수집 실패"]

    names = [t for t, v in stocks.items() if v[2] >= MIN_DV]
    bars = safe("프리마켓", _bars, names, default={}) or {}
    mv = {t: m for t, s in bars.items() if (m := safe(f"{t} 프리마켓", move, s, now, stocks[t][1], data.get("market_date"))) is not None}
    L.append("\n<b>프리마켓 급등락</b>")
    if not mv:
        L.append("• 수집 실패")
    else:
        rows = sorted(mv.items(), key=lambda x: -x[1])
        up, down = [x for x in rows if x[1] >= MIN_MOVE][:TOP], [x for x in rows[::-1] if x[1] <= -MIN_MOVE][:TOP]
        L += [f"{_arrow(m)} {t} {_e(stocks[t][0])} {m:+.1f}%" for t, m in up + down]
        if not up and not down:
            L.append(f"• {MIN_MOVE:.0f}% 넘게 움직인 대형주가 없어요")

    ev = [e for e in data["events"] if e["d"] == today and (e["imp"] >= 2 or e["type"] == "econ")]
    ev.sort(key=lambda e: (e["type"] == "earn", e.get("time") or "", -e["imp"]))
    L.append("\n<b>🗓 오늘 밤 일정</b>")
    for e in ev[:10]:
        when = (e.get("time") or "").split(" ")[-1]
        extra = e["sub"].split(" · ")[-1] if e["type"] == "earn" and " · " in e["sub"] else ""
        L.append(f"• {when + ' ' if when else ''}{_e(e['title'])}" + (f" ({_e(extra)})" if extra else ""))
    if not ev:
        L.append("• 큰 일정이 없어요")
    url = page_url()
    if url:
        L.append(f"\n👉 <a href=\"{_e(url)}#calendar\">전체 일정 보기</a>")
    L.append(f"\n<i>※ {DISCLAIMER}</i>")
    return "\n".join(L)


def main():
    dry = "--dry" in sys.argv
    now = datetime.now(NY)
    if "--at" in sys.argv:
        now = datetime.fromisoformat(sys.argv[sys.argv.index("--at") + 1]).replace(tzinfo=NY)
    if not lite.session(now):
        print("오늘은 미국 장이 쉬는 날이라 보내지 않아요")
        return
    msg = build(now, load_config(), lite.load())
    if dry:
        print(msg)
        return
    err = send_telegram(msg)
    if err:
        sys.exit("텔레그램 전송 실패: " + redact(err))
    print("보냄")


if __name__ == "__main__":
    main()
