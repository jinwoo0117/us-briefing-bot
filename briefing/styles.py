"""대시보드 스타일 (색·글꼴·배치)."""

CSS = """
:root{color-scheme:light;--hm-up:#e0343a;--hm-down:#1f6fd1;--hm-mid:#5b6170;
--page:#edf0f4;--surface:#ffffff;--sunk:#f5f7fa;--ink:#101828;--ink2:#5a6478;--line:#e2e6ec;
--accent:#3346d3;--accent-soft:#e8ebfc;
--up:#ec4647;--down:#257de0;--up-text:#c42d33;--down-text:#1b5dbf;--up-soft:#fdecec;--down-soft:#e8f1fc;
--call:#00b894;--put:#f47230;--zero:#c2c8d2;--warn-soft:#fff4dc}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;
--page:#0d1320;--surface:#151d2e;--sunk:#1b2438;--ink:#e6eaf2;--ink2:#94a0b8;--line:#243049;
--accent:#8a98ff;--accent-soft:#232c55;
--up:#eb6263;--down:#338ced;--up-text:#ff8a8b;--down-text:#6cb1ff;--up-soft:#3a1d24;--down-soft:#172b48;
--call:#00a888;--put:#e76624;--zero:#475066;--warn-soft:#3a2f12}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--page);color:var(--ink);
font:16px/1.6 "Pretendard Variable",Pretendard,system-ui,-apple-system,"Apple SD Gothic Neo",sans-serif;
font-feature-settings:"tnum";letter-spacing:-.01em}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
button{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.wrap{max-width:1160px;margin:0 auto;padding:0 16px}

/* 맨 위: 날짜 + 오늘의 한 줄 + 지수 테이프 */
.top{padding-top:22px;padding-bottom:14px}
.date{font-size:13px;color:var(--ink2);display:flex;gap:10px;flex-wrap:wrap}
.headline{font-size:27px;line-height:1.3;font-weight:800;letter-spacing:-.035em;margin:8px 0 16px;word-break:keep-all}
.tape{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none;margin:0 -16px;padding:0 16px 2px}
.tape::-webkit-scrollbar{display:none}
.tk{flex:none;min-width:128px;background:var(--surface);border-radius:14px;padding:10px 12px}
.tk .n{font-size:12.5px;color:var(--ink2)}
.tk .v{font-size:18px;font-weight:700;margin:1px 0 4px}
.pill{display:inline-block;font-size:12.5px;font-weight:700;border-radius:6px;padding:1px 6px;white-space:nowrap}
.pill.up{color:var(--up-text);background:var(--up-soft)}
.pill.down{color:var(--down-text);background:var(--down-soft)}
.pill.flat{color:var(--ink2);background:var(--sunk)}
.demo{background:var(--warn-soft);border-radius:12px;padding:10px 12px;font-size:13.5px;margin:14px 0 0}

/* 탭 */
.tabs{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--page) 88%,transparent);
backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.tabs .wrap{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none}
.tabs .wrap::-webkit-scrollbar{display:none}
.tab{flex:none;border:0;background:none;padding:12px 11px 10px;font-size:15px;font-weight:600;color:var(--ink2);
border-bottom:2.5px solid transparent;cursor:pointer}
.tab[aria-selected=true]{color:var(--ink);border-bottom-color:var(--ink)}
.panel{display:none;padding:14px 0 40px}.panel.on{display:block}

/* 카드와 목록 */
.card{background:var(--surface);border-radius:18px;padding:16px;margin:0 0 12px}
.card h2{font-size:17px;font-weight:750;letter-spacing:-.02em;margin:0 0 10px}
.card h3{font-size:14.5px;font-weight:700;margin:16px 0 6px}
.sub{font-size:13px;color:var(--ink2)}
.note{font-size:12.5px;color:var(--ink2);margin-top:10px;line-height:1.55}
.rows{display:grid;grid-template-columns:1fr;column-gap:24px}
@media (min-width:640px){.rows.two{grid-template-columns:1fr 1fr}}
.row{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid var(--line)}
.row:last-child,.rows.two .row:nth-last-child(2):nth-child(odd){border-bottom:0}
.row .nm{flex:1;min-width:0}
.row .vl{font-weight:650;text-align:right}
.row .pill{min-width:66px;text-align:center}
.reasons{margin:0;padding:0;list-style:none}
.reasons li{position:relative;padding:7px 0 7px 16px;border-bottom:1px solid var(--line)}
.reasons li:last-child{border-bottom:0}
.reasons li::before{content:"";position:absolute;left:2px;top:16px;width:6px;height:6px;border-radius:50%;background:var(--ink2)}

/* 공포탐욕 계기 */
.fg{display:flex;align-items:baseline;gap:8px}
.fg .num{font-size:34px;font-weight:800;letter-spacing:-.03em}
.meter{position:relative;height:10px;border-radius:5px;margin:10px 0 6px;
background:linear-gradient(90deg,var(--down) 0%,var(--zero) 50%,var(--up) 100%)}
.meter i{position:absolute;top:-5px;width:4px;height:20px;border-radius:2px;background:var(--ink);transform:translateX(-2px);box-shadow:0 0 0 2px var(--surface)}
.scale{display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink2)}
.ago{display:flex;gap:14px;font-size:12.5px;color:var(--ink2);margin-top:8px}

/* 용어 링크 */
.tm{border:0;background:none;padding:0;cursor:pointer;text-decoration:underline dotted;text-decoration-color:var(--ink2);text-underline-offset:3px;text-align:left}

/* 옵션 */
.seg{display:inline-flex;background:var(--sunk);border-radius:10px;padding:3px;margin-bottom:12px}
.seg button{border:0;background:none;border-radius:8px;padding:6px 16px;font-weight:700;cursor:pointer;color:var(--ink2)}
.seg button[aria-pressed=true]{background:var(--surface);color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.12)}
.kv{display:grid;grid-template-columns:1fr 1fr;gap:8px}
@media (min-width:640px){.kv{grid-template-columns:repeat(3,1fr)}}
.kv>div{background:var(--sunk);border-radius:12px;padding:10px 12px}
.kv .k{font-size:12.5px;color:var(--ink2)}
.kv .v{font-size:18px;font-weight:750;margin-top:2px}
.kv .s{font-size:12px;color:var(--ink2)}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:12.5px;color:var(--ink2);margin:2px 0 8px}
.legend span{display:inline-flex;align-items:center;gap:5px}
.legend i{width:10px;height:10px;border-radius:3px;display:inline-block}
svg{display:block;width:100%;height:auto;overflow:visible}
svg text{font-family:inherit;font-feature-settings:"tnum"}

/* 표 */
.tbl{width:100%;border-collapse:collapse;font-size:14px}
.tbl th{font-size:12px;color:var(--ink2);font-weight:600;text-align:left;padding:6px 4px;border-bottom:1px solid var(--line)}
.tbl td{padding:9px 4px;border-bottom:1px solid var(--line);vertical-align:top}
.tbl tr:last-child td{border-bottom:0}
.tbl .r{text-align:right;white-space:nowrap}
.scroll{overflow-x:auto}
.sm{font-size:12.5px;color:var(--ink2)}
details.more summary{cursor:pointer;font-size:13.5px;font-weight:600;color:var(--accent);margin-top:10px}

/* 뉴스·글 */
.list{list-style:none;margin:0;padding:0}
.list li{padding:12px 0;border-bottom:1px solid var(--line)}
.list li:last-child{border-bottom:0}
.list .t{font-weight:650;line-height:1.45;word-break:keep-all}
.list .w{font-size:13.5px;color:var(--ink2);margin-top:3px}
.list .o{font-size:12px;color:var(--ink2);margin-top:4px}
.tag{display:inline-block;font-size:11.5px;font-weight:700;border-radius:5px;padding:1px 6px;background:var(--sunk);color:var(--ink2);margin-right:6px}
.tag.hot{background:var(--up-soft);color:var(--up-text)}
.empty{color:var(--ink2);font-size:14px;padding:4px 0}

/* 용어사전 */
.search{position:relative;margin-bottom:10px}
.search input{width:100%;font:inherit;font-size:16px;padding:12px 14px 12px 40px;border-radius:12px;border:1px solid var(--line);background:var(--surface);color:var(--ink)}
.search svg{position:absolute;left:13px;top:50%;transform:translateY(-50%);width:18px;height:18px}
.chips{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:0 -16px 10px;padding:0 16px}
.chips::-webkit-scrollbar{display:none}
.chip{flex:none;border:1px solid var(--line);background:var(--surface);border-radius:999px;padding:5px 12px;font-size:13.5px;cursor:pointer}
.chip[aria-pressed=true]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
.gcount{font-size:13px;color:var(--ink2);margin:4px 2px 8px}
.gl{background:var(--surface);border-radius:18px;padding:0 16px}
.gl details{border-bottom:1px solid var(--line)}
.gl details:last-child{border-bottom:0}
.gl summary{list-style:none;cursor:pointer;padding:13px 0;display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.gl summary::-webkit-details-marker{display:none}
.gl .gt{font-weight:700}
.gl .ge{font-size:12.5px;color:var(--ink2)}
.gl .gd{padding:0 0 14px;line-height:1.7}
.gl .gc{font-size:12px;color:var(--ink2);margin-top:6px}

/* 용어 팝업 */
.scrim{position:fixed;inset:0;background:rgba(5,10,20,.45);opacity:0;pointer-events:none;transition:opacity .2s;z-index:40}
.sheet{position:fixed;left:0;right:0;bottom:0;z-index:41;background:var(--surface);border-radius:20px 20px 0 0;
padding:10px 20px calc(22px + env(safe-area-inset-bottom));max-width:760px;margin:0 auto;
transform:translateY(105%);visibility:hidden;transition:transform .25s ease,visibility 0s .25s;max-height:70vh;overflow:auto;box-shadow:0 -8px 30px rgba(0,0,0,.18)}
.sheet .grab{width:40px;height:4px;border-radius:2px;background:var(--line);margin:0 auto 12px}
.sheet h4{font-size:19px;margin:0}
.sheet .e{font-size:13px;color:var(--ink2);margin:2px 0 10px}
.sheet p{margin:0 0 14px;line-height:1.7}
.sheet .go{border:0;background:var(--accent-soft);color:var(--accent);font-weight:700;border-radius:10px;padding:9px 14px;cursor:pointer}
.open .scrim{opacity:1;pointer-events:auto}.open .sheet{transform:none;visibility:visible;transition:transform .25s ease}
#tip{position:fixed;z-index:30;pointer-events:none;background:var(--ink);color:var(--surface);border-radius:8px;padding:7px 9px;
font-size:12.5px;max-width:240px;display:none;white-space:pre-line;line-height:1.45}
footer{padding:10px 0 40px}
@media (prefers-reduced-motion:reduce){.sheet,.scrim{transition:none}}
"""

