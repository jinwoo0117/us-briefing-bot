"""미국 증시가 비싼지: S&P500 PER과 실러 PER(CAPE)을 과거와 비교.

자료: 로버트 실러 교수 공개 자료를 매달 옮겨 두는 GitHub datasets/s-and-p-500 (공개 이용 PDDL). 1871년부터 월간.
이익은 몇 달 늦게 나와서 '지금 PER' = 어제 지수 ÷ 가장 최근에 확정된 1년 이익. 실러 PER은 자료의 마지막 값을 지수 변화만큼 고침.
받은 결과는 state/valuation.json에 두고, 못 받으면 저장한 자료에 어제 지수만 새로 넣어 씀.
"""
import csv
import io
import json
from datetime import date

from .util import ROOT, http_get

URL = "https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv"
FILE = ROOT / "state" / "valuation.json"


def parse(text: str) -> dict:
    f = lambda v: float(v) if v not in ("", None) else None  # noqa: E731
    per, cape, eps, px = [], [], None, None
    for r in csv.DictReader(io.StringIO(text)):
        ym, p, ea, c = r["Date"][:7], f(r["SP500"]), f(r["Earnings"]), f(r["PE10"])
        if p and ea and ea > 0:
            per.append([ym, round(p / ea, 2)])
            eps = [ym, round(ea, 2)]
        if p and c:
            cape.append([ym, round(c, 2)])
            px = [ym, p]
    if len(cape) < 1500 or not eps or not 5 < cape[-1][1] < 100:
        raise RuntimeError("실러 PER 자료 모양이 바뀌었어요")
    return {"per": per, "cape": cape, "eps": eps, "px": px}


def _stat(hist, now) -> dict:
    vs = [v for _, v in hist]
    r = sorted(v for ym, v in hist if ym >= "1990")
    top = max(hist, key=lambda x: x[1])
    return {"now": round(now, 1), "avg": round(sum(vs) / len(vs), 1), "mid90": round(r[len(r) // 2], 1),
            "pct": round(sum(v < now for v in vs) / len(vs) * 100), "top": top, "from": hist[0][0]}


def board(raw: dict, spx: float | None, today: date) -> dict:
    spx = spx or raw["px"][1]
    y, m = map(int, raw["px"][0].split("-"))
    if (today.year - y) * 12 + today.month - m > 4:
        raise RuntimeError(f"실러 PER 자료가 {raw['px'][0]}에서 멈춰 있어요")
    per_now, cape_now = spx / raw["eps"][1], raw["cape"][-1][1] * spx / raw["px"][1]
    line = [x for i, x in enumerate(raw["cape"][:-1]) if i % 3 == 0]  # 화면 선은 석 달에 한 점
    top = max(raw["cape"], key=lambda x: x[1])
    line = sorted({tuple(x) for x in line + [top]} | {(today.isoformat()[:7], round(cape_now, 1))})
    return {"spx": round(spx, 2), "eps": raw["eps"], "per": _stat(raw["per"], per_now), "cape": _stat(raw["cape"], cape_now), "line": line}


def fetch(spx: float | None, today: date) -> dict:
    try:
        raw = parse(http_get(URL).text)
        FILE.write_text(json.dumps(raw, separators=(",", ":")), encoding="utf-8")
    except Exception:  # noqa: BLE001
        if not FILE.exists():
            raise
        raw = json.loads(FILE.read_text(encoding="utf-8"))
    return board(raw, spx, today)
