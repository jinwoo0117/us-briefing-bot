# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# 미국증시 브리핑 봇: 작업 메모

사용자는 코딩 초보예요. 설명은 쉬운 한국어로 짧게 해 주세요.

## 실행 명령
```bash
pip3 install -r requirements.txt                 # Python 3.12 (Actions와 같게)
python3 -m briefing.main --demo                  # 가짜 데이터, 인터넷·키 필요 없음 → demo_output/index.html
python3 -m briefing.main --no-send               # 실제 수집, 텔레그램 안 보냄 → docs/ (15~30분, 키 필요)
python3 -m briefing.premarket --dry              # 개장 전 리포트 글자만 확인
python3 -m briefing.premarket --dry --at 2026-12-11T08:00   # 그 시각(미 동부)인 것처럼
python3 -m briefing.alerts --dry                 # 장 시간과 상관없이 장중 속보 글자만 확인
python3 -m briefing.options_now TSLA,AMD         # 옵션 즉시 계산 → docs/options/
python3 -m briefing.kr_main --demo               # 국내증시 페이지 가짜 데이터 → demo_output/kr.html
```
- 화면 보기: `.claude/launch.json`에 `demo`(8766, demo_output)와 `docs`(8765) 정적 서버가 있음
- 테스트·린터는 없음. 바꾼 뒤에는 `--demo`로 화면을, `--dry`로 텔레그램 글을 확인
- `--demo`는 `briefing/demo.py`의 가짜 데이터를 씀. `d`에 새 키를 넣으면 `demo.py`에도 넣어야 데모 화면에 보임

