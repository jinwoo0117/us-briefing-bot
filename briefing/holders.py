"""종목별로 어느 투자 대가(13F)가 들고 있는지. sec.guru_portfolios가 state/13f.json에 둔 보유 목록을 종목 기준으로 뒤집음.

13F에는 티커가 없고 CUSIP(증권 번호)과 회사 이름만 있어서, OpenFIGI(무료)로 CUSIP → 티커를 찾아 state/cusips.json에 모아 둬요.
처음 한 번은 1,200개쯤이라 5분쯤 걸리고 그 뒤로는 새 종목만 찾음. 비중 큰 것부터 찾고, 아직 못 찾은 것은 회사 이름이 딱 하나와 똑같을 때만 이름으로 맞춰요.
"""
import json
import re
import time

import requests

from .util import ROOT

FILE = ROOT / "state" / "cusips.json"
PER_RUN = 1500
DROP = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "COMPANIES", "COS", "LTD", "LIMITED", "PLC", "LP", "LLC", "SA", "NV", "AG", "SE", "THE", "DEL",
        "NEW", "COM", "HLDGS", "HOLDINGS", "HLDG", "HOLDING", "GROUP", "GRP", "TRUST", "TR", "N", "V", "MD", "CA", "NY"}
ABBR = {"FINL": "FINANCIAL", "INTL": "INTERNATIONAL", "PETE": "PETROLEUM", "AMER": "AMERICA", "TECHNOLOGIES": "TECHNOLOGY", "TECHNOL": "TECHNOLOGY", "SYS": "SYSTEMS",
        "PHARMACEUTICALS": "PHARMA", "PHARMACEUTICAL": "PHARMA", "MTRS": "MOTORS", "COMMUNICATIONS": "COMMUNICATION", "MGMT": "MANAGEMENT", "SVCS": "SERVICES", "LABS": "LABORATORIES"}


def norm(name: str) -> str:
    s = re.sub(r"\(.*?\)", " ", (name or "").upper().replace("&AMP;", "&")).replace("'", "").replace(".COM", "")
    return " ".join(ABBR.get(w, w) for w in re.sub(r"[^A-Z0-9 ]", " ", s).split() if w not in DROP)


def load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def lookup(cusips: list, cache: dict, post=requests.post, wait=2.6) -> None:
    """CUSIP을 티커로. 미국에 없는 종목은 ''로 적어 다시 묻지 않음."""
    fails = 0
    for i in range(0, len(cusips), 10):
        part = cusips[i:i + 10]
        try:
            r = post("https://api.openfigi.com/v3/mapping", timeout=30, json=[{"idType": "ID_CUSIP", "idValue": c, "exchCode": "US"} for c in part])
            r.raise_for_status()
            for c, res in zip(part, r.json()):
                if res.get("data") or res.get("warning"):  # warning = 못 찾음
                    cache[c] = ((res.get("data") or [{}])[0].get("ticker") or "").replace("/", "-")
            fails = 0
        except Exception:  # noqa: BLE001
            fails += 1
            if fails >= 3:
                return
            time.sleep(wait * 3)
        time.sleep(wait)  # 키 없이 분당 25번까지


def _rows(funds: list, cache13: dict):
    """(펀드, 지금 보유, 직전 보유). 1년 넘게 새 공시가 없는 펀드는 뺌."""
    for f in funds:
        cur = cache13.get(f.get("acc") or "") or {}
        if cur and not f.get("old"):
            yield f, cur, cache13.get(f.get("prev") or "") or {}


def build(funds: list, cache13: dict, uni: dict, find=True) -> dict:
    """{"n": 살펴본 곳 수, "by": {티커: {"h": [[이름, 비중%, 금액 백만$, 변화]], "x": [다 판 곳]}}}"""
    rows = list(_rows(funds, cache13))
    if not rows:
        raise RuntimeError("13F 보유 목록이 없어요")
    ids = load()
    weight = {}
    for _, cur, prev in rows:
        tot = sum(v[1] for v in cur.values()) or 1
        for cu, v in cur.items():
            weight[cu] = max(weight.get(cu, 0), v[1] / tot)
        for cu in prev:
            weight.setdefault(cu, 0)
    if find:
        lookup([c for c in sorted(weight, key=lambda c: -weight[c]) if c not in ids][:PER_RUN], ids)
        FILE.write_text(json.dumps(dict(sorted(ids.items())), separators=(",", ":")), encoding="utf-8")
    names = {}
    for t, u in uni.items():
        names.setdefault(norm(u.get("n")), []).append(t)

    def tick(cu, nm):
        if cu in ids:
            return ids[cu] if ids[cu] in uni else None
        same = names.get(norm(nm)) or []
        return same[0] if len(same) == 1 else None
    by = {}
    for f, cur, prev in rows:
        tot = sum(v[1] for v in cur.values()) or 1
        now, old = {}, {}
        for src, dst in ((cur, now), (prev, old)):
            for cu, (nm, val, sh) in src.items():
                t = tick(cu, nm)
                if t:
                    a = dst.setdefault(t, [0.0, 0.0])
                    a[0] += val
                    a[1] += sh
        who = f["name"]
        for t, (val, sh) in now.items():
            if not prev:
                chg = ""
            elif t not in old:
                chg = "신규" if len(prev) < 300 else ""  # 큰 순서로 300개까지만 저장하므로, 300개가 꽉 찬 곳은 새로 산 건지 알 수 없음
            else:
                r = (sh / old[t][1] - 1) * 100 if old[t][1] else 0
                chg = "" if not old[t][1] else "유지" if abs(r) < 1 else f"{r:+.0f}%"
            by.setdefault(t, {"h": [], "x": []})["h"].append([who, round(val / tot * 100, 2), round(val / 1e6, 1), chg, f["period"]])
        if len(cur) < 300:
            for t in old.keys() - now.keys():
                by.setdefault(t, {"h": [], "x": []})["x"].append(who)
    for v in by.values():
        v["h"].sort(key=lambda x: -x[1])
    return {"n": len(rows), "by": by, "asof": max(f["period"] for f, *_ in rows), "left": sum(c not in ids for c in weight)}
