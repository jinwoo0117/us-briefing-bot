"""밸류체인 화면의 동작(JS_CHAIN)과 모양(CSS_CHAIN). 자료는 chain.py가 만든 chain-data."""

CSS_CHAIN = """
.vc-top{padding-bottom:14px}.vc-top h2{font-size:22px;margin-bottom:2px}.vc-top>.sub{margin:0 0 14px}
.vc-mn{margin-top:16px}.vc-mn h3{display:flex;align-items:center;gap:8px;margin:0 0 2px;font-size:16px}.vc-mn>.sub{margin:0 0 10px;font-size:13.5px}
.mt{flex:none;font-style:normal;font-size:11px;font-weight:800;letter-spacing:.02em;color:#1b1608;background:linear-gradient(180deg,#f3d68f,#d9ac52);border-radius:6px;padding:0 7px;line-height:19px;white-space:nowrap}
.vc-ms{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}
.vc-m{display:flex;flex-direction:column;align-items:flex-start;gap:3px;border:0;border-radius:14px;padding:13px 14px 12px;text-align:left;cursor:pointer;color:#eef1f6;background:linear-gradient(160deg,#1b2233,#0f141e);box-shadow:inset 0 0 0 1px rgba(233,196,115,.38);transition:transform .15s,box-shadow .15s}
.vc-m:hover{transform:translateY(-1px)}.vc-m[aria-pressed=true]{box-shadow:inset 0 0 0 2px #e9c473}.vc-m b{font-size:15.5px;line-height:1.3;word-break:keep-all}.vc-m strong{font-size:20px;font-variant-numeric:tabular-nums;margin-top:auto}.vc-m strong small{font-size:12px;font-weight:600;color:#a9b3c4;margin-right:5px}.vc-m>span{font-size:12.5px;color:#a9b3c4}.vc-m .up{color:#ff7a8a}.vc-m .down{color:#7fb0ff}
.vc-al{margin:18px 0 0;font-size:16px}
.vc-chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:12px}
.vc-chip{flex:none;display:inline-flex;align-items:center;gap:7px;min-height:38px;padding:0 14px;border:1px solid var(--line);border-radius:999px;background:var(--surface);font-size:14px;font-weight:650;cursor:pointer;white-space:nowrap;transition:border-color .15s,background .15s}
.vc-chip em{font-style:normal;font-size:12px;font-weight:700;font-variant-numeric:tabular-nums}.vc-chip:hover{border-color:var(--ink2)}
.vc-chip[aria-pressed=true]{background:#10151f;border-color:#10151f;color:#fff}.vc-chip[aria-pressed=true] .up{color:#ff8593}.vc-chip[aria-pressed=true] .down{color:#86b4ff}
.vc-map{--vu:#ff7a8a;--vd:#7fb0ff;--vm:#8e99ad;position:relative;overflow:hidden;border-radius:22px;padding:24px 26px 30px;margin:0 0 12px;color:#eef1f6;
background:radial-gradient(60% 55% at 50% 52%,#232c40 0%,rgba(35,44,64,0) 100%),linear-gradient(160deg,#151b28 0%,#0d1119 100%);box-shadow:inset 0 0 0 1px rgba(255,255,255,.06),0 18px 40px -22px rgba(13,17,25,.65)}
.vc-map .up{color:var(--vu)}.vc-map .down{color:var(--vd)}
.vc-hd{display:flex;justify-content:space-between;align-items:flex-start;gap:14px 28px;margin-bottom:22px}
.vc-hd p{margin:0;font-size:15.5px;line-height:1.6;color:#c9d0dc;max-width:640px;word-break:keep-all}.vc-hd p b{color:#fff}
.vc-hd .vc-say{margin-top:6px;font-size:13.5px;color:var(--vm)}
.vc-per{flex:none;display:flex;gap:2px;background:rgba(255,255,255,.07);border-radius:12px;padding:3px}
.vc-per button{border:0;background:none;color:#a9b3c4;font-weight:700;font-size:13px;min-height:32px;padding:0 13px;border-radius:9px;cursor:pointer;white-space:nowrap}.vc-per button[aria-pressed=true]{background:#eef1f6;color:#10151f}
.vc-fd{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:-8px 0 18px;font-size:13.5px;color:#c9d0dc}
.vc-fd button{border:1px solid rgba(255,255,255,.22);background:none;color:#eef1f6;border-radius:999px;font-size:13px;min-height:32px;padding:0 12px;cursor:pointer}.vc-fd button[aria-pressed=true]{background:rgba(255,255,255,.14)}
.vc-g{position:relative;display:grid;grid-template-columns:minmax(0,410px) minmax(210px,300px) minmax(0,410px);justify-content:center;align-items:center}
.vc-ln{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}
.vc-ln path{fill:none;stroke-width:2.5;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:1;animation:vcd .8s cubic-bezier(.5,0,.2,1) forwards;transition:opacity .2s}
@keyframes vcd{to{stroke-dashoffset:0}}@keyframes vcf{from{opacity:0;transform:translateY(5px)}}
.vc-c{position:relative;z-index:1;justify-self:center;width:176px;height:176px;grid-column:2;grid-row:1}
.vc-c svg{position:absolute;inset:0}.vc-c div{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:3px;padding:0 26px}
.vc-c .mt{color:#1b1608;font-size:11px;padding:0 8px}.vc-c b{font-size:18px;line-height:1.25;letter-spacing:-.02em;word-break:keep-all}.vc-c strong{font-size:21px;font-weight:800;font-variant-numeric:tabular-nums}.vc-c span{font-size:12px;color:var(--vm)}
.vc-col{display:flex;flex-direction:column;gap:26px;min-width:0;grid-row:1}.vc-col.l{grid-column:1}.vc-col.r{grid-column:3}
.vc-s{--c:#fff;min-width:0;display:flex;flex-direction:column;align-items:flex-start;transition:opacity .2s;animation:vcf .45s .25s both}
.vc-g.dim .vc-s:not(.on){opacity:.28}.vc-g.dim path:not(.on){opacity:.15}
.vc-p{display:flex;align-items:center;gap:9px;max-width:100%;border:1.5px solid var(--c);background:#161c29;color:#fff;border-radius:14px;min-height:42px;padding:6px 14px 6px 7px;font-size:15px;font-weight:750;cursor:pointer;text-align:left}
.vc-p i{flex:none;display:grid;place-items:center;width:27px;height:27px;border-radius:9px;background:var(--c);color:#10151f;font-style:normal;font-size:13px;font-weight:800}
.vc-p em{font-style:normal;font-size:13.5px;font-weight:800;font-variant-numeric:tabular-nums}
.vc-u{list-style:none;margin:0;padding:0;width:100%;min-width:0}
.vc-u li{position:relative;padding-left:40px}
.vc-u li::before{content:"";position:absolute;left:20px;top:0;width:13px;height:50%;border-left:1.5px solid var(--c);border-bottom:1.5px solid var(--c);border-bottom-left-radius:9px;opacity:.6}
.vc-u li:not(:last-child)::after{content:"";position:absolute;left:20px;top:0;bottom:0;border-left:1.5px solid var(--c);opacity:.6}

.vc-col .vc-u .vc-d{padding-top:9px;padding-bottom:3px;font-size:12.5px;color:var(--vm);line-height:1.4;word-break:keep-all}.vc-u .vc-d::before{display:none}
.vc-k{display:flex;align-items:center;gap:8px;width:100%;min-height:34px;border:0;background:none;color:#eef1f6;border-radius:9px;padding:0 9px;font-size:14.5px;cursor:pointer;text-align:left}
.vc-k:hover{background:rgba(255,255,255,.07)}.vc-k.hit{background:rgba(255,255,255,.13);box-shadow:inset 0 0 0 1px rgba(255,255,255,.4)}
.vc-k b{flex:0 1 auto;font-weight:650;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.vc-k.top b{font-weight:800;color:#fff}
.vc-k small{flex:none;font-size:11px;color:var(--vm);font-weight:650;letter-spacing:.02em}.vc-k .ro{flex:1 1 0;min-width:0;font-size:12.5px;color:var(--vm);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vc-k em{flex:none;font-style:normal;font-size:13.5px;font-weight:750;font-variant-numeric:tabular-nums}.vc-k small.kr{border:1px solid rgba(255,255,255,.28);border-radius:5px;padding:0 5px;line-height:16px;color:#c9d0dc}
.vc-k .bt{flex:none;font-style:normal;font-size:10.5px;font-weight:800;letter-spacing:.02em;color:#1b1608;background:linear-gradient(180deg,#f3d68f,#d9ac52);border-radius:6px;padding:0 6px;line-height:18px}.vc-k.boss{background:rgba(233,196,115,.1);box-shadow:inset 0 0 0 1px rgba(233,196,115,.32)}.vc-k.boss b{font-weight:800;color:#fff}.vc-k.boss.hit{background:rgba(255,255,255,.15);box-shadow:inset 0 0 0 1.5px #f3d68f}
.vc-rl{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}.vc-rl path{fill:none;stroke:#f3d68f;stroke-width:2.5;stroke-linecap:round;stroke-dasharray:7 6;animation:vcm 1s linear infinite}.vc-rl polygon,.vc-rl circle{fill:#f3d68f}@keyframes vcm{to{stroke-dashoffset:-13}}
.vc-g.rel .vc-s{opacity:1;animation:none}.vc-g.rel .vc-ln path{animation:none;stroke-dashoffset:0}.vc-g.rel .vc-k:not(.hit),.vc-g.rel .vc-p{opacity:.35}.vc-g.rel .vc-ln{opacity:.25}
.vc-now{display:flex;align-items:center;flex-wrap:wrap;gap:6px 10px;margin:-6px 0 18px;padding:10px 12px 10px 14px;border-radius:12px;background:rgba(233,196,115,.12);font-size:14px;color:#e9edf4;line-height:1.5}.vc-now b{color:#fff}.vc-now button{margin-left:auto;border:1px solid rgba(255,255,255,.25);background:none;color:#eef1f6;border-radius:999px;min-height:32px;padding:0 12px;font-size:13px;cursor:pointer}
.vc-rel{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,330px),1fr));gap:10px}
.vc-r{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:14px;background:var(--surface);overflow:hidden;transition:border-color .15s}.vc-r:hover{border-color:var(--ink2)}.vc-r.on{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.vc-r>button{flex:1;display:block;width:100%;border:0;background:none;text-align:left;padding:12px 14px 4px;cursor:pointer}
.vc-r .ab{display:flex;align-items:center;gap:8px;font-size:15px;font-weight:750;line-height:1.3;word-break:keep-all}.vc-r .ab svg{flex:none;width:26px;height:12px}.vc-r .wh{display:block;margin-top:5px;font-size:13.5px;line-height:1.5;color:var(--ink2);word-break:keep-all}
.vc-r .ft{display:flex;align-items:center;justify-content:space-between;padding:0 14px 6px}.vc-kd{font-size:11.5px;font-weight:700;border-radius:6px;padding:1px 7px;background:var(--sunk);color:var(--ink2)}.vc-kd.k1{background:#f8ecd0;color:#7a5510}
.vc-r .ft a{font-size:12.5px;color:var(--ink2);min-height:32px;display:inline-flex;align-items:center;text-decoration:underline;text-underline-offset:3px}
.vc-more{display:none;width:100%;margin-top:10px;border:1px solid var(--line);border-radius:12px;background:var(--surface);min-height:44px;font-size:14px;font-weight:650;cursor:pointer}
.vc-sr{margin-top:14px}.vc-sr h5{margin:0 0 4px;font-size:13px;color:var(--ink2);font-weight:650}.vc-sr p{display:flex;gap:8px;align-items:baseline;margin:0;padding:7px 0;border-top:1px solid var(--line);font-size:14px;line-height:1.45}.vc-sr p span{flex:1;color:var(--ink2);word-break:keep-all}.vc-sr p a{flex:none;font-size:12.5px;color:var(--ink2)}
.vc-ft{margin:22px 0 0;font-size:12.5px;color:var(--vm);line-height:1.55;text-align:center}
.vc-hm{overflow-x:auto;scrollbar-width:thin}.vc-ht{border-collapse:separate;border-spacing:3px;width:100%;min-width:760px;font-variant-numeric:tabular-nums}
.vc-ht th{font-size:12px;color:var(--ink2);font-weight:650;padding:4px 2px;text-align:center;white-space:nowrap}
.vc-ht th:first-child{position:sticky;left:0;background:var(--surface);text-align:left;font-size:13.5px;color:var(--ink);padding-right:10px;z-index:1}
.vc-ht td{height:36px;border-radius:7px;text-align:center;font-size:12.5px;font-weight:700}.vc-ht td.best{box-shadow:inset 0 0 0 2px var(--ink)}
.vc-tl{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}
.vc-t{display:block;border:1px solid var(--line);background:var(--surface);border-radius:14px;padding:12px 14px;text-align:left;cursor:pointer;transition:border-color .15s,transform .15s}.vc-t:hover{border-color:var(--ink2);transform:translateY(-1px)}.vc-t[aria-pressed=true]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
.vc-t>span{display:flex;justify-content:space-between;gap:8px;font-size:14.5px;font-weight:750}.vc-t em{font-style:normal;font-variant-numeric:tabular-nums}
.vc-t>i{display:flex;gap:3px;margin:10px 0 8px}.vc-t>i u{flex:1;height:9px;border-radius:3px}.vc-t>small{font-size:12px;color:var(--ink2)}
.vc-in{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px;align-items:center}.vc-in>span{font-size:13px;color:var(--ink2)}
.vc-lk{border:1px solid var(--line);background:var(--surface);border-radius:10px;min-height:34px;padding:0 12px;font-size:13px;font-weight:650;cursor:pointer}.vc-lk:hover{border-color:var(--ink2)}
.vc-sb{position:relative}.vc-sb .suggest{position:absolute;left:0;right:0;top:100%;z-index:20;max-height:340px;overflow:auto}
.l .vc-s{align-items:flex-end}.l .vc-u li{padding:0 40px 0 0}
.l .vc-u li::before{left:auto;right:20px;border-left:0;border-right:1.5px solid var(--c);border-bottom-left-radius:0;border-bottom-right-radius:9px}.l .vc-u li:not(:last-child)::after{left:auto;right:20px}
.l .vc-u .vc-d{text-align:right}.l .vc-k{flex-direction:row-reverse;text-align:right}
@media (max-width:759px){
#p-chain .vc-top .vc-chips{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin:12px -16px 0;padding:0 16px}
.vc-ms{display:flex;overflow-x:auto;scrollbar-width:none;margin:0 -16px;padding:0 16px;scroll-snap-type:x proximity;scroll-padding:16px}.vc-m{flex:0 0 156px;scroll-snap-align:start}
.vc-map{padding:18px 12px 22px}.vc-hd{flex-direction:column;margin:0 4px 16px}.vc-hd p{font-size:14.5px}.vc-per{align-self:stretch}.vc-per button{flex:1;padding:0;min-height:36px}.vc-fd{margin:-4px 4px 14px}
.vc-g{grid-template-columns:minmax(0,1fr) 26px minmax(0,1fr);align-items:start;row-gap:34px}
.vc-c{grid-column:1/-1;grid-row:1;width:148px;height:148px}.vc-c b{font-size:16px}.vc-c strong{font-size:18px}.vc-c div{padding:0 22px}
.vc-col{grid-row:2;gap:22px}
.vc-p{gap:7px;font-size:13.5px;padding:5px 9px 5px 6px;border-radius:12px;line-height:1.2;word-break:keep-all}.vc-p span{min-width:0;overflow-wrap:anywhere}.vc-p i{width:23px;height:23px;border-radius:7px;font-size:12px}.vc-p em{font-size:12.5px}
.vc-u li,.l .vc-u li{padding:0}.vc-u li{padding-left:22px}.l .vc-u li{padding-right:22px}
.vc-u li::before,.vc-u li:not(:last-child)::after{left:10px}.vc-u li::before{width:9px}.l .vc-u li::before,.l .vc-u li:not(:last-child)::after{right:10px}
.vc-k{padding:0 4px;gap:5px;font-size:13.5px;min-height:38px;justify-content:space-between}.vc-k .ro,.vc-k small:not(.kr){display:none}.vc-k em{font-size:12.5px}.vc-k small.kr{font-size:0;padding:0 3px;line-height:14px}.vc-k small.kr::after{content:"K";font-size:9.5px;font-weight:800}.vc-k b{flex:0 1 auto;margin-right:auto;white-space:normal;line-height:1.2;overflow-wrap:anywhere;letter-spacing:-.03em}.l .vc-k b{margin:0 0 0 auto}
.vc-k.boss{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:3px 4px;padding:6px 5px;min-height:50px}.vc-k.boss b{grid-column:1/3;grid-row:1}.vc-k.boss em{grid-column:3;grid-row:1/3}.vc-k.boss .bt{grid-column:1;grid-row:2;justify-self:start;font-size:10px;line-height:16px;padding:0 5px}.vc-k.boss small.kr{grid-column:2;grid-row:2;justify-self:start}
.l .vc-k.boss{grid-template-columns:auto minmax(0,1fr) auto}.l .vc-k.boss b{grid-column:2/4}.l .vc-k.boss em{grid-column:1}.l .vc-k.boss .bt{grid-column:3;justify-self:end}.l .vc-k.boss small.kr{grid-column:2;justify-self:end}
.vc-k b,.vc-p span,.vc-u .vc-d{white-space:nowrap}.vc-k b{overflow:visible;min-width:0}
.vc-k.boss b,.l .vc-k.boss b{margin:0;width:100%}
.vc-k.lg{display:grid;grid-template-columns:auto auto 1fr;gap:2px 4px;padding:6px 4px;min-height:50px;align-items:center}.vc-k.lg b,.l .vc-k.lg b{grid-column:1/-1;grid-row:1;margin:0;width:100%}.vc-k.lg .bt{grid-column:1;grid-row:2}.vc-k.lg small.kr{grid-column:auto;grid-row:2;justify-self:start}.vc-k.lg em{grid-column:3;grid-row:2;justify-self:end}
.l .vc-k.lg{grid-template-columns:1fr auto auto}.l .vc-k.lg .bt{grid-column:3}.l .vc-k.lg small.kr{grid-column:2}.l .vc-k.lg em{grid-column:1;justify-self:start}
.vc-p.lg{display:grid;grid-template-columns:auto 1fr;gap:0 7px;width:100%}.vc-p.lg i{grid-row:1/3}.vc-p.lg span,.vc-p.lg em{grid-column:2}
.vc-g .wr{white-space:normal!important;text-wrap:balance;word-break:keep-all;overflow-wrap:anywhere}
.vc-rel:not(.all) .vc-r:nth-child(n+7){display:none}.vc-rel:not(.all)+.vc-more{display:block}
.vc-tl{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.vc-t{padding:11px 12px}.vc-t>span{font-size:13.5px;flex-direction:column;gap:2px}}
@media (max-width:375px){.vc-p{gap:5px;font-size:13px;padding:5px 7px 5px 5px;letter-spacing:-.03em}.vc-p em{font-size:12px}}
@media (prefers-reduced-motion:reduce){.vc-ln path,.vc-s,.vc-rl path{animation:none;stroke-dashoffset:0}}
"""

