"""옵션 분석 (야후파이낸스 옵션 체인).

계산하는 것
- 풋/콜 비율 (거래량·미결제약정)
- 맥스페인, 콜월(콜 미결제 최대 행사가), 풋월(풋 미결제 최대 행사가)
- ATM 내재변동성, 가장 가까운 만기까지의 예상 변동폭
- 감마 익스포저(GEX)와 감마 전환점(zero gamma)

주의: 야후 옵션 데이터는 무료라 지연되고, 미결제약정은 하루 한 번 갱신됩니다.
GEX는 '딜러가 콜은 팔고 풋은 샀다'는 단순 가정으로 계산한 추정치입니다.
"""
import math
import time
from datetime import date

import numpy as np
import pandas as pd
import yfinance as yf

RISK_FREE = 0.04
MAX_DAYS = 45      # GEX·미결제 집계에 쓸 만기 범위 (일)
MAX_EXPIRIES = 8


def _norm_pdf(x):
    return np.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def _gamma(S, K, iv, T):
    """블랙-숄즈 감마 (S는 숫자 또는 배열)."""
    S = np.asarray(S, dtype=float)
    d1 = (np.log(S / K) + (RISK_FREE + 0.5 * iv ** 2) * T) / (iv * np.sqrt(T))
    return _norm_pdf(d1) / (S * iv * np.sqrt(T))


def _chain(tk, exp, tries=3):
    last = None
    for i in range(tries):
        try:
            return tk.option_chain(exp)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(5 * (i + 1))
    raise last


def analyze(symbol: str, today: date | None = None, spot: float | None = None, max_expiries: int = MAX_EXPIRIES) -> dict:
    today = today or date.today()
    tk = yf.Ticker(symbol)
    if spot is None:
        spot = float(tk.history(period="5d")["Close"].dropna().iloc[-1])
    exps = []
    for e in tk.options:
        days = (date.fromisoformat(e) - today).days
        if 0 <= days <= MAX_DAYS:
            exps.append((e, days))
    exps = exps[:max_expiries]
    if not exps:
        raise RuntimeError("가까운 만기 옵션 없음")

    rows = []
    for e, days in exps:
        ch = _chain(tk, e)
        for kind, df in (("call", ch.calls), ("put", ch.puts)):
            d = df[["strike", "openInterest", "volume", "impliedVolatility", "bid", "ask", "lastPrice"]].copy()
            d["kind"], d["exp"], d["days"] = kind, e, days
            rows.append(d)
        time.sleep(1)
    df = pd.concat(rows, ignore_index=True)
    df[["openInterest", "volume"]] = df[["openInterest", "volume"]].fillna(0)
    df = df[(df["strike"] > spot * 0.7) & (df["strike"] < spot * 1.3)]

    # ── 가장 가까운 만기 (당일 만기 제외) ──
    near_exp, near_days = next(((e, d) for e, d in exps if d >= 1), exps[0])
    near = df[df["exp"] == near_exp]
    atm_k = near.iloc[(near["strike"] - spot).abs().argsort()]["strike"].iloc[0]
    atm = near[near["strike"] == atm_k]

    def mid(r):
        b, a = r["bid"], r["ask"]
        return (b + a) / 2 if b > 0 and a > 0 else r["lastPrice"]

    straddle = sum(mid(r) for _, r in atm.iterrows())
    ivs = atm["impliedVolatility"]
    atm_iv = float(ivs[(ivs > 0.01) & (ivs < 3)].mean()) if len(ivs) else float("nan")

    # 맥스페인 (가장 가까운 만기)
    strikes = np.sort(near["strike"].unique())
    c = near[near["kind"] == "call"].groupby("strike")["openInterest"].sum()
    p = near[near["kind"] == "put"].groupby("strike")["openInterest"].sum()
    pain = []
    for k in strikes:
        pain.append(float((c * np.maximum(0, k - c.index)).sum() + (p * np.maximum(0, p.index - k)).sum()))
    max_pain = float(strikes[int(np.argmin(pain))]) if len(strikes) else None

    # ── 전체(45일 이내) 집계 ──
    call = df[df["kind"] == "call"]
    put = df[df["kind"] == "put"]
    pc_vol = put["volume"].sum() / max(call["volume"].sum(), 1)
    pc_oi = put["openInterest"].sum() / max(call["openInterest"].sum(), 1)
    band = df[(df["strike"] > spot * 0.85) & (df["strike"] < spot * 1.15)]
    coi = band[band["kind"] == "call"].groupby("strike")["openInterest"].sum()
    poi = band[band["kind"] == "put"].groupby("strike")["openInterest"].sum()
    call_wall = float(coi.idxmax()) if len(coi) else None
    put_wall = float(poi.idxmax()) if len(poi) else None

    # ── 감마 익스포저 ──
    g = df[df["openInterest"] > 0].copy()
    fallback_iv = atm_iv if not math.isnan(atm_iv) else 0.2
    g["iv"] = g["impliedVolatility"].where((g["impliedVolatility"] > 0.01) & (g["impliedVolatility"] < 3), fallback_iv)
    g["T"] = np.maximum(g["days"], 0.5) / 365
    g["sign"] = np.where(g["kind"] == "call", 1.0, -1.0)
    K, IV, T, OI, SG = (g[x].values for x in ("strike", "iv", "T", "openInterest", "sign"))

    def total_gex(S):
        return float((SG * OI * 100 * _gamma(S, K, IV, T) * S * S * 0.01).sum())

    g["gex"] = SG * OI * 100 * _gamma(spot, K, IV, T) * spot * spot * 0.01
    by_strike = g.groupby("strike")["gex"].sum()
    gex_total = float(by_strike.sum())

    levels = np.linspace(spot * 0.9, spot * 1.1, 81)
    curve = [total_gex(s) for s in levels]
    flip = None
    for i in range(1, len(levels)):
        if curve[i - 1] * curve[i] < 0:
            cand = levels[i - 1] + (levels[i] - levels[i - 1]) * abs(curve[i - 1]) / (abs(curve[i - 1]) + abs(curve[i]))
            if flip is None or abs(cand - spot) < abs(flip - spot):
                flip = float(cand)

    # 차트용: 현재가 ±6% 행사가를 최대 24줄로 묶기
    lo, hi = spot * 0.94, spot * 1.06
    step = next(s for s in (1, 2, 2.5, 5, 10, 25, 50, 100) if (hi - lo) / s <= 24)

    def bucket(k):
        return round(round(k / step) * step, 2)

    gwin = by_strike[(by_strike.index > lo) & (by_strike.index < hi)]
    gb = gwin.groupby(gwin.index.map(bucket)).sum()
    gex_chart = [{"strike": float(k), "gex": float(v) / 1e6} for k, v in gb.items()]
    oi_win = band[(band["strike"] > lo) & (band["strike"] < hi)].copy()
    oi_win["b"] = oi_win["strike"].map(bucket)
    oi_c = oi_win[oi_win["kind"] == "call"].groupby("b")["openInterest"].sum()
    oi_p = oi_win[oi_win["kind"] == "put"].groupby("b")["openInterest"].sum()
    ks = sorted(set(oi_c.index) | set(oi_p.index))
    oi_chart = [{"strike": float(k), "call": float(oi_c.get(k, 0)), "put": float(oi_p.get(k, 0))} for k in ks]

    return {
        "symbol": symbol, "spot": spot, "near_exp": near_exp, "near_days": near_days,
        "expiries": [e for e, _ in exps],
        "pc_vol": float(pc_vol), "pc_oi": float(pc_oi),
        "max_pain": max_pain, "call_wall": call_wall, "put_wall": put_wall,
        "atm_iv": atm_iv * 100 if not math.isnan(atm_iv) else None,
        "exp_move": float(straddle), "exp_move_pct": float(straddle / spot * 100),
        "gex_total_b": gex_total / 1e9, "zero_gamma": flip,
        "total_oi": float(df["openInterest"].sum()), "total_vol": float(df["volume"].sum()),
        "call_vol": float(call["volume"].sum()), "put_vol": float(put["volume"].sum()),
        "call_oi": float(call["openInterest"].sum()), "put_oi": float(put["openInterest"].sum()),
        "gex_chart": gex_chart, "oi_chart": oi_chart, "step": step,
        "notes": interpret(spot, gex_total, flip, pc_oi, max_pain, call_wall, put_wall),
    }


