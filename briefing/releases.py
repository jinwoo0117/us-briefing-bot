"""경제지표 속 보기: 고용·소매판매·생산자물가·PCE 물가·GDP가 발표될 때 무엇이 늘고 줄었는지 (모두 FRED).
CPI는 '물가와 고용' 카드(econ_detail.py)에 있음. 기호는 2026-12-30에 FRED 사이트에서 하나씩 확인함."""
from .econ_detail import diffs, yoy
from .macro import _series
from .util import PROBLEMS

# k: 화면 단추 순서 / ev: 일정(events)의 지표 이름 / how: diff(늘어난 수) · pct(전달 대비 %) · raw(값 그대로)
# items: (FRED 기호, 이름, 짧은 설명)
SPECS = [
    {"k": "jobs", "n": "고용", "ev": "고용보고서(비농업 고용)", "how": "diff", "head": "PAYEMS", "items": [
        ("USEHS", "교육·의료", "병원·돌봄·사립학교"), ("USPBS", "전문·사무 서비스", "컨설팅·IT·파견"), ("USTPU", "유통·운송", "소매·도매·물류·전기가스"),
        ("USLAH", "여가·숙박", "식당·호텔·공연"), ("USGOVT", "정부", "연방·주·지방, 공립학교"), ("USCONS", "건설", "주택·건물·토목"), ("MANEMP", "제조업", "공장"),
        ("USFIRE", "금융", "은행·보험·부동산"), ("USINFO", "정보", "통신·방송·소프트웨어"), ("USMINE", "광업", "석유·가스·광산"), ("USSERV", "그 밖의 서비스", "수리·미용·단체")]},
    {"k": "retail", "n": "소매판매", "ev": "소매판매", "how": "pct", "head": "RSAFS", "yoy": "RSAFS", "items": [
        ("RSMVPD", "자동차", "차·부품 판매점"), ("RSNSR", "온라인", "인터넷 쇼핑"), ("RSFSDP", "외식", "식당·술집"), ("RSDBS", "식료품", "슈퍼마켓"),
        ("RSGMS", "종합 매장", "대형마트·백화점"), ("RSGASS", "주유소", "기름값 영향이 커요"), ("RSBMGESD", "건축 자재", "집수리·정원"), ("RSHPCS", "건강·화장품", "약국·화장품"),
        ("RSCCAS", "옷", "옷·신발·액세서리"), ("RSFHFS", "가구", "가구·인테리어"), ("RSEAS", "전자제품", "가전 매장"), ("RSSGHBMS", "취미·스포츠", "운동용품·책·악기")]},
    {"k": "ppi", "n": "생산자물가", "ev": "PPI 생산자물가", "how": "pct", "head": "PPIFIS", "core": "PPIFES", "yoy": "PPIFID", "items": [
        ("PPIDES", "에너지", "휘발유·전기·가스"), ("PPIDFS", "식품", "고기·채소·가공식품"), ("WPSFD413", "그 밖의 상품", "식품·에너지 빼고"),
        ("PPITSS", "유통 마진", "도매·소매가 남기는 몫"), ("PPIAWS", "운송·창고", "항공·트럭·보관"), ("PPITWS", "그 밖의 서비스", "금융·의료·숙박")]},
    {"k": "pce", "n": "PCE 물가", "ev": "PCE 물가·개인소득", "how": "pct", "head": "PCEPI", "core": "PCEPILFE", "yoy": "PCEPI", "items": [
        ("DNRGRG3M086SBEA", "에너지", "휘발유·전기·가스"), ("DFXARG3M086SBEA", "식품", "장보기"), ("DDURRG3M086SBEA", "오래 쓰는 물건", "차·가구·가전"),
        ("DSERRG3M086SBEA", "서비스", "주거·의료·외식")]},
    {"k": "gdp", "n": "GDP", "ev": "GDP", "how": "raw", "head": "A191RL1Q225SBEA", "items": [
        ("DSERRY2Q224SBEA", "서비스 소비", "의료·외식·주거"), ("DGDSRY2Q224SBEA", "물건 소비", "차·옷·식품"), ("A008RY2Q224SBEA", "기업 투자", "공장·장비·소프트웨어"),
        ("A011RY2Q224SBEA", "주택 투자", "집 짓기·고치기"), ("A014RY2Q224SBEA", "재고", "창고에 쌓인 물건"), ("A019RY2Q224SBEA", "순수출", "수출 빼기 수입"),
        ("A822RY2Q224SBEA", "정부 지출", "국방·공공사업")]},
]


def change(obs: list, how: str) -> dict:
    """달(YYYY-MM) → 값. 빠진 달이 있으면 그 달과 다음 달은 비워 둠(두 달 치를 한 달 치로 잘못 보이지 않게)."""
    m = {d[:7]: v for d, v in obs}
    if how == "raw":
        return m
    if how == "diff":
        return dict(diffs(obs))
    out = {}
    for ym, v in m.items():
        y, k = int(ym[:4]), int(ym[5:])
        p = m.get(f"{y - (k == 1)}-{(k - 2) % 12 + 1:02d}")
        if p:
            out[ym] = round((v / p - 1) * 100, 2)
    return out


def _get(sid, days):
    try:
        return _series(sid, days)
    except Exception as e:  # noqa: BLE001
        PROBLEMS.append(f"FRED {sid}: {type(e).__name__}")  # 주소에 키가 들어 있어서 오류 글은 남기지 않음
        return []


def one(s: dict, get=_get) -> dict | None:
    """지표 하나. 전체 값이 없거나 같은 달의 세부 항목이 둘도 안 되면 None."""
    days = 500 if s["how"] == "raw" else 200
    head = change(get(s["head"], days), s["how"])
    if not head:
        return None
    yms = sorted(head)
    ym, prev = yms[-1], yms[-2] if len(yms) > 1 else None
    items = []
    for sid, name, sub in s["items"]:
        c = change(get(sid, days), s["how"])
        if ym in c:
            items.append({"n": name, "s": sub, "v": c[ym], "p": c.get(prev)})
    if len(items) < 2:
        return None
    out = {"k": s["k"], "n": s["n"], "ev": s["ev"], "ym": ym, "v": head[ym], "p": head.get(prev), "pym": prev, "miss": len(s["items"]) - len(items),
           "items": sorted(items, key=lambda x: -x["v"])}
    if s.get("core"):
        out["core"] = change(get(s["core"], days), s["how"]).get(ym)
    if s.get("yoy"):
        out["yoy"] = dict(yoy(get(s["yoy"], 560))).get(ym)
    return out


def fetch() -> list[dict]:
    out = [x for x in (one(s) for s in SPECS) if x]
    if not out:
        raise RuntimeError("경제지표 세부 자료가 비어 있어요")
    return out
