"""'실시간 주도주' 화면 동작과 모양. 자료는 docs/live/날짜.json (briefing/live.py가 장중 10분마다 만듦).

화면을 열면 live/index.json 에서 날짜 목록을 받고, 그날 파일을 불러와 그림.
장중이고 맨 끝(지금)을 보고 있으면 1분마다 새로 받아 옴. 막대를 끌거나 ▶를 누르면 그날을 다시 볼 수 있음.
"""

CSS_LIVE = """
.lv-head{display:flex;align-items:flex-end;justify-content:space-between;gap:10px;flex-wrap:wrap}
.lv-head h2{margin:0}
.lv-rule{font-size:12.5px;color:var(--ink2);margin-top:2px}
.lv-clock{text-align:right;line-height:1.15}
.lv-clock b{font-size:30px;font-weight:800;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.lv-clock span{display:block;font-size:12px;color:var(--ink2)}
.lv-live{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:700;color:var(--up-text)}
.lv-live i{width:7px;height:7px;border-radius:50%;background:var(--up);animation:lvb 1.4s infinite}
.lv-live.off{color:var(--ink2)}.lv-live.off i{background:var(--zero);animation:none}
@keyframes lvb{50%{opacity:.25}}
.lv-ctl{display:flex;min-width:0;align-items:center;gap:8px;margin:12px 0 2px}
.lv-ctl input[type=range]{flex:1;min-width:0;accent-color:var(--accent)}
.lv-ctl select,.lv-ctl button{white-space:nowrap;font:inherit;font-size:13px;border:1px solid var(--line);background:var(--surface);border-radius:9px;padding:5px 9px;cursor:pointer}
.lv-ctl button.on{background:var(--accent-soft);color:var(--accent);border-color:transparent;font-weight:700}
.lv-vs{display:grid;grid-template-columns:1fr auto 1fr;gap:8px;align-items:stretch}
.lv-vs .vs{align-self:center;font-size:12px;color:var(--ink2);font-weight:700}
.lv-p{background:var(--sunk);border-radius:14px;padding:11px 12px;min-width:0;cursor:pointer}
.lv-p.r{text-align:right}
.lv-p .lv-rk{font-size:11.5px;color:var(--ink2)}
.lv-p .lv-tk{font-size:19px;font-weight:800;letter-spacing:-.02em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lv-p .lv-nm{font-size:12px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lv-p .lv-ch{font-size:17px;font-weight:800;color:var(--up-text);font-variant-numeric:tabular-nums}
.lv-p .lv-dv{font-size:12px;color:var(--ink2);margin-left:4px;font-weight:500}
.lv-badge{display:inline-block;font-size:11px;font-weight:700;border-radius:6px;padding:1px 7px;margin-top:5px;background:var(--track);color:var(--ink2)}
.lv-badge.win{background:var(--ink);color:#fff}
.lv-prog{height:6px;border-radius:3px;background:var(--track);margin-top:7px;overflow:hidden}
.lv-prog i{display:block;height:100%;background:var(--up);border-radius:3px}
.lv-p.r .lv-prog i{margin-left:auto}
.lv-share{display:flex;height:8px;border-radius:4px;overflow:hidden;margin:10px 0 3px;background:var(--track)}
.lv-share i{display:block;height:100%}
.lv-share-l{display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink2)}
.lv-th{display:flex;height:10px;border-radius:5px;overflow:hidden;background:var(--track);margin:6px 0}
.lv-th i{display:block;height:100%}
.lv-thl{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12.5px}
.lv-thl span{display:inline-flex;align-items:center;gap:5px}
.lv-thl i{width:9px;height:9px;border-radius:2px;display:inline-block}
.lv-race{width:100%;height:auto;display:block;margin-top:6px}
.lv-race .ln{cursor:pointer}
.lv-race text{font-family:inherit}
.lv-log{list-style:none;margin:0;padding:0}
.lv-log li{display:flex;gap:10px;font-size:13.5px;padding:5px 0;border-bottom:1px solid var(--line)}
.lv-log li:last-child{border:0}
.lv-log time{color:var(--ink2);font-variant-numeric:tabular-nums;min-width:42px}
.lv-log li.big b{color:var(--up-text)}
"""

