"""연준 인사 발언: 이사(워싱턴)와 지역 연은 총재가 금리·물가에 대해 한 말.

모으는 곳: config.yaml의 fed_speak_feeds(연준·연은 연설문, 중앙은행 뉴스 RSS) + 그날 받은 뉴스 제목.
제목에 이름(config의 fed_officials)이 있는 글만 골라 AI가 '누가 무슨 말을 했는지' 한 줄로 옮기고 금리 방향을 나눠요.
state/fedspeak.json: items = 발언, skip = AI가 발언이 아니라고 본 글 (다시 묻지 않으려고),
dots = 점도표(연준 전망 표), rate = 지금 기준금리 범위, next = 다가오는 발언 일정.
"""
import html
import json
import re
from datetime import date, datetime, timedelta

import feedparser
from bs4 import BeautifulSoup

from . import econ_fc, llm, macro
from .calendar_events import FOMC, kst_label
from .feeds import _t
from .util import NY, PROBLEMS, ROOT, http_get, now_utc, safe

FILE = ROOT / "state" / "fedspeak.json"
STANCES = ("up", "wait", "down", "none")  # 더 올리자 / 상황 보고 / 내리자 / 금리 이야기 없음
LOOK, KEEP = 10, 60   # 며칠 전 글까지 볼지, 발언을 며칠 보관할지
MAX_ASK = 40          # 하루에 AI에게 물어볼 글 수
PER_DAY = 2           # 한 사람의 같은 날 발언은 두 개까지
FED = re.compile(r"\b(fed|fed['’]s|fomc|federal reserve)\b", re.I)
SAYS = re.compile(r"\b(says?|said|sees?|warns?|expects?|signals?|backs?|favors?|supports?|calls?|urges?|tells?|wants?)\b|['’]s \w+:|: ", re.I)
RATE = re.compile(r"federal funds|policy rate|interest rate|monetary policy|inflation", re.I)


def _key(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())[:80]


def who_in(text: str, officials: list[dict]) -> list[str]:
    return [o["en"] for o in officials if re.search(rf"\b{re.escape(o['en'])}\b", text, re.I)]


def next_meeting(today: date) -> str:
    """다음 금리 결정 날짜. 투표권은 해마다 첫 회의에서 바뀌어서, 다음 회의가 열리는 해를 기준으로 봄."""
    return next((d for d, (decides, _) in sorted(FOMC.items()) if decides and d >= today.isoformat()), "")


def last_decision(today: date) -> str:
    """지금 기준금리를 정한 회의 날짜."""
    return max((d for d, (decides, _) in FOMC.items() if decides and d <= today.isoformat()), default="")


def _speech_text(url: str) -> str:
    """연설문에서 금리·물가 이야기가 있는 문단만 (없으면 앞부분)."""
    try:
        soup = BeautifulSoup(http_get(url, retries=1).text, "lxml")
    except Exception:  # noqa: BLE001
        return ""
    body = soup.select_one("#article") or soup  # 연준 사이트는 본문이 #article 안에 있음 (메뉴 글 빼기)
    ps = [t for t in (p.get_text(" ", strip=True) for p in body.find_all("p")) if len(t) > 60]
    return ("\n".join(p for p in ps if RATE.search(p)) or "\n".join(ps))[:18000]  # 금리 전망은 연설 끝쪽에 나올 때가 많아 넉넉히


