"""텔레그램 요약 메시지 만들기·보내기."""
import html
import re
import os

import requests

from .breaking import leads
from .util import DISCLAIMER

UP, DOWN = "🔺", "🔻"


def _arrow(p):
    return UP if p and p > 0 else (DOWN if p and p < 0 else "▪️")


def _e(s) -> str:
    return html.escape(str(s or ""))


def _money(v):
    if v is None:
        return "-"
    return f"${v / 1e9:,.1f}B" if v >= 1e9 else f"${v / 1e6:,.0f}M"


def build_message(d: dict) -> str:
    L = []
    url = d.get("page_url") or ""
    L.append(f"<b>🇺🇸 미국증시 마감 브리핑</b> ({_e(d.get('market_date'))} 장)")
    if d.get("holiday"):
        L.append("⚠️ 오늘은 미국 휴장일이라 마지막 거래일 기준입니다.")
    st = d.get("story") or {}
    if st.get("headline"):
        L.append(f"\n<b>📌 {_e(st['headline'])}</b>")
    for r in st.get("reasons", [])[:4]:
        L.append(f"• {_e(r)}")
    if not st.get("reasons"):
        L += [f"• {_e(x)}" for x in d.get("digest", [])[:4]]

    L.append("\n<b>지수</b>")
    for q in d.get("us", []):
        L.append(f"{_arrow(q['chg_pct'])} {_e(q['name'])} {q['price']:,.2f} ({q['chg_pct']:+.2f}%)")
    extra = []
    if d.get("vix"):
        extra.append(f"VIX {d['vix']['price']:.1f} ({d['vix']['chg_pct']:+.1f}%)")
    if d.get("fg"):
        extra.append(f"공포탐욕 {d['fg']['score']} {_e(d['fg']['rating'])}")
    if extra:
        L.append("😨 " + " · ".join(extra))
    b, a = d.get("breadth") or {}, d.get("aaii")
    mood = []
    if b.get("a200") is not None:
        mood.append(f"200일선 위 {b['a200']:.0f}%" + (f"(50일선 {b['a50']:.0f}%)" if b.get("a50") is not None else ""))
    if b.get("hi") is not None:
        mood.append(f"신고가 {b['hi']}·신저가 {b.get('lo', 0)}")
    if a:
        mood.append(f"AAII 낙관 {a['bull']:.0f}%/비관 {a['bear']:.0f}%")
    if mood:
        L.append("📊 " + " · ".join(mood))
    mq = {q["ticker"]: q for q in d.get("macro_q", [])}
    parts = [f"{r['short']} {r['value']:.2f}%" + (f"({r['bp']:+.0f}bp, " if r["bp"] is not None else "(") + f"{r['src']} {r['date'][5:]})"
             for r in d.get("rates", []) if r["id"] == "DGS10"]
    parts += [f"{label} {mq[t]['price']:,.2f}({mq[t]['chg_pct']:+.1f}%)"
             for t, label in (("DX-Y.NYB", "달러"), ("KRW=X", "환율"), ("CL=F", "유가"), ("GC=F", "금")) if t in mq]
    if parts:
        L.append("💵 " + " · ".join(parts))
    secs = sorted(d.get("sectors", []), key=lambda s: -s["chg_pct"])
    if secs:
        L.append(f"🏭 강한 섹터 {secs[0]['name']} {secs[0]['chg_pct']:+.1f}% / 약한 섹터 {secs[-1]['name']} {secs[-1]['chg_pct']:+.1f}%")

    rows = [r for r in d.get("uni_rows", []) if not r.get("etf") and r.get("dv")]
    if rows:
        L.append("\n<b>💰 거래대금 상위</b>")
        for r in sorted(rows, key=lambda r: -r["dv"])[:5]:
            L.append(f"{_arrow(r['ch'])} {r['t']} {_money(r['dv'])} ({r['ch']:+.1f}%)")

    if d.get("themes"):
        L.append("\n<b>🔥 주도테마</b> (종목 평균)")
        for i, x in enumerate(d["themes"][:3], 1):
            week = f", 1주 {x['w']:+.1f}%" if x.get("w") is not None else ""
            L.append(f"{i}. {_e(x['name'])} {x['ch']:+.1f}%{week} · 대장주 {x['lead']['t']} {x['lead']['ch']:+.1f}%")

    sc = d.get("screens") or {}
    picks = []
    for key, label in (("newhigh", "신고가"), ("volume", "거래량 급증"), ("golden", "골든크로스"), ("insider", "임원 매수")):
        if sc.get(key):
            picks.append(f"{label}: " + ", ".join(r["t"] for r in sc[key][:5]))
    if picks:
        L.append("\n<b>🔎 종목발굴</b>")
        L += [f"• {_e(p)}" for p in picks]

    for sym in ("SPY", "QQQ"):
        o = (d.get("options") or {}).get(sym)
        if not o:
            continue
        gx = "플러스" if o["gex_total_b"] > 0 else "마이너스"
        L.append(f"🎲 {sym} 감마 {gx}" + (f"·전환점 {o['zero_gamma']:,.0f}" if o.get("zero_gamma") else "") +
                 f" · 콜월 {o['call_wall']:,.0f} · 풋월 {o['put_wall']:,.0f} · 예상폭 ±{o['exp_move_pct']:.1f}%")

    allnews = leads(d.get("news", []))  # 속보 먼저, 같은 사건은 하나로
    hot = [n for n in allnews if n.get("brk")][:5]
    news = hot + ([n for n in allnews if n.get("top") and not n.get("brk")] or [n for n in allnews if n.get("imp") == 3 and not n.get("brk")])
    if news:
        L.append(f"\n<b>📰 주요 뉴스</b> (전체 {len(d.get('news', []))}건은 대시보드)")
        for n in news[:7]:
            t = _e(n.get("ko") or n.get("title"))
            head = "🚨[속보] " if n.get("brk") else "• "
            more = f" (외 {n['more']}곳)" if n.get("more") else ""
            L.append(head + (f"<a href=\"{_e(n['link'])}\">{t}</a>" if n.get("link") else t) + more)

    fed = st.get("fed", [])
    if fed:
        L.append("\n<b>🏦 연준</b>")
        L += [f"• {_e(f.get('ko') or f.get('title'))}" for f in fed[:3]]

    fil = [f for f in d.get("filings", []) if f["important"]]
    if fil:
        L.append(f"\n<b>📑 중요 공시</b> (전체 8-K {len(d.get('filings', []))}건)")
        L += [f"• {f['ticker']}: {_e(', '.join(f['items']))}" for f in fil[:6]]

    buys = d.get("insider", {}).get("buys", [])
    if buys:
        L.append("\n<b>🕵️ 임원 큰 매수</b>")
        L += [f"• {_e(b['ticker'])} {_e(b['value'])} ({_e(b['title'])}){' 👥' if b.get('cluster') else ''}" for b in buys[:3]]

    elif "매수" in d.get("insider", {}).get("failed", []):
        L.append("\n<b>🕵️ 임원 큰 매수</b>\n• 수집 실패 (다음 실행 때 다시 받아요)")

    for g in d.get("guru_changes", []):
        L.append(f"\n<b>🐋 {_e(g['name'])} 13F 공개</b>")
        L += [f"• {_e(m['act'])}: {_e(m['stock'])}" for m in (g.get("buys", [])[:3] + g.get("sells", [])[:2])]

    today = d.get("market_date") or ""
    up = [e for e in d.get("events", []) if e["d"] > today and e["imp"] >= 2][:7]
    if up:
        L.append("\n<b>🗓 다가오는 일정</b>")
        L += [f"• {e['d'][5:].replace('-', '/')} {_e(e['title'])}" + (f" ({_e(e['time'])})" if e.get("time") else "") for e in up]
    for w in st.get("watch", [])[:3]:
        L.append(f"👀 {_e(w)}")

    if url:
        L.append(f"\n👉 <a href=\"{_e(url)}#market\">대시보드</a> · <a href=\"{_e(url)}#heatmap\">히트맵</a> · "
                 f"<a href=\"{_e(url)}#discover\">종목발굴</a> · <a href=\"{_e(url)}#calendar\">일정</a> · <a href=\"{_e(url)}#sentiment\">심리·수급</a> · <a href=\"{_e(url)}#etf\">ETF 투자</a>")
    if d.get("problems"):
        L.append(f"\n<i>일부 자료 수집 실패 {len(d['problems'])}건 (대시보드 맨 아래 참고)</i>")
    L.append(f"\n<i>※ {DISCLAIMER}</i>")
    return "\n".join(L)


