"""2026-12-30 추가 카드: 금리 인상·인하 확률(fedwatch_card), 미국 증시 PER(valuation_card), 공포·탐욕 7가지(fg_parts),
물가·고용(econ2_card), 지표마다 무엇이 올랐나(releases_card), 실질금리(real_card). 모양은 금리·달러 그림판(.mb)을 같이 쓰고, 더한 것만 아래 CSS_MACRO."""
from datetime import date

from .render_extra import _area, _cls, _md, e

PER_JS = ("const c=this.closest('.mb');c.dataset.per=event.target.dataset.per;"
          "this.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===event.target))")


def _ym(s, year=False):
    return f"{s[:4]}년 {int(s[5:7])}월" if year else f"{int(s[5:7])}월"


def _is(word) -> str:
    """받침에 맞춰 '이에요/예요'. 괄호 안은 빼고 봄."""
    c = word.split(" (")[0][-1]
    return "이에요" if "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 else "예요"


def _pc(v):
    """확률 글자. 0도 100도 아닌데 반올림으로 그렇게 보이는 것을 막음."""
    return "0%" if v <= 0 else "1% 미만" if v < .01 else "99% 초과" if .99 < v < 1 else f"{v * 100:.0f}%"


# ── 금리 인상·인하 확률 ─────────────────────────
def _path_svg(meets, now) -> str:
    """회의마다 시장이 예상하는 금리 (계단 선). 옅은 띠는 지금 기준금리 범위."""
    W, H, L, R, T, B = 440, 220, 34, 16, 26, 30
    lo_b, hi_b = now["rate"]
    vs = [now["effr"]] + [m["e"] for m in meets]
    lo, hi = min(vs + [lo_b]) - .12, max(vs + [hi_b]) + .16
    n = len(vs)
    x = lambda i: L + 24 + i * (W - L - R - 48) / max(n - 1, 1)  # noqa: E731
    y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)  # noqa: E731
    o = [f'<svg class="mb-cv" viewBox="0 0 {W} {H}" role="img" aria-label="시장이 예상하는 기준금리: 지금 {vs[0]:.2f}%, {_md(meets[-1]["d"])} 회의 뒤 {vs[-1]:.2f}%">',
         f'<rect x="{L}" y="{y(hi_b):.1f}" width="{W - L - R}" height="{y(lo_b) - y(hi_b):.1f}" class="mr-bd"/>']
    g = (int(lo / .25) + 1) * .25
    while g < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 6}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g:.2f}</text>')
        g += .25
    d = f"M{x(0):.1f},{y(vs[0]):.1f}" + "".join(f"H{x(i):.1f}V{y(v):.1f}" for i, v in enumerate(vs) if i)
    o.append(f'<path d="{d}" class="c-n"/>')
    labs = ["지금"] + [f'{int(m["d"][5:7])}월' for m in meets]
    for i, v in enumerate(vs):
        tip = "지금 실효 기준금리" if not i else _md(meets[i - 1]["d"]) + " 회의 뒤 예상"
        o.append(f'<g data-tip="{tip} {v:.2f}%"><circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="14" fill="transparent"/><circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="4.5" class="dt"/></g>'
                 f'<text x="{x(i):.1f}" y="{y(v) - 10:.1f}" text-anchor="middle" class="vt">{v:.2f}</text><text x="{x(i):.1f}" y="{H - 9}" text-anchor="middle" class="gt">{labs[i]}</text>')
    return "".join(o) + "</svg>"


def fedwatch_card(d, none_or_fail) -> str:
    fw = d.get("fedwatch") or {}
    ms = fw.get("meets") or []
    if not ms:
        return f'<div class="card"><h2>금리 인상·인하 확률</h2>{none_or_fail(d, "금리 확률", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'
    m0, (lo, hi) = ms[0], fw["rate"]
    names = (("down", "내린다", 0), ("wait", "그대로", 1), ("up", "올린다", 2))
    k0, lab0, i0 = max(names, key=lambda x: m0["step"][x[2]])
    ago = fw.get("ago") or {}
    bars = ""
    for k, lab, i in names:
        v = m0["step"][i]
        was = " · ".join(f'<span style="white-space:nowrap">{t} {_pc(ago[a][i])}</span>' for a, t in (("w", "1주 전"), ("m", "1달 전")) if a in ago)
        bars += (f'<div class="mr-p {k}"><span class="mr-pl"><b>{lab}</b><small>{was}</small></span><span class="mr-pt"><i style="width:{v * 100:.1f}%"></i></span><b class="mr-pv">{_pc(v)}</b></div>')
    rows = ""
    for m in ms:
        k, p = max(m["dist"].items(), key=lambda kv: kv[1])
        k = int(k)
        up, same, dn = (sum(v for a, v in m["dist"].items() if f(int(a))) for f in (lambda a: a > 0, lambda a: a == 0, lambda a: a < 0))
        rows += (f'<tr><td><b>{_md(m["d"])}</b>{"<small>점도표</small>" if m["sep"] else ""}</td><td class="r"><b>{lo + k * .25:.2f}~{hi + k * .25:.2f}%</b><small>{_pc(p)}</small></td>'
                 f'<td class="mr-st" data-tip="{_md(m["d"])} 회의 뒤 금리가&#10;지금보다 높을 확률 {_pc(up)}&#10;지금과 같을 확률 {_pc(same)}&#10;지금보다 낮을 확률 {_pc(dn)}">'
                 f'<span><i class="down" style="flex:{dn:.4f}"></i><i class="wait" style="flex:{same:.4f}"></i><i class="up" style="flex:{up:.4f}"></i></span></td></tr>')
    left_n = (date.fromisoformat(m0["d"]) - date.fromisoformat(fw["asof"])).days
    return (f'<section class="card mb mr"><div class="ch"><h2>금리 인상·인하 확률</h2><span class="mini">{_md(fw["asof"])} 선물 가격 기준</span></div>'
            f'<p class="mr-say">다음 회의({_md(m0["d"])}, {left_n}일 뒤)에서 금리를 <b class="{k0}">{"그대로 둘" if k0 == "wait" else "내릴" if k0 == "down" else "올릴"} 확률이 {_pc(m0["step"][i0])}</b>예요.</p>'
            f'<div class="mb-g"><div class="mb-l"><h3>다음 회의, 시장은 어떻게 보나</h3>{bars}<h3 style="margin-top:20px">회의마다 예상하는 금리 <span class="mini">옅은 띠는 지금 기준금리</span></h3>{_path_svg(ms, fw)}</div>'
            f'<div class="mb-r"><h3>회의별로 가장 가능성 높은 금리</h3><table class="tbl mr-t"><tr><th>회의</th><th class="r">금리 · 확률</th><th>지금보다</th></tr>{rows}</table>'
            '<p class="mr-lg"><span><i class="down"></i>낮음</span><span><i class="wait"></i>같음</span><span><i class="up"></i>높음</span></p></div></div>'
            '<p class="note">금리 선물 가격에 담긴 시장의 예상을 직접 계산한 값이에요. CME FedWatch와 같은 방식이지만 마감 가격을 써서 숫자가 몇 %p 다를 수 있어요. '
            '먼 회의일수록 자주 바뀌고, 예상이 틀리는 일도 많아요. 0.25%p씩 움직인다고 보고 계산했어요. 출처: 야후파이낸스(30일 연방기금금리 선물), FRED</p></section>')


