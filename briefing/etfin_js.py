"""'ETF 속 보기' 화면: 두 ETF가 많이 담은 종목과 업종을 나란히 비교 (자료는 etf_hold.py). app_js.py·etf_js.py 다음에 실행."""

JS_ETFIN = r"""
(()=>{const D=J('ehold-data')||{},box=$('#eh');if(!box)return;
const have=t=>D[t]&&D[t].h.length,KEY='us-briefing-etfin-v1',GRID=['SPY','QQQ','VTI','SCHD','SOXX','SMH','XLK','JEPI'].filter(have);
if(!Object.keys(D).some(have)){box.innerHTML=`<div class="card"><h2>ETF 속 보기</h2><p class="empty">${META.failed.includes('ETF 구성')?FAILMSG:'자료가 아직 없어요. 다음 브리핑 때 채워져요.'}</p></div>`;return;}
let A='QQQ',B='SPY';try{const o=JSON.parse(localStorage.getItem(KEY)||'{}');if(D[o.a])A=o.a;if(o.b===''||D[o.b])B=o.b;}catch(e){}
if(!D[A])A=Object.keys(D).find(have);if(B&&!D[B])B='';
const f1=v=>v.toFixed(1),top=t=>D[t].h.reduce((s,x)=>s+x[2],0);
// 상위 10종목끼리만 견줌: 같은 종목 수와 '적어도' 겹치는 비중(양쪽에서 작은 쪽을 더함)
function cmp(a,b){const m=new Map(D[b].h.map(x=>[x[0]||x[1],x[2]]));let n=0,w=0;for(const x of D[a].h){const y=m.get(x[0]||x[1]);if(y!=null){n++;w+=Math.min(x[2],y);}}return {n,w,same:new Set(D[a].h.map(x=>x[0]||x[1]).filter(k=>m.has(k)))};}
const opts=(sel,none)=>{const seen=new Set();return (none?`<option value="">비교 안 함</option>`:'')+(ETF.cats||[]).map(c=>{const l=c.l.filter(t=>D[t]&&!seen.has(t));l.forEach(t=>seen.add(t));return l.length?`<optgroup label="${esc(c.k)}">${l.map(t=>`<option value="${esc(t)}"${t===sel?' selected':''}>${esc(t)} · ${esc(ename(t))}</option>`).join('')}</optgroup>`:'';}).join('');};
function col(t,same,cl,mx){const x=D[t];if(!x.h.length)return `<div class="eh-c ${cl}"><h3><b>${esc(t)}</b><span>${esc(ename(t))}</span></h3><p class="empty">담은 종목이 나오지 않아요. 레버리지·금·코인·채권 ETF는 주식을 직접 담지 않거나 야후에 종목이 없어요.</p></div>`;
  return `<div class="eh-c ${cl}"><h3><b>${esc(t)}</b><span>${esc(ename(t))}</span><em>상위 ${x.h.length}종목이 ${f1(top(t))}%</em></h3>${x.h.map(([s,n,w])=>{const on=same.has(s||n),go=U[s];
    return `<div class="eh-r${on?' on':''}${go?' clickable':''}"${go?` data-stock="${esc(s)}"`:''}><div class="eh-n"><b>${esc(s||n)}</b><span>${s?esc(n):''}</span></div><div class="eh-b"><i style="width:${(w/mx*100).toFixed(1)}%"></i></div><b class="eh-w">${f1(w)}%</b></div>`;}).join('')}</div>`;}
function sect(){const a=D[A].s||{},b=B?D[B].s||{}:{},ks=[...new Set([...Object.keys(a),...Object.keys(b)])].sort((x,y)=>Math.max(a[y]||0,b[y]||0)-Math.max(a[x]||0,b[x]||0)).filter(k=>Math.max(a[k]||0,b[k]||0)>=1);
  if(!ks.length)return '';const mx=Math.max(...ks.map(k=>Math.max(a[k]||0,b[k]||0)));
  const br=(v,c)=>`<div class="eh-sb ${c}"><i style="width:${((v||0)/mx*100).toFixed(1)}%"></i><b>${f1(v||0)}%</b></div>`;
  return `<div class="card"><h2>업종 비중</h2><div class="legend"><span><i class="eh-a"></i>${esc(A)}</span>${B?`<span><i class="eh-bb"></i>${esc(B)}</span>`:''}</div>${ks.map(k=>`<div class="eh-s"><span>${esc(k)}</span><div>${br(a[k],'a')}${B?br(b[k],'b'):''}</div></div>`).join('')}</div>`;}
function grid(){if(GRID.length<3)return '';
  return `<div class="card"><h2>한눈에 보는 겹침</h2><p class="sub">숫자는 상위 10종목 가운데 같은 종목 수예요. 칸을 누르면 위에서 바로 비교해요.</p><div class="scroll"><table class="eh-g"><tr><th></th>${GRID.map(t=>`<th>${t}</th>`).join('')}</tr>${GRID.map(a=>`<tr><th>${a}</th>${GRID.map(b=>{if(a===b)return '<td class="me">·</td>';const n=cmp(a,b).n;
    return `<td><button data-eha="${a}" data-ehb="${b}" aria-label="${a}와 ${b} 같은 종목 ${n}개" style="background:rgba(11,122,112,${(n/10*.85).toFixed(2)});color:${n>=6?'#fff':'var(--ink)'}">${n}</button></td>`;}).join('')}</tr>`).join('')}</table></div></div>`;}
function paint(){try{localStorage.setItem(KEY,JSON.stringify({a:A,b:B}));}catch(e){}
  const two=B&&B!==A,both=two&&have(A)&&have(B),c=both?cmp(A,B):{n:0,w:0,same:new Set()},mx=Math.max(1,...D[A].h.map(x=>x[2]),...(two?D[B].h.map(x=>x[2]):[]));
  const k=both?Math.min(D[A].h.length,D[B].h.length):0,say=!both?'':c.n===0?'많이 담은 종목은 서로 달라요. 함께 담으면 나눠 담는 효과가 더 커요.':c.n>=k*.9?'많이 담은 종목이 거의 같아요. 둘 다 사도 나눠 담는 효과는 작아요.':c.n>=k*.5?'많이 담은 종목이 절반 넘게 같아요. 함께 움직일 때가 많아요.':'일부 종목만 겹쳐요.';
  const res=both?`<div class="eh-sum"><div><span>같은 종목</span><b>${c.n}<small> / ${k}개</small></b></div><div><span>겹치는 비중</span><b><small>적어도 </small>${f1(c.w)}%</b></div><p>${say}</p></div>`:B===A&&B?'<p class="e-info">같은 ETF를 골랐어요. 다른 ETF를 골라 주세요.</p>':'';
  box.innerHTML=`<div class="card"><h2>ETF 속 보기</h2><p class="sub">ETF가 어떤 종목을 많이 담았는지, 두 ETF가 얼마나 겹치는지 보여 줘요.</p><div class="eh-p"><label><span>ETF</span><select id="eh-a" class="e-box">${opts(A)}</select></label><label><span>비교할 ETF</span><select id="eh-b" class="e-box">${opts(B,true)}</select></label></div>
   ${res}<div class="eh-2${two?'':' one'}">${col(A,c.same,'a',mx)}${two?col(B,c.same,'b',mx):''}</div>${both&&c.n?'<p class="mini eh-k"><i></i>금색 표시는 두 ETF가 모두 많이 담은 종목이에요</p>':''}
   <p class="note">출처: 야후파이낸스 (${esc(A)} ${esc(D[A].d)}${two?`, ${esc(B)} ${esc(D[B].d)}`:''}에 받음). 상위 10종목까지만 공개돼서, 겹치는 비중은 그 안에서 확인된 최소한의 값이에요. 실제로는 더 많이 겹칠 수 있어요.</p></div>${sect()}${grid()}`;}
box.addEventListener('change',e=>{if(e.target.id==='eh-a')A=e.target.value;else if(e.target.id==='eh-b')B=e.target.value;else return;const id=e.target.id;paint();$('#'+id).focus();});
box.addEventListener('click',e=>{const b=e.target.closest('[data-eha]');if(b){A=b.dataset.eha;B=b.dataset.ehb;paint();scrollTo({top:0,behavior:'smooth'});}});
paint();})();
"""

