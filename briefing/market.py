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


# CNN 공포·탐욕 지수의 7가지 항목 (자료 이름). 화면 이름과 설명은 render_macro.py
FG_PARTS = ("market_momentum_sp500", "stock_price_strength", "stock_price_breadth", "put_call_options", "market_volatility_vix", "junk_bond_demand", "safe_haven_demand")


def get_fear_greed() -> dict:
    r = http_get(
        "https://production.dataviz.cnn.io/index/fearandgreed/graphdata",
        headers={"Referer": "https://edition.cnn.com/", "Accept": "application/json"},
    )
    raw = r.json()
    fg = raw["fear_and_greed"]
    parts = []
    for k in FG_PARTS:  # 점수를 만드는 7가지 (모양이 바뀌면 그 항목만 빠짐)
        x = raw.get(k)
        if isinstance(x, dict) and isinstance(x.get("score"), (int, float)):
            parts.append({"k": k, "score": round(float(x["score"])), "rating": RATING_KO.get(str(x.get("rating")).lower(), "")})
    return {
        "parts": parts,
        "score": round(float(fg["score"])),
        "rating": RATING_KO.get(fg["rating"].lower(), fg["rating"]),
        "prev_close": round(float(fg["previous_close"])),
        "week_ago": round(float(fg["previous_1_week"])),
        "month_ago": round(float(fg["previous_1_month"])),
    }


CHART_INDICES = {"^GSPC": "S&P", "^IXIC": "나스닥", "^DJI": "다우", "SOXX": "SOXX"}


def index_charts(frames: dict, bars: dict | None, names: dict | None = None) -> list[dict]:
    """시장 탭 지수 차트: 1일(5분)·1주(30분)·1달·1년(하루). b는 점선으로 그리는 기준값(1일이면 전일 종가).
    frames: 일봉, bars: {티커: 5분봉 종가(뉴욕 시간)}. 5분봉을 못 받으면 1달·1년만 넣음.
    names: 다른 지수 목록을 쓸 때 (국내증시 페이지는 코스피·코스닥)."""
    out = []
    for t, name in (names or CHART_INDICES).items():
        if t not in frames:
            continue
        c = frames[t]["Close"].dropna()
        last, day = float(c.iloc[-1]), c.index[-1].date()
        r = lambda xs: [round(float(v), 2) for v in xs]  # noqa: E731
        item = {"t": t, "n": name, "p": round(last, 2), "ch": round((last / float(c.iloc[-2]) - 1) * 100, 2), "r": {}}
        s = (bars or {}).get(t)
        if s is not None and len(s):
            days = sorted({x.date() for x in s.index if x.date() <= day})
            before = lambda d: c[[x.date() < d for x in c.index]]  # noqa: E731
            for key, ds, step in (("d", days[-1:], 1), ("w", days[-5:], 6)):
                if not ds or ds[-1] != day or not len(before(ds[0])):
                    continue
                x = s[[i.date() in ds for i in s.index]]
                x = pd.concat([x.iloc[step - 1:-1:step] if step > 1 else x.iloc[:-1], x.iloc[-1:]])
                y = r(x)
                y[-1] = round(last, 2)  # 마지막 점은 공식 종가로
                item["r"][key] = {"x": [i.strftime("%H:%M" if key == "d" else "%m/%d %H:%M") for i in x.index], "y": y,
                                  "b": round(float(before(ds[0]).iloc[-1]), 2)}
        for key, n in (("m", 21), ("y", 251)):
            x = c.iloc[-n - 1:]
            item["r"][key] = {"x": [i.strftime("%Y-%m-%d") for i in x.index], "y": r(x), "b": round(float(x.iloc[0]), 2)}
        out.append(item)
    return out


def index_bars(names: dict | None = None, tz: str = "America/New_York") -> dict:
    """지수 차트용 5분봉 (최근 5거래일). 국내증시는 names=코스피·코스닥, tz=서울."""
    names = names or CHART_INDICES
    df = _download(names, "5d", "5m", tries=3)
    out = {}
    for t in names:
        s = df[t]["Close"].dropna()
        if len(s):
            out[t] = s.tz_convert(tz)
    return out


def sparks(frames: dict, tickers, n=22) -> dict:
    """지수 목록의 작은 추세선 (최근 한 달 종가)."""
    return {t: [round(float(v), 4) for v in frames[t]["Close"].dropna().iloc[-n:]] for t in tickers if t in frames}
