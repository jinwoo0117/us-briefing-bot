"""국내증시 페이지(docs/kr.html) 그리기. 색·배치는 미국 페이지와 같은 styles.py를 씀.
화면 동작(JS)은 아래 KR_JS. 히트맵·지수 차트 그리는 함수는 app_js.py에서 그대로 잘라 와서 씀."""
import re

from .app_js import JS as US_JS
from .render_html import FONT, e, jdump, market_autopick, market_switch, nice_date, num, pill, spark, _icon
from .styles import CSS
from .render_extra import CSS_EXTRA
from .util import DISCLAIMER

GROUPS = [("시장", "M3 12l3-3 4 4 7-8 4 4", [("market", "오늘 시장"), ("heatmap", "히트맵"), ("themes", "테마")]),
          ("종목", "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4", [("rank", "순위")]),
          ("외국인·기관", "M4 19h16M7 16V9M12 16V5M17 16v-4", [("flows", "수급")]),
          ("뉴스·공시", "M5 5h14v14H5zM8 9h8M8 13h8M8 17h5", [("news", "뉴스"), ("filings", "공시")])]
# 맨 위 메뉴는 미국 페이지처럼 영어 크게 + 한글 작게
GROUP_EN = {"시장": "Market", "종목": "Stocks", "외국인·기관": "Smart Money", "뉴스·공시": "Insights"}


def _cut(src: str, start: str, end: str) -> str:
    i = src.index(start)
    return src[i:src.index(end, i)]


# 미국 페이지 JS에서 히트맵(색·네모 배치·그림)과 지수 차트 부분만 가져옴
SHARED_JS = (_cut(US_JS, "function mix(", "// 시장 탭의 작은 히트맵") +
             _cut(US_JS, "// ── 지수 차트 ──", "const HMN").replace("(뉴욕)", "(서울)"))


def eok(v) -> str:
    """억 원 단위 숫자 → '1.2조', '3,450억'."""
    if v is None:
        return "-"
    a, s = abs(v), "-" if v < 0 else "+"
    return f"{s}{a / 1e4:.1f}조" if a >= 1e4 else f"{s}{a:,.0f}억"


def cap_txt(v) -> str:
    if not v:
        return "-"
    return f"{v / 1e4:,.1f}조" if v >= 1e4 else f"{v:,.0f}억"


def none_or_fail(d, section, text) -> str:
    if section in (d.get("failed") or []):
        return '<p class="empty">수집 실패: 자료를 가져오지 못했어요. 다음 실행 때 다시 받아요.</p>'
    return f'<p class="empty">{text}</p>'


# ── 시장 화면 카드들 ──
def summary_card(d) -> str:
    ix = {q["ticker"]: q for q in d.get("indices", [])}
    ks, kq = ix.get("^KS11"), ix.get("^KQ11")
    fx = next((q for q in d.get("macro", []) if q["ticker"] == "KRW=X"), None)
    f = (d.get("flows") or {}).get("kospi") or []
    head = "오늘의 국내증시"
    if ks:
        mood = "올랐어요" if ks["chg_pct"] > 0.3 else "내렸어요" if ks["chg_pct"] < -0.3 else "보합이에요"
        head = f'코스피 {ks["chg_pct"]:+.2f}%, {mood}'
    pts = []
    if ks and kq:
        pts.append(f'코스피 {num(ks["price"])} ({ks["chg_pct"]:+.2f}%) · 코스닥 {num(kq["price"])} ({kq["chg_pct"]:+.2f}%)')
    if f:
        t = f[0]
        big = max((("외국인", t["frg"]), ("기관", t["inst"]), ("개인", t["ind"])), key=lambda x: abs(x[1]))
        pts.append(f'코스피 수급: 외국인 {eok(t["frg"])}, 기관 {eok(t["inst"])}, 개인 {eok(t["ind"])} · {big[0]}이 가장 크게 {"샀어요" if big[1] > 0 else "팔았어요"}')
    rows = [r for r in d.get("stocks", []) if r.get("ch") is not None]
    if rows:
        top = sorted(rows, key=lambda r: -(r.get("c") or 0))[:10]
        up = sum(1 for r in top if r["ch"] > 0)
        pts.append(f'시가총액 상위 10종목 중 {up}개 상승 · 삼성전자 {next((pill_txt(r["ch"]) for r in rows if r["n"] == "005930"), "-")}')
    if fx:
        pts.append(f'원/달러 {num(fx["price"])}원 ({fx["chg_pct"]:+.2f}%)')
    ai = d.get("ai") or {}
    if ai.get("headline"):
        head = ai["headline"]
    if ai.get("points"):
        pts = list(ai["points"])[:3]
    return (f'<section class="card one"><div><div class="one-d">{nice_date(d.get("market_date"))} · 오늘의 한 줄</div><h1>{e(head)}</h1>'
            f'<div class="one-u">{e(d.get("generated_kst", "")[5:].replace("-", "/"))} 업데이트{" · 휴장, 마지막 거래일 기준" if d.get("holiday") else ""}</div></div>'
            + (f'<ul class="one-w">{"".join(f"<li>{e(x)}</li>" for x in pts)}</ul>' if pts else "") + '</section>')


def pill_txt(v):
    return f"{v:+.1f}%"


def index_chart_card(d) -> str:
    ch = d.get("charts") or []
    if not ch:
        return f'<section class="card ixc"><h2>지수 차트</h2>{none_or_fail(d, "지수 차트", "자료가 없어요.")}</section>'
    tabs = "".join(f'<button data-ix="{i}" aria-pressed="{str(i == 0).lower()}">{e(x["n"])}<span class="{"up" if x["ch"] > 0 else "down" if x["ch"] < 0 else ""}">{"▲" if x["ch"] > 0 else "▼" if x["ch"] < 0 else ""}{abs(x["ch"]):.2f}%</span></button>'
                   for i, x in enumerate(ch))
    per = "".join(f'<button data-ixp="{k}" aria-pressed="{str(k == "d").lower()}">{v}</button>' for k, v in (("d", "1일"), ("w", "1주"), ("m", "1달"), ("y", "1년")))
    return (f'<section class="card ixc"><div class="seg wide ix-tabs">{tabs}</div><div class="ix-top"><div id="ix-now"></div><div class="seg ix-per">{per}</div></div>'
            '<div id="ix-chart" class="ix-chart"></div></section>')


