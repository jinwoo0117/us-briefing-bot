# 미국증시 브리핑 봇: 작업 메모

사용자는 코딩 초보예요. 설명은 쉬운 한국어로 짧게 해 주세요.

## 구조
- 매일 아침 GitHub Actions가 `python -m briefing.main`을 실행 → `docs/`(웹페이지)와 `state/`(기록)를 저장하고 텔레그램으로 보냄
- 화면 확인은 `python -m briefing.main --demo` → `demo_output/index.html` (가짜 데이터, 인터넷 필요 없음)
- `briefing/render_html.py` 화면 틀, `briefing/app_js.py` 화면 동작, `briefing/etf_js.py` ETF 투자 화면 동작, `briefing/styles.py` 색·배치
- 화면은 디자인 하나(D안, 밝은 화면). 메뉴 5개와 그 안의 화면 묶음은 `render_html.py`의 `GROUPS`. 예전 `b.html`은 `index.html`로 넘겨 주기만 함
- 시장 탭의 지수 차트 자료는 `market.py`의 `index_charts`(5분봉 + 일봉), 그리기는 `app_js.py`의 `drawIx`
- 종목·테마·ETF 분류는 모두 `config.yaml`에서 바꿈
- 자동 실행: `briefing.yml`(화~토 06:40), `premarket.yml`(평일 22:00), `alerts.yml`(정규장 30분마다), `options-now.yml`(직접 누를 때)

## 지킬 것
- 저장소가 **공개**라서 키·토큰·채팅 ID·이메일을 코드, 커밋, 로그, 페이지에 넣지 않기. 키는 GitHub Secrets에만 두고, 바꿀 때는 이름만 알려 주기
- 기존 기능과 데이터는 빼지 않기. 강제 push는 먼저 물어보기
- 커밋 작성자는 `jinwoo0117@users.noreply.github.com`
- `d["news"]`의 순서를 바꾸지 않기 (AI가 쓰는 `[번호]`가 그 순서를 가리킴)
- `state/no_send_once` 파일을 커밋하면 다음 실행 한 번만 텔레그램을 보내지 않음
- 저장소 안의 `us-briefing-bot/` 폴더는 사용자가 예전에 올린 사본. 건드리지 않기

## 알아 둘 것
- 야후 원/달러 월간 기록에는 만 배 작은 값이 섞여 있음 (2015~2017년 다섯 달). `etf.py`의 `_despike`가 앞뒤 평균으로 고침
- 적립식 계산은 매달 마지막 거래일 종가에 샀다고 봄. "환율 포함"은 2003년 12월부터만 가능
- 월간 가격(`docs/etf`): 목록에 있는 종목은 매일, 나머지는 하루 150개씩 돌아가며 갱신

## 진행 상황 (2026-12-13)
- [x] 1단계 오류 정리
- [x] 2단계 뉴스·테마·요약 ('오늘의 한 줄'로 이름 변경)
- [x] 3단계 ETF 투자 화면 (적립식 계산기, 대표 ETF 목록, 안내 문구)
- [x] 4단계 디자인 변경 (D안 · 차트 데스크 밝은 화면으로 통일)
- [x] 5단계 추가 기능 (개장 전 리포트·장중 속보의 첫 실제 발송은 2026-12-14 밤에 확인 필요)
- [x] 마지막: workflow 실행 → 텔레그램 채널·페이지 확인 (2026-12-13, 수집 문제 0건)

남은 확인: 2026-12-14 밤 개장 전 리포트(22:00)와 장중 속보가 실제로 오는지
