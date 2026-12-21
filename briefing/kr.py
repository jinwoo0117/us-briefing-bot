"""국내증시 자료 모으기 (docs/kr.html).

- 지수·환율·밤사이 미국: 야후 (키 필요 없음)
- 시가총액 상위 종목 목록: 네이버 증권 (키 필요 없음). 못 받으면 config.yaml의 kr.fallback_stocks
- 투자자별 매매(외국인·기관·개인): 네이버 증권 표
- 공시: DART 오픈API (GitHub Secrets의 DART_API_KEY가 있을 때만)
- 뉴스: 국내 언론사 RSS
모든 수집은 util.safe로 감싸서 하나가 실패해도 페이지는 만들어짐.
"""
import json
import os
import re
from datetime import timedelta

from bs4 import BeautifulSoup

from . import feeds, market, prices
from .util import PROBLEMS, ROOT, http_get, now_kst

NAVER = "https://m.stock.naver.com/api/stocks/marketValue/{mkt}?page={page}&pageSize={size}"
FLOW = "https://finance.naver.com/sise/investorDealTrendDay.naver?bizdate={day}&sosok={sosok}"
DART = "https://opendart.fss.or.kr/api/list.json"
# 외국인(9000)·기관(1000) 순매수/순매도 상위 종목 표
RANK = "https://finance.naver.com/sise/sise_deal_rank_iframe.naver?sosok={sosok}&investor_gubun={who}&type={side}"


def _n(x):
    """'1,234.5' 같은 글자를 숫자로. 못 바꾸면 None."""
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = re.sub(r"[^0-9.\-+]", "", str(x))
    try:
        return float(s) if s not in ("", "-", "+", ".") else None
    except ValueError:
        return None


def top_stocks(mkt: str, n: int) -> list[dict]:
    """네이버 증권 시가총액 순위. mkt: KOSPI 또는 KOSDAQ. 시가총액은 억 원."""
    out, page = [], 1
    while len(out) < n and page <= 5:
        r = http_get(NAVER.format(mkt=mkt, page=page, size=min(100, n)), headers={"Referer": "https://m.stock.naver.com/"})
        rows = r.json().get("stocks") or []
        if not rows:
            break
        for s in rows:
            code = s.get("itemCode") or s.get("reutersCode") or ""
            if not re.fullmatch(r"\d{6}", code):
                continue  # 우선주 코드(0000Z0 등)나 ETF는 빼지 않지만 6자리 숫자만 받음
            out.append({"code": code, "name": s.get("stockName") or code, "mkt": "KS" if mkt == "KOSPI" else "KQ",
                        "price": _n(s.get("closePrice")), "ch": _n(s.get("fluctuationsRatio")),
                        "cap": _n(s.get("marketValue")), "tv": _n(s.get("accumulatedTradingValue"))})
        page += 1
    if not out:
        raise RuntimeError(f"{mkt} 시가총액 목록이 비어 있어요")
    return out[:n]


# 투자자별 매매동향 표의 열 순서 (네이버): 개인, 외국인, 기관계, 금융투자, 보험, 투신(사모), 은행, 기타금융, 연기금 등, 기타법인
FLOW_COLS = ["ind", "frg", "inst", "fin", "ins", "trust", "bank", "etcfin", "pension", "corp"]
# 프로그램 매매동향 표: 차익(매수·매도·순매수), 비차익(매수·매도·순매수), 전체(매수·매도·순매수)
PROG = "https://finance.naver.com/sise/programDealTrendDay.naver?bizdate={day}&sosok={sosok}&page={page}"