def interpret(spot, gex, flip, pc_oi, max_pain, call_wall, put_wall) -> list[str]:
    """숫자를 읽는 법을 문장으로 정리 (매매 추천 아님)."""
    out = []
    if gex > 0:
        out.append("감마가 플러스예요. 딜러가 오르면 팔고 내리면 사는 쪽으로 헤지해서 변동성이 줄어드는 경향이 있어요.")
    else:
        out.append("감마가 마이너스예요. 딜러 헤지가 움직임을 키우는 쪽이라 급등락이 커지기 쉬운 구간이에요.")
    if flip:
        if spot > flip:
            out.append(f"감마 전환점: {flip:,.0f}. 현재가가 이 가격 위에 있어요. 아래로 깨지면 변동성이 커질 수 있어요.")
        else:
            out.append(f"감마 전환점: {flip:,.0f}. 현재가가 이 가격 아래에 있어요. 회복하면 변동성이 줄어드는 쪽으로 바뀔 수 있어요.")
    if call_wall and put_wall:
        out.append(f"위쪽 저항 후보 {call_wall:,.0f} (콜 미결제 최대), 아래쪽 지지 후보 {put_wall:,.0f} (풋 미결제 최대). 딜러 헤지 때문에 이런 가격대에서 주가가 자주 멈춰요.")
    if pc_oi >= 1.3:
        out.append(f"풋/콜 미결제 비율 {pc_oi:.2f}: 하락 대비(헤지)가 많은 상태예요.")
    elif pc_oi <= 0.7:
        out.append(f"풋/콜 미결제 비율 {pc_oi:.2f}: 콜 쏠림이 커서 낙관이 강한 상태예요.")
    if max_pain:
        out.append(f"맥스페인 {max_pain:,.0f} (가장 가까운 만기). 만기 직전 가격이 이쪽으로 끌리는 경우가 있지만 늘 맞지는 않아요.")
    return out
