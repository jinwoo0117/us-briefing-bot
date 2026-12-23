"""야후 일봉에서 빠진 날 채우기.

야후가 어떤 거래일의 일봉을 통째로 비워 보낼 때가 있음 (예: 2026-12-22 미국 전 종목).
그대로 두면 다음 날 등락률이 이틀 치로 계산되므로, 1시간봉과 공식 전일 종가로 그날 일봉을 만들어 넣음.
채운 값은 state/price_fix.json에 남겨서, 야후가 끝내 안 고쳐도 나중 실행에서 다시 씀. 야후에 값이 생기면 야후 값을 씀.
"""
import json
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from statistics import median
from urllib.parse import quote

import pandas as pd

from .util import PROBLEMS, ROOT

FILE = ROOT / "state" / "price_fix.json"  # {날짜: {티커: [시가, 고가, 저가, 종가, 거래량]}}
STOCKS = ROOT / "docs" / "stocks"  # 지난 실행이 남긴 종가 (야후가 나중에 값을 지웠을 때 가장 정확함)
KEEP_DAYS = 400
LOOKBACK = 5  # 최근 평일 며칠을 살펴볼지 (1시간봉을 5거래일치 받음)
PROBE = 5     # 휴장일이면 아무도 1시간봉이 없으므로, 묶음마다 몇 종목만 먼저 물어봄


def _skip(t: str) -> bool:
    return "=" in t or t.endswith("-USD")  # 환율·선물·코인은 장 구분이 달라서 건드리지 않음


def _days(df) -> set[str]:
    return set(df.index.strftime("%Y-%m-%d"))


def missing(frames: dict, today) -> dict[str, list[str]]:
    """{티커: 최근 평일 가운데 일봉이 없는 날}"""
    days, d = [], today
    while len(days) < LOOKBACK:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d -= timedelta(days=1)
    out = {}
    for t, df in frames.items():
        if _skip(t):
            continue
        have = _days(df.iloc[-LOOKBACK * 2:])
        gone = [x for x in days if x not in have and x > min(have)]
        if gone:
            out[t] = gone
    return out


def _fetch(t: str) -> dict | None:
    from curl_cffi import requests as web  # yfinance가 같이 설치함
    for i in range(3):
        try:
            r = web.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(t)}?range=5d&interval=1h",
                        impersonate="chrome", timeout=20)
            if r.status_code == 200:
                return r.json()["chart"]["result"][0]
            if r.status_code == 404:
                return None
        except Exception:  # noqa: BLE001
            pass
        time.sleep(3 * (i + 1))
    return None