def heat_card(d) -> str:
    rows = [r["ch"] for r in d.get("stocks", []) if r.get("m") == "KS" and r.get("ch") is not None]
    up, dn = sum(1 for v in rows if v > 0), sum(1 for v in rows if v < 0)
    br = (f'<div class="breadth"><span class="up">상승 <b>{up}</b></span><div class="split"><i style="width:{up / ((up + dn) or 1) * 100:.1f}%"></i></div>'
          f'<span class="down">하락 <b>{dn}</b></span><span class="bl">코스피 상위 {len(rows)}종목</span></div>') if rows else ""
    return ('<section class="card hmc"><div class="ch"><h2>시장 지도 <span>코스피 상위</span></h2><button class="lk" onclick="openTab(\'heatmap\',true)">크게 보기 ›</button></div>'
            f'<div class="hm" id="hm2"></div><div class="scalebar"><span>−3%</span><div class="g hm-g"></div><span>+3%</span></div>{br}</section>')


def index_list(d) -> str:
    sp = d.get("sparks") or {}
    col = lambda v: "var(--up)" if v and v[-1] >= v[0] else "var(--down)"  # noqa: E731
    li = lambda q, c=None: (f'<div class="ixl"><span class="nm">{e(q["name"])}</span>{spark(sp.get(q["ticker"]), c or col(sp.get(q["ticker"])))}'  # noqa: E731
                            f'<b>{num(q["price"])}</b>{pill(q["chg_pct"])}</div>')
    rows = [li(q) for q in d.get("indices", [])] + [li(q, "var(--ink2)") for q in d.get("macro", [])]
    return f'<section class="card ixs"><div class="ch"><h2>지수·환율</h2><span class="mini">선은 최근 1달</span></div>{"".join(rows) or none_or_fail(d, "가격 수집", "자료가 없어요.")}</section>'


def overnight_card(d) -> str:
    ov = d.get("overnight") or []
    rows = "".join(f'<div class="row"><div class="nm">{e(q["name"])}<div class="sm">{e(q["date"][5:].replace("-", "/"))} 마감</div></div>'
                   f'<div class="vl">{num(q["price"])}</div>{pill(q["chg_pct"])}</div>' for q in ov)
    return (f'<section class="card mood kr-ov"><div class="ch"><h2>밤사이 미국</h2><a class="lk" href="index.html" onclick="try{{sessionStorage.setItem(\'mkt-pick\',\'us\')}}catch(e){{}}">미국증시 ›</a></div>'
            f'<div class="rows">{rows or none_or_fail(d, "가격 수집", "자료가 없어요.")}</div>'
            '<p class="note">한국 장은 전날 밤 미국 장, 특히 반도체 지수의 영향을 많이 받아요.</p></section>')


WHO = (("frg", "외국인", "#0b7a70"), ("inst", "기관", "#e8930c"), ("ind", "개인", "#8a94a6"), ("prog", "프로그램", "#6d4bd8"))
MKTS = (("kospi", "코스피"), ("kosdaq", "코스닥"))


def flow_series(d, key) -> list[dict]:
    """한 시장의 날짜별 수급 (최근 날짜부터): 외국인·기관·개인 + 프로그램 전체 순매수."""
    pg = {r["date"]: r for r in (d.get("program") or {}).get(key) or []}
    return [{**r, "prog": (pg.get(r["date"]) or {}).get("tot")} for r in (d.get("flows") or {}).get(key) or []]


def flow_bars(t, keys=WHO) -> str:
    vals = [(nm, t.get(k)) for k, nm, _ in keys if t.get(k) is not None]
    m = max([abs(v) for _, v in vals] + [1])
    out = []
    for name, v in vals:
        w = abs(v) / m * 50
        pos = f"left:50%;width:{w:.1f}%;background:var(--up)" if v >= 0 else f"right:50%;width:{w:.1f}%;background:var(--down)"
        out.append(f'<div class="flowbar"><span>{name}</span><div class="tr"><i style="{pos}"></i></div>'
                   f'<span class="v {"up" if v > 0 else "down" if v < 0 else ""}">{eok(v)}</span></div>')
    return "".join(out)


def flows_card(d) -> str:
    body = ""
    for key, name in MKTS:
        x = flow_series(d, key)
        if x:
            body += f'<h3>{name} <span class="mini">{e(x[0]["date"][5:].replace("-", "/"))}</span></h3>{flow_bars(x[0])}'
    return (f'<section class="card thc"><div class="ch"><h2>오늘 누가 샀나</h2><button class="lk" onclick="openTab(\'flows\',true)">수급 자세히 ›</button></div>'
            f'{body or none_or_fail(d, "투자자 매매(코스피)", "자료가 없어요.")}'
            '<p class="note">순매수 = 산 금액 − 판 금액 (억 원). 빨강은 많이 산 것, 파랑은 많이 판 것이에요. 프로그램은 컴퓨터가 정해진 규칙으로 한꺼번에 사고파는 주문이에요.</p></section>')


def movers_card(d, n=5) -> str:
    rows = sorted((r for r in d.get("stocks", []) if r.get("ch") is not None), key=lambda r: -r["ch"])
    up, dn = [r for r in rows[:n] if r["ch"] > 0], [r for r in rows[::-1][:n] if r["ch"] < 0]
    li = lambda rs: "".join(f'<a class="mv" href="https://m.stock.naver.com/domestic/stock/{r["n"]}/total" target="_blank" rel="noopener">'  # noqa: E731
                            f'<span class="mv-n"><b>{e(r["t"])}</b><span>{cap_txt(r.get("c"))}</span></span>{pill(r["ch"])}</a>' for r in rs) or '<p class="empty">없어요.</p>'
    return (f'<section class="card evc"><h2>크게 움직인 대형주</h2><div class="pair"><div><h3>많이 오른 종목</h3>{li(up)}</div><div><h3>많이 내린 종목</h3>{li(dn)}</div></div>'
            '<p class="note">코스피·코스닥 시가총액 상위 종목 가운데 골랐어요. 누르면 네이버 증권이 열려요.</p></section>')


def kst_hm(iso) -> str:
    return iso[11:16] if iso else ""


def news_list(d, n=None) -> str:
    li = []
    for x in d.get("news", [])[:n]:
        t = f'<a href="{e(x["link"])}" target="_blank" rel="noopener">{e(x["title"])}</a>' if x.get("link") else e(x["title"])
        li.append(f'<li><div><div class="t">{t}</div><div class="o">{e(x.get("source"))}</div></div></li>')
    return "".join(li)


