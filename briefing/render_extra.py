"""2026-12-20 추가 화면: 주간 리포트(panel_weekly), 금리·달러 그림판(macro_board), 실적 예상 변동폭(emove_card).
render_html.py가 불러 씀. 모양은 아래 CSS_EXTRA."""
import html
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
        left = (f'<div class="mb-l"><h3>미국 국채 금리 곡선 <span class="mini">{e(_md(cv.get("asof")))} 기준 · FRED</span></h3>{_curve_svg(cv)}'
                f'<div class="mb-sps">{"".join(msgs)}</div>'
                '<p class="note">왼쪽은 짧은 만기, 오른쪽은 긴 만기 금리예요. 보통은 오른쪽이 더 높아요(오른쪽 위로 올라가는 모양). '
                '짧은 만기가 더 높으면 "역전"이라고 하고, 예전에는 경기 침체 신호로 자주 쓰였어요. 짧은 만기는 연준 금리 기대를, 긴 만기는 경기·물가·재정 걱정을 담아요.'
                + ("" if full else " (오늘은 FRED 곡선 자료를 못 받아 2·10·30년만 보여요.)") + "</p></div>")
    cards = []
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
        cards.append(f'<div class="mb-c"><span class="mb-n">{e(n)}</span><b>{fmt.format(cs[-1])}</b>{"".join(per)}</div>')
    seg = "".join(f'<button data-per="{k}" aria-pressed="{str(k == "q").lower()}">{lab}</button>' for k, lab, _ in PERS)
    js = "const c=this.closest('.mb');c.dataset.per=event.target.dataset.per;this.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===event.target))"
    right = (f'<div class="mb-r"><div class="mb-rh"><h3>달러·원자재·비트코인</h3><div class="seg mb-seg" onclick="if(event.target.dataset.per){{{js}}}">{seg}</div></div>'
             f'<div class="mb-cs">{"".join(cards)}</div><p class="note">빨강은 그 기간에 오른 것, 파랑은 내린 것이에요. 점선은 기간 첫날 값, 점은 마지막 값이에요. 금리는 bp(0.01%p) 단위예요.</p></div>') if cards else ""
    return (f'<section class="card mb mbc" data-per="q"><div class="ch"><h2>금리·달러 한눈에</h2></div>'
            f'<div class="mb-g{" one" if not (left and right) else ""}">{left}{right}</div></section>')


