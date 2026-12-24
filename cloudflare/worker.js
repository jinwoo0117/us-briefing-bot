// 실시간 주도주 중계 서버 (Cloudflare Workers, 무료 요금제로 충분)
//
// 하는 일
//  1) 1분마다(cron) 야후 '오늘 많이 오른 종목' 목록 두 개(중대형주·소형주)를 받아 거래대금을 계산
//  2) 그 시각의 순위를 오늘 기록(KV 저장소의 day:날짜)에 한 줄 더하고, 단계 변화로 '타임라인' 기록을 씀
//     - '급등주'(RULE)와 '대형 주도주'(BIG, 시총 100억 달러 이상)를 같은 기록 안에 따로 쌓음 (대형은 day.big)
//  3) 브리핑 페이지가 GET /index.json, GET /2026-12-18.json 으로 읽어 감
//
// 규칙(입장·단계·확정 기준)은 아래 RULE. 파이썬 쪽 briefing/live.py와 같은 형식의 자료를 만듦.
// 키나 비밀번호는 쓰지 않음 (야후 공개 목록만 읽음).

const VER = "12-24 조기 마감";  // /test 맨 앞에 보임 (붙여 넣은 코드가 새것인지 확인용)
const RULE = {
  min_change: 8, min_dv: 100e6, min_price: 2,
  stages: [[8, "포착"], [10, "상승"], [15, "강세"], [20, "급등"]],
  confirm_change: 20, confirm_dv: 500e6, lanes: 5, keep: 30,
};
// 대형 주도주. 순위 = 상승률 × √(거래대금 × 평소 대비 거래량), 평소보다 적게 거래되면 깎음. 파이썬 live.py의 BIG과 같게
const BIG = {
  min_cap: 10e9, min_change: 3, min_dv: 300e6,
  stages: [[3, "포착"], [5, "상승"], [7, "강세"], [10, "급등"]],
  confirm_change: 5, confirm_dv: 1e9, confirm_rv: 1.5, rank: "score", lanes: 5,
};
const BIG_KEEP = 20;
// 개장 뒤 몇 분이면 하루 거래량의 얼마가 보통 끝나 있는지 (2026-12 대형주 40개 5분봉 중앙값)
const PACE = [[0, .04], [5, .09], [30, .196], [60, .295], [90, .362], [120, .436], [150, .496], [180, .554], [210, .598], [240, .641],
  [270, .69], [300, .734], [330, .777], [360, .837], [385, .93], [390, 1]];
const HALF = ["2026-12-24", "2027-11-26"];  // 오후 1시에 끝나는 날
const SKIP = new Set(["GOOG", "BRK-A", "FOX", "NWS"]);  // 같은 회사의 다른 주식
const LISTS = ["day_gainers", "small_cap_gainers"];
const UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36";

const stageOf = (ch, r = RULE) => r.stages.reduce((s, x, i) => (ch >= x[0] ? i + 1 : s), 0);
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

function pace(date, hm) {
  const [h, mi] = hm.split(":").map(Number), end = HALF.includes(date) ? 210 : 390;  // 일찍 끝나는 날은 보통 날 오후 1시까지의 거래량과 비교
  const m = Math.min(end, Math.max(0, (h - 9) * 60 + mi - 30));
  const i = PACE.findIndex(x => m <= x[0]), [b, y] = PACE[i], [a, x] = PACE[i - 1] || [0, y];
  return b === a ? y : x + (y - x) * (m - a) / (b - a);
}

