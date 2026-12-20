"""실적 발표 전 '옵션이 예상한 움직임'과 발표 뒤 실제 움직임 비교.

- 앞으로 7일 안에 실적을 발표하는 큰 회사(시가총액 큰 순서로 최대 MAX_PER_DAY곳)의 옵션을 받아,
  발표 직후 첫 만기의 ATM 스트래들(같은 행사가 콜 + 풋 가격) ÷ 주가 = 예상 변동폭(±%)을 계산해요.
- 발표 전까지 매일 새로 계산하고, 마지막 값(발표 직전)을 state/earn_moves.json에 남겨요.
- 발표가 끝나면 estimates.reaction이 계산한 실제 주가 반응(rx)과 나란히 보여 줘요.
"""
import json
import time
from datetime import date, timedelta

import yfinance as yf

from .util import ROOT

FILE = ROOT / "state" / "earn_moves.json"
MAX_PER_DAY = 40
MIN_CAP = 1e10
KEEP_DAYS = 120


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _straddle(t: str, target: str, spot: float | None) -> dict | None:
    tk = yf.Ticker(t)
    exps = [x for x in (tk.options or []) if x >= target]
    if not exps:
        return None
    exp = exps[0]
    if (date.fromisoformat(exp) - date.fromisoformat(target)).days > 10:
        return None  # 주간 만기가 없어 한참 뒤 만기뿐이면 실적 효과만 보기 어려워 뺌
    ch = tk.option_chain(exp)
    if not spot:
        h = tk.history(period="5d")
        spot = float(h["Close"].iloc[-1]) if len(h) else None
    if not spot:
        return None
    calls, puts = ch.calls, ch.puts
    if calls.empty or puts.empty:
        return None
    k = calls.iloc[(calls["strike"] - spot).abs().argsort()]["strike"].iloc[0]

    def mid(df):
        r = df[df["strike"] == k]
        if r.empty:
            return None
        r = r.iloc[0]
        b, a = float(r["bid"] or 0), float(r["ask"] or 0)
        return (b + a) / 2 if b > 0 and a > 0 else float(r["lastPrice"] or 0) or None

    c, p = mid(calls), mid(puts)
    if not c or not p:
        return None
    return {"em": round((c + p) / spot * 100, 2), "exp": exp, "spot": round(spot, 2), "k": float(k)}


def refresh(season: dict, caps: dict, spots: dict, today: date) -> dict:
    """다가오는 실적 회사의 예상 변동폭을 계산해 기록에 합침. 반환: 전체 기록 {티커: {d, when, em, exp, spot, asof}}."""
    rec = load()
    end = (today + timedelta(days=7)).isoformat()
    todo = []
    for t, v in (season or {}).items():
        nx = v.get("next")
        if nx and today.isoformat() <= nx["d"] <= end and (caps.get(t) or 0) >= MIN_CAP:
            todo.append((-(caps.get(t) or 0), t, nx))
    for _, t, nx in sorted(todo)[:MAX_PER_DAY]:
        # 장 전 발표면 그날 움직이고, 장 후(또는 모름)면 다음 날 움직임 → 그날 이후 첫 만기
        tgt = date.fromisoformat(nx["d"])
        if nx.get("when") != "장 전":
            tgt += timedelta(days=1)
        try:
            s = _straddle(t, tgt.isoformat(), spots.get(t))
        except Exception:  # noqa: BLE001
            s = None
        if s:
            rec[t + "|" + nx["d"]] = {"t": t, "d": nx["d"], "when": nx.get("when") or "", **s, "asof": today.isoformat()}
        time.sleep(0.5)
    cut = (today - timedelta(days=KEEP_DAYS)).isoformat()
    rec = {k: v for k, v in rec.items() if v["d"] >= cut}
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(rec, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return rec


def board(rec: dict, season: dict, today: str) -> dict:
    """화면용: 다가오는 것(up)과 발표가 끝나 실제 움직임이 있는 것(done). 지난 발표 반응(last_rx)도 붙임."""
    up, done = [], []
    for v in rec.values():
        s = (season or {}).get(v["t"]) or {}
        la = s.get("last") or {}
        if v["d"] > today or (v["d"] == today and v.get("when") != "장 전"):
            prev_rx = la.get("rx") if la.get("d") != v["d"] else None
            up.append({**v, "last_rx": prev_rx})
        elif la.get("d") == v["d"] and la.get("rx") is not None:
            done.append({**v, "rx": la["rx"], "sp": la.get("sp")})
    up.sort(key=lambda x: (x["d"], -x["em"]))
    done.sort(key=lambda x: x["d"], reverse=True)
    return {"up": up, "done": done[:40]}
