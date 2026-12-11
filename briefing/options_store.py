"""옵션 자료를 종목별 파일(docs/options/티커.json)로 저장하고, 많은 종목을 며칠에 나눠 계산합니다.

- 핵심 종목(config의 options_symbols): 매일 계산, 만기 5개
- 확장 종목: 시가총액 큰 주식·주요 ETF·인기 종목 중 '가장 오래전에 계산한 것'부터 하루 ROTATE_PER_DAY개씩, 만기 3개
  → 며칠이면 수백 종목이 채워지고, 각 종목은 며칠마다 새로 계산돼요 (화면에 기준일 표시)
- 목록에 없는 종목은 GitHub Actions의 '옵션 즉시 계산'으로 바로 만들 수 있어요 (briefing/options_now.py)
"""
import json
from datetime import date

from . import options
from .util import PROBLEMS, ROOT, safe

OUT = ROOT / "docs" / "options"
ROTATE_PER_DAY = 80
EXT_MIN_CAP = 3e10


def compact(o: dict, asof: str) -> dict:
    ex = o.get("expiries", [])
    return {
        "spot": o["spot"], "gex_b": o["gex_total_b"], "zg": o.get("zero_gamma"), "call_wall": o.get("call_wall"),
        "put_wall": o.get("put_wall"), "max_pain": o.get("max_pain"), "near_exp": o["near_exp"], "em": o["exp_move"],
        "em_pct": o["exp_move_pct"], "iv": o.get("atm_iv"), "pc_oi": o["pc_oi"], "pc_vol": o["pc_vol"], "notes": o["notes"],
        "gex": [{"k": r["strike"], "g": round(r["gex"], 2)} for r in o["gex_chart"]],
        "oi": [{"k": r["strike"], "c": int(r["call"]), "p": int(r["put"])} for r in o["oi_chart"]],
        "exps": f"{ex[0][5:]}~{ex[-1][5:]} ({len(ex)}개)" if ex else "", "step": o.get("step", 1),
        "oi_total": o.get("total_oi", 0), "cv": o.get("call_vol", 0), "pv": o.get("put_vol", 0), "asof": asof,
    }


def _index_path():
    return OUT / "index.json"


def load_index(out_dir=None) -> dict:
    p = (out_dir or OUT) / "index.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    return {}


def save(sym: str, comp: dict, index: dict, out_dir=None):
    d = out_dir or OUT
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{sym}.json").write_text(json.dumps(comp, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    index[sym] = comp["asof"]
    (d / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def run(core: list[str], uni: dict, caps: dict, met: dict, ny_today: date) -> dict:
    """핵심 + 순환 계산. 반환: {티커: 원본 분석 결과} (오늘 계산한 것만)."""
    index = load_index()
    today = ny_today.isoformat()
    done = {}
    for sym in core:
        o = safe(f"{sym} 옵션", options.analyze, sym, ny_today, met.get(sym, {}).get("p"), 5)
        if o:
            done[sym] = o
            save(sym, compact(o, today), index)
    ext = [t for t in uni if t not in core and (uni[t].get("etf") or (caps.get(t) or 0) >= EXT_MIN_CAP
                                               or "EXTRA" in uni[t].get("g", []))]
    ext.sort(key=lambda t: (index.get(t, "0000"), -(caps.get(t) or 0)))
    fails = 0
    for sym in ext[:ROTATE_PER_DAY]:
        try:
            o = options.analyze(sym, ny_today, met.get(sym, {}).get("p"), 3)
            save(sym, compact(o, today), index)
            done[sym] = o
            fails = 0
        except Exception as e:  # noqa: BLE001
            fails += 1
            index.setdefault(sym, "0000")  # 옵션이 없는 종목은 뒤로 미룸
            if fails >= 8:
                PROBLEMS.append(f"옵션 순환 계산: 연속 실패로 중단 ({str(e)[:60]})")
                break
    return done
