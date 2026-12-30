"""대시보드 웹페이지(HTML) 만들기. 휴대폰 화면 우선, 탭 구조.

화면에 그리는 일 대부분은 app_js.py가 하고, 여기서는 틀과 데이터를 넣습니다.
"""
import html
import json
import re
from datetime import date, datetime, timedelta

from .app_js import JS
from .etf_js import JS_ETF
from .div_js import JS_DIV
from .etfin_js import CSS_ETFIN, JS_ETFIN
from .tools_js import JS_TOOLS
from .live_js import CSS_LIVE, JS_LIVE
from .chain_js import CSS_CHAIN, JS_CHAIN, panel_chain
from .breaking import leads
from .calendar_events import HOLIDAYS
from .glossary import CATEGORIES, all_terms
from .screener import SCREENS
from .styles import CSS
from .render_extra import CSS_EXTRA, board_has, emove_card, fedspeak_card, macro_board, panel_reddit, panel_weekly, signals_card
from .render_macro import CSS_MACRO, econ2_card, fedwatch_card, fg_parts, real_card, valuation_card
from .mix_js import JS_MIX, panel_mix
from .util import DISCLAIMER, KST

GL = all_terms()
GL_ID = {g["t"]: g["id"] for g in GL}
WEEK = "월화수목금토일"
FONT = "https://fonts.googleapis.com/css2?family=Inter:wght@400..800&family=Noto+Sans+KR:wght@400..900&display=swap"


def e(s) -> str:
    return html.escape("" if s is None else str(s))


def num(v, nd=2):
    return "-" if v is None else f"{v:,.{nd}f}"


def pill(p, nd=2):
    if p is None:
        return '<span class="pill flat">-</span>'
    c = "up" if p > 0.005 else ("down" if p < -0.005 else "flat")
    arrow = "▲" if c == "up" else ("▼" if c == "down" else "")
    return f'<span class="pill {c}">{arrow}{abs(p):.{nd}f}%</span>'


def T(label: str, term: str | None = None) -> str:
    gid = GL_ID.get(term or label)
    return f'<button class="tm" data-id="{gid}">{e(label)}</button>' if gid else e(label)


def row(name, value, chg, term=None, sub=""):
    sub_html = f'<div class="sm">{sub}</div>' if sub else ""
    return (f'<div class="row"><div class="nm">{T(name, term) if term else e(name)}{sub_html}</div>'
            f'<div class="vl">{value}</div>{pill(chg)}</div>')


def nice_date(s):
    try:
        d = date.fromisoformat(s)
        return f"{d.month}월 {d.day}일 ({WEEK[d.weekday()]})"
    except (TypeError, ValueError):
        return e(s)


def none_or_fail(d, section, none_text, tag="p") -> str:
    """자료가 비었을 때: 정말 없으면 none_text, 받지 못한 것이면 '수집 실패'."""
    if section in (d.get("failed") or []):
        none_text = "수집 실패: 자료를 가져오지 못했어요. 다음 실행 때 다시 받아요."
    return f'<{tag} class="empty">{none_text}</{tag}>'


def jdump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def diverging_bars(rows, label_w=92, fmt="{:+.2f}%", axis="{:+.1f}%", legend=("상승", "하락")):
    if not rows:
        return '<p class="empty">자료를 가져오지 못했어요.</p>'
    rows = sorted(rows, key=lambda r: -r["value"])
    W, rh, pad = 420, 28, 58
    H = rh * len(rows) + 24
    m = max(abs(r["value"]) for r in rows) or 1
    half = (W - label_w - pad * 2) / 2
    cx = label_w + pad + half
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="등락률 막대그래프">']
    for t in (-m, 0, m):
        x = cx + t / m * half
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="2" y2="{H-20}" stroke="var(--line)" stroke-width="{1.5 if t == 0 else 1}"/>'
                 f'<text x="{x:.1f}" y="{H-5}" font-size="11" fill="var(--ink2)" text-anchor="middle">{axis.format(t)}</text>')
    for i, r in enumerate(rows):
        y = 2 + i * rh
        v = r["value"]
        w = max(abs(v) / m * half, 2)
        x = cx if v >= 0 else cx - w
        col = "var(--up)" if v >= 0 else "var(--down)"
        tx, anc = (cx + w + 5, "start") if v >= 0 else (cx - w - 5, "end")
        o.append(f'<g data-tip="{e(r.get("tip", ""))}"><rect x="0" y="{y}" width="{W}" height="{rh}" fill="transparent"/>'
                 f'<text x="{label_w - 4}" y="{y + 18}" font-size="13" fill="var(--ink)" text-anchor="end">{e(r["label"])}</text>'
                 f'<rect x="{x:.1f}" y="{y + 6}" width="{w:.1f}" height="{rh - 12}" rx="4" fill="{col}"/>'
                 f'<text x="{tx:.1f}" y="{y + 18}" font-size="12" fill="var(--ink2)" text-anchor="{anc}">{fmt.format(v)}</text></g>')
    o.append("</svg>")
    return (f'<div class="legend"><span><i style="background:var(--up)"></i>{legend[0]}</span>'
            f'<span><i style="background:var(--down)"></i>{legend[1]}</span><span>막대를 누르면 자세히</span></div>' + "".join(o))


def vix_term_chart(vt):
    if len(vt) < 2:
        return '<p class="empty">자료 없음</p>'
    # 그래프에는 선과 점만 그리고, 이름과 값은 바로 아래 칸에 따로 적음 (글자끼리 붙거나 선과 겹치지 않게)
    W, H, top, bot, n = 420, 96, 14, 12, len(vt)
    vals = [q["price"] for q in vt]
    lo, hi = min(vals), max(vals)
    xs = [W * (i + 0.5) / n for i in range(n)]
    ys = [top + (hi - v) / ((hi - lo) or 1) * (H - top - bot) for v in vals]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="VIX 기간구조">',
         f'<line x1="0" x2="{W}" y1="{H - 1}" y2="{H - 1}" stroke="var(--line)"/>',
         f'<polyline points="{pts}" fill="none" stroke="var(--accent)" stroke-width="2"/>']
    for x, y, q in zip(xs, ys, vt):
        o.append(f'<g data-tip="{e(q["name"])}: {q["price"]:.2f} ({q["chg_pct"]:+.1f}%)"><circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="transparent"/>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="var(--accent)" stroke="var(--surface)" stroke-width="2"/></g>')
    o.append(f'</svg><div class="vt" style="grid-template-columns:repeat({n},minmax(0,1fr))">')
    o += [f'<div><div class="k">{e(q["name"])}</div> <div class="v">{q["price"]:.2f}</div> {pill(q["chg_pct"], 1)}</div>' for q in vt]
    o.append("</div>")
    back = vals[0] > vals[-1]
    msg = ("단기 변동성이 장기보다 높은 백워데이션이에요. 당장의 불안이 큰 상태예요." if back
           else "장기로 갈수록 높아지는 콘탱고예요. 시장이 당장 큰 충격을 걱정하지 않는 평소 모습이에요.")
    return "".join(o) + f'<p class="note">{T("백워데이션") if back else T("콘탱고")}: {msg}</p>'


# ── 탭: 시장 ─────────────────────────────────
def rate_row(name, val, bp, term=None, sub=""):
    c = "up" if bp and bp > 0.5 else ("down" if bp and bp < -0.5 else "flat")
    chip = f'<span class="pill {c}">{"▲" if c == "up" else "▼" if c == "down" else ""}{abs(bp):.0f}bp</span>' if bp is not None else '<span class="pill flat">-</span>'
    sub_html = f'<div class="sm">{sub}</div>' if sub else ""
    return (f'<div class="row"><div class="nm">{T(name, term) if term else e(name)}{sub_html}</div>'
            f'<div class="vl">{val:.2f}%</div>{chip}</div>')


def summary_parts(st) -> list[tuple[str, str]]:
    """AI 요약을 (소제목, 글) 목록으로. 예전 형식(글만 있는 목록)도 받아 줌."""
    out = []
    for x in st.get("summary") or []:
        if isinstance(x, dict):
            if x.get("t"):
                out.append((str(x.get("h") or ""), str(x["t"])))
        elif x:
            out.append(("", str(x)))
    return out


def hl(text) -> str:
    """글 속의 퍼센트·bp 숫자를 굵게."""
    return re.sub(r"([+-]?\d[\d,.]*(?:%p|%|bp))", r"<b>\1</b>", e(text))


def with_refs(text, news) -> str:
    """'[28][63]' 같은 근거 번호를 해당 기사 링크로 바꿈."""
    def link(m):
        i = int(m[1])
        url = news[i].get("link") if i < len(news) else None
        return f'<a class="ref" href="{e(url)}" target="_blank" rel="noopener" title="{e(news[i].get("ko") or news[i].get("title"))}">기사</a>' if url else ""
    return re.sub(r"\s*\[(\d+)\]", link, hl(text))


def movers(d, n=5):
    """거래가 활발한 주식 가운데 오늘 가장 많이 오르고 내린 종목."""
    rows = sorted((r for r in d.get("uni_rows", []) if not r.get("etf") and r.get("ch") is not None and (r.get("dv") or 0) > 5e8
                   and not r.get("dup")), key=lambda r: -r["ch"])
    up, down = [r for r in rows[:n] if r["ch"] > 0], [r for r in rows[::-1][:n] if r["ch"] < 0]
    li = lambda rs: "".join(f'<button class="mv" data-stock="{e(r["t"])}"><span class="mv-n"><b>{e(r["t"])}</b><span>{e(r["n"])}</span></span>{pill(r["ch"])}</button>' for r in rs)
    if not up and not down:
        return ""
    hint = " · ".join(f'{r[0]["t"]} {r[0]["ch"]:+.1f}%' for r in (up, down) if r)
    return fold("크게 움직인 종목", f'<div class="pair"><div><h3>많이 오른 종목</h3>{li(up) or "<p class=empty>없어요.</p>"}</div><div><h3>많이 내린 종목</h3>{li(down) or "<p class=empty>없어요.</p>"}</div></div>'
                '<p class="note">하루 거래대금 5억 달러가 넘는 주식만 골랐어요. 누르면 종목 정보가 열려요.</p>', hint)


def fold(title, body, hint="") -> str:
    """시장 탭 아래쪽의 접힌 칸. hint는 접힌 상태에서 보이는 짧은 값."""
    return f'<details class="card fold"><summary><h2>{title}</h2><span class="fold-h">{e(hint)}</span></summary><div class="fold-b">{body}</div></details>'


def one_line(d) -> str:
    """시장 탭 맨 위 '오늘의 한 줄': 헤드라인 + 이유 3줄. 주요 지수는 바로 아래 지수 차트에 있음. AI 이유가 3개보다 적으면 계산으로 만든 요약으로 채움."""
    st = d.get("story") or {}
    why = [with_refs(r, d.get("news", [])) for r in st.get("reasons", [])] + [e(x) for x in d.get("digest", [])]
    more = '<button class="one-m" id="one-m" aria-expanded="false">이유 펼치기</button>' if why else ""  # 휴대폰에서만 보임 (히트맵이 첫 화면에 들어오게 이유를 한 줄씩 줄임)
    holiday = " · 휴장, 마지막 거래일 기준" if d.get("holiday") else ""
    return (f'<section class="card one"><div><div class="one-d">{nice_date(d.get("market_date"))} 마감 · 오늘의 한 줄</div><h1>{e(st.get("headline") or "오늘의 미국증시")}</h1>'
            f'<div class="one-u">{e(d.get("generated_kst", "")[5:].replace("-", "/"))} 업데이트{holiday}{more}</div></div>'
            + (f'<ul class="one-w">{"".join(f"<li>{x}</li>" for x in why[:3])}</ul>' if why else "")
            + '</section>')


def index_chart_card(d) -> str:
    """지수 차트 틀. 그리기는 app_js.py의 drawIx."""
    ch = d.get("charts") or []
    if not ch:
        return f'<section class="card ixc"><h2>지수 차트</h2>{none_or_fail(d, "지수 하루 흐름", "자료가 없어요.")}</section>'
    tabs = "".join(f'<button data-ix="{i}" aria-pressed="{str(i == 0).lower()}">{e(x["n"])}<span class="{"up" if x["ch"] > 0 else "down" if x["ch"] < 0 else ""}">{"▲" if x["ch"] > 0 else "▼" if x["ch"] < 0 else ""}{abs(x["ch"]):.2f}%</span></button>'
                   for i, x in enumerate(ch))
    per = "".join(f'<button data-ixp="{k}" aria-pressed="{str(k == "d").lower()}">{v}</button>' for k, v in (("d", "1일"), ("w", "1주"), ("m", "1달"), ("y", "1년")))
    return (f'<section class="card ixc"><div class="seg wide ix-tabs">{tabs}</div><div class="ix-top"><div id="ix-now"></div><div class="seg ix-per">{per}</div></div>'
            '<div id="ix-chart" class="ix-chart"></div></section>')


def heat_card(d) -> str:
    return ('<section class="card hmc"><div class="ch"><h2>시장 지도 <span>S&amp;P 500</span></h2><button class="lk" onclick="openTab(\'heatmap\',true)">크게 보기 ›</button></div>'
            f'<div class="hm" id="hm2"></div><div class="scalebar"><span>−3%</span><div class="g hm-g"></div><span>+3%</span></div>{breadth(d)}</section>')


def spark(vals, color, w=72, h=24) -> str:
    if not vals or len(vals) < 2:
        return f'<svg class="spk" viewBox="0 0 {w} {h}" aria-hidden="true"></svg>'
    lo, hi = min(vals), max(vals)
    pts = "".join(f'{"L" if i else "M"}{2 + i * (w - 4) / (len(vals) - 1):.1f},{2 + (hi - v) / ((hi - lo) or 1) * (h - 4):.1f}' for i, v in enumerate(vals))
    return f'<svg class="spk" viewBox="0 0 {w} {h}" aria-hidden="true"><path d="{pts}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round"/></svg>'


def index_list(d) -> str:
    """지수 목록. 작은 선은 최근 한 달 흐름."""
    sp = d.get("sparks") or {}
    col = lambda v: "var(--up)" if v and v[-1] >= v[0] else "var(--down)"  # noqa: E731
    li = lambda name, t, val, chip, c=None: f'<div class="ixl"><span class="nm">{name}</span>{spark(sp.get(t), c or col(sp.get(t)))}<b>{val}</b>{chip}</div>'  # noqa: E731
    rows = [li(e(q["name"]), q["ticker"], num(q["price"]), pill(q["chg_pct"])) for q in d.get("us", [])]
    r10 = next((r for r in d.get("rates") or [] if r["id"] == "DGS10"), None)
    if r10:
        bp = r10["bp"]
        c = "flat" if bp is None or abs(bp) < 0.5 else ("up" if bp > 0 else "down")
        chip = f'<span class="pill {c}">' + ("-" if bp is None else f'{"▲" if c == "up" else "▼" if c == "down" else ""}{abs(bp):.0f}bp') + "</span>"
        rows.append(li(T("10년물 금리", "10년물 국채금리"), "^TNX", f'{r10["value"]:.2f}%', chip, "var(--ink2)"))
    fx = next((q for q in d.get("macro_q", []) if q["ticker"] == "KRW=X"), None)
    if fx:
        rows.append(li(T("원/달러", "원/달러 환율"), "KRW=X", num(fx["price"]), pill(fx["chg_pct"]), "var(--ink2)"))
    return f'<section class="card ixs"><div class="ch"><h2>지수</h2><span class="mini">선은 최근 1달</span></div>{"".join(rows) or none_or_fail(d, "가격 수집", "자료가 없어요.")}</section>'


def mood_card(d) -> str:
    """공포탐욕 반원 게이지 + VIX."""
    fg, vix = d.get("fg"), d.get("vix")
    if fg:
        s = max(0, min(100, fg["score"]))
        color = "var(--down)" if s < 45 else "var(--up)" if s > 55 else "var(--ink2)"
        ln = 172.79  # 반지름 55 반원의 길이
        g = (f'<svg viewBox="0 0 130 74" role="img" aria-label="공포탐욕지수 {s}, {e(fg["rating"])}"><path d="M10 65A55 55 0 0 1 120 65" fill="none" stroke="var(--track)" stroke-width="12" stroke-linecap="round"/>'
             f'<path d="M10 65A55 55 0 0 1 120 65" fill="none" stroke="{color}" stroke-width="12" stroke-linecap="round" stroke-dasharray="{max(s / 100 * ln, 0.1):.1f} 400"/>'
             f'<text x="65" y="62" text-anchor="middle" font-size="27" font-weight="800" fill="var(--ink)">{s}</text></svg>')
        left = (f'{g}<div class="g-s"><span>0 공포</span><span>탐욕 100</span></div><div class="g-l">{T("공포·탐욕", "CNN 공포탐욕지수")} · <b>{e(fg["rating"])}</b></div>'
                f'<div class="g-a"><span>전일 {fg["prev_close"]}</span><span>1주 전 {fg["week_ago"]}</span><span>1달 전 {fg["month_ago"]}</span></div>')
    else:
        left = f'<div class="g-l">{T("공포·탐욕", "CNN 공포탐욕지수")}</div>' + none_or_fail(d, "공포탐욕지수", "자료가 없어요.")
    right = '<p class="empty">VIX 자료가 없어요.</p>'
    if vix:
        v = vix["price"]
        say = "평온한 편" if v < 16 else "보통" if v < 20 else "불안 구간" if v < 30 else "공포 국면"
        right = (f'<div class="sm">{T("VIX 변동성", "VIX (변동성 지수)")}</div><div class="vx">{num(v)}</div><div>{pill(vix["chg_pct"])}</div><div class="g-l"><b>{say}</b></div>'
                 '<div class="sm">20 넘으면 불안, 30 넘으면 공포</div>')
    a = d.get("aaii")
    aaii = (f'<div class="aaii-l" role="button" tabindex="0" onclick="if(!event.target.closest(\'.tm\'))openTab(\'sentiment\',true)"><span>{T("AAII 개인 심리", "AAII 투자심리 조사")}</span>'
            f'<span>낙관 <b class="up">{a["bull"]:.0f}%</b> · 비관 <b class="down">{a["bear"]:.0f}%</b></span><span class="mini">자세히 ›</span></div>') if a else ""
    return f'<section class="card mood"><h2>시장 심리</h2><div class="mood2"><div class="gz">{left}</div><div class="vxb">{right}</div></div>{aaii}</section>'


def themes_card(d, n=5) -> str:
    """시장 탭: 오늘 수익률 상위 테마 막대. 눈금은 화면에 나온 테마끼리 맞춤."""
    ths = [x for x in d.get("themes") or [] if x.get("ch") is not None][:n]
    if not ths:
        return f'<section class="card thc"><h2>주도 테마</h2>{none_or_fail(d, "주도테마", "자료가 없어요.")}</section>'
    mx = max(abs(x["ch"]) for x in ths) or 1
    week = lambda x: "-" if x["w"] is None else f'{x["w"]:+.1f}%'  # noqa: E731
    rows = "".join(f'<div class="thb" data-tip="{e(x["name"])} 1일 {x["ch"]:+.1f}%, 1주 {week(x)}\n대장주 {e(x["lead"]["t"])} {x["lead"]["ch"]:+.1f}%\n오늘 1위 {e(x["best"]["t"])} {x["best"]["ch"]:+.1f}%">'
                   f'<span class="nm">{e(x["name"])}</span><span class="tk3">{e(x["lead"]["t"])}</span><div class="tr"><i class="{"u" if x["ch"] >= 0 else "d"}" style="width:{max(abs(x["ch"]) / mx * 100, 1.5):.0f}%"></i></div>'
                   f'<b class="{"up" if x["ch"] > 0 else "down" if x["ch"] < 0 else ""}">{x["ch"]:+.1f}%</b></div>' for x in ths)
    return ('<section class="card thc"><div class="ch"><h2>주도 테마 <span>1일 · 대장주</span></h2><button class="lk" onclick="openTab(\'themes\',true)">전체 ›</button></div>' + rows + '</section>')


