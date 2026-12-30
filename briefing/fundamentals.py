"""종목별 재무지표·회사 정보 (야후파이낸스 info) + AI 한국어 회사 소개.

종목 하나에 야후 요청이 1번씩 들어서, 한 번 받은 값은 state/fundamentals.json에 저장하고
14일마다 새로 받습니다. 하루에 최대 MAX_INFO개만 새로 받아서 처음 며칠 동안 시가총액이 큰
종목부터 차례로 채워집니다. 회사 소개(한국어)는 90일마다 새로 만듭니다.
"""
import json
import time
from datetime import date, datetime, timezone

import yfinance as yf

from . import llm
from .util import NY, PROBLEMS, ROOT

CACHE = ROOT / "state" / "fundamentals.json"
INFO_DAYS, AI_DAYS = 14, 90
MAX_INFO, MAX_AI = 160, 80

NUM_FIELDS = [
    "marketCap", "trailingPE", "forwardPE", "priceToSalesTrailing12Months", "priceToBook", "enterpriseToEbitda",
    "trailingPegRatio", "grossMargins", "operatingMargins", "profitMargins", "returnOnEquity", "returnOnAssets",
    "revenueGrowth", "earningsGrowth", "totalRevenue", "ebitda", "netIncomeToCommon", "trailingEps", "forwardEps",
    "totalCash", "totalDebt", "debtToEquity", "currentRatio", "freeCashflow", "operatingCashflow", "dividendRate",
    "payoutRatio", "beta", "targetMeanPrice", "targetHighPrice", "targetLowPrice", "numberOfAnalystOpinions",
    "heldPercentInstitutions", "heldPercentInsiders", "shortPercentOfFloat", "shortRatio", "currentPrice", "fullTimeEmployees",
    "totalAssets", "netExpenseRatio", "yield", "ytdReturn", "fiftyTwoWeekHigh", "fiftyTwoWeekLow",
]
TEXT_FIELDS = ["industry", "sector", "website", "country", "recommendationKey", "category", "fundFamily", "longName"]


