"""Secrets 값이 올바른 모양인지 실행 첫머리에 확인합니다.
잘못된 값(한글 설명문, 빈칸 등)은 쓰지 않고 '수집하지 못한 자료'에 이유를 남깁니다."""
import os
import re

from .util import PROBLEMS

RULES = {
    "TELEGRAM_BOT_TOKEN": (r"^\d{6,}:[A-Za-z0-9_-]{30,}$", "숫자:영문 형태의 BotFather 토큰"),
    "TELEGRAM_CHAT_ID": (r"^\s*(-?\d{5,}|@[A-Za-z][A-Za-z0-9_]{3,})(\s*,\s*(-?\d{5,}|@[A-Za-z][A-Za-z0-9_]{3,}))*\s*$", "숫자 ID 또는 @채널이름 (여러 곳이면 쉼표로 구분)"),
    "FRED_API_KEY": (r"^[a-z0-9]{32}$", "영문 소문자+숫자 32자리"),
    "GEMINI_API_KEY": (r"^(AIza[0-9A-Za-z_-]{20,}|AQ\.[0-9A-Za-z_.-]{20,})$", "AQ. 또는 AIza로 시작하는 키 (Google AI Studio에서 발급)"),
    "ANTHROPIC_API_KEY": (r"^sk-ant-[0-9A-Za-z_-]{20,}$", "sk-ant-로 시작하는 키"),
    "SEC_USER_AGENT": (r"^[ -~]+@[ -~]+$", "영문 이름과 이메일 (예: Jinwoo Lee me@gmail.com)"),
    "BARGO_API_KEY": (r"^[ -~]{8,}$", "Bargo 키"),
}


def check():
    for name, (pat, hint) in RULES.items():
        raw = os.environ.get(name)
        if raw is None or raw == "":
            continue
        v = raw.strip()
        if v != raw:
            os.environ[name] = v  # 앞뒤 빈칸은 조용히 지움
        if not re.match(pat, v):
            why = "한글이 들어 있어요" if re.search(r"[^\x00-\x7f]", v) else "모양이 달라요"
            PROBLEMS.append(f"🔑 Secret {name} 값이 잘못됐어요({why}). 올바른 값: {hint}. 이번에는 이 키 없이 실행했어요.")
            os.environ.pop(name, None)