def kst_hm(iso) -> str:
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(KST).strftime("%H:%M")
    except ValueError:
        return ""


def news_card(d, n=6) -> str:
    shown = leads(d.get("news", []))
    top = [x for x in shown if x.get("top") or x.get("brk")] or [x for x in shown if x.get("imp", 0) >= 3]
    li = []
    for x in top[:n]:
        t = e(x.get("ko") or x.get("title"))
        t = f'<a href="{e(x["link"])}" target="_blank" rel="noopener">{t}</a>' if x.get("link") else t
        why = f'<div class="w">{e(x["why"])}</div>' if x.get("why") else ""
        src = e(x.get("source")) + (f' 외 {x["more"]}곳' if x.get("more") else "")
        badge = f'<span class="brk" title="{e(x["brk"])}">속보</span>' if x.get("brk") else ""
        li.append(f'<li class="{"hot" if x.get("brk") else ""}">{badge}<div><div class="t">{t}</div>{why}<div class="o">{kst_hm(x.get("time"))} · {src}</div></div></li>')
    empty = none_or_fail(d, "뉴스", "주요 뉴스를 고르지 못했어요. 전체 보기에서 확인해 주세요.", "li")
    return (f'<section class="card nwc"><div class="ch"><h2>뉴스</h2><button class="lk" onclick="openTab(\'news\',true)">전체 {len(shown)}건 ›</button></div>'
            f'<ul class="nw">{"".join(li) or empty}</ul></section>')


def tonight_card(d, n=7) -> str:
    """다음에 열리는 미국 장의 일정. 바로 다음 날이면 '오늘 밤', 주말·휴일이 끼면 '다음 장'."""
    try:
        base = date.fromisoformat(d.get("market_date"))
    except (TypeError, ValueError):
        return ""
    nxt = base + timedelta(days=1)
    while nxt.weekday() >= 5 or nxt.isoformat() in HOLIDAYS:
        nxt += timedelta(days=1)
    ev = [x for x in d.get("events", []) if x["d"] == nxt.isoformat() and x["type"] != "holiday"]
    ev.sort(key=lambda x: (x["type"] == "earn", x.get("time") or "", -x["imp"]))
    big = [x for x in ev if x["imp"] >= 2 or x["type"] != "earn"]
    rows = []
    for x in big[:n]:
        when = (x.get("time") or "").split(" ")[-1] or (x["sub"].split(" · ")[-1].split(" (")[0] if x["type"] == "earn" and " · " in x["sub"] else "")
        name = x["title"] + (f' ({x["sub"].split(" · ")[0]})' if x["type"] == "earn" and x.get("sub") else "")
        rows.append(f'<div class="tn8"><span class="when">{e(when or "종일")}</span><span>{e(name)}</span>{"<em>중요</em>" if x["imp"] >= 3 else ""}</div>')
    rest = len(ev) - len(big[:n])
    more = f'<p class="sub">그 밖의 일정 {rest}건은 전체 일정에 있어요.</p>' if rest > 0 else ""
    title = "오늘 밤 일정" if (nxt - base).days == 1 else "다음 장 일정"
    return (f'<section class="card evc"><div class="ch"><h2>{title} <span>{nice_date(nxt.isoformat())} · 한국 시간</span></h2><button class="lk" onclick="openTab(\'calendar\',true)">전체 ›</button></div>'
            f'{"".join(rows) or none_or_fail(d, "일정", "큰 일정이 없어요.")}{more}</section>')


def panel_market(d):
    """오늘의 한 줄 → 지수 차트 → 히트맵 → 지수 → 심리 → 테마 → 뉴스 → 일정 → 나머지(접힘). 넓은 화면에서는 styles.py의 .home 칸 배치를 따름."""
    st, news = d.get("story") or {}, d.get("news", [])
    F = []
    summ = "".join(f'<div class="sm-row">{f"<h3>{e(h)}</h3>" if h else ""}<p>{hl(t)}</p></div>' for h, t in summary_parts(st))
    dig = "".join(f"<li>{e(x)}</li>" for x in d.get("digest", []))
    watch = "".join(f"<li>{hl(x)}</li>" for x in st.get("watch", []))
    reasons = "".join(f"<li>{with_refs(r, news)}</li>" for r in st.get("reasons", []))
    extra = "".join(f'<div class="box"><h3>{h}</h3><ul class="reasons">{x}</ul></div>' for h, x in (("왜 움직였나", reasons), ("다음 장에서 볼 것", watch)) if x)
    dig_html = f'<ul class="reasons">{dig}</ul>' if dig else ""
    if summ and dig:
        dig_html = f'<details class="more"><summary>숫자로 더 보기</summary>{dig_html}</details>'
    F.append('<div class="digest-card">' + fold("오늘 증시 요약", f'{summ}{f"<div class=pair>{extra}</div>" if extra else ""}{dig_html}'
             '<p class="note">요약은 AI가 오늘 숫자와 뉴스 헤드라인만 근거로 썼어요. "숫자로 더 보기"는 계산으로 만든 부분이에요.</p>', "AI가 정리한 자세한 글") + '</div>')
    F.append(movers(d))
    rows = [{"label": x["name"], "value": x["chg_pct"],
             "tip": f'{x["name"]} ({x["etf"]}) {x["chg_pct"]:+.2f}%\n대장주: ' + ", ".join(f'{l["ticker"]} {l["chg_pct"]:+.1f}%' for l in x["leaders"])}
            for x in d.get("sectors", [])]
    ss = sorted(d.get("sectors", []), key=lambda z: -z["chg_pct"])
    lead = "".join(f'<tr><td>{e(x["name"])}<div class="sm">{e(x["etf"])}</div></td><td class="r">{pill(x["chg_pct"])}</td><td>' +
                   " ".join(f'<span style="white-space:nowrap;margin-right:8px">{e(l["ticker"])} {pill(l["chg_pct"], 1)}</span>' for l in x["leaders"]) +
                   "</td></tr>" for x in ss)
    F.append(fold("섹터 등락", f'{diverging_bars(rows)}<details class="more"><summary>섹터별 대장주 보기</summary><div class="scroll"><table class="tbl">{lead}</table></div></details>',
                  f'{ss[0]["name"]} {ss[0]["chg_pct"]:+.1f}% · {ss[-1]["name"]} {ss[-1]["chg_pct"]:+.1f}%' if ss else ""))
    # 금리·달러는 위 '금리·달러 한눈에'(macro_board)에 하루 변화까지 있음. 그림판이 못 보여 줄 때만 아래 표로 대신함
    has_rate, has_fx = board_has(d)
    rs = d.get("rates") or []
    rterm = {"DGS2": "2년물 국채금리", "DGS10": "10년물 국채금리", "DGS30": "국채"}
    rates = [rate_row(r["name"], r["value"], r["bp"], rterm[r["id"]], f'{r["src"]} {r["date"][5:]} 기준') for r in rs]
    by = {r["id"]: r for r in rs}
    if "DGS2" in by and "DGS10" in by:
        spread = by["DGS10"]["value"] - by["DGS2"]["value"]
        when = " / ".join(dict.fromkeys(f'{by[k]["src"]} {by[k]["date"][5:]} 기준' for k in ("DGS10", "DGS2")))
        rates.append(f'<div class="row"><div class="nm">{T("장단기 금리차")} (10년-2년)<div class="sm">{when}</div></div><div class="vl">{spread:+.2f}%p</div>'
                     f'<span class="pill {"down" if spread < 0 else "flat"}">{"역전" if spread < 0 else "정상"}</span></div>')
    if not rates:
        rates = [none_or_fail(d, "FRED 지표", "자료가 없어요.")]
    if not has_rate:
        F.append(fold("금리", f'<div class="rows">{"".join(rates)}</div>'
                  '<p class="note">금리 변화는 bp(0.01%p) 단위로, 기준 날짜와 그 전 거래일을 비교한 값이에요. FRED(세인트루이스 연은) 공식 값을 먼저 쓰고, 못 받았을 때만 야후 값을 써요. FRED는 하루쯤 늦게 올라와서 주가와 기준 날짜가 다를 수 있어요. 2년물은 연준 금리 기대를, 10·30년물은 경기·물가·재정 기대를 반영해요.</p>',
                  " · ".join(f'{r["short"]} {r["value"]:.2f}%' for r in rs[:2])))
    fut = d.get("futures", [])
    F.append(fold("지수 선물", '<div class="rows">' + ("".join(row(q["name"], num(q["price"]), q["chg_pct"], "선물") for q in fut) or none_or_fail(d, "가격 수집", "자료가 없어요.")) +
                  '</div><p class="note">선물은 거의 24시간 거래돼서 이 페이지를 만든 시점의 값이에요.</p>', f'{fut[0]["name"]} {fut[0]["chg_pct"]:+.2f}%' if fut else ""))
    terms = {"DX-Y.NYB": "달러인덱스 (DXY)", "KRW=X": "원/달러 환율", "CL=F": "WTI 유가", "GC=F": "금"}
    oq = [q for q in d.get("macro_q", []) if q["ticker"] not in ("^TNX", "^TYX")]
    if not has_fx:
        F.append(fold("달러 · 원자재 · 비트코인", f'<div class="rows">{"".join(row(q["name"], num(q["price"]), q["chg_pct"], terms.get(q["ticker"])) for q in oq)}</div>',
                  " · ".join(f'{q["name"]} {q["chg_pct"]:+.1f}%' for q in oq if q["ticker"] in ("CL=F", "BTC-USD"))))
    gq = d.get("global", [])
    g = [{"label": q["name"], "value": q["chg_pct"], "tip": f'{q["name"]} {num(q["price"])}\n{q["date"]} 기준'} for q in gq]
    F.append(fold("세계 증시", f'{diverging_bars(g)}<p class="note">아시아·유럽은 각 시장의 마지막 거래일 기준이에요.</p>', " · ".join(f'{q["name"]} {q["chg_pct"]:+.1f}%' for q in gq[:2])))
    demo = ('<div class="demo"><b>샘플 화면이에요.</b> 숫자와 뉴스는 화면 확인용 가짜 데이터라 실제 시장과 관계없어요.</div>' if d.get("demo") else "")
    return (f'{demo}<div class="home">{one_line(d)}{index_chart_card(d)}{heat_card(d)}{index_list(d)}{mood_card(d)}{themes_card(d)}{money_flow_card(d)}{macro_board(d)}{news_card(d)}{tonight_card(d)}</div>'
            f'<h2 class="more-h">더 자세히</h2><div class="folds">{"".join(F)}</div>')


def _bil(v) -> str:
    return f'${v / 1e9:,.1f}B' if v >= 1e9 else f'${v / 1e6:,.0f}M'


def money_flow_card(d) -> str:
    """돈의 흐름 한눈에: 시장 필터 · 돈의 양 · 돈의 방향 · 레버리지 상승 베팅 비중."""
    mf = d.get("mflow") or {}
    if not mf.get("idx") and not mf.get("lev"):
        return ""
    rows = []
    if mf.get("idx"):
        rows.append(f'<div class="mf-r"><b class="mf-k">{T("시장 필터", "이동평균선")}</b><div class="mf-v"><span class="mini">20일선 대비</span> '
                    + ", ".join(f'{e(x["n"])} <b class="{"up" if x["gap"] > 0 else "down"}">{x["gap"]:+.1f}%</b>' for x in mf["idx"]) + '</div></div>')
        vol = []
        for x in mf["idx"]:
            if x.get("vr") is None:
                continue
            lab, cls = ("많음", "hot") if x["vr"] >= 1.2 else ("적음", "cold") if x["vr"] <= 0.8 else ("보통", "")
            vol.append(f'<div class="mf-vl">{e(x["n"])} 거래량 <span class="{"up" if x["vr"] >= 1.2 else "down" if x["vr"] <= 0.8 else ""}">평소 {x["vr"]:.1f}배</span><span class="mf-tag {cls}">{lab}</span></div>')
        if vol:
            rows.append(f'<div class="mf-r"><b class="mf-k">돈의 양</b><div class="mf-v">{"".join(vol)}</div></div>')
    if mf.get("dir"):
        rows.append('<div class="mf-r"><b class="mf-k">돈의 방향</b><div class="mf-v mf-dir">' + "".join(
            f'<span><i class="dot {"up" if x["ch"] >= 0 else "down"}"></i>{e(x["n"])} <b class="{"up" if x["ch"] > 0 else "down"}">{x["ch"]:+.2f}%</b>'
            + (f' <span class="mini">→ {e(x["t"])}</span>' if x.get("t") else "") + '</span>' for x in mf["dir"]) + '</div></div>')
    if mf.get("lev"):
        lv = "".join(f'<div class="mf-lev"><b>{e(x["n"])}</b><div class="mf-bar" role="img" aria-label="상승 베팅 {x["sh"]:.0f}%, 평소 {x["avg"]:.0f}%"><i style="width:{x["sh"]:.1f}%"></i><em style="left:{x["avg"]:.1f}%"></em></div>'
                     f'<span>상승 <b>{x["sh"]:.0f}%</b> <span class="mini">평소 {x["avg"]:.0f}%</span></span>'
                     f'<div class="mini mf-sub">{e(x["L"])}(상승 3배) {_bil(x["ldv"])} vs {e(x["S"])}(하락 3배) {_bil(x["sdv"])} 거래</div></div>' for x in mf["lev"])
        rows.append(f'<div class="mf-r"><b class="mf-k">{T("레버리지", "레버리지 ETF")}<span class="mini">3배 ETF 거래대금 중 상승 베팅 비중</span></b><div class="mf-v">{lv}</div></div>')
    return (f'<section class="card mfc"><div class="ch"><h2>돈의 흐름 <span>{nice_date(d.get("market_date") or "")} 마감</span></h2>'
            '<button class="lk" onclick="openTab(\'sentiment\',true)">수급 ›</button></div>' + "".join(rows) +
            '<p class="note">시장 필터는 지수가 최근 20일 평균 가격보다 얼마나 위·아래에 있는지예요. 위면 오름세, 아래면 내림세로 봐요. 돈의 양은 오늘 거래량을 지난 20일 평균과 비교해요. '
            '돈의 방향은 오늘 가장 많이 오른 테마와 그 안에서 가장 많이 오른 종목이에요. 레버리지는 상승 3배(SOXL·TQQQ)와 하락 3배(SOXS·SQQQ) ETF 거래대금을 더해 상승 쪽 비중을 본 값이고, 세로 막대는 최근 20일 평균이에요.</p></section>')


def hot_sectors_card(d, n=3) -> str:
    """돈 몰린 업종: +5% 이상 오른 종목의 거래대금을 업종별로 더한 순서."""
    hs = d.get("hot") or []
    if not hs:
        return ('<div class="card"><h2>돈 몰린 업종</h2><p class="empty">오늘은 조건(+5% 이상, 주가 $5 이상, 시총 $3억 이상)에 맞는 종목이 없어요.</p></div>'
                if d.get("uni_rows") else "")
    def box(i, x, hide):
        chips = "".join(f'<button class="hs-c" data-stock="{e(c["t"])}">{e(c["t"])} <b class="{"up" if c["ch"] > 0 else "down"}">{c["ch"]:+.1f}%</b></button>' for c in x["l"])
        return (f'<div class="hs"{" hidden" if hide else ""}><div class="hs-h"><b>{i}. {e(x["s"])}</b><span><span class="mini">{x["n"]}종목</span> <b>{_bil(x["dv"])}</b></span></div>'
                f'<div class="hs-l">{chips}</div></div>')
    body = "".join(box(i + 1, x, i >= n) for i, x in enumerate(hs))
    more = (f'<button class="more-btn" onclick="this.parentNode.querySelectorAll(\'.hs[hidden]\').forEach(x=>x.hidden=false);this.remove()">+{len(hs) - n}개 더보기</button>' if len(hs) > n else "")
    return (f'<div class="card"><h2>돈 몰린 업종 <span class="mini" style="font-weight:400">{nice_date(d.get("market_date") or "")} 마감</span></h2>{body}{more}'
            '<p class="note">+5% 이상 오른 종목(주가 $5 이상, 시총 $3억 이상)의 거래대금을 업종별로 더한 순서예요. 분석 대상 약 870개 종목 안에서 셌어요. 종목을 누르면 자세한 정보가 열려요.</p></div>')


def _krw(usd, fx) -> str:
    v = usd * (fx or 1400)
    if abs(v) >= 1e12:
        return f'{v / 1e12:,.1f}조'
    return f'{v / 1e8:,.0f}억'


SEC_COL = {"기술": "#c9a646", "커뮤니케이션": "#6f8fc7", "경기소비재": "#c77f97", "금융": "#879a4f", "헬스케어": "#a8977f", "산업재": "#c98a5c",
           "에너지": "#4f8a7d", "소재": "#9575bd", "유틸리티": "#5fa8a0", "부동산": "#b98a45", "필수소비재": "#78ad7a", "ETF": "#6b78b8"}