def _load() -> dict:
    if CACHE.exists():
        try:
            return json.loads(CACHE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    return {}


def _save(c: dict):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(c, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _age(s) -> int:
    try:
        return (date.today() - date.fromisoformat(s)).days
    except (TypeError, ValueError):
        return 9999


def _parse(info: dict) -> dict:
    fin = {k: info[k] for k in NUM_FIELDS if isinstance(info.get(k), (int, float))}
    txt = {k: info[k] for k in TEXT_FIELDS if isinstance(info.get(k), str)}
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    if info.get("dividendRate") and price:
        fin["divYield"] = info["dividendRate"] / price * 100
    ts = info.get("earningsTimestampStart") or info.get("earningsTimestamp")
    out = {"fin": fin, **txt, "summary": (info.get("longBusinessSummary") or "")[:2500]}
    if ts:
        t = datetime.fromtimestamp(ts, timezone.utc).astimezone(NY)
        out["earn"] = t.date().isoformat()
        out["earn_when"] = "장 전" if t.hour < 12 else ("장 후" if t.hour >= 16 else "장중")
        out["earn_est"] = bool(info.get("isEarningsDateEstimate"))
    return out


def _quarterly(t: str):
    """최근 5개 분기 매출·영업이익·순이익·EPS (야후 분기 손익계산서)."""
    try:
        df = yf.Ticker(t).quarterly_income_stmt
        if df is None or df.empty:
            return None
        rows = {"rev": ["Total Revenue", "Operating Revenue"], "oi": ["Operating Income"],
                "ni": ["Net Income", "Net Income Common Stockholders"], "eps": ["Diluted EPS", "Basic EPS"]}
        out = []
        for col in sorted(df.columns)[-5:]:
            item = {"d": str(col)[:10]}
            for k, names in rows.items():
                for n in names:
                    if n in df.index and df.loc[n, col] == df.loc[n, col]:
                        item[k] = float(df.loc[n, col])
                        break
            out.append(item)
        return out
    except Exception:  # noqa: BLE001
        return None


def sector_medians(cache: dict, uni: dict) -> dict:
    """섹터별 중앙값 (종목 화면에서 '같은 업종 평균'과 비교할 때 씀)."""
    import statistics
    keys = ["trailingPE", "forwardPE", "priceToSalesTrailing12Months", "enterpriseToEbitda", "grossMargins",
            "operatingMargins", "profitMargins", "returnOnEquity", "revenueGrowth"]
    by = {}
    for t, c in cache.items():
        s = (uni.get(t) or {}).get("s")
        if not s or s == "ETF":
            continue
        for k in keys:
            v = (c.get("fin") or {}).get(k)
            if isinstance(v, (int, float)) and (k not in ("trailingPE", "forwardPE") or 0 < v < 500):
                by.setdefault(s, {}).setdefault(k, []).append(v)
    return {s: {k: statistics.median(v) for k, v in d.items() if len(v) >= 5} for s, d in by.items()}


def refresh(uni: dict, caps: dict) -> dict:
    cache = _load()
    order = sorted(uni, key=lambda t: -(caps.get(t) or 0))
    need = [t for t in order if _age(cache.get(t, {}).get("upd")) > INFO_DAYS]
    fails = 0
    for t in need[:MAX_INFO]:
        try:
            info = yf.Ticker(t).info
            if not info or len(info) < 5:
                raise RuntimeError("빈 정보")
            old = cache.get(t, {})
            cache[t] = {**old, **_parse(info), "upd": date.today().isoformat()}
            if info.get("quoteType") != "ETF":
                q = _quarterly(t)
                if q:
                    cache[t]["q"] = q
            fails = 0
        except Exception as e:  # noqa: BLE001
            fails += 1
            if fails >= 5:
                PROBLEMS.append(f"재무 정보: 야후 요청이 연속 실패해 중단 ({str(e)[:60]})")
                break
            time.sleep(5)
        time.sleep(0.7)
    if len(need) > MAX_INFO:
        PROBLEMS.append(f"재무 정보: 아직 {len(need) - MAX_INFO}개 종목은 다음 실행 때 받아요 (하루 {MAX_INFO}개씩)")

    _save(cache)
    return cache


def profiles(cache: dict, uni: dict, caps: dict) -> None:
    """한국어 회사 소개. 무료 AI 한도를 많이 쓰므로 시장 요약이 끝난 뒤에 부릅니다."""
    order = sorted(uni, key=lambda t: -(caps.get(t) or 0))

    def stale(c):
        ko = c.get("ko") or {}
        korean = any("가" <= ch <= "힣" for ch in ko.get("how", ""))
        # 번역에 실패해 영어로 남았거나, AI 없이 간단히 만든 소개는 90일을 기다리지 않고 다시 만듦
        return _age(c.get("ko_date")) > AI_DAYS or not korean or (llm.ai_ready() and not ko.get("one"))

    todo = [t for t in order if cache.get(t, {}).get("summary") and stale(cache[t])
            and not uni.get(t, {}).get("etf")][:MAX_AI]
    for i in range(0, len(todo), 8):
        part = todo[i:i + 8]
        res = llm.company_profiles([{"t": t, "n": uni[t]["n"], "sector": cache[t].get("sector", ""),
                                     "industry": cache[t].get("industry", ""), "summary": cache[t]["summary"][:1400]}
                                    for t in part], llm_cfg())
        if not res:
            break
        for r in res:
            t = r.get("t")
            if t in cache:
                cache[t]["ko"] = {"one": r.get("one", ""), "how": r.get("how", ""), "know": r.get("know", [])[:4]}
                cache[t]["ko_date"] = date.today().isoformat()
    _save(cache)


_CFG = {}


def llm_cfg():
    return _CFG


def set_cfg(cfg):
    _CFG.update(cfg, gemini_models=cfg.get("gemini_models_light") or cfg.get("gemini_models", []))


def stock_files(cache: dict, uni: dict, out_dir, series: dict | None = None, meds: dict | None = None, est: dict | None = None,
                holders: dict | None = None):
    """종목별 JSON 파일 (docs/stocks/티커.json) — 종목 탭에서 필요할 때만 불러옴.
    series: {티커: {"d": [날짜], "c": [종가]}} 1년 주가, meds: 섹터 중앙값"""
    out_dir.mkdir(parents=True, exist_ok=True)
    series, meds = series or {}, meds or {}
    for t in set(cache) | set(series):
        if t not in uni:
            continue
        c = cache.get(t, {})
        data = {k: c.get(k) for k in ("fin", "industry", "sector", "website", "country", "recommendationKey", "category",
                                      "fundFamily", "summary", "ko", "earn", "earn_when", "earn_est", "upd", "q") if c.get(k) is not None}
        if t in series:
            data["px"] = series[t]
        if est and est.get(t):  # 실적 예상치 (estimates.py)
            data["est"] = est[t]
        if holders:  # 이 종목을 가진 투자 대가 (holders.py)
            data["gu"] = {**(holders["by"].get(t) or {"h": [], "x": []}), "n": holders["n"], "asof": holders["asof"], "left": holders["left"]}
        sec = (uni.get(t) or {}).get("s")
        if sec in meds:
            data["med"] = meds[sec]
        (out_dir / f"{t}.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
