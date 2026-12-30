"""2026-12-20 추가 화면: 주간 리포트(panel_weekly), 금리·달러 그림판(macro_board), 실적 예상 변동폭(emove_card), 연준 인사 발언(fedspeak_card),
시중 자금과 경기 신호(signals_card), 미국 개미(panel_reddit).
render_html.py가 불러 씀. 모양은 아래 CSS_EXTRA."""
import html
import re
from datetime import date


def e(s) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def _md(s):
    try:
        x = date.fromisoformat(s)
        return f"{x.month}월 {x.day}일"
    except (TypeError, ValueError):
        return s or ""


def _sg(v, nd=1, unit="%"):
    return ("+" if v > 0 else "") + f"{v:.{nd}f}{unit}"


def _cls(v, eps=0.0):
    return "up" if v > eps else "down" if v < -eps else "flat"


# ── 주간 리포트 ─────────────────────────────
def _daybars(daily):
    """한 주 하루하루 등락 막대 (월~금 다섯 칸). 막대 위·아래에 등락 숫자, 아래에 요일."""
    wd = "월화수목금"
    by = {date.fromisoformat(x["d"]).weekday(): x["ch"] for x in daily}
    m = max([abs(v) for v in by.values()] + [0.5])
    W, top, bh = 170, 14, 26  # bh: 0선에서 위·아래로 쓸 수 있는 높이
    mid = top + bh
    H = mid + bh + 28
    o = [f'<svg class="wk-db" viewBox="0 0 {W} {H}" role="img" aria-label="요일별 등락"><line x1="0" x2="{W}" y1="{mid}" y2="{mid}" class="wk-ax"/>']
    for i in range(5):
        cx = 17 + i * 34
        if i in by:
            v = by[i]
            h = max(abs(v) / m * bh, 2)
            y = mid - h if v >= 0 else mid
            ty = y - 4 if v >= 0 else y + h + 11
            o.append(f'<g data-tip="{wd[i]}요일 {_sg(v, 2)}"><rect x="{cx - 11}" y="{y:.1f}" width="22" height="{h:.1f}" rx="3" class="{"u" if v >= 0 else "d"}"/>'
                     f'<text x="{cx}" y="{ty:.1f}" text-anchor="middle" class="wk-dv">{"+" if v > 0 else ""}{v:.1f}</text></g>')
        o.append(f'<text x="{cx}" y="{H - 3}" text-anchor="middle" class="wk-dl">{wd[i]}</text>')
    return "".join(o) + "</svg>"


def _hbar_list(rows, key="ch", m=None, name=lambda r: r["t"], sub=lambda r: "", click=True):
    m = m or max([abs(r[key]) for r in rows] + [1])
    out = []
    for r in rows:
        v = r[key]
        attr = f' data-go-stock="{e(r["t"])}"' if click and r.get("t") else ""
        out.append(f'<div class="wk-hb"{attr}><div class="wk-hn"><b>{e(name(r))}</b><span>{e(sub(r))}</span></div>'
                   f'<div class="wk-ht"><i class="{"u" if v >= 0 else "d"}" style="width:{min(abs(v) / m, 1) * 100:.1f}%"></i></div>'
                   f'<b class="wk-hv {_cls(v)}">{_sg(v)}</b></div>')
    return "".join(out)


def _move(label, prev, now, lo=0, hi=100, fmt="{:.0f}", hint=""):
    """'1주 전 → 지금'을 한 줄 눈금 위 두 점으로."""
    if now is None:
        return ""
    pos = lambda v: (min(max(v, lo), hi) - lo) / (hi - lo) * 100  # noqa: E731
    p0 = f'<i class="wk-m0" style="left:{pos(prev):.1f}%"></i>' if prev is not None else ""
    arrow = ""
    if prev is not None:
        a, b = sorted((pos(prev), pos(now)))
        arrow = f'<i class="wk-ma" style="left:{a:.1f}%;width:{b - a:.1f}%"></i>'
    chg = f'<span class="mini">1주 전 {fmt.format(prev)} →</span> ' if prev is not None else ""
    return (f'<div class="wk-mv"><div class="wk-mh"><span>{label}</span><span>{chg}<b>{fmt.format(now)}</b></span></div>'
            f'<div class="wk-mt">{arrow}{p0}<i class="wk-m1" style="left:{pos(now):.1f}%"></i></div>'
            + (f'<div class="wk-ml mini">{hint}</div>' if hint else "") + "</div>")


EVC = {"fed": "연준", "econ": "지표", "holiday": "휴장", "opex": "만기", "etc": "일정", "earn": "실적"}


def panel_weekly(d, diverging_bars, none_or_fail) -> str:
    from .weekly import say
    w = d.get("weekly") or {}
    if not w.get("idx"):
        return f'<div class="card"><h2>주간 리포트</h2>{none_or_fail(d, "주간 리포트", "이번 주 자료가 아직 없어요.")}</div>'
    a, b = date.fromisoformat(w["from"]), date.fromisoformat(w["to"])
    rng = f'{a.month}월 {a.day}일 ~ {b.day if a.month == b.month else f"{b.month}월 {b.day}"}일'
    badge = "한 주 마감" if w.get("full") else f'{"월화수목금토일"[b.weekday()]}요일까지'
    tiles = []
    for x in w["idx"]:
        st = x.get("streak") or 0
        stt = f'{abs(st)}주 연속 {"상승" if st > 0 else "하락"}' if abs(st) >= 2 else ("이번 주 상승" if x["ch"] > 0 else "이번 주 하락")
        tiles.append(f'<div class="wk-t"><span class="wk-tn">{e(x["n"])}</span><b class="{_cls(x["ch"])}">{_sg(x["ch"], 2)}</b>'
                     f'<em>{stt}</em>{_daybars(x.get("daily") or [])}</div>')
    hero = (f'<section class="wk-hero"><div class="sx-ht"><div><span class="sx-eye">WEEKLY REPORT</span><h2>{rng} 주간 성적표</h2></div>'
            f'<span class="sx-date">{badge}</span></div><p class="wk-say">{e(say(w))}</p><div class="wk-ts">{"".join(tiles)}</div></section>')

    sec = [{"label": x["n"], "value": x["ch"], "tip": f'{x["n"]} ({x["t"]}) 한 주 {_sg(x["ch"], 2)}'} for x in w.get("sectors") or []]
    sec_card = f'<section class="card"><h2>섹터 한 주 성적</h2>{diverging_bars(sec)}</section>' if sec else ""

    n, nu = w.get("n_stocks") or 0, w.get("n_up") or 0
    m = max([abs(x["ch"]) for x in (w.get("top") or []) + (w.get("bottom") or [])] + [1])
    big = ""
    if n:
        big = (f'<section class="card"><h2>큰 회사 한 주 <span>시가총액 100억 달러 이상 {n}곳</span></h2>'
               f'<div class="wk-ratio"><span class="up"><b>{nu}</b> 상승</span><div class="wk-rb"><i style="width:{nu / n * 100:.1f}%"></i></div><span class="down"><b>{n - nu}</b> 하락</span></div>'
               f'<div class="tp2"><div><h3>많이 오른 곳</h3>{_hbar_list(w["top"], m=m, sub=lambda r: r["n"][:22])}</div>'
               f'<div><h3>많이 내린 곳</h3>{_hbar_list(w["bottom"], m=m, sub=lambda r: r["n"][:22])}</div></div></section>')

    th = ""
    if w.get("themes"):
        allth = w["themes"] + w.get("themes_low", [])
        mt = max([abs(x["w"]) for x in allth] + [1])
        nm = lambda r: r["n"]  # noqa: E731
        sb = lambda r: "대장주 " + r["lead"]  # noqa: E731
        th = (f'<section class="card"><h2>테마 한 주 <span>최근 5거래일 · 종목 평균</span></h2>'
              f'<h3>강한 테마</h3>{_hbar_list(w["themes"], "w", mt, nm, sb, False)}'
              f'<h3>약한 테마</h3>{_hbar_list(w.get("themes_low", []), "w", mt, nm, sb, False)}</section>')

    mac = ""
    if w.get("macro"):
        fmt = {"^TNX": "{:.2f}%", "DX-Y.NYB": "{:.2f}", "KRW=X": "{:,.0f}원", "CL=F": "${:.2f}", "GC=F": "${:,.0f}", "BTC-USD": "${:,.0f}"}
        cells = "".join(f'<div class="wk-mc"><span>{e(x["n"])}</span><b>{fmt.get(x["t"], "{:,.2f}").format(x["last"])}</b>'
                        f'<em class="{_cls(x["v"], 0.05)}">{"▲" if x["v"] > 0 else "▼" if x["v"] < 0 else ""}{abs(x["v"]):.0f}bp</em></div>'
                        if x["unit"] == "bp" else
                        f'<div class="wk-mc"><span>{e(x["n"])}</span><b>{fmt.get(x["t"], "{:,.2f}").format(x["last"])}</b>'
                        f'<em class="{_cls(x["v"], 0.05)}">{"▲" if x["v"] > 0 else "▼" if x["v"] < 0 else ""}{abs(x["v"]):.1f}%</em></div>'
                        for x in w["macro"])
        mac = f'<section class="card"><h2>금리·달러·원자재 한 주</h2><div class="wk-mcs">{cells}</div></section>'

    mo = w.get("mood") or {}
    mood = ""
    if mo:
        fg, vx, br = mo.get("fg"), mo.get("vix"), mo.get("a200")
        mood = ('<section class="card"><h2>심리 한 주 변화</h2>'
                + (_move("공포탐욕지수", fg.get("week"), fg["now"], hint="0 극단적 공포 · 50 중립 · 100 극단적 탐욕") if fg else "")
                + (_move("VIX 변동성", vx["prev"], vx["now"], 10, 40, "{:.1f}", "20 넘으면 불안, 30 넘으면 공포") if vx else "")
                + (_move("200일선 위 종목 비율", br.get("prev"), br["now"], fmt="{:.0f}%", hint="S&P500 종목 중 장기 상승 추세인 비율") if br and br.get("now") is not None else "")
                + '<p class="note">흰 점이 1주 전, 진한 점이 지금이에요.</p></section>')

    days = []
    for x in w.get("next") or []:
        evs = "".join(f'<div class="wk-ev {e(v["type"])}{" hi" if v["imp"] >= 3 else ""}"><span>{EVC.get(v["type"], "일정")}</span>{e(v["title"])}'
                      + (f'<em>{e(v["time"].replace("한국 ", ""))}</em>' if v.get("time") else "") + "</div>" for v in x["ev"])
        earn = ("".join(f'<button class="wk-tk" data-go-stock="{e(t)}">{e(t)}</button>' for t in x["earn"])
                + (f'<span class="mini">외 {x["earn_n"] - len(x["earn"])}곳</span>' if x["earn_n"] > len(x["earn"]) else ""))
        dd = date.fromisoformat(x["d"])
        days.append(f'<div class="wk-day"><div class="wk-dh"><b>{dd.month}/{dd.day}</b> {x["wd"]}</div>{evs}'
                    + (f'<div class="wk-earn"><span class="mini">실적</span>{earn}</div>' if x["earn"] else "")
                    + ("" if evs or x["earn"] else '<p class="mini">큰 일정 없음</p>') + "</div>")
    nxt = (f'<section class="card wk-next"><h2>다음 주 볼 것 <span>미국 날짜 · 시간은 한국</span></h2><div class="wk-week">{"".join(days)}</div>'
           '<p class="note">빨간 줄은 시장에 큰 영향을 주는 일정이에요. 티커를 누르면 종목 화면이 열려요. 실적은 시가총액 큰 순서로 다섯 곳까지 보여요.</p></section>') if days else ""
    note = ('<p class="note">지난주 마지막 거래일 종가와 이번 주 마지막 거래일 종가를 비교했어요. 주중에는 지금까지의 성적이고, '
            '금요일 장이 끝나면(한국 토요일 아침) 한 주 전체가 되고 텔레그램으로도 따로 보내요.</p>')
    if nxt:
        nxt = nxt.replace("</section>", note + "</section>")
    else:
        nxt = f'<div class="card">{note}</div>'
    return hero + f'<div class="wk-grid">{sec_card}{big}{th}<div>{mac}{mood}</div></div>' + nxt