CSS += """
/* 공통 추가 */
.toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:0 0 10px}
.toggle{display:inline-flex;align-items:center;gap:6px;font-size:13.5px;color:var(--ink2);cursor:pointer;user-select:none}
.toggle input{width:16px;height:16px;accent-color:var(--accent)}
.mini{font-size:12px;color:var(--ink2)}
.list li.clickable,.row.clickable{cursor:pointer}
.row .rank{width:22px;color:var(--ink2);font-size:12.5px;flex:none}
.bar{height:6px;border-radius:3px;background:var(--accent);opacity:.55;margin-top:5px}
.stack{display:flex;flex-direction:column;gap:2px;min-width:0}
.tick{font-weight:750}
.nmline{font-size:12.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.more-btn{border:0;background:var(--sunk);border-radius:10px;padding:10px;width:100%;font-weight:650;color:var(--ink2);cursor:pointer;margin-top:10px}

/* 히트맵 */
.hm{position:relative;width:100%;border-radius:12px;overflow:hidden;background:var(--sunk)}
.hm svg text{pointer-events:none}
.hm rect.tile{cursor:pointer}
.scalebar{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--ink2);margin-top:10px}
.scalebar .g{flex:1;height:8px;border-radius:4px}

/* 종목 검색 */
.suggest{background:var(--surface);border-radius:12px;margin-top:-4px;margin-bottom:10px;overflow:hidden;box-shadow:0 6px 20px rgba(0,0,0,.12)}
.suggest button{display:flex;width:100%;gap:10px;align-items:baseline;border:0;background:none;padding:11px 14px;text-align:left;border-bottom:1px solid var(--line);cursor:pointer}
.suggest button:last-child{border-bottom:0}

/* 종목 카드 (아래에서 올라오는 창) */
.sheet .stock h4{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.sgrid{display:grid;grid-template-columns:1fr 1fr;gap:6px 16px;margin:12px 0}
.sgrid div{display:flex;justify-content:space-between;border-bottom:1px solid var(--line);padding:6px 0;font-size:14px}
.sgrid span:first-child{color:var(--ink2)}
.links{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.links a,.links button{font-size:13px;border-radius:8px;padding:6px 10px;background:var(--sunk);color:var(--ink);border:0;cursor:pointer}
.links .primary{background:var(--accent-soft);color:var(--accent);font-weight:700}

/* 옵션 보는 법 */
.guide ol{margin:6px 0 0;padding-left:20px}
.guide li{margin:6px 0;line-height:1.65}
.guide b{font-weight:700}
.ex{background:var(--sunk);border-radius:10px;padding:10px 12px;font-size:14px;margin-top:8px;line-height:1.65}
"""