## 구조
- 매일 아침 GitHub Actions가 `python -m briefing.main`을 실행 → `docs/`(웹페이지, GitHub Pages)와 `state/`(기록)를 커밋하고 텔레그램으로 보냄
- 흐름: `main.collect()`가 각 모듈(market, prices, feeds, sec, options …)에서 모아 dict `d` 하나를 만듦 → `render_html.render_page(d)`가 HTML 한 장으로 → `telegram.build_message(d)`가 메시지로
- 모든 수집은 `util.safe("이름", fn, ...)`로 감쌈. 실패해도 멈추지 않고 `PROBLEMS`(페이지 맨 아래 '수집 상태')와 `FAILED`(화면에서 '해당 없음'과 '수집 실패' 구분)에 적힘. 새 수집도 이렇게 감싸기
- 화면은 따로 된 HTML/JS/CSS 파일이 없고 Python 문자열임: `render_html.py` 화면 틀, `app_js.py` 화면 동작(`JS`), `etf_js.py` ETF 투자 화면 동작, `styles.py` 색·배치. 자료는 `<script type="application/json" id="…-data">`로 페이지에 넣고 JS가 `J('…-data')`로 읽음
- 종목별 큰 자료는 페이지에 넣지 않고 따로 파일로 두고 필요할 때 불러옴: `docs/stocks/`(재무), `docs/options/`(옵션, `index.json`이 목록), `docs/etf/`(월간 가격)
- 화면은 디자인 하나(D안, 밝은 화면). 메뉴 5개와 그 안의 화면 묶음은 `render_html.py`의 `GROUPS`. 예전 `b.html`은 `index.html`로 넘겨 주기만 함 (`MOVED`)
- 메뉴 (2026-12-18 정리, 12-19부터 위쪽은 영어 크게 + 한글 작게: Market·Stocks·Smart Money·Insights·Toolkit, `GROUP_EN`): 시장(오늘 시장·히트맵·테마·섹터·밸류체인·심리·수급) / 종목(종목 찾기·순위·발굴·옵션) / 큰손(공시·임원 매매·의원·대통령·투자 대가 = 13F + 대가 칼럼) / 뉴스·일정(뉴스·일정·실적·경제·연준) / 도구(내 포트폴리오·ETF 적립식·포지션 계산기·용어사전). 화면 하나 = `panel_이름` 함수 하나 + `<section id="p-이름">`. 예전 주소는 `TAB_ALIAS`로 넘김 (`#flows` → 공시, `#gurus` → 투자 대가)
- 심리·수급 자료는 `sentiment.py`: 시장 폭(`state/breadth.json`에 매일 쌓음), AAII(aaii.com 결과 표, `state/aaii.json`), COT(CFTC 공개 API), 섹터 로테이션. 계절성·상관관계·포지션 계산기 화면 동작은 `tools_js.py`(`JS_TOOLS`)
- 실적 예상치: `estimates.py`가 14일 안에 발표하거나 3일 안에 발표한 회사의 예상 EPS·매출·예상치 변화·지난 4분기 서프라이즈를 야후에서 받아 `state/estimates.json`에 둠(하루 150개까지). 일정 화면(`ev.x`), 실적 화면(`panel_earnings`: 지난 분기 전체 결과는 `estimates.season`이 야후 실적 달력(yf.Calendars, 100개씩)에서 받아 `state/earn_season.json`, 업종별 예상 넘은 비율·서프라이즈 막대 + 3주 안 발표 예정), 종목 화면(`est`, 예상 vs 실제 그래프 `estChart`)에 보임
- 경제지표 예상치: `econ_fc.py`가 ForexFactory 주간 일정 JSON(nfs.faireconomy.media, 미국 지표만)에서 예상·이전 값을 받아 `state/econ_fc.json`에 모음. 일정의 경제지표(`ev.x.rows`)와 경제·연준 화면 '경제지표 예상치' 표에 보임. 이번 주 것만 주는 자료라 주말 사이에는 다음 주 값이 비어 있을 수 있음
- 연준 인사 발언(경제·연준 화면, 2026-12-25, `render_extra.fedspeak_card`): `fedspeak.py`가 연준·댈러스 연은 연설문과 중앙은행 뉴스 RSS(`config.yaml`의 `fed_speak_feeds`), 그날 뉴스 제목에서 이름이 나온 글만 골라 AI가 한 줄 요약 + 금리 방향(더 올리자·지켜보자·내리자)을 붙임. `state/fedspeak.json`에 60일 보관. 디자인은 사용자가 고른 흰 바탕 + 남색·금색, 금리 방향만 빨강·회색·파랑. 한 줄 제목은 그날 집계로 바뀜(`_fs_headline`). 위쪽(`_fs_top`)의 점도표는 연준 전망 표(`fomcprojtabl날짜.htm`, 3·6·9·12월 회의 때만 새로 받음), 기준금리 범위는 FRED(DFEDTARL·DFEDTARU), 다가오는 발언은 연준 공식 달력(이사) + ForexFactory 주간 일정(연은 총재). FX스트리트는 봇을 막아서(Cloudflare 403) 쓰지 않음. 사람 명단·투표하는 해는 `config.yaml`의 `fed_officials`(애틀랜타 연은 새 총재가 정해지면 고치기). 투표권 표시는 다음 금리 결정 회의가 열리는 해 기준
- 배당 시뮬레이션(도구 메뉴, `panel_dividend` + `div_js.py`의 `JS_DIV`): `dividends.py`가 배당 종목(config `etf_categories`의 배당·커버드콜·채권·리츠 + `dividend_symbols`)의 지난 배당을 야후에서 받아 `state/dividends.json`. 내 포트(브라우저에만 저장)·다가오는 배당(ETF는 작년 날짜로 '예상')·월별 지도. 목록 밖 종목은 `docs/etf/티커.json`의 월간 배당(`d`)으로 계산
- 돈의 흐름 카드(오늘 시장): `moneyflow.summary`(20일선 대비, 거래량 ÷ 20일 평균, 상위 테마, SOXL/SOXS·TQQQ/SQQQ 상승 베팅 비중). 돈 몰린 업종(테마·섹터): `moneyflow.hot_sectors`(+5%·$5·시총 $3억 이상, 섹터별 거래대금). 순위 화면 위 업종 색 막대는 `app_js.py`의 `SECC`
- ETF 적립식 '지금부터 넣으면(예상)': 지난 월간 수익률을 1년 묶음으로 무작위로 이어 붙여 2,000번 만든 범위(하위 10%·중간·상위 10%). '예전부터 넣었다면(기록)'은 예전 방식 그대로 (`ES.mode`)
- 서학개미(맨 위 메뉴 K-Flow, `panel_seohak`, 짙은 요약 카드 + 오늘·1주·보유 전환): `seohak.py`가 예탁결제원 SEIBro 화면 BIP_CNTS10013V(websquare XML POST, 키 없음)에서 미국주식 결제(순매수·매도, 상위 50)·보관 상위를 받고, ISIN→티커는 OpenFIGI(무료). `state/seohak.json`에 30일 기록(연속 순매수·레버리지 쏠림). 결제일 기준이라 하루 이틀 늦음. SEIBro는 해외 IP를 모두 막음(2026-12 공지) → Actions에서는 받지 않고, 사용자 맥이 `briefing/seohak_sync.py`로 받아 `state/seohak.json`을 커밋·push함(launchd, 켜질 때·깰 때·1시간마다 확인, 6시간에 한 번만 받음. 설정 `scripts/seohak_mac_setup.sh`, 기록 `~/Library/Logs/seohak_sync.log`). Actions는 그 파일만 읽고, 받은 지 3일 넘으면 '지난번 결과'. 미국 휴장일은 한국 결제일로 다음 평일이 거의 비므로(12/25 → 12/28), 보통 날의 5% 미만이면 건너뛰고 직전 정상 결제일 + 휴장 안내를 보여 줌(`_thin_days`, `skip`)
- 주도테마 목록(`.thx`)·섹터 로테이션(색 칸 `.rt`, 단계 이름은 그대로) 12-19 다시 꾸밈
- 위쪽 메뉴 줄은 창 너비 1300·1230·1100·920px 아래에서 차례로 줄어듦(검색 → 간격 → 글자). 메뉴를 늘리면 760~1300px에서 옆으로 넘치지 않는지 확인
- 메뉴 (12-19): 공시는 Insights(뉴스·일정)로, Smart Money 한글은 '기관·내부자'. 순위 화면은 표 모양(`.rkt`)
- 밸류체인(시장 › 밸류체인, `#chain`, 2026-12-23, 처음 이름은 테마 사전): 테마 → 밸류체인 단계 → 종목 지도. 단계·종목·하는 일·한글 이름은 `valuechain.yaml`(35개 테마, `load_config`가 `cfg["valuechain"]`로 넣음)에서 고침. `chain.py`가 단계별 월간 평균 수익률을 `state/chain_hist.json`에 계속 쌓고 국내 종목 등락을 붙임, 단계별 대장주는 시가총액(미국은 `rows`의 `c`, 국내는 `state/chain_shares.json` 주식수 × 주가)으로 고름. 납품·제휴 관계는 `valuechain.yaml` 맨 아래 `links:`(기사·공시로 확인한 것만, 근거 주소 필수, 확인한 날도 안내 문구에 적기). 그리기는 `chain_js.py`(가지 선은 화면 크기에 맞춰 SVG로 계산). 메인 테마(금색 표시, 최대 5개)는 고정 목록이 아니라 `chain.main_themes`가 매일 고름: 1달 수익률이 플러스이고 테마 중간값 이상인 것 중 거래대금(20일 평균, 여러 테마에 겹치는 종목은 나눠 셈) 순위와 상승률(1달·1주) 순위를 반반. 미국 종목은 `universe.build`에서 검색 목록에도 들어감. 다른 화면에서 넘어오는 단추는 `data-vgo`(테마 번호)·`data-vgt`(티커)
- ETF 속 보기(도구, `#etfin`, 2026-12-27): `etf_hold.py`가 야후에서 상위 10종목·업종 비중을 7일마다 받아 `state/etf_hold.json`, 화면은 `etfin_js.py`. 10종목만 공개돼서 겹치는 비중은 꼭 '적어도'로 적기. 레버리지·금·코인·채권 ETF는 종목이 비는 것이 정상
- 시중 자금과 경기 신호(경제·연준, `render_extra.signals_card`): `macro.money_signals`가 FRED에서 연준 자산(WALCL, 백만$) − 재무부 통장(WDTGAL, 백만$) − 역레포(RRPONTSYD, 십억$), 삼의 법칙(SAHMREALTIME), 금융여건(NFCI)을 받음. ICE 하이일드 스프레드(BAMLH0A0HYM2)는 재게시 금지라 쓰지 않기
- 미국 개미(K-Flow, `#reddit`): `reddit.py`가 ApeWisdom 공개 API(키 없음)에서 레딧 언급 수를 받아 `state/reddit.json`에 30일 기록, 서학개미 1주 순매수·보유와 비교. 못 받으면 '지난번 결과'. 일상 단어·주식 용어와 겹치는 티커는 `config.yaml`의 `reddit_skip`으로 화면에서만 빼고(기록에는 남음) 뺀 것을 아래에 적음
- 위 세 화면(ETF 속 보기·시중 자금·미국 개미)은 기존 모양을 그대로 씀: ETF 적립식(`.e-*`), 금리·달러 그림판(`.mb-*`)과 공포·탐욕 반원(`.gz`), 서학개미(`.sx-*`). 그쪽 CSS를 고치면 같이 바뀌니 함께 확인
- 2026-12-30 추가 8개 (카드는 `render_macro.py`, 모양은 `.mb-*`를 같이 쓰고 더한 것만 `.mr-*`):
  - 금리 인상·인하 확률(경제·연준): `fedwatch.py`가 야후 연방기금금리 선물(ZQ+달 기호+년.CBT) 마감 가격으로 직접 계산. 회의 날짜는 `calendar_events.FOMC`
  - 지표마다 무엇이 올랐나(경제·연준, `releases_card`): `releases.py`의 `SPECS`(고용·소매판매·생산자물가·PCE 물가·GDP, FRED 약 45개 기호). 단추로 지표 전환, 일주일 안에 발표된 것 중 가장 새것을 먼저 엶(`d["events"]`의 지표 이름과 `ev`가 같아야 함). 물가·매출은 전달 대비, GDP는 성장률에 보탠 %p. 자료가 빠진 달은 비워 둠. PCE의 주거·의료 같은 세부 항목은 FRED에 월간 자료가 없음
  - 증시 PER·실러 PER(심리·수급 맨 위): `valuation.py`, GitHub `datasets/s-and-p-500`(실러 교수 자료, 매달 갱신) → `state/valuation.json`. 비교 기준은 1990년 이후 가운데 값(2009년 PER 123배 때문에 평균은 안 씀)
  - 물가와 고용·실질금리(경제·연준): `econ_detail.py`(FRED). 2025년 10월 CPI·실업률은 발표가 없었으므로 1년 전 비교는 순서가 아니라 날짜로 맞추기
  - 이 종목을 가진 투자 대가(종목 화면 `guCard`): `holders.py`가 `state/13f.json`을 종목 기준으로 뒤집어 `docs/stocks/티커.json`의 `gu`에 넣음. CUSIP → 티커는 OpenFIGI, `state/cusips.json`에 저장(첫 실행만 5분쯤)
  - 공포·탐욕 7가지(심리·수급, `fg_parts`): CNN 같은 응답에 들어 있는 항목. 없으면 카드가 안 보임
  - PER 색 히트맵: `rows`의 `pe`(적자는 -1), 청록 낮음·주황 높음 (빨강·파랑은 등락에만)
  - 섞어 담기(도구, `#mix`): `mix_js.py`, 월간 가격은 ETF 적립식과 같은 `docs/etf`