async function fetchRows(now) {
  const seen = new Map(), big = new Map(), at = new Map();
  let state = null, lastTime = 0;
  const todo = LISTS.map(id => [id, 0]);
  for (const [id, from] of todo) {
    const u = `https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=${id}&start=${from}&count=250&formatted=false&lang=en-US&region=US`;
    const r = await fetch(u, { headers: { "User-Agent": UA, Accept: "application/json" } });
    if (!r.ok) throw new Error(`야후 ${id} ${r.status}`);
    const j = await r.json();
    const res = j?.finance?.result?.[0];
    if (id === "day_gainers" && !from && res?.total > 250) todo.push([id, 250]);  // 크게 오른 날은 다음 쪽까지
    for (const x of res?.quotes || []) {
      if (x.quoteType !== "EQUITY" || !x.regularMarketPrice || !x.regularMarketVolume || x.regularMarketPrice < RULE.min_price) continue;
      state = state || x.marketState;
      lastTime = Math.max(lastTime, x.regularMarketTime || 0);
      const prev = x.regularMarketPreviousClose;
      const ch = x.regularMarketChangePercent ?? (prev ? (x.regularMarketPrice / prev - 1) * 100 : 0);
      const hi = x.regularMarketDayHigh && prev ? (x.regularMarketDayHigh / prev - 1) * 100 : ch;
      seen.set(x.symbol, [x.symbol, x.shortName || x.longName || x.symbol, +ch.toFixed(2),
        Math.round(x.regularMarketPrice * x.regularMarketVolume), +hi.toFixed(2)]);
      const row = seen.get(x.symbol), avg = x.averageDailyVolume3Month;
      row.push(avg ? x.regularMarketVolume / avg : null);
      at.set(x.symbol, x.regularMarketTime || 0);
      if (x.marketCap >= BIG.min_cap && avg && !SKIP.has(x.symbol)) big.set(x.symbol, row);
    }
  }
  // 장이 막 열렸을 때는 아직 첫 거래가 안 잡힌 종목이 전날 값으로 나옴 → 가장 새 시세와 같은 날짜의 것만 씀
  const last = nyNow(lastTime * 1000), [h, mi] = last.hm.split(":").map(Number);
  const dayStart = lastTime - (h * 60 + mi + 1) * 60;
  const pc = last.date === now.date ? pace(now.date, now.hm) : 1;  // 오늘 거래가 아직 없으면 지난 거래일 하루 치와 비교
  for (const [t, row] of seen) {
    if (at.get(t) < dayStart) { seen.delete(t); big.delete(t); }
    else if (row[5] != null) row[5] = +(row[5] / pc).toFixed(2);  // 평소 대비 거래량
  }
  return { rows: [...seen.values()], big: [...big.values()], state, lastTime };
}

async function themeMap(env) {
  try {
    const r = await fetch(env.THEMES_URL || "https://jinwoo0117.github.io/us-briefing-bot/live/themes.json", { cf: { cacheTtl: 3600 } });
    if (r.ok) return await r.json();
  } catch (e) { /* 없으면 '기타' */ }
  return {};
}

const ranked = cur => cur.filter(x => stageOf(x[1]) && x[2] >= RULE.min_dv).sort((a, b) => stageOf(b[1]) - stageOf(a[1]) || b[2] - a[2]);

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
  const q = ranked(cur);
  const lead = q.length ? q[0][0] : null;
  if (lead && lead !== day.lead) out.push(`${lead} 1등 ${day.lead ? "역전" : "출발"}`);
  day.lead = lead || day.lead;
  return out;
}

// 대형 주도주의 지금 순위 한 줄을 day.big에 더함 (파이썬 live.py의 big_snapshot과 같음)
// 평소보다 적게 거래된 종목(1배 미만)은 배수의 제곱만큼 점수를 깎음
const score = x => x[1] * Math.sqrt(x[2] / 1e9 * x[4]) * Math.min(1, x[4]) ** 2;
function addBig(day, last, hm, rows, tm) {
  const b = day.big = day.big || { rule: BIG, info: {}, log: [], confirmed: [], lead: null };
  const cur = rows.filter(x => x[2] >= BIG.min_change && x[3] >= BIG.min_dv).map(([t, , ch, dv, hi, rv]) => [t, ch, dv, hi, rv])
    .sort((x, y) => score(y) - score(x)).slice(0, BIG_KEEP);
  const names = new Map(rows.map(x => [x[0], x[1]]));
  for (const [t] of cur) if (!b.info[t]) b.info[t] = [names.get(t), tm[t] || "기타"];
  const before = new Map((last ? last[1] : []).map(x => [x[0], stageOf(x[1], BIG)]));
  for (const x of cur) {
    const s = stageOf(x[1], BIG), ps = before.get(x[0]) || 0;
    if (s > ps) b.log.push([hm, `${x[0]} ${BIG.stages[s - 1][1]} ${ps ? "진출" : "진입"}(${BIG.stages[s - 1][0]}%)`]);
    if (x[1] >= BIG.confirm_change && x[2] >= BIG.confirm_dv && x[4] >= BIG.confirm_rv && !b.confirmed.includes(x[0])) {
      b.confirmed.push(x[0]);
      b.log.push([hm, `${x[0]} 주도주 확정`]);
    }
  }
  // 1·2위가 엎치락뒤치락할 때 기록이 도배되지 않게, 앞 1위보다 점수가 10% 넘게 높을 때만 적음
  const old = cur.find(x => x[0] === b.lead);
  if (cur.length && cur[0][0] !== b.lead && score(cur[0]) > (old ? score(old) : 0) * 1.1) {
    b.log.push([hm, `${cur[0][0]} 1등 ${b.lead ? "역전" : "출발"}`]);
    b.lead = cur[0][0];
  }
  return cur;
}

