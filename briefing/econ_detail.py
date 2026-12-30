"""물가·고용 자세히 보기 + 실질금리와 기대 물가 (모두 FRED)."""
from .macro import _series
from .util import PROBLEMS

# (FRED 기호, 화면 이름, 짧은 설명). 전년비는 계절조정 안 한 지수로 계산해야 발표 숫자와 같음
CPI = [("CUUR0000SAH1", "주거비", "월세·집주인 환산 임대료"), ("CUUR0000SAF1", "식품", "장보기·외식"), ("CUUR0000SA0E", "에너지", "휘발유·전기·가스"),
       ("CUUR0000SACL1E", "상품", "차·옷·가전 (식품·에너지 빼고)"), ("CUUR0000SAS4", "교통 서비스", "자동차 보험·수리·항공료"), ("CUUR0000SAM", "의료", "병원비·약값")]


def yoy(obs: list) -> list[tuple]:
    """1년 전 같은 달과 비교한 상승률(%). 빠진 달(2025년 10월처럼 발표가 없던 달)이 있어서 순서가 아니라 날짜로 맞춤."""
    m = {d[:7]: v for d, v in obs}
    return [(ym, round((v / m[p] - 1) * 100, 2)) for ym, v in sorted(m.items()) if (p := f"{int(ym[:4]) - 1}{ym[4:]}") in m]


def diffs(obs: list) -> list[tuple]:
    """바로 앞 달과의 차이. 앞 달이 비어 있으면 뺌."""
    m, out = {d[:7]: v for d, v in obs}, []
    for ym, v in sorted(m.items()):
        y, k = int(ym[:4]), int(ym[5:])
        p = f"{y - (k == 1)}-{(k - 2) % 12 + 1:02d}"
        if p in m:
            out.append((ym, round(v - m[p], 1)))
    return out


def _try(sid, days):
    try:
        return _series(sid, days)
    except Exception as e:  # noqa: BLE001
        PROBLEMS.append(f"FRED {sid}: {type(e).__name__}")  # 주소에 키가 들어 있어서 오류 글은 남기지 않음
        return []


def prices_jobs() -> dict:
    head, core = yoy(_series("CPIAUCNS", 1200)), yoy(_try("CPILFENS", 1200))
    if not head:
        raise RuntimeError("CPI 자료가 비어 있어요")
    items = []
    for sid, name, sub in CPI:
        y = dict(yoy(_try(sid, 560)))
        if head[-1][0] in y:
            items.append({"n": name, "s": sub, "v": y[head[-1][0]]})
    jobs, wage = diffs(_try("PAYEMS", 800)), yoy(_try("CES0500000003", 800))
    un = [(d[:7], v) for d, v in _try("UNRATE", 420)]
    return {"cpi": head[-25:], "core": core[-25:], "items": sorted(items, key=lambda x: -x["v"]), "jobs": jobs[-24:], "un": un, "wage": wage[-13:]}


def real_rates() -> dict:
    real, infl = dict(_series("DFII10", 740)), dict(_series("T10YIE", 740))
    ds = sorted(real.keys() & infl.keys())
    if len(ds) < 60:
        raise RuntimeError("실질금리 자료가 모자라요")
    return {"d": ds, "real": [real[x] for x in ds], "infl": [infl[x] for x in ds]}
