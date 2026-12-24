"""대시보드 스타일 (색·글꼴·배치)."""

CSS = """
:root{color-scheme:light;--hm-up:#d7263d;--hm-down:#1f5fd1;--hm-mid:#e2e6ec;
--page:#f4f6fa;--surface:#ffffff;--sunk:#f4f6fa;--ink:#141a24;--ink2:#5b6576;--line:#e3e8ef;--track:#e7ebf1;
--accent:#0b7a70;--accent-soft:#e0f3f0;
--up:#d7263d;--down:#1f5fd1;--up-text:#c81e36;--down-text:#1f5fd1;--up-soft:#fdeef0;--down-soft:#eaf1fd;
--call:#00917a;--put:#d95f1e;--zero:#c2c8d2;--warn-soft:#fff4dc}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--page);color:var(--ink);
font:16px/1.6 Inter,"Noto Sans KR",system-ui,-apple-system,"Apple SD Gothic Neo",sans-serif;
font-variant-numeric:tabular-nums;letter-spacing:-.01em}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
button{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
.wrap{max-width:1360px;margin:0 auto;padding:0 16px}

.pill{display:inline-block;font-size:12.5px;font-weight:700;border-radius:6px;padding:1px 6px;white-space:nowrap}
.pill.up{color:var(--up-text);background:var(--up-soft)}
.pill.down{color:var(--down-text);background:var(--down-soft)}
.pill.flat{color:var(--ink2);background:var(--sunk)}
.demo{background:var(--warn-soft);border-radius:12px;padding:10px 12px;font-size:13.5px;margin:14px 0 0}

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

.scale{display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink2)}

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
svg text{font-family:inherit;font-variant-numeric:tabular-nums}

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
.fin div>span:first-child{color:var(--ink2)}
.fin div>span:last-child{font-weight:650;text-align:right}
.know li{margin:6px 0}
.loading{color:var(--ink2);padding:10px 0}

/* 일정 */
.cal-day{margin:14px 0 4px;font-weight:750;font-size:14.5px;display:flex;gap:8px;align-items:baseline}
.cal-day.today{color:var(--accent)}
.ev{display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px solid var(--line)}
.ev .dot{width:9px;height:9px;border-radius:50%;margin-top:7px;flex:none}
.ev .tt{font-weight:650}.ev .ss{font-size:12.5px;color:var(--ink2)}
.ev .ss.est{color:var(--ink);font-size:12px}.est-h td,.est-h th{font-size:13px}
.est-c svg{width:100%;max-width:520px;height:auto;display:block;margin:4px auto 0}
.est-lg{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:var(--ink2);margin:4px 0 10px}
.est-lg i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px;vertical-align:-1px}
.est-lg i.o{border:2px solid var(--ink2);background:#fff}.est-lg i.u{background:var(--up-text)}.est-lg i.d{background:var(--down-text)}
.est-lg i.r{width:3px;border-radius:0;background:var(--ink2);height:12px}
.bdots{display:inline-flex;gap:3px;vertical-align:0}.bdots i{width:8px;height:8px;border-radius:50%;display:inline-block}
.bdots i.u{background:var(--up-text)}.bdots i.d{background:var(--down-text)}
.ev-fc{margin-top:4px;font-size:12.5px;display:grid;grid-template-columns:1fr auto auto;gap:2px 10px;align-items:baseline}.ev-fc .h{font-size:11px;color:var(--ink2)}.ev-fc>span:nth-child(3n+2),.ev-fc>span:nth-child(3n){text-align:right;white-space:nowrap}.ev-fc>span:nth-child(3n+1){color:var(--ink2)}.ev>div{min-width:0}
.sp-lg{display:flex;justify-content:space-between;margin:0 0 4px}
.sp-row{display:grid;grid-template-columns:minmax(0,1fr) 104px 66px;gap:2px 8px;align-items:center;padding:7px 0;border-bottom:1px solid var(--line);cursor:pointer}
.sp-n{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.sp-s{grid-column:1/-1;margin-top:-2px}
.sp-bar{position:relative;height:12px;background:var(--track);border-radius:6px}.sp-bar:before{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--ink2)}
.sp-bar i{position:absolute;top:0;bottom:0;border-radius:6px}.sp-bar i.u{left:50%;background:var(--up)}.sp-bar i.d{right:50%;background:var(--down)}
.sp-v{text-align:right;font-weight:700}
.ed-strip{display:flex;gap:6px;overflow-x:auto;padding:4px 0 10px;border-bottom:1px solid var(--line);margin-bottom:6px}
.ed-d{border:0;background:none;padding:0;cursor:pointer;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;min-width:34px;height:84px;font-size:11px;color:var(--ink2);text-decoration:none}
.ed-d b{color:var(--ink);font-size:12px}.ed-c{width:18px;background:var(--accent);border-radius:4px 4px 0 0;opacity:.8}
.ed-t td{font-size:13px}.ed-t tr.clickable{cursor:pointer}
.ern-sum{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:baseline;font-size:15px}.ern-sum b{font-size:20px}
.ern-bar{height:10px;border-radius:5px;background:var(--down);overflow:hidden;margin:8px 0 4px}.ern-bar i{display:block;height:100%;background:var(--up)}
.sec-l{display:grid;gap:5px;max-width:640px}.sec-r{display:grid;grid-template-columns:minmax(0,7em) 1fr 3em 3em;gap:8px;align-items:center;font-size:13px}
.sec-r>span:first-child{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.sec-b{height:10px;background:var(--track);border-radius:5px;overflow:hidden}
.sec-b i{display:block;height:100%;background:var(--up);opacity:.85}.sec-r b{text-align:right}
.sc-wrap{max-width:640px;margin:0 auto}#sc-map{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:10px;background:var(--surface)}
#sc-map .qa{fill:var(--up-soft)}#sc-map .qb{fill:var(--down-soft)}#sc-map .ax{stroke:var(--ink2);stroke-width:1;opacity:.5}
#sc-map .ql{font-size:10.5px;fill:var(--ink2);paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}#sc-map .qn{font-weight:700;fill:var(--ink)}
#sc-map text{pointer-events:none}#sc-map circle{cursor:pointer;fill-opacity:.55;stroke:#fff;stroke-width:1}#sc-map circle.u{fill:var(--up)}#sc-map circle.d{fill:var(--down)}
#sc-map .qc{fill:transparent}#sc-map rect[data-q]{cursor:pointer}
#sc-map .lg{cursor:pointer}#sc-map .lg-bg{fill:#fff;stroke:var(--line);stroke-width:1}#sc-map .lg-t{font-size:7px;font-weight:700;fill:var(--ink)}
#sc-map.dim circle[data-sc],#sc-map.dim .lg{opacity:.15}#sc-map.dim .hl{opacity:1!important}#sc-map circle.hl{fill-opacity:1;stroke:var(--ink);stroke-width:2}
#sc-map .lg.hl .lg-bg{stroke:var(--ink);stroke-width:2}
.sc-tools{display:flex;gap:10px;align-items:center;margin:0 0 8px}.sc-tools input[type=search]{flex:1;min-width:0;padding:8px 10px;border:1px solid var(--line);border-radius:8px;font:inherit;font-size:14px}
.sc-l{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:6px}
.sc-c{text-align:left;border:1px solid var(--line);background:var(--surface);border-radius:8px;padding:6px 9px;cursor:pointer;font-size:13px;display:flex;flex-wrap:wrap;gap:0 6px}
.sc-c>span:last-child{width:100%;font-size:12px}
.sc-ax{display:flex;justify-content:space-between;margin-top:3px}
.sc-info{margin:8px auto 0;max-width:640px;padding:10px 12px;border-radius:10px;background:var(--sunk);font-size:13.5px;line-height:1.7}
.tp2{display:grid;grid-template-columns:minmax(0,1fr);column-gap:32px;max-width:980px}@media(min-width:760px){.tp2{grid-template-columns:1fr 1fr}}
.tp-r{display:grid;grid-template-columns:minmax(0,1fr) auto 6.5em;gap:8px;align-items:baseline;padding:6px 0;border-bottom:1px solid var(--line);cursor:pointer}
.tp-n{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.tp-r>span:last-child{text-align:right}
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
.bnav{position:fixed;left:0;right:0;bottom:0;z-index:30;display:flex;padding:4px 6px calc(6px + env(safe-area-inset-bottom));background:var(--surface);border-top:1px solid var(--line)}
.bnav .tab{flex:1;display:flex;flex-direction:column;align-items:center;gap:2px;padding:7px 0 5px;border:0;font-size:12px;font-weight:600}
.bnav .tab svg{width:23px;height:23px}
.bnav .tab[aria-selected=true]{color:var(--accent)}
.cmd{position:fixed;inset:0;z-index:50;background:rgba(5,10,20,.5);display:flex;justify-content:center;padding:64px 12px}
.cmd-box{width:100%;max-width:560px;background:var(--surface);border-radius:16px;overflow:hidden;align-self:flex-start;max-height:75vh;display:flex;flex-direction:column}
.cmd-box input{font:inherit;font-size:17px;border:0;border-bottom:1px solid var(--line);background:none;color:var(--ink);padding:16px}
.cmd-box input:focus{outline:none}#cmd-res{overflow:auto}
.cmd-g{font-size:12.5px;color:var(--ink2);padding:10px 16px 4px;font-weight:700}
.cmd-i{display:flex;gap:10px;align-items:baseline;width:100%;border:0;background:none;text-align:left;padding:11px 16px;cursor:pointer}
.cmd-i .nmline{flex:1;min-width:0}.cmd-i:hover,.cmd-i:focus{background:var(--sunk);outline:none}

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
.breadth .bl{display:inline}
.pair,.cards2{grid-template-columns:repeat(2,minmax(0,1fr))}.pair>div+div>h3{margin-top:4px}
.card{padding:20px}
.hm-bar{display:grid;grid-template-columns:1fr 1fr;gap:12px}
#scr-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:28px}
}
@media (min-width:1000px){
.split2{grid-template-columns:minmax(0,1fr) 340px}
#p-flows.on,#stock-body{columns:2;column-gap:14px}
#p-flows>.card{break-inside:avoid-column}#p-flows>.card:first-child{break-inside:auto}
#stock-body>.card:first-child{column-span:all}
#opt-body{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:14px}
#opt-body>.card:nth-child(-n+2),#opt-body>.card:only-child{grid-column:1/-1}
#p-calendar,#p-glossary{max-width:860px;margin:0 auto}
}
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


CSS += """
/* ── ETF 투자 ── */
:root{--s1:#d7263d;--s2:#00826f;--s3:#7a4fd1}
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
.e-mid{font-size:14px;font-weight:600;color:var(--ink2);letter-spacing:0;margin-left:4px}
.e-mode{margin-bottom:10px}
.legend .e-band{display:inline-block;width:14px;height:10px;border-radius:3px;background:var(--s1);opacity:.25;margin-right:6px;vertical-align:middle}
.e-fix{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}.e-fix .k{font-size:12.5px;color:var(--ink2);margin-right:4px}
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

CSS += """
/* ── D안 · 차트 데스크 ── */
.up{color:var(--up-text)}.down{color:var(--down-text)}
.card{border-radius:18px}
.card h2{font-weight:800;font-size:18px}.card h2 span{font-size:13px;font-weight:500;color:var(--ink2);margin-left:4px;letter-spacing:0}
.seg{border-radius:12px}.seg button[aria-pressed=true]{background:var(--ink);color:#fff;box-shadow:none}.seg button:disabled{opacity:.4;cursor:default}
.seg button[aria-pressed=true] .up,.seg button[aria-pressed=true] .down{color:#fff}
.chip{border-radius:18px;min-height:36px}.chip[aria-pressed=true] .mini{color:inherit}
.list .t a{color:inherit}.t .brk{margin:0 6px 0 0}
.ch{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px}.ch h2{margin:0}
.lk{flex:none;border:0;background:none;padding:8px 0 8px 12px;margin:-8px 0;color:var(--accent);font-weight:700;font-size:14px;cursor:pointer}

/* 메뉴: 넓은 화면은 위쪽, 휴대폰은 아래쪽. 메뉴 안의 화면은 subnav로 */
.tab{border:0;background:none;color:var(--ink2);font-weight:700;cursor:pointer}
.asof{font-size:13px;color:var(--ink2);font-weight:500;margin-left:-4px;white-space:nowrap}
.tabs{display:none;height:100%;margin-left:12px}
.tabs .tab{height:100%;padding:0 16px;font-size:15.5px;border-bottom:3px solid transparent;border-top:3px solid transparent;white-space:nowrap}
.tabs .tab[aria-selected=true]{color:var(--ink);border-bottom-color:var(--accent)}
.tabs .tab{display:flex;flex-direction:column;justify-content:center;align-items:center;line-height:1.15;padding:0 15px}
.tab .en{font-weight:800;letter-spacing:-.01em}.tabs .tab .en{font-size:15.5px}
.tabs .tab small{font-size:11px;font-weight:600;color:var(--ink2);opacity:.8;margin-top:2px;letter-spacing:.02em}
.bnav .tab .en{font-size:11.5px;font-weight:700;white-space:nowrap;letter-spacing:-.02em}
.bnav .tab{padding:7px 0 5px}
.subnav{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:12px -16px 0;padding:0 16px}.subnav::-webkit-scrollbar{display:none}
.stab{flex:none;min-height:38px;padding:0 13px;border:0;border-radius:19px;background:var(--surface);color:var(--ink2);font-weight:700;font-size:14px;cursor:pointer}
.stab[aria-selected=true]{background:var(--ink);color:#fff}
.panel{padding-top:12px}
@media (max-width:999px){.home .one{padding-bottom:10px}.one:not(.open) .one-w li{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.one-w{margin-top:4px}
#ix-now{flex-direction:column}#ix-now b{font-size:26px}}
@media (min-width:1000px){.one-m{display:none}}
@media (max-width:759px){.appbar .wrap{height:52px}.cmd-btn{width:42px;padding:0;justify-content:center}.cmd-btn span{display:none}}
@media (min-width:760px){.tabs{display:flex}.bnav{display:none}footer.wrap{padding-bottom:40px}.cmd-btn{width:250px}.appbar .wrap{height:62px}.brand{font-size:19px}}
/* 좁은 PC 창·태블릿: 검색을 줄이고, 더 좁으면 메뉴 간격도 좁혀서 옆으로 넘치지 않게 */
@media (min-width:760px) and (max-width:1299px){.cmd-btn{flex:0 1 250px;min-width:0;white-space:nowrap}}
@media (min-width:760px) and (max-width:1229px){.cmd-btn{flex:none;width:42px;padding:0;justify-content:center}.cmd-btn span{display:none}}
@media (min-width:760px) and (max-width:1099px){.appbar .wrap{gap:8px}.appbar .asof,.all-btn span{display:none}.tabs{margin-left:0}.tabs .tab{padding:0 9px}}
@media (min-width:760px) and (max-width:919px){.brand{font-size:16px}.tabs .tab{padding:0 5px}.tabs .tab .en{font-size:13px}.tabs .tab small{font-size:10px}}

/* 시장 탭 */
.home{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}.home .card{margin:0;padding:14px 16px}
.demo+.home{margin-top:10px}.panel>.demo{margin-top:0}
.home .one{background:linear-gradient(135deg,#e8f1ff,#fff)}
.one-d{font-size:13px;font-weight:700;color:var(--accent)}
.one h1{font-size:22px;line-height:1.35;font-weight:900;letter-spacing:-.03em;margin:4px 0 6px;word-break:keep-all;text-wrap:balance}
.one-u{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:12.5px;color:var(--ink2)}
.one-m{flex:none;border:0;background:none;padding:6px 0 6px 12px;margin:-6px 0;color:var(--accent);font-weight:700;font-size:13px;cursor:pointer}
.one-w{list-style:none;margin:8px 0 0;padding:0;font-size:14px;line-height:1.5}
.one-w li{position:relative;padding:3px 0 3px 13px;word-break:keep-all}.one-w li::before{content:"";position:absolute;left:1px;top:12px;width:5px;height:5px;border-radius:50%;background:var(--accent)}
.ix-tabs button{display:flex;flex-direction:column;align-items:center;padding:6px 2px;line-height:1.3}.ix-tabs button span{font-size:12px;font-weight:600}
.home .ix-tabs{margin-bottom:10px}
.ix-top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 12px}
#ix-now{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 10px}#ix-now b{font-size:30px;font-weight:800;letter-spacing:-.03em;line-height:1.2}#ix-now span{font-weight:700;font-size:14.5px}
.ix-per{margin:0}.ix-per button{padding:6px 11px;font-size:13px}
.ix-chart{position:relative;margin-top:8px}.ix-chart svg{cursor:crosshair;touch-action:pan-y}.ix-tip{min-width:0;white-space:nowrap}
.hmc .scalebar{margin-top:8px}.hmc .breadth{margin:8px 0 0}
.ixl{display:flex;align-items:center;gap:10px;padding:9px 0;border-bottom:1px solid var(--line)}.ixl:last-child{border-bottom:0}
.ixl .nm{flex:1;min-width:0;font-weight:600;font-size:14.5px}.ixl b{font-weight:700;white-space:nowrap}.ixl .pill{min-width:68px;text-align:center}
.spk{width:64px;flex:none}
.mood2{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:18px;align-items:center}
.gz svg{max-width:190px;margin:0 auto}.gz{text-align:center}
.g-s{display:flex;justify-content:space-between;max-width:200px;margin:2px auto 0;font-size:11.5px;color:var(--ink2)}
.g-l{font-size:14px;margin-top:6px}.g-a{display:flex;flex-wrap:wrap;justify-content:center;gap:2px 10px;font-size:12px;color:var(--ink2);margin-top:4px}
.mood{display:flex;flex-direction:column}.mood2{flex:1;align-content:center}.vxb .sm{word-break:keep-all}
.vxb{border-left:1px solid var(--line);padding-left:18px}.vx{font-size:30px;font-weight:800;letter-spacing:-.03em;line-height:1.3}
.thb{display:grid;grid-template-columns:minmax(0,1fr) auto 62px;gap:5px 8px;align-items:baseline;padding:8px 0}
.thb .nm{font-weight:650;font-size:14.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.thb .tk3{font-size:12.5px;color:var(--ink2)}.thb b{text-align:right}.thb .tr{grid-row:2}
.thb .tr{grid-column:1/-1;height:10px;border-radius:5px;background:var(--track);overflow:hidden}.thb .tr i{display:block;height:100%;border-radius:5px;background:var(--up)}.thb .tr i.d{background:var(--down)}
.nw{list-style:none;margin:0 -16px;padding:0}
.nw li{display:flex;gap:10px;align-items:flex-start;padding:11px 16px;border-top:1px solid var(--line)}.nw li.hot{background:#fff0f1}
.nw .t{font-weight:650;line-height:1.45;word-break:keep-all}.nw .t a{color:inherit}.nw .w{font-size:13.5px;color:var(--ink2);margin-top:2px}.nw .o{font-size:12.5px;color:var(--ink2);margin-top:3px}
.brk{flex:none;background:#d7263d;color:#fff;border-radius:6px;padding:2px 7px;font-size:12px;font-weight:700;margin-top:1px;white-space:nowrap}
.tn8{display:flex;align-items:center;gap:10px;padding:8px 0;font-size:14.5px;font-weight:600}.tn8 span:nth-child(2){flex:1;min-width:0}
.tn8 .when{flex:none;min-width:58px;text-align:center;background:var(--accent-soft);color:var(--accent);border-radius:8px;padding:4px 8px;font-size:13px;font-weight:700}
.tn8 em{flex:none;font-style:normal;font-size:12px;font-weight:700;color:var(--up-text)}
.more-h{font-size:18px;font-weight:800;letter-spacing:-.02em;margin:24px 2px 10px}
.folds{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;align-items:start}
.fold.card{margin:0;padding:0}
.fold>summary{display:flex;align-items:center;gap:10px;padding:15px 16px;cursor:pointer;list-style:none}.fold>summary::-webkit-details-marker{display:none}
.fold>summary h2{margin:0;font-size:16.5px;flex:none}.fold-h{flex:1;min-width:0;text-align:right;font-size:13px;color:var(--ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fold>summary::after{content:"";width:8px;height:8px;border-right:2px solid var(--ink2);border-bottom:2px solid var(--ink2);transform:rotate(45deg) translate(-2px,-2px);flex:none}
.fold[open]>summary::after{transform:rotate(-135deg) translate(-2px,-2px)}.fold[open] .fold-h{visibility:hidden}
.fold-b{padding:0 16px 16px}
@media (min-width:1000px){
.home{grid-template-columns:repeat(12,minmax(0,1fr));gap:14px}.home .card{padding:20px}
.home .one{grid-column:1/-1;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:36px;align-items:center;padding:22px 26px}
.one h1{font-size:30px}.one-w{margin:0;font-size:15px}
.ixc{grid-column:span 7}.hmc{grid-column:span 5}.ixs,.mood,.thc{grid-column:span 4}.nwc{grid-column:span 7}.evc{grid-column:span 5}
.ix-tabs button{flex-direction:row!important;justify-content:center;gap:8px;padding:9px 4px!important}.ix-tabs button span{font-size:13px}#ix-now b{font-size:34px}
.nw{margin:0 -20px}.nw li{padding:11px 20px}
.folds{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.folds>.digest-card{grid-column:1/-1}
}

/* 심리·수급 · 도구 (2026-12 추가) */
.lc svg{display:block;width:100%;max-width:620px}
.rot td{white-space:nowrap}.rot tr.bench td{background:var(--sunk)}
.stack3{display:flex;height:14px;border-radius:7px;overflow:hidden;margin:4px 0 8px}
.stack3 i{display:block;height:100%}
.cot-l{display:grid;grid-template-columns:1fr;column-gap:24px}@media (min-width:640px){.cot-l{grid-template-columns:1fr 1fr}}
.cot-r{padding:10px 0;border-bottom:1px solid var(--line)}
.cot-h{display:flex;justify-content:space-between;gap:8px;font-size:14px}
.cot-g{position:relative;height:6px;border-radius:3px;background:linear-gradient(90deg,var(--down-soft),var(--sunk),var(--up-soft));margin:6px 0 4px}
.cot-g i{position:absolute;top:-4px;width:4px;height:14px;margin-left:-2px;border-radius:2px;background:var(--ink)}
.aaii-l{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;width:100%;margin-top:12px;padding:10px 12px;border:0;border-radius:12px;background:var(--sunk);font:inherit;font-size:13.5px;color:var(--ink);text-align:left;cursor:pointer}
.aaii-l>span:first-child{font-weight:700}.aaii-l .mini{margin-left:auto}
.breadth .lk{margin-left:4px;font-size:13px}
.sz-in{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.sz-in label{display:flex;flex-direction:column;gap:4px;font-size:12.5px;color:var(--ink2)}
.sz-in input{font:inherit;font-size:16px;padding:9px 10px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--ink);width:100%;box-sizing:border-box}
.sz-big{font-size:30px;font-weight:800;letter-spacing:-.02em}
.seas{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:3px;margin:6px 0}
.seas div{border-radius:6px;padding:6px 0;text-align:center;font-size:11px;line-height:1.35}
.seas div b{display:block;font-size:12px}
.seas div.now{outline:2px solid var(--ink)}
.corr{border-collapse:collapse;font-size:12px}
.corr td,.corr th{padding:5px 6px;text-align:center;min-width:38px}
.corr th{font-weight:700;color:var(--ink2)}

/* 돈의 흐름 */
.mf-r{display:grid;grid-template-columns:110px minmax(0,1fr);gap:4px 12px;padding:9px 0;border-bottom:1px solid var(--line);align-items:baseline}.mf-r:last-of-type{border-bottom:0}
.mf-k{font-size:14.5px;display:flex;flex-direction:column}.mf-k .mini{font-weight:400;margin-top:2px;line-height:1.35}
.mf-v{font-size:14.5px;min-width:0}.mf-v b{font-weight:750}
.mf-vl{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:2px 0}
.mf-tag{font-size:12px;font-weight:700;border-radius:999px;padding:2px 9px;background:var(--sunk);color:var(--ink2)}.mf-tag.hot{background:#fdeaea;color:var(--up-text)}.mf-tag.cold{background:#e8efff;color:var(--down-text)}
.mf-dir{display:flex;flex-wrap:wrap;gap:4px 16px}.mf-dir .dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:5px;vertical-align:middle;background:var(--up)}.mf-dir .dot.down{background:var(--down)}
.mf-lev{display:grid;grid-template-columns:56px minmax(80px,220px) auto;gap:2px 10px;align-items:center;padding:3px 0 6px}
.mf-lev .mf-sub{grid-column:2/-1}
.mf-bar{position:relative;height:10px;border-radius:5px;background:#9db4ee;overflow:visible}.mf-bar i{display:block;height:100%;border-radius:5px 0 0 5px;background:var(--up)}
.mf-bar em{position:absolute;top:-4px;bottom:-4px;width:2.5px;margin-left:-1px;background:var(--ink);border-radius:2px}
@media (max-width:560px){.mf-r{grid-template-columns:1fr}.mf-lev{grid-template-columns:52px minmax(0,1fr)}.mf-lev>span{grid-column:2}}
@media (min-width:1000px){.home .mfc{grid-column:1/-1}}
/* 돈 몰린 업종 */
.hs{border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin-bottom:8px}
.hs-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:8px}.hs-h>b{font-size:15.5px}
.hs-l{display:flex;flex-wrap:wrap;gap:6px}.hs-c{border:0;background:var(--sunk);border-radius:9px;padding:6px 10px;font:inherit;font-size:13.5px;font-weight:700;cursor:pointer}
/* 순위 업종 색 막대 */
.rk-mix{display:flex;height:10px;border-radius:5px;overflow:hidden;gap:2px;margin:4px 0 6px}.rk-mix i{display:block;min-width:4px}
.rk-leg{margin-bottom:6px}
/* 배당 시뮬레이션 */
.dv-tabs{margin-bottom:12px}
.dv-ex{border:1.5px dashed #e3a5ad;border-radius:12px;padding:10px 12px;font-size:13.5px;margin:0 0 10px;line-height:1.5}.dv-ex b{color:var(--up-text);margin-right:4px}
.dv-kv .v.up{color:var(--up-text)}
.dvbars{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:4px;height:190px;margin:10px 0 4px}
.dvb{display:flex;flex-direction:column;align-items:stretch;min-width:0}.dvb-v{font-size:11px;font-weight:700;text-align:center;color:var(--ink2);height:16px;white-space:nowrap}
.dvb-c{flex:1;display:flex;flex-direction:column;justify-content:flex-end;background:var(--sunk);border-radius:6px;overflow:hidden}.dvb-c i{display:block}
.dvb-m{font-size:12px;text-align:center;margin-top:4px;color:var(--ink2);white-space:nowrap;letter-spacing:-.04em}@media (max-width:560px){.dvb-m{font-size:10.5px}.dvbars{gap:2px}}.dvb.now .dvb-m{color:var(--up-text);font-weight:800}
.dv-unit{display:flex;justify-content:flex-end;align-items:center;gap:8px;margin:8px 0 2px}.dv-unit .seg{margin:0}
.dvr{display:grid;grid-template-columns:12px minmax(0,1fr) 118px 92px 28px;gap:10px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.dvd{width:12px;height:12px;border-radius:3px}.dvn{display:flex;flex-direction:column;min-width:0}.dvn .tick{font-size:16px;cursor:pointer;text-decoration:underline dotted var(--ink2);text-underline-offset:3px}
.dvq{display:flex;align-items:center;gap:4px}.dvq input{width:100%;min-width:0;text-align:right}
.dva{text-align:right;display:flex;flex-direction:column}.dvx{border:0;background:none;font-size:20px;color:var(--ink2);cursor:pointer}
.dv-add{display:grid;grid-template-columns:minmax(0,1fr) 140px auto;gap:8px;margin-top:10px}.dv-add input{min-width:0}
.dv-add>input{border:1px solid var(--line);border-radius:10px;padding:10px 12px;font:inherit}
.dv-add .e-box input{width:100%}
.dv-quick{margin-top:6px}
@media (max-width:560px){.dvr{grid-template-columns:10px minmax(0,1fr) 92px 24px}.dvr .dva{grid-column:2/4;text-align:left;flex-direction:row;gap:8px}.dv-add{grid-template-columns:1fr 1fr}.dv-add button{grid-column:1/-1}}
.dv-flt{margin-bottom:6px}
.dvu{display:grid;grid-template-columns:52px 58px minmax(0,1fr) auto;gap:10px;align-items:center;padding:9px 0}.dvu.first{border-top:1px solid var(--line)}
.dvu-d{display:flex;flex-direction:column;align-items:center;line-height:1.2}.dvu-d b{font-size:17px}.dvu-d span{font-size:12px;color:var(--ink2)}
.dvu-k{font-size:12.5px;font-weight:700;border-radius:8px;padding:5px 0;text-align:center;background:var(--sunk);color:var(--ink2)}.dvu-k.pay{background:#a32b35;color:#fff}
.dvu-n{display:flex;flex-direction:column;min-width:0}.dvu-n .tick{font-size:16px;cursor:pointer;text-decoration:underline dotted var(--ink2);text-underline-offset:3px}
.dvu-a{text-align:right;display:flex;flex-direction:column}.dvu-a>b{font-size:16px}
@media (max-width:560px){.dvu{grid-template-columns:44px 52px minmax(0,1fr)}.dvu-a{grid-column:3;text-align:left}}
.dvm{display:grid;grid-template-columns:130px minmax(0,1fr);gap:10px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}
.dvm-g{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:4px}.dvm-g span{background:var(--sunk);border-radius:6px;text-align:center;font-size:12px;padding:6px 0;color:var(--ink2)}
.dvm-g span.on{background:#a32b35;color:#fff;font-weight:700}.dvm-g span.now{box-shadow:inset 0 0 0 2px var(--ink)}
@media (max-width:560px){.dvm{grid-template-columns:1fr}.dvm-g{gap:2px}.dvm-g span{font-size:11px;padding:5px 0}}
/* 순위 표 (2026-12-19 촘촘하게) */
.rkt{margin-top:6px}
.rkt-h,.rkt-r{display:grid;grid-template-columns:30px minmax(0,2.4fr) minmax(0,1fr) 92px 72px 72px 132px;gap:12px;align-items:center}
.rkt-h{font-size:12px;color:var(--ink2);font-weight:600;padding:8px 10px;border-bottom:1px solid var(--line)}
.rkt-r{padding:9px 10px;border-bottom:1px solid var(--line);cursor:pointer;border-radius:10px;transition:background .12s}
.rkt-r:hover{background:var(--sunk)}
.rkt .r{text-align:right;font-variant-numeric:tabular-nums}
.rkt-n{color:var(--ink2);font-weight:700;font-size:13px;text-align:center;font-variant-numeric:tabular-nums}
.rkt-co{display:flex;align-items:center;gap:10px;min-width:0}
.rkt-av{flex:none;width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:11.5px;font-weight:800;color:#fff;letter-spacing:-.02em;text-shadow:0 1px 1px rgba(0,0,0,.15)}
.rkt-nm{display:flex;flex-direction:column;min-width:0;line-height:1.3}.rkt-nm b{font-size:14.5px;letter-spacing:-.01em}
.rkt-nm span{font-size:12.5px;color:var(--ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rkt-s em{font-style:normal;font-size:12px;font-weight:600;color:var(--ink2);display:inline-flex;align-items:center;gap:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
.rkt-s em::before{content:"";width:8px;height:8px;border-radius:2px;background:var(--c);flex:none}
.rkt-p{font-weight:600;font-size:14px}.rkt-c,.rkt-w{font-weight:700;font-size:13.5px}
.rkt-v{display:flex;flex-direction:column;align-items:flex-end;gap:2px}.rkt-v b{font-size:14.5px}.rkt-v small{font-size:11.5px;color:var(--ink2)}
.rkt-b{display:block;width:100%;height:3px;border-radius:2px;background:var(--track);overflow:hidden;margin-top:2px}.rkt-b i{display:block;height:100%;background:var(--accent);opacity:.7}
@media (max-width:760px){.rkt-h,.rkt-r{grid-template-columns:22px minmax(0,1fr) 64px 96px;gap:8px;padding-left:4px;padding-right:4px}.rkt-s,.rkt-w,.rkt-p{display:none}.rkt-av{width:28px;height:28px;font-size:10.5px}}
@media (max-width:760px){#p-rank .seg.wide{overflow-x:auto;scrollbar-width:none}#p-rank .seg.wide button{flex:none;padding-left:12px;padding-right:12px;white-space:nowrap}}
/* 서학개미 (K-Flow) */
.sx-hero{background:linear-gradient(135deg,#101828 0%,#1d2939 60%,#243b53 100%);color:#fff;border-radius:20px;padding:22px 22px 18px;margin:12px 0;box-shadow:0 10px 30px rgba(16,24,40,.18)}
.sx-ht{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.sx-eye{font-size:11px;letter-spacing:.18em;color:#9fb3c8;font-weight:700}
.sx-hero h2{margin:4px 0 0;font-size:24px;font-weight:800;letter-spacing:-.02em;color:#fff}
.sx-date{font-size:12.5px;font-weight:700;border:1px solid rgba(255,255,255,.22);border-radius:999px;padding:5px 11px;color:#d9e2ec;white-space:nowrap}
.sx-stale{font-size:12.5px;color:#fcd34d;margin:8px 0 0}
.sx-ks{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;margin-top:18px;background:rgba(255,255,255,.12);border-radius:14px;overflow:hidden}
.sx-k{background:#16202f;padding:12px 14px;display:flex;flex-direction:column;gap:2px;min-width:0}
.sx-k span{font-size:12px;color:#9fb3c8}.sx-k b{font-size:21px;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.sx-k em{font-style:normal;font-size:12px;color:#bcccdc}
@media (max-width:760px){.sx-ks{grid-template-columns:repeat(2,minmax(0,1fr))}.sx-hero{padding:18px 16px 14px}.sx-hero h2{font-size:21px}}
.sx-card{padding-top:16px}
.sx-ct{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 12px;margin-bottom:6px}.sx-ct h2{margin:0}.sx-ct>span{font-size:12.5px;color:var(--ink2)}
.sx-seg{margin:0}
.sx-sub{font-size:13px;color:var(--ink2);margin:6px 0 2px}
.sx-2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 28px}
@media (max-width:860px){.sx-2{grid-template-columns:minmax(0,1fr)}.sx-2>div+div{margin-top:14px}}
.sx-h{font-size:13px;font-weight:800;letter-spacing:.02em;color:var(--ink2);padding:10px 0 8px;border-bottom:1.5px solid var(--ink);display:flex;align-items:center;gap:7px}
.sx-h .dot{width:8px;height:8px;border-radius:50%;background:var(--up)}.sx-h .dot.down{background:var(--down)}
.sx-r{display:grid;grid-template-columns:22px minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 2px;border-bottom:1px solid var(--line)}
.sx-1 .sx-r{grid-template-columns:22px minmax(0,1fr) auto 54px}
.sx-n{font-size:13px;font-weight:700;color:var(--ink2);text-align:center;font-variant-numeric:tabular-nums}
.sx-who{display:flex;align-items:center;gap:10px;min-width:0}
.sx-av{flex:none;width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:11px;font-weight:800;color:#fff}
.sx-nm{min-width:0;display:flex;flex-direction:column;line-height:1.3}.sx-nm>div{display:flex;align-items:center;gap:6px;min-width:0}
.sx-nm>span{font-size:12.5px;color:var(--ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sx-tk{border:0;background:none;padding:0;font:inherit;font-size:14.5px;font-weight:800;color:var(--ink);cursor:pointer;letter-spacing:-.01em}
button.sx-tk:hover{text-decoration:underline;text-underline-offset:3px}
.sx-tag{font-size:10.5px;font-weight:700;border-radius:5px;padding:1px 6px;white-space:nowrap;border:1px solid var(--line);color:var(--ink2)}
.sx-tag.bull{color:#b23a48;border-color:#f0c6cc;background:#fdf3f4}.sx-tag.bear{color:#3b5bb5;border-color:#c9d5f2;background:#f3f6fd}.sx-tag.st{color:#8a6d1f;border-color:#ecdcae;background:#fdf8ea}
.sx-v{display:flex;flex-direction:column;align-items:flex-end;gap:3px;min-width:92px}.sx-v b{font-size:15px;font-weight:800;font-variant-numeric:tabular-nums}.sx-v small{font-size:11px;color:var(--ink2)}
.sx-split{width:92px;height:4px;border-radius:2px;background:#9fb1e0;overflow:hidden}.sx-split i{display:block;height:100%;background:#d0606e}
.sx-ch{font-size:12px;font-weight:800;text-align:right;color:var(--ink2)}.sx-ch.up{color:var(--up-text)}.sx-ch.down{color:var(--down-text)}.sx-ch.new{color:#8a6d1f}
.sx-lev{display:block;max-width:760px;margin:0 auto}
/* 주도테마 목록 (12-19 다시 꾸밈) */
.thx-h,.thx>summary{display:grid;grid-template-columns:26px minmax(0,1fr) 96px 96px 110px;gap:14px;align-items:center}
.thx-h{font-size:12px;color:var(--ink2);font-weight:600;padding:8px 10px;border-bottom:1.5px solid var(--ink)}.thx-h .r{text-align:right}
.thx{border-bottom:1px solid var(--line)}
.thx>summary{list-style:none;cursor:pointer;padding:12px 10px;border-radius:10px;transition:background .12s}.thx>summary::-webkit-details-marker{display:none}
.thx>summary:hover{background:var(--sunk)}.thx[open]>summary{background:var(--sunk)}
.thx-r{font-weight:800;color:var(--ink2);text-align:center;font-variant-numeric:tabular-nums}
.thx-n{min-width:0;display:flex;flex-direction:column;gap:5px}.thx-n>b{font-size:15.5px;letter-spacing:-.01em}
.thx-chips{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.thx-chip{font-size:12px;border:1px solid var(--line);border-radius:7px;padding:2px 7px;white-space:nowrap;background:var(--surface)}.thx-chip em{font-style:normal;color:var(--ink2);margin-right:4px;font-size:11px}
.thx-br{width:48px;height:4px;border-radius:2px;background:#cfd8ee;overflow:hidden;margin-left:4px}.thx-br i{display:block;height:100%;background:var(--up)}
.thx-up{font-size:11.5px;color:var(--ink2)}
.thx-c{display:flex;flex-direction:column;align-items:flex-end;gap:4px;font-variant-numeric:tabular-nums}.thx-c b{font-size:15px;font-weight:800}
.thx-c:not(.on) b{opacity:.75;font-weight:700}
.thx-b{display:block;width:72px;height:3px;border-radius:2px;background:var(--track);overflow:hidden}.thx-b i{display:block;height:100%;background:var(--up);margin-left:auto}.thx-b i.d{background:var(--down)}.thx-b i.n{background:var(--ink2)}
.thx table{margin:4px 0 12px}
@media (max-width:760px){.thx-h,.thx>summary{grid-template-columns:20px minmax(0,1fr) 70px 70px;gap:8px;padding-left:4px;padding-right:4px}.thx-dv{display:none}.thx-b{width:56px}.thx-br,.thx-up,.thx-chip+.thx-chip{display:none}}
/* 섹터 로테이션 (12-19 다시 꾸밈) */
.rt-say{margin:6px 0 12px;font-weight:700;font-size:15px;line-height:1.5;padding:12px 14px;border-left:3px solid var(--ink);background:var(--sunk);border-radius:0 10px 10px 0}
.rt{min-width:560px}
.rt-r{display:grid;grid-template-columns:minmax(120px,1.4fr) repeat(4,minmax(64px,1fr)) 104px;gap:4px;align-items:stretch;padding:3px 0}
.rt-h{font-size:12px;color:var(--ink2);font-weight:600;border-bottom:1.5px solid var(--ink);padding-bottom:8px;margin-bottom:4px}.rt-h span:not(:first-child){text-align:center}
.rt-n{display:flex;align-items:baseline;gap:8px;padding:8px 4px}.rt-n b{font-size:14.5px}.rt-n em{font-style:normal;font-size:11.5px;color:var(--ink2);font-weight:600;letter-spacing:.03em}
.rt-c{display:flex;align-items:center;justify-content:center;border-radius:8px;font-variant-numeric:tabular-nums;font-size:13.5px;min-height:36px}.rt-c b{font-weight:800}
.rt-s{display:flex;align-items:center;justify-content:center}
.rt-st{font-size:12px;font-weight:800;border-radius:999px;padding:4px 10px;white-space:nowrap;border:1px solid transparent}
.rt-st.lead{background:#fdebee;color:#b4233a;border-color:#f5c2cb}.rt-st.fade{background:#fdf6e7;color:#946200;border-color:#f1dca8}
.rt-st.rise{background:#e9f6f0;color:#0f7a55;border-color:#b9e2cf}.rt-st.lag{background:var(--sunk);color:var(--ink2);border-color:var(--line)}
.rt-r.bench{margin-top:6px;border-top:1px dashed var(--line);padding-top:7px}.rt-r.bench .rt-n b::after{content:" 기준";font-size:11px;color:var(--ink2);font-weight:600}
/* 레버리지 쏠림 비교용 세 가지 */
.lv-gw{display:flex;align-items:center;gap:26px;flex-wrap:wrap}.lv-g{width:280px;max-width:100%}
.lv-gt{display:flex;flex-direction:column;gap:2px}.lv-gt span{font-size:12.5px;color:var(--ink2)}.lv-gt b{font-size:40px;font-weight:800;letter-spacing:-.03em;line-height:1.1}.lv-gt em{font-style:normal;font-size:12.5px;color:var(--ink2)}.lv-gt p{margin:6px 0 0;font-weight:700}
.lv-b{padding:6px 0}.lv-bl{display:flex;justify-content:space-between;font-size:14px;margin-bottom:8px}.lv-bl b{font-size:22px;font-weight:800}.lv-bl em{font-style:normal;font-size:12px;color:var(--ink2)}
.lv-bt{position:relative;height:18px;border-radius:9px;background:#3b5bb5;overflow:visible}.lv-bt>i{display:block;height:100%;border-radius:9px 0 0 9px;background:#b23a48}
.lv-bt>em{position:absolute;top:-6px;bottom:-6px;width:3px;margin-left:-1.5px;background:var(--ink);border-radius:2px}.lv-bt>em span{position:absolute;top:30px;left:50%;transform:translateX(-50%);font-style:normal;font-size:11.5px;font-weight:700;white-space:nowrap}
.lv-b p{margin:30px 0 0;font-size:13.5px;color:var(--ink2)}
.lv-cal{display:grid;grid-template-columns:repeat(auto-fill,minmax(52px,1fr));gap:5px}
.lv-c{border-radius:9px;aspect-ratio:1/1;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#fff}.lv-c b{font-size:15px;font-weight:800}.lv-c span{font-size:10px;opacity:.85}
.lv-leg{display:flex;align-items:center;gap:8px;font-size:12px;color:var(--ink2);margin-top:10px}.lv-leg i{flex:0 0 140px;height:8px;border-radius:4px;background:linear-gradient(90deg,#3b5bb5,#eee 50%,#b23a48)}
.lv-p{font-size:13px;color:var(--ink2);margin:8px 0 0}
.lv-cx{flex:1;min-width:260px}.lv-cx .lv-b{margin-top:14px;padding-bottom:22px}.lv-cx .lv-bl b{font-size:18px}
@media (max-width:640px){.lv-gw{flex-direction:column;align-items:stretch;gap:8px}.lv-g{margin:0 auto}}
"""

# 미국증시 / 국내증시 전환 버튼 (맨 위 막대)
CSS += """
.mkt{flex:none;display:inline-flex;background:var(--sunk);border-radius:10px;padding:3px;gap:2px}
.mkt a{display:flex;align-items:center;gap:4px;border-radius:8px;padding:5px 10px;font-size:13.5px;font-weight:700;color:var(--ink2);text-decoration:none;white-space:nowrap}
.mkt a[aria-current=page]{background:var(--surface);color:var(--ink);box-shadow:0 1px 3px rgba(0,0,0,.12)}
.mkt .lg{display:none}
@media (min-width:760px){.mkt .lg{display:inline}.mkt .sh{display:none}}
@media (max-width:420px){.appbar .asof{display:none}.mkt a{padding:5px 8px}}
.flowbar{display:grid;grid-template-columns:52px 1fr 76px;align-items:center;gap:8px;padding:6px 0;font-size:14px}
.flowbar .tr{position:relative;height:14px;background:var(--track);border-radius:4px}
.flowbar .tr::after{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--ink2);opacity:.5}
.flowbar .tr i{position:absolute;top:0;bottom:0;border-radius:4px}
.flowbar .v{text-align:right;font-weight:700;white-space:nowrap}
.fl-days{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:4px;align-items:end;height:110px;margin-top:8px}
.fil li{padding:9px 0;border-bottom:1px solid var(--line);list-style:none}.fil{margin:0;padding:0}
.fil .o{font-size:12.5px;color:var(--ink2);margin-top:2px}.fil a{color:var(--ink);text-decoration:none}.fil li.imp a{font-weight:750}
.kr-ov .row .vl{min-width:84px}
a.mv{color:inherit;text-decoration:none}
.mv-n b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}.mv-n span{flex:none}
@media (min-width:1000px){.home .aic{grid-column:span 8}}a.lk{text-decoration:none}

"""

# 국장 수급 화면 (외국인·기관·개인·프로그램)
CSS += """
.km-bar{margin-bottom:12px}.km-bar .seg{margin:0;max-width:360px}
.kr #p-flows.on{columns:auto}
.kmb{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;align-items:start}.kmb[hidden]{display:none}
.kmb>.card{margin:0}.kmb>.full{grid-column:1/-1}.kr #p-flows .aiq{margin-bottom:14px}
@media (max-width:860px){.kmb{grid-template-columns:minmax(0,1fr)}}
.wts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
@media (max-width:760px){.wts{grid-template-columns:repeat(2,minmax(0,1fr))}}
.wt{background:var(--sunk);border-radius:14px;padding:12px 14px}
.wt-h{display:flex;align-items:center;gap:6px;font-size:13.5px;font-weight:700;color:var(--ink2)}
.wt-h i{width:8px;height:8px;border-radius:50%;flex:none}
.wt .sk{font-size:11.5px;font-weight:600;color:var(--ink2);margin-top:2px;white-space:nowrap}
.wt-v{font-size:24px;font-weight:800;letter-spacing:-.02em;margin:6px 0 4px;font-variant-numeric:tabular-nums}
.wt-v.up{color:var(--up-text)}.wt-v.down{color:var(--down-text)}
.wt .mb{width:100%;height:34px;display:block}
.wt-s{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 8px;font-size:12px;color:var(--ink2);margin-top:6px;white-space:nowrap}
.wt-s b{font-weight:700}.wt-s b.up{color:var(--up-text)}.wt-s b.down{color:var(--down-text)}
.cum{margin-top:6px}.cum svg{display:block;max-width:100%}
svg.prg{width:100%;height:170px;display:block;margin-top:8px}@media (max-width:640px){svg.prg{height:130px}}
.prg-x{position:relative;height:18px;font-size:11.5px;color:var(--ink2)}.prg-x span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.lg2{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--ink2);margin-top:10px}
.lg2 i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:-1px}
a.dl{display:grid;grid-template-columns:18px minmax(0,1fr) 64px 64px;align-items:center;gap:8px;padding:8px 0;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none;font-size:14px}
a.dl .r{font-size:12px;color:var(--ink2);text-align:right}
a.dl b{font-weight:650;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
a.dl .g{height:6px;background:var(--track);border-radius:3px;overflow:hidden}a.dl .g i{display:block;height:100%;border-radius:3px}
a.dl .g i.u{background:var(--up)}a.dl .g i.d{background:var(--down)}
a.dl .v{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}
.aiq p{margin:0}
"""

# 전체 메뉴(한눈에 보기): 위 메뉴에 마우스를 올리거나 '전체'를 누르면 모든 화면이 설명과 함께 나옴 (2026-12-21)
CSS += """
.all-btn{flex:none;display:flex;align-items:center;gap:5px;border:0;background:none;color:var(--ink2);font-weight:700;font-size:14px;height:40px;padding:0 8px;border-radius:10px;cursor:pointer}
.all-btn svg{width:20px;height:20px}.all-btn:hover,.all-btn[aria-expanded=true]{background:var(--sunk);color:var(--ink)}
.mega{position:absolute;left:0;right:0;top:100%;background:var(--surface);border-bottom:1px solid var(--line);box-shadow:0 18px 40px rgba(15,25,40,.12);z-index:40}
.appbar .mega-in{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:4px 10px;padding:16px 16px 12px;height:auto!important;align-items:start}
.mg-col{border-radius:14px;padding:6px 4px 8px;transition:background .15s}
.mg-col.hot{background:var(--sunk)}
.mg-h{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 6px;padding:4px 10px 8px}
.mg-h b{font-size:15px;font-weight:800;letter-spacing:-.01em}.mg-h small{font-size:11.5px;color:var(--ink2);font-weight:600}
.mg-i{display:block;width:100%;text-align:left;border:0;background:none;border-radius:10px;padding:7px 10px;cursor:pointer;color:var(--ink)}
.mg-i b{display:block;font-size:14px;font-weight:700}
.mg-i span{display:block;font-size:12px;color:var(--ink2);line-height:1.35;margin-top:1px}
.mg-i:hover,.mg-i:focus-visible{background:var(--surface);box-shadow:0 1px 4px rgba(15,25,40,.10);outline:none}
.mg-col:not(.hot) .mg-i:hover{background:var(--sunk);box-shadow:none}
.mg-i.cur b{color:var(--accent)}.mg-i.cur b::after{content:" · 지금 화면";font-size:11px;font-weight:600}
.mg-tip{grid-column:1/-1;margin:6px 10px 0;font-size:12px;color:var(--ink2)}
.cmd-path{flex:none;font-size:11.5px;color:var(--ink2);font-weight:600}
@media (max-width:1100px) and (min-width:760px){.appbar .mega-in{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:759px){
 .all-btn{width:42px;padding:0;justify-content:center;margin-left:auto}.all-btn span{display:none}.all-btn+.tabs+.cmd-btn,.all-btn~.cmd-btn{margin-left:0}
 .mega{position:fixed;top:52px;bottom:0;overflow:auto;box-shadow:none}
 .appbar .mega-in{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;padding:12px 10px calc(80px + env(safe-area-inset-bottom))}
 .mg-col{background:var(--sunk);padding:4px 2px 6px}.mg-col.hot{background:var(--accent-soft)}
 .mg-i{padding:7px 8px}.mg-i b{font-size:13.5px}.mg-i span{font-size:11.5px}
 body.mega-on{overflow:hidden}
}
@media (max-width:360px){.appbar .mega-in{grid-template-columns:1fr}}
"""
