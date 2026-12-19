# 실시간 주도주 중계 서버 (Cloudflare Workers)

브리핑 페이지는 GitHub가 하루 한 번 만드는 고정 파일이라 장중에 바뀌지 않아요.
이 서버가 장중 1분마다 야후 시세를 받아 저장해 두고, 페이지의 '시장 › 실시간 주도주' 화면이 그것을 읽어 가요.

- 코드: `worker.js` (입장·단계·확정 기준은 맨 위 `RULE`)
- 설정: `wrangler.toml` (1분마다 실행, 저장소 이름 `LIVE`)
- 키·비밀번호는 쓰지 않아요. 무료 요금제로 충분해요 (저장은 하루 약 400번, 무료 한도 1,000번).

## 처음 한 번 설정 (Cloudflare 화면에서)
1. dash.cloudflare.com 가입 → Workers & Pages → Create → Worker → 이름 `live-leaders` → Deploy
2. Edit code → `worker.js` 내용을 통째로 붙여 넣고 Deploy
3. Storage & Databases → KV → Create → 이름 `live-leaders`
4. 워커의 Settings → Bindings → Add → KV namespace, 변수 이름 `LIVE`, 3에서 만든 것 선택
5. Settings → Variables → `THEMES_URL` = `https://jinwoo0117.github.io/us-briefing-bot/live/themes.json`
6. Settings → Triggers → Cron → `* 13-21 * * 1-5`
7. 워커 주소(…workers.dev) 뒤에 `/test`를 붙여 열면 지금 값이 보이는지 확인
8. 그 주소를 `config.yaml`의 `live_url`에 넣으면 다음 브리핑부터 페이지가 그곳을 읽어요

## 확인
- `주소/index.json`: 모은 날짜 목록
- `주소/2026-12-18.json`: 그날 1분 단위 기록
- 장 시간이 아니면 저장하지 않아요. `/test`는 저장 없이 지금 값만 보여 줘요.
