"""주요 일정 모음: FOMC, 경제지표 발표, 실적 발표, 휴장·조기폐장, 옵션 만기, 13F 마감.

FOMC와 휴장일은 연준·NYSE 공식 발표를 옮겨 적은 것이에요 (해가 바뀌면 이 목록을 새로 채워야 해요).
"""
from datetime import date, datetime, time, timedelta

from .util import KST, NY

# 연준 2026-12, 2027 일정 (2026-11-12 수정 발표 반영). 값: (결정 발표 여부, 경제전망·점도표 여부)
FOMC = {
    "2026-12-09": (True, True),
    "2027-01-27": (True, False), "2027-03-17": (True, True), "2027-04-28": (True, False),
    "2027-06-09": (True, True), "2027-07-28": (True, False), "2027-09-15": (True, True),
    "2027-10-27": (False, False), "2027-11-17": (True, False), "2028-01-26": (True, False),
}
# NYSE 휴장일과 조기폐장(오후 1시)
HOLIDAYS = {
    "2026-12-25": "크리스마스", "2027-01-01": "새해 첫날", "2027-01-18": "마틴 루서 킹 데이",
    "2027-02-15": "대통령의 날", "2027-03-26": "성금요일", "2027-05-31": "메모리얼 데이",
    "2027-06-18": "준틴스 (대체)", "2027-07-05": "독립기념일 (대체)", "2027-09-06": "노동절",
    "2027-11-25": "추수감사절", "2027-12-24": "크리스마스 (대체)",
}
EARLY_CLOSE = {"2026-12-24": "크리스마스 이브", "2027-11-26": "추수감사절 다음 날"}

# 경제지표 보통 발표 시각 (미 동부)
ECON_TIME = {"CPI 소비자물가": (8, 30), "고용보고서(비농업 고용)": (8, 30), "GDP": (8, 30), "PCE 물가·개인소득": (8, 30),
             "PPI 생산자물가": (8, 30), "소매판매": (8, 30), "JOLTS 구인": (10, 0), "신규 실업수당 청구": (8, 30),
             "주택착공·건축허가": (8, 30), "내구재 주문": (8, 30), "산업생산": (9, 15), "미시간대 소비자심리": (10, 0)}
ECON_IMP = {"CPI 소비자물가": 3, "고용보고서(비농업 고용)": 3, "PCE 물가·개인소득": 3, "GDP": 2, "PPI 생산자물가": 2,
            "소매판매": 2, "JOLTS 구인": 2}


# FRED 발표 일정이 아직 다음 해를 싣지 않을 때를 위한 공식 일정 (각 기관이 미리 발표한 날짜를 옮겨 적음).
# 출처: BLS bls.gov/schedule/2027, BEA bea.gov/news/schedule/next-year, Census census.gov/retail/release_schedule.html (2026-12-18 확인)
OFFICIAL_ECON = {
    "CPI 소비자물가": ["2027-01-13", "2027-02-11", "2027-03-10", "2027-04-13", "2027-05-12", "2027-06-10", "2027-07-14", "2027-08-11",
                   "2027-09-14", "2027-10-14", "2027-11-10", "2027-12-10"],
    "고용보고서(비농업 고용)": ["2027-01-08", "2027-02-05", "2027-03-05", "2027-04-02", "2027-05-07", "2027-06-04", "2027-07-02",
                       "2027-08-06", "2027-09-03", "2027-10-08", "2027-11-05", "2027-12-03"],
    "PPI 생산자물가": ["2027-01-14", "2027-02-12", "2027-03-12", "2027-04-14", "2027-05-13", "2027-06-11", "2027-07-15", "2027-08-10",
                   "2027-09-10", "2027-10-15", "2027-11-12", "2027-12-15"],
    "JOLTS 구인": ["2027-01-05", "2027-02-02", "2027-03-09", "2027-03-30", "2027-05-04", "2027-06-02", "2027-06-29", "2027-08-03",
                 "2027-08-31", "2027-10-05", "2027-11-02", "2027-12-01"],
    "GDP": ["2027-01-28", "2027-02-25", "2027-03-31", "2027-04-29", "2027-05-27", "2027-06-25", "2027-07-29", "2027-08-25",
            "2027-09-30", "2027-10-28", "2027-11-24", "2027-12-22"],
    "PCE 물가·개인소득": ["2027-01-28", "2027-02-25", "2027-03-31", "2027-04-29", "2027-05-27", "2027-06-25", "2027-07-29",
                    "2027-08-25", "2027-09-30", "2027-10-28", "2027-11-24", "2027-12-22"],
    "소매판매": ["2027-01-15", "2027-02-17", "2027-03-16", "2027-04-16", "2027-05-14", "2027-06-16", "2027-07-16", "2027-08-16",
             "2027-09-16", "2027-10-15", "2027-11-16"],
}


def _claims_day(d: str) -> bool:
    """신규 실업수당 청구는 목요일 발표. 그 목요일이 휴장일이면 하루 앞 수요일."""
    day = date.fromisoformat(d)
    if d in HOLIDAYS:
        return False
    return day.weekday() == 3 or (day.weekday() == 2 and (day + timedelta(days=1)).isoformat() in HOLIDAYS)


