"""개장 전 리포트와 장중 속보가 함께 쓰는 것: 매일 브리핑이 남겨 둔 작은 자료(state/lite.json)와 미국 장 시간 계산."""
import json
from datetime import datetime, time

from .calendar_events import EARLY_CLOSE, HOLIDAYS
from .util import ROOT

FILE = ROOT / "state" / "lite.json"


def save(d: dict) -> None:
    """종목: {티커: [이름, 종가, 20일 평균 거래대금, 시가총액]}, 일정: 오늘부터 앞으로 나올 것."""
    stocks = {r["t"]: [r["n"], r["p"], round(r.get("dv20") or 0), round(r.get("c") or 0)]
              for r in d.get("uni_rows", []) if not r.get("etf") and not r.get("dup") and r.get("p")}
    events = [e for e in d.get("events", []) if e["d"] >= (d.get("market_date") or "")]
    if stocks:
        FILE.write_text(json.dumps({"market_date": d.get("market_date"), "stocks": stocks, "events": events},
                                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"market_date": None, "stocks": {}, "events": []}


def session(now_ny: datetime):
    """그날 정규장의 (여는 시각, 닫는 시각). 쉬는 날이면 None."""
    d = now_ny.date().isoformat()
    if now_ny.weekday() >= 5 or d in HOLIDAYS:
        return None
    return (now_ny.replace(hour=9, minute=30, second=0, microsecond=0),
            datetime.combine(now_ny.date(), time(13 if d in EARLY_CLOSE else 16, 0), tzinfo=now_ny.tzinfo))