// 1·2위의 장 시작부터 지금까지 5분 흐름. 야후 상승 목록에는 많이 오른 동안만 나오므로, 그 전 시간은 종목 차트에서 받아 옴.
// day.lines[티커] = [09:35의 상승률, 09:40의 상승률, …] (없는 칸은 null). 못 받으면 다음 분에 다시 해 봄
async function addLines(day, hm, ticks) {
  const [h, mi] = hm.split(":").map(Number), done = Math.min(78, Math.floor(((h - 9) * 60 + mi - 30) / 5));
  const L = day.lines = day.lines || {};
  await Promise.all([...new Set(ticks)].filter(t => (L[t] || []).length < done).map(async t => {
    try {
      const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(t)}?interval=5m&range=1d`, { headers: { "User-Agent": UA, Accept: "application/json" } });
      const x = r.ok && (await r.json())?.chart?.result?.[0];
      const prev = x?.meta?.chartPreviousClose, open = x?.meta?.currentTradingPeriod?.regular?.start;
      if (!prev || !open || !x.timestamp) return;
      const out = [];
      x.timestamp.forEach((s, k) => {
        const i = Math.round((s - open) / 300), c = x.indicators.quote[0].close[k];
        if (i >= 0 && i < done && c != null) out[i] = +((c / prev - 1) * 100).toFixed(2);
      });
      if (out.length) L[t] = Array.from(out, v => v ?? null);
    } catch (e) { /* 다음 분에 다시 */ }
  }));
}

// 왜 오르는지: 오늘 나온 야후 뉴스 제목 가운데 '그 종목이 (오른다) + (이유)'가 함께 적힌 것만 골라 이유 종류를 붙임.
// 제목에 이유가 없거나 종류를 알 수 없으면 비워 둠 (짐작하지 않음)
const UP = /\b(ris(?:e|es|ing)|rose|jump(?:s|ed|ing)?|surg(?:e|es|ed|ing)|soar(?:s|ed|ing)?|gain(?:s|ed|ing)?|climb(?:s|ed|ing)?|rall(?:y|ies|ied|ying)|pop(?:s|ped)|spik(?:e|es|ed|ing)|skyrocket(?:s|ed|ing)?)\b/i;
const OLD = /\?|\b(yesterday|last (?:week|month|year)|in a (?:week|month|year)|this (?:year|month|week)|year to date|ytd|in 20\d\d|since)\b|\bvs\b/i;
const CAUSE = [
  ["실적·전망 소식", /earnings|results|quarter|\bq[1-4]\b|revenue|guidance|outlook|forecast|profit/i],
  ["임상·승인 소식", /\bfda\b|trial|approv|drug|phase [1-3]/i],
  ["인수·합병 소식", /acqui|merger|takeover|buyout/i],
  ["지수 편입 소식", /(?:join|added to|inclusion|enter).*(?:s&p|nasdaq|dow|index)/i],
  ["정책·규제 소식", /tariff|export|\bban\b|trade (?:war|truce|deal)|truce|regulat|\bbill\b|white house|congress|sanction/i],
  ["계약·수주 소식", /contract|\border|\bdeal\b|lease|customer|partner|agreement/i],
  ["큰손 매수 소식", /\bbuys?\b|buying|bought|stake/i],
  ["투자의견 소식", /analyst|upgrad|price target|rating|initiat|wall street/i],
  ["신제품·기술 소식", /launch|unveil|product|breakthrough|debut/i],
  ["생산·사업 소식", /\bmine\b|plant|production|expansion|steady/i],
  ["자사주·배당 소식", /buyback|repurchase|dividend|stock split/i],
  ["사업 매각 소식", /to sell|sale of|divest/i],
  ["금리·물가 소식", /inflation|rate cut|\bfed\b|treasury/i],
];
const NICK = { SPCX: "SpaceX|Space Exploration", GOOGL: "Alphabet|Google", META: "Meta", SMCI: "Super ?micro", BRK: "Berkshire" };
const COMMON = /^(the|first|american|united|general|applied|super|advanced|new|national|global|space|western|southwest|royal|critical|energy|digital|quantum|usa|us|bank|check|palo|taiwan)$/i;
const GROUP = /\b(rare[- ]earth|chip|semiconductor|memory|crypto|bitcoin|quantum|nuclear|uranium|solar|airline|space|biotech|software|oil|gold|steel|bank)\s+(?:stocks|miners|shares)\b/i;
function whyOf(t, name, news, today) {
  const w = name.replace(/[^\w\s&.-]/g, " ").split(/\s+/).filter(Boolean);
  const nick = NICK[t] || (w[0] && w[0].length >= 4 && !COMMON.test(w[0]) ? w[0] : w.slice(0, 2).join(" "));
  const me = new RegExp(`\\b(?:${t.replace(/\W/g, "\\$&")}|${NICK[t] ? nick : nick.replace(/\W/g, "\\$&")})\\b`, NICK[t] || nick.length > 4 ? "i" : "");
  for (const a of news || []) {
    const h = a.title || "", rel = a.relatedTickers || [], at = nyNow(a.providerPublishTime * 1000);
    if (at.date !== today || at.hm < "04:00" || OLD.test(h) || !/^https:\/\//.test(a.link || "")) continue;
    const up = UP.exec(h);
    if (!up) continue;
    const before = h.slice(0, up.index), after = h.slice(up.index + up[0].length);
    const m = me.exec(before), g = GROUP.exec(before);
    // 주어가 이 종목(오른다는 말 바로 앞)이거나, 이 종목이 딸린 업종 이야기이거나, 이 종목만 다룬 기사
    const mine = (m && up.index - m.index < 45) || (g && rel.includes(t)) || (rel.length === 1 && rel[0] === t);
    if (!mine) continue;
    const c = /(?:\b(?:as|after|on|following|amid|thanks to)\b|:)\s*(.+)/i.exec(after);
    const cause = c ? c[1] : /;\s*(?:shares|stock)\s*$/i.test(before) ? before : "";
    const k = cause && CAUSE.find(x => x[1].test(cause));
    if (k && k[0].startsWith("큰손") && /\binto\b/i.test(cause) && !me.test(cause)) continue;  // 다른 회사를 산 이야기
    if (k) return { k: k[0], p: a.publisher || "", u: a.link, h: h.slice(0, 200), pub: at.hm };
  }
  return null;
}
// 두 순위의 위 5종목 중 아직 이유를 못 찾은 것을 10분에 한 번씩 찾아봄 (한 번에 5종목까지)
// 한 종목을 찾다가 나온 기사에 다른 종목의 이유가 있을 수 있어 받은 기사를 모두 모아서 봄. at = 화면에 보이기 시작할 시각
async function addWhy(day, now_, at, ticks) {
  const W = day.why = day.why || {}, tried = day.why_try = day.why_try || {}, now = +now_.hm.slice(0, 2) * 60 + +now_.hm.slice(3);
  const todo = [...new Set(ticks)].filter(t => !W[t] && !(now - tried[t] < 10)).slice(0, 5);
  if (!todo.length) return false;
  const news = [];
  await Promise.all(todo.map(async t => {
    tried[t] = now;
    try {
      const r = await fetch(`https://query1.finance.yahoo.com/v1/finance/search?q=${encodeURIComponent(t)}&newsCount=10&quotesCount=0`, { headers: { "User-Agent": UA, Accept: "application/json" } });
      if (r.ok) news.push(...((await r.json()).news || []));
    } catch (e) { /* 다음에 다시 */ }
  }));
  for (const t of new Set(ticks)) {
    const y = !W[t] && whyOf(t, (day.info[t] || day.big.info[t] || [t])[0], news, now_.date);
    if (y) W[t] = { ...y, at };
  }
  return true;
}