CSS += """
.switch{margin-left:auto;font-size:12.5px;font-weight:650;color:var(--accent);background:var(--accent-soft);border-radius:999px;padding:3px 10px}
.prose p{margin:0 0 10px;line-height:1.75;word-break:keep-all}
.digest-card h3{margin-top:14px}
.split{height:6px;border-radius:3px;background:var(--down);margin-top:6px;overflow:hidden;max-width:220px}
.split i{display:block;height:100%;background:var(--up)}
details.fund{border-bottom:1px solid var(--line);padding:10px 0}
details.fund summary{cursor:pointer;display:flex;flex-wrap:wrap;gap:4px 8px;align-items:baseline}
details.fund:last-of-type{border-bottom:0}

/* 종목 페이지 */
.sp-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 10px}
.sp-head .tk2{font-size:26px;font-weight:800;letter-spacing:-.02em}
.sp-price{display:flex;align-items:baseline;gap:10px;margin:6px 0 2px}
.sp-price b{font-size:30px;font-weight:800;letter-spacing:-.02em}
.range{position:relative;height:6px;border-radius:3px;background:var(--sunk);margin:14px 0 4px}
.range i{position:absolute;top:-4px;width:4px;height:14px;border-radius:2px;background:var(--ink)}
.fin{display:grid;grid-template-columns:1fr 1fr;gap:0 18px}
@media (min-width:640px){.fin{grid-template-columns:1fr 1fr 1fr}}
.fin div{display:flex;justify-content:space-between;gap:8px;padding:8px 0;border-bottom:1px solid var(--line);font-size:14px}
.fin div span:first-child{color:var(--ink2)}
.fin div span:last-child{font-weight:650;text-align:right}
.know li{margin:6px 0}
.loading{color:var(--ink2);padding:10px 0}

/* 일정 */
.cal-day{margin:14px 0 4px;font-weight:750;font-size:14.5px;display:flex;gap:8px;align-items:baseline}
.cal-day.today{color:var(--accent)}
.ev{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px solid var(--line)}
.ev .dot{width:9px;height:9px;border-radius:50%;margin-top:7px;flex:none}
.ev .tt{font-weight:650}.ev .ss{font-size:12.5px;color:var(--ink2)}
.ev .tm2{margin-left:auto;font-size:12.5px;color:var(--ink2);white-space:nowrap}
.ev.imp3 .tt{font-weight:800}
.t-fed{background:#7c5cff}.t-econ{background:#f2a600}.t-earn{background:#00b894}.t-holiday{background:#ec4647}.t-opex{background:#257de0}.t-etc{background:#9aa3b2}
.grid{display:grid;grid-template-columns:repeat(7,1fr);gap:3px;margin-top:8px}
.grid .wd{font-size:11.5px;color:var(--ink2);text-align:center;padding:4px 0}
.grid .cell{min-height:56px;border-radius:8px;background:var(--sunk);padding:4px;font-size:11.5px;cursor:pointer;border:1px solid transparent;overflow:hidden}
.grid .cell.out{opacity:.35}
.grid .cell.today{border-color:var(--accent)}
.grid .cell.sel{background:var(--accent-soft)}
.grid .cell .dn{font-weight:700}
.grid .cell .dots{display:flex;flex-wrap:wrap;gap:2px;margin-top:3px}
.grid .cell .dots i{width:6px;height:6px;border-radius:50%}
.grid .cell .lbl{font-size:10px;line-height:1.25;color:var(--ink2);margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.monthbar{display:flex;align-items:center;gap:10px;margin-top:6px}
.monthbar b{font-size:16px}
.monthbar button{border:0;background:var(--sunk);border-radius:8px;padding:5px 10px;cursor:pointer}
"""

