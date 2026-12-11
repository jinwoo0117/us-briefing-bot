"""야후파이낸스 시세 + CNN 공포탐욕지수."""
import time

import pandas as pd
import yfinance as yf

from .util import http_get

RATING_KO = {
    "extreme fear": "극단적 공포",
    "fear": "공포",
    "neutral": "중립",
    "greed": "탐욕",
    "extreme greed": "극단적 탐욕",
}


def _download(tickers, period, interval, tries=4):
    """야후에서 한 번에 여러 종목을 받습니다. 막히면 점점 오래 기다렸다 다시 시도합니다."""
    last = None
    for i in range(tries):
        try:
            df = yf.download(
                list(tickers), period=period, interval=interval, group_by="ticker",
                auto_adjust=False, progress=False, threads=False,
            )
            if df is not None and not df.empty:
                return df
            last = RuntimeError("빈 데이터")
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(10 * (i + 1))  # 10초, 20초, 30초... 기다리기
    raise last


def _close_table(tickers, period="10d", interval="1d"):
    return _download(tickers, period, interval)


def get_quotes(name_map: dict) -> list[dict]:
    """{기호: 이름} → [{ticker, name, price, chg_pct, date}]"""
    df = _close_table(name_map.keys())
    out = []
    for t, name in name_map.items():
        try:
            s = df[t]["Close"].dropna() if isinstance(df.columns, pd.MultiIndex) else df["Close"].dropna()
            if len(s) < 2:
                continue
            last, prev = float(s.iloc[-1]), float(s.iloc[-2])
            out.append({
                "ticker": t, "name": name, "price": last,
                "chg_pct": (last / prev - 1) * 100,
                "date": s.index[-1].strftime("%Y-%m-%d"),
            })
        except Exception:  # noqa: BLE001
            continue
    return out


def last_trading_day(us_quotes: list[dict]) -> str:
    """S&P500의 마지막 거래일 (휴장일 확인용). 이미 받은 시세에서 꺼내 요청을 아낍니다."""
    for q in us_quotes:
        if q["ticker"] == "^GSPC":
            return q["date"]
    return us_quotes[0]["date"] if us_quotes else None


def get_fear_greed() -> dict:
    r = http_get(
        "https://production.dataviz.cnn.io/index/fearandgreed/graphdata",
        headers={"Referer": "https://edition.cnn.com/", "Accept": "application/json"},
    )
    fg = r.json()["fear_and_greed"]
    return {
        "score": round(float(fg["score"])),
        "rating": RATING_KO.get(fg["rating"].lower(), fg["rating"]),
        "prev_close": round(float(fg["previous_close"])),
        "week_ago": round(float(fg["previous_1_week"])),
        "month_ago": round(float(fg["previous_1_month"])),
    }
