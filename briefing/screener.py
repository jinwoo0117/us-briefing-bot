"""종목발굴: 정해진 조건에 맞는 종목을 매일 골라 줍니다 (매매 추천 아님).

조건은 모두 마지막 거래일 일봉 기준이고, 하루 평균 거래대금 2천만 달러 이상인 주식만 봅니다
(거래가 너무 적은 종목은 신호가 쉽게 왜곡되기 때문).
"""

MIN_DV = 20e6

SCREENS = [
    ("volume", "거래량 급증 + 상승", "평소(20일 평균)보다 거래량이 2배 넘게 터지면서 2% 넘게 오른 종목. 큰 자금이 들어왔을 가능성이 있어요."),
    ("newhigh", "52주 신고가 돌파", "지난 1년 최고가를 오늘 종가로 넘어선 종목. 위에 팔려는 물량(매물)이 없어 추세가 이어지기 쉬운 자리예요."),
    ("nearhigh", "신고가 근접", "52주 최고가의 2% 이내에 있고 50일선 위에 있는 종목. 돌파를 앞둔 후보예요."),
    ("golden", "골든크로스", "최근 5거래일 안에 50일선이 200일선을 위로 뚫은 종목. 중장기 추세 전환 신호로 많이 봐요."),
    ("ma200", "200일선 돌파", "최근 3거래일 안에 종가가 200일선 위로 올라선 종목. 장기 하락 추세에서 벗어나는 시도예요."),
    ("pullback", "상승추세 눌림목", "50일선이 200일선 위(상승 추세)인데, 오늘 저가가 20일선 근처까지 내려왔다가 20일선 위에서 마감한 종목."),
    ("oversold", "과매도 반등", "RSI가 30 아래(과매도)였다가 오늘 올라서기 시작한 종목. 낙폭이 컸던 종목의 반등 후보예요."),
    ("gap", "갭상승 유지", "시가가 전날 종가보다 3% 넘게 높게 출발하고, 종가가 시가보다 높게 끝난 종목. 호재에 매수세가 이어진 모습이에요."),
    ("strength", "상대강도 상위", "200일선 위에 있으면서 최근 3개월 수익률이 가장 높은 종목 20개. 시장을 이끄는 주도주 후보예요."),
    ("insider", "임원 함께 매수", "최근 2일 안에 같은 회사 임원 여러 명이 큰 금액으로 자사주를 산 종목이에요."),
]


def _row(t, u, m, why):
    return {"t": t, "n": u["n"], "s": u["s"], "p": m["p"], "ch": m["ch"], "dv": m["dv"], "why": why}


def run(uni: dict, met: dict, insider_buys: list) -> dict:
    res = {k: [] for k, _, _ in SCREENS}
    stocks = [(t, uni[t], met[t]) for t in met if t in uni and not uni[t].get("etf")]
    liquid = [(t, u, m) for t, u, m in stocks if (m.get("dv20") or 0) >= MIN_DV and m.get("ch") is not None]
    for t, u, m in liquid:
        p = m["p"]
        if (m.get("vr") or 0) >= 2 and m["ch"] >= 2:
            res["volume"].append((m["vr"], _row(t, u, m, f"거래량 {m['vr']:.1f}배, {m['ch']:+.1f}%")))
        if m.get("hi52") and p > m["hi52"]:
            res["newhigh"].append((m["dv"], _row(t, u, m, f"이전 고점 {m['hi52']:,.2f} 돌파")))
        elif m.get("hi52") and p >= m["hi52"] * 0.98 and m.get("ma50") and p > m["ma50"]:
            res["nearhigh"].append((p / m["hi52"], _row(t, u, m, f"고점까지 {(m['hi52'] / p - 1) * 100:.1f}%")))
        if m.get("ma50") and m.get("ma200") and m["ma50"] > m["ma200"] and m["ma50_5"] <= m["ma200_5"]:
            res["golden"].append((m["dv"], _row(t, u, m, "50일선이 200일선 위로")))
        if m.get("ma200") and p > m["ma200"] and m.get("c_3") and m["c_3"] <= m["ma200_5"]:
            res["ma200"].append((m["dv"], _row(t, u, m, f"200일선 {m['ma200']:,.2f} 위로")))
        if (m.get("ma20") and m.get("ma50") and m.get("ma200") and m["ma50"] > m["ma200"] and p > m["ma50"]
                and m.get("l") and m["l"] <= m["ma20"] * 1.01 and p > m["ma20"]):
            res["pullback"].append((m["dv"], _row(t, u, m, f"20일선 {m['ma20']:,.2f}에서 지지")))
        if m.get("rsi_prev") is not None and m["rsi_prev"] < 30 and m["rsi"] > m["rsi_prev"] and m["ch"] > 0:
            res["oversold"].append((-m["rsi_prev"], _row(t, u, m, f"RSI {m['rsi_prev']:.0f} → {m['rsi']:.0f}")))
        if m.get("gap") is not None and m["gap"] >= 3 and p > m.get("o", p):
            res["gap"].append((m["gap"], _row(t, u, m, f"갭 {m['gap']:+.1f}%")))
    strong = [(m["m3"], t, u, m) for t, u, m in liquid if m.get("ma200") and m["p"] > m["ma200"] and m.get("m3") is not None]
    for r3, t, u, m in sorted(strong, key=lambda x: -x[0])[:20]:
        res["strength"].append((r3, _row(t, u, m, f"3개월 {r3:+.1f}%")))
    seen = set()
    for b in insider_buys:
        if b.get("cluster") and b["ticker"] not in seen:
            seen.add(b["ticker"])
            m = met.get(b["ticker"])
            u = uni.get(b["ticker"], {"n": b.get("company", ""), "s": ""})
            row = {"t": b["ticker"], "n": u["n"] or b.get("company", ""), "s": u.get("s", ""),
                   "p": m["p"] if m else None, "ch": m["ch"] if m else None, "dv": m["dv"] if m else None,
                   "why": f"임원 여러 명 매수, 최대 {b['value'].replace('+', '')}"}
            res["insider"].append((0, row))
    return {k: [r for _, r in sorted(v, key=lambda x: -x[0])[:25]] for k, v in res.items()}
