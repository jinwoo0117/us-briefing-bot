"""뉴스 '속보' 판정과 같은 사건 묶기.

속보 기준 (하나라도 맞으면 속보)
 1) 영어 제목에 BREAKING / JUST IN / ALERT / FLASH 표시가 있음
 2) 발행한 지 1시간 이내이면서 중요도 3 (전망·칼럼 제목은 제외)
 3) 24시간 안에 나온 시장 사건: 연준 금리결정, 물가(CPI 등)·고용 발표, 관세, 거래정지, 대형주 실적
"""
import math
import re
from collections import Counter
from datetime import datetime, timedelta

# 'flash memory', 'PMI flash'처럼 평범하게 쓰인 낱말은 빼려고, 모두 대문자이거나 제목 맨 앞에 표시처럼 붙은 것만 인정
MARK = [re.compile(r"\b(?:BREAKING|JUST IN|ALERT|FLASH)\b"),
        re.compile(r"^\W*(?:breaking(?: news)?|just in|(?:news |market )?alert|news ?flash|flash)\s*[:|\-–—]", re.I)]

# 전망·해설·투자 조언 글은 사건이 아니므로 뺌
TALK = re.compile(r"\?|what to (?:know|expect|watch)|\b(?:why|how|could|might|may|should|preview|explained|takeaways|roundup|history says|opinion)\b"
                  r"|ahead of|here[’']s|here are|to buy|expected to|set to|likely|bets? on|\bsees?\b|\bforecasts?\b(?! (?:beat|miss))|\boutlook\b|\bby (?:the )?(?:end of )?20\d\d\b|\bdue\b", re.I)
MOVE = r"(?:rose|rises?|fell|falls?|jump\w*|climb\w*|eas(?:es|ed)|cool\w*|accelerat\w*|slow\w*|unchanged|hits?|increase[sd]?|decline[sd]?|drop\w*|tops?|beats?|miss\w*|comes? in|was|grew|add(?:s|ed)|surge\w*)"
BIG = (r"(?:nvidia|apple|microsoft|alphabet|google|amazon|meta|tesla|broadcom|tsmc|taiwan semi\w*|berkshire|eli lilly|lilly|jpmorgan|walmart|netflix|oracle|"
       r"micron|amd|costco|visa|mastercard|palantir|exxon\w*|bank of america|goldman sachs|morgan stanley|johnson & johnson|unitedhealth|asml|salesforce|adobe|intel|qualcomm|nike|fedex)")
EVENTS = [
    ("연준 금리결정", [r"\b(?:fed|fomc|federal reserve)\b(?![’']s).*\b(?:cuts?|raises?|hikes?|holds?|keeps?|leaves?|lowers?|pauses?)\b.*\b(?:rates?|basis points?|steady|unchanged)\b"]),
    ("물가 발표", [r"\b(?:cpi|pce|ppi|consumer prices?|producer prices?|wholesale prices?|inflation)\b.*\b" + MOVE + r"\b.*(?:\d%|\d percent|forecast|expect|estimate|annual|from a year)",
                r"\b(?:cpi|pce|ppi|inflation) (?:report|data)\b.*\b(?:shows?|" + MOVE + r")\b"]),
    ("고용 발표", [r"\b(?:payrolls?|jobs report|unemployment rate|jobless claims|job growth)\b.*\b(?:shows?|" + MOVE + r")\b", r"\b(?:add(?:s|ed)|lost|loses|shed) [\d,]+ jobs\b"]),
    ("관세", [r"\b(?:impos|announc|rais|hik|slap|threaten|delay|paus|str(?:ik|uck)|rul(?:es|ed)|lift|exempt|unveil|sign|doubl|scrap)\w*\b.*\btariffs?\b",
             r"\btariffs?\b.*\b(?:impos|announc|rais|delay|paus|struck|take effect|takes effect|lifted|unveil|doubl|scrap)\w*"]),
    ("거래정지", [r"\btrading (?:is |was )?(?:halt\w*|suspend\w*|suspension)\b", r"\b(?:halts?|suspends?) trading\b", r"\bcircuit breakers?\b.*\btrigger\w*", r"\bshares? (?:are |were )?halted\b"]),
    ("대형주 실적", [r"\b" + BIG + r"\b.*\b(?:earnings|revenue|profit|results|sales|guidance|eps)\b.*\b(?:beat\w*|miss\w*|tops?|topped|exceed\w*|surpass\w*|jump\w*|surg\w*|soar\w*|rises?|rose|falls?|fell|slump\w*|tumbl\w*|raises?|cuts?)\b",
                  r"\b" + BIG + r"\b.*\b(?:beats?|miss(?:es)?|tops?|reports?|posts?|raises?|cuts?|exceeds?)\b.*\b(?:earnings|revenue|profit|results|guidance|eps|estimates|quarter\w*)\b"]),
]
EVENTS = [(k, [re.compile(p, re.I) for p in ps]) for k, ps in EVENTS]