def bars_for(res: dict, df: pd.DataFrame, gone: list[str], now: float) -> dict[str, list]:
    """1시간봉 응답에서 빠진 날들의 [시, 고, 저, 종, 거래량]. 종가는 공식 값(마지막 날은 현재가, 그 전날은 전일 종가)을 먼저 씀."""
    meta, q = res["meta"], res["indicators"]["quote"][0]
    off = meta.get("gmtoffset") or 0
    day = lambda ts: datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d")  # noqa: E731  거래소 현지 날짜
    by = defaultdict(list)
    for ts, o, h, l, c, v in zip(res.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"], q["volume"]):
        if None not in (o, h, l, c):
            by[day(ts)].append((o, h, l, c, v or 0))
    if not by:
        return {}
    order = sorted(by)
    last = order[-1]
    # 1시간봉 거래량에는 마감 동시호가가 빠져 있어서, 다른 날의 (일봉 ÷ 1시간봉 합) 비율로 맞춤
    vols = {d.strftime("%Y-%m-%d"): v for d, v in df["Volume"].iloc[-10:].items()}
    ratios = [vols[d] / s for d in order[:-1] if vols.get(d) and (s := sum(b[4] for b in by[d]))]
    k = median(ratios) if ratios else 1
    end = ((meta.get("currentTradingPeriod") or {}).get("regular") or {}).get("end") or 0
    out = {}
    for d in gone:
        b = by.get(d)
        if not b:
            continue  # 휴장일
        close, vol = b[-1][3], sum(x[4] for x in b) * k
        if d == last:
            if day(now) == d and now < end:
                continue  # 아직 장중
            if day(meta.get("regularMarketTime") or 0) == d:
                close, vol = meta.get("regularMarketPrice") or close, meta.get("regularMarketVolume") or vol
        elif len(order) > 1 and d == order[-2]:
            close = meta.get("previousClose") or close  # 배당락일 전날이면 배당금만큼 낮을 수 있음
        out[d] = [round(float(x), 4) for x in (b[0][0], max(*(x[1] for x in b), close), min(*(x[2] for x in b), close), close)] + [round(vol)]
    return out


def _recorded(t: str) -> dict[str, float]:
    """지난 실행 때 받아 둔 {날짜: 종가}"""
    try:
        px = json.loads((STOCKS / f"{t}.json").read_text(encoding="utf-8"))["px"]
        return dict(zip(px["d"], px["c"]))
    except (OSError, ValueError, KeyError):
        return {}


def _insert(df: pd.DataFrame, fix: dict[str, list]) -> pd.DataFrame:
    have, rows = _days(df), {}
    for d, (o, h, l, c, v) in fix.items():
        ts = pd.Timestamp(d, tz=df.index.tz)
        if d in have or ts < df.index[0]:
            continue
        near = [float(x) for x in (*df["Close"][df.index < ts].iloc[-1:], *df["Close"][df.index > ts].iloc[:1])]
        if all(c / x > 1.6 or c / x < 0.625 for x in near):
            continue  # 저장해 둔 뒤 주식분할이 있었으면 단위가 달라졌으므로 쓰지 않음
        row = {"Open": o, "High": h, "Low": l, "Close": c, "Volume": v}
        if "Adj Close" in df:
            before = df[df.index < ts].iloc[-1]
            row["Adj Close"] = c * float(before["Adj Close"] / before["Close"])
        rows[ts] = row
    if not rows:
        return df
    return pd.concat([df, pd.DataFrame.from_dict(rows, orient="index")[list(df.columns)]]).sort_index()


def fill(frames: dict, today=None, fetch=_fetch) -> dict:
    """빠진 날을 채운 frames를 돌려줌."""
    now = time.time()
    today = today or datetime.now(timezone.utc).date()
    try:
        box = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        box = {}
    saved = defaultdict(dict)
    for d, m in box.items():
        for t, v in m.items():
            saved[t][d] = v
    out = {t: _insert(df, saved[t]) if t in saved else df for t, df in frames.items()}

    groups = defaultdict(list)
    for t, gone in missing(out, today).items():
        groups[("^" if t[0] == "^" else t.rsplit(".", 1)[-1] if "." in t else "", tuple(gone))].append(t)
    n, failed = defaultdict(int), []

    def run(ts):
        hit = False
        with ThreadPoolExecutor(4) as ex:
            for t, res in zip(ts, ex.map(fetch, ts)):
                if not res:
                    failed.append(t)
                    continue
                got = bars_for(res, out[t], gone, now)
                hit = hit or bool(got)
                rec = _recorded(t) if got else {}
                for d, v in got.items():
                    if rec.get(d) and abs(v[3] / rec[d] - 1) < 0.05:
                        v[3] = rec[d]
                    box.setdefault(d, {})[t] = v
                    n[d] += 1
                if got:
                    out[t] = _insert(out[t], got)
        return hit

    for (_, gone), ts in groups.items():
        if run(ts[:PROBE]) and len(ts) > PROBE:
            run(ts[PROBE:])
    if n:
        old = (today - timedelta(days=KEEP_DAYS)).isoformat()
        FILE.write_text(json.dumps({d: m for d, m in sorted(box.items()) if d >= old}, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        print("야후 일봉 빈 날 채움:", dict(n))
        if len(failed) > 3:
            PROBLEMS.append(f"야후 일봉이 빈 날을 못 채운 종목 {len(failed)}개: {', '.join(failed[:10])} (등락률이 이틀 치일 수 있음)")
    return out
