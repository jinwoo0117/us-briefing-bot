"""브리핑 봇 실행 파일.

    python -m briefing.main            # 실제 실행 (자료 수집 → 텔레그램 + 웹페이지)
    python -m briefing.main --demo     # 가짜 데이터로 화면만 확인 (인터넷 필요 없음)
    python -m briefing.main --no-send  # 텔레그램은 보내지 않고 웹페이지만 만들기
"""
import json
import os
import re
import sys

import json as _json
from datetime import timedelta

from . import (econ_detail, releases, fedwatch, holders, valuation, breaking, chain, earn_move, weekly, live, calendar_events, caps, congress, digest, dividends, seohak, econ_fc, estimates, etf, etf_hold, fedspeak, options_store, feeds, fundamentals, insider, lite, llm, macro, market, moneyflow, options,
               prices, reddit, screener, sec, sentiment, themes, universe)
from .render_html import MOVED, render_page, write_manifests
from .telegram import build_message, build_weekly, send_telegram
from .util import FAILED, NY, PROBLEMS, ROOT, load_config, load_state, now_kst, now_utc, safe, save_state, tidy_problems


CAL_DAYS = 90  # 일정 화면에 보여 줄 앞으로의 날 수 (FOMC·휴장일·실적·경제지표)


def page_url() -> str:
    if os.environ.get("PAGE_URL"):
        return os.environ["PAGE_URL"]
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in repo:
        owner, name = repo.split("/", 1)
        return f"https://{owner.lower()}.github.io/{name}/"
    return ""


def numbers_text(d: dict) -> str:
    lines = []
    for group in ("us", "futures", "macro_q"):
        for q in d.get(group) or []:
            if q["ticker"] in ("^TNX", "^TYX"):
                continue  # 금리는 아래에서 FRED 값으로 넣음
            lines.append(f"{q['name']}: {q['price']:,.2f} ({q['chg_pct']:+.2f}%)")
    for r in d.get("rates") or []:
        lines.append(f"{r['name']}: {r['value']:.2f}%" + (f" (전 거래일보다 {r['bp']:+.0f}bp)" if r["bp"] is not None else "") + f" [{r['date'][5:]} 기준]")
    if d.get("vix"):
        lines.append(f"VIX: {d['vix']['price']:.2f} ({d['vix']['chg_pct']:+.2f}%)")
    if d.get("fg"):
        lines.append(f"CNN 공포탐욕지수: {d['fg']['score']} ({d['fg']['rating']})")
    for s in sorted(d.get("sectors") or [], key=lambda x: -x["chg_pct"]):
        lines.append(f"섹터 {s['name']}({s['etf']}): {s['chg_pct']:+.2f}%")
    movers = sorted((r for r in d.get("uni_rows", []) if r.get("ch") is not None and (r.get("dv") or 0) > 5e8),
                    key=lambda r: r["ch"])
    if movers:
        lines.append("크게 내린 대형주: " + ", ".join(f"{r['t']} {r['ch']:+.1f}%" for r in movers[:6]))
        lines.append("크게 오른 대형주: " + ", ".join(f"{r['t']} {r['ch']:+.1f}%" for r in movers[-6:][::-1]))
    return "\n".join(lines)


