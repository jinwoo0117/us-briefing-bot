"""자동 실행이 두 번 돌지 않게 확인 (GitHub Actions에서만 씀, 설치할 것 없음).

    python scripts/already_done.py briefing.yml 21:40

예정 시각(UTC, 월~금) 뒤에 만든 실행이 이미 성공했으면 skip=true를 남긴다.
GitHub 예약이 몇 시간씩 밀리거나 중계 시계(cloudflare/clock.js)와 겹쳐도 텔레그램이 한 번만 가게 하는 용도.
확인에 실패하면 건너뛰지 않는다 (안 올라가는 것보다 두 번 도는 편이 나음).
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone


def last_slot(now: datetime, hhmm: str) -> datetime:
    """지금보다 앞선 가장 가까운 평일 예정 시각."""
    h, m = map(int, hhmm.split(":"))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    while t > now or t.weekday() >= 5:
        t -= timedelta(days=1)
    return t


def done(runs: list, me: str) -> bool:
    return any(r["conclusion"] == "success" and str(r["id"]) != me for r in runs)


def main():
    workflow, hhmm = sys.argv[1:3]
    since = last_slot(datetime.now(timezone.utc), hhmm)
    skip = False
    try:
        q = urllib.parse.urlencode({"created": f">={since:%Y-%m-%dT%H:%M:%SZ}", "branch": "main", "per_page": 50})
        url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{workflow}/runs?{q}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            skip = done(json.load(r)["workflow_runs"], os.environ.get("GITHUB_RUN_ID", ""))
    except Exception as e:  # noqa: BLE001
        print("확인 실패, 그대로 실행해요:", type(e).__name__)
    print(f"{since:%m-%d %H:%M} UTC 뒤에 이미 끝난 실행:", "있음 → 건너뜀" if skip else "없음 → 실행")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"skip={'true' if skip else 'false'}\n")


if __name__ == "__main__":
    main()