// 하루 기록은 장 끝 무렵 수백 KB가 됨. 매분 통째로 풀었다 다시 묶으면 무료 요금제 계산 시간(한 번에 10ms)을 넘을 수 있어서,
// 쌓인 순위(snaps)는 글자 그대로 두고 마지막 줄만 풀어 봄. 저장 모양: {"snaps":[…],"big_snaps":[…],"date":…나머지}
const S1 = '{"snaps":[', S2 = '],"big_snaps":[', S3 = '],"date":';
function unpack(text) {
  if (!text) return null;
  if (!text.startsWith(S1)) {  // 예전 모양으로 저장된 날
    const { snaps, ...head } = JSON.parse(text);
    return { head, snaps: JSON.stringify(snaps).slice(1, -1), big: "" };
  }
  const b = text.lastIndexOf(S2), c = text.lastIndexOf(S3);
  return { head: JSON.parse('{"date":' + text.slice(c + S3.length)), snaps: text.slice(S1.length, b), big: text.slice(b + S2.length, c) };
}
const pack = (head, snaps, big) => {
  const { date, ...rest } = head;
  return S1 + snaps + S2 + big + S3 + JSON.stringify(date) + "," + JSON.stringify(rest).slice(1);
};
// 쌓인 글자에서 ':'은 시각("09:31")에만 나오므로, 마지막 ':'으로 마지막 줄의 시작을 찾음
const lastAt = s => s.lastIndexOf(":") - 4;
const lastSnap = s => (s ? JSON.parse(s.slice(lastAt(s))) : null);
function addSnap(s, hm, cur) {
  const line = JSON.stringify([hm, cur]);
  if (!s) return line;
  const at = lastAt(s);
  return s.startsWith(`["${hm}"`, at) ? s.slice(0, at) + line : s + "," + line;
}

