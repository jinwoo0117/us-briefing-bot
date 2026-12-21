"""국내증시 브리핑 실행 파일 (docs/kr.html).

    python -m briefing.kr_main            # 실제 실행 (자료 수집 → kr.html, config의 kr.telegram이 true면 텔레그램도)
    python -m briefing.kr_main --demo     # 가짜 데이터로 화면만 확인 → demo_output/kr.html
    python -m briefing.kr_main --no-send  # 텔레그램은 보내지 않고 웹페이지만
"""
import html
import sys

import numpy as np

from . import kr
from .kr_render import eok, render_kr
from .telegram import send_telegram
from .util import FAILED, PROBLEMS, ROOT, load_config, now_kst, safe, tidy_problems


def build_message(d: dict, url: str = "") -> str:
    """텔레그램용 짧은 장 마감 정리."""
    L = [f"<b>🇰🇷 국내증시 마감 · {d.get('market_date', '')}</b>"]
    for q in d.get("indices", []) + [x for x in d.get("macro", []) if x["ticker"] == "KRW=X"]:
        L.append(f"{'🔺' if q['chg_pct'] > 0 else '🔹' if q['chg_pct'] < 0 else '▫️'} {html.escape(q['name'])} {q['price']:,.2f} ({q['chg_pct']:+.2f}%)")
    f = (d.get("flows") or {}).get("kospi") or []
    if f:
        L.append(f"\n<b>코스피 수급</b> 외국인 {eok(f[0]['frg'])} · 기관 {eok(f[0]['inst'])} · 개인 {eok(f[0]['ind'])}")
        p = (d.get("program") or {}).get("kospi") or []
        if p:
            L.append(f"<b>프로그램</b> {eok(p[0]['tot'])} (차익 {eok(p[0]['arb'])} · 비차익 {eok(p[0]['non'])})")
        if f[0].get("pension") is not None:
            L.append(f"<b>기관 안</b> 연기금 {eok(f[0]['pension'])} · 금융투자 {eok(f[0].get('fin'))} · 투신 {eok(f[0].get('trust'))}")
    rows = sorted((r for r in d.get("stocks", []) if r.get("ch") is not None), key=lambda r: -r["ch"])
    if rows:
        L.append("\n<b>많이 오른 대형주</b> " + ", ".join(f"{html.escape(r['t'])} {r['ch']:+.1f}%" for r in rows[:4]))
        L.append("<b>많이 내린 대형주</b> " + ", ".join(f"{html.escape(r['t'])} {r['ch']:+.1f}%" for r in rows[::-1][:4]))
    imp = [x for x in d.get("filings") or [] if x.get("imp")][:5]
    if imp:
        L.append("\n<b>주요 공시</b>")
        L += [f"• {html.escape(x['name'])}: {html.escape(x['title'])}" for x in imp]
    th = d.get("themes") or []
    if th:
        L.append("\n<b>테마</b> 강세 " + ", ".join(f"{t['name']} {t['ch']:+.1f}%" for t in th[:3]) + " · 약세 " + ", ".join(f"{t['name']} {t['ch']:+.1f}%" for t in th[::-1][:2]))
    dl = ((d.get("deals") or {}).get("kospi") or {}).get("frg_buy") or []
    if dl:
        L.append("<b>외국인 많이 산 종목</b> " + ", ".join(html.escape(r["name"]) for r in dl[:4]))
    ai = d.get("ai") or {}
    if ai.get("headline"):
        L.insert(1, f"<i>{html.escape(ai['headline'])}</i>\n")
    if ai.get("watch"):
        L.append("\n<b>다음 장에서 볼 것</b>\n" + "\n".join(f"• {html.escape(x)}" for x in ai["watch"][:3]))
    if url:
        L.append(f"\n<a href=\"{url}kr.html#market\">국내증시 페이지 열기</a>")
    return "\n".join(L)


