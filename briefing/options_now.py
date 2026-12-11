"""원하는 종목의 옵션을 바로 계산합니다 (GitHub Actions '옵션 즉시 계산'에서 실행).

    python -m briefing.options_now TSLA,AMD,COIN
"""
import sys

from . import options, options_store
from .util import NY, now_kst


def main():
    tickers = [t.strip().upper() for t in " ".join(sys.argv[1:]).replace(",", " ").split() if t.strip()]
    if not tickers:
        print("티커를 입력하세요. 예: python -m briefing.options_now TSLA,AMD")
        return
    index = options_store.load_index()
    today = now_kst().astimezone(NY).date()
    for t in tickers[:20]:
        try:
            o = options.analyze(t, today, None, 5)
            options_store.save(t, options_store.compact(o, today.isoformat()), index)
            print(f"{t}: 완료 (현재가 {o['spot']:.2f}, 만기 {len(o['expiries'])}개)")
        except Exception as e:  # noqa: BLE001
            print(f"{t}: 실패 — {e}")


if __name__ == "__main__":
    main()
