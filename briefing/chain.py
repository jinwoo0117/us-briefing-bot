"""테마 사전: valuechain.yaml(테마 → 밸류체인 단계 → 종목, 납품 관계)을 읽어 화면 자료로 만들고, 단계별 월간 수익률을 쌓음."""
import json
import time
from collections import Counter
from datetime import date
from statistics import median

import pandas as pd

from .prices import metrics
from .util import ROOT

HIST = ROOT / "state" / "chain_hist.json"  # {테마: {단계: {"2026-12": 수익률}}}
SHARES = ROOT / "state" / "chain_shares.json"  # 국내 종목 발행주식수 {코드: [주식수, 받은 날]}
SHARES_DAYS = 30
SHOW_MONTHS = 12
PERIODS = ("p", "ch", "w", "m1", "m3", "ytd")
MAIN_N = 5  # 메인 테마로 표시할 최대 개수


def tickers(vc: dict, side="us") -> list[str]:
    """side: us(미국) 또는 kr(국내)."""
    return list(dict.fromkeys(str(t) for x in vc["themes"].values() for s in x["stages"] for t in s.get(side) or {}))


def monthly(frames: dict, symbols) -> dict:
    """{티커: {"2026-12": 그 달 수익률(%)}}. 앞 달 종가가 있어야 셈. 마지막 달은 아직 진행 중."""
    out = {}
    for t in symbols:
        if t not in frames:
            continue
        c = frames[t]["Close"].dropna()
        r = c.groupby(c.index.strftime("%Y-%m")).last().pct_change().dropna() * 100
        out[t] = {k: float(v) for k, v in r.items() if pd.notna(v)}
    return out