def fill_econ(econ: list[dict], start: date, end: date) -> list[dict]:
    """FRED 일정이 끝난 뒤의 날짜를 공식 일정(OFFICIAL_ECON)과 매주 목요일 실업수당 청구로 채움."""
    econ = [x for x in econ if x["name"] != "신규 실업수당 청구" or _claims_day(x["date"])]  # FRED가 다른 갱신일도 섞어 줌
    last = max((e["date"] for e in econ), default=start.isoformat())
    have = {(e["name"], e["date"]) for e in econ}
    out = list(econ)
    for name, days in OFFICIAL_ECON.items():
        for d in days:
            if last < d <= end.isoformat() and (name, d) not in have:
                out.append({"date": d, "name": name})
    d = date.fromisoformat(last) + timedelta(days=1)
    while d <= end:
        if d.weekday() == 3:  # 목요일. 휴장일이면 하루 앞당김 (추수감사절·새해 등)
            day = d - timedelta(days=1) if d.isoformat() in HOLIDAYS else d
            if ("신규 실업수당 청구", day.isoformat()) not in have:
                out.append({"date": day.isoformat(), "name": "신규 실업수당 청구"})
        d += timedelta(days=1)
    return sorted(out, key=lambda x: x["date"])


def kst_label(d: str, hh: int, mm: int) -> str:
    ny = datetime.combine(date.fromisoformat(d), time(hh, mm), tzinfo=NY)
    k = ny.astimezone(KST)
    return f"한국 {k.month}/{k.day} {k.hour:02d}:{k.minute:02d}"


def _third_friday(y, m):
    d = date(y, m, 15)
    while d.weekday() != 4:
        d += timedelta(days=1)
    return d


def build(start: date, end: date, econ: list[dict], fund_cache: dict, caps: dict, names: dict) -> list[dict]:
    ev = []

    def add(d, typ, title, sub="", t=None, imp=2, ticker=None):
        ev.append({"d": d, "type": typ, "title": title, "sub": sub, "time": t, "imp": imp, "t": ticker})

    for d, (decision, sep) in FOMC.items():
        dd = date.fromisoformat(d)
        if start <= dd <= end:
            if decision:
                add(d, "fed", "FOMC 금리 결정" + (" + 점도표" if sep else ""), "결정 발표 후 30분 뒤 의장 기자회견",
                    kst_label(d, 14, 0), 3)
            else:
                add(d, "fed", "FOMC 회의 (통화정책 전략 논의, 금리 결정 없음)", "", None, 2)
        m = dd + timedelta(days=21)
        if decision and start <= m <= end:
            add(m.isoformat(), "fed", "FOMC 의사록 공개", f"{dd.month}/{dd.day} 회의 내용", kst_label(m.isoformat(), 14, 0), 2)
    for d, nm in HOLIDAYS.items():
        if start <= date.fromisoformat(d) <= end:
            add(d, "holiday", f"미국 증시 휴장 ({nm})", "", None, 3)
    for d, nm in EARLY_CLOSE.items():
        if start <= date.fromisoformat(d) <= end:
            add(d, "holiday", f"조기 폐장 ({nm})", "오후 1시(미 동부) 마감", kst_label(d, 13, 0), 2)
    y, m = start.year, start.month
    while date(y, m, 1) <= end:
        f = _third_friday(y, m)
        if start <= f <= end:
            quad = m in (3, 6, 9, 12)
            add(f.isoformat(), "opex", "쿼드러플 위칭 (선물·옵션 동시 만기)" if quad else "월간 옵션 만기",
                "거래량이 늘고 변동성이 커질 수 있어요", None, 3 if quad else 2)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    for q_end in (date(start.year, 3, 31), date(start.year, 6, 30), date(start.year, 9, 30), date(start.year, 12, 31),
                  date(start.year + 1, 3, 31)):
        dl = q_end + timedelta(days=45)
        while dl.weekday() >= 5 or dl.isoformat() in HOLIDAYS:
            dl += timedelta(days=1)
        if start <= dl <= end:
            add(dl.isoformat(), "etc", "13F 공시 마감", "헤지펀드·기관의 분기 보유 종목이 공개돼요", None, 1)
    for e in econ:
        hh, mm = ECON_TIME.get(e["name"], (8, 30))
        add(e["date"], "econ", e["name"], "", kst_label(e["date"], hh, mm), ECON_IMP.get(e["name"], 1))
    for t, c in fund_cache.items():
        d = c.get("earn")
        if not d or not (start <= date.fromisoformat(d) <= end) or t not in names:
            continue
        cap = caps.get(t) or 0
        add(d, "earn", f"{t} 실적", f"{names[t]} · {c.get('earn_when', '')}{' (예정일 추정)' if c.get('earn_est') else ''}",
            None, 3 if cap > 2e11 else (2 if cap > 3e10 else 1), t)
    ev.sort(key=lambda x: (x["d"], -x["imp"], x["type"]))
    return ev