def panel_seohak(d):
    """서학개미 데일리: SEIBro 해외주식 결제·보관 상위 (seohak.py). 위쪽 요약 + 오늘/1주/보유 전환 + 레버리지 쏠림."""
    s = d.get("seohak") or {}
    if not s:
        return f'<div class="card"><h2>서학개미 데일리</h2>{none_or_fail(d, "서학개미", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'
    fx = next((q["price"] for q in d.get("macro_q", []) if q["ticker"] == "KRW=X"), None) or 1400
    U = {r["t"]: r for r in d.get("uni_rows", [])}
    ymd = lambda x: f'{int(x[4:6])}월 {int(x[6:])}일' if x else "-"  # noqa: E731

    def who(r):
        t = r.get("t") or ""
        u = U.get(t) or {}
        col = "#b23a48" if r.get("lev") == "bull" else "#3b5bb5" if r.get("lev") == "bear" else SEC_COL.get("ETF" if u.get("etf") else u.get("s"), "#8a93a3")
        av = f'<i class="sx-av" style="background:{col}">{e((re.sub(r"[^A-Z]", "", t) or t)[:2] or "·")}</i>'
        tag = {"bull": '<span class="sx-tag bull">3X 롱</span>', "bear": '<span class="sx-tag bear">인버스</span>'}.get(r.get("lev"), "")
        if r.get("lev") == "bull" and not re.search(r"3X|BL3X", r.get("n", ""), re.I):
            tag = '<span class="sx-tag bull">레버리지</span>'
        st = f'<span class="sx-tag st">{r["st"]}일째</span>' if (r.get("st") or 0) >= 2 else ""
        sub = r.get("ko") or (r.get("n") or "").title()
        tk = (f'<button class="sx-tk" data-stock="{e(t)}">{e(t)}</button>' if r.get("in") else f'<b class="sx-tk">{e(t)}</b>') if t else f'<b class="sx-tk">{e(sub[:20])}</b>'
        return f'<div class="sx-who">{av}<div class="sx-nm"><div>{tk}{tag}{st}</div><span>{e(sub) if t else ""}</span></div></div>'

    def rows(lst, sign):
        if not lst:
            return '<p class="empty">자료가 없어요.</p>'
        out = ""
        for i, r in enumerate(lst):
            tot = (r["buy"] + r["sell"]) or 1
            bp = r["buy"] / tot * 100
            out += (f'<div class="sx-r"><span class="sx-n">{i + 1}</span>{who(r)}'
                    f'<div class="sx-v"><b class="{"up" if sign > 0 else "down"}">{"+" if sign > 0 else "−"}{_krw(abs(r["net"]), fx)}</b>'
                    f'<div class="sx-split" data-tip="매수 {_krw(r["buy"], fx)} · 매도 {_krw(r["sell"], fx)}"><i style="width:{bp:.1f}%"></i></div>'
                    f'<small>매수 {bp:.0f}%</small></div></div>')
        return out

    def pair(buy, sell, nb=10):
        return (f'<div class="sx-2"><div><div class="sx-h"><span class="dot up"></span>순매수</div>{rows(buy[:nb], 1)}</div>'
                f'<div><div class="sx-h"><span class="dot down"></span>순매도</div>{rows(sell[:nb], -1)}</div></div>')

    hold = ""
    for r in s.get("hold") or []:
        ch = ('<span class="sx-ch new">NEW</span>' if r.get("prev") is None else
              f'<span class="sx-ch up">▲ {r["prev"] - r["rank"]}</span>' if r["prev"] > r["rank"] else
              f'<span class="sx-ch down">▼ {r["rank"] - r["prev"]}</span>' if r["prev"] < r["rank"] else '<span class="sx-ch">–</span>')
        hold += (f'<div class="sx-r"><span class="sx-n">{r["rank"]}</span>{who(r)}<div class="sx-v"><b>{_krw(r["amt"], fx)}</b><small>${r["amt"] / 1e9:,.1f}B</small></div>{ch}</div>')

    lev, lev_stat, lev_html = s.get("lev") or [], "", ""
    shr = [x["bb"] / (x["bb"] + x["eb"]) * 100 for x in lev if x["bb"] + x["eb"]]
    if shr:
        lev_stat = f'<div class="sx-k"><span>롱 레버리지 비중</span><b>{shr[-1]:.0f}%</b><em>{len(shr)}일 평균 {sum(shr) / len(shr):.0f}%</em></div>'
        lev_html = (f'<section class="card sx-card"><div class="sx-ct"><h2>레버리지 쏠림</h2><span>{ymd(lev[-1]["d"])} · 레버리지·인버스 매수 중 롱(오를 쪽) 비중</span></div>'
                    f'{lev_designs(lev, fx)["combo"]}'
                    '<p class="note">그날 매수+매도 상위 50종목 안의 레버리지·인버스 ETF 매수 금액만 더했어요. 이름에 3X, BULL, BEAR 같은 말이 있으면 레버리지·인버스로 봤어요. '
                    '평소 범위는 최근 기록의 가운데 60%예요. 50%보다 높으면 오를 쪽에, 낮으면 내릴 쪽에 더 많이 걸었다는 뜻이에요.</p></section>')
    tot = s.get("tot") or {}
    top = (s.get("buy") or [None])[0]
    stale = '<p class="sx-stale">SEIBro에서 새 자료를 받지 못해 지난번 결과를 보여 줘요.</p>' if s.get("stale") else ""
    skip = s.get("skip") or []
    if skip:
        why = next((x["why"] for x in skip if x.get("why")), None)
        stale += (f'<p class="sx-stale">{f"미국 휴장({e(why)})으로 " if why else ""}{"·".join(ymd(x["d"]) for x in skip)} 결제분은 거의 없어요. '
                  f'그래서 직전 결제일인 {ymd(s["setl"])} 자료를 보여 줘요.</p>')
    hero = (f'<section class="sx-hero"><div class="sx-ht"><div><span class="sx-eye">KOREAN RETAIL FLOW</span><h2>서학개미 데일리</h2></div>'
            f'<span class="sx-date">{ymd(s["setl"])} 결제분</span></div>{stale}<div class="sx-ks">'
            f'<div class="sx-k"><span>상위 종목 매수</span><b>{_krw(tot.get("buy", 0), fx)}</b><em>${tot.get("buy", 0) / 1e9:,.2f}B</em></div>'
            f'<div class="sx-k"><span>상위 종목 매도</span><b>{_krw(tot.get("sell", 0), fx)}</b><em>${tot.get("sell", 0) / 1e9:,.2f}B</em></div>'
            + (f'<div class="sx-k"><span>순매수 1위</span><b>{e(top.get("t") or top.get("n", "")[:12])}</b><em>+{_krw(top["net"], fx)}</em></div>' if top else "")
            + lev_stat + '</div></section>')
    seg = "".join(f'<button data-sx="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>' for i, (k, v) in enumerate((("d", "오늘"), ("w", "1주 누적"), ("h", "보유 TOP"))))
    js = "this.closest('.sx-card').querySelectorAll('[data-sx]').forEach(b=>b.setAttribute('aria-pressed',b===event.target));this.closest('.sx-card').querySelectorAll('[data-sxp]').forEach(p=>p.hidden=p.dataset.sxp!==event.target.dataset.sx)"
    main = (f'<section class="card sx-card"><div class="sx-ct"><div class="seg sx-seg" onclick="if(event.target.dataset.sx){{{js}}}">{seg}</div>'
            f'<span>원화는 오늘 환율 {fx:,.0f}원 · 막대는 매수 비중</span></div>'
            f'<div data-sxp="d">{pair(s.get("buy") or [], s.get("sell") or [])}</div>'
            f'<div data-sxp="w" hidden><p class="sx-sub">{ymd(s.get("wk_from"))} ~ {ymd(s.get("wk_to") or s["setl"])} 결제분을 더했어요.</p>{pair(s.get("wk") or [], s.get("wk_sell") or [])}</div>'
            f'<div data-sxp="h" hidden><p class="sx-sub">{ymd(s.get("hold_day"))} 기준 한국 투자자가 맡겨 둔 금액이에요. 오른쪽은 1주 전보다 순위가 몇 칸 바뀌었는지예요.</p><div class="sx-1">{hold or "<p class=empty>자료가 없어요.</p>"}</div></div></section>')
    note = ('<div class="card"><p class="note">출처: 한국예탁결제원 증권정보포털(SEIBro) 해외주식 결제·보관 통계. 국내 증권사를 통해 미국 주식을 사고판 금액이라 개인 투자자가 대부분이지만 기관도 섞여 있어요. '
            '결제일 기준이라 미국에서 거래한 날보다 하루 이틀 늦어요. SEIBro는 상위 50종목까지만 알려 줘서, 순매도 순위는 그 50종목 안에서만 셌어요. '
            '"N일째"는 이 페이지가 날마다 모은 기록으로 센 연속 순매수 일수예요. 많이 산 종목이라는 뜻이지 매수 추천이 아니에요.</p></div>')
    return hero + main + lev_html + note


