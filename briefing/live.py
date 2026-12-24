"""실시간 주도주: 장중에 몇 분마다 '오늘 돈이 몰리며 크게 오르는 종목'을 모아 순위로 보여 줍니다.

- 야후 상승 종목 검색(yf.screen)으로 상승률·거래량을 받아 거래대금(가격×거래량)을 계산
- 조건(config.yaml의 live)을 넘은 종목을 단계로 나눔: 포착 8% → 상승 10% → 강세 15% → 급등 20%
- 주도주 확정: 급등(20%) + 거래대금 5억 달러 이상
- 위 기준은 '급등주' 화면. 기본 화면 '대형 주도주'는 BIG 기준: 시총 100억 달러 이상, +3%부터,
  순위 = 상승률 × √(거래대금 × 평소 대비 거래량), 확정 = +5%·거래대금 $1B·거래량 평소의 1.5배 → 같은 파일의 "big"에 담음
- 한 번 돌 때마다 docs/live/날짜.json 에 '그 시각의 순위'를 한 줄씩 쌓음 → 화면에서 다시보기 가능
- GitHub Actions(live.yml)가 정규장 동안 10분마다 실행. 장 시간이 아니면 바로 끝남

python -m briefing.live          # 장 시간일 때만 모으고 저장
python -m briefing.live --force  # 장 시간과 상관없이 지금 값으로 한 번 저장 (시험용)
python -m briefing.live --dry    # 저장하지 않고 결과만 출력
"""
import json
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import lite
from .util import ROOT, load_config, safe

NY = ZoneInfo("America/New_York")
OUT = ROOT / "docs" / "live"
SECTOR_CACHE = ROOT / "state" / "live_sector.json"

DEFAULT = {"min_change": 8, "min_dv": 100e6, "min_price": 2,
           "stages": [[8, "포착"], [10, "상승"], [15, "강세"], [20, "급등"]],
           "confirm_change": 20, "confirm_dv": 500e6, "lanes": 5, "keep": 30}

# 대형 주도주. 2026년 6~12월 일봉으로 맞춤: +3% 이상은 하루 중앙값 33개, 확정은 하루 중앙값 2개 (worker.js의 BIG과 같게)
BIG = {"min_cap": 10e9, "min_change": 3, "min_dv": 300e6, "stages": [[3, "포착"], [5, "상승"], [7, "강세"], [10, "급등"]],
       "confirm_change": 5, "confirm_dv": 1e9, "confirm_rv": 1.5, "rank": "score", "lanes": 5, "keep": 20}
# 개장 뒤 몇 분이면 하루 거래량의 얼마가 보통 끝나 있는지 (2026-12 대형주 40개 5분봉 중앙값)
PACE = [[0, .04], [5, .09], [30, .196], [60, .295], [90, .362], [120, .436], [150, .496], [180, .554], [210, .598], [240, .641],
        [270, .69], [300, .734], [330, .777], [360, .837], [385, .93], [390, 1]]
HALF = ["2026-12-24", "2027-11-26"]  # 오후 1시에 끝나는 날
SKIP = {"GOOG", "BRK-A", "FOX", "NWS"}  # 같은 회사의 다른 주식 (한 회사가 두 줄을 차지하지 않게)

SECTOR_KO = {"Technology": "기술", "Communication Services": "커뮤니케이션", "Consumer Cyclical": "경기소비재",
             "Financial Services": "금융", "Healthcare": "헬스케어", "Industrials": "산업재", "Energy": "에너지",
             "Basic Materials": "소재", "Utilities": "유틸리티", "Real Estate": "부동산", "Consumer Defensive": "필수소비재"}


def rules(cfg: dict) -> dict:
    r = dict(DEFAULT)
    r.update(cfg.get("live") or {})
    return r


def stage_of(ch: float, r: dict) -> int:
    """0: 아직 포착 전, 1: 포착, 2: 상승, 3: 강세, 4: 급등."""
    s = 0
    for i, (lim, _) in enumerate(r["stages"]):
        if ch >= lim:
            s = i + 1
    return s