JS_LIVE = r"""
(function(){
const box=document.getElementById('lv');if(!box)return;
const TC=['#e8b04b','#7cc3a6','#b9a3e3','#f08c8c','#8fb5e8','#c9c9c9'];
let IDX=null,DAY=null,cur=0,timer=null,play=null,started=false;
const getJ=async p=>{try{const r=await fetch((META.live?META.live+'/':META.base+'live/')+p,{cache:'no-cache'});if(r.ok)return await r.json();}catch(e){}return null;};
const R=()=>DAY.rule,stage=ch=>{let s=0;R().stages.forEach((x,i)=>{if(ch>=x[0])s=i+1;});return s;};
const nm=t=>(DAY.info[t]||[t])[0],th=t=>(DAY.info[t]||['','기타'])[1];
const isLive=()=>IDX&&DAY&&DAY.date===IDX.latest&&!DAY.closed&&(Date.now()-new Date(DAY.upd).getTime())<40*60e3;
function kst(hm){const m=/([+-]\d\d):(\d\d)$/.exec(DAY.upd||'');const off=m?+m[1]:-5;let [h,mi]=hm.split(':').map(Number);h=(h+9-off+24)%24;return String(h).padStart(2,'0')+':'+String(mi).padStart(2,'0');}
function confirmedAt(i){const r=R(),s=new Set();for(let k=0;k<=i;k++)DAY.snaps[k][1].forEach(x=>{if(x[1]>=r.confirm_change&&x[2]>=r.confirm_dv)s.add(x[0]);});return s;}
async function start(){
  if(started)return;started=true;
  IDX=await getJ('index.json');
  if(!IDX||!IDX.dates||!IDX.dates.length){box.innerHTML='<p class="empty">아직 모은 장중 자료가 없어요. 미국 정규장(한국 시간 밤 11시 30분, 서머타임 땐 10시 30분)이 열리면 1분마다 채워져요.</p>';return;}
  await loadDay(IDX.latest);
}
async function loadDay(date,keep){
  const d=await getJ(date+'.json');if(!d||!d.snaps||!d.snaps.length){box.innerHTML='<p class="empty">그날 자료를 불러오지 못했어요.</p>';return;}
  const atEnd=!DAY||cur>=DAY.snaps.length-1;DAY=d;cur=keep&&!atEnd?Math.min(cur,d.snaps.length-1):d.snaps.length-1;
  shell();draw();
  clearInterval(timer);if(isLive())timer=setInterval(async()=>{if(document.body.dataset.tab!=='live'||document.hidden)return;IDX=await getJ('index.json')||IDX;loadDay(IDX.latest,true);},60e3);
}
function shell(){
  const r=R(),st=r.stages.map(x=>x[1]+' '+x[0]+'%').join(' → ');
  const dates=(IDX.dates||[]).slice().reverse();
  box.innerHTML=`<div class="card"><div class="lv-head"><div><h2>실시간 주도주</h2><div class="lv-rule">돈의 흐름 중계 · 거래대금 ${money(r.min_dv)}+, ${r.min_change}%부터 입장 · 확정 = ${r.confirm_change}% + ${money(r.confirm_dv)}</div>
   <div class="lv-rule">${esc(st)}</div></div><div class="lv-clock"><span id="lv-st"></span><b id="lv-t"></b><span id="lv-k"></span></div></div>
   <div class="lv-ctl"><select id="lv-d" aria-label="날짜">${dates.map(x=>`<option ${x===DAY.date?'selected':''}>${x}</option>`).join('')}</select>
   <button id="lv-play" aria-label="다시보기">▶ 다시보기</button><input id="lv-r" type="range" min="0" max="${DAY.snaps.length-1}" value="${cur}" aria-label="시각"></div>
   <div id="lv-vs"></div></div>
   <div class="card"><h2 style="font-size:15px">지금 돈이 가는 테마 <span class="mini" style="font-weight:400;color:var(--ink2)">입장한 종목의 거래대금 기준</span></h2><div id="lv-th"></div></div>
   <div class="card"><h2 style="font-size:15px">경기장 <span class="mini" style="font-weight:400;color:var(--ink2)">가로 = 지금 상승률 · 빈 동그라미 = 오늘 고가 · 순위 = 높은 단계, 같으면 거래대금 큰 순</span></h2><div id="lv-race"></div></div>
   <div class="card"><h2 style="font-size:15px">경기 기록</h2><ul class="lv-log" id="lv-log"></ul>
   <p class="note">야후파이낸스 시세로 장중 1분마다 모아요 (야후 사정에 따라 조금 늦을 수 있어요). 화면은 열어 두면 1분마다 새로 받아요. 많이 오른 종목을 보여 주는 것일 뿐, <b>매수·매도 추천이 아니에요.</b> 급등주는 그만큼 급락도 커요.</p></div>`;
  $('#lv-d').onchange=e=>{stop();loadDay(e.target.value);};
  $('#lv-r').oninput=e=>{stop();cur=+e.target.value;draw();};
  $('#lv-play').onclick=()=>{if(play){stop();return;}if(cur>=DAY.snaps.length-1)cur=0;$('#lv-play').classList.add('on');$('#lv-play').textContent='❚❚ 멈춤';
    play=setInterval(()=>{if(cur>=DAY.snaps.length-1){stop();return;}cur++;$('#lv-r').value=cur;draw();},450);};
}
function stop(){clearInterval(play);play=null;const b=$('#lv-play');if(b){b.classList.remove('on');b.textContent='▶ 다시보기';}}
function draw(){
  const r=R(),[hm,rows]=DAY.snaps[cur],conf=confirmedAt(cur);
  const q=rows.filter(x=>stage(x[1])&&x[2]>=r.min_dv).sort((a,b)=>stage(b[1])-stage(a[1])||b[2]-a[2]),rest=rows.filter(x=>!q.includes(x));
  const lanes=q.concat(rest).slice(0,r.lanes||5);
  const live=isLive()&&cur===DAY.snaps.length-1;
  $('#lv-t').textContent=hm;$('#lv-k').textContent='미 동부 · 한국 '+kst(hm);
  $('#lv-st').innerHTML=live?'<span class="lv-live"><i></i>장중 실시간</span>':`<span class="lv-live off"><i></i>${DAY.closed&&cur===DAY.snaps.length-1?'장 마감':'다시보기'} · ${DAY.date.slice(5).replace('-','.')}</span>`;
  // 1등 vs 2등
  const card=(x,i)=>{if(!x)return `<div class="lv-p${i?' r':''}"><div class="lv-rk">${i+1}등</div><div class="lv-nm">아직 없음</div></div>`;
    const s=stage(x[1]),ok=conf.has(x[0]),w=Math.min(100,Math.max(0,x[1]/r.confirm_change*100));
    return `<div class="lv-p${i?' r':''}" data-stock="${esc(x[0])}"><div class="lv-rk">${i+1}등 · ${esc(th(x[0]))}</div><div class="lv-tk">${esc(x[0])}</div><div class="lv-nm">${esc(nm(x[0]))}</div>
     <div><span class="lv-ch">+${x[1].toFixed(1)}%</span><span class="lv-dv">${money(x[2])}</span></div>
     <span class="lv-badge${ok?' win':''}">${ok?'주도주 확정':s?r.stages[s-1][1]:'입장 전'}</span><div class="lv-prog"><i style="width:${w}%"></i></div></div>`;};
  const a=lanes[0],b=lanes[1],sh=a&&b?a[2]/(a[2]+b[2])*100:100;
  $('#lv-vs').innerHTML=`<div class="lv-vs">${card(a,0)}<div class="vs">VS</div>${card(b,1)}</div>`+(a&&b?
    `<div class="lv-share"><i style="width:${sh}%;background:var(--ink)"></i><i style="flex:1;background:var(--zero)"></i></div>
     <div class="lv-share-l"><span>${esc(a[0])} ${sh.toFixed(0)}%</span><span>돈쏠림 (누적 거래대금)</span><span>${(100-sh).toFixed(0)}% ${esc(b[0])}</span></div>`:'');
  // 테마
  const tm={};q.forEach(x=>{tm[th(x[0])]=(tm[th(x[0])]||0)+x[2];});
  let tl=Object.entries(tm).sort((x,y)=>y[1]-x[1]);const tot=tl.reduce((s,x)=>s+x[1],0);
  if(tl.length>5){const o=tl.slice(5).reduce((s,x)=>s+x[1],0);tl=tl.slice(0,5).concat([['그 밖',o]]);}
  $('#lv-th').innerHTML=tot?`<div class="lv-th">${tl.map((x,i)=>`<i style="width:${x[1]/tot*100}%;background:${TC[i%TC.length]}"></i>`).join('')}</div>
    <div class="lv-thl">${tl.map((x,i)=>`<span><i style="background:${TC[i%TC.length]}"></i>${esc(x[0])} <b>${(x[1]/tot*100).toFixed(0)}%</b></span>`).join('')}</div>`
    :'<p class="empty">아직 입장한 종목이 없어요.</p>';
  // 경기장
  const W=Math.max(340,Math.min(900,($('#lv-race').clientWidth||640))),L=30,RR=W-8,top=24,lh=54,H=top+lanes.length*lh+14,lo=Math.max(0,r.min_change/2);
  const mx=Math.max(30,...lanes.map(x=>x[3]+2)),X=v=>L+(Math.min(Math.max(v,lo),mx)-lo)/(mx-lo)*(RR-L);
  let s=`<svg class="lv-race" viewBox="0 0 ${W} ${H}" role="img" aria-label="상승률 경주 그래프"><defs><linearGradient id="lvg" x1="0" x2="1"><stop offset="0" stop-color="#f3c96b" stop-opacity=".05"/><stop offset="1" stop-color="#f0b23a" stop-opacity=".85"/></linearGradient></defs>`;
  const bounds=[lo].concat(r.stages.map(x=>x[0]),[mx]);
  for(let i=0;i<bounds.length-1;i++){const x0=X(bounds[i]),x1=X(bounds[i+1]);
    s+=`<rect x="${x0}" y="${top-6}" width="${x1-x0}" height="${H-top}" fill="${i%2?'#f6f7f9':'#ffffff'}"/>`;
    if(x1-x0>26)s+=`<text x="${(x0+x1)/2}" y="13" text-anchor="middle" font-size="11" fill="#5b6576">${i?esc(r.stages[i-1][1]):'입장 전'}</text>`;
    if(i)s+=`<line x1="${x0}" x2="${x0}" y1="${top-6}" y2="${H}" stroke="#dfe3ea" stroke-dasharray="3 3"/><text x="${x0}" y="${H}" dy="-2" dx="3" font-size="9.5" fill="#98a1b0">${bounds[i]}%</text>`;}
  if(DAY.rule.confirm_change){const xc=X(r.confirm_change);s+=`<line x1="${xc}" x2="${xc}" y1="${top-6}" y2="${H}" stroke="#141a24" stroke-width="1.5"/>`;}
  lanes.forEach((x,i)=>{const y=top+i*lh+18,xc=X(x[1]),xh=X(x[3]),okq=q.includes(x),ok=conf.has(x[0]);
    s+=`<g class="ln" data-stock="${esc(x[0])}" opacity="${okq?1:.45}"><text x="6" y="${y+4}" font-size="12" font-weight="700" fill="#5b6576">${String(i+1).padStart(2,'0')}</text>`;
    s+=`<rect x="${L}" y="${y-5}" width="${Math.max(0,xc-L)}" height="10" rx="5" fill="url(#lvg)"/>`;
    if(xh>xc+3)s+=`<circle cx="${xh}" cy="${y}" r="5" fill="#fff" stroke="#5b6576" stroke-width="1.3"/>`;
    s+=`<circle cx="${xc}" cy="${y}" r="6.5" fill="${ok?'#141a24':'#f0b23a'}" stroke="#fff" stroke-width="2"/>`;
    const lab=`${x[0]}  +${x[1].toFixed(1)}%  ${money(x[2])}`,tw=lab.length*6.6+16,lx=Math.min(Math.max(xc-tw/2,L),RR-tw);
    s+=`<rect x="${lx}" y="${y+10}" width="${tw}" height="19" rx="9.5" fill="#fff" stroke="${ok?'#141a24':'#dfe3ea'}"/>`;
    s+=`<text x="${lx+tw/2}" y="${y+23.5}" text-anchor="middle" font-size="11"><tspan font-weight="700">${esc(x[0])}</tspan><tspan fill="#c81e36"> +${x[1].toFixed(1)}%</tspan><tspan fill="#5b6576"> ${money(x[2])}</tspan></text></g>`;});
  $('#lv-race').innerHTML=lanes.length?s+'</svg>':'<p class="empty">아직 크게 오른 종목이 없어요.</p>';
  // 경기 기록
  const lg=DAY.log.filter(x=>x[0]<=hm).slice().reverse().slice(0,12);
  $('#lv-log').innerHTML=lg.map(x=>`<li class="${/확정|역전/.test(x[1])?'big':''}"><time>${x[0]}</time><span>${esc(x[1]).replace(/^(\S+)/,'<b>$1</b>')}</span></li>`).join('')||'<li><span class="empty">아직 기록이 없어요.</span></li>';
}
window.liveStart=start;if(document.body.dataset.tab==='live')start();
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&document.body.dataset.tab==='live'&&isLive())loadDay(IDX.latest,true);});
})();
"""