CSS += """
/* ── 3차 배치: 위쪽 막대 + (휴대폰) 아래쪽 메뉴, 넓은 화면은 두 칸 ── */
[hidden]{display:none!important}
.appbar{position:sticky;top:0;z-index:20;background:var(--surface);border-bottom:1px solid var(--line)}
.appbar .wrap{display:flex;align-items:center;gap:12px;height:56px}
.brand{border:0;background:none;padding:0;font-size:17px;font-weight:800;letter-spacing:-.03em;white-space:nowrap;cursor:pointer}
.cmd-btn{margin-left:auto;flex:none;display:flex;align-items:center;gap:6px;border:0;background:var(--sunk);color:var(--ink2);border-radius:10px;padding:0 12px;height:40px;font-size:14px;cursor:pointer}
.cmd-btn svg{width:17px;height:17px;flex:none}
.vA .tabs{position:static;display:none;flex:1;min-width:0;background:none;border:0;backdrop-filter:none;-webkit-backdrop-filter:none;overflow-x:auto;scrollbar-width:none;height:100%}
.vA .tabs .tab{padding:0 9px;height:100%;font-size:14.5px;white-space:nowrap}
.bnav{position:fixed;left:0;right:0;bottom:0;z-index:30;display:flex;padding:4px 6px calc(6px + env(safe-area-inset-bottom));background:var(--surface);border-top:1px solid var(--line)}
.bnav .tab{flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;padding:7px 0 5px;border:0;font-size:12px;font-weight:600}
.bnav .tab svg{width:23px;height:23px}
.bnav .tab[aria-selected=true]{color:var(--accent)}
.more-menu{position:fixed;left:12px;right:12px;bottom:calc(74px + env(safe-area-inset-bottom));z-index:31;background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:8px;
display:grid;grid-template-columns:repeat(3,1fr);gap:4px;box-shadow:0 12px 36px rgba(10,20,40,.22);max-width:520px;margin:0 auto}
.more-item{display:flex;flex-direction:column;align-items:center;gap:6px;border:0;background:none;padding:13px 4px;border-radius:12px;cursor:pointer;font-size:13.5px}
.more-item:hover{background:var(--sunk)}.more-item svg{width:23px;height:23px;color:var(--accent)}
.cmd{position:fixed;inset:0;z-index:50;background:rgba(5,10,20,.5);display:flex;justify-content:center;padding:64px 12px}
.cmd-box{width:100%;max-width:560px;background:var(--surface);border-radius:16px;overflow:hidden;align-self:flex-start;max-height:75vh;display:flex;flex-direction:column}
.cmd-box input{font:inherit;font-size:17px;border:0;border-bottom:1px solid var(--line);background:none;color:var(--ink);padding:16px}
.cmd-box input:focus{outline:none}#cmd-res{overflow:auto}
.cmd-g{font-size:12.5px;color:var(--ink2);padding:10px 16px 4px;font-weight:700}
.cmd-i{display:flex;gap:10px;align-items:baseline;width:100%;border:0;background:none;text-align:left;padding:11px 16px;cursor:pointer}
.cmd-i .nmline{flex:1;min-width:0}.cmd-i:hover,.cmd-i:focus{background:var(--sunk);outline:none}

/* 맨 위 요약은 시장 탭에서만 */
body:not([data-tab=market]) .hero{display:none}
.hero{padding-top:20px;padding-bottom:4px}
.headline{font-size:clamp(26px,4.2vw,38px);line-height:1.28;margin:6px 0 16px;text-wrap:balance}
.tape{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:0;padding:0;overflow:visible}
.tk{min-width:0;padding:11px 10px}
.tk .n{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tk .v{font-size:clamp(16px,4.5vw,22px);letter-spacing:-.03em;margin:2px 0 5px}
.breadth{display:flex;align-items:center;gap:10px;font-size:14px;margin:12px 2px 0}
.breadth .split{flex:1;max-width:none;height:8px;border-radius:4px;margin:0}
.breadth .bl{display:none;color:var(--ink2)}

/* 카드 */
.panel{padding:14px 0 24px}
.card{border-radius:16px;padding:18px 16px;min-width:0}
.card h2{font-size:19px;margin:0 0 12px}
.card h3{font-size:15px;margin:18px 0 6px}
.split2,.cards2,.pair{display:grid;grid-template-columns:minmax(0,1fr);column-gap:14px}
.split2>div{min-width:0}
.pair{column-gap:28px}.pair>div>h3{margin-top:4px}
.pair>div+div>h3{margin-top:18px}
.card .chips,#p-glossary .chips{flex-wrap:wrap;overflow:visible;margin:0 0 12px;padding:0}
.pf-l #pf-extra{display:block;width:100%;margin-top:4px;padding:10px 12px;font:inherit;font-size:16px;color:inherit;background:transparent;border:1px solid var(--line);border-radius:10px}
.chip{padding:7px 13px;font-size:14px}
.seg.wide{display:flex;margin:0 0 12px}
.seg.wide button{flex:1;padding:9px 2px;font-size:14.5px;white-space:nowrap}
.more-btn{padding:12px}
.hint{margin-top:12px;font-size:13px}
.hint summary{cursor:pointer;color:var(--ink2);width:fit-content}
.hint .note{margin:6px 0 0;font-size:13.5px}
.row .nm{overflow-wrap:anywhere}

/* 뉴스 관심도 */
.tn{display:grid;grid-template-columns:minmax(0,128px) minmax(0,1fr) 40px;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--line)}
.tn-n b{display:block;font-size:14px;line-height:1.3;word-break:keep-all}
.tn svg{width:100%;height:40px;display:block;touch-action:pan-y;cursor:pointer}
.tn rect{fill:var(--accent);opacity:.75}.tn rect.on{opacity:1}
.tn-v{text-align:right;font-weight:700;font-size:14px;white-space:nowrap}
.tn-ax{border-bottom:0;padding:2px 0 0}.tn-d{display:flex;justify-content:space-between;font-size:12px;color:var(--ink2)}

/* 달력의 지난 브리핑 */
.grid .cell .lbl.arc{color:var(--accent);font-weight:700}
a.arc-btn{display:block;text-align:center;text-decoration:none;margin:4px 0 8px;box-sizing:border-box}

/* 오늘의 한 줄 */
.m1{margin-bottom:20px}
.m1-h{margin:0 0 4px;font-size:18px;font-weight:700;line-height:1.45;text-wrap:balance}
.m1 .reasons li{word-break:keep-all;line-height:1.55}
.m1-ix{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-top:10px}
.m1-ix>div{display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px;background:var(--sunk);border-radius:12px;padding:10px 12px;min-width:0}
.m1-ix .n{flex-basis:100%;font-size:13px;color:var(--ink2)}
@media(min-width:760px){.m1-ix{grid-template-columns:repeat(4,1fr)}}

/* 주도테마 */
details.th summary{flex-wrap:nowrap;align-items:flex-start;gap:8px;list-style:none}
details.th summary::-webkit-details-marker{display:none}
.th-r{width:20px;flex:none;color:var(--ink2);font-weight:700;font-size:14px;line-height:1.6}
.th-n{flex:1;min-width:0}.th-n .sm{display:block;margin-top:2px}
.th-v{flex:none;display:flex;flex-direction:column;align-items:flex-end;gap:3px}
.th table{margin-top:8px}.th tr.clickable{cursor:pointer}

/* VIX 기간구조: 그래프 점 바로 아래 칸 */
.vt{display:grid;gap:0;text-align:center;margin-top:8px}
.vt .k{font-size:13px;color:var(--ink2);line-height:1.35}
.vt .v{font-size:18px;font-weight:750;margin:3px 0 5px}

/* 오늘 증시 요약 */
.digest-card h2{font-size:22px}
.sm-row{padding:14px 0;border-top:1px solid var(--line)}
.digest-card h2+.sm-row{border-top:0;padding-top:0}
.sm-row h3{margin:0 0 4px;color:var(--accent);font-size:15px}
.sm-row p{margin:0;font-size:17.5px;line-height:1.7;word-break:keep-all;max-width:44em}
.digest-card .pair{gap:10px}
.box{background:var(--sunk);border-radius:12px;padding:14px 16px 8px}
.digest-card .box h3{margin:0 0 2px;font-size:16px}
.box .reasons li{word-break:keep-all;line-height:1.55}
.ref{display:inline-block;margin-left:5px;font-size:12.5px;font-weight:600;text-decoration:underline;text-underline-offset:2px}

/* 종목 줄 */
.mv{display:flex;width:100%;align-items:center;gap:10px;border:0;border-bottom:1px solid var(--line);background:none;padding:10px 0;text-align:left;cursor:pointer}
.mv:last-child{border-bottom:0}
.mv-n{flex:1;min-width:0;display:flex;gap:8px;align-items:baseline}
.mv-n span{font-size:13.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mv .pill{min-width:70px;text-align:center;font-size:13.5px}
.row.rk{gap:8px;padding:11px 0}
.rk .tick{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:16px}
.rk .tick .mini{font-weight:400;font-size:13px}
.rk .vl{white-space:nowrap}.rk .bar{height:4px;margin-top:6px}
.rk .rank{width:24px;font-size:14px;font-weight:650}
#hm-secs .sel{display:none}
.hm-empty{padding:48px 20px;text-align:center}
#hm-sum{margin:8px 0 0}
#stock-body>.card{break-inside:avoid}

/* 휴대폰: 아래 메뉴만큼 자리 비우기 */
footer.wrap{padding-bottom:calc(96px + env(safe-area-inset-bottom))}
@media (max-width:639px){#hm-secs .chip{display:none}#hm-secs .sel{display:block;width:100%;padding:10px 12px;font-size:16px}
#p-heatmap .card:first-child{padding:12px 8px}#p-heatmap .hint{padding:0 8px}}
@media (min-width:640px){
.tape{grid-template-columns:repeat(6,1fr)}.breadth .bl{display:inline}
.pair,.cards2{grid-template-columns:repeat(2,minmax(0,1fr))}.pair>div+div>h3{margin-top:4px}
.card{padding:20px}
.hm-bar{display:grid;grid-template-columns:1fr 1fr;gap:12px}
#scr-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:28px}
}
@media (min-width:1000px){
.vA .tabs{display:flex}.vA .bnav,.vA .more-menu{display:none}.vA footer{padding-bottom:40px}
.split2{grid-template-columns:minmax(0,1fr) 340px}
#p-flows.on,#stock-body{columns:2;column-gap:14px}
#p-flows>.card{break-inside:avoid-column}#p-flows>.card:first-child{break-inside:auto}
#stock-body>.card:first-child{column-span:all}
#opt-body{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:14px}
#opt-body>.card:nth-child(-n+2),#opt-body>.card:only-child{grid-column:1/-1}
#p-calendar,#p-glossary{max-width:860px;margin:0 auto}
}
@media (min-width:1000px) and (max-width:1120px){.vA .tabs .tab{padding:0 6px;font-size:13.5px}}
"""

