"""주도테마: config.yaml의 themes 묶음별 수익률·대장주·거래대금 순위, 테마별 뉴스 기사 수 추이."""
import json
import re
from datetime import date, timedelta

from .util import ROOT


def _avg(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]
    return sum(v) / len(v) if v else None


def _brief(r):
    return {"t": r["t"], "ch": r["ch"]}


def build(themes: dict, uni_rows: list[dict]) -> list[dict]:
    """테마마다 종목 수익률을 똑같은 비중으로 평균 (큰 회사 하나가 테마 전체를 좌우하지 않게).
    대장주는 시가총액이 가장 큰 종목, best는 오늘 가장 많이 오른 종목. 1일 수익률이 높은 순서로 돌려줌."""
    by = {r["t"]: r for r in uni_rows}
    out = []
    for name, tickers in (themes or {}).items():
        rows = [by[t] for t in dict.fromkeys(map(str, tickers)) if t in by and by[t].get("ch") is not None]
        if len(rows) < 2:
            continue
        out.append({
            "name": name, "ch": _avg(rows, "ch"), "w": _avg(rows, "w"), "n": len(rows), "up": sum(1 for r in rows if r["ch"] > 0),
            "dv": sum(r.get("dv") or 0 for r in rows),
            "lead": _brief(max(rows, key=lambda r: r.get("c") or r.get("hw") or 0)),
            "best": _brief(max(rows, key=lambda r: r["ch"])),
            "rows": [{k: r.get(k) for k in ("t", "n", "ch", "w", "dv")} for r in sorted(rows, key=lambda r: -(r.get("dv") or 0))],
        })
    for i, x in enumerate(sorted(out, key=lambda x: -x["dv"]), 1):
        x["dv_rank"] = i
    return sorted(out, key=lambda x: -x["ch"])


# ── 뉴스 관심도: 테마별 기사 수를 날마다 쌓음 (state/theme_news.json) ──
NEWS_FILE = ROOT / "state" / "theme_news.json"
KEEP_DAYS = 120
SUFFIX = re.compile(r"[,.]?\s+(?:inc|corp|corporation|co|company|ltd|plc|group|holdings?|technolog(?:y|ies)|n\.?v|a s|s\.?a|pbc|the)\b\.?.*$", re.I)
# 회사 이름이 흔한 영어 낱말이라 그대로 찾으면 엉뚱한 기사가 잡히는 것
COMMON = {"ouster", "strategy", "block"}


def _pattern(tickers, names: dict, words) -> re.Pattern:
    """테마의 종목 티커·회사 이름·주제어 가운데 하나라도 제목에 있으면 그 테마 기사로 봄."""
    parts = [r"\b" + re.escape(str(w)) for w in words or []]  # 주제어는 앞부분만 맞으면 됨 (chip → chips, chipmaker)
    for t in map(str, tickers):
        parts.append(r"(?:\(|\$|: ?)" + re.escape(t) + r"\b")  # (NVDA), $NVDA, NASDAQ: NVDA
        name = SUFFIX.sub("", names.get(t) or "").strip(" ,.")
        if len(name) >= 4 and name.lower() not in COMMON and name != t:
            parts.append(r"\b" + re.escape(name) + r"\b")
    return re.compile("|".join(parts) or r"(?!)", re.I)


def count_news(themes: dict, keywords: dict, names: dict, news: list[dict]) -> dict:
    titles = [n.get("title") or "" for n in news]
    out = {}
    for name, tickers in (themes or {}).items():
        rx = _pattern(tickers, names, (keywords or {}).get(name))
        out[name] = sum(1 for t in titles if rx.search(t))
    return out


def save_news(day: str, counts: dict, total: int, path=NEWS_FILE) -> dict:
    """같은 날 다시 돌리면 그날 값을 새로 씀. 뉴스를 하나도 못 받은 날은 0건으로 남기지 않고 건너뜀."""
    try:
        hist = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = {}
    if total:
        hist[day] = {"total": total, **counts}
        hist = dict(sorted(hist.items())[-KEEP_DAYS:])
        path.write_text(json.dumps(hist, ensure_ascii=False, indent=0), encoding="utf-8")
    return hist


def trend(hist: dict, themes: dict, today: str, days=30) -> dict:
    """최근 days일의 테마별 기사 수. 기록이 없는 날은 None. 최근 7일 평균이 많은 테마부터."""
    end = date.fromisoformat(today)
    dates = [(end - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    rows = []
    for name in themes or {}:
        v = [hist.get(d, {}).get(name) for d in dates]
        got = [x for x in v if x is not None]
        if got:
            week = [x for x in v[-7:] if x is not None]
            rows.append({"name": name, "v": v, "avg": sum(got) / len(got), "wk": sum(week) / len(week) if week else 0})
    return {"dates": dates, "rows": sorted(rows, key=lambda r: -r["wk"])}
