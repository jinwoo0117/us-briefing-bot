"""'섞어 담기' 화면(도구 메뉴, #mix): 여러 ETF·주식을 비율대로 섞었다면 과거에 어땠을지 계산.
자료는 ETF 적립식과 같은 월간 가격(docs/etf/티커.json). etf_js.py 다음에 실행됨 (getSer, pc, ename, man, ymt, lenT, nice를 같이 씀)."""


def panel_mix(search_svg: str) -> str:
    seg = lambda a, items: "".join(f'<button data-{a}="{k}" aria-pressed="false">{v}</button>' for k, v in items)  # noqa: E731
    return ('<div class="mx-g"><div class="card"><h2>섞어 담기</h2><p class="sub" style="margin-top:-4px">비율대로 섞어서 한 번에 샀다면 과거에 어땠을지 계산해요.</p>'
            '<div class="chips" id="mx-pre"></div><div id="mx-rows"></div><div class="mx-s" id="mx-bar"></div><div class="mx-t"><span id="mx-sum" role="status"></span><button id="mx-fit" hidden>100%로 맞추기</button></div>'
            f'<div class="search">{search_svg}<input id="mx-q" type="search" placeholder="담을 종목 (예: TLT, 금, NVDA)" autocomplete="off" aria-label="담을 종목 검색"></div><div class="suggest" id="mx-box" hidden></div>'
            '<div class="e-row"><label><span>넣을 돈</span><span class="e-box"><input id="mx-amt" type="number" inputmode="numeric" min="1" step="100" aria-label="처음에 넣는 금액 (만 원)">만 원</span></label>'
            '<label><span>기간</span><select id="mx-yrs" class="e-box"><option value="3">3년</option><option value="5">5년</option><option value="10">10년</option><option value="20">20년</option><option value="0">가장 길게</option></select></label></div>'
            f'<div class="seg wide">{seg("mxr", (("1", "해마다 비율 맞추기"), ("0", "그대로 두기")))}</div><div class="seg wide">{seg("mxc", (("krw", "환율 포함"), ("usd", "달러 기준")))}</div></div>'
            '<div id="mx-out"></div></div>'
            '<div class="card"><p class="note"><b>지난 기록으로 계산한 참고용이며 투자 권유가 아니에요. 앞으로도 같다는 뜻이 아니에요. 세금과 수수료는 빠져 있어요.</b><br>'
            '배당은 받은 달에 다시 투자했다고 봤어요. 매달 마지막 거래일 가격으로 계산해서, 한 달 안에 크게 빠졌다가 돌아온 것은 안 보여요. 가장 늦게 생긴 종목에 맞춰 시작하는 달이 정해져요. '
            '"환율 포함"은 처음에 원화를 달러로 바꿔 사고 지금 환율로 되돌린 값이고, 2003년 12월부터만 계산할 수 있어요. 출처: 야후파이낸스 월간 가격.</p></div>')


