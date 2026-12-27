"""'ETF 속 보기' 자료: ETF가 많이 담은 종목(상위 10개)과 업종 비중.

야후가 상위 10종목까지만 알려 줘서, 두 ETF의 겹침은 '적어도 이만큼'으로만 말할 수 있어요.
구성은 자주 바뀌지 않아서 state/etf_hold.json에 두고 7일마다 새로 받습니다 (하루 최대 MAX_DAY개).
레버리지·금·코인 ETF처럼 주식을 직접 담지 않는 상품은 종목이 비어 있는 것이 정상이에요.
"""
import json
import time
from datetime import date

import yfinance as yf
from yfinance.exceptions import YFDataException

from . import etf
from .util import ROOT

FILE = ROOT / "state" / "etf_hold.json"
DAYS, MAX_DAY = 7, 100
SECT = {"technology": "기술", "communication_services": "커뮤니케이션", "consumer_cyclical": "경기소비재", "financial_services": "금융",
        "healthcare": "헬스케어", "industrials": "산업재", "energy": "에너지", "basic_materials": "소재", "utilities": "유틸리티",
        "realestate": "부동산", "consumer_defensive": "필수소비재"}


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def shown(c: dict) -> dict:
    """화면에 보낼 것 (ETF가 아닌 종목은 뺌)."""
    return {t: x for t, x in c.items() if not x.get("no")}


def fetch(t: str) -> dict:
    f = yf.Ticker(t).funds_data
    top = f.top_holdings
    h = []
    for sym, r in top.iterrows():
        w = float(r["Holding Percent"]) * 100
        if w > 0:
            h.append([str(sym or "").strip(), str(r["Name"]).strip(), round(w, 2)])
    s = {SECT[k]: round(float(v) * 100, 1) for k, v in (f.sector_weightings or {}).items() if k in SECT and v and v > 0}
    return {"h": h, "s": s}


def refresh(cfg: dict, uni: dict, today: date) -> dict:
    """오래된 것부터 새로 받음. 못 받은 ETF는 지난 자료를 그대로 씀."""
    c = load()
    want = [t for t in etf.names(cfg) if (uni.get(t) or {}).get("etf", True)]

    def age(t):
        try:
            return (today - date.fromisoformat(c[t]["d"])).days
        except (KeyError, ValueError):
            return 9999
    due = sorted((t for t in want if age(t) >= DAYS), key=lambda t: -age(t))[:MAX_DAY]
    bad, err = [], None
    for t in due:
        try:
            x = fetch(t)
            if not x["h"] and (c.get(t) or {}).get("h"):  # 잠깐 비어서 온 것으로 보고 지난 자료를 지킴
                bad.append(t)
                continue
            c[t] = {"d": today.isoformat(), **x}
        except YFDataException:  # 목록에 섞인 개별 주식(TSM 등)은 ETF 구성이 없음 → 7일 뒤에나 다시 확인
            if not (c.get(t) or {}).get("h"):
                c[t] = {"d": today.isoformat(), "no": 1}
        except Exception as ex:  # noqa: BLE001
            bad.append(t)
            err = ex
        time.sleep(0.3)
    c = {t: c[t] for t in want if t in c}
    FILE.write_text(json.dumps(c, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if bad:
        print("[ETF 구성] 못 받음:", ", ".join(bad))
    if due and len(bad) == len(due) and err:
        raise RuntimeError(f"ETF 구성을 하나도 못 받음: {err}")
    return shown(c)
