// 실시간 주도주 중계 서버 (Cloudflare Workers, 무료 요금제로 충분)
//
// 하는 일
//  1) 1분마다(cron) 야후 '오늘 많이 오른 종목' 목록 두 개(중대형주·소형주)를 받아 거래대금을 계산
//  2) 그 시각의 순위를 오늘 기록(KV 저장소의 day:날짜)에 한 줄 더하고, 단계 변화로 '타임라인' 기록을 씀
//  3) 브리핑 페이지가 GET /index.json, GET /2026-12-18.json 으로 읽어 감
//
// 규칙(입장·단계·확정 기준)은 아래 RULE. 파이썬 쪽 briefing/live.py와 같은 형식의 자료를 만듦.
// 키나 비밀번호는 쓰지 않음 (야후 공개 목록만 읽음).

const RULE = {
  min_change: 8, min_dv: 100e6, min_price: 2,
  stages: [[8, "포착"], [10, "상승"], [15, "강세"], [20, "급등"]],
  confirm_change: 20, confirm_dv: 500e6, lanes: 5, keep: 30,
};
const LISTS = ["day_gainers", "small_cap_gainers"];
const UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36";

const stageOf = ch => RULE.stages.reduce((s, x, i) => (ch >= x[0] ? i + 1 : s), 0);
const money = v => (v >= 1e9 ? `$${(v / 1e9).toFixed(1)}B` : `$${Math.round(v / 1e6)}M`);

