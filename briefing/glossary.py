"""용어사전 묶음. 용어를 추가하려면 glossary_a/b/c.py 목록에 한 줄 더 넣으면 됩니다."""
from .glossary_a import TERMS as A
from .glossary_b import TERMS as B
from .glossary_c import TERMS as C
from .glossary_ex_a import EX as EA
from .glossary_ex_b import EX as EB
from .glossary_ex_c import EX as EC

EXAMPLES = {**EA, **EB, **EC}

CATEGORIES = ["경제지표", "연준·통화정책", "금리·채권", "매크로", "기업·재무", "밸류에이션",
              "주식시장", "ETF·수급", "공시·규제", "옵션·파생", "기술적 분석", "심리·지표", "투자전략"]


def all_terms() -> list[dict]:
    out = []
    for i, (cat, term, en, desc) in enumerate(A + B + C):
        out.append({"id": f"t{i}", "c": cat, "t": term, "e": en, "d": desc, "x": EXAMPLES.get(term, "")})
    return out
