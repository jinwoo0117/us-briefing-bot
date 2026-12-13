"""AI 요약·번역. Gemini(무료 등급) → Claude → 단순 번역 순서로 시도합니다."""
import json
import os
import re
import time

import requests

from .util import PROBLEMS


_GEMINI = {"last": 0.0, "fails": 0, "dead": set()}  # dead: 없어졌거나 오늘 한도를 다 쓴 모델


def ai_ready() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY"))


def _gemini(prompt: str, models: list[str]):
    """모델을 차례로 시도하고, 한도 초과·일시 오류면 잠시 쉬었다 한 번 더 돌아봅니다."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key or _GEMINI["fails"] >= 3:  # 연속 3번 실패하면 이번 실행에서는 그만 시도
        return None
    why = {}  # 모델마다 마지막 실패 이유
    for attempt in range(2):
        live = [m for m in models if m not in _GEMINI["dead"]]
        if not live:
            break
        if attempt:
            time.sleep(40)
        for m in live:
            time.sleep(max(0.0, 6 - (time.time() - _GEMINI["last"])))  # 무료 등급의 분당 횟수 제한
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                    headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                    json={"contents": [{"parts": [{"text": prompt}]}],
                          "generationConfig": {"temperature": 0.3}},
                    timeout=120,
                )
            except requests.RequestException as e:
                why[m] = type(e).__name__
                continue
            finally:
                _GEMINI["last"] = time.time()
            if r.status_code in (400, 401, 403):  # 키 자체의 문제라 다시 해도 소용없음
                _GEMINI["fails"] = 99
                raise RuntimeError(f"{r.status_code} GEMINI_API_KEY 또는 요청이 거절됨: {_err(r)}")
            if not r.ok:
                why[m] = f"{r.status_code} {_err(r)[:60]}"
                if r.status_code == 404 or (r.status_code == 429 and "PerDay" in r.text):
                    _GEMINI["dead"].add(m)
                continue
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                out = "".join(p.get("text", "") for p in parts)
            except (KeyError, IndexError, ValueError):
                out = ""
            if out:
                _GEMINI["fails"] = 0
                return out
            why[m] = "빈 응답"
    _GEMINI["fails"] += 1
    raise RuntimeError(" / ".join(f"{m} {w}" for m, w in why.items()) or "쓸 수 있는 모델이 없음")


def _err(r) -> str:
    try:
        return str(r.json()["error"]["message"])[:90]
    except Exception:  # noqa: BLE001
        return ""


def _claude(prompt: str, model: str):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": model, "max_tokens": 3000, "messages": [{"role": "user", "content": prompt}]},
        timeout=120,
    )
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"])


def ask(prompt: str, cfg: dict):
    for fn, arg in ((_gemini, cfg.get("gemini_models", [])), (_claude, cfg.get("claude_model"))):
        try:
            out = fn(prompt, arg)
            if out:
                return out
        except Exception as e:  # noqa: BLE001
            PROBLEMS.append(f"AI 요약({fn.__name__}): {str(e)[:400]}")
    return None


def ask_json(prompt: str, cfg: dict):
    txt = ask(prompt + "\n\n반드시 JSON만 출력하세요. 설명이나 ``` 표시는 넣지 마세요.", cfg)
    if not txt:
        return None
    m = re.search(r"\{.*\}|\[.*\]", txt, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        PROBLEMS.append("AI 요약: JSON 해석 실패")
        return None


def _batches(texts, size=3000):
    """(번호, 글)을 한 번에 보낼 만큼씩 묶습니다."""
    buf, n = [], 0
    for i, t in enumerate(texts):
        t = " ".join(str(t or "").split())  # 글 안의 줄바꿈은 없앰 (줄 단위로 나눠 받기 때문)
        if not t:
            continue
        if buf and n + len(t) > size:
            yield buf
            buf, n = [], 0
        buf.append((i, t))
        n += len(t) + 1
    if buf:
        yield buf


def translate(texts: list[str]) -> list[str]:
    """AI 키가 없을 때 쓰는 단순 번역 (구글 번역, 무료). 여러 줄을 한 번에 보내 요청 수를 줄입니다."""
    out, fails = list(texts), 0
    for part in _batches(texts):
        for wait in (1, 5, 20):
            time.sleep(wait)
            try:
                r = requests.post("https://translate.googleapis.com/translate_a/single",
                                  params={"client": "gtx", "sl": "auto", "tl": "ko", "dt": "t"},
                                  data={"q": "\n".join(t for _, t in part)}, timeout=30)
                r.raise_for_status()
                lines = "".join(x[0] or "" for x in r.json()[0]).split("\n")
                if len(lines) != len(part):
                    raise ValueError("줄 수가 다름")
                for (i, _), ko in zip(part, lines):
                    out[i] = ko.strip() or out[i]
                break
            except Exception:  # noqa: BLE001
                continue
        else:
            fails += len(part)
    if fails:
        PROBLEMS.append(f"번역: {fails}개는 번역하지 못해 영어로 둠")
    return out


# ── 브리핑용 프롬프트 ─────────────────────────
def market_story(numbers: str, headlines: list[dict], fed: list[dict], cfg: dict, upcoming: str = ""):
    hl = "\n".join(f"[{i}] ({h['source']}) {h['title']}" for i, h in enumerate(headlines[:80]))
    fd = "\n".join(f"[F{i}] ({f['kind']}) {f['title']} — {f['summary'][:300]}" for i, f in enumerate(fed)) or "없음"
    prompt = f"""당신은 한국 개인투자자를 위한 미국증시 마감 브리핑 작성자입니다.