def demo_data(cfg: dict) -> dict:
    """인터넷 없이 화면을 확인하는 가짜 데이터."""
    rng = np.random.default_rng(11)
    k = cfg["kr"]
    q = lambda t, n, p: {"ticker": t, "name": n, "price": p, "chg_pct": float(rng.normal(0, 1.2)), "date": "2026-12-18"}  # noqa: E731
    d = {"demo": True, "demo_noauto": True, "generated_kst": "2026-12-18 16:10", "market_date": "2026-12-18", "dart_key": True}
    d["indices"] = [q(t, n, p) for (t, n), p in zip(k["indices"].items(), [5150.5, 746.9])]
    d["overnight"] = [{**q(t, n, p), "date": "2026-12-17"} for (t, n), p in zip(k["overnight"].items(), [6810, 23120, 6020, 25500])]
    d["macro"] = [q(t, n, p) for (t, n), p in zip(k["macro"].items(), [1347.0, 161.5, 80.7, 4380])]
    d["sparks"] = {x["ticker"]: list(x["price"] * (1 + np.cumsum(rng.normal(0, .008, 22)))) for x in d["indices"] + d["macro"]}
    d["charts"] = []
    for x in d["indices"]:
        day = [f"{9 + i // 12:02d}:{i % 12 * 5:02d}" for i in range(78)]
        y = list(np.round(x["price"] / (1 + x["chg_pct"] / 100) * (1 + np.cumsum(rng.normal(x["chg_pct"] / 7800, .0012, 78))), 2))
        y[-1] = x["price"]
        mon = list(np.round(x["price"] * (1 + np.cumsum(rng.normal(0, .01, 22))[::-1] * -1), 2))
        yr = list(np.round(x["price"] * (1 + np.cumsum(rng.normal(0, .01, 252))[::-1] * -1), 2))
        d["charts"].append({"t": x["ticker"], "n": x["name"], "p": x["price"], "ch": round(x["chg_pct"], 2), "r": {
            "d": {"x": day, "y": y, "b": round(x["price"] / (1 + x["chg_pct"] / 100), 2)},
            "m": {"x": [f"2026-11-{i + 1:02d}" for i in range(22)], "y": mon, "b": mon[0]},
            "y": {"x": [f"2026-{1 + i // 21 % 12:02d}-{1 + i % 21:02d}" for i in range(252)], "y": yr, "b": yr[0]}}})
    caps = [3600000, 1500000, 900000, 600000, 500000, 450000, 400000, 380000, 300000, 290000]
    d["stocks"] = []
    for i, (c, (n, m)) in enumerate(k["fallback_stocks"].items()):
        ch = float(rng.normal(0, 2.2))
        d["stocks"].append({"t": n, "n": c, "m": m, "c": caps[i] if i < len(caps) else float(rng.integers(30000, 280000)), "p": float(rng.integers(20, 900)) * 1000,
                            "ch": round(ch, 2), "w": round(ch + rng.normal(0, 3), 2), "m1": round(rng.normal(0, 8), 2), "ytd": round(rng.normal(10, 25), 2),
                            "tv": float(rng.integers(500, 30000)) * 100})
    # 30거래일 (최근 날짜부터). 주말은 건너뜀
    import datetime as _dt
    days, t = [], _dt.date(2026, 12, 18)
    while len(days) < 30:
        if t.weekday() < 5:
            days.append(t.isoformat())
        t -= _dt.timedelta(days=1)
    d["flows"], d["program"] = {}, {}
    for key, sc in (("kospi", 1.0), ("kosdaq", 0.35)):
        rows = []
        for i, day in enumerate(days):
            frg = round(rng.normal(-600 + i * 40, 2600) * sc)  # 최근 들어 외국인이 사는 쪽으로 돌아선 모양
            parts = {"fin": rng.normal(0, 900), "ins": rng.normal(0, 150), "trust": rng.normal(-80, 300), "bank": rng.normal(0, 60),
                     "etcfin": rng.normal(0, 60), "pension": rng.normal(250, 400)}
            parts = {k2: round(v * sc) for k2, v in parts.items()}
            inst = sum(parts.values())
            corp = round(rng.normal(0, 250) * sc)
            rows.append({"date": day, "frg": frg, "inst": inst, "ind": -(frg + inst + corp), "corp": corp, **parts})
        d["flows"][key] = rows
        pr = []
        for r in rows:
            arb, non = round(rng.normal(0, 300) * sc), round((r["frg"] * 0.6 + rng.normal(0, 800)) * sc)
            buy = round(abs(rng.normal(30000, 4000)) * sc)
            pr.append({"date": r["date"], "arb": arb, "non": non, "tot": arb + non, "buy": buy, "sell": buy - arb - non})
        d["program"][key] = pr
    d["filings"] = [{"name": n, "code": c, "mkt": "코스피", "title": t, "date": "20261218", "by": n, "imp": i < 3, "link": "https://dart.fss.or.kr/"}
                    for i, (n, c, t) in enumerate([("삼성전자", "005930", "자기주식취득결과보고서"), ("한화오션", "042660", "단일판매ㆍ공급계약체결"),
                                                    ("셀트리온", "068270", "연결재무제표기준영업(잠정)실적(공정공시)"), ("현대차", "005380", "임원ㆍ주요주주특정증권등소유상황보고서"),
                                                    ("NAVER", "035420", "기업설명회(IR)개최(안내공시)")])]
    d["news"] = [{"title": t, "source": s, "link": "https://example.com", "time": "2026-12-18T06:30:00+00:00"} for t, s in [
        ("코스피, 외국인 매수에 5,150선 회복…반도체주 강세", "한국경제 증권"), ("SK하이닉스, HBM 수주 기대에 장중 신고가", "매일경제 증권"),
        ("원/달러 환율 1,340원대 마감", "연합뉴스 경제"), ("코스닥 바이오주 약세…금리 부담", "한국경제 증권"),
        ("내일 선물옵션 동시만기, 변동성 주의", "매일경제 증권"), ("조선주, 수주 소식에 일제히 상승", "연합뉴스 경제"), ("2차전지 업종, 차익 실현 매물", "한국경제 증권")]]
    d["feeds"] = k["news_feeds"]
    names = [(t, n) for m in k["themes"].values() for t, n in m.items()]
    d["themes"] = []
    for name, m in k["themes"].items():
        rs = [{"t": n, "n": t[:6], "ch": round(float(rng.normal(0, 2)), 2), "w": round(float(rng.normal(0, 4)), 2), "m1": round(float(rng.normal(0, 9)), 2)} for t, n in m.items()]
        avg = lambda key: round(sum(r[key] for r in rs) / len(rs), 2)  # noqa: E731
        d["themes"].append({"name": name, "ch": avg("ch"), "w": avg("w"), "m1": avg("m1"), "stocks": sorted(rs, key=lambda r: -r["ch"])})
    d["themes"].sort(key=lambda x: -x["ch"])
    pick = lambda: [{"name": n, "code": t[:6], "amt": float(rng.integers(50, 2500))} for t, n in rng.permutation(names)[:8]]  # noqa: E731
    d["deals"] = {m: {k2: sorted(pick(), key=lambda r: -r["amt"]) for k2 in ("frg_buy", "frg_sell", "inst_buy", "inst_sell")} for m in ("kospi", "kosdaq")}
    d["ai"] = {"headline": "외국인 반도체 매수에 코스피 강보합",
               "points": ["밤사이 미국 반도체 지수가 올라 삼성전자·SK하이닉스에 외국인 매수가 들어왔어요.", "조선·방산은 수주 기대로 강했고, 2차전지는 차익 실현으로 약했어요.", "원/달러 환율이 1,340원대로 올라 외국인 매수 폭은 크지 않았어요."],
               "foreign": "외국인은 오늘 반도체 대형주를 사고 2차전지를 팔았어요. 최근 10일 합계로는 아직 순매도라 방향이 바뀌었다고 보기엔 일러요.",
               "theme": "1주 기준으로 조선·방산·전력기기에 돈이 몰리고 2차전지·바이오에서는 빠지는 흐름이에요. 오늘 하루 반도체가 따라붙었어요.",
               "watch": ["오늘 밤 미국 반도체 지수", "원/달러 1,350원 돌파 여부", "내일 선물옵션 동시만기 변동성"]}
    d["problems"] = []
    return d


def main():
    demo = "--demo" in sys.argv
    cfg = load_config()
    if demo:
        d = demo_data(cfg)
    else:
        d = kr.collect(cfg, safe)
        d["feeds"] = cfg["kr"].get("news_feeds", [])
        d["holiday"] = d.get("market_date") != now_kst().strftime("%Y-%m-%d")
        d["failed"] = sorted(FAILED)
        d["problems"] = tidy_problems()
    out_dir = ROOT / ("demo_output" if demo else "docs")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "kr.html").write_text(render_kr(d), encoding="utf-8")
    from .main import page_url
    msg = build_message(d, "" if demo else page_url())
    (out_dir / "telegram_preview_kr.txt").write_text(msg, encoding="utf-8")
    if not demo and cfg["kr"].get("telegram") and not d.get("holiday") and "--no-send" not in sys.argv:
        err = send_telegram(msg)
        if err:
            PROBLEMS.append(f"텔레그램 전송 실패: {err}")
    print(msg)
    print(f"\n완료: {out_dir / 'kr.html'} · 문제 {len(d.get('problems') or [])}건")


if __name__ == "__main__":
    main()