# ── 미국 증시가 비싼가 ─────────────────────────
def _cape_svg(line, avg) -> str:
    W, H, L, R, T, B = 440, 220, 28, 44, 20, 26
    mon = lambda s: int(s[:4]) * 12 + int(s[5:7]) - 1  # noqa: E731
    a, b = mon(line[0][0]), mon(line[-1][0])
    hi = max(v for _, v in line) * 1.08
    x = lambda s: L + (mon(s) - a) * (W - L - R) / (b - a)  # noqa: E731
    y = lambda v: T + (hi - v) / hi * (H - T - B)  # noqa: E731
    o = [f'<svg class="mb-cv" viewBox="0 0 {W} {H}" role="img" aria-label="실러 PER {line[0][0][:4]}년부터 지금까지, 지금 {line[-1][1]}배">']
    o += [f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 6}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g}</text>' for g in range(0, int(hi), 10)]
    o += [f'<text x="{x(f"{yy}-01"):.1f}" y="{H - 7}" text-anchor="middle" class="gt">{yy}</text>' for yy in range(1900, int(line[-1][0][:4]) - 5, 25)]
    o.append(f'<path d="M{"L".join(f"{x(s):.1f},{y(v):.1f}" for s, v in line)}" class="c-n" style="stroke-width:2"/><path d="M{L},{y(avg):.1f}H{W - R}" class="c-m"/>'
             f'<text x="{W - R + 6}" y="{y(avg) + 4:.1f}" class="gt">{avg:.0f}</text>')
    for y0, y1, lab in (("1928", "1930", "대공황 직전"), ("1999", "2001", "닷컴 거품")):
        s, v = max((p for p in line if y0 <= p[0][:4] <= y1), key=lambda p: p[1])
        o.append(f'<circle cx="{x(s):.1f}" cy="{y(v):.1f}" r="3.5" class="mr-pk"/><text x="{x(s) - 6:.1f}" y="{y(v) - 7:.1f}" text-anchor="{"middle" if y0 == "1928" else "end"}" class="gt">{lab} {v:.0f}</text>')
    s, v = line[-1]
    o += [f'<rect x="{x(p[0]) - 1.5:.1f}" y="{T}" width="3" height="{H - T - B}" fill="transparent" data-tip="{_ym(p[0], True)}&#10;실러 PER {p[1]:.1f}배"/>' for p in line]
    o.append(f'<circle cx="{x(s):.1f}" cy="{y(v):.1f}" r="4.5" class="dt"/><text x="{x(s) + 8:.1f}" y="{y(v) + 4:.1f}" class="vt">{v:.0f}배</text></svg>')
    return "".join(o)


