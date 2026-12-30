"""대시보드 화면 동작 (탭, 히트맵, 종목발굴, 옵션 검색, 뉴스·공시 필터, 용어사전)."""

JS = r"""
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const J=id=>JSON.parse(document.getElementById(id).textContent);
const GL=J('gl-data'),UNI=J('uni-data'),SCR=J('scr-data'),OPT=J('opt-data'),NEWS=J('news-data'),TH=J('th-data'),IX=J('ix-data'),FILS=J('fil-data'),FORMS=J('forms-data'),EV=J('ev-data'),STK=J('stk-data'),META=J('meta-data');
const FIL=Object.values(FILS).flat();
const OPTIDX=[...new Set([...J('optidx-data'),...Object.keys(OPT)])],CG=J('cg-data'),FX=J('fx-data');
const FAILMSG='수집 실패: 자료를 가져오지 못했어요. 다음 실행 때 다시 받아요.',noneOr=(msg,...secs)=>secs.some(s=>META.failed.includes(s))?FAILMSG:msg;
const hasOpt=t=>OPTIDX.includes(t);
async function getOpt(t){if(OPT[t])return OPT[t];try{const r=await fetch(META.base+'options/'+t+'.json',{cache:'no-cache'});if(r.ok){OPT[t]=await r.json();return OPT[t];}}catch(e){}return null;}
const byId=Object.fromEntries(GL.map(g=>[g.id,g])),glByName=Object.fromEntries(GL.map(g=>[g.t,g.id]));
const U=Object.fromEntries(UNI.map(r=>[r.t,r]));
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=(v,d=2)=>v==null||isNaN(v)?'-':Number(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const money=v=>{if(v==null||isNaN(v))return '-';const a=Math.abs(v),s=v<0?'-':'';return s+(a>=1e12?'$'+(a/1e12).toFixed(2)+'T':a>=1e9?'$'+(a/1e9).toFixed(1)+'B':a>=1e7?'$'+(a/1e6).toFixed(0)+'M':'$'+Math.round(a).toLocaleString());};
function pill(p,d=2){if(p==null)return '<span class="pill flat">-</span>';const c=p>0.005?'up':p<-0.005?'down':'flat';
  return `<span class="pill ${c}">${c==='up'?'▲':c==='down'?'▼':''}${Math.abs(p).toFixed(d)}%</span>`;}
const term=(label,name)=>glByName[name||label]?`<button class="tm" data-id="${glByName[name||label]}">${esc(label)}</button>`:esc(label);

// ── 탭 ──
function openTab(name,push){
  if(META.alias&&META.alias[name])name=META.alias[name];
  if(!$('#p-'+name))name='market';
  $$('.tab').forEach(b=>b.setAttribute('aria-selected',b.dataset.group.split(' ').includes(name)));
  $$('.stab').forEach(b=>b.setAttribute('aria-selected',b.dataset.tab===name));
  $$('.subnav').forEach(n=>n.hidden=name==='market'||!n.dataset.sub.split(' ').includes(name));
  $$('.panel').forEach(p=>p.classList.toggle('on',p.id==='p-'+name));
  if(push&&location.hash!=='#'+name)history.pushState(null,'','#'+name);
  document.body.dataset.tab=name;if(push)scrollTo({top:0});
  if(name==='market'){drawMini();drawIx();}
  if(name==='heatmap')drawHeat();
  if(name==='live'&&window.liveStart)liveStart();
  if(name==='chain'&&window.chainStart)chainStart();
  if(name==='etf'&&window.etfStart)etfStart();
  if(name==='mix'&&window.mixStart)mixStart();
  if(name==='dividend'&&window.divStart)divStart();
  if(name==='portfolio'&&window.renderCorr)renderCorr();
}
// 통합 검색
if($('#cmd')){const cmd=$('#cmd'),cq=$('#cmd-q'),cr=$('#cmd-res');
  const openCmd=()=>{cmd.hidden=false;cq.value='';cr.innerHTML='<p class="empty" style="padding:14px 16px">티커, 회사 이름, 화면 이름(예: 실적, 배당, 공매도), 용어, 뉴스 낱말을 입력해 보세요.</p>';setTimeout(()=>cq.focus(),30);};
  $('#cmd-open').onclick=openCmd;cmd.onclick=e=>{if(e.target===cmd)cmd.hidden=true;};
  document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openCmd();}if(e.key==='Escape')cmd.hidden=true;});
  cq.addEventListener('input',()=>{const q=cq.value.trim();if(!q){cr.innerHTML='';return;}const Q=q.toUpperCase(),ql=q.toLowerCase();
    const st=UNI.filter(r=>r.t.startsWith(Q)||r.n.toUpperCase().includes(Q)).sort((a,b)=>(b.t===Q)-(a.t===Q)||(b.c||0)-(a.c||0)).slice(0,6);
    const tm=GL.filter(g=>(g.t+g.e).toLowerCase().includes(ql)).slice(0,5);
    const nw=NEWS.filter(n=>((n.ko||'')+n.title).toLowerCase().includes(ql)).slice(0,5);
    const sc=(META.screens||[]).map(s=>[s,s.n.toLowerCase().includes(ql)?3:(s.g+' '+s.en).toLowerCase().includes(ql)?2:(s.d+' '+s.w).toLowerCase().includes(ql)?1:0]).filter(x=>x[1]).sort((a,b)=>b[1]-a[1]).slice(0,4).map(x=>x[0]);
    let h='';if(sc.length)h+='<div class="cmd-g">화면 바로 가기</div>'+sc.map(s=>`<button class="cmd-i" data-cp="${s.k}"><b>${esc(s.n)}</b><span class="nmline">${esc(s.d)}</span><span class="cmd-path">${esc(s.en)}</span></button>`).join('');if(st.length)h+='<div class="cmd-g">종목</div>'+st.map(r=>`<button class="cmd-i" data-cs="${esc(r.t)}"><b>${esc(r.t)}</b><span class="nmline">${esc(r.n)}</span>${pill(r.ch)}</button>`).join('');
    if(tm.length)h+='<div class="cmd-g">용어</div>'+tm.map(g=>`<button class="cmd-i" data-ct="${g.id}"><b>${esc(g.t)}</b><span class="nmline">${esc(g.e)}</span></button>`).join('');
    if(nw.length)h+='<div class="cmd-g">뉴스</div>'+nw.map(n=>`<button class="cmd-i" data-cn="${esc(n.link||'')}"><span>${esc(n.ko||n.title)}</span></button>`).join('');
    cr.innerHTML=h||'<p class="empty" style="padding:14px 16px">찾는 결과가 없어요.</p>';});
  cr.addEventListener('click',e=>{const b=e.target.closest('.cmd-i');if(!b)return;cmd.hidden=true;
    if(b.dataset.cp)openTab(b.dataset.cp,true);else if(b.dataset.cs){openTab('stock',true);renderStock(b.dataset.cs);}else if(b.dataset.ct)termSheet(b.dataset.ct);else if(b.dataset.cn)window.open(b.dataset.cn,'_blank','noopener');});}
$$('.tab,.stab').forEach(b=>b.onclick=()=>{megaHide();openTab(b.dataset.tab,true);});

// ── 전체 메뉴: 위 메뉴에 마우스를 올리거나 '전체'를 누르면 모든 화면을 설명과 함께 한 장에 ──
function megaHide(){const mg=$('#mega');if(mg&&!mg.hidden){mg.hidden=true;$('#all-open').setAttribute('aria-expanded','false');document.body.classList.remove('mega-on');}}
if($('#mega')){const mg=$('#mega'),ab=$('#all-open'),SC=META.screens||[],G=[...new Set(SC.map(s=>s.g))];
  mg.innerHTML='<div class="wrap mega-in">'+G.map(g=>{const ss=SC.filter(s=>s.g===g);
    return `<div class="mg-col" data-g="${esc(g)}"><div class="mg-h"><b>${esc(ss[0].en)}</b><small>${esc(g)}</small></div>`+
      ss.map(s=>`<button class="mg-i" data-tab="${s.k}"><b>${esc(s.n)}</b><span>${esc(s.d)}</span></button>`).join('')+'</div>';}).join('')+
    '<p class="mg-tip">찾는 게 안 보이면 검색에 화면 이름이나 하고 싶은 일(예: 배당, 공매도, 금리)을 쳐 보세요.</p></div>';
  let tmr;const fine=matchMedia('(hover:hover) and (min-width:760px)');
  const show=g=>{clearTimeout(tmr);mg.hidden=false;ab.setAttribute('aria-expanded','true');document.body.classList.add('mega-on');
    $$('.mg-col').forEach(c=>c.classList.toggle('hot',c.dataset.g===g));$$('.mg-i').forEach(b=>b.classList.toggle('cur',b.dataset.tab===document.body.dataset.tab));};
  ab.onclick=()=>mg.hidden?show(null):megaHide();
  mg.addEventListener('click',e=>{const b=e.target.closest('.mg-i');if(b){megaHide();openTab(b.dataset.tab,true);}else if(!e.target.closest('.mg-col'))megaHide();});
  $$('.tabs .tab').forEach(t=>t.addEventListener('mouseenter',()=>{if(!fine.matches)return;clearTimeout(tmr);
    tmr=setTimeout(()=>show(t.getAttribute('aria-label')),mg.hidden?260:0);}));
  $('.tabs').addEventListener('mouseleave',()=>{if(mg.hidden)clearTimeout(tmr);});
  $('.appbar').addEventListener('mouseleave',()=>{if(fine.matches&&!mg.hidden){clearTimeout(tmr);tmr=setTimeout(megaHide,300);}});
  mg.addEventListener('mouseenter',()=>clearTimeout(tmr));
  document.addEventListener('keydown',e=>{if(e.key==='Escape')megaHide();});}

// ── 툴팁 ──
const tip=$('#tip');
function showTip(e,t){tip.textContent=t;tip.style.display='block';
  tip.style.left=Math.min(e.clientX+12,innerWidth-250)+'px';tip.style.top=Math.max(8,e.clientY-12-tip.offsetHeight)+'px';}
document.addEventListener('pointermove',e=>{const el=e.target.closest('[data-tip]');if(el)showTip(e,el.dataset.tip);else tip.style.display='none';});
document.addEventListener('click',e=>{const el=e.target.closest('[data-tip]');if(el){showTip(e,el.dataset.tip);}else tip.style.display='none';});

// ── 아래에서 올라오는 창 (용어 / 종목) ──
let curTerm=null;
function openSheet(html){$('#sheet-body').innerHTML=html;document.body.classList.add('open');}
function closeSheet(){document.body.classList.remove('open');}
$('.scrim').onclick=closeSheet;document.addEventListener('keydown',e=>{if(e.key==='Escape')closeSheet();});
function termSheet(id){const g=byId[id];if(!g)return;curTerm=g;
  openSheet(`<h4>${esc(g.t)}</h4><div class="e">${esc(g.e)} · ${esc(g.c)}</div><p>${esc(g.d)}</p>${g.x?`<div class="ex"><b>예시</b> ${esc(g.x)}</div>`:''}<button class="go" data-act="gl" style="margin-top:12px">용어사전에서 보기</button>`);}
function stockSheet(t){const r=U[t];if(!r){return;}
  const ma=n=>r['ma'+n]?(r.p>r['ma'+n]?'위 ▲':'아래 ▼'):'-';
  const fromHi=r.hi52?((r.p/r.hi52-1)*100).toFixed(1)+'%':'-';
  const fil=FIL.filter(f=>f.ticker===t).slice(0,3).map(f=>`<li><span class="tag ${f.important?'hot':''}">8-K</span><a href="${esc(f.link)}" target="_blank" rel="noopener">${esc(f.items.join(', ')||'공시 원문')}</a></li>`).join('');
  const opt=`<button class="primary" data-act="stockpage" data-sym="${t}">종목 페이지</button>`+(hasOpt(t)?`<button data-act="opt" data-sym="${t}">옵션 보기</button>`:'');
  openSheet(`<div class="stock"><h4>${esc(t)} <span class="sm" style="font-weight:400">${esc(r.n)}</span></h4>
  <div class="e">${esc(r.s)}${r.g&&r.g.length?' · '+r.g.filter(x=>x!=='EXTRA').join(', '):''}</div>
  <div style="display:flex;align-items:baseline;gap:10px"><span style="font-size:26px;font-weight:800">${num(r.p)}</span>${pill(r.ch)}</div>
  <div class="sgrid">
   <div><span>1주</span><span>${pill(r.w,1)}</span></div><div><span>1달</span><span>${pill(r.m1,1)}</span></div>
   <div><span>3달</span><span>${pill(r.m3,1)}</span></div><div><span>올해</span><span>${pill(r.ytd,1)}</span></div>
   <div><span>${term('거래대금','거래량 · 거래대금')}</span><span>${money(r.dv)}</span></div><div><span>평소 대비 거래량</span><span>${r.vr?r.vr.toFixed(1)+'배':'-'}</span></div>
   <div><span>${term('RSI','RSI (상대강도지수)')}</span><span>${r.rsi?r.rsi.toFixed(0):'-'}</span></div><div><span>52주 고점 대비</span><span>${fromHi}</span></div>
   <div><span>20일선</span><span>${ma(20)}</span></div><div><span>50일선</span><span>${ma(50)}</span></div>
   <div><span>200일선</span><span>${ma(200)}</span></div><div><span>${term('시가총액')}</span><span>${money(r.c)}</span></div>
  </div>${fil?`<ul class="list" style="margin-bottom:8px">${fil}</ul>`:''}
  <div class="links">${opt}<a href="https://finviz.com/quote.ashx?t=${t}" target="_blank" rel="noopener">finviz 차트</a>
  <a href="https://stockanalysis.com/${r.etf?'etf':'stocks'}/${t.toLowerCase()}/" target="_blank" rel="noopener">재무 (stockanalysis)</a>
  <a href="https://www.tradingview.com/symbols/${t}/" target="_blank" rel="noopener">트레이딩뷰</a>
  <a href="https://finance.yahoo.com/quote/${t}" target="_blank" rel="noopener">야후</a></div></div>`);}
document.addEventListener('click',e=>{
  const tm=e.target.closest('.tm');if(tm){e.preventDefault();termSheet(tm.dataset.id);return;}
  const st=e.target.closest('[data-stock]');if(st){e.preventDefault();stockSheet(st.dataset.stock);return;}
  const act=e.target.closest('[data-act]');if(!act)return;
  if(act.dataset.act==='gl'){closeSheet();openTab('glossary',true);$('#q').value=curTerm.t.split(' (')[0];cat='전체';paintChips();renderGL();}
  if(act.dataset.act==='opt'){closeSheet();openTab('options',true);showOpt(act.dataset.sym);}
  if(act.dataset.act==='stockpage'){closeSheet();openTab('stock',true);renderStock(act.dataset.sym);}
});

// ── 순위 ──
let rkMode='cap',rkG='all',rkN=30;
const RK={si:'유통주식 중 공매도 잔고 비율이 높은 순서 (주식만, 하루 평균 거래대금 1천만 달러 이상)',cap:'시가총액이 큰 순서',dv:'오늘 거래대금(종가×거래량)이 큰 순서',x:'평소(20일 평균)보다 거래대금이 많이 늘어난 순서',up:'오늘 많이 오른 순서 (하루 평균 거래대금 2천만 달러 이상)',down:'오늘 많이 내린 순서 (하루 평균 거래대금 2천만 달러 이상)'};
function renderRank(){const sec=$('#rk-sec').value;
  let rows=UNI.filter(r=>(rkG==='all'||(rkG==='ETF'?r.etf:(r.g||[]).includes(rkG)))&&(!sec||r.s===sec));
  if(rkMode==='cap')rows=rows.filter(r=>r.c&&!r.etf&&!r.dup).sort((a,b)=>b.c-a.c);
  if(rkMode==='dv')rows=rows.filter(r=>r.dv).sort((a,b)=>b.dv-a.dv);
  if(rkMode==='x')rows=rows.filter(r=>r.dv20&&r.dv20>=5e7).sort((a,b)=>b.dv/b.dv20-a.dv/a.dv20);
  if(rkMode==='si')rows=rows.filter(r=>r.si!=null&&!r.etf&&!r.dup&&(r.dv20||0)>=1e7).sort((a,b)=>b.si-a.si);
  if(rkMode==='up'||rkMode==='down')rows=rows.filter(r=>r.ch!=null&&(r.dv20||0)>=2e7).sort((a,b)=>rkMode==='up'?b.ch-a.ch:a.ch-b.ch);
  const capTot=UNI.filter(r=>(r.g||[]).includes('SPY')&&r.c).reduce((a,b)=>a+(b.hw||b.c),0)||1;
  const val=r=>rkMode==='si'?r.si:rkMode==='cap'?r.c:rkMode==='x'?r.dv/r.dv20:rkMode==='dv'?r.dv:Math.abs(r.ch);
  const shown=rows.slice(0,rkN),mx=Math.max(...shown.map(val),1e-9);
  $('#rk-desc').textContent=`${RK[rkMode]} · ${rows.length}개`;
  const VH={cap:'시가총액',dv:'거래대금',x:'평소 대비',si:'공매도 비율',up:'거래대금',down:'거래대금'}[rkMode];
  const chg=v=>v==null?'<span class="mini">-</span>':`<span class="${v>0?'up':v<0?'down':''}">${v>0?'+':''}${v.toFixed(2)}%</span>`;
  $('#rk-list').innerHTML=shown.length?`<div class="rkt"><div class="rkt-h"><span>#</span><span>종목</span><span class="rkt-s">섹터</span><span class="r rkt-p">현재가</span><span class="r">1일</span><span class="r rkt-w">1주</span><span class="r">${VH}</span></div>`+shown.map((r,i)=>{
    const v=rkMode==='si'?r.si.toFixed(1)+'%':rkMode==='cap'?money(r.c):rkMode==='x'?(r.dv/r.dv20).toFixed(1)+'배':money(r.dv);
    const sub=rkMode==='si'?(r.sr!=null?`갚는 데 ${r.sr}일`:''):rkMode==='cap'&&(r.g||[]).includes('SPY')?`비중 ${(r.c/capTot*100).toFixed(2)}%`:rkMode==='x'?`평소 ${money(r.dv20)}`:'';
    const w=rkMode==='up'||rkMode==='down'?Math.abs(r.ch)/Math.max(...shown.map(x=>Math.abs(x.ch)),1e-9):val(r)/mx;
    return `<div class="rkt-r clickable" data-stock="${r.t}"><span class="rkt-n">${i+1}</span>
     <span class="rkt-co"><i class="rkt-av" style="background:${secCol(r.etf?'ETF':r.s)}">${esc(r.t.replace(/[^A-Z]/g,'').slice(0,2)||r.t.slice(0,2))}</i><span class="rkt-nm"><b>${esc(r.t)}</b><span>${esc(r.n)}</span></span></span>
     <span class="rkt-s"><em style="--c:${secCol(r.etf?'ETF':r.s)}">${esc(r.etf?'ETF':r.s||'-')}</em></span>
     <span class="r rkt-p">${r.p!=null?'$'+num(r.p):'-'}</span><span class="r rkt-c">${chg(r.ch)}</span><span class="r rkt-w">${chg(r.w)}</span>
     <span class="r rkt-v"><b>${v}</b>${sub?`<small>${sub}</small>`:''}<i class="rkt-b"><i style="width:${(w*100).toFixed(1)}%"></i></i></span></div>`;}).join('')+'</div>':'<p class="empty">조건에 맞는 종목이 없어요.</p>';
  $('#rk-more').hidden=rows.length<=rkN||rkN>=100;
  // 업종 색 막대: 지금 보이는 종목이 어느 섹터에 몰렸는지
  const mixBox=$('#rk-mix'),cnt={};shown.forEach(r=>{const k=r.s||'기타';cnt[k]=(cnt[k]||0)+1;});
  const mix=Object.entries(cnt).sort((a,b)=>b[1]-a[1]);
  mixBox.innerHTML=shown.length>4?`<div class="rk-mix" role="img" aria-label="${mix.map(([k,v])=>k+' '+v+'개').join(', ')}">${mix.map(([k,v])=>`<i style="flex:${v};background:${secCol(k)}" data-tip="${esc(k)} ${v}개"></i>`).join('')}</div><div class="legend rk-leg">${mix.map(([k,v])=>`<span><i style="background:${secCol(k)}"></i>${esc(k)} ${v}</span>`).join('')}</div>`:'';}
const SECC={'기술':'#e3c26b','커뮤니케이션':'#8fb3e3','경기소비재':'#e8a0b4','금융':'#a3b46b','헬스케어':'#c8b8a8','산업재':'#e8a87c','에너지':'#5b9e8f','소재':'#b48ad8','유틸리티':'#7fc8c0','부동산':'#d4a05a','필수소비재':'#9fd0a0','ETF':'#8c9ad8'};
const secCol=k=>SECC[k]||'#c9ced6';
$$('[data-rk]').forEach(b=>b.onclick=()=>{rkMode=b.dataset.rk;rkN=30;$$('[data-rk]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderRank();});
$$('[data-rg]').forEach(b=>b.onclick=()=>{rkG=b.dataset.rg;rkN=30;$$('[data-rg]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderRank();});
$('#rk-sec').onchange=()=>{rkN=30;renderRank();};$('#rk-more').onclick=()=>{rkN=100;renderRank();};

// ── 히트맵 ──
let hmIdx='SPY',hmPer='ch',hmSec='';
const PER={ch:[3,'1일'],w:[6,'1주'],m1:[10,'1달'],ytd:[30,'올해'],pe:[0,'PER']};
function mix(a,b,t){const p=x=>[1,3,5].map(i=>parseInt(x.slice(i,i+2),16));const A=p(a),B=p(b);
  return '#'+A.map((v,i)=>Math.round(v+(B[i]-v)*t).toString(16).padStart(2,'0')).join('');}
const cssv=k=>getComputedStyle(document.body).getPropertyValue(k).trim();
function heatColor(v,per=hmPer){const L=PER[per][0],M=cssv('--hm-mid')||'#5b6170';if(v==null)return M;
  if(per==='pe'){if(v<0)return '#5b6576';const k=Math.log(v/25)/Math.log(2.5);return k<0?mix(M,'#00826f',Math.min(1,-k)):mix(M,'#d9641e',Math.min(1,k));}  // 10배 이하 청록, 25배 가운데, 62배 이상 주황
  const t=Math.max(-1,Math.min(1,v/L));
  return t>=0?mix(M,cssv('--hm-up')||'#e0343a',Math.sqrt(t)):mix(M,cssv('--hm-down')||'#1f6fd1',Math.sqrt(-t));}
function squarify(items,x,y,w,h){const out=[];const tot=items.reduce((a,b)=>a+b.v,0);if(!tot||w<=0||h<=0)return out;
  let rest=items.map(it=>({...it,a:it.v*w*h/tot})),row=[];
  const worst=(r,len)=>{const s=r.reduce((a,b)=>a+b.a,0);let mx=0,mn=Infinity;for(const q of r){mx=Math.max(mx,q.a);mn=Math.min(mn,q.a);}return Math.max(len*len*mx/(s*s),s*s/(len*len*mn));};
  const lay=r=>{const s=r.reduce((a,b)=>a+b.a,0);if(w>=h){const cw=s/h;let cy=y;for(const q of r){const qh=q.a/cw;out.push({...q,x,y:cy,w:cw,h:qh});cy+=qh;}x+=cw;w-=cw;}
    else{const rh=s/w;let cx=x;for(const q of r){const qw=q.a/rh;out.push({...q,x:cx,y,w:qw,h:rh});cx+=qw;}y+=rh;h-=rh;}};
  while(rest.length){const len=Math.min(w,h),it=rest[0];
    if(!row.length||worst(row.concat([it]),len)<=worst(row,len)){row.push(it);rest.shift();}else{lay(row);row=[];}}
  if(row.length)lay(row);return out;}
// 칸 색에 따라 흰 글자와 검은 글자 중 더 잘 보이는 쪽
function inkOn(hex){const l=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255).map(v=>v<=.03928?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
  return 1.05/(l+.05)>=(l+.05)/.0594?'#fff':'#141A24';}
// 히트맵 그림. rows: 크기(v)가 들어간 종목, per: 기간
function heatSvg(rows,W,H,per,label){
  const groups={};for(const r of rows)(groups[r.s||'기타']=groups[r.s||'기타']||[]).push(r);
  const sitems=Object.entries(groups).map(([s,rs])=>({s,rs,v:rs.reduce((a,b)=>a+b.v,0)})).sort((a,b)=>b.v-a.v),single=sitems.length===1;
  let svg=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${label} 히트맵">`;
  for(const S of squarify(sitems,0,0,W,H)){
    const head=!single&&S.h>44&&S.w>44?18:0;
    svg+=`<rect x="${S.x}" y="${S.y}" width="${S.w}" height="${S.h}" fill="var(--surface)"/>`;
    if(head){const max=Math.floor((S.w-6)/11.5),nm=S.s.length>max?S.s.slice(0,Math.max(1,max-1))+'…':S.s;
      svg+=`<text x="${S.x+3}" y="${S.y+13}" font-size="11.5" font-weight="700" fill="var(--ink)">${esc(nm)}</text>`;}
    for(const t of squarify(S.rs,S.x+1,S.y+head,Math.max(S.w-2,0),Math.max(S.h-head-1,0))){const v=t[per],bg=heatColor(v,per),fg=inkOn(bg);
      const fs=Math.min(26,t.w/([...t.t].reduce((a,c)=>a+(c>'\u3000'?1.02:0.72),0)+0.5),t.h/1.5),pct=per==='pe'?(v==null?'-':v<0?'적자':v.toFixed(0)+'배'):sgn(v,1)+(v==null?'':'%'),two=t.h>fs*2.5&&fs>=10;
      svg+=`<rect class="tile" data-stock="${t.t}" data-tip="${esc(t.t+' '+t.n)}\n${per==='pe'?(v==null?'PER 자료 없음':v<0?'적자 (PER 없음)':'PER '+v.toFixed(1)+'배'):`${sgn(v,2)}% (${PER[per][1]})`}" x="${t.x+0.5}" y="${t.y+0.5}" width="${Math.max(t.w-1,0)}" height="${Math.max(t.h-1,0)}" rx="2" fill="${bg}"/>`;
      if(fs>=8.5){const cx=t.x+t.w/2,cy=t.y+t.h/2;
        svg+=`<text x="${cx}" y="${cy+(two?-fs*0.08:fs*0.35)}" font-size="${fs.toFixed(1)}" font-weight="700" fill="${fg}" text-anchor="middle">${esc(t.t)}</text>`;
        if(two)svg+=`<text x="${cx}" y="${cy+fs*0.92}" font-size="${Math.min(Math.max(9,fs*0.68),t.w/(pct.length*0.6)).toFixed(1)}" fill="${fg}" text-anchor="middle">${pct}</text>`;}}
  }
  return svg+'</svg>';}
const HGRAD=()=>`linear-gradient(90deg,${cssv('--hm-down')},${cssv('--hm-mid')},${cssv('--hm-up')})`;
// 시장 탭의 작은 히트맵: S&P500에서 큰 종목만 (휴대폰 60개, 넓은 화면 150개)
function drawMini(){const box=$('#hm2');if(!box||!box.clientWidth)return;const W=box.clientWidth,small=innerWidth<760;
  const rows=UNI.filter(r=>r.g&&r.g.includes('SPY')&&(r.hw||r.c)).map(r=>({...r,v:r.hw||r.c})).sort((a,b)=>b.v-a.v).slice(0,small?60:150);
  box.innerHTML=rows.length?heatSvg(rows,W,small?Math.round(W*.66):340,'ch','S&P500'):`<p class="empty hm-empty">S&P500 종목 명단을 아직 받지 못했어요.</p>`;
  $('.hm-g').style.background=HGRAD();}
if($('#one-m'))$('#one-m').onclick=e=>{const o=$('.one').classList.toggle('open');e.target.setAttribute('aria-expanded',o);e.target.textContent=o?'접기':'이유 펼치기';};
// ── 지수 차트 ──
let ixI=0,ixP='d';
const IXB={d:'전일 종가',w:'1주 전 종가',m:'1달 전 종가',y:'1년 전 종가'};
function drawIx(){const box=$('#ix-chart');if(!box||!box.clientWidth||!IX[ixI])return;const q=IX[ixI],now=$('#ix-now');
  $$('[data-ixp]').forEach(b=>{b.disabled=!q.r[b.dataset.ixp];});if(!q.r[ixP])ixP=['d','w','m','y'].find(k=>q.r[k]);
  $$('[data-ixp]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.ixp===ixP));$$('[data-ix]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.ix===ixI));
  const r=q.r[ixP],ys=r.y,base=r.b,last=ys[ys.length-1],df=last-base,pc=df/base*100,cls=df>0?'up':df<0?'down':'',col=df<0?'var(--down)':'var(--up)';
  now.innerHTML=`<b>${num(last)}</b><span class="${cls}">${df>0?'▲':df<0?'▼':''} ${num(Math.abs(df))} (${sgn(pc,2)}%)</span>`;
  const W=box.clientWidth,H=W<500?132:330,T=10,Bt=22,lo0=Math.min(base,...ys),hi0=Math.max(base,...ys),pad=(hi0-lo0)*.06||1,lo=lo0-pad,hi=hi0+pad;
  const full=ixP==='d'&&ys.length<78&&r.x[r.x.length-1]>'15'?78:ys.length;
  const X=i=>i/Math.max(full-1,1)*W,Y=v=>T+(hi-v)/(hi-lo)*(H-T-Bt);
  const line=ys.map((v,i)=>(i?'L':'M')+X(i).toFixed(1)+','+Y(v).toFixed(1)).join('');
  // 가로축 글자: 1일은 시각, 1주는 날짜가 바뀌는 곳, 나머지는 고르게
  let tk=[];if(ixP==='d')r.x.forEach((x,i)=>{if(x.endsWith(':00')&&(W>500||+x.slice(0,2)%2===0))tk.push([i,x]);});
  else if(ixP==='w'){let p='';r.x.forEach((x,i)=>{const d=x.slice(0,5);if(d!==p){tk.push([i,+d.slice(0,2)+'/'+ +d.slice(3)]);p=d;}});}
  else{const n=W>500?6:4;for(let k=0;k<n;k++){const i=Math.round((k+.5)/n*(ys.length-1)),x=r.x[i];tk.push([i,ixP==='y'?x.slice(2,4)+'.'+ +x.slice(5,7):+x.slice(5,7)+'/'+ +x.slice(8)]);}}
  const yb=Y(base),above=yb>T+16,q4=Math.ceil(full/4),gap=a=>Math.min(...a.map(v=>Math.abs(Y(v)-yb+(above?10:-10)))),left=ys.length>q4*3&&gap(ys.slice(0,q4))>gap(ys.slice(-q4));
  box.innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(q.n)} 그래프">
  <defs><linearGradient id="ixg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${col}" stop-opacity=".2"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></linearGradient></defs>
  <path d="${line}L${X(ys.length-1).toFixed(1)},${H-Bt}L0,${H-Bt}Z" fill="url(#ixg)"/>
  <line x1="0" x2="${W}" y1="${yb}" y2="${yb}" stroke="var(--ink2)" stroke-opacity=".55" stroke-width="1" stroke-dasharray="4 4"/>
  <path d="${line}" fill="none" stroke="${col}" stroke-width="2" stroke-linejoin="round"/>
  <text x="${left?0:W}" y="${yb+(above?-5:13)}" text-anchor="${left?'start':'end'}" font-size="11.5" fill="var(--ink2)" paint-order="stroke" stroke="var(--surface)" stroke-width="3">${IXB[ixP]} ${num(base)}</text>
  ${tk.map(([i,t])=>`<text x="${Math.max(14,Math.min(W-14,X(i)))}" y="${H-5}" text-anchor="middle" font-size="11.5" fill="var(--ink2)">${t}</text>`).join('')}
  <g id="ix-hov" style="display:none"><line y1="${T}" y2="${H-Bt}" stroke="var(--ink2)" stroke-width="1"/><circle r="4.5" fill="${col}" stroke="var(--surface)" stroke-width="2"/></g></svg><div class="e-tip ix-tip" hidden></div>`;
  const svg=box.querySelector('svg'),g=$('#ix-hov'),tp=box.querySelector('.ix-tip');
  const mv=e=>{const b=svg.getBoundingClientRect(),i=Math.max(0,Math.min(ys.length-1,Math.round((e.clientX-b.left)/b.width*(full-1)))),x=X(i);
    g.style.display='';const l=g.firstElementChild,c=g.lastElementChild;l.setAttribute('x1',x);l.setAttribute('x2',x);c.setAttribute('cx',x);c.setAttribute('cy',Y(ys[i]));
    tp.hidden=false;tp.innerHTML=`${esc(r.x[i])}${ixP==='d'||ixP==='w'?' (뉴욕)':''}<br><b>${num(ys[i])}</b> ${sgn((ys[i]/base-1)*100,2)}%`;tp.style.left=Math.max(0,Math.min(W-tp.offsetWidth,x-tp.offsetWidth/2))+'px';};
  const out=()=>{g.style.display='none';tp.hidden=true;};svg.onpointermove=mv;svg.onpointerdown=mv;svg.onpointerleave=out;}
$$('[data-ix]').forEach(b=>b.onclick=()=>{ixI=+b.dataset.ix;drawIx();});$$('[data-ixp]').forEach(b=>b.onclick=()=>{ixP=b.dataset.ixp;drawIx();});
const HMN={SPY:'S&P500',QQQ:'나스닥100',DIA:'다우30',SOXX:'반도체'};
const sgn=(v,d)=>v==null?'-':(v>0?'+':'')+v.toFixed(d);
function drawHeat(){const box=$('#hm');if(!box||!$('#p-heatmap').classList.contains('on'))return;
  const all=UNI.filter(r=>r.g&&r.g.includes(hmIdx));
  if(!all.length){box.innerHTML=`<p class="empty hm-empty">${HMN[hmIdx]} 종목 명단을 아직 받지 못했어요. 다음 업데이트 때 다시 시도해요.</p>`;
    $('#hm-secs').innerHTML=$('#hm-scale').innerHTML=$('#hm-top').innerHTML='';$('#hm-sum').textContent='';return;}
  const caps=all.map(r=>r.hw||r.c).filter(Boolean).sort((a,b)=>a-b),med=caps.length?caps[Math.floor(caps.length/2)]:1;
  const size=r=>r.hw||r.c||med,bySec={};for(const r of all)(bySec[r.s||'기타']=bySec[r.s||'기타']||[]).push(r);
  const secs=Object.entries(bySec).map(([s,rs])=>({s,v:rs.reduce((a,b)=>a+size(b),0)})).sort((a,b)=>b.v-a.v);
  if(!bySec[hmSec])hmSec='';
  $('#hm-secs').innerHTML=secs.length<2?'':['',...secs.map(x=>x.s)].map(x=>`<button class="chip" data-hs="${esc(x)}" aria-pressed="${x===hmSec}">${esc(x||'전체')}</button>`).join('')+`<select class="sel" aria-label="섹터">${['',...secs.map(x=>x.s)].map(x=>`<option value="${esc(x)}"${x===hmSec?' selected':''}>${esc(x||'모든 섹터')}</option>`).join('')}</select>`;
  const pool=hmSec?bySec[hmSec]:all,W=box.clientWidth,small=W<600;
  let rows=pool.map(r=>({...r,v:size(r)})).sort((a,b)=>b.v-a.v);const cut=small&&rows.length>120;if(cut)rows=rows.slice(0,120);
  const H=Math.round(small?W*(rows.length>40?1.5:1.15):Math.min(W*0.58,innerHeight*0.78));
  box.innerHTML=heatSvg(rows,W,H,hmPer,HMN[hmIdx]);
  if(hmPer==='pe')return heatPe(pool,cut);
  const L=PER[hmPer][0];$('#hm-scale').innerHTML=`<span>-${L}% 이하</span><div class="g" style="background:${HGRAD()}"></div><span>+${L}% 이상</span>`;
  const known=pool.filter(r=>r[hmPer]!=null),up=known.filter(r=>r[hmPer]>0).length,dn=known.filter(r=>r[hmPer]<0).length;
  $('#hm-sum').textContent=`${HMN[hmIdx]}${hmSec?' '+hmSec:''} ${pool.length}개 종목 중 ${up}개 상승, ${dn}개 하락 (${PER[hmPer][1]} 기준)${cut?' · 화면에는 큰 종목 120개':''}`;
  const srt=known.filter(r=>!r.dup).sort((a,b)=>b[hmPer]-a[hmPer]),li=rs=>rs.map(r=>`<button class="mv" data-stock="${r.t}"><span class="mv-n"><b>${esc(r.t)}</b><span>${esc(r.n)}</span></span>${pill(r[hmPer])}</button>`).join('')||'<p class="empty">없어요.</p>';
  $('#hm-top').innerHTML=`<div><h3>많이 오른 종목 (${PER[hmPer][1]})</h3>${li(srt.filter(r=>r[hmPer]>0).slice(0,5))}</div><div><h3>많이 내린 종목 (${PER[hmPer][1]})</h3>${li(srt.filter(r=>r[hmPer]<0).slice(-5).reverse())}</div>`;}
// PER 색 히트맵의 눈금·요약·목록
function heatPe(pool,cut){const ok=pool.filter(r=>r.pe>0).sort((a,b)=>a.pe-b.pe),bad=pool.filter(r=>r.pe<0),no=pool.length-ok.length-bad.length,med=ok.length?ok[Math.floor(ok.length/2)].pe:null;
  $('#hm-scale').innerHTML=`<span>10배 이하</span><div class="g" style="background:linear-gradient(90deg,#00826f,${cssv('--hm-mid')},#d9641e)"></div><span>60배 이상</span>`;
  $('#hm-sum').textContent=`${HMN[hmIdx]}${hmSec?' '+hmSec:''} ${pool.length}개 종목${med?` · PER 가운데 값 ${med.toFixed(1)}배`:''} · 적자 ${bad.length}개${no?` · 자료 없음 ${no}개`:''}${cut?' · 화면에는 큰 종목 120개':''}`;
  const u=ok.filter(r=>!r.dup),li=rs=>rs.map(r=>`<button class="mv" data-stock="${r.t}"><span class="mv-n"><b>${esc(r.t)}</b><span>${esc(r.n)}</span></span><b>${r.pe.toFixed(1)}배</b></button>`).join('')||'<p class="empty">없어요.</p>';
  $('#hm-top').innerHTML=`<div><h3>PER이 낮은 종목</h3>${li(u.slice(0,5))}</div><div><h3>PER이 높은 종목</h3>${li(u.slice(-5).reverse())}</div>`;}
$('#hm-secs').addEventListener('click',e=>{const b=e.target.closest('[data-hs]');if(b){hmSec=b.dataset.hs;drawHeat();}});
$('#hm-secs').addEventListener('change',e=>{hmSec=e.target.value;drawHeat();});
$$('[data-hm]').forEach(b=>b.onclick=()=>{hmIdx=b.dataset.hm;$$('[data-hm]').forEach(x=>x.setAttribute('aria-pressed',x===b));drawHeat();});
$$('#p-heatmap [data-per]').forEach(b=>b.onclick=()=>{hmPer=b.dataset.per;$$('#p-heatmap [data-per]').forEach(x=>x.setAttribute('aria-pressed',x===b));drawHeat();});
let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>{drawHeat();drawMini();drawIx();},200);});

// ── 종목 검색 ──
function searchBox(input,box,onPick,pool){input.addEventListener('input',()=>{const q=input.value.trim().toUpperCase();
  if(!q){box.hidden=true;return;}
  const hits=pool().filter(r=>r.t.startsWith(q)||r.n.toUpperCase().includes(q)).sort((a,b)=>(b.t===q)-(a.t===q)||(b.t.startsWith(q))-(a.t.startsWith(q))||(b.c||0)-(a.c||0)).slice(0,8);
  box.innerHTML=hits.map(r=>`<button data-pick="${r.t}"><b>${esc(r.t)}</b><span class="nmline">${esc(r.n)}</span></button>`).join('')||'<p class="empty" style="padding:10px 14px">찾는 종목이 목록에 없어요.</p>';
  box.hidden=false;});
  box.addEventListener('click',e=>{const b=e.target.closest('[data-pick]');if(!b)return;box.hidden=true;input.value='';onPick(b.dataset.pick);});}
searchBox($('#sq'),$('#sq-box'),t=>renderStock(t),()=>UNI);
$$('[data-go-stock]').forEach(b=>b.onclick=()=>renderStock(b.dataset.goStock));
// 실적 화면: 회사 누르면 종목 화면으로, 4칸 지도의 점 누르면 숫자 보여 주기
$$('#p-earnings [data-go-stock]').forEach(b=>b.onclick=()=>{openTab('stock',true);renderStock(b.dataset.goStock);});
(()=>{const sc=$('#sc-map'),box=$('#sc-info'),lst=$('#sc-list');if(!sc||!box)return;
  const rows=$$('#sc-map circle[data-sc]').map(c=>JSON.parse(c.dataset.sc));
  const QN={ru:'실적 좋고 주가 오름',rd:'실적 좋은데 주가 내림',lu:'실적 나쁜데 주가 오름',ld:'실적 나쁘고 주가 내림'};
  const pc=v=>`<span class="${v>=0?'up':'down'}">${v>=0?'+':''}${v.toFixed(1)}%</span>`;
  const show=r=>{const [t,n,d,es,ac,sp,rx]=r;
    box.innerHTML=`<b>${esc(t)}</b> <span class="mini">${esc(n)}</span><br>${esc(d)} 발표 · 예상 EPS ${esc(es)} → 실제 <b>${esc(ac)}</b> (${pc(sp)}) · 다음 날 주가 <b>${pc(rx)}</b> <button class="lk" data-go="${esc(t)}">종목 보기 ›</button>`;
    box.hidden=false;box.querySelector('[data-go]').onclick=()=>{openTab('stock',true);renderStock(t);};};
  const mark=ts=>{const on=new Set(ts);sc.classList.toggle('dim',on.size>0);
    $$('#sc-map [data-t]').forEach(x=>x.classList.toggle('hl',on.has(x.dataset.t)));};
  const pfT=()=>{try{return (JSON.parse(localStorage.getItem('us-briefing-portfolio-v1')||'{}').h||[]).map(h=>h.t);}catch(e){return [];}};
  const q=$('#sc-q'),pf=$('#sc-pf');
  const upd=()=>{const v=(q.value||'').trim().toUpperCase();const ts=[];if(v)rows.forEach(r=>{if(r[0]===v||(v.length>1&&r[0].startsWith(v)))ts.push(r[0]);});
    if(pf.checked)ts.push(...pfT());mark(ts);const hit=rows.find(r=>r[0]===v);if(hit)show(hit);};
  q.addEventListener('input',upd);pf.addEventListener('change',upd);
  sc.addEventListener('click',ev=>{const c=ev.target.closest('[data-t]');
    if(c){const r=rows.find(r=>r[0]===c.dataset.t);if(r){mark([r[0]]);show(r);}return;}
    const qd=ev.target.closest('[data-q]');if(!qd)return;const k=qd.dataset.q;
    const rs=rows.filter(r=>r[7]===k).sort((a,b)=>b[8]-a[8]);mark(rs.map(r=>r[0]));
    lst.innerHTML=`<h3>${QN[k]} <span class="mini">${rs.length}곳 · 시가총액 순</span></h3><div class="sc-l">${rs.slice(0,40).map(r=>`<button class="sc-c" data-go="${esc(r[0])}"><b>${esc(r[0])}</b> <span class="mini">${esc(r[1])}</span><span>실적 ${pc(r[5])} · 주가 ${pc(r[6])}</span></button>`).join('')}</div>${rs.length>40?`<p class="mini">큰 회사 40곳만 보여요. 나머지는 아래 "전체 보기" 표에서 볼 수 있어요.</p>`:''}`;
    lst.hidden=false;$$('#sc-list [data-go]').forEach(b=>b.onclick=()=>{openTab('stock',true);renderStock(b.dataset.go);});});})();

// ── 종목발굴 ──
let scr=SCR.list[0].key;
function renderScr(){const meta=SCR.list.find(s=>s.key===scr),rows=SCR.res[scr]||[];
  $('#scr-desc').textContent=meta.desc;
  $('#scr-list').innerHTML=rows.map(r=>`<div class="row clickable" data-stock="${esc(r.t)}"><div class="nm stack"><span class="tick">${esc(r.t)} <span class="mini" style="font-weight:400">${esc(r.s||'')}</span></span>
   <span class="nmline">${esc(r.n)}</span><span class="mini">${esc(r.why)}</span></div><div class="vl">${num(r.p)}<div class="mini">${money(r.dv)}</div></div>${pill(r.ch)}</div>`).join('')
   ||`<p class="empty">${noneOr('오늘은 이 조건에 맞는 종목이 없어요.',scr==='insider'?'임원 매매':'')}</p>`;}
$('#scr-chips').innerHTML=SCR.list.map(s=>`<button class="chip" data-scr="${s.key}">${esc(s.label)} <span class="mini">${(SCR.res[s.key]||[]).length}</span></button>`).join('');
$$('[data-scr]').forEach(b=>b.onclick=()=>{scr=b.dataset.scr;$$('[data-scr]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderScr();});

// ── 옵션 ──
function optBars(o,kind){const data=(kind==='gex'?o.gex:o.oi).slice().sort((a,b)=>b.k-a.k);if(!data.length)return '<p class="empty">자료 없음</p>';
  const W=420,rh=22,lw=58,H=rh*data.length+24,half=(W-lw-20)/2,cx=lw+10+half;
  const m=Math.max(...data.map(r=>kind==='gex'?Math.abs(r.g):Math.max(r.c,r.p)))||1;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img"><line x1="${cx}" x2="${cx}" y1="0" y2="${H-20}" stroke="var(--line)" stroke-width="1.5"/>`;
  data.forEach((r,i)=>{const y=i*rh,wall=r.k===o.call_wall||r.k===o.put_wall;
    s+=`<g data-tip="${kind==='gex'?`행사가 ${num(r.k)}\n감마 ${r.g>0?'+':''}${r.g.toFixed(1)}백만 달러`:`행사가 ${num(r.k)}\n콜 ${r.c.toLocaleString()}계약\n풋 ${r.p.toLocaleString()}계약`}"><rect x="0" y="${y}" width="${W}" height="${rh}" fill="transparent"/>
    <text x="${lw-6}" y="${y+15}" font-size="12" fill="var(--ink2)" text-anchor="end" ${wall?'font-weight="700"':''}>${num(r.k,r.k%1?1:0)}</text>`;
    if(kind==='gex'){const w=Math.max(Math.abs(r.g)/m*half,1.5);s+=`<rect x="${r.g>=0?cx:cx-w}" y="${y+4}" width="${w}" height="${rh-8}" rx="3" fill="var(--${r.g>=0?'call':'put'})"/>`;}
    else{const wc=r.c/m*half,wp=r.p/m*half;s+=`<rect x="${cx-wp-1}" y="${y+4}" width="${wp}" height="${rh-8}" rx="3" fill="var(--put)"/><rect x="${cx+1}" y="${y+4}" width="${wc}" height="${rh-8}" rx="3" fill="var(--call)"/>`;}
    s+='</g>';});
  const ks=data.map(r=>r.k);
  for(let i=0;i<ks.length-1;i++){if(ks[i+1]<=o.spot&&o.spot<=ks[i]){const y=(i+0.5+(ks[i]-o.spot)/(ks[i]-ks[i+1]||1))*rh;
    s+=`<line x1="${lw}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"/><text x="${W}" y="${y-4}" font-size="11.5" font-weight="700" fill="var(--ink)" text-anchor="end">현재가 ${num(o.spot)}</text>`;break;}}
  s+=`<text x="${cx-6}" y="${H-5}" font-size="11" fill="var(--ink2)" text-anchor="end">← ${kind==='gex'?'마이너스 감마':'풋'}</text><text x="${cx+6}" y="${H-5}" font-size="11" fill="var(--ink2)">${kind==='gex'?'플러스 감마':'콜'} →</text></svg>`;
  return `<div class="legend">${kind==='gex'?'<span><i style="background:var(--call)"></i>플러스 (변동성 억제)</span><span><i style="background:var(--put)"></i>마이너스 (변동성 확대)</span>':'<span><i style="background:var(--put)"></i>풋 미결제</span><span><i style="background:var(--call)"></i>콜 미결제</span>'}</div>`+s;}
function ivRankKV(o){const r=o.iv_rank;if(r==null)return ['IV 순위','IV 랭크 · IV 퍼센타일','기록 중',`${o.iv_n||0}일 쌓임 (20일부터 계산)`];
  return ['IV 순위','IV 랭크 · IV 퍼센타일',r+' / 100',(r>=70?'옵션이 비싼 편':r<=30?'옵션이 싼 편':'보통')+` · ${o.iv_n}일 중 ${num(o.iv_lo,0)}~${num(o.iv_hi,0)}%`];}
async function showOpt(sym){const o=await getOpt(sym);if(!o){$('#opt-body').innerHTML=`<div class="card"><p class="empty">${esc(sym)} 옵션 자료를 불러오지 못했어요. 목록에 없는 종목이면 GitHub Actions의 "옵션 즉시 계산"으로 만들 수 있어요.</p></div>`;return;}
  $$('[data-osym]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.osym===sym));
  const kv=[['현재가',null,num(o.spot),''],['감마 익스포저','감마 익스포저 (GEX)',(o.gex_b>0?'+':'')+o.gex_b.toFixed(2)+'B',o.gex_b>0?'플러스: 변동성 억제':'마이너스: 변동성 확대'],
   ['감마 전환점','감마 전환점 (제로 감마)',num(o.zg,o.zg>100?0:2),'이 아래로 가면 변동성 확대 구간'],['콜월','콜월',num(o.call_wall,o.call_wall>100?0:1),'위쪽 저항 후보'],
   ['풋월','풋월',num(o.put_wall,o.put_wall>100?0:1),'아래쪽 지지 후보'],['맥스페인','맥스페인',num(o.max_pain,o.max_pain>100?0:1),o.near_exp.slice(5)+' 만기'],
   ['예상 변동폭','예상 변동폭','±'+o.em_pct.toFixed(2)+'%','±'+num(o.em)+'달러, '+o.near_exp.slice(5)+' 만기까지'],
   ['ATM 내재변동성','내재변동성 (IV)',o.iv?o.iv.toFixed(1)+'%':'-','연율 기준'],ivRankKV(o),['풋/콜 비율','풋/콜 비율',o.pc_oi.toFixed(2),'미결제 기준, 거래량 기준 '+o.pc_vol.toFixed(2)]];
  $('#opt-body').innerHTML=`<div class="card"><h2>${esc(sym)} 핵심 숫자 <span class="mini" style="font-weight:400">${esc(U[sym]?U[sym].n:'')}${o.asof?' · '+esc(o.asof.slice(5))+' 계산':''}</span></h2><div class="kv">${kv.map(([k,t,v,s])=>`<div><div class="k">${t?term(k,t):esc(k)}</div><div class="v">${v}</div><div class="s">${esc(s)}</div></div>`).join('')}</div></div>
   <div class="card"><h2>읽는 법</h2><ul class="reasons">${o.notes.map(n=>`<li>${esc(n)}</li>`).join('')}</ul></div>
   <div class="card"><h2>행사가별 ${term('감마 익스포저','감마 익스포저 (GEX)')}</h2>${optBars(o,'gex')}</div>
   <div class="card"><h2>행사가별 ${term('미결제약정','미결제약정 (OI)')}</h2>${optBars(o,'oi')}<p class="note">${esc(o.exps)} 만기를 합쳤어요. 행사가는 ${o.step}단위로 묶었어요. 전체 미결제 ${Math.round(o.oi_total).toLocaleString()}계약.</p></div>`;}
if(OPTIDX.length){searchBox($('#oq'),$('#oq-box'),showOpt,()=>OPTIDX.map(t=>({t,n:U[t]?U[t].n:'',c:U[t]?U[t].c:0})));showOpt(OPT.SPY?'SPY':OPTIDX[0]);}

// ── 주도테마 ──
let thKey='ch';
const sg=v=>(v>0?'+':'')+v.toFixed(1)+'%';
function renderTh(){const box=$('#th-list');if(!box)return;const open=new Set([...box.querySelectorAll('details[open]')].map(x=>x.dataset.n));
  const L=[...TH].sort((a,b)=>(b[thKey]??-1e9)-(a[thKey]??-1e9)),mx=Math.max(...L.map(x=>Math.abs(x.ch||0)),.1),mw=Math.max(...L.map(x=>Math.abs(x.w||0)),.1),md=Math.max(...L.map(x=>x.dv||0),1);
  const cell=(v,m,on)=>v==null?'<span class="thx-c">-</span>':`<span class="thx-c${on?' on':''}"><b class="${v>0?'up':v<0?'down':''}">${sg(v)}</b><i class="thx-b"><i class="${v<0?'d':''}" style="width:${Math.min(100,Math.abs(v)/m*100).toFixed(0)}%"></i></i></span>`;
  const chip=(k,t,ch)=>`<span class="thx-chip"><em>${k}</em>${esc(t)} <b class="${ch>0?'up':ch<0?'down':''}">${sg(ch)}</b></span>`;
  box.innerHTML=`<div class="thx-h"><span>#</span><span>테마</span><span class="r">1일</span><span class="r">1주</span><span class="r thx-dv">거래대금</span></div>`+L.map((x,i)=>`<details class="thx" data-n="${esc(x.name)}"${open.has(x.name)?' open':''}><summary><span class="thx-r">${i+1}</span>
   <span class="thx-n"><b>${esc(x.name)}</b><span class="thx-chips">${chip('대장',x.lead.t,x.lead.ch)}${chip('1위',x.best.t,x.best.ch)}<span class="thx-br" title="${x.n}종목 중 ${x.up}개 상승"><i style="width:${(x.up/x.n*100).toFixed(0)}%"></i></span><span class="thx-up">${x.up}/${x.n} 상승</span></span></span>
   ${cell(x.ch,mx,thKey==='ch')}${cell(x.w,mw,thKey==='w')}<span class="thx-c thx-dv${thKey==='dv'?' on':''}"><b>${money(x.dv)}</b><i class="thx-b"><i class="n" style="width:${((x.dv||0)/md*100).toFixed(0)}%"></i></i></span></summary>
   <table class="tbl"><tr><th>종목 (거래대금 순)</th><th class="r">거래대금</th><th class="r">1일</th><th class="r">1주</th></tr>${x.rows.map(r=>`<tr class="clickable" data-stock="${esc(r.t)}"><td><b>${esc(r.t)}</b>${r.t===x.lead.t?' <span class="tag">대장주</span>':''}<div class="sm">${esc(r.n)}</div></td><td class="r">${money(r.dv)}</td><td class="r">${pill(r.ch,1)}</td><td class="r">${pill(r.w,1)}</td></tr>`).join('')}</table>${window.chainIdx&&chainIdx(x.name)>=0?`<button class="vc-lk" style="margin:0 0 14px" data-vgo="${chainIdx(x.name)}">밸류체인 지도 보기 ›</button>`:''}</details>`).join('');}
$$('[data-ths]').forEach(b=>b.onclick=()=>{thKey=b.dataset.ths;$$('[data-ths]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderTh();});
renderTh();

// 테마별 기사 수: 작은 막대그래프를 같은 눈금으로 나란히
{const TN=J('tn-data'),box=$('#tn-list');
if(box&&TN.rows){const W=300,H=40,n=TN.dates.length,bw=W/n,mx=Math.max(5,...TN.rows.flatMap(r=>r.v.map(x=>x||0)));
  const dm=i=>`${+TN.dates[i].slice(5,7)}/${+TN.dates[i].slice(8)}`;
  const base=r=>{let i=n-1;while(i>=0&&r.v[i]==null)i--;return [i,`${r.v[i]}건`,`${dm(i)} · 평균 ${r.avg.toFixed(1)}건`];};
  box.innerHTML=TN.rows.map((r,k)=>{const [,a,b]=base(r);return `<div class="tn" data-k="${k}"><div class="tn-n"><b>${esc(r.name)}</b><span class="sm">${b}</span></div>
   <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${esc(r.name)} 기사 수: ${r.v.map((v,i)=>v==null?'':`${dm(i)} ${v}건`).filter(Boolean).join(', ')}"><line x1="0" x2="${W}" y1="${H-.5}" y2="${H-.5}" stroke="var(--line)"/>${r.v.map((v,i)=>v?`<rect x="${i*bw+1}" y="${H-1-v/mx*(H-4)}" width="${bw-2}" height="${v/mx*(H-4)}" rx="1.5" data-i="${i}"/>`:'').join('')}</svg><span class="tn-v">${a}</span></div>`;}).join('')+`<div class="tn tn-ax"><span class="tn-n"></span><span class="tn-d"><span>${dm(0)}</span><span>${dm(n-1)}</span></span><span class="tn-v"></span></div>`;
  $$('.tn[data-k]').forEach(el=>{const r=TN.rows[+el.dataset.k],sv=el.querySelector('svg'),nm=el.querySelector('.sm'),vl=el.querySelector('.tn-v');
    const show=e=>{const q=sv.getBoundingClientRect(),i=Math.min(n-1,Math.max(0,Math.floor((e.clientX-q.left)/q.width*n)));
      nm.textContent=dm(i)+(r.v[i]==null?' · 기록 없음':'');vl.textContent=r.v[i]==null?'-':r.v[i]+'건';sv.querySelectorAll('rect').forEach(x=>x.classList.toggle('on',+x.dataset.i===i));};
    const back=()=>{const [,a,b]=base(r);nm.textContent=b;vl.textContent=a;sv.querySelectorAll('.on').forEach(x=>x.classList.remove('on'));};
    sv.addEventListener('pointerdown',show);sv.addEventListener('pointermove',show);sv.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse')back();});});}}

// ── 뉴스 ──
let ncat='전체',nImp=false,nBrk=false;
// 묶인 기사는 대표만 보이고, 속보가 맨 위 (나머지는 최신순 그대로)
const NLEAD=NEWS.filter(n=>n.dup_of==null).sort((a,b)=>(b.brk?1:0)-(a.brk?1:0));
function renderNews(){const q=$('#nq').value.trim().toLowerCase();
  const rows=NLEAD.filter(n=>(!nBrk||n.brk)&&(ncat==='전체'||n.cat===ncat)&&(!nImp||n.imp>=3||n.top)&&(!q||(n.ko+n.title+(n.also||[]).map(a=>a.ko+a.title).join(' ')).toLowerCase().includes(q)));
  $('#n-count').textContent=`${rows.length}건 / 전체 ${NLEAD.length}건`+(NLEAD.length<NEWS.length?` (기사 ${NEWS.length}개를 묶음)`:'');
  $('#n-list').innerHTML=rows.map(n=>`<li><div class="t">${n.brk?`<span class="brk" title="${esc(n.brk)}">속보</span>`:''}${!n.brk&&(n.imp>=3||n.top)?'<span class="tag hot">중요</span>':''}<span class="tag">${esc(n.cat)}</span>${n.link?`<a href="${esc(n.link)}" target="_blank" rel="noopener">${esc(n.ko||n.title)}</a>`:esc(n.ko||n.title)}</div>
   ${n.why?`<div class="w">${esc(n.why)}</div>`:''}<div class="o">${esc(n.source)} ${esc((n.time||'').slice(11,16))} · ${esc(n.title)}</div>${n.more?`<details class="more"><summary>외 ${n.more}곳</summary>${n.also.map(a=>`<div class="o">${esc(a.source)} · <a href="${esc(a.link)}" target="_blank" rel="noopener">${esc(a.ko||a.title)}</a></div>`).join('')}</details>`:''}</li>`).join('')||`<li class="empty">${NEWS.length?(nBrk?'지금 조건에 맞는 속보가 없어요.':'조건에 맞는 뉴스가 없어요.'):noneOr('수집한 뉴스가 없어요.','뉴스')}</li>`;}
const ncats=['전체',...new Set(NEWS.map(n=>n.cat))];
$('#n-chips').innerHTML=ncats.map(c=>`<button class="chip" data-ncat="${esc(c)}" aria-pressed="${c==='전체'}">${esc(c)}</button>`).join('');
$$('[data-ncat]').forEach(b=>b.onclick=()=>{ncat=b.dataset.ncat;$$('[data-ncat]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderNews();});
$('#nq').addEventListener('input',renderNews);$('#n-imp').onchange=e=>{nImp=e.target.checked;renderNews();};$('#n-brk').onchange=e=>{nBrk=e.target.checked;renderNews();};

// ── 공시 ──
let fImp=true,fN=15,fForm='8-K';
function renderFil(){const q=$('#fq').value.trim().toUpperCase(),all=FILS[fForm]||[],is8k=fForm==='8-K';
  $('#form-desc').textContent=FORMS[fForm]||'';$('#f-imp-wrap').hidden=!is8k;
  const rows=all.filter(f=>(!is8k||!fImp||f.important)&&(!q||f.ticker.startsWith(q)||f.name.toUpperCase().includes(q)));
  $('#f-count').textContent=`${rows.length}건 / 전체 ${all.length}건`;
  $('#f-list').innerHTML=rows.slice(0,fN).map(f=>`<div class="row"><div class="nm stack"><span class="tick">${U[f.ticker]?`<a href="#" data-stock="${esc(f.ticker)}">${esc(f.ticker)}</a>`:esc(f.ticker)} <span class="mini" style="font-weight:400">${esc(f.name)}</span></span>
   <span>${is8k&&f.important?'<span class="tag hot">중요</span>':''}<span class="tag">${esc(f.form||fForm)}</span>${esc((f.items||[]).join(', '))}</span></div><div class="vl"><a href="${esc(f.link)}" target="_blank" rel="noopener">원문</a><div class="mini">${esc((f.time||'').slice(5,16).replace('T',' '))}</div></div></div>`).join('')
   ||`<p class="empty">${all.length?'조건에 맞는 공시가 없어요.':noneOr('최근 36시간 동안 이 종류의 공시가 없어요.','SEC 공시','공시 '+fForm)}</p>`;
  $('#f-more').hidden=rows.length<=fN;}
$('#fq').addEventListener('input',()=>{fN=15;renderFil();});$('#f-imp').onchange=e=>{fImp=e.target.checked;fN=15;renderFil();};
$("#f-more").onclick=()=>{fN+=40;renderFil();};
$$('[data-form]').forEach(b=>b.onclick=()=>{fForm=b.dataset.form;fN=40;$$('[data-form]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderFil();});

// ── 용어사전 ──
let cat='전체';
const norm=s=>s.toLowerCase().replace(/\s+/g,'');
function renderGL(){const q=norm($('#q').value);
  let items=GL.filter(g=>(cat==='전체'||g.c===cat)&&(!q||norm(g.t+g.e+g.d+(g.x||'')).includes(q)));
  if(q)items.sort((a,b)=>(norm(a.t+a.e).includes(q)?0:1)-(norm(b.t+b.e).includes(q)?0:1));
  $('#gcount').textContent=items.length+'개 용어';const box=$('#gl');box.innerHTML='';
  if(!items.length){box.innerHTML='<p class="empty" style="padding:14px 0">찾는 용어가 없어요. 영어 약어나 다른 낱말로 검색해 보세요.</p>';return;}
  const one=items.length===1;
  for(const g of items){const d=document.createElement('details');if(one)d.open=true;
    d.innerHTML='<summary><span class="gt"></span><span class="ge"></span></summary><div class="gd"><div class="dd"></div><div class="ex"><b>예시</b> <span class="xx"></span></div><div class="gc"></div></div>';
    d.querySelector('.gt').textContent=g.t;d.querySelector('.ge').textContent=g.e;d.querySelector('.dd').textContent=g.d;d.querySelector('.gc').textContent=g.c;
    if(g.x)d.querySelector('.xx').textContent=g.x;else d.querySelector('.ex').remove();box.appendChild(d);}}
function paintChips(){$$('[data-c]').forEach(c=>c.setAttribute('aria-pressed',c.dataset.c===cat));}
$$('[data-c]').forEach(c=>c.onclick=()=>{cat=c.dataset.c;paintChips();renderGL();});
$('#q').addEventListener('input',renderGL);


// ── 종목 페이지 ──
const REC={strong_buy:'강력 매수',buy:'매수',hold:'보유',underperform:'비중 축소',sell:'매도',none:'-'};
const pct100=v=>v==null?'-':(v*100).toFixed(1)+'%';
const xnum=(v,d=1)=>v==null?'-':Number(v).toFixed(d)+'배';
function finRow(label,term_,val){return `<div><span>${term_?term(label,term_):esc(label)}</span><span>${val}</span></div>`;}
async function loadStock(t){if(STK[t])return STK[t];try{const r=await fetch(META.base+'stocks/'+t+'.json',{cache:'no-cache'});if(r.ok)return await r.json();}catch(e){}return null;}
async function renderStock(t){const r=U[t];const box=$('#stock-body');if(!r){box.innerHTML='<div class="card"><p class="empty">목록에 없는 종목이에요.</p></div>';return;}
  box.innerHTML='<div class="card"><p class="loading">불러오는 중…</p></div>';
  const s=await loadStock(t)||{},f=s.fin||{},ko=s.ko||{};
  const hi=r.hi52||f.fiftyTwoWeekHigh,lo=f.fiftyTwoWeekLow;
  const pos=hi&&lo&&hi>lo?Math.max(0,Math.min(100,(r.p-lo)/(hi-lo)*100)):null;
  const ma=n=>r['ma'+n]?(r.p>r['ma'+n]?'위 ▲':'아래 ▼'):'-';
  const fil=FIL.filter(x=>x.ticker===t).slice(0,6).map(x=>`<li><span class="tag ${x.important&&(x.form||'').startsWith('8-K')?'hot':''}">${esc(x.form||'')}</span><a href="${esc(x.link)}" target="_blank" rel="noopener">${esc((x.items||[]).join(', ')||'공시 원문')}</a> <span class="mini">${esc((x.time||'').slice(5,10))}</span></li>`).join('');
  const nameKey=(r.n||'').split(/[ ,.]/)[0];
  const rx=new RegExp('\\b'+t+'\\b|'+(nameKey.length>3?nameKey:'$^'),'i');
  const nw=NEWS.filter(n=>rx.test(n.title)).slice(0,5).map(n=>`<li><div class="t">${n.link?`<a href="${esc(n.link)}" target="_blank" rel="noopener">${esc(n.ko||n.title)}</a>`:esc(n.ko||n.title)}</div><div class="o">${esc(n.source)}</div></li>`).join('');
  const o=hasOpt(t)?await getOpt(t):null;const earn=s.earn?`${s.earn.slice(5).replace('-','/')} ${esc(s.earn_when||'')}${s.earn_est?' (추정)':''}`:'-';
  const tgt=f.targetMeanPrice?`${num(f.targetMeanPrice)} (${((f.targetMeanPrice/r.p-1)*100).toFixed(0)}%)`:'-';
  const etf=!!r.etf;
  let h=`<div class="card"><div class="sp-head"><span class="tk2">${esc(t)}</span><span class="sub">${esc(r.n)}</span></div>
   <div class="sub">${esc(s.sector||r.s||'')}${s.industry?' · '+esc(s.industry):''}${f.fullTimeEmployees?' · 직원 '+Number(f.fullTimeEmployees).toLocaleString()+'명':''}</div>
   <div class="sp-price"><b>${num(r.p)}</b>${pill(r.ch)}</div>
   ${pos!=null?`<div class="range"><i style="left:${pos}%"></i></div><div class="scale"><span>52주 최저 ${num(lo)}</span><span>최고 ${num(hi)}</span></div>`:''}
   <div class="fin" style="margin-top:10px">${finRow('1주',null,pill(r.w,1))}${finRow('1달',null,pill(r.m1,1))}${finRow('3달',null,pill(r.m3,1))}${finRow('올해',null,pill(r.ytd,1))}
   ${finRow('거래대금','거래량 · 거래대금',money(r.dv))}${finRow('RSI','RSI (상대강도지수)',r.rsi?r.rsi.toFixed(0):'-')}${finRow('20일선',null,ma(20))}${finRow('50일선',null,ma(50))}${finRow('200일선',null,ma(200))}</div>
   <div class="links" style="margin-top:12px">${o?`<button class="primary" data-act="opt" data-sym="${t}">옵션 보기</button>`:''}<button data-act="addpf" data-sym="${t}">내 포트폴리오에 추가</button><button data-act="etfcalc" data-sym="${t}">적립식으로 계산</button><a href="https://finviz.com/quote.ashx?t=${t}" target="_blank" rel="noopener">차트 (finviz)</a>
   <a href="https://stockanalysis.com/${etf?'etf':'stocks'}/${t.toLowerCase()}/" target="_blank" rel="noopener">재무제표 원본</a><a href="https://www.tradingview.com/symbols/${t}/" target="_blank" rel="noopener">트레이딩뷰</a>
   ${s.website?`<a href="${esc(s.website)}" target="_blank" rel="noopener">회사 홈페이지</a>`:''}</div>${window.chainBadge?chainBadge(t):''}</div>`;
  if(s.px)h+=`<div class="card"><h2>1년 주가</h2>${chartPrice(s.px)}<h3>기간별 수익률 (S&P500과 비교)</h3>${chartReturns(r)}</div>`;
  h+='<div id="seas-card"></div>';
  if(ko.one||ko.how||s.summary){h+=`<div class="card"><h2>어떤 회사인가요?</h2>${ko.one?`<p style="font-weight:700;font-size:16px;margin:0 0 8px">${esc(ko.one)}</p>`:''}
   ${ko.how?`<h3>어떻게 돈을 버나요?</h3><p style="margin:0;line-height:1.75">${esc(ko.how)}</p>`:''}
   ${ko.know&&ko.know.length?`<h3>투자 전에 알아야 할 것</h3><ul class="reasons know">${ko.know.map(k=>`<li>${esc(k)}</li>`).join('')}</ul>`:''}
   ${s.summary?`<details class="more"><summary>영어 원문 소개 보기</summary><p class="sm" style="line-height:1.7">${esc(s.summary)}</p></details>`:''}
   <p class="note">한국어 설명은 회사 영어 소개를 바탕으로 AI가 정리했어요. 중요한 판단 전에는 10-K(연간보고서)를 확인하세요.</p></div>`;}
  const md=s.med||{},pc=v=>v==null?'-':(v*100).toFixed(1)+'%',xx=v=>v==null?'-':v.toFixed(1)+'배';
  if(!etf&&Object.keys(f).length){h+=`<div class="card"><h2>재무 한눈에 보기</h2>
   ${s.q&&s.q.length?`<h3>분기 실적</h3>${chartQuarter(s.q)}`:''}
   <h3>수익성 (매출 100원 중 남는 돈)</h3>${hbars([{label:'매출총이익률',v:f.grossMargins,med:md.grossMargins,fmt:pc},{label:'영업이익률',v:f.operatingMargins,med:md.operatingMargins,fmt:pc},{label:'순이익률',v:f.profitMargins,med:md.profitMargins,fmt:pc},{label:'ROE',v:f.returnOnEquity,med:md.returnOnEquity,fmt:pc}])}
   <h3>밸류에이션 (낮을수록 싸다)</h3>${hbars([{label:'PER',v:f.trailingPE,med:md.trailingPE,fmt:xx},{label:'선행 PER',v:f.forwardPE,med:md.forwardPE,fmt:xx},{label:'PSR',v:f.priceToSalesTrailing12Months,med:md.priceToSalesTrailing12Months,fmt:xx},{label:'EV/EBITDA',v:f.enterpriseToEbitda,med:md.enterpriseToEbitda,fmt:xx}])}
   ${f.totalCash||f.totalDebt?`<h3>현금 vs 부채</h3>${hbars([{label:'현금',v:f.totalCash,fmt:v=>money(v),color:'var(--call)'},{label:'총부채',v:f.totalDebt,fmt:v=>money(v),color:'var(--put)'},{label:'잉여현금흐름',v:f.freeCashflow,fmt:v=>money(v),color:'var(--accent)'}])}`:''}
   ${f.targetLowPrice?`<h3>애널리스트 목표가 범위</h3>${chartTarget(f,r.p)}`:''}
   <p class="note">검은 세로선은 같은 섹터 종목들의 중앙값이에요. 막대를 누르면 정확한 숫자가 나와요.</p></div>`;}
  if(!etf&&Object.keys(f).length){h+=`<div class="card"><h2>재무지표</h2>
   <h3>밸류에이션 (얼마나 비싼가)</h3><div class="fin">${finRow('시가총액','시가총액',money(r.c||f.marketCap))}${finRow('PER','PER (주가수익비율)',xnum(f.trailingPE))}${finRow('선행 PER','선행 PER',xnum(f.forwardPE))}
     ${finRow('PSR','PSR (주가매출비율)',xnum(f.priceToSalesTrailing12Months))}${finRow('PBR','PBR (주가순자산비율)',xnum(f.priceToBook))}${finRow('EV/EBITDA','EV/EBITDA',xnum(f.enterpriseToEbitda))}${finRow('PEG','PEG',f.trailingPegRatio?f.trailingPegRatio.toFixed(2):'-')}</div>
   <h3>수익성 (얼마나 잘 버나)</h3><div class="fin">${finRow('매출총이익률','매출총이익 · 총이익률',pct100(f.grossMargins))}${finRow('영업이익률','영업이익 · 영업이익률',pct100(f.operatingMargins))}${finRow('순이익률','순이익 · 순이익률',pct100(f.profitMargins))}
     ${finRow('ROE','ROE (자기자본이익률)',pct100(f.returnOnEquity))}${finRow('ROA','ROA (총자산이익률)',pct100(f.returnOnAssets))}</div>
   <h3>성장 (얼마나 크고 있나)</h3><div class="fin">${finRow('매출 성장률','매출',pct100(f.revenueGrowth))}${finRow('이익 성장률','EPS (주당순이익)',pct100(f.earningsGrowth))}
     ${finRow('매출 (12개월)','매출',money(f.totalRevenue))}${finRow('순이익 (12개월)','순이익 · 순이익률',money(f.netIncomeToCommon))}${finRow('EPS','EPS (주당순이익)',f.trailingEps!=null?num(f.trailingEps):'-')}${finRow('예상 EPS','컨센서스 (실적 예상치)',f.forwardEps!=null?num(f.forwardEps):'-')}</div>
   <h3>재무 건전성 (망할 위험)</h3><div class="fin">${finRow('현금','자산 · 부채 · 자본',money(f.totalCash))}${finRow('총부채','자산 · 부채 · 자본',money(f.totalDebt))}
     ${finRow('부채비율','부채비율',f.debtToEquity!=null?f.debtToEquity.toFixed(0)+'%':'-')}${finRow('유동비율','유동비율',f.currentRatio?f.currentRatio.toFixed(2):'-')}
     ${finRow('잉여현금흐름','잉여현금흐름 (FCF)',money(f.freeCashflow))}${finRow('영업현금흐름','영업현금흐름',money(f.operatingCashflow))}</div>
   <h3>주주환원</h3><div class="fin">${finRow('배당수익률','배당수익률',f.divYield!=null?f.divYield.toFixed(2)+'%':'없음')}${finRow('배당성향','배당성향',pct100(f.payoutRatio))}</div>
   <h3>시장의 평가</h3><div class="fin">${finRow('애널리스트 목표가',null,tgt)}${finRow('투자의견',null,(REC[f.recommendationKey||s.recommendationKey]||'-')+(f.numberOfAnalystOpinions?` (${f.numberOfAnalystOpinions}명)`:''))}
     ${finRow('공매도 비율','공매도 잔고 · 비율',pct100(f.shortPercentOfFloat))}${finRow('기관 보유','기관투자자',pct100(f.heldPercentInstitutions))}${finRow('내부자 보유','내부자 거래 (임원 매매)',pct100(f.heldPercentInsiders))}${finRow('베타','베타',f.beta?f.beta.toFixed(2):'-')}</div>
   <h3>다음 실적 발표</h3><div class="fin">${finRow('발표일 (미국)','실적 시즌',earn)}${estRows(s.est)}</div>${estHist(s.est)}
   <p class="note">출처: 야후파이낸스 (${esc(s.upd||'')} 기준). 성장률은 최근 분기의 전년 같은 분기 대비예요. 같은 업종 회사와 비교해서 보세요. 이름에 점선이 있으면 눌러서 뜻을 볼 수 있어요.</p></div>`;}
  else if(etf&&Object.keys(f).length){h+=`<div class="card"><h2>ETF 정보</h2><div class="fin">${finRow('운용 자산',null,money(f.totalAssets))}${finRow('운용보수','운용보수 (총보수)',f.netExpenseRatio!=null?f.netExpenseRatio.toFixed(2)+'%':'-')}
   ${finRow('분배금 수익률','배당수익률',f.yield!=null?(f.yield*100).toFixed(2)+'%':'-')}${finRow('운용사',null,esc(s.fundFamily||'-'))}${finRow('분류',null,esc(s.category||'-'))}</div></div>`;}
  else{h+=`<div class="card"><p class="empty">재무 정보를 아직 받지 못한 종목이에요. 하루에 160종목씩 채워지니 며칠 안에 나와요.</p></div>`;}
  if(o)h+=`<div class="card"><h2>옵션 요약</h2><div class="fin">${finRow('콜월','콜월',num(o.call_wall,1))}${finRow('풋월','풋월',num(o.put_wall,1))}${finRow('맥스페인','맥스페인',num(o.max_pain,1))}${finRow('예상 변동폭','예상 변동폭','±'+o.em_pct.toFixed(1)+'%')}${finRow('감마','감마 익스포저 (GEX)',o.gex_b>0?'플러스':'마이너스')}${finRow('풋/콜','풋/콜 비율',o.pc_oi.toFixed(2))}${finRow('IV 순위','IV 랭크 · IV 퍼센타일',o.iv_rank!=null?o.iv_rank+' / 100':'기록 중')}</div></div>`;
  h+=guCard(s.gu,t);
  h+=`<div class="card"><h2>최근 공시</h2>${fil?`<ul class="list">${fil}</ul>`:`<p class="empty">${noneOr('최근 36시간 동안 공시가 없어요.','SEC 공시','공시 8-K')}</p>`}<p class="note"><a href="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${t}&type=&owner=include" target="_blank" rel="noopener">SEC에서 전체 공시 보기</a></p></div>`;
  h+=`<div class="card"><h2>관련 뉴스</h2>${nw?`<ul class="list">${nw}</ul>`:'<p class="empty">오늘 수집한 뉴스 중에는 없어요.</p>'}</div>`;
  box.innerHTML=h;$('#sq').value='';bindPrice();if(window.drawSeas)drawSeas(t);}


// ── 이 종목을 가진 투자 대가 (13F, holders.py) ──
function guCard(g,t){if(!g)return '';const q=s=>`${s.slice(0,4)}년 ${Math.ceil(+s.slice(5,7)/3)}분기`,h=g.h,mx=Math.max(...h.map(x=>x[1]),1),usd=m=>m>=1000?`$${(m/1000).toFixed(1)}B`:m>=1?`$${m.toFixed(0)}M`:'$1M 미만';
  const cc=c=>c==='신규'||c[0]==='+'?'up':c[0]==='-'?'down':'';
  const rows=h.map(([n,w,m,c,p])=>{const k=/^(.*?) \((.*)\)$/.exec(n)||[0,n,''];return `<li><span><b>${esc(k[1])}</b><small>${esc(k[2])}${p!==g.asof?` · ${q(p)}`:''}</small></span><span class="gu-b"><i style="width:${Math.max(w/mx*100,1)}%"></i></span><b>${w<.1?'0.1% 미만':w.toFixed(1)+'%'}<small>${usd(m)}</small></b><span class="gu-c ${cc(c)}">${c==='신규'?'새로 삼':esc(c)||'-'}</span></li>`;}).join('');
  return `<div class="card"><h2>이 종목을 가진 투자 대가</h2>${h.length?`<p class="sub">살펴본 ${g.n}곳 중 <b>${h.length}곳</b>이 갖고 있어요. 막대와 %는 그 대가의 주식 가운데 ${esc(t)}의 비중이에요.</p><ul class="gu-l">${rows}</ul>`:`<p class="empty">살펴본 ${g.n}곳의 큰 보유 종목에는 없어요.</p>`}
   ${g.x.length?`<p class="sub" style="margin-top:10px">직전 분기에는 있었는데 다 판 곳: <b>${g.x.map(esc).join(', ')}</b></p>`:''}
   <p class="note">${q(g.asof)} 말 기준 13F 공시예요. 분기가 끝나고 최대 45일 뒤에 나와서 지금은 달라졌을 수 있어요. 오른쪽은 직전 분기보다 주식 수가 얼마나 바뀌었는지예요. 펀드마다 큰 순서로 300종목까지만 봐요. 옵션과 공매도는 빠져 있어요.${g.left?' 아직 종목 번호를 확인하지 못한 보유 종목이 있어서 빠진 곳이 있을 수 있어요.':''} <a href="#" onclick="openTab('funds',true);return false">투자 대가 화면 보기</a></p></div>`;}

// ── 종목 그래프 ──
const B=v=>Math.abs(v)>=1e9?(v/1e9).toFixed(1)+'B':(v/1e6).toFixed(0)+'M';
function sma(a,n){return a.map((_,i)=>i<n-1?null:a.slice(i-n+1,i+1).reduce((x,y)=>x+y,0)/n);}
function chartPrice(px){if(!px||!px.c||px.c.length<20)return '';
  const c=px.c,d=px.d,W=420,H=200,L=8,R=46,T=10,Bm=22,n=c.length,m50=sma(c,50),m200=sma(c,200);
  const all=c.concat(m50.filter(Boolean),m200.filter(Boolean)),lo=Math.min(...all)*0.98,hi=Math.max(...all)*1.02;
  const x=i=>L+i*(W-L-R)/(n-1),y=v=>T+(hi-v)/(hi-lo)*(H-T-Bm);
  const path=a=>a.map((v,i)=>v==null?'':`${a[i-1]==null?'M':'L'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const up=c[n-1]>=c[0];let g='';
  for(let k=0;k<4;k++){const v=lo+(hi-lo)*k/3;g+=`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${W-R+4}" y="${y(v)+4}" font-size="10.5" fill="var(--ink2)">${num(v,v>100?0:1)}</text>`;}
  const ticks=[0,Math.floor(n/3),Math.floor(2*n/3),n-1].map(i=>`<text x="${x(i)}" y="${H-6}" font-size="10.5" fill="var(--ink2)" text-anchor="${i===0?'start':i===n-1?'end':'middle'}">${esc(d[i].slice(2).replace(/-/g,'.'))}</text>`).join('');
  return `<div class="legend"><span><i style="background:var(--${up?'up':'down'})"></i>주가</span><span><i style="background:#f2a600"></i>50일선</span><span><i style="background:var(--ink2)"></i>200일선</span></div>
  <div class="pc" data-c='${JSON.stringify({c,d})}'><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="1년 주가 그래프">${g}${ticks}
  <path d="${path(m200)}" fill="none" stroke="var(--ink2)" stroke-width="1.5" stroke-dasharray="4 3"/><path d="${path(m50)}" fill="none" stroke="#f2a600" stroke-width="1.5"/>
  <path d="${path(c)}" fill="none" stroke="var(--${up?'up':'down'})" stroke-width="2"/>
  <line class="cx" x1="0" x2="0" y1="${T}" y2="${H-Bm}" stroke="var(--ink)" stroke-width="1" opacity="0"/><circle class="cd" r="4" fill="var(--ink)" opacity="0"/>
  <rect class="hit" x="${L}" y="0" width="${W-L-R}" height="${H}" fill="transparent"/></svg><div class="pc-tip mini"></div></div>`;}
function bindPrice(){$$('.pc').forEach(el=>{const {c,d}=JSON.parse(el.dataset.c),svg=el.querySelector('svg'),hit=el.querySelector('.hit'),cx=el.querySelector('.cx'),cd=el.querySelector('.cd'),tp=el.querySelector('.pc-tip');
  const W=420,H=200,L=8,R=46,T=10,Bm=22,n=c.length,m50=sma(c,50),m200=sma(c,200),all=c.concat(m50.filter(Boolean),m200.filter(Boolean)),lo=Math.min(...all)*0.98,hi=Math.max(...all)*1.02;
  const mv=e=>{const b=svg.getBoundingClientRect(),px=(e.clientX-b.left)/b.width*W,i=Math.max(0,Math.min(n-1,Math.round((px-L)/(W-L-R)*(n-1))));
    const X=L+i*(W-L-R)/(n-1),Y=T+(hi-c[i])/(hi-lo)*(H-T-Bm);cx.setAttribute('x1',X);cx.setAttribute('x2',X);cx.setAttribute('opacity',.35);cd.setAttribute('cx',X);cd.setAttribute('cy',Y);cd.setAttribute('opacity',1);
    tp.textContent=`${d[i]}  ${num(c[i])}  (1년 시작 대비 ${((c[i]/c[0]-1)*100).toFixed(1)}%)`;};
  hit.addEventListener('pointermove',mv);hit.addEventListener('pointerdown',mv);tp.textContent=`${d[0]} ~ ${d[n-1]}, 1년 ${((c[n-1]/c[0]-1)*100).toFixed(1)}%  (그래프를 누르면 그날 가격)`;});}
function hbars(items,opt={}){// items: [{label,v,med,fmt}]
  const vals=items.flatMap(i=>[i.v,i.med]).filter(v=>v!=null&&isFinite(v));if(!vals.length)return '';
  const mx=Math.max(...vals.map(Math.abs),1e-9),mn=Math.min(0,...vals),W=420,rh=34,lw=92,H=items.length*rh+6,span=(W-lw-60);
  const x0=lw+(mn<0?(-mn/(mx-mn))*span:0),sc=v=>v/(mn<0?(mx-mn):mx)*span;
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img"><line x1="${x0}" x2="${x0}" y1="0" y2="${H}" stroke="var(--line)"/>`;
  items.forEach((it,i)=>{const y=i*rh+4;if(it.v==null)return;const w=sc(it.v);
    s+=`<g data-tip="${esc(it.label)}: ${it.fmt(it.v)}${it.med!=null?`\n같은 섹터 중앙값: ${it.fmt(it.med)}`:''}"><rect x="0" y="${y-2}" width="${W}" height="${rh}" fill="transparent"/>
    <text x="${lw-6}" y="${y+16}" font-size="12.5" fill="var(--ink)" text-anchor="end">${esc(it.label)}</text>
    <rect x="${w>=0?x0:x0+w}" y="${y+5}" width="${Math.max(Math.abs(w),2)}" height="16" rx="4" fill="${it.color||'var(--accent)'}"/>
    ${it.med!=null?`<line x1="${x0+sc(it.med)}" x2="${x0+sc(it.med)}" y1="${y+1}" y2="${y+25}" stroke="var(--ink)" stroke-width="2.5"/>`:''}
    <text x="${Math.max(x0,x0+w)+6}" y="${y+18}" font-size="12" fill="var(--ink2)">${it.fmt(it.v)}</text></g>`;});
  return s+'</svg>'+(items.some(i=>i.med!=null)?'<div class="legend"><span><i style="background:var(--accent)"></i>이 종목</span><span><i style="background:var(--ink);width:3px"></i>같은 섹터 중앙값</span></div>':'');}
function chartQuarter(q){if(!q||!q.length)return '';const W=420,H=190,L=34,Bm=26,T=12,n=q.length,gw=(W-L-6)/n,bw=Math.min(22,gw/3);
  const vals=q.flatMap(x=>[x.rev||0,x.ni||0]),mx=Math.max(...vals,1),mn=Math.min(0,...vals),y=v=>T+(mx-v)/(mx-mn)*(H-T-Bm),y0=y(0);
  let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="분기 실적"><line x1="${L}" x2="${W}" y1="${y0}" y2="${y0}" stroke="var(--line)"/>`;
  q.forEach((x,i)=>{const cx=L+gw*i+gw/2,lab=x.d.slice(2,4)+'년 '+(Math.floor((+x.d.slice(5,7)-1)/3)+1)+'Q';
    if(x.rev!=null)s+=`<g data-tip="${lab} 매출 $${B(x.rev)}${x.oi!=null?`\n영업이익 $${B(x.oi)}`:''}"><rect x="${cx-bw-1}" y="${y(x.rev)}" width="${bw}" height="${Math.max(y0-y(x.rev),1)}" rx="3" fill="var(--down)" opacity=".75"/></g>`;
    if(x.ni!=null)s+=`<g data-tip="${lab} 순이익 $${B(x.ni)}${x.eps!=null?`\nEPS ${x.eps.toFixed(2)}`:''}"><rect x="${cx+1}" y="${Math.min(y(x.ni),y0)}" width="${bw}" height="${Math.max(Math.abs(y0-y(x.ni)),1)}" rx="3" fill="${x.ni>=0?'var(--call)':'var(--put)'}"/></g>`;
    s+=`<text x="${cx}" y="${H-8}" font-size="10.5" fill="var(--ink2)" text-anchor="middle">${lab}</text>`;});
  const last=q[n-1],prev=n>=5?q[0]:null;
  const yoy=prev&&prev.rev&&last.rev?` · 매출 1년 전 같은 분기 대비 ${((last.rev/prev.rev-1)*100).toFixed(1)}%`:'';
  return `<div class="legend"><span><i style="background:var(--down);opacity:.75"></i>매출</span><span><i style="background:var(--call)"></i>순이익</span><span><i style="background:var(--put)"></i>적자</span></div>${s}</svg><p class="mini" style="margin:4px 0 0">최근 분기 매출 $${last.rev?B(last.rev):'-'}, 순이익 $${last.ni!=null?B(last.ni):'-'}${yoy}</p>`;}
function chartTarget(f,p){if(!f.targetLowPrice||!f.targetHighPrice)return '';const lo=Math.min(f.targetLowPrice,p)*0.97,hi=Math.max(f.targetHighPrice,p)*1.03,W=420,x=v=>12+(v-lo)/(hi-lo)*(W-24);
  return `<svg viewBox="0 0 ${W} 70" role="img" aria-label="애널리스트 목표가 범위"><rect x="${x(f.targetLowPrice)}" y="26" width="${x(f.targetHighPrice)-x(f.targetLowPrice)}" height="10" rx="5" fill="var(--accent-soft)"/>
   <line x1="${x(f.targetMeanPrice)}" x2="${x(f.targetMeanPrice)}" y1="20" y2="42" stroke="var(--accent)" stroke-width="3"/><circle cx="${x(p)}" cy="31" r="6" fill="var(--ink)"/>
   <text x="${x(f.targetLowPrice)}" y="58" font-size="11" fill="var(--ink2)" text-anchor="middle">최저 ${num(f.targetLowPrice,0)}</text><text x="${x(f.targetHighPrice)}" y="58" font-size="11" fill="var(--ink2)" text-anchor="middle">최고 ${num(f.targetHighPrice,0)}</text>
   <text x="${x(f.targetMeanPrice)}" y="14" font-size="11" font-weight="700" fill="var(--accent)" text-anchor="middle">평균 ${num(f.targetMeanPrice,0)}</text><text x="${x(p)}" y="58" font-size="11" font-weight="700" fill="var(--ink)" text-anchor="middle">현재 ${num(p,0)}</text></svg>`;}
function chartReturns(r){const s=U.SPY||{};const ks=[['w','1주'],['m1','1달'],['m3','3달'],['ytd','올해']];
  const items=[];ks.forEach(([k,l])=>{if(r[k]!=null)items.push({label:l,v:r[k],med:s[k],fmt:v=>(v>0?'+':'')+v.toFixed(1)+'%',color:r[k]>=0?'var(--up)':'var(--down)'});});
  return hbars(items).replace('같은 섹터 중앙값','S&P500(SPY)').replace(/같은 섹터 중앙값/g,'S&P500');}


// ── 의회 의원 거래 ──
let cgF='all',cgN=20;
function renderCG(){if(!$('#cg-list'))return;const q=$('#cgq').value.trim().toLowerCase();
  const rows=CG.filter(r=>(cgF==='all'||r.party===cgF||r.chamber===cgF||r.type===cgF)&&(!q||(r.member+' '+r.ticker).toLowerCase().includes(q)));
  $('#cg-count').textContent=`${rows.length}건 / 전체 ${CG.length}건 (최근 신고 순)`;
  $('#cg-list').innerHTML=rows.slice(0,cgN).map(r=>`<div class="row"><div class="nm stack"><span><b>${esc(r.member)}</b> ${r.party?`<span class="tag ${r.party==='민주당'?'dem':r.party==='공화당'?'rep':''}">${esc(r.party)}</span>`:''}<span class="mini">${esc(r.chamber)} ${esc(r.state)}</span></span>
   <span>${r.ticker?(U[r.ticker]?`<a href="#" data-stock="${esc(r.ticker)}"><b>${esc(r.ticker)}</b></a>`:`<b>${esc(r.ticker)}</b>`):''} <span class="mini">${esc((r.asset||'').slice(0,40))}</span></span>
   <span class="mini">거래 ${esc(r.tx)} · 신고 ${esc(r.disc)}${r.perf!=null?` · 신고 후 ${r.perf>0?'+':''}${Number(r.perf).toFixed(1)}%`:''}</span></div>
   <div class="vl"><span class="tag ${r.type==='매수'?'hot':''}">${esc(r.type)}</span><div class="mini">${esc(r.amount)}</div></div></div>`).join('')||`<p class="empty">${CG.length?'조건에 맞는 거래가 없어요.':noneOr('자료가 없어요.','의회 거래')}</p>`;
  $('#cg-more').hidden=rows.length<=cgN;}
if($('#cg-list')){$$('[data-cgf]').forEach(b=>b.onclick=()=>{cgF=b.dataset.cgf;cgN=20;$$('[data-cgf]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderCG();});
  $('#cgq').addEventListener('input',()=>{cgN=20;renderCG();});$('#cg-more').onclick=()=>{cgN+=40;renderCG();};}

// ── 내 포트폴리오 (이 브라우저에만 저장) ──
const PFK='us-briefing-portfolio-v1';
let PF={h:[],usd:0,krw:0,cw:0},pfView='hold';
try{const raw=localStorage.getItem(PFK);if(raw)PF=Object.assign(PF,JSON.parse(raw));}catch(e){}
const savePF=()=>{try{localStorage.setItem(PFK,JSON.stringify(PF));}catch(e){}};
const COLORS=['#257de0','#f47230','#00b894','#f2a600','#ee7fac','#008a17','#6a4ce2','#ec4647'];
const fx=()=>FX||1400;
const won=v=>'₩'+Math.round(v).toLocaleString();
function pfCalc(){const rows=PF.h.map(h=>{const u=U[h.t]||{};const p=u.p||h.p||0;const v=p*h.q;
  return {...h,p,v,ch:u.ch,n:u.n||'',s:u.s||'기타',cost:h.c*h.q,pl:v-h.c*h.q,plp:h.c?(p/h.c-1)*100:null,day:u.ch!=null?v-v/(1+u.ch/100):0};});
  const cash=(+PF.usd||0)+(+PF.krw||0)/fx(),stock=rows.reduce((a,b)=>a+b.v,0),tot=stock+cash;
  rows.forEach(r=>r.wt=tot?r.v/tot*100:0);return {rows,cash,stock,tot};}
function donut(parts){const tot=parts.reduce((a,b)=>a+b.v,0);if(!tot)return '<p class="empty">보유 종목이나 현금을 넣으면 그래프가 나와요.</p>';
  let a=-Math.PI/2,s='<svg viewBox="0 0 200 200" class="donut" role="img" aria-label="비중 그래프">';
  parts.forEach((p,i)=>{const f=p.v/tot;if(f<=0)return;const a2=a+f*2*Math.PI-0.001,lg=f>0.5?1:0,R=90,r=56;
    const P=(ang,rr)=>`${100+rr*Math.cos(ang)},${100+rr*Math.sin(ang)}`;
    s+=`<path data-tip="${esc(p.l)} ${(f*100).toFixed(1)}%" d="M${P(a,R)} A${R},${R} 0 ${lg} 1 ${P(a2,R)} L${P(a2,r)} A${r},${r} 0 ${lg} 0 ${P(a,r)}Z" fill="${p.col}" stroke="var(--surface)" stroke-width="2"/>`;a=a2+0.001;});
  s+=`<text x="100" y="96" text-anchor="middle" font-size="13" fill="var(--ink2)">총 평가</text><text x="100" y="116" text-anchor="middle" font-size="16" font-weight="800" fill="var(--ink)">${money(tot)}</text></svg>`;
  return `<div class="donut-wrap">${s}<div class="dl">${parts.map(p=>`<div><i style="background:${p.col}"></i><span>${esc(p.l)}</span><b>${(p.v/tot*100).toFixed(1)}%</b></div>`).join('')}</div></div>`;}
function renderPF(){if(!$('#pf-rows'))return;const {rows,cash,stock,tot}=pfCalc();
  const cost=rows.reduce((a,b)=>a+b.cost,0),pl=stock-cost,day=rows.reduce((a,b)=>a+b.day,0);
  $('#pf-sum').innerHTML=`<div class="kv"><div><div class="k">총 평가금액</div><div class="v">${money(tot)}</div><div class="s">${won(tot*fx())}</div></div>
   <div><div class="k">평가손익</div><div class="v ${pl>=0?'up':'down'}">${pl>=0?'+':''}${money(pl)}</div><div class="s">${cost?((pl/cost)*100).toFixed(2)+'%':'-'} · ${won(pl*fx())}</div></div>
   <div><div class="k">오늘 변동</div><div class="v ${day>=0?'up':'down'}">${day>=0?'+':''}${money(day)}</div><div class="s">${stock?(day/(stock-day)*100).toFixed(2)+'%':'-'}</div></div>
   <div><div class="k">주식</div><div class="v">${money(stock)}</div><div class="s">${tot?(stock/tot*100).toFixed(1):0}%</div></div>
   <div><div class="k">현금</div><div class="v">${money(cash)}</div><div class="s">${tot?(cash/tot*100).toFixed(1):0}%</div></div>
   <div><div class="k">환율</div><div class="v">${num(fx(),0)}</div><div class="s">원/달러</div></div></div>`;
  $('#pf-rows').innerHTML=rows.length?`<div class="scroll"><table class="tbl pf"><tr><th>종목</th><th class="r">수량 / 평균가</th><th class="r">평가 / 손익</th><th class="r">비중 / 목표%</th><th></th></tr>`+
   rows.map((r,i)=>`<tr><td><a href="#" data-stock="${esc(r.t)}"><b>${esc(r.t)}</b></a><div class="mini">${U[r.t]?num(r.p):`<input class="pfi" data-i="${i}" data-k="p" type="number" inputmode="decimal" value="${r.p||''}" placeholder="현재가">`}</div><div>${pill(r.ch,1)}</div></td>
   <td class="r"><input class="pfi" data-i="${i}" data-k="q" type="number" inputmode="decimal" value="${r.q}" aria-label="수량"><input class="pfi" data-i="${i}" data-k="c" type="number" inputmode="decimal" value="${r.c}" aria-label="평균가" style="margin-top:4px"></td>
   <td class="r">${money(r.v)}<div class="mini ${r.pl>=0?'up':'down'}">${r.pl>=0?'+':''}${money(r.pl)}</div><div class="mini ${r.pl>=0?'up':'down'}">${r.plp!=null?(r.plp>0?'+':'')+r.plp.toFixed(1)+'%':'-'}</div></td>
   <td class="r">${r.wt.toFixed(1)}%<input class="pfi" data-i="${i}" data-k="w" type="number" inputmode="decimal" value="${r.w||''}" placeholder="목표" aria-label="목표 비중" style="margin-top:4px"></td>
   <td><button class="x" data-del="${i}" aria-label="삭제">×</button></td></tr>`).join('')+'</table></div>':'<p class="empty">아래에 티커, 수량, 평균 단가를 넣고 추가를 누르세요.</p>';
  $('#pf-usd').value=PF.usd||'';$('#pf-krw').value=PF.krw||'';$('#pf-cw').value=PF.cw||'';
  // 비중 그래프
  let parts;if(pfView==='hold'){const srt=rows.slice().sort((a,b)=>b.v-a.v);parts=srt.slice(0,7).map((r,i)=>({l:r.t,v:r.v,col:COLORS[i]}));
    const rest=srt.slice(7).reduce((a,b)=>a+b.v,0);if(rest)parts.push({l:'기타',v:rest,col:'#9aa3b2'});}
  else{const by={};rows.forEach(r=>by[r.s]=(by[r.s]||0)+r.v);parts=Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([l,v],i)=>({l,v,col:i<7?COLORS[i]:'#9aa3b2'}));}
  if(cash>0)parts.push({l:'현금',v:cash,col:'#c2c8d2'});$('#pf-chart').innerHTML=donut(parts);
  renderReb();if(window.renderCorr&&document.body.dataset.tab==='portfolio')renderCorr();}
function renderReb(){const {rows,cash,tot}=pfCalc();const add=+($('#pf-extra').value||0),nosell=$('#pf-nosell').checked,frac=$('#pf-frac').checked;
  const wsum=rows.reduce((a,b)=>a+(+b.w||0),0)+(+PF.cw||0);
  if(!rows.length){$('#pf-reb').innerHTML='';return;}
  if(!wsum){$('#pf-reb').innerHTML='<p class="empty">보유 종목 표의 "목표%"와 현금 목표 %를 넣으면 계산해요. 예: NVDA 40, QQQ 40, 현금 20</p>';return;}
  const T=tot+add;let out=rows.map(r=>{const tv=T*(+r.w||0)/wsum;return {...r,tv,diff:tv-r.v};});
  const cashT=T*(+PF.cw||0)/wsum;
  if(nosell){let avail=Math.max(0,cash+add-cashT);const need=out.filter(r=>r.diff>0).reduce((a,b)=>a+b.diff,0);
    out=out.map(r=>({...r,diff:r.diff>0&&need?Math.min(r.diff,avail*r.diff/need):0}));}
  let spent=0;
  const lines=out.map(r=>{let sh=r.p?r.diff/r.p:0;sh=frac?Math.round(sh*100)/100:Math.trunc(sh);const amt=sh*r.p;spent+=amt;const after=(r.v+amt)/T*100;
    return `<tr><td><b>${esc(r.t)}</b></td><td class="r">${r.wt.toFixed(1)}%</td><td class="r">${(+r.w||0)/wsum*100>0?((+r.w||0)/wsum*100).toFixed(1)+'%':'0%'}</td>
    <td class="r">${sh>0?`<span class="tag hot">매수</span> ${sh}주`:sh<0?`<span class="tag">매도</span> ${-sh}주`:'유지'}<div class="mini">${amt?(amt>0?'+':'')+money(amt):''}</div></td><td class="r">${after.toFixed(1)}%</td></tr>`;}).join('');
  const cashAfter=cash+add-spent;
  $('#pf-reb').innerHTML=`<div class="scroll"><table class="tbl"><tr><th>종목</th><th class="r">지금</th><th class="r">목표</th><th class="r">할 일</th><th class="r">조정 후</th></tr>${lines}
   <tr><td><b>현금</b></td><td class="r">${tot?(cash/tot*100).toFixed(1):0}%</td><td class="r">${((+PF.cw||0)/wsum*100).toFixed(1)}%</td><td class="r">${money(cashAfter)}<div class="mini">${won(cashAfter*fx())}</div></td><td class="r">${T?(cashAfter/T*100).toFixed(1):0}%</td></tr></table></div>
   ${cashAfter<0?'<p class="note" style="color:var(--up-text)">현금이 부족해요. 추가 입금액을 늘리거나 "팔지 않고 사기만"을 끄세요.</p>':''}`;}
function addPF(t,q,c,w){t=(t||'').trim().toUpperCase();if(!t)return;const ex=PF.h.find(h=>h.t===t);
  if(ex){const nq=ex.q+(+q||0);ex.c=nq?(ex.c*ex.q+(+c||0)*(+q||0))/nq:ex.c;ex.q=nq;if(w)ex.w=+w;}else PF.h.push({t,q:+q||0,c:+c||(U[t]?U[t].p:0),w:+w||0});savePF();renderPF();}
if($('#pf-rows')){
  searchBox($('#pf-t'),$('#pf-box'),t=>{$('#pf-t').value=t;$('#pf-q').focus();},()=>UNI);
  $('#pf-addbtn').onclick=()=>{addPF($('#pf-t').value,$('#pf-q').value,$('#pf-c').value,$('#pf-w').value);['#pf-t','#pf-q','#pf-c','#pf-w'].forEach(x=>$(x).value='');};
  $('#pf-rows').addEventListener('change',e=>{const i=e.target.dataset.i;if(i==null)return;PF.h[i][e.target.dataset.k]=+e.target.value||0;savePF();renderPF();});
  $('#pf-rows').addEventListener('click',e=>{const d=e.target.closest('[data-del]');if(d){PF.h.splice(+d.dataset.del,1);savePF();renderPF();}});
  [['#pf-usd','usd'],['#pf-krw','krw'],['#pf-cw','cw']].forEach(([id,k])=>$(id).addEventListener('change',e=>{PF[k]=+e.target.value||0;savePF();renderPF();}));
  ['#pf-extra','#pf-nosell','#pf-frac'].forEach(id=>$(id).addEventListener('input',renderReb));
  $$('[data-pv]').forEach(b=>b.onclick=()=>{pfView=b.dataset.pv;$$('[data-pv]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderPF();});
  $('#pf-export').onclick=()=>{$('#pf-io').value=JSON.stringify(PF);$('#pf-io').select();try{navigator.clipboard.writeText($('#pf-io').value);}catch(e){}};
  $('#pf-import').onclick=()=>{try{const x=JSON.parse($('#pf-io').value);if(x&&Array.isArray(x.h)){PF=Object.assign({h:[],usd:0,krw:0,cw:0},x);savePF();renderPF();$('#pf-io').value='가져왔어요.';}}catch(e){$('#pf-io').value='형식이 맞지 않아요. 내보내기로 만든 글자를 그대로 붙여 넣으세요.';}};
  $('#pf-clear').onclick=()=>{if(confirm('포트폴리오를 모두 지울까요?')){PF={h:[],usd:0,krw:0,cw:0};savePF();renderPF();}};}
document.addEventListener('click',e=>{const b=e.target.closest('[data-act="addpf"]');if(!b)return;openTab('portfolio',true);$('#pf-t').value=b.dataset.sym;$('#pf-q').focus();});

// ── 일정 ──
const TYPES={all:'전체',fed:'연준',econ:'경제지표',earn:'실적',holiday:'휴장',opex:'옵션 만기',etc:'기타'};
let calType='all',calView='list',calMonth=null,calSel=null,calN=21;
const ARC=new Set(META.archive||[]);  // 지난 브리핑이 저장된 날짜
const today=META.today||new Date().toISOString().slice(0,10);
const WD='일월화수목금토';
function evFilter(){return EV.filter(e=>calType==='all'||e.type===calType||(calType==='holiday'&&e.type==='holiday'));}
const eps=v=>v==null?'-':(v<0?'-$':'$')+Math.abs(v).toFixed(2);
function estRows(x){if(!x)return '';let h='';
  if(x.eps){const e=x.eps;h+=finRow('예상 EPS','EPS (주당순이익)',`<b>${eps(e.avg)}</b>${e.lo!=null?` <span class="mini">(${eps(e.lo)} ~ ${eps(e.hi)})</span>`:''}`);
    if(e.ya!=null)h+=finRow('1년 전 EPS',null,`${eps(e.ya)}${e.g!=null?` <span class="mini">(예상 성장 ${(e.g*100).toFixed(0)}%)</span>`:''}`);}
  if(x.rev){const r=x.rev;h+=finRow('예상 매출',null,`<b>${money(r.avg)}</b>${r.g!=null?` <span class="mini">(1년 전보다 ${(r.g*100).toFixed(0)}%)</span>`:''}`);}
  if(x.trend&&x.trend.d30){const c=(x.trend.now/x.trend.d30-1)*100;h+=finRow('예상치 30일 변화',null,`<span class="${c>0.5?'up':c<-0.5?'down':''}">${c>0?'+':''}${c.toFixed(1)}%</span> <span class="mini">${c>0.5?'올리는 중':c<-0.5?'내리는 중':'거의 그대로'}</span>`);}
  if(x.eps&&x.eps.n)h+=finRow('애널리스트 수',null,`${x.eps.n}명`);
  return h;}
function estChart(x,hs){const cols=hs.map(h=>({l:h.q.slice(2,4)+'.'+h.q.slice(5,7),e:h.est,a:h.act}));
  if(x.eps&&x.eps.avg!=null)cols.push({l:'이번 예상',e:x.eps.avg,lo:x.eps.lo,hi:x.eps.hi,nx:1});
  const vals=cols.flatMap(c=>[c.e,c.a,c.lo,c.hi]).filter(v=>v!=null);let mn=Math.min(...vals),mx=Math.max(...vals);const pad=(mx-mn||Math.abs(mx)||1)*.18;mn-=pad;mx+=pad;
  const W=340,H=190,top=22,bot=H-30,cw=W/cols.length,y=v=>top+(mx-v)/(mx-mn)*(bot-top);
  let g=`<line x1="0" x2="${W}" y1="${bot}" y2="${bot}" stroke="var(--line)"/>`;
  if(mn<0&&mx>0)g+=`<line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" stroke="var(--line)" stroke-dasharray="3 3"/>`;
  cols.forEach((c,i)=>{const cx=cw*i+cw/2;
    if(c.nx){g+=`<rect x="${cw*i+4}" y="4" width="${cw-8}" height="${bot-4}" rx="8" fill="var(--sunk)"/>`;
      if(c.lo!=null&&c.hi!=null)g+=`<line x1="${cx}" x2="${cx}" y1="${y(c.hi)}" y2="${y(c.lo)}" stroke="var(--ink2)" stroke-width="2"/><line x1="${cx-6}" x2="${cx+6}" y1="${y(c.hi)}" y2="${y(c.hi)}" stroke="var(--ink2)" stroke-width="2"/><line x1="${cx-6}" x2="${cx+6}" y1="${y(c.lo)}" y2="${y(c.lo)}" stroke="var(--ink2)" stroke-width="2"/>`;}
    g+=`<circle cx="${cx}" cy="${y(c.e)}" r="7" fill="#fff" stroke="var(--ink2)" stroke-width="2"/>`;
    if(c.a!=null){const up=c.a>=c.e,col=up?'var(--up-text)':'var(--down-text)';g+=`<circle cx="${cx}" cy="${y(c.a)}" r="7" style="fill:${col}"/><text x="${cx}" y="${y(Math.max(c.a,c.e))-12}" text-anchor="middle" font-size="12" font-weight="700" style="fill:${col}">${up?'▲':'▼'} ${eps(c.a)}</text>`;}
    else g+=`<text x="${cx}" y="${y(c.hi!=null?c.hi:c.e)-10}" text-anchor="middle" font-size="12" font-weight="700" fill="var(--ink)">${eps(c.e)}</text>`;
    g+=`<text x="${cx}" y="${H-10}" text-anchor="middle" font-size="12" fill="var(--ink2)"${c.nx?' font-weight="700"':''}>${esc(c.l)}</text>`;});
  return `<div class="est-c"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="분기별 예상 EPS와 실제 EPS 그래프">${g}</svg>
  <div class="est-lg"><span><i class="o"></i>예상(애널리스트 평균)</span><span><i class="u"></i>실제: 예상 넘음</span><span><i class="d"></i>실제: 못 미침</span>${x.eps&&x.eps.lo!=null?'<span><i class="r"></i>예상 범위(가장 낮은~높은)</span>':''}</div></div>`;}
function estHist(x){const hs=(x&&x.hist||[]).filter(h=>h.act!=null&&h.est!=null);if(!hs.length)return '';
  return `<h3>지난 실적: 예상 vs 실제</h3>${estChart(x,hs)}<table class="tbl est-h"><tr><th>분기</th><th>예상</th><th>실제</th><th>서프라이즈</th></tr>${hs.slice().reverse().map(h=>{const sp=h.sp!=null?h.sp:(h.est?(h.act/h.est-1)*100*Math.sign(h.est):null);return `<tr><td>${esc(h.q.slice(2,4)+'.'+h.q.slice(5,7))}</td><td>${eps(h.est)}</td><td>${eps(h.act)}</td><td class="${h.act>=h.est?'up':'down'}">${h.act>=h.est?'▲ 예상 넘음':'▼ 예상 못 미침'}${sp!=null?` (${sp>0?'+':''}${sp.toFixed(1)}%)`:''}</td></tr>`;}).join('')}</table>
  <p class="note">서프라이즈는 실제 EPS가 애널리스트 평균 예상보다 얼마나 높거나 낮았는지예요. 예상을 넘어도 주가가 내릴 수 있어요. 앞으로의 전망(가이던스)이 더 중요할 때가 많아요.</p>`;}
function evEst(x){if(!x)return '';
  if(x.rows){const ha=x.rows.some(r=>r.act);return `<div class="ev-fc"><span class="h">지표</span><span class="h">${ha?'실제':'예상'}</span><span class="h">이전</span>${x.rows.map(r=>{const a=parseFloat(r.fc),b=parseFloat(r.prev);const dir=isNaN(a)||isNaN(b)?'':a>b?'<span class="up">▲</span>':a<b?'<span class="down">▼</span>':'<span class="mini">=</span>';
    return `<span>${esc(r.n)}</span><span><b>${esc(r.act||r.fc||'-')}</b> ${r.act?'':dir}</span><span class="mini">${esc(r.prev||'-')}</span>`;}).join('')}</div>`;}
  const p=[];if(x.eps!=null)p.push('예상 EPS '+eps(x.eps));if(x.rev!=null)p.push('매출 '+money(x.rev));if(x.beat)p.push(`${x.bs?`<span class="bdots" title="지난 분기들 (왼쪽이 오래된 것)">${[...x.bs].map(c=>`<i class="${c==='1'?'u':'d'}"></i>`).join('')}</span> `:''}최근 ${x.beat.split('/')[1]}번 중 ${x.beat.split('/')[0]}번 예상 넘음`);return p.length?`<div class="ss est">${p.join(' · ')}</div>`:'';}
function evItem(e){return `<div class="ev imp${e.imp}${e.t?' clickable':''}" ${e.t?`data-go-stock="${esc(e.t)}"`:''}><i class="dot t-${e.type}"></i><div><div class="tt">${esc(e.title)}</div>${e.sub?`<div class="ss">${esc(e.sub)}</div>`:''}${evEst(e.x)}</div>${e.time?`<span class="tm2">${esc(e.time)}</span>`:''}</div>`;}
function dayLabel(d){const x=new Date(d+'T12:00:00');return `${x.getMonth()+1}월 ${x.getDate()}일 (${WD[x.getDay()]})`;}
function renderCal(){const evs=evFilter();const box=$('#cal-body');
  if(calView==='list'){const fut=evs.filter(e=>e.d>=today);const days=[...new Set(fut.map(e=>e.d))].slice(0,calN);
    let h='';for(const d of days){const items=fut.filter(e=>e.d===d);const earn=items.filter(e=>e.type==='earn'),rest=items.filter(e=>e.type!=='earn');
      h+=`<div class="cal-day${d===today?' today':''}">${dayLabel(d)}${d===today?' <span class="mini">오늘</span>':''}</div>`+rest.map(evItem).join('');
      if(earn.length){const big=earn.filter(e=>e.imp>=2),small=earn.filter(e=>e.imp<2);
        h+=big.map(evItem).join('')+(small.length?`<details class="more"><summary>그 밖의 실적 발표 ${small.length}곳</summary>${small.map(evItem).join('')}</details>`:'');}}
    box.innerHTML=h||'<p class="empty">예정된 일정이 없어요.</p>';
    if([...new Set(fut.map(e=>e.d))].length>calN)box.innerHTML+='<button class="more-btn" id="cal-more">더 보기</button>';
    const cm=$('#cal-more');if(cm)cm.onclick=()=>{calN+=21;renderCal();};}
  else{const base=calMonth||today.slice(0,7);const [y,m]=base.split('-').map(Number);
    const first=new Date(y,m-1,1),start=new Date(first);start.setDate(1-first.getDay());
    let h=`<div class="monthbar"><button data-mv="-1">이전</button><b>${y}년 ${m}월</b><button data-mv="1">다음</button></div><div class="grid">${[...WD].map(w=>`<div class="wd">${w}</div>`).join('')}`;
    for(let i=0;i<42;i++){const dt=new Date(start);dt.setDate(start.getDate()+i);const ds=`${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}-${String(dt.getDate()).padStart(2,'0')}`;
      const items=evs.filter(e=>e.d===ds);const top=items.filter(e=>e.type!=='earn').slice(0,2);const ne=items.filter(e=>e.type==='earn').length;
      h+=`<div class="cell${dt.getMonth()!==m-1?' out':''}${ds===today?' today':''}${ds===calSel?' sel':''}" data-day="${ds}"><div class="dn">${dt.getDate()}</div>
       <div class="dots">${[...new Set(items.map(e=>e.type))].map(t=>`<i class="t-${t}"></i>`).join('')}</div>
       ${top.map(e=>`<div class="lbl">${esc(e.title.replace('미국 증시 ','').replace(' (선물·옵션 동시 만기)',''))}</div>`).join('')}${ne?`<div class="lbl">실적 ${ne}곳</div>`:''}${ARC.has(ds)?'<div class="lbl arc">브리핑</div>':''}</div>`;}
    h+='</div><div id="cal-dayview"></div>';box.innerHTML=h;
    $$('[data-mv]').forEach(b=>b.onclick=()=>{const dt=new Date(y,m-1+Number(b.dataset.mv),1);calMonth=`${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,'0')}`;renderCal();});
    $$('[data-day]').forEach(c=>c.onclick=()=>{calSel=c.dataset.day;renderCal();});
    if(calSel){const items=evs.filter(e=>e.d===calSel);$('#cal-dayview').innerHTML=`<div class="cal-day">${dayLabel(calSel)}</div>`+(ARC.has(calSel)?`<a class="more-btn arc-btn" href="${META.base}archive/${calSel}.html">이날 브리핑 열기</a>`:'')+(items.map(evItem).join('')||'<p class="empty">일정이 없어요.</p>');}}
  $$('#cal-body [data-go-stock]').forEach(b=>b.onclick=()=>{openTab('stock',true);renderStock(b.dataset.goStock);});}
$('#cal-chips').innerHTML=Object.entries(TYPES).map(([k,v])=>`<button class="chip" data-ct2="${k}" aria-pressed="${k==='all'}">${k!=='all'?`<i class="dot t-${k}" style="display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px"></i>`:''}${v}</button>`).join('');
$$('[data-ct2]').forEach(b=>b.onclick=()=>{calType=b.dataset.ct2;$$('[data-ct2]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderCal();});
$$('[data-cv]').forEach(b=>b.onclick=()=>{calView=b.dataset.cv;$$('[data-cv]').forEach(x=>x.setAttribute('aria-pressed',x===b));renderCal();});

renderRank();renderScr();renderCal();renderCG();renderPF();$('[data-scr]')?.setAttribute('aria-pressed','true');renderNews();renderFil();paintChips();renderGL();
{const ks=Object.keys(STK);const big=ks.length?{t:ks[0]}:UNI.filter(r=>!r.etf&&r.c).sort((a,b)=>b.c-a.c)[0];if(big)renderStock(big.t);}
// 홈 화면에 추가해 앱처럼 쓸 때는 새로고침 단추가 없으므로, 오래 열어 둔 뒤 돌아오면 새 브리핑을 받음
{const born=Date.now(),app=matchMedia('(display-mode: standalone)').matches||navigator.standalone;
if(app)document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-born>2*3600e3)location.reload();});}
addEventListener('hashchange',()=>openTab(location.hash.slice(1),false));
openTab((location.hash||'#market').slice(1),false);
"""