# ── 금리·달러 그림판 ─────────────────────────
MB = [("^TNX", "10년물 금리", "{:.2f}%"), ("DX-Y.NYB", "달러인덱스", "{:.2f}"), ("KRW=X", "원/달러", "{:,.0f}원"),
      ("CL=F", "WTI 유가", "${:.2f}"), ("GC=F", "금", "${:,.0f}"), ("BTC-USD", "비트코인", "${:,.0f}")]
PERS = (("m", "1달", 22), ("q", "3달", 63), ("y", "1년", 260))


def _area(vals, fmt, W=200, H=64):
    """작은 차트: 영역 + 선 + 마지막 점, 아래에 기간 최고·최저."""
    if len(vals) < 2:
        return ""
    step = max(1, len(vals) // 90)
    vs = vals[::step] if (len(vals) - 1) % step == 0 else vals[::step] + [vals[-1]]
    lo, hi = min(vs), max(vs)
    pad = 6
    pts = [(i * (W - 8) / (len(vs) - 1), pad + (hi - v) / ((hi - lo) or 1) * (H - 2 * pad)) for i, v in enumerate(vs)]
    line = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    col = "u" if vs[-1] >= vs[0] else "d"
    lx, ly = pts[-1]
    y0 = pts[0][1]
    return (f'<svg class="mb-sp {col}" viewBox="0 0 {W} {H}" role="img" aria-label="추이">'
            f'<line x1="0" x2="{W}" y1="{y0:.1f}" y2="{y0:.1f}" class="bs"/>'
            f'<path d="{line}L{lx:.1f},{H}L0,{H}Z" class="ar"/><path d="{line}" class="ln"/>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.6" class="pt"/></svg>'
            f'<div class="mb-hl"><span>최저 {fmt.format(lo)}</span><span>최고 {fmt.format(hi)}</span></div>')


def _curve_svg(cv) -> str:
    pts = cv["pts"]
    n = len(pts)
    W, H, L, R, T, B = 440, 210, 34, 16, 26, 28
    series = [("y1", "1년 전", "c-y"), ("m1", "1달 전", "c-m"), ("now", "오늘", "c-n")]
    vals = [p[k] for p in pts for k, *_ in series if p.get(k) is not None]
    lo, hi = min(vals), max(vals)
    pad = max((hi - lo) * 0.12, 0.1)
    lo, hi = lo - pad, hi + pad
    x = lambda i: L + 22 + i * (W - L - R - 34) / max(n - 1, 1)  # noqa: E731
    y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)  # noqa: E731
    o = [f'<svg class="mb-cv" viewBox="0 0 {W} {H}" role="img" aria-label="미국 국채 금리 곡선">']
    step = 0.25 if hi - lo < 1.2 else 0.5 if hi - lo < 3 else 1.0
    g = int(lo / step + 1) * step
    while g < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 6}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g:.2f}</text>')
        g += step
    for k, _, c in series:
        ps = [(x(i), y(p[k])) for i, p in enumerate(pts) if p.get(k) is not None]
        if len(ps) > 1:
            o.append(f'<path d="M{"L".join(f"{a:.1f},{b:.1f}" for a, b in ps)}" class="{c}"/>')
    for i, p in enumerate(pts):
        o.append(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" class="gt">{e(p["k"])}</text>')
        if p.get("now") is not None:
            tip = f'{p["k"]} 금리 {p["now"]:.2f}%' + (f' · 1달 전 {p["m1"]:.2f}%' if p.get("m1") is not None else "") + (f' · 1년 전 {p["y1"]:.2f}%' if p.get("y1") is not None else "")
            o.append(f'<g data-tip="{e(tip)}"><circle cx="{x(i):.1f}" cy="{y(p["now"]):.1f}" r="14" fill="transparent"/>'
                     f'<circle cx="{x(i):.1f}" cy="{y(p["now"]):.1f}" r="4.5" class="dt"/></g>'
                     f'<text x="{x(i):.1f}" y="{y(p["now"]) - 10:.1f}" text-anchor="middle" class="vt">{p["now"]:.2f}</text>')
    o.append("</svg>")
    leg = "".join(f'<span><i class="{c}"></i>{lab}</span>' for _, lab, c in series[::-1] if any(p.get(_) is not None for p in pts))
    return f'<div class="mb-leg">{leg}</div>' + "".join(o)


def _curve_from_rates(d):
    rs = {r["id"]: r for r in d.get("rates") or []}
    pts = [{"k": k, "now": rs[i]["value"]} for i, k in (("DGS2", "2년"), ("DGS10", "10년"), ("DGS30", "30년")) if i in rs]
    return {"pts": pts, "asof": next(iter(rs.values()))["date"] if rs else ""} if len(pts) >= 2 else None


def _day_bp(v, lab="") -> str:
    """하루 변화 글자. bp가 0.5보다 작으면 '그대로'."""
    if v is None:
        return ""
    return f'<b class="{_cls(v, 0.5)}">{lab}{"그대로" if abs(v) < 0.5 else ("▲" if v > 0 else "▼") + f"{abs(v):.0f}bp"}</b>'


def board_has(d) -> tuple[bool, bool]:
    """그림판이 (국채 금리, 달러·원자재)를 다 보여 주는지. 못 보여 줄 때만 다른 화면이 예전 표를 대신 보여 줌."""
    cv = d.get("curve") or _curve_from_rates(d)
    ks = {p["k"] for p in cv["pts"] if p.get("now") is not None} if cv else set()
    ml = d.get("mlines") or {}
    return {"2년", "10년", "30년"} <= ks, all(len((ml.get(t) or {}).get("c") or []) >= 5 for t, *_ in MB)


def macro_board(d) -> str:
    cv = d.get("curve") or _curve_from_rates(d)
    ml = d.get("mlines") or {}
    if not cv and not ml:
        return ""
    left = ""
    if cv:
        by = {p["k"]: p["now"] for p in cv["pts"]}
        msgs = []
        for a, b, lab in (("2년", "10년", "10년−2년"), ("3개월", "10년", "10년−3개월")):
            if a in by and b in by:
                s = by[b] - by[a]
                msgs.append(f'<span class="mb-sp2 {"inv" if s < 0 else ""}">{lab} <b>{s:+.2f}%p</b> {"역전" if s < 0 else "정상"}</span>')
        full = len(cv["pts"]) > 3
        rs = [r for r in d.get("rates") or [] if r.get("bp") is not None and not (r["id"] == "DGS10" and (d.get("mlines") or {}).get("^TNX"))]  # 10년물은 오른쪽 칸에 있음
        day = " ".join(f'<span class="mb-sp2" data-tip="{e(r["name"])} {r["value"]:.2f}%&#10;{e(r["src"])} {e(_md(r["date"]))} 기준, 앞 거래일과 비교">{e(r["short"])} {_day_bp(r["bp"])}</span>' for r in rs)
        left = (f'<div class="mb-l"><h3>미국 국채 금리 곡선 <span class="mini">{e(_md(cv.get("asof")))} 기준 · FRED</span></h3>{_curve_svg(cv)}'
                f'<div class="mb-sps">{"".join(msgs)}</div>' + (f'<div class="mb-sps mb-dy"><span class="mini">하루 변화</span>{day}</div>' if day else "") +
                '<p class="note">왼쪽은 짧은 만기, 오른쪽은 긴 만기 금리예요. 보통은 오른쪽이 더 높아요(오른쪽 위로 올라가는 모양). '
                '짧은 만기가 더 높으면 "역전"이라고 하고, 예전에는 경기 침체 신호로 자주 쓰였어요. 짧은 만기는 연준 금리 기대를, 긴 만기는 경기·물가·재정 걱정을 담아요.'
                + ("" if full else " (오늘은 FRED 곡선 자료를 못 받아 2·10·30년만 보여요.)") + "</p></div>")
    cards = []
    mq = {q["ticker"]: q for q in d.get("macro_q") or []}
    for t, n, fmt in MB:
        s = ml.get(t)
        if not s or len(s["c"]) < 5:
            continue
        cs = s["c"]
        per = []
        for k, lab, nn in PERS:
            sub = cs[-nn:]
            if t == "^TNX":
                ch = (sub[-1] - sub[0]) * 100
                txt = f'{"▲" if ch > 0 else "▼" if ch < 0 else ""}{abs(ch):.0f}bp'
            else:
                ch = (sub[-1] / sub[0] - 1) * 100
                txt = f'{"▲" if ch > 0 else "▼" if ch < 0 else ""}{abs(ch):.1f}%'
            per.append(f'<div class="mb-p" data-p="{k}"><em class="{_cls(ch, 0.05)}">{txt} <span class="mini">{lab}</span></em>{_area(sub, fmt)}</div>')
        pc = (mq.get(t) or {}).get("chg_pct")
        dd = ""
        if pc is not None:  # 하루 변화 (예전 '더 자세히'의 금리·달러 표에 있던 값)
            dd = (_day_bp(cs[-1] * (1 - 1 / (1 + pc / 100)) * 100) if t == "^TNX" else
                  f'<b class="{_cls(pc, 0.05)}">{"그대로" if abs(pc) < 0.05 else ("▲" if pc > 0 else "▼") + f"{abs(pc):.1f}%"}</b>')
            dd = f'<span class="mb-d">하루 {dd}</span>'
        cards.append(f'<div class="mb-c"><span class="mb-n">{e(n)}</span><b>{fmt.format(cs[-1])}</b>{dd}{"".join(per)}</div>')
    seg = "".join(f'<button data-per="{k}" aria-pressed="{str(k == "q").lower()}">{lab}</button>' for k, lab, _ in PERS)
    js = "const c=this.closest('.mb');c.dataset.per=event.target.dataset.per;this.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===event.target))"
    right = (f'<div class="mb-r"><div class="mb-rh"><h3>달러·원자재·비트코인</h3><div class="seg mb-seg" onclick="if(event.target.dataset.per){{{js}}}">{seg}</div></div>'
             f'<div class="mb-cs">{"".join(cards)}</div><p class="note">빨강은 그 기간에 오른 것, 파랑은 내린 것이에요. 점선은 기간 첫날 값, 점은 마지막 값이에요. 금리는 bp(0.01%p) 단위예요.</p></div>') if cards else ""
    return (f'<section class="card mb mbc" data-per="q"><div class="ch"><h2>금리·달러 한눈에</h2></div>'
            f'<div class="mb-g{" one" if not (left and right) else ""}">{left}{right}</div></section>')


# ── 연준 인사 발언 ─────────────────────────
STANCE = {"up": "더 올리자", "wait": "지켜보자", "down": "내리자", "none": "금리 언급 없음"}


def _place(x):
    return x["role"].split(" 연은")[0].split(" (")[0]


def _dot_svg(ds, rate) -> str:
    """점도표: 점 하나가 연준 참가자 한 명. 금색 선은 중간값, 옅은 띠는 지금 기준금리."""
    W, L, top, step = 380, 34, 12, 9.5
    vals = [v for c in ds for v, _ in c["c"]] + list(rate)
    lo, hi = min(vals) - .125, max(vals) + .125
    H = top + (hi - lo) / .125 * step
    y = lambda v: top + (hi - v) / .125 * step  # noqa: E731
    cw = (W - L) / len(ds)
    o = [f'<svg class="fs-dp" viewBox="0 0 {W} {H + 26:.0f}" role="img" aria-label="연준 점도표">']
    if rate:
        o.append(f'<rect x="{L}" y="{y(rate[1]):.1f}" width="{W - L}" height="{y(rate[0]) - y(rate[1]):.1f}" class="now"/>')
    g = int(lo * 2 + 1) / 2
    while g <= hi:
        o.append(f'<line x1="{L}" x2="{W}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 7}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g:.1f}</text>')
        g += .5
    for i, c in enumerate(ds):
        cx = L + cw * (i + .5)
        o.append(f'<line x1="{cx - cw * .46:.1f}" x2="{cx + cw * .46:.1f}" y1="{y(c["med"]):.1f}" y2="{y(c["med"]):.1f}" class="md"/>')
        for v, n in c["c"]:
            o += [f'<circle cx="{cx + (k - (n - 1) / 2) * 8.4:.1f}" cy="{y(v):.1f}" r="3.3"/>' for k in range(n)]
        o.append(f'<text x="{cx:.1f}" y="{H + 20:.0f}" text-anchor="middle" class="yt">{e(c["y"])}{"년 말" if c["y"].isdigit() else ""}</text>')
    return "".join(o) + "</svg>"


def _fs_headline(by) -> tuple[str, str]:
    """그날 집계에 맞는 한 줄 제목과 설명."""
    n = {k: len(v) for k, v in by.items()}
    tot, top = sum(n.values()), max(n.values())
    lead = [k for k in n if n[k] == top]
    if len(lead) > 1:
        return "금리, 의견이 갈린다", f"최근 발언한 {tot}명 가운데 " + ", ".join(f"{STANCE[k]} {n[k]}명" for k in lead) + "으로 같아요."
    k = lead[0]
    if top == tot:
        return f"금리, 모두 {STANCE[k]}고 한다", f"최근 발언한 {tot}명이 모두 같은 쪽이에요."
    side = {"up": "추가 인상", "wait": "지켜보자는", "down": "인하"}[k]
    return f"금리, {STANCE[k]}는 쪽이 많다", f"최근 발언한 {tot}명 가운데 {top}명이 {side} 쪽이에요."


def _fs_top(fs, latest) -> str:
    """기준금리·다음 회의·연준 전망 숫자 + 한 줄 제목과 누가 어느 쪽인지 + 점도표."""
    facts = []
    r, ds = fs.get("rate") or [], fs.get("dots") or []
    if r:
        facts.append(("지금 기준금리", f'{r[0]:.2f}~{r[1]:.2f}<small>%</small>', f'{_md(fs["prev"])} 회의에서 결정' if fs.get("prev") else ""))
    if fs.get("meet"):
        n = fs["left"]
        facts.append(("다음 금리 결정", e(_md(fs["meet"])), f"{n}일 남음" if n else "오늘"))
    if ds and r:
        hikes = round((ds[0]["med"] - sum(r) / 2) / .25)
        facts.append((f'연준이 보는 {ds[0]["y"]}년 말', f'{ds[0]["med"]:.1f}<small>%</small>',
                      f'0.25%p씩 약 {abs(hikes)}번 {"인상" if hikes > 0 else "인하"}' if hikes else "지금과 비슷"))
    fh = "".join(f'<div><span>{a}</span><b>{b}</b><em>{c}</em></div>' for a, b, c in facts)
    left = right = ""
    if latest:
        by = {k: [x for x in latest.values() if x["stance"] == k] for k in ("up", "wait", "down")}
        h, sub = _fs_headline(by)
        bar = "".join(f'<i class="{k}" style="flex:{len(v)}"></i>' for k, v in by.items() if v)
        lanes = "".join(f'<div class="fs-ln {k}"><div class="fs-lh"><b>{len(v)}</b><span>{STANCE[k]}</span></div><div class="fs-ps">'
                        + ("".join(f'<span{" class=v" if x["v"] else ""}><b>{e(x["n"].split()[-1])}</b>{e(_place(x))}</span>' for x in v) or "<em>아직 없어요</em>")
                        + "</div></div>" for k, v in by.items())
        left = f'<div><p class="fs-hl">{h}</p><p class="fs-sub">{sub}</p><div class="fs-bar">{bar}</div>{lanes}<p class="fs-lg"><span><i class="gd"></i>다음 회의 투표권</span></p></div>'
    if ds:
        right = (f'<div><h3>점도표 <span>{e(_md(fs["dots_meet"]))} 회의 · 점 하나가 한 명</span></h3>{_dot_svg(ds, r)}'
                 f'<p class="fs-lg"><span><i class="md"></i>중간값</span>{"<span><i class=now></i>지금 기준금리</span>" if r else ""}</p></div>')
    return (f'<div class="fs-top"><div class="fs-ti"><span>FEDSPEAK</span><h2>연준 발언과 발표</h2></div><div class="fs-fa">{fh}</div></div>'
            + (f'<div class="fs-g{"" if left and right else " one"}">{left}{right}</div>' if left or right else ""))


def _link_key(u) -> str:
    return re.sub(r"^https?://(www\.)?", "", str(u or "")).split("#")[0].rstrip("/").lower()


def _fed_news(d, items, none_or_fail) -> str:
    """연준 발표 (최근 36시간 성명·보도자료). 위 '최근 발언'에 있는 연설은 주소로 비교해 뺌."""
    said, li = {_link_key(x.get("link")) for x in items}, ""
    for f in (d.get("story") or {}).get("fed") or []:
        if _link_key(f.get("link")) in said:
            continue
        point = f'<span>{e(f["point"])}</span>' if f.get("point") else ""
        li += (f'<li><div class="fs-w"><b>{e(f.get("kind") or "발표")}</b><span>{e(_md(str(f.get("time") or "")[:10])) if f.get("time") else ""}</span></div>'
               f'<div><p>{e(f.get("ko") or f.get("title"))}</p><div class="fs-m">{point}<a href="{e(f.get("link"))}" target="_blank" rel="noopener">연준 원문 ›</a></div></div></li>')
    return ('<div class="fs-h"><h3>연준 발표 <span>최근 36시간</span></h3></div>'
            + (f'<ul class="fs-l">{li}</ul>' if li else none_or_fail(d, "연준", "새 성명이나 보도자료가 없어요.")))


def fedspeak_card(d, none_or_fail) -> str:
    """흰 카드에 남색·금색. 위: 기준금리·다음 회의·금리 방향·점도표. 아래: 발언 목록 (이사·연은 총재·투표권으로 거르기), 연준 발표, 다가오는 발언."""
    fs = d.get("fedspeak") or {}
    items = fs.get("items") or []
    latest = {}
    for x in items:
        if x.get("stance") in ("up", "wait", "down"):
            latest.setdefault(x["who"], x)
    nx = "".join(f'<div class="fs-n{" v" if x["v"] else ""}"><span>{e(_md(x["d"]))}</span><b>{e(x["n"])}</b><em>{e(_place(x))} · {e(x["what"])}{" · " + e(x["time"]) if x.get("time") else ""}</em></div>'
                 for x in (fs.get("next") or [])[:8])
    nxt = '<div class="fs-nx"><h3>다가오는 발언</h3>' + (f'<div class="fs-ns">{nx}</div>' if nx else '<p class="empty">아직 잡힌 일정이 없어요. 새 일정이 나오면 여기에 보여요.</p>') + '</div>'
    rows = []
    for i, x in enumerate(items):
        st = x.get("stance")
        tag = f'<span class="fs-s {st}">{STANCE[st]}</span>' if st in STANCE else ""
        rows.append(f'<li class="{x["g"]}{" v" if x["v"] else ""}{" x" if i >= 6 else ""}"><div class="fs-w"><b>{e(x["n"])}</b><span>{e(x["role"])}</span></div><div><p>{e(x["ko"])}</p>'
                    f'<div class="fs-m">{tag}<span>{e(_md(x["d"]))}</span><a href="{e(x["link"])}" target="_blank" rel="noopener">{e(x["src"])} ›</a></div></div></li>')
    js = ("const c=this.closest('.fs');c.dataset.f=event.target.dataset.fs;c.dataset.all=1;"
          "this.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===event.target))")
    seg = "".join(f'<button data-fs="{k}" aria-pressed="{str(k == "all").lower()}">{t}</button>'
                  for k, t in (("all", "전체"), ("board", "연준 이사"), ("bank", "연은 총재"), ("v", "투표권")))
    more = f'<button class="fs-more" onclick="this.closest(\'.fs\').dataset.all=1">지난 발언 {len(items) - 6}개 더 보기</button>' if len(items) > 6 else ""
    if items:
        body = f'<div class="fs-h"><h3>최근 발언</h3><div class="seg fs-seg" onclick="if(event.target.dataset.fs){{{js}}}">{seg}</div></div><ul class="fs-l">{"".join(rows)}</ul>{more}'
    else:
        bad = "연준 인사 발언" in (d.get("failed") or [])
        body = f'<div class="fs-h"><h3>최근 발언</h3></div><p class="empty">{"수집 실패: 자료를 가져오지 못했어요. 다음 실행 때 다시 받아요." if bad else "아직 모인 발언이 없어요."}</p>'
    return (f'<section class="card fs" data-f="all">{_fs_top(fs, latest)}{body}{_fed_news(d, items, none_or_fail)}{nxt}'
            '<p class="note">연준 연설문과 뉴스에 나온 말을 AI가 짧게 옮기고 금리 방향을 나눴어요. 짧게 줄이면서 뜻이 달라질 수 있으니 중요한 말은 원문을 확인하세요. '
            '금색 점은 다음 회의에서 투표하는 사람이에요. 연준 이사와 뉴욕 연은 총재는 항상, 나머지 연은 총재는 해마다 돌아가며 투표해요. '
            '점도표는 연준 참가자들이 각자 적정하다고 본 연말 금리예요. 약속이 아니라 전망이고, 3·6·9·12월 회의 때 바뀌어요. 이름은 공개되지 않아요. '
            '다가오는 발언은 연준 이사는 3주, 연은 총재는 이번 주 일정까지만 나와요.</p></section>')


# ── 실적: 옵션이 예상한 움직임 vs 실제 ─────────────
def emove_card(d) -> str:
    """다가오는 발표: 카드마다 '옵션이 보는 하루 움직임 ±%'와 그만큼의 주가 범위.
    발표 결과: 예상 폭(회색 막대)과 실제 움직임(색 막대)을 0에서 시작하는 같은 눈금으로 나란히 비교."""
    em = d.get("emove") or {}
    up, done = em.get("up") or [], em.get("done") or []
    names = {r["t"]: r.get("n") or "" for r in d.get("uni_rows", [])}
    if not up and not done:
        return ('<div class="card"><h2>옵션이 예상한 실적 움직임</h2><p class="empty">앞으로 7일 안에 실적을 발표하는 큰 회사의 옵션 자료가 아직 없어요. 다음 브리핑 때 채워져요.</p></div>')
    money = lambda v: f"${v:,.0f}" if v >= 100 else f"${v:,.2f}"  # noqa: E731

    tiles = []
    for x in up[:12]:
        lo, hi = x["spot"] * (1 - x["em"] / 100), x["spot"] * (1 + x["em"] / 100)
        last = x.get("last_rx")
        cmp = ""
        if last is not None:
            mm = max(x["em"], abs(last), 1)
            cmp = (f'<div class="em2-cmp"><div><span>이번 예상</span><i class="g" style="width:{x["em"] / mm * 100:.0f}%"></i><b>±{x["em"]:.1f}%</b></div>'
                   f'<div><span>지난번 실제</span><i class="{"u" if last >= 0 else "d"}" style="width:{abs(last) / mm * 100:.0f}%"></i><b class="{_cls(last)}">{_sg(last)}</b></div></div>')
        tiles.append(f'<div class="em2-t" data-go-stock="{e(x["t"])}"><div class="em2-h"><div><b>{e(x["t"])}</b><span>{e(names.get(x["t"], "")[:22])}</span></div>'
                     f'<span class="em2-d">{e(_md(x["d"]))} {e(x.get("when") or "")}</span></div>'
                     f'<div class="em2-big">±{x["em"]:.1f}<small>%</small></div>'
                     f'<div class="em2-rng"><span>{money(lo)}</span><i></i><b>{money(x["spot"])}</b><i></i><span>{money(hi)}</span></div>'
                     f'{cmp}</div>')

    res = ""
    if done:
        big = sum(1 for x in done if abs(x["rx"]) > x["em"])
        M = max([max(x["em"], abs(x["rx"])) for x in done] + [1])
        rows = []
        for x in done[:16]:
            out = abs(x["rx"]) > x["em"]
            verdict = (f'<span class="em2-v out">예상보다 크게</span>' if out else '<span class="em2-v in">예상 안</span>')
            rows.append(f'<div class="em2-r" data-go-stock="{e(x["t"])}"><div class="em2-n"><b>{e(x["t"])}</b><span>{e(_md(x["d"]))}</span>'
                        f'<em class="em2-vm {"out" if out else "in"}">{"예상보다 크게" if out else "예상 안"}</em></div>'
                        f'<div class="em2-bars"><div><span>예상</span><div class="em2-tr"><i class="g" style="width:{x["em"] / M * 100:.1f}%"></i></div><b>±{x["em"]:.1f}%</b></div>'
                        f'<div><span>실제</span><div class="em2-tr"><i class="{"u" if x["rx"] >= 0 else "d"}" style="width:{abs(x["rx"]) / M * 100:.1f}%"></i></div>'
                        f'<b class="{_cls(x["rx"])}">{_sg(x["rx"])}</b></div></div>{verdict}</div>')
        res = (f'<h3>발표 결과: 예상 vs 실제</h3><div class="em2-sum"><div class="em2-pie" style="--p:{big / len(done) * 100:.0f}"><b>{big}</b><span>/{len(done)}</span></div>'
               f'<p>최근 발표한 <b>{len(done)}곳</b> 중 <b class="up">{big}곳</b>은 옵션이 예상한 것보다 <b>크게</b> 움직였고, '
               f'<b>{len(done) - big}곳</b>은 예상 안에서 움직였어요.</p></div>'
               f'<div class="em2-rs">{"".join(rows)}</div>')
    return ('<div class="card em2"><h2>옵션이 예상한 실적 움직임 <span>발표 직전 옵션 가격 기준</span></h2>'
            + (f'<h3>다가오는 발표</h3><p class="em2-say">큰 숫자는 옵션 시장이 "발표 뒤 하루에 이 정도는 오르거나 내릴 수 있다"고 보는 폭이고, 그 아래는 주가로 바꾼 범위예요.<span class="em2-sw"> 옆으로 밀면 더 있어요.</span></p><div class="em2-ts">{"".join(tiles)}</div>' if tiles else "")
            + res
            + '<p class="note">옵션 가격에는 "실적 발표 뒤 주가가 얼마나 크게 움직일까"에 대한 시장의 예상이 들어 있어요. 발표 직후 첫 만기의 ATM 콜과 풋 가격을 더한 값(스트래들)을 주가로 나눠 계산했어요. '
              '방향(오를지 내릴지)은 알려 주지 않고 크기만 알려 줘요. 실제 움직임은 발표 다음 거래일 종가 기준이에요. 회사를 누르면 종목 화면이 열려요. '
              '시가총액 100억 달러 이상 회사만, 하루 40곳까지 계산해요. 출처: 야후파이낸스 옵션</p></div>')


# ── 시중 자금과 경기 신호 (macro.money_signals): 금리·달러 그림판(.mb)과 같은 모양 ─────────────
def _liq_svg(liq) -> str:
    """시중 자금 2년 선 (금리 곡선과 같은 모양). 점선은 1년 전 수준."""
    W, H, L, R, T, B = 440, 210, 34, 40, 22, 28
    vs = [x["v"] for x in liq]
    lo, hi = min(vs), max(vs)
    pad = max((hi - lo) * .12, .02)
    lo, hi = lo - pad, hi + pad
    x = lambda i: L + i * (W - L - R) / (len(vs) - 1)  # noqa: E731
    y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)  # noqa: E731
    step = next(s for s in (.05, .1, .2, .5, 1, 2, 5) if (hi - lo) / s <= 5)
    o = [f'<svg class="mb-cv lq" viewBox="0 0 {W} {H}" role="img" aria-label="시중 자금 {vs[0]:.2f}조 달러에서 {vs[-1]:.2f}조 달러로">']
    g = (int(lo / step) + 1) * step
    while g < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 6}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g:.{2 if step < .1 else 1}f}</text>')
        g += step
    seen = set()
    for i, r in enumerate(liq):
        ym = r["d"][:7]
        if ym[5:] in ("01", "07") and ym not in seen:
            seen.add(ym)
            if 2 < i and x(i) < W - R - 14:
                o.append(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" class="gt">{ym[:4]}.{int(ym[5:])}</text>')
    line = "M" + "L".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vs))
    if len(vs) > 60:
        o.append(f'<path d="M{L},{y(vs[-53]):.1f}H{W - R}" class="c-m"/>')
    o.append(f'<path d="{line}" class="c-n"/>')
    for i, r in enumerate(liq):
        o.append(f'<rect x="{x(i) - 2.5:.1f}" y="{T}" width="5" height="{H - T - B}" fill="transparent" data-tip="{r["d"][:4]}년 {e(_md(r["d"]))}&#10;시중 자금 {r["v"]:.2f}조 달러"/>')
    o.append(f'<circle cx="{x(len(vs) - 1):.1f}" cy="{y(vs[-1]):.1f}" r="4.5" class="dt"/><text x="{x(len(vs) - 1) + 8:.1f}" y="{y(vs[-1]) + 4:.1f}" class="vt">{vs[-1]:.2f}</text></svg>')
    leg = '<span><i class="c-n"></i>시중 자금 (조 달러)</span>' + ('<span><i class="c-m"></i>1년 전 수준</span>' if len(vs) > 60 else "")
    return f'<div class="mb-leg">{leg}</div>' + "".join(o)