def valuation_card(d, none_or_fail) -> str:
    v = d.get("valuation") or {}
    if not v:
        return f'<div class="card"><h2>미국 증시, 지금 비싼가?</h2>{none_or_fail(d, "증시 PER", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'

    def tile(k, name, sub):
        s = v[k]
        c = lambda a: min(max((a - 5) / 45 * 100, 0), 100)  # 눈금 5~50배  # noqa: E731
        gap = (s["now"] / s["mid90"] - 1) * 100
        word = "비슷해요" if abs(gap) < 3 else f'{abs(gap):.0f}% {"높아요" if gap > 0 else "낮아요"}'
        return (f'<div class="mr-v"><span class="mb-n">{name}</span><b>{s["now"]:.1f}<small>배</small></b><div class="mr-vb"><i class="mr-av" style="left:{c(s["mid90"]):.1f}%"></i><i class="mr-nw" style="left:{c(s["now"]):.1f}%"></i></div>'
                f'<div class="mr-vl"><span>싸다</span><span>비싸다</span></div><p>1990년 이후 가운데 값 {s["mid90"]:.1f}배보다 <b>{word}</b>. {s["from"][:4]}년부터 {"가장 비싼 때예요" if s["pct"] >= 100 else f"""지금보다 쌌던 달이 {s["pct"]}%예요"""}.</p><p class="mini">{sub}</p></div>')
    c = v["cape"]["pct"]
    say = "역사적으로 아주 비싼 편" if c >= 90 else "비싼 편" if c >= 70 else "보통" if c >= 30 else "싼 편"
    return (f'<section class="card mb mr"><div class="ch"><h2>미국 증시, 지금 비싼가?</h2><span class="mini">S&amp;P500 {v["spx"]:,.0f} 기준</span></div>'
            f'<p class="mr-say">실러 PER로 보면 <b>{say}</b>이에요.</p>'
            f'<div class="mb-g"><div class="mb-l"><h3>실러 PER, {v["cape"]["from"][:4]}년부터</h3><div class="mb-leg"><span><i class="c-n"></i>실러 PER (배)</span><span><i class="c-m"></i>전체 평균 {v["cape"]["avg"]:.0f}배</span></div>{_cape_svg(v["line"], v["cape"]["avg"])}</div>'
            f'<div class="mb-r"><div class="mr-vs">{tile("cape", "실러 PER", "최근 10년 평균 이익으로 계산해요. 한두 해 이익이 출렁여도 덜 흔들려요.")}'
            f'{tile("per", "PER", f"""{_ym(v["eps"][0], True)}까지 1년 동안 실제로 번 이익으로 계산해요.""")}</div><p class="mr-lg"><span><i class="mr-av"></i>1990년 이후 가운데 값</span><span><i class="mr-nw"></i>지금</span></p></div></div>'
            '<p class="note">비싸다고 바로 떨어지는 것은 아니에요. 비싼 상태가 몇 년씩 이어진 적도 많아서, 사고파는 때를 맞히는 데 쓰기는 어려워요. 다만 비쌀 때 산 뒤 10년 수익률은 낮은 편이었어요. '
            '이익 자료가 몇 달 늦게 나와서, 새 실적이 반영되면 숫자가 조금 바뀔 수 있어요. 다른 사이트의 PER은 이익을 세는 방법이 달라 더 낮게 나오기도 해요. 출처: 로버트 실러 교수 공개 자료(datasets/s-and-p-500), 야후파이낸스(지수)</p></section>')


# ── 공포·탐욕 7가지 ─────────────────────────
FG = {"market_momentum_sp500": ("주가 흐름", "S&P500이 125일 평균보다 위인지"), "stock_price_strength": ("신고가 종목", "52주 최고가와 최저가를 새로 쓴 종목 수"),
      "stock_price_breadth": ("거래의 폭", "오르는 종목과 내리는 종목의 거래량"), "put_call_options": ("풋/콜 옵션", "하락에 거는 옵션이 얼마나 많은지"),
      "market_volatility_vix": ("변동성 (VIX)", "VIX가 50일 평균보다 높은지"), "junk_bond_demand": ("위험한 채권", "투기등급 채권에도 돈이 몰리는지"),
      "safe_haven_demand": ("안전 자산", "주식과 국채 중 어디가 더 올랐는지")}


def fg_parts(d) -> str:
    fg = d.get("fg") or {}
    ps = [p for p in fg.get("parts") or [] if p["k"] in FG]
    if not ps:
        return ""
    ps.sort(key=lambda p: p["score"])
    col = lambda s: "down" if s < 45 else "up" if s > 55 else "wait"  # noqa: E731
    fear, greed = [p for p in ps if p["score"] < 45], [p for p in ps if p["score"] > 55]
    say = f'7가지 중 <b class="down">공포 {len(fear)}개</b>, <b class="up">탐욕 {len(greed)}개</b>예요.' if len(ps) == 7 else f'공포 {len(fear)}개, 탐욕 {len(greed)}개예요.'
    if fear and fg["score"] < 50:
        w = FG[ps[0]["k"]][0]
        say += f' 점수를 가장 끌어내린 것은 <b>{e(w)}</b>{_is(w)}.'
    elif greed:
        w = FG[ps[-1]["k"]][0]
        say += f' 점수를 가장 끌어올린 것은 <b>{e(w)}</b>{_is(w)}.'
    rows = "".join(f'<div class="mr-f {col(p["score"])}"><span><b>{e(FG[p["k"]][0])}</b><small>{e(FG[p["k"]][1])}</small></span><span class="mr-ft"><i style="left:{max(0, min(100, p["score"]))}%"></i></span><span class="mr-fv"><b>{p["score"]}</b><small>{e(p["rating"])}</small></span></div>' for p in ps)
    return (f'<div class="card mr"><h2>왜 {e(fg["rating"])}일까? <span class="mini">공포·탐욕 {fg["score"]}점</span></h2><p class="mr-say">{say}</p>{rows}'
            '<p class="note">CNN이 7가지를 각각 0(공포)~100(탐욕)으로 매기고 똑같은 무게로 평균 내요. 점이 왼쪽이면 겁먹은 쪽, 오른쪽이면 욕심내는 쪽이에요. 출처: CNN Fear &amp; Greed Index</p></div>')


