"""맥에서 서학개미 자료를 받아 GitHub에 올리기.

SEIBro(예탁결제원)는 해외 IP를 막아서, 한국에 있는 맥에서 받아요.
맥이 켜지거나 잠자기에서 깰 때 launchd가 이걸 실행해요(설정: scripts/seohak_mac_setup.sh).
마지막으로 받은 지 6시간이 안 됐으면 아무것도 안 해요. 받은 자료가 바뀌었을 때만 state/seohak.json을 커밋해서 올려요.
다음 날 아침 브리핑이 이 파일을 읽어 K-Flow 화면에 보여 줘요.

    python3 -m briefing.seohak_sync          # 필요할 때만
    python3 -m briefing.seohak_sync --force  # 지금 바로
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta

from . import seohak
from .util import KST, ROOT

MIN_GAP = timedelta(hours=6)


def git(*a, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *a], check=check, capture_output=True, text=True)


def _core(o: dict) -> dict:
    return {k: v for k, v in (o or {}).items() if k != "got"}


def main() -> int:
    force = "--force" in sys.argv
    now = datetime.now(KST)
    old = seohak._load()
    try:
        if not force and old.get("got") and now - datetime.fromisoformat(old["got"]) < MIN_GAP:
            print(f"[{now:%m-%d %H:%M}] 받은 지 6시간이 안 됐어요. 건너뜀")
            return 0
    except Exception:  # noqa: BLE001
        pass
    git("pull", "--rebase", "--autostash", "-q", check=False)
    old = seohak._load()
    new = seohak.refresh()
    print(f"[{now:%m-%d %H:%M}] 결제일 {new['setl']} · 보관 {new.get('hold_day')} · 기록 {len(new['days'])}일")
    if json.dumps(_core(old), sort_keys=True) == json.dumps(_core(new), sort_keys=True):
        print("바뀐 자료 없음. 올리지 않음")
        return 0
    git("add", "state/seohak.json")
    git("-c", "user.name=jinwoo0117", "-c", "user.email=jinwoo0117@users.noreply.github.com",
        "commit", "-q", "-m", f"서학개미 자료 (결제일 {new['setl']}, 맥에서 받음)")
    for _ in range(3):
        if git("push", "-q", check=False).returncode == 0:
            print("올림")
            return 0
        git("pull", "--rebase", "-q", check=False)
    print("올리기 실패. 다음 실행 때 다시 해요")
    return 1


if __name__ == "__main__":
    sys.exit(main())