CSS_B = """
/* ── 디자인 B안: 다크 · 피드형 · 하단 내비 ── */
.vB{color-scheme:dark;--page:#080c18;--surface:#111830;--sunk:#18213d;--ink:#e9edf7;--ink2:#95a0bd;--line:rgba(255,255,255,.07);
--ring:rgba(255,255,255,.08);--accent:#9c8cff;--accent-soft:rgba(139,123,255,.16);--up:#ff6b6b;--down:#4f8cff;--up-text:#ff8a8a;--down-text:#77a6ff;
--up-soft:rgba(255,107,107,.14);--down-soft:rgba(79,140,255,.15);--call:#2ad4b0;--put:#ff8a4c;--zero:#3a4466;--warn-soft:rgba(242,166,0,.14)}
.vB body,body.vB{background:var(--page)}
.vB .appbar{position:sticky;top:0;z-index:20;background:rgba(8,12,24,.82);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.vB .appbar .wrap{display:flex;align-items:center;gap:10px;height:56px}
.vB .brand{display:flex;align-items:center;gap:8px;font-weight:800;letter-spacing:-.02em;white-space:nowrap}
.vB .logo{width:22px;height:22px;border-radius:7px;background:conic-gradient(from 200deg,#8b7bff,#3fd6e8,#8b7bff)}
.vB .cmd-btn{flex:1;display:flex;align-items:center;gap:8px;min-width:0;border:1px solid var(--line);background:var(--surface);color:var(--ink2);
border-radius:12px;padding:8px 12px;cursor:pointer;font-size:14px}
.vB .cmd-btn svg{width:17px;height:17px;flex:none}.vB .cmd-btn span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vB .switch{margin:0}
.vB .hero{padding-top:16px;padding-bottom:10px}
.vB .date{font-size:12.5px;color:var(--ink2);display:flex;gap:10px;flex-wrap:wrap}
.vB .ai{position:relative;margin:12px 0 14px;padding:18px 18px 16px;border-radius:22px;background:linear-gradient(var(--surface),var(--surface)) padding-box,
linear-gradient(135deg,#8b7bff,#3fd6e8 55%,rgba(63,214,232,.15)) border-box;border:1.5px solid transparent}
.vB .ai-head{display:flex;align-items:center;gap:7px;font-size:12.5px;font-weight:700;color:#b9b0ff}
.vB .ai-dot{width:8px;height:8px;border-radius:50%;background:#3fd6e8;box-shadow:0 0 0 4px rgba(63,214,232,.18)}
.vB .headline{font-size:28px;line-height:1.28;margin:8px 0 8px}
.vB .ai-lead{margin:0;color:#c8cfe2;line-height:1.7;font-size:15px}
.vB .ai-watch{margin:12px 0 0;padding:0;list-style:none;display:flex;flex-direction:column;gap:6px}
.vB .ai-watch li{font-size:13.5px;background:var(--sunk);border-radius:10px;padding:7px 10px}
.vB .ai-watch li::before{content:"다음 장 체크 ";color:#7fe3f0;font-weight:700}
.vB .tk{background:var(--surface);border:1px solid var(--line)}
.vB .card{background:var(--surface);border:1px solid var(--line);border-radius:20px}
.vB .gl{background:var(--surface);border:1px solid var(--line)}
.vB .panel{padding-top:6px;padding-bottom:110px}
.vB footer{padding-bottom:120px}
.vB .bnav{position:fixed;left:0;right:0;bottom:0;z-index:30;display:flex;justify-content:space-around;padding:6px 6px calc(8px + env(safe-area-inset-bottom));
background:rgba(10,14,28,.9);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border-top:1px solid var(--line)}
.vB .bnav .tab{flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;padding:6px 0;border:0;border-radius:12px;background:none;color:var(--ink2);font-size:11.5px;font-weight:600}
.vB .bnav .tab svg{width:22px;height:22px}
.vB .bnav .tab[aria-selected=true]{color:#fff}
.vB .bnav .tab[aria-selected=true] svg{color:#b3a8ff}
.vB .more-menu{position:fixed;left:12px;right:12px;bottom:calc(78px + env(safe-area-inset-bottom));z-index:31;background:var(--sunk);border:1px solid var(--line);
border-radius:18px;padding:8px;display:grid;grid-template-columns:repeat(3,1fr);gap:4px;box-shadow:0 12px 40px rgba(0,0,0,.45);max-width:520px;margin:0 auto}
.vB .more-menu[hidden]{display:none}
.vB .more-item{display:flex;flex-direction:column;align-items:center;gap:6px;border:0;background:none;color:var(--ink);padding:12px 4px;border-radius:12px;cursor:pointer;font-size:13px}
.vB .more-item:hover{background:var(--surface)}
.vB .more-item svg{width:22px;height:22px;color:var(--accent)}
.vB .cmd{position:fixed;inset:0;z-index:50;background:rgba(3,6,14,.7);backdrop-filter:blur(4px);display:flex;justify-content:center;padding:70px 12px}
.vB .cmd[hidden]{display:none}
.vB .cmd-box{width:100%;max-width:560px;background:var(--surface);border:1px solid var(--line);border-radius:18px;overflow:hidden;align-self:flex-start;max-height:75vh;display:flex;flex-direction:column}
.vB .cmd-box input{font:inherit;font-size:17px;border:0;border-bottom:1px solid var(--line);background:none;color:var(--ink);padding:16px}
.vB .cmd-box input:focus{outline:none}
.vB #cmd-res{overflow:auto}
.vB .cmd-g{font-size:12px;color:var(--ink2);padding:10px 16px 4px;font-weight:700}
.vB .cmd-i{display:flex;gap:10px;align-items:baseline;width:100%;border:0;background:none;color:var(--ink);text-align:left;padding:10px 16px;cursor:pointer}
.vB .cmd-i:hover,.vB .cmd-i:focus{background:var(--sunk);outline:none}
.vB .hm{background:#0d1428}
.vB .sheet{background:var(--sunk)}
.vB .chip{background:var(--sunk);border-color:var(--line);color:var(--ink)}
.vB .chip[aria-pressed=true]{background:#e9edf7;color:#0a0f1e}
.vB .search input{background:var(--sunk);border-color:var(--line)}
@media (min-width:900px){.vB .bnav{left:50%;right:auto;transform:translateX(-50%);bottom:14px;border-radius:20px;border:1px solid var(--line);width:520px;padding:6px}}
@media (prefers-reduced-motion:no-preference){.vB .ai{animation:rise .6s ease both}@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}}
"""

