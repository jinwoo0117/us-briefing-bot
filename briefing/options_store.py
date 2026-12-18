"""옵션 자료를 종목별 파일(docs/options/티커.json)로 저장하고, 많은 종목을 며칠에 나눠 계산합니다.

- 핵심 종목(config의 options_symbols): 매일 계산, 만기 5개
- 확장 종목: 시가총액 큰 주식·주요 ETF·인기 종목 중 '가장 오래전에 계산한 것'부터 하루 ROTATE_PER_DAY개씩, 만기 3개
  → 며칠이면 수백 종목이 채워지고, 각 종목은 며칠마다 새로 계산돼요 (화면에 기준일 표시)
- 목록에 없는 종목은 GitHub Actions의 '옵션 즉시 계산'으로 바로 만들 수 있어요 (briefing/options_now.py)
  → 한 번 만들면 docs/options/index.json에 등록되고, 그다음부터는 확장 종목과 함께 자동으로 갱신돼요
"""
import json
from datetime import date

from . import options
from .util import PROBLEMS, ROOT, safe

OUT = ROOT / "docs" / "options"
ROTATE_PER_DAY = 80
EXT_MIN_CAP = 3e10
TRIED = ROOT / "state" / "options_tried.json"  # 계산에 실패한 종목: 마지막으로 시도한 날
IV_FILE = ROOT / "state" / "iv_hist.json"  # 종목별 ATM 내재변동성 기록 {티커: {날짜: IV}} → IV 순위 계산
IV_MIN_DAYS = 20  # 기록이 이만큼 쌓여야 IV 순위를 보여 줌
_IV = None


def _iv_hist() -> dict:
    global _IV
    if _IV is None:
        try:
            _IV = json.loads(IV_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _IV = {}
    return _IV


def iv_rank(sym: str, iv, day: str) -> dict:
    """오늘 IV를 기록하고, 최근 1년 기록 안에서 IV 순위(최저~최고 사이 위치)와 IV 퍼센타일(오늘보다 낮았던 날 비율)."""
    if not iv:
        return {}
    h = _iv_hist().setdefault(sym, {})
    h[day] = round(float(iv), 2)
    keep = sorted(h)[-252:]
    _IV[sym] = h = {k: h[k] for k in keep}
    IV_FILE.parent.mkdir(parents=True, exist_ok=True)
    IV_FILE.write_text(json.dumps(_IV, separators=(",", ":")), encoding="utf-8")
    vals = list(h.values())
    out = {"iv_n": len(vals)}
    if len(vals) >= IV_MIN_DAYS:
        lo, hi = min(vals), max(vals)
        out["iv_rank"] = round((iv - lo) / (hi - lo) * 100) if hi > lo else 50
        out["iv_pct"] = round(sum(1 for v in vals[:-1] if v < iv) / (len(vals) - 1) * 100)
        out["iv_lo"], out["iv_hi"] = lo, hi
    return out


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
    if out_dir is None:  # 데모가 아닐 때만 기록
        comp.update(iv_rank(sym, comp.get("iv"), comp["asof"]))
    (d / f"{sym}.json").write_text(json.dumps(comp, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    index[sym] = comp["asof"]
    (d / "index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return comp


IVR_KEYS = ("iv_n", "iv_rank", "iv_pct", "iv_lo", "iv_hi")


def candidates(core: list[str], uni: dict, caps: dict, index: dict, tried: dict) -> list[str]:
    """순환 계산 순서: 오래된 것부터. 실패한 종목은 시도한 날을 기준으로 줄을 서서 맨 앞을 막지 않음."""
    ext = {t for t in uni if uni[t].get("etf") or (caps.get(t) or 0) >= EXT_MIN_CAP or "EXTRA" in uni[t].get("g", [])}
    ext |= set(index)  # '옵션 즉시 계산'으로 한 번이라도 등록된 종목
    return sorted(ext - set(core), key=lambda t: (max(index.get(t, "0000"), tried.get(t, "0000")), -(caps.get(t) or 0), t))


def run(core: list[str], uni: dict, caps: dict, met: dict, ny_today: date) -> dict:
    """핵심 + 순환 계산. 반환: {티커: 원본 분석 결과} (오늘 계산한 것만)."""
    index = load_index()
    today = ny_today.isoformat()
    done = {}
    for sym in core:
        o = safe(f"{sym} 옵션", options.analyze, sym, ny_today, met.get(sym, {}).get("p"), 5)
        if o:
            comp = save(sym, compact(o, today), index)
            o["ivr"] = {k: comp[k] for k in IVR_KEYS if k in comp}
            done[sym] = o
    try:
        tried = json.loads(TRIED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        tried = {}
    ext = candidates(core, uni, caps, index, tried)
    fails = 0
    for sym in ext[:ROTATE_PER_DAY]:
        try:
            o = options.analyze(sym, ny_today, met.get(sym, {}).get("p"), 3)
            comp = save(sym, compact(o, today), index)
            o["ivr"] = {k: comp[k] for k in IVR_KEYS if k in comp}
            done[sym] = o
            tried.pop(sym, None)
            fails = 0
        except Exception as e:  # noqa: BLE001
            fails += 1
            tried[sym] = today  # 옵션이 없는 종목은 뒤로 미룸
            if fails >= 8:
                PROBLEMS.append(f"옵션 순환 계산: 연속 실패로 중단 ({str(e)[:60]})")
                break
    TRIED.write_text(json.dumps(tried, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return done
