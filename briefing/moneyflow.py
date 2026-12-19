"""머니플로우(자금 흐름) 추정.

공짜로 구할 수 있는 실제 펀드 자금 유출입 자료가 없어서, 아래 세 가지로 '어디에 돈이 몰렸나'를 추정합니다.
1) 섹터 자금 흐름: 종목별로 오른 날의 거래대금은 +, 내린 날은 -로 더한 값 (1일·5일)
2) 레버리지 ETF 심리: 상승 베팅(TQQQ·SOXL)과 하락 베팅(SQQQ·SOXS) 거래대금 비교
3) 옵션 쏠림: 종목별 콜·풋 거래량 비교 (미리 계산한 옵션 종목 안에서)
"""

PAIRS = [("TQQQ", "SQQQ", "나스닥100 3배"), ("SOXL", "SOXS", "반도체 3배"), ("TSLL", None, "테슬라 2배"), ("NVDL", None, "엔비디아 2배")]


def sector_flows(rows: list[dict]) -> list[dict]:
    agg = {}
    for r in rows:
        if r.get("etf") or r.get("f1") is None:
            continue
        a = agg.setdefault(r["s"] or "기타", {"s": r["s"] or "기타", "f1": 0.0, "f5": 0.0, "dv": 0.0, "n": 0, "up": 0})
        a["f1"] += r["f1"]
        a["f5"] += r.get("f5") or 0
        a["dv"] += r.get("dv") or 0
        a["n"] += 1
        a["up"] += 1 if (r.get("ch") or 0) > 0 else 0
    return sorted(agg.values(), key=lambda x: -x["f1"])


def leveraged_sentiment(rows: list[dict]) -> list[dict]:
    by = {r["t"]: r for r in rows}
    out = []
    for long_t, short_t, label in PAIRS:
        L, S = by.get(long_t), by.get(short_t) if short_t else None
        if not L:
            continue
        item = {"label": label, "long": long_t, "long_dv": L.get("dv"), "long_ch": L.get("ch"),
                "long_vs": (L["dv"] / L["dv20"]) if L.get("dv") and L.get("dv20") else None}
        if S:
            item.update(short=short_t, short_dv=S.get("dv"), short_ch=S.get("ch"),
                        long_share=L["dv"] / (L["dv"] + S["dv"]) * 100 if L.get("dv") and S.get("dv") else None)
        out.append(item)
    return out


def option_flows(opts: dict) -> list[dict]:
    out = []
    for s, o in opts.items():
        cv, pv = o.get("call_vol") or 0, o.get("put_vol") or 0
        if cv + pv < 1000:
            continue
        out.append({"t": s, "cv": cv, "pv": pv, "call_share": cv / (cv + pv) * 100,
                    "vol_oi": (cv + pv) / max(o.get("total_oi") or 1, 1)})
    return sorted(out, key=lambda x: -(x["cv"] + x["pv"]))


# ── '돈의 흐름' 한눈에 보기 카드 (시장 탭) ──
def _dv(df):
    return (df["Close"] * df["Volume"]).fillna(0)


def summary(frames: dict, themes: list | None) -> dict:
    """시장 필터(20일선 대비), 돈의 양(거래량 ÷ 20일 평균), 돈의 방향(상위 테마), 레버리지 ETF 상승 베팅 비중(오늘과 20일 평균)."""
    out = {"idx": [], "lev": [], "dir": []}
    for t, nm in (("^IXIC", "나스닥"), ("^GSPC", "S&P500")):
        df = frames.get(t)
        if df is None or len(df) < 21:
            continue
        c = df["Close"]
        it = {"n": nm, "gap": round(float(c.iloc[-1] / c.iloc[-20:].mean() - 1) * 100, 2)}
        if "Volume" in df:
            avg = float(df["Volume"].iloc[-21:-1].mean())
            if avg > 0 and df["Volume"].iloc[-1] > 0:
                it["vr"] = round(float(df["Volume"].iloc[-1]) / avg, 2)
        out["idx"].append(it)
    for L, S, nm in (("SOXL", "SOXS", "반도체"), ("TQQQ", "SQQQ", "나스닥")):
        a, b = frames.get(L), frames.get(S)
        if a is None or b is None or "Volume" not in a or "Volume" not in b:
            continue
        da, db = _dv(a).align(_dv(b), join="inner")
        tot = da + db
        sh = (da / tot.where(tot > 0)).dropna()
        if len(sh) < 2:
            continue
        out["lev"].append({"n": nm, "L": L, "S": S, "ldv": float(da.iloc[-1]), "sdv": float(db.iloc[-1]),
                           "sh": round(float(sh.iloc[-1]) * 100, 1), "avg": round(float(sh.iloc[-21:-1].mean()) * 100, 1)})
    ths = sorted((x for x in themes or [] if x.get("ch") is not None), key=lambda x: -x["ch"])[:3]
    out["dir"] = [{"n": x["name"], "ch": x["ch"], "t": (x.get("best") or x.get("lead") or {}).get("t")} for x in ths]
    return out


def hot_sectors(rows: list[dict], min_ch=5.0, min_p=5.0, min_cap=3e8) -> list[dict]:
    """+5% 이상 오른 종목(주가 $5 이상, 시총 $3억 이상)의 거래대금을 업종(섹터)별로 더한 순서."""
    agg = {}
    for r in rows:
        if r.get("etf") or r.get("dup") or (r.get("ch") or 0) < min_ch or (r.get("p") or 0) < min_p or (r.get("c") or 0) < min_cap:
            continue
        a = agg.setdefault(r.get("s") or "기타", {"s": r.get("s") or "기타", "dv": 0.0, "l": []})
        a["dv"] += r.get("dv") or 0
        a["l"].append({"t": r["t"], "ch": round(r["ch"], 1), "dv": r.get("dv") or 0})
    for a in agg.values():
        a["n"] = len(a["l"])
        a["l"] = [{"t": x["t"], "ch": x["ch"]} for x in sorted(a["l"], key=lambda x: -x["dv"])[:8]]
    return sorted(agg.values(), key=lambda a: -a["dv"])
