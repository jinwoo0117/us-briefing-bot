"""실시간 주도주: 장중에 몇 분마다 '오늘 돈이 몰리며 크게 오르는 종목'을 모아 경주처럼 보여 줍니다.

- 야후 상승 종목 검색(yf.screen)으로 상승률·거래량을 받아 거래대금(가격×거래량)을 계산
- 조건(config.yaml의 live)을 넘은 종목을 단계로 나눔: 예선 8% → 본선 10% → 준결승 15% → 결승 20%
- 주도주 확정: 결승(20%) + 거래대금 5억 달러 이상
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
           "stages": [[8, "예선"], [10, "본선"], [15, "준결승"], [20, "결승"]],
           "confirm_change": 20, "confirm_dv": 500e6, "lanes": 5, "keep": 30}

SECTOR_KO = {"Technology": "기술", "Communication Services": "커뮤니케이션", "Consumer Cyclical": "경기소비재",
             "Financial Services": "금융", "Healthcare": "헬스케어", "Industrials": "산업재", "Energy": "에너지",
             "Basic Materials": "소재", "Utilities": "유틸리티", "Real Estate": "부동산", "Consumer Defensive": "필수소비재"}


def rules(cfg: dict) -> dict:
    r = dict(DEFAULT)
    r.update(cfg.get("live") or {})
    return r


def stage_of(ch: float, r: dict) -> int:
    """0: 아직 예선 전, 1: 예선, 2: 본선, 3: 준결승, 4: 결승."""
    s = 0
    for i, (lim, _) in enumerate(r["stages"]):
        if ch >= lim:
            s = i + 1
    return s


def fetch(r: dict) -> list:
    """야후에서 지금 많이 오른 미국 주식(ETF 빼고). [(티커, 이름, 상승률, 거래대금, 고가 기준 상승률)]"""
    import yfinance as yf
    from yfinance import EquityQuery as Q
    q = Q("and", [Q("gt", ["percentchange", r["min_change"] / 2]), Q("eq", ["region", "us"]),
                  Q("gt", ["intradayprice", r["min_price"]]), Q("gt", ["dayvolume", 200000])])
    res = yf.screen(q, sortField="dayvolume", sortAsc=False, size=250)
    out = []
    for x in res.get("quotes", []):
        if x.get("quoteType") != "EQUITY" or not x.get("regularMarketPrice") or not x.get("regularMarketVolume"):
            continue
        p, prev = x["regularMarketPrice"], x.get("regularMarketPreviousClose")
        ch = x.get("regularMarketChangePercent")
        if ch is None and prev:
            ch = (p / prev - 1) * 100
        hi = x.get("regularMarketDayHigh")
        hich = (hi / prev - 1) * 100 if hi and prev else ch
        out.append((x["symbol"], x.get("shortName") or x.get("longName") or x["symbol"], round(ch, 2),
                    round(p * x["regularMarketVolume"]), round(hich, 2)))
    return out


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


def themes_for(ticks: list, cfg: dict) -> dict:
    """테마(config) → 업종(지수 구성종목) → 야후 업종(처음 본 종목만, 한 번에 8개까지) 순서로 찾음."""
    tm = _theme_map(cfg)
    try:
        cache = json.loads(SECTOR_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    new = [t for t in ticks if t not in tm and t not in cache][:8]
    if new:
        import yfinance as yf
        for t in new:
            try:
                cache[t] = SECTOR_KO.get(yf.Ticker(t).info.get("sector") or "", "기타")
            except Exception:  # noqa: BLE001 — 업종을 못 받아도 '기타'로 두고 진행
                cache[t] = "기타"
        SECTOR_CACHE.write_text(json.dumps(cache, ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8")
    return {t: tm.get(t) or cache.get(t) or "기타" for t in ticks}


def _load(path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def money(v: float) -> str:
    return f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"


def events(prev: list, cur: list, day: dict, r: dict, names: dict) -> list:
    """앞 순위와 비교해서 '경기 기록' 문장을 만듦. prev/cur: [[티커, 상승률, 거래대금, 고가%], ...] (거래대금 순)."""
    out = []
    before = {x[0]: x for x in prev}
    stage_names = [s for _, s in r["stages"]]
    for t, ch, dv, _ in cur:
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
    q = sorted((x for x in cur if stage_of(x[1], r) and x[2] >= r["min_dv"]), key=lambda x: (-stage_of(x[1], r), -x[2]))
    lead = q[0][0] if q else None
    if lead and lead != day.get("lead"):
        out.append(f"{names.get(lead, lead)} 1등 {'역전' if day.get('lead') else '출발'}")
    day["lead"] = lead or day.get("lead")
    return out


def snapshot(cfg: dict, now: datetime, rows: list | None = None, day: dict | None = None, theme_fn=None) -> dict:
    """지금 순위 한 줄을 오늘 기록(day, 없으면 파일에서 읽음)에 더함. rows를 주면 야후 대신 그것을 씀 (데모용)."""
    r = rules(cfg)
    rows = fetch(r) if rows is None else rows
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
    cur = [[t, ch, dv, hi] for t, _, ch, dv, hi in rows]
    names = {t: t for t in day["info"]}
    prev = day["snaps"][-1][1] if day["snaps"] else []
    for msg in events(prev, cur, day, r, names):
        day["log"].append([hm, msg])
    if day["snaps"] and day["snaps"][-1][0] == hm:
        day["snaps"][-1] = [hm, cur]
    else:
        day["snaps"].append([hm, cur])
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


def write_themes(out_dir, cfg: dict) -> None:
    """중계 서버(cloudflare/worker.js)가 읽는 {티커: 테마 또는 업종} 표. 매일 브리핑 때 docs/live/themes.json 으로."""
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
    start = datetime.fromisoformat(f"{date}T09:40:00").replace(tzinfo=NY)
    day = None
    for k in range(39):
        now = start + timedelta(minutes=10 * k)
        f = k / 38
        rows = []
        for t, (ch, dv, at) in path.items():
            g = 1 / (1 + math.exp(-12 * (f - at)))
            c = ch * g + 1.2 * math.sin(k * .7 + len(t))
            rows.append((t, names[t][0], round(c, 2), round(dv * (0.08 + 0.92 * f) * (0.6 + 0.4 * g)), round(max(c, ch * min(1, g * 1.05)), 2)))
        day = snapshot(cfg, now, rows, day, lambda ticks, _c: {t: names[t][1] for t in ticks})
    day["upd"] = start.replace(hour=16, minute=0).isoformat(timespec="minutes")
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
    for t, ch, dv, hi in last[:10]:
        print(f"{t:6} {ch:+6.1f}%  {money(dv):>7}  고가 {hi:+.1f}%  {day['info'].get(t, ['', ''])[1]}")
    for hm, m in day["log"][-8:]:
        print(hm, m)
    if not dry:
        save(day, closed=closed)


if __name__ == "__main__":
    main()