def _dial(v, lo, hi, mark, txt, on, ends) -> str:
    """반원 게이지 (오늘 시장의 공포·탐욕과 같은 모양). mark: 기준이 되는 값에 눈금 하나."""
    import math
    pos = lambda a: (min(max(a, lo), hi) - lo) / (hi - lo)  # noqa: E731
    a = math.pi * (1 - pos(mark))
    c, s = math.cos(a), math.sin(a)
    return (f'<div class="gz"><svg viewBox="0 0 130 74" role="img" aria-label="{txt}"><path d="M10 65A55 55 0 0 1 120 65" fill="none" stroke="var(--track)" stroke-width="12" stroke-linecap="round"/>'
            f'<path d="M10 65A55 55 0 0 1 120 65" fill="none" stroke="var(--{"up" if on else "accent"})" stroke-width="12" stroke-linecap="round" stroke-dasharray="{max(pos(v) * 172.79, .1):.1f} 400"/>'
            f'<line x1="{65 + 46 * c:.1f}" y1="{65 - 46 * s:.1f}" x2="{65 + 64 * c:.1f}" y2="{65 - 64 * s:.1f}" stroke="var(--ink)" stroke-width="2.5"/>'
            f'<text x="65" y="62" text-anchor="middle" font-size="25" font-weight="800" fill="var(--ink)">{txt}</text></svg><div class="g-s"><span>{ends[0]}</span><span>{ends[1]}</span></div></div>')