def _day_rows(url: str, pages: int = 3) -> list[tuple[str, list]]:
    """네이버 일별 표(날짜 YY.MM.DD + 숫자 칸들)를 여러 쪽 읽어 [(날짜, [숫자...])]로. 최근 날짜부터."""
    out, seen = [], set()
    for page in range(1, pages + 1):
        r = http_get(url.format(day=now_kst().strftime("%Y%m%d"), page=page), headers={"Referer": "https://finance.naver.com/"})
        r.encoding = "euc-kr"
        for tr in BeautifulSoup(r.text, "lxml").select("tr"):
            tds = [td.get_text(strip=True) for td in tr.find_all("td")]
            if len(tds) < 4 or not re.fullmatch(r"\d{2}\.\d{2}\.\d{2}", tds[0]):
                continue
            day = "20" + tds[0].replace(".", "-")
            if day in seen:
                continue
            seen.add(day)
            out.append((day, [_n(x) for x in tds[1:]]))
    return out


def investor_flows(sosok: str, pages: int = 3) -> list[dict]:
    """네이버 '투자자별 매매동향' (단위: 억 원). sosok: 01 코스피, 02 코스닥. 최근 날짜부터 약 30거래일.
    외국인·기관·개인에 더해 기관 안(금융투자·연기금·투신 …)과 기타법인도 담음."""
    out = []
    for day, v in _day_rows(FLOW.replace("&sosok={sosok}", f"&sosok={sosok}") + "&page={page}", pages):
        if len(v) < 3 or None in v[:3]:
            continue
        out.append({"date": day, **{k: x for k, x in zip(FLOW_COLS, v) if x is not None}})
    if not out:
        raise RuntimeError("투자자별 매매 표를 찾지 못했어요")
    return out


def program_flows(sosok: str, pages: int = 3) -> list[dict]:
    """네이버 '프로그램 매매동향' 순매수 (억 원): 차익(arb)·비차익(non)·전체(tot). 최근 날짜부터."""
    rows = _day_rows(PROG.replace("{sosok}", sosok), pages)
    out = []
    for day, v in rows:
        if len(v) < 9 or v[2] is None or v[5] is None or v[8] is None:
            continue
        out.append({"date": day, "arb": v[2], "non": v[5], "tot": v[8], "buy": v[6], "sell": v[7]})
    if not out:
        raise RuntimeError("프로그램 매매 표를 찾지 못했어요")
    # 표 단위가 백만 원으로 나오는 경우가 있어서, 하루 거래가 너무 크면 억 원으로 바꿈
    if max(abs(r["buy"] or 0) for r in out) > 300000:
        for r in out:
            for k in ("arb", "non", "tot", "buy", "sell"):
                r[k] = round((r[k] or 0) / 100, 1)
    return out


def deal_rank(sosok: str, who: str, side: str, n=10) -> list[dict]:
    """네이버 '외국인·기관 순매매 상위' 표. 금액은 백만 원 → 억 원으로 바꿈."""
    r = http_get(RANK.format(sosok=sosok, who=who, side=side), headers={"Referer": "https://finance.naver.com/"})
    r.encoding = "euc-kr"
    out = []
    for tr in BeautifulSoup(r.text, "lxml").select("tr"):
        a = tr.find("a")
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        nums = [_n(x) for x in tds[1:]]
        if not a or len(nums) < 2 or None in nums[:2]:
            continue
        m = re.search(r"code=(\d{6})", a.get("href", ""))
        out.append({"name": a.get_text(strip=True), "code": m[1] if m else "", "amt": round(nums[1] / 100, 1)})
    if not out:
        raise RuntimeError("순매매 상위 표를 찾지 못했어요")
    return out[:n]


def _try(fn, *args):
    """해외에서 막히는 게 보통인 PC 증권 표: 실패해도 '수집 문제'로 적지 않고 빈 목록."""
    try:
        return fn(*args)
    except Exception:  # noqa: BLE001
        return []


# ── 네이버 모바일 API: 미국 서버(GitHub Actions)에서도 열림. PC 증권(finance.naver.com)은 해외에서 410으로 막힘 ──
MOBILE = "https://m.stock.naver.com/api/{kind}/{code}/{what}"
MOB_H = {"Referer": "https://m.stock.naver.com/", "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"}
FLOW_STATE = ROOT / "state" / "kr_flows.json"