def _today(quotes: list) -> list:
    """장이 막 열렸을 때 전날 값으로 남아 있는 종목을 뺌 (가장 새 시세와 같은 날짜의 것만)."""
    day = lambda x: datetime.fromtimestamp(x.get("regularMarketTime") or 0, NY).date()
    last = max(map(day, quotes), default=None)
    return [x for x in quotes if day(x) == last]


def fetch(r: dict, now: datetime) -> list:
    """야후에서 지금 많이 오른 미국 주식(ETF 빼고). [(티커, 이름, 상승률, 거래대금, 고가 기준 상승률, 평소 대비 거래량)]"""
    import yfinance as yf
    from yfinance import EquityQuery as Q
    q = Q("and", [Q("gt", ["percentchange", r["min_change"] / 2]), Q("eq", ["region", "us"]),
                  Q("gt", ["intradayprice", r["min_price"]]), Q("gt", ["dayvolume", 200000])])
    res = yf.screen(q, sortField="dayvolume", sortAsc=False, size=250)
    out = []
    for x in _today(res.get("quotes", [])):
        if x.get("quoteType") != "EQUITY" or not x.get("regularMarketPrice") or not x.get("regularMarketVolume"):
            continue
        p, prev = x["regularMarketPrice"], x.get("regularMarketPreviousClose")
        ch = x.get("regularMarketChangePercent")
        if ch is None and prev:
            ch = (p / prev - 1) * 100
        hi = x.get("regularMarketDayHigh")
        hich = (hi / prev - 1) * 100 if hi and prev else ch
        out.append((x["symbol"], x.get("shortName") or x.get("longName") or x["symbol"], round(ch, 2),
                    round(p * x["regularMarketVolume"]), round(hich, 2),
                    round(x["regularMarketVolume"] / (x["averageDailyVolume3Month"] * pace(now)), 2) if x.get("averageDailyVolume3Month") else None))
    return out


def pace(now: datetime) -> float:
    """지금까지 보통 하루 거래량의 몇 %가 거래됐을 시각인지 (0~1)."""
    end = 210 if now.date().isoformat() in HALF else 390  # 일찍 끝나는 날은 보통 날 오후 1시까지의 거래량과 비교
    m = min(end, max(0, (now.hour - 9) * 60 + now.minute - 30))
    for (a, x), (b, y) in zip(PACE, PACE[1:]):
        if m <= b:
            return x + (y - x) * (m - a) / (b - a)
    return 1.0


def big_row(t, name, price, prev, vol, high, cap, avg_vol, now, ch=None):
    """대형주 한 줄 (티커, 이름, 상승률, 거래대금, 고가 상승률, 평소 대비 거래량). 조건에 안 맞으면 None."""
    if t in SKIP or not cap or cap < BIG["min_cap"] or not avg_vol or not prev:
        return None
    ch = (price / prev - 1) * 100 if ch is None else ch
    hi = (high / prev - 1) * 100 if high else ch
    return t, name, round(ch, 2), round(price * vol), round(hi, 2), round(vol / (avg_vol * pace(now)), 2)


def fetch_big(now: datetime) -> list:
    """야후 '많이 오른 종목'(시총 20억 달러 이상, +3% 이상) 목록에서 대형주만."""
    import yfinance as yf
    out = []
    for x in _today(yf.screen("day_gainers", count=250).get("quotes", [])):
        if x.get("quoteType") == "EQUITY" and x.get("regularMarketPrice") and x.get("regularMarketVolume"):
            r = big_row(x["symbol"], x.get("shortName") or x["symbol"], x["regularMarketPrice"], x.get("regularMarketPreviousClose"),
                        x["regularMarketVolume"], x.get("regularMarketDayHigh"), x.get("marketCap"),
                        x.get("averageDailyVolume3Month"), now, x.get("regularMarketChangePercent"))
            if r:
                out.append(r)
    return out


def score(x: list) -> float:
    """대형 주도주 순위 점수: 상승률 × √(거래대금(10억 달러) × 평소 대비 거래량), 평소보다 적게 거래되면(1배 미만) 배수의 제곱만큼 깎음. x: [티커, 상승률, 거래대금, 고가%, 거래량 배수]"""
    return x[1] * (x[2] / 1e9 * x[4]) ** .5 * min(1, x[4]) ** 2


