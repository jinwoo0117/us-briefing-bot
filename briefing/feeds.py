"""뉴스 헤드라인(RSS)과 대가들의 새 글 감지."""
import calendar
import html
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

import feedparser
from bs4 import BeautifulSoup

from .util import PROBLEMS, http_get, now_utc


def _t(e):
    t = e.get("published_parsed") or e.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), timezone.utc) if t else None


def headlines(feeds: list[dict], hours=30, limit=150) -> list[dict]:
    cutoff = now_utc() - timedelta(hours=hours)
    out, seen = [], set()
    for f in feeds:
        try:
            # 야후는 긴 브라우저 이름표를 막아서 config.yaml의 ua 값으로 바꿔 요청
            feed = feedparser.parse(http_get(f["url"], headers={"User-Agent": f["ua"]} if f.get("ua") else None).content)
        except Exception as e:  # noqa: BLE001
            PROBLEMS.append(f"뉴스 {f['name']}: {str(e)[:100]}")
            continue
        for e in feed.entries:
            t = _t(e)
            title = html.unescape(e.get("title") or "").strip()  # 제목에 &quot; 같은 기호가 그대로 남는 언론사가 있음
            key = "".join(ch for ch in title.lower() if ch.isalnum())[:60]
            if not title or key in seen or (t and t < cutoff):
                continue
            seen.add(key)
            out.append({"source": f["name"], "title": title, "link": e.get("link", ""),
                        "time": t.isoformat() if t else ""})
    out.sort(key=lambda x: x["time"], reverse=True)
    return out[:limit]


def _article_text(url: str) -> str:
    try:
        soup = BeautifulSoup(http_get(url).text, "lxml")
        ps = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        return "\n".join(p for p in ps if len(p) > 60)[:8000]
    except Exception:  # noqa: BLE001
        return ""


def new_expert_posts(sources: list[dict], state: dict, max_per_source=2) -> list[dict]:
    """처음 보는 출처는 기존 글을 모두 '본 것'으로 기록만 하고 알리지 않습니다."""
    seen = set(state.setdefault("experts_seen", []))
    inited = set(state.setdefault("experts_init", []))
    found = []
    for s in sources:
        try:
            items = []
            if s["type"] == "feed":
                feed = feedparser.parse(http_get(s["url"]).content)
                for e in feed.entries[:15]:
                    text = BeautifulSoup(e.get("summary", "") or "", "lxml").get_text(" ", strip=True)
                    if e.get("content"):
                        text = BeautifulSoup(e["content"][0].get("value", ""), "lxml").get_text(" ", strip=True)
                    items.append({"link": e.get("link", ""), "title": e.get("title", ""), "text": text})
            else:
                soup = BeautifulSoup(http_get(s["url"]).text, "lxml")
                pat = re.compile(s["pattern"])
                for a in soup.find_all("a", href=True):
                    href = urljoin(s["url"], a["href"]).split("#")[0]
                    if pat.search(href) and href not in [i["link"] for i in items]:
                        items.append({"link": href, "title": a.get_text(" ", strip=True), "text": ""})
            if not items:
                continue
            if s["name"] not in inited:
                seen.update(i["link"] for i in items)
                inited.add(s["name"])
                continue
            new = [i for i in items if i["link"] not in seen][:max_per_source]
            for i in new:
                seen.add(i["link"])
                if len(i["text"]) < 500:
                    i["text"] = _article_text(i["link"]) or i["text"]
                if not i["title"]:
                    i["title"] = i["link"].rstrip("/").split("/")[-1].replace("-", " ")
                found.append({"source": s["name"], **i})
        except Exception as e:  # noqa: BLE001
            PROBLEMS.append(f"대가 글 {s['name']}: {str(e)[:100]}")
            continue
    state["experts_seen"] = list(seen)
    state["experts_init"] = list(inited)
    return found