def _candidates(cfg: dict, news: list[dict], known: set) -> list[dict]:
    officials, cutoff = cfg["fed_officials"], now_utc() - timedelta(days=LOOK)
    out, seen, bad = [], set(known), []

    def add(title, link, t, source, summary="", official=False):
        title = BeautifulSoup(title or "", "lxml").get_text(" ", strip=True)
        # 연설문 목록은 제목에 이름이 없을 때가 있어 설명·주소에서도 찾음. 뉴스는 제목에 이름이 있어야 하고 연준 이야기여야 함
        who = who_in(f"{title} {summary} {link}" if official else title, officials)
        k = _key(title)
        if not who or not k or k in seen or not t or t < cutoff:
            return
        if not official and not FED.search(f"{title} {summary[:400]}"):
            return
        seen.add(k)
        out.append({"k": k, "who": who, "title": title, "link": link, "src": source, "d": t.astimezone(NY).date().isoformat(),
                    "text": summary[:1200], "official": official})

    fds = cfg["fed_speak_feeds"]
    for f in fds:
        try:
            entries = feedparser.parse(http_get(f["url"], retries=1).content).entries
        except Exception as ex:  # noqa: BLE001
            bad.append(f"{f['name']}: {str(ex)[:80]}")
            continue
        for e in entries:
            add(e.get("title"), e.get("link", ""), _t(e), f["name"],
                BeautifulSoup(e.get("summary") or "", "lxml").get_text(" ", strip=True), f.get("official", False))
    for n in news or []:
        if n.get("time"):
            add(n["title"], n.get("link", ""), datetime.fromisoformat(n["time"]), n["source"])
    if len(bad) == len(fds) and not out:
        raise RuntimeError("발언 자료를 하나도 못 받음: " + " / ".join(bad)[:200])
    PROBLEMS.extend(f"연준 발언 {b}" for b in bad)
    # 연설문 원문 먼저, 그다음 새 글부터
    out.sort(key=lambda x: (x["official"], x["d"]), reverse=True)
    out = out[:MAX_ASK]
    for x in out:
        if x["official"]:
            x["text"] = _speech_text(x["link"]) or x["text"]
    return out


def _ask(cands: list[dict], items: list[dict], cfg: dict):
    names = {o["en"]: o["ko"] for o in cfg["fed_officials"]}
    recent = "\n".join(f"- {x['d']} {names.get(x['who'], x['who'])}: {x['ko']}" for x in items[:25]) or "없음"
    listing = "\n\n".join(f"[{i}] {x['d']} ({x['src']}) 이름: {', '.join(x['who'])}\n제목: {x['title']}\n내용: {x['text'] or '없음'}" for i, x in enumerate(cands))
    prompt = f"""아래 글에서 미국 연준 인사가 '직접 한 말'만 골라 한국 개인투자자가 읽기 쉽게 옮기세요.
규칙:
- 그 사람이 한 말이 아니라 남이 그 사람을 두고 한 말, 시장 전망, 인사 소식이면 빼세요.
- 제목과 내용에 있는 것만 쓰고 지어내지 마세요. 숫자와 조건(만약, 가능성)은 그대로 살리세요.
- 같은 사람의 같은 발언이 여러 글에 나오면 가장 자세한 글 하나만 고르세요. '이미 저장한 발언'과 같은 말도 빼세요.
- ko: 무슨 말을 했는지 한두 문장, 90자 이내, '~라고 했어요' 말투. 이름은 넣지 마세요.
- stance: 그 발언에 드러난 금리 방향. up=더 올려야 한다, down=내려야 한다, wait=지켜보거나 데이터를 보고 정하자, none=금리 방향 이야기가 없음(은행 규제·결제 등). 애매하면 wait나 none.

[이미 저장한 발언]
{recent}

[글]
{listing}

JSON 배열: [{{"i": 번호, "who": "이름(영어 성, 위에 적힌 그대로)", "ko": "...", "stance": "up|wait|down|none"}}] (고를 것이 없으면 [])"""
    return llm.ask_json(prompt, cfg) if llm.ai_ready() else None


def _merge(items: list[dict], today: date) -> list[dict]:
    """새것부터 정렬하고, 오래된 것과 한 사람의 하루 발언이 너무 많은 것을 덜어 냄."""
    items = sorted(items, key=lambda x: (x["d"], x.get("official", False)), reverse=True)
    n, out = {}, []
    for x in items:
        c = (x["who"], x["d"])
        n[c] = n.get(c, 0) + 1
        if n[c] <= PER_DAY and x["d"] >= (today - timedelta(days=KEEP)).isoformat():
            out.append(x)
    return out