# ── 물가·고용 ─────────────────────────────
def _line_svg(series, unit="%") -> str:
    """월별 선 (첫 번째가 주인공). series: [(이름, 클래스, [(년월, 값)])]"""
    W, H, L, R, T, B = 440, 190, 30, 44, 20, 26
    yms = sorted({ym for *_, s in series for ym, _ in s})
    mon = lambda s: int(s[:4]) * 12 + int(s[5:7]) - 1  # noqa: E731
    a, b = mon(yms[0]), mon(yms[-1])
    vs = [v for *_, s in series for _, v in s]
    lo, hi = min(vs + [2]) - .25, max(vs) + .3
    x = lambda s: L + (mon(s) - a) * (W - L - R) / max(b - a, 1)  # noqa: E731
    y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)  # noqa: E731
    o = [f'<svg class="mb-cv" viewBox="0 0 {W} {H}" role="img" aria-label="{series[0][0]} {series[0][2][-1][1]:.1f}{unit}">']
    step = 1 if hi - lo > 2.5 else .5
    g = (int(lo / step) + 1) * step
    while g < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 6}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g:g}</text>')
        g += step
    o.append(f'<path d="M{L},{y(2):.1f}H{W - R}" class="mr-tg"/>')
    o += [f'<text x="{x(ym):.1f}" y="{H - 7}" text-anchor="middle" class="gt">{ym[2:4]}.{int(ym[5:])}</text>' for ym in yms[::6]]
    for name, cls, s in series[::-1]:
        o.append(f'<path d="M{"L".join(f"{x(k):.1f},{y(v):.1f}" for k, v in s)}" class="{cls}"/>')
    ends = sorted(((y(s[-1][1]), s[-1][1], i) for i, (*_, s) in enumerate(series)))
    for j, (yy, v, i) in enumerate(ends):  # 마지막 값 글자가 겹치지 않게 벌림
        dy = 0 if len(ends) < 2 or abs(ends[0][0] - ends[-1][0]) > 14 else (-7 if j == 0 else 7)
        o.append((f'<circle cx="{x(series[i][2][-1][0]):.1f}" cy="{yy:.1f}" r="4.5" class="dt"/>' if i == 0 else "") + f'<text x="{W - R + 8}" y="{yy + 4 + dy:.1f}" class="{"vt" if i == 0 else "gt"}">{v:.1f}</text>')
    maps = [dict(s) for *_, s in series]
    for ym in yms:
        tip = "&#10;".join(f"{n} {m[ym]:.1f}{unit}" for (n, *_), m in zip(series, maps) if ym in m)
        o.append(f'<rect x="{x(ym) - 7:.1f}" y="{T}" width="14" height="{H - T - B}" fill="transparent" data-tip="{_ym(ym, True)}&#10;{tip}"/>')
    return "".join(o) + "</svg>"


def _jobs_svg(jobs) -> str:
    """월별 일자리 변화 막대 (천 명 → 만 명)."""
    W, H, L, R, T, B = 440, 190, 30, 8, 22, 26
    vs = [v / 10 for _, v in jobs]
    hi, lo = max(vs + [5]), min(vs + [0])
    pad = (hi - lo) * .12
    hi, lo = hi + pad, lo - (pad if lo < 0 else 0)
    y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)  # noqa: E731
    bw = (W - L - R) / len(vs)
    step = next(s for s in (5, 10, 20, 50, 100, 200) if (hi - lo) / s <= 5)
    o = [f'<svg class="mb-cv" viewBox="0 0 {W} {H}" role="img" aria-label="비농업 일자리 {vs[-1]:+.1f}만 명">']
    g = int(lo / step) * step
    while g < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="gl"/><text x="{L - 6}" y="{y(g) + 4:.1f}" text-anchor="end" class="gt">{g:g}</text>')
        g += step
    for i, ((ym, _), v) in enumerate(zip(jobs, vs)):
        x0, last = L + i * bw, i == len(vs) - 1
        o.append(f'<g data-tip="{_ym(ym, True)}&#10;일자리 {v:+.1f}만 명"><rect x="{x0:.1f}" y="{T}" width="{bw:.1f}" height="{H - T - B}" fill="transparent"/>'
                 f'<rect x="{x0 + bw * .16:.1f}" y="{min(y(v), y(0)):.1f}" width="{bw * .68:.1f}" height="{max(abs(y(v) - y(0)), 1.5):.1f}" rx="2" class="mr-jb{" n" if v < 0 else ""}{" l" if last else ""}"/></g>')
        if last:
            o.append(f'<text x="{W - R}" y="{(y(v) - 6) if v >= 0 else (y(v) + 14):.1f}" text-anchor="end" class="vt">{v:+.1f}만</text>')
        if i % 6 == 0:
            o.append(f'<text x="{x0 + bw / 2:.1f}" y="{H - 7}" text-anchor="middle" class="gt">{ym[2:4]}.{int(ym[5:])}</text>')
    return "".join(o) + "</svg>"


def _rest(rest) -> str:
    """기준금리·실업수당처럼 다른 카드에 없는 지표 칸. rest: [(이름 HTML, FRED 줄)]"""
    def val(r, k):
        v = r.get(k)
        if v is None:
            return "-"
        return f"{v / 10000:.1f}만 건" if r.get("id") == "ICSA" else f"{v:+.2f}%p" if r.get("id") == "T10Y2Y" else f"{v:.2f}%"
    return "".join(f'<div class="mr-k"><span>{n}</span><b>{val(r, "value")}</b><em>직전 {val(r, "prev")} · {_md(str(r["date"]))}</em></div>' for n, r in rest)


