"""'ETF 투자' 화면 동작: 적립식 계산기와 대표 ETF 목록. app_js.py 다음에 실행됩니다 ($, esc, num, pill, U 등을 같이 씀)."""

JS_ETF = r"""
// ── 적립식 계산 (화면과 상관없는 순수 계산) ──
const ymi=s=>{const [y,m]=s.split('-').map(Number);return y*12+m-1;},ymt=i=>`${Math.floor(i/12)}.${i%12+1}`;
function mkSer(x){return {i0:ymi(x.s),end:ymi(x.s)+x.c.length-1,c:x.c,a:x.a,d:x.d};}
// from 달부터 n번 매달 1씩 사고 n달 뒤 값을 봄. krw: 원화로 환전해 사고 다시 원화로 환산. reinv: 배당을 다시 투자(끄면 현금으로 모음)
function dcaRun(X,F,from,n,krw,reinv,pathToo){
  const k0=from-X.i0,fx=k=>krw?F.c[from+k-F.i0]:1;
  let sh=0,cash=0,ls=0,lc=0,peak=0,mdd=0,mddAt=from;const path=[],lf=fx(0);
  for(let k=0;k<=n;k++){const j=k0+k,p=reinv?X.a[j]:X.c[j],dv=reinv||!X.d?0:X.d[j],f=fx(k);
    if(k){cash+=sh*dv;lc+=ls*dv;}else ls=1/lf/p;
    if(k<n)sh+=1/f/p;
    const v=(sh*p+cash)*f,l=(ls*p+lc)*f;
    if(l>peak)peak=l;else if(l/peak-1<mdd){mdd=l/peak-1;mddAt=from+k;}
    if(pathToo)path.push(v);
    if(k===n)return {v,ret:v/n-1,lump:l-1,mdd,mddAt,path};}}
function rollAll(X,F,n,krw,reinv){const lo=Math.max(X.i0,krw?F.i0:-1e9),hi=Math.min(X.end,krw?F.end:1e9)-n,out=[];
  for(let s=lo;s<=hi;s++)out.push({s,r:dcaRun(X,F,s,n,krw,reinv).ret});return out;}

// ── 화면 ──
const ETF=J('etf-data'),EN=ETF.names||{},ER=ETF.rows||{},ECOL=['var(--s1)','var(--s2)','var(--s3)'];
const ename=t=>EN[t]||(U[t]?U[t].n:'')||t;
const lev=t=>(/-?\d+(\.\d+)?배/.exec(EN[t]||'')||[''])[0];
const COIN=new Set(((ETF.cats||[]).find(c=>c.k==='코인')||{l:[]}).l);
const man=v=>{v=Math.round(v);const s=v<0?'-':'';v=Math.abs(v);const e=Math.floor(v/1e4),r=v%1e4;return s+(e?`${e.toLocaleString()}억 ${r?r.toLocaleString()+'만':''}`.trim():v.toLocaleString()+'만');};
const pc=(v,d=0)=>(v>0?'+':v<0?'−':'')+Math.abs(v*100).toFixed(d).replace(/\B(?=(\d{3})+(?!\d))/g,',')+'%';
const ud=v=>v>0?'up':v<0?'down':'';
const EK='us-briefing-etf-v1',ES={sel:[{t:'QQQ',c:0},{t:'SPY',c:1}],amt:30,yrs:'10',cus:7,krw:true,reinv:true,cat:'인기',open:false,foc:null,lcat:'지수',sort:'y1',dir:-1};
try{const o=JSON.parse(localStorage.getItem(EK)||'{}');for(const k of ['sel','amt','yrs','cus','krw','reinv'])if(o[k]!=null)ES[k]=o[k];}catch(e){}
if(!Array.isArray(ES.sel)||!ES.sel.length)ES.sel=[{t:'QQQ',c:0}];
const saveE=()=>{try{localStorage.setItem(EK,JSON.stringify({sel:ES.sel,amt:ES.amt,yrs:ES.yrs,cus:ES.cus,krw:ES.krw,reinv:ES.reinv}));}catch(e){}};
const EC={};  // 받은 월간 자료
const EINL=J('etfin-data');
async function getSer(t){if(EC[t])return EC[t];let x=EINL[t];
  if(!x)try{const r=await fetch(META.base+'etf/'+(t==='KRW=X'?'KRW':t)+'.json',{cache:'no-cache'});if(r.ok)x=await r.json();}catch(e){}
  if(x&&x.c&&x.c.length>1)EC[t]=mkSer(x);return EC[t]||null;}
let eMsg='';
function pickE(t){t=t.toUpperCase();const i=ES.sel.findIndex(x=>x.t===t);eMsg='';
  if(i>=0){if(ES.sel.length>1)ES.sel.splice(i,1);else eMsg='적어도 한 종목은 있어야 해요.';}
  else if(ES.sel.length>=3)eMsg='최대 3개까지 비교할 수 있어요. 하나를 ×로 뺀 뒤 골라 주세요.';
  else{const used=ES.sel.map(x=>x.c);ES.sel.push({t,c:[0,1,2].find(c=>!used.includes(c))});ES.foc=t;}
  saveE();paintPick();calcE();paintList();}
function paintPick(){
  $('#e-cnt').textContent=ES.sel.length+'/3';
  $('#e-sel').innerHTML=ES.sel.map(x=>`<span class="e-chip"><i style="background:${ECOL[x.c]}"></i>${esc(x.t)}<button data-edel="${esc(x.t)}" aria-label="${esc(x.t)} 빼기">×</button></span>`).join('')+`<button class="e-add" id="e-add" aria-expanded="${ES.open}">${ES.open?'목록 닫기':'+ 종목 고르기'}</button>`;
  $('#e-msg').textContent=eMsg;$('#e-pick').hidden=!ES.open;
  if(ES.open)paintCat();}
function pickBtn(t){const on=ES.sel.some(x=>x.t===t);return `<button class="e-it" data-epick="${esc(t)}" aria-pressed="${on}"><span><b>${esc(t)}</b><span class="nmline">${esc(ename(t))}</span></span><i>${on?'✓':''}</i></button>`;}
function paintCat(){const q=$('#e-q').value.trim(),Q=q.toUpperCase(),c=(ETF.cats||[]).find(x=>x.k===ES.cat)||{l:[],note:''};
  $$('[data-ecat]').forEach(b=>b.setAttribute('aria-pressed',!q&&b.dataset.ecat===ES.cat));
  if(q){const all=[...new Set([...Object.keys(EN),...UNI.map(r=>r.t)])];
    const hit=all.filter(t=>t.startsWith(Q)||ename(t).toUpperCase().includes(Q)||(U[t]&&U[t].n.toUpperCase().includes(Q))).sort((a,b)=>(b===Q)-(a===Q)||b.startsWith(Q)-a.startsWith(Q)||((U[b]||{}).c||0)-((U[a]||{}).c||0)).slice(0,12);
    $('#e-note').textContent=hit.length?'검색 결과예요. 누르면 담기고 다시 누르면 빠져요.':'찾는 종목이 없어요. config.yaml의 etf_categories에 티커를 넣으면 다음 브리핑부터 쓸 수 있어요.';
    $('#e-warn').hidden=true;$('#e-items').innerHTML=hit.map(pickBtn).join('');return;}
  $('#e-note').textContent=c.note;$('#e-warn').hidden=!c.warn;$('#e-warn').textContent=c.warn?'주의: '+c.warn:'';
  $('#e-items').innerHTML=c.l.map(pickBtn).join('');}

let eRun=0,eLast=null;
async function calcE(){const run=++eRun,box=$('#e-out');if(!eLast)box.innerHTML='<div class="card"><p class="loading">계산 중…</p></div>';
  const F=await getSer('KRW=X'),S=[];
  for(const x of ES.sel)S.push({...x,X:await getSer(x.t)});
  if(run!==eRun)return;
  const bad=S.filter(x=>!x.X),ok=S.filter(x=>x.X),krw=ES.krw&&!!F;
  const warns=[];
  if(bad.length)warns.push(`${bad.map(x=>x.t).join(', ')}은(는) 월간 가격 자료가 아직 없어요. 며칠 안에 채워져요.`);
  if(ES.krw&&!F)warns.push('환율 자료를 불러오지 못해 달러 기준으로 계산했어요.');
  if(!ok.length){eLast=null;box.innerHTML=`<div class="card"><p class="empty">${esc(warns.join(' '))}</p></div>`;return;}
  const want=Math.max(1,Math.min(40,ES.yrs==='x'?+ES.cus||1:+ES.yrs))*12,end=Math.min(...ok.map(x=>x.X.end),krw?F.end:1e9);
  const young=ok.reduce((a,b)=>b.X.i0>a.X.i0?b:a),lo=Math.max(young.X.i0,krw?F.i0:-1e9),n=Math.min(want,end-lo);
  if(n<3){eLast=null;box.innerHTML=`<div class="card"><p class="empty">${esc(young.t)}은(는) 상장한 지 얼마 안 돼서 계산할 기록이 부족해요.</p></div>`;return;}
  if(n<want)warns.push((krw&&F.i0>young.X.i0?`원/달러 환율 기록이 ${ymt(F.i0)}부터라`:`${young.t} 기록이 ${ymt(young.X.i0)}부터라`)+` ${lenT(n)} 동안만 계산했어요.`);
  const from=end-n;
  for(const x of ok){x.r=dcaRun(x.X,F,from,n,krw,ES.reinv,true);
    x.fx=F&&from>=F.i0&&end<=F.end?dcaRun(x.X,F,from,n,true,ES.reinv).ret-dcaRun(x.X,F,from,n,false,ES.reinv).ret:null;}
  if(!ok.some(x=>x.t===ES.foc))ES.foc=ok[0].t;
  eLast={ok,F,n,from,end,krw,warns};paintE();}
const lenT=n=>(n>=12?Math.floor(n/12)+'년':'')+(n%12?(n>=12?' ':'')+n%12+'개월':'');
function paintE(){if(!eLast)return;const {ok,F,n,from,end,krw,warns}=eLast,A=Math.max(1,+ES.amt||0),f=ok.find(x=>x.t===ES.foc)||ok[0],r=f.r,inv=A*n;
  const risky=ok.filter(x=>lev(x.t)),coin=ok.filter(x=>COIN.has(x.t));
  const tabs=ok.length>1?`<div class="seg wide e-foc">${ok.map(x=>`<button data-efoc="${esc(x.t)}" aria-pressed="${x===f}"><i style="background:${ECOL[x.c]}"></i>${esc(x.t)}</button>`).join('')}</div>`:'';
  const cmp=ok.length>1?`<div class="scroll"><table class="tbl e-cmp"><tr><th>종목</th><th class="r">지금 가치</th><th class="r">수익률</th><th class="r">최대 하락</th><th class="r">일시불</th></tr>${ok.map(x=>`<tr><td><i style="background:${ECOL[x.c]}"></i><b>${esc(x.t)}</b></td><td class="r">${man(x.r.v*A)} 원</td><td class="r ${ud(x.r.ret)}">${pc(x.r.ret)}</td><td class="r">${pc(x.r.mdd)}</td><td class="r">${pc(x.r.lump)}</td></tr>`).join('')}</table></div>`:'';
  $('#e-out').innerHTML=`<div class="card">${tabs}
   ${warns.map(w=>`<p class="e-info">${esc(w)}</p>`).join('')}
   <div class="sub"><b>${esc(f.t)}</b>에 ${ymt(from)}부터 ${lenT(n)} 동안 매달 ${man(A)} 원씩 넣었다면</div>
   <div class="e-big ${ud(r.ret)}">${man(r.v*A)} 원</div>
   <div class="e-sub">넣은 돈 <b>${man(inv)} 원</b> · 수익 <b class="${ud(r.ret)}">${r.ret>=0?'+':'−'}${man(Math.abs(r.v*A-inv))} 원 (${pc(r.ret)})</b></div>
   <div id="e-chart" class="e-chart"></div>
   <div class="legend">${ok.map(x=>`<span><i style="background:${ECOL[x.c]};height:3px;width:14px"></i>${esc(x.t)}</span>`).join('')}<span><i class="e-dash"></i>넣은 돈</span></div>
   <div class="kv e-kv"><div><div class="k">가장 크게 빠졌을 때</div><div class="v down">${pc(r.mdd)}</div><div class="s">${r.mdd?ymt(r.mddAt)+', 월말 기준':'월말 기준'}</div></div>
    <div><div class="k">처음에 한 번에 넣었다면</div><div class="v ${ud(r.lump)}">${pc(r.lump)}</div><div class="s">${man((1+r.lump)*inv)} 원</div></div>
    <div><div class="k">환율 효과</div><div class="v ${f.fx==null?'':ud(f.fx)}">${f.fx==null?'-':pc(f.fx,1)+'p'}</div><div class="s">${f.fx==null?'환율 기록이 없는 기간':krw?'수익률에 들어 있어요':'수익률에서 뺐어요'}</div></div></div>
   ${cmp}
   ${risky.length?`<p class="e-warn">주의: ${risky.map(x=>`${esc(x.t)}(${lev(x.t).replace('-','−')})`).join(', ')}는 하루 단위로 배수를 맞추는 상품이에요. 지난 기간이 좋았어도 오르내림이 반복되면 손실이 매우 커질 수 있어요.</p>`:''}
   ${coin.length?`<p class="e-warn">주의: ${coin.map(x=>esc(x.t)).join(', ')}는 가격 변동이 매우 커요. 지난 기록이 좋았어도 앞으로 같다고 보기 어려워요.</p>`:''}</div>
   <div class="card" id="e-roll"></div>`;
  drawEChart();paintRoll(f,F,n,krw);}

function drawEChart(){const box=$('#e-chart');if(!box||!eLast)return;const {ok,n,from}=eLast,A=Math.max(1,+ES.amt||0),W=Math.max(280,box.clientWidth),H=W>560?280:210,T=16,B=22,L=2,R=2;
  const inv=k=>Math.min(k+1,n)*A,mx=Math.max(inv(n),...ok.flatMap(x=>x.r.path.map(v=>v*A)))*1.04,X=k=>L+k*(W-L-R)/n,Y=v=>T+(1-v/mx)*(H-T-B);
  const step=nice(mx/3);let g='';for(let v=step;v<mx;v+=step)g+=`<line x1="0" x2="${W}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="0" y="${Y(v)-4}" font-size="11" fill="var(--ink2)">${man(v)}</text>`;
  const yrs=n/12,ys=yrs>12?5:yrs>6?2:1;let tx='';
  if(n>=24){for(let k=0;k<=n;k++){const m=from+k;if(m%12===0&&Math.floor(m/12)%ys===0&&X(k)>14&&X(k)<W-14)tx+=`<text x="${X(k)}" y="${H-5}" font-size="11" fill="var(--ink2)" text-anchor="middle">${Math.floor(m/12)}</text>`;}}
  else tx=`<text x="0" y="${H-5}" font-size="11" fill="var(--ink2)">${ymt(from)}</text><text x="${W}" y="${H-5}" font-size="11" fill="var(--ink2)" text-anchor="end">${ymt(from+n)}</text>`;
  const path=fn=>{let s='';for(let k=0;k<=n;k++)s+=(k?'L':'M')+X(k).toFixed(1)+','+Y(fn(k)).toFixed(1);return s;};
  const ord=[...ok].sort((a,b)=>(a.t===ES.foc)-(b.t===ES.foc));
  box.innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${ok.map(x=>`${x.t} ${man(x.r.v*A)} 원`).join(', ')}, 넣은 돈 ${man(n*A)} 원">${g}${tx}<line x1="0" x2="${W}" y1="${H-B}" y2="${H-B}" stroke="var(--line)"/>
   <path d="${path(inv)}" fill="none" stroke="var(--ink2)" stroke-width="1.5" stroke-dasharray="5 4"/>${ord.map(x=>`<path d="${path(k=>x.r.path[k]*A)}" fill="none" stroke="${ECOL[x.c]}" stroke-width="2" stroke-linejoin="round"/>`).join('')}
   <line class="cx" y1="${T}" y2="${H-B}" stroke="var(--ink)" opacity="0"/>${ord.map(x=>`<circle class="cd" r="4.5" fill="${ECOL[x.c]}" stroke="var(--surface)" stroke-width="2" opacity="0"/>`).join('')}</svg><div class="e-tip" hidden></div>`;
  const svg=box.querySelector('svg'),cx=box.querySelector('.cx'),cds=[...box.querySelectorAll('.cd')],tp=box.querySelector('.e-tip');
  const mv=e=>{const q=svg.getBoundingClientRect(),k=Math.max(0,Math.min(n,Math.round((e.clientX-q.left)/q.width*n))),x=X(k);
    cx.setAttribute('x1',x);cx.setAttribute('x2',x);cx.setAttribute('opacity',.35);cds.forEach((c,i)=>{c.setAttribute('cx',x);c.setAttribute('cy',Y(ord[i].r.path[k]*A));c.setAttribute('opacity',1);});
    tp.innerHTML=`<b>${ymt(from+k)}</b>${[...ok].sort((a,b)=>b.r.path[k]-a.r.path[k]).map(o=>`<span><i style="background:${ECOL[o.c]}"></i>${esc(o.t)}<b>${man(o.r.path[k]*A)}</b></span>`).join('')}<span><i class="e-dash"></i>넣은 돈<b>${man(inv(k))}</b></span>`;
    tp.hidden=false;const w=tp.offsetWidth,px=x/W*q.width;tp.style.left=Math.max(0,Math.min(q.width-w,px>q.width/2?px-w-12:px+12))+'px';};
  const out=()=>{tp.hidden=true;cx.setAttribute('opacity',0);cds.forEach(c=>c.setAttribute('opacity',0));};
  svg.addEventListener('pointerdown',mv);svg.addEventListener('pointermove',mv);svg.addEventListener('pointerleave',out);}
function nice(v){const p=10**Math.floor(Math.log10(v)),m=v/p;return (m<1.5?1:m<3.5?2:m<7.5?5:10)*p;}

function paintRoll(f,F,n,krw){const all=rollAll(f.X,F,n,krw,ES.reinv),box=$('#e-roll'),h='<h2>언제 시작했어도 괜찮았을까?</h2>';
  if(all.length<6){box.innerHTML=h+`<p class="empty">${esc(f.t)}은(는) 기록이 짧아서 ${lenT(n)} 적립을 여러 번 겹쳐 볼 수 없어요. 기간을 줄이면 볼 수 있어요.</p>`;return;}
  const srt=[...all].sort((a,b)=>a.r-b.r),lo=srt[0],hi=srt[srt.length-1],m=srt.length,med=m%2?srt[(m-1)/2].r:(srt[m/2-1].r+srt[m/2].r)/2,win=all.filter(x=>x.r>0).length/m;
  const st=nice((hi.r-lo.r)/9||.01),b0=Math.floor(lo.r/st+1e-9),b1=Math.max(b0,Math.ceil(hi.r/st-1e-9)-1),bins=[];for(let b=b0;b<=b1;b++)bins.push({a:b*st,z:(b+1)*st,n:0});
  for(const x of all)bins[Math.max(0,Math.min(bins.length-1,Math.floor(x.r/st+1e-9)-b0))].n++;
  const W=Math.max(280,box.clientWidth-34),H=150,T=16,B=22,bw=W/bins.length,mx=Math.max(...bins.map(b=>b.n)),zero=b0<=0&&b1>=-1?-b0*bw:null,pd=st<.01?1:0,every=Math.ceil(bins.length/Math.floor(W/58));
  const bars=bins.map((b,i)=>{const hh=b.n/mx*(H-T-B),x=i*bw+1,w=Math.max(bw-2,1);return `<g data-tip="${pc(b.a,pd)} ~ ${pc(b.z,pd)}\n${m}번 중 ${b.n}번 (${(b.n/m*100).toFixed(0)}%)"><rect x="${i*bw}" y="0" width="${bw}" height="${H-B}" fill="transparent"/>${b.n?`<rect x="${x}" y="${H-B-Math.max(hh,2)}" width="${w}" height="${Math.max(hh,2)}" rx="3" fill="var(--${b.a<-1e-9?'down':'up'})"/>`:''}</g>`;}).join('');
  const ticks=bins.map((b,i)=>i%every?'':`<text x="${i*bw}" y="${H-6}" font-size="11" fill="var(--ink2)" text-anchor="${i?'middle':'start'}">${pc(b.a,pd)}</text>`).join('');
  box.innerHTML=h+`<p class="sub">${esc(f.t)}에 ${lenT(n)}씩 적립하는 것을, 시작하는 달을 ${ymt(all[0].s)}부터 ${ymt(all[m-1].s)}까지 바꿔 가며 <b>${m}번</b> 계산했어요. 막대가 높을수록 그런 결과가 많았다는 뜻이에요.</p>
   <svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="결과 분포. 최악 ${pc(lo.r)}, 중간값 ${pc(med)}, 최고 ${pc(hi.r)}">${bars}<line x1="0" x2="${W}" y1="${H-B}" y2="${H-B}" stroke="var(--line)"/>${zero!=null?`<line x1="${zero}" x2="${zero}" y1="4" y2="${H-B}" stroke="var(--ink)" stroke-dasharray="3 3"/><text x="${zero+(zero>W-70?-5:5)}" y="12" font-size="11" fill="var(--ink)" text-anchor="${zero>W-70?'end':'start'}">본전</text>`:''}${ticks}</svg>
   <div class="legend" style="margin-top:8px"><span><i style="background:var(--down)"></i>손실로 끝남</span><span><i style="background:var(--up)"></i>이익으로 끝남</span></div>
   <div class="kv e-kv4"><div><div class="k">최악</div><div class="v ${ud(lo.r)}">${pc(lo.r)}</div><div class="s">${ymt(lo.s)} 시작</div></div><div><div class="k">중간값</div><div class="v ${ud(med)}">${pc(med)}</div><div class="s">절반은 이보다 좋았어요</div></div>
   <div><div class="k">최고</div><div class="v ${ud(hi.r)}">${pc(hi.r)}</div><div class="s">${ymt(hi.s)} 시작</div></div><div><div class="k">이익으로 끝남</div><div class="v">${win>=1?'100':Math.min(99,Math.round(win*100))}%</div><div class="s">${m}번 중 ${all.filter(x=>x.r>0).length}번</div></div></div>
   ${m<60?'<p class="e-info">기록이 길지 않아 비슷한 시기가 많이 겹쳐요. 참고만 하세요.</p>':''}`;}

// 대표 ETF 목록
const ESORT={y1:['1년 수익률',-1],off:['고점 대비',1],er:['보수',1]};
function paintList(){const c=(ETF.cats||[]).find(x=>x.k===ES.lcat);if(!c){$('#el-list').innerHTML=`<p class="empty">${FAILMSG}</p>`;return;}
  $$('[data-elc]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.elc===ES.lcat));
  $$('[data-els]').forEach(b=>{const k=b.dataset.els,on=k===ES.sort,d=on?ES.dir:ESORT[k][1];b.setAttribute('aria-pressed',on);b.textContent=ESORT[k][0]+(k==='off'?(d>0?' 많이 내린 순':' 덜 내린 순'):(d>0?' 낮은 순':' 높은 순'));});
  $('#el-note').textContent=c.note;$('#el-warn').hidden=!c.warn;$('#el-warn').textContent=c.warn?'주의: '+c.warn:'';
  const rows=c.l.filter(t=>ER[t]).sort((a,b)=>{const x=ER[a][ES.sort],y=ER[b][ES.sort];return x==null?(y==null?0:1):y==null?-1:(x-y)*ES.dir;});
  const tg=(k,v,d)=>`<span class="e-tag">${k} <b class="${v==null?'':ud(v)}">${v==null?'-':pc(v/100,d)}</b></span>`;
  $('#el-list').innerHTML=rows.map(t=>{const r=ER[t],on=ES.sel.some(x=>x.t===t),mn=Math.min(...r.sp),mx=Math.max(...r.sp),W=64,H=24,
      d=r.sp.map((v,i)=>(i?'L':'M')+(i*(W-4)/(r.sp.length-1||1)+2).toFixed(1)+','+(2+(mx-v)/((mx-mn)||1)*(H-4)).toFixed(1)).join(''),up=r.sp[r.sp.length-1]>=0;
    return `<div class="el"><button class="el-m" data-stock="${esc(t)}"><span class="el-n"><b>${esc(t)}</b><span>${esc(r.n)}</span></span><svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true"><path d="${d}" fill="none" stroke="var(--${up?'up':'down'})" stroke-width="1.8" stroke-linejoin="round"/></svg><span class="el-p"><b>$${num(r.p)}</b>${pill(r.ch)}</span></button>
     <div class="el-t">${tg('1년',r.y1,1)}${tg('고점 대비',r.off,1)}${tg('12개월 적립',r.dca,1)}<span class="e-tag">${r.etf?`보수 <b>${r.er==null?'확인 중':r.er.toFixed(2)+'%'}</b>`:'개별 주식'}</span><button class="e-calc" data-ecalc="${esc(t)}" aria-pressed="${on}">${on?'계산기에 담김 ✓':'+ 계산기에 담기'}</button></div>
     ${r.lev?`<div class="e-lev">${r.lev.startsWith('-')?r.lev.replace('-','−')+' 인버스 · 지수가 내려야 오르는 상품이에요. 오래 들고 있기에 맞지 않아요':r.lev+' 레버리지 · 오래 들고 있으면 손실이 커질 수 있어요'}</div>`:''}</div>`;}).join('')||'<p class="empty">아직 자료가 없어요. 다음 브리핑 때 채워져요.</p>';}

let eInit=false;
function etfStart(){if(eInit){drawEChart();return;}eInit=true;
  $('#e-amt').value=ES.amt;$('#e-yrs').value=ES.yrs;$('#e-cus').value=ES.cus;$('#e-reinv').checked=ES.reinv;
  const sync=()=>{$('#e-cusw').hidden=ES.yrs!=='x';$$('[data-ecur]').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.ecur==='krw')===ES.krw));};sync();
  $('#e-sel').addEventListener('click',e=>{const d=e.target.closest('[data-edel]');if(d)return pickE(d.dataset.edel);if(e.target.closest('#e-add')){ES.open=!ES.open;paintPick();}});
  $('#e-items').addEventListener('click',e=>{const b=e.target.closest('[data-epick]');if(b)pickE(b.dataset.epick);});
  $$('[data-ecat]').forEach(b=>b.onclick=()=>{ES.cat=b.dataset.ecat;$('#e-q').value='';paintCat();});
  $('#e-q').addEventListener('input',paintCat);
  $('#e-amt').addEventListener('input',e=>{ES.amt=Math.max(1,Math.min(100000,+e.target.value||1));saveE();paintE();});
  $('#e-yrs').onchange=e=>{ES.yrs=e.target.value;saveE();sync();calcE();};
  $('#e-cus').addEventListener('input',e=>{ES.cus=Math.max(1,Math.min(40,Math.round(+e.target.value)||1));saveE();calcE();});
  $$('[data-ecur]').forEach(b=>b.onclick=()=>{ES.krw=b.dataset.ecur==='krw';saveE();sync();calcE();});
  $('#e-reinv').onchange=e=>{ES.reinv=e.target.checked;saveE();calcE();};
  $('#e-out').addEventListener('click',e=>{const b=e.target.closest('[data-efoc]');if(b){ES.foc=b.dataset.efoc;paintE();}});
  $$('[data-elc]').forEach(b=>b.onclick=()=>{ES.lcat=b.dataset.elc;paintList();});
  $$('[data-els]').forEach(b=>b.onclick=()=>{const k=b.dataset.els;if(ES.sort===k)ES.dir*=-1;else{ES.sort=k;ES.dir=ESORT[k][1];}paintList();});
  $('#el-list').addEventListener('click',e=>{const b=e.target.closest('[data-ecalc]');if(b){pickE(b.dataset.ecalc);if(eMsg)scrollTo({top:0,behavior:'smooth'});}});
  paintPick();paintList();calcE();}
let ez;addEventListener('resize',()=>{clearTimeout(ez);ez=setTimeout(()=>{if(eInit&&document.body.dataset.tab==='etf')paintE();},200);});
document.addEventListener('click',e=>{const b=e.target.closest('[data-act="etfcalc"]');if(!b)return;closeSheet();if(!ES.sel.some(x=>x.t===b.dataset.sym)){if(ES.sel.length>=3)ES.sel.pop();const u=ES.sel.map(x=>x.c);ES.sel.push({t:b.dataset.sym,c:[0,1,2].find(c=>!u.includes(c))});}
  ES.foc=b.dataset.sym;saveE();openTab('etf',true);paintPick();calcE();paintList();});
if(document.body.dataset.tab==='etf')etfStart();
"""
