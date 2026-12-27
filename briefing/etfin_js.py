"""'ETF 속 보기' 화면: 두 ETF가 많이 담은 종목과 업종을 나란히 비교 (자료는 etf_hold.py). app_js.py·etf_js.py 다음에 실행."""

JS_ETFIN = r"""
(()=>{const D=J('ehold-data')||{},box=$('#eh');if(!box)return;
const have=t=>D[t]&&D[t].h.length,KEY='us-briefing-etfin-v1',GRID=['SPY','QQQ','VTI','SCHD','SOXX','SMH','XLK','JEPI'].filter(have);
if(!Object.keys(D).some(have)){box.innerHTML=`<div class="card"><h2>ETF 속 보기</h2><p class="empty">${META.failed.includes('ETF 구성')?FAILMSG:'자료가 아직 없어요. 다음 브리핑 때 채워져요.'}</p></div>`;return;}
let A='QQQ',B='SPY';try{const o=JSON.parse(localStorage.getItem(KEY)||'{}');if(D[o.a])A=o.a;if(o.b===''||D[o.b])B=o.b;}catch(e){}
if(!D[A])A=Object.keys(D).find(have);if(B&&!D[B])B='';
const f1=v=>v.toFixed(1),top=t=>D[t].h.reduce((s,x)=>s+x[2],0),SC=__SEC_COL__,ECAT=(ETF.cats||[]).map(c=>({...c,l:c.l.filter(t=>D[t])})).filter(c=>c.l.length);
let open_=false,cat='인기';if(!ECAT.some(c=>c.k===cat))cat=(ECAT[0]||{}).k;
// 상위 10종목끼리만 견줌: 같은 종목 수와 '적어도' 겹치는 비중(양쪽에서 작은 쪽을 더함)
function cmp(a,b){const m=new Map(D[b].h.map(x=>[x[0]||x[1],x[2]]));let n=0,w=0;for(const x of D[a].h){const y=m.get(x[0]||x[1]);if(y!=null){n++;w+=Math.min(x[2],y);}}return {n,w,same:new Set(D[a].h.map(x=>x[0]||x[1]).filter(k=>m.has(k)))};}
const chip=(t,c)=>`<span class="e-chip"><i style="background:${c}"></i>${esc(t)}<button data-ehdel="${esc(t)}" aria-label="${esc(t)} 빼기">×</button></span>`;
function picker(){const c=ECAT.find(x=>x.k===cat)||{l:[]},n=B?2:1;
  return `<div class="card e-in"><h2>ETF 속 보기</h2><div class="e-lab"><span>어떤 ETF를 · 2개까지 비교</span><span>${n}/2</span></div>
   <div class="e-sel">${chip(A,ECOL[0])}${B?chip(B,ECOL[1]):''}<button class="e-add" data-ehopen aria-expanded="${open_}">${open_?'목록 닫기':'+ ETF 고르기'}</button></div>
   ${open_?`<div class="e-pick"><div class="chips e-cats">${ECAT.map(x=>`<button class="chip" data-ehcat="${esc(x.k)}" aria-pressed="${x.k===cat}">${esc(x.k)}</button>`).join('')}</div><div class="e-items">${c.l.map(t=>{const on=t===A||t===B;return `<button class="e-it" data-ehpick="${esc(t)}" aria-pressed="${on}"><span><b>${esc(t)}</b><span class="nmline">${esc(ename(t))}</span></span><i>${on?'✓':''}</i></button>`;}).join('')}</div></div>`:'<p class="e-info">두 개를 담으면 얼마나 겹치는지 보여 줘요.</p>'}</div>`;}
function col(t,same,c,mx){const x=D[t],h=`<div class="sx-h"><span class="dot" style="background:${c}"></span>${esc(t)} <span class="eh-t">${x.h.length?`상위 ${x.h.length}종목이 전체의 ${f1(top(t))}%`:esc(ename(t))}</span></div>`;
  if(!x.h.length)return `<div>${h}<p class="empty">담은 종목이 나오지 않아요. 레버리지·금·코인·채권 ETF는 주식을 직접 담지 않거나 야후에 종목이 없어요.</p></div>`;
  return `<div>${h}${x.h.map(([s,n,w],i)=>{const u=U[s],bg=SC[u&&u.s]||'#8a93a3';
    return `<div class="sx-r${u?' clickable':''}"${u?` data-stock="${esc(s)}"`:''}><span class="sx-n">${i+1}</span><div class="sx-who"><i class="sx-av" style="background:${bg}">${esc((s||n).replace(/[^A-Za-z0-9]/g,'').slice(0,2).toUpperCase())}</i><div class="sx-nm"><div><b class="sx-tk">${esc(s||n)}</b>${same.has(s||n)?'<span class="sx-tag eh-both">둘 다</span>':''}</div><span>${s?esc(n):''}</span></div></div><div class="sx-v"><b>${f1(w)}%</b><div class="eh-b"><i style="width:${(w/mx*100).toFixed(1)}%;background:${c}"></i></div></div></div>`;}).join('')}</div>`;}
function sect(){const a=D[A].s||{},b=B?D[B].s||{}:{},ks=[...new Set([...Object.keys(a),...Object.keys(b)])].sort((x,y)=>Math.max(a[y]||0,b[y]||0)-Math.max(a[x]||0,b[x]||0)).filter(k=>Math.max(a[k]||0,b[k]||0)>=1);
  if(!ks.length)return '';const mx=Math.max(...ks.map(k=>Math.max(a[k]||0,b[k]||0)));
  const br=(v,c)=>`<div class="eh-sb"><div><i style="width:${((v||0)/mx*100).toFixed(1)}%;background:${c}"></i></div><b>${f1(v||0)}%</b></div>`;
  return `<div class="card"><h2>업종 비중</h2><div class="legend"><span><i style="background:${ECOL[0]}"></i>${esc(A)}</span>${B?`<span><i style="background:${ECOL[1]}"></i>${esc(B)}</span>`:''}</div>${ks.map(k=>`<div class="eh-s"><span>${esc(k)}</span><div>${br(a[k],ECOL[0])}${B?br(b[k],ECOL[1]):''}</div></div>`).join('')}</div>`;}
function grid(){if(GRID.length<3)return '';
  return `<div class="card eh-gc"><h2>한눈에 보는 겹침</h2><p class="sub">상위 10종목 가운데 같은 종목 수예요. 칸을 누르면 바로 비교해요.</p><table class="eh-g"><tr><th></th>${GRID.map(t=>`<th>${t}</th>`).join('')}</tr>${GRID.map(a=>`<tr><th>${a}</th>${GRID.map(b=>{if(a===b)return '<td><i class="me"></i></td>';const n=cmp(a,b).n,on=(a===A&&b===B)||(a===B&&b===A);
    return `<td><button data-eha="${a}" data-ehb="${b}" aria-pressed="${on}" aria-label="${a}와 ${b} 같은 종목 ${n}개" style="background:${n?`rgba(11,122,112,${(.1+n/10*.9).toFixed(2)})`:'var(--sunk)'};color:${n>=5?'#fff':'var(--ink)'}">${n}</button></td>`;}).join('')}</tr>`).join('')}</table></div>`;}
function paint(){try{localStorage.setItem(KEY,JSON.stringify({a:A,b:B}));}catch(e){}
  const both=B&&have(A)&&have(B),c=both?cmp(A,B):{n:0,w:0,same:new Set()},mx=Math.max(1,...D[A].h.map(x=>x[2]),...(B?D[B].h.map(x=>x[2]):[]));
  const k=both?Math.min(D[A].h.length,D[B].h.length):0,say=c.n===0?'많이 담은 종목은 서로 달라요. 함께 담으면 나눠 담는 효과가 더 커요.':c.n>=k*.9?'많이 담은 종목이 거의 같아요. 둘 다 사도 나눠 담는 효과는 작아요.':c.n>=k*.5?'많이 담은 종목이 절반 넘게 같아요. 함께 움직일 때가 많아요.':'일부 종목만 겹쳐요.';
  const res=both?`<div class="sub"><b>${esc(A)}</b> · <b>${esc(B)}</b> 각각 많이 담은 ${k}종목 가운데</div><div class="e-big">${c.n}개가 같아요</div><div class="e-sub">${say}</div>
    <div class="kv e-kv"><div><div class="k">겹치는 비중</div><div class="v">${f1(c.w)}% 이상</div><div class="s">상위 ${k}종목에서 확인된 값</div></div><div><div class="k">${esc(A)} 상위 ${D[A].h.length}종목</div><div class="v">${f1(top(A))}%</div><div class="s">1위 ${esc(D[A].h[0][0])} ${f1(D[A].h[0][2])}%</div></div><div><div class="k">${esc(B)} 상위 ${D[B].h.length}종목</div><div class="v">${f1(top(B))}%</div><div class="s">1위 ${esc(D[B].h[0][0])} ${f1(D[B].h[0][2])}%</div></div></div>`
   :have(A)?`<div class="sub"><b>${esc(A)}</b> · ${esc(ename(A))}</div><div class="e-big">상위 ${D[A].h.length}종목이 ${f1(top(A))}%</div>`:'';
  box.innerHTML=`<div class="e-grid eh-w"><div>${picker()}${grid()}</div><div><div class="card">${res}<div class="sx-2 eh-2${B?'':' one'}">${col(A,c.same,ECOL[0],mx)}${B?col(B,c.same,ECOL[1],mx):''}</div>
   <p class="note">출처: 야후파이낸스 (${esc(D[A].d)}에 받음). 상위 10종목까지만 공개돼서, 겹치는 비중은 그 안에서 확인된 최소한의 값이에요. 실제로는 더 많이 겹칠 수 있어요.</p></div>${sect()}</div></div>`;}
box.addEventListener('click',e=>{const q=s=>e.target.closest(s);let b;
  if(b=q('[data-eha]')){A=b.dataset.eha;B=b.dataset.ehb;paint();if(innerWidth<1000)scrollTo({top:0,behavior:'smooth'});}
  else if(q('[data-ehopen]')){open_=!open_;paint();}
  else if(b=q('[data-ehcat]')){cat=b.dataset.ehcat;paint();}
  else if(b=q('[data-ehdel]')){if(b.dataset.ehdel===A&&B){A=B;B='';}else if(b.dataset.ehdel===B)B='';else open_=true;paint();}
  else if(b=q('[data-ehpick]')){const t=b.dataset.ehpick;if(t===A){if(B){A=B;B='';}}else if(t===B)B='';else B=t;paint();}});
paint();})();
"""

