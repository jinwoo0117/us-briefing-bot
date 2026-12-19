"""'배당 시뮬레이션' 화면 동작: 내 포트(1년 배당 짐작) · 다가오는 배당 · 월별 지도.
app_js.py와 etf_js.py 다음에 실행됩니다 ($, esc, num, U, FX, getSer, man 등을 같이 씀). 자료는 div-data (dividends.py)."""

JS_DIV = r"""
const DV=J('div-data')||{},DI=DV.info||{},DUP=DV.up||[],DFX=FX||1400,TAX=.15;
const DCOL=['#c0392b','#e8a87c','#8fb3e3','#5b9e8f','#b48ad8','#e3c26b','#7f8c9a','#d77fa1'];
const DK='us-briefing-div-v1',DS={h:[{t:'SCHD',q:54},{t:'JEPI',q:33},{t:'JEPQ',q:34}],ex:true,unit:'q',tab:'pf',flt:'all',mine:false,upN:12,mapN:8};
try{const o=JSON.parse(localStorage.getItem(DK)||'{}');for(const k of ['h','ex','unit'])if(o[k]!=null)DS[k]=o[k];}catch(e){}
const saveD=()=>{try{localStorage.setItem(DK,JSON.stringify({h:DS.h,ex:DS.ex,unit:DS.unit}));}catch(e){}};
const DX={};  // 목록 밖 종목: 월간 파일(docs/etf)에서 만든 배당 정보
const dwon=v=>{v=Math.round(v);return Math.abs(v)>=1e4?man(v/1e4)+'원':v.toLocaleString()+'원';};
const freqOf=m=>{const n=m.filter(v=>v>0).length;return n>=10?'월배당':n>=4?'분기배당':n>=2?'반기배당':n===1?'연배당':'배당 없음';};
async function dInfo(t){if(DI[t])return DI[t];if(DX[t]!==undefined)return DX[t];
  const X=window.getSer?await getSer(t):null;if(!X||!X.d){DX[t]=null;return null;}
  const m=Array(12).fill(0);for(let i=Math.max(X.i0,X.end-11);i<=X.end;i++)m[i%12]+=X.d[i-X.i0]||0;
  // 이번 달 배당이 아직이면 작년 이번 달 값으로
  const cm=X.end%12,ly=X.end-12;if(!m[cm]&&ly>=X.i0)m[cm]=X.d[ly-X.i0]||0;
  const p=(U[t]&&U[t].p)||X.c[X.c.length-1],tot=m.reduce((a,b)=>a+b,0);
  return DX[t]={n:(U[t]&&U[t].n)||t,f:freqOf(m),m,p,y:p?tot/p*100:null,last:null};}
const dname=t=>(DI[t]&&DI[t].n)||(U[t]&&U[t].n)||t;
const dTip=t=>`<b class="tick" data-stock="${esc(t)}">${esc(t)}</b>`;

let dRun=0;
async function paintDiv(){const run=++dRun;
  $$('[data-dvt]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.dvt===DS.tab));
  ['pf','up','map'].forEach(k=>$('#dv-'+k).hidden=k!==DS.tab);
  if(DS.tab==='pf'){const inf={};for(const x of DS.h)inf[x.t]=await dInfo(x.t);if(run===dRun)paintPf(inf);}
  if(DS.tab==='up')paintUp();
  if(DS.tab==='map')paintMap();}

function paintPf(inf){const box=$('#dv-pf'),H=DS.h.map((x,i)=>({...x,i,I:inf[x.t]})),ok=H.filter(x=>x.I&&x.I.p);
  const mon=Array.from({length:12},(_,k)=>ok.map(x=>({x,v:x.I.m[k]*x.q*DFX}))),yr=ok.reduce((a,x)=>a+x.I.m.reduce((s,v)=>s+v,0)*x.q*DFX,0),val=ok.reduce((a,x)=>a+x.I.p*x.q*DFX,0);
  const mx=Math.max(...mon.map(c=>c.reduce((a,b)=>a+b.v,0)),1),cm=new Date().getMonth();
  const bars=mon.map((c,k)=>{const tot=c.reduce((a,b)=>a+b.v,0);return `<div class="dvb${k===cm?' now':''}" data-tip="${k+1}월 ${dwon(tot)} (세후 ${dwon(tot*(1-TAX))})\n${c.filter(z=>z.v).map(z=>`${z.x.t} ${dwon(z.v)}`).join('\n')||'배당 없음'}"><span class="dvb-v">${tot>=1e4?Math.round(tot/1e4)+'만':tot>=500?Math.round(tot/1e3)+'천':''}</span><div class="dvb-c">${c.map(z=>z.v?`<i style="height:${(z.v/mx*100).toFixed(1)}%;background:${DCOL[z.x.i%DCOL.length]}"></i>`:'').reverse().join('')}</div><span class="dvb-m">${k+1}월</span></div>`;}).join('');
  const unitQ=DS.unit==='q';
  const rows=H.map(x=>{const I=x.I,ann=I?I.m.reduce((a,b)=>a+b,0)*x.q*DFX:0,amt=I&&I.p?x.q*I.p*DFX/1e4:0;
    return `<div class="dvr"><i class="dvd" style="background:${DCOL[x.i%DCOL.length]}"></i><div class="dvn">${dTip(x.t)}<span class="nmline">${I?`${esc(I.f)}, 연 ${I.y==null?'-':I.y.toFixed(1)+'%'}`:'배당 자료가 아직 없어요'}</span></div>
     <label class="e-box dvq"><input type="number" inputmode="decimal" min="0" step="${unitQ?1:1}" value="${unitQ?x.q:Math.round(amt)}" data-dvq="${x.i}" aria-label="${esc(x.t)} ${unitQ?'수량':'금액(만 원)'}">${unitQ?'주':'만 원'}</label>
     <div class="dva"><b>${dwon(ann)}</b><span class="nmline">세후 ${dwon(ann*(1-TAX))}</span></div><button class="dvx" data-dvdel="${x.i}" aria-label="${esc(x.t)} 빼기">×</button></div>`;}).join('');
  const opts=[...new Set([...Object.keys(DI)])].sort((a,b)=>(DI[b].y||0)-(DI[a].y||0)).map(t=>`<option value="${esc(t)}">${esc(t)} ${esc(DI[t].n)} · 연 ${DI[t].y==null?'-':DI[t].y.toFixed(1)+'%'}</option>`).join('');
  box.innerHTML=`${DS.ex?`<p class="dv-ex"><b>예시 포트</b> 약 ${dwon(val)}어치를 담아 봤어요. 수량을 고치면 내 포트로 저장되고, 새로 담으면 내 종목만으로 시작해요.</p>`:''}
   <div class="kv dv-kv"><div><div class="k">1년 예상 배당</div><div class="v up">${dwon(yr)}</div><div class="s">세후 약 ${dwon(yr*(1-TAX))}</div></div>
   <div><div class="k">한 달 평균</div><div class="v">${dwon(yr/12)}</div><div class="s">세후 약 ${dwon(yr/12*(1-TAX))}</div></div>
   <div><div class="k">평가금액</div><div class="v">${dwon(val)}</div><div class="s">배당률 ${val?(yr/val*100).toFixed(1):'-'}%</div></div></div>
   <p class="sub">세금 약 <b>${dwon(yr*TAX)}</b> (미국 배당 15%, 일반 계좌)</p>
   ${ok.length?`<div class="dvbars" role="img" aria-label="달마다 받는 배당 막대">${bars}</div>`:''}
   <div class="dv-unit"><span class="mini">넣는 단위</span><div class="seg"><button data-dvu="q" aria-pressed="${unitQ}">주</button><button data-dvu="a" aria-pressed="${!unitQ}">금액</button></div></div>
   <div class="dvrows">${rows||'<p class="empty">아래에서 종목을 담아 보세요.</p>'}</div>
   <div class="dv-add"><input id="dv-t" list="dv-list" placeholder="티커 (예: SCHD, O)" autocomplete="off" aria-label="담을 종목"><datalist id="dv-list">${opts}</datalist>
   <label class="e-box"><input id="dv-n" type="number" inputmode="decimal" min="0" placeholder="${unitQ?'수량':'금액'}" aria-label="${unitQ?'수량':'금액(만 원)'}">${unitQ?'주':'만 원'}</label><button class="primary-btn" id="dv-addb">담기</button></div>
   <p class="e-info" id="dv-msg" role="status"></p>
   <div class="chips dv-quick">${Object.keys(DI).sort((a,b)=>(DI[b].y||0)-(DI[a].y||0)).slice(0,10).map(t=>`<button class="chip" data-dvpick="${esc(t)}">${esc(t)} <span class="mini">${DI[t].y==null?'':DI[t].y.toFixed(1)+'%'}</span></button>`).join('')}</div>`;}

async function addD(t,n){t=(t||'').trim().toUpperCase();n=+n;const msg=$('#dv-msg');
  if(!t)return;if(!(n>0)){msg.textContent='수량(또는 금액)을 넣어 주세요.';return;}
  const I=await dInfo(t);if(!I||!I.p){msg.textContent=`${t}의 배당 자료를 찾지 못했어요. 목록에 있는 종목을 골라 주세요.`;return;}
  const q=DS.unit==='q'?n:n*1e4/DFX/I.p;
  if(DS.ex){DS.h=[];DS.ex=false;}
  const old=DS.h.find(x=>x.t===t);if(old)old.q+=q;else DS.h.push({t,q});saveD();paintDiv();}

function flt(t){const I=DI[t];return DS.flt==='all'||(I&&I.f===(DS.flt==='m'?'월배당':'분기배당'));}
const filterBar=()=>`<div class="chips dv-flt">${[['all','전체'],['m','월배당'],['q','분기배당']].map(([k,v])=>`<button class="chip" data-dvf="${k}" aria-pressed="${DS.flt===k}">${v}</button>`).join('')}<button class="chip" data-dvmine aria-pressed="${DS.mine}">내 종목만</button></div>`;
const held=t=>DS.h.find(x=>x.t===t);
function paintUp(){const box=$('#dv-up'),W=['일','월','화','수','목','금','토'];
  const L=DUP.filter(u=>flt(u.t)&&(!DS.mine||held(u.t)));
  const shown=L.slice(0,DS.upN);let html='',last='';
  for(const u of shown){const dt=new Date(u.d+'T12:00:00'),h=held(u.t),one=u.a*DFX;
    const right=`<div class="dvu-a"><b class="${u.k==='pay'?'up':''}">${dwon(one)}</b><span class="nmline">${u.est?'예상, 직전':'1주'} $${num(u.a,u.a<1?4:2).replace(/0+$/,'').replace(/\.$/,'')}${h?` · 내 ${Math.round(h.q*10)/10}주 → <b>${dwon(one*h.q)}</b>`:''}</span></div>`;
    html+=`<div class="dvu${u.d!==last?' first':''}"><div class="dvu-d">${u.d!==last?`<b>${dt.getMonth()+1}.${dt.getDate()}</b><span>${W[dt.getDay()]}</span>`:''}</div>
     <span class="dvu-k ${u.k}">${u.k==='pay'?'입금':'배당락'}</span><div class="dvu-n">${dTip(u.t)}<span class="nmline">${esc(dname(u.t))}</span></div>${right}</div>`;last=u.d;}
  box.innerHTML=filterBar()+(html||`<p class="empty">${DS.mine?'내 종목의 배당이 앞으로 45일 안에는 없어요.':'앞으로 45일 안의 배당 자료가 없어요.'}</p>`)+(L.length>DS.upN?`<button class="more-btn" data-dvmore="upN">+${L.length-DS.upN}개 더보기</button>`:'')+
   '<p class="sub">배당락: 이 날부터 사면 이번 배당을 못 받아요(전날까지 사야 받아요). 입금: 배당이 계좌에 들어오는 날이에요. 미국 날짜 기준이에요.</p>';}
function paintMap(){const box=$('#dv-map'),cm=new Date().getMonth();
  const L=Object.keys(DI).filter(t=>flt(t)&&(!DS.mine||held(t))).sort((a,b)=>!!held(b)-!!held(a)||(DI[b].y||0)-(DI[a].y||0));
  const rows=L.slice(0,DS.mapN).map(t=>{const I=DI[t];return `<div class="dvm"><div class="dvn">${dTip(t)}<span class="nmline">${esc(I.f)} <b>연 ${I.y==null?'-':I.y.toFixed(1)+'%'}</b></span></div>
    <div class="dvm-g">${I.m.map((v,k)=>`<span class="${v>0?'on':''}${k===cm?' now':''}" title="${k+1}월${v>0?` 1주 $${num(v,3)}`:' 배당 없음'}">${k+1}</span>`).join('')}</div></div>`;}).join('');
  box.innerHTML=filterBar()+(rows||'<p class="empty">자료가 없어요.</p>')+(L.length>DS.mapN?`<button class="more-btn" data-dvmore="mapN">+${L.length-DS.mapN}개 더보기</button>`:'')+
   '<p class="sub">색칠된 달에 배당락이 있었어요(지난 12개월). 칸에 손가락이나 마우스를 올리면 1주당 금액이 나와요. 굵은 테두리는 이번 달이에요.</p>';}

let dInit=false;
function divStart(){if(dInit)return;dInit=true;const root=$('#p-dividend');
  root.addEventListener('click',e=>{let b;
    if(b=e.target.closest('[data-dvt]')){DS.tab=b.dataset.dvt;paintDiv();}
    else if(b=e.target.closest('[data-dvu]')){DS.unit=b.dataset.dvu;saveD();paintDiv();}
    else if(b=e.target.closest('[data-dvdel]')){DS.h.splice(+b.dataset.dvdel,1);DS.ex=false;saveD();paintDiv();}
    else if(b=e.target.closest('#dv-addb'))addD($('#dv-t').value,$('#dv-n').value);
    else if(b=e.target.closest('[data-dvpick]')){$('#dv-t').value=b.dataset.dvpick;$('#dv-n').focus();}
    else if(b=e.target.closest('[data-dvf]')){DS.flt=b.dataset.dvf;paintDiv();}
    else if(b=e.target.closest('[data-dvmine]')){DS.mine=!DS.mine;paintDiv();}
    else if(b=e.target.closest('[data-dvmore]')){DS[b.dataset.dvmore]+=20;paintDiv();}});
  root.addEventListener('change',async e=>{const i=e.target.dataset.dvq;if(i==null)return;const x=DS.h[+i],v=Math.max(0,+e.target.value||0);
    if(DS.unit==='q')x.q=v;else{const I=await dInfo(x.t);if(I&&I.p)x.q=v*1e4/DFX/I.p;}DS.ex=false;saveD();paintDiv();});
  root.addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.target.id==='dv-t'||e.target.id==='dv-n'))addD($('#dv-t').value,$('#dv-n').value);});
  paintDiv();}
if(document.body.dataset.tab==='dividend')divStart();
"""
