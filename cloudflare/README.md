# 실시간 주도주 중계 서버 (Cloudflare Workers)

브리핑 페이지는 GitHub가 하루 한 번 만드는 고정 파일이라 장중에 바뀌지 않아요.
이 서버가 장중 1분마다 야후 시세를 받아 저장해 두고, 페이지의 '시장 › 실시간 주도주' 화면이 그것을 읽어 가요.

- 코드: `worker.js` (기준은 맨 위 `RULE`(급등주)과 `BIG`(대형 주도주))
- 설정: `wrangler.toml` (1분마다 실행, 저장소 이름 `LIVE`)
- 키·비밀번호는 쓰지 않아요. 무료 요금제로 충분해요 (저장은 하루 약 400번, 무료 한도 1,000번).

## 처음 한 번 설정 (Cloudflare 화면에서)
1. dash.cloudflare.com 가입 → Workers & Pages → Create → Worker → 이름 `live-leaders` → Deploy
2. Edit code → `worker.js` 내용을 통째로 붙여 넣고 Deploy
3. Storage & Databases → KV → Create → 이름 `live-leaders`
4. 워커의 Settings → Bindings → Add → KV namespace, 변수 이름 `LIVE`, 3에서 만든 것 선택
5. Settings → Triggers → Cron → `* 13-21 * * MON-FRI`
6. 워커 주소(…workers.dev) 뒤에 `/test`를 붙여 열면 지금 값이 보이는지 확인
7. 그 주소를 `config.yaml`의 `live_url`에 넣으면 다음 브리핑부터 페이지가 그곳을 읽어요

## 코드를 새로 바꿀 때 (worker.js가 바뀌면 한 번씩)
1. GitHub에서 `cloudflare/worker.js`를 열고 복사 단추(Copy raw file)로 전체 복사
2. dash.cloudflare.com → Workers & Pages → `live-leaders` → Edit code
3. 원래 있던 코드를 모두 지우고 붙여 넣은 뒤 Deploy
4. 워커 주소 뒤에 `/test`를 붙여 열어서 맨 앞의 `버전`이 새 코드의 `VER`와 같으면 끝. 지금까지 쌓인 기록은 그대로 남아요

## 확인
- `주소/index.json`: 모은 날짜 목록
- `주소/2026-12-18.json`: 그날 1분 단위 기록
- 장 시간이 아니면 저장하지 않아요. `/test`는 저장 없이 지금 값만 보여 줘요.

---

# 브리핑 시계 (Cloudflare Workers, `clock.js`)

GitHub 예약 실행이 몇 시간씩 밀릴 때가 있어서, 이 시계가 정해진 시각에 GitHub의 '직접 실행'을 대신 눌러요.
이미 올라간 날은 건너뛰어서(`scripts/already_done.py`) GitHub 예약과 겹쳐도 텔레그램은 한 번만 가요.

## 처음 한 번 설정
1. GitHub 열쇠 만들기: github.com → Settings → Developer settings → Fine-grained tokens → Generate new token
   - Repository access: **Only select repositories** → `us-briefing-bot`
   - Permissions → Repository permissions → **Actions: Read and write** (다른 것은 그대로)
   - 만료일이 지나면 시계가 멈추니 날짜를 적어 두기
2. dash.cloudflare.com → Workers & Pages → Create → Worker → 이름 `briefing-clock` → Deploy
3. Edit code → `clock.js` 내용을 통째로 붙여 넣고 Deploy
4. Settings → Variables and Secrets → Add → 종류 **Secret**, 이름 `GITHUB_TOKEN`, 값은 1의 열쇠 → Deploy
   (열쇠는 이 저장소나 채팅에 절대 적지 않기)
5. Settings → Triggers → Cron → `*/5 * * * *`
6. 워커 주소를 열어 "준비됐어요"가 보이면 끝

시각을 바꾸려면 `clock.js`의 `JOBS` 표(UTC)를 고치고 다시 붙여 넣어요.