CSS_ETFIN = """
/* ETF 속 보기: 적립식 계산기(.e-)와 서학개미 목록(.sx-) 모양을 같이 씀 */
@media (max-width:999px){.eh-w{display:flex;flex-direction:column}.eh-w>div{display:contents}.eh-gc{order:2}}
.eh-2{margin-top:14px}.eh-2.one{grid-template-columns:minmax(0,1fr)}.eh-t{font-weight:500;letter-spacing:0;margin-left:auto}
.eh-b{width:92px;height:4px;border-radius:2px;background:var(--track);overflow:hidden}.eh-b i{display:block;height:100%;border-radius:2px}
.eh-both{color:var(--accent);border-color:#bfe0db;background:var(--accent-soft)}
.eh-s{display:grid;grid-template-columns:88px minmax(0,1fr);gap:12px;align-items:center;padding:9px 0;border-bottom:1px solid var(--line)}.eh-s:last-child{border:0}.eh-s>span{font-size:13.5px;font-weight:600}
.eh-sb{display:grid;grid-template-columns:minmax(0,1fr) 48px;gap:10px;align-items:center;height:17px}.eh-sb>div{height:7px;border-radius:4px;background:var(--track);overflow:hidden}.eh-sb i{display:block;height:100%;border-radius:4px}.eh-sb b{font-size:12.5px;text-align:right;font-variant-numeric:tabular-nums}
.eh-g{border-collapse:separate;border-spacing:3px;width:100%;table-layout:fixed;margin-top:8px}.eh-g th{font-size:11.5px;font-weight:700;padding:3px 0;text-align:center}.eh-g td{padding:0}.eh-g .me{display:block;height:36px;border-radius:8px;background:repeating-linear-gradient(135deg,var(--sunk) 0 4px,#fff 4px 8px)}.eh-g button{display:block;border:0;width:100%;height:36px;border-radius:8px;font:inherit;font-size:14px;font-weight:700;cursor:pointer;padding:0}.eh-g button[aria-pressed=true]{box-shadow:0 0 0 2px var(--ink)}
"""