def news_card(d) -> str:
    return (f'<section class="card nwc"><div class="ch"><h2>뉴스</h2><button class="lk" onclick="openTab(\'news\',true)">전체 {len(d.get("news", []))}건 ›</button></div>'
            f'<ul class="nw">{news_list(d, 6) or none_or_fail(d, "국내 뉴스", "뉴스가 없어요.")}</ul></section>')


def ai_card(d) -> str:
    ai = d.get("ai") or {}
    if not ai:
        return ""
    box = lambda h, x: f'<div class="box"><h3>{h}</h3><p>{e(x)}</p></div>' if x else ""  # noqa: E731
    watch = "".join(f"<li>{e(x)}</li>" for x in ai.get("watch") or [])
    return (f'<section class="card nwc aic"><h2>AI 해석 <span>AI</span></h2><div class="pair">{box("외국인 수급", ai.get("foreign"))}{box("테마 흐름", ai.get("theme"))}</div>'
            + (f'<h3>다음 장에서 볼 것</h3><ul class="reasons">{watch}</ul>' if watch else "") +
            '<p class="note">AI가 오늘 숫자·수급·테마와 뉴스 제목만 보고 쓴 해석이에요. 틀릴 수 있고 투자 권유가 아니에요.</p></section>')


def theme_rows(d, n=None, key="ch") -> str:
    ts = sorted(d.get("themes") or [], key=lambda t: -(t[key] or 0))[:n]
    if not ts:
        return ""
    m = max(abs(t[key] or 0) for t in ts) or 1
    out = []
    for t in ts:
        v, w = t[key] or 0, abs(t[key] or 0) / m * 50
        pos = f"left:50%;width:{w:.1f}%;background:var(--up)" if v >= 0 else f"right:50%;width:{w:.1f}%;background:var(--down)"
        lead = t["stocks"][0] if v >= 0 else t["stocks"][-1]
        out.append(f'<div class="flowbar" style="grid-template-columns:92px 1fr 64px" data-tip="{e(t["name"])}\n' +
                   e(", ".join(f'{r["t"]} {r["ch"]:+.1f}%' for r in t["stocks"] if r["ch"] is not None)) +
                   f'"><span>{e(t["name"])}</span><div class="tr"><i style="{pos}"></i></div><span class="v {"up" if v > 0 else "down" if v < 0 else ""}">{v:+.2f}%</span></div>'
                   f'<div class="sm" style="margin:-4px 0 4px 100px">{"대장" if v >= 0 else "약한 종목"} {e(lead["t"])} {lead["ch"]:+.1f}%</div>')
    return "".join(out)


def themes_card(d) -> str:
    body = theme_rows(d, 6)
    return (f'<section class="card thc"><div class="ch"><h2>테마 흐름</h2><button class="lk" onclick="openTab(\'themes\',true)">전체 ›</button></div>'
            f'{body or none_or_fail(d, "테마", "자료가 없어요.")}</section>')


def panel_themes(d) -> str:
    seg = "".join(f'<button data-tk="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>' for i, (k, v) in enumerate((("ch", "1일"), ("w", "1주"), ("m1", "1달"))))
    tabs = "".join(f'<div class="tk" data-tkp="{k}"{"" if k == "ch" else " hidden"}>{theme_rows(d, None, k)}</div>' for k in ("ch", "w", "m1"))
    tbl = "".join(f'<details class="more"><summary>{e(t["name"])} {t["ch"]:+.2f}%</summary><table class="tbl"><tr><th>종목</th><th class="r">1일</th><th class="r">1주</th><th class="r">1달</th></tr>' +
                  "".join(f'<tr><td><a href="https://m.stock.naver.com/domestic/stock/{r["n"]}/total" target="_blank" rel="noopener">{e(r["t"])}</a></td>' +
                          "".join(f'<td class="r">{pill(r[k], 1)}</td>' for k in ("ch", "w", "m1")) + "</tr>" for r in t["stocks"]) + "</table></details>"
                  for t in d.get("themes") or [])
    ai = (d.get("ai") or {}).get("theme")
    return (f'<div class="card"><h2>테마 흐름</h2><div class="seg">{seg}</div>{tabs or none_or_fail(d, "테마", "자료가 없어요.")}</div>'
            + (f'<div class="card"><h2>AI 해석</h2><p>{e(ai)}</p></div>' if ai else "") +
            f'<div class="card"><h2>테마 안 종목</h2>{tbl}<p class="note">테마 수익률은 안의 종목 등락률을 똑같은 비중으로 평균한 값이에요. 1주·1달을 같이 보면 돈이 어느 테마로 옮겨 가는지 알 수 있어요. 종목 묶음은 config.yaml의 kr.themes에서 바꿀 수 있어요.</p></div>')


def deals_html(d, key, who) -> str:
    dl = ((d.get("deals") or {}).get(key) or {})
    def li(rs, side):
        if not rs:
            return '<p class="empty">자료가 없어요.</p>'
        m = max(r["amt"] for r in rs) or 1
        return "".join(f'<a class="dl" href="https://m.stock.naver.com/domestic/stock/{e(r["code"])}/total" target="_blank" rel="noopener">'
                       f'<span class="r">{i + 1}</span><b>{e(r["name"])}</b><span class="g"><i class="{side}" style="width:{r["amt"] / m * 100:.0f}%"></i></span>'
                       f'<span class="v">{r["amt"]:,.0f}억</span></a>' for i, r in enumerate(rs[:10]))
    return (f'<div class="pair"><div><h3 class="up">많이 산 종목</h3>{li(dl.get(who + "_buy") or [], "u")}</div>'
            f'<div><h3 class="down">많이 판 종목</h3>{li(dl.get(who + "_sell") or [], "d")}</div></div>'
            + ('<p class="note">시가총액 상위 종목 안에서 종목별 순매수 수량 × 종가로 셈한 값이에요.</p>' if dl.get("approx") else ""))


def _streak(vals) -> str:
    """최근부터 같은 방향이 며칠째인지: '3일 연속 순매수'."""
    if not vals or vals[0] in (None, 0):
        return ""
    sg, n = vals[0] > 0, 0
    for v in vals:
        if v is None or (v > 0) != sg or v == 0:
            break
        n += 1
    return f'{n}일 연속 {"순매수" if sg else "순매도"}' if n >= 2 else ("순매수로 돌아섬" if sg else "순매도로 돌아섬") if len(vals) > 1 and vals[1] is not None and (vals[1] > 0) != sg else ""