def econ2_card(d, none_or_fail, rest=()) -> str:
    s = d.get("econ2") or {}
    cpi = s.get("cpi") or []
    if not cpi:
        return f'<div class="card mr"><h2>물가와 고용</h2>{none_or_fail(d, "물가·고용", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}{f"""<div class="mr-ks two">{_rest(rest)}</div>""" if rest else ""}</div>'
    ym, now = cpi[-1]
    core = s.get("core") or []
    series = [("전체 물가", "c-n", cpi)] + ([("근원 물가 (식품·에너지 빼고)", "c-m", core)] if core else [])
    items, bars = s.get("items") or [], ""
    if items:
        lo, hi = min(0, *(x["v"] for x in items)), max(now, *(x["v"] for x in items), .5)
        pos = lambda v: (v - lo) / (hi - lo) * 100  # noqa: E731
        for x in items:
            a, b = sorted((pos(0), pos(x["v"])))
            bars += (f'<div class="mr-c"><span><b>{e(x["n"])}</b><small>{e(x["s"])}</small></span><span class="mr-ct"><i class="{"up" if round(x["v"], 1) > round(now, 1) else "down" if x["v"] < 0 else ""}" style="left:{a:.1f}%;width:{max(b - a, .6):.1f}%"></i><u style="left:{pos(now):.1f}%"></u></span><b>{x["v"]:+.1f}%</b></div>')
    top = [x for x in items if round(x["v"], 1) > round(now, 1)]
    say = f'물가는 1년 전보다 <b class="up">{now:.1f}%</b> 올랐어요.' + (f' {_ym(cpi[-2][0])}에는 {cpi[-2][1]:.1f}%였어요.' if len(cpi) > 1 else "") + (f' 평균보다 더 오른 것은 {", ".join(e(x["n"]) for x in top[:3])}{_is(top[:3][-1]["n"])}.' if top else "")
    jobs, un, wage = s.get("jobs") or [], s.get("un") or [], s.get("wage") or []
    facts = ""
    if jobs:
        j3 = sum(v for _, v in jobs[-3:]) / len(jobs[-3:]) / 10
        facts += f'<div class="mr-k"><span>일자리 ({_ym(jobs[-1][0])})</span><b>{jobs[-1][1] / 10:+.1f}만 명</b><em>최근 3번 평균 {j3:+.1f}만</em></div>'
    if un:
        facts += f'<div class="mr-k"><span>실업률 ({_ym(un[-1][0])})</span><b>{un[-1][1]:.1f}%</b><em>{f"직전 {un[-2][1]:.1f}%" if len(un) > 1 else ""}</em></div>'
    if wage:
        facts += f'<div class="mr-k"><span>시급 상승률 ({_ym(wage[-1][0])})</span><b>{wage[-1][1]:.1f}%</b><em>{"물가보다 빨라요" if wage[-1][0] == ym and wage[-1][1] > now else "물가보다 느려요" if wage[-1][0] == ym and wage[-1][1] < now else "1년 전 대비"}</em></div>'
    right = (f'<h3>매달 늘어난 일자리 <span class="mini">만 명 · 비농업</span></h3>{_jobs_svg(jobs)}<div class="mr-ks">{facts}</div>' if jobs else '<h3>고용</h3><p class="empty">고용 자료를 받지 못했어요. 다음 실행 때 다시 받아요.</p>')
    right += f'<h3 style="margin-top:18px">{"기준금리와 실업수당" if len(rest) <= 2 else "기준금리와 그 밖의 지표"}</h3>' + (f'<div class="mr-ks two">{_rest(rest)}</div>' if rest else none_or_fail(d, "FRED 지표", "자료가 없어요."))
    return (f'<section class="card mb mr"><div class="ch"><h2>물가와 고용</h2><span class="mini">{_ym(ym, True)} CPI</span></div><p class="mr-say">{say}</p>'
            f'<div class="mb-g"><div class="mb-l"><h3>물가 상승률 <span class="mini">1년 전 대비</span></h3><div class="mb-leg">{"".join(f"""<span><i class="{c}"></i>{n}</span>""" for n, c, _ in series)}<span><i class="mr-tg"></i>2%</span></div>{_line_svg(series)}'
            + (f'<h3 style="margin-top:18px">무엇이 올랐나 <span class="mini">세로선은 전체 물가 {now:.1f}%</span></h3>{bars}' if bars else "") + f'</div><div class="mb-r">{right}</div></div>'
            '<p class="note">주거비가 CPI에서 차지하는 비중이 약 3분의 1로 가장 커요. 그래서 같은 폭으로 올라도 전체 물가를 더 많이 움직여요. 여섯 항목은 큰 것만 고른 것이고, 전체를 다 더한 것은 아니에요. '
            '연준의 목표 2%는 CPI가 아니라 PCE 물가 기준이에요. 일자리 숫자는 뒤에 두 번 고쳐서 나와요. 2025년 10월처럼 발표가 없던 달은 비워 뒀어요. 실업수당은 한 주 동안 새로 신청한 건수로, 갑자기 늘면 일자리가 식는다는 신호예요. 출처: FRED (미국 노동통계국·노동부, 뉴욕 연은)</p></section>')


# ── 경제지표 속 보기 (releases.py): 지표마다 무엇이 늘고 줄었나 ─────────────────────────
def _josa(word, a, b):
    """받침이 있으면 a, 없으면 b (은/는, 이/가)."""
    c = word[-1]
    return a if "가" <= c <= "힣" and (ord(c) - 0xAC00) % 28 else b


def _rl_txt(k, v, sign=True) -> str:
    if abs(v) < {"jobs": 0.5, "gdp": 0.005}.get(k, 0.05):  # "+0.0"이나 "-0.0" 대신
        return {"jobs": "0만", "gdp": "0.00%p"}.get(k, "0.0%")
    if k == "jobs":  # 천 명 → 만 명
        return f"{v / 10:+.1f}만" if sign else f"{abs(v) / 10:.1f}만 명"
    if k == "gdp":
        return f"{v:+.2f}%p" if sign else f"{abs(v):.2f}%p"
    return f"{v:+.1f}%" if sign else f"{abs(v):.1f}%"


def _rl_period(k, ym) -> str:
    return f"{(int(ym[5:7]) + 2) // 3}분기" if k == "gdp" else _ym(ym)


def _rl_say(x) -> str:
    k, v, when = x["k"], x["v"], _rl_period(x["k"], x["ym"])
    cls = _cls(v, 0.05)
    if k == "jobs":
        flat = abs(v) < 5
        s = f"{when} 일자리는 전달과 <b>거의 같았어요</b>." if flat else f'{when} 일자리는 <b class="{cls}">{_rl_txt(k, v, False)} {"늘었어요" if v > 0 else "줄었어요"}</b>.'
    elif k == "gdp":
        s = f'{when} 미국 경제는 1년 속도로 <b class="{cls}">{abs(v):.1f}% {"컸어요" if v > 0 else "줄었어요" if v < 0 else "그대로였어요"}</b>.'
    else:
        word = x["n"]
        up, dn = ("늘었어요", "줄었어요") if k == "retail" else ("올랐어요", "내렸어요")
        s = f'{when} {word}{_josa(word, "은", "는")} ' + (f"전달과 <b>거의 같았어요</b>." if abs(v) < 0.05 else f'전달보다 <b class="{cls}">{abs(v):.1f}% {up if v > 0 else dn}</b>.')
    if x.get("core") is not None:
        s += f' 식품·에너지를 빼면 {x["core"]:+.1f}%예요.'
    if x.get("yoy") is not None:
        s += f' 1년 전보다는 {x["yoy"]:+.1f}%예요.'
    a, z = x["items"][0], x["items"][-1]
    if k == "gdp":
        s += f' 가장 많이 보탠 것은 <b>{e(a["n"])}</b>' + (f', 가장 많이 깎은 것은 <b>{e(z["n"])}</b>{_is(z["n"])}.' if z["v"] < 0 else f'{_is(a["n"])}.')
    elif a["v"] > 0 > z["v"]:
        up, dn = ("많이 는", "많이 준") if k in ("jobs", "retail") else ("많이 오른", "많이 내린")
        w = "곳" if k in ("jobs", "retail") else "것"
        s += f' 가장 {up} {w}은 <b>{e(a["n"])}</b>, 가장 {dn} {w}은 <b>{e(z["n"])}</b>{_is(z["n"])}.'
    return s