def lev_designs(lev: list, fx: float) -> dict:
    """레버리지 쏠림 그림 세 가지(게이지 · 한 줄 막대 · 30일 칸). 사용자가 고르기 전 비교용."""
    shr = [(x["d"], x["bb"] / (x["bb"] + x["eb"]) * 100, x) for x in lev if x["bb"] + x["eb"]]
    if not shr:
        return {}
    vals = sorted(v for _, v, _ in shr)
    now, avg = shr[-1][1], sum(vals) / len(vals)
    lo, hi = vals[len(vals) // 5], vals[min(len(vals) - 1, len(vals) * 4 // 5)]
    md = lambda k: f'{int(k[4:6])}.{int(k[6:])}'  # noqa: E731
    say = "롱 쪽으로 평소보다 더 쏠렸어요" if now > hi else "인버스 쪽으로 평소보다 더 쏠렸어요" if now < lo else "평소 범위 안이에요"
    # 1) 반원 게이지
    import math
    R, CX, CY = 110, 140, 130
    pt = lambda p, r=R: (CX - r * math.cos(math.pi * p / 100), CY - r * math.sin(math.pi * p / 100))  # noqa: E731

    def arc(a, b, r=R):
        (x1, y1), (x2, y2) = pt(a, r), pt(b, r)
        return f"M{x1:.1f},{y1:.1f} A{r},{r} 0 0 1 {x2:.1f},{y2:.1f}"
    nx, ny = pt(now, R - 22)
    g = (f'<svg viewBox="0 0 280 160" class="lv-g" role="img" aria-label="롱 {now:.0f}%">'
         f'<path d="{arc(0, 50)}" stroke="#3b5bb5" stroke-width="18" fill="none" opacity=".18"/><path d="{arc(50, 100)}" stroke="#b23a48" stroke-width="18" fill="none" opacity=".18"/>'
         f'<path d="{arc(lo, hi)}" stroke="var(--ink)" stroke-width="18" fill="none" opacity=".14"/>'
         f'<line x1="{CX}" y1="{CY}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="var(--ink)" stroke-width="3.5" stroke-linecap="round"/><circle cx="{CX}" cy="{CY}" r="7" fill="var(--ink)"/>'
         f'<text x="22" y="154" font-size="12" fill="#3b5bb5" font-weight="700">인버스</text><text x="258" y="154" font-size="12" fill="#b23a48" font-weight="700" text-anchor="end">롱</text></svg>')
    gauge = (f'<div class="lv-gw">{g}<div class="lv-gt"><span>오늘 롱 비중</span><b class="{"up" if now >= 50 else "down"}">{now:.0f}%</b>'
             f'<em>평소 {lo:.0f}~{hi:.0f}% (옅은 회색 띠)</em><p>{say}</p></div></div>')
    # 2) 한 줄 막대
    L = shr[-1][2]
    bar = (f'<div class="lv-b"><div class="lv-bl"><span class="up">롱 <b>{now:.0f}%</b> <em>{_krw(L["bb"], fx)} 매수</em></span><span class="down"><em>{_krw(L["eb"], fx)} 매수</em> <b>{100 - now:.0f}%</b> 인버스</span></div>'
           f'<div class="lv-bt"><i style="width:{now:.1f}%"></i><em style="left:{avg:.1f}%"><span>평소 {avg:.0f}%</span></em></div>'
           f'<p>{say}. 세로 눈금은 최근 {len(shr)}일 평균이에요.</p></div>')
    # 3) 30일 칸
    cells = ""
    for k, v, _ in shr:
        a = min(1, abs(v - 50) / 30) * .85 + .08
        col = f"rgba(178,58,72,{a:.2f})" if v >= 50 else f"rgba(59,91,181,{a:.2f})"
        cells += f'<div class="lv-c" style="background:{col};color:{"#fff" if a > .45 else "var(--ink)"}" title="{md(k)} 롱 {v:.0f}%"><b>{v:.0f}</b><span>{md(k)}</span></div>'
    cal = (f'<div class="lv-cal">{cells}</div><div class="lv-leg"><span>인버스 쏠림</span><i></i><span>롱 쏠림</span></div>'
           f'<p class="lv-p">칸 하나가 하루예요. 숫자는 롱 비중(%), 빨강이 진할수록 롱, 파랑이 진할수록 인버스로 쏠렸어요.</p>')
    combo = (f'<div class="lv-gw">{g}<div class="lv-gt lv-cx"><span>오늘 롱 비중</span><b class="{"up" if now >= 50 else "down"}">{now:.0f}%</b>'
             f'<em>평소 {lo:.0f}~{hi:.0f}% (회색 띠) · {len(shr)}일 평균 {avg:.0f}%</em><p>{say}</p>'
             f'<div class="lv-b"><div class="lv-bl"><span class="up">롱 <b>{now:.0f}%</b> <em>{_krw(L["bb"], fx)} 매수</em></span><span class="down"><em>{_krw(L["eb"], fx)} 매수</em> <b>{100 - now:.0f}%</b> 인버스</span></div>'
             f'<div class="lv-bt"><i style="width:{now:.1f}%"></i><em style="left:{avg:.1f}%"><span>평소 {avg:.0f}%</span></em></div></div></div></div>')
    return {"gauge": gauge, "bar": bar, "cal": cal, "combo": combo}


def panel_dividend(d):
    """배당 시뮬레이션: 내 포트 · 다가오는 배당 · 월별 지도. 계산과 그리기는 div_js.py."""
    return ('<div class="card dv"><h2>배당 시뮬레이션</h2>'
            '<div class="seg wide dv-tabs"><button data-dvt="pf" aria-pressed="true">내 포트</button><button data-dvt="up" aria-pressed="false">다가오는 배당</button><button data-dvt="map" aria-pressed="false">월별 지도</button></div>'
            '<div id="dv-pf"></div><div id="dv-up" hidden></div><div id="dv-map" hidden></div>'
            '<p class="note">지난 12개월 동안 실제로 받은 배당(배당락일 기준 달)으로 1년 배당을 짐작해요. 배당은 회사·운용사가 바꿀 수 있어서 앞으로 같다는 보장은 없어요. '
            '세후는 미국 배당 세금 15%를 뺀 값이에요(일반 계좌 기준, ISA·연금 계좌는 달라요). 원화는 오늘 원/달러 환율로 바꿨어요. '
            '다가오는 배당에서 "예상"은 작년 같은 때 날짜로 짐작한 것이고, 금액은 직전 배당이에요. 배당락일 전날까지 사야 그 배당을 받아요. 출처: 야후파이낸스.</p></div>')


THEME_NOTE = ('테마 수익률은 테마 안 종목들의 수익률을 똑같은 비중으로 평균한 값이에요. 대장주는 시가총액이 가장 큰 종목이에요. '
              '한 종목이 여러 테마에 들어갈 수 있어서 거래대금을 모두 더하면 실제보다 커요. 종목 묶음은 config.yaml의 themes에서 바꿀 수 있어요.')


def theme_news_card(d) -> str:
    """테마별 최근 30일 기사 수. 테마마다 작은 막대그래프 하나씩, 모두 같은 눈금."""
    tn = d.get("theme_news") or {}
    if not tn.get("rows"):
        return ""
    n_days = max(sum(v is not None for v in r["v"]) for r in tn["rows"])
    young = f' 지금까지 {n_days}일치가 쌓였어요. 날마다 막대가 하나씩 늘어나요.' if n_days < 20 else ""
    return (f'<div class="card"><h2>뉴스 관심도</h2><p class="sub">테마별 기사 수, 최근 30일이에요. 막대를 누르면 그날 기사 수가 나와요.{young}</p>'
            '<div id="tn-list"></div><p class="note">대시보드가 모은 영어 뉴스 제목에 테마의 회사 이름이나 주제어(config.yaml의 theme_keywords)가 들어간 기사를 세었어요. '
            '한 기사가 여러 테마에 들어갈 수 있어요. 막대 높이는 모든 테마가 같은 눈금이에요. 브리핑이 없는 주말·휴일은 비어 있어요.</p></div>')


def sector_dv_card(d) -> str:
    sec = {}
    for r in d.get("uni_rows", []):
        if r.get("etf") or not r.get("dv"):
            continue
        sec[r["s"] or "기타"] = sec.get(r["s"] or "기타", 0) + r["dv"]
    if not sec:
        return ""
    tot, mx = sum(sec.values()) or 1, max(sec.values()) or 1
    bars = "".join(f'<div class="row"><div class="nm">{e(k)}<div class="bar" style="width:{v / mx * 100:.1f}%"></div></div>'
                   f'<div class="vl">${v / 1e9:,.1f}B</div><span class="pill flat">{v / tot * 100:.1f}%</span></div>'
                   for k, v in sorted(sec.items(), key=lambda kv: -kv[1]))
    return f'<div class="card"><h2>섹터별 거래대금</h2><div class="rows">{bars}</div><p class="note">오늘 주식 거래대금이 어느 섹터에 몰렸는지 보여 줘요.</p></div>'


STAGE_CLS = {"주도": "up", "약해지는 중": "", "살아나는 중": "", "뒤처짐": "down"}


def rotation_card(d) -> str:
    """섹터 로테이션: 섹터 ETF 기간별 수익률(색 칸)과 S&P500 대비 단계."""
    rs = d.get("rotation") or []
    if not rs:
        return f'<div class="card"><h2>섹터 로테이션</h2>{none_or_fail(d, "섹터 로테이션", "자료가 없어요.")}</div>'
    ks = ("w", "m1", "m3", "ytd")
    mx = {k: max((abs(r.get(k) or 0) for r in rs), default=1) or 1 for k in ks}

    def heat(v, k):
        if v is None:
            return '<span class="rt-c">-</span>'
        a = min(1, abs(v) / mx[k]) * .32 + .04
        col = f"rgba(215,38,61,{a:.2f})" if v > 0 else f"rgba(40,90,200,{a:.2f})"
        return f'<span class="rt-c" style="background:{col}"><b class="{"up" if v > 0 else "down" if v < 0 else ""}">{v:+.1f}%</b></span>'
    stage_cls = {"주도": "lead", "약해지는 중": "fade", "살아나는 중": "rise", "뒤처짐": "lag"}
    body = ""
    for r in rs:
        tag = "" if r.get("bench") else f'<span class="rt-st {stage_cls.get(r["stage"], "")}">{e(r["stage"])}</span>'
        body += (f'<div class="rt-r{" bench" if r.get("bench") else ""}"><span class="rt-n"><b>{e(r["name"])}</b><em>{e(r["etf"])}</em></span>'
                 + "".join(heat(r.get(k), k) for k in ks) + f'<span class="rt-s">{tag}</span></div>')
    lead = [r["name"] for r in rs if r.get("stage") == "주도"]
    rise = [r["name"] for r in rs if r.get("stage") == "살아나는 중"]
    say = " ".join(x for x in (f'지금 시장을 이끄는 섹터는 {", ".join(lead[:3])}예요.' if lead else "",
                               f'{", ".join(rise[:3])}은(는) 최근 한 달 사이 힘이 붙고 있어요.' if rise else "") if x)
    return (f'<div class="card"><div class="sx-ct"><h2>섹터 로테이션</h2><span>S&amp;P500보다 강한 순서 · 칸 색이 진할수록 크게 움직였어요</span></div>'
            + (f'<p class="rt-say">{e(say)}</p>' if say else "")
            + f'<div class="scroll"><div class="rt"><div class="rt-r rt-h"><span>섹터</span><span>1주</span><span>1달</span><span>3달</span><span>올해</span><span>단계</span></div>{body}</div></div>'
            '<p class="note">돈은 섹터 사이를 돌아다녀요(로테이션). 3달 수익률이 S&amp;P500보다 높고 1달도 높으면 "주도", 3달은 높은데 1달이 낮으면 "약해지는 중", '
            '3달은 낮은데 1달이 높으면 "살아나는 중", 둘 다 낮으면 "뒤처짐"이에요. 섹터 ETF(XLK 등) 가격으로 계산했어요.</p></div>')


def panel_themes(d):
    """주도테마 + 섹터 (로테이션·거래대금·자금 흐름). 테마와 섹터를 한 화면에서 비교."""
    secs = f'{hot_sectors_card(d)}{rotation_card(d)}<div class="cards2">{flow_cards(d)[0]}{sector_dv_card(d)}</div>'
    if not d.get("themes"):
        return f'<div class="card"><h2>주도테마</h2>{none_or_fail(d, "주도테마", "자료가 없어요.")}</div>' + secs
    seg = "".join(f'<button data-ths="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>'
                  for i, (k, v) in enumerate((("ch", "1일 수익률"), ("w", "1주 수익률"), ("dv", "거래대금"))))
    return (f'<div class="card"><h2>주도테마</h2><div class="seg wide">{seg}</div><p class="sub">테마를 누르면 종목별 수익률과 거래대금이 펼쳐져요.</p>'
            f'<div id="th-list"></div><p class="note">{THEME_NOTE}</p></div>' + secs + theme_news_card(d))


def panel_rank(d):
    modes = [("cap", "시가총액"), ("dv", "거래대금"), ("x", "거래 급증"), ("up", "상승률"), ("down", "하락률"), ("si", "공매도")]
    seg = "".join(f'<button data-rk="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>' for i, (k, v) in enumerate(modes))
    idx = "".join(f'<button class="chip" data-rg="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>'
                  for i, (k, v) in enumerate((("all", "전체"), ("SPY", "S&P500"), ("QQQ", "나스닥100"), ("DIA", "다우"), ("SOXX", "반도체"), ("ETF", "ETF"))))
    secs = "".join(f'<option value="{e(x)}">{e(x)}</option>' for x in ["기술", "커뮤니케이션", "경기소비재", "금융", "헬스케어", "산업재", "에너지", "소재", "유틸리티", "부동산", "필수소비재"])
    return (f'<div class="card"><h2>순위</h2><div class="seg wide">{seg}</div>'
            f'<div class="chips">{idx}</div>'
            f'<div class="toolbar"><select id="rk-sec" class="sel" aria-label="섹터"><option value="">모든 섹터</option>{secs}</select><span class="sub" id="rk-desc"></span></div>'
            '<div id="rk-mix"></div><div id="rk-list"></div><button class="more-btn" id="rk-more">100위까지 보기</button>'
            '<p class="note">분석 대상 약 870개 종목(S&P500·나스닥100·다우·주요 ETF·인기 종목) 안의 순위예요. 시가총액은 야후파이낸스 값에 그날 종가를 반영했고, 없는 종목은 SEC 주식 수 × 종가로 계산해요. 구글처럼 주식이 두 종류인 회사는 하나로 합쳐 보여 줘요. '
            '"거래 급증"은 최근 20일 평균보다 거래대금이 몇 배 늘었는지 순서예요(평소 하루 5천만 달러 이상만). '
            '"공매도"는 유통주식 중 빌려서 판 주식의 비율이에요. 높으면 하락에 거는 사람이 많다는 뜻이고, 호재가 나오면 급하게 되사면서 크게 오르기도 해요(숏 스퀴즈). 야후 자료라 2주쯤 늦어요. '
            '더 많은 조건으로 거르려면 <a href="https://stockanalysis.com/stocks/screener/" target="_blank" rel="noopener">stockanalysis 스크리너</a>, '
            '<a href="https://www.chartmill.com/stock/stock-screener" target="_blank" rel="noopener">chartmill</a>, <a href="https://www.koyfin.com" target="_blank" rel="noopener">koyfin</a>을 써 보세요.</p></div>')


def panel_portfolio():
    return PORTFOLIO_HTML.replace("{CORR}", T("상관계수", "상관관계"))


PORTFOLIO_HTML = """<div class="card"><h2>내 포트폴리오</h2>
<p class="sub" style="margin-top:-4px">보유 종목과 현금을 넣으면 평가금액, 수익률, 비중, 리밸런싱을 계산해요. 입력한 내용은 <b>이 휴대폰(브라우저)에만</b> 저장되고 어디에도 전송되지 않아요.</p>
<div id="pf-sum"></div></div>
<div class="card"><h2>보유 종목</h2><div id="pf-rows"></div>
<div class="pf-add"><input id="pf-t" placeholder="티커 (예: NVDA)" autocomplete="off" aria-label="티커"><input id="pf-q" type="number" inputmode="decimal" placeholder="수량" aria-label="수량">
<input id="pf-c" type="number" inputmode="decimal" placeholder="평균 단가 $" aria-label="평균 단가"><input id="pf-w" type="number" inputmode="decimal" placeholder="목표 %" aria-label="목표 비중"><button id="pf-addbtn" class="primary-btn">추가</button></div>
<div class="suggest" id="pf-box" hidden></div>
<h3>현금</h3><div class="pf-add"><label class="pf-l">달러 $<input id="pf-usd" type="number" inputmode="decimal" placeholder="0"></label>
<label class="pf-l">원화 ₩<input id="pf-krw" type="number" inputmode="decimal" placeholder="0"></label><label class="pf-l">현금 목표 %<input id="pf-cw" type="number" inputmode="decimal" placeholder="0"></label></div>
<p class="note">현재가는 마지막 거래일 종가예요. 목록에 없는 종목은 현재가를 직접 넣을 수 있어요. 원화 환산은 오늘 원/달러 환율을 써요.</p></div>
<div class="cards2"><div class="card"><h2>비중</h2><div class="seg"><button data-pv="hold" aria-pressed="true">종목별</button><button data-pv="sec" aria-pressed="false">섹터별</button></div><div id="pf-chart"></div></div>
<div class="card"><h2>리밸런싱 계산</h2>
<p class="sub" style="margin-top:-4px">목표 비중에 맞추려면 무엇을 얼마나 사고팔아야 하는지 계산해요.</p>
<div class="toolbar"><label class="pf-l">추가 입금 $<input id="pf-extra" type="number" inputmode="decimal" placeholder="0"></label>
<label class="toggle"><input type="checkbox" id="pf-nosell">팔지 않고 사기만 (추가 입금·현금으로)</label>
<label class="toggle"><input type="checkbox" id="pf-frac">소수점 주식 허용</label></div>
<div id="pf-reb"></div>
<p class="note">목표 비중 합이 100%가 아니면 비율대로 맞춰서 계산해요. 세금·수수료·환전 비용은 넣지 않았어요. 실제 주문 전에 금액을 한 번 더 확인하세요.</p></div></div>
<div class="card"><h2>종목끼리 얼마나 같이 움직이나 <span class="mini" style="font-weight:400">상관관계</span></h2><div id="pf-corr"><p class="empty">보유 종목을 2개 이상 넣으면 계산해요.</p></div>
<p class="note">최근 1년 하루 수익률로 계산한 {CORR}예요. 1에 가까우면 거의 같이 움직이고, 0이면 따로, 마이너스면 반대로 움직여요. 0.8이 넘는 종목이 많으면 여러 종목을 가졌어도 사실상 한 종목에 몰아 둔 것과 비슷해요. 목록에 있는 약 870개 종목만 계산할 수 있어요.</p></div>
<div class="card"><h2>백업</h2><div class="links"><button id="pf-export">내보내기 (복사)</button><button id="pf-import">가져오기</button><button id="pf-clear">모두 지우기</button></div>
<textarea id="pf-io" rows="3" class="pf-io" placeholder="내보내기를 누르면 여기에 저장 내용이 나와요. 다른 휴대폰·컴퓨터에서 가져오기에 붙여 넣으면 같은 포트폴리오가 생겨요."></textarea></div>"""


def panel_heatmap():
    idx = "".join(f'<button data-hm="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>'
                  for i, (k, v) in enumerate((("SPY", "S&P500"), ("QQQ", "나스닥100"), ("DIA", "다우30"), ("SOXX", "반도체"))))
    per = "".join(f'<button data-per="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>'
                  for i, (k, v) in enumerate((("ch", "1일"), ("w", "1주"), ("m1", "1달"), ("ytd", "올해"), ("pe", "PER"))))
    return (f'<div class="card"><div class="hm-bar"><div class="seg wide">{idx}</div><div class="seg wide">{per}</div></div>'
            '<div class="chips" id="hm-secs"></div><div class="hm" id="hm"></div><div class="scalebar" id="hm-scale"></div><p class="sub" id="hm-sum"></p></div>'
            '<div class="card"><div class="pair" id="hm-top"></div>'
            '<p class="note">네모 크기는 시가총액, 색은 등락률이에요 (빨강 상승, 파랑 하락). PER을 고르면 청록은 이익에 비해 주가가 낮은 종목, 주황은 높은 종목, 진한 회색은 적자예요. 업종마다 보통 PER이 달라서 같은 섹터끼리 비교하는 것이 좋아요. 네모를 누르면 종목 정보가 열려요. '
            '섹터 이름을 누르면 그 섹터만 크게 볼 수 있어요. 휴대폰에서 S&P500 전체를 볼 때는 너무 작은 칸을 빼고 큰 종목 120개만 그려요. 반도체는 주요 반도체 약 30종목이에요.</p></div>')


SEARCH_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'


def panel_discover():
    return ('<div class="card"><h2>오늘의 발굴 조건</h2><div class="chips" id="scr-chips"></div><p class="sub" id="scr-desc"></p><div id="scr-list"></div>'
            '<p class="note">조건에 맞는 종목을 기계적으로 고른 후보 목록이에요. 매수 추천이 아니니, 종목을 눌러 재무와 차트를 직접 확인하세요. '
            '하루 평균 거래대금 2천만 달러 이상인 주식만 대상이에요.</p></div>')


def panel_stock(d):
    big = sorted((r for r in d.get("uni_rows", []) if not r.get("etf") and r.get("c")), key=lambda r: -r["c"])[:10]
    chips = "".join(f'<button class="chip" data-go-stock="{e(r["t"])}">{e(r["t"])}</button>' for r in big)
    return (f'<div class="card"><div class="search">{SEARCH_SVG}<input id="sq" type="search" placeholder="종목 찾기 (예: NVDA, Tesla, 코카콜라는 KO)" autocomplete="off" aria-label="종목 검색"></div>'
            f'<div class="suggest" id="sq-box" hidden></div><div class="chips" style="margin-bottom:0">{chips}</div>'
            '<p class="note">S&P500·나스닥100·다우·주요 ETF·인기 종목 약 870개 안에서 찾아요. 회사 소개, 돈 버는 방법, 재무지표, 실적 발표일, 공시, 뉴스를 한 화면에 모았어요.</p></div>'
            '<div id="stock-body"></div>')


def panel_etf(d):
    """적립식 계산기 + 대표 ETF 목록. 틀만 여기서 만들고 계산과 그리기는 etf_js.py가 함."""
    cats = (d.get("etf") or {}).get("cats") or []
    chips = lambda a: "".join(f'<button class="chip" data-{a}="{e(c["k"])}" aria-pressed="false">{e(c["k"])}</button>' for c in cats)  # noqa: E731
    yrs = "".join(f'<option value="{v}">{t}</option>' for v, t in (("1", "1년"), ("3", "3년"), ("5", "5년"), ("10", "10년"), ("20", "20년"), ("x", "직접 입력")))
    return ('<div class="e-grid"><div class="card e-in"><h2>적립식 계산기</h2>'
            '<div class="seg wide e-mode"><button data-emode="fut" aria-pressed="true">지금부터 넣으면 (예상)</button><button data-emode="past" aria-pressed="false">예전부터 넣었다면 (기록)</button></div>'
            '<div class="e-lab"><span>무엇을 · 최대 3개 비교</span><span id="e-cnt"></span></div><div class="e-sel" id="e-sel"></div><p class="e-info" id="e-msg" role="status"></p>'
            f'<div class="e-pick" id="e-pick" hidden><div class="search">{SEARCH_SVG}<input id="e-q" type="search" placeholder="티커나 이름 (예: 테슬라, JEPI)" autocomplete="off" aria-label="담을 종목 검색"></div>'
            f'<div class="chips e-cats">{chips("ecat")}</div><p class="sub" id="e-note"></p><p class="e-warn" id="e-warn" hidden></p><div class="e-items" id="e-items"></div></div>'
            '<div class="e-row"><label><span>매달</span><span class="e-box"><input id="e-amt" type="number" inputmode="numeric" min="1" step="1" aria-label="매달 넣는 금액 (만 원)">만 원</span></label>'
            f'<label><span>기간</span><select id="e-yrs" class="e-box">{yrs}</select></label>'
            '<label id="e-cusw" hidden><span>몇 년</span><span class="e-box"><input id="e-cus" type="number" inputmode="numeric" min="1" max="40" step="1" aria-label="기간 (년)">년</span></label></div>'
            '<div class="seg wide"><button data-ecur="krw" aria-pressed="true">환율 포함</button><button data-ecur="usd" aria-pressed="false">달러 기준</button></div>'
            '<label class="toggle" id="e-reinvw"><input type="checkbox" id="e-reinv">배당 재투자 (끄면 배당을 현금으로 모아요)</label>'
            '</div><div id="e-out"></div></div>'
            f'<div class="card"><h2>대표 ETF</h2><div class="chips">{chips("elc")}</div><p class="sub" id="el-note"></p><p class="e-warn" id="el-warn" hidden></p>'
            '<div class="chips e-sort">' + "".join(f'<button class="chip" data-els="{k}"></button>' for k in ("y1", "off", "er")) + '</div><div id="el-list"></div>'
            '<p class="note">1년 수익률과 12개월 적립은 달러 기준이고 배당을 다시 투자한 값이에요. 고점 대비는 52주 최고가와 마지막 종가를 비교해요. 12개월 적립은 최근 12개월 동안 매달 같은 금액을 넣었을 때의 수익률이에요. 보수는 1년 동안 떼어 가는 비용이에요.</p></div>'
            '<div class="card"><p class="note e-disc"><b>지난 기록으로 계산한 참고용이며 투자 권유가 아니에요. 세금과 수수료는 빠져 있어요.</b><br>'
            '"지금부터 넣으면"은 지난 기록으로 앞으로 생길 수 있는 결과를 여러 번 만들어 본 예상 범위예요. 미래를 맞히는 숫자가 아니에요. '
            '"예전부터 넣었다면"은 이미 지나간 기간에 실제로 넣었을 때의 결과예요.<br>'
            '매달 마지막 거래일 종가에 샀다고 보고, 이번 달 값으로 평가했어요. "환율 포함"은 그때그때 환율로 환전해 사고 지금 환율로 되돌린 값, "달러 기준"은 환율이 내내 그대로였다고 본 값이에요. '
            '원/달러 환율 기록은 2003년 12월부터 있어요. 출처: 야후파이낸스 월간 가격.</p></div>')


def panel_calendar(d):
    return ('<div class="card"><div class="toolbar"><div class="seg" style="margin:0"><button data-cv="list" aria-pressed="true">목록</button><button data-cv="month" aria-pressed="false">달력</button></div></div>'
            '<p class="sub">달력에서 "브리핑" 표시가 있는 날짜를 누르면 그날 브리핑을 다시 볼 수 있어요.</p>'
            '<div class="chips" id="cal-chips"></div><div id="cal-body"></div>'
            '<p class="note">시간은 한국시간이에요. 미국 날짜 기준으로 묶었기 때문에 밤 이벤트는 한국 날짜로 다음 날 새벽일 수 있어요. '
            'FOMC와 휴장일은 연준·NYSE 공식 일정, 경제지표는 FRED 발표 예정일, 실적 발표일은 야후파이낸스 자료예요 (회사가 확정 전이면 추정일).</p></div>')


def panel_options(d):
    chips = "".join(f'<button class="chip" data-osym="{s}" onclick="showOpt(\'{s}\')">{s}</button>'
                    for s in ("SPY", "QQQ", "NVDA", "TSLA", "AAPL", "SOXL", "PLTR", "AMD") if s in (d.get("options") or {}))
    idx = [k for k, v in (d.get("opt_index") or {}).items() if v != "0000"] or list((d.get("options") or {}).keys())
    n = len(idx)
    guide = """<details class="card guide"><summary style="cursor:pointer;font-weight:750;font-size:17px">처음이라면: 옵션 화면 쉽게 보는 법</summary>
<ol>
<li><b>옵션이 뭔가요?</b> 콜옵션은 "이 가격에 살 권리", 풋옵션은 "이 가격에 팔 권리"예요. 오를 거라 보면 콜, 떨어질까 걱정되면 풋을 사요.</li>
<li><b>주식만 하는데 왜 보나요?</b> 옵션을 파는 딜러(증권사)는 손해를 피하려고 주식을 사고팔아요. 이 헤지 매매 때문에 주가가 잘 멈추는 가격, 갑자기 빨라지는 가격이 생겨요. 옵션 숫자로 그 가격대를 미리 짐작하는 거예요.</li>
<li><b>순서대로 보세요.</b>
① <b>감마 익스포저</b>: 플러스면 "오늘 장은 출렁임이 작을 가능성", 마이너스면 "크게 출렁일 수 있는 장".<br>
② <b>감마 전환점</b>: 현재가가 이 가격 위면 잔잔한 쪽, 아래로 깨지면 변동성이 커지는 쪽이에요.<br>
③ <b>콜월·풋월</b>: 콜월은 천장 후보(저항), 풋월은 바닥 후보(지지)예요. 두 가격 사이가 시장이 예상하는 박스권이에요.<br>
④ <b>예상 변동폭</b>: 가장 가까운 만기까지 옵션 시장이 "이 정도는 움직일 수 있다"고 보는 폭이에요.<br>
⑤ <b>풋/콜 비율</b>: 1보다 많이 크면 하락 대비가 많은 것(겁먹은 상태), 많이 작으면 낙관이 강한 것이에요.</li>
<li><b>차트 보는 법</b>: 가로 막대는 행사가(가격)별 크기예요. 점선이 현재가예요. 현재가 위쪽의 긴 막대는 저항, 아래쪽의 긴 막대는 지지로 자주 작용해요.</li>
</ol>
<div class="ex"><b>예시</b> SPY 현재가 682, 콜월 705, 풋월 655, 예상 변동폭 ±1.5%(약 ±10달러), 감마 플러스라면?<br>
→ 시장은 다음 만기까지 672~692 정도 움직임을 예상하고 있어요. 705 위나 655 아래로는 쉽게 가지 않는 쪽에 무게가 실려 있어요. 감마가 플러스라 그 안에서 출렁임이 작아지는 경향이 있어요.</div>
<p class="note">주의: 미결제약정은 하루 늦은 자료이고, 감마는 일반적인 가정으로 계산한 추정치예요. 실적 발표나 FOMC 같은 큰 뉴스 앞에서는 잘 맞지 않아요. 옵션 거래가 적은 종목(전체 미결제가 작음)은 참고만 하세요.</p></details>"""
    return (guide +
            f'<div class="card"><div class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
            '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="oq" type="search" placeholder="옵션 볼 종목 검색 (예: TSLA, SOXL)" autocomplete="off" aria-label="옵션 종목 검색"></div>'
            f'<div class="suggest" id="oq-box" hidden></div><div class="chips" style="margin-bottom:0">{chips}</div>'
            f'<p class="note">지금 {n}개 종목을 볼 수 있어요. 핵심 60개는 매일, 나머지(시가총액 300억 달러 이상 주식·주요 ETF·인기 종목)는 하루 80개씩 돌아가며 계산해서 '
            '며칠이면 수백 종목이 채워져요. 종목마다 계산한 날짜가 표시돼요.<br><b>목록에 없는 종목은</b> GitHub 앱이나 웹에서 Actions → "옵션 즉시 계산" → Run workflow를 누르고 '
            '티커(예: TSLA,AMD)를 넣으면 3~5분 뒤 여기서 볼 수 있어요.</p></div>'
            '<div id="opt-body"></div>'
            '<p class="note">야후파이낸스 무료 옵션 자료라 지연이 있고, 미결제약정은 하루 한 번 갱신돼요. 매매 신호가 아니라 시장 구조를 이해하는 참고 자료예요.</p>')


def panel_news(d):
    return ('<div class="card"><h2>뉴스 전체</h2><div class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
            '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="nq" type="search" placeholder="뉴스 검색 (예: 엔비디아, 금리)" autocomplete="off" aria-label="뉴스 검색"></div>'
            '<div class="chips" id="n-chips"></div><div class="toolbar"><label class="toggle"><input type="checkbox" id="n-brk">속보만 보기</label><label class="toggle"><input type="checkbox" id="n-imp">중요한 것만</label><span class="mini" id="n-count"></span></div>'
            '<ul class="list" id="n-list"></ul><p class="note">최근 30시간 동안 CNBC, 마켓워치, WSJ, 야후, 나스닥닷컴, 인베스팅닷컴, 시킹알파에 올라온 헤드라인을 '
            '빠짐없이 모아 AI가 번역하고 분류했어요. 같은 사건을 여러 언론이 다루면 하나로 묶고 "외 N곳"으로 표시해요. 누르면 다른 언론 기사도 볼 수 있어요. 속보는 이 페이지를 만든 시각 기준으로, 제목에 속보 표시(BREAKING 등)가 있거나, 1시간 안에 나온 중요 뉴스이거나, 연준 금리결정·물가·고용·관세·거래정지·대형주 실적 같은 사건이에요. 중요한 기사는 원문으로 확인하세요.</p></div>')


def panel_fed(d):
    """경제·연준: 금리·달러 그림판, 연준 인사 발언, 경제지표 일정과 예상치 | 최근 경제지표(FRED, 위 카드에 없는 것) + 연준 발표."""
    st = d.get("story") or {}
    # 바로 위 연준 인사 발언 카드에 있는 연설은 여기서 뺌 (같은 글인지는 주소로 확인)
    said = {_link_key(x.get("link")) for x in (d.get("fedspeak") or {}).get("items") or []}
    fed = []
    for f in st.get("fed", []):
        if _link_key(f.get("link")) in said:
            continue
        point = f'<div class="w">{e(f["point"])}</div>' if f.get("point") else ""
        fed.append(f'<li><div class="t"><span class="tag">{e(f.get("kind", ""))}</span>'
                   f'<a href="{e(f.get("link"))}" target="_blank" rel="noopener">{e(f.get("ko") or f.get("title"))}</a></div>{point}</li>')
    fred_terms = {"DFF": "기준금리 (연방기금금리)", "DGS2": "2년물 국채금리", "DGS10": "10년물 국채금리", "T10Y2Y": "장단기 금리차",
                  "CPIAUCSL": "CPI (소비자물가지수)", "UNRATE": "실업률", "ICSA": "신규 실업수당 청구건수"}
    # 위 카드(금리·달러 한눈에, 물가와 고용)에 이미 나온 지표는 표에서 뺌. 그 카드가 비면 표에 그대로 보임
    e2 = d.get("econ2") or {}
    hide = ({"DGS2", "DGS10", "DGS30", "T10Y2Y"} if board_has(d)[0] else set()) | ({"CPIAUCSL"} if e2.get("cpi") else set()) | ({"UNRATE"} if e2.get("cpi") and e2.get("jobs") and e2.get("un") else set())
    fr = "".join(f'<tr><td>{T(r["name"], fred_terms.get(r.get("id")))}</td><td class="r"><b>{num(r["value"])}</b></td>'
                 f'<td class="r sm">{num(r["prev"])}</td><td class="r sm" style="white-space:nowrap">FRED<br>{e(str(r["date"])[5:])}</td></tr>' for r in d.get("fred", []) if r.get("id") not in hide)
    return (macro_board(d) + fedwatch_card(d, none_or_fail) + econ2_card(d, none_or_fail) + real_card(d, none_or_fail) +
            signals_card(d, none_or_fail) + fedspeak_card(d) + '<div class="split2"><div>' + econ_fc_card(d) +
            '</div><div>'
            f'<div class="card"><h2>최근 경제지표</h2><div class="scroll"><table class="tbl"><tr><th>지표</th><th class="r">최근</th><th class="r">직전</th><th class="r">출처·기준일</th></tr>{fr}</table></div>'
            '<p class="note">출처: <a href="https://fred.stlouisfed.org" target="_blank" rel="noopener">FRED</a> (세인트루이스 연은). 물가·실업률은 위 "물가와 고용", 국채 금리는 "금리·달러 한눈에"에 있어요.</p></div>'
            f'<div class="card"><h2>{T("연준", "연준 (Fed)")} 발표</h2><ul class="list">{"".join(fed) or none_or_fail(d, "연준", "최근 36시간 동안 새 발표가 없어요. 연설은 위 연준 인사 발언에 있어요.", "li")}</ul></div>'
            '</div></div>')


def _link_key(u) -> str:
    return re.sub(r"^https?://(www\.)?", "", str(u or "")).split("#")[0].rstrip("/").lower()


def econ_fc_card(d):
    """경제지표 예상치(컨센서스) 표: 예상이 이전보다 높은지 낮은지 화살표로. 앞으로 7일 발표 중 예상치가 없는 것도 날짜만 함께 보여 줌."""
    since = d.get("market_date") or ""
    rows = [x for x in d.get("econ_fc", []) if x["d"] > since or x.get("act")][:30]
    have = {(x["d"], g) for x in rows for g in (x.get("grp"), x["ko"])}
    ev = {(x["d"], x["title"]): x for x in d.get("events") or [] if x.get("type") == "econ"}
    for c in d.get("calendar") or []:
        if c["date"] > since and (c["date"], c["name"]) not in have:
            v = ev.get((c["date"], c["name"])) or {}
            rows.append({"d": c["date"], "time": v.get("time") or "", "ko": c["name"], "imp": v.get("imp") or 2, "fc": "", "prev": "", "act": ""})
    rows.sort(key=lambda x: x["d"])
    has_act = any(x.get("act") for x in rows)
    if not rows:
        return (f'<div class="card"><h2>경제지표 예상치</h2>{none_or_fail(d, "경제지표 예상치", "앞으로 남은 큰 지표 발표 예상치가 아직 없어요. 보통 그 주 월요일 전에 채워져요.")}</div>')

    def arrow(a, b):
        try:
            fa, fb = float(a.rstrip("%KMB")), float(b.rstrip("%KMB"))
        except (ValueError, AttributeError):
            return ""
        return '<span class="up">▲</span>' if fa > fb else '<span class="down">▼</span>' if fa < fb else '<span class="mini">=</span>'

    tr, last = [], None
    for x in rows:
        when = e(x["time"].replace("한국 ", "").replace(" ", "<br>", 1) if x["time"] else f'{int(x["d"][5:7])}/{int(x["d"][8:])}').replace("&lt;br&gt;", "<br>") if (x["d"], x["time"]) != last else ""
        last = (x["d"], x["time"])
        act = f'<b>{e(x["act"])}</b>' if x.get("act") else '<span class="mini">-</span>'
        tr.append(f'<tr class="{"hi" if x["imp"] >= 3 else ""}"><td class="sm" style="white-space:nowrap">{when}</td>'
                  f'<td>{"<b>" if x["imp"] >= 3 else ""}{e(x["ko"])}{"</b>" if x["imp"] >= 3 else ""}</td>'
                  f'<td class="r"><b>{e(x["fc"] or "-")}</b> {arrow(x["fc"], x["prev"])}</td><td class="r sm">{e(x["prev"] or "-")}</td>{f'<td class="r">{act}</td>' if has_act else ""}</tr>')
    return ('<div class="card"><h2>경제지표 일정과 예상치 <span>한국 시간</span></h2><div class="scroll"><table class="tbl efc">'
            f'<tr><th>언제</th><th>지표</th><th class="r">예상</th><th class="r">이전</th>{"<th class=r>실제</th>" if has_act else ""}</tr>' + "".join(tr) + '</table></div>'
            '<p class="note"><b>예상</b>은 기관·이코노미스트 예상을 모은 값(컨센서스)이에요. ▲는 지난번보다 높게, ▼는 낮게 나올 거라는 뜻이에요. '
            '시장은 실제 값이 예상과 얼마나 다른지에 크게 움직여요. 물가(CPI·PCE)는 예상보다 높으면, 고용은 예상보다 훨씬 강하면 금리 인하 기대가 줄어 주가에 부담이 될 때가 많아요. '
            '굵은 글씨는 시장에 큰 영향을 주는 지표예요. "-"는 아직 예상치가 없는 거예요. 출처: ForexFactory 주간 일정, FRED 발표 예정일. '
            f'{T("FOMC", "FOMC (연방공개시장위원회)")} 일정은 <a href="https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm" target="_blank" rel="noopener">연준 공식 달력</a>, 더 자세한 경제 일정은 <a href="https://www.econoday.com" target="_blank" rel="noopener">econoday</a></p></div>')


def panel_earnings(d):
    """실적: 최근 발표 결과(서프라이즈 막대) + 2주 안에 발표할 회사의 예상치. 자료는 estimates.py (d["_est"])."""
    est = d.get("_est") or {}
    fund = d.get("_fund") or d.get("stock_inline") or {}
    names = {r["t"]: (r.get("n") or "", r.get("c") or 0) for r in d.get("uni_rows", [])}
    sectors = {r["t"]: r.get("s") for r in d.get("uni_rows", [])}
    today = d.get("market_date") or ""
    epsf = lambda v: "-" if v is None else ("-$" if v < 0 else "$") + f"{abs(v):.2f}"  # noqa: E731

    def dots(x):
        h = [q for q in x.get("hist") or [] if q.get("act") is not None and q.get("est") is not None]
        return "".join(f'<i class="{"u" if q["act"] >= q["est"] else "d"}"></i>' for q in h)

    recent, upcoming = [], []
    for t, x in est.items():
        ed = x.get("earn") or ""
        if not ed:
            continue
        (upcoming if ed > today else recent).append((ed, t, x))
    # 최근 발표: 방금 발표한 분기(발표일 100일 안쪽에 끝난 분기)의 서프라이즈
    rows = []
    for ed, t, x in sorted(recent, reverse=True):
        h = [q for q in x.get("hist") or [] if q.get("act") is not None and q.get("est") is not None]
        if not h:
            continue
        last = h[-1]
        try:
            gap = (date.fromisoformat(ed) - date.fromisoformat(last["q"][:10])).days
        except ValueError:
            continue
        if not 0 <= gap <= 100:
            continue
        sp = last.get("sp")
        if sp is None and last["est"]:
            sp = (last["act"] / last["est"] - 1) * 100 * (1 if last["est"] > 0 else -1)
        rows.append((t, ed, last, sp or 0))
    def sp_rows(rs):
        m = max(min(max([abs(r[3]) for r in rs] or [5]), 50), 5)
        return "".join(
            f'<div class="sp-row" data-go-stock="{e(t)}"><div class="sp-n"><b>{e(t)}</b> <span class="mini">{e(names.get(t, ("",))[0][:18])}</span></div>'
            f'<div class="sp-bar"><i class="{"u" if sp >= 0 else "d"}" style="width:{min(abs(sp), m) / m * 50:.1f}%"></i></div>'
            f'<div class="sp-v {"up" if sp >= 0 else "down"}">{sp:+.1f}%</div>'
            f'<div class="sp-s mini">{e(ed[5:].replace("-", "/"))} · 실제 {epsf(last["act"])} / 예상 {epsf(last["est"])}</div></div>' for t, ed, last, sp in rs)

    # 실적 달력(d["_season"])이 있으면 지난 분기 전체 결과를 씀
    sea = d.get("_season") or {}
    srows = []
    for t, v in sea.items():
        la = v.get("last")
        if la and la.get("est") is not None and la.get("act") is not None:
            sp = la["sp"] if la.get("sp") is not None else ((la["act"] / la["est"] - 1) * 100 * (1 if la["est"] > 0 else -1) if la["est"] else 0)
            srows.append((t, la["d"], la, sp))
    if srows:
        beat = sum(1 for r in srows if r[2]["act"] >= r[2]["est"])
        n = len(srows)
        avg = sorted(r[3] for r in srows)[n // 2]
        sec = {}
        for r in srows:
            sec.setdefault(sectors.get(r[0]) or "기타", []).append(r[2]["act"] >= r[2]["est"])
        sec_html = "".join(
            f'<div class="sec-r"><span>{e(k)}</span><div class="sec-b"><i style="width:{sum(v) / len(v) * 100:.0f}%"></i></div><b>{sum(v) / len(v) * 100:.0f}%</b><span class="mini">{len(v)}곳</span></div>'
            for k, v in sorted(sec.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])) if len(v) >= 3)
        # 4칸 지도: 가로 = EPS 서프라이즈, 세로 = 다음 날 주가 반응, 점 크기 = 시가총액
        pts = [r for r in srows if r[2].get("rx") is not None]
        W, H, L, B, XM, YM = 360, 300, 16, 16, 30.0, 15.0
        # 대부분 회사가 가운데(±5%)에 몰려 있어서 제곱근 눈금으로 가운데를 넓게 폄. 범위 밖은 가장자리 안쪽에 둠
        sq = lambda v, m: (1 if v >= 0 else -1) * (min(abs(v), m) / m) ** 0.5  # noqa: E731
        px = lambda v: W / 2 + sq(v, XM) * (W / 2 - L)  # noqa: E731
        py = lambda v: H / 2 - sq(v, YM) * (H / 2 - B)  # noqa: E731
        q = {"ru": 0, "rd": 0, "lu": 0, "ld": 0}
        dots_svg = []
        caps = [names.get(r[0], ("", 0))[1] or 0 for r in pts]
        cmax = max(caps or [1]) or 1
        big_set = {t for (t, *_), c in sorted(zip(pts, caps), key=lambda z: -z[1])[:25]}  # 큰 회사 25곳은 로고로 (겹치면 작은 쪽은 점만)
        logos, placed = [], []
        for (t, ed, la, sp), cap in sorted(zip(pts, caps), key=lambda z: -z[1]):
            rx = la["rx"]
            won = la["act"] >= la["est"]  # 위 요약('예상 넘음')과 같은 기준. 예상과 같으면 넘은 쪽
            sp = abs(sp) if won else -abs(sp)
            qk = ("r" if won else "l") + ("u" if rx >= 0 else "d")
            q[qk] += 1
            rad = 3 + 11 * (cap / cmax) ** 0.5
            info = json.dumps([t, names.get(t, ("",))[0], ed[5:].replace("-", "/"), epsf(la["est"]), epsf(la["act"]), round(sp, 2), rx, qk, cap], ensure_ascii=False)
            cx, cy = px(sp), py(rx)
            dots_svg.append(f'<circle data-sc="{e(info)}" data-t="{e(t)}" cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" class="{"u" if rx >= 0 else "d"}"><title>{e(t)} 서프라이즈 {sp:+.1f}% · 주가 {rx:+.1f}%</title></circle>')
            rr = max(rad, 9)
            if t in big_set and all((cx - ox) ** 2 + (cy - oy) ** 2 > (rr + orr + 1) ** 2 for ox, oy, orr in placed):
                placed.append((cx, cy, rr))
                logos.append(f'<g class="lg" data-t="{e(t)}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" class="lg-bg"/>'
                             f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" class="lg-t">{e(t[:4])}</text>'
                             f'<image href="https://financialmodelingprep.com/image-stock/{e(t.replace(".", "-"))}.png" x="{cx - rr * .72:.1f}" y="{cy - rr * .72:.1f}" '
                             f'width="{rr * 1.44:.1f}" height="{rr * 1.44:.1f}" preserveAspectRatio="xMidYMid meet" onerror="this.remove()"/></g>')
        lab = lambda x, y, anc, txt, n: f'<text x="{x}" y="{y}" text-anchor="{anc}" class="ql">{txt} <tspan class="qn">{n}곳</tspan></text>'  # noqa: E731
        grid = (f'<rect x="{W / 2}" y="0" width="{W / 2}" height="{H / 2}" class="qa" data-q="ru"/><rect x="0" y="{H / 2}" width="{W / 2}" height="{H / 2}" class="qb" data-q="ld"/>'
                f'<rect x="0" y="0" width="{W / 2}" height="{H / 2}" class="qc" data-q="lu"/><rect x="{W / 2}" y="{H / 2}" width="{W / 2}" height="{H / 2}" class="qc" data-q="rd"/>'
                f'<line x1="{W / 2}" x2="{W / 2}" y1="0" y2="{H}" class="ax"/><line x1="0" x2="{W}" y1="{H / 2}" y2="{H / 2}" class="ax"/>'
                )
        labels = (lab(W - 6, 12, "end", "실적 좋고 주가 오름", q["ru"]) + lab(W - 6, H - 5, "end", "실적 좋은데 주가 내림", q["rd"])
                + lab(6, 12, "start", "실적 나쁜데 주가 오름", q["lu"]) + lab(6, H - 5, "start", "실적 나쁘고 주가 내림", q["ld"]))
        scatter = (f'<h3>실적과 주가 반응 4칸 지도</h3><div class="sc-wrap"><div class="sc-tools"><input id="sc-q" type="search" placeholder="티커로 찾기 (예: NVDA)" autocomplete="off" aria-label="지도에서 회사 찾기">'
                   f'<label class="mini"><input type="checkbox" id="sc-pf"> 내 포트폴리오 표시</label></div>'
                   f'<svg id="sc-map" viewBox="0 0 {W} {H}" role="img" aria-label="실적 서프라이즈와 다음 날 주가 반응">{grid}{"".join(dots_svg)}{"".join(logos)}{labels}</svg>'
                   f'<div class="sc-ax mini"><span>◀ 예상 못 미침</span><span>EPS 서프라이즈</span><span>예상 넘음 ▶</span></div></div>'
                   f'<div id="sc-info" class="sc-info" hidden></div><div id="sc-list" hidden></div>'
                   '<p class="note">점 하나가 회사 하나예요. 오른쪽일수록 실적이 예상보다 좋았고, 위쪽일수록 발표 다음 날 주가가 올랐어요. 점이 클수록 큰 회사예요. '
                   '점을 누르면 숫자가, 빈 칸을 누르면 그 칸의 회사 목록이 보여요. 큰 회사는 로고로 보여요(서로 겹치면 더 큰 회사만). 회사들이 가운데에 몰려 있어서 가운데를 넓게 펴서 그렸어요. 위 칸에 티커를 치면 그 회사가 강조돼요. 가로는 ±30%, 세로는 ±15%에서 잘라서 그 밖의 회사는 가장자리에 놓였어요. '
                   '"실적 좋은데 주가 내림" 칸이 많으면 시장이 이미 좋은 실적을 기대하고 있었다는 뜻일 때가 많아요.</p>') if pts else ""
        def top_rows(rs):
            return "".join(f'<div class="tp-r" data-go-stock="{e(t)}"><span class="tp-n"><b>{e(t)}</b> <span class="mini">{e(names.get(t, ("",))[0])}</span></span>'
                           f'<b class="{"up" if sp >= 0 else "down"}">{sp:+.1f}%</b>'
                           f'<span class="mini">{"주가 " + format(la["rx"], "+.1f") + "%" if la.get("rx") is not None else ""}</span></div>' for t, ed, la, sp in rs)
        ordered = sorted((r for r in srows if abs(r[2]["est"]) >= 0.1), key=lambda r: r[3])  # 예상 EPS가 0에 가까우면 %가 수천 %로 튐
        tops = (f'<div class="tp2"><div><h3>예상을 가장 크게 넘은 5곳</h3>{top_rows(ordered[::-1][:5])}</div>'
                f'<div><h3>예상에 가장 크게 못 미친 5곳</h3>{top_rows(ordered[:5])}</div></div>'
                '<p class="sub" style="margin:4px 0 0">예상 EPS가 10센트보다 작은 회사는 %가 지나치게 커져서 이 순위에서 뺐어요.</p>')
        allr = "".join(f'<tr data-go-stock="{e(t)}" class="clickable"><td><b>{e(t)}</b></td><td class="sm">{e(ed[5:].replace("-", "/"))}</td>'
                       f'<td class="r">{epsf(la["est"])}</td><td class="r">{epsf(la["act"])}</td><td class="r {"up" if sp >= 0 else "down"}">{sp:+.1f}%</td>'
                       f'<td class="r {"up" if (la.get("rx") or 0) >= 0 else "down"}">{format(la["rx"], "+.1f") + "%" if la.get("rx") is not None else "-"}</td></tr>'
                       for t, ed, la, sp in sorted(srows, key=lambda r: -names.get(r[0], ("", 0))[1]))
        rxs = sorted(r[2]["rx"] for r in pts)
        recent_html = (f'<div class="ern-sum"><div><b class="up">{beat}곳</b> 예상 넘음 <span class="mini">({beat / n * 100:.0f}%)</span></div>'
                       f'<div><b class="down">{n - beat}곳</b> 못 미침</div><div><span class="mini">서프라이즈 중간값</span> <b>{avg:+.1f}%</b></div>'
                       + (f'<div><span class="mini">다음 날 주가 중간값</span> <b>{rxs[len(rxs) // 2]:+.1f}%</b></div>' if rxs else "") + '</div>'
                       f'<div class="ern-bar"><i style="width:{beat / n * 100:.1f}%"></i></div>'
                       f'{scatter}{tops}'
                       f'<h3>업종별 예상 넘은 비율</h3><div class="sec-l">{sec_html}</div>'
                       f'<details class="more"><summary>전체 {n}곳 보기 (시가총액 순)</summary><div class="scroll"><table class="tbl ed-t">'
                       f'<tr><th>회사</th><th>발표일</th><th class="r">예상 EPS</th><th class="r">실제 EPS</th><th class="r">서프라이즈</th><th class="r">다음 날 주가</th></tr>{allr}</table></div></details>')
        recent_title = f'지난 분기 실적 결과 <span>최근 3달 · {n}곳</span>'
    elif rows:
        recent_html = f'<div class="sp-lg mini"><span>◀ 예상 못 미침</span><span>예상 넘음 ▶</span></div>{sp_rows(rows[:30])}'
        recent_title = '실적 발표 결과 <span>최근 3일</span>'
    else:
        recent_html = '<p class="empty">최근 3일 안에 실적을 발표한 큰 회사가 없거나, 아직 결과가 들어오지 않았어요.</p>'
        recent_title = '실적 발표 결과 <span>최근 3일</span>'
    # 다가오는 실적: 날짜별, 시가총액 큰 순서 (자세한 예상치가 없는 회사는 실적 달력의 예상 EPS만)
    have = {t for _, t, _ in upcoming}
    for t, v in (d.get("_season") or {}).items():
        nx = v.get("next")
        if nx and nx["d"] > today and t not in have:
            upcoming.append((nx["d"], t, {"eps": {"avg": nx.get("est")}, "_when": nx.get("when")}))
    by = {}
    for ed, t, x in upcoming:
        by.setdefault(ed, []).append((t, x))
    strip, days = "", []
    if by:
        mx = max(len(v) for v in by.values())
        strip = '<div class="ed-strip">' + "".join(
            f'<button type="button" class="ed-d" onclick="document.getElementById(\'ed-{k}\').scrollIntoView({{behavior:\'smooth\'}})"><span class="ed-c" style="height:{6 + len(v) / mx * 44:.0f}px"></span><b>{len(v)}</b><span>{int(k[5:7])}/{int(k[8:])}</span></button>'
            for k, v in sorted(by.items())) + '</div>'
    for k in sorted(by):
        items = sorted(by[k], key=lambda tx: -names.get(tx[0], ("", 0))[1])
        def row(tx):
            t, x = tx
            ep, rv, tr = x.get("eps") or {}, x.get("rev") or {}, x.get("trend") or {}
            ch = (tr["now"] / tr["d30"] - 1) * 100 if tr.get("d30") else None
            trs = (f'<span class="{"up" if ch > 0.5 else "down" if ch < -0.5 else "mini"}">{"▲" if ch > 0.5 else "▼" if ch < -0.5 else "="} {ch:+.1f}%</span>'
                   if ch is not None else '<span class="mini">-</span>')
            when = (fund.get(t) or {}).get("earn_when") or x.get("_when") or ""
            rng = f'<br><span class="mini">{epsf(ep["lo"])}~{epsf(ep.get("hi"))}</span>' if ep.get("lo") is not None else ""
            return (f'<tr data-go-stock="{e(t)}" class="clickable"><td style="white-space:nowrap"><b>{e(t)}</b><br><span class="mini">{e(when)}</span></td>'
                    f'<td class="r"><b>{epsf(ep.get("avg"))}</b>{rng}</td>'
                    f'<td class="r">{money(rv.get("avg")) if rv.get("avg") else "-"}</td><td class="r">{trs}</td><td class="r"><span class="bdots">{dots(x)}</span></td></tr>')
        head = '<tr><th>회사</th><th class="r">예상 EPS</th><th class="r">예상 매출</th><th class="r">30일 변화</th><th class="r">지난 4번</th></tr>'
        top, rest = items[:8], items[8:]
        more = (f'<details class="more"><summary>그 밖의 {len(rest)}곳</summary><div class="scroll"><table class="tbl ed-t">{head}{"".join(map(row, rest))}</table></div></details>' if rest else "")
        days.append(f'<h3 id="ed-{k}">{nice_date(k)}</h3><div class="scroll"><table class="tbl ed-t">{head}{"".join(map(row, top))}</table></div>{more}')
    up_html = strip + ("".join(days) or '<p class="empty">2주 안에 실적을 발표할 회사 자료가 아직 없어요.</p>')
    return (f'<div class="card"><h2>{recent_title}</h2>' + recent_html +
            '<p class="note">막대는 실제 EPS가 애널리스트 평균 예상보다 몇 % 높거나 낮았는지예요(서프라이즈). 회사를 누르면 종목 화면에서 예상 vs 실제 그래프를 볼 수 있어요. '
            '예상을 넘어도 앞으로의 전망(가이던스)이 나쁘면 주가가 내릴 수 있어요.</p></div>' + emove_card(d) +
            '<div class="card"><h2>다가오는 실적 <span>2주 · 미국 날짜</span></h2>' + up_html +
            '<p class="note"><b>예상 EPS</b>는 애널리스트 예상 평균(아래 작은 글씨는 가장 낮은~높은 예상), <b>30일 변화</b>는 한 달 동안 예상치를 올렸는지(▲) 내렸는지(▼), '
            '<b>지난 4번</b>은 최근 4분기 결과예요(빨강 = 예상 넘음, 파랑 = 못 미침, 왼쪽이 오래된 것). 출처: 야후파이낸스</p></div>')