def _mini_bars(vals, color, w=150, h=34) -> str:
    """최근 20일 막대 (왼쪽이 오래된 날). 위는 순매수, 아래는 순매도."""
    v = [x or 0 for x in vals[:20]][::-1]
    if not v:
        return ""
    m, bw = max(abs(x) for x in v) or 1, w / 20
    off = (20 - len(v)) * bw  # 기록이 20일보다 적으면 오른쪽(최근)부터 채움
    bars = "".join(f'<rect x="{off + i * bw + 1:.1f}" y="{h / 2 - max(x, 0) / m * h / 2:.1f}" width="{max(bw - 2, 1):.1f}" height="{max(abs(x) / m * h / 2, .8):.1f}" rx="1" '
                   f'fill="{"var(--up)" if x >= 0 else "var(--down)"}" opacity="{.45 + .55 * (i == len(v) - 1)}"/>' for i, x in enumerate(v))
    return f'<svg class="mb" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="{w}" y1="{h / 2}" y2="{h / 2}" stroke="var(--line)"/>{bars}</svg>'


def who_tiles(x) -> str:
    """외국인·기관·개인·프로그램 네 칸: 오늘, 5일·20일 합, 연속 며칠, 20일 막대."""
    out = []
    for k, nm, col in WHO:
        vals = [r.get(k) for r in x]
        if vals[0] is None:
            continue
        s5, s20 = sum(v or 0 for v in vals[:5]), sum(v or 0 for v in vals[:20])
        c = "up" if vals[0] > 0 else "down" if vals[0] < 0 else ""
        out.append(f'<div class="wt"><div class="wt-h"><i style="background:{col}"></i>{nm}</div><div class="sk">{_streak(vals) or "&nbsp;"}</div>'
                   f'<div class="wt-v {c}">{eok(vals[0])}</div>{_mini_bars(vals, col)}'
                   + (f'<div class="wt-s"><span>5일 <b class="{"up" if s5 > 0 else "down"}">{eok(s5)}</b></span>'
                      + (f'<span>20일 <b class="{"up" if s20 > 0 else "down"}">{eok(s20)}</b></span>' if len(vals) >= 20 else f'<span>기록 {len(vals)}일</span>') + '</div>'
                      if len(vals) >= 5 else f'<div class="wt-s"><span>기록 {len(vals)}일째 · 매일 쌓여요</span></div>') + '</div>')
    return f'<div class="wts">{"".join(out)}</div>'


def cum_chart(x) -> str:
    """누적 순매수 선 (최근 30거래일, 왼쪽이 오래된 날). 그리기는 화면 너비에 맞춰 JS(drawCum)가 함: 글씨 크기가 PC·휴대폰에서 같게."""
    x = x[:30][::-1]
    if len(x) < 2:
        return '<p class="empty">기록이 쌓이는 중이에요. 이틀째부터 선이 그려지고, 매일 하루씩 길어져요.</p>'
    series = []
    for k, nm, col in WHO:
        if x[-1].get(k) is None:
            continue
        acc, ys = 0, []
        for r in x:
            acc += r.get(k) or 0
            ys.append(round(acc, 1))
        series.append({"n": nm, "c": col, "y": ys})
    data = {"d": [f'{int(r["date"][5:7])}/{int(r["date"][8:])}' for r in x], "s": series}
    return f'<div class="cum" data-cum="{e(jdump(data))}" role="img" aria-label="누적 순매수"></div>'


INST = (("pension", "연기금"), ("fin", "금융투자"), ("trust", "투신"), ("ins", "보험"), ("bank", "은행"), ("etcfin", "기타금융"), ("corp", "기타법인"))


def inst_card(x) -> str:
    if not x or x[0].get("pension") is None:
        return ""
    body = ""
    for i, (n, nm) in enumerate(((1, "오늘"), (5, "5일 합"), (20, "20일 합"))):
        t = {k: sum(r.get(k) or 0 for r in x[:n]) for k, _ in INST}
        body += f'<div data-ip="{n}"{"" if i == 0 else " hidden"}>{flow_bars(t, [(k, nm2, "") for k, nm2 in INST])}</div>'
    seg = "".join(f'<button data-ipb="{n}" aria-pressed="{str(i == 0).lower()}">{nm}</button>' for i, (n, nm) in enumerate(((1, "오늘"), (5, "5일"), (20, "20일"))))
    return (f'<div class="card"><h2>기관 속을 보면</h2><div class="seg">{seg}</div>{body}'
            '<p class="note">기관 = 연기금(국민연금 등) + 금융투자(증권사) + 투신(펀드) + 보험 + 은행 + 기타금융. 연기금은 길게 보고 사는 돈이라 '
            '며칠씩 이어서 사면 눈여겨볼 만해요. 금융투자는 선물·옵션과 묶인 매매(차익거래)가 많아 하루하루 크게 흔들려요. 기타법인은 일반 회사예요.</p></div>')


def prog_card(d, key) -> str:
    p = ((d.get("program") or {}).get(key) or [])[:20]
    if not p:
        return ""
    t = p[0]
    v = p[::-1]
    W, H, T, B = 1100, 190, 10, 22
    m = max(max(abs(r["arb"]) + abs(r["non"]) for r in v), 1)
    mid, bw = T + (H - T - B) / 2, (W - 10) / 20
    sc = lambda a: a / m * (H - T - B) / 2  # noqa: E731
    bars = ""
    for i, r in enumerate(v):
        x0 = 5 + (20 - len(v) + i) * bw + bw * .18
        # 비차익을 먼저, 그 위(같은 방향)에 차익을 쌓음
        y_pos, y_neg = mid, mid
        for k, col in (("non", "#6d4bd8"), ("arb", "#b9a6f3")):
            a = r[k] or 0
            h = abs(sc(a))
            if a >= 0:
                y_pos -= h; y = y_pos
            else:
                y = y_neg; y_neg += h
            bars += f'<rect x="{x0:.1f}" y="{y:.1f}" width="{bw * .64:.1f}" height="{max(h, .6):.1f}" rx="1.5" fill="{col}"><title>{r["date"][5:]} {"차익" if k == "arb" else "비차익"} {eok(a)}</title></rect>'
    # 날짜 글자는 그림 밖 HTML로 (그림은 화면 폭에 맞춰 늘어나도 글자는 그대로)
    ticks = "".join(f'<span style="left:{(5 + (20 - len(v) + i) * bw + bw * .5) / W * 100:.1f}%">{int(r["date"][5:7])}/{int(r["date"][8:])}</span>'
                    for i, r in enumerate(v) if i % 4 == (len(v) - 1) % 4)
    svg = (f'<svg class="prg" viewBox="0 0 {W} {H - B}" preserveAspectRatio="none" role="img" aria-label="프로그램 순매수">'
           f'<line x1="0" x2="{W}" y1="{mid}" y2="{mid}" stroke="var(--ink2)" stroke-opacity=".35" vector-effect="non-scaling-stroke"/>{bars}</svg><div class="prg-x">{ticks}</div>')
    return (f'<div class="card full"><h2>프로그램 매매 <span>{e(t["date"][5:].replace("-", "/"))}</span></h2>'
            f'{flow_bars(t, (("tot", "전체", ""), ("non", "비차익", ""), ("arb", "차익", "")))}'
            f'<div class="lg2"><span><i style="background:#6d4bd8"></i>비차익</span><span><i style="background:#b9a6f3"></i>차익</span><span>최근 {len(v)}거래일 · 위는 순매수, 아래는 순매도</span></div>{svg}'
            '<p class="note">프로그램 매매는 컴퓨터가 정해진 규칙으로 여러 종목을 한꺼번에 사고파는 주문이에요. 비차익은 주로 외국인·기관이 지수 바구니를 통째로 사고파는 것이라 '
            '외국인 수급과 방향이 비슷하게 움직여요. 차익은 선물과 현물의 가격 차이를 노리는 매매라 선물옵션 만기일 근처에 크게 나와요.</p></div>')


