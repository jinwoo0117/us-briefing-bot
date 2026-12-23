"""공통 도구: 설정 읽기, 인터넷 요청, 기록(state) 저장, 시간 계산."""
import json
import os
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
KST = ZoneInfo("Asia/Seoul")
NY = ZoneInfo("America/New_York")

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

# 실행 중 생긴 문제를 모아 두었다가 페이지 맨 아래에 보여 줍니다.
PROBLEMS: list[str] = []
# 페이지 맨 아래와 텔레그램 끝에 붙는 안내 문구
DISCLAIMER = "이 자료는 투자 권유가 아니라 정보 제공용이에요. 투자 판단과 책임은 본인에게 있어요."
# 수집에 실패한 부분의 이름. 화면에서 "해당 없음"과 "수집 실패"를 구분하는 데 씁니다.
FAILED: set[str] = set()


def load_config() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    with open(ROOT / "valuechain.yaml", encoding="utf-8") as f:  # 테마 사전 (chain.py)
        cfg["valuechain"] = yaml.safe_load(f)
    return cfg


def now_kst() -> datetime:
    return datetime.now(KST)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def http_get(url, *, params=None, headers=None, timeout=20, sec=False, retries=2):
    """인터넷에서 자료를 가져옵니다. 실패하면 두 번까지 다시 시도합니다."""
    h = {"User-Agent": BROWSER_UA}
    if sec:
        # SEC는 연락 가능한 이름+이메일을 User-Agent에 넣으라고 요구합니다.
        h["User-Agent"] = os.environ.get("SEC_USER_AGENT", "briefing-bot contact@example.com")
    if headers:
        h.update(headers)
    last = None
    for i in range(retries + 1):
        try:
            r = requests.get(url, params=params, headers=h, timeout=timeout)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


def safe(section: str, fn, *args, default=None, **kwargs):
    """한 부분이 실패해도 브리핑 전체가 멈추지 않도록 감싸 줍니다."""
    try:
        return fn(*args, **kwargs)
    except Exception as e:  # noqa: BLE001
        msg = f"{section}: {type(e).__name__}: {str(e)[:160]}"
        PROBLEMS.append(msg)
        FAILED.add(section)
        print("[문제]", msg)
        traceback.print_exc()
        return default


# ── 이미 본 글/공시를 기억하는 파일 (state/seen.json) ──
STATE_FILE = ROOT / "state" / "seen.json"


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
    return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    # 너무 커지지 않게 각 목록은 최근 500개만 보관
    for k, v in state.items():
        if isinstance(v, list):
            state[k] = v[-500:]
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")


SECRET_NAMES = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "FRED_API_KEY", "GEMINI_API_KEY",
                "ANTHROPIC_API_KEY", "SEC_USER_AGENT", "BARGO_API_KEY")


def redact(text: str) -> str:
    """오류 문장에 키가 섞여 공개 웹페이지에 실리지 않도록 가립니다."""
    import re as _re
    s = str(text)
    for n in SECRET_NAMES:
        v = os.environ.get(n)
        for x in [v, *(v.split(",") if v and n == "TELEGRAM_CHAT_ID" else [])]:
            if x and len(x.strip()) >= 6:
                s = s.replace(x.strip(), "***")
    s = _re.sub(r"(api_key|apikey|key|token)=([^&\s'\"]+)", r"\1=***", s, flags=_re.I)
    s = _re.sub(r"/bot\d+:[A-Za-z0-9_-]+", "/bot***", s)
    return s


def tidy_problems() -> list[str]:
    """키를 가리고, 똑같은 문제는 한 줄로 묶습니다."""
    from collections import Counter
    return [p + (f" (같은 문제 {n}번)" if n > 1 else "") for p, n in Counter(redact(p) for p in PROBLEMS).items()]
