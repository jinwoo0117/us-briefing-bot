"""'ETF 투자' 화면 자료: 적립식 계산기에 쓰는 월간 가격과 대표 ETF 목록.

월간 가격은 docs/etf/티커.json에 저장하고 계산은 브라우저에서 합니다.
파일 내용: s=첫 달(YYYY-MM), c=월말 종가(분할 반영), a=수정종가(배당 재투자 반영), d=그 달 배당금(있을 때만)
목록에 있는 종목은 매일, 나머지 종목은 오래된 것부터 하루 OTHERS_PER_DAY개씩 새로 받습니다.
"""
import json
import re
import time

import pandas as pd
import yfinance as yf

from .util import PROBLEMS, ROOT

OUT = ROOT / "docs" / "etf"
FX = "KRW=X"
OTHERS_PER_DAY = 150
FIRST = "1990-01"  # 이보다 오래된 자료는 파일만 커져서 뺌


def categories(cfg: dict) -> list[dict]:
    """config.yaml의 etf_categories → [{k, note, warn, single, l: [(티커, 이름)]}]"""
    out = []
    for k, c in (cfg.get("etf_categories") or {}).items():
        st = [(str(t).upper().replace(".", "-"), str(n)) for t, n in (c.get("stocks") or {}).items()]
        out.append({"k": str(k), "note": c.get("note") or "", "warn": c.get("warn") or "", "single": bool(c.get("single")), "l": st})
    return out


def names(cfg: dict) -> dict:
    """{티커: 이름}. 여러 분류에 있으면 먼저 나온 이름."""
    out = {}
    for c in categories(cfg):
        for t, n in c["l"]:
            out.setdefault(t, n)
    return out


def leverage(name: str) -> str:
    """이름에 '3배', '-1배'가 있으면 그 부분을 돌려줌 (레버리지·인버스 표시)."""
    m = re.search(r"-?\d+(?:\.\d+)?배", name or "")
    return m[0] if m else ""


def _r(v):
    return float(f"{v:.6g}")


def _despike(s: pd.Series) -> pd.Series:
    """한 달만 앞뒤보다 20배 넘게 튀는 값은 야후의 기록 오류라서 앞뒤 평균으로 바꿈 (예: 2015년 2월 원/달러 0.11원)."""
    v = list(s)
    for i in range(1, len(v) - 1):
        lo, hi = sorted((v[i - 1], v[i + 1]))
        if hi < lo * 5 and (v[i] < lo / 20 or v[i] > hi * 20):
            v[i] = (v[i - 1] + v[i + 1]) / 2
    return pd.Series(v, index=s.index)


def pack(df: pd.DataFrame) -> dict | None:
    """야후 월봉 → 저장 형식. 빠진 달은 앞 달 값으로 채워 달이 끊기지 않게 함."""
    df = df.dropna(subset=["Close"])
    if df.empty:
        return None
    m = df.index.to_period("M")
    c = df["Close"].groupby(m).last()
    a = (df["Adj Close"] if "Adj Close" in df else df["Close"]).fillna(df["Close"]).groupby(m).last()
    d = (df["Dividends"] if "Dividends" in df else df["Close"] * 0).fillna(0).groupby(m).sum()
    full = pd.period_range(max(c.index[0], pd.Period(FIRST, "M")), c.index[-1], freq="M")
    c, a, d = _despike(c.reindex(full).ffill()), _despike(a.reindex(full).ffill()), d.reindex(full).fillna(0)
    out = {"s": str(full[0]), "c": [_r(v) for v in c], "a": [_r(v) for v in a]}
    if float(d.sum()) > 0:
        out["d"] = [_r(v) for v in d]
    return out


def _download(tickers: list[str]) -> dict:
    out = {}
    for i in range(0, len(tickers), 50):
        part = tickers[i:i + 50]
        for attempt in range(2):
            try:
                df = yf.download(part, period="max", interval="1mo", auto_adjust=False, actions=True,
                                 group_by="ticker", progress=False, threads=4)
                for t in part:
                    if t in out or t not in df.columns.get_level_values(0):
                        continue
                    x = pack(df[t])
                    if x and len(x["c"]) >= 2:
                        out[t] = x
            except Exception as e:  # noqa: BLE001
                print("[월간 가격]", str(e)[:100])
            part = [t for t in part if t not in out]
            if not part:
                break
            time.sleep(10)
        time.sleep(2)
    return out


def refresh(cfg: dict, uni: dict, day: str, out_dir=None, others=OTHERS_PER_DAY) -> dict:
    """월간 가격 파일을 새로 만들고 index.json(티커 → 받은 날)을 갱신. 오늘 받은 자료를 돌려줌."""
    out_dir = out_dir or OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    ip = out_dir / "index.json"
    try:
        index = json.loads(ip.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    core = list(names(cfg))
    rest = sorted((t for t in uni if t not in core), key=lambda t: (index.get(t, ""), t))[:others]
    got = _download([FX] + core + rest)
    for t, x in got.items():
        (out_dir / f"{fname(t)}.json").write_text(json.dumps(x, separators=(",", ":")), encoding="utf-8")
        index[t] = day
    ip.write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    lost = [t for t in [FX] + core if t not in got]
    if lost:
        PROBLEMS.append(f"적립식 계산용 월간 가격을 못 받은 종목 {len(lost)}개 (지난 자료 사용): {', '.join(lost[:12])}")
    return got


def fname(t: str) -> str:
    return "KRW" if t == FX else t


def load(t: str, out_dir=None) -> dict | None:
    try:
        return json.loads(((out_dir or OUT) / f"{fname(t)}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def dca12(x: dict | None) -> float | None:
    """최근 12개월 동안 매달 말 같은 금액(달러)을 넣었을 때 수익률(%), 배당 재투자."""
    a = (x or {}).get("a") or []
    return None if len(a) < 13 else (sum(a[-1] / v for v in a[-13:-1]) / 12 - 1) * 100


def table(cfg: dict, frames: dict, uni: dict, fund: dict, monthly) -> dict:
    """대표 ETF 목록에 쓰는 숫자. monthly(티커) → 월간 자료."""
    rows = {}
    for t, n in names(cfg).items():
        df = frames.get(t)
        if df is None or len(df) < 2:
            continue
        c = df["Close"]
        adj = df["Adj Close"].fillna(c) if "Adj Close" in df else c
        hi = float(max(df["High"].max(), c.max()))
        etf = (uni.get(t) or {}).get("etf", True)
        step = max(1, len(adj) // 40)
        sp = [float(v) for v in adj.iloc[::-1].iloc[::step][::-1]]
        rows[t] = {"n": n, "etf": etf, "p": round(float(c.iloc[-1]), 2), "ch": round(float(c.iloc[-1] / c.iloc[-2] - 1) * 100, 2),
                   "y1": round(float(adj.iloc[-1] / adj.iloc[0] - 1) * 100, 1) if len(adj) >= 240 else None,
                   "off": round((float(c.iloc[-1]) / hi - 1) * 100, 1), "dca": dca12(monthly(t)),
                   "er": ((fund.get(t) or {}).get("fin") or {}).get("netExpenseRatio") if etf else None,
                   "lev": leverage(n), "sp": [round((v / sp[0] - 1) * 100, 1) for v in sp]}
        if rows[t]["dca"] is not None:
            rows[t]["dca"] = round(rows[t]["dca"], 1)
    cats = [{"k": c["k"], "note": c["note"], "warn": c["warn"], "l": [t for t, _ in c["l"]]} for c in categories(cfg)]
    return {"cats": cats, "rows": rows, "names": names(cfg)}