- 겹치는 내용 정리 (2026-12-30, 사용자 요청): 같은 숫자는 한 화면에 한 번만. 하루 변화는 금리·달러 그림판(`macro_board`)에, 오늘 시장의 '금리'·'달러·원자재·비트코인' 접힌 칸은 그림판이 비었을 때만(`board_has`). 공포·탐욕과 VIX는 '시장 심리'에만. 예전 '최근 경제지표' 표는 없애고 다른 카드에 없는 것(기준금리·실업수당)만 '물가와 고용' 카드 안 칸(`render_macro._rest`)으로 합침. 다른 카드가 비면 그 지표가 여기 다시 나옴. 예전 '연준 발표·연설' 카드는 '연준 발언과 발표'(`fedspeak_card`) 안 '연준 발표'(`_fed_news`)로 합치고, 최근 발언에 있는 연설은 주소로 비교해 뺌. 7일 발표 일정은 '경제지표 일정과 예상치' 표에 합침(예상치 없으면 "-"). '시장 심리'와 '돈의 흐름'은 사용자가 따로 두기로 함
- IV 순위: `options_store.py`가 옵션 계산 때마다 ATM IV를 `state/iv_hist.json`에 기록, 20일 넘게 쌓이면 순위를 보여 줌
- 주간 리포트(Insights 첫 화면 `#weekly`, 2026-12-20): `weekly.py`가 매일 받은 1년 일봉(frames)으로 지난주 마지막 종가 → 이번 주 종가를 계산(지수·섹터·시총 100억$ 이상 종목·테마·금리/달러·심리) + 다음 주 일정. 화면은 `render_extra.py`의 `panel_weekly`. 그 주 마지막 거래일 기준 실행(`weekly.is_week_end`, 보통 토요일 아침)이면 텔레그램으로 `telegram.build_weekly`를 따로 한 번 더 보냄
- 금리·달러 그림판(`render_extra.macro_board`, 오늘 시장과 경제·연준 맨 위): 금리 곡선은 `macro.curve()`(FRED 1개월~30년 8개, 오늘·1달 전·1년 전), 못 받으면 2·10·30년만. 작은 차트는 `macro.lines`(frames의 1년 종가), 1달·3달·1년 버튼은 CSS로 전환
- 실적 예상 변동폭(실적 화면, `render_extra.emove_card`): `earn_move.py`가 7일 안에 발표하는 시총 100억$ 이상 회사(하루 40곳)의 발표 직후 첫 만기 ATM 스트래들 ÷ 주가를 `state/earn_moves.json`에 쌓고, 발표가 끝나면 `estimates.reaction`의 실제 반응(rx)과 비교
- 시장 탭의 지수 차트 자료는 `market.py`의 `index_charts`(5분봉 + 일봉), 그리기는 `app_js.py`의 `drawIx`
- 실시간 주도주(시장 › 실시간 주도주): 장중 1분마다 Cloudflare Workers(`cloudflare/worker.js`, 설정법은 `cloudflare/README.md`)가 야후 상승 종목 목록을 받아 KV에 하루 기록을 쌓음. 페이지는 `config.yaml`의 `live_url`(비면 `docs/live/`)에서 `index.json`·`날짜.json`을 읽음. 화면 동작·모양은 `live_js.py`(12-24 새 디자인: 짙은 1위 카드 → 리더보드 → 테마·타임라인, CSS 이름은 `ld-`(`lv-`는 레버리지 화면), 금색은 확정에만). 단계 이름은 포착·상승·강세·급등이고 '경기장·예선·결승' 같은 경기 용어는 쓰지 않기. 화면은 둘로 나눔: 대형 주도주(기본, `BIG`: 시총 100억$ 이상·+3%부터, 순위 = 상승률 × √(거래대금 × 평소 대비 거래량), 평소보다 적게 거래되면 배수의 제곱만큼 깎음(`score`는 worker.js·live.py·live_js.py 세 곳), 확정 = +5%·$1B·평소 1.5배, 확정 뒤 기준 상승률 아래로 내려오면 '확정 후 밀림')와 급등주(`RULE`/`DEFAULT`, 예전 기준). 대형주는 자료의 `big`(순위는 중계 서버가 `big_snaps`로 따로 둠, 계산 시간 10ms 한도 때문에 쌓인 글자를 풀지 않고 이어 붙임), 없는 날짜는 급등주를 먼저 보여 줌. 1·2위 선은 자료의 `lines`(장 시작부터 5분마다, 야후 종목 차트에서 받음. 상승 목록에는 많이 오른 동안만 나와서 따로 받음), 없는 날짜는 순위에 있던 시각끼리 이음. 왜 오르는지는 자료의 `why`: worker.js `whyOf`가 오늘 야후 뉴스 제목에 '종목 + 오른다 + 이유'가 함께 있을 때만 종류(`CAUSE`)를 붙이고 기사로 링크, 없으면 비움. 회사 이름은 안 쓰고 티커만, 시간은 한국 시간. 중계 서버가 옛 이름으로 보내도 화면의 `SN`·`say`가 바꿔 보여 줌. 파이썬 `live.py`는 같은 형식의 자료를 만드는 시험용(`python3 -m briefing.live --force --dry`)·데모 생성·테마표(`docs/live/themes.json`, 매일 브리핑 때) 담당. 기준(8% 입장, 단계, 20%+$500M 확정)을 바꾸면 worker.js의 RULE·BIG과 live.py의 DEFAULT·BIG을 같이 바꾸기. worker.js를 고치면 사용자가 Cloudflare에 직접 붙여 넣고 Deploy해야 반영됨(`VER`도 바꾸기: `/test` 맨 앞 `버전`으로 확인). 일찍 끝나는 날(`HALF`)의 '평소'는 보통 날 오후 1시까지의 거래량. 개장 직후 야후가 전날 값을 주는 종목은 버림. 화면은 장중 1분마다 `index.json`을 봐서(`tick`) 개장 전에 켜 둔 화면도 오늘 것으로 넘어감
- 개장 전 리포트(`premarket.py`)와 장중 속보(`alerts.py`)는 무거운 수집을 다시 하지 않고, 매일 브리핑이 남긴 `state/lite.json`(`lite.py`)을 읽음. 장 시간·휴장 계산도 `lite.py`
- AI(번역·요약·회사 소개)는 `llm.py`. `GEMINI_API_KEY`가 있으면 Gemini, 없으면 `ANTHROPIC_API_KEY`로 Claude. 모델 이름은 `config.yaml`의 `gemini_models`, `claude_model`
- 옵션: 핵심 종목(`options_symbols`)은 매일, 나머지는 `options_store.py`가 오래된 것부터 하루 몇십 개씩 돌아가며 계산
- 종목·테마·ETF 분류는 모두 `config.yaml`에서 바꿈. 용어사전은 `glossary_a/b/c.py`(예시는 `glossary_ex_*.py`)
- 자동 실행: `briefing.yml`(화~토 06:40), `premarket.yml`(평일 22:00), `alerts.yml`(정규장 30분마다), `options-now.yml`(직접 누를 때). 봇이 커밋을 push하므로 내 작업을 push하기 전에 `git pull --rebase`