def big_snapshot(day: dict, hm: str, rows: list, theme_fn) -> None:
    """대형 주도주의 지금 순위 한 줄을 day['big']에 더함."""
    r = BIG
    big = day.setdefault("big", {"rule": {k: v for k, v in r.items() if k != "keep"}, "info": {}, "snaps": [], "log": [], "confirmed": [], "lead": None})
    cur = sorted(([t, ch, dv, hi, rv] for t, _, ch, dv, hi, rv in rows if ch >= r["min_change"] and dv >= r["min_dv"]), key=lambda x: -score(x))[:r["keep"]]
    names = {x[0]: x[1] for x in rows}
    new = [x[0] for x in cur if x[0] not in big["info"]]
    th = theme_fn(new) if new else {}
    for t in new:
        big["info"][t] = [names[t], th.get(t) or "기타"]
    before = {x[0]: stage_of(x[1], r) for x in (big["snaps"][-1][1] if big["snaps"] else [])}
    out = []
    for x in cur:
        s, ps = stage_of(x[1], r), before.get(x[0], 0)
        if s > ps:
            out.append(f"{x[0]} {r['stages'][s - 1][1]} {'진출' if ps else '진입'}({r['stages'][s - 1][0]}%)")
        if x[1] >= r["confirm_change"] and x[2] >= r["confirm_dv"] and x[4] >= r["confirm_rv"] and x[0] not in big["confirmed"]:
            big["confirmed"].append(x[0])
            out.append(f"{x[0]} 주도주 확정")
    # 1·2위가 엎치락뒤치락할 때 기록이 도배되지 않게, 앞 1위보다 점수가 10% 넘게 높을 때만 적음
    old = next((score(x) for x in cur if x[0] == big["lead"]), 0)
    if cur and cur[0][0] != big["lead"] and score(cur[0]) > old * 1.1:
        out.append(f"{cur[0][0]} 1등 {'역전' if big['lead'] else '출발'}")
        big["lead"] = cur[0][0]
    big["log"] += [[hm, m] for m in out]
    if big["snaps"] and big["snaps"][-1][0] == hm:
        big["snaps"][-1] = [hm, cur]
    else:
        big["snaps"].append([hm, cur])


def _theme_map(cfg: dict) -> dict:
    tm = {}
    for name, ticks in (cfg.get("themes") or {}).items():
        for t in ticks:
            tm.setdefault(t, name)
    try:
        uni = json.loads((ROOT / "state" / "universe.json").read_text(encoding="utf-8"))["members"]
        for rows in uni.values():
            for row in rows:
                if row.get("s"):
                    tm.setdefault(row["t"], row["s"])
    except (OSError, ValueError, KeyError):
        pass
    return tm


