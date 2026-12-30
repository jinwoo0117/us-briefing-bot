"""SEC EDGAR: 섹터 대장주 중요 공시(8-K) + 유명 투자자 13F 포트폴리오 변화."""
import re
import time
import xml.etree.ElementTree as ET

import feedparser
from datetime import datetime, timedelta, timezone

from .util import FAILED, PROBLEMS, http_get, now_utc

ITEM_KO = {
    "1.01": "중요 계약 체결", "1.02": "중요 계약 종료", "1.03": "파산·회생",
    "2.01": "자산 인수·매각 완료", "2.02": "실적 발표", "2.03": "대규모 차입",
    "2.05": "구조조정 비용", "2.06": "자산 손상", "3.01": "상장 관련 통지",
    "3.02": "주식 발행(비공개)", "4.01": "회계법인 변경", "4.02": "과거 재무제표 신뢰 불가",
    "5.01": "경영권 변경", "5.02": "임원·이사 변동", "5.03": "정관 변경",
    "5.07": "주주총회 결과", "7.01": "공정공시(Reg FD)", "8.01": "기타 중요 사항",
    "9.01": "재무제표·첨부자료",
}
IMPORTANT = {"1.01", "1.02", "1.03", "2.01", "2.02", "2.03", "2.05", "2.06", "4.02", "5.01", "5.02", "8.01"}

_ticker_map = None
_cik_map = None   # CIK → (티커, 회사명, 순위). SEC 목록은 대략 시가총액 큰 순서예요.


def _load_maps():
    global _ticker_map, _cik_map
    if _ticker_map is None:
        data = http_get("https://www.sec.gov/files/company_tickers.json", sec=True).json()
        _ticker_map, _cik_map = {}, {}
        for k in sorted(data, key=lambda x: int(x)):
            v = data[k]
            cik = int(v["cik_str"])
            _ticker_map[v["ticker"].upper()] = cik
            _cik_map.setdefault(cik, (v["ticker"].upper(), v["title"], int(k)))


def ticker_to_cik(ticker: str):
    _load_maps()
    return _ticker_map.get(ticker.upper().replace(".", "-"))


def cik_info(cik: int):
    _load_maps()
    return _cik_map.get(cik)


def submissions(cik: int) -> dict:
    time.sleep(0.15)  # SEC 요청 제한(초당 10회) 지키기
    return http_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", sec=True).json()


def _recent_rows(sub):
    r = sub["filings"]["recent"]
    keys = list(r.keys())
    for i in range(len(r["form"])):
        yield {k: r[k][i] for k in keys}


# ── 13F ─────────────────────────────────────
def _holdings(cik: int, accession: str) -> dict:
    acc = accession.replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/"
    time.sleep(0.15)
    files = http_get(base + "index.json", sec=True).json()["directory"]["item"]
    xmls = [f["name"] for f in files if f["name"].lower().endswith(".xml") and f["name"] != "primary_doc.xml"]
    if not xmls:
        return {}
    time.sleep(0.15)
    root = ET.fromstring(http_get(base + xmls[0], sec=True).content)
    hold = {}
    for it in root.iter():
        if not it.tag.endswith("infoTable"):
            continue
        g = {c.tag.split("}")[-1]: c for c in it.iter()}
        if "putCall" in g and (g["putCall"].text or "").strip():
            continue  # 옵션 포지션은 제외
        cusip = g["cusip"].text.strip()
        name = g["nameOfIssuer"].text.strip()
        val = float(g["value"].text)
        sh = float(g["sshPrnamt"].text) if "sshPrnamt" in g else 0.0
        h = hold.setdefault(cusip, {"name": name, "value": 0.0, "shares": 0.0})
        h["value"] += val
        h["shares"] += sh
    return hold


def _compact(hold: dict, keep=300) -> dict:
    top = sorted(hold.items(), key=lambda kv: -kv[1]["value"])[:keep]
    return {cu: [h["name"], h["value"], h["shares"]] for cu, h in top}