def build_weekly(d: dict) -> str:
    """금요일 장 마감 뒤(한국 토요일 아침) 따로 보내는 주간 리포트."""
    from .weekly import say
    w = d.get("weekly") or {}
    if not w.get("idx"):
        return ""
    L = [f"<b>🗓 주간 리포트</b> ({_e(w['from'][5:].replace('-', '/'))}~{_e(w['to'][5:].replace('-', '/'))})", f"<b>{_e(say(w))}</b>", ""]
    for x in w["idx"]:
        st = x.get("streak") or 0
        tail = f" · {abs(st)}주 연속 {'상승' if st > 0 else '하락'}" if abs(st) >= 2 else ""
        L.append(f"{_arrow(x['ch'])} {_e(x['n'])} {x['ch']:+.2f}%{tail}")
    if w.get("sectors"):
        s = w["sectors"]
        L.append(f"\n🏭 강한 섹터 " + ", ".join(f"{_e(x['n'])} {x['ch']:+.1f}%" for x in s[:2]) +
                 " / 약한 섹터 " + ", ".join(f"{_e(x['n'])} {x['ch']:+.1f}%" for x in s[::-1][:2]))
    if w.get("top"):
        L.append("🚀 많이 오른 큰 회사: " + ", ".join(f"{x['t']} {x['ch']:+.1f}%" for x in w["top"][:4]))
        L.append("🧊 많이 내린 큰 회사: " + ", ".join(f"{x['t']} {x['ch']:+.1f}%" for x in w["bottom"][:4]))
    if w.get("themes"):
        L.append("🔥 강한 테마: " + ", ".join(f"{_e(x['n'])} {x['w']:+.1f}%" for x in w["themes"][:3]))
    if w.get("macro"):
        L.append("💵 " + " · ".join(f"{_e(x['n'])} {x['v']:+.0f}bp" if x["unit"] == "bp" else f"{_e(x['n'])} {x['v']:+.1f}%" for x in w["macro"]))
    m = w.get("mood") or {}
    mood = []
    if m.get("fg"):
        mood.append(f"공포탐욕 {m['fg']['now']}" + (f" (1주 전 {m['fg']['week']})" if m["fg"].get("week") is not None else ""))
    if m.get("vix"):
        mood.append(f"VIX {m['vix']['prev']:.1f}→{m['vix']['now']:.1f}")
    if mood:
        L.append("😨 " + " · ".join(mood))
    nx = [x for x in w.get("next") or [] if x["ev"] or x["earn"]]
    if nx:
        L.append("\n<b>📅 다음 주 볼 것</b>")
        for x in nx:
            bits = [e["title"] for e in x["ev"][:3]] + ([("실적 " + ", ".join(x["earn"][:4]))] if x["earn"] else [])
            L.append(f"• {x['d'][5:].replace('-', '/')}({x['wd']}) " + _e(" · ".join(bits)))
    url = d.get("page_url") or ""
    if url:
        L.append(f"\n👉 <a href=\"{_e(url)}#weekly\">주간 리포트 그림으로 보기</a>")
    L.append(f"\n<i>※ {DISCLAIMER}</i>")
    return "\n".join(L)