JS_CHAIN = r"""
{const VC=J('chain-data'),TS=VC.themes||[],COL=['#74cdbd','#e0b86e','#b0a2ee','#a3cd84','#84baec','#ea98ae','#d3ad92','#9fd3e6'];
const PN={ch:'1일',w:'1주',m1:'1달',m3:'3달',ytd:'올해'};
const nm=t=>VC.names[t]||(U[t]||{}).n||t,q=(t,k)=>(t.includes('.')?VC.kr[t]:U[t])?.[k]??null;
const avg=a=>{const v=a.filter(x=>x!=null);return v.length?v.reduce((x,y)=>x+y,0)/v.length:null;};
const MAIN=(VC.main||[]).map(x=>({...x,i:TS.findIndex(t=>t.n===x.n)})).filter(x=>x.i>=0),MI=i=>MAIN.some(x=>x.i===i),MT='<i class="mt">메인</i>';
const sAvg=(s,k)=>avg((s.us.length?s.us:s.kr).map(x=>q(x[0],k))),tAvg=(t,k)=>avg([...new Set(t.s.flatMap(s=>s.us.map(x=>x[0])))].map(x=>q(x,k)));
const cls=v=>v==null?'':v>=0.05?'up':v<=-0.05?'down':'',pc=v=>v==null?'-':(v>0?'+':'')+v.toFixed(1)+'%';
const heat=(v,m)=>v==null?'var(--sunk)':`rgba(${v>=0?'215,38,61':'40,90,200'},${(.05+Math.min(1,Math.abs(v)/m)*.6).toFixed(2)})`;
// 종목 → 들어 있는 테마·단계
const IN={};TS.forEach((t,ti)=>t.s.forEach((s,si)=>[...s.us.map(x=>[x[0],nm(x[0]),x[1]]),...s.kr].forEach(([c,n,r])=>{(IN[c]=IN[c]||{n,at:[]}).at.push({ti,si,r});})));
const cnt=t=>new Set(t.s.flatMap(s=>[...s.us,...s.kr].map(x=>x[0]))).size;
const topic=w=>{const c=w.charCodeAt(w.length-1);return w+(c>=0xac00&&c<=0xd7a3?((c-0xac00)%28?'은':'는'):'은(는)');};
const any=t=>(IN[t]||{}).n||nm(t),two=k=>k==='제휴'||k==='지분',money=(t,c)=>c==null?'-':t.includes('.')?(c>=1e12?(c/1e12).toFixed(c>=1e13?0:1)+'조 원':Math.round(c/1e8).toLocaleString()+'억 원'):c>=1e12?(c/1e12).toFixed(2)+'조 달러':Math.round(c/1e8).toLocaleString()+'억 달러';
const ARW=k=>`<svg viewBox="0 0 26 12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-label="${two(k)?'서로':'에서'}"><path d="M2 6h22M19 1.5 24 6l-5 4.5${two(k)?'M7 1.5 2 6l5 4.5':''}"/></svg>`;
let cur=0,per='ch',hit=null,rel=null,ready=false;  // rel: 지도에 보여 줄 납품 관계 번호

// 휴대폰 두 칸에서 긴 글자 맞추기: 옆에 안 들어가면 등락률을 아랫줄로 내리고(lg), 그래도 길면 글자를 조금 줄이고, 끝까지 안 되면 낱말에서 고르게 나눔(wr)
function fit(g){const T=[...g.querySelectorAll('.vc-k b,.vc-p span,.vc-u .vc-d')];T.forEach(e=>{e.style.fontSize='';e.classList.remove('wr');e.parentNode.classList.remove('lg');});
  if(!matchMedia('(max-width:759px)').matches)return;const R=document.createRange(),w=e=>{const c=getComputedStyle(e);R.selectNodeContents(e);return (e.getBoundingClientRect().width-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight)+.5)/R.getBoundingClientRect().width;};
  const N=T.filter(e=>!e.classList.contains('vc-d'));N.map(w).forEach((x,i)=>{if(x<.88)N[i].parentNode.classList.add('lg');});
  T.map(e=>[w(e),parseFloat(getComputedStyle(e).fontSize)]).forEach(([x,f],i)=>{if(x>=1)return;const lo=T[i].classList.contains('vc-d')?11:11.5,z=Math.max(lo,f*x*.985);T[i].style.fontSize=z+'px';if(f*x<lo)T[i].classList.add('wr');});}
function lines(still){const g=$('#vc-g');if(!g||!g.offsetWidth)return;fit(g);const sv=g.querySelector('.vc-ln'),b=g.getBoundingClientRect(),c=g.querySelector('.vc-c').getBoundingClientRect();
  const cx=c.left-b.left+c.width/2,cy=c.top-b.top+c.height/2,R=c.width/2+2,mob=matchMedia('(max-width:759px)').matches;let h='';
  g.querySelectorAll('.vc-s').forEach(s=>{const left=!!s.closest('.l'),p=s.querySelector('.vc-p').getBoundingClientRect(),ex=(left?p.right:p.left)-b.left,ey=p.top-b.top+p.height/2,d=left?-1:1;let path;
    if(mob){const k=[...s.parentNode.children].indexOf(s),sx=cx+d*(3+k*4),sy=cy+Math.sqrt(R*R-(sx-cx)**2);path=`M${sx} ${sy}V${ey-12}Q${sx} ${ey} ${sx+d*10} ${ey}H${ex}`;
      if(d*(ex-sx)<10)path=`M${sx} ${sy}V${ey-8}Q${sx} ${ey} ${ex} ${ey}`;}
    else{const a=Math.max(-1.15,Math.min(1.15,(ey-cy)/260)),sx=cx+d*R*Math.cos(a),sy=cy+R*Math.sin(a),mx=(sx+ex)/2;path=`M${sx} ${sy}C${mx} ${sy} ${mx} ${ey} ${ex} ${ey}`;}
    h+=`<path pathLength="1" data-si="${s.dataset.si}" d="${path}" stroke="${s.style.getPropertyValue('--c')}"/>`;});
  sv.innerHTML=h;if(still)sv.querySelectorAll('path').forEach(p=>{p.style.animation='none';p.style.strokeDashoffset=0;});}

// 고른 납품 관계 하나를 지도 위에 화살표로 그림
function arrow(){const g=$('#vc-g'),sv=g&&g.querySelector('.vc-rl');if(!sv)return;sv.innerHTML='';const r=rel==null?null:TS[cur].l[rel];if(!r||!g.offsetWidth)return;
  const at=t=>[...g.querySelectorAll('.vc-k')].find(k=>k.dataset.vk===t),A=at(r[0]),B=at(r[1]);if(!A||!B)return;
  const b=g.getBoundingClientRect(),mob=matchMedia('(max-width:759px)').matches,pt=e=>{const q=e.getBoundingClientRect(),l=!!e.closest('.l');return {x:(l?q.right:q.left)-b.left+(l?3:-3),y:q.top-b.top+q.height/2,d:l?1:-1};},p=pt(A),q=pt(B);
  let d;if(mob){const x=b.width/2,v=q.y>p.y?1:-1,h=Math.abs(q.y-p.y)/2,c=Math.min(8,h);d=p.d!==q.d&&h<4?`M${p.x} ${p.y}L${q.x+q.d*8} ${q.y}`:`M${p.x} ${p.y}H${x-p.d*c}Q${x} ${p.y} ${x} ${p.y+c*v}V${q.y-c*v}Q${x} ${q.y} ${x+q.d*-c} ${q.y}H${q.x+q.d*8}`;}  // 휴대폰은 가운데 틈으로 지나감
  else{const w=p.d===q.d?Math.min(120,50+Math.abs(p.y-q.y)/5):Math.abs(p.x-q.x)*.55;d=`M${p.x} ${p.y}C${p.x+p.d*w} ${p.y} ${q.x+q.d*w} ${q.y} ${q.x+q.d*8} ${q.y}`;}
  const tip=(o)=>`<polygon points="${o.x},${o.y} ${o.x+o.d*10},${o.y-6} ${o.x+o.d*10},${o.y+6}"/>`;
  sv.innerHTML=`<path d="${d}"/>${tip(q)}${two(r[2])?tip(p):`<circle cx="${p.x}" cy="${p.y}" r="4"/>`}`;}

function ring(n){const r=84,C=2*Math.PI*r,gap=9,L=C/n-gap;return `<svg viewBox="0 0 176 176" aria-hidden="true"><circle cx="88" cy="88" r="78" fill="#0f141e"/>${Array.from({length:n},(_,i)=>`<circle cx="88" cy="88" r="${r}" fill="none" stroke="${COL[i%COL.length]}" stroke-width="4" stroke-linecap="round" stroke-dasharray="${L} ${C-L}" stroke-dashoffset="${-(i*C/n+gap/2)}" transform="rotate(-90 88 88)"/>`).join('')}</svg>`;}

function stage(s,i){const a=sAvg(s,per),rows=[...s.us.map(x=>({t:x[0],n:nm(x[0]),r:x[1]})),...s.kr.map(x=>({t:x[0],n:x[1],r:x[2],kr:1}))].map(x=>({...x,v:q(x.t,per)}));
  const x=rel==null?null:TS[cur].l[rel],on=x?[x[0],x[1]]:[hit];
  const mx=Math.max(...rows.filter(r=>r.v!=null).map(r=>r.v));
  return `<div class="vc-s" data-si="${i}" style="--c:${COL[i%COL.length]}"><button class="vc-p" data-vs="${i}"><i>${i+1}</i><span>${esc(s.n)}</span><em class="${cls(a)}">${pc(a)}</em></button>
   <ul class="vc-u"><li class="vc-d">${esc(s.d)}</li>${rows.map(r=>`<li><button class="vc-k${r.v===mx?' top':''}${r.t===s.top?' boss':''}${on.includes(r.t)?' hit':''}" data-vk="${esc(r.t)}" data-si="${i}"><b>${esc(r.n)}</b>${r.kr?'<small class="kr">국내</small>':r.n===r.t?'':`<small>${esc(r.t)}</small>`}${r.t===s.top?'<i class="bt">대장</i>':''}<span class="ro">${esc(r.r)}</span><em class="${cls(r.v)}">${pc(r.v)}</em></button></li>`).join('')}</ul></div>`;}

function map(){const t=TS[cur],n=t.s.length,size=t.s.map(s=>3+s.us.length+s.kr.length),tot=size.reduce((a,b)=>a+b,0);
  let k=1,best=1e9,acc=0;for(let i=0;i<n-1;i++){acc+=size[i];const d=Math.abs(tot-2*acc);if(d<best){best=d;k=i+1;}}  // 왼쪽 앞 단계, 오른쪽 뒤 단계를 높이가 비슷하게 나눔
  const rk=t.s.map(s=>[s.n,sAvg(s,per)]).filter(x=>x[1]!=null).sort((a,b)=>b[1]-a[1]),hi=rk[0],lo=rk[rk.length-1],ta=tAvg(t,per);
  const found=hit&&IN[hit]?`<div class="vc-fd"><span><b>${esc(topic(IN[hit].n))}</b> ${new Set(IN[hit].at.map(a=>a.ti)).size}개 테마에 있어요</span>${[...new Set(IN[hit].at.map(a=>a.ti))].map(ti=>`<button data-vh="${ti}" aria-pressed="${ti===cur}">${esc(TS[ti].n)}</button>`).join('')}</div>`:'';
  const rr=rel==null?null:t.l[rel],out=rr?[rr[0],rr[1]].filter(c=>!t.s.some(s=>[...s.us,...s.kr].some(x=>x[0]===c))):[];
  const now=rr?`<div class="vc-now"><span><b>${esc(any(rr[0]))} ${two(rr[2])?'↔':'→'} ${esc(any(rr[1]))}</b> ${esc(rr[3])}${out.length?` · ${esc(topic(any(out[0])))} 이 지도 밖의 회사예요`:''}</span><button data-vx="1">닫기</button></div>`:'';
  $('#vc-map').innerHTML=`<div class="vc-hd"><div><p>${esc(t.d)}</p>${hi&&rk.length>1?`<p class="vc-say">${PN[per]} 기준 가장 강한 단계는 <b>${esc(hi[0])}</b> <span class="${cls(hi[1])}">${pc(hi[1])}</span>, 가장 약한 단계는 <b>${esc(lo[0])}</b> <span class="${cls(lo[1])}">${pc(lo[1])}</span></p>`:''}</div>
    <div class="vc-per" role="group" aria-label="기간">${Object.entries(PN).map(([p,l])=>`<button data-vp="${p}" aria-pressed="${p===per}">${l}</button>`).join('')}</div></div>${now||found}
   <div class="vc-g${rr?' rel':''}" id="vc-g"><svg class="vc-ln" aria-hidden="true"></svg><svg class="vc-rl" aria-hidden="true"></svg><div class="vc-col l">${t.s.slice(0,k).map((s,i)=>stage(s,i)).join('')}</div>
    <div class="vc-c">${ring(n)}<div>${MI(cur)?'<i class="mt">메인 테마</i>':''}<b>${esc(t.n)}</b><strong class="${cls(ta)}">${pc(ta)}</strong><span>${n}단계 · ${cnt(t)}종목</span></div></div>
    <div class="vc-col r">${t.s.slice(k).map((s,i)=>stage(s,i+k)).join('')}</div></div>
   <p class="vc-ft">번호가 앞쪽일수록 재료·장비, 뒤쪽일수록 완성품·서비스예요. 종목을 누르면 자세히 볼 수 있어요. <b>대장</b>은 그 단계에서 시가총액이 가장 큰 회사, <b>국내</b>(휴대폰은 K)는 한국 상장 종목이에요.</p>`;
  lines();arrow();}

function rels(){const l=TS[cur].l,box=$('#vc-rel');$('#vc-rc').hidden=!l.length;if(box.dataset.t!==''+cur){box.dataset.t=cur;box.classList.toggle('all',l.length<7);}$('.vc-more').textContent=`${l.length-6}개 더 보기`;
  box.innerHTML=l.map((r,i)=>`<div class="vc-r${i===rel?' on':''}"><button data-vr="${i}" aria-pressed="${i===rel}"><span class="ab">${esc(any(r[0]))}${ARW(r[2])}${esc(any(r[1]))}</span><span class="wh">${esc(r[3])}</span></button><div class="ft"><span class="vc-kd${r[2]==='납품'?' k1':''}">${r[2]}</span><a href="${esc(r[4])}" target="_blank" rel="noopener">근거 보기</a></div></div>`).join('');}
// 한 종목의 납품 관계 (모든 테마에서 모으고 겹치는 것은 한 번만)
function relOf(t){const seen=new Set(),a={o:[],i:[],b:[]};TS.forEach(x=>x.l.forEach(r=>{if(r[0]!==t&&r[1]!==t)return;const k=r[0]+r[1]+r[2]+r[4];if(seen.has(k))return;seen.add(k);(two(r[2])?a.b:r[0]===t?a.o:a.i).push([r[0]===t?r[1]:r[0],r]);}));
  const sec=(h,l)=>l.length?`<div class="vc-sr"><h5>${h}</h5>${l.map(([c,r])=>`<p><b>${esc(any(c))}</b><span>${esc(r[3])}</span><a href="${esc(r[4])}" target="_blank" rel="noopener">근거</a></p>`).join('')}</div>`:'';
  return sec('이 회사가 공급하는 곳',a.o)+sec('이 회사에 공급하는 곳',a.i)+sec('제휴·지분 관계',a.b);}

function hist(){const t=TS[cur],M=VC.months||[],box=$('#vc-hist');if(!M.length){box.innerHTML='<p class="empty">아직 기록이 없어요.</p>';return;}
  const all=t.s.flatMap(s=>s.m).filter(v=>v!=null).map(Math.abs).sort((a,b)=>a-b),m=Math.max(5,all[Math.floor(all.length*.9)]||5);
  const best=M.map((_,j)=>{const v=t.s.map(s=>s.m[j]??-1e9),x=Math.max(...v);return x>-1e9?v.indexOf(x):-1;});
  const wins=t.s.map((s,i)=>[s.n,best.filter(b=>b===i).length]).sort((a,b)=>b[1]-a[1])[0];
  $('#vc-hs').innerHTML=`${esc(t.n)}에서 최근 ${M.length}달 동안 <b>${esc(wins[0])}</b> 단계가 ${wins[1]}번 1등을 했어요. 검은 테두리가 그달 1등이에요.`;
  box.innerHTML=`<table class="vc-ht"><tr><th>단계</th>${M.map((x,j)=>`<th>${j===0||x.endsWith('-01')?`${x.slice(2,4)}년 `:''}${+x.slice(5)}월</th>`).join('')}</tr>${t.s.map((s,i)=>`<tr><th>${i+1}. ${esc(s.n)}</th>${s.m.map((v,j)=>`<td class="${best[j]===i?'best':''}" style="background:${heat(v,m)}">${v==null?'-':(v>0?'+':'')+Math.round(v)}</td>`).join('')}</tr>`).join('')}</table>`;
  box.scrollLeft=1e5;}

function chips(){const o=TS.map((t,i)=>[i,tAvg(t,'ch')]).sort((a,b)=>(b[1]??-99)-(a[1]??-99));
  $('#vc-chips').innerHTML=o.map(([i,v])=>`<button class="vc-chip" data-vt="${i}" aria-pressed="${i===cur}">${MI(i)?MT:''}${esc(TS[i].n)} <em class="${cls(v)}">${pc(v)}</em></button>`).join('');
  $('#vc-tiles').innerHTML=o.map(([i,v])=>{const t=TS[i];return `<button class="vc-t" data-vt="${i}" data-up="1" aria-pressed="${i===cur}"><span>${esc(t.n)}<em class="${cls(v)}">${pc(v)}</em></span><i>${t.s.map(s=>`<u style="background:${heat(sAvg(s,'ch'),4)}" title="${esc(s.n)} ${pc(sAvg(s,'ch'))}"></u>`).join('')}</i><small>${t.s.length}단계 · ${cnt(t)}종목${MI(i)?' · <b>메인 테마</b>':''}</small></button>`;}).join('');
  $('#vc-mn').hidden=!MAIN.length;$('#vc-ms').innerHTML=MAIN.map(x=>`<button class="vc-m" data-vt="${x.i}" aria-pressed="${x.i===cur}"><b>${esc(x.n)}</b><strong class="${cls(x.m1)}"><small>1달</small>${pc(x.m1)}</strong><span>거래대금 ${x.r}위</span></button>`).join('');}
function mark(){$$('[data-vt]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.vt===cur));
  const b=$(`#vc-chips [data-vt="${cur}"]`),w=$('#vc-chips');if(b&&w.scrollWidth>w.clientWidth)w.scrollTo({left:b.offsetLeft-w.offsetLeft-16,behavior:'smooth'});}
function pick(i,t){cur=i;hit=t||null;rel=null;map();rels();hist();mark();}
function pickStock(t){const x=IN[t];if(!x)return;pick(x.at.some(a=>a.ti===cur)?cur:x.at[0].ti,t);const el=$('#vc-map .hit');if(el)el.scrollIntoView({block:'center',behavior:'smooth'});}

function sheet(t,si){const x=IN[t],kr=t.includes('.'),a=x.at.find(a=>a.ti===cur&&a.si===si)||x.at[0],code=t.split('.')[0];
  openSheet(`<div class="stock"><h4>${esc(x.n)} <span class="sm" style="font-weight:400">${esc(kr?code:t)}</span></h4><div class="e">${esc(TS[a.ti].n)} › ${esc(TS[a.ti].s[a.si].n)}</div><p style="margin:8px 0 12px;font-weight:700">${esc(a.r)}</p>
   <div class="sgrid">${Object.entries(PN).map(([k,l])=>`<div><span>${l}</span><span>${pill(q(t,k),1)}</span></div>`).join('')}<div><span>${kr?'주가 (원)':'주가 ($)'}</span><span>${kr?num(q(t,'p'),0):num(q(t,'p'))}</span></div><div><span>시가총액</span><span>${money(t,q(t,'c'))}</span></div></div>
   ${badge(t)}<div class="links" style="margin-top:14px">${kr?`<a class="primary" href="https://m.stock.naver.com/domestic/stock/${code}/total" target="_blank" rel="noopener">네이버 증권에서 보기</a>`:U[t]?`<button class="primary" data-act="stockpage" data-sym="${esc(t)}">종목 페이지</button>`:''}</div></div>`);}
function badge(t){const x=IN[t];if(!x)return '';return `<div class="vc-in"><span>밸류체인</span>${x.at.map(a=>`<button class="vc-lk" data-vgo="${a.ti}" data-vgt="${esc(t)}">${esc(TS[a.ti].n)} › ${esc(TS[a.ti].s[a.si].n)}</button>`).join('')}</div>${relOf(t)}`;}
window.chainBadge=badge;
window.chainIdx=n=>TS.findIndex(t=>t.n===n);
renderTh();  // 테마 화면 목록에 '밸류체인 지도 보기' 단추를 붙여 다시 그림

function find(v){const s=v.trim().toLowerCase();if(!s)return [];const o=[];
  TS.forEach((t,i)=>{if(t.n.toLowerCase().includes(s))o.push([t.n.toLowerCase().startsWith(s)?0:2,'테마',t.n,`${t.s.length}단계 · ${cnt(t)}종목`,'t',i]);
    t.s.forEach(g=>{if(g.n.toLowerCase().includes(s))o.push([4,'단계',g.n,t.n,'t',i]);});});
  Object.entries(IN).forEach(([t,x])=>{const n=x.n.toLowerCase(),k=t.toLowerCase(),e=((U[t]||{}).n||'').toLowerCase(),r=x.at.map(a=>a.r).join(' ').toLowerCase();
    const w=k===s||n===s?1:n.startsWith(s)||k.startsWith(s)?1.5:n.includes(s)||(s.length>2&&e.includes(s))?3:s.length>1&&r.includes(s)?5:0;
    if(w)o.push([w,'종목',x.n,`${t.split('.')[0]} · ${x.at[0].r}`,'s',t]);});
  return o.sort((a,b)=>a[0]-b[0]).slice(0,10);}

window.chainStart=()=>{if(!TS.length||!$('#vc-map'))return;if(ready){lines(true);arrow();return;}ready=true;
  const o=TS.map((t,i)=>[i,tAvg(t,'ch')]).filter(x=>x[1]!=null).sort((a,b)=>b[1]-a[1]);cur=MAIN.length?MAIN[0].i:o.length?o[0][0]:0;chips();
  $('#vc-pop').innerHTML=['NVDA','TSLA','SPCX','PLTR','GOOGL','MSFT','AMZN','RKLB','OKLO','BE','IONQ','LLY','CRCL','JOBY','005930.KS','000660.KS','012450.KS','034020.KS'].filter(t=>IN[t]).map(t=>`<button class="vc-chip" data-vq="${t}">${esc(IN[t].n)}</button>`).join('');
  map();rels();hist();
  const inp=$('#vc-q'),box=$('#vc-box'),go=b=>{box.hidden=true;inp.value='';inp.blur();b.dataset.k==='t'?pick(+b.dataset.v):pickStock(b.dataset.v);};
  inp.addEventListener('input',()=>{const r=find(inp.value);box.innerHTML=r.map(x=>`<button data-k="${x[4]}" data-v="${esc(x[5])}"><b>${esc(x[2])}</b><span class="nmline">${x[1]} · ${esc(x[3])}</span></button>`).join('')||'<p class="empty" style="padding:10px 14px">찾는 테마나 종목이 여기에 없어요.</p>';box.hidden=!inp.value.trim();});
  inp.addEventListener('keydown',e=>{if(e.key==='Enter'){const b=box.querySelector('button');if(b&&!box.hidden)go(b);}if(e.key==='Escape')box.hidden=true;});
  box.addEventListener('click',e=>{const b=e.target.closest('button');if(b)go(b);});
  document.addEventListener('click',e=>{if(!e.target.closest('.vc-sb'))box.hidden=true;});
  $('#p-chain').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
    if(d.vt!=null){pick(+d.vt);if(d.up)$('#vc-map').scrollIntoView({block:'start',behavior:'smooth'});}
    else if(d.vh!=null)pick(+d.vh,hit);else if(d.vq)pickStock(d.vq);else if(d.vp){per=d.vp;map();}
    else if(d.vr!=null){rel=+d.vr===rel?null:+d.vr;hit=null;map();rels();if(rel!=null){const m=matchMedia('(max-width:759px)').matches;(m&&$('#vc-map .hit')||$('#vc-map')).scrollIntoView({block:m?'center':'start',behavior:'smooth'});}}
    else if(d.vx){rel=null;map();rels();}
    else if(d.vm)$('#vc-rel').classList.add('all');
    else if(d.vk)sheet(d.vk,+d.si);
    else if(d.vs!=null){const g=$('#vc-g'),s=b.closest('.vc-s'),on=!s.classList.contains('on');g.classList.toggle('dim',on);g.querySelectorAll('.on').forEach(x=>x.classList.remove('on'));if(on){s.classList.add('on');const p=g.querySelector(`path[data-si="${d.vs}"]`);if(p)p.classList.add('on');}}});
  let rw=innerWidth;addEventListener('resize',()=>{if(innerWidth!==rw&&document.body.dataset.tab==='chain'){lines(true);arrow();}rw=innerWidth;});  // 휴대폰은 스크롤만 해도 높이가 바뀌어서 너비만 봄
  if(document.fonts)document.fonts.ready.then(()=>{lines(true);arrow();});};
// 다른 화면(테마·종목·아래 창)에서 밸류체인으로 넘어오기
document.addEventListener('click',e=>{const b=e.target.closest('[data-vgo]');if(!b)return;e.preventDefault();e.stopPropagation();closeSheet();openTab('chain',true);const t=b.dataset.vgt;pick(+b.dataset.vgo,t||null);if(t){const el=$('#vc-map .hit');if(el)setTimeout(()=>el.scrollIntoView({block:'center'}),60);}});
if(document.body.dataset.tab==='chain')chainStart();}
"""