- 국내증시 페이지(`docs/kr.html`): `kr.py`(수집: 야후 지수·주가, 네이버 시가총액 순위·투자자별 매매·외국인/기관 순매매 상위, DART 공시는 `DART_API_KEY` 있을 때만, 국내 RSS, AI 해석) → `kr_render.py`(화면, 히트맵·지수 차트 JS는 `app_js.py`에서 잘라 씀) → `kr_main.py`(실행·텔레그램). 설정은 `config.yaml`의 `kr:`(테마·기본 종목·중요 공시 낱말·telegram). 자동 실행 `kr-briefing.yml`(평일 16:05)
- 네이버 PC 증권(finance.naver.com)은 미국 서버에서 410으로 막힘(2026-12-20 확인). 그래서 수급은 모바일 API `m.stock.naver.com/api/index/KOSPI|KOSDAQ/integration`(그날 개인·외국인·기관·프로그램, 하루치)을 받아 `state/kr_flows.json`에 쌓고(`kr.merge_history`), 순매매 상위는 시총 상위 종목별 `api/stock/코드/trend` 수량×종가로 셈(`kr.stock_deals`). 기관 세부(연기금 등)는 PC 표에만 있어서 지금은 안 보임. 한국경제 RSS도 403
- 국장 수급(Smart Money): `kr.investor_flows`(외국인·기관·개인 + 기관 안 연기금·금융투자·투신 등, 3쪽 ≈ 30거래일), `kr.program_flows`(프로그램 차익·비차익), 순매매 상위는 코스피·코스닥 둘 다(`d['deals'][시장]`). 화면은 `kr_render.panel_flows`(네 칸 요약·누적 선·기관 속·프로그램 막대)
- 국내증시 메뉴는 `kr_render.GROUPS`(미국처럼 영어 크게 + 한글 작게: Market·Stocks·Smart Money(외국인·기관)·Insights(뉴스·공시)). 네이버를 못 받으면 `config.kr.fallback_stocks` + 야후 시가총액(`kr._yahoo_caps`)으로 히트맵을 그림
- 미국/국내 전환 버튼: `render_html.market_switch`, 처음 열 때 한국 시간 6~18시는 국내, 밤은 미국으로 자동(`market_autopick`, 이번 방문 동안 한 번만). 미국 페이지는 `docs/kr.html`이 있을 때만 버튼을 보여 줌(`has_kr`)