CSS += """
.credit{font-size:12.5px;color:var(--ink2);background:var(--sunk);border-radius:8px;padding:6px 10px;margin:-2px 0 10px}
.tag.dem{background:#e3edfc;color:#1d5fb8}.tag.rep{background:#fde6e6;color:#b42a2a}
.sel{font:inherit;font-size:14px;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:10px;padding:6px 10px}
.pc{position:relative}.pc svg{touch-action:pan-y}.pc-tip{margin-top:4px;min-height:18px}
.up{color:var(--up-text)}.down{color:var(--down-text)}
.kv .v.up{color:var(--up-text)}.kv .v.down{color:var(--down-text)}
.pf-add{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.pf-add input{font:inherit;font-size:15px;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:10px;padding:9px 10px;width:calc(50% - 3px);min-width:0}
@media (min-width:640px){.pf-add input{width:auto;flex:1}}
.pf-l{display:flex;flex-direction:column;gap:4px;font-size:12.5px;color:var(--ink2);flex:1;min-width:120px}
.pf-l input{width:100%}
.primary-btn{font:inherit;font-weight:700;border:0;border-radius:10px;padding:9px 16px;background:var(--ink);color:var(--surface);cursor:pointer;flex:1}
.tbl.pf td{vertical-align:middle}
.pfi{display:block;margin-left:auto;font:inherit;font-size:14px;width:76px;text-align:right;border:1px solid var(--line);background:var(--sunk);color:var(--ink);border-radius:8px;padding:5px 6px}
.x{border:0;background:none;font-size:20px;color:var(--ink2);cursor:pointer;padding:0 4px}
.pf-io{width:100%;margin-top:10px;font:inherit;font-size:12.5px;border:1px solid var(--line);background:var(--sunk);color:var(--ink);border-radius:10px;padding:8px}
.donut-wrap{display:flex;flex-wrap:wrap;gap:14px;align-items:center}
.donut{width:200px;max-width:55%;flex:none}
.dl{flex:1;min-width:150px}
.dl div{display:flex;align-items:center;gap:8px;padding:5px 0;border-bottom:1px solid var(--line);font-size:14px}
.dl i{width:10px;height:10px;border-radius:3px;flex:none}.dl span{flex:1}
"""

