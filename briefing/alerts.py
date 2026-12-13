"""장중 속보: 미국 정규장 동안 30분마다 속보 기준에 맞는 뉴스와 중요한 8-K만 텔레그램으로.

    python -m briefing.alerts                        # 장이 열려 있을 때만 동작
    python -m briefing.alerts --dry                  # 장 시간과 상관없이, 보내지 않고 글자만 확인

알림이 많아지지 않게 하는 장치
 - 한 번에 최대 3건, 메시지는 하나로 묶음
 - 보낸 것은 state/alerts.json에 적어 두고, 같은 사건은 다른 언론 기사여도 다시 보내지 않음
 - 금리결정·물가·고용 발표는 같은 종류를 2시간 안에 또 보내지 않음 (발표 직후 기사가 쏟아지기 때문)
"""
import json
import os
import sys
from datetime import datetime, timedelta

from . import breaking, feeds, lite, llm, sec
from .telegram import _e, send_telegram
from .util import DISCLAIMER, NY, PROBLEMS, ROOT, load_config, now_utc, redact, safe

FILE = ROOT / "state" / "alerts.json"
MAX = 3
NEWS_HOURS = 2      # 자동 실행이 늦어질 때를 생각해 2시간 안에 나온 것까지
KEEP_DAYS = 4
ONCE = {"연준 금리결정", "물가 발표", "고용 발표"}
# 8-K 가운데 주가에 바로 영향을 주는 항목. 아래 둘은 흔해서 큰 회사만
ITEMS = {"1.03", "2.01", "2.02", "2.05", "2.06", "4.02", "5.01"}
ITEMS_BIG = {"1.01", "5.02"}
MIN_CAP, BIG_CAP = 1e10, 1e11


def load_sent() -> list[dict]:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))["sent"]
    except (OSError, ValueError, KeyError):
        return []


def save_sent(sent: list[dict], now: datetime) -> None:
    keep = [x for x in sent if now - datetime.fromisoformat(x["t"]) < timedelta(days=KEEP_DAYS)]
    FILE.write_text(json.dumps({"sent": keep}, ensure_ascii=False, indent=1), encoding="utf-8")


def same(a: str, b: str) -> bool:
    """두 제목이 같은 사건인지: 중요한 낱말이 3개 이상, 짧은 쪽의 절반 이상 겹침."""
    x, y = breaking._words(a), breaking._words(b)
    both = len(x & y)
    return a == b or (both >= 3 and both / min(len(x), len(y)) >= 0.5)


def pick_news(heads: list[dict], sent: list[dict], now: datetime) -> list[dict]:
    """속보 기준에 맞고 아직 안 보낸 뉴스. 이미 중요도·번역이 붙은 목록을 받음."""
    out = []
    for n in heads:
        why = breaking.reason(n, now)
        if not why:
            continue
        why = breaking.event_kind(n["title"]) or why
        if any(x["id"] == n["link"] or same(x["title"], n["title"]) for x in sent):
            continue
        if why in ONCE and any(x.get("kind") == why and now - datetime.fromisoformat(x["t"]) < timedelta(hours=2) for x in sent):
            continue
        twin = next((o for o in out if same(o["title"], n["title"]) or (why in ONCE and o["kind"] == why)), None)
        if twin:
            if breaking.outlet(n) != breaking.outlet(twin["n"]):
                twin["outlets"].add(breaking.outlet(n))
            twin["also"].append({"id": n["link"], "title": n["title"]})
            continue
        out.append({"id": n["link"], "title": n["title"], "kind": why, "n": n, "outlets": set(), "also": [],
                    "text": n.get("ko") or n["title"], "link": n["link"], "src": n["source"], "imp": n.get("imp") or 2})
    # 정해진 사건과 속보 표시가 먼저, 그다음 중요도
    return sorted(out, key=lambda x: (x["kind"] == "1시간 이내 주요 뉴스", -x["imp"], -len(x["outlets"])))


