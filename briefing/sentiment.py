"""심리·수급 화면 자료: 시장 폭, AAII 개인투자자 심리 조사, CFTC COT(선물 포지션).

- 시장 폭: 이미 받은 S&P500 종목 주가로 계산 (추가 요청 없음). 날마다 state/breadth.json에 쌓아 추이를 그림
- AAII: aaii.com 공개 결과 표 (매주 목요일 발표). 못 받으면 state/aaii.json에 저장한 지난 값을 씀
- COT: CFTC 공식 공개 API (매주 금요일 발표, 화요일 기준 자료). 투기 세력(비상업) 순포지션
"""
import json
import re
from datetime import date

from .util import ROOT, http_get

BREADTH_FILE = ROOT / "state" / "breadth.json"
AAII_FILE = ROOT / "state" / "aaii.json"

# AAII가 밝힌 1987년부터의 장기 평균 (%)
AAII_AVG = {"bull": 37.5, "neutral": 31.5, "bear": 31.0}

AAII_URL = "https://www.aaii.com/sentimentsurvey/sent_results"
COT_URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"  # Legacy, 선물만
# (CFTC 시장 코드, 화면 이름, 1계약이 무엇인지)
COT_MARKETS = [
    ("13874A", "S&P500 (E-mini)", "주가지수"),
    ("209742", "나스닥100 (E-mini)", "주가지수"),
    ("239742", "러셀2000 (E-mini)", "주가지수"),
    ("043602", "미국 10년물 국채", "금리"),
    ("098662", "달러인덱스", "외환"),
    ("099741", "유로", "외환"),
    ("097741", "엔화", "외환"),
    ("088691", "금", "원자재"),
    ("067651", "WTI 원유", "원자재"),
    ("133741", "비트코인", "가상자산"),
]


# ── 시장 폭 ─────────────────────────────────
def breadth(rows: list[dict], met: dict, day: str | None) -> dict:
    """S&P500 종목 가운데 20·50·200일선 위에 있는 비율, 52주 신고가·신저가 수, 상승·하락 수."""
    spx = [r for r in rows if "SPY" in (r.get("g") or []) and not r.get("etf") and not r.get("dup")]
    if not spx:
        return {}
    out = {"n": len(spx)}
    for n in (20, 50, 200):
        have = [r for r in spx if r.get(f"ma{n}")]
        out[f"a{n}"] = round(sum(1 for r in have if r["p"] > r[f"ma{n}"]) / len(have) * 100, 1) if have else None
    out["up"] = sum(1 for r in spx if (r.get("ch") or 0) > 0)
    out["down"] = sum(1 for r in spx if (r.get("ch") or 0) < 0)
    hi = lo = 0
    for r in spx:
        m = met.get(r["t"]) or {}
        if m.get("hi52") and r["p"] >= m["hi52"]:
            hi += 1
        if m.get("lo52") and r["p"] <= m["lo52"]:
            lo += 1
    out["hi"], out["lo"] = hi, lo
    out["hist"] = _breadth_hist(out, day)
    return out