def panel_gurus(d):
    posts = []
    for p in d.get("experts", []):
        summ = "".join(f"<li>{e(x)}</li>" for x in p.get("summary", []))
        take = f'<div class="w">생각해 볼 점: {e(p["takeaway"])}</div>' if p.get("takeaway") else ""
        posts.append(f'<li><div class="sm">{e(p["source"])}</div><div class="t"><a href="{e(p["link"])}" target="_blank" rel="noopener">'
                     f'{e(p.get("title_ko") or p["title"])}</a></div><ul class="reasons">{summ}</ul>{take}</li>')
    return ('<div class="card"><h2>투자 대가 칼럼</h2><p class="sub" style="margin:-4px 0 6px">하워드 막스(오크트리), 제러미 그랜섬(GMO), 다모다란 교수, 모건 하우절처럼 '
            '유명 투자자와 운용사가 시장을 어떻게 보는지 쓴 글이에요. 매일 나오지 않고 새 글이 올라온 날만 한국어 요약이 보여요. '
            '단기 매매보다는 금리·경기·거품 같은 큰 흐름을 생각할 때 참고하는 용도예요.</p>'
            f'<ul class="list">{"".join(posts) or none_or_fail(d, "대가 새 글", "오늘은 새 글이 없어요.", "li")}</ul></div>')