CSS_B += """
/* 눈이 편한 B안: 채도를 낮춘 차분한 남색-회색 (2차 수정) */
.vB{--hm-up:#b4655f;--hm-down:#5a7fae;--hm-mid:#3d4656;--page:#161b24;--surface:#1d2430;--sunk:#252d3a;--ink:#d8dee8;--ink2:#8f9aab;--line:rgba(216,222,232,.08);
--ring:rgba(216,222,232,.08);--accent:#8fb8c9;--accent-soft:rgba(143,184,201,.15);--up:#d98b84;--down:#7fa3d1;--up-text:#e3a29b;--down-text:#9dbbe0;
--up-soft:rgba(217,139,132,.14);--down-soft:rgba(127,163,209,.15);--call:#7dbfa8;--put:#d9a27a;--zero:#4a5466;--warn-soft:rgba(214,178,110,.13)}
.vB .appbar{background:rgba(22,27,36,.9)}
.vB .logo{background:linear-gradient(135deg,#8fb8c9,#9fb0d6)}
.vB .ai{background:linear-gradient(var(--surface),var(--surface)) padding-box,linear-gradient(135deg,rgba(143,184,201,.55),rgba(159,176,214,.35)) border-box}
.vB .ai-head{color:#a9c6d2}.vB .ai-dot{background:#8fb8c9;box-shadow:0 0 0 4px rgba(143,184,201,.16)}
.vB .ai-lead{color:#c3cad6}.vB .ai-watch li::before{color:#a9c6d2}
.vB .headline{color:#e3e8ef}
.vB .bnav{background:rgba(24,30,40,.94)}
.vB .bnav .tab[aria-selected=true]{color:#e3e8ef}.vB .bnav .tab[aria-selected=true] svg{color:#a9c6d2}
.vB .more-item svg{color:#a9c6d2}
.vB .chip[aria-pressed=true]{background:#c9d3df;color:#161b24}
.vB .hm{background:#1a212c}
.vB .tag.dem{background:rgba(127,163,209,.18);color:#a9c4e6}.vB .tag.rep{background:rgba(217,139,132,.18);color:#e8b0aa}
.vB .tk{border-color:var(--line)}
"""