def panel_chain(d, fail) -> str:
    """밸류체인 틀. fail: 자료가 없을 때 보여 줄 문구."""
    if not (d.get("chain") or {}).get("themes"):
        return f'<div class="card"><h2>밸류체인</h2>{fail}</div>'
    svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
    return ('<div class="card vc-top"><h2>밸류체인</h2><p class="sub">테마를 고르면 재료부터 완성품까지, 어느 회사가 어느 단계를 맡는지 보여 줘요.</p>'
            f'<div class="vc-sb"><div class="search">{svg}<input id="vc-q" type="search" placeholder="테마나 종목 찾기 (예: 우주, 엔비디아, 변압기)" autocomplete="off" aria-label="밸류체인 검색"></div><div class="suggest" id="vc-box" hidden></div></div>'
            '<div class="vc-mn" id="vc-mn"><h3>요즘 메인 테마</h3><p class="sub">돈이 많이 몰리면서 최근에 오르고 있는 테마예요. 장이 끝날 때마다 다시 골라요.</p><div class="vc-ms" id="vc-ms"></div>'
            '<p class="note">최근 1달 수익률이 플러스이고 전체 테마의 중간보다 높은 테마만 놓고, 거래대금(최근 20일 평균) 순위와 상승률(1달·1주) 순위를 반반 합쳐 최대 5개를 골라요. 여러 테마에 들어 있는 종목의 거래대금은 나눠서 셌고, 미국 종목만 써요. 앞으로 오른다는 뜻은 아니에요.</p></div>'
            '<h3 class="vc-al">전체 테마 <small style="font-weight:500;font-size:13px;color:var(--ink2)">오늘 많이 오른 순서</small></h3><div class="vc-chips" id="vc-chips"></div></div>'
            '<div class="vc-map" id="vc-map"></div>'
            '<div class="card" id="vc-rc"><h2>누가 누구에게 공급하나</h2><p class="sub">하나를 누르면 위 지도에 화살표로 보여 줘요. 화살표는 물건이나 서비스가 가는 방향이에요.</p><div class="vc-rel" id="vc-rel"></div><button class="vc-more" data-vm="1"></button>'
            '<p class="note">기사, 공시, 회사 발표에서 확인한 관계만 넣었어요 (2026년 12월 23일 확인). 모든 거래처를 담은 목록은 아니고, 계약은 나중에 바뀔 수 있어요. (보도)는 회사가 직접 밝히지 않고 언론이 전한 내용이에요.</p></div>'
            '<div class="card"><h2>종목으로 찾기</h2><div class="vc-chips" id="vc-pop" style="margin-top:0"></div></div>'
            '<div class="card"><h2>달마다 어느 단계가 강했나</h2><p class="sub" id="vc-hs"></p><div class="vc-hm" id="vc-hist"></div>'
            '<p class="note">단계에 들어 있는 미국 종목의 한 달 수익률(%)을 똑같은 비중으로 평균했어요. 국내 종목은 평균에 넣지 않았고, 미국 종목이 없는 단계만 국내 종목으로 평균했어요. 마지막 칸은 아직 끝나지 않은 이번 달이에요. 지금 목록에 있는 종목으로 지난달까지 계산했기 때문에, 그동안 상장폐지된 회사는 빠져 있어요. 달이 지날수록 기록이 계속 쌓여요.</p></div>'
            '<div class="card"><h2>테마 한눈에 보기</h2><p class="sub">작은 칸 하나가 밸류체인 한 단계예요. 앞 단계부터 순서대로, 빨강은 오늘 오른 단계, 파랑은 내린 단계예요.</p><div class="vc-tl" id="vc-tiles"></div>'
            '<p class="note">단계 구분과 종목은 공개된 사업 내용을 바탕으로 직접 묶은 것이고 매수 추천이 아니에요. 한 회사가 여러 단계에서 일하면 여러 곳에 나와요. 국내 종목은 관련 사업을 하는 대표 회사만 넣었어요. 고치려면 valuechain.yaml을 바꾸면 돼요.</p></div>')
