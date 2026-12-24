"""'실시간 주도주' 화면 동작과 모양. 자료는 live_url(Cloudflare 중계 서버)의 날짜.json, 비어 있으면 docs/live/날짜.json.

화면을 열면 index.json 에서 날짜 목록을 받고, 그날 파일을 불러와 그림.
장중이고 맨 끝(지금)을 보고 있으면 1분마다 새로 받아 옴. 막대를 끌거나 ▶를 누르면 그날을 다시 볼 수 있음.
화면은 둘: 대형 주도주(기본, 자료의 "big")와 급등주(자료의 맨 바깥 값). VIEW로 고르고 view()가 DAY를 바꿔 끼움.
위에서부터: 짙은 1위 카드(하루 흐름 그래프 + 시각 막대) → 리더보드 → 테마 · 타임라인.
금색은 '주도주 확정'에만 씀. 단계 이름은 SN에서 바꿈 (예전에 쌓인 기록의 예선·본선… 도 여기서 새 이름으로 보임).
"""

CSS_LIVE = """
.ld-hero{position:relative;overflow:hidden;color:#eef1f6;border-radius:22px;padding:22px 24px 18px;margin:0 0 12px;background:radial-gradient(70% 90% at 78% 0%,#25304a 0%,rgba(37,48,74,0) 100%),linear-gradient(160deg,#151b28 0%,#0d1119 100%);box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
.ld-sw{display:inline-flex;gap:3px;background:rgba(255,255,255,.08);border-radius:12px;padding:3px}
.ld-sw button{border:0;background:none;color:#c5ccd9;font-size:14px;font-weight:650;border-radius:9px;padding:6px 14px;min-height:36px;cursor:pointer;white-space:nowrap}
.ld-sw button[aria-pressed=true]{background:#eef1f6;color:#141a24;font-weight:750}
.ld-now{display:flex;align-items:center;gap:16px}
.ld-no{color:#c5ccd9;font-size:14px;margin:20px 0 4px;max-width:60ch}
.ld-top{display:flex;align-items:center;justify-content:space-between;gap:10px;font-size:13px;color:#a3adbf}
.ld-top b{color:#eef1f6;font-weight:700;font-size:15px}
.ld-top #ld-k{white-space:nowrap}
.ld-live{display:inline-flex;align-items:center;gap:7px;font-weight:700;color:#a3adbf;white-space:nowrap}
.ld-live i{width:7px;height:7px;border-radius:50%;background:#5d6880}
.ld-live.on{color:#ff8b97}.ld-live.on i{background:#ff5c6c;animation:lvb 1.6s infinite}
@keyframes lvb{50%{opacity:.25}}
.ld-main{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);gap:20px 36px;margin-top:20px}
.ld-one{display:block;width:100%;border:0;background:none;padding:0;text-align:left;color:inherit;cursor:pointer}
.ld-one span{display:block}
.ld-one .r{font-size:13px;color:#a3adbf}
.ld-one .t{font-size:46px;font-weight:800;letter-spacing:-.045em;line-height:1.12;margin-top:2px;overflow-wrap:anywhere}
.ld-one .c{font-size:28px;font-weight:700;letter-spacing:-.03em;line-height:1.2;color:#ff8b97;margin-top:12px}
.ld-one .c em{font-style:normal;font-size:15px;font-weight:500;letter-spacing:0;color:#c5ccd9;margin-left:9px}
.ld-one .s{word-break:keep-all;font-size:13px;color:#c5ccd9;margin-top:8px}
.ld-one .s.ok{color:#ecc87a;font-weight:700}
.ld-two{display:block;width:100%;border:0;border-top:1px solid rgba(255,255,255,.1);background:none;color:inherit;text-align:left;cursor:pointer;padding:12px 0 0;margin-top:16px;font-size:13px}
.ld-two .l{display:flex;gap:8px;align-items:baseline;white-space:nowrap}
.ld-two .l span{color:#a3adbf}.ld-two .l b{font-size:15px}.ld-two .l em{font-style:normal;font-weight:700;color:#ff8b97}
.ld-two .l span:last-child{margin-left:auto}
.ld-rv{margin-top:16px;font-size:13px}
.ld-rv .h{color:#a3adbf;margin-bottom:5px}
.ld-rv .g{display:grid;grid-template-columns:58px minmax(0,1fr) 46px;gap:8px;align-items:center;height:22px}
.ld-rv .g b{font-weight:700}.ld-rv .g em{font-style:normal;font-weight:700;text-align:right}
.ld-rv .g span{position:relative;height:6px;border-radius:3px;background:rgba(255,255,255,.09)}
.ld-rv .g i{position:absolute;left:0;top:0;bottom:0;border-radius:3px;background:#fff}.ld-rv .g i.two{background:#72bdf2}
.ld-rv .g u{position:absolute;top:-8px;bottom:-8px;width:1px;background:#8d99b0}
.ld-rv .f{height:15px}.ld-rv .f span{grid-column:2;height:15px;background:none}
.ld-rv small{position:absolute;top:0;transform:translateX(-50%);font-size:11.5px;line-height:15px;color:#a3adbf}
.ld-flow{min-width:0}
.ld-flow svg{display:block;width:100%;height:auto}
.ld-flow text{font-family:inherit}
.ld-r{-webkit-appearance:none;appearance:none;display:block;width:100%;height:24px;margin:0;background:none;cursor:pointer}
.ld-r::-webkit-slider-runnable-track{height:3px;border-radius:2px;background:linear-gradient(90deg,#c5ccd9 var(--v,100%),#364158 var(--v,100%))}
.ld-r::-moz-range-track{height:3px;border-radius:2px;background:linear-gradient(90deg,#c5ccd9 var(--v,100%),#364158 var(--v,100%))}
.ld-r::-webkit-slider-thumb{-webkit-appearance:none;width:16px;height:16px;margin-top:-6.5px;border-radius:50%;background:#fff;box-shadow:0 0 0 4px rgba(255,255,255,.14)}
.ld-r::-moz-range-thumb{width:16px;height:16px;border:0;border-radius:50%;background:#fff;box-shadow:0 0 0 4px rgba(255,255,255,.14)}
.ld-hero :focus-visible{outline-color:#ecc87a}
.ld-ctl{display:flex;align-items:center;gap:8px;margin-top:6px}
.ld-ctl select,.ld-ctl button{font:inherit;font-size:13px;color:#eef1f6;border:0;background:rgba(255,255,255,.09);border-radius:9px;padding:6px 11px;min-height:34px;cursor:pointer;white-space:nowrap}
.ld-ctl select option{color:#141a24;background:#fff}
.ld-ctl button:hover,.ld-ctl select:hover{background:rgba(255,255,255,.15)}
.ld-ctl button.on{background:#eef1f6;color:#141a24;font-weight:700}

.ld-h{display:flex;align-items:baseline;justify-content:space-between;gap:4px 14px;flex-wrap:wrap;margin-bottom:12px}
.card .ld-h h2{margin:0}
.ld-h span{font-size:12.5px;color:var(--ink2)}
.ld-g{display:grid;grid-template-columns:26px minmax(0,190px) minmax(0,1fr) 72px 82px;column-gap:14px;align-items:center}
.ld-ax{font-size:12px;color:var(--ink2);padding-bottom:5px}
.ld-ax>div{position:relative;height:36px;grid-column:3}
.ld-ax>div span{position:absolute;top:0;padding-left:6px;line-height:1.4;white-space:nowrap}
/* 첫 단계 이름은 선 왼쪽에 (다음 단계와 겹치지 않게) */
.ld-ax>div span:first-child{transform:translateX(-100%);padding:0 6px 0 0;text-align:right}
.ld-ax>div b{display:block;color:var(--ink);font-weight:650}
.ld-ax>span{text-align:right;align-self:end}
.ld-row{width:100%;border:0;border-top:1px solid var(--line);background:var(--surface);padding:0;text-align:left;cursor:pointer;min-height:62px;position:relative}
.ld-row .w{padding:8px 0}
.ld-row:hover{background:#f9fafc}
.ld-row .k{font-size:15px;font-weight:700;color:var(--ink2);text-align:center}
.ld-row .w{min-width:0}
.ld-row .w b{display:flex;align-items:center;gap:7px;font-size:16px;font-weight:750;letter-spacing:-.02em;line-height:1.35}
.ld-row .w>span{display:block;font-size:12.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ld-ok{flex:none;font-size:11px;font-weight:800;letter-spacing:0;color:#1b1608;background:linear-gradient(180deg,#f3d68f,#d9ac52);border-radius:6px;padding:0 6px;line-height:18px;white-space:nowrap}
.ld-ok{font-style:normal}.ld-ok.cl{background:var(--track);color:var(--ink2);font-weight:700}
.ld-why{display:inline-block;max-width:100%;font-size:12.5px;font-weight:650;color:var(--ink);text-decoration:underline;text-decoration-color:#b9c1ce;text-underline-offset:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;vertical-align:top}
.ld-why small{font-size:12px;font-weight:400;color:var(--ink2);margin-left:6px}
.ld-hero .ld-why{font-size:13px;color:#eef1f6;text-decoration-color:#5d6880;margin-top:7px}.ld-hero .ld-why small{color:#a3adbf}
.ld-row .c{font-size:16px;font-weight:750;color:var(--up-text);text-align:right;letter-spacing:-.02em}
.ld-row .d{font-size:13.5px;color:var(--ink2);text-align:right;line-height:1.35}
.ld-row .d small{display:block;font-size:12px;white-space:nowrap}.ld-row .d small.x{color:var(--ink);font-weight:700}
.ld-tr{position:relative;height:100%;align-self:stretch}
.ld-tr u{position:absolute;top:0;bottom:0;width:1px;background:var(--line)}
.ld-tr u.z{background:#b9c1ce}
.ld-tr .hi,.ld-tr .now{position:absolute;left:0;top:50%;border-radius:0 5px 5px 0;transition:width .45s cubic-bezier(.2,.7,.2,1)}
.ld-tr .hi{height:10px;margin-top:-5px;background:#dfe4ec}
.ld-tr .now{height:10px;margin-top:-5px;background:#2a3650}
.ld-row.ok .now{background:linear-gradient(90deg,#b98a34,#e9c26c)}
.ld-row.pre{color:var(--ink2)}.ld-row.pre .now{background:#a9b3c3}
.ld-tr .ov{position:absolute;right:-3px;top:50%;margin-top:-9px;height:18px;width:9px;background:var(--surface);transform:skewX(-18deg);box-shadow:-1px 0 0 #b9c1ce,1px 0 0 #b9c1ce}
.ld-row.glow{animation:lvg 1.8s ease-out}
@keyframes lvg{0%{background:#fbe9bd}100%{background:var(--surface)}}
.ld-lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12.5px;color:var(--ink2);border-top:1px solid var(--line);padding-top:11px}
.ld-lg span{display:inline-flex;align-items:center;gap:6px}.ld-lg i:not(.ld-ok){width:16px;height:8px;border-radius:0 4px 4px 0}

.ld-duo{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:start}
.ld-th{display:flex;gap:2px;height:12px;margin:2px 0 10px}
.ld-th i{border-radius:2px;min-width:3px;transition:width .45s}
.ld-tl{list-style:none;margin:0;padding:0;font-size:14px}
.ld-tl li{display:flex;align-items:center;gap:9px;padding:7px 0;border-top:1px solid var(--line)}
.ld-tl li:first-child{border:0}
.ld-tl i{flex:none;width:10px;height:10px;border-radius:3px}
.ld-tl span{color:var(--ink2);margin-left:auto}.ld-tl b{min-width:42px;text-align:right}
.ld-log{list-style:none;margin:0;padding:0;font-size:14px;max-height:420px;overflow:auto}
.ld-log li{position:relative;display:flex;gap:26px;padding:7px 0}
.ld-log time{color:var(--ink2);min-width:42px}
.ld-log li::before{content:"";position:absolute;left:51px;top:15px;width:7px;height:7px;border-radius:50%;background:#b9c1ce;z-index:1}
.ld-log li::after{content:"";position:absolute;left:54px;top:0;bottom:0;width:1px;background:var(--line)}
.ld-log li:first-child::after{top:15px}.ld-log li:last-child::after{bottom:calc(100% - 15px)}
.ld-log li.lead::before{background:#2a3650}
.ld-log li.ok::before{background:#d9ac52;box-shadow:0 0 0 3px #fbf0d6}
.ld-more{border:0;background:var(--sunk);border-radius:9px;padding:7px 12px;min-height:36px;font-size:13px;font-weight:650;cursor:pointer;margin-top:8px}
.ld-more:hover{background:var(--track)}

@media (max-width:760px){
.ld-hero{padding:17px 16px 14px;border-radius:18px}
.ld-top{flex-direction:column;align-items:stretch;gap:12px}.ld-sw{display:grid;grid-template-columns:1fr 1fr}.ld-now{justify-content:space-between}
.ld-main{grid-template-columns:minmax(0,1fr);gap:16px;margin-top:14px}
.ld-one .t{font-size:40px}
.ld-one .c{margin-top:6px}
.ld-g{grid-template-columns:20px minmax(0,1fr) auto 70px;column-gap:8px}
.ld-ax>div{grid-column:1/-1}.ld-ax>span{display:none}
.ld-row{min-height:76px;grid-template-rows:auto 22px;padding-bottom:6px}.ld-row .w{padding:7px 0 2px}
.ld-row .k{text-align:left;font-size:14px}
.ld-row .w b{font-size:15.5px}
.ld-row .ld-tr{grid-row:2;grid-column:1/-1}
.ld-row .c{grid-column:3;grid-row:1}.ld-row .d{grid-column:4;grid-row:1;font-size:13px}
.ld-duo{grid-template-columns:minmax(0,1fr);gap:0}
}
@media (prefers-reduced-motion:reduce){.ld-live.on i,.ld-row.glow{animation:none}.ld-tr .hi,.ld-tr .now,.ld-th i{transition:none}}
"""