def guru_portfolios(gurus: dict, cache: dict, seen: list) -> dict:
    """유명 투자자·헤지펀드의 최근 13F 보유 종목과 직전 분기 대비 변화.
    cache: 공시번호별 보유 목록 (state/13f.json) — 같은 공시는 다시 받지 않음."""
    funds, new_seen, failed = [], [], []
    today = now_utc().date()
    for cik_s, name in gurus.items():
        cik = int(cik_s)
        try:
            rows = [r for r in _recent_rows(submissions(cik)) if r["form"] == "13F-HR"]
        except Exception as e:  # noqa: BLE001
            failed.append(name)
            PROBLEMS.append(f"13F {name}: {type(e).__name__}: {str(e)[:80]}")
            continue
        if not rows:
            failed.append(name)
            PROBLEMS.append(f"13F {name}: 13F 공시를 찾지 못함")
            continue
        cur_r = rows[0]
        accs = [cur_r["accessionNumber"]] + ([rows[1]["accessionNumber"]] if len(rows) > 1 else [])
        for acc in accs:
            if not cache.get(acc):  # 실패한 공시는 저장하지 않고 다음 실행 때 다시 받음
                try:
                    got = _compact(_holdings(cik, acc))
                    if not got:
                        raise RuntimeError("보유 목록이 비어 있음")
                    cache[acc] = got
                except Exception as e:  # noqa: BLE001
                    cache.pop(acc, None)
                    PROBLEMS.append(f"13F {name}: {type(e).__name__}: {str(e)[:80]}")
        cur = cache.get(accs[0], {})
        if not cur:
            failed.append(name)
            continue
        prev = cache.get(accs[1], {}) if len(accs) > 1 else {}
        total = sum(v[1] for v in cur.values()) or 1
        top = []
        for cu, (nm, val, sh) in sorted(cur.items(), key=lambda kv: -kv[1][1])[:15]:
            p = prev.get(cu)
            if not prev:
                chg = ""
            elif not p:
                chg = "신규"
            elif p[2]:
                r = (sh / p[2] - 1) * 100
                chg = "유지" if abs(r) < 1 else f"{r:+.0f}%"
            else:
                chg = ""
            top.append({"stock": nm, "w": round(val / total * 100, 2), "chg": chg})
        buys, sells = [], []
        for cu, (nm, val, sh) in cur.items():
            p = prev.get(cu)
            if prev and not p:
                buys.append((val, nm, "신규 매수", val / total * 100))
            elif p and p[2] and sh / p[2] - 1 >= 0.2:
                buys.append((val - p[1], nm, f"확대 +{(sh / p[2] - 1) * 100:.0f}%", val / total * 100))
            elif p and p[2] and sh / p[2] - 1 <= -0.2:
                sells.append((p[1] - val, nm, f"축소 {(sh / p[2] - 1) * 100:.0f}%", val / total * 100))
        for cu, (nm, val, sh) in prev.items():
            if cu not in cur:
                sells.append((val, nm, "전량 매도", 0.0))
        age = (today - datetime.fromisoformat(cur_r["filingDate"]).date()).days
        fresh = age <= 7
        is_new = fresh and accs[0] not in seen
        new_seen.append(accs[0])
        funds.append({
            "name": name, "acc": accs[0], "prev": accs[1] if len(accs) > 1 else "", "period": cur_r.get("reportDate", ""), "date": cur_r["filingDate"], "new": is_new, "old": age > 365,
            "total_b": total / 1e9, "count": len(cur), "top": top,
            "buys": [{"stock": n, "act": a, "w": round(w, 2)} for _, n, a, w in sorted(buys, key=lambda x: -x[0])[:6]],
            "sells": [{"stock": n, "act": a, "w": round(w, 2)} for _, n, a, w in sorted(sells, key=lambda x: -x[0])[:6]],
            "link": f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=13F-HR",
        })
    funds.sort(key=lambda f: f["old"])  # 1년 넘게 새 공시가 없는 펀드는 맨 아래로
    # 여러 투자자가 함께 사거나 판 종목 (오래된 공시는 지금 흐름이 아니므로 뺌)
    from collections import Counter
    cb, cs, held = Counter(), Counter(), Counter()
    for f in (x for x in funds if not x["old"]):
        for b in f["buys"]:
            cb[b["stock"]] += 1
        for x in f["sells"]:
            cs[x["stock"]] += 1
        for t in f["top"][:10]:
            held[t["stock"]] += 1
    consensus = {"buys": [(k, v) for k, v in cb.most_common(10) if v >= 2],
                 "sells": [(k, v) for k, v in cs.most_common(10) if v >= 2],
                 "held": [(k, v) for k, v in held.most_common(12) if v >= 2]}
    return {"funds": funds, "consensus": consensus, "seen": new_seen, "failed": failed}