def signals_card(d, none_or_fail) -> str:
    s = d.get("signals") or {}
    liq = s.get("liq") or []
    if not liq:
        return f'<div class="card"><h2>시중 자금과 경기 신호</h2>{none_or_fail(d, "시중 자금과 경기 신호", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'
    now = liq[-1]

    def pill(n, lab):
        if len(liq) <= n:
            return ""
        c = (now["v"] - liq[-1 - n]["v"]) * 10000  # 억 달러
        flat = abs(c) < 300
        amt = f'{abs(c) / 10000:.2f}조' if abs(c) >= 10000 else f'{abs(c):,.0f}억'
        return f'<span class="mb-sp2">{lab}보다 <b class="{"" if flat else _cls(c)}">{"비슷" if flat else ("▲" if c > 0 else "▼") + amt + " 달러"}</b></span>'
    cards = ""
    for k, name, sub, mul, fmt in (("a", "연준 자산", "늘면 돈이 풀려요", 1, "{:.2f}조"), ("t", "재무부 통장", "늘면 돈이 줄어요", 1, "{:.2f}조"), ("r", "역레포", "늘면 돈이 줄어요", 10000, "{:,.0f}억")):
        vs = [x[k] * mul for x in liq]
        if k == "r" and max(vs[-53:]) >= 10000:
            vs, fmt = [v / 10000 for v in vs], "{:.2f}조"
        per = ""
        for p, lab, n in (("q", "3달", 14), ("y", "1년", 53)):
            sub_v = vs[-n:]
            c = sub_v[-1] - sub_v[0]
            t = fmt.format(abs(c))
            zero = not any(ch in "123456789" for ch in t)
            per += f'<div class="mb-p" data-p="{p}"><em class="{"flat" if zero else _cls(c)}">{"그대로" if zero else ("▲" if c > 0 else "▼") + t} <span class="mini">{lab}</span></em>{_area(sub_v, fmt)}</div>'
        cards += f'<div class="mb-c"><span class="mb-n">{name}</span><b>{fmt.format(vs[-1])} <small>달러</small></b>{per}<span class="sg-s">{sub}</span></div>'
    js = "const c=this.closest('.mb');c.dataset.per=event.target.dataset.per;this.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===event.target))"
    seg = '<button data-per="q" aria-pressed="true">3달</button><button data-per="y" aria-pressed="false">1년</button>'
    sig = ""
    if s.get("sahm"):
        q = s["sahm"][-1]
        on = q["v"] >= .5
        sig += (f'<div class="sg">{_dial(q["v"], -.2, 1, .5, f"""{q["v"]:.2f}""", on, ("안정", "침체"))}<div><span class="mb-n">경기 침체 신호 · {int(q["d"][5:7])}월</span><b class="{"up" if on else ""}">{"켜졌어요" if on else "꺼져 있어요"}</b>'
                '<p>눈금(0.5)에 닿으면 켜져요. 실업률이 1년 중 가장 낮을 때보다 얼마나 올랐는지 보는 삼의 법칙이에요.</p></div></div>')
    if s.get("nfci"):
        q = s["nfci"][-1]
        on = q["v"] > .1
        lab = "돈 빌리기 쉬워요" if q["v"] < -.1 else "돈 빌리기 어려워요" if on else "평균 수준이에요"
        sig += (f'<div class="sg">{_dial(q["v"], -1, 1, 0, f"""{q["v"]:+.2f}""", on, ("느슨", "빡빡"))}<div><span class="mb-n">금융 여건 · {_md(q["d"])}</span><b class="{"up" if on else ""}">{lab}</b>'
                '<p>눈금(0)이 평균이에요. 왼쪽이면 돈이 잘 돌고, 오른쪽이면 시장이 긴장한 상태예요.</p></div></div>')
    return (f'<section class="card mb sgc" data-per="q"><div class="ch"><h2>시중 자금과 경기 신호</h2></div><div class="mb-g"><div class="mb-l"><h3>시중에 도는 돈 <span class="mini">{_md(now["d"])} 기준 · FRED</span></h3>{_liq_svg(liq)}'
            f'<div class="mb-sps">{pill(13, "3달 전")}{pill(52, "1년 전")}</div></div>'
            f'<div class="mb-r"><div class="mb-rh"><h3>무엇이 움직였나</h3><div class="seg mb-seg" onclick="if(event.target.dataset.per){{{js}}}">{seg}</div></div><div class="mb-cs sg-cs">{cards}</div>{f"""<div class="sg-2">{sig}</div>""" if sig else ""}</div></div>'
            '<p class="note">시중 자금 = 연준 자산 − 재무부 통장 − 역레포. 흔히 쓰는 간단한 계산법이고 공식 지표는 아니에요. 늘면 주식에 도움이 된다고 보는 사람이 많지만 늘 같이 움직이지는 않아요. '
            '출처: FRED (연준 이사회, 뉴욕 연은, 시카고 연은 NFCI, Claudia Sahm). 시중 자금은 매주, 경기 침체 신호는 매달 고용보고서 뒤에 바뀌어요.</p></section>')