JS_MIX = r"""
// ── 섞어 담기 (포트폴리오 백테스트) ──
const MXK='us-briefing-mix-v1',MXC=['#0b7a70','#d9641e','#7a4fd1','#c39a4b','#2f66cc','#c2477f'],
  MXP=[['주식 60 · 채권 40',[['SPY',60],['BND',40]]],['S&P500 + 나스닥',[['VOO',60],['QQQ',40]]],['성장 + 배당',[['QQQ',50],['SCHD',50]]],['주식 · 채권 · 금',[['SPY',50],['TLT',30],['GLD',20]]]],
  MX={w:[['VOO',60],['QQQ',40]],amt:1000,yrs:'10',reb:'1',cur:'krw'};
try{const o=JSON.parse(localStorage.getItem(MXK)||'{}');for(const k in MX)if(o[k]!=null)MX[k]=o[k];}catch(e){}
if(!Array.isArray(MX.w)||!MX.w.length)MX.w=[['VOO',60],['QQQ',40]];
const mxSave=()=>{try{localStorage.setItem(MXK,JSON.stringify(MX));}catch(e){}},mxTot=()=>MX.w.reduce((a,x)=>a+(+x[1]||0),0);
// S: [{X, w}] (w 합 1), from부터 n달. reb: 12달마다 비율을 처음대로. 돌려주는 path는 처음 1에서 시작
function mixRun(S,F,from,n,krw,reb){let u=S.map(s=>s.w/s.X.a[from-s.X.i0]);const path=[];
  for(let k=0;k<=n;k++){const p=S.map(s=>s.X.a[from+k-s.X.i0]);let v=u.reduce((a,q,i)=>a+q*p[i],0);
    if(reb&&k&&k%12===0)u=S.map((s,i)=>s.w*v/p[i]);
    path.push(v*(krw?F.c[from+k-F.i0]/F.c[from-F.i0]:1));}
  return mixStat(path,from);}
function mixStat(path,from){const n=path.length-1;let pk=path[0],pi=0,mdd=0,at=from,top=from,back=null;
  path.forEach((v,k)=>{if(v>=pk){pk=v;pi=k;}else if(v/pk-1<mdd){mdd=v/pk-1;at=from+k;top=from+pi;}});
  if(mdd){const h=path[top-from];for(let k=at-from;k<=n;k++)if(path[k]>=h){back=from+k;break;}}
  let bad=null;for(let k=12;k<=n;k++){const r=path[k]/path[k-12]-1;if(!bad||r<bad.r)bad={r,s:from+k-12};}
  const yr=[];let b=0;for(let k=1;k<=n;k++)if((from+k)%12===11||k===n){yr.push({y:Math.floor((from+k)/12),r:path[k]/path[b]-1,part:k-b<12});b=k;}
  return {path,ret:path[n]-1,cagr:path[n]**(12/n)-1,mdd,at,top,back,bad,yr};}
function mxPaint(){const T=mxTot();
  $('#mx-pre').innerHTML=MXP.map((p,i)=>`<button class="chip" data-mxp="${i}" aria-pressed="${JSON.stringify(p[1])===JSON.stringify(MX.w.map(x=>[x[0],+x[1]]))}">${esc(p[0])}</button>`).join('');
  $('#mx-rows').innerHTML=MX.w.map(([t,w],i)=>`<div class="mx-r"><i style="background:${MXC[i]}"></i><span style="min-width:0"><b>${esc(t)}</b><small>${esc(ename(t))}</small></span><span class="e-box"><input type="number" inputmode="numeric" min="0" max="100" value="${+w||0}" data-mxw="${i}" aria-label="${esc(t)} 비율 (%)">%</span><button data-mxd="${i}" aria-label="${esc(t)} 빼기">×</button></div>`).join('');
  mxSum();$$('[data-mxr]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mxr===MX.reb));$$('[data-mxc]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mxc===MX.cur));$('#mx-amt').value=MX.amt;$('#mx-yrs').value=MX.yrs;}
function mxSum(msg){const T=mxTot(),ok=Math.abs(T-100)<.01;$('#mx-bar').innerHTML=MX.w.map((x,i)=>`<i style="flex:${+x[1]||0};background:${MXC[i]}"></i>`).join('');
  $('#mx-sum').innerHTML=msg?esc(msg):`합계 <b class="${ok?'':'up'}">${+T.toFixed(1)}%</b>${ok?'':T<100?` · ${+(100-T).toFixed(1)}% 모자라요`:` · ${+(T-100).toFixed(1)}% 넘어요`}`;$('#mx-fit').hidden=ok||!T;}
let mxN=0;
async function mxCalc(){const run=++mxN,box=$('#mx-out'),T=mxTot(),no=m=>{box.innerHTML=`<div class="card"><p class="empty">${esc(m)}</p></div>`;};
  if(Math.abs(T-100)>=.01)return no('비율 합계를 100%로 맞추면 결과가 나와요.');
  const use=MX.w.map((x,i)=>({t:x[0],w:x[1]/100,c:MXC[i]})).filter(x=>x.w>0),F=await getSer('KRW=X'),SP=await getSer('SPY');
  for(const x of use)x.X=await getSer(x.t);
  if(run!==mxN)return;
  const lost=use.filter(x=>!x.X);if(lost.length)return no(`${lost.map(x=>x.t).join(', ')}은(는) 월간 가격 자료가 아직 없어요. 빼고 다시 해 보세요.`);
  const krw=MX.cur==='krw'&&!!F,lim=krw?[F]:[],all=[...use.map(x=>x.X),...lim],end=Math.min(...all.map(x=>x.end)),lo=Math.max(...all.map(x=>x.i0)),want=+MX.yrs*12;
  const from=want?Math.max(lo,end-want):lo,n=end-from;if(n<12)return no('겹치는 기록이 1년보다 짧아서 계산할 수 없어요.');
  const reb=MX.reb==='1',R=mixRun(use,F,from,n,krw,reb),one=x=>mixRun([{X:x,w:1}],F,from,n,krw,false),A=Math.max(1,+MX.amt||0);
  const solo=use.length>1?use.map(x=>({...x,r:one(x.X)})):[],hasSp=use.length===1&&use[0].t==='SPY',sp=SP&&SP.i0<=from&&SP.end>=end&&!hasSp?one(SP):null;
  const slow=use.reduce((a,x)=>x.X.i0>a.X.i0?x:a),warn=want&&n<want?`${slow.X.i0===lo?slow.t+'의':'환율'} 기록이 ${ymt(lo)}부터라서 ${lenT(n)}만 계산했어요.`:'',risky=use.filter(x=>lev(x.t));
  const row=(nm,c,r,b)=>`<tr><td>${c?`<i style="background:${c}"></i>`:''}${b?`<b>${nm}</b>`:nm}</td><td class="r ${ud(r.cagr)}">${pc(r.cagr,1)}</td><td class="r">${pc(r.mdd)}</td><td class="r">${r.bad?pc(r.bad.r):'-'}</td><td class="r">${man((1+r.ret)*A)}</td></tr>`;
  let say='';if(sp){const a=R.cagr-sp.cagr,b=R.mdd-sp.mdd,near=Math.abs(a)<.002;say=`S&P500만 샀을 때보다 해마다 ${near?'비슷하게 벌었고':`${Math.abs(a*100).toFixed(1)}%p ${a>0?'더':'덜'} 벌었고`}, 가장 크게 빠졌을 때는 ${Math.abs(b)<.01?'비슷했어요':`${Math.abs(b*100).toFixed(0)}%p ${b>0?'덜':'더'} 빠졌어요`}.`;}
  box.innerHTML=`<div class="card">${warn?`<p class="e-info">${esc(warn)}</p>`:''}<div class="sub">${ymt(from)}에 ${man(A)} 원을 넣고 ${lenT(n)} 지났다면</div>
   <div class="e-big ${ud(R.ret)}">${man((1+R.ret)*A)} 원</div><div class="e-sub">수익률 <b class="${ud(R.ret)}">${pc(R.ret)}</b> · 해마다 평균 <b class="${ud(R.cagr)}">${pc(R.cagr,1)}</b></div>${say?`<p class="sub" style="margin-top:8px">${say}</p>`:''}
   <div id="mx-chart" class="e-chart"></div><div class="legend"><span><i style="background:var(--accent);height:3px;width:14px"></i>섞어 담기</span>${sp?'<span><i style="background:#8a93a3;height:3px;width:14px"></i>S&P500 (SPY)</span>':''}<span><i class="e-dash"></i>넣은 돈</span></div>
   <div class="kv e-kv"><div><div class="k">가장 크게 빠졌을 때</div><div class="v down">${pc(R.mdd)}</div><div class="s">${R.mdd?`${ymt(R.top)} → ${ymt(R.at)}`:'없음'}</div></div>
    <div><div class="k">본전까지 걸린 시간</div><div class="v">${!R.mdd?'-':R.back?lenT(R.back-R.top):'아직'}</div><div class="s">${!R.mdd?'':R.back?ymt(R.back)+'에 회복':'아직 회복 못 했어요'}</div></div>
    <div><div class="k">가장 나빴던 1년</div><div class="v ${R.bad?ud(R.bad.r):''}">${R.bad?pc(R.bad.r):'-'}</div><div class="s">${R.bad?ymt(R.bad.s)+'부터 1년':''}</div></div></div>
   ${risky.length?`<p class="e-warn">주의: ${risky.map(x=>esc(x.t)).join(', ')}는 하루 단위로 배수를 맞추는 상품이라 오래 들고 있으면 손실이 매우 커질 수 있어요.</p>`:''}</div>
   <div class="card"><h2>해마다 수익률</h2><div id="mx-years" class="mx-y"></div>${solo.length||sp?`<h3>하나만 샀다면</h3><div class="scroll"><table class="tbl e-cmp mx-c"><tr><th>무엇을</th><th class="r">해마다</th><th class="r">최대 하락</th><th class="r">나쁜 1년</th><th class="r">지금 가치</th></tr>${row('섞어 담기','',R,1)}${solo.map(x=>row(esc(x.t),x.c,x.r)).join('')}${sp&&!use.some(x=>x.t==='SPY')?row('SPY','#8a93a3',sp):''}</table></div>`:''}</div>`;
  mxLast={R,sp,from,n,A};mxDraw();}
let mxLast=null;
function mxDraw(){const box=$('#mx-chart');if(!box||!mxLast||!box.clientWidth)return;const {R,sp,from,n,A}=mxLast,W=Math.max(280,box.clientWidth),H=W>560?270:210,T=16,B=22,ps=[R.path,...(sp?[sp.path]:[])];
  const mx=Math.max(...ps.flat())*A*1.04,mn=0,X=k=>2+k*(W-4)/n,Y=v=>T+(1-(v-mn)/(mx-mn))*(H-T-B),step=nice(mx/3);
  let g='';for(let v=step;v<mx;v+=step)g+=`<line x1="0" x2="${W}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="0" y="${Y(v)-4}" font-size="11" fill="var(--ink2)">${man(v)}</text>`;
  const ys=n>144?5:n>72?2:1;for(let k=1;k<n;k++){const m=from+k;if(m%12===0&&Math.floor(m/12)%ys===0&&X(k)>14&&X(k)<W-14)g+=`<text x="${X(k)}" y="${H-5}" font-size="11" fill="var(--ink2)" text-anchor="middle">${Math.floor(m/12)}</text>`;}
  const line=p=>p.map((v,k)=>(k?'L':'M')+X(k).toFixed(1)+','+Y(v*A).toFixed(1)).join('');
  box.innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="섞어 담기 ${man((1+R.ret)*A)} 원${sp?`, S&P500 ${man((1+sp.ret)*A)} 원`:''}">${g}<line x1="0" x2="${W}" y1="${H-B}" y2="${H-B}" stroke="var(--line)"/><line x1="0" x2="${W}" y1="${Y(A)}" y2="${Y(A)}" stroke="var(--ink2)" stroke-width="1.5" stroke-dasharray="5 4"/>
   ${sp?`<path d="${line(sp.path)}" fill="none" stroke="#8a93a3" stroke-width="1.8" stroke-linejoin="round"/>`:''}<path d="${line(R.path)}" fill="none" stroke="var(--accent)" stroke-width="2.4" stroke-linejoin="round"/><line class="cx" y1="${T}" y2="${H-B}" stroke="var(--ink)" opacity="0"/></svg><div class="e-tip" hidden></div>`;
  const svg=box.querySelector('svg'),cx=box.querySelector('.cx'),tp=box.querySelector('.e-tip');
  const mv=e=>{const r=svg.getBoundingClientRect(),k=Math.max(0,Math.min(n,Math.round((e.clientX-r.left)/r.width*n))),x=X(k);cx.setAttribute('x1',x);cx.setAttribute('x2',x);cx.setAttribute('opacity',.35);
    tp.innerHTML=`<b>${ymt(from+k)}</b><span><i style="background:var(--accent)"></i>섞어 담기<b>${man(R.path[k]*A)}</b></span>${sp?`<span><i style="background:#8a93a3"></i>S&P500<b>${man(sp.path[k]*A)}</b></span>`:''}`;tp.hidden=false;const w=tp.offsetWidth;tp.style.left=Math.max(0,Math.min(r.width-w,x>r.width/2?x-w-12:x+12))+'px';};
  svg.addEventListener('pointerdown',mv);svg.addEventListener('pointermove',mv);svg.addEventListener('pointerleave',()=>{tp.hidden=true;cx.setAttribute('opacity',0);});
  // 해마다 막대
  const yb=$('#mx-years'),V=R.yr,W2=Math.max(280,yb.clientWidth),H2=170,hi=Math.max(...V.map(y=>y.r),0),low=Math.min(...V.map(y=>y.r),0),t2=18,b2=low<0?34:20,Y2=v=>t2+(hi-v)/((hi-low)||1)*(H2-t2-b2),bw=W2/V.length,ev=Math.ceil(V.length/Math.floor(W2/38));
  yb.innerHTML=`<svg viewBox="0 0 ${W2} ${H2}" width="${W2}" height="${H2}" role="img" aria-label="해마다 수익률">${V.map((y,i)=>{const a=Math.min(Y2(y.r),Y2(0)),h=Math.max(Math.abs(Y2(y.r)-Y2(0)),1.5),bx=Math.min(bw*.68,46),x=i*bw+(bw-bx)/2;
    return `<g data-tip="${y.y}년${y.part?' (일부 달만)':''} ${pc(y.r,1)}"><rect x="${i*bw}" y="0" width="${bw}" height="${H2}" fill="transparent"/><rect class="${y.r<0?'d':'u'}" x="${x}" y="${a}" width="${bx}" height="${h}" rx="3"${y.part?' opacity=".45"':''}/>${bw>=30?`<text x="${i*bw+bw/2}" y="${y.r<0?a+h+12:a-4}" font-size="11" font-weight="700" text-anchor="middle" fill="var(--ink)">${pc(y.r)}</text>`:''}${i%ev?'':`<text x="${i*bw+bw/2}" y="${H2-3}" font-size="11" text-anchor="middle" fill="var(--ink2)">${bw<34?"'"+String(y.y).slice(2):y.y}</text>`}</g>`;}).join('')}<line x1="0" x2="${W2}" y1="${Y2(0)}" y2="${Y2(0)}" stroke="var(--ink2)" stroke-opacity=".5"/></svg>${V.some(y=>y.part)?'<p class="mini">옅은 막대는 그 해의 일부 달만 들어 있어요.</p>':''}`;}
let mxInit=false;
function mixStart(){if(mxInit){mxDraw();return;}mxInit=true;const go=()=>{mxSave();mxPaint();mxCalc();};
  $('#mx-pre').onclick=e=>{const b=e.target.closest('[data-mxp]');if(b){MX.w=MXP[+b.dataset.mxp][1].map(x=>[...x]);go();}};
  $('#mx-rows').addEventListener('click',e=>{const b=e.target.closest('[data-mxd]');if(!b)return;if(MX.w.length<2)return mxSum('적어도 한 종목은 있어야 해요.');MX.w.splice(+b.dataset.mxd,1);go();});
  $('#mx-rows').addEventListener('input',e=>{const i=e.target.dataset.mxw;if(i==null)return;MX.w[+i][1]=Math.max(0,Math.min(100,+e.target.value||0));mxSave();mxSum();mxCalc();});
  $('#mx-fit').onclick=()=>{const T=mxTot();let left=100;MX.w.forEach((x,i)=>{x[1]=i===MX.w.length-1?left:Math.min(left,Math.round(x[1]/T*100));left-=x[1];});go();};
  $$('[data-mxr]').forEach(b=>b.onclick=()=>{MX.reb=b.dataset.mxr;go();});$$('[data-mxc]').forEach(b=>b.onclick=()=>{MX.cur=b.dataset.mxc;go();});
  $('#mx-amt').onchange=e=>{MX.amt=Math.max(1,+e.target.value||1000);go();};$('#mx-yrs').onchange=e=>{MX.yrs=e.target.value;go();};
  searchBox($('#mx-q'),$('#mx-box'),t=>{if(MX.w.some(x=>x[0]===t))return mxSum(t+'은(는) 이미 담겨 있어요.');if(MX.w.length>=6)return mxSum('최대 6개까지 담을 수 있어요.');MX.w.push([t,Math.max(0,+(100-mxTot()).toFixed(1))]);go();},
    ()=>[...Object.keys(EN).filter(t=>!U[t]&&t!=='KRW=X').map(t=>({t,n:EN[t]})),...UNI.map(r=>EN[r.t]?{...r,n:`${EN[r.t]} · ${r.n}`}:r)]);
  let z;addEventListener('resize',()=>{clearTimeout(z);z=setTimeout(mxDraw,200);});mxPaint();mxCalc();}
if($('#p-mix').classList.contains('on'))mixStart();
"""