def load() -> dict:
    try:
        st = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    return {"items": [], "skip": [], "dots": {}, "rate": [], "next": [], **st}


def save(st: dict) -> None:
    FILE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


# ── 점도표·기준금리·다가오는 발언 ─────────────────
def parse_dots(page: bytes) -> dict:
    """연준 전망 표에서 점도표: {"2027": {"4.875": 8, ...}, ..., "장기": {...}}"""
    for t in BeautifulSoup(page, "lxml").find_all("table"):
        rows = [[c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])] for tr in t.find_all("tr")]
        if not rows or not rows[0] or not rows[0][0].startswith("Midpoint of target range"):
            continue
        cols = ["장기" if c.lower().startswith("longer") else c for c in rows[0][1:]]
        out = {c: {} for c in cols}
        for r in rows[1:]:
            for c, v in zip(cols, r[1:]):
                if v.isdigit():
                    out[c][r[0]] = int(v)
        if all(out.values()):
            return out
    raise RuntimeError("점도표 표를 찾지 못함")


def dots(today: date, old: dict) -> dict:
    """점도표는 3·6·9·12월 회의 때만 나와서, 새 회의가 있을 때만 받음."""
    meet = max((d for d, (_, sep) in FOMC.items() if sep and d <= today.isoformat()), default="")
    if not meet or old.get("meet") == meet:
        return old
    page = http_get(f"https://www.federalreserve.gov/monetarypolicy/fomcprojtabl{meet.replace('-', '')}.htm").content
    return {"meet": meet, "y": parse_dots(page)}


def upcoming(cfg: dict, today: date) -> list[dict]:
    """앞으로 3주 안의 발언: 연준 이사는 연준 공식 달력, 연은 총재는 ForexFactory 주간 일정(이번 주만)."""
    out, end = {}, today + timedelta(days=21)
    officials = cfg["fed_officials"]

    def add(title, d, h, m, what):
        who = who_in(title, officials)
        if len(who) == 1 and today <= d <= end:
            out.setdefault((who[0], d.isoformat()), {"who": who[0], "d": d.isoformat(), "time": kst_label(d.isoformat(), h, m) if h is not None else "", "what": what})

    cal = json.loads(http_get("https://www.federalreserve.gov/json/calendar.json").content.decode("utf-8-sig"))
    for ev in cal.get("events", []):
        if ev.get("type") not in ("Speeches", "Testimony"):
            continue
        t = re.match(r"(\d+):(\d+)\s*([ap])", ev.get("time") or "")
        h = int(t[1]) % 12 + (12 if t[3] == "p" else 0) if t else None
        for day in re.findall(r"\d+", str(ev.get("days") or "")):
            try:
                d = date.fromisoformat(f"{ev['month']}-{int(day):02d}")
            except (KeyError, ValueError):
                continue
            add(html.unescape(ev.get("title") or ""), d, h, int(t[2]) if t else 0, "의회 증언" if ev["type"] == "Testimony" else "연설")
    for ev in econ_fc.RAW:
        if ev.get("country") == "USD" and re.search(r"speaks|testifies", ev.get("title", ""), re.I):
            t = datetime.fromisoformat(ev["date"]).astimezone(NY)
            add(ev["title"], t.date(), t.hour, t.minute, "의회 증언" if "estif" in ev["title"] else "연설")
    return sorted(out.values(), key=lambda x: x["d"])


