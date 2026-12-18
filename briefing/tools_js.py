"""새로 넣은 화면 동작: 종목 계절성, 내 포트폴리오 상관관계, 포지션 규모 계산기.
app_js.py 다음에 실행됩니다 ($, esc, num, money, U, loadStock, PF, searchBox 등을 같이 씀)."""

JS_TOOLS = r"""
// ── 계절성: 종목 화면. docs/etf/티커.json(월간 수정주가)로 달마다 평균 수익률과 오른 해의 비율 ──
const MON={};
async function getMon(t){if(MON[t]!==undefined)return MON[t];MON[t]=null;
  try{const r=await fetch(META.base+'etf/'+t+'.json',{cache:'no-cache'});if(r.ok){const x=await r.json();if(x&&x.s&&(x.a||x.c))MON[t]=x;}}catch(e){}return MON[t];}
function seasStats(x,years){const a=x.a||x.c,[y0,m0]=x.s.split('-').map(Number);const today=META.today||'';
  const cur=today?(+today.slice(0,4))*12+(+today.slice(5,7))-1:null;
  const out=[...Array(12)].map(()=>[]);let first=null,last=null;
  for(let i=1;i<a.length;i++){const k=y0*12+m0-1+i;if(cur!=null&&k>=cur)break;  // 이번 달은 아직 안 끝났으니 뺌
    if(cur!=null&&k<cur-years*12)continue;if(!a[i]||!a[i-1])continue;out[k%12].push((a[i]/a[i-1]-1)*100);
    if(first==null)first=Math.floor(k/12);last=Math.floor(k/12);}
  return {m:out.map(v=>({n:v.length,avg:v.length?v.reduce((p,q)=>p+q,0)/v.length:null,win:v.length?v.filter(z=>z>0).length/v.length*100:null})),first,last};}
let seasYears=10;
async function drawSeas(t){const box=$('#seas-card');if(!box)return;const x=await getMon(t);
  if(!$('#seas-card')||!x){if(box)box.innerHTML='';return;}
  const paint=()=>{const S=seasStats(x,seasYears),now=META.today?+META.today.slice(5,7)-1:-1;
    const mx=Math.max(3,...S.m.map(v=>Math.abs(v.avg||0)));
    const cell=(v,i)=>{if(v.avg==null)return `<div style="background:var(--sunk)">${i+1}월<b>-</b></div>`;
      const a=Math.min(1,Math.abs(v.avg)/mx),bg=v.avg>=0?`rgba(236,70,71,${0.12+a*0.5})`:`rgba(37,125,224,${0.12+a*0.5})`;
      return `<div class="${i===now?'now':''}" style="background:${bg}" data-tip="${i+1}월: 평균 ${v.avg>0?'+':''}${v.avg.toFixed(1)}%\n${v.n}해 중 ${Math.round(v.win*v.n/100)}해 상승">${i+1}월<b>${v.avg>0?'+':''}${v.avg.toFixed(1)}</b>${Math.round(v.win)}%</div>`;};
    const nm=S.m[now]||{},best=S.m.map((v,i)=>[v.avg,i]).filter(z=>z[0]!=null).sort((p,q)=>q[0]-p[0]);
    const nowTxt=nm.avg!=null?`이번 달(${now+1}월)은 지난 ${nm.n}해 동안 평균 <b>${nm.avg>0?'+':''}${nm.avg.toFixed(1)}%</b>, ${nm.n}해 중 <b>${Math.round(nm.win*nm.n/100)}해</b> 올랐어요.`:'';
    box.innerHTML=`<div class="card"><h2>${term('계절성')} <span class="mini" style="font-weight:400">달마다 평균 수익률</span></h2>
     <div class="seg">${[5,10,20].map(y=>`<button data-sy="${y}" aria-pressed="${y===seasYears}">${y}년</button>`).join('')}</div>
     <div class="seas">${S.m.map(cell).join('')}</div><p class="sub" style="margin:6px 0 0">칸 아래 숫자는 그 달에 오른 해의 비율이에요. ${S.first?`${S.first}~${S.last}년 자료.`:''}</p>
     ${nowTxt?`<p style="margin:10px 0 0">${nowTxt}</p>`:''}${best.length>1?`<p class="sm" style="margin:4px 0 0">가장 강했던 달 ${best[0][1]+1}월, 가장 약했던 달 ${best[best.length-1][1]+1}월</p>`:''}
     <p class="note">배당을 다시 투자한 월말 가격으로 계산했어요. 지난 평균일 뿐 올해도 그렇다는 뜻은 아니에요. 상장한 지 얼마 안 된 종목은 해마다 표본이 적어서 우연일 수 있어요. 더 보기: <a href="https://www.seasonalcharts.com" target="_blank" rel="noopener">seasonalcharts</a></p></div>`;
    $$('[data-sy]').forEach(b=>b.onclick=()=>{seasYears=+b.dataset.sy;paint();});};
  paint();}

// ── 내 포트폴리오: 종목끼리 상관관계 (최근 1년 하루 수익률) ──
const PXC={};
async function getPx(t){if(PXC[t]!==undefined)return PXC[t];const s=await loadStock(t);PXC[t]=s&&s.px&&s.px.c&&s.px.c.length>30?s.px:null;return PXC[t];}
function corr(x,y){const n=x.length;if(n<20)return null;let mx=0,my=0;for(let i=0;i<n;i++){mx+=x[i];my+=y[i];}mx/=n;my/=n;
  let sxy=0,sx=0,sy=0;for(let i=0;i<n;i++){const a=x[i]-mx,b=y[i]-my;sxy+=a*b;sx+=a*a;sy+=b*b;}return sx&&sy?sxy/Math.sqrt(sx*sy):null;}
let corrBusy=0;
async function renderCorr(){const box=$('#pf-corr');if(!box)return;const my=++corrBusy;
  const hs=[...new Map(PF.h.filter(h=>U[h.t]).map(h=>[h.t,h])).values()].sort((a,b)=>(U[b.t].p*b.q)-(U[a.t].p*a.q)).slice(0,10).map(h=>h.t);
  if(hs.length<2){box.innerHTML='<p class="empty">목록에 있는 보유 종목을 2개 이상 넣으면 계산해요.</p>';return;}
  box.innerHTML='<p class="loading">계산하는 중…</p>';
  const px=await Promise.all(hs.map(getPx));if(my!==corrBusy)return;
  const ok=hs.filter((t,i)=>px[i]),P=Object.fromEntries(hs.map((t,i)=>[t,px[i]]));
  if(ok.length<2){box.innerHTML='<p class="empty">주가 기록을 불러오지 못했어요.</p>';return;}
  const rets=t=>{const m={};const {d,c}=P[t];for(let i=1;i<c.length;i++)if(c[i]&&c[i-1])m[d[i]]=c[i]/c[i-1]-1;return m;};
  const R=Object.fromEntries(ok.map(t=>[t,rets(t)]));
  const C=(a,b)=>{const ds=Object.keys(R[a]).filter(k=>k in R[b]);return corr(ds.map(k=>R[a][k]),ds.map(k=>R[b][k]));};
  const M={};ok.forEach(a=>ok.forEach(b=>{if(a<b)M[a+'|'+b]=C(a,b);}));
  const g=(a,b)=>a===b?1:M[a<b?a+'|'+b:b+'|'+a];
  const col=v=>v==null?'var(--sunk)':v>=0?`rgba(236,70,71,${0.08+Math.min(1,v)*0.62})`:`rgba(37,125,224,${0.08+Math.min(1,-v)*0.62})`;
  const pairs=Object.entries(M).filter(e=>e[1]!=null).sort((p,q)=>q[1]-p[1]);
  const avg=pairs.length?pairs.reduce((s,e)=>s+e[1],0)/pairs.length:null;
  const say=avg==null?'':avg>=0.7?'보유 종목들이 매우 비슷하게 움직여요. 분산 효과가 작아요.':avg>=0.45?'보유 종목들이 꽤 비슷하게 움직여요.':avg>=0.2?'적당히 나뉘어 있어요.':'서로 다르게 움직이는 종목이 많아 분산이 잘 된 편이에요.';
  box.innerHTML=`<p style="margin:0 0 8px">평균 상관계수 <b>${avg==null?'-':avg.toFixed(2)}</b>. ${say}</p>
   <div class="scroll"><table class="corr"><tr><th></th>${ok.map(t=>`<th>${esc(t)}</th>`).join('')}</tr>${ok.map(a=>`<tr><th>${esc(a)}</th>${ok.map(b=>{const v=g(a,b);return `<td style="background:${a===b?'var(--sunk)':col(v)}"${a!==b&&v!=null?` data-tip="${esc(a)} · ${esc(b)}: ${v.toFixed(2)}"`:''}>${a===b?'':v==null?'-':v.toFixed(2)}</td>`;}).join('')}</tr>`).join('')}</table></div>
   ${pairs.length?`<p class="sm" style="margin:8px 0 0">가장 비슷한 짝: <b>${pairs[0][0].replace('|',' · ')}</b> ${pairs[0][1].toFixed(2)}${pairs.length>1?` · 가장 다른 짝: <b>${pairs[pairs.length-1][0].replace('|',' · ')}</b> ${pairs[pairs.length-1][1].toFixed(2)}`:''}</p>`:''}
   ${hs.length<PF.h.length?'<p class="sm" style="margin:4px 0 0">평가금액이 큰 10종목까지, 목록에 있는 종목만 넣었어요.</p>':''}`;}

// ── 포지션 규모 계산기 ──
const SZK='us-briefing-sizer-v1';
if($('#sz-out')){
  const F=['acct','risk','entry','stop','tgt'],v=k=>parseFloat($('#sz-'+k).value);
  try{const o=JSON.parse(localStorage.getItem(SZK)||'{}');F.forEach(k=>{if(o[k]!=null&&o[k]!=='')$('#sz-'+k).value=o[k];});}catch(e){}
  const save=()=>{try{localStorage.setItem(SZK,JSON.stringify(Object.fromEntries(F.map(k=>[k,$('#sz-'+k).value]))));}catch(e){}};
  let szT=null;
  function calc(){save();const acct=v('acct'),risk=v('risk'),en=v('entry'),st=v('stop'),tg=v('tgt'),out=$('#sz-out');
    if(!(acct>0&&risk>0&&en>0&&st>0)){out.innerHTML='<p class="empty">계좌 금액, 잃어도 되는 비율, 살 가격, 손절 가격을 넣으면 계산해요. 예: 1만 달러, 1%, 100달러에 사서 95달러에 손절</p>';return;}
    if(st===en){out.innerHTML='<p class="empty">손절 가격이 살 가격과 같으면 계산할 수 없어요.</p>';return;}
    const short=st>en,per=Math.abs(en-st),riskAmt=acct*risk/100;let sh=Math.floor(riskAmt/per);
    const maxSh=Math.floor(acct/en),capped=sh>maxSh;if(capped)sh=maxSh;
    const pos=sh*en,loss=sh*per,rr=tg>0?Math.abs(tg-en)/per:null,gain=tg>0?sh*Math.abs(tg-en):null,stopPct=per/en*100;
    const fx=FX||1400,w=x=>'₩'+Math.round(x*fx).toLocaleString();
    out.innerHTML=`<div class="k mini">살 수량</div><div class="sz-big">${sh.toLocaleString()}주</div>
     <div class="kv" style="margin-top:10px">
      <div><div class="k">들어가는 돈</div><div class="v">${money(pos)}</div><div class="s">계좌의 ${(pos/acct*100).toFixed(1)}% · ${w(pos)}</div></div>
      <div><div class="k">손절하면 잃는 돈</div><div class="v down">-${money(loss)}</div><div class="s">계좌의 ${(loss/acct*100).toFixed(2)}% · ${w(loss)}</div></div>
      <div><div class="k">손절까지 거리</div><div class="v">${stopPct.toFixed(1)}%</div><div class="s">주당 ${num(per)}달러</div></div>
      ${rr!=null?`<div><div class="k">${term('위험 대비 보상')}</div><div class="v ${rr>=2?'up':''}">1 : ${rr.toFixed(1)}</div><div class="s">목표 도달 시 +${money(gain)}</div></div>`:''}
     </div>
     ${short?'<p class="note">손절 가격이 살 가격보다 높아서 공매도(하락 베팅)로 계산했어요.</p>':''}
     ${capped?'<p class="note" style="color:var(--up-text)">계좌 돈으로 살 수 있는 만큼으로 줄였어요. 손절 폭이 너무 좁거나 잃어도 되는 비율이 커요.</p>':''}
     ${stopPct<1?'<p class="note">손절 폭이 1%보다 좁아요. 평소 하루 흔들림만으로도 손절될 수 있어요.</p>':''}
     ${rr!=null&&rr<1.5?'<p class="note">기대 수익이 손실의 1.5배보다 작아요. 많은 트레이더는 2배 이상일 때만 들어가요.</p>':''}
     <h3>잃어도 되는 비율별 수량</h3><div class="rows">${[0.5,1,2,3].map(r=>{const n=Math.min(maxSh,Math.floor(acct*r/100/per));return `<div class="row"><div class="nm">${r}% (${money(acct*r/100)})</div><div class="vl">${n.toLocaleString()}주</div><span class="pill flat">${(n*en/acct*100).toFixed(0)}%</span></div>`;}).join('')}</div>
     <p class="note">오른쪽 %는 계좌에서 이 종목이 차지하는 비중이에요. 한 번에 계좌의 1~2% 넘게 잃지 않게 정하는 사람이 많아요.</p>`;}
  function quick(t){szT=t;const r=U[t];if(!r){$('#sz-quick').innerHTML='';return;}$('#sz-entry').value=r.p;
    const c=[['20일선',r.ma20],['50일선',r.ma50],['-5%',r.p*0.95],['-8%',r.p*0.92]].filter(x=>x[1]&&x[1]<r.p);
    $('#sz-quick').innerHTML=`<span class="mini" style="align-self:center">${esc(t)} ${num(r.p)} · 손절 후보</span>`+c.map(([k,p])=>`<button class="chip" data-szs="${p.toFixed(2)}">${k} ${num(p)}</button>`).join('');calc();}
  searchBox($('#sz-t'),$('#sz-box'),t=>{$('#sz-t').value=t;quick(t);},()=>UNI);
  $('#sz-quick').addEventListener('click',e=>{const b=e.target.closest('[data-szs]');if(b){$('#sz-stop').value=b.dataset.szs;calc();}});
  F.forEach(k=>$('#sz-'+k).addEventListener('input',calc));calc();}
if(document.body.dataset.tab==='portfolio')renderCorr();
"""