# ── 실적: 옵션이 예상한 움직임 vs 실제 ─────────────
def emove_card(d) -> str:
    em = d.get("emove") or {}
    up, done = em.get("up") or [], em.get("done") or []
    names = {r["t"]: r.get("n") or "" for r in d.get("uni_rows", [])}
    if not up and not done:
        return ('<div class="card"><h2>옵션이 예상한 실적 움직임</h2><p class="empty">앞으로 7일 안에 실적을 발표하는 큰 회사의 옵션 자료가 아직 없어요. 다음 브리핑 때 채워져요.</p></div>')
    X = max([x["em"] for x in up + done] + [abs(x.get("rx") or 0) for x in done] + [abs(x.get("last_rx") or 0) for x in up] + [5])
    X = min(X * 1.1, 35)
    pos = lambda v: 50 + max(-X, min(X, v)) / X * 50  # noqa: E731
    gs = 5 if X <= 16 else 10
    ticks = [k * gs for k in range(1, int(X // gs) + 1)]
    grid = "".join(f'<i class="em-gl" style="left:{pos(v):.1f}%"></i><i class="em-gl" style="left:{pos(-v):.1f}%"></i>' for v in ticks)

    def track(x, rx=None, ghost=None):
        band = f'<i class="em-b" style="left:{pos(-x["em"]):.1f}%;width:{x["em"] / X * 100:.1f}%"></i>'
        dot = ""
        if rx is not None:
            out = abs(rx) > x["em"]
            dot = f'<i class="em-d {"u" if rx >= 0 else "d"}{" out" if out else ""}" style="left:{pos(rx):.1f}%"></i>'
        gh = f'<i class="em-g" style="left:{pos(ghost):.1f}%" title="지난번 실제 {_sg(ghost)}"></i>' if ghost is not None else ""
        return f'<div class="em-t">{grid}<i class="em-0"></i>{band}{gh}{dot}</div>'

    def name(x):
        return (f'<div class="em-n"><b>{e(x["t"])}</b><span>{e(names.get(x["t"], "")[:20])}</span></div>')

    up_rows = "".join(
        f'<div class="em-r" data-go-stock="{e(x["t"])}">{name(x)}<span class="em-w mini">{e(_md(x["d"]))}<br>{e(x.get("when") or "")}</span>{track(x, ghost=x.get("last_rx"))}'
        f'<div class="em-v"><b>±{x["em"]:.1f}%</b>' + (f'<span class="mini">지난번 {_sg(x["last_rx"])}</span>' if x.get("last_rx") is not None else "") + "</div></div>"
        for x in up[:20])
    sm = ""
    if done:
        big = sum(1 for x in done if abs(x["rx"]) > x["em"])
        sm = (f'<div class="em-sum"><div><b>{len(done)}곳</b> 중 <b class="up">{big}곳</b>이 옵션 예상보다 크게, '
              f'<b class="down">{len(done) - big}곳</b>은 예상 안에서 움직였어요.</div>'
              f'<div class="em-sb"><i style="width:{big / len(done) * 100:.1f}%"></i></div></div>')
    done_rows = "".join(
        f'<div class="em-r" data-go-stock="{e(x["t"])}">{name(x)}<span class="em-w mini">{e(_md(x["d"]))}</span>{track(x, rx=x["rx"])}'
        f'<div class="em-v"><b class="{_cls(x["rx"])}">{_sg(x["rx"])}</b><span class="mini">예상 ±{x["em"]:.1f}%</span></div></div>'
        for x in done[:20])
    labs = "".join(f'<span style="left:{pos(v):.1f}%">{"+" if v > 0 else "−" if v < 0 else ""}{abs(v)}%</span>' for v in [-t for t in ticks[::-1]] + [0] + ticks)
    axis = f'<div class="em-ax mini"><span></span><span class="em-w"></span><div class="em-axl">{labs}</div><span></span></div>'
    leg = ('<div class="em-leg mini"><span><i class="em-lb"></i>옵션이 예상한 폭</span><span><i class="em-lg"></i>지난번 실제</span>'
           '<span><i class="em-ld"></i>이번 실제</span><span><i class="em-lo"></i>예상 밖으로 나감</span></div>')
    return ('<div class="card em"><h2>옵션이 예상한 실적 움직임 <span>발표 직전 옵션 가격 기준</span></h2>' + leg
            + (f'<h3>다가오는 발표</h3>{axis}{up_rows}' if up_rows else "")
            + (f'<h3>발표 결과: 예상 vs 실제</h3>{sm}{axis}{done_rows}' if done_rows else "")
            + '<p class="note">회색 띠는 옵션 시장이 "발표 뒤 이 정도는 움직일 수 있다"고 본 폭이에요. 발표 직후 첫 만기의 ATM 콜과 풋 가격을 더한 값(스트래들)을 주가로 나눠 계산했어요. '
              '속이 빈 점은 지난번 발표 때 실제로 움직인 폭, 색 점은 이번 발표 다음 날 실제 움직임이에요. 테두리가 굵은 점은 띠 밖으로 나간 경우(옵션이 움직임을 작게 봤던 것)예요. '
              '시가총액 100억 달러 이상 회사만, 하루 40곳까지 계산해요. 출처: 야후파이낸스 옵션</p></div>')


CSS_EXTRA = """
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
/* 실적 예상 변동폭 */
.em-r{display:grid;grid-template-columns:minmax(0,150px) 64px minmax(0,1fr) 92px;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--line);cursor:pointer}
.em-n{display:flex;flex-direction:column;min-width:0}.em-n b{font-size:14px}.em-n span{font-size:11.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.em-w{line-height:1.3}
.em-t{position:relative;height:26px}.em-t i{position:absolute;top:50%;transform:translateY(-50%)}
.em-0{left:50%;width:2px;height:26px;background:#c3cad6;margin-left:-1px}
.em-b{height:14px;border-radius:7px;background:linear-gradient(90deg,#dfe4ec,#eef1f5 50%,#dfe4ec);border:1px solid #cfd6e0}
.em-g{width:10px;height:10px;border-radius:50%;border:2px solid #5b6576;background:var(--surface);margin-left:-5px}
.em-d{width:12px;height:12px;border-radius:50%;margin-left:-6px;border:2px solid var(--surface)}.em-d.u{background:var(--up)}.em-d.d{background:var(--down)}
.em-d.out{width:14px;height:14px;margin-left:-7px;border:3px solid #141a24}
.em-v{text-align:right;display:flex;flex-direction:column;white-space:nowrap}.em-v b{font-variant-numeric:tabular-nums}
.em-ax{display:grid;grid-template-columns:minmax(0,150px) 64px minmax(0,1fr) 92px;gap:10px;margin-top:4px}.em-axl{position:relative;height:16px}.em-axl span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.em-gl{width:1px;height:26px;background:#eef1f5}
.em-leg{display:flex;flex-wrap:wrap;gap:6px 14px;margin:-2px 0 4px}.em-leg span{display:inline-flex;align-items:center;gap:6px}.em-leg i{display:inline-block;border-radius:50%}
.em-lb{width:22px;height:9px;border-radius:5px!important;background:#e6eaf0;border:1px solid #cfd6e0}.em-lg{width:9px;height:9px;border:2px solid #5b6576}.em-ld{width:10px;height:10px;background:var(--up)}.em-lo{width:10px;height:10px;background:var(--up);border:3px solid #141a24}
.em-sum{font-size:14px;margin:4px 0 10px}.em-sb{height:8px;border-radius:4px;background:var(--track);overflow:hidden;margin-top:6px}.em-sb i{display:block;height:100%;background:#141a24}
@media (max-width:640px){.em-r,.em-ax{grid-template-columns:52px minmax(0,1fr) 86px;gap:8px}.em-w{display:none}.em-n span{display:none}}
"""