def extras(cfg: dict, today: date) -> None:
    """발언 말고 함께 보여 줄 자료. 하나가 실패하면 지난번 값을 그대로 둠."""
    st = load()
    st["dots"] = safe("점도표", dots, today, st["dots"], default=st["dots"])
    r = safe("기준금리 범위", macro.fred_latest, {"DFEDTARL": "하단", "DFEDTARU": "상단"}, default=[])
    if len(r) == 2:
        st["rate"] = [x["value"] for x in r]
    st["next"] = safe("다가오는 연준 발언", upcoming, cfg, today, default=[x for x in st["next"] if x["d"] >= today.isoformat()])
    save(st)


def refresh(cfg: dict, news: list[dict], today: date) -> list[dict]:
    st = load()
    # AI 없이 번역만 해 둔 것(ai=False)은 다음에 AI가 되면 다시 정리
    done = [x for x in st["items"] if x.get("ai", True)]
    cands = _candidates(cfg, news, {x["k"] for x in done} | set(st["skip"]))
    if not cands:
        return _merge(st["items"], today)
    base = lambda x: {"k": x["k"], "d": x["d"], "link": x["link"], "src": x["src"], "official": x["official"]}  # noqa: E731
    res = _ask(cands, done, cfg)
    if isinstance(res, list):
        new, used = [], set()
        for r in res:
            try:
                i = int(r["i"])
                x = cands[i]
                if i < 0 or i in used or r["who"] not in x["who"] or not str(r["ko"]).strip():
                    continue
            except (KeyError, ValueError, IndexError, TypeError):
                continue
            used.add(i)
            new.append({**base(x), "who": r["who"], "ko": str(r["ko"]).strip(), "stance": r.get("stance") if r.get("stance") in STANCES else "none"})
        st["items"] = done + new
        st["skip"] = (st["skip"] + [x["k"] for i, x in enumerate(cands) if i not in used])[-400:]
    else:  # AI가 안 되면: 한 사람이 '말했다'는 제목만 번역해서 보여 주고, 금리 방향은 나누지 않음
        said = [x for x in cands if len(x["who"]) == 1 and (x["official"] or SAYS.search(x["title"]))]
        kos = llm.translate([x["title"] for x in said]) if said else []
        st["items"] = done + [{**base(x), "who": x["who"][0], "ko": k, "stance": "", "ai": False} for x, k in zip(said, kos)]
    st["items"] = _merge(st["items"], today)
    save(st)
    return st["items"]


def board(items: list[dict], cfg: dict, today: date, st: dict | None = None) -> dict:
    """화면에 넘길 모양: 발언·일정마다 이름·직함·다음 회의 투표권을 붙이고, 점도표에서 중간값을 셈."""
    st = load() if st is None else st
    meet = next_meeting(today)
    off = {o["en"]: {"n": o["ko"], "role": o["role"], "g": o["group"],
                     "v": o["group"] == "board" or o.get("vote") == "always" or int(meet[:4] or 0) in (o.get("vote") or [])}
           for o in cfg["fed_officials"]}
    full = lambda x, ks: {**off[x["who"]], **{k: x.get(k) for k in ks}}  # noqa: E731
    dp, dd = st.get("dots") or {}, []
    for y, c in (dp.get("y") or {}).items():
        if y == dp["meet"][:4] and dp["meet"][5:7] == "12":
            continue  # 12월 회의의 '올해 말'은 이미 정해진 값
        vs = sorted(float(k) for k, n in c.items() for _ in range(n))
        dd.append({"y": y, "c": sorted((float(k), n) for k, n in c.items()), "med": (vs[(len(vs) - 1) // 2] + vs[len(vs) // 2]) / 2, "n": len(vs)})
    return {"meet": meet, "prev": last_decision(today), "left": (date.fromisoformat(meet) - today).days if meet else None, "rate": st.get("rate") or [],
            "dots": dd, "dots_meet": dp.get("meet", ""),
            "next": [full(x, ("d", "time", "what")) for x in st.get("next") or [] if x["who"] in off and x["d"] >= today.isoformat()],
            "items": [full(x, ("who", "d", "ko", "stance", "link", "src")) for x in items if x["who"] in off]}