- 예약 지연 대비 (2026-12-31): GitHub 예약 실행이 5~8시간씩 밀려서 Cloudflare의 브리핑 시계(`cloudflare/clock.js`)가 제시간에 workflow_dispatch(`auto=true`)를 누름. 자동 실행은 `scripts/already_done.py`가 예정 시각 뒤 성공한 실행이 있으면 건너뜀(직접 누른 실행은 언제나 돎). 예정 시각을 바꾸면 workflow의 cron·확인 단계 시각과 `clock.js`의 `JOBS`를 같이 바꾸기

## 지킬 것
- 저장소가 **공개**라서 키·토큰·채팅 ID·이메일을 코드, 커밋, 로그, 페이지에 넣지 않기. 키는 GitHub Secrets에만 두고, 바꿀 때는 이름만 알려 주기
- 기존 기능과 데이터는 빼지 않기. 강제 push는 먼저 물어보기
- 커밋 작성자는 `jinwoo0117@users.noreply.github.com`
- `d["news"]`의 순서를 바꾸지 않기 (AI가 쓰는 `[번호]`가 그 순서를 가리킴)
- `state/no_send_once` 파일을 커밋하면 다음 실행 한 번만 텔레그램을 보내지 않음
- 저장소 안의 `us-briefing-bot/` 폴더는 사용자가 예전에 올린 사본. 건드리지 않기 (코드는 최상위 `briefing/`과 `config.yaml`)

