"""국내증시 자료 모으기 (docs/kr.html).

- 지수·환율·밤사이 미국: 야후 (키 필요 없음)
- 시가총액 상위 종목 목록: 네이버 증권 (키 필요 없음). 못 받으면 config.yaml의 kr.fallback_stocks
- 투자자별 매매(외국인·기관·개인): 네이버 증권 표
- 공시: DART 오픈API (GitHub Secrets의 DART_API_KEY가 있을 때만)
- 뉴스: 국내 언론사 RSS
모든 수집은 util.safe로 감싸서 하나가 실패해도 페이지는 만들어짐.
"""
import os
import re
from datetime import timedelta

from bs4 import BeautifulSoup

from . import feeds, market, prices
from .util import PROBLEMS, http_get, now_kst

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


def investor_flows(sosok: str) -> list[dict]:
    """네이버 '투자자별 매매동향' 표 (단위: 억 원). sosok: 01 코스피, 02 코스닥. 최근 날짜부터."""
    html = http_get(FLOW.format(day=now_kst().strftime("%Y%m%d"), sosok=sosok), headers={"Referer": "https://finance.naver.com/"})
    html.encoding = "euc-kr"
    soup = BeautifulSoup(html.text, "lxml")
    out = []
    for tr in soup.select("tr"):
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) < 4 or not re.fullmatch(r"\d{2}\.\d{2}\.\d{2}", tds[0]):
            continue
        v = [_n(x) for x in tds[1:4]]
        if None in v:
            continue
        out.append({"date": "20" + tds[0].replace(".", "-"), "ind": v[0], "frg": v[1], "inst": v[2]})
    if not out:
        raise RuntimeError("투자자별 매매 표를 찾지 못했어요")
    return out[:10]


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
            L.append(f'{nm} 순매수(억 원) 오늘 외국인 {f[0]["frg"]:+,.0f} 기관 {f[0]["inst"]:+,.0f} 개인 {f[0]["ind"]:+,.0f}; '
                     f'최근 {len(f)}일 합계 외국인 {sum(r["frg"] for r in f):+,.0f} 기관 {sum(r["inst"] for r in f):+,.0f}')
    for side, nm in (("buy", "순매수"), ("sell", "순매도")):
        x = (d.get("deals") or {}).get(f"frg_{side}") or []
        if x:
            L.append(f"외국인 {nm} 상위: " + ", ".join(f'{r["name"]} {r["amt"]:,.0f}억' for r in x[:6]))
    L += [f'테마 {t["name"]}: 1일 {t["ch"]:+.1f}% 1주 {t["w"]:+.1f}% 1달 {t["m1"]:+.1f}%' for t in d.get("themes", [])]
    heads = "\n".join(f'- {n["title"]}' for n in d.get("news", [])[:25])
    prompt = (f"당신은 한국 주식시장 해설가예요. 아래 오늘 숫자와 뉴스 제목만 근거로, 주식 초보도 이해하게 쉬운 한국어로 써 주세요. "
              f"없는 사실을 지어내지 말고, 사라/팔라는 말은 하지 마세요.\n\n[숫자]\n" + "\n".join(L) + f"\n\n[뉴스 제목]\n{heads}\n\n"
              '다음 JSON으로: {"headline": "오늘 장을 한 문장(30자 안)", "points": ["오늘 무슨 일이 있었나 3개, 각 60자 안"], '
              '"foreign": "외국인 수급 흐름 해석 2문장", "theme": "테마 흐름 해석 2문장 (돈이 어디서 어디로)", "watch": ["다음 장에서 볼 것 2~3개"]}')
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
            if r["p"] is None:
                r["p"] = round(float(c.iloc[-1]), 0)
            if r["ch"] is None:
                r["ch"] = _ret(c, 1)
            r["w"], r["m1"] = _ret(c, 5), _ret(c, 21)
            ys = c[[x.year < year for x in c.index]]
            r["ytd"] = round(float((c.iloc[-1] / ys.iloc[-1] - 1) * 100), 2) if len(ys) else None
            if r["tv"] is None and "Volume" in df:
                r["tv"] = round(float(c.iloc[-1] * df["Volume"].iloc[-1]) / 1e6)  # 백만 원
        rows.append(r)
    d["stocks"] = rows

    # 3) 투자자별 매매
    d["flows"] = {"kospi": safe("투자자 매매(코스피)", investor_flows, "01", default=[]) or [],
                  "kosdaq": safe("투자자 매매(코스닥)", investor_flows, "02", default=[]) or []}

    d["deals"] = {}
    for who, wn in (("9000", "frg"), ("1000", "inst")):
        for side in ("buy", "sell"):
            d["deals"][f"{wn}_{side}"] = safe(f"{'외국인' if wn == 'frg' else '기관'} 순매매 상위", deal_rank, "01", who, side, default=[]) or []
    d["themes"] = safe("테마", themes, cfg, frames, default=[]) or []

    # 4) 공시·뉴스
    d["filings"] = safe("DART 공시", dart_filings, cfg)
    d["dart_key"] = bool(os.environ.get("DART_API_KEY"))
    d["news"] = safe("국내 뉴스", feeds.headlines, k.get("news_feeds", []), hours=24, limit=60, default=[]) or []
    d["ai"] = safe("AI 해석", opinion, d, cfg)
    return d