def panel_flows(d) -> str:
    seg = "".join(f'<button data-km="{k}" aria-pressed="{str(i == 0).lower()}">{nm}</button>' for i, (k, nm) in enumerate(MKTS))
    ai = (d.get("ai") or {}).get("foreign")
    out = f'<div class="km-bar"><div class="seg wide">{seg}</div></div>' + (f'<div class="card aiq"><h2>AI 해석</h2><p>{e(ai)}</p></div>' if ai else "")
    for key, name in MKTS:
        x = flow_series(d, key)
        blk = ""
        if not x:
            blk = f'<div class="card"><h2>{name}</h2>{none_or_fail(d, f"투자자 매매({name})", "자료가 없어요.")}</div>'
        else:
            rows = "".join(f'<tr><td>{e(r["date"][5:].replace("-", "/"))}</td>' +
                           "".join(f'<td class="r {"up" if (r.get(k) or 0) > 0 else "down" if (r.get(k) or 0) < 0 else ""}">{eok(r.get(k))}</td>'
                                   for k in ("frg", "inst", "ind", "prog", "pension", "fin")) + "</tr>" for r in x[:30])
            blk = (f'<div class="card full"><div class="ch"><h2>{name} 수급 한눈에</h2><span class="mini">{e(x[0]["date"][5:].replace("-", "/"))} · 억 원</span></div>{who_tiles(x)}</div>'
                   f'<div class="card{"" if inst_card(x) else " full"}"><h2>누가 계속 사고 있나 <span>최근 {min(len(x), 30)}거래일 누적</span></h2>{cum_chart(x)}'
                   '<p class="note">날마다 순매수를 더해 간 선이에요. 선이 오른쪽 위로 가면 그 투자자가 꾸준히 사는 중, 아래로 가면 꾸준히 파는 중이에요. '
                   '외국인 선과 지수가 같이 움직일 때가 많아요.</p>'
                   f'<details class="more"><summary>날짜별 표</summary><div class="scroll"><table class="tbl"><tr><th>날짜</th><th class="r">외국인</th><th class="r">기관</th><th class="r">개인</th>'
                   f'<th class="r">프로그램</th><th class="r">연기금</th><th class="r">금융투자</th></tr>{rows}</table></div></details></div>'
                   f'{inst_card(x)}{prog_card(d, key)}')
        blk += (f'<div class="card"><h2>외국인 순매매 상위 <span>{name}</span></h2>{deals_html(d, key, "frg")}</div>'
                f'<div class="card"><h2>기관 순매매 상위 <span>{name}</span></h2>{deals_html(d, key, "inst")}</div>')
        out += f'<div class="kmb" data-kmp="{key}"{"" if key == "kospi" else " hidden"}>{blk}</div>'
    return out + '<p class="note">단위는 억 원이에요. 출처: 네이버 증권 투자자별 매매동향·프로그램 매매동향·순매매 상위. 장이 끝난 뒤 확정값 기준이에요.</p>'


def panel_market(d) -> str:
    demo = '<div class="demo"><b>샘플 화면이에요.</b> 숫자와 뉴스는 화면 확인용 가짜 데이터라 실제 시장과 관계없어요.</div>' if d.get("demo") else ""
    return (f'{demo}<div class="home">{summary_card(d)}{index_chart_card(d)}{heat_card(d)}{index_list(d)}{flows_card(d)}{themes_card(d)}{overnight_card(d)}'
            f'{ai_card(d)}{movers_card(d)}{news_card(d)}</div>')


def panel_heatmap() -> str:
    idx = "".join(f'<button data-hm="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>' for i, (k, v) in enumerate((("KS", "코스피"), ("KQ", "코스닥"))))
    per = "".join(f'<button data-per="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>'
                  for i, (k, v) in enumerate((("ch", "1일"), ("w", "1주"), ("m1", "1달"), ("ytd", "올해"))))
    return (f'<div class="card"><div class="hm-bar"><div class="seg wide">{idx}</div><div class="seg wide">{per}</div></div>'
            '<div class="hm" id="hm"></div><div class="scalebar" id="hm-scale"></div><p class="sub" id="hm-sum"></p></div>'
            '<div class="card"><div class="pair" id="hm-top"></div>'
            '<p class="note">네모 크기는 시가총액, 색은 등락률이에요 (빨강 상승, 파랑 하락). 네모를 누르면 네이버 증권이 열려요.</p></div>')


def panel_rank() -> str:
    mk = "".join(f'<button data-rm="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>' for i, (k, v) in enumerate((("", "전체"), ("KS", "코스피"), ("KQ", "코스닥"))))
    by = "".join(f'<button data-rs="{k}" aria-pressed="{str(i == 0).lower()}">{v}</button>'
                 for i, (k, v) in enumerate((("c", "시가총액"), ("ch", "오늘 등락"), ("tv", "거래대금"), ("w", "1주"), ("m1", "1달"), ("ytd", "올해"))))
    return (f'<div class="card"><h2>종목 순위</h2><div class="seg">{mk}</div><div class="chips" style="flex-wrap:wrap">{by}</div>'
            '<input id="rk-q" class="sel" type="search" placeholder="종목 이름이나 코드" style="width:100%;margin:4px 0 10px">'
            '<div class="scroll"><table class="tbl" id="rk"></table></div>'
            '<p class="note">코스피·코스닥 시가총액 상위 종목만 들어 있어요. 이름을 누르면 네이버 증권이 열려요. 거래대금은 억 원이에요.</p></div>')


