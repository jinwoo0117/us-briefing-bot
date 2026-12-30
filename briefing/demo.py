"""화면 확인용 가짜 데이터. 숫자는 모두 무작위로 만든 것이며 실제 시장과 관계없습니다."""
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import numpy as np
import pandas as pd

from . import econ_detail, releases, fedwatch, valuation, chain, dividends, etf_hold, reddit, seohak, breaking, calendar_events, digest, etf, macro, market, moneyflow, options, prices, screener, themes

SECTORS = ["기술", "커뮤니케이션", "경기소비재", "금융", "헬스케어", "산업재", "에너지", "소재", "유틸리티", "부동산", "필수소비재"]


class _FakeTicker:
    """옵션 화면 확인용 가짜 옵션 체인."""
    def __init__(self, spot, seed):
        self.spot, self.rng = spot, np.random.default_rng(seed)
        base = date(2026, 12, 11)
        self.options = [(base + timedelta(days=d)).isoformat() for d in (1, 4, 7, 14, 21, 35, 63)]

    def history(self, period="5d"):
        return pd.DataFrame({"Close": [self.spot]})

    def option_chain(self, exp):
        S, r = self.spot, self.rng
        step = 5 if S > 300 else (2.5 if S > 100 else 1)
        ks = np.round(np.arange(S * 0.8, S * 1.2, step) / step) * step

        def side(kind):
            center = S * (1.03 if kind == "call" else 0.96)
            oi = (r.lognormal(8, 0.6, len(ks)) * np.exp(-((ks - center) / (S * 0.05)) ** 2)).round()
            oi[np.argmin(abs(ks - center))] *= 3
            iv = 0.16 + 0.4 * np.abs(ks / S - 1) + (0.05 * (ks < S) if kind == "put" else 0)
            intrinsic = np.maximum(0, (S - ks) if kind == "call" else (ks - S))
            price = intrinsic + S * iv * 0.04
            return pd.DataFrame({"strike": ks, "openInterest": oi, "volume": (oi * r.uniform(0.1, 0.6, len(ks))).round(),
                                 "impliedVolatility": iv, "bid": price * 0.98, "ask": price * 1.02, "lastPrice": price})
        return SimpleNamespace(calls=side("call"), puts=side("put"))


def _fake_frame(rng, n=260, start=100.0, drift=0.0006, vol=0.02):
    idx = pd.bdate_range(end="2026-12-11", periods=n)
    c = start * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    o = c * (1 + rng.normal(0, 0.006, n))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.006, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.006, n)))
    v = rng.integers(2_000_000, 30_000_000, n).astype(float)
    if rng.random() < 0.15:  # 일부 종목은 오늘 거래량 급증 + 상승
        v[-1] *= 3.5
        c[-1] = c[-2] * 1.05
        h[-1] = max(h[-1], c[-1])
    return pd.DataFrame({"Open": o, "High": h, "Low": lo, "Close": c, "Volume": v}, index=idx)


def _q(rng, name, ticker, price):
    return {"ticker": ticker, "name": name, "price": price * (1 + rng.normal(0, 0.01)),
            "chg_pct": float(rng.normal(0, 1.2)), "date": "2026-12-11"}


def _releases(yms) -> list[dict]:
    """경제지표 속 보기의 보기용 값: (전체, 전달, 세부 항목들). 진짜 계산(releases.one)을 그대로 거치게 지수로 바꿔 넣음."""
    fake = {"jobs": (68, 144, (24, 17, 22, -31, -12, 8, 13, -5, 1, 0, 31)), "retail": (0.3, 0.3, (0.1, 1.4, 0.8, 0.2, 0.0, -5.3, -0.1, 1.0, 1.8, 0.5, -0.6, -0.9)),
            "ppi": (-0.1, 0.1, (-4.8, 0.6, 0.4, 0.7, -1.2, 0.3)), "pce": (0.1, 0.3, (-2.1, 0.2, 0.1, 0.3)), "gdp": (4.3, 2.2, (1.8, 0.63, 2.22, -0.13, 1.64, -2.81, 0.95))}
    out = []
    for s in releases.SPECS:
        now, prev, vals = fake[s["k"]]
        tab = {s["head"]: (now, prev), **{sid: (v, round(v * -0.4 + prev / len(vals), 2)) for (sid, *_), v in zip(s["items"], vals)}}
        if s.get("core"):
            tab[s["core"]] = (0.3, 0.2)

        def get(sid, days, s=s, tab=tab):
            v, p = tab.get(sid, (0.3, 0.3))
            if s["how"] == "raw":
                return [("2026-04-01", p), ("2026-07-01", v)]
            step = (lambda x, c: x + c) if s["how"] == "diff" else (lambda x, c: x * (1 + c / 100))
            xs, base = [], 1000.0
            for k, ym in enumerate(yms[-14:]):
                base = step(base, v if k == 13 else p if k == 12 else 0.3)
                xs.append((ym + "-01", base))
            return xs
        out.append(releases.one(s, get))
    return out


