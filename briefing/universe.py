"""분석 대상 종목 목록 (히트맵·거래대금·종목발굴·검색에 공통으로 씀).

- S&P 500, 나스닥 100, 다우 30: 위키백과 구성종목 표 (일주일에 한 번 새로 받음)
- SOXX: config.yaml의 목록
- 주요 ETF와 추가 종목: config.yaml의 목록
위키백과를 못 읽으면 지난번에 저장한 목록(state/universe.json)을 씁니다.
"""
import io
import re
import json
from datetime import datetime, timedelta, timezone

import pandas as pd

from . import chain, etf, sec
from .util import PROBLEMS, ROOT, http_get

CACHE = ROOT / "state" / "universe.json"

SECTOR_KO = {
    "Information Technology": "기술", "Communication Services": "커뮤니케이션", "Consumer Discretionary": "경기소비재",
    "Financials": "금융", "Health Care": "헬스케어", "Industrials": "산업재", "Energy": "에너지", "Materials": "소재",
    "Utilities": "유틸리티", "Real Estate": "부동산", "Consumer Staples": "필수소비재",
    # 나스닥100 표는 ICB 분류 이름을 씀
    "Technology": "기술", "Telecommunications": "커뮤니케이션", "Basic Materials": "소재",
}

WIKI = {
    # 묶음: (차례로 시도할 주소들, 최소 종목 수) — 위키백과가 명단을 다른 문서로 옮기는 일이 있어 여러 개를 둠
    "SPY": (["https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"], 400),
    "QQQ": (["https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies", "https://en.wikipedia.org/wiki/Nasdaq-100"], 90),
    "DIA": (["https://en.wikipedia.org/wiki/List_of_Dow_Jones_Industrial_Average_companies",
             "https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average"], 28),
}


def _norm(t: str) -> str:
    return str(t).strip().upper().replace(".", "-")


def _wiki_members(url: str, min_rows: int) -> list[dict]:
    tables = pd.read_html(io.StringIO(http_get(url).text))
    seen = []
    for t in tables:
        if isinstance(t.columns, pd.MultiIndex):
            t.columns = [" ".join(str(x) for x in c if "Unnamed" not in str(x)).strip() for c in t.columns]
        cols = {re.sub(r"\[.*?\]", "", str(c)).strip(): c for c in t.columns}
        seen.append(list(cols)[:6])
        low = {k.lower(): v for k, v in cols.items()}
        sym = next((v for k, v in low.items() if k in ("symbol", "ticker", "ticker symbol")
                    or k.startswith("ticker") or k.startswith("symbol")), None)
        if sym is None or len(t) < min_rows:
            continue
        name = next((v for k, v in low.items() if k in ("security", "company", "company name", "name")), sym)
        sector = next((v for k, v in low.items() if "gics sector" in k or k in ("sector", "icb industry", "industry")), None)
        out = []
        for _, r in t.iterrows():
            out.append({"t": _norm(r[sym]), "n": str(r[name]),
                        "s": SECTOR_KO.get(str(r[sector]).strip(), "") if sector is not None else ""})
        return out
    raise RuntimeError(f"구성종목 표를 찾지 못함 (표 머리글: {seen[:4]})")


def _nasdaq_members() -> list[dict]:
    """위키백과가 안 될 때 쓰는 나스닥 공식 사이트의 나스닥100 명단."""
    j = http_get("https://api.nasdaq.com/api/quote/list-type/nasdaq100", headers={"Accept": "application/json"}, retries=1).json()
    rows = j["data"]["data"]["rows"]
    if len(rows) < 90:
        raise RuntimeError(f"나스닥 명단이 {len(rows)}개뿐임")
    return [{"t": _norm(r["symbol"]), "n": re.sub(r"\s+(Class [A-Z] )?(Common|Ordinary) S.*$", "", r["companyName"]), "s": ""} for r in rows]


def _members(g: str) -> list[dict]:
    urls, min_rows = WIKI[g]
    err = None
    for url in urls:
        try:
            return _wiki_members(url, min_rows)
        except Exception as e:  # noqa: BLE001
            err = e
    if g == "QQQ":
        return _nasdaq_members()
    raise err


def _load_cache() -> dict:
    if CACHE.exists():
        try:
            return json.loads(CACHE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    return {}


def build(cfg: dict) -> dict:
    """반환: {티커: {"n": 이름, "s": 섹터, "g": [소속 그룹], "etf": bool}}"""
    cache = _load_cache()
    fresh = False
    if cache.get("updated"):
        age = datetime.now(timezone.utc) - datetime.fromisoformat(cache["updated"])
        fresh = age < timedelta(days=7)
    members = cache.get("members", {})
    # 일주일이 안 됐어도 비어 있는 명단은 바로 다시 받음 (안 그러면 히트맵이 일주일 동안 빔)
    todo = [g for g in WIKI if not fresh or len(members.get(g) or []) < WIKI[g][1]]
    if todo:
        new = {}
        for g in todo:
            try:
                new[g] = _members(g)
            except Exception as e:  # noqa: BLE001
                PROBLEMS.append(f"구성종목 {g}: {str(e)[:100]} (지난 목록 사용)")
                if g in members:
                    new[g] = members[g]
        if new:
            members = {**members, **new}
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            stamp = cache["updated"] if fresh else datetime.now(timezone.utc).isoformat()
            CACHE.write_text(json.dumps({"updated": stamp, "members": members},
                                        ensure_ascii=False), encoding="utf-8")

    uni: dict[str, dict] = {}

    def add(t, n, s, g, etf=False):
        t = _norm(t)
        u = uni.setdefault(t, {"n": n, "s": s, "g": [], "etf": etf})
        if s and not u["s"]:
            u["s"] = s
        if g not in u["g"]:
            u["g"].append(g)

    for g in ("SPY", "QQQ", "DIA"):
        for m in members.get(g, []):
            add(m["t"], m["n"], m["s"], g)
    for t in cfg.get("soxx_members", []):
        add(t, t, "기술", "SOXX")
    for t, n in cfg.get("popular_etfs", {}).items():
        add(t, n, "ETF", "ETF", etf=True)
    for t in cfg.get("extra_stocks", []):
        add(t, t, "", "EXTRA")
    for c in etf.categories(cfg):  # ETF 투자 화면의 종목
        for t, n in c["l"]:
            if t not in uni:
                add(t, n, *(("", "EXTRA") if c["single"] else ("ETF", "ETF")), etf=not c["single"])
    for ts in (cfg.get("themes") or {}).values():
        for t in ts:
            add(str(t), str(t), "", "EXTRA")
    for t in chain.tickers(cfg["valuechain"]):  # 테마 사전의 미국 종목
        add(t, t, "", "EXTRA")
    # 섹터 대장주는 반드시 포함
    for v in cfg["sectors"].values():
        for t in v["leaders"]:
            add(t, t, v["name"], "EXTRA")
    # 섹터가 비어 있으면 S&P 표의 섹터로 채우기
    sp_sector = {m["t"]: m["s"] for m in members.get("SPY", [])}
    for t, u in uni.items():
        if not u["s"]:
            u["s"] = sp_sector.get(t, "기타")
    # 이름이 없는 종목은 SEC 회사 목록의 이름으로 채우기
    for t, u in uni.items():
        if u["n"] == t and not u.get("etf"):
            try:
                info = sec.cik_info(sec.ticker_to_cik(t))
                if info:
                    u["n"] = re.sub(r"\s*/\s*\w{2,3}\s*/?$", "", info[1]).title()  # 끝의 "/DE/"(등록 주) 떼기
            except Exception:  # noqa: BLE001
                break
    return uni