def panel_filings(d) -> str:
    fs = d.get("filings")
    if fs is None and not d.get("dart_key") and not d.get("demo"):
        return ('<div class="card"><h2>공시</h2><p class="empty">DART 키가 아직 없어서 공시를 못 가져왔어요.</p>'
                '<p class="note">opendart.fss.or.kr에서 무료 인증키를 받아 GitHub 저장소 Settings → Secrets에 DART_API_KEY 이름으로 넣으면 다음 실행부터 보여요.</p></div>')
    fs = fs or []
    li = "".join(f'<li class="{"imp" if x.get("imp") else ""}" data-imp="{1 if x.get("imp") else 0}"><a href="{e(x["link"])}" target="_blank" rel="noopener">{e(x["name"])} · {e(x["title"])}</a>'
                 f'<div class="o">{e(x["mkt"])} · {e((x.get("date") or "")[4:6])}/{e((x.get("date") or "")[6:])} · 제출 {e(x.get("by"))}</div></li>' for x in fs)
    imp = sum(1 for x in fs if x.get("imp"))
    return (f'<div class="card"><h2>공시 <span>최근 3일 {len(fs)}건</span></h2>'
            f'<div class="seg"><button data-fi="1" aria-pressed="true">중요 {imp}</button><button data-fi="0" aria-pressed="false">전체</button></div>'
            f'<ul class="fil" id="fil">{li or none_or_fail(d, "DART 공시", "공시가 없어요.")}</ul>'
            '<p class="note">출처: 금융감독원 DART. 증자·자사주·공급계약·합병·실적 같은 낱말이 들어간 공시를 중요로 골랐어요 (config.yaml의 kr.important_filings).</p></div>')


def panel_news(d) -> str:
    return (f'<div class="card"><h2>국내 증시 뉴스 <span>최근 24시간</span></h2><ul class="nw">{news_list(d) or none_or_fail(d, "국내 뉴스", "뉴스가 없어요.")}</ul>'
            f'<p class="note">출처: {e(", ".join(f["name"] for f in d.get("feeds", [])))} RSS.</p></div>')


