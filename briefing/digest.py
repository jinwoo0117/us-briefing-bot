"""숫자로 만든 하루 증시 요약 (AI가 없어도 항상 나오는 부분)."""


def _p(v):
    return f"{v:+.2f}%" if v is not None else "-"


def build(d: dict) -> list[str]:
    out = []
    us = {q["ticker"]: q for q in d.get("us", [])}
    names = [("^GSPC", "S&P500"), ("^IXIC", "나스닥"), ("^DJI", "다우"), ("^RUT", "러셀2000")]
    idx = [f"{n} {_p(us[t]['chg_pct'])}" for t, n in names if t in us]
    if idx:
        out.append("지수: " + ", ".join(idx))
    rows = [r for r in d.get("uni_rows", []) if "SPY" in r.get("g", []) and r.get("ch") is not None]
    if rows:
        up, down = sum(1 for r in rows if r["ch"] > 0), sum(1 for r in rows if r["ch"] < 0)
        out.append(f"S&P500 구성종목 {len(rows)}개 중 {up}개 상승, {down}개 하락"
                   + (" (상승 종목이 많은 고른 장)" if up > len(rows) * 0.65 else " (하락 종목이 많은 약한 장)" if up < len(rows) * 0.35 else ""))
    secs = sorted(d.get("sectors", []), key=lambda s: -s["chg_pct"])
    if secs:
        out.append(f"강한 섹터: {', '.join(s['name'] + ' ' + _p(s['chg_pct']) for s in secs[:2])} / "
                   f"약한 섹터: {', '.join(s['name'] + ' ' + _p(s['chg_pct']) for s in secs[-2:])}")
    big = [r for r in d.get("uni_rows", []) if not r.get("etf") and (r.get("c") or 0) > 5e10 and r.get("ch") is not None]
    if big:
        big.sort(key=lambda r: r["ch"])
        out.append("대형주 상승 상위: " + ", ".join(f"{r['t']} {_p(r['ch'])}" for r in big[-3:][::-1]))
        out.append("대형주 하락 상위: " + ", ".join(f"{r['t']} {_p(r['ch'])}" for r in big[:3]))
    stocks = [r for r in d.get("uni_rows", []) if not r.get("etf") and r.get("dv")]
    if stocks:
        top = max(stocks, key=lambda r: r["dv"])
        out.append(f"거래대금 1위: {top['t']} ${top['dv'] / 1e9:,.1f}B ({_p(top['ch'])})")
    mq = {q["ticker"]: q for q in d.get("macro_q", [])}
    bits = []
    for t, n in (("^TNX", "10년물"), ("^TYX", "30년물")):
        if t in mq:
            q = mq[t]
            prev = q["price"] / (1 + q["chg_pct"] / 100)
            bits.append(f"{n} {q['price']:.2f}% ({(q['price'] - prev) * 100:+.0f}bp)")
    for t, n in (("DX-Y.NYB", "달러"), ("CL=F", "유가"), ("GC=F", "금")):
        if t in mq:
            bits.append(f"{n} {_p(mq[t]['chg_pct'])}")
    if d.get("vix"):
        bits.append(f"VIX {d['vix']['price']:.1f}")
    if bits:
        out.append("금리·달러·원자재: " + ", ".join(bits))
    sc = d.get("screens") or {}
    if sc.get("newhigh") is not None:
        out.append(f"52주 신고가 돌파 {len(sc.get('newhigh', []))}개 종목, 거래량 급증 상승 {len(sc.get('volume', []))}개 종목")
    return out