def money(v):
    if v is None:
        return "-"
    a = abs(v)
    return ("-" if v < 0 else "") + (f"${a / 1e9:,.1f}B" if a >= 1e9 else f"${a / 1e6:,.0f}M")


NEW_TAG = ' <span class="tag hot">새 공시</span>'
OLD_TAG = ' <span class="tag">오래됨</span>'


def lev_row(x):
    sub = f'{e(x["long"])} {money(x.get("long_dv"))}'
    if x.get("short"):
        sub += f' · {e(x["short"])} {money(x.get("short_dv"))}'
    bar, val = "", ""
    if x.get("long_share") is not None:
        bar = f'<div class="split"><i style="width:{x["long_share"]:.0f}%"></i></div>'
        val = f'상승 베팅 {x["long_share"]:.0f}%'
    elif x.get("long_vs"):
        val = f'평소 {x["long_vs"]:.1f}배'
    return f'<div class="row"><div class="nm"><b>{e(x["label"])}</b><div class="sm">{sub}</div>{bar}</div><div class="vl">{val}</div></div>'


def panel_filings(d):
    from .sec import FORMS
    fa = d.get("filings_all") or {"8-K": d.get("filings", [])}
    chips = "".join(f'<button class="chip" data-form="{e(k)}" aria-pressed="{str(k == "8-K").lower()}">{e(k)} <span class="mini">{len(fa.get(k, []))}</span></button>' for k in FORMS)
    P = [f'<div class="card"><h2>공시</h2><div class="chips">{chips}</div><p class="sub" id="form-desc"></p>'
         f'<div class="search">{SEARCH_SVG}<input id="fq" type="search" placeholder="티커나 회사 이름으로 찾기" autocomplete="off" aria-label="공시 검색"></div>'
         '<div class="toolbar"><label class="toggle" id="f-imp-wrap"><input type="checkbox" id="f-imp" checked>중요 공시만</label><span class="mini" id="f-count"></span></div>'
         '<div id="f-list"></div><button class="more-btn" id="f-more">더 보기</button>'
         '<p class="note">최근 36시간 동안 SEC에 올라온 상장사 공시예요. 큰 회사부터 보여요. 8-K의 "중요"는 실적, 임원 변경, 중요 계약, 인수합병, 구조조정 같은 항목이에요.</p></div>']
    return "".join(P)


def flow_cards(d) -> tuple[str, str]:
    """머니플로우를 (섹터 자금 흐름 카드, 레버리지 ETF·옵션 쏠림 카드) 둘로. 앞은 테마·섹터, 뒤는 심리·수급 화면에 들어감."""
    fl = d.get("flows") or {}
    secs = fl.get("sectors", [])
    rows = [{"label": x["s"], "value": x["f1"] / 1e9 if x["f1"] else 0,
             "tip": f'{x["s"]}\n1일 {money(x["f1"])}, 5일 {money(x["f5"])}\n{x["n"]}종목 중 {x["up"]}개 상승'} for x in secs]
    lev = "".join(lev_row(x) for x in fl.get("lev", []))
    of = fl.get("opt", [])
    callh = sorted((x for x in of if x["call_share"] >= 50), key=lambda x: -x["call_share"])[:6]
    puth = sorted((x for x in of if x["call_share"] < 50), key=lambda x: x["call_share"])[:6]
    li = lambda xs: "".join(f'<div class="row"><div class="nm"><b>{e(x["t"])}</b><div class="sm">콜 {x["cv"]:,.0f} · 풋 {x["pv"]:,.0f}계약</div></div>'
                            f'<span class="pill {"up" if x["call_share"] >= 50 else "down"}">콜 {x["call_share"]:.0f}%</span></div>' for x in xs)
    sec_card = (f'<div class="card"><h2>섹터별 자금 흐름 <span class="mini" style="font-weight:400">오늘 · 추정</span></h2>'
                f'{diverging_bars(rows, fmt="{:+,.1f}B", axis="{:+,.1f}B", legend=("돈이 들어옴(추정)", "돈이 빠짐(추정)")) if rows else "<p class=empty>자료 없음</p>"}'
                '<p class="note">무료로 구할 수 있는 실제 펀드 자금 유출입 자료가 없어서 추정치예요. 오른 종목의 거래대금은 +, 내린 종목은 -로 더한 값이에요.</p></div>')
    bet_card = (f'<div class="card"><h2>개인·옵션 쏠림</h2>'
                f'<h3>레버리지 ETF로 본 개인 심리</h3><div class="rows">{lev or "<p class=empty>자료 없음</p>"}</div>'
                f'<h3>옵션 쏠림</h3><div class="rows two"><div><p class="sm">콜(상승 베팅)이 많은 종목</p>{li(callh)}</div><div><p class="sm">풋(하락 대비)이 많은 종목</p>{li(puth)}</div></div>'
                '<p class="note">레버리지 ETF는 상승 베팅(TQQQ·SOXL)과 하락 베팅(SQQQ·SOXS) 거래대금 비율이에요. 옵션 쏠림은 미리 계산한 옵션 종목 안에서 콜·풋 거래량을 비교해요.</p></div>')
    return sec_card, bet_card


def panel_insider(d):
    ins = d.get("insider") or {}
    many = ' <span class="tag hot">여러 명</span>'

    def ins_rows(rs, kind):
        if not rs:
            return none_or_fail(d, "임원 매매" if kind in ins.get("failed", []) else "", "해당하는 거래가 없어요.")
        body = "".join(f'<tr><td><b>{e(r["ticker"])}</b>{many if r.get("cluster") else ""}'
                       f'<div class="sm">{e(r["company"])}</div></td><td>{e(r["insider"])}<div class="sm">{e(r["title"])}</div></td>'
                       f'<td class="r"><b>{e(r["value"].replace("+", ""))}</b><div class="sm">지분 {e(r["own_chg"])}</div></td></tr>' for r in rs)
        return f'<div class="scroll"><table class="tbl">{body}</table></div>'

    return (f'<div class="card"><h2>{T("임원 매매", "내부자 거래 (임원 매매)")}</h2><p class="sub" style="margin:-4px 0 4px">최근 2~3일 신고분 (Form 4)</p>'
             f'<h3>매수 (50만 달러 이상)</h3>{ins_rows(ins.get("buys", []), "매수")}<h3>매도 (1천만 달러 이상)</h3>{ins_rows(ins.get("sells", []), "매도")}'
             f'<p class="note">{T("클러스터 매수")}처럼 여러 임원이 함께 산 경우가 더 의미 있어요. 매도는 세금·분산 목적이 많아 신호가 약해요. '
             '출처: <a href="http://openinsider.com" target="_blank" rel="noopener">openinsider</a>. 정치인 거래는 '
             '<a href="https://www.capitoltrades.com/trades" target="_blank" rel="noopener">capitoltrades</a> (최대 45일 늦게 신고)</p></div>')


def panel_funds(d):
    cons = d.get("consensus") or {}
    ctxt = ""
    if cons.get("buys"):
        ctxt += "<p><b>여러 곳이 함께 산 종목</b> " + ", ".join(f"{e(k)} ({v}곳)" for k, v in cons["buys"]) + "</p>"
    if cons.get("sells"):
        ctxt += "<p><b>여러 곳이 함께 판 종목</b> " + ", ".join(f"{e(k)} ({v}곳)" for k, v in cons["sells"]) + "</p>"
    if cons.get("held"):
        ctxt += "<p><b>많이 들고 있는 종목</b> " + ", ".join(f"{e(k)} ({v}곳)" for k, v in cons["held"]) + "</p>"
    funds = []
    for f in d.get("funds", []):
        top = "".join(f'<tr><td>{e(t["stock"])}</td><td class="r">{t["w"]:.1f}%</td><td class="r sm">{e(t["chg"])}</td></tr>' for t in f["top"][:10])
        bs = ", ".join(f'{e(b["stock"])}({e(b["act"])})' for b in f["buys"][:5]) or "-"
        ss = ", ".join(f'{e(x["stock"])}({e(x["act"])})' for x in f["sells"][:5]) or "-"
        funds.append(f'<details class="fund"><summary><b>{e(f["name"])}</b>{NEW_TAG if f.get("new") else OLD_TAG if f.get("old") else ""}'
                     f'<span class="sm">{e(f["period"])} 분기{" · " + e(f["date"]) + " 제출" if f.get("old") else ""} · {f["count"]}종목 · ${f["total_b"]:,.1f}B</span></summary>'
                     f'<div class="scroll"><table class="tbl"><tr><th>보유 상위</th><th class="r">비중</th><th class="r">직전 대비</th></tr>{top}</table></div>'
                     f'<p class="sm" style="margin:8px 0 2px"><b>산 종목</b> {bs}</p><p class="sm" style="margin:2px 0"><b>판 종목</b> {ss}</p>'
                     f'<p class="note"><a href="{e(f["link"])}" target="_blank" rel="noopener">SEC 원문</a> · {e(f["date"])} 공시</p></details>')
    lost = d.get("funds_failed") or []
    miss = f'<p class="empty">수집 실패 {len(lost)}곳: {e(", ".join(lost))}. 다음 실행 때 다시 받아요.</p>' if lost else ""
    return (f'<div class="card"><h2>헤지펀드·기관 포트폴리오 ({T("13F")})</h2>{ctxt}'
             f'{"".join(funds) or none_or_fail(d, "13F", "자료가 없어요.")}{miss}'
             '<p class="note">버핏, 드러켄밀러, 애크먼, 르네상스 등 16곳의 가장 최근 13F예요. 13F는 분기가 끝나고 최대 45일 뒤에 나오고 미국 주식 매수 포지션만 보여 줘요. '
             '지금도 보유 중이라는 뜻은 아니에요. 제출한 지 1년이 넘은 펀드는 "오래됨"으로 표시해 맨 아래에 두고, 함께 사고판 종목 계산에서 빼요. 더 보기: <a href="https://www.dataroma.com/m/home.php" target="_blank" rel="noopener">dataroma</a>, '
             '<a href="https://whalewisdom.com" target="_blank" rel="noopener">whalewisdom</a></p></div>')