KR_JS = r"""
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const J=id=>JSON.parse(document.getElementById(id).textContent);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=(v,d=2)=>v==null||isNaN(v)?'-':Number(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const sgn=(v,d)=>v==null?'-':(v>0?'+':'')+v.toFixed(d);
function pill(p,d=2){if(p==null)return '<span class="pill flat">-</span>';const c=p>0.005?'up':p<-0.005?'down':'flat';
  return `<span class="pill ${c}">${c==='up'?'▲':c==='down'?'▼':''}${Math.abs(p).toFixed(d)}%</span>`;}
const UNI=J('kr-data'),IX=J('ix-data'),FL=J('flow-data');
const NV=c=>'https://m.stock.naver.com/domestic/stock/'+c+'/total';
const capT=v=>!v?'-':v>=1e4?(v/1e4).toLocaleString('en-US',{maximumFractionDigits:1})+'조':Math.round(v).toLocaleString()+'억';
let hmIdx='KS',hmPer='ch';
const PER={ch:[3,'1일'],w:[6,'1주'],m1:[10,'1달'],ytd:[30,'올해']};
""" + SHARED_JS + r"""
function openTab(name,push){if(!$('#p-'+name))name='market';
  $$('.tab').forEach(b=>b.setAttribute('aria-selected',b.dataset.group.split(' ').includes(name)));
  $$('.stab').forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===name));
  $$('.subnav').forEach(n=>n.hidden=name==='market'||!n.dataset.sub.split(' ').includes(name));
  $$('.panel').forEach(p=>p.classList.toggle('on',p.id==='p-'+name));
  if(push){if(location.hash!=='#'+name)history.pushState(null,'','#'+name);scrollTo({top:0});}document.body.dataset.tab=name;
  if(name==='market'){drawMini();drawIx();}if(name==='heatmap')drawHeat();if(name==='flows'){drawFlows();drawCum();}if(name==='rank')drawRank();}
$$('.tab,.stab').forEach(b=>b.onclick=()=>openTab(b.dataset.tab,true));
// 툴팁
const tip=$('#tip');function showTip(e,t){tip.textContent=t;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-250)+'px';tip.style.top=Math.max(8,e.clientY-12-tip.offsetHeight)+'px';}
document.addEventListener('pointermove',e=>{const el=e.target.closest('[data-tip]');if(el)showTip(e,el.dataset.tip);else tip.style.display='none';});
// 네모를 누르면 네이버 증권
document.addEventListener('click',e=>{const t=e.target.closest('.tile');if(t){const r=UNI.find(x=>x.t===t.dataset.stock);if(r)window.open(NV(r.n),'_blank','noopener');}});
const rowsOf=m=>UNI.filter(r=>r.m===m&&r.c).map(r=>({...r,v:r.c}));
function drawMini(){const box=$('#hm2');if(!box||!box.clientWidth)return;const W=box.clientWidth,small=innerWidth<760;
  const rows=rowsOf('KS').sort((a,b)=>b.v-a.v).slice(0,small?50:100);
  box.innerHTML=rows.length?heatSvg(rows,W,small?Math.round(W*.7):340,'ch','코스피'):'<p class="empty hm-empty">종목 자료가 없어요.</p>';
  $('.hm-g').style.background=HGRAD();}
function drawHeat(){const box=$('#hm');if(!box||!$('#p-heatmap').classList.contains('on'))return;
  const all=rowsOf(hmIdx),W=box.clientWidth,small=W<600,nm=hmIdx==='KS'?'코스피':'코스닥';
  if(!all.length){box.innerHTML='<p class="empty hm-empty">종목 자료가 없어요.</p>';return;}
  const H=Math.round(small?W*1.2:Math.min(W*0.58,innerHeight*0.78));box.innerHTML=heatSvg(all.sort((a,b)=>b.v-a.v),W,H,hmPer,nm);
  const L=PER[hmPer][0];$('#hm-scale').innerHTML=`<span>-${L}% 이하</span><div class="g" style="background:${HGRAD()}"></div><span>+${L}% 이상</span>`;
  const k=all.filter(r=>r[hmPer]!=null),up=k.filter(r=>r[hmPer]>0).length,dn=k.filter(r=>r[hmPer]<0).length;
  $('#hm-sum').textContent=`${nm} 상위 ${all.length}개 종목 중 ${up}개 상승, ${dn}개 하락 (${PER[hmPer][1]} 기준)`;
  const s=k.sort((a,b)=>b[hmPer]-a[hmPer]),li=rs=>rs.map(r=>`<a class="mv" href="${NV(r.n)}" target="_blank" rel="noopener"><span class="mv-n"><b>${esc(r.t)}</b><span>${capT(r.c)}</span></span>${pill(r[hmPer])}</a>`).join('')||'<p class="empty">없어요.</p>';
  $('#hm-top').innerHTML=`<div><h3>많이 오른 종목 (${PER[hmPer][1]})</h3>${li(s.filter(r=>r[hmPer]>0).slice(0,5))}</div><div><h3>많이 내린 종목 (${PER[hmPer][1]})</h3>${li(s.filter(r=>r[hmPer]<0).slice(-5).reverse())}</div>`;}
$$('[data-hm]').forEach(b=>b.onclick=()=>{hmIdx=b.dataset.hm;$$('[data-hm]').forEach(x=>x.setAttribute('aria-pressed',x===b));drawHeat();});
$$('[data-per]').forEach(b=>b.onclick=()=>{hmPer=b.dataset.per;$$('[data-per]').forEach(x=>x.setAttribute('aria-pressed',x===b));drawHeat();});
// 수급: 날짜별 외국인·기관 막대 (왼쪽이 오래된 날)
function drawFlows(){$$('[data-flow]').forEach(box=>{const x=(FL[box.dataset.flow]||[]).slice().reverse();if(!x.length||!box.clientWidth)return;
  const W=box.clientWidth,H=180,T=24,B=22,m=Math.max(1,...x.flatMap(r=>[Math.abs(r.frg),Math.abs(r.inst)])),mid=T+(H-T-B)/2,sc=v=>v/m*(H-T-B)/2;
  const cw=W/x.length,bw=Math.min(16,cw/3);let s=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="날짜별 순매수"><line x1="0" x2="${W}" y1="${mid}" y2="${mid}" stroke="var(--ink2)" stroke-opacity=".4"/>`;
  x.forEach((r,i)=>{const cx=i*cw+cw/2;[['frg',-bw-1,'외국인'],['inst',1,'기관']].forEach(([k,dx,nm])=>{const v=r[k],h=Math.abs(sc(v));
    s+=`<rect data-tip="${r.date.slice(5)} ${nm} ${(v>0?'+':'')+Math.round(v).toLocaleString()}억" x="${cx+dx}" y="${v>=0?mid-h:mid}" width="${bw}" height="${Math.max(h,1)}" rx="2" fill="${k==='frg'?'var(--accent)':'#f0a020'}"/>`;});
    if(cw>=40||i%2===(x.length-1)%2)s+=`<text x="${cx}" y="${H-6}" font-size="11" text-anchor="middle" fill="var(--ink2)">${+r.date.slice(5,7)}/${+r.date.slice(8)}</text>`;});
  box.innerHTML=s+`<text x="0" y="11" font-size="11.5" fill="var(--ink2)"><tspan fill="var(--accent)">■</tspan> 외국인 <tspan fill="#f0a020">■</tspan> 기관 · 위는 순매수, 아래는 순매도</text></svg>`;});}
// 누적 순매수 선: 화면 너비에 맞춰 그려서 글씨 크기가 늘 같음
const eokT=v=>{const a=Math.abs(v),g=v<0?'-':'+';return a>=1e4?g+(a/1e4).toFixed(1)+'조':g+Math.round(a).toLocaleString()+'억';};
function drawCum(){$$('[data-cum]').forEach(box=>{const W=box.clientWidth;if(!W)return;const D=JSON.parse(box.dataset.cum),n=D.d.length,small=W<520;
  const H=small?230:280,L=6,R=small?120:128,T=14,B=26,fs=small?12:13.5;
  let lo=Math.min(0,...D.s.flatMap(s=>s.y)),hi=Math.max(0,...D.s.flatMap(s=>s.y));const pad=(hi-lo)*.08+1;hi+=pad;lo-=pad;
  const X=i=>L+i*(W-L-R)/(n-1),Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
  let s=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}"><line x1="${L}" x2="${W-R}" y1="${Y(0)}" y2="${Y(0)}" stroke="var(--ink2)" stroke-opacity=".35" stroke-dasharray="3 3"/>`;
  const ends=D.s.map(q=>({y:Y(q.y[n-1]),q})).sort((a,b)=>a.y-b.y);
  for(let i=1;i<ends.length;i++)ends[i].y=Math.max(ends[i].y,ends[i-1].y+fs+4);  // 끝 이름표가 겹치지 않게 아래로 밀어 냄
  const over=ends.length?ends[ends.length-1].y-(H-B):0;if(over>0)ends.forEach(o=>o.y-=over);
  D.s.forEach(q=>{s+=`<polyline points="${q.y.map((v,i)=>X(i).toFixed(1)+','+Y(v).toFixed(1)).join(' ')}" fill="none" stroke="${q.c}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${X(n-1)}" cy="${Y(q.y[n-1])}" r="3.5" fill="${q.c}"/>`;});
  ends.forEach(o=>{s+=`<text x="${W-R+9}" y="${o.y+4}" font-size="${fs}" font-weight="700" fill="${o.q.c}">${o.q.n} ${eokT(o.q.y[n-1])}</text>`;});
  const step=Math.max(1,Math.ceil(n/(small?4:7)));
  for(let i=n-1;i>=0;i-=step)s+=`<text x="${X(i)}" y="${H-6}" font-size="12" text-anchor="${i===0?'start':'middle'}" fill="var(--ink2)">${D.d[i]}</text>`;
  box.innerHTML=s+'</svg>';});}
// 순위표
let rkM='',rkS='c';
function drawRank(){const q=($('#rk-q').value||'').trim();let rs=UNI.filter(r=>(!rkM||r.m===rkM)&&(!q||r.t.includes(q)||r.n.includes(q))&&r[rkS]!=null);
  rs.sort((a,b)=>b[rkS]-a[rkS]);if(rkS==='ch'||rkS==='w'||rkS==='m1'||rkS==='ytd'){}
  $('#rk').innerHTML='<tr><th>#</th><th>종목</th><th class="r">현재가</th><th class="r">등락</th><th class="r">시가총액</th><th class="r">거래대금</th></tr>'+
    rs.slice(0,150).map((r,i)=>`<tr><td>${i+1}</td><td><a href="${NV(r.n)}" target="_blank" rel="noopener"><b>${esc(r.t)}</b></a><div class="sm">${r.n} · ${r.m==='KS'?'코스피':'코스닥'}</div></td><td class="r">${r.p==null?'-':Math.round(r.p).toLocaleString()}</td><td class="r">${pill(['w','m1','ytd'].includes(rkS)?r[rkS]:r.ch)}</td><td class="r">${capT(r.c)}</td><td class="r">${r.tv==null?'-':Math.round(r.tv/100).toLocaleString()}</td></tr>`).join('');}
$$('[data-rm]').forEach(b=>b.onclick=()=>{rkM=b.dataset.rm;$$('[data-rm]').forEach(x=>x.setAttribute('aria-pressed',x===b));drawRank();});
$$('[data-rs]').forEach(b=>b.onclick=()=>{rkS=b.dataset.rs;$$('[data-rs]').forEach(x=>x.setAttribute('aria-pressed',x===b));drawRank();});
$('#rk-q').addEventListener('input',drawRank);
$$('[data-km]').forEach(b=>b.onclick=()=>{$$('[data-km]').forEach(x=>x.setAttribute('aria-pressed',x===b));$$('[data-kmp]').forEach(x=>x.hidden=x.dataset.kmp!==b.dataset.km);drawFlows();drawCum();});
$$('[data-ipb]').forEach(b=>b.onclick=()=>{const box=b.closest('.card');box.querySelectorAll('[data-ipb]').forEach(x=>x.setAttribute('aria-pressed',x===b));box.querySelectorAll('[data-ip]').forEach(x=>x.hidden=x.dataset.ip!==b.dataset.ipb);});
$$('[data-tk]').forEach(b=>b.onclick=()=>{$$('[data-tk]').forEach(x=>x.setAttribute('aria-pressed',x===b));$$('[data-tkp]').forEach(x=>x.hidden=x.dataset.tkp!==b.dataset.tk);});
// 공시: 중요만 / 전체
$$('[data-fi]').forEach(b=>b.onclick=()=>{const imp=b.dataset.fi==='1';$$('[data-fi]').forEach(x=>x.setAttribute('aria-pressed',x===b));$$('#fil li').forEach(li=>li.hidden=imp&&li.dataset.imp!=='1');});
if($('[data-fi="1"]'))$('[data-fi="1"]').click();
let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>{drawHeat();drawMini();drawIx();drawFlows();drawCum();},200);});
addEventListener('hashchange',()=>openTab(location.hash.slice(1)||'market'));
openTab(location.hash.slice(1)||'market');
"""


