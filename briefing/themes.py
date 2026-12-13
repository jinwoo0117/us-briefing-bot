"""주도테마: config.yaml의 themes 묶음별 수익률·대장주·거래대금 순위."""


def _avg(rows, k):
    v = [r[k] for r in rows if r.get(k) is not None]
    return sum(v) / len(v) if v else None


def _brief(r):
    return {"t": r["t"], "ch": r["ch"]}


def build(themes: dict, uni_rows: list[dict]) -> list[dict]:
    """테마마다 종목 수익률을 똑같은 비중으로 평균 (큰 회사 하나가 테마 전체를 좌우하지 않게).
    대장주는 시가총액이 가장 큰 종목, best는 오늘 가장 많이 오른 종목. 1일 수익률이 높은 순서로 돌려줌."""
    by = {r["t"]: r for r in uni_rows}
    out = []
    for name, tickers in (themes or {}).items():
        rows = [by[t] for t in dict.fromkeys(map(str, tickers)) if t in by and by[t].get("ch") is not None]
        if len(rows) < 2:
            continue
        out.append({
            "name": name, "ch": _avg(rows, "ch"), "w": _avg(rows, "w"), "n": len(rows), "up": sum(1 for r in rows if r["ch"] > 0),
            "dv": sum(r.get("dv") or 0 for r in rows),
            "lead": _brief(max(rows, key=lambda r: r.get("c") or r.get("hw") or 0)),
            "best": _brief(max(rows, key=lambda r: r["ch"])),
            "rows": [{k: r.get(k) for k in ("t", "n", "ch", "w", "dv")} for r in sorted(rows, key=lambda r: -(r.get("dv") or 0))],
        })
    for i, x in enumerate(sorted(out, key=lambda x: -x["dv"]), 1):
        x["dv_rank"] = i
    return sorted(out, key=lambda x: -x["ch"])
