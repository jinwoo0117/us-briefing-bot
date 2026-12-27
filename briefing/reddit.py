"""미국 개미 관심 종목: 레딧 주식 게시판에서 최근 24시간 동안 많이 언급된 종목.

레딧을 직접 긁지 않고, 언급 수를 세어 무료로 공개하는 ApeWisdom API(키 없음)를 씁니다.
날마다의 상위 종목은 state/reddit.json에 30일 동안 쌓아 '며칠째 10위 안'을 셉니다.
새로 받지 못하면 지난번 결과를 보여 줍니다(stale).
"""
import html
import json
import re

from .util import FAILED, PROBLEMS, ROOT, http_get

FILE = ROOT / "state" / "reddit.json"
URL = "https://apewisdom.io/api/v1.0/filter/all-stocks/page/{}"
PAGES, KEEP_DAYS, TOP = 2, 30, 20
MIN_HOT = 10  # '갑자기 늘어난 종목'은 이만큼은 언급돼야 넣음 (2번 → 6번 같은 우연을 거름)


def parse(rows: list) -> list[dict]:
    out, seen = [], set()
    for r in rows or []:
        t = str(r.get("ticker") or "").upper().replace(".", "-")
        n = int(r.get("mentions") or 0)
        if not re.fullmatch(r"[A-Z][A-Z\-]{0,6}", t) or n <= 0 or t in seen:
            continue
        seen.add(t)
        p, rk = r.get("mentions_24h_ago"), r.get("rank_24h_ago")
        out.append({"t": t, "n": html.unescape(str(r.get("name") or "")), "m": n, "p": int(p) if p is not None else None,
                    "up": int(r.get("upvotes") or 0), "pr": int(rk) if rk else None})
    out.sort(key=lambda r: -r["m"])
    return [{**r, "r": i + 1} for i, r in enumerate(out)]


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def refresh(day: str) -> dict:
    """새로 받아 저장. 실패하면 문제로 적고 지난 결과를 돌려줌."""
    old = load()
    try:
        rows = []
        for p in range(1, PAGES + 1):
            rows += http_get(URL.format(p), headers={"Accept": "application/json"}).json().get("results") or []
        got = parse(rows)
        if len(got) < 10:
            raise RuntimeError(f"종목이 {len(got)}개뿐이에요")
    except Exception as ex:  # noqa: BLE001
        PROBLEMS.append(f"미국 개미 관심 종목: {type(ex).__name__}: {str(ex)[:160]}")
        FAILED.add("미국 개미")
        return {**old, "stale": True} if old.get("rows") else {}
    days = {**(old.get("days") or {}), day: [r["t"] for r in got[:TOP]]}
    new = {"d": day, "rows": got, "days": dict(sorted(days.items())[-KEEP_DAYS:])}
    FILE.write_text(json.dumps(new, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return new


def build(raw: dict, uni: dict, seohak: dict | None, skip=()) -> dict:
    """화면용: 상위 20, 갑자기 늘어난 종목, 서학개미와 겹치는 종목.

    skip(config의 reddit_skip)은 일상 단어·주식 용어와 글자가 같은 티커. 기록에는 그대로 두고 화면에서만 뺌."""
    if not raw or not raw.get("rows"):
        return {}
    skip = {str(t) for t in skip or ()}
    cut = [r["t"] for r in raw["rows"][:50] if r["t"] in skip]
    src = [{**r, "r": i + 1} for i, r in enumerate(r for r in raw["rows"] if r["t"] not in skip)]
    if not src:
        return {}
    days = sorted((k, [t for t in v if t not in skip]) for k, v in (raw.get("days") or {}).items())

    def streak(t):
        k = 0
        for _, ts in reversed(days):
            if t not in ts[:10]:
                break
            k += 1
        return k

    s = seohak or {}
    rank = lambda k: {r["t"]: i + 1 for i, r in enumerate(s.get(k) or []) if r.get("t")}  # noqa: E731
    wk, sell, hold = rank("wk"), rank("wk_sell"), rank("hold")
    rows = [{**r, "ko": (uni.get(r["t"]) or {}).get("n") or r["n"], "s": "ETF" if (uni.get(r["t"]) or {}).get("etf") else (uni.get(r["t"]) or {}).get("s"),
             "in": r["t"] in uni, "st": streak(r["t"]), "wk": wk.get(r["t"]), "sell": sell.get(r["t"]), "hold": hold.get(r["t"])} for r in src]
    hot = sorted((r for r in rows if r["m"] >= MIN_HOT and r["p"] is not None and r["m"] >= r["p"] * 1.5), key=lambda r: -(r["m"] - r["p"]))[:8]
    both = [r for r in rows[:50] if r["wk"] or r["sell"] or r["hold"]]
    known = [r for r in src if r["p"] is not None]
    return {"d": raw["d"], "stale": bool(raw.get("stale")), "top": rows[:TOP], "hot": hot, "both": both[:10], "nboth": len(both), "has_kr": bool(s),
            "sum": sum(r["m"] for r in known), "psum": sum(r["p"] for r in known), "n": len(days), "cut": cut}