def collect(cfg: dict, state: dict) -> dict:
    d = {"generated_kst": now_kst().strftime("%Y-%m-%d %H:%M"), "page_url": page_url()}
    ny_today = now_kst().astimezone(NY).date()

    # 1) 종목 목록 + 가격을 한꺼번에 받기 (야후 요청을 줄이려고 한 번에 모음)
    uni = safe("종목 목록", universe.build, cfg, default={}) or {}
    groups = [cfg["us_indices"], cfg["futures"], cfg["global_indices"], cfg["macro_quotes"], cfg["vix_term"],
              {"^VIX": "VIX"}, {k: v["name"] for k, v in cfg["sectors"].items()}]
    extra = [t for g in groups for t in g] + chain.tickers(cfg["valuechain"], "kr")
    frames = safe("가격 수집", prices.download_all, extra + list(uni), default={}) or {}

    q = lambda m: prices.quotes_from(frames, m)  # noqa: E731
    d["us"], d["futures"] = q(cfg["us_indices"]), q(cfg["futures"])
    d["global"], d["macro_q"] = q(cfg["global_indices"]), q(cfg["macro_quotes"])
    d["vix_term"] = q(cfg["vix_term"])
    vix = q({"^VIX": "VIX"})
    d["vix"] = vix[0] if vix else None
    d["fg"] = safe("공포탐욕지수", market.get_fear_greed)
    sq = {x["ticker"]: x for x in q({**{k: v["name"] for k, v in cfg["sectors"].items()},
                                     **{t: t for v in cfg["sectors"].values() for t in v["leaders"]}})}
    d["sectors"] = [{
        "etf": etf, "name": v["name"], "chg_pct": sq[etf]["chg_pct"],
        "leaders": [{"ticker": t, "chg_pct": sq[t]["chg_pct"]} for t in v["leaders"] if t in sq],
    } for etf, v in cfg["sectors"].items() if etf in sq]
    d["market_date"] = market.last_trading_day(d["us"])
    # 주말이거나 휴장일일 때만 '휴장'. 평일에 장 열리기 전이나 장중에 직접 실행하면 날짜가 달라도 휴장이 아님
    closed = ny_today.weekday() >= 5 or ny_today.isoformat() in calendar_events.HOLIDAYS
    d["holiday"] = bool(d["market_date"]) and d["market_date"] != ny_today.isoformat() and closed

    d["charts"] = market.index_charts(frames, safe("지수 하루 흐름", market.index_bars))
    d["sparks"] = market.sparks(frames, [*cfg["us_indices"], "^TNX", "KRW=X"])

    # 2) 종목별 지표 + 시가총액 → 히트맵·거래대금·검색에 쓰는 표
    met = {t: safe(f"{t} 지표", prices.metrics, frames[t]) for t in uni if t in frames}
    met = {t: m for t, m in met.items() if m}
    last = {t: m["p"] for t, m in met.items()}
    cap = safe("시가총액", caps.market_caps, uni, last, state, default={}) or {}
    # 재무지표·회사 소개 (하루 최대 160종목씩 새로 받음)
    fundamentals.set_cfg(cfg)
    d["_fund"] = safe("재무 정보", fundamentals.refresh, uni, cap, default={}) or {}
    cap = safe("시가총액 보정", caps.with_yahoo, uni, cap, last, d["_fund"], default=cap) or cap
    rows = []
    for t, u in uni.items():
        m = met.get(t)
        if not m:
            continue
        rows.append({"t": t, "n": u["n"], "s": u["s"], "g": u["g"], "etf": u.get("etf", False), "c": cap.get(t),
                     **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()
                        if k in ("p", "ch", "w", "m1", "m3", "ytd", "dv", "dv20", "vr", "rsi", "ma20", "ma50", "ma200", "hi52", "lo52", "f1", "f5")}})
    # 히트맵 칸 크기: 시가총액이 있으면 그것, 없으면 20일 평균 거래대금으로 대신 추정
    ratios = sorted(r["c"] / r["dv20"] for r in rows if r.get("c") and r.get("dv20"))
    k = ratios[len(ratios) // 2] if ratios else 150.0
    for r in rows:
        r["hw"] = r["c"] or ((r.get("dv20") or 0) * k) or None
    safe("주식 종류 정리", caps.share_classes, uni, rows)
    if rows and sum(1 for r in rows if r["c"]) < len(rows) * 0.5:
        PROBLEMS.append("히트맵: 시가총액을 대부분 못 받아 20일 거래대금으로 칸 크기를 대신 정했어요")
    d["uni_rows"] = rows
    d["rotation"] = safe("섹터 로테이션", sentiment.rotation, frames, cfg["sectors"], default=[]) or []
    d["breadth"] = safe("시장 폭", sentiment.breadth, rows, met, d.get("market_date"), default={}) or {}
    d["themes"] = safe("주도테마", themes.build, cfg.get("themes"), rows, default=[]) or []
    d["chain"] = safe("밸류체인", chain.build, cfg["valuechain"], frames, rows, default={}) or {}
    d["mflow"] = safe("돈의 흐름", moneyflow.summary, frames, d["themes"], default={}) or {}
    d["hot"] = safe("돈 몰린 업종", moneyflow.hot_sectors, rows, default=[]) or []
    dcache = safe("배당 기록", dividends.refresh, cfg, uni, default={}) or {}
    d["seohak"] = safe("서학개미", lambda: seohak.build(seohak.load_or_refresh(), uni), default={}) or {}
    d["reddit"] = safe("미국 개미", lambda: reddit.build(reddit.refresh(ny_today.isoformat()), uni, d["seohak"], cfg.get("reddit_skip")), default={}) or {}
    d["divs"] = safe("배당 일정", dividends.build, cfg, dcache, {r["t"]: r["p"] for r in rows}, default={}) or {}
    d["_series"] = {t: {"d": [x.strftime("%Y-%m-%d") for x in frames[t].index[-252:]],
                        "c": [round(float(v), 2) for v in frames[t]["Close"].iloc[-252:]]}
                    for t in uni if t in frames}

    # ETF 투자 화면: 월간 가격 파일 + 대표 목록
    safe("적립식 월간 가격", etf.refresh, cfg, uni, ny_today.isoformat())
    d["etf"] = safe("ETF 목록", etf.table, cfg, frames, uni, d["_fund"], etf.load, default={}) or {}
    held = safe("ETF 구성", etf_hold.refresh, cfg, uni, ny_today)
    d["etf_hold"] = held if held is not None else etf_hold.shown(etf_hold.load())

    for r in rows:
        f = d["_fund"].get(r["t"], {})
        if f.get("earn"):
            r["ed"] = f["earn"]
        fin = f.get("fin") or {}
        if fin.get("shortPercentOfFloat") is not None:  # 공매도 잔고 비율 (유통주식 대비, %)
            r["si"] = round(fin["shortPercentOfFloat"] * 100, 2)
        if fin.get("shortRatio") is not None:  # 공매도를 다 갚는 데 걸리는 날 수
            r["sr"] = round(fin["shortRatio"], 1)
        if isinstance(fin.get("trailingPE"), (int, float)) and fin["trailingPE"] > 0:  # 히트맵 PER 색
            r["pe"] = round(fin["trailingPE"], 1)
        elif not r["etf"] and (fin.get("trailingEps") or 0) < 0:
            r["pe"] = -1  # 적자

    # 3) 옵션 (여러 종목 미리 계산)
    d["options"] = safe("옵션", options_store.run, cfg.get("options_symbols", []), uni, cap, met, ny_today, default={}) or {}
    d["opt_index"] = options_store.load_index()
    d["opt_core"] = cfg.get("options_symbols", [])

    # 4) 연준·경제지표·공시
    d["fed"] = safe("연준", macro.fed_news, default=[])
    d["fred"] = safe("FRED 지표", macro.fred_latest, cfg["fred_series"], default=[])
    d["rates"] = macro.rates(d["fred"], d["macro_q"])
    econ = safe("발표 일정", macro.release_calendar, cfg["calendar_keywords"], CAL_DAYS + 7, 7, default=[]) or []
    econ = calendar_events.fill_econ(econ, ny_today - timedelta(days=7), ny_today + timedelta(days=CAL_DAYS))  # FRED가 아직 내년 일정을 안 실었을 때
    d["calendar"] = [c for c in econ if ny_today.isoformat() <= c["date"] <= (ny_today + timedelta(days=7)).isoformat()]
    d["events"] = safe("일정", calendar_events.build, ny_today - timedelta(days=7), ny_today + timedelta(days=CAL_DAYS), econ,
                       d["_fund"], cap, {t: u["n"] for t, u in uni.items()}, default=[]) or []
    # 실적 예상치 (곧 발표하는 회사만): 종목 화면 파일과 일정에 붙임
    est = safe("실적 예상치", estimates.refresh, d["_fund"], ny_today, default={}) or {}
    d["_est"] = est
    # 실적 달력: 지난 분기 전체 결과(예상 vs 실제)와 3주 안 발표 예정 (한 번에 100개씩)
    d["_season"] = safe("실적 달력", estimates.season, set(uni), ny_today, default={}) or {}
    estimates.reaction(d["_season"], d.get("_series") or {})
    for ev in d["events"]:
        nx = (d["_season"].get(ev.get("t")) or {}).get("next") or {}
        if ev["type"] == "earn" and not ev.get("x") and nx.get("d") == ev["d"] and nx.get("est") is not None:
            ev["x"] = {"eps": nx["est"]}
    for ev in d["events"]:
        if ev["type"] == "earn" and ev.get("t") in est and est[ev["t"]].get("earn") == ev["d"]:
            ev["x"] = estimates.short(est[ev["t"]])
    # 경제지표 예상치 (ForexFactory 주간 일정): 일정과 경제·연준 화면에 붙임
    d["econ_fc"] = safe("경제지표 예상치", econ_fc.refresh, ny_today, default=[]) or []
    econ_fc.attach(d["events"], d["econ_fc"])
    # 실적 전 옵션이 예상한 움직임 vs 실제 (earn_move.py) · 금리·달러 그림판 · 주간 리포트 (weekly.py)
    spots = {t: (m or {}).get("p") for t, m in met.items()}
    emv = safe("실적 예상 변동폭", earn_move.refresh, d["_season"], cap, spots, ny_today)
    d["emove"] = earn_move.board(emv if emv is not None else earn_move.load(), d["_season"], d.get("market_date") or ny_today.isoformat())
    d["curve"] = safe("금리 곡선", macro.curve)
    d["signals"] = safe("시중 자금과 경기 신호", macro.money_signals, default={}) or {}
    d["fedwatch"] = safe("금리 확률", fedwatch.fetch, ny_today, default={}) or {}
    spx = frames["^GSPC"]["Close"].dropna() if "^GSPC" in frames else []
    d["valuation"] = safe("증시 PER", valuation.fetch, float(spx.iloc[-1]) if len(spx) else None, ny_today, default={}) or {}
    d["econ2"] = safe("물가·고용", econ_detail.prices_jobs, default={}) or {}
    d["releases"] = safe("경제지표 속 보기", releases.fetch, default=[]) or []
    d["real"] = safe("실질금리", econ_detail.real_rates, default={}) or {}
    d["mlines"] = macro.lines(frames, [t for t, *_ in weekly.MACRO])
    d["weekly"] = safe("주간 리포트", weekly.build, frames, d, cfg, default={}) or {}
    d["filings_all"] = safe("SEC 공시", sec.latest_filings, default={}) or {}
    d["filings"] = d["filings_all"].get("8-K", [])

    # 5) 임원 매매·13F
    d["insider"] = safe("임원 매매", insider.insider_trades, cfg["insider_min_buy_k"], cfg["insider_min_sell_k"],
                        default={"buys": [], "sells": [], "failed": ["매수", "매도"]})
    c13 = ROOT / "state" / "13f.json"
    try:
        cache13 = _json.loads(c13.read_text(encoding="utf-8")) if c13.exists() else {}
    except Exception:  # noqa: BLE001
        cache13 = {}
    pf = safe("13F", sec.guru_portfolios, cfg["gurus"], cache13, state.get("13f_seen", []),
              default={"funds": [], "consensus": {}, "seen": []})
    d["funds"], d["consensus"], d["funds_failed"] = pf["funds"], pf["consensus"], pf.get("failed", [])
    d["guru_changes"] = [f for f in pf["funds"] if f.get("new")]
    state["13f_seen"] = list(dict.fromkeys(state.get("13f_seen", []) + pf["seen"]))
    c13.write_text(_json.dumps(cache13, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    d["_holders"] = safe("종목별 투자 대가", holders.build, d["funds"], cache13, uni) if d["funds"] else None

    # 의회 의원 거래
    d["congress"] = safe("의회 거래", congress.trades, default=[]) or []
    d["congress_sum"] = congress.summary(d["congress"])

    # 심리·수급: AAII 개인투자자 심리, CFTC 선물 포지션(COT)
    d["aaii"] = safe("AAII 심리", sentiment.aaii, ny_today)
    d["cot"] = safe("COT 선물 포지션", sentiment.cot, default=[]) or []

    # 머니플로우 (추정)
    d["flows"] = {"sectors": moneyflow.sector_flows(rows), "lev": moneyflow.leveraged_sentiment(rows),
                  "opt": moneyflow.option_flows(d["options"])}

    # 6) 종목발굴
    d["screens"] = safe("종목발굴", screener.run, uni, met, d["insider"].get("buys", []), default={}) or {}

    # 7) 뉴스: 전부 번역 + AI 요약
    heads = safe("뉴스", feeds.headlines, cfg["news_feeds"], default=[]) or []
    d["news"] = safe("뉴스 번역", llm.translate_headlines, heads, cfg, default=heads) or heads
    # 연준 인사 발언 (fedspeak.py): 실패하면 저장해 둔 지난 발언을 보여 줌
    said = safe("연준 인사 발언", fedspeak.refresh, cfg, heads, ny_today)
    safe("연준 점도표·일정", fedspeak.extras, cfg, ny_today)
    d["fedspeak"] = fedspeak.board(said if said is not None else fedspeak.load()["items"], cfg, ny_today)
    d["digest"] = digest.build(d)
    upcoming = "\n".join(f"{e['d']} {e['title']} {e.get('time') or ''}" for e in d["events"]
                          if e["d"] >= ny_today.isoformat() and e["imp"] >= 2)[:1500]
    story = safe("AI 시장 요약", llm.market_story, numbers_text(d) + "\n" + "\n".join(d["digest"]), heads, d["fed"], cfg, upcoming) or {}
    story["reasons"] = [tidy_refs(x) for x in story.get("reasons") or []]
    story = keep_story(story, d.get("market_date"))
    why = {}
    for n in story.get("news", []):
        try:
            why[int(n["i"])] = n.get("why", "")
        except (KeyError, ValueError, TypeError):
            pass
    for i, n in enumerate(d["news"]):
        n["i"] = i
        n["why"] = why.get(i, "")
        n["top"] = i in why
    breaking.mark(d["news"], now_utc())
    d["theme_news"] = safe("뉴스 관심도", theme_news, cfg, d, ny_today.isoformat(), default={}) or {}
    fed_map = {f"F{i}": f for i, f in enumerate(d["fed"])}
    fed_out = []
    for f in story.get("fed", []):
        src = fed_map.get(str(f.get("i")))
        if src:
            fed_out.append({**src, "ko": f.get("ko", ""), "point": f.get("point", "")})
    if not fed_out and d["fed"]:
        fed_out = [{**f, "ko": k, "point": ""} for f, k in zip(d["fed"], llm.translate([f["title"] for f in d["fed"]]))]
    d["story"] = {"headline": story.get("headline", ""), "reasons": story.get("reasons", []), "fed": fed_out,
                  "summary": story.get("summary", []), "watch": story.get("watch", [])}

    # 8) 투자 대가들의 새 글
    posts = safe("대가 새 글", feeds.new_expert_posts, cfg["experts"], state, default=[]) or []
    for p in posts:
        s = safe("대가 글 요약", llm.expert_summary, p["source"], p["title"], p["text"], cfg) or {}
        p.update(title_ko=s.get("title_ko") or (llm.translate([p["title"]]) or [p["title"]])[0],
                 summary=s.get("summary", []), takeaway=s.get("takeaway", ""))
        p.pop("text", None)
    d["experts"] = posts
    d["failed"] = sorted(FAILED)
    safe("회사 소개", fundamentals.profiles, d["_fund"], uni, cap)
    return d


def theme_news(cfg: dict, d: dict, day: str) -> dict:
    """테마별 기사 수를 오늘 기록에 더하고 최근 30일 추이를 돌려줍니다."""
    ths = cfg.get("themes") or {}
    counts = themes.count_news(ths, cfg.get("theme_keywords"), {r["t"]: r["n"] for r in d["uni_rows"]}, d["news"])
    return themes.trend(themes.save_news(day, counts, len(d["news"])), ths, day)


def tidy_refs(text) -> str:
    """AI가 근거 번호를 [뉴스 헤드라인 53], [38, 51]처럼 다르게 써도 [53], [38][51]로 맞춤 (그래야 기사 링크가 됨)."""
    return re.sub(r"\[(?:[가-힣]+\s*)*#?(\d+(?:\s*,\s*(?:[가-힣]+\s*)*#?\d+)*)\]",
                  lambda m: "".join(f"[{n}]" for n in re.findall(r"\d+", m[1])), str(text))


def keep_story(story: dict, market_date) -> dict:
    """잘 나온 AI 요약을 저장해 두고, 같은 거래일에 다시 돌렸을 때 AI가 실패하면 그 요약을 씁니다."""
    path = ROOT / "state" / "story.json"
    if story.get("summary"):
        keep = {k: story.get(k) for k in ("headline", "summary", "watch", "reasons")}
        keep["reasons"] = [re.sub(r"\s*\[\d+\]", "", str(x)) for x in keep["reasons"] or []]  # 기사 번호는 실행마다 달라짐
        path.write_text(json.dumps({"market_date": market_date, **keep}, ensure_ascii=False, indent=1), encoding="utf-8")
        return story
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.pop("market_date", None) == market_date:
            return {**story, **old}
    return story


def main():
    demo = "--demo" in sys.argv
    cfg = load_config()
    if not demo:
        from .secrets_check import check
        check()
    if demo:
        from .demo import demo_data
        d = demo_data(cfg)
        state = {}
    else:
        state = load_state()
        d = collect(cfg, state)
    d["problems"] = tidy_problems()

    out_dir = ROOT / ("demo_output" if demo else "docs")
    (out_dir / "archive").mkdir(parents=True, exist_ok=True)
    # 실시간 주도주: 자료는 Cloudflare 중계 서버(config의 live_url)가 1분마다 모음. 데모는 가짜 하루를 파일로
    d["live_url"] = "" if demo else (cfg.get("live_url") or "").rstrip("/")
    if demo:
        live.demo(out_dir / "live")
    else:
        safe("실시간 주도주 테마표", live.write_themes, out_dir / "live", cfg)
    if d.get("_fund") or d.get("_series"):
        uni_s = {r["t"]: {"s": r["s"]} for r in d.get("uni_rows", [])}
        fundamentals.stock_files(d.get("_fund", {}), uni_s, out_dir / "stocks", d.get("_series"),
                                 fundamentals.sector_medians(d.get("_fund", {}), uni_s), d.get("_est"), d.get("_holders"))
    if d.get("market_date"):  # 달력에서 열 수 있는 지난 브리핑 날짜 (오늘 것 포함)
        d["archive"] = sorted({p.stem for p in (out_dir / "archive").glob("20??-??-??.html")} | {d["market_date"]})
    d["has_kr"] = (out_dir / "kr.html").exists()  # 국내증시 페이지가 생긴 뒤부터 전환 버튼을 보여 줌
    (out_dir / "index.html").write_text(render_page(d), encoding="utf-8")
    write_manifests(out_dir)
    (out_dir / "b.html").write_text(MOVED, encoding="utf-8")  # 예전 B안 주소로 와도 같은 화면이 열리게
    if d.get("market_date"):
        (out_dir / "archive" / f"{d['market_date']}.html").write_text(render_page(d, archive=True), encoding="utf-8")

    msg = build_message(d)
    wmsg = build_weekly(d) if weekly.is_week_end(d) or demo else ""  # 그 주 마지막 거래일 기준이면 주간 리포트도 따로
    (out_dir / "telegram_preview.txt").write_text(msg + ("\n\n────────\n\n" + wmsg if wmsg else ""), encoding="utf-8")
    if not demo:
        once = ROOT / "state" / "no_send_once"  # 이 파일이 있으면 이번 한 번만 텔레그램을 보내지 않음
        if once.exists():
            once.unlink()
        elif "--no-send" not in sys.argv:
            err = send_telegram(msg)
            if err:
                PROBLEMS.append(f"텔레그램 전송 실패: {err}")
            if wmsg:
                err = send_telegram(wmsg)
                if err:
                    PROBLEMS.append(f"주간 리포트 전송 실패: {err}")
        d["problems"] = tidy_problems()
        (ROOT / "state" / "last_run.json").write_text(
            json.dumps({k: d.get(k) for k in ("generated_kst", "market_date", "problems")}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        save_state(state)
        safe("짧은 리포트용 자료", lite.save, d)
    print("완료. 문제", len(PROBLEMS), "건")


if __name__ == "__main__":
    main()
