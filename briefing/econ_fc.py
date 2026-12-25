"""경제지표 발표 예상치(시장 컨센서스)와 이전 값.

ForexFactory가 공개하는 주간 일정 JSON(nfs.faireconomy.media)에서 미국(USD) 지표만 받아요.
이번 주 것만 주기 때문에 받은 값은 state/econ_fc.json에 모아 두고, 지난 일정은 21일 뒤에 지워요.
FRED 발표 일정(macro.release_calendar)의 한글 이름과 같은 날짜끼리 짝지어 일정 화면에 붙여요.
"""
import json
from datetime import date, datetime, timedelta

from .util import KST, NY, ROOT, http_get

FILE = ROOT / "state" / "econ_fc.json"
URLS = ["https://nfs.faireconomy.media/ff_calendar_thisweek.json"]  # 다음 주 파일은 공개되지 않음 (404)

# ForexFactory 지표 이름 → (한글 이름, 묶을 FRED 일정 이름). 앞에서부터 먼저 맞는 것을 씀
NAMES = [
    ("Core CPI m/m", "근원 CPI 전월비", "CPI 소비자물가"), ("Core CPI y/y", "근원 CPI 전년비", "CPI 소비자물가"),
    ("CPI m/m", "CPI 전월비", "CPI 소비자물가"), ("CPI y/y", "CPI 전년비", "CPI 소비자물가"),
    ("Non-Farm Employment Change", "비농업 고용 증가", "고용보고서(비농업 고용)"),
    ("Unemployment Rate", "실업률", "고용보고서(비농업 고용)"),
    ("Average Hourly Earnings m/m", "평균 시급 전월비", "고용보고서(비농업 고용)"),
    ("Core PCE Price Index m/m", "근원 PCE 물가 전월비", "PCE 물가·개인소득"),
    ("Core PCE Price Index y/y", "근원 PCE 물가 전년비", "PCE 물가·개인소득"),
    ("PCE Price Index m/m", "PCE 물가 전월비", "PCE 물가·개인소득"), ("PCE Price Index y/y", "PCE 물가 전년비", "PCE 물가·개인소득"),
    ("Personal Income m/m", "개인소득 전월비", "PCE 물가·개인소득"), ("Personal Spending m/m", "개인소비 전월비", "PCE 물가·개인소득"),
    ("Advance GDP q/q", "GDP 속보치 (연율)", "GDP"), ("Prelim GDP q/q", "GDP 잠정치 (연율)", "GDP"), ("Final GDP q/q", "GDP 확정치 (연율)", "GDP"),
    ("GDP q/q", "GDP (연율)", "GDP"),
    ("Core PPI m/m", "근원 PPI 전월비", "PPI 생산자물가"), ("PPI m/m", "PPI 전월비", "PPI 생산자물가"),
    ("Core Retail Sales m/m", "근원 소매판매", "소매판매"), ("Retail Sales m/m", "소매판매 전월비", "소매판매"),
    ("JOLTS Job Openings", "JOLTS 구인 건수", "JOLTS 구인"),
    ("Unemployment Claims", "신규 실업수당 청구", "신규 실업수당 청구"),
    ("Building Permits", "건축허가", "주택착공·건축허가"), ("Housing Starts", "주택착공", "주택착공·건축허가"),
    ("Core Durable Goods Orders m/m", "근원 내구재 주문", "내구재 주문"), ("Durable Goods Orders m/m", "내구재 주문", "내구재 주문"),
    ("Industrial Production m/m", "산업생산 전월비", "산업생산"),
    ("Prelim UoM Consumer Sentiment", "미시간대 소비자심리 (예비)", "미시간대 소비자심리"),
    ("Revised UoM Consumer Sentiment", "미시간대 소비자심리 (확정)", "미시간대 소비자심리"),
    ("Prelim UoM Inflation Expectations", "미시간대 기대인플레이션 (예비)", "미시간대 소비자심리"),
    ("Revised UoM Inflation Expectations", "미시간대 기대인플레이션 (확정)", "미시간대 소비자심리"),
    ("ISM Manufacturing PMI", "ISM 제조업 지수", None), ("ISM Services PMI", "ISM 서비스업 지수", None),
    ("ADP Non-Farm Employment Change", "ADP 민간 고용", None), ("CB Consumer Confidence", "콘퍼런스보드 소비자신뢰", None),
    ("Federal Funds Rate", "기준금리 결정", None), ("Empire State Manufacturing Index", "뉴욕 제조업 지수", None),
    ("Philly Fed Manufacturing Index", "필라델피아 제조업 지수", None), ("Existing Home Sales", "기존 주택 판매", None),
    ("New Home Sales", "신규 주택 판매", None), ("Trade Balance", "무역수지", None),
]


RAW: list[dict] = []  # 이번 실행에서 받은 원래 일정 (연준 인사 연설 일정은 fedspeak.py가 여기서 찾음)


def _name(title: str):
    for en, ko, grp in NAMES:
        if title.strip().lower() == en.lower():
            return ko, grp
    for en, ko, grp in NAMES:  # "Prelim GDP Price Index q/q" 같은 변형
        if en.lower() in title.lower():
            return ko if title.strip().lower() == en.lower() else title, grp
    return title, None


def parse(rows: list) -> list[dict]:
    out = []
    for r in rows or []:
        if r.get("country") != "USD" or r.get("impact") not in ("High", "Medium"):
            continue
        try:
            t = datetime.fromisoformat(r["date"])
        except (KeyError, ValueError):
            continue
        ny, k = t.astimezone(NY), t.astimezone(KST)
        ko, grp = _name(r.get("title", ""))
        out.append({"d": ny.date().isoformat(), "en": r.get("title", ""), "ko": ko, "grp": grp, "imp": 3 if r["impact"] == "High" else 2,
                    "time": f"한국 {k.month}/{k.day} {k.hour:02d}:{k.minute:02d}" if (ny.hour, ny.minute) != (0, 0) else "",
                    "fc": (r.get("forecast") or "").strip(), "prev": (r.get("previous") or "").strip(),
                    "act": (r.get("actual") or "").strip()})
    return out


def refresh(today: date) -> list[dict]:
    """받은 예상치를 저장된 것과 합쳐서 돌려줌 (날짜순)."""
    try:
        cache = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = []
    got, err = [], None
    for i, u in enumerate(URLS):
        try:
            rows = http_get(u).json()
            RAW.extend(rows)
            got += parse(rows)
        except Exception as ex:  # noqa: BLE001  다음 주 파일은 없을 때가 많음
            if i == 0:
                err = ex
    if err and not got:
        raise err
    key = lambda x: (x["d"], x["en"])  # noqa: E731
    merged = {key(x): x for x in cache}
    for x in got:
        old = merged.get(key(x)) or {}
        merged[key(x)] = {**x, "act": x["act"] or old.get("act", "")}
    keep = (today - timedelta(days=21)).isoformat()
    out = sorted((x for x in merged.values() if x["d"] >= keep), key=lambda x: (x["d"], x["time"], -x["imp"]))
    FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


def attach(events: list[dict], fc: list[dict]) -> None:
    """일정의 경제지표(같은 날짜·같은 묶음)에 예상치 줄을 붙임: ev["x"] = {"rows": [...]}"""
    by = {}
    for x in fc:
        if x.get("grp"):
            by.setdefault((x["d"], x["grp"]), []).append({"n": x["ko"], "fc": x["fc"], "prev": x["prev"], "act": x.get("act", "")})
    for ev in events:
        if ev.get("type") == "econ" and (ev["d"], ev["title"]) in by:
            ev["x"] = {"rows": by[(ev["d"], ev["title"])]}
