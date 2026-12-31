// 브리핑 시계 (Cloudflare Workers, 이름 briefing-clock)
// GitHub 예약 실행이 몇 시간씩 밀려서, 정해진 시각에 GitHub의 '직접 실행' 단추를 대신 눌러 준다.
// 설정법: cloudflare/README.md 의 '브리핑 시계'. 비밀값 GITHUB_TOKEN 은 Cloudflare에만 넣는다 (이 저장소 Actions 쓰기 권한만).
// 크론은 */5 * * * * 하나만 쓰고, 무엇을 언제 누를지는 아래 표에서 정한다.
const REPO = "jinwoo0117/us-briefing-bot";

// 시각은 UTC (한국 시간 - 9시간), 월~금. auto가 true면 이미 끝난 실행이 있을 때 건너뛴다 → 두 번째 시각은 실패했을 때를 위한 것
const JOBS = [
  { file: "briefing.yml", at: ["21:40", "22:40"], auto: true },      // 미국증시 브리핑: 한국 06:40, 07:40
  { file: "kr-briefing.yml", at: ["07:05", "07:45"], auto: true },   // 국내증시 브리핑: 한국 16:05, 16:45
  { file: "premarket.yml", at: ["13:00", "13:30"], auto: true },     // 개장 전 리포트: 한국 22:00, 22:30
  { file: "alerts.yml", at: [13, 14, 15, 16, 17, 18, 19, 20, 21].flatMap(h => [`${h}:05`, `${h}:35`]), auto: false },  // 장중 속보
];

export function due(ms) {
  const t = new Date(ms), day = t.getUTCDay(), hm = t.toISOString().slice(11, 16);
  return day === 0 || day === 6 ? [] : JOBS.filter(j => j.at.includes(hm));
}

async function gh(env, path, body) {
  return fetch(`https://api.github.com/repos/${REPO}/actions/workflows${path}`, {
    method: body ? "POST" : "GET",
    headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "briefing-clock" },
    body: body ? JSON.stringify(body) : undefined,
  });
}

async function press(env, job) {
  const r = await gh(env, `/${job.file}/dispatches`, { ref: "main", ...(job.auto ? { inputs: { auto: "true" } } : {}) });
  console.log(job.file, r.ok ? "눌렀어요" : `실패 ${r.status}`);
  if (!r.ok) throw new Error(`${job.file} ${r.status}`);
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(Promise.all(due(event.scheduledTime).map(j => press(env, j))));
  },
  // 주소를 열면 열쇠가 맞는지만 보여 준다 (아무것도 실행하지 않음)
  async fetch(req, env) {
    let msg = "GITHUB_TOKEN 비밀값이 아직 없어요";
    if (env.GITHUB_TOKEN) {
      const r = await gh(env, "/briefing.yml");
      msg = r.ok ? "준비됐어요. 정해진 시각에 브리핑을 실행해요" : `열쇠가 맞지 않아요 (${r.status})`;
    }
    return new Response(msg, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
  },
};