def mobile_market_flow(idx: str) -> tuple[dict, dict]:
    """그날 시장 전체 투자자별 순매수(억 원)와 프로그램 매매(억 원). idx: KOSPI 또는 KOSDAQ. 하루치만 줌."""
    j = http_get(MOBILE.format(kind="index", code=idx, what="integration"), headers=MOB_H).json()
    t, p = j.get("dealTrendInfo") or {}, j.get("programTrendInfo") or {}
    day = lambda b: f"{b[:4]}-{b[4:6]}-{b[6:8]}" if b and len(b) == 8 else None  # noqa: E731
    flow = {"date": day(t.get("bizdate")), "ind": _n(t.get("personalValue")), "frg": _n(t.get("foreignValue")), "inst": _n(t.get("institutionalValue"))}
    prog = {"date": day(p.get("bizdate")), "arb": _n(p.get("indexDifferenceReal")), "non": _n(p.get("indexBiDifferenceReal")), "tot": _n(p.get("indexTotalReal"))}
    if not flow["date"] or None in (flow["ind"], flow["frg"], flow["inst"]):
        raise RuntimeError(f"{idx} 투자자별 매매가 비어 있어요")
    return flow, (prog if prog["date"] and prog["tot"] is not None else None)


def merge_history(key: str, rows: list[dict], keep: int = 60) -> list[dict]:
    """state/kr_flows.json에 날짜별로 쌓아 두고 최근 날짜부터 돌려줌 (모바일 API는 하루치만 줘서)."""
    try:
        st = json.loads(FLOW_STATE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001  파일이 없거나 깨졌으면 새로 시작
        st = {}
    by = {r["date"]: r for r in st.get(key, [])}
    for r in rows:
        by[r["date"]] = {**by.get(r["date"], {}), **{k: v for k, v in r.items() if v is not None}}
    st[key] = sorted(by.values(), key=lambda r: r["date"], reverse=True)[:keep]
    FLOW_STATE.parent.mkdir(parents=True, exist_ok=True)
    FLOW_STATE.write_text(json.dumps(st, ensure_ascii=False, indent=0), encoding="utf-8")
    return st[key]


def stock_deals(stocks: list[dict], mkt: str, n: int = 10) -> dict:
    """시가총액 상위 종목마다 그날 외국인·기관 순매수 수량 × 종가로 금액(억 원)을 셈 → 순매매 상위.
    네이버 '순매매 상위' 표(PC)를 해외에서 못 받을 때 씀. 목록 안 종목만이라 전체 순위와 조금 다를 수 있음."""
    from concurrent.futures import ThreadPoolExecutor

    def one(s):
        try:
            r = http_get(MOBILE.format(kind="stock", code=s["code"], what="trend") + "?pageSize=1", headers=MOB_H).json()[0]
            px = _n(r.get("closePrice")) or 0
            return {"name": s["name"], "code": s["code"], "date": r.get("bizdate"), "hold": r.get("foreignerHoldRatio"),
                    "frg": (_n(r.get("foreignerPureBuyQuant")) or 0) * px / 1e8, "inst": (_n(r.get("organPureBuyQuant")) or 0) * px / 1e8}
        except Exception:  # noqa: BLE001  한 종목 실패는 넘어감
            return None

    with ThreadPoolExecutor(6) as ex:
        rows = [r for r in ex.map(one, [s for s in stocks if s["mkt"] == mkt]) if r]
    if not rows:
        raise RuntimeError("종목별 외국인·기관 매매를 받지 못했어요")
    last = max(r["date"] or "" for r in rows)
    rows = [r for r in rows if r["date"] == last]
    out = {}
    for who in ("frg", "inst"):
        srt = sorted(rows, key=lambda r: -r[who])
        out[f"{who}_buy"] = [{"name": r["name"], "code": r["code"], "amt": round(r[who], 1)} for r in srt if r[who] > 0][:n]
        out[f"{who}_sell"] = [{"name": r["name"], "code": r["code"], "amt": round(-r[who], 1)} for r in srt[::-1] if r[who] < 0][:n]
    out["approx"] = True
    return out


def themes(cfg: dict, frames: dict) -> list[dict]:
    """테마별 1일·1주·1달 평균 등락률과 대장주(그날 가장 많이 오른 종목)."""
    out = []
    for name, members in cfg["kr"].get("themes", {}).items():
        rs = []
        for t, nm in members.items():
            df = frames.get(t)
            if df is None or len(df) < 22:
                continue
            c = df["Close"].dropna()
            rs.append({"t": nm, "n": t.split(".")[0], "ch": _ret(c, 1), "w": _ret(c, 5), "m1": _ret(c, 21)})
        if not rs:
            continue
        avg = lambda k: round(sum(r[k] for r in rs if r[k] is not None) / max(1, sum(r[k] is not None for r in rs)), 2)  # noqa: E731
        out.append({"name": name, "ch": avg("ch"), "w": avg("w"), "m1": avg("m1"), "stocks": sorted(rs, key=lambda r: -(r["ch"] or 0))})
    out.sort(key=lambda x: -x["ch"])
    return out


def opinion(d: dict, cfg: dict) -> dict | None:
    """AI가 오늘 숫자·수급·테마·뉴스 제목만 보고 쓰는 짧은 해석. 키가 없으면 None."""
    from . import llm
    if not llm.ai_ready():
        return None
    L = [f'{q["name"]} {q["price"]:,.2f} ({q["chg_pct"]:+.2f}%)' for q in d["indices"] + d["macro"]]
    L += [f'밤사이 미국 {q["name"]} {q["chg_pct"]:+.2f}%' for q in d["overnight"]]
    for key, nm in (("kospi", "코스피"), ("kosdaq", "코스닥")):
        f = d["flows"].get(key) or []
        if f:
            p = (d.get("program") or {}).get(key) or []
            if p:
                L.append(f'{nm} 프로그램 순매수(억 원) 오늘 {p[0]["tot"]:+,.0f} (차익 {p[0]["arb"]:+,.0f}, 비차익 {p[0]["non"]:+,.0f})')
            if f[0].get("pension") is not None:
                L.append(f'{nm} 기관 안: 연기금 {f[0]["pension"]:+,.0f} 금융투자 {f[0].get("fin", 0):+,.0f} 투신 {f[0].get("trust", 0):+,.0f}')
            L.append(f'{nm} 순매수(억 원) 오늘 외국인 {f[0]["frg"]:+,.0f} 기관 {f[0]["inst"]:+,.0f} 개인 {f[0]["ind"]:+,.0f}; '
                     f'최근 {len(f[:10])}일 합계 외국인 {sum(r["frg"] for r in f[:10]):+,.0f} 기관 {sum(r["inst"] for r in f[:10]):+,.0f}')
    for side, nm in (("buy", "순매수"), ("sell", "순매도")):
        x = ((d.get("deals") or {}).get("kospi") or {}).get(f"frg_{side}") or []
        if x:
            L.append(f"외국인 {nm} 상위: " + ", ".join(f'{r["name"]} {r["amt"]:,.0f}억' for r in x[:6]))
    L += [f'테마 {t["name"]}: 1일 {t["ch"]:+.1f}% 1주 {t["w"]:+.1f}% 1달 {t["m1"]:+.1f}%' for t in d.get("themes", [])]
    heads = "\n".join(f'- {n["title"]}' for n in d.get("news", [])[:25])
    prompt = (f"당신은 한국 주식시장 해설가예요. 아래 오늘 숫자와 뉴스 제목만 근거로, 주식 초보도 이해하게 쉬운 한국어로 써 주세요. "
              f"없는 사실을 지어내지 말고, 사라/팔라는 말은 하지 마세요.\n\n[숫자]\n" + "\n".join(L) + f"\n\n[뉴스 제목]\n{heads}\n\n"
              '다음 JSON으로: {"headline": "오늘 장을 한 문장(30자 안)", "points": ["오늘 무슨 일이 있었나 3개, 각 60자 안"], '
              '"foreign": "외국인·기관·프로그램 수급 흐름 해석 2문장", "theme": "테마 흐름 해석 2문장 (돈이 어디서 어디로)", "watch": ["다음 장에서 볼 것 2~3개"]}')
    return llm.ask_json(prompt, cfg)


def dart_filings(cfg: dict) -> list[dict] | None:
    """오늘(없으면 최근 3일) 코스피·코스닥 공시. 키가 없으면 None (화면에 '키 없음' 안내)."""
    key = os.environ.get("DART_API_KEY")
    if not key:
        return None
    today = now_kst().date()
    words = cfg["kr"].get("important_filings", [])
    out = []
    for page in range(1, 6):
        r = http_get(DART, params={"crtfc_key": key, "bgn_de": (today - timedelta(days=3)).strftime("%Y%m%d"),
                                   "end_de": today.strftime("%Y%m%d"), "page_no": page, "page_count": 100})
        j = r.json()
        if j.get("status") not in ("000", "013"):  # 013 = 자료 없음
            # 키가 기록에 남지 않도록 메시지만 적음
            raise RuntimeError(f"DART 응답 {j.get('status')}: {j.get('message', '')[:80]}")
        for x in j.get("list") or []:
            if x.get("corp_cls") not in ("Y", "K"):
                continue  # Y 코스피, K 코스닥만
            title = re.sub(r"\s+", " ", x.get("report_nm", "")).strip()
            out.append({"name": x.get("corp_name"), "code": x.get("stock_code"), "mkt": "코스피" if x["corp_cls"] == "Y" else "코스닥",
                        "title": title, "date": x.get("rcept_dt"), "by": x.get("flr_nm"),
                        "imp": any(w in title for w in words),
                        "link": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={x.get('rcept_no')}"})
        if page >= int(j.get("total_page") or 1):
            break
    return out


def _yahoo_caps(yt: dict) -> None:
    """종목별 시가총액(억 원)을 야후에서 받아 채움. 네이버 목록을 못 받았을 때만 씀."""
    import yfinance as yf
    for t, s in yt.items():
        try:
            v = yf.Ticker(t).fast_info["marketCap"]
            if v:
                s["cap"] = round(v / 1e8)
        except Exception:  # noqa: BLE001  한 종목 실패는 넘어감
            pass


def _ret(c, n):
    return round(float((c.iloc[-1] / c.iloc[-1 - n] - 1) * 100), 2) if len(c) > n else None


def collect(cfg: dict, safe) -> dict:
    k = cfg["kr"]
    d = {"generated_kst": now_kst().strftime("%Y-%m-%d %H:%M")}

    # 1) 종목 목록 (네이버 → 실패하면 config 목록)
    stocks = (safe("코스피 종목 목록", top_stocks, "KOSPI", k.get("top_kospi", 100), default=[]) or []) + \
             (safe("코스닥 종목 목록", top_stocks, "KOSDAQ", k.get("top_kosdaq", 50), default=[]) or [])
    if not stocks:
        stocks = [{"code": c, "name": v[0], "mkt": v[1]} for c, v in k["fallback_stocks"].items()]
        PROBLEMS.append("네이버 시가총액 목록 대신 기본 종목 목록을 썼어요")
    yt = {f'{s["code"]}.{s["mkt"]}': s for s in stocks}

    # 2) 야후 일봉 한꺼번에 (지수·환율·미국 + 종목들: 1주·1달·올해 수익률)
    groups = {**k["indices"], **k["overnight"], **k["macro"]}
    theme_t = [t for m in k.get("themes", {}).values() for t in m]
    frames = safe("가격 수집", prices.download_all, list(groups) + list(dict.fromkeys(list(yt) + theme_t)), default={}) or {}
    q = lambda m: prices.quotes_from(frames, m)  # noqa: E731
    d["indices"], d["overnight"], d["macro"] = q(k["indices"]), q(k["overnight"]), q(k["macro"])
    d["market_date"] = next((x["date"] for x in d["indices"]), now_kst().strftime("%Y-%m-%d"))
    d["sparks"] = market.sparks(frames, list(groups))
    bars = safe("지수 하루 흐름", market.index_bars, k["indices"], "Asia/Seoul")
    d["charts"] = safe("지수 차트", market.index_charts, frames, bars, k["indices"], default=[]) or []

    if not any(s.get("cap") for s in stocks):  # 네이버를 못 받았으면 시가총액은 야후에서 (히트맵 네모 크기)
        safe("시가총액(야후)", _yahoo_caps, yt)

    rows = []
    year = now_kst().year
    for t, s in yt.items():
        df = frames.get(t)
        c = df["Close"].dropna() if df is not None else None
        r = {"t": s["name"], "n": s["code"], "m": s["mkt"], "c": s.get("cap"), "tv": s.get("tv"), "p": s.get("price"), "ch": s.get("ch")}
        if c is not None and len(c) > 1:
            # 네이버 목록은 실행 시점 가격(장 마감 뒤 시간외 포함)이라 정규장 종가와 다름 → 그날 일봉이 있으면 종가를 씀
            if r["p"] is None or c.index[-1].strftime("%Y-%m-%d") == d["market_date"]:
                r["p"] = round(float(c.iloc[-1]), 0)
                r["ch"] = _ret(c, 1)
            elif r["ch"] is None:
                r["ch"] = _ret(c, 1)
            r["w"], r["m1"] = _ret(c, 5), _ret(c, 21)
            ys = c[[x.year < year for x in c.index]]
            r["ytd"] = round(float((c.iloc[-1] / ys.iloc[-1] - 1) * 100), 2) if len(ys) else None
            if r["tv"] is None and "Volume" in df:
                r["tv"] = round(float(c.iloc[-1] * df["Volume"].iloc[-1]) / 1e6)  # 백만 원
        rows.append(r)
    d["stocks"] = rows

    # 3) 투자자별 매매·프로그램 매매·외국인/기관 순매매 상위 (코스피 01, 코스닥 02)
    #    PC 증권 표(30일치, 기관 세부 포함)를 먼저 시도하고, 해외라서 막히면 모바일 API(하루치)를 기록에 쌓아서 씀
    d["flows"], d["program"], d["deals"] = {}, {}, {}
    for key, sosok, idx, mk, nm in (("kospi", "01", "KOSPI", "KS", "코스피"), ("kosdaq", "02", "KOSDAQ", "KQ", "코스닥")):
        fl = _try(investor_flows, sosok) or []
        pg = _try(program_flows, sosok) or []
        if not fl or not pg:
            mob = safe(f"투자자 매매({nm})", mobile_market_flow, idx)
            if mob:
                fl = fl or [mob[0]]
                pg = pg or ([mob[1]] if mob[1] else [])
        d["flows"][key] = merge_history(key, fl) if fl else []
        d["program"][key] = merge_history(key + "_prog", pg) if pg else []
        deals = {}
        for who, wn in (("9000", "frg"), ("1000", "inst")):
            for side in ("buy", "sell"):
                deals[f"{wn}_{side}"] = _try(deal_rank, sosok, who, side) or []
        if not any(deals.values()):
            deals = safe(f"외국인·기관 순매매 상위({nm})", stock_deals, stocks, mk, default={}) or {}
        d["deals"][key] = deals
    d["themes"] = safe("테마", themes, cfg, frames, default=[]) or []

    # 4) 공시·뉴스
    d["filings"] = safe("DART 공시", dart_filings, cfg)
    d["dart_key"] = bool(os.environ.get("DART_API_KEY"))
    d["news"] = safe("국내 뉴스", feeds.headlines, k.get("news_feeds", []), hours=24, limit=60, default=[]) or []
    d["ai"] = safe("AI 해석", opinion, d, cfg)
    return d