def themes_for(ticks: list, cfg: dict, limit: int = 8) -> dict:
    """테마(config) → 업종(지수 구성종목) → 야후 업종(처음 본 종목만, 한 번에 8개까지) 순서로 찾음."""
    tm = _theme_map(cfg)
    try:
        cache = json.loads(SECTOR_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    new = [t for t in ticks if t not in tm and t not in cache][:limit]
    if new:
        import yfinance as yf
        for t in new:
            try:
                cache[t] = SECTOR_KO.get(yf.Ticker(t).info.get("sector") or "", "기타")
            except Exception:  # noqa: BLE001 — 못 받으면 적어 두지 않고 다음에 다시 (화면에는 '기타')
                continue
        SECTOR_CACHE.write_text(json.dumps(cache, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
    return {t: tm.get(t) or cache.get(t) or "기타" for t in ticks}


def _load(path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def money(v: float) -> str:
    return f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"


def ranked(cur: list, r: dict) -> list:
    """급등주 순위: 단계가 높은 순, 같으면 거래대금 큰 순."""
    return sorted((x for x in cur if stage_of(x[1], r) and x[2] >= r["min_dv"]), key=lambda x: (-stage_of(x[1], r), -x[2]))


def fetch_line(t: str, done: int) -> list:
    """장 시작부터 5분마다의 상승률 [09:35, 09:40, …]. 상승 목록에는 많이 오른 동안만 나와서, 1·2위의 선은 따로 받음."""
    import yfinance as yf
    tk = yf.Ticker(t)
    h = tk.history(period="1d", interval="5m")["Close"]
    prev = tk.history_metadata.get("chartPreviousClose")
    out = [None] * done
    for ts, c in h.items():
        i = ((ts.hour - 9) * 60 + ts.minute - 30) // 5
        if prev and 0 <= i < done and c == c:
            out[i] = round((c / prev - 1) * 100, 2)
    return out if any(v is not None for v in out) else []


def events(prev: list, cur: list, day: dict, r: dict, names: dict) -> list:
    """앞 순위와 비교해서 '타임라인' 문장을 만듦. prev/cur: [[티커, 상승률, 거래대금, 고가%], ...] (거래대금 순)."""
    out = []
    before = {x[0]: x for x in prev}
    stage_names = [s for _, s in r["stages"]]
    for t, ch, dv, *_ in cur:
        s = stage_of(ch, r)
        if s == 0 or dv < r["min_dv"]:
            continue
        p = before.get(t)
        ps = stage_of(p[1], r) if p and p[2] >= r["min_dv"] else 0
        nm = names.get(t, t)
        if s > ps:
            out.append(f"{nm} {stage_names[s - 1]} {'진출' if ps else '진입'}({r['stages'][s - 1][0]}%)")
        if ch >= r["confirm_change"] and dv >= r["confirm_dv"] and t not in day.setdefault("confirmed", []):
            day["confirmed"].append(t)
            out.append(f"{nm} 주도주 확정")
    q = ranked(cur, r)
    lead = q[0][0] if q else None
    if lead and lead != day.get("lead"):
        out.append(f"{names.get(lead, lead)} 1등 {'역전' if day.get('lead') else '출발'}")
    day["lead"] = lead or day.get("lead")
    return out


def snapshot(cfg: dict, now: datetime, rows: list | None = None, day: dict | None = None, theme_fn=None,
             big: list | None = None, line_fn=None) -> dict:
    """지금 순위 한 줄을 오늘 기록(day, 없으면 파일에서 읽음)에 더함. rows를 주면 야후 대신 그것을 씀 (데모용)."""
    r = rules(cfg)
    if rows is None:
        rows = fetch(r, now)
        line_fn = line_fn or fetch_line
        big = safe("대형 주도주", fetch_big, now) if big is None else big
    rows = [x for x in rows if x[3] >= r["min_dv"] / 2 and x[2] >= r["min_change"] / 2]
    rows.sort(key=lambda x: -x[3])
    rows = rows[:r["keep"]]
    date = now.date().isoformat()
    path = OUT / f"{date}.json"
    day = day or _load(path) or {"date": date, "rule": {k: r[k] for k in ("min_change", "min_dv", "stages", "confirm_change", "confirm_dv")},
                          "info": {}, "snaps": [], "log": [], "confirmed": [], "lead": None}
    new = [x[0] for x in rows if x[0] not in day["info"]]
    th = (theme_fn or themes_for)(new, cfg) if new else {}
    for t, n, *_ in rows:
        if t in th:
            day["info"][t] = [n, th[t]]
    hm = now.strftime("%H:%M")
    cur = [[t, ch, dv, hi, *rv] for t, _, ch, dv, hi, *rv in rows]
    names = {t: t for t in day["info"]}
    prev = day["snaps"][-1][1] if day["snaps"] else []
    for msg in events(prev, cur, day, r, names):
        day["log"].append([hm, msg])
    if day["snaps"] and day["snaps"][-1][0] == hm:
        day["snaps"][-1] = [hm, cur]
    else:
        day["snaps"].append([hm, cur])
    if big is not None:
        big_snapshot(day, hm, big, lambda ts: (theme_fn or themes_for)(ts, cfg))
    if line_fn:
        top = [x[0] for x in ranked(cur, r)[:2]] + [x[0] for x in (day.get("big") or {"snaps": [[0, []]]})["snaps"][-1][1][:2]]
        done = max(0, min(78, ((now.hour - 9) * 60 + now.minute - 30) // 5))
        lines = day.setdefault("lines", {})
        for t in dict.fromkeys(top):
            if len(lines.get(t, [])) < done:
                got = safe(f"{t} 하루 흐름", line_fn, t, done)
                if got:
                    lines[t] = got
    day["upd"] = now.isoformat(timespec="minutes")
    return day


def save(day: dict, out_dir=OUT, closed: bool = False) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    day["closed"] = closed
    (out_dir / f"{day['date']}.json").write_text(json.dumps(day, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    idx = _load(out_dir / "index.json") or {"dates": []}
    idx["dates"] = sorted(set(idx["dates"]) | {day["date"]})[-60:]  # 최근 60거래일만 목록에
    idx["latest"] = idx["dates"][-1]
    idx["upd"] = day["upd"]
    (out_dir / "index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")


def _big_sectors(cfg: dict) -> None:
    """표에 없는 대형주(새로 상장한 회사 등)의 업종을 하루 40개까지 찾아 둠. 안 그러면 화면에 '기타'로 나옴."""
    import yfinance as yf
    ts = {x["symbol"] for s in ("day_gainers", "most_actives") for x in yf.screen(s, count=250).get("quotes", [])
          if x.get("quoteType") == "EQUITY" and (x.get("marketCap") or 0) >= BIG["min_cap"]}
    themes_for(sorted(ts), cfg, 40)


def write_themes(out_dir, cfg: dict) -> None:
    """중계 서버(cloudflare/worker.js)가 읽는 {티커: 테마 또는 업종} 표. 매일 브리핑 때 docs/live/themes.json 으로."""
    safe("대형주 업종", _big_sectors, cfg)
    tm = _theme_map(cfg)
    try:
        tm.update({k: v for k, v in json.loads(SECTOR_CACHE.read_text(encoding="utf-8")).items() if k not in tm})
    except (OSError, ValueError):
        pass
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "themes.json").write_text(json.dumps(tm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def demo(out_dir, date: str = "2026-12-18") -> None:
    """--demo 화면용 가짜 하루 (09:40~16:00, 10분마다). 인터넷 안 씀."""
    import math
    cfg = {"live": {}}
    names = {"QNTM": ["Quantum Leap Corp", "양자컴퓨터"], "ORBT": ["Orbit Space", "우주"], "NUKE": ["Atomic Power", "전력·원전"],
             "CHIP": ["Silicon Next", "AI 반도체"], "BOTZ": ["Robo Works", "로봇·자동화"], "SAFE": ["Cyber Shield", "사이버보안"],
             "GENE": ["Gene Cure", "헬스케어"], "COIN2": ["Block Mint", "비트코인·가상자산"]}
    # (최종 상승률, 최종 거래대금, 상승이 빨라지는 시점 0~1)
    path = {"QNTM": (27.5, 1.9e9, .15), "ORBT": (23.0, 1.4e9, .05), "NUKE": (12.5, 6.2e8, .4), "CHIP": (9.4, 2.3e9, .1),
            "BOTZ": (16.8, 4.1e8, .55), "SAFE": (8.6, 3.0e8, .7), "GENE": (6.1, 2.2e8, .3), "COIN2": (10.8, 1.6e8, .8)}
    # 대형주: (이름, 테마, 최종 상승률, 최종 거래대금, 평소 대비 거래량, 상승이 빨라지는 시점)
    large = {"MEGA": ("Mega Compute Inc.", "AI 반도체", 7.4, 38e9, 1.8, .2), "CLDX": ("Cloud Axis", "클라우드·SW", 9.6, 6.2e9, 2.6, .1),
             "MOTR": ("Motor Electric", "자동차", 5.2, 14e9, 1.3, .5), "DATA": ("Datahouse Corp", "클라우드·SW", 4.8, 2.4e9, 1.7, .4),
             "PWRG": ("Power Grid Co", "전력·원전", 6.1, 1.2e9, 1.9, .6), "PHRM": ("Pharma One", "헬스케어", 3.9, 3.1e9, 1.1, .3),
             "BNKR": ("Banker Group", "금융", 3.2, 2.0e9, .9, .7)}
    start = datetime.fromisoformat(f"{date}T09:40:00").replace(tzinfo=NY)
    day = None

    def demo_line(t, done):
        out = []
        for i in range(done):
            k = i / 2 - .5
            if t in path:
                ch, _, at = path[t]
                out.append(round(ch / (1 + math.exp(-12 * (k / 38 - at))) + 1.2 * math.sin(k * .7 + len(t)), 2))
            else:
                n, _, ch, _, _, at = large[t]
                out.append(round(ch / (1 + math.exp(-10 * (k / 38 - at))) + .35 * math.sin(k * .6 + len(n)), 2))
        return out
    for k in range(39):
        now = start + timedelta(minutes=10 * k)
        f = k / 38
        rows = []
        for t, (ch, dv, at) in path.items():
            g = 1 / (1 + math.exp(-12 * (f - at)))
            c = ch * g + 1.2 * math.sin(k * .7 + len(t))
            rows.append((t, names[t][0], round(c, 2), round(dv * (0.08 + 0.92 * f) * (0.6 + 0.4 * g)), round(max(c, ch * min(1, g * 1.05)), 2), round(1 + ch / 5 * g, 2)))
        big = []
        for t, (n, _, ch, dv, rv, at) in large.items():
            g = 1 / (1 + math.exp(-10 * (f - at)))
            c = ch * g + .35 * math.sin(k * .6 + len(n))
            big.append((t, n, round(c, 2), round(dv * (0.06 + 0.94 * f)), round(max(c, ch * min(1, g * 1.06)), 2), round(rv * (.75 + .25 * g), 2)))
        day = snapshot(cfg, now, rows, day, lambda ticks, _c: {t: names[t][1] if t in names else large[t][1] for t in ticks}, big, demo_line)
    day["upd"] = start.replace(hour=16, minute=0).isoformat(timespec="minutes")
    day["why"] = {"MEGA": {"k": "계약·수주 소식", "p": "Demo News", "u": "https://example.com/", "h": "Mega Compute Rises on Chip Order", "pub": "11:00", "at": "11:10"},
                  "QNTM": {"k": "실적·전망 소식", "p": "Demo News", "u": "https://example.com/", "h": "Quantum Leap Soars After Earnings", "pub": "09:35", "at": "09:50"}}
    save(day, out_dir, closed=True)


def main() -> None:
    cfg = load_config()
    now = datetime.now(NY).replace(second=0, microsecond=0)
    force, dry = "--force" in sys.argv, "--dry" in sys.argv
    ses = lite.session(now)
    closed = False
    if not force:
        if not ses or now < ses[0] + timedelta(minutes=3) or now > ses[1] + timedelta(minutes=12):
            print("정규장 시간이 아니라 끝냄")
            return
        closed = now >= ses[1]
        if closed:  # 마감 뒤 첫 실행: 종가 기준으로 마지막 한 줄
            now = ses[1]
    day = safe("실시간 주도주", snapshot, cfg, now)
    if not day:
        print("수집 실패")
        sys.exit(1)
    last = day["snaps"][-1][1] if day["snaps"] else []
    for t, ch, dv, hi, *_ in last[:10]:
        print(f"{t:6} {ch:+6.1f}%  {money(dv):>7}  고가 {hi:+.1f}%  {day['info'].get(t, ['', ''])[1]}")
    for x in (day.get("big") or {"snaps": []})["snaps"][-1:]:
        print("대형 주도주")
        for t, ch, dv, hi, rv in x[1][:10]:
            print(f"{t:6} {ch:+6.1f}%  {money(dv):>7}  평소의 {rv}배")
    for hm, m in day["log"][-8:]:
        print(hm, m)
    if not dry:
        save(day, closed=closed)


if __name__ == "__main__":
    main()