def history(vc: dict, frames: dict, path=HIST, save=True) -> dict:
    """단계마다 미국 종목(없으면 국내 종목)의 월간 수익률을 똑같은 비중으로 평균. 1년보다 오래된 달은 저장해 둔 값을 그대로 둠."""
    try:
        old = json.loads(path.read_text(encoding="utf-8")) if save else {}
    except (OSError, ValueError):
        old = {}
    mon = monthly(frames, tickers(vc) + tickers(vc, "kr"))
    for name, x in vc["themes"].items():
        for s in x["stages"]:
            box = old.setdefault(name, {}).setdefault(s["n"], {})
            got = [mon[str(t)] for t in s.get("us") or s.get("kr") or {} if str(t) in mon]
            for m in sorted({k for g in got for k in g}):
                v = [g[m] for g in got if m in g]
                box[m] = round(sum(v) / len(v), 1)
    if save and mon:
        path.write_text(json.dumps(old, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    return old


def _kr_shares(symbols, save=True) -> dict:
    """국내 종목 발행주식수(야후 분기 재무). 한 달에 한 번만 새로 받고, 못 받으면 저장해 둔 값을 씀."""
    try:
        box = json.loads(SHARES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        box = {}
    if not save:
        return {t: v[0] for t, v in box.items()}
    from curl_cffi import requests as web  # yfinance가 같이 설치함. 야후는 보통 requests를 429로 막음
    today, now, miss = date.today(), int(time.time()), 0
    for t in symbols:
        if t in box and (today - date.fromisoformat(box[t][1])).days < SHARES_DAYS:
            continue
        if miss >= 3:  # 야후가 막은 날은 그만 물어봄
            break
        try:
            r = web.get(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{t}"
                         f"?symbol={t}&type=quarterlyOrdinarySharesNumber&period1=493590046&period2={now}", impersonate="chrome", timeout=20).json()
            v = [x for x in r["timeseries"]["result"][0]["quarterlyOrdinarySharesNumber"] if x]
            box[t] = [float(v[-1]["reportedValue"]["raw"]), today.isoformat()]
        except Exception:  # noqa: BLE001  한 종목 실패는 넘어감
            miss += 1
        time.sleep(0.15)
    if box:
        SHARES.write_text(json.dumps(box, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    return {t: v[0] for t, v in box.items()}


def leader(stage: dict, caps: dict):
    """단계에서 시가총액(달러)이 가장 큰 종목. 한 종목뿐이거나 절반 넘게 시가총액을 모르면 고르지 않음."""
    ts = [str(t) for side in ("us", "kr") for t in stage.get(side) or {}]
    got = [t for t in ts if caps.get(t)]
    return max(got, key=caps.get) if len(ts) > 1 and len(got) * 2 > len(ts) else None


def main_themes(vc: dict, rows) -> list[dict]:
    """요즘 시장을 이끄는 테마. 최근 1달 수익률이 플러스이면서 전체 테마의 중간보다 높은 테마 가운데,
    거래대금(최근 20일 평균) 순위와 상승률(1달·1주) 순위를 반반 합쳐 앞에서 MAIN_N개.
    여러 테마에 함께 있는 종목의 거래대금은 테마 수로 나눠서 셈."""
    by = {r["t"]: r for r in rows}
    mem = {n: {str(t) for s in x["stages"] for t in s.get("us") or {}} for n, x in vc["themes"].items()}
    shared = Counter(t for m in mem.values() for t in m)
    box = []
    for n, m in mem.items():
        got = [by[t] for t in m if t in by and by[t].get("m1") is not None and by[t].get("w") is not None]
        if len(got) < 3:
            continue
        box.append({"n": n, "m1": sum(r["m1"] for r in got) / len(got), "w": sum(r["w"] for r in got) / len(got),
                    "dv": sum((r.get("dv20") or 0) / shared[r["t"]] for r in got)})
    if not box:
        return []

    def rank(k):  # 1등이 0
        return {x["n"]: i for i, x in enumerate(sorted(box, key=lambda x: -x[k]))}
    dv, m1, w, mid = rank("dv"), rank("m1"), rank("w"), median(x["m1"] for x in box)
    good = [x for x in box if x["m1"] > 0 and x["m1"] >= mid]
    good.sort(key=lambda x: dv[x["n"]] * 2 + m1[x["n"]] + w[x["n"]])
    return [{"n": x["n"], "m1": round(x["m1"], 1), "w": round(x["w"], 1), "dv": round(x["dv"]), "r": dv[x["n"]] + 1} for x in good[:MAIN_N]]


def build(vc: dict, frames: dict, rows=(), save=True) -> dict:
    """rows: 미국 종목 표(d["uni_rows"]). 대장주를 고를 때 시가총액을 씀."""
    hist = history(vc, frames, save=save)
    months = sorted({m for a in hist.values() for b in a.values() for m in b})[-SHOW_MONTHS:]
    kr = {}
    for t in tickers(vc, "kr"):
        if t in frames:
            m = metrics(frames[t])
            kr[t] = {k: round(m[k], 2) for k in PERIODS if m.get(k) is not None}
    caps = {r["t"]: r.get("c") for r in rows}
    fx = frames["KRW=X"]["Close"].dropna() if "KRW=X" in frames else []
    if len(fx):
        shares = _kr_shares(kr, save)
        for t, x in kr.items():
            if shares.get(t) and x.get("p"):
                x["c"] = round(shares[t] * x["p"])  # 원
                caps[t] = x["c"] / float(fx.iloc[-1])
    return {
        "names": {str(k): v for k, v in vc["names"].items()}, "kr": kr, "months": months, "main": main_themes(vc, rows),
        "themes": [{"n": name, "d": x["desc"], "s": [{
            "n": s["n"], "d": s["d"],
            "us": [[str(t), role] for t, role in (s.get("us") or {}).items()],
            "kr": [[t, *v] for t, v in (s.get("kr") or {}).items()],
            "m": [hist.get(name, {}).get(s["n"], {}).get(m) for m in months],
            "top": leader(s, caps),
        } for s in x["stages"]], "l": (vc.get("links") or {}).get(name) or []} for name, x in vc["themes"].items()],
    }