RL_NOTE = {
    "jobs": "직장인 수가 전달보다 얼마나 늘고 줄었는지예요. 업종을 모두 더하면 전체 일자리 변화가 돼요(반올림 때문에 조금 다를 수 있어요). 뒤에 두 번 고쳐서 나와요.",
    "retail": "가게에서 팔린 금액이 전달보다 얼마나 바뀌었는지예요. 물가를 빼지 않은 금액이라, 기름값이 오르면 덜 팔려도 주유소 매출이 늘어요. 큰 업종만 골랐어요.",
    "ppi": "회사끼리 사고파는 가격이에요. 소비자물가(CPI)보다 먼저 움직일 때가 있어요. 건설 등 작은 항목은 뺐어요.",
    "pce": "연준이 목표 2%를 볼 때 쓰는 물가예요. 에너지에는 전기·가스 요금도 들어 있어서 서비스와 조금 겹쳐요.",
    "gdp": "막대는 각 항목이 성장률을 몇 %p 올리고 내렸는지예요. 모두 더하면 전체 성장률이 돼요. 순수출은 수입이 늘면 마이너스가 돼요. 같은 분기 숫자가 뒤에 두 번 고쳐져요.",
}


def releases_card(d, none_or_fail) -> str:
    xs = d.get("releases") or []
    if not xs:
        return f'<div class="card mr"><h2>지표마다 무엇이 올랐나</h2>{none_or_fail(d, "경제지표 속 보기", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'
    today, last, nxt = d.get("market_date") or "", {}, {}
    for v in d.get("events") or []:
        if v.get("type") == "econ":
            if v["d"] <= today:
                last[v["title"]] = max(v["d"], last.get(v["title"], ""))
            else:
                nxt[v["title"]] = min(v["d"], nxt.get(v["title"], "9"))
    # 일주일 안에 발표된 지표가 있으면 그중 가장 새것을 먼저 열어 둠
    first = max(xs, key=lambda x: last.get(x["ev"], ""))["k"]
    seg = "".join(f'<button data-rl="{x["k"]}" aria-pressed="{str(x["k"] == first).lower()}">{e(x["n"])}</button>' for x in xs)
    js = ("const k=event.target.dataset.rl;this.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===event.target));"
          "this.closest('.rl').querySelectorAll('.rl-p').forEach(p=>p.hidden=p.dataset.k!==k)")
    body = ""
    for x in xs:
        k, vs = x["k"], [i["v"] for i in x["items"]]
        lo, hi = min(0, *vs), max(0, *vs)
        w = (hi - lo) or 1
        rows = ""
        for i in x["items"]:
            a, b = sorted(((0 - lo) / w * 100, (i["v"] - lo) / w * 100))
            eps = 0.5 if k == "jobs" else 0.005 if k == "gdp" else 0.05
            was = f'<small>{"전분기" if k == "gdp" else "전달"} {_rl_txt(k, i["p"])}</small>' if i.get("p") is not None else ""
            rows += (f'<div class="mr-c rl-r"><span><b>{e(i["n"])}</b><small>{e(i["s"])}</small></span><span class="mr-ct"><i class="{_cls(i["v"], eps)}" style="left:{min(a, 99.2):.1f}%;width:{max(b - a, .8):.1f}%"></i>'
                     f'<u style="left:{(0 - lo) / w * 100:.1f}%"></u></span><span class="rl-v"><b>{_rl_txt(k, i["v"])}</b>{was}</span></div>')
        when = [f'{_md(last[x["ev"]])} 발표'] if x["ev"] in last else []
        when += [f'다음 발표 {_md(nxt[x["ev"]])}'] if x["ev"] in nxt else []
        miss = f' 이번에는 {x["miss"]}개 항목을 받지 못해서 빠졌어요.' if x.get("miss") else ""
        body += (f'<div class="rl-p" data-k="{k}"{"" if k == first else " hidden"}><p class="mr-say">{_rl_say(x)}</p>'
                 f'<div class="mr-rl">{rows}</div><p class="sub rl-w">{"미국 날짜로 " + " · ".join(when) if when else ""}</p><p class="note">{RL_NOTE[k]}{miss} 출처: FRED ({"미국 상무부" if k in ("retail", "pce", "gdp") else "미국 노동통계국"})</p></div>')
    return (f'<section class="card mr rl"><div class="mb-rh"><h2>지표마다 무엇이 올랐나</h2><div class="seg rl-seg" onclick="if(event.target.dataset.rl){{{js}}}">{seg}</div></div>{body}</section>')