def _breadth_hist(today: dict, day: str | None) -> list[dict]:
    try:
        hist = json.loads(BREADTH_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = []
    if day:
        hist = [h for h in hist if h["d"] != day]
        hist.append({"d": day, **{k: today.get(k) for k in ("a20", "a50", "a200", "hi", "lo", "up", "down")}})
        hist = sorted(hist, key=lambda h: h["d"])[-260:]
        BREADTH_FILE.write_text(json.dumps(hist, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return hist[-120:]


def breadth_say(b: dict) -> str:
    a = b.get("a200")
    if a is None:
        return ""
    if a >= 70:
        return "대부분의 종목이 장기 상승 추세예요. 시장 전체가 튼튼한 편이에요."
    if a >= 50:
        return "절반 넘는 종목이 장기 상승 추세예요. 보통 수준이에요."
    if a >= 30:
        return "장기 상승 추세인 종목이 절반이 안 돼요. 지수가 올라도 소수 대형주가 끄는 장일 수 있어요."
    return "대부분의 종목이 장기 하락 추세예요. 과거에는 이런 바닥권에서 반등이 나오기도 했어요."


# ── AAII ───────────────────────────────────
_MON = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def _aaii_date(text: str, today: date) -> str | None:
    m = re.match(r"([A-Z][a-z]{2})\w*\s+(\d{1,2})(?:,?\s*(\d{4}))?", text.strip())
    if not m or m[1] not in _MON:
        return None
    mon, day = _MON[m[1]], int(m[2])
    year = int(m[3]) if m[3] else (today.year if mon <= today.month else today.year - 1)
    try:
        return date(year, mon, day).isoformat()
    except ValueError:
        return None


def parse_aaii(html: str, today: date) -> list[dict]:
    """결과 표에서 (날짜, 낙관, 중립, 비관) 줄을 읽음. 최신이 맨 앞."""
    from bs4 import BeautifulSoup
    out = []
    for tr in BeautifulSoup(html, "lxml").select("tr"):
        tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        if len(tds) != 4 or "%" not in tds[1]:
            continue
        d = _aaii_date(tds[0], today)
        try:
            bull, neu, bear = (float(x.replace("%", "").strip()) for x in tds[1:])
        except ValueError:
            continue
        if d:
            out.append({"d": d, "bull": bull, "neutral": neu, "bear": bear})
    return out


def aaii(today: date) -> dict:
    """최근 결과 + 저장해 둔 기록. 사이트가 막혀도 지난 기록으로 화면을 채움."""
    try:
        hist = json.loads(AAII_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = []
    err = None
    try:
        rows = parse_aaii(http_get(AAII_URL, headers={"Accept": "text/html", "Accept-Language": "en-US,en;q=0.9"}).text, today)
        if not rows:
            raise ValueError("결과 표를 찾지 못했어요")
        by = {h["d"]: h for h in hist}
        by.update({r["d"]: r for r in rows})
        hist = sorted(by.values(), key=lambda h: h["d"])[-260:]
        AAII_FILE.write_text(json.dumps(hist, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        err = e
    if not hist:
        raise err or ValueError("자료 없음")
    last = hist[-1]
    out = {**last, "spread": round(last["bull"] - last["bear"], 1), "avg": AAII_AVG, "hist": hist[-52:],
           "stale": err is not None}
    if len(hist) >= 2:
        out["prev"] = hist[-2]
    return out


def aaii_say(a: dict) -> str:
    s = a.get("spread")
    if s is None:
        return ""
    if a["bear"] >= 50:
        return "비관이 50%를 넘었어요. 드문 수준이라 역발상으로는 오히려 바닥 신호로 보기도 해요."
    if a["bull"] >= 50:
        return "낙관이 50%를 넘었어요. 개인들이 들떠 있어서 역발상으로는 조심할 때로 봐요."
    if s <= -10:
        return "비관이 낙관보다 많아요. 개인투자자들이 겁을 먹은 상태예요."
    if s >= 10:
        return "낙관이 비관보다 많아요. 개인투자자들이 자신감 있는 상태예요."
    return "낙관과 비관이 비슷해요. 뚜렷한 쏠림이 없어요."


# ── COT ────────────────────────────────────
def cot(weeks: int = 156) -> list[dict]:
    """시장마다 최근 3년 주간 자료로 투기 세력 순포지션과 '3년 중 어디쯤인지'(COT 지수)를 계산."""
    codes = ",".join(f"'{c}'" for c, _, _ in COT_MARKETS)
    params = {
        "$select": "cftc_contract_market_code,report_date_as_yyyy_mm_dd,open_interest_all,noncomm_positions_long_all,"
                   "noncomm_positions_short_all,change_in_noncomm_long_all,change_in_noncomm_short_all",
        "$where": f"cftc_contract_market_code in({codes})",
        "$order": "report_date_as_yyyy_mm_dd DESC",
        "$limit": str(weeks * len(COT_MARKETS) + 50),
    }
    data = http_get(COT_URL, params=params, timeout=40).json()
    by: dict[str, list] = {}
    for x in data:
        by.setdefault(x["cftc_contract_market_code"].strip(), []).append(x)
    out = []
    for code, name, kind in COT_MARKETS:
        rs = sorted(by.get(code, []), key=lambda x: x["report_date_as_yyyy_mm_dd"])[-weeks:]
        if not rs:
            continue
        f = lambda x, k: float(x.get(k) or 0)  # noqa: E731
        nets = [f(x, "noncomm_positions_long_all") - f(x, "noncomm_positions_short_all") for x in rs]
        last = rs[-1]
        lo, hi = min(nets), max(nets)
        chg = f(last, "change_in_noncomm_long_all") - f(last, "change_in_noncomm_short_all")
        oi = f(last, "open_interest_all")
        out.append({"code": code, "name": name, "kind": kind, "d": last["report_date_as_yyyy_mm_dd"][:10],
                    "net": round(nets[-1]), "chg": round(chg), "oi": round(oi),
                    "net_oi": round(nets[-1] / oi * 100, 1) if oi else None,
                    "idx": round((nets[-1] - lo) / (hi - lo) * 100) if hi > lo else None,
                    "spark": [round(v) for v in nets[-52:]]})
    if not out:
        raise ValueError("COT 자료가 비었어요")
    return out


# ── 섹터 로테이션 ───────────────────────────
def rotation(frames: dict, sectors: dict, bench: str = "SPY") -> list[dict]:
    """섹터 ETF의 1주·1달·3달·올해 수익률과 S&P500(SPY) 대비 차이. 3달·1달 상대 성과로 네 단계로 나눔."""
    def rets(t):
        df = frames.get(t)
        if df is None or len(df) < 70:
            return None
        c = df["Close"].dropna()
        r = lambda n: float((c.iloc[-1] / c.iloc[-1 - n] - 1) * 100)  # noqa: E731
        ytd = c[c.index.year == c.index[-1].year]
        return {"w": r(5), "m1": r(21), "m3": r(63), "ytd": float((c.iloc[-1] / ytd.iloc[0] - 1) * 100) if len(ytd) > 1 else None}
    base = rets(bench)
    if not base:
        raise ValueError("SPY 가격이 없어요")
    out = []
    for etf, v in sectors.items():
        x = rets(etf)
        if not x:
            continue
        rel1, rel3 = x["m1"] - base["m1"], x["m3"] - base["m3"]
        stage = ("주도" if rel3 >= 0 and rel1 >= 0 else "약해지는 중" if rel3 >= 0 else "살아나는 중" if rel1 >= 0 else "뒤처짐")
        out.append({"etf": etf, "name": v["name"], **{k: round(val, 2) if val is not None else None for k, val in x.items()},
                    "rel1": round(rel1, 2), "rel3": round(rel3, 2), "stage": stage})
    out.sort(key=lambda r: -r["rel3"])
    return out + [{"etf": bench, "name": "S&P500", "bench": True, **{k: round(val, 2) if val is not None else None for k, val in base.items()}}]
