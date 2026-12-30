"""서학개미(미국 주식을 사는 한국 개인) 데일리 트래커.

출처: 한국예탁결제원 증권정보포털 SEIBro, 화면 BIP_CNTS10013V(해외주식 국가별·종목별 현황). 키 없이 쓰는 공개 화면이에요.
- 결제(getImptFrcurStkSetlAmtList): D_TYPE 1 매수 · 2 매도 · 3 매수+매도 · 4 순매수. 금액은 달러, 상위 50개까지만 줘요.
- 보관(getImptFrcurStkCusRemaList): 그날 한국인이 맡겨 둔 금액 상위 50개.
결제일 기준이라 미국 거래일보다 하루 이틀 늦어요. ISIN(국제 종목 번호)을 티커로 바꿀 때는 OpenFIGI(무료)를 쓰고, 한 번 찾은 건 저장해 둬요.
받은 결과와 날마다의 기록은 state/seohak.json에 두고, 실패하면 지난 결과를 그대로 보여 줘요.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import date, datetime, timedelta

import requests

from .calendar_events import HOLIDAYS
from .util import KST, ROOT

FILE = ROOT / "state" / "seohak.json"
URL = "https://seibro.or.kr/websquare/engine/proworks/callServletService.jsp"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
KEEP_DAYS = 30  # 날마다 기록(연속 순매수·레버리지 쏠림)을 며칠치 남길지
THIN = 0.05  # 결제 금액이 보통 날(중간값)의 5%도 안 되면 '거의 빈 날'로 보고 건너뜀 (미국 휴장 다음 결제일)
LEV_RE = re.compile(r"\d(\.\d)?X\b|BL3X|\bULTRA|LEVERAGED|\b(BULL?|BU|BEAR?|BE|SHORT|SHRT|INVERSE)\b", re.I)
BEAR_RE = re.compile(r"\b(BEAR?|BE|SHORT|SHRT|ULTRASHORT|INVERSE)\b|-[123]X|\bVIX\b", re.I)


def _call(action: str, **params) -> list[dict]:
    p = {"MENU_NO": "921", "W2XPATH": "/IPORTAL/user/ovsSec/BIP_CNTS10013V.xml", "PG_START": "1", "PG_END": "50", "S_COUNTRY": "US", **params}
    body = (f'<reqParam action="{action}" task="ksd.safe.bip.cnts.OvsSec.process.OvsSecIsinPTask">'
            + "".join(f'<{k} value="{v}"/>' for k, v in p.items()) + "</reqParam>")
    last = None
    for i in range(3):
        try:
            r = requests.post(URL, data=body.encode(), timeout=30,
                              headers={"User-Agent": UA, "Content-Type": 'application/xml; charset="UTF-8"', "Referer": "https://seibro.or.kr/"})
            r.raise_for_status()
            if "<WARNING>" in r.text:
                raise RuntimeError("SEIBro 경고")
            return [dict(re.findall(r'<(\w+) value="([^"]*)"/>', m)) for m in re.findall(r"<result>(.*?)</result>", r.text, re.S)]
        except Exception as ex:  # noqa: BLE001
            last = ex
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"SEIBro 요청 실패: {last}")


def _f(s) -> float:
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def setl(start: str, end: str, dtype: int) -> list[dict]:
    rows = _call("getImptFrcurStkSetlAmtList", START_DT=start, END_DT=end, S_TYPE="2", D_TYPE=str(dtype))
    return [{"isin": o.get("ISIN"), "n": o.get("KOR_SECN_NM", ""), "buy": _f(o.get("SUM_FRSEC_BUY_AMT")),
             "sell": _f(o.get("SUM_FRSEC_SELL_AMT")), "net": _f(o.get("SUM_FRSEC_NET_BUY_AMT"))} for o in rows if o.get("ISIN")]


def hold(day: str) -> list[dict]:
    rows = _call("getImptFrcurStkCusRemaList", START_DT=day, END_DT=day, S_TYPE="1")
    return [{"isin": o.get("ISIN"), "n": o.get("KOR_SECN_NM", ""), "amt": _f(o.get("SUM_FRSEC_AMT"))} for o in rows if o.get("ISIN")]


def _ymd(d: date) -> str:
    return d.strftime("%Y%m%d")


def _latest(probe, start: date, tries=10):
    """start부터 거꾸로, 자료가 있는 가장 최근 평일."""
    d = start
    for _ in range(tries * 2):
        if d.weekday() < 5:
            rows = probe(_ymd(d))
            if rows:
                return d, rows
            tries -= 1
            if tries <= 0:
                break
            time.sleep(0.3)
        d -= timedelta(days=1)
    return None, []


def _thin_days(days: dict) -> set[str]:
    """결제가 거의 없는 날. 미국이 쉬면 한국 결제일로는 다음 평일이 이렇게 비어요 (12/25 휴장 → 12/28)."""
    size = {k: sum(r["buy"] + r["sell"] for r in v) for k, v in days.items()}
    if len(size) < 5:
        return set()
    mid = sorted(size.values())[len(size) // 2]
    return {k for k, v in size.items() if v < mid * THIN}


def _us_holiday(day: str) -> str | None:
    """그 한국 결제일에 해당하는 미국 날짜(앞 평일)가 휴장일이면 그 이름."""
    d = datetime.strptime(day, "%Y%m%d").date() - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return HOLIDAYS.get(d.isoformat())


def _skipped(shown: str, days: dict, thin: set[str], got: str | None) -> list[dict]:
    """보여 주는 결제일 뒤에 건너뛴 날: 거의 빈 날 + 미국 휴장으로 자료가 아예 없는 날."""
    out = {k for k in thin if k > shown}
    try:
        d, end = datetime.strptime(shown, "%Y%m%d").date() + timedelta(days=1), datetime.fromisoformat(got).date()
        while d < end:
            if d.weekday() < 5 and _ymd(d) not in days and _us_holiday(_ymd(d)):
                out.add(_ymd(d))
            d += timedelta(days=1)
    except (TypeError, ValueError):
        pass
    return [{"d": k, "why": _us_holiday(k)} for k in sorted(out)]


def _figi(isins: list[str], cache: dict):
    need = [x for x in dict.fromkeys(isins) if x and x not in cache]
    for i in range(0, len(need), 10):
        chunk = need[i:i + 10]
        try:
            r = requests.post("https://api.openfigi.com/v3/mapping", timeout=30, headers={"Content-Type": "application/json"},
                              json=[{"idType": "ID_ISIN", "idValue": v, "exchCode": "US"} for v in chunk])
            if r.status_code == 429:
                time.sleep(10)
                continue
            r.raise_for_status()
            for v, res in zip(chunk, r.json()):
                x = (res.get("data") or [{}])[0]
                if x.get("ticker"):
                    cache[v] = {"t": x["ticker"].replace("/", "."), "etp": x.get("securityType") == "ETP", "fn": x.get("name", "")}
        except Exception:  # noqa: BLE001
            pass
        time.sleep(2.6)  # 키 없이 분당 25번까지


def lev_kind(r: dict, cache: dict) -> str | None:
    c = cache.get(r["isin"]) or {}
    s = f'{r.get("n", "")} {c.get("fn", "")}'
    if not c.get("etp") and not re.search(r"\bETF\b|\bETN\b", s, re.I):
        return None
    if not LEV_RE.search(s):
        return None
    return "bear" if BEAR_RE.search(s) else "bull"


def _load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def refresh() -> dict:
    """SEIBro에서 최근 결제일·1주·보관 상위와 날마다 기록을 받아 state/seohak.json에 저장."""
    prev = _load()
    cache = prev.get("isin") or {}
    today = datetime.now(KST).date()
    last, day_net = _latest(lambda d: setl(d, d, 4), today)
    if not last:
        raise RuntimeError("최근 10일 결제 자료가 없어요")
    hd, hrows = _latest(hold, today)
    hp, hprev = _latest(hold, hd - timedelta(days=7)) if hd else (None, [])
    # 날마다 기록: 매수+매도 상위 50 (이미 받은 날은 다시 안 받음, 최근 3일은 정정될 수 있어 다시)
    days = dict(prev.get("days") or {})
    d, got, i = last, 0, 0
    while got < KEEP_DAYS and i < KEEP_DAYS * 2:
        if d.weekday() < 5:
            k = _ymd(d)
            if k in days and i > 3:
                got += 1
            else:
                rows = setl(k, k, 3)
                if rows:
                    days[k] = rows
                    got += 1
                time.sleep(0.3)
        d -= timedelta(days=1)
        i += 1
    days = dict(sorted(days.items())[-KEEP_DAYS:])
    # 휴장으로 거의 빈 날이면 직전 정상 결제일을 보여 줌
    thin = _thin_days(days)
    if _ymd(last) in thin:
        last = datetime.strptime(max(k for k in days if k not in thin), "%Y%m%d").date()
        day_net = setl(_ymd(last), _ymd(last), 4)
    day_sell = setl(_ymd(last), _ymd(last), 2)
    wk_from = last - timedelta(days=6)
    wk_net = setl(_ymd(wk_from), _ymd(last), 4)
    wk_sell = setl(_ymd(wk_from), _ymd(last), 2)
    allr = day_net + day_sell + wk_net + wk_sell + hrows + hprev + [r for v in days.values() for r in v]
    _figi([r["isin"] for r in allr], cache)
    out = {"setl": _ymd(last), "wk_from": _ymd(wk_from), "hold_day": _ymd(hd) if hd else None, "hold_prev_day": _ymd(hp) if hp else None,
           "day_net": day_net, "day_sell": day_sell, "wk_net": wk_net, "wk_sell": wk_sell, "hold": hrows, "hold_prev": hprev,
           "days": days, "isin": cache, "got": datetime.now(KST).isoformat(timespec="minutes")}
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


def load_or_refresh() -> dict:
    """SEIBro는 해외 IP를 막아서(2026-12 공지) GitHub Actions에서는 받지 않고, 맥이 올린 파일을 그대로 씀."""
    if os.environ.get("GITHUB_ACTIONS"):
        old = _load()
        if not old.get("setl"):
            raise RuntimeError("맥에서 받은 서학개미 자료가 아직 없어요")
        try:
            got = datetime.fromisoformat(old["got"]).date()
            old["stale"] = (datetime.now(KST).date() - got).days > 3
        except Exception:  # noqa: BLE001
            old["stale"] = True
        return old
    try:
        return refresh()
    except Exception:
        old = _load()
        if old.get("setl"):
            old["stale"] = True  # 화면에 "지난번 결과" 안내
            return old
        raise


def build(raw: dict, uni: dict, n=20) -> dict:
    """화면용으로 정리: 티커·이름·레버리지 표시, 순매수/순매도 순위, 연속 순매수 일수, 보관 순위 변화, 레버리지 쏠림 추이."""
    if not raw or not raw.get("setl"):
        return {}
    cache = raw.get("isin") or {}

    def tag(r):
        c = cache.get(r["isin"]) or {}
        t = c.get("t")
        return {**{k: v for k, v in r.items() if k != "isin"}, "t": t, "ko": (uni.get(t) or {}).get("n") if t else None,
                "in": bool(t and t in uni), "lev": lev_kind(r, cache)}

    all_days = raw.get("days") or {}
    thin = _thin_days(all_days)
    days = sorted((k, v) for k, v in all_days.items() if k not in thin)  # 빈 날은 연속 일수·레버리지 쏠림에서도 뺌
    shown, day_rows = raw["setl"], raw.get("day_net", []) + raw.get("day_sell", [])
    if shown in thin:  # 예전 방식으로 받은 파일: 날마다 기록(매수+매도 상위 50)에서 직전 정상 결제일을 꺼내 씀
        shown, day_rows = days[-1]

    def streak(isin):
        k = 0
        for _, rows in reversed(days):
            r = next((x for x in rows if x["isin"] == isin), None)
            if not r or r["net"] <= 0:
                break
            k += 1
        return k

    def ranked(rows, sign):
        rs = sorted((r for r in rows if r["net"] * sign > 0), key=lambda r: -r["net"] * sign)
        return [{**tag(r), "st": streak(r["isin"]) if sign > 0 else None} for r in rs[:n]]

    merged = {r["isin"]: r for r in day_rows}
    wmerged = {r["isin"]: r for r in raw.get("wk_net", []) + raw.get("wk_sell", [])}
    prev_rank = {r["isin"]: i + 1 for i, r in enumerate(raw.get("hold_prev") or [])}
    holds = [{**tag(r), "rank": i + 1, "prev": prev_rank.get(r["isin"])} for i, r in enumerate(raw.get("hold") or [])][:n]
    lev = []
    for k, rows in days:
        s = {"d": k, "bb": 0.0, "bs": 0.0, "eb": 0.0, "es": 0.0}
        for r in rows:
            kind = lev_kind(r, cache)
            if kind == "bull":
                s["bb"] += r["buy"]
                s["bs"] += r["sell"]
            elif kind == "bear":
                s["eb"] += r["buy"]
                s["es"] += r["sell"]
        lev.append(s)
    tot_buy = sum(r["buy"] for r in merged.values())
    tot_sell = sum(r["sell"] for r in merged.values())
    return {"setl": shown, "skip": _skipped(shown, all_days, thin, raw.get("got")), "wk_from": raw.get("wk_from"), "wk_to": raw["setl"], "hold_day": raw.get("hold_day"), "stale": raw.get("stale", False),
            "buy": ranked(merged.values(), 1), "sell": ranked(merged.values(), -1)[:10],
            "wk": ranked(wmerged.values(), 1), "wk_sell": ranked(wmerged.values(), -1)[:10],
            "hold": holds, "lev": lev, "tot": {"buy": tot_buy, "sell": tot_sell}}