# ── 실질금리와 기대 물가 ─────────────────────────
def real_card(d, none_or_fail) -> str:
    s = d.get("real") or {}
    if not s:
        return f'<div class="card"><h2>실질금리와 기대 물가</h2>{none_or_fail(d, "실질금리", "자료가 아직 없어요. 다음 브리핑 때 채워져요.")}</div>'
    tot = [a + b for a, b in zip(s["real"], s["infl"])]
    cards = ""
    for name, vs, sub in (("10년물 금리", tot, "아래 둘을 더한 값"), ("실질금리", s["real"], "물가를 뺀 진짜 이자"), ("기대 물가", s["infl"], "앞으로 10년 평균 예상")):
        per = ""
        for p, lab, n in (("q", "3달", 63), ("y", "1년", 252)):
            sub_v = vs[-n:]
            c = round((sub_v[-1] - sub_v[0]) * 100)
            per += f'<div class="mb-p" data-p="{p}"><em class="{_cls(c)}">{"그대로" if not c else ("▲" if c > 0 else "▼") + f"{abs(c)}bp"} <span class="mini">{lab}</span></em>{_area(sub_v, "{:.2f}%")}</div>'
        cards += f'<div class="mb-c"><span class="mb-n">{name}</span><b>{vs[-1]:.2f}%</b>{per}<span class="sg-s">{sub}</span></div>'
    n = min(63, len(tot))
    dt, dr, di = (round((v[-1] - v[-n]) * 100) for v in (tot, s["real"], s["infl"]))
    if abs(dt) < 5:
        say = "10년물 금리는 3달 전과 비슷해요."
    else:
        why = "실질금리" if abs(dr) >= abs(di) else "기대 물가"
        say = f'10년물 금리가 3달 동안 <b class="{_cls(dt)}">{abs(dt)}bp {"올랐" if dt > 0 else "내렸"}어요</b>. 주로 <b>{why}</b>가 {"올라서" if dt > 0 else "내려서"}예요.'
    seg = '<button data-per="q" aria-pressed="true">3달</button><button data-per="y" aria-pressed="false">1년</button>'
    return (f'<section class="card mb mr" data-per="q"><div class="mb-rh"><h2>실질금리와 기대 물가</h2><div class="seg mb-seg" onclick="if(event.target.dataset.per){{{PER_JS}}}">{seg}</div></div>'
            f'<p class="mr-say">{say}</p><div class="mb-cs sg-cs">{cards}</div>'
            '<p class="note">10년물 금리는 실질금리와 기대 물가로 나눌 수 있어요. 실질금리가 오르면 먼 미래에 벌 돈의 값어치가 깎여서 성장주와 금에 부담이 되는 편이에요. '
            f'기대 물가가 오르면 시장이 물가를 걱정한다는 뜻이에요. 1bp는 0.01%p예요. {_md(s["d"][-1])} 기준. 출처: FRED (DFII10, T10YIE)</p></section>')