투자자는 영어 원문을 읽기 어려워합니다. 아래 '숫자'와 '헤드라인'만 근거로 쓰고, 없는 사실은 지어내지 마세요.
금리는 주가보다 하루쯤 늦은 값일 수 있으니, 숫자 옆의 기준 날짜가 다르면 '(12-10 기준)'처럼 날짜를 함께 쓰세요.
근거가 부족하면 '뚜렷한 단일 원인은 확인되지 않음'이라고 쓰세요. 매수·매도 추천은 하지 마세요.

[오늘 숫자]
{numbers}

[뉴스 헤드라인]
{hl}

[연준 발표·연설]
{fd}

[다가오는 일정]
{upcoming or "없음"}

다음 JSON을 만드세요:
{{
 "headline": "오늘 장을 한 문장으로 (40자 이내)",
 "summary": [{{"h": "지수", "t": "지수 흐름"}}, {{"h": "섹터·종목", "t": "강한·약한 섹터와 주도주"}}, {{"h": "금리·원자재", "t": "금리·달러·유가·변동성"}}, {{"h": "배경", "t": "오르내린 배경과 분위기"}}] (이 4개 소제목 그대로. t는 1~2문장, 120자 이내, 숫자를 넣어 구체적으로, '~했어요' 말투),
 "watch": ["다음 장에서 지켜볼 것 3개 (예정된 지표·실적·이벤트, 중요한 가격대). 각 50자 이내"],
 "reasons": ["오르내린 이유를 근거 헤드라인과 함께 2~4개, 각 80자 이내. 끝에 근거 번호 [3] 처럼 표시"],
 "news": [{{"i": 헤드라인번호, "why": "시장에 왜 중요한지 한 줄"}}  ... 시장에 가장 중요한 것 10개 이하],
 "fed": [{{"i": "F번호", "ko": "제목 번역", "point": "핵심 내용 한두 문장"}}]
}}"""
    return ask_json(prompt, cfg)


def expert_summary(source: str, title: str, text: str, cfg: dict):
    prompt = f"""다음은 '{source}'에 새로 올라온 글입니다. 한국 개인투자자를 위해 정리하세요.
제목: {title}
본문 일부:
{text[:6000]}

JSON: {{"title_ko": "제목 번역", "summary": ["핵심 3줄, 각 70자 이내"], "takeaway": "투자자가 생각해 볼 점 한 줄"}}"""
    return ask_json(prompt, cfg)


NEWS_CATS = ["연준·금리", "경제지표", "실적", "기업", "테크·AI", "정책·정치", "원자재·환율", "시장 흐름", "기타"]


def translate_headlines(heads: list[dict], cfg: dict) -> list[dict]:
    """헤드라인 전부를 한국어로 번역하고 분류·중요도를 붙입니다 (40개씩 나눠 요청)."""
    out = [dict(h, ko="", cat="기타", imp=2) for h in heads]
    for start in range(0, len(heads), 40):
        part = heads[start:start + 40]
        listing = "\n".join(f"[{start + i}] {h['title']}" for i, h in enumerate(part))
        prompt = f"""다음 미국 금융 뉴스 헤드라인을 한국 개인투자자가 읽기 쉬운 자연스러운 한국어로 모두 번역하세요.
회사명은 한국에서 흔히 쓰는 이름(엔비디아, 애플 등)으로, 티커는 괄호에 남기세요.
각 헤드라인마다 분류(cat)를 다음 중 하나로: {", ".join(NEWS_CATS)}
중요도(imp): 3=시장 전체에 영향, 2=특정 업종·대형주, 1=작은 소식
{listing}

JSON 배열: [{{"i": 번호, "ko": "번역", "cat": "분류", "imp": 숫자}}] — 빠짐없이 모든 번호"""
        res = ask_json(prompt, cfg)
        if isinstance(res, list):
            for r in res:
                try:
                    o = out[int(r["i"])]
                    o.update(ko=r.get("ko", ""), cat=r.get("cat", "기타") if r.get("cat") in NEWS_CATS else "기타",
                             imp=int(r.get("imp", 2)))
                except (KeyError, ValueError, IndexError, TypeError):
                    continue
    missing = [o for o in out if not o["ko"]]
    if missing:
        for o, k in zip(missing, translate([o["title"] for o in missing])):
            o["ko"] = k
    return out


def company_profiles(items: list[dict], cfg: dict):
    """회사 영어 소개를 한국 개인투자자용 한국어 설명으로 (8개씩)."""
    listing = "\n\n".join(f"[{x['t']}] {x['n']} / {x['sector']} / {x['industry']}\n{x['summary']}" for x in items)
    prompt = f"""아래는 미국 상장사들의 영어 사업 소개입니다. 한국 개인투자자가 이해하기 쉽게 한국어로 정리하세요.
- one: 어떤 회사인지 한 줄 (40자 이내)
- how: 어떻게 돈을 버는지 2~3문장 (주요 제품·서비스, 누가 고객인지)
- know: 이 회사에 투자할 때 알아야 할 점 3개 (실적을 좌우하는 핵심 변수, 경쟁 구도, 주요 위험). 각 60자 이내
주어진 소개와 널리 알려진 사실만 쓰세요. 최근 주가·실적 숫자나 확인되지 않은 뉴스는 쓰지 마세요.

{listing}

JSON 배열: [{{"t": "티커", "one": "...", "how": "...", "know": ["...", "...", "..."]}}]"""
    res = ask_json(prompt, cfg)
    if isinstance(res, list):
        return res
    # AI가 없으면 소개 앞부분만 번역
    kos = translate([". ".join(x["summary"].split(". ")[:2]) for x in items])
    return [{"t": x["t"], "one": "", "how": ko, "know": []} for x, ko in zip(items, kos)]