JS_LIVE = r"""
(function(){
const box=document.getElementById('lv');if(!box)return;
const TC=['#2a3650','#54678a','#8496b5','#aebbd0','#cfd7e3','#e3e8ef'];
const SN={'예선':'포착','본선':'상승','준결승':'강세','결승':'급등'};
let ALL=null,VIEW='big',picked=false,IDX=null,DAY=null,cur=0,timer=null,play=null,started=false,shown='',okPrev=null,all=false;
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const getJ=async p=>{try{const r=await fetch((META.live?META.live+'/':META.base+'live/')+p,{cache:'no-cache'});if(r.ok)return await r.json();}catch(e){}return null;};
const R=()=>DAY.rule,stage=ch=>{let s=0;R().stages.forEach((x,i)=>{if(ch>=x[0])s=i+1;});return s;};
const sn=i=>{const n=R().stages[i][1];return SN[n]||n;};
const th=t=>(DAY.info[t]||['','기타'])[1];
// 확정 기준과 순위 점수 (대형 주도주는 평소 대비 거래량 x[4]도 봄)
const isOk=x=>{const r=R();return x[1]>=r.confirm_change&&x[2]>=r.confirm_dv&&(!r.confirm_rv||x[4]>=r.confirm_rv);};
const score=x=>x[1]*Math.sqrt(x[2]/1e9*x[4])*Math.min(1,x[4])**2; // 평소보다 적게 거래되면 깎음 (worker.js와 같게)
// 확정됐지만 지금은 기준 상승률 아래로 내려온 종목
const cool=(x,conf)=>conf.has(x[0])&&x[1]<R().confirm_change;
// 왜 오르는지: 뉴스 제목에 이유가 적힌 것만 (서버가 찾아 둠). 다시보기에서는 찾은 시각부터 보임
const why=(t,pre)=>{const w=(ALL.why||{})[t];return w&&w.at<=DAY.snaps[cur][0]&&/^https:/.test(w.u)?`<a class="ld-why" href="${esc(w.u)}" target="_blank" rel="noopener" title="${esc(w.h)}">${pre||''}${esc(w.k)}<small>${esc(w.p)}</small></a>`:'';};
const m0=v=>money(v).replace('.0B','B'); // 기준값은 $1B처럼 짧게
const rvt=x=>x[4]==null?'':'평소 '+(x[4]>=10?x[4].toFixed(0):x[4].toFixed(1))+'배';
const pc=v=>(v>=0?'+':'')+v.toFixed(1)+'%';
const isLive=()=>IDX&&DAY&&DAY.date===IDX.latest&&!DAY.closed&&(Date.now()-new Date(DAY.upd).getTime())<40*60e3;
function kst(hm){const m=/([+-]\d\d):(\d\d)$/.exec(DAY.upd||'');const off=m?+m[1]:-5;let [h,mi]=hm.split(':').map(Number);h=(h+9-off+24)%24;return String(h).padStart(2,'0')+':'+String(mi).padStart(2,'0');}
// 그 시각까지 확정된 종목 → 처음 확정된 시각
function confirmedAt(i){const s=new Map();for(let k=0;k<=i;k++)DAY.snaps[k][1].forEach(x=>{if(isOk(x)&&!s.has(x[0]))s.set(x[0],DAY.snaps[k][0]);});return s;}
async function start(){
  if(started)return;started=true;
  IDX=await getJ('index.json');
  if(!IDX||!IDX.dates||!IDX.dates.length){box.innerHTML='<p class="empty">아직 모은 장중 자료가 없어요. 미국 정규장(한국 시간 밤 11시 30분, 서머타임 땐 10시 30분)이 열리면 1분마다 채워져요.</p>';return;}
  await loadDay(IDX.latest);
}
function view(){DAY=VIEW==='big'?Object.assign({},ALL,ALL.big||{snaps:[]}):ALL;}
// 화면을 바꿔도 보던 시각은 그대로
function sw(v){if(v===VIEW)return;stop();const hm=DAY.snaps.length?DAY.snaps[cur][0]:'99',end=!DAY.snaps.length||cur===DAY.snaps.length-1;VIEW=v;picked=true;view();
  cur=DAY.snaps.length-1;if(!end)cur=Math.max(0,DAY.snaps.findLastIndex(x=>x[0]<=hm));okPrev=null;all=false;shell();if(DAY.snaps.length)draw();const b=box.querySelector('.ld-sw [aria-pressed=true]');if(b)b.focus();}
async function loadDay(date,keep){
  const d=await getJ(date+'.json');if(d&&d.big&&d.big_snaps)d.big.snaps=d.big_snaps; // 중계 서버는 대형주 순위를 따로 둠
  if(!d||!d.snaps||!(d.snaps.length||(d.big&&d.big.snaps.length))){if(keep&&DAY)return;shown='';box.innerHTML='<p class="empty">그날 자료를 불러오지 못했어요.</p>';return;}
  const atEnd=!DAY||cur>=DAY.snaps.length-1;ALL=d;
  if(!picked)VIEW=d.big?'big':'jump'; // 대형주를 모으기 전 날짜는 급등주를 보여 줌
  view();const last=DAY.snaps.length-1;cur=keep&&!atEnd?Math.min(cur,last):last;
  const key=d.date+'|'+IDX.latest+'|'+VIEW;if(shown!==key||!$('#ld-r')){shell();shown=key;okPrev=null;}
  if($('#ld-r')){$('#ld-r').max=last;draw();}
  clearInterval(timer);if(DAY.date===IDX.latest)timer=setInterval(tick,60e3); // 지난 날짜를 골라 보는 중에는 바꾸지 않음
}
// 장중(미 동부 평일 9:30~16:10)에는 1분마다 새 기록이 있는지 봄. 개장 전에 켜 둔 화면도 장이 열리면 오늘 것으로 넘어감
const nyOpen=()=>{const p=Object.fromEntries(new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',weekday:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date()).map(x=>[x.type,x.value])),m=+p.hour*60+ +p.minute;return !/Sat|Sun/.test(p.weekday)&&m>=570&&m<=970;};
async function tick(){
  if(document.body.dataset.tab!=='live'||document.hidden||!DAY||DAY.date!==IDX.latest||!nyOpen())return;
  const x=await getJ('index.json');if(!x||!x.latest||DAY.date!==IDX.latest)return;
  if(x.latest!==DAY.date&&(play||cur<DAY.snaps.length-1))return; // 어제 것을 돌려 보는 중이면 끝까지 본 뒤에
  if(x.latest===DAY.date&&x.upd&&x.upd===DAY.upd)return;
  const fresh=x.latest!==DAY.date;IDX=x;loadDay(x.latest,!fresh);
}
function shell(){
  const r=R(),dates=(IDX.dates||[]).slice().reverse();
  const big=VIEW==='big',sel=`<select id="ld-d" aria-label="날짜">${dates.map(x=>`<option ${x===DAY.date?'selected':''}>${x}</option>`).join('')}</select>`;
  const top=`<div class="ld-top"><div class="ld-sw" role="group" aria-label="화면 고르기"><button data-v="big" aria-pressed="${big}">대형 주도주</button><button data-v="jump" aria-pressed="${!big}">급등주</button></div><div class="ld-now"><span id="ld-st"></span><span id="ld-k"></span></div></div>`;
  const wire=()=>{box.querySelectorAll('.ld-sw button').forEach(b=>b.onclick=()=>sw(b.dataset.v));$('#ld-d').onchange=e=>{stop();loadDay(e.target.value);};};
  if(!DAY.snaps.length){box.innerHTML=`<div class="ld-hero">${top}<p class="ld-no">${big?'이 날은 대형 주도주 자료가 없어요. 대형주를 모으기 시작한 날부터 볼 수 있어요.':'이 날은 급등주 자료가 없어요.'}</p><div class="ld-ctl">${sel}</div></div>`;wire();return;}
  box.innerHTML=`<div class="ld-hero">${top}
   <div class="ld-main"><div id="ld-lead"></div><div class="ld-flow"><div id="ld-ch"></div>
   <input id="ld-r" class="ld-r" type="range" min="0" max="${DAY.snaps.length-1}" value="${cur}" aria-label="시각">
   <div class="ld-ctl"><button id="ld-play">▶ 다시보기</button>${sel}</div></div></div></div>
   <div class="card"><div class="ld-h"><h2>리더보드</h2><span>${big?'많이 오르고, 거래대금이 크고, 평소보다 많이 거래될수록 위. 평소보다 적게 거래되면 아래로':'단계가 높은 순, 같은 단계면 거래대금이 큰 순'}</span></div>
   <div class="ld-g ld-ax" id="ld-ax"></div><div id="ld-rows"></div>
   <div class="ld-lg"><span><i style="background:#2a3650"></i>지금 상승률</span><span><i style="background:#dfe4ec"></i>오늘 고가</span><span><i style="background:#d9ac52"></i>주도주 확정: ${r.confirm_change}% 이상 + 거래대금 ${m0(r.confirm_dv)} 이상${r.confirm_rv?` + 거래량 평소 ${r.confirm_rv}배 이상`:''}</span><span><i class="ld-ok cl">확정 후 밀림</i>확정됐다가 ${r.confirm_change}% 아래로 내려온 종목</span></div></div>
   <div class="ld-duo"><div class="card"><div class="ld-h"><h2>돈이 몰리는 테마</h2><span>${r.min_change}% 넘게 오른 종목의 거래대금</span></div><div id="ld-th"></div></div>
   <div class="card"><div class="ld-h"><h2>타임라인</h2><span>한국 시간</span></div><ul class="ld-log" id="ld-log"></ul><button class="ld-more" id="ld-more"></button></div></div>
   <p class="note">${big?`시가총액 ${m0(r.min_cap)} 이상, `:''}거래대금 ${money(r.min_dv)} 이상이면서 ${r.min_change}% 넘게 오른 종목을 야후파이낸스 시세로 장중 1분마다 모아요 (야후 사정에 따라 조금 늦을 수 있어요). ${big?'‘평소 N배’는 최근 3개월 평균 거래량을 그 시각까지의 보통 진도로 나눠 비교한 추정치예요. ':''}오르는 이유는 야후에 올라온 뉴스 제목에 이유가 적혀 있을 때만 보여요. 많이 오른 종목을 보여 주는 것일 뿐, <b>매수·매도 추천이 아니에요.</b> 급등주는 그만큼 급락도 커요.</p>`;
  wire();
  $('#ld-r').oninput=e=>{stop();cur=+e.target.value;draw();};
  $('#ld-more').onclick=()=>{all=!all;log();};
  $('#ld-play').onclick=()=>{if(play){stop();return;}if(cur>=DAY.snaps.length-1){cur=0;okPrev=null;}$('#ld-play').classList.add('on');$('#ld-play').textContent='❚❚ 멈춤';
    const step=Math.max(1,Math.round(DAY.snaps.length/80)); // 하루를 40초 안팎에
    play=setInterval(()=>{const end=DAY.snaps.length-1;if(cur>=end){stop();return;}cur=Math.min(end,cur+step);draw();},500);};
}
function stop(){clearInterval(play);play=null;const b=$('#ld-play');if(b){b.classList.remove('on');b.textContent='▶ 다시보기';}}
function draw(){
  const r=R(),[hm,rows]=DAY.snaps[cur],conf=confirmedAt(cur),end=DAY.snaps.length-1;
  const q=rows.filter(x=>stage(x[1])&&x[2]>=r.min_dv).sort((a,b)=>r.rank==='score'?score(b)-score(a):stage(b[1])-stage(a[1])||b[2]-a[2]),rest=rows.filter(x=>!q.includes(x));
  const lanes=q.concat(rest).slice(0,r.lanes||5),live=isLive()&&cur===end;
  $('#ld-r').value=cur;$('#ld-r').style.setProperty('--v',(end?cur/end*100:100)+'%');
  $('#ld-k').innerHTML=`<b>${kst(hm)}</b> 한국 · 미 동부 ${hm}`;
  $('#ld-st').innerHTML=live?'<span class="ld-live on"><i></i>LIVE</span>':`<span class="ld-live"><i></i>${DAY.closed&&cur===end?'장 마감':'다시보기'} · ${DAY.date.slice(5).replace('-','.')}</span>`;
  lead(lanes[0],lanes[1],conf,r);flow(lanes[0],lanes[1],conf,r);board(lanes,q,conf,r);theme(q);log();
  okPrev=new Set(conf.keys());
  box.querySelectorAll('.ld-why').forEach(x=>x.onclick=e=>e.stopPropagation()); // 기사 링크는 종목 창을 열지 않음
}
function lead(a,b,conf,r){
  if(!a){$('#ld-lead').innerHTML=`<span style="color:#a3adbf">아직 ${r.min_change}% 넘게 오른 종목이 없어요.</span>`;return;}
  const s=stage(a[1]),need=[];
  if(a[1]<r.confirm_change)need.push((r.confirm_change-a[1]).toFixed(1)+'%p 더');if(a[2]<r.confirm_dv)need.push('거래대금 '+money(r.confirm_dv-a[2])+' 더');if(r.confirm_rv&&a[4]<r.confirm_rv)need.push('거래량 평소 '+r.confirm_rv+'배 이상');
  const st=cool(a,conf)?`<span class="s">${kst(conf.get(a[0]))}에 확정된 뒤 ${r.confirm_change}% 아래로 밀림</span>`:conf.has(a[0])?`<span class="s ok">주도주 확정 · ${kst(conf.get(a[0]))}</span>`:`<span class="s">${s?sn(s-1)+' 단계 · ':''}확정까지 ${need.join(', ')}</span>`;
  let h=`<button class="ld-one" data-stock="${esc(a[0])}"><span class="r">지금 1위 · ${esc(th(a[0]))}</span><span class="t">${esc(a[0])}</span>
    <span class="c">${pc(a[1])}<em>${money(a[2])}</em></span>${st}</button>${why(a[0],'왜 오르나 · ')}`;
  if(b)h+=`<button class="ld-two" data-stock="${esc(b[0])}"><span class="l"><span>2위</span><b>${esc(b[0])}</b><em>${pc(b[1])}</em><span>${money(b[2])}</span></span></button>${why(b[0],'왜 오르나 · ')}`;
  // 돈이 평소보다 얼마나 몰렸나 (세로 선 = 평소만큼)
  const rv=[a,b].filter(x=>x&&x[4]!=null),top=Math.max(2,...rv.map(x=>Math.min(x[4],10)));
  if(rv.length)h+=`<div class="ld-rv"><div class="h">평소 대비 거래량</div>${rv.map(x=>`<div class="g"><b>${esc(x[0])}</b><span><i class="${x===a?'':'two'}" style="width:${Math.min(100,x[4]/top*100)}%"></i><u style="left:${100/top}%"></u></span><em>${rvt(x).slice(3)}</em></div>`).join('')}<div class="g f"><span><small style="left:${100/top}%">평소</small></span></div></div>`;
  $('#ld-lead').innerHTML=h;
}
// 1위·2위의 하루 흐름. 자료의 lines(장 시작부터 5분마다)를 쓰고, 없으면(예전 날짜) 순위에 있던 시각끼리 이음
const mins=hm=>{const [h,m]=hm.split(':').map(Number);return h*60+m;};
function curve(t){
  const T=DAY.snaps.map(s=>mins(s[0])),now=T[cur],L=(ALL.lines||{})[t],o=[];
  if(L){let k=0;L.forEach((c,i)=>{const m=575+i*5;if(c==null||m<T[0]||m>=now)return;while(k<T.length-1&&T[k+1]<=m)k++;o.push([k+(k<T.length-1?(m-T[k])/(T[k+1]-T[k]):0),c]);});}
  const at=DAY.snaps[cur][1].find(y=>y[0]===t);
  if(!L)for(let i=0;i<cur;i++){const x=DAY.snaps[i][1].find(y=>y[0]===t);if(x)o.push([i,x[1]]);}
  if(at)o.push([cur,at[1]]);return o;
}
function flow(a,b,conf,r){
  const el=$('#ld-ch'),rg=$('#ld-r');if(!a){el.innerHTML='';return;}
  const W=Math.max(280,el.clientWidth||600),sm=W<480,H=sm?190:236,L=34,E=sm?62:112,T=16,B=24,n=DAY.snaps.length;
  // 시각 막대가 그래프와 같은 자리에서 시작하고 끝나게 (손잡이 반지름 8px)
  rg.style.marginLeft=L-8+'px';rg.style.width=W-L-E+16+'px';
  const pa=curve(a[0]),pb=b?curve(b[0]):[],v=pa.concat(pb).map(x=>x[1]);
  const hi=Math.max(r.confirm_change*1.2,...v)*1.05,lo=Math.min(0,...v)*1.05;
  const X=i=>L+(n>1?i/(n-1):1)*(W-L-E),Y=c=>T+(hi-c)/(hi-lo)*(H-T-B);
  const path=p=>p.map((x,i)=>(i?'L':'M')+X(x[0]).toFixed(1)+' '+Y(x[1]).toFixed(1)).join('');
  const CA='#fff',CB='#72bdf2',GO='#ecc87a';
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(a[0])}${b?', '+esc(b[0]):''} 하루 상승률 흐름">`;
  // 눈금: 0%, 확정 기준(금색 점선), 위로 많이 오르면 하나 더. 글자는 그래프 왼쪽 밖
  const c0=r.confirm_change,u=hi>60?20:hi>20?10:5,up=Math.floor(hi/u)*u,tk=[0,c0];if(up>c0&&Y(c0)-Y(up)>30)tk.push(up);
  tk.forEach(g=>{const go=g===c0;if(g===0&&Y(0)-Y(c0)<14)return;s+=`<line x1="${L}" x2="${W-E}" y1="${Y(g)}" y2="${Y(g)}" stroke="${go?GO:'#fff'}" stroke-opacity="${go?.75:.12}" ${go?'stroke-dasharray="3 4"':''}/><text x="${L-8}" y="${Y(g)+4}" text-anchor="end" font-size="11.5" ${go?'font-weight="700"':''} fill="${go?GO:'#a3adbf'}">${g}%</text>`;});
  if(b)s+=`<path d="${path(pb)}" fill="none" stroke="${CB}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
  s+=`<path d="${path(pa)}" fill="none" stroke="${CA}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>`;
  // 이름표는 선 끝 오른쪽. 둘이 가까우면 위아래로 벌림
  const gap=sm?33:20,ya=Y(a[1]);let ta=ya,tb=b?Y(b[1]):0;
  if(b&&Math.abs(ta-tb)<gap){const m=(ta+tb)/2,d=ta<=tb?-1:1;ta=m+d*gap/2;tb=m-d*gap/2;}
  const ps=sm?14:4,mx=H-B-(sm?10:0);[ta,tb]=[ta,tb].map(y=>Math.max(ps+4,y));
  const over=Math.max(ta,b?tb:0)-mx;if(over>0){ta-=over;tb-=over;}
  const tag=(x,c,py,ty,w)=>{const px=X(cur),nm=`<tspan font-weight="750">${esc(x[0])}</tspan>`;
    return `<circle cx="${px}" cy="${py}" r="${w}" fill="${c}"/>`+(sm?`<text x="${px+10}" y="${ty-2}" font-size="12.5" fill="${c}">${nm}<tspan x="${px+10}" dy="15">${pc(x[1])}</tspan></text>`:`<text x="${px+12}" y="${ty+4.5}" font-size="13" fill="${c}">${nm} ${pc(x[1])}</text>`);};
  if(b)s+=tag(b,CB,Y(b[1]),tb,4);s+=tag(a,CA,ya,ta,5);
  [0,Math.round((n-1)/2),n-1].filter((x,i,l)=>l.indexOf(x)===i).forEach((i,k,l)=>{s+=`<text x="${X(i)}" y="${H-4}" text-anchor="${k===0?'start':k===l.length-1?'end':'middle'}" font-size="11.5" fill="#a3adbf">${kst(DAY.snaps[i][0])}</text>`;});
  el.innerHTML=s+'</svg>';
}
function board(lanes,q,conf,r){
  const lo=Math.max(0,r.min_change/2),top=r.stages[r.stages.length-1][0],mx=Math.min(top*2.25,Math.max(top*1.5,...lanes.map(x=>x[3]*1.04))),X=v=>Math.max(0,Math.min(1,(v-lo)/(mx-lo)))*100;
  const st=r.stages.map(x=>x[0]);
  $('#ld-ax').innerHTML=`<div>${st.map((v,i)=>`<span style="left:${X(v)}%"><b>${esc(sn(i))}</b>${v}%</span>`).join('')}</div><span>상승률</span><span>거래대금</span>`;
  const el=$('#ld-rows'),old=new Map([...el.querySelectorAll('.ld-row')].map(x=>[x.dataset.stock,x]));
  const was=new Map([...old].map(([k,x])=>[k,x.offsetTop]));
  el.querySelectorAll('.empty').forEach(x=>x.remove());
  if(!lanes.length)el.innerHTML='<p class="empty">아직 크게 오른 종목이 없어요.</p>';
  lanes.forEach((x,i)=>{
    const t=x[0],cl=cool(x,conf),ok=conf.has(t)&&!cl;let w=old.get(t);
    if(!w){w=document.createElement('div');w.dataset.stock=t;w.tabIndex=0;w.setAttribute('role','button');w.onkeydown=e=>{if(e.key==='Enter'&&e.target===w)w.click();};
      w.innerHTML='<span class="k"></span><span class="w"><b></b><span class="th"></span><span class="y"></span></span><span class="ld-tr"></span><span class="c"></span><span class="d"></span>';
      w.querySelector('.ld-tr').innerHTML=st.map(()=>'<u></u>').join('')+'<span class="hi"></span><span class="now"></span><span class="ov"></span>';}
    old.delete(t);w.className='ld-g ld-row'+(ok?' ok':'')+(q.includes(x)?'':' pre')+(w.classList.contains('glow')?' glow':'');
    w.querySelector('.k').textContent=i+1;
    w.querySelector('.w b').innerHTML=esc(t)+(ok?'<i class="ld-ok">확정</i>':cl?'<i class="ld-ok cl">확정 후 밀림</i>':'');
    w.querySelector('.th').textContent=th(t);w.querySelector('.y').innerHTML=why(t);
    w.querySelectorAll('u').forEach((u,k)=>{u.style.left=X(st[k])+'%';u.className=st[k]===r.confirm_change?'z':'';});
    w.querySelector('.hi').style.width=X(x[3])+'%';w.querySelector('.now').style.width=X(x[1])+'%';
    w.querySelector('.ov').style.display=x[1]>mx?'':'none';
    w.querySelector('.c').textContent=pc(x[1]);w.querySelector('.d').innerHTML=money(x[2])+(x[4]==null?'':`<small class="${x[4]>=(r.confirm_rv||9)?'x':''}">${rvt(x)}</small>`);
    if(el.children[i]!==w)el.insertBefore(w,el.children[i]||null);
    if(okPrev&&ok&&!okPrev.has(t)){w.classList.add('glow');setTimeout(()=>w.classList.remove('glow'),1900);}
  });
  old.forEach(x=>x.remove());
  // 순위가 바뀐 줄은 있던 자리에서 새 자리로 미끄러짐
  if(!calm)lanes.forEach(x=>{const w=[...el.children].find(y=>y.dataset.stock===x[0]),p=was.get(x[0]);if(!w||!w.animate)return;
    if(p==null){if(okPrev)w.animate([{opacity:0},{opacity:1}],{duration:350});}
    else if(p!==w.offsetTop)w.animate([{transform:`translateY(${p-w.offsetTop}px)`,zIndex:2},{transform:'none',zIndex:2}],{duration:420,easing:'cubic-bezier(.2,.7,.2,1)'});});
}
function theme(q){
  const tm={};q.forEach(x=>{tm[th(x[0])]=(tm[th(x[0])]||0)+x[2];});
  let tl=Object.entries(tm).sort((x,y)=>y[1]-x[1]);const tot=tl.reduce((s,x)=>s+x[1],0);
  if(tl.length>5){const o=tl.slice(5).reduce((s,x)=>s+x[1],0);tl=tl.slice(0,5).concat([['그 밖',o]]);}
  $('#ld-th').innerHTML=tot?`<div class="ld-th">${tl.map((x,i)=>`<i style="width:${x[1]/tot*100}%;background:${TC[i]}"></i>`).join('')}</div>
    <ul class="ld-tl">${tl.map((x,i)=>`<li><i style="background:${TC[i]}"></i>${esc(x[0])}<span>${money(x[1])}</span><b>${(x[1]/tot*100).toFixed(0)}%</b></li>`).join('')}</ul>`
    :'<p class="empty">아직 포착된 종목이 없어요.</p>';
}
// 서버 기록 문장을 화면 말로: 'QNTM 본선 진출(10%)' → 'QNTM 상승 단계, 10% 넘음'
function say(m){
  let x=/^(\S+) .*\((\d+(?:\.\d+)?)%\)$/.exec(m);
  if(x){const i=R().stages.findIndex(s=>s[0]===+x[2]);return [x[1],(i>=0?sn(i)+' 단계, ':'')+x[2]+'% 넘음',i===R().stages.length-1?'lead':'',i===R().stages.length-1&&!R().rank];} // 대형주는 확정·1위만 중요한 순간으로
  x=/^(\S+) (.*)$/.exec(m)||[m,m,''];
  if(/확정/.test(m))return [x[1],'주도주 확정','ok',true];
  if(/1등/.test(m))return [x[1],/출발/.test(m)?'첫 1위':'1위로 올라섬','lead',true];
  return [x[1],x[2],'',false];
}
function log(){
  const hm=DAY.snaps[cur][0],L=DAY.log.filter(x=>x[0]<=hm).map(x=>[x[0],...say(x[1])]).reverse(),okAt=new Set(L.filter(x=>x[3]==='ok').map(x=>x[0]+x[1])),
    key=L.filter((x,i)=>x[4]&&!(/단계/.test(x[2])&&(okAt.has(x[0]+x[1])||L.slice(i+1).some(y=>y[1]===x[1]&&y[2]===x[2])))),v=all?L:key.slice(0,8);
  $('#ld-log').innerHTML=v.map(x=>`<li class="${x[3]}"><time>${kst(x[0])}</time><span><b>${esc(x[1])}</b> ${esc(x[2])}</span></li>`).join('')||'<li style="display:block" class="empty">아직 큰 움직임이 없어요.</li>';
  const b=$('#ld-more');b.style.display=L.length>Math.min(8,key.length)?'':'none';b.textContent=all?'중요한 순간만 보기':`전체 기록 ${L.length}개 보기`;
}
let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>{if(DAY&&document.body.dataset.tab==='live'&&$('#ld-ch'))draw();},150);});
window.liveStart=start;if(document.body.dataset.tab==='live')start();
document.addEventListener('visibilitychange',()=>{if(!document.hidden)tick();});
})();
"""