CSS_MACRO = """
/* 금리 확률 · 증시 PER · 공포탐욕 7가지 · 물가와 고용 · 실질금리 (2026-12-30) */
.mr-say{font-size:16px;margin:2px 0 16px;word-break:keep-all}.mr-say b.up{color:var(--up-text)}.mr-say b.down{color:var(--down-text)}
.mr h2 .mini{font-weight:500;margin-left:6px}.mr .note{margin-top:14px}
.mr-p{display:grid;grid-template-columns:118px minmax(0,1fr) 66px;gap:12px;align-items:center;padding:7px 0}.mr-pl b{display:block;font-size:15px}.mr-pl small{display:block;font-size:11px;color:var(--ink2);white-space:nowrap}
.mr-pt{height:22px;background:var(--sunk);border-radius:6px;overflow:hidden}.mr-pt i{display:block;height:100%;border-radius:6px}.mr-pv{text-align:right;font-size:18px;white-space:nowrap}
.mr i.up,.mr .up .mr-pt i{background:var(--up)}.mr i.down,.mr .down .mr-pt i{background:var(--down)}.mr i.wait,.mr .wait .mr-pt i{background:#8794a8}
.mb-cv .mr-bd{fill:var(--accent-soft)}.mb-cv .mr-pk{fill:var(--ink2)}.mb-cv .mr-tg{stroke:var(--ink2);stroke-width:1;stroke-dasharray:2 4}.mb-leg i.mr-tg{height:0;border-top:2px dotted var(--ink2);border-radius:0}
.mr-t{width:100%}.mr-t td{padding:9px 4px;vertical-align:middle}.mr-t small{color:var(--ink2);font-size:11.5px;margin-left:6px}.mr-t td.r{white-space:nowrap}
.mr-st{width:34%}.mr-st span{display:flex;gap:1px;height:12px;border-radius:4px;overflow:hidden}.mr-st i{min-width:0}
.mr-lg{display:flex;gap:14px;font-size:12px;color:var(--ink2);margin:10px 0 0;justify-content:flex-end}.mr-lg span{display:inline-flex;align-items:center;gap:6px}.mr-lg i{width:12px;height:8px;border-radius:2px}
.mr-vs{display:grid;gap:10px}.mr-v{background:var(--sunk);border-radius:12px;padding:14px 16px}.mr-v>b{display:block;font-size:28px;letter-spacing:-.03em;line-height:1.2}.mr-v>b small{font-size:15px;margin-left:2px}.mr-v p{margin:8px 0 0;font-size:13.5px;line-height:1.55;word-break:keep-all}.mr-v p.mini{font-size:12px;margin-top:2px}
.mr-vb{position:relative;height:8px;border-radius:4px;background:linear-gradient(90deg,#b9dcd6,#e7ebf1 45%,#f0b48c);margin-top:12px}.mr-vb i{position:absolute;top:50%;transform:translate(-50%,-50%)}
.mr i.mr-av{width:3px;height:16px;border-radius:2px;background:#8794a8}.mr i.mr-nw{width:14px;height:14px;border-radius:50%;background:var(--ink);border:2px solid var(--surface)}.mr-lg i.mr-nw{width:12px;height:12px}.mr-lg i.mr-av{height:12px}.mr-vl{display:flex;justify-content:space-between;font-size:11px;color:var(--ink2);margin-top:5px}
.mr-f{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr) 58px;gap:14px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}.mr-f b{font-size:14.5px}.mr-f small{display:block;font-size:12px;color:var(--ink2);line-height:1.4;word-break:keep-all}
.mr-ft{position:relative;height:6px;border-radius:3px;background:linear-gradient(90deg,var(--down),#e7ebf1 50%,var(--up))}.mr-ft i{position:absolute;top:50%;width:14px;height:14px;border-radius:50%;transform:translate(-50%,-50%);border:2px solid var(--surface);background:#5b6576}.mr .mr-f.up i{background:var(--up)}.mr .mr-f.down i{background:var(--down)}
.mr-fv{text-align:right}.mr-fv b{font-size:17px}.mr-f.up .mr-fv b{color:var(--up-text)}.mr-f.down .mr-fv b{color:var(--down-text)}
.mr-c{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr) 56px;gap:12px;align-items:center;padding:7px 0}.mr-c>b{text-align:right;font-size:14.5px}.mr-c span b{font-size:14px}.mr-c small{display:block;font-size:11.5px;color:var(--ink2);line-height:1.35;word-break:keep-all}
.mr-ct{position:relative;height:14px;background:var(--sunk);border-radius:4px}.mr-ct i{position:absolute;top:0;bottom:0;border-radius:3px;background:#a9b3c2}.mr-ct u{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink)}
.mr-jb{fill:#a9c9c4}.mr-jb.l{fill:var(--accent)}.mr-jb.n{fill:var(--down)}.mr .mb-cv text{paint-order:stroke;stroke:var(--surface);stroke-width:3px;stroke-linejoin:round}
.mr-ks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:12px}.rl .mb-rh{flex-wrap:wrap;gap:10px 16px;margin-bottom:14px}.rl .rl-seg{margin:0}.rl-seg button{white-space:nowrap}.mr-rl{columns:2;column-gap:48px}.rl-r{break-inside:avoid;grid-template-columns:minmax(0,.95fr) minmax(0,1fr) 88px}.mr-rl .rl-v{text-align:right}.mr-rl .rl-v b{font-size:14.5px;white-space:nowrap}.rl-v small{white-space:nowrap}.rl-w{margin:12px 0 0}
@media (max-width:760px){.mr-rl{columns:1}.rl-seg{display:flex;width:100%}.rl-seg button{flex:1 1 auto;padding:8px 4px;font-size:13px}}
.mr-ks.two{grid-template-columns:repeat(2,minmax(0,1fr))}.mr-ec{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 40px;align-items:start}.mr-ec.one{grid-template-columns:minmax(0,1fr)}.mr-ec .efc{table-layout:fixed;width:100%}.mr-ec th:first-child{width:66px}.mr-ec th:nth-child(n+3){width:74px}
@media (max-width:900px){.mr-ec{grid-template-columns:minmax(0,1fr)}.mr-ec table+table tr:first-child th{height:0;padding:0;line-height:0;font-size:0}.mr-ec th:nth-child(n+3){width:64px}}
.mr-k{background:var(--sunk);border-radius:12px;padding:10px 12px;min-width:0}.mr-k span{font-size:12px;color:var(--ink2);display:block}.mr-k b{font-size:17px;white-space:nowrap}.mr-k em{display:block;font-style:normal;font-size:11.5px;color:var(--ink2)}
@media (max-width:520px){.mr-p{grid-template-columns:104px minmax(0,1fr) 58px;gap:8px}.mr-pv{font-size:16px}.mr-pl small{white-space:normal;word-break:keep-all}.mx-c td:nth-child(4),.mx-c th:nth-child(4){display:none}.mr-t small{display:block;margin:0}.mr-k{padding:9px 9px}.mr-k b{font-size:15px}.mr-f{grid-template-columns:minmax(0,1.3fr) minmax(0,.9fr) 50px;gap:10px}}
/* 이 종목을 가진 투자 대가 */
.gu-l{list-style:none;margin:0;padding:0}.gu-l li{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 62px 62px;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line)}.gu-l li>b{text-align:right}.gu-l small{display:block;font-size:12px;color:var(--ink2)}
.gu-b{height:10px;background:var(--sunk);border-radius:5px;overflow:hidden}.gu-b i{display:block;height:100%;border-radius:5px;background:var(--accent)}.gu-c{text-align:right;font-size:13px;font-weight:700;white-space:nowrap}.gu-c.up{color:var(--up-text)}.gu-c.down{color:var(--down-text)}
/* 포트폴리오 백테스트 */
.mx-g{display:grid;grid-template-columns:minmax(0,1fr);gap:0 14px}@media (min-width:1000px){.mx-g{grid-template-columns:360px minmax(0,1fr);align-items:start}}
.mx-r{display:grid;grid-template-columns:12px minmax(0,1fr) 84px 34px;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--line)}.mx-r>i{width:12px;height:12px;border-radius:50%}.mx-r b{font-size:15px}.mx-r small{display:block;font-size:12px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mx-r .e-box{min-height:38px}.mx-r .e-box{padding:0 8px;margin:0}.mx-r input{width:100%;text-align:right;-moz-appearance:textfield;appearance:textfield}.mx-r input::-webkit-inner-spin-button{-webkit-appearance:none;margin:0}.mx-r button{width:34px;height:34px;border:0;border-radius:50%;background:none;color:var(--ink2);font-size:18px;cursor:pointer}
.mx-s{display:flex;height:12px;border-radius:6px;overflow:hidden;gap:2px;margin:14px 0 6px}.mx-t{display:flex;justify-content:space-between;align-items:center;font-size:13.5px;margin-bottom:10px;min-height:32px}.mx-t button{border:1px solid var(--line);background:none;border-radius:999px;padding:4px 12px;font-size:13px;font-weight:600;cursor:pointer;color:var(--ink)}
.mx-y .u{fill:var(--up)}.mx-y .d{fill:var(--down)}.mx-c td:first-child{white-space:nowrap}
"""