def pick_filings(rows: list[dict], stocks: dict, sent: list[dict]) -> list[dict]:
    done, out = {x["id"] for x in sent}, []
    for f in rows:
        cap = (stocks.get(f["ticker"]) or [0, 0, 0, 0])[3]
        codes = set(f.get("codes") or [])
        if f["link"] in done or cap < MIN_CAP or f["form"].endswith("/A"):  # /A는 예전 공시를 고쳐 낸 것
            continue
        hit = codes & (ITEMS | (ITEMS_BIG if cap >= BIG_CAP else set()))
        if hit:
            items = ", ".join(sec.ITEM_KO[c] for c in sorted(hit))
            out.append({"id": f["link"], "title": f"8-K {f['ticker']} {items}", "kind": "8-K", "cap": cap, "link": f["link"],
                        "text": f"{stocks[f['ticker']][0]}({f['ticker']}) {items}", "src": "SEC 8-K", "outlets": set()})
    return sorted(out, key=lambda x: -x["cap"])


def message(items: list[dict]) -> str:
    L = []
    for x in items:
        head = "📑 <b>[공시]</b>" if x["kind"] == "8-K" else "🚨 <b>[속보]</b>"
        more = f" 외 {len(x['outlets'])}곳" if x["outlets"] else ""
        why = f" · {x['kind']}" if x["kind"] not in ("8-K", "속보 표시", "1시간 이내 주요 뉴스") else ""
        L.append(f"{head} <a href=\"{_e(x['link'])}\">{_e(x['text'])}</a>\n{_e(x['src'])}{more}{why}")
    return "\n\n".join(L) + f"\n\n<i>※ {DISCLAIMER}</i>"


def collect(cfg: dict, now: datetime, sent: list[dict]) -> list[dict]:
    heads = safe("뉴스", feeds.headlines, cfg["news_feeds"], NEWS_HOURS, 60, default=[]) or []
    heads = [h for h in heads if h["time"] and not any(x["id"] == h["link"] for x in sent)]
    # AI는 중요도와 번역에만 씀. 아침 브리핑에 쓸 무료 한도를 남기려고 가벼운 모델부터
    light = {**cfg, "gemini_models": cfg.get("gemini_models_light") or cfg.get("gemini_models", [])}
    heads = safe("뉴스 번역", llm.translate_headlines, heads, light, default=heads) if heads else []
    news = pick_news(heads or [], sent, now)
    filings = safe("8-K", sec.latest_8k_all, NEWS_HOURS, 4, default=[]) or []
    return (news + pick_filings(filings, lite.load()["stocks"], sent))[:MAX]


def main():
    dry = "--dry" in sys.argv
    now = now_utc()
    ny = now.astimezone(NY)
    hours = lite.session(ny)
    # 자동 실행이 조금 늦을 수 있어 마감 뒤 20분까지는 마지막으로 한 번 확인
    if not dry and not (hours and hours[0] <= ny <= hours[1] + timedelta(minutes=20)):
        print(f"지금은 미국 정규장 시간이 아니에요 (뉴욕 {ny:%m/%d %H:%M})")
        return
    sent = load_sent()
    items = collect(load_config(), now, sent)
    for p in PROBLEMS:
        print("[문제]", redact(p))
    if not items:
        print("새 속보가 없어요")
        return
    msg = message(items)
    if dry:
        print(msg)
        return
    err = send_telegram(msg)
    # 한 곳이라도 받았으면 보낸 것으로 기록 (다른 곳 때문에 같은 속보가 되풀이되지 않게)
    chats = [c for c in (os.environ.get("TELEGRAM_CHAT_ID") or "").split(",") if c.strip()]
    if not err or (chats and err.count("번째 값:") < len(chats)):
        for x in items:  # 함께 묶인 다른 언론 기사도 보낸 것으로 기록
            sent += [{"id": y["id"], "title": y["title"], "kind": x["kind"], "t": now.isoformat(timespec="seconds")} for y in [x, *x.get("also", [])]]
        save_sent(sent, now)
        print(f"{len(items)}건 보냄")
    if err:
        sys.exit("텔레그램 전송 실패: " + redact(err))


if __name__ == "__main__":
    main()