def render_kr(d: dict) -> str:
    probs = d.get("problems") or []
    foot = ('<p class="note">출처: 야후파이낸스(지수·환율·주가), 네이버 증권(시가총액 순위·투자자별·프로그램 매매), 금융감독원 DART(공시), 각 언론사 RSS.</p>' +
            (f'<details class="more"><summary>수집하지 못한 자료 {len(probs)}건</summary><ul class="note">' + "".join(f"<li>{e(p)}</li>" for p in probs) + "</ul></details>"
             if probs else '<p class="note">모든 자료를 정상으로 가져왔어요.</p>') + f'<p class="note"><b>{DISCLAIMER}</b></p>')
    uni = [{k: r.get(k) for k in ("t", "n", "m", "c", "tv", "p", "ch", "w", "m1", "ytd")} for r in d.get("stocks", [])]
    data = (f'<script type="application/json" id="kr-data">{jdump(uni)}</script>'
            f'<script type="application/json" id="ix-data">{jdump(d.get("charts") or [])}</script>'
            f'<script type="application/json" id="flow-data">{jdump(d.get("flows") or {})}</script>')
    panels = (f'<section class="panel" id="p-market">{panel_market(d)}</section>'
              f'<section class="panel" id="p-heatmap">{panel_heatmap()}</section>'
              f'<section class="panel" id="p-themes">{panel_themes(d)}</section>'
              f'<section class="panel" id="p-flows">{panel_flows(d)}</section>'
              f'<section class="panel" id="p-rank">{panel_rank()}</section>'
              f'<section class="panel" id="p-filings">{panel_filings(d)}</section>'
              f'<section class="panel" id="p-news">{panel_news(d)}</section>')
    menu = lambda icon: "".join(f'<button class="tab" data-tab="{subs[0][0]}" data-group="{" ".join(k for k, _ in subs)}" aria-selected="false" aria-label="{name}">{_icon(ic) if icon else ""}'  # noqa: E731
                                f'<span class="en">{GROUP_EN.get(name, name)}</span>{"" if icon else f"<small>{name}</small>"}</button>'
                                for name, ic, subs in GROUPS)
    subnav = "".join(f'<nav class="subnav" data-sub="{" ".join(k for k, _ in subs)}" hidden>' +
                     "".join(f'<button class="stab" data-tab="{k}" aria-selected="false">{v}</button>' for k, v in subs) + "</nav>"
                     for _, _, subs in GROUPS if len(subs) > 1)
    head = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icons/icon-180.png"><link rel="icon" type="image/png" href="icons/icon-192.png">'
            + ("" if d.get("demo_noauto") else market_autopick("kr")) +
            f'<title>국내증시 브리핑 {e(d.get("market_date"))}</title><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="{FONT}">')
    page = (head + f'<meta name="theme-color" content="#ffffff"><style>{CSS}{CSS_EXTRA}</style></head><body class="kr" data-tab="market">'
            '<header class="appbar"><div class="wrap"><button class="brand" onclick="openTab(\'market\',true)">국장 브리핑</button>'
            f'<span class="asof">{e((d.get("market_date") or "")[5:].replace("-", "."))} 마감</span>{market_switch("kr")}<nav class="tabs" aria-label="메뉴">{menu(False)}</nav></div></header>'
            f'<main class="wrap">{subnav}{panels}</main><footer class="wrap">{foot}</footer>'
            f'<nav class="bnav" aria-label="메뉴">{menu(True)}</nav><div id="tip"></div>{data}<script>{KR_JS}</script></body></html>')
    # 긴 안내 글은 미국 페이지처럼 접어 둠
    return re.sub(r'<p class="note">((?:(?!</p>).){90,}?)</p>',
                  lambda m: m[0] if "추천이 아니" in m[1] or "투자 권유" in m[1] else f'<details class="hint"><summary>이 자료 설명</summary><p class="note">{m[1]}</p></details>', page)