const topOf = (cur, big) => [...big.slice(0, 5), ...ranked(cur).slice(0, 5)].map(x => x[0]);

async function run(env, force = false, dry = false) {
  const now = nyNow();
  const { rows, big, state, lastTime } = await fetchRows(now);
  const fresh = lastTime && nyNow(lastTime * 1000).date === now.date;  // 오늘 거래된 값인지 (휴장일 걸러냄)
  const key = `day:${now.date}`;
  const old = unpack(await env.LIVE.get(key));
  let day = old && old.head;
  const regular = state === "REGULAR";
  if (!force) {
    if (!fresh) return "오늘 거래 없음 (휴장)";
    if (!regular && day && day.closed && day.big && old.snaps && old.big) {  // 장이 끝난 뒤에는 이유만 마저 찾음 (마감 기사)
      const a = lastSnap(old.snaps), b = lastSnap(old.big);
      if (await addWhy(day, now, b[0], topOf(a[1], b[1]))) await env.LIVE.put(key, pack(day, old.snaps, old.big), { expirationTtl: 60 * 60 * 24 * 90 });
      return "장 마감, 이유만 찾음";
    }
    if (!regular && (!day || day.closed)) return `장 시간 아님 (${state})`;
  }
  const keep = rows.filter(x => x[3] >= RULE.min_dv / 2 && x[2] >= RULE.min_change / 2)
    .sort((a, b) => b[3] - a[3]).slice(0, RULE.keep);
  if (!day) {
    day = { date: now.date, rule: { min_change: RULE.min_change, min_dv: RULE.min_dv, stages: RULE.stages,
      confirm_change: RULE.confirm_change, confirm_dv: RULE.confirm_dv, lanes: RULE.lanes }, info: {}, log: [], confirmed: [], lead: null };
  }
  const known = day.big ? day.big.info : {};
  const tm = keep.some(x => !day.info[x[0]]) || big.some(x => x[2] >= BIG.min_change && x[3] >= BIG.min_dv && !known[x[0]]) ? await themeMap(env) : {};
  for (const [t, n] of keep) if (!day.info[t]) day.info[t] = [n, tm[t] || "기타"];
  const cur = keep.map(([t, , ch, dv, hi, rv]) => [t, ch, dv, hi, rv]);
  const prev = old && old.snaps ? lastSnap(old.snaps)[1] : [];
  for (const m of addEvents(prev, cur, day)) day.log.push([now.hm, m]);
  const bigCur = addBig(day, old && lastSnap(old.big), now.hm, big, tm);
  await addLines(day, now.hm, [...ranked(cur).slice(0, 2), ...bigCur.slice(0, 2)].map(x => x[0]));
  await addWhy(day, now, now.hm, topOf(cur, bigCur));
  day.upd = now.iso;
  day.closed = !regular;
  if (dry) return { 버전: VER, 시험: "저장하지 않음", 시각: now.hm, 상태: state, 입장: cur.filter(x => stageOf(x[1]) && x[2] >= RULE.min_dv).length, 대형: bigCur.slice(0, 8), 급등: cur.slice(0, 8), 이유: day.why, 기록: day.log.slice(-5) };
  await env.LIVE.put(key, pack(day, addSnap(old ? old.snaps : "", now.hm, cur), addSnap(old ? old.big : "", now.hm, bigCur)), { expirationTtl: 60 * 60 * 24 * 90 });  // 90일 보관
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
      if (idx.latest) idx.upd = (((await env.LIVE.get(`day:${idx.latest}`)) || "").match(/"upd":"([^"]+)"/) || [])[1];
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