CSS_ETFIN = """
.eh-p{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:640px;margin:12px 0}.eh-p label{min-width:0}.eh-p span{display:block;font-size:12.5px;color:var(--ink2);margin-bottom:4px}.eh-p select{width:100%;font:inherit;font-size:16px;padding:10px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--ink)}
.eh-sum{display:flex;flex-wrap:wrap;align-items:center;gap:10px 28px;border-top:1px solid var(--ink);border-bottom:1px solid var(--line);padding:14px 0;margin:14px 0 4px}.eh-sum span{display:block;font-size:12.5px;color:var(--ink2)}.eh-sum b{font-size:27px;letter-spacing:-.03em;line-height:1.2}.eh-sum small{font-size:14px;font-weight:600;color:var(--ink2);letter-spacing:0}.eh-sum p{margin:0;flex:1 1 240px;font-weight:600;font-size:14.5px;word-break:keep-all}
.eh-2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 36px}.eh-2.one{grid-template-columns:minmax(0,640px)}
.eh-c h3{display:flex;align-items:baseline;gap:7px;margin:14px 0 6px;font-size:14px}.eh-c h3 b{font-size:17px}.eh-c h3 span{font-weight:500;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.eh-c h3 em{font-style:normal;font-weight:500;font-size:12.5px;color:var(--ink2);margin-left:auto;white-space:nowrap}
.eh-r{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr) 48px;gap:10px;align-items:center;padding:8px 6px 8px 9px;border-bottom:1px solid var(--line);border-left:3px solid transparent}.eh-r.on{border-left-color:#c39a4b;background:#fdf9ef}
.eh-n{min-width:0;line-height:1.3}.eh-n b{font-size:14px}.eh-n span{display:block;font-size:12px;color:var(--ink2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.eh-w{font-size:13.5px;text-align:right;font-variant-numeric:tabular-nums}
.eh-b{height:8px;background:var(--track);border-radius:4px;overflow:hidden}.eh-b i{display:block;height:100%;background:var(--accent);border-radius:4px}.eh-c.b .eh-b i{background:#33507e}
.eh-k{display:flex;align-items:center;gap:6px;margin:10px 0 0}.eh-k i{width:3px;height:13px;background:#c39a4b}
.legend .eh-a{background:var(--accent)}.legend .eh-bb{background:#33507e}
.eh-s{display:grid;grid-template-columns:92px minmax(0,1fr);gap:10px;align-items:center;padding:6px 0}.eh-s>span{font-size:13px}.eh-sb{display:flex;align-items:center;gap:7px;height:16px;padding-right:52px}.eh-sb i{height:9px;border-radius:0 4px 4px 0;background:var(--accent);min-width:1px;flex:none}.eh-sb.b i{background:#33507e}.eh-sb b{font-size:12px;font-variant-numeric:tabular-nums}
.eh-g{border-collapse:separate;border-spacing:3px;width:100%;max-width:640px;min-width:430px;margin-top:8px}.eh-g th{font-size:12px;font-weight:700;padding:3px;text-align:center}.eh-g td{padding:0;text-align:center}.eh-g .me{color:var(--ink2)}.eh-g button{border:0;width:100%;height:36px;border-radius:6px;font:inherit;font-weight:700;cursor:pointer}
@media (max-width:760px){.eh-2{grid-template-columns:minmax(0,1fr)}.eh-sum b{font-size:23px}}
"""
