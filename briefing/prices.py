"""야후파이낸스에서 많은 종목의 1년 일봉을 묶어서 받고, 종목별 지표를 계산합니다."""
import time

import numpy as np
import pandas as pd
import yfinance as yf

from . import price_gaps
from .util import PROBLEMS, safe


def _chunk(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def download_all(tickers: list[str], period="1y", chunk=60) -> dict[str, pd.DataFrame]:
    """종목을 60개씩 나눠 받고, 막히면 기다렸다 다시 시도합니다."""
    out: dict[str, pd.DataFrame] = {}
    todo = list(dict.fromkeys(tickers))
    for attempt in range(3):
        missing = []
        for part in _chunk(todo, chunk):
            df = None
            for i in range(3):
                try:
                    df = yf.download(part, period=period, interval="1d", group_by="ticker",
                                     auto_adjust=False, progress=False, threads=4)
                    break
                except Exception:  # noqa: BLE001
                    time.sleep(15 * (i + 1))
            for t in part:
                try:
                    sub = df[t] if isinstance(df.columns, pd.MultiIndex) else df
                    sub = sub[[c for c in ("Open", "High", "Low", "Close", "Volume", "Adj Close") if c in sub]].dropna(subset=["Close"])
                    if len(sub) >= 2:
                        out[t] = sub
                        continue
                except Exception:  # noqa: BLE001
                    pass
                missing.append(t)
            time.sleep(3)
        if not missing:
            break
        todo = missing
        time.sleep(20)
    lost = [t for t in dict.fromkeys(tickers) if t not in out]
    if lost:
        PROBLEMS.append(f"가격 데이터를 못 받은 종목 {len(lost)}개: {', '.join(lost[:15])}{' …' if len(lost) > 15 else ''}")
    return safe("일봉 빈 날 채우기", price_gaps.fill, out, default=out)


def _rsi(c: pd.Series, n=14) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _ret(c, n):
    return float((c.iloc[-1] / c.iloc[-1 - n] - 1) * 100) if len(c) > n else None


def ytd_ret(c: pd.Series) -> float | None:
    """올해 수익률(%). 작년 마지막 종가가 기준이고, 올해 상장해서 작년 값이 없으면 올해 첫 종가."""
    c = c.dropna()
    if len(c) < 2:
        return None
    prev = c[c.index.year < c.index[-1].year]
    base = prev.iloc[-1] if len(prev) else c.iloc[0]
    return float((c.iloc[-1] / base - 1) * 100) if base and (len(prev) or len(c) > 1) else None


def metrics(df: pd.DataFrame) -> dict:
    """종목 하나의 숫자들. 대부분 마지막 거래일 기준."""
    c, v = df["Close"], df["Volume"].fillna(0)
    m = {"p": float(c.iloc[-1]), "ch": _ret(c, 1), "w": _ret(c, 5), "m1": _ret(c, 21), "m3": _ret(c, 63),
         "date": df.index[-1].strftime("%Y-%m-%d")}
    m["ytd"] = ytd_ret(c)
    m["dv"] = float(c.iloc[-1] * v.iloc[-1])                      # 오늘 거래대금
    sign = np.sign(c.diff()).fillna(0)
    flow = (c * v * sign)
    m["f1"] = float(flow.iloc[-1])                                # 오른 날 거래대금은 +, 내린 날은 - (자금 흐름 추정)
    m["f5"] = float(flow.iloc[-5:].sum())
    m["dv20"] = float((c * v).iloc[-21:-1].mean()) if len(c) > 21 else None
    avg_v = v.iloc[-21:-1].mean() if len(v) > 21 else None
    m["vr"] = float(v.iloc[-1] / avg_v) if avg_v else None       # 거래량 배수
    if len(c) > 20:
        r = _rsi(c)
        m["rsi"], m["rsi_prev"] = float(r.iloc[-1]), float(r.iloc[-2])
    for n in (20, 50, 200):
        if len(c) >= n + 5:
            ma = c.rolling(n).mean()
            m[f"ma{n}"], m[f"ma{n}_5"] = float(ma.iloc[-1]), float(ma.iloc[-6])
            m[f"ma{n}_prev"] = float(ma.iloc[-2])
    if len(c) > 30:
        prior = df.iloc[:-1]
        m["hi52"] = float(prior["High"].iloc[-252:].max())
        m["lo52"] = float(prior["Low"].iloc[-252:].min())
        m["c_prev"] = float(c.iloc[-2])
        m["c_3"] = float(c.iloc[-4])
        m["gap"] = float((df["Open"].iloc[-1] / c.iloc[-2] - 1) * 100)
        m["o"], m["l"] = float(df["Open"].iloc[-1]), float(df["Low"].iloc[-1])
    return m


def quotes_from(frames: dict, name_map: dict) -> list[dict]:
    """이미 받은 데이터에서 {기호: 이름} 목록의 현재가·등락률 만들기."""
    out = []
    for t, name in name_map.items():
        df = frames.get(t)
        if df is None or len(df) < 2:
            continue
        c = df["Close"]
        out.append({"ticker": t, "name": name, "price": float(c.iloc[-1]),
                    "chg_pct": float((c.iloc[-1] / c.iloc[-2] - 1) * 100),
                    "date": df.index[-1].strftime("%Y-%m-%d")})
    return out