CSS += """
/* ── ETF 투자 ── */
:root{--s1:#d7263d;--s2:#00826f;--s3:#7a4fd1}
.e-top{margin-bottom:12px}
.e-grid{display:grid;grid-template-columns:minmax(0,1fr)}
.e-lab{display:flex;justify-content:space-between;font-size:13.5px;font-weight:600;color:var(--ink2);margin-bottom:8px}
.e-sel{display:flex;flex-wrap:wrap;gap:6px}
.e-chip{display:inline-flex;align-items:center;gap:7px;min-height:38px;padding:0 4px 0 12px;border-radius:19px;border:1px solid var(--line);background:var(--sunk);font-weight:700;font-size:14px}
.e-chip i{width:10px;height:10px;border-radius:50%}
.e-chip button{width:32px;height:32px;border:0;border-radius:50%;background:none;color:var(--ink2);font-size:18px;line-height:1;cursor:pointer}
.e-add{min-height:38px;padding:0 14px;border-radius:19px;border:1px dashed var(--accent);background:var(--accent-soft);color:var(--accent);font-weight:700;font-size:14px;cursor:pointer}
.e-info{font-size:13px;color:var(--ink2);margin:6px 0}.e-info:empty{display:none}
.e-warn{font-size:13px;line-height:1.55;color:var(--up-text);background:var(--up-soft);border-radius:10px;padding:9px 12px;margin:10px 0 0;word-break:keep-all}
.e-pick{background:var(--sunk);border-radius:14px;padding:12px;margin-top:10px}
.card .e-cats{margin-bottom:8px}.card .e-sort{margin-top:12px}
.e-items{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:10px}
.e-it{display:flex;justify-content:space-between;align-items:center;gap:6px;min-height:54px;padding:7px 12px;border:1px solid var(--line);border-radius:12px;background:var(--surface);text-align:left;cursor:pointer}
.e-it>span{min-width:0;display:flex;flex-direction:column}.e-it i{font-style:normal;font-weight:800;color:var(--accent)}
.e-it[aria-pressed=true]{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent)}
.e-row{display:flex;gap:10px;margin:14px 0 12px}
.e-row label{flex:1;min-width:0;font-size:13.5px;font-weight:600;color:var(--ink2)}
.e-box{display:flex;align-items:center;gap:4px;width:100%;height:46px;margin-top:5px;padding:0 12px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);font:inherit;font-size:16px;white-space:nowrap}
select.e-box{appearance:none;-webkit-appearance:none;font-weight:700;padding-right:30px;background:var(--surface) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%237a8496' stroke-width='1.8'/%3E%3C/svg%3E") no-repeat right 12px center/11px}
.e-box input{flex:1;width:100%;min-width:0;border:0;background:none;color:var(--ink);font:inherit;font-size:18px;font-weight:700;outline:none}
.e-box:focus-within{border-color:var(--accent)}
.e-foc i,.e-cmp i,.e-tip i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
.e-big{font-size:34px;font-weight:800;letter-spacing:-.02em;line-height:1.25}
.e-sub{font-size:14.5px}
.e-chart{position:relative;margin:14px 0 8px}.e-chart svg{width:100%;touch-action:pan-y;cursor:crosshair}
.legend .e-dash,.e-tip .e-dash{width:14px;height:0;border-radius:0;border-top:2px dashed var(--ink2);background:none}
.e-tip{position:absolute;top:0;pointer-events:none;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:8px 10px;font-size:12.5px;box-shadow:0 6px 20px rgba(10,20,40,.14);min-width:150px}
.e-tip span{display:flex;align-items:center;margin-top:3px}.e-tip span b{margin-left:auto;padding-left:12px}
.kv.e-kv,.kv.e-kv4{margin-top:12px}@media (max-width:639px){.kv.e-kv>div:last-child{grid-column:1/-1}}
.kv.e-kv4{grid-template-columns:repeat(2,1fr)}
.e-cmp{margin-top:12px}.e-cmp td{white-space:nowrap}
.el{padding:13px 0;border-bottom:1px solid var(--line)}.el:last-child{border-bottom:0}
.el-m{display:flex;align-items:center;gap:10px;width:100%;border:0;background:none;padding:0;text-align:left;cursor:pointer}
.el-n{flex:1;min-width:0}.el-n b{display:block;font-size:16px}.el-n span{display:block;font-size:13px;color:var(--ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.el-m svg{width:64px;flex:none}.el-p{flex:none;text-align:right}.el-p b{display:block}
.el-t{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.e-tag,.e-calc{font-size:12.5px;border-radius:8px;padding:4px 9px;background:var(--sunk)}
.e-calc{border:0;background:var(--accent-soft);color:var(--accent);font-weight:700;cursor:pointer}
.e-calc[aria-pressed=true]{background:none;box-shadow:inset 0 0 0 1px var(--accent)}
.e-lev{font-size:12.5px;color:var(--up-text);margin-top:7px}
.note.e-disc{margin:0;font-size:13px}
@media (min-width:640px){.kv.e-kv4{grid-template-columns:repeat(4,1fr)}}
@media (min-width:1000px){.e-grid{grid-template-columns:380px minmax(0,1fr);column-gap:14px;align-items:start}
#el-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}.el:last-child{border-bottom:1px solid var(--line)}}
"""