## 알아 둘 것
- 야후 원/달러 월간 기록에는 만 배 작은 값이 섞여 있음 (2015~2017년 다섯 달). `etf.py`의 `_despike`가 앞뒤 평균으로 고침
- 적립식 계산은 매달 마지막 거래일 종가에 샀다고 봄. "환율 포함"은 2003년 12월부터만 가능
- 월간 가격(`docs/etf`): 목록에 있는 종목은 매일, 나머지는 하루 150개씩 돌아가며 갱신
- 재무(`state/fundamentals.json`)는 하루 160종목씩 시가총액 큰 순서로 채움. 야후 요청 수를 늘리면 막힐 수 있음
- 계절성은 `docs/etf/티커.json`(월간 수정주가)을 화면에서 바로 읽어 계산함. 이번 달은 안 끝났으니 뺌
- AAII 사이트는 봇을 막을 때가 있음. 막히면 저장해 둔 지난 결과를 보여 주고 "지난번 결과" 안내가 붙음
- FOMC·휴장일 목록과 경제지표 공식 일정(`calendar_events.py`의 `OFFICIAL_ECON`, FRED가 내년 일정을 늦게 실어서 채움)은 2027년까지만 있음. 2027년 말 전에 새로 채우기
- 텔레그램에 넣는 페이지 링크에는 꼭 `#화면`을 붙이기 (`#market` 등). 안 붙이면 시간대별 미국/국내 자동 전환(`market_autopick`)이 다른 페이지로 넘김
- 야후가 어떤 날의 일봉을 통째로 비워 보낼 때가 있음(2026-12-22 미국 전 종목 → 23일 등락률이 이틀 치로 나옴). `price_gaps.py`가 `prices.download_all` 끝에서 1시간봉·전일 종가·지난 실행 기록(`docs/stocks`)으로 채우고 `state/price_fix.json`에 남김
- 국장 종목 가격·등락은 야후 일봉 종가(정규장)를 씀. 네이버 목록 가격은 실행 시점의 시간외 가격이라 일봉이 없을 때만 씀
- '올해' 수익률은 작년 마지막 종가 기준 (`prices.ytd_ret`)
- 맥에는 `requests`가 없어서 `--demo`가 안 돌 수 있음 → `pip3 install -r requirements.txt`

## 진행 상황 (2026-12-13)
- [x] 1단계 오류 정리
- [x] 2단계 뉴스·테마·요약 ('오늘의 한 줄'로 이름 변경)
- [x] 3단계 ETF 투자 화면 (적립식 계산기, 대표 ETF 목록, 안내 문구)
- [x] 4단계 디자인 변경 (D안 · 차트 데스크 밝은 화면으로 통일)
- [x] 5단계 추가 기능 (개장 전 리포트·장중 속보의 첫 실제 발송은 2026-12-14 밤에 확인 필요)
- [x] 마지막: workflow 실행 → 텔레그램 채널·페이지 확인 (2026-12-13, 수집 문제 0건)

- [x] 2026-12-18 메뉴 5개로 다시 묶기 + 시장 폭·AAII·COT·IV 순위·계절성·상관관계·포지션 계산기 + 섹터 로테이션·공매도 순위·텔레그램 심리 한 줄

남은 확인: 2026-12-14 밤 개장 전 리포트(22:00)와 장중 속보가 실제로 오는지 / 2026-12-19 아침 첫 실행에서 AAII·COT 수집 여부