# ── 미국 개미 관심 종목 (reddit.py): 서학개미 데일리(.sx)와 같은 모양 ─────────────
def panel_reddit(d, none_or_fail) -> str:
    from .etf import leverage
    from .render_html import SEC_COL
    x = d.get("reddit") or {}
    if not x:
        return f'<div class="card"><h2>미국 개미 관심 종목</h2>{none_or_fail(d, "미국 개미", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'

    def who(r):
        lv = leverage(r["ko"])
        col = "#3b5bb5" if lv.startswith("-") else "#b23a48" if lv else SEC_COL.get(r.get("s"), "#8a93a3")
        tag = '<span class="sx-tag bear">인버스</span>' if lv.startswith("-") else '<span class="sx-tag bull">레버리지</span>' if lv else ""
        if r["st"] >= 2:
            tag += f'<span class="sx-tag st">{r["st"]}일째</span>'
        tk = f'<button class="sx-tk" data-stock="{e(r["t"])}">{e(r["t"])}</button>' if r["in"] else f'<b class="sx-tk">{e(r["t"])}</b>'
        return f'<div class="sx-who"><i class="sx-av" style="background:{col}">{e(r["t"][:2])}</i><div class="sx-nm"><div>{tk}{tag}</div><span>{e(r["ko"])}</span></div></div>'

    def chg(r):
        if r["p"] is None:
            return '<span class="rd-new">새로 등장</span>'
        c = r["m"] - r["p"]
        return f'<span class="{_cls(c)}">{"▲" if c > 0 else "▼"}{abs(c):,}</span>' if c else "그대로"

    mx = max(r["m"] for r in x["top"])

    def row(r, i, val, small, w=None):
        bar = f'<div class="sx-split rd-b"><i style="width:{w:.1f}%"></i></div>' if w is not None else ""
        return f'<div class="sx-r"><span class="sx-n">{i}</span>{who(r)}<div class="sx-v"><b>{val}</b>{bar}<small>{small}</small></div></div>'

    def two(rows, heads=None):
        h = (len(rows) + 1) // 2
        hd = lambda i: f'<div class="sx-h"><span class="dot rd-d"></span>{heads[i]}</div>' if heads else ""  # noqa: E731
        return f'<div class="sx-2"><div>{hd(0)}{"".join(rows[:h])}</div><div>{hd(1) if rows[h:] else ""}{"".join(rows[h:])}</div></div>'

    top = two([row(r, r["r"], f'{r["m"]:,}번', chg(r), r["m"] / mx * 100) for r in x["top"]], ("1위부터", "11위부터"))
    hot = two([row(r, i + 1, f'<span class="up">+{r["m"] - r["p"]:,}번</span>', f'{r["p"]:,} → {r["m"]:,}번') for i, r in enumerate(x["hot"])]) if x["hot"] else '<p class="empty">하루 전보다 크게 늘어난 종목이 없어요.</p>'

    def kr(r):
        a = f'<span class="up">순매수 {r["wk"]}위</span>' if r["wk"] else f'<span class="down">순매도 {r["sell"]}위</span>' if r["sell"] else f'보유 {r["hold"]}위'
        return a, f'미국 언급 {r["r"]}위' + (f' · 보유 {r["hold"]}위' if r["hold"] and (r["wk"] or r["sell"]) else "")
    both = two([row(r, i + 1, *kr(r)) for i, r in enumerate(x["both"])]) if x["both"] else (
        f'<p class="empty">{"지금은 겹치는 종목이 없어요." if x["has_kr"] else "서학개미 자료가 없어서 비교하지 못했어요."}</p>')
    cut = f'흔한 단어와 글자가 같아서 순위에서 뺀 것: {e(", ".join(x["cut"]))}. ' if x.get("cut") else ""
    t1, h1 = x["top"][0], x["hot"][0] if x["hot"] else None
    ch = (x["sum"] / x["psum"] - 1) * 100 if x["psum"] else None
    stale = '<p class="sx-stale">새 자료를 받지 못해 지난번 결과를 보여 줘요.</p>' if x["stale"] else ""
    k = lambda a, b, c: f'<div class="sx-k"><span>{a}</span><b>{b}</b><em>{c}</em></div>'  # noqa: E731
    hero = (f'<section class="sx-hero"><div class="sx-ht"><div><span class="sx-eye">US RETAIL BUZZ</span><h2>미국 개미 관심 종목</h2></div><span class="sx-date">{_md(x["d"])}</span></div>{stale}<div class="sx-ks">'
            + k("가장 많이 언급", e(t1["t"]), f'24시간 {t1["m"]:,}번')
            + (k("가장 많이 늘어난 종목", e(h1["t"]), f'+{h1["m"] - h1["p"]:,}번') if h1 else k("가장 많이 늘어난 종목", "없음", "크게 늘어난 종목이 없어요"))
            + k("전체 언급량", f"{ch:+.0f}%" if ch is not None else "-", "하루 전 대비")
            + k("서학개미와 겹침", f'{x["nboth"]}개' if x["has_kr"] else "-", "언급 상위 50종목 중") + '</div></section>')
    seg = "".join(f'<button data-sx="{a}" aria-pressed="{str(a == "t").lower()}">{b}</button>' for a, b in (("t", "많이 언급"), ("u", "급증"), ("k", "서학개미도 관심")))
    js = "this.closest('.sx-card').querySelectorAll('[data-sx]').forEach(b=>b.setAttribute('aria-pressed',b===event.target));this.closest('.sx-card').querySelectorAll('[data-sxp]').forEach(p=>p.hidden=p.dataset.sxp!==event.target.dataset.sx)"
    return (hero + f'<section class="card sx-card"><div class="sx-ct"><div class="seg sx-seg" onclick="if(event.target.dataset.sx){{{js}}}">{seg}</div><span>레딧에서 최근 24시간 · ▲▼는 하루 전 대비</span></div>'
            f'<div data-sxp="t">{top}</div>'
            f'<div data-sxp="u" hidden><p class="sx-sub">하루 전보다 1.5배 이상 언급된 종목이에요.</p>{hot}</div>'
            f'<div data-sxp="k" hidden><p class="sx-sub">미국 개미가 많이 말하고, 서학개미도 1주 동안 많이 사고팔았거나 많이 들고 있는 종목이에요. <button class="lk" onclick="openTab(\'seohak\',true)">서학개미 보기 ›</button></p>{both}</div></section>'
            '<div class="card"><p class="note">출처: <a href="https://apewisdom.io" target="_blank" rel="noopener">ApeWisdom</a> (레딧의 여러 주식 게시판에서 티커가 나온 횟수). 좋다는 글과 나쁘다는 글을 가리지 않고 세요. '
            f'{cut}주말과 휴일에는 글이 줄어요. "N일째"는 브리핑이 나온 날마다 이어서 10위 안에 든 횟수예요. 많이 언급됐다는 뜻이지 매수 추천이 아니에요.</p></div>')