def _chunks(text: str, size=3900):
    buf = ""
    for line in text.split("\n"):
        if len(buf) + len(line) + 1 > size:
            yield buf
            buf = ""
        buf += line + "\n"
    if buf.strip():
        yield buf


def send_telegram(text: str):
    """보내고, 실패하면 이유를 글자로 돌려줍니다 (성공하면 None).
    TELEGRAM_CHAT_ID에 쉼표로 여러 곳을 적으면 모두에게 보냅니다 (예: 8123456789,@my_channel)."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chats = [c.strip() for c in (os.environ.get("TELEGRAM_CHAT_ID") or "").split(",") if c.strip()]
    if not token or not chats:
        return "TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 없거나 잘못돼 보내지 않았어요"
    errors = []
    for n, chat in enumerate(chats, 1):
        err = _send_one(token, chat, text)
        if err:
            # 기록은 공개 저장소에 남으므로 채팅 ID 대신 순서만 적음
            hint = " → 이 ID가 맞는지, 봇에게 /start를 보냈는지 확인" if "chat not found" in err else ""
            errors.append(f"TELEGRAM_CHAT_ID의 {n}번째 값: {err.replace(chat, '***')}{hint}")
    return " / ".join(errors) or None


def _send_one(token, chat, text):
    for part in _chunks(text):
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={
                "chat_id": chat, "text": part, "parse_mode": "HTML", "disable_web_page_preview": True,
            }, timeout=30)
            if not r.ok:
                # HTML 꾸밈 때문에 거절되면 꾸밈 없이 한 번 더 보냄
                r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={
                    "chat_id": chat, "text": re.sub(r"<[^>]+>", "", part), "disable_web_page_preview": True,
                }, timeout=30)
        except Exception as e:  # noqa: BLE001
            return type(e).__name__
        if not r.ok:
            return f"{r.status_code} {r.text[:150]}"
    return None
