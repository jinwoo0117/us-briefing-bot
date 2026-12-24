"""'실시간 주도주' 화면 동작과 모양. 자료는 live_url(Cloudflare 중계 서버)의 날짜.json, 비어 있으면 docs/live/날짜.json.

화면을 열면 index.json 에서 날짜 목록을 받고, 그날 파일을 불러와 그림.
장중이고 맨 끝(지금)을 보고 있으면 1분마다 새로 받아 옴. 막대를 끌거나 ▶를 누르면 그날을 다시 볼 수 있음.
위에서부터: 짙은 1위 카드(하루 흐름 그래프 + 시각 막대) → 리더보드 → 테마 · 타임라인.
금색은 '주도주 확정'에만 씀. 단계 이름은 SN에서 바꿈 (예전에 쌓인 기록의 예선·본선… 도 여기서 새 이름으로 보임).
"""

CSS_LIVE = """
.ld-hero{position:relative;overflow:hidden;color:#eef1f6;border-radius:22px;padding:22px 24px 18px;margin:0 0 12px;background:radial-gradient(70% 90% at 78% 0%,#25304a 0%,rgba(37,48,74,0) 100%),linear-gradient(160deg,#151b28 0%,#0d1119 100%);box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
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
.ld-one .n{font-size:14px;color:#a3adbf;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ld-one .c{font-size:28px;font-weight:700;letter-spacing:-.03em;line-height:1.2;color:#ff8b97;margin-top:12px}
.ld-one .c em{font-style:normal;font-size:15px;font-weight:500;letter-spacing:0;color:#c5ccd9;margin-left:9px}
.ld-one .s{font-size:13px;color:#c5ccd9;margin-top:8px}
.ld-one .s.ok{color:#ecc87a;font-weight:700}
.ld-two{display:block;width:100%;border:0;border-top:1px solid rgba(255,255,255,.1);background:none;color:inherit;text-align:left;cursor:pointer;padding:12px 0 0;margin-top:16px;font-size:13px}
.ld-two .l{display:flex;gap:8px;align-items:baseline;white-space:nowrap}
.ld-two .l span{color:#a3adbf}.ld-two .l b{font-size:15px}.ld-two .l em{font-style:normal;font-weight:700;color:#ff8b97}
.ld-two .l span:last-child{margin-left:auto}
.ld-two .b{display:flex;gap:2px;height:4px;margin:10px 0 5px}
.ld-two .b i{border-radius:2px;background:#eef1f6}.ld-two .b i+i{flex:1;background:#46526b}
.ld-two .p{display:flex;justify-content:space-between;font-size:12px;color:#a3adbf}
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
.ld-g{display:grid;grid-template-columns:26px minmax(0,190px) minmax(0,1fr) 72px 66px;column-gap:14px;align-items:center}
.ld-ax{font-size:12px;color:var(--ink2);padding-bottom:5px}
.ld-ax>div{position:relative;height:36px;grid-column:3}
.ld-ax>div span{position:absolute;top:0;padding-left:6px;line-height:1.4;white-space:nowrap}
/* 첫 단계 이름은 선 왼쪽에 (다음 단계와 겹치지 않게) */
.ld-ax>div span:first-child{transform:translateX(-100%);padding:0 6px 0 0;text-align:right}
.ld-ax>div b{display:block;color:var(--ink);font-weight:650}
.ld-ax>span{text-align:right;align-self:end}
.ld-row{width:100%;border:0;border-top:1px solid var(--line);background:var(--surface);padding:0;text-align:left;cursor:pointer;height:62px;position:relative}
.ld-row:hover{background:#f9fafc}
.ld-row .k{font-size:15px;font-weight:700;color:var(--ink2);text-align:center}
.ld-row .w{min-width:0}
.ld-row .w b{display:flex;align-items:center;gap:7px;font-size:16px;font-weight:750;letter-spacing:-.02em;line-height:1.35}
.ld-row .w>span{display:block;font-size:12.5px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ld-ok{flex:none;font-size:11px;font-weight:800;letter-spacing:0;color:#1b1608;background:linear-gradient(180deg,#f3d68f,#d9ac52);border-radius:6px;padding:0 6px;line-height:18px;white-space:nowrap}
.ld-row .c{font-size:16px;font-weight:750;color:var(--up-text);text-align:right;letter-spacing:-.02em}
.ld-row .d{font-size:13.5px;color:var(--ink2);text-align:right}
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
.ld-lg span{display:inline-flex;align-items:center;gap:6px}.ld-lg i{width:16px;height:8px;border-radius:0 4px 4px 0}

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
.ld-main{grid-template-columns:minmax(0,1fr);gap:16px;margin-top:14px}
.ld-one .t{font-size:40px}
.ld-one .c{margin-top:6px}
.ld-g{grid-template-columns:20px minmax(0,1fr) auto 54px;column-gap:9px}
.ld-ax>div{grid-column:1/-1}.ld-ax>span{display:none}
.ld-row{height:76px;grid-template-rows:46px 22px}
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
const CAP=45; // 리더보드 막대의 오른쪽 끝(%). 이보다 더 오른 종목은 끊긴 표시를 붙임
let IDX=null,DAY=null,cur=0,timer=null,play=null,started=false,shown='',okPrev=null,all=false;
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const getJ=async p=>{try{const r=await fetch((META.live?META.live+'/':META.base+'live/')+p,{cache:'no-cache'});if(r.ok)return await r.json();}catch(e){}return null;};
const R=()=>DAY.rule,stage=ch=>{let s=0;R().stages.forEach((x,i)=>{if(ch>=x[0])s=i+1;});return s;};
const sn=i=>{const n=R().stages[i][1];return SN[n]||n;};
const nm=t=>(DAY.info[t]||[t])[0],th=t=>(DAY.info[t]||['','기타'])[1];
const pc=v=>(v>=0?'+':'')+v.toFixed(1)+'%';
const isLive=()=>IDX&&DAY&&DAY.date===IDX.latest&&!DAY.closed&&(Date.now()-new Date(DAY.upd).getTime())<40*60e3;
function kst(hm){const m=/([+-]\d\d):(\d\d)$/.exec(DAY.upd||'');const off=m?+m[1]:-5;let [h,mi]=hm.split(':').map(Number);h=(h+9-off+24)%24;return String(h).padStart(2,'0')+':'+String(mi).padStart(2,'0');}
// 그 시각까지 확정된 종목 → 처음 확정된 시각
function confirmedAt(i){const r=R(),s=new Map();for(let k=0;k<=i;k++)DAY.snaps[k][1].forEach(x=>{if(x[1]>=r.confirm_change&&x[2]>=r.confirm_dv&&!s.has(x[0]))s.set(x[0],DAY.snaps[k][0]);});return s;}
async function start(){
  if(started)return;started=true;
  IDX=await getJ('index.json');
  if(!IDX||!IDX.dates||!IDX.dates.length){box.innerHTML='<p class="empty">아직 모은 장중 자료가 없어요. 미국 정규장(한국 시간 밤 11시 30분, 서머타임 땐 10시 30분)이 열리면 1분마다 채워져요.</p>';return;}
  await loadDay(IDX.latest);
}
async function loadDay(date,keep){
  const d=await getJ(date+'.json');
  if(!d||!d.snaps||!d.snaps.length){if(keep&&DAY)return;shown='';box.innerHTML='<p class="empty">그날 자료를 불러오지 못했어요.</p>';return;}
  const atEnd=!DAY||cur>=DAY.snaps.length-1;DAY=d;cur=keep&&!atEnd?Math.min(cur,d.snaps.length-1):d.snaps.length-1;
  const key=d.date+'|'+IDX.latest;if(shown!==key||!$('#ld-r')){shell();shown=key;okPrev=null;}
  $('#ld-r').max=d.snaps.length-1;draw();
  clearInterval(timer);if(isLive())timer=setInterval(async()=>{if(document.body.dataset.tab!=='live'||document.hidden)return;IDX=await getJ('index.json')||IDX;loadDay(IDX.latest,true);},60e3);
}
function shell(){
  const r=R(),dates=(IDX.dates||[]).slice().reverse();
  box.innerHTML=`<div class="ld-hero"><div class="ld-top"><span id="ld-st"></span><span id="ld-k"></span></div>
   <div class="ld-main"><div id="ld-lead"></div><div class="ld-flow"><div id="ld-ch"></div>
   <input id="ld-r" class="ld-r" type="range" min="0" max="${DAY.snaps.length-1}" value="${cur}" aria-label="시각">
   <div class="ld-ctl"><button id="ld-play">▶ 다시보기</button><select id="ld-d" aria-label="날짜">${dates.map(x=>`<option ${x===DAY.date?'selected':''}>${x}</option>`).join('')}</select></div></div></div></div>
   <div class="card"><div class="ld-h"><h2>리더보드</h2><span>단계가 높은 순, 같은 단계면 거래대금이 큰 순</span></div>
   <div class="ld-g ld-ax" id="ld-ax"></div><div id="ld-rows"></div>
   <div class="ld-lg"><span><i style="background:#2a3650"></i>지금 상승률</span><span><i style="background:#dfe4ec"></i>오늘 고가</span><span><i style="background:#d9ac52"></i>주도주 확정: ${r.confirm_change}% 이상 + 거래대금 ${money(r.confirm_dv)} 이상</span></div></div>
   <div class="ld-duo"><div class="card"><div class="ld-h"><h2>돈이 몰리는 테마</h2><span>${r.min_change}% 넘게 오른 종목의 거래대금</span></div><div id="ld-th"></div></div>
   <div class="card"><div class="ld-h"><h2>타임라인</h2><span>미 동부 시간</span></div><ul class="ld-log" id="ld-log"></ul><button class="ld-more" id="ld-more"></button></div></div>
   <p class="note">거래대금 ${money(r.min_dv)} 이상이면서 ${r.min_change}% 넘게 오른 종목을 야후파이낸스 시세로 장중 1분마다 모아요 (야후 사정에 따라 조금 늦을 수 있어요). 많이 오른 종목을 보여 주는 것일 뿐, <b>매수·매도 추천이 아니에요.</b> 급등주는 그만큼 급락도 커요.</p>`;
  $('#ld-d').onchange=e=>{stop();loadDay(e.target.value);};
  $('#ld-r').oninput=e=>{stop();cur=+e.target.value;draw();};
  $('#ld-more').onclick=()=>{all=!all;log();};
  $('#ld-play').onclick=()=>{if(play){stop();return;}if(cur>=DAY.snaps.length-1){cur=0;okPrev=null;}$('#ld-play').classList.add('on');$('#ld-play').textContent='❚❚ 멈춤';
    const step=Math.max(1,Math.round(DAY.snaps.length/80)); // 하루를 40초 안팎에
    play=setInterval(()=>{const end=DAY.snaps.length-1;if(cur>=end){stop();return;}cur=Math.min(end,cur+step);draw();},500);};
}
function stop(){clearInterval(play);play=null;const b=$('#ld-play');if(b){b.classList.remove('on');b.textContent='▶ 다시보기';}}
function draw(){
  const r=R(),[hm,rows]=DAY.snaps[cur],conf=confirmedAt(cur),end=DAY.snaps.length-1;
  const q=rows.filter(x=>stage(x[1])&&x[2]>=r.min_dv).sort((a,b)=>stage(b[1])-stage(a[1])||b[2]-a[2]),rest=rows.filter(x=>!q.includes(x));
  const lanes=q.concat(rest).slice(0,r.lanes||5),live=isLive()&&cur===end;
  $('#ld-r').value=cur;$('#ld-r').style.setProperty('--v',(end?cur/end*100:100)+'%');
  $('#ld-k').innerHTML=`<b>${hm}</b> 미 동부 · 한국 ${kst(hm)}`;
  $('#ld-st').innerHTML=live?'<span class="ld-live on"><i></i>LIVE</span>':`<span class="ld-live"><i></i>${DAY.closed&&cur===end?'장 마감':'다시보기'} · ${DAY.date.slice(5).replace('-','.')}</span>`;
  lead(lanes[0],lanes[1],conf,r);flow(lanes[0],lanes[1],conf,r);board(lanes,q,conf,r);theme(q);log();
  okPrev=new Set(conf.keys());
}
function lead(a,b,conf,r){
  if(!a){$('#ld-lead').innerHTML='<span style="color:#a3adbf">아직 크게 오른 종목이 없어요.</span>';return;}
  const s=stage(a[1]),need=[];
  if(a[1]<r.confirm_change)need.push((r.confirm_change-a[1]).toFixed(1)+'%p');if(a[2]<r.confirm_dv)need.push('거래대금 '+money(r.confirm_dv-a[2]));
  const st=conf.has(a[0])?`<span class="s ok">주도주 확정 · ${conf.get(a[0])}</span>`:`<span class="s">${s?sn(s-1)+' 단계 · ':''}확정까지 ${need.join(', ')} 더</span>`;
  let h=`<button class="ld-one" data-stock="${esc(a[0])}"><span class="r">지금 1위 · ${esc(th(a[0]))}</span><span class="t">${esc(a[0])}</span><span class="n">${esc(nm(a[0]))}</span>
    <span class="c">${pc(a[1])}<em>${money(a[2])}</em></span>${st}</button>`;
  if(b){const sh=a[2]/(a[2]+b[2])*100;
    h+=`<button class="ld-two" data-stock="${esc(b[0])}"><span class="l"><span>2위</span><b>${esc(b[0])}</b><em>${pc(b[1])}</em><span>${money(b[2])}</span></span>
     <span class="b"><i style="width:${sh}%"></i><i></i></span><span class="p"><span>${esc(a[0])} ${sh.toFixed(0)}%</span><span>거래대금 비교</span><span>${(100-sh).toFixed(0)}% ${esc(b[0])}</span></span></button>`;}
  $('#ld-lead').innerHTML=h;
}
// 1위·2위의 하루 흐름
function flow(a,b,conf,r){
  const el=$('#ld-ch');if(!a){el.innerHTML='';return;}
  const W=Math.max(280,el.clientWidth||600),H=W<480?170:226,P=8,T=22,B=22,n=DAY.snaps.length;
  const pts=t=>{const o=[];for(let i=0;i<=cur;i++){const x=DAY.snaps[i][1].find(y=>y[0]===t);o.push(x?x[1]:null);}return o;};
  const pa=pts(a[0]),pb=b?pts(b[0]):[],v=pa.concat(pb).filter(x=>x!=null);
  const hi=Math.max(r.confirm_change*1.25,...v)*1.04,lo=Math.min(0,...v);
  const X=i=>P+(n>1?i/(n-1):1)*(W-2*P),Y=c=>T+(hi-c)/(hi-lo)*(H-T-B);
  const path=p=>{let s='',on=false;p.forEach((c,i)=>{if(c==null){on=false;return;}s+=(on?'L':'M')+X(i).toFixed(1)+' '+Y(c).toFixed(1);on=true;});return s;};
  const ok=conf.has(a[0]),col=ok?'#ecc87a':'#eef1f6',f=pa.findIndex(x=>x!=null);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(a[0])}${b?', '+esc(b[0]):''} 하루 상승률 흐름"><defs><linearGradient id="lvf" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${col}" stop-opacity=".26"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></linearGradient></defs>`;
  const big=hi>60?Math.round(hi/20)*10:0; // 100% 넘게 오른 날은 아래 눈금이 겹치니 가운데 하나로
  (big?[big,null,r.confirm_change]:[0,r.confirm_change/2,r.confirm_change]).forEach((g,i)=>{if(g==null)return;s+=`<line x1="${P}" x2="${W-P}" y1="${Y(g)}" y2="${Y(g)}" stroke="#fff" stroke-opacity="${i===2?.3:.1}" ${i===2?'stroke-dasharray="3 4"':''}/><text x="${P}" y="${Y(g)-5}" font-size="11.5" fill="#a3adbf">${g}%</text>`;});
  if(b)s+=`<path d="${path(pb)}" fill="none" stroke="#7485a5" stroke-width="1.8" stroke-linejoin="round"/>`;
  if(pa.slice(f).every(x=>x!=null)&&cur>f)s+=`<path d="${path(pa)}L${X(cur)} ${Y(lo)}L${X(f)} ${Y(lo)}Z" fill="url(#lvf)"/>`;
  s+=`<path d="${path(pa)}" fill="none" stroke="${col}" stroke-width="2.4" stroke-linejoin="round"/>`;
  const tag=(x,c,up,big)=>{const px=X(cur),py=Y(x[1]),rt=px>W*.7;
    return `<circle cx="${px}" cy="${py}" r="${big?4.5:3.5}" fill="${c}"/><text x="${px+(rt?-9:9)}" y="${py+(up?-9:18)}" text-anchor="${rt?'end':'start'}" font-size="${big?13:12}" font-weight="700" fill="${c}" stroke="#141a27" stroke-width="3" paint-order="stroke">${esc(x[0])}</text>`;};
  const up=!b||a[1]>=b[1];if(b)s+=tag(b,'#a9b7d0',!up,false);s+=tag(a,col,up,true);
  [0,Math.round((n-1)/2),n-1].filter((x,i,l)=>l.indexOf(x)===i).forEach((i,k,l)=>{s+=`<text x="${X(i)}" y="${H-3}" text-anchor="${k===0?'start':k===l.length-1?'end':'middle'}" font-size="11.5" fill="#a3adbf">${DAY.snaps[i][0]}</text>`;});
  el.innerHTML=s+'</svg>';
}
function board(lanes,q,conf,r){
  const lo=Math.max(0,r.min_change/2),mx=Math.min(CAP,Math.max(30,...lanes.map(x=>x[3]*1.04))),X=v=>Math.max(0,Math.min(1,(v-lo)/(mx-lo)))*100;
  const st=r.stages.map(x=>x[0]);
  $('#ld-ax').innerHTML=`<div>${st.map((v,i)=>`<span style="left:${X(v)}%"><b>${esc(sn(i))}</b>${v}%</span>`).join('')}</div><span>상승률</span><span>거래대금</span>`;
  const el=$('#ld-rows'),old=new Map([...el.querySelectorAll('.ld-row')].map(x=>[x.dataset.stock,x]));
  const was=new Map([...old].map(([k,x])=>[k,x.offsetTop]));
  el.querySelectorAll('.empty').forEach(x=>x.remove());
  if(!lanes.length)el.innerHTML='<p class="empty">아직 크게 오른 종목이 없어요.</p>';
  lanes.forEach((x,i)=>{
    const t=x[0],ok=conf.has(t);let w=old.get(t);
    if(!w){w=document.createElement('button');w.dataset.stock=t;
      w.innerHTML='<span class="k"></span><span class="w"><b></b><span></span></span><span class="ld-tr"></span><span class="c"></span><span class="d"></span>';
      w.querySelector('.ld-tr').innerHTML=st.map(()=>'<u></u>').join('')+'<span class="hi"></span><span class="now"></span><span class="ov"></span>';}
    old.delete(t);w.className='ld-g ld-row'+(ok?' ok':'')+(q.includes(x)?'':' pre')+(w.classList.contains('glow')?' glow':'');
    w.querySelector('.k').textContent=i+1;
    w.querySelector('.w b').innerHTML=esc(t)+(ok?'<i class="ld-ok" style="font-style:normal">확정</i>':'');
    w.querySelector('.w>span').textContent=th(t)+' · '+nm(t);
    w.querySelectorAll('u').forEach((u,k)=>{u.style.left=X(st[k])+'%';u.className=st[k]===r.confirm_change?'z':'';});
    w.querySelector('.hi').style.width=X(x[3])+'%';w.querySelector('.now').style.width=X(x[1])+'%';
    w.querySelector('.ov').style.display=x[1]>mx?'':'none';
    w.querySelector('.c').textContent=pc(x[1]);w.querySelector('.d').textContent=money(x[2]);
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
  if(x){const i=R().stages.findIndex(s=>s[0]===+x[2]);return [x[1],(i>=0?sn(i)+' 단계, ':'')+x[2]+'% 넘음',i===R().stages.length-1?'lead':'',i===R().stages.length-1];}
  x=/^(\S+) (.*)$/.exec(m)||[m,m,''];
  if(/확정/.test(m))return [x[1],'주도주 확정','ok',true];
  if(/1등/.test(m))return [x[1],/출발/.test(m)?'첫 1위':'1위로 올라섬','lead',true];
  return [x[1],x[2],'',false];
}
function log(){
  const hm=DAY.snaps[cur][0],L=DAY.log.filter(x=>x[0]<=hm).map(x=>[x[0],...say(x[1])]).reverse(),okAt=new Set(L.filter(x=>x[3]==='ok').map(x=>x[0]+x[1])),
    key=L.filter((x,i)=>x[4]&&!(/단계/.test(x[2])&&(okAt.has(x[0]+x[1])||L.slice(i+1).some(y=>y[1]===x[1]&&y[2]===x[2])))),v=all?L:key.slice(0,8);
  $('#ld-log').innerHTML=v.map(x=>`<li class="${x[3]}"><time>${x[0]}</time><span><b>${esc(x[1])}</b> ${esc(x[2])}</span></li>`).join('')||'<li style="display:block" class="empty">아직 큰 움직임이 없어요.</li>';
  const b=$('#ld-more');b.style.display=L.length>Math.min(8,key.length)?'':'none';b.textContent=all?'중요한 순간만 보기':`전체 기록 ${L.length}개 보기`;
}
let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>{if(DAY&&document.body.dataset.tab==='live'&&$('#ld-ch'))draw();},150);});
window.liveStart=start;if(document.body.dataset.tab==='live')start();
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&document.body.dataset.tab==='live'&&isLive())loadDay(IDX.latest,true);});
})();
"""