def demo_data(cfg):
    rng = np.random.default_rng(7)
    d = {"demo": True, "generated_kst": "2026-12-12 06:41", "market_date": "2026-12-11", "holiday": False,
         "page_url": "https://example.github.io/us-briefing-bot/"}
    d["us"] = [_q(rng, n, t, p) for (t, n), p in zip(cfg["us_indices"].items(), [6800, 23000, 47000, 2450, 300])]
    d["futures"] = [_q(rng, n, t, p) for (t, n), p in zip(cfg["futures"].items(), [6810, 25500, 47100])]
    d["global"] = [_q(rng, n, t, 1000) for t, n in cfg["global_indices"].items()]
    d["macro_q"] = [_q(rng, n, t, p) for (t, n), p in zip(cfg["macro_quotes"].items(), [4.2, 4.8, 99, 1450, 60, 4200, 92000])]
    d["vix"] = _q(rng, "VIX", "^VIX", 16)
    d["vix_term"] = [_q(rng, n, t, p) for (t, n), p in zip(cfg["vix_term"].items(), [14.2, 16.0, 18.1, 19.4])]
    d["fg"] = {"score": 38, "rating": "공포", "prev_close": 42, "week_ago": 51, "month_ago": 60,
               "parts": [{"k": k, "score": v, "rating": r} for k, v, r in zip(market.FG_PARTS, (46, 22, 31, 58, 50, 12, 47), ("중립", "극단적 공포", "공포", "탐욕", "중립", "극단적 공포", "중립"))]}
    d["sectors"] = [{"etf": k, "name": v["name"], "chg_pct": float(rng.normal(0, 1.1)),
                     "leaders": [{"ticker": t, "chg_pct": float(rng.normal(0, 1.8))} for t in v["leaders"]]}
                    for k, v in cfg["sectors"].items()]

    # 가짜 종목 목록: 섹터 대장주 + SOXX + 가짜 이름들
    uni = {}
    for k, v in cfg["sectors"].items():
        for t in v["leaders"]:
            uni[t] = {"n": t + " Inc.", "s": v["name"], "g": ["SPY"], "etf": False}
    for t in cfg["soxx_members"]:
        u = uni.setdefault(t, {"n": t + " Corp", "s": "기술", "g": [], "etf": False})
        u["g"].append("SOXX")
    for i in range(380):
        t = "S" + chr(65 + i // 676 % 26) + chr(65 + i // 26 % 26) + chr(65 + i % 26)
        uni[t] = {"n": f"Sample Company {i}", "s": SECTORS[i % 11], "g": ["SPY"], "etf": False}
    for t in list(uni)[:100]:
        uni[t]["g"].append("QQQ")
    for t in list(uni)[:30]:
        uni[t]["g"].append("DIA")
    for t in dict.fromkeys(t for ts in cfg["themes"].values() for t in ts):
        uni.setdefault(t, {"n": t + " Corp", "s": "기타", "g": [], "etf": False})
    for t in chain.tickers(cfg["valuechain"]):
        uni.setdefault(t, {"n": t + " Corp", "s": "기타", "g": [], "etf": False})
    for t, n in list(cfg["popular_etfs"].items()):
        uni[t] = {"n": n, "s": "ETF", "g": ["ETF"], "etf": True}
    for c in etf.categories(cfg):
        for t, n in c["l"]:
            uni.setdefault(t, {"n": n, "s": "기타" if c["single"] else "ETF", "g": ["EXTRA" if c["single"] else "ETF"], "etf": not c["single"]})
    frames = {t: _fake_frame(rng, start=float(rng.uniform(20, 600))) for t in uni}
    met = {t: prices.metrics(f) for t, f in frames.items()}
    caps = {t: float(rng.lognormal(24.5, 1.1)) for t in uni if not uni[t]["etf"]}
    d["uni_rows"] = [{"t": t, **u, "c": caps.get(t), **met[t]} for t, u in uni.items()]
    d["themes"] = themes.build(cfg["themes"], d["uni_rows"])
    kr = {t: _fake_frame(rng, start=float(rng.uniform(20000, 600000))) for t in chain.tickers(cfg["valuechain"], "kr")}
    d["chain"] = chain.build(cfg["valuechain"], {**frames, **kr, "KRW=X": _fake_frame(rng, start=1450.0)}, d["uni_rows"], save=False)
    hist = {}
    for i in range(26):  # 추이 그래프 확인용 가짜 기록 (주말은 비움)
        day = date(2026, 12, 11) - timedelta(days=i)
        if day.weekday() < 5:
            hist[day.isoformat()] = {k: int(rng.poisson(1 + (j * 5) % 9)) for j, k in enumerate(cfg["themes"])}
    d["theme_news"] = themes.trend(hist, cfg["themes"], "2026-12-11")
    d["mflow"] = {"idx": [{"n": "나스닥", "gap": 3.9, "vr": 1.5}, {"n": "S&P500", "gap": 1.5, "vr": 0.92}],
                  "lev": [{"n": "반도체", "L": "SOXL", "S": "SOXS", "ldv": 9.6e9, "sdv": 3.9e9, "sh": 71.0, "avg": 66.2},
                          {"n": "나스닥", "L": "TQQQ", "S": "SQQQ", "ldv": 4.0e9, "sdv": 1.8e9, "sh": 69.0, "avg": 63.4}],
                  "dir": [{"n": x["name"], "ch": x["ch"], "t": x["best"]["t"]} for x in sorted(d["themes"], key=lambda x: -x["ch"])[:3]]}
    d["hot"] = moneyflow.hot_sectors(d["uni_rows"], min_ch=2.0)
    dc, r3 = {}, np.random.default_rng(5)
    for i, t in enumerate(dividends.symbols(cfg)):
        step = 1 if t in cfg["etf_categories"]["커버드콜·월배당"]["stocks"] or t in cfg["etf_categories"]["채권"]["stocks"] or t == "O" else 3
        amt, day0 = float(r3.uniform(0.1, 1.5)) * step / 3, date(2026, 12, 11) - timedelta(days=int(r3.integers(1, 28 * step)))
        dc[t] = {"h": [[(day0 - timedelta(days=round(30.4 * step * k))).isoformat(), round(amt * float(r3.uniform(.9, 1.1)), 4)] for k in range(14 // step + 1)][::-1]}
        if t in ("KO", "PEP", "O"):
            dc[t]["cal"] = {"ex": "2026-12-15", "pay": "2026-12-31"}
    # 서학개미: SEIBro 모양의 가짜 결제·보관 자료
    r4, names = np.random.default_rng(9), [("SOXL", "DIREXION DAILY SEMICONDUCTOR BULL 3X", 1), ("SOXS", "DIREXION DAILY SEMICONDUCTOR BEAR 3X", 1), ("TSLA", "TESLA INC", 0),
                                           ("NVDA", "NVIDIA CORP", 0), ("TQQQ", "PROSHARES ULTRAPRO QQQ", 1), ("QQQ", "INVESCO QQQ TRUST", 1), ("PLTR", "PALANTIR TECHNOLOGIES", 0),
                                           ("IONQ", "IONQ INC", 0), ("AAPL", "APPLE INC", 0), ("SCHD", "SCHWAB US DIVIDEND EQUITY ETF", 1), ("TSLL", "DIREXION DAILY TSLA BULL 2X", 1),
                                           ("SQQQ", "PROSHARES ULTRAPRO SHORT QQQ", 1), ("GOOGL", "ALPHABET INC-CL A", 0), ("MSFT", "MICROSOFT CORP", 0), ("AMD", "ADVANCED MICRO DEVICES", 0), ("VOO", "VANGUARD S&P 500 ETF", 1)]
    cache = {f"US{i:09d}": {"t": t, "etp": bool(etp), "fn": n} for i, (t, n, etp) in enumerate(names)}
    rowsf = lambda k=1.0: [{"isin": f"US{i:09d}", "n": n, "buy": (b := float(r4.uniform(20, 300)) * 1e6 * k), "sell": (sl := b * float(r4.uniform(.3, 1.6))), "net": b - sl}  # noqa: E731
                           for i, (t, n, etp) in enumerate(names)]
    days = {(date(2026, 12, 18) - timedelta(days=i)).strftime("%Y%m%d"): rowsf() for i in range(28) if (date(2026, 12, 18) - timedelta(days=i)).weekday() < 5}
    hold = sorted(({"isin": f"US{i:09d}", "n": n, "amt": float(r4.uniform(1, 40)) * 1e9} for i, (t, n, etp) in enumerate(names)), key=lambda r: -r["amt"])
    raw = {"setl": "20261218", "wk_from": "20261212", "hold_day": "20261217", "day_net": days["20261218"], "day_sell": [], "wk_net": rowsf(4), "wk_sell": [],
           "hold": hold, "hold_prev": sorted(hold, key=lambda r: r["isin"]), "days": days, "isin": cache}
    d["seohak"] = seohak.build(raw, uni)
    # 미국 개미: ApeWisdom 모양의 가짜 언급 수
    r5 = np.random.default_rng(21)
    talk = ["SPY", "NVDA", "TSLA", "VOO", "AMD", "PLTR", "MU", "QQQ", "AAPL", "GOOGL", "MSFT", "AMZN", "META", "INTC", "IONQ", "AVGO", "SOXL", "TQQQ", "GME", "SCHD", "COIN", "SMCI", "NFLX", "ORCL"]
    raw_r = [{"ticker": t, "name": (uni.get(t) or {}).get("n", t + " &amp; Co"), "mentions": int(620 / (i + 1.4) + r5.integers(4, 30)), "upvotes": int(r5.integers(20, 3000)),
              "rank_24h_ago": int(r5.integers(1, 60)), "mentions_24h_ago": None if t == "SMCI" else int(620 / (i + 1.4) * r5.uniform(.3, 1.5))} for i, t in enumerate(talk)]
    got = reddit.parse(raw_r)
    d["reddit"] = reddit.build({"d": "2026-12-11", "rows": got, "days": {f"2026-12-{k:02d}": [r["t"] for r in got[:20 - k % 3 * 6]] for k in range(7, 12)}}, uni, d["seohak"], cfg.get("reddit_skip"))
    d["etf_hold"] = etf_hold.shown(etf_hold.load())  # ETF 구성은 저장해 둔 실제 자료를 씀 (state/etf_hold.json)
    # 시중 자금과 경기 신호 (가짜)
    wed = pd.date_range(end="2026-12-09", periods=104, freq="7D")
    w1, w2, w3 = 6.7e6 + np.cumsum(r5.normal(0, 9e3, 104)), 8e5 + 8e4 * np.sin(np.arange(104) / 9) + r5.normal(0, 1.5e4, 104), np.linspace(180, 1, 104)
    ds = [x.strftime("%Y-%m-%d") for x in wed]
    d["signals"] = {"liq": macro.net_liquidity(list(zip(ds, w1)), list(zip(ds, w2)), list(zip(ds, w3))),
                    "sahm": [{"d": "2026-11-01", "v": -0.03}], "nfci": [{"d": "2026-12-04", "v": -0.44}]}
    _macro2(d)
    d["divs"] = dividends.build(cfg, dc, {r["t"]: r["p"] for r in d["uni_rows"]}, today=date(2026, 12, 11))
    # 적립식 계산기용 가짜 월간 가격 (몇 종목만 페이지 안에 넣음)
    r2, inl = np.random.default_rng(11), {}
    for t, n, drift, vol, start in (("KRW=X", 276, 0.0006, 0.025, 1150.0), ("QQQ", 330, 0.011, 0.055, 40.0), ("SPY", 400, 0.008, 0.042, 44.0),
                                    ("TQQQ", 200, 0.02, 0.16, 1.0), ("SCHD", 180, 0.008, 0.04, 12.0), ("JEPI", 79, 0.002, 0.03, 50.0), ("IBIT", 35, 0.012, 0.14, 28.0), ("NVDA", 320, 0.025, 0.13, 0.1)):
        px = start * np.exp(np.cumsum(r2.normal(drift, vol, n)))
        dv = px * (0.006 if t == "JEPI" else 0.0012) * (t != "KRW=X")
        ix = pd.date_range(end="2026-12-01", periods=n, freq="MS")
        back = np.cumprod(np.append(1, (1 - dv[1:] / px[:-1])[::-1]))[::-1]
        inl[t] = etf.pack(pd.DataFrame({"Close": px, "Adj Close": px * back, "Dividends": dv}, index=ix))
    d["etf_inline"] = inl
    fees = {t: {"fin": {"netExpenseRatio": round(float(r2.uniform(0.03, 1)), 2)}} for t in etf.names(cfg)}
    d["etf"] = etf.table(cfg, frames, uni, fees, inl.get)
    # 지수 차트용 가짜 흐름
    ixf, bars, ny = {}, {}, "America/New_York"
    prev = {q["ticker"]: q["price"] / (1 + q["chg_pct"] / 100) for q in d["us"]}
    for q in d["us"] + d["macro_q"]:
        t = q["ticker"]
        walk = np.cumsum(r2.normal(0.0005, 0.01, 260))
        p0 = prev.get(t, q["price"])
        c = np.append(p0 * np.exp(walk - walk[-1]), q["price"])
        ixf[t] = pd.DataFrame({"Close": c}, index=pd.bdate_range(end="2026-12-11", periods=261))
    for t in market.CHART_INDICES:
        ds, xs, ys = ixf[t].index[-6:], [], []
        for a, b in zip(ds[:-1], ds[1:]):
            w = np.cumsum(r2.normal(0, 0.0011, 78))
            lv = np.linspace(float(ixf[t]["Close"][a]), float(ixf[t]["Close"][b]), 78) * np.exp(w - np.linspace(0, w[-1], 78))
            xs += list(pd.date_range(f"{b.date()} 09:30", periods=78, freq="5min", tz=ny))
            ys += list(lv)
        bars[t] = pd.Series(ys, index=xs)
    d["charts"], d["sparks"] = market.index_charts(ixf, bars), market.sparks(ixf, ixf)
    d["insider"] = {"buys": [{"date": "2026-12-11", "ticker": "SAMPLE", "company": "Sample Corp", "insider": "Jane Doe",
                              "title": "CEO", "price": "$12.30", "value": "+$1,230,000", "own_chg": "+8%", "cluster": True}],
                    "sells": [], "failed": ["매도"]}  # 수집 실패 화면도 확인
    d["failed"] = ["임원 매매", "공시 S-1"]
    d["funds_failed"] = ["(샘플) 수집 실패한 펀드"]
    d["screens"] = screener.run(uni, met, d["insider"]["buys"])

    d["options"] = {}
    real_ticker = options.yf.Ticker
    options.time.sleep = lambda x: None
    for i, (sym, spot) in enumerate((("SPY", 682.4), ("QQQ", 611.2), ("NVDA", 182.5), ("TSLA", 431.0), ("AAPL", 278.3), ("SOXL", 41.2))):
        options.yf.Ticker = lambda _s, spot=spot, seed=i: _FakeTicker(spot, seed)
        d["options"][sym] = options.analyze(sym, today=date(2026, 12, 11), spot=spot, max_expiries=5)
    options.yf.Ticker = real_ticker

    d["story"] = {
        "headline": "반도체 약세에 나스닥 1% 하락, 금리는 제자리",
        "summary": ["(샘플 문단) 실제 실행 때는 AI가 오늘 지수 흐름을 숫자와 함께 2~3문장으로 정리해요. 예를 들어 S&P500과 나스닥이 각각 얼마나 움직였고 장중 흐름이 어땠는지를 써요.",
                    "(샘플 문단) 두 번째 문단에서는 강했던 섹터와 약했던 섹터, 그리고 크게 움직인 대형주를 설명해요.",
                    "(샘플 문단) 세 번째 문단은 금리·달러·유가·변동성, 네 번째 문단은 오르내린 이유를 뉴스 근거와 함께 정리해요."],
        "watch": ["(샘플) 다음 주 화요일 CPI 발표", "(샘플) S&P500 6,700 지지 여부", "(샘플) 엔비디아 실적 발표"],
        "reasons": ["(샘플 문장) 실제 실행 때는 AI가 뉴스 헤드라인을 근거로 2~4개 이유를 씁니다 [0]",
                    "(샘플 문장) 근거 번호는 뉴스 탭의 기사 번호와 연결됩니다 [1]"],
        "fed": [{"kind": "성명·보도자료", "ko": "(샘플) 연준 보도자료 제목", "point": "핵심 내용 요약", "link": "https://www.federalreserve.gov/newsevents/pressreleases.htm", "time": "2026-12-11T19:00:00+00:00"}],
    }
    cats = ["연준·금리", "경제지표", "실적", "기업", "테크·AI", "정책·정치", "원자재·환율", "시장 흐름"]
    srcs = ["CNBC 톱뉴스", "마켓워치", "WSJ 마켓", "야후파이낸스", "나스닥닷컴"]
    d["news"] = [{"i": i, "ko": f"(샘플) 번역된 헤드라인 {i + 1}번이 여기에 표시됩니다", "title": f"Sample English headline number {i + 1}",
                  "source": srcs[i % 5], "link": "https://www.cnbc.com", "time": f"2026-12-11T{10 + i % 12:02d}:15:00+00:00",
                  "cat": cats[i % 8], "imp": 3 if i % 7 == 0 else 2, "why": "시장에 왜 중요한지 한 줄 설명" if i < 4 else "",
                  "top": i < 4} for i in range(46)]
    # 속보·묶기 화면 확인용 제목
    for i, src, ko, en, hh in ((5, "CNBC 톱뉴스", "(샘플) 연준, 기준금리 0.25%p 인하", "Fed cuts interest rates by a quarter point in sample decision", 20),
                               (9, "WSJ 마켓", "(샘플) 연준 0.25%p 금리 인하 결정", "Fed cuts rates by quarter point, sample decision shows", 20),
                               (12, "마켓워치", "(샘플) 연준이 금리를 0.25%p 내렸다", "Sample decision: Fed cuts interest rates a quarter point", 19),
                               (20, "야후파이낸스", "(샘플) 속보: 오라클 실적 예상 상회", "BREAKING: Oracle sample earnings beat estimates", 21)):
        d["news"][i].update(source=src, ko=ko, title=en, time=f"2026-12-11T{hh}:15:00+00:00", imp=3)
    breaking.mark(d["news"], datetime(2026, 12, 11, 21, 40, tzinfo=timezone.utc))
    d["fred"] = [{"id": k, "name": n, "value": float(rng.uniform(3.5, 4.8)), "prev": float(rng.uniform(3.5, 4.8)), "date": "2026-12-10"}
                 for k, n in list(cfg["fred_series"].items())[:7]]
    for r in d["fred"]:
        r["prev"] = r["value"] + (r["prev"] - 4.15) * 0.1  # 하루 변화가 실제처럼 작게
        if r["id"] == "DFF":
            r["value"] = r["prev"] = 4.14
    d["fred"].append({"id": "ICSA", "name": cfg["fred_series"]["ICSA"], "value": 225000.0, "prev": 242000.0, "date": "2026-12-05"})
    d["rates"] = macro.rates(d["fred"], d["macro_q"])
    d["calendar"] = [{"date": "2026-12-16", "name": "CPI 소비자물가"}, {"date": "2026-12-17", "name": "소매판매"}, {"date": "2026-12-18", "name": "GDP"}]
    items = [["실적 발표"], ["임원·이사 변동"], ["기타 중요 사항"], ["공정공시(Reg FD)"], ["주주총회 결과"], ["중요 계약 체결"]]
    tick = [t for t in uni if not uni[t]["etf"]]
    d["filings"] = [{"ticker": tick[i * 3 % len(tick)], "name": uni[tick[i * 3 % len(tick)]]["n"], "items": items[i % 6],
                     "important": i % 6 in (0, 1, 2, 5), "rank": i, "time": f"2026-12-11T{8 + i % 12:02d}:30:00+00:00",
                     "link": "https://www.sec.gov"} for i in range(140)]
    d["filings_all"] = {"8-K": d["filings"], "10-Q": [dict(f, form="10-Q", items=[], important=True) for f in d["filings"][:30]],
                        "10-K": [dict(f, form="10-K", items=[], important=True) for f in d["filings"][:5]],
                        "13D": [dict(f, form="SC 13D", items=[], important=True) for f in d["filings"][:3]], "13G": [], "S-1": [], "DEF 14A": []}
    stocks_only = [t for t in uni if not uni[t]["etf"]]
    d["funds"] = [{"name": n, "period": "2026-09-30", "date": "2026-11-14", "new": i == 0, "total_b": float(rng.uniform(5, 300)),
                   "count": int(rng.integers(20, 400)),
                   "top": [{"stock": stocks_only[(i * 5 + j) % len(stocks_only)] + " INC", "w": round(float(20 / (j + 1)), 2),
                            "chg": ["신규", "+25%", "유지", "-30%", ""][j % 5]} for j in range(10)],
                   "buys": [{"stock": stocks_only[(i + j) % 40] + " INC", "act": "신규 매수", "w": 2.1} for j in range(3)],
                   "sells": [{"stock": stocks_only[(i + j + 7) % 40] + " INC", "act": "전량 매도", "w": 0} for j in range(2)],
                   "link": "https://www.sec.gov"} for i, n in enumerate(list(cfg["gurus"].values()))]
    d["funds"][1].update(period="2025-09-30", date="2025-11-03", old=True)
    d["funds"].sort(key=lambda f: f.get("old", False))
    d["consensus"] = {"buys": [("NVDA INC", 4), ("AMZN INC", 3)], "sells": [("UNH INC", 3)], "held": [("MSFT INC", 9), ("AAPL INC", 7)]}
    d["guru_changes"] = [d["funds"][0]]
    who = [f["name"] for f in d["funds"] if not f.get("old")]
    d["_holders"] = {"n": len(who), "asof": "2026-09-30", "left": 0, "by": {t: {
        "h": sorted(([w, round(float(rng.uniform(.05, 14)), 2), round(float(rng.uniform(3, 9000)), 1), ["신규", "+25%", "유지", "-30%", ""][j % 5], "2026-09-30"] for j, w in enumerate(who[i % 4:i % 4 + i % 7])), key=lambda x: -x[1]),
        "x": who[-1:] if i % 3 == 0 else []} for i, t in enumerate(uni, 5)}}
    d["flows"] = {"sectors": moneyflow.sector_flows(d["uni_rows"]), "lev": moneyflow.leveraged_sentiment(d["uni_rows"]),
                  "opt": moneyflow.option_flows(d["options"])}
    # 재무·회사 소개 (가짜) — 화면 확인용으로 몇 종목만 페이지 안에 넣음
    fund = {}
    for t in stocks_only[:60]:
        fund[t] = {"sector": uni[t]["s"], "industry": "Semiconductors" if uni[t]["s"] == "기술" else "Sample Industry",
                   "summary": "Sample Company designs and sells sample products to businesses and consumers worldwide. (sample text)",
                   "ko": {"one": "(샘플) 데이터센터용 반도체를 설계하는 회사", "how": "(샘플) 실제 실행 때는 AI가 이 회사가 무엇을 팔고 누가 고객인지 2~3문장으로 설명해요.",
                          "know": ["(샘플) 실적을 좌우하는 핵심 변수", "(샘플) 경쟁 구도", "(샘플) 주요 위험"]},
                   "fin": {"trailingPE": float(rng.uniform(10, 60)), "forwardPE": float(rng.uniform(10, 40)), "priceToSalesTrailing12Months": float(rng.uniform(1, 20)),
                           "priceToBook": float(rng.uniform(1, 30)), "enterpriseToEbitda": float(rng.uniform(6, 40)), "trailingPegRatio": float(rng.uniform(0.5, 3)),
                           "grossMargins": float(rng.uniform(0.2, 0.8)), "operatingMargins": float(rng.uniform(0.05, 0.5)), "profitMargins": float(rng.uniform(0.03, 0.4)),
                           "returnOnEquity": float(rng.uniform(0.05, 0.6)), "returnOnAssets": float(rng.uniform(0.02, 0.2)), "revenueGrowth": float(rng.uniform(-0.1, 0.6)),
                           "earningsGrowth": float(rng.uniform(-0.2, 0.9)), "totalRevenue": float(rng.uniform(5e9, 4e11)), "netIncomeToCommon": float(rng.uniform(1e9, 1e11)),
                           "trailingEps": float(rng.uniform(1, 20)), "forwardEps": float(rng.uniform(1, 25)), "totalCash": float(rng.uniform(1e9, 1e11)),
                           "totalDebt": float(rng.uniform(1e9, 1e11)), "debtToEquity": float(rng.uniform(10, 200)), "currentRatio": float(rng.uniform(0.8, 4)),
                           "freeCashflow": float(rng.uniform(1e9, 8e10)), "operatingCashflow": float(rng.uniform(2e9, 1e11)), "divYield": float(rng.uniform(0, 3)),
                           "payoutRatio": float(rng.uniform(0, 0.6)), "beta": float(rng.uniform(0.6, 2)), "targetMeanPrice": met[t]["p"] * float(rng.uniform(0.9, 1.3)),
                           "numberOfAnalystOpinions": int(rng.integers(5, 50)), "recommendationKey": "buy", "shortPercentOfFloat": float(rng.uniform(0.005, 0.08)),
                           "heldPercentInstitutions": float(rng.uniform(0.5, 0.9)), "heldPercentInsiders": float(rng.uniform(0, 0.1)),
                           "fullTimeEmployees": int(rng.integers(1000, 200000)), "fiftyTwoWeekLow": met[t]["lo52"], "fiftyTwoWeekHigh": met[t]["hi52"]},
                   "earn": (date(2026, 12, 11) + timedelta(days=int(rng.integers(1, 40)))).isoformat(), "earn_when": "장 후", "upd": "2026-12-11"}
    from . import fundamentals as F
    meds = F.sector_medians(fund, uni)
    for t, f in fund.items():
        fr = frames[t].iloc[-252:]
        f["px"] = {"d": [x.strftime("%Y-%m-%d") for x in fr.index], "c": [round(float(v), 2) for v in fr["Close"]]}
        base = float(rng.uniform(5e9, 6e10))
        f["q"] = [{"d": dd, "rev": base * (1 + 0.06 * i), "oi": base * 0.25 * (1 + 0.08 * i), "ni": base * (0.18 + 0.02 * i) * (1 if i != 1 or t != "NVDA" else -0.3),
                   "eps": 1.1 + 0.15 * i} for i, dd in enumerate(["2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"])]
        f["med"] = meds.get(uni[t]["s"], {})
        f["fin"]["targetLowPrice"] = met[t]["p"] * 0.8
        f["fin"]["targetHighPrice"] = met[t]["p"] * 1.45
        e0 = round(float(rng.uniform(0.5, 4)), 2)
        f["est"] = {"eps": {"avg": e0, "lo": round(e0 * 0.9, 2), "hi": round(e0 * 1.12, 2), "n": int(rng.integers(8, 40)), "ya": round(e0 * 0.8, 2), "g": 0.25},
                    "rev": {"avg": base * 1.3, "lo": base * 1.25, "hi": base * 1.36, "n": 30, "ya": base * 1.1, "g": 0.18},
                    "trend": {"now": e0, "d30": round(e0 * float(rng.uniform(0.96, 1.03)), 3), "d90": e0 * 0.95},
                    "hist": [{"q": q, "est": round(e0 * (0.8 + 0.05 * i), 2), "act": round(e0 * (0.8 + 0.05 * i) * float(rng.uniform(0.95, 1.12)), 2), "sp": None}
                             for i, q in enumerate(["2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"])], "earn": f["earn"]}
    d["stock_inline"] = fund
    d["opt_core"] = list(d["options"])
    d["opt_index"] = {k: "2026-12-11" for k in d["options"]}
    names = [("Nancy Pelosi", "민주당", "하원", "CA"), ("Tommy Tuberville", "공화당", "상원", "AL"), ("Ro Khanna", "민주당", "하원", "CA"),
             ("Marjorie Taylor Greene", "공화당", "하원", "GA"), ("Sheldon Whitehouse", "민주당", "상원", "RI"), ("Dave McCormick", "공화당", "상원", "PA")]
    d["congress"] = [{"member": f"(샘플) {names[i % 6][0]}", "party": names[i % 6][1], "chamber": names[i % 6][2], "state": names[i % 6][3],
                      "ticker": stocks_only[(i * 7) % 60], "asset": "Sample Inc. Common Stock", "type": "매수" if i % 3 else "매도",
                      "amount": ["$1,001 - $15,000", "$15,001 - $50,000", "$50,001 - $100,000", "$250,001 - $500,000"][i % 4],
                      "tx": f"2026-11-{(i % 27) + 1:02d}", "disc": f"2026-12-{(i % 10) + 1:02d}", "perf": float(rng.normal(2, 8)), "link": ""} for i in range(60)]
    from . import congress as C
    d["congress_sum"] = C.summary(d["congress"])
    econ = [{"date": "2026-12-16", "name": "CPI 소비자물가"}, {"date": "2026-12-17", "name": "소매판매"}, {"date": "2026-12-23", "name": "GDP"},
            {"date": "2026-12-23", "name": "PCE 물가·개인소득"}, {"date": "2027-01-08", "name": "고용보고서(비농업 고용)"}, {"date": "2026-12-17", "name": "신규 실업수당 청구"}]
    d["events"] = calendar_events.build(date(2026, 12, 4), date(2027, 1, 25), econ, fund,
                                        {t: r["c"] for t, r in zip(uni, d["uni_rows"]) if r.get("c")}, {t: u["n"] for t, u in uni.items()})
    from . import econ_fc, estimates
    d["econ_fc"] = econ_fc.parse([{"country": "USD", "impact": i, "title": t, "date": dt, "forecast": f, "previous": pv} for t, dt, i, f, pv in [
        ("Empire State Manufacturing Index", "2026-12-15T08:30:00-05:00", "Medium", "4.5", "18.7"),
        ("Core CPI m/m", "2026-12-16T08:30:00-05:00", "High", "0.3%", "0.2%"), ("CPI m/m", "2026-12-16T08:30:00-05:00", "High", "0.3%", "0.3%"),
        ("CPI y/y", "2026-12-16T08:30:00-05:00", "High", "2.8%", "2.9%"), ("Core Retail Sales m/m", "2026-12-17T08:30:00-05:00", "High", "0.4%", "0.1%"),
        ("Retail Sales m/m", "2026-12-17T08:30:00-05:00", "High", "0.5%", "0.4%"), ("Unemployment Claims", "2026-12-17T08:30:00-05:00", "High", "225K", "242K"),
        ("Philly Fed Manufacturing Index", "2026-12-17T08:30:00-05:00", "Medium", "3.1", "-5.5")]])
    econ_fc.attach(d["events"], d["econ_fc"])
    from . import fedspeak
    d["fedspeak"] = fedspeak.board([{"who": w, "d": f"2026-12-{day:02d}", "ko": "(샘플) " + ko, "stance": s, "src": "연준 연설문", "link": "https://www.federalreserve.gov"}
                                    for w, day, s, ko in [("Waller", 11, "up", "물가가 잡힐 때까지 금리를 더 올려야 한다고 했어요."), ("Williams", 10, "wait", "앞으로 나올 물가 지표를 보고 정하겠다고 했어요."),
                                                          ("Barr", 9, "none", "은행 자본 규제를 다시 살펴보겠다고 했어요."), ("Goolsbee", 8, "down", "고용이 약해지면 금리를 내릴 수 있다고 했어요."),
                                                          ("Hammack", 7, "up", "물가 목표까지 갈 길이 남았다고 했어요."), ("Daly", 4, "wait", "서두를 필요가 없다고 했어요."),
                                                          ("Cook", 3, "wait", "두 방향의 위험이 비슷하다고 했어요."), ("Waller", 2, "up", "지금 금리는 충분히 높지 않다고 했어요.")]], cfg, date(2026, 12, 11), {
        "rate": [4.0, 4.25], "next": [{"who": "Williams", "d": "2026-12-15", "time": "한국 12/16 02:00", "what": "연설"}, {"who": "Bowman", "d": "2026-12-16", "time": "", "what": "의회 증언"}],
        "dots": {"meet": "2026-12-09", "y": {"2026": {"4.125": 18}, "2027": {"4.875": 4, "4.625": 8, "4.375": 4, "3.875": 2}, "2028": {"4.625": 3, "4.125": 8, "3.875": 7}, "장기": {"3.875": 5, "3.375": 9, "3.000": 4}}}})
    d["_est"] = {t: dict(f["est"]) for t, f in fund.items() if f.get("est")}
    d["_season"] = {}
    for i, t in enumerate(stocks_only):
        e0 = round(float(rng.uniform(0.3, 5)), 2)
        a = round(e0 * float(rng.normal(1.04, 0.06)), 2)
        d["_season"][t] = {"last": {"d": (date(2026, 12, 11) - timedelta(days=int(rng.integers(0, 80)))).isoformat(), "when": "장 후", "est": e0, "act": a,
                                    "sp": round((a / e0 - 1) * 100, 2), "rx": round(float(rng.normal(0.5, 6)) + (a / e0 - 1) * 40, 2)}}
    for i, t in enumerate(list(d["_est"])[:7]):  # 몇 곳은 방금 발표한 것처럼
        d["_est"][t]["earn"] = f"2026-12-{9 + i % 3:02d}"
    for ev in d["events"]:
        if ev["type"] == "earn" and fund.get(ev.get("t"), {}).get("est"):
            ev["x"] = estimates.short(fund[ev["t"]]["est"])
    # 심리·수급 (가짜)
    from . import sentiment
    b = sentiment.breadth(d["uni_rows"], met, None)
    days = pd.bdate_range(end="2026-12-11", periods=60)
    w50, w200 = 55 + np.cumsum(rng.normal(0, 3, 60)).clip(-40, 40), 60 + np.cumsum(rng.normal(0, 1.2, 60)).clip(-40, 35)
    b["hist"] = [{"d": x.strftime("%Y-%m-%d"), "a50": round(float(a), 1), "a200": round(float(c), 1)} for x, a, c in zip(days, w50, w200)]
    d["breadth"] = b
    pe = np.random.default_rng(5)
    for r in d["uni_rows"]:  # 히트맵 PER 색
        if not r.get("etf"):
            v = float(np.exp(pe.normal(3.2, .55)))
            r["pe"] = -1 if v > 70 else round(v, 1)
    for r in d["uni_rows"]:
        if r["t"] in fund:
            r["si"], r["sr"] = round(fund[r["t"]]["fin"]["shortPercentOfFloat"] * 100, 2), round(float(rng.uniform(1, 6)), 1)
    rf = {**{k: _fake_frame(rng, start=100.0) for k in cfg["sectors"]}, **frames}
    d["rotation"] = sentiment.rotation(rf, cfg["sectors"]) if "SPY" in rf else []
    wk = pd.date_range(end="2026-12-10", periods=52, freq="7D")
    bull = (37 + np.cumsum(rng.normal(0, 3, 52))).clip(20, 60)
    bear = (33 - (bull - 37) * 0.7 + rng.normal(0, 3, 52)).clip(15, 60)
    hist = [{"d": x.strftime("%Y-%m-%d"), "bull": round(float(u), 1), "bear": round(float(r_), 1), "neutral": round(100 - float(u) - float(r_), 1)}
            for x, u, r_ in zip(wk, bull, bear)]
    d["aaii"] = {**hist[-1], "spread": round(hist[-1]["bull"] - hist[-1]["bear"], 1), "avg": sentiment.AAII_AVG, "hist": hist, "prev": hist[-2], "stale": False}
    d["cot"] = [{"code": c, "name": n, "kind": k, "d": "2026-12-08", "net": int(rng.normal(0, 80000)), "chg": int(rng.normal(0, 9000)),
                 "oi": 500000, "net_oi": None, "idx": int(rng.integers(0, 101)), "spark": []} for c, n, k in sentiment.COT_MARKETS]
    for i, o in enumerate(d["options"].values()):
        o["ivr"] = {"iv_n": 45, "iv_rank": int(rng.integers(5, 95)), "iv_pct": 50, "iv_lo": 14.0, "iv_hi": 48.0} if i % 3 else {"iv_n": 7}
    # 주간 리포트 · 금리·달러 그림판 · 실적 예상 변동폭 (가짜)
    from . import earn_move, weekly
    allf = {**frames, **ixf}
    d["weekly"] = weekly.build(allf, d, cfg)
    d["mlines"] = macro.lines(allf, [t for t, *_ in weekly.MACRO])
    base = [4.32, 4.25, 4.10, 3.95, 3.70, 3.78, 4.12, 4.72]
    d["curve"] = {"asof": "2026-12-10", "pts": [{"k": k, "id": sid, "now": v, "d1": v + 0.02, "m1": v + float(r2.normal(0.08, 0.05)), "y1": v + 0.55 - i * 0.07}
                                               for i, ((sid, k), v) in enumerate(zip(macro.CURVE, base))]}
    rec = {}
    ts = [t for t in stocks_only if (caps.get(t) or 0) > 1e10][:22]
    for i, t in enumerate(ts):
        em = round(float(rng.uniform(3, 11)), 1)
        if i < 10:
            dd = (date(2026, 12, 14) + timedelta(days=i % 5)).isoformat()
            rec[t + "|" + dd] = {"t": t, "d": dd, "when": "장 전" if i % 2 else "장 후", "em": em, "exp": dd, "spot": 100, "k": 100, "asof": "2026-12-11"}
        else:
            dd = (date(2026, 12, 11) - timedelta(days=i - 9)).isoformat()
            rec[t + "|" + dd] = {"t": t, "d": dd, "when": "장 후", "em": em, "exp": dd, "spot": 100, "k": 100, "asof": dd}
            d["_season"][t]["last"].update(d=dd, rx=round(float(rng.normal(0, em * 0.9)), 2))
    d["emove"] = earn_move.board(rec, d["_season"], d["market_date"])
    d["digest"] = digest.build(d)
    d["experts"] = [{"source": "하워드 막스 메모 (오크트리)", "title": "Sample memo", "link": "https://www.oaktreecapital.com",
                     "title_ko": "(샘플) 새 메모 제목 번역", "summary": ["핵심 1", "핵심 2", "핵심 3"], "takeaway": "생각해 볼 점"}]
    return d


def _macro2(d) -> None:
    """금리 확률·증시 PER·물가·고용·실질금리의 가짜 자료. 계산은 진짜 함수로 함."""
    r = np.random.default_rng(33)
    yms = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)][:35]
    ix = pd.bdate_range(end="2026-12-11", periods=60)
    want = [3.93, 4.18, 4.30, 4.35, 4.42, 4.48, 4.52, 4.52, 4.50, 4.50, 4.50, 4.46, 4.45]
    closes = {(2026 + (11 + i) // 12, (11 + i) % 12 + 1): pd.Series(100 - v - np.linspace(-.08, 0, 60), index=ix) for i, v in enumerate(want)}
    d["fedwatch"] = fedwatch.build(date(2026, 12, 11), closes, [("2026-11-02", 3.88), ("2026-12-09", 3.88), ("2026-12-10", 4.13)], [4.0, 4.25])
    t = np.arange(1881 * 12, 2026 * 12 + 11)
    cape = np.round(17 + 6 * np.sin(t / 95) + np.clip((t - 1990 * 12) / 40, 0, 14) + np.cumsum(r.normal(0, .12, len(t))), 2)
    ser = [[f"{k // 12}-{k % 12 + 1:02d}", float(max(v, 5))] for k, v in zip(t, cape)]
    d["valuation"] = valuation.board({"per": [[a, round(b * .9, 2)] for a, b in ser], "cape": ser, "eps": ["2026-09", 260.0], "px": [ser[-1][0], 6900.0]}, 6850.0, date(2026, 12, 11))
    y = lambda a, b, n: list(zip(yms[-n:], np.round(np.linspace(a, b, n) + r.normal(0, .08, n), 2).tolist()))  # noqa: E731
    d["econ2"] = {"cpi": y(2.7, 3.7, 25), "core": y(3.2, 3.1, 25), "un": y(4.2, 4.0, 13), "wage": y(3.9, 3.6, 13),
                  "items": [{"n": n, "s": sub, "v": v} for (_, n, sub), v in sorted(zip(econ_detail.CPI, (3.6, 2.9, 11.8, 2.1, 4.4, -0.6)), key=lambda x: -x[1])],
                  "jobs": list(zip(yms[-24:], np.round(r.normal(90, 75, 24), 0).tolist()))}
    d["releases"] = _releases(yms)
    ds = [x.strftime("%Y-%m-%d") for x in pd.bdate_range(end="2026-12-10", periods=480)]
    d["real"] = {"d": ds, "real": np.round(1.9 + np.linspace(0, .5, 480) + np.cumsum(r.normal(0, .012, 480)), 2).tolist(), "infl": np.round(2.3 + np.linspace(0, .2, 480) + np.cumsum(r.normal(0, .006, 480)), 2).tolist()}