def panel_congress(d):
    P = []
    cs = d.get("congress_sum") or {}
    hot = ""
    if cs.get("buys"):
        hot += "<p><b>많이 산 종목</b> " + ", ".join(f'<a href="#" data-stock="{e(k)}">{e(k)}</a> {v}건' for k, v in cs["buys"][:8]) + "</p>"
    if cs.get("sells"):
        hot += "<p><b>많이 판 종목</b> " + ", ".join(f'<a href="#" data-stock="{e(k)}">{e(k)}</a> {v}건' for k, v in cs["sells"][:8]) + "</p>"
    chips = "".join(f'<button class="chip" data-cgf="{k}" aria-pressed="{str(k == "all").lower()}">{v}</button>'
                    for k, v in (("all", "전체"), ("민주당", "민주당"), ("공화당", "공화당"), ("상원", "상원"), ("하원", "하원"), ("매수", "매수"), ("매도", "매도")))
    P.append('<div class="card"><h2>미국 의회 의원 주식 거래</h2>'
             '<p class="credit">거래 자료: <a href="https://www.bargo.ai/free-apis/congress" target="_blank" rel="noopener">Bargo Congress Trades</a> '
             '(하원 서기·상원 공식 신고서 기반) · 정당: congress-legislators 공개 명단</p>'
             f'{hot}<div class="chips">{chips}</div>'
             f'<div class="search">{SEARCH_SVG}<input id="cgq" type="search" placeholder="의원 이름이나 티커로 찾기" autocomplete="off" aria-label="의원 거래 검색"></div>'
             '<div class="mini" id="cg-count"></div><div id="cg-list"></div><button class="more-btn" id="cg-more">더 보기</button>'
             f'<p class="note">{T("정치인 주식 거래")} 신고는 거래 후 최대 45일 늦게 나와요. 금액은 구간(예: $1,001~$15,000)으로만 공개돼요. '
             '"신고 후 수익률"은 신고 당시 추정 가격 대비 최근 가격 변화예요. 원본 자료를 통째로 다시 배포하는 것은 이용 조건상 안 돼요.</p></div>')
    P.append('<div class="card"><h2>트럼프 대통령 거래 공시</h2>'
             '<p style="line-height:1.7;margin:0 0 8px">대통령은 미국 정부윤리청(OGE)에 거래 보고서(Form 278-T)를 내요. 엔비디아·팔란티어 같은 개별 주식과 지방채·회사채 거래가 수백~수천 건씩 담겨 있어요. '
             '보고서가 <b>스캔한 PDF</b>로만 공개돼서 이 대시보드가 숫자를 자동으로 읽어 올 수는 없어요. 아래 공식 목록에서 최신 보고서를 직접 확인하세요.</p>'
             '<div class="links"><a href="https://extapps2.oge.gov/201/Presiden.nsf/PAS+Index?OpenView" target="_blank" rel="noopener">OGE 대통령·부통령 공시 목록</a>'
             '</div>'
             '<p class="note">278-T는 거래 후 30~45일 안에 내야 하지만 늦게 내는 경우도 있어요. 금액은 구간으로만 나와요.</p></div>')
    return "".join(P)