# ── 전체 상장사 8-K (SEC 실시간 공시 목록) ───────────
CURRENT = "https://www.sec.gov/cgi-bin/browse-edgar"


FORMS = {
    "8-K": (["8-K"], "수시공시: 실적, 임원 변경, 계약, 인수합병 등 중요한 일이 생기면 4영업일 안에 내요."),
    "10-Q": (["10-Q"], "분기보고서: 실적 숫자와 위험 요인을 자세히 담은 보고서예요. 보도자료에 없는 내용이 나오기도 해요."),
    "10-K": (["10-K"], "연간보고서: 사업 설명, 위험 요인, 감사받은 재무제표가 모두 들어 있는 가장 자세한 보고서예요."),
    "13D": (["SC 13D", "SCHEDULE 13D"], "5% 넘게 지분을 사고 경영에 관여하려는 투자자(행동주의)의 신고예요. 주가에 큰 영향을 줄 수 있어요."),
    "13G": (["SC 13G", "SCHEDULE 13G"], "5% 넘게 지분을 산 단순 투자자의 신고예요. 대형 운용사의 큰 지분 변동을 볼 수 있어요."),
    "S-1": (["S-1"], "상장(IPO) 준비 서류예요. 곧 상장할 회사의 매출·적자·대주주를 처음 공개해요."),
    "DEF 14A": (["DEF 14A"], "주주총회 안건 설명서예요. 경영진 보수, 이사 선임, 주주 제안이 나와요."),
}


def latest_filings(hours=36, max_pages=12) -> dict:
    """종류별 최근 공시. 반환: {"8-K": [...], "10-Q": [...], ...}"""
    out = {}
    for key, (types, _) in FORMS.items():
        rows = []
        for ty in types:
            try:
                rows += _latest(ty, hours, max_pages if key in ("8-K", "10-Q") else 4, subject_only=key in ("13D", "13G"))
            except Exception as e:  # noqa: BLE001
                FAILED.add(f"공시 {key}")
                PROBLEMS.append(f"공시 {ty}: {str(e)[:80]}")
        seen, uniq = set(), []
        for r in rows:
            if r["link"] not in seen:
                seen.add(r["link"])
                uniq.append(r)
        uniq.sort(key=lambda x: (not x["important"], x["rank"]))
        out[key] = uniq
    return out


def latest_8k_all(hours=36, max_pages=20) -> list[dict]:
    return _latest("8-K", hours, max_pages)


def _latest(form_type: str, hours=36, max_pages=20, subject_only=False) -> list[dict]:
    """최근 hours시간 동안 올라온 공시 중 상장사(티커가 있는 회사) 것만."""
    cutoff = now_utc() - timedelta(hours=hours)
    out, seen = [], set()
    for page in range(max_pages):
        time.sleep(0.2)
        r = http_get(CURRENT, sec=True, params={
            "action": "getcurrent", "type": form_type, "company": "", "dateb": "", "owner": "include",
            "start": page * 100, "count": 100, "output": "atom"})
        feed = feedparser.parse(r.content)
        if not feed.entries:
            break
        older = False
        for e in feed.entries:
            t = e.get("updated_parsed")
            when = datetime(*t[:6], tzinfo=timezone.utc) if t else None
            if when and when < cutoff:
                older = True
                continue
            title = e.get("title", "")
            if subject_only and "(Subject)" not in title:
                continue
            m = re.search(r"\((\d{10})\)", title)
            if not m:
                continue
            cik = int(m.group(1))
            info = cik_info(cik)
            if not info:
                continue  # 상장사가 아니면 건너뜀
            link = e.get("link", "")
            if link in seen:
                continue
            seen.add(link)
            summary = e.get("summary", "")
            items = sorted(set(re.findall(r"Item\s+(\d+\.\d+)", summary)))
            labels = [ITEM_KO.get(x, f"항목 {x}") for x in items if x != "9.01"]
            out.append({
                "ticker": info[0], "name": info[1].title(), "rank": info[2],
                "form": title.split(" - ")[0].strip(), "items": labels, "codes": items,
                "important": any(x in IMPORTANT for x in items) if form_type.startswith("8-K") else form_type not in ("SC 13G", "SCHEDULE 13G"),
                "time": when.isoformat() if when else "", "link": link,
            })
        if older:
            break
    out.sort(key=lambda x: (not x["important"], x["rank"]))
    return out