CSS_EXTRA = """
/* 시중 자금과 경기 신호 · 미국 개미 (2026-12-27): .mb(금리·달러)와 .sx(서학개미) 모양을 같이 씀 */
.mb-c .mb-d{font-size:12px;color:var(--ink2)}.mb-c .mb-d b,.mb-dy b{font-size:inherit;letter-spacing:0;font-weight:700}.mb-d b.up,.mb-dy b.up{color:var(--up-text)}.mb-d b.down,.mb-dy b.down{color:var(--down-text)}.mb-dy{margin-top:8px;align-items:center}
.mb-cs.sg-cs{grid-template-columns:repeat(3,minmax(0,1fr))}.sg-cs .mb-c{padding-bottom:9px}.sg-cs .mb-c>b small{font-size:12px;font-weight:500;color:var(--ink2)}.sg-s{font-size:11.5px;color:var(--ink2);margin-top:5px}
.sg-2{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin-top:8px}.sg{background:var(--sunk);border-radius:12px;padding:14px 16px;display:grid;grid-template-columns:132px minmax(0,1fr);gap:18px;align-items:center}.sg svg{width:100%;display:block}.sg .gz .g-s{margin-top:2px}.sg b{display:block;font-size:17px;letter-spacing:-.02em}.sg p{margin:4px 0 0;font-size:12.5px;line-height:1.5;color:var(--ink2);word-break:keep-all}
@media (max-width:520px){.sg-cs{gap:6px}.sg-cs .mb-c{padding:9px 8px}.sg-cs .mb-c>b{font-size:15px}.sg-cs .mb-c>b small,.sg-cs .mb-hl{display:none}.sg-s{font-size:11px}.sg{grid-template-columns:104px minmax(0,1fr);gap:14px;padding:12px}}
.rd-b{background:var(--track)}.rd-b i{background:#6b78b8;border-radius:2px}.sx-h .rd-d{background:#6b78b8}.sx-v small .up{color:var(--up-text);font-weight:700}.sx-v small .down{color:var(--down-text);font-weight:700}.rd-new{color:#8a6d1f;font-weight:700}
/* 연준 인사 발언 (2026-12-25): 흰 바탕에 남색 #16233f · 금색 #c39a4b, 금리 방향은 빨강·회색·파랑 */
.fs{padding:0 32px 24px;border-top:4px solid #16233f;border-radius:6px 6px 18px 18px;color:#16233f}
.fs-top{display:flex;justify-content:space-between;align-items:flex-end;gap:20px 40px;flex-wrap:wrap;padding:26px 0 22px}
.fs-ti span{font-size:11.5px;font-weight:700;letter-spacing:.2em;color:#a07c35}.fs-ti h2{font-size:27px;letter-spacing:-.03em;margin:4px 0 0}
.fs-fa{display:flex}.fs-fa>div{display:flex;flex-direction:column;padding:0 26px;border-left:1px solid #dfe4ec}.fs-fa>div:first-child{border:0;padding-left:0}.fs-fa>div:last-child{padding-right:0}
.fs-fa span{font-size:12.5px;color:var(--ink2)}.fs-fa b{font-size:23px;line-height:1.4;letter-spacing:-.02em;white-space:nowrap}.fs-fa small{font-size:14px;color:var(--ink2)}.fs-fa em{font-style:normal;font-size:12.5px;color:#8f6d2a;font-weight:600}
.fs-g{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:24px 48px;border-top:1px solid #16233f;padding-top:20px}.fs-g.one{grid-template-columns:minmax(0,1fr)}
.fs h3{margin:0 0 14px;font-size:15.5px}.fs-g h3{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap}.fs-g h3 span{font-size:12.5px;font-weight:500;color:var(--ink2)}
.fs-hl{margin:0;font-size:25px;font-weight:800;letter-spacing:-.04em;line-height:1.35}.fs-sub{margin:4px 0 16px;font-size:14.5px;color:var(--ink2);word-break:keep-all}
.fs-bar{display:flex;gap:3px;height:8px;margin-bottom:4px}.fs-bar i{border-radius:1px}.fs-bar .up{background:#cf3347}.fs-bar .wait{background:#8794a8}.fs-bar .down{background:#2f66cc}
.fs-ln{display:grid;grid-template-columns:96px minmax(0,1fr);gap:12px;align-items:center;padding:15px 0;border-bottom:1px solid #edf0f5}.fs-ln.down{border:0}
.fs-lh{display:flex;align-items:baseline;gap:7px}.fs-lh b{font-size:30px;line-height:1;letter-spacing:-.03em}.fs-lh span{font-size:13px;font-weight:600;white-space:nowrap}.up .fs-lh{color:#c4263b}.wait .fs-lh{color:#5d6a7f}.down .fs-lh{color:#2459b8}
.fs-ps{display:flex;flex-wrap:wrap;gap:6px 18px}.fs-ps span{font-size:12.5px;color:var(--ink2);white-space:nowrap}.fs-ps span b{font-size:14.5px;color:#16233f;margin-right:5px}.fs-ps em{font-style:normal;font-size:13px;color:var(--ink2)}
.fs-ps .v::before,.fs-l li.v .fs-w b::after,.fs-n.v b::after{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#c39a4b;vertical-align:2px}.fs-ps .v::before{margin-right:6px}.fs-l li.v .fs-w b::after,.fs-n.v b::after{margin-left:6px}
.fs-dp{display:block;width:100%;max-width:560px}.fs-dp circle{fill:#16233f}.fs-dp .gl{stroke:#e9edf3}.fs-dp .gt{font-size:11px;fill:var(--ink2)}.fs-dp .yt{font-size:12px;fill:#16233f;font-weight:600}.fs-dp .md{stroke:#c39a4b;stroke-width:2}.fs-dp .now{fill:#f3ecdd}
.fs-lg{display:flex;gap:16px;font-size:12px;color:var(--ink2);margin:4px 0 0}.fs-lg span{display:inline-flex;align-items:center;gap:6px}.fs-lg .gd{width:7px;height:7px;border-radius:50%;background:#c39a4b}.fs-lg .md{width:16px;height:2px;background:#c39a4b}.fs-lg .now{width:16px;height:9px;border-radius:2px;background:#eadfc6}
.fs-h{display:flex;justify-content:space-between;align-items:center;margin-top:26px;padding-top:20px;border-top:1px solid #16233f;gap:10px;flex-wrap:wrap}.fs-h h3{margin:0}.fs-seg{margin:0}.fs .fs-seg button[aria-pressed=true]{background:#16233f}
.fs-h h3 span{font-size:12.5px;font-weight:500;color:var(--ink2);margin-left:4px}.fs-h+.empty{margin:0;padding:10px 0 0}
.fs-l{list-style:none;margin:0;padding:0}.fs-l li{display:grid;grid-template-columns:180px minmax(0,1fr);gap:20px;padding:17px 0;border-bottom:1px solid #edf0f5}
.fs-w b{display:block;font-size:15px}.fs-w span{font-size:12.5px;color:var(--ink2)}.fs-l p{margin:0;font-size:16px;font-weight:500;line-height:1.6;word-break:keep-all}
.fs-m{display:flex;flex-wrap:wrap;gap:4px 10px;margin-top:6px;font-size:12.5px;color:var(--ink2);align-items:center}.fs-m a{color:#8f6d2a}
.fs-s{font-weight:700;border-radius:4px;padding:0 7px;background:#eef1f5;color:#5d6a7f}.fs-s.up{background:#fdecee;color:#c4263b}.fs-s.down{background:#e8effc;color:#2459b8}
.fs:not([data-all]) .fs-l .x,.fs[data-f=board] .fs-l .bank,.fs[data-f=bank] .fs-l .board,.fs[data-f=v] .fs-l li:not(.v),.fs[data-all] .fs-more{display:none}
.fs-more{display:block;width:100%;margin-top:16px;border:1px solid var(--line);border-radius:12px;background:none;padding:11px;font-weight:700;font-size:14px;cursor:pointer}
.fs-nx{margin-top:22px}.fs-nx h3{margin:0 0 8px}.fs-nx .empty{margin:0;padding:0}.fs-ns{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.fs-n{border:1px solid var(--line);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;min-width:0}.fs-n span{font-size:12.5px;font-weight:700;color:#8f6d2a}.fs-n b{font-size:15px}.fs-n em{font-style:normal;font-size:12.5px;color:var(--ink2);word-break:keep-all}
@media (max-width:1000px){.fs-ns{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:760px){.fs{padding:0 18px 18px}.fs-g{grid-template-columns:minmax(0,1fr)}.fs-hl{font-size:22px}.fs-fa{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 0;width:100%}.fs-fa>div{padding:0 0 0 16px}.fs-fa>div:nth-child(odd){border:0;padding-left:0}.fs-fa b{font-size:20px}
.fs-l li{grid-template-columns:minmax(0,1fr);gap:6px}.fs-w b{display:inline;margin-right:6px}.fs-seg{display:flex;width:100%}.fs-seg button{flex:1;padding:8px 2px;white-space:nowrap;font-size:13.5px}}
/* 주간 리포트 (2026-12-20) */
.wk-hero{background:linear-gradient(135deg,#101828 0%,#1d2939 60%,#243b53 100%);color:#fff;border-radius:20px;padding:22px 22px 18px;margin:12px 0;box-shadow:0 10px 30px rgba(16,24,40,.18)}
.wk-hero h2{margin:4px 0 0;font-size:24px;font-weight:800;letter-spacing:-.02em;color:#fff}
.wk-say{margin:10px 0 0;font-size:15px;color:#d9e2ec;font-weight:600}
.wk-ts{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:1px;margin-top:16px;background:rgba(255,255,255,.12);border-radius:14px;overflow:hidden}
.wk-t{background:#16202f;padding:12px 14px 8px;display:flex;flex-direction:column;gap:1px;min-width:0}
.wk-tn{font-size:12px;color:#9fb3c8}.wk-t>b{font-size:22px;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.wk-t>b.up{color:#ff8a97}.wk-t>b.down{color:#7fa8ff}.wk-t em{font-style:normal;font-size:11.5px;color:#bcccdc}
.wk-db{width:100%;max-width:220px;margin-top:8px}.wk-db .wk-ax{stroke:rgba(255,255,255,.3)}.wk-db rect.u{fill:#ff6b7c}.wk-db rect.d{fill:#6d9bff}.wk-db .wk-dl{font-size:11px;fill:#9fb3c8;font-weight:600}.wk-db .wk-dv{font-size:10.5px;fill:#e6edf5;font-weight:700}
@media (max-width:760px){.wk-ts{grid-template-columns:repeat(2,minmax(0,1fr))}.wk-t:first-child{grid-column:1/-1}.wk-hero{padding:18px 16px 14px}.wk-hero h2{font-size:21px}}
.wk-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:0 14px}
@media (min-width:1000px){.wk-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.wk-grid .card h2 span,.wk-next h2 span,.em h2 span{font-size:12.5px;font-weight:600;color:var(--ink2);margin-left:6px}
.wk-grid h3,.em h3{font-size:13.5px;margin:14px 0 6px;color:var(--ink2)}
.wk-hb{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 62px;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--line)}
.wk-hb[data-go-stock]{cursor:pointer}.wk-hb:last-child{border-bottom:0}
.wk-hn{min-width:0;display:flex;flex-direction:column}.wk-hn b{font-size:14px}.wk-hn span{font-size:11.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wk-ht{height:8px;background:var(--track);border-radius:4px;overflow:hidden}.wk-ht i{display:block;height:100%;border-radius:4px}.wk-ht i.u{background:var(--up)}.wk-ht i.d{background:var(--down)}
.wk-hv{text-align:right;font-variant-numeric:tabular-nums}
.wk-ratio{display:flex;align-items:center;gap:10px;font-size:13px;margin:2px 0 4px}.wk-rb{flex:1;height:10px;border-radius:5px;background:var(--down);overflow:hidden}.wk-rb i{display:block;height:100%;background:var(--up)}
.wk-mcs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.wk-mc{background:var(--sunk);border-radius:12px;padding:10px 12px;display:flex;flex-direction:column;gap:2px;min-width:0}
.wk-mc span{font-size:12px;color:var(--ink2)}.wk-mc b{font-size:17px;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.wk-mc em{font-style:normal;font-weight:700;font-size:13px}
.wk-mc em.flat{color:var(--ink2)}
@media (max-width:520px){.wk-mcs{grid-template-columns:repeat(2,minmax(0,1fr))}}
.wk-mv{margin:6px 0 16px}.wk-mh{display:flex;justify-content:space-between;font-size:13.5px;margin-bottom:8px}.wk-mh b{font-size:16px}
.wk-mt{position:relative;height:8px;border-radius:4px;background:linear-gradient(90deg,#1f5fd1,#e2e6ec 50%,#d7263d)}
.wk-mt i{position:absolute;top:50%;transform:translate(-50%,-50%);border-radius:50%}
.wk-m0{width:12px;height:12px;background:#fff;border:2px solid #5b6576}.wk-m1{width:16px;height:16px;background:#141a24;border:3px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.3)}
.wk-ma{height:4px!important;border-radius:2px!important;transform:translateY(-50%)!important;background:rgba(20,26,36,.45)}
.wk-ml{margin-top:6px}
.wk-week{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}
@media (max-width:760px){.wk-week{grid-template-columns:minmax(0,1fr)}}
.wk-day{background:var(--sunk);border-radius:12px;padding:10px;min-width:0}
.wk-dh{font-size:13px;color:var(--ink2);margin-bottom:8px}.wk-dh b{font-size:16px;color:var(--ink)}
.wk-ev{background:var(--surface);border-radius:9px;padding:7px 9px;margin-bottom:6px;font-size:13px;font-weight:600;line-height:1.35;border-left:3px solid var(--line)}
.wk-ev span{display:block;font-size:10.5px;font-weight:700;color:var(--ink2);letter-spacing:.04em}.wk-ev em{display:block;font-style:normal;font-weight:500;font-size:11.5px;color:var(--ink2)}
.wk-ev.hi{border-left-color:var(--up)}.wk-ev.fed{border-left-color:#0b7a70}.wk-ev.holiday{border-left-color:#9aa3b2}
.wk-earn{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin-top:4px}.wk-earn>.mini:first-child{width:100%}
.wk-tk{border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:3px 9px;font-size:12.5px;font-weight:700;cursor:pointer;color:var(--ink)}
/* 금리·달러 그림판 */
.mb-g{display:grid;grid-template-columns:minmax(0,1fr);gap:18px}
@media (min-width:1000px){.home .mbc{grid-column:1/-1}.mb-g{grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:28px}.mb-g.one{grid-template-columns:minmax(0,1fr)}}
.mb h3{font-size:14.5px;margin:0 0 8px}.mb h3 .mini{font-weight:500;margin-left:6px}
.mb-cv{display:block;width:100%}.mb-cv .gl{stroke:var(--line)}.mb-cv .gt{font-size:12px;fill:var(--ink2)}.mb-cv .vt{font-size:12.5px;font-weight:700;fill:var(--ink)}
.mb-cv path{fill:none;stroke-linejoin:round;stroke-linecap:round}.mb-cv .c-n{stroke:var(--accent);stroke-width:3}.mb-cv .c-m{stroke:#8a93a3;stroke-width:1.8;stroke-dasharray:5 4}.mb-cv .c-y{stroke:#c9d0db;stroke-width:1.8}
@media (min-width:1000px){.mb-cv .gt{font-size:9.5px}.mb-cv .vt{font-size:10px}}
.mb-cv .dt{fill:var(--accent);stroke:var(--surface);stroke-width:2}
.mb-leg{display:flex;gap:14px;font-size:12.5px;color:var(--ink2);margin-bottom:2px}.mb-leg span{display:inline-flex;align-items:center;gap:6px}.mb-leg i{width:16px;height:3px;border-radius:2px;display:inline-block}
.mb-leg i.c-n{background:var(--accent)}.mb-leg i.c-m{background:#8a93a3}.mb-leg i.c-y{background:#c9d0db}
.mb-sps{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.mb-sp2{font-size:12.5px;background:var(--sunk);border-radius:999px;padding:4px 10px}.mb-sp2.inv{background:var(--down-soft);color:var(--down-text)}
.mb-rh{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}.mb-rh h3{margin:0}.mb-seg{margin:0}.mb-seg button{padding:5px 12px}
.mb-cs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px}
@media (max-width:520px){.mb-cs{grid-template-columns:repeat(2,minmax(0,1fr))}}
.mb-c{background:var(--sunk);border-radius:12px;padding:10px 12px 6px;min-width:0;display:flex;flex-direction:column}
.mb-n{font-size:12px;color:var(--ink2)}.mb-c>b{font-size:17px;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mb-p{display:none}.mb[data-per=m] .mb-p[data-p=m],.mb[data-per=q] .mb-p[data-p=q],.mb[data-per=y] .mb-p[data-p=y]{display:block}
.mb-p em{font-style:normal;font-weight:700;font-size:12.5px}.mb-p em.flat{color:var(--ink2)}
.mb-sp{display:block;width:100%;height:auto;margin-top:6px;overflow:visible}.mb-sp .ln{fill:none;stroke-width:2;stroke-linejoin:round}.mb-sp .bs{stroke:#b9c1cd;stroke-dasharray:3 3}.mb-sp .pt{stroke:#fff;stroke-width:2}.mb-sp.u .pt{fill:var(--up)}.mb-sp.d .pt{fill:var(--down)}
.mb-hl{display:flex;flex-wrap:wrap;justify-content:space-between;gap:0 8px;font-size:11px;color:var(--ink2);margin-top:3px;font-variant-numeric:tabular-nums}
.mb-sp.u .ln{stroke:var(--up)}.mb-sp.d .ln{stroke:var(--down)}.mb-sp.u .ar{fill:var(--up-soft)}.mb-sp.d .ar{fill:var(--down-soft)}
/* 실적 예상 변동폭 (카드 + 막대 비교) */
.em2 h2 span{font-size:12.5px;font-weight:600;color:var(--ink2);margin-left:6px}.em2 h3{font-size:14px;margin:16px 0 8px;color:var(--ink2)}
.em2-ts{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.em2-t{background:var(--sunk);border-radius:14px;padding:14px;cursor:pointer;display:flex;flex-direction:column;min-width:0}
.em2-t:hover{box-shadow:0 0 0 2px var(--accent-soft)}
.em2-h{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}.em2-h>div{display:flex;flex-direction:column;min-width:0}
.em2-h b{font-size:16px}.em2-h>div span{font-size:11.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.em2-d{font-size:11.5px;font-weight:700;background:var(--surface);border-radius:999px;padding:3px 9px;white-space:nowrap;color:var(--ink2)}
.em2-big{font-size:30px;font-weight:800;letter-spacing:-.03em;margin:8px 0 2px;color:var(--ink)}.em2-big small{font-size:17px;margin-left:1px}
.em2-rng{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--ink2);font-variant-numeric:tabular-nums}
.em2-rng i{flex:1;height:6px;border-radius:3px;background:linear-gradient(90deg,var(--down-soft),#d6dce5)}.em2-rng i:last-of-type{background:linear-gradient(90deg,#d6dce5,var(--up-soft))}
.em2-rng b{color:var(--ink);font-size:12.5px}
.em2-say{font-size:12.5px;color:var(--ink2);margin:-2px 0 10px}.em2-sw{display:none}
.em2-cmp{margin-top:10px;padding-top:10px;border-top:1px solid var(--line);display:flex;flex-direction:column;gap:6px}
.em2-cmp>div{display:grid;grid-template-columns:62px minmax(0,1fr) 58px;align-items:center;gap:8px;font-size:12px}.em2-cmp span{color:var(--ink2)}
.em2-cmp i{display:block;height:8px;border-radius:4px}.em2-cmp b{text-align:right;font-variant-numeric:tabular-nums}
.em2 i.g{background:#b9c1cd}.em2 i.u{background:var(--up)}.em2 i.d{background:var(--down)}
.em2-sum{display:flex;align-items:center;gap:14px;background:var(--sunk);border-radius:14px;padding:12px 14px;margin-bottom:6px}.em2-sum p{margin:0;font-size:14px;line-height:1.5}
.em2-pie{flex:none;width:62px;height:62px;border-radius:50%;background:conic-gradient(var(--up) calc(var(--p)*1%),#d6dce5 0);display:flex;align-items:center;justify-content:center;position:relative}
.em2-pie::before{content:"";position:absolute;inset:8px;border-radius:50%;background:var(--sunk)}.em2-pie b,.em2-pie span{position:relative;font-weight:800}.em2-pie b{font-size:18px}.em2-pie span{font-size:12px;color:var(--ink2)}
.em2-rs{display:grid;grid-template-columns:minmax(0,1fr);column-gap:28px}@media (min-width:1000px){.em2-rs{grid-template-columns:1fr 1fr}}
.em2-r{display:grid;grid-template-columns:64px minmax(0,1fr) 86px;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line);cursor:pointer}
.em2-n{display:flex;flex-direction:column}.em2-n b{font-size:14.5px}.em2-n span{font-size:11.5px;color:var(--ink2)}
.em2-bars{display:flex;flex-direction:column;gap:5px}.em2-bars>div{display:grid;grid-template-columns:28px minmax(0,1fr) 56px;align-items:center;gap:6px;font-size:12px}
.em2-bars span{color:var(--ink2)}.em2-bars b{text-align:right;font-variant-numeric:tabular-nums}
.em2-tr{height:10px;background:var(--track);border-radius:5px;overflow:hidden}.em2-tr i{display:block;height:100%;border-radius:5px}
.em2-v{font-size:11.5px;font-weight:700;border-radius:999px;padding:4px 8px;text-align:center;white-space:nowrap}
.em2-v.out{background:#141a24;color:#fff}.em2-v.in{background:var(--sunk);color:var(--ink2)}
@media (max-width:640px){.em2-ts{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:10px;margin:0 -16px;padding:0 16px 6px;scrollbar-width:none}.em2-t{flex:0 0 78%;scroll-snap-align:start}.em2-sw{display:inline}}
.em2-n span{white-space:nowrap}.em2-vm{display:none}
@media (max-width:520px){.em2-r{grid-template-columns:76px minmax(0,1fr)}.em2-v{display:none}.em2-vm{display:inline-block;font-style:normal;font-size:10.5px;font-weight:700;border-radius:999px;padding:2px 7px;margin-top:4px;width:max-content}
.em2-vm.out{background:#141a24;color:#fff}.em2-vm.in{background:var(--sunk);color:var(--ink2)}}
"""