function nyNow(ms = Date.now()) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZoneName: "shortOffset",
  }).formatToParts(new Date(ms)).map(x => [x.type, x.value]));
  const off = (p.timeZoneName.match(/GMT([+-]\d+)/) || [0, "-5"])[1];
  const offs = (off.startsWith("-") ? "-" : "+") + String(Math.abs(+off)).padStart(2, "0") + ":00";
  return { date: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}`, iso: `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}${offs}` };
}

async function fetchRows() {
  const seen = new Map();
  let state = null, lastTime = 0;
  for (const id of LISTS) {
    const u = `https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=${id}&count=250&formatted=false&lang=en-US&region=US`;
    const r = await fetch(u, { headers: { "User-Agent": UA, Accept: "application/json" } });
    if (!r.ok) throw new Error(`야후 ${id} ${r.status}`);
    const j = await r.json();
    for (const x of j?.finance?.result?.[0]?.quotes || []) {
      if (x.quoteType !== "EQUITY" || !x.regularMarketPrice || !x.regularMarketVolume || x.regularMarketPrice < RULE.min_price) continue;
      state = state || x.marketState;
      lastTime = Math.max(lastTime, x.regularMarketTime || 0);
      const prev = x.regularMarketPreviousClose;
      const ch = x.regularMarketChangePercent ?? (prev ? (x.regularMarketPrice / prev - 1) * 100 : 0);
      const hi = x.regularMarketDayHigh && prev ? (x.regularMarketDayHigh / prev - 1) * 100 : ch;
      seen.set(x.symbol, [x.symbol, x.shortName || x.longName || x.symbol, +ch.toFixed(2),
        Math.round(x.regularMarketPrice * x.regularMarketVolume), +hi.toFixed(2)]);
    }
  }
  return { rows: [...seen.values()], state, lastTime };
}

async function themeMap(env) {
  try {
    const r = await fetch(env.THEMES_URL || "https://jinwoo0117.github.io/us-briefing-bot/live/themes.json", { cf: { cacheTtl: 3600 } });
    if (r.ok) return await r.json();
  } catch (e) { /* 없으면 '기타' */ }
  return {};
}

function addEvents(prev, cur, day) {
  const before = new Map(prev.map(x => [x[0], x]));
  const out = [];
  for (const [t, ch, dv] of cur) {
    const s = stageOf(ch);
    if (!s || dv < RULE.min_dv) continue;
    const p = before.get(t);
    const ps = p && p[2] >= RULE.min_dv ? stageOf(p[1]) : 0;
    if (s > ps) out.push(`${t} ${RULE.stages[s - 1][1]} ${ps ? "진출" : "진입"}(${RULE.stages[s - 1][0]}%)`);
    if (ch >= RULE.confirm_change && dv >= RULE.confirm_dv && !day.confirmed.includes(t)) {
      day.confirmed.push(t);
      out.push(`${t} 주도주 확정`);
    }
  }
  const q = cur.filter(x => stageOf(x[1]) && x[2] >= RULE.min_dv).sort((a, b) => stageOf(b[1]) - stageOf(a[1]) || b[2] - a[2]);
  const lead = q.length ? q[0][0] : null;
  if (lead && lead !== day.lead) out.push(`${lead} 1등 ${day.lead ? "역전" : "출발"}`);
  day.lead = lead || day.lead;
  return out;
}

async function run(env, force = false, dry = false) {
  const now = nyNow();
  const { rows, state, lastTime } = await fetchRows();
  const fresh = lastTime && nyNow(lastTime * 1000).date === now.date;  // 오늘 거래된 값인지 (휴장일 걸러냄)
  const key = `day:${now.date}`;
  let day = await env.LIVE.get(key, "json");
  const regular = state === "REGULAR";
  if (!force) {
    if (!fresh) return "오늘 거래 없음 (휴장)";
    if (!regular && (!day || day.closed)) return `장 시간 아님 (${state})`;
  }
  const keep = rows.filter(x => x[3] >= RULE.min_dv / 2 && x[2] >= RULE.min_change / 2)
    .sort((a, b) => b[3] - a[3]).slice(0, RULE.keep);
  if (!day) {
    day = { date: now.date, rule: { min_change: RULE.min_change, min_dv: RULE.min_dv, stages: RULE.stages,
      confirm_change: RULE.confirm_change, confirm_dv: RULE.confirm_dv, lanes: RULE.lanes }, info: {}, snaps: [], log: [], confirmed: [], lead: null };
  }
  const tm = keep.some(x => !day.info[x[0]]) ? await themeMap(env) : {};
  for (const [t, n] of keep) if (!day.info[t]) day.info[t] = [n, tm[t] || "기타"];
  const cur = keep.map(([t, , ch, dv, hi]) => [t, ch, dv, hi]);
  const prev = day.snaps.length ? day.snaps[day.snaps.length - 1][1] : [];
  for (const m of addEvents(prev, cur, day)) day.log.push([now.hm, m]);
  const last = day.snaps[day.snaps.length - 1];
  if (last && last[0] === now.hm) last[1] = cur; else day.snaps.push([now.hm, cur]);
  day.upd = now.iso;
  day.closed = !regular;
  if (dry) return { 시험: "저장하지 않음", 시각: now.hm, 상태: state, 입장: cur.filter(x => stageOf(x[1]) && x[2] >= RULE.min_dv).length, 순위: cur.slice(0, 8), 기록: day.log.slice(-5) };
  await env.LIVE.put(key, JSON.stringify(day), { expirationTtl: 60 * 60 * 24 * 90 });  // 90일 보관
  const idx = (await env.LIVE.get("index", "json")) || { dates: [] };
  if (!idx.dates.includes(now.date) || idx.closed !== day.closed) {
    idx.dates = [...new Set([...idx.dates, now.date])].sort().slice(-60);
    idx.latest = idx.dates[idx.dates.length - 1];
    idx.closed = day.closed;
    await env.LIVE.put("index", JSON.stringify(idx));
  }
  return `${now.hm} 저장: ${cur.slice(0, 3).map(x => `${x[0]} +${x[1]}% ${money(x[2])}`).join(", ")}`;
}

const CORS = { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=20" };

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(run(env).then(m => console.log(m)).catch(e => console.log("실패", e.message)));
  },
  async fetch(req, env) {
    if (!env.LIVE) return new Response(JSON.stringify({ error: "저장소 연결(KV, 이름 LIVE)이 아직 없어요" }), { status: 500, headers: CORS });
    const p = new URL(req.url).pathname.replace(/^\/+/, "");
    if (p === "index.json") {
      const idx = (await env.LIVE.get("index", "json")) || { dates: [] };
      if (idx.latest) idx.upd = ((await env.LIVE.get(`day:${idx.latest}`, "json")) || {}).upd;
      return new Response(JSON.stringify(idx), { headers: CORS });
    }
    const m = p.match(/^(\d{4}-\d\d-\d\d)\.json$/);
    if (m) {
      const v = await env.LIVE.get(`day:${m[1]}`);
      return new Response(v || "{}", { status: v ? 200 : 404, headers: CORS });
    }
    if (p === "test") {  // 장 시간이 아니어도 지금 값을 받아 보기 (저장은 안 함)
      try { return new Response(JSON.stringify(await run(env, true, true)), { headers: CORS }); }
      catch (e) { return new Response(JSON.stringify({ error: e.message }), { status: 500, headers: CORS }); }
    }
    return new Response(JSON.stringify({ hello: "실시간 주도주 중계 서버", try: ["/index.json", "/test"] }), { headers: CORS });
  },
};