def _when(n):
    try:
        return datetime.fromisoformat(n["time"])
    except (KeyError, TypeError, ValueError):
        return None


def event_kind(title: str):
    """연준 금리결정·물가·고용·관세·거래정지·대형주 실적 가운데 어느 사건인지. 전망·해설 글이거나 해당이 없으면 None."""
    return None if TALK.search(title) else next((k for k, pats in EVENTS if any(p.search(title) for p in pats)), None)


def reason(n: dict, now: datetime):
    """속보면 그 이유를, 아니면 None을 돌려줌."""
    title, t = n.get("title") or "", _when(n)
    if any(p.search(title) for p in MARK):
        return "속보 표시"
    if t and now - t <= timedelta(hours=1) and (n.get("imp") or 0) >= 3 and not TALK.search(title):
        return "1시간 이내 주요 뉴스"
    if (n.get("imp") or 0) >= 2 and (not t or now - t <= timedelta(hours=24)):
        return event_kind(title)
    return None


STOP = set("the a an of to in on for and or as at by with from after before its it is are was were be this that these those but not new says say said will "
           "has have had into over under up down out off more most than u s us stock stocks market markets share shares week year day today report reports "
           "exclusive inc corp how why what who here your you i my we can should buy amid his her their first last next top best big one two three".split())


def outlet(n) -> str:
    """'CNBC 톱뉴스'와 'CNBC 경제'는 같은 언론사로 침."""
    return (n.get("source") or "").split(" ")[0]


def _words(title: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9][a-z0-9.&-]*", re.sub(r"[’']s\b", "", title.lower())):
        w = w.strip(".-")
        if w in STOP or (len(w) < 3 and not w.isdigit()):
            continue
        out.add(w if w[0].isdigit() else re.sub(r"(?:ing|ed|es|s|e)$", "", w) if len(w) > 4 else w)
    return out


def group(news: list[dict]) -> None:
    """여러 언론이 다룬 같은 사건을 하나로. 대표 기사에 also(다른 기사들)·more(다른 언론사 수), 나머지에 dup_of를 적음.
    목록 순서와 번호는 AI 요약의 근거 번호([3])가 가리키므로 바꾸지 않음."""
    ws = [_words(n.get("title") or "") for n in news]
    df = Counter(w for s in ws for w in s)
    idf = lambda w: math.log((len(news) + 1) / df[w])  # noqa: E731  드문 낱말이 겹칠수록 같은 사건일 가능성이 큼
    size = [sum(map(idf, s)) or 1 for s in ws]
    groups: list[list[int]] = []
    for i in range(len(news)):
        for g in groups:
            if any(outlet(news[i]) != outlet(news[j]) and _same(ws[i], ws[j], df, idf, size[i], size[j], news[i], news[j]) for j in g):
                g.append(i)
                break
        else:
            groups.append([i])
    for g in groups:
        if len(g) < 2:
            continue
        lead = max(g, key=lambda i: (bool(news[i].get("top")), bool(news[i].get("brk")), news[i].get("imp") or 0, news[i].get("time") or ""))
        rest = [i for i in g if i != lead]
        news[lead]["also"] = [{k: news[i].get(k) for k in ("source", "link", "ko", "title")} for i in rest]
        news[lead]["more"] = len({outlet(news[i]) for i in rest} - {outlet(news[lead])})
        news[lead]["imp"] = max(news[i].get("imp") or 0 for i in g)
        news[lead]["brk"] = news[lead].get("brk") or next((news[i]["brk"] for i in rest if news[i].get("brk")), None)
        for i in rest:
            news[i]["dup_of"] = lead


def _same(a, b, df, idf, sa, sb, na, nb) -> bool:
    both = a & b
    if len(both) < 3:
        return False
    ta, tb = _when(na), _when(nb)
    if ta and tb and abs(ta - tb) > timedelta(hours=24):
        return False
    score = sum(map(idf, both)) / min(sa, sb)
    rare = sum(1 for w in both if df[w] <= 3)  # 제품·회사 이름처럼 오늘 뉴스에서 거의 이 사건에만 나온 낱말
    return score >= 0.5 or (score >= 0.34 and rare >= 2)


def mark(news: list[dict], now: datetime) -> None:
    for n in news:
        n["brk"] = reason(n, now)
    group(news)


def leads(news: list[dict]) -> list[dict]:
    """화면에 보일 기사: 묶인 기사는 대표만, 속보를 맨 위로 (나머지 순서는 그대로)."""
    return sorted((n for n in news if n.get("dup_of") is None), key=lambda n: not n.get("brk"))