# ── 탭: 심리·수급 ─────────────────────────────
def line_chart(dates, series, lo=None, hi=None, guides=(), fmt="{:.0f}%", W=420, H=150) -> str:
    """간단한 선 그래프. series: [(이름, 색, 값 목록)], guides: 가로 기준선 값."""
    vals = [v for _, _, vs in series for v in vs if v is not None]
    if len(dates) < 2 or not vals:
        return ""
    lo = min(vals) if lo is None else lo
    hi = max(vals) if hi is None else hi
    L, R, T_, B_ = 6, 40, 8, 20
    n = len(dates)
    x = lambda i: L + i * (W - L - R) / (n - 1)  # noqa: E731
    y = lambda v: T_ + (hi - v) / ((hi - lo) or 1) * (H - T_ - B_)  # noqa: E731
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="추이 그래프">']
    for g in guides:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="var(--line)" stroke-dasharray="3 3"/>'
                 f'<text x="{W - R + 4}" y="{y(g) + 4:.1f}" font-size="10.5" fill="var(--ink2)">{fmt.format(g)}</text>')
    for name, col, vs in series:
        pts = "".join(f'{"M" if i == 0 or vs[i - 1] is None else "L"}{x(i):.1f},{y(v):.1f}' for i, v in enumerate(vs) if v is not None)
        o.append(f'<path d="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
    o.append(f'<text x="{L}" y="{H - 4}" font-size="10.5" fill="var(--ink2)">{e(dates[0][2:].replace("-", "."))}</text>'
             f'<text x="{W - R}" y="{H - 4}" font-size="10.5" fill="var(--ink2)" text-anchor="end">{e(dates[-1][2:].replace("-", "."))}</text></svg>')
    leg = "".join(f'<span><i style="background:{col}"></i>{e(name)}</span>' for name, col, _ in series)
    return f'<div class="lc"><div class="legend">{leg}</div>' + "".join(o) + "</div>"


def breadth_card(d) -> str:
    from .sentiment import breadth_say
    b = d.get("breadth") or {}
    if not b.get("n"):
        return f'<div class="card"><h2>{T("시장 폭")}</h2>{none_or_fail(d, "시장 폭", "자료가 없어요.")}</div>'
    pc = lambda v: "-" if v is None else f"{v:.0f}%"  # noqa: E731
    kv = [("20일선 위", pc(b.get("a20")), "단기 추세"), ("50일선 위", pc(b.get("a50")), "중기 추세"), ("200일선 위", pc(b.get("a200")), "장기 추세"),
          ("52주 신고가", f'{b.get("hi", 0)}개', "1년 중 최고가"), ("52주 신저가", f'{b.get("lo", 0)}개', "1년 중 최저가"),
          ("오늘 상승", f'{b.get("up", 0)}개', f'하락 {b.get("down", 0)}개')]
    h = b.get("hist") or []
    chart = line_chart([x["d"] for x in h], [("50일선 위", "var(--accent)", [x.get("a50") for x in h]), ("200일선 위", "#f47230", [x.get("a200") for x in h])],
                       0, 100, (20, 50, 80)) if len(h) >= 2 else f'<p class="sub">추이 그래프는 내일부터 하루에 한 점씩 쌓여요.</p>'
    return (f'<div class="card"><h2>{T("시장 폭")} <span class="mini" style="font-weight:400">S&amp;P500 {b["n"]}종목</span></h2>'
            f'<div class="kv">{"".join(f"<div><div class=k>{k}</div><div class=v>{v}</div><div class=s>{s_}</div></div>" for k, v, s_ in kv)}</div>'
            f'<p style="margin:12px 0 4px;font-weight:650">{e(breadth_say(b))}</p>{chart}'
            '<p class="note">지수는 큰 종목 몇 개만 올라도 오를 수 있어요. 그래서 "몇 개 종목이 함께 오르고 있나"를 따로 봐요. '
            '200일선 위 비율이 80%를 넘으면 과열, 20% 아래면 바닥권으로 많이 봐요. 이 대시보드가 받은 주가로 직접 계산했어요. '
            '더 보기: <a href="https://www.indexindicators.com" target="_blank" rel="noopener">indexindicators</a></p></div>')


def aaii_card(d) -> str:
    from .sentiment import aaii_say
    a = d.get("aaii")
    if not a:
        return (f'<div class="card"><h2>{T("AAII 개인투자자 심리", "AAII 투자심리 조사")}</h2>{none_or_fail(d, "AAII 심리", "자료가 없어요.")}'
                '<p class="note"><a href="https://www.aaii.com/sentimentsurvey" target="_blank" rel="noopener">AAII에서 직접 보기</a></p></div>')
    avg = a["avg"]
    parts = [("낙관", a["bull"], "var(--up)", avg["bull"]), ("중립", a["neutral"], "#9aa3b2", avg["neutral"]), ("비관", a["bear"], "var(--down)", avg["bear"])]
    bar = "".join(f'<i style="width:{v:.1f}%;background:{c}" data-tip="{k} {v:.1f}% (장기 평균 {m}%)"></i>' for k, v, c, m in parts)
    rows = "".join(f'<div class="row"><div class="nm"><b>{k}</b><div class="sm">장기 평균 {m}%</div></div><div class="vl">{v:.1f}%</div>'
                   f'<span class="pill {"up" if v - m > 0.5 else "down" if v - m < -0.5 else "flat"}">평균 {"+" if v >= m else ""}{v - m:.1f}%p</span></div>' for k, v, _, m in parts)
    h = a.get("hist") or []
    chart = line_chart([x["d"] for x in h], [("낙관", "var(--up)", [x["bull"] for x in h]), ("비관", "var(--down)", [x["bear"] for x in h])],
                       guides=(30, 50)) if len(h) >= 4 else ""
    stale = '<p class="note" style="color:var(--up-text)">이번에는 새 결과를 받지 못해서 지난번 저장한 결과예요.</p>' if a.get("stale") else ""
    return (f'<div class="card"><h2>{T("AAII 개인투자자 심리", "AAII 투자심리 조사")} <span class="mini" style="font-weight:400">{nice_date(a["d"])} 발표</span></h2>'
            f'<div class="stack3">{bar}</div><div class="rows">{rows}</div>'
            f'<p style="margin:12px 0 4px;font-weight:650">낙관 − 비관 = {a["spread"]:+.1f}%p. {e(aaii_say(a))}</p>{chart}{stale}'
            '<p class="note">미국개인투자자협회(AAII) 회원에게 "앞으로 6개월 주식시장이 어떨 것 같나"를 매주 묻는 조사예요. 목요일에 발표돼요. '
            '개인이 지나치게 비관적일 때 바닥, 지나치게 낙관적일 때 고점이 나오는 일이 많아서 거꾸로 해석하기도 해요. '
            '출처: <a href="https://www.aaii.com/sentimentsurvey" target="_blank" rel="noopener">aaii.com</a></p></div>')


def cot_card(d) -> str:
    cs = d.get("cot") or []
    if not cs:
        return f'<div class="card"><h2>{T("COT 선물 포지션", "COT 보고서")}</h2>{none_or_fail(d, "COT 선물 포지션", "자료가 없어요.")}</div>'
    body = ""
    for c in cs:
        idx = c.get("idx")
        side = "순매수" if c["net"] > 0 else "순매도"
        extreme = idx is not None and (idx >= 90 or idx <= 10)
        hot = ' <span class="tag hot">극단</span>' if extreme else ""
        gauge = (f'<div class="cot-g" data-tip="최근 3년 중 위치 {idx} (0 = 가장 많이 팔았을 때, 100 = 가장 많이 샀을 때)"><i style="left:{idx}%"></i></div>'
                 if idx is not None else "")
        body += (f'<div class="cot-r"><div class="cot-h"><b>{e(c["name"])}</b>'
                 f'<span><b class="{"up" if c["net"] > 0 else "down"}">{side} {abs(c["net"]):,}</b>'
                 f' <span class="mini">한 주 {c["chg"]:+,}</span></span></div>{gauge}'
                 f'<div class="mini">3년 중 위치 <b>{idx if idx is not None else "-"}</b>{hot}</div></div>')
    return (f'<div class="card"><h2>{T("COT 선물 포지션", "COT 보고서")} <span class="mini" style="font-weight:400">{nice_date(cs[0]["d"])} 기준</span></h2>'
            f'<p class="sub" style="margin:-4px 0 6px">큰손 투기 세력의 순포지션 (계약 수). 막대의 점은 최근 3년 중 어디쯤인지예요.</p><div class="cot-l">{body}</div>'
            '<p class="note">미국 상품선물거래위원회(CFTC)가 매주 금요일에 내는 보고서로, 그 주 화요일 기준이에요. "큰손 투기 세력"은 헤지펀드 같은 비상업 거래자예요. '
            '이들이 산 계약에서 판 계약을 뺀 값(순포지션)과, 그 값이 최근 3년 중 어디쯤인지(0~100)를 보여 줘요. 90 이상이나 10 이하처럼 한쪽으로 몰리면 반대로 움직일 때 크게 움직이기도 해요. '
            '출처: <a href="https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm" target="_blank" rel="noopener">CFTC</a> · '
            '더 보기: <a href="https://www.cot-reports.com" target="_blank" rel="noopener">cot-reports</a></p></div>')


def panel_sentiment(d):
    """시장 폭 · 투자 심리(CNN·AAII·VIX) · 선물 포지션(COT) · 개인·옵션 쏠림."""
    return (f'{valuation_card(d, none_or_fail)}<div class="split2"><div>{breadth_card(d)}{aaii_card(d)}</div>'
            f'<div>{mood_card(d).replace("<section", "<div").replace("</section>", "</div>")}{fg_parts(d)}'
            f'<div class="card"><h2>{T("VIX 기간구조")}</h2>{vix_term_chart(d.get("vix_term") or [])}</div></div></div>'
            f'{cot_card(d)}{flow_cards(d)[1]}')


# ── 탭: 도구 ─────────────────────────────────
def panel_sizer():
    """포지션 규모·리스크 계산기. 계산은 app_js.py의 sizer 부분, 입력은 이 브라우저에만 저장."""
    return ('<div class="cards2"><div class="card"><h2>포지션 규모 계산기</h2>'
            '<p class="sub" style="margin-top:-4px">"한 번 틀렸을 때 계좌의 몇 %까지 잃어도 괜찮은가"를 먼저 정하고, 거기에 맞춰 몇 주를 살지 계산해요.</p>'
            '<div class="sz-in">'
            '<label><span>계좌 금액 $</span><input id="sz-acct" type="number" inputmode="decimal" placeholder="10000"></label>'
            '<label><span>한 번에 잃어도 되는 비율 %</span><input id="sz-risk" type="number" inputmode="decimal" placeholder="1" step="0.1"></label>'
            '<label><span>종목 (선택)</span><input id="sz-t" placeholder="티커 (예: NVDA)" autocomplete="off"></label>'
            '<label><span>살 가격 $</span><input id="sz-entry" type="number" inputmode="decimal" placeholder="100"></label>'
            '<label><span>손절 가격 $</span><input id="sz-stop" type="number" inputmode="decimal" placeholder="95"></label>'
            '<label><span>목표 가격 $ (선택)</span><input id="sz-tgt" type="number" inputmode="decimal" placeholder="115"></label>'
            '</div><div class="suggest" id="sz-box" hidden></div>'
            '<div class="chips" id="sz-quick"></div></div>'
            '<div class="card"><h2>계산 결과</h2><div id="sz-out"></div></div></div>'
            '<div class="card"><p class="note"><b>계산용 참고 도구이며 투자 권유가 아니에요.</b> 손절 가격에 정확히 팔린다고 가정했어요. 실제로는 갭 하락으로 더 낮게 팔릴 수 있고, 수수료·세금·환전 비용은 빠져 있어요. '
            '입력한 값은 이 브라우저에만 저장돼요. 종목을 고르면 마지막 종가가 살 가격에 들어가고, 손절 후보(20일선·50일선·-5%·-8%)를 눌러 넣을 수 있어요.</p></div>')


def panel_glossary():
    chips = "".join(f'<button class="chip" data-c="{c}">{c}</button>' for c in ["전체"] + CATEGORIES)
    return ('<div class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
            '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
            '<input id="q" type="search" placeholder="용어 검색 (예: CPI, 감마, PER, 콘탱고)" autocomplete="off" aria-label="용어 검색"></div>'
            f'<div class="chips">{chips}</div><div class="gcount" id="gcount"></div><div class="gl" id="gl"></div>')


# ── 데이터 정리 (화면용으로 작게) ─────────────────
def _round(v, nd=2):
    return round(v, nd) if isinstance(v, float) else v


def _round_deep(x):
    if isinstance(x, dict):
        return {k: _round_deep(v) for k, v in x.items()}
    return [_round_deep(v) for v in x] if isinstance(x, list) else _round(x)


def compact_uni(rows):
    out = []
    for r in rows:
        x = {k: _round(r.get(k)) for k in ("t", "n", "s", "g", "p", "ch", "w", "m1", "m3", "ytd", "vr", "rsi", "ma20", "ma50", "ma200", "hi52", "si", "sr", "pe")}
        x["dv"] = round(r["dv"]) if r.get("dv") else None
        x["dv20"] = round(r["dv20"]) if r.get("dv20") else None
        x["c"] = round(r["c"]) if r.get("c") else None
        x["hw"] = round(r["hw"]) if r.get("hw") and r["hw"] != r.get("c") else None
        x["dup"] = 1 if r.get("dup") else None
        x["g"] = [g for g in r.get("g", []) if g != "EXTRA"]
        if r.get("etf"):
            x["etf"] = 1
        out.append({k: v for k, v in x.items() if v is not None})
    return out


def compact_opt(opts, only=None):
    out = {}
    for s, o in opts.items():
        if only is not None and s not in only:
            continue
        ex = o.get("expiries", [])
        out[s] = {
            "spot": o["spot"], "gex_b": o["gex_total_b"], "zg": o.get("zero_gamma"), "call_wall": o.get("call_wall"),
            "put_wall": o.get("put_wall"), "max_pain": o.get("max_pain"), "near_exp": o["near_exp"], "em": o["exp_move"],
            "em_pct": o["exp_move_pct"], "iv": o.get("atm_iv"), "pc_oi": o["pc_oi"], "pc_vol": o["pc_vol"], "notes": o["notes"],
            "gex": [{"k": r["strike"], "g": round(r["gex"], 2)} for r in o["gex_chart"]],
            "oi": [{"k": r["strike"], "c": int(r["call"]), "p": int(r["put"])} for r in o["oi_chart"]],
            "exps": f"{ex[0][5:]}~{ex[-1][5:]} ({len(ex)}개)" if ex else "", "step": o.get("step", 1), **(o.get("ivr") or {}),
            "oi_total": o.get("total_oi", 0),
        }
    return out


# 메뉴 5개: (이름, 아이콘, 안에 들어가는 화면들). 첫 번째 화면이 메뉴를 눌렀을 때 열림
GROUPS = [("시장", "M3 12l3-3 4 4 7-8 4 4", [("market", "오늘 시장"), ("live", "실시간 주도주"), ("heatmap", "히트맵"), ("themes", "테마·섹터"), ("chain", "밸류체인"), ("sentiment", "심리·수급")]),
          ("종목", "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4", [("stock", "종목 찾기"), ("rank", "순위"), ("discover", "발굴"), ("options", "옵션")]),
          ("기관·내부자", "M4 20V10l8-6 8 6v10zM9 20v-6h6v6", [("insider", "임원 매매"), ("congress", "의원·대통령"), ("funds", "투자 대가")]),
          ("서학개미", "M4 18h16M6 15l4-4 3 3 5-6M18 8h-3M18 8v3", [("seohak", "서학개미 데일리"), ("reddit", "미국 개미")]),
          ("뉴스·일정", "M5 5h14v14H5zM8 9h8M8 13h8M8 17h5", [("weekly", "주간 리포트"), ("news", "뉴스"), ("filings", "공시"), ("calendar", "일정"), ("earnings", "실적"), ("fed", "경제·연준")]),
          ("도구", "M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17v3h3l5.3-5.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z", [("portfolio", "내 포트폴리오"), ("etf", "ETF 적립식"), ("etfin", "ETF 속 보기"), ("mix", "섞어 담기"), ("dividend", "배당 시뮬레이션"), ("sizer", "포지션 계산기"), ("glossary", "용어사전")])]
# 메뉴 이름: 영어를 크게, 한글을 작게 (2026-12-19 사용자 선택). 휴대폰 아래 메뉴는 아이콘 + 영어
GROUP_EN = {"시장": "Market", "종목": "Stocks", "기관·내부자": "Smart Money", "서학개미": "K-Flow", "뉴스·일정": "Insights", "도구": "Toolkit"}
# 전체 메뉴(한눈에 보기)와 검색에 쓰는 화면 설명: 화면 키 → (한 줄 설명, 찾을 때 쓰는 낱말)
# 새 화면을 GROUPS에 넣으면 여기에도 한 줄 넣기 (없으면 설명 없이 이름만 보임)
SCREEN_INFO = {
    "market": ("지수·히트맵·돈의 흐름·금리 등 오늘 한 장 요약", "요약 지수 차트 돈의 흐름 돈 몰린 업종 금리 달러 오늘의 한 줄"),
    "live": ("장중 1분마다 많이 오르는 종목 순위", "실시간 급등 주도주 장중"),
    "heatmap": ("S&P500 큰 회사들을 색 칸으로 한눈에", "시장 지도 히트맵 맵"),
    "themes": ("주도 테마, 섹터 로테이션, 업종별 거래대금", "테마 섹터 로테이션 거래대금 뉴스 관심도"),
    "chain": ("테마마다 재료부터 완성품까지 어느 회사가 맡는지", "테마 사전 밸류체인 공급망 가치사슬 관련주 단계 테마주"),
    "sentiment": ("증시 PER·시장 폭·공포탐욕·AAII·VIX·COT 선물 포지션", "증시 per 실러 per cape 고평가 저평가 심리 공포 탐욕 aaii vix cot 시장 폭 레버리지 쏠림 옵션 쏠림 풋콜"),
    "stock": ("한 종목의 소개·재무·실적·계절성·뉴스", "종목 검색 재무 계절성 회사 소개 실적 그래프"),
    "rank": ("시총·거래대금·거래 급증·상승·하락·공매도 순위", "순위 공매도 거래대금 상승률 하락률 거래 급증"),
    "discover": ("조건에 맞는 종목 골라내기", "발굴 스크리너 조건 검색 저평가"),
    "options": ("옵션 체인·맥스페인·IV 순위", "옵션 iv 맥스페인 풋콜 변동성 체인"),
    "insider": ("회사 임원들이 직접 사고판 주식", "임원 내부자 insider 매수 매도"),
    "congress": ("미국 의원·대통령의 주식 거래 공시", "의원 의회 펠로시 대통령 트럼프"),
    "funds": ("헤지펀드·대가들의 13F 포트폴리오와 칼럼", "13f 버핏 헤지펀드 기관 대가 칼럼 구루"),
    "seohak": ("한국 투자자(서학개미)가 산 미국 종목", "서학개미 한국인 순매수 예탁원 보관"),
    "reddit": ("레딧에서 많이 언급된 종목과 서학개미 비교", "미국 개미 레딧 reddit 밈 언급 관심 종목 wsb"),
    "weekly": ("지난 한 주 정리와 다음 주 볼 것", "주간 리포트 한 주 요약"),
    "news": ("주요 뉴스 전체 (번역·요약)", "뉴스 기사"),
    "filings": ("SEC 공시: 8-K·대량 보유·자사주 등", "공시 sec 8-k 13d 자사주"),
    "calendar": ("실적·경제지표·FOMC·휴장일 달력", "일정 달력 캘린더 휴장일 fomc"),
    "earnings": ("실적 결과·서프라이즈·옵션 예상 변동폭", "실적 어닝 eps 서프라이즈 예상 변동폭"),
    "fed": ("금리 인상·인하 확률·물가·고용·실질금리·시중 자금·연준 인사 발언·경제지표", "금리 확률 fedwatch 인상 인하 실질금리 기대 인플레이션 주거비 비농업 고용 실업률 유동성 시중 자금 침체 삼의 법칙 역레포 tga 연준 인사 발언 연은 총재 의장 매파 비둘기파 경제 연준 금리 cpi 고용 fomc 지표 예상치 국채"),
    "portfolio": ("내 종목 수익·비중·리밸런싱·상관관계", "포트폴리오 보유 리밸런싱 상관관계 내 종목"),
    "etf": ("ETF 적립식으로 넣으면 얼마가 될까", "etf 적립식 dca 백테스트 예상"),
    "etfin": ("ETF가 많이 담은 종목과 두 ETF의 겹침", "etf 구성 종목 보유 비중 겹침 중복 비교 업종"),
    "mix": ("여러 ETF·주식을 비율대로 섞었다면 과거에 어땠을까", "포트폴리오 백테스트 자산배분 비율 섞기 최대 하락 mdd 연평균 수익률 60 40"),
    "dividend": ("내 배당금 달력과 월별 배당 계산", "배당 배당금 커버드콜 리츠"),
    "sizer": ("손절에 맞춰 몇 주 살지 계산", "포지션 계산기 손절 리스크 몇 주"),
    "glossary": ("모르는 주식 용어 쉬운 설명", "용어 사전 뜻"),
}


def screens_meta():
    """전체 메뉴·검색용 화면 목록 (화면 동작은 app_js.py의 '전체 메뉴' 부분)."""
    return [{"g": name, "en": GROUP_EN.get(name, name), "k": k, "n": v, "d": SCREEN_INFO.get(k, ("", ""))[0], "w": SCREEN_INFO.get(k, ("", ""))[1]}
            for name, _, subs in GROUPS for k, v in subs]


# 예전 주소(#flows 등)로 들어와도 맞는 화면이 열리게 (app_js.py의 openTab이 씀)
TAB_ALIAS = {"flows": "filings", "gurus": "funds"}  # 대가 칼럼은 투자 대가(13F) 화면 아래로 옮김

MOVED = """<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>미국증시 브리핑</title><meta http-equiv="refresh" content="1;url=index.html"><script>location.replace('index.html'+location.hash)</script></head>
<body><p>화면이 하나로 합쳐졌어요. <a href="index.html">브리핑 열기</a></p></body></html>"""


def fold_notes(page: str) -> str:
    """긴 안내 글은 접어 두어 화면을 깔끔하게. 투자 주의 문구는 항상 보이게 둠."""
    def fold(m):
        plain = re.sub(r"<[^>]+>", "", m[1])
        if len(plain) < 45 or any(w in plain for w in ("추천이 아니", "투자 권유가 아니", "매매 신호", "주의:", "한 번 더 확인")):
            return m[0]
        return f'<details class="hint"><summary>이 자료 설명</summary><p class="note">{m[1]}</p></details>'
    return re.sub(r'<p class="note">(.*?)</p>', fold, page, flags=re.S)


def breadth(d) -> str:
    """S&P500 안에서 오른 종목과 내린 종목 수."""
    rows = [r["ch"] for r in d.get("uni_rows", []) if "SPY" in r.get("g", []) and r.get("ch") is not None]
    if not rows:
        return ""
    up, down = sum(1 for v in rows if v > 0), sum(1 for v in rows if v < 0)
    b = d.get("breadth") or {}
    extra = (f'<button class="lk" onclick="openTab(\'sentiment\',true)" style="white-space:nowrap">200일선 위 <b>{b["a200"]:.0f}%</b> ›</button>'
             if b.get("a200") is not None else "")
    return (f'<div class="breadth"><span class="up">상승 <b>{up}</b></span><div class="split"><i style="width:{up / ((up + down) or 1) * 100:.1f}%"></i></div>'
            f'<span class="down">하락 <b>{down}</b></span><span class="bl">S&amp;P500 종목</span>{extra}</div>')


def write_manifests(out_dir) -> None:
    """휴대폰 '홈 화면에 추가'용 앱 정보 (PWA). manifest-b는 예전에 b.html을 추가해 둔 휴대폰용이에요. 아이콘은 docs/icons."""
    icons = [{"src": f"icons/icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png", "purpose": p} for s in (192, 512) for p in ("any", "maskable")]
    for fname, start, color in (("manifest.webmanifest", "index.html", "#f4f6fa"), ("manifest-b.webmanifest", "b.html", "#f4f6fa")):
        (out_dir / fname).write_text(json.dumps({
            "name": "미국증시 브리핑", "short_name": "미장 브리핑", "description": "매일 아침 미국 증시 요약",
            "lang": "ko", "id": start, "start_url": start, "scope": "./", "display": "standalone",
            "background_color": color, "theme_color": color, "icons": icons}, ensure_ascii=False, indent=1), encoding="utf-8")


def market_switch(active: str, base: str = "") -> str:
    """맨 위 [미국증시] [국내증시] 버튼. 누르면 그 페이지로 가고, 이번 방문 동안은 자동 전환을 멈춤."""
    items = (("us", "index.html", "미국증시", "미장"), ("kr", "kr.html", "국내증시", "국장"))
    return ('<nav class="mkt" aria-label="시장 고르기">' +
            "".join(f'<a href="{base}{href}" data-mkt="{k}" onclick="try{{sessionStorage.setItem(\'mkt-pick\',\'{k}\')}}catch(e){{}}"'
                    f'{" aria-current=page" if k == active else ""}><span class="lg">{lg}</span><span class="sh">{sh}</span></a>'
                    for k, href, lg, sh in items) + "</nav>")


def market_autopick(me: str) -> str:
    """처음 열 때 한국 시간 낮(6시~18시)이면 국내증시, 밤이면 미국증시를 먼저 보여 줌.
    버튼을 눌렀거나 주소에 #화면이 있으면(직접 고른 것) 그대로 둠."""
    return ("<script>(function(){try{if(sessionStorage.getItem('mkt-pick')||location.hash)return;"
            "var h=new Date(Date.now()+324e5).getUTCHours(),want=h>=6&&h<18?'kr':'us';sessionStorage.setItem('mkt-pick','auto');"
            f"if(want!=='{me}')location.replace(want==='kr'?'kr.html':'index.html');}}catch(e){{}}}})();</script>")


def _icon(path):
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{path}"/></svg>'


def render_page(d: dict, archive: bool = False) -> str:
    """archive=True: 보관함(docs/archive/날짜.html)용. 한 단계 안쪽 폴더라 주소 앞에 ../ 를 붙이고, 지난 브리핑이라는 안내를 보여 줌."""
    base = "../" if archive else ""
    from .sec import FORMS
    st = d.get("story") or {}
    past = ""
    if archive:
        past = (f'<div class="wrap"><div class="demo"><b>{nice_date(d.get("market_date"))} 브리핑이에요.</b> 그날 저장한 화면이라 숫자가 지금과 달라요. '
                f'종목 상세와 옵션은 최신 자료예요. <a href="../index.html"><b>최신 브리핑 보기</b></a></div></div>')
    probs = d.get("problems") or []
    foot = ('<p class="note">출처: 야후파이낸스(시세·옵션·재무), CNN(공포탐욕), FRED, federalreserve.gov, SEC EDGAR(공시·13F·주식수), '
            '위키백과(지수 구성종목), openinsider, ApeWisdom(레딧 언급), 로버트 실러 교수(PER), OpenFIGI(증권 번호), 각 언론사 RSS, NYSE(휴장일).</p>' +
            (f'<details class="more"><summary>수집하지 못한 자료 {len(probs)}건</summary><ul class="note">' +
             "".join(f"<li>{e(p)}</li>" for p in probs) + "</ul></details>" if probs else '<p class="note">모든 자료를 정상으로 가져왔어요.</p>'))
    disc = f'<p class="note"><b>{DISCLAIMER}</b></p>'
    scr = {"list": [{"key": k, "label": lab, "desc": desc} for k, lab, desc in SCREENS], "res": d.get("screens") or {}}
    news = [{k: n.get(k) for k in ("i", "ko", "title", "source", "link", "time", "cat", "imp", "why", "top", "brk", "also", "more", "dup_of") if n.get(k) is not None} for n in d.get("news", [])]
    fa = d.get("filings_all") or {"8-K": d.get("filings", [])}
    fil = {k: [{x: f.get(x) for x in ("ticker", "name", "items", "important", "time", "link", "form")} for f in v] for k, v in fa.items()}
    forms = {k: v[1] for k, v in FORMS.items()}
    inline = d.get("stock_inline") or {}
    data = (f'<script type="application/json" id="gl-data">{jdump(GL)}</script>'
            f'<script type="application/json" id="uni-data">{jdump(compact_uni(d.get("uni_rows", [])))}</script>'
            f'<script type="application/json" id="scr-data">{jdump(scr)}</script>'
            f'<script type="application/json" id="opt-data">{jdump(compact_opt(d.get("options") or {}, d.get("opt_core")))}</script>'
            f'<script type="application/json" id="optidx-data">{jdump(sorted(k for k, v in (d.get("opt_index") or {}).items() if v != "0000") or sorted((d.get("options") or {}).keys()))}</script>'
            f'<script type="application/json" id="cg-data">{jdump(d.get("congress", []))}</script>'
            f'<script type="application/json" id="fx-data">{jdump(next((q["price"] for q in d.get("macro_q", []) if q["ticker"] == "KRW=X"), None))}</script>'
            f'<script type="application/json" id="th-data">{jdump(_round_deep(d.get("themes") or []))}</script>'
            f'<script type="application/json" id="chain-data">{jdump(d.get("chain") or {})}</script>'
            f'<script type="application/json" id="tn-data">{jdump(_round_deep(d.get("theme_news") or {}))}</script>'
            f'<script type="application/json" id="div-data">{jdump(d.get("divs") or {})}</script>'
            f'<script type="application/json" id="etf-data">{jdump(d.get("etf") or {})}</script>'
            f'<script type="application/json" id="etfin-data">{jdump(d.get("etf_inline") or {})}</script>'
            f'<script type="application/json" id="ehold-data">{jdump(d.get("etf_hold") or {})}</script>'
            f'<script type="application/json" id="ix-data">{jdump(d.get("charts") or [])}</script>'
            f'<script type="application/json" id="news-data">{jdump(news)}</script>'
            f'<script type="application/json" id="fil-data">{jdump(fil)}</script>'
            f'<script type="application/json" id="forms-data">{jdump(forms)}</script>'
            f'<script type="application/json" id="ev-data">{jdump(d.get("events", []))}</script>'
            f'<script type="application/json" id="stk-data">{jdump(inline)}</script>'
            f'<script type="application/json" id="meta-data">{jdump({"today": d.get("market_date"), "watch": st.get("watch", []), "failed": d.get("failed") or [], "archive": d.get("archive") or [], "base": base, "alias": TAB_ALIAS, "screens": screens_meta(), "live": d.get("live_url") or ""})}</script>')
    panels = (f'<section class="panel" id="p-market">{panel_market(d)}</section>'
              f'<section class="panel" id="p-live"><div id="lv"><p class="empty">불러오는 중…</p></div></section>'
              f'<section class="panel" id="p-heatmap">{panel_heatmap()}</section>'
              f'<section class="panel" id="p-rank">{panel_rank(d)}</section>'
              f'<section class="panel" id="p-themes">{panel_themes(d)}</section>'
              f'<section class="panel" id="p-chain">{panel_chain(d, none_or_fail(d, "밸류체인", "자료가 없어요."))}</section>'
              f'<section class="panel" id="p-portfolio">{panel_portfolio()}</section>'
              f'<section class="panel" id="p-stock">{panel_stock(d)}</section>'
              f'<section class="panel" id="p-etf">{panel_etf(d)}</section>'
              f'<section class="panel" id="p-discover">{panel_discover()}</section>'
              f'<section class="panel" id="p-options">{panel_options(d)}</section>'
              f'<section class="panel" id="p-calendar">{panel_calendar(d)}</section>'
              f'<section class="panel" id="p-weekly">{panel_weekly(d, diverging_bars, none_or_fail)}</section>'
              f'<section class="panel" id="p-news">{panel_news(d)}</section>'
              f'<section class="panel" id="p-filings">{panel_filings(d)}</section>'
              f'<section class="panel" id="p-insider">{panel_insider(d)}</section>'
              f'<section class="panel" id="p-congress">{panel_congress(d)}</section>'
              f'<section class="panel" id="p-funds">{panel_funds(d)}{panel_gurus(d)}</section>'
              f'<section class="panel" id="p-sentiment">{panel_sentiment(d)}</section>'
              f'<section class="panel" id="p-fed">{panel_fed(d)}</section>'
              f'<section class="panel" id="p-earnings">{panel_earnings(d)}</section>'
              f'<section class="panel" id="p-seohak">{panel_seohak(d)}</section>'
              f'<section class="panel" id="p-reddit">{panel_reddit(d, none_or_fail)}</section>'
              f'<section class="panel" id="p-etfin"><div id="eh"></div></section>'
              f'<section class="panel" id="p-mix">{panel_mix(SEARCH_SVG)}</section>'
              f'<section class="panel" id="p-dividend">{panel_dividend(d)}</section>'
              f'<section class="panel" id="p-sizer">{panel_sizer()}</section>'
              f'<section class="panel" id="p-glossary">{panel_glossary()}</section>')
    panels = fold_notes(panels)
    search_box = ('<div class="cmd" id="cmd" hidden><div class="cmd-box"><input id="cmd-q" type="search" placeholder="종목, 화면, 용어, 뉴스 검색" autocomplete="off" aria-label="통합 검색">'
                  '<div id="cmd-res"></div></div></div>')

    sheet = ('<div class="scrim"></div><div class="sheet" role="dialog" aria-modal="true"><div class="grab"></div><div id="sheet-body"></div></div>'
             '<div id="tip"></div>')
    head = (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<link rel="manifest" href="{base}manifest.webmanifest"><link rel="apple-touch-icon" href="{base}icons/icon-180.png">'
            f'<link rel="icon" type="image/png" href="{base}icons/icon-192.png"><meta name="mobile-web-app-capable" content="yes">'
            '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="미장 브리핑">'
            + (market_autopick("us") if d.get("has_kr") and not archive else "") +
            f'<title>미국증시 브리핑 {e(d.get("market_date"))}</title><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="{FONT}">')
    menu = lambda icon: "".join(f'<button class="tab" data-tab="{subs[0][0]}" data-group="{" ".join(k for k, _ in subs)}" aria-selected="false" aria-label="{name}">{_icon(ic) if icon else ""}'  # noqa: E731
                                f'<span class="en">{GROUP_EN.get(name, name)}</span>{"" if icon else f"<small>{name}</small>"}</button>'
                                for name, ic, subs in GROUPS)
    subnav = "".join(f'<nav class="subnav" data-sub="{" ".join(k for k, _ in subs)}" aria-label="{name} 안의 화면" hidden>' +
                     "".join(f'<button class="stab" data-tab="{k}" aria-selected="false">{v}</button>' for k, v in subs) + "</nav>"
                     for name, _, subs in GROUPS if len(subs) > 1)
    return (head + f'<meta name="theme-color" content="#ffffff"><style>{CSS}{CSS_LIVE}{CSS_EXTRA}{CSS_CHAIN}{CSS_ETFIN}{CSS_MACRO}</style></head><body data-tab="market">'
            '<header class="appbar"><div class="wrap"><button class="brand" onclick="openTab(\'market\',true)">미장 브리핑</button>'
            f'<span class="asof">{e((d.get("market_date") or "")[5:].replace("-", "."))} 마감</span>{market_switch("us", base) if d.get("has_kr") else ""}<button class="all-btn" id="all-open" aria-label="전체 메뉴" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg><span>전체</span></button><nav class="tabs" aria-label="메뉴">{menu(False)}</nav>'
            f'<button class="cmd-btn" id="cmd-open" aria-label="통합 검색">{SEARCH_SVG}<span>종목·화면·용어 검색</span></button></div><div class="mega" id="mega" hidden></div></header>'
            f'{past}<main class="wrap">{subnav}{panels}</main><footer class="wrap">{foot}{disc}</footer>'
            f'<nav class="bnav" aria-label="메뉴">{menu(True)}</nav>{search_box}{sheet}{data}<script>{JS}</script><script>{JS_ETF}</script><script>{JS_ETFIN.replace("__SEC_COL__", jdump(SEC_COL))}</script><script>{JS_MIX}</script><script>{JS_DIV}</script><script>{JS_TOOLS}</script><script>{JS_LIVE}</script><script>{JS_CHAIN}</script></body></html>')
