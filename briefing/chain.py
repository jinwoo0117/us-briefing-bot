"""테마 사전: valuechain.yaml(테마 → 밸류체인 단계 → 종목)을 읽어 화면 자료로 만들고, 단계별 월간 수익률을 쌓음."""
import json

import pandas as pd

from .prices import metrics
from .util import ROOT

HIST = ROOT / "state" / "chain_hist.json"  # {테마: {단계: {"2026-12": 수익률}}}
SHOW_MONTHS = 12
PERIODS = ("p", "ch", "w", "m1", "m3", "ytd")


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
    """단계마다 미국 종목의 월간 수익률을 똑같은 비중으로 평균. 1년보다 오래된 달은 저장해 둔 값을 그대로 둠."""
    try:
        old = json.loads(path.read_text(encoding="utf-8")) if save else {}
    except (OSError, ValueError):
        old = {}
    mon = monthly(frames, tickers(vc))
    for name, x in vc["themes"].items():
        for s in x["stages"]:
            box = old.setdefault(name, {}).setdefault(s["n"], {})
            got = [mon[str(t)] for t in s.get("us") or {} if str(t) in mon]
            for m in sorted({k for g in got for k in g}):
                v = [g[m] for g in got if m in g]
                box[m] = round(sum(v) / len(v), 1)
    if save and mon:
        path.write_text(json.dumps(old, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    return old


def build(vc: dict, frames: dict, save=True) -> dict:
    hist = history(vc, frames, save=save)
    months = sorted({m for a in hist.values() for b in a.values() for m in b})[-SHOW_MONTHS:]
    kr = {}
    for t in tickers(vc, "kr"):
        if t in frames:
            m = metrics(frames[t])
            kr[t] = {k: round(m[k], 2) for k in PERIODS if m.get(k) is not None}
    return {
        "names": {str(k): v for k, v in vc["names"].items()}, "kr": kr, "months": months,
        "themes": [{"n": name, "d": x["desc"], "s": [{
            "n": s["n"], "d": s["d"],
            "us": [[str(t), role] for t, role in (s.get("us") or {}).items()],
            "kr": [[t, *v] for t, v in (s.get("kr") or {}).items()],
            "m": [hist.get(name, {}).get(s["n"], {}).get(m) for m in months],
        } for s in x["stages"]]} for name, x in vc["themes"].items()],
    }
