/* The live pitch: one pitch with every layer, a timeline that moves the whole match, and 3D replays of the chances.
   An optional view of the Match Centre (match.js wireLive), loaded only when it is opened. On for the seasons in
   league.json "live_pitch" (make_pages.py writes them as <html data-live-pitch>).
   Canvas 2D with its own small camera: pr(x, y, height) turns metres on the pitch into a point on the screen.
   opt: crest(name), deltaE(a, b), probs(minute, [home, away]) or null, chain(cb) -> the moves file of the match. */
window.LIVE_PITCH=function(host,D,opt){
"use strict";
const calm=matchMedia("(prefers-reduced-motion:reduce)").matches,TAU=Math.PI*2,L=105,W=68,END=Math.max(90,D.maxMin||90);
const U=window.RS_U,esc=U.esc,he=()=>U.he(),tr=(en,h)=>he()?h:en;
const wx=(s,v)=>(s==="home"?v:100-v)*L/100,wy=(s,v)=>(s==="home"?100-v:v)*W/100;
const T=o=>o.min+(o.sec||0)/60,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),mix=(a,b,t)=>a+(b-a)*t;
const NM={home:D.home.name,away:D.away.name},mm=t=>Math.floor(Math.min(t,END-.01))+"'",last=n=>String(n||"").split(" ").pop();

// ---------- colours: a kit too dark for the navy pitch is lifted (same hue); the two sides and the goal marks stay apart
const rgb=c=>{const n=parseInt(String(c).slice(1),16);return[n>>16&255,n>>8&255,n&255]},hex=a=>"#"+a.map(v=>Math.round(v).toString(16).padStart(2,"0")).join("");
const lum=a=>(.2126*a[0]+.7152*a[1]+.0722*a[2])/255;
function lift(c){let a=rgb(c);const m=Math.max(...a,1);if(lum(a)<.42)a=a.map(v=>v*255/m);for(let i=0;i<20&&lum(a)<.42;i++)a=a.map(v=>v+(255-v)*.08);return hex(a)}
const HC=lift(D.home.color),far=(a,b)=>opt.deltaE(a,b)>=32;
const AC=[lift(D.away.color),"#e6efff","#ffb454","#58c4ff","#ff5a85"].find(c=>far(c,HC))||"#e6efff";
const GC=["#ffc247","#5dffb0","#4df0ff","#ff7af0"].find(c=>far(c,HC)&&far(c,AC))||"#ffc247";
const RGB={home:rgb(HC).join(),away:rgb(AC).join(),gold:rgb(GC).join()},dk=c=>hex(rgb(c).map((v,i)=>mix([8,22,39][i],v,.34))),DK={home:dk(HC),away:dk(AC)};

// ---------- the frame
host.style.setProperty("--lp-h",HC);host.style.setProperty("--lp-a",AC);host.style.setProperty("--lp-g",GC);
host.innerHTML=`<div class="lp-hud"><div class="lp-tm"><img src="${esc(opt.crest(NM.home))}" alt=""><div><span>${esc(NM.home)}</span><small data-e="hs"></small></div></div>
<div class="lp-sc"><span data-e="sh"></span><i>:</i><span data-e="sa"></span><small data-e="mn"></small></div>
<div class="lp-tm r"><img src="${esc(opt.crest(NM.away))}" alt=""><div><span>${esc(NM.away)}</span><small data-e="as"></small></div></div></div>
<div class="lp-wp" data-e="wp" role="img"><i></i><i></i><i></i></div>
<div class="lp-stage"><canvas data-e="c" role="img"></canvas><div class="lp-cap" data-e="cap"></div>
<div class="lp-view"><button type="button" data-e="v3" aria-pressed="true">3D</button><button type="button" data-e="exit" hidden></button></div>
<div class="lp-tip" data-e="tip"></div><div class="lp-goal" data-e="goal" aria-hidden="true"></div></div>
<div class="lp-time"><button type="button" class="lp-play" data-e="play">▶</button><div class="lp-tl" data-e="tl" tabindex="0" role="slider" aria-valuemin="0" aria-valuemax="${END}"></div></div>
<div class="lp-bar"><div class="lp-grp" data-e="lay" role="group"></div><div class="lp-grp" data-e="side" role="group"></div><div class="lp-grp" data-e="win" role="group"></div></div>
<h3 class="lp-h" data-e="rh"></h3><p class="stat-note" data-e="rp"></p><div class="lp-chips" data-e="chips"></div>`;
const E={};host.querySelectorAll("[data-e]").forEach(e=>E[e.dataset.e]=e);
const $=i=>E[i],C=$("c"),x=C.getContext("2d"),css=getComputedStyle(host),DF=css.getPropertyValue("--font-display")||"sans-serif",BF=css.getPropertyValue("--font-body")||"sans-serif";
const F=(w,s)=>`${w} ${s}px ${DF}`;
const P=(D.passes||[]).filter(p=>p.ex!=null&&p.x!=null).map(p=>{const s=p.team,o={s,t:T(p),ok:p.ok,pl:p.player,rc:p.recv,x:wx(s,p.x),y:wy(s,p.y),X:wx(s,p.ex),Y:wy(s,p.ey)};o.len=Math.hypot(o.X-o.x,o.Y-o.y);return o});
const S=(D.shots||[]).map((s,j)=>({...s,xg:s.xg||0,j,t:T(s),X:wx(s.team,s.x),Y:wy(s.team,s.y),gx:wx(s.team,100),gyy:s.gy==null?W/2:wy(s.team,s.gy),z:clamp((s.gz||0)/38*2.44,0,5)}));
const G=S.filter(s=>s.goal).map(s=>({team:s.team,t:s.t,who:s.player})).concat((D.goals||[]).filter(g=>g.own).map(g=>({team:g.team,t:g.min+.5,who:g.scorer+" (OG)"}))).sort((a,b)=>a.t-b.t);
const Dr=(D.dribbles||[]).map(d=>({s:d.team,t:T(d),ok:d.ok,x:wx(d.team,d.x),y:wy(d.team,d.y),X:wx(d.team,d.ex??d.x),Y:wy(d.team,d.ey??d.y)}));
const has=P.length>0,st={t:END,play:false,span:0,side:"both",on:{flow:has,shots:true,network:false,territory:false,takeons:false},pick:null};
let chain=null;

// ---------- score, xG and win probability at a minute (the page's own model, match.js buildWinProb)
const score=t=>{const r=[0,0];G.forEach(g=>{if(g.t<=t)r[g.team==="home"?0:1]++});return r};
const xgAt=t=>{const r=[0,0];S.forEach(s=>{if(s.t<=t)r[s.team==="home"?0:1]+=s.xg});return r};
function wp(t){
  const[h,a]=score(t);
  if(t>=END-.01||!opt.probs)return[h>a?1:0,h===a?1:0,a>h?1:0];
  return opt.probs(Math.min(t,89.5),[h,a]).map(v=>v/100);
}

// ---------- camera: turn / tilt / focus. Everything on the pitch goes through pr(x, y, height in metres)
const cam={yaw:0,tilt:.95,zoom:1,fx:52.5,fy:34,fo:0},to={...cam};
let VW=0,VH=0,port=false,K=1,ox=0,oy=0,base=0,user=0;
function raw(X,Y,Z){
  const a=X-52.5,b=Y-34,c=Math.cos(cam.yaw),s=Math.sin(cam.yaw),u=a*c-b*s,v=a*s+b*c,ct=Math.cos(cam.tilt),sn=Math.sin(cam.tilt),d=150/(150-v*sn-Z*ct);
  return[u*d,(v*ct-Z*sn)*d,d];
}
function fit(){
  let a=1e9,b=-1e9,c=1e9,e=-1e9;
  for(const X of[-3,108])for(const Y of[-2,71])for(const Z of[0,3]){const p=raw(X,Y,Z);a=Math.min(a,p[0]);b=Math.max(b,p[0]);c=Math.min(c,p[1]);e=Math.max(e,p[1])}
  const top=58,bot=30;
  K=Math.min((VW-16)/(b-a),(VH-top-bot)/(e-c));
  const f=raw(cam.fx,cam.fy,0);
  ox=mix((a+b)/2,f[0],cam.fo);oy=mix((c+e)/2,f[1],cam.fo);K*=cam.zoom;base=(top-bot)/2*(1-cam.fo);
}
const pr=(X,Y,Z=0)=>{const p=raw(X,Y,Z);return[VW/2+(p[0]-ox)*K,VH/2+base+(p[1]-oy)*K,p[2]*K]};
const is3d=()=>$("v3").getAttribute("aria-pressed")==="true";
function home(){to.yaw=(port?-Math.PI/2:0)+user;to.tilt=is3d()?(port?.62:.95):0;to.zoom=1;to.fo=0}
function size(){
  if(!C.clientWidth)return;VW=C.clientWidth;port=VW<=640;VH=Math.round(port?VW*1.28:Math.min(VW*.5,Math.max(380,innerHeight*.62)));
  const r=Math.min(devicePixelRatio||1,2);C.style.height=VH+"px";C.width=VW*r;C.height=VH*r;x.setTransform(r,0,0,r,0,0);
  if(!rp)home();timeline();caption();
}

// ---------- drawing helpers
const path=p=>{x.beginPath();p.forEach((q,i)=>i?x.lineTo(q[0],q[1]):x.moveTo(q[0],q[1]))};
const line=(p,c,w)=>{path(p);x.strokeStyle=c;x.lineWidth=w;x.stroke()};
const fillP=(p,c)=>{path(p);x.fillStyle=c;x.fill()};
const poly=a=>a.map(p=>pr(...p));
const arc=(cx,cy,r,a,b)=>{const o=[];for(let i=0;i<=40;i++){const q=a+(b-a)*i/40;o.push(pr(cx+Math.cos(q)*r,cy+Math.sin(q)*r))}return o};
const dot=(p,r,f,s,w=1.5)=>{x.beginPath();x.arc(p[0],p[1],r,0,TAU);if(f){x.fillStyle=f;x.fill()}if(s){x.strokeStyle=s;x.lineWidth=w;x.stroke()}};
const text=(s,X,Y,f,c)=>{x.font=f;x.textAlign="center";x.textBaseline="middle";x.lineWidth=3;x.strokeStyle="rgba(5,10,19,.85)";x.lineJoin="round";x.strokeText(s,X,Y);x.fillStyle=c;x.fillText(s,X,Y)};
function pitch(){
  fillP(poly([[0,0],[L,0],[L,W],[0,W]]),"#081627");
  for(let i=0;i<10;i+=2)fillP(poly([[i*10.5,0],[i*10.5+10.5,0],[i*10.5+10.5,W],[i*10.5,W]]),"rgba(120,200,240,.03)");
}
function lines(){
  const c="rgba(140,215,245,.5)",w=1.3,ends=[[0,1],[L,-1]];
  x.shadowColor="rgba(77,240,255,.5)";x.shadowBlur=6;
  line(poly([[0,0],[L,0],[L,W],[0,W],[0,0]]),c,w);line(poly([[52.5,0],[52.5,W]]),c,w);line(arc(52.5,34,9.15,0,TAU),c,w);
  ends.forEach(([g,d])=>{
    [[16.5,20.16],[5.5,9.16]].forEach(([q,h])=>line(poly([[g,34-h],[g+d*q,34-h],[g+d*q,34+h],[g,34+h]]),c,w));
    line(arc(g+d*11,34,9.15,d>0?-.927:Math.PI-.927,d>0?.927:Math.PI+.927),c,w);
  });
  x.shadowBlur=0;
  ends.forEach(([g,d])=>{
    const e=g-d*2,q=[30.34,37.66];x.globalAlpha=.35;
    for(let i=0;i<=6;i++){const y=q[0]+i*1.22;line(poly([[g,y,2.44],[e,y,2.44],[e,y,0]]),"#9fd8ee",.6)}
    for(let i=0;i<=3;i++)line(poly([[e,q[0],i*.81],[e,q[1],i*.81]]),"#9fd8ee",.6);
    x.globalAlpha=1;line(poly([[g,q[0],0],[g,q[0],2.44],[g,q[1],2.44],[g,q[1],0]]),"#fff",2.2);
  });
}
const inWin=t=>t<=st.t&&(!st.span||t>st.t-st.span),sides=()=>st.side==="both"?["home","away"]:[st.side];

// ---------- pass flow: the pass with the most look-alikes (start and end within 11 m) makes a lane; take it out, repeat
let lanes=[],laneKey="";
function findLanes(){
  const k=[Math.round(st.t*(st.play?.5:4)),st.span,st.side].join();
  if(k===laneKey)return;
  laneKey=k;lanes=[];
  const R=121,max=st.side==="both"?8:13,mn=st.span?2:3,near=(p,q)=>(p.x-q.x)**2+(p.y-q.y)**2<R&&(p.X-q.X)**2+(p.Y-q.Y)**2<R;
  for(const s of sides()){
    let a=P.filter(p=>p.s===s&&p.ok&&p.len>9&&inWin(p.t));
    for(let n=0;n<max&&a.length;n++){
      let best=null,bn=0;
      for(const p of a){let c=0;for(const q of a)if(near(p,q))c++;if(c>bn){bn=c;best=p}}
      if(bn<mn)break;
      const g=a.filter(q=>near(best,q)),m=f=>g.reduce((z,q)=>z+q[f],0)/g.length,set=new Set(g);
      const l={s,n:g.length,g,x:m("x"),y:m("y"),X:m("X"),Y:m("Y"),seed:n*.37};
      l.len=Math.hypot(l.X-l.x,l.Y-l.y);l.fwd=(l.X-l.x)*(s==="home"?1:-1)>6;
      lanes.push(l);a=a.filter(q=>!set.has(q));
    }
  }
}
const lp=(l,u)=>{const b=Math.sin(u*Math.PI),nx=-(l.Y-l.y)/l.len,ny=(l.X-l.x)/l.len;return[mix(l.x,l.X,u)+nx*b*l.len*.09,mix(l.y,l.Y,u)+ny*b*l.len*.09,b*l.len*.1]};
function flow(now){
  findLanes();
  const mx=Math.max(1,...lanes.map(l=>l.n)),sel=st.pick&&st.pick.lane;
  x.globalCompositeOperation="lighter";
  for(const l of lanes){
    const w=1.5+6*Math.sqrt(l.n/mx),c=RGB[l.s],f=sel&&sel!==l?.2:1;
    let q=pr(...lp(l,0));
    for(let i=1;i<=18;i++){const n=pr(...lp(l,i/18));line([q,n],`rgba(${c},${(.06+.34*i/18)*(l.fwd?1.25:.8)*f})`,w);q=n}
    const e=pr(...lp(l,1)),k=pr(...lp(l,.93)),a=Math.atan2(e[1]-k[1],e[0]-k[0]),z=5+w;
    fillP([[e[0]+Math.cos(a)*z*.6,e[1]+Math.sin(a)*z*.6],[e[0]+Math.cos(a+2.5)*z,e[1]+Math.sin(a+2.5)*z],[e[0]+Math.cos(a-2.5)*z,e[1]+Math.sin(a-2.5)*z]],`rgba(${c},${.75*f})`);
    if(calm)continue;
    const m=Math.min(4,1+Math.round(l.n/mx*3));
    for(let i=0;i<m;i++){const u=(now/(900+l.len*22)+i/m+l.seed)%1;for(let h=0;h<5;h++){const v=u-h*.022;if(v>0)dot(pr(...lp(l,v)),2.6-h*.42,`rgba(255,255,255,${(.9-h*.18)*f*Math.min(1,(1-u)*6)})`)}}
  }
  if(sel)for(const p of sel.g)line([pr(p.x,p.y),pr(p.X,p.Y)],`rgba(${RGB[p.s]},.5)`,1);
  x.globalCompositeOperation="source-over";
}
let terr=null,terrKey="";
function territory(){
  const nx=21,ny=14,k=[Math.round(st.t*4),st.span].join();
  if(k!==terrKey){
    terrKey=k;terr=new Float32Array(nx*ny);
    for(const p of P){
      if(!inWin(p.t))continue;
      const v=p.s==="home"?1:-1;
      for(const[a,b]of[[p.x,p.y],[p.X,p.Y]]){
        const i=a/L*nx-.5,j=b/W*ny-.5;
        for(let c=Math.max(0,Math.floor(i)-1);c<=i+2&&c<nx;c++)for(let r=Math.max(0,Math.floor(j)-1);r<=j+2&&r<ny;r++)terr[r*nx+c]+=v*Math.exp(-((c-i)**2+(r-j)**2)/1.3);
      }
    }
  }
  const mx=Math.max(.001,...terr.map(Math.abs)),cw=L/nx,ch=W/ny,q=.1;
  for(let r=0;r<ny;r++)for(let c=0;c<nx;c++){
    const v=terr[r*nx+c],s=v>0?"home":"away";
    if(st.side!=="both"&&s!==st.side)continue;
    fillP(poly([[(c+q)*cw,(r+q)*ch],[(c+1-q)*cw,(r+q)*ch],[(c+1-q)*cw,(r+1-q)*ch],[(c+q)*cw,(r+1-q)*ch]]),`rgba(${RGB[s]},${Math.pow(Math.abs(v)/mx,.75)*.62})`);
  }
}
let nodes=[];
function network(){
  nodes=[];
  for(const s of sides()){
    const m={},K2={},lu=D.lineups[s];
    lu.starters.map(p=>({...p,st:1})).concat(lu.subs).forEach(p=>{if((p.st||p.on!=null&&p.on<=st.t)&&(p.off==null||p.off>st.t))m[p.name]={...p,s,n:0,x:0,y:0}});
    for(const p of P){
      if(p.s!==s||!inWin(p.t))continue;
      const a=m[p.pl],b=p.ok&&m[p.rc];
      if(a){a.n++;a.x+=p.x;a.y+=p.y}
      if(b){b.n++;b.x+=p.X;b.y+=p.Y}
      if(a&&b&&a!==b){const k=[p.pl,p.rc].sort().join("|");K2[k]=(K2[k]||0)+1}
    }
    const v=Object.values(m).filter(p=>p.n);v.forEach(p=>{p.x/=p.n;p.y/=p.n});
    const mx=Math.max(1,...Object.values(K2)),mn=Math.max(1,...v.map(p=>p.n));
    for(const k in K2){if(K2[k]<mx*.22)continue;const[a,b]=k.split("|").map(q=>m[q]);line([pr(a.x,a.y,.6),pr(b.x,b.y,.6)],`rgba(${RGB[s]},${.15+.5*K2[k]/mx})`,1+5*K2[k]/mx)}
    v.forEach(p=>{p.r=9+7*Math.sqrt(p.n/mn);p.p=pr(p.x,p.y,.6);nodes.push(p)});
  }
  nodes.sort((a,b)=>a.p[1]-b.p[1]).forEach(p=>{
    dot(p.p,p.r,DK[p.s],`rgb(${RGB[p.s]})`,2);text(p.num,p.p[0],p.p[1],F(700,13),"#fff");
    if(st.side!=="both"||st.pick&&st.pick.node===p.name)text(last(p.name),p.p[0],p.p[1]+p.r+9,`500 12px ${BF}`,"#cfe0ee");
  });
}
function takeons(){
  for(const d of Dr){
    if(!inWin(d.t)||st.side!=="both"&&d.s!==st.side)continue;
    const p=pr(d.x,d.y),c=RGB[d.s];
    if(d.ok){line([p,pr(d.X,d.Y)],`rgba(${c},.8)`,2);dot(p,4,`rgb(${c})`)}
    else{line([[p[0]-4,p[1]-4],[p[0]+4,p[1]+4]],`rgba(${c},.7)`,2);line([[p[0]+4,p[1]-4],[p[0]-4,p[1]+4]],`rgba(${c},.7)`,2)}
  }
}
const seen=()=>S.filter(s=>inWin(s.t)&&(st.side==="both"||s.team===st.side));
function shots(){
  for(const s of seen().sort((a,b)=>pr(a.X,a.Y)[1]-pr(b.X,b.Y)[1])){
    const c=s.goal?RGB.gold:RGB[s.team],p=pr(s.X,s.Y),q=pr(s.X,s.Y,1.2+s.xg*13),flat=Math.hypot(q[0]-p[0],q[1]-p[1])<4,r=3.5+Math.sqrt(s.xg)*8,k=st.pick&&st.pick.shot===s;
    if(s.goal||k){const e=[];for(let i=0;i<=14;i++){const u=i/14;e.push(pr(mix(s.X,s.gx,u),mix(s.Y,s.gyy,u),mix(0,s.z,u)+Math.sin(u*Math.PI)*.6))}line(e,`rgba(${c},.85)`,2)}
    if(!flat){const g=x.createLinearGradient(p[0],p[1],q[0],q[1]);g.addColorStop(0,`rgba(${c},.1)`);g.addColorStop(1,`rgba(${c},.95)`);line([p,q],g,s.goal?4:2.5)}
    const age=st.t-s.t;
    if(st.play&&age<2&&!calm)dot(p,r+age*16,null,`rgba(${c},${1-age/2})`,2);
    x.shadowColor=`rgba(${c},.9)`;x.shadowBlur=s.goal?18:8;
    s.p=flat?p:q;dot(s.p,r*(flat?1:.8),s.onTarget||s.goal?`rgba(${c},.95)`:"rgba(8,22,39,.9)",`rgb(${c})`,k?3.5:1.8);x.shadowBlur=0;
  }
}

// ---------- the 3D replay of one chance (the move from possession_value.py's chains)
let rp=null;
const DEF={1:["tackle","תיקול"],2:["interception","חטיפה"],3:["ball recovery","החזרת כדור"],4:["block","חסימה"],5:["clearance","הרחקה"],6:["aerial duel","דו־קרב אווירי"],7:["keeper","שוער"],8:["challenge","ניסיון תיקול"],9:["block","חסימה"]};
const KIND=a=>a[0]===0?(a[7]?tr("pass","מסירה"):tr("missed pass","מסירה שלא הגיעה")):a[0]===1?tr("take-on","דריבל"):a[0]===2?tr("shot","בעיטה"):tr(...(DEF[a[9]]||["duel","מאבק"]));
const END_=s=>s.goal?tr("goal","שער"):s.blocked?tr("blocked","נחסמה"):s.onTarget?tr("saved","נהדפה"):s.post?tr("woodwork","קורה או משקוף"):tr("off target","מחוץ למסגרת");
const shotLine=s=>`<b>${mm(s.t)} ${esc(s.player)}</b> · ${END_(s)} · xG ${U.xg(s.xg)}`;
function replay(j){
  const s=S[j],c=chain&&chain.s.find(q=>q.j===j);if(!c)return;
  stop();st.pick=null;st.t=s.t;
  const seg=[];let at=null;
  c.a.forEach(a=>{
    const p=[wx(s.team,a[3]),wy(s.team,a[4])];
    if(at){const d=Math.hypot(p[0]-at[0],p[1]-at[1]);if(d>.6)seg.push({a:at,b:p,z1:0,h:0,ms:120+d*22,w:null})}
    at=p;
    if(a[0]===2)seg.push({a:p,b:[s.gx,s.gyy],z1:s.z,h:s.z<1?.5:.9,ms:1700,w:a,shot:true});
    else if(a[0]===3)seg.push({a:p,b:p,z1:0,h:0,ms:350,w:a});
    else{const b=[wx(s.team,a[5]),wy(s.team,a[6])],d=Math.hypot(b[0]-p[0],b[1]-p[1]);seg.push({a:p,b,z1:0,h:a[0]===1?0:d>28?d*.13:d*.02,ms:260+d*24,w:a});at=b}
  });
  rp={s,seg,i:0,u:0,last:performance.now()};
  $("exit").hidden=false;$("v3").hidden=true;$("cap").innerHTML="";
  const g=s.team==="home"?1:-1;
  to.yaw=port?-Math.PI/2*g:-.28*g;to.tilt=port?.95:1.08;to.zoom=port?1.45:1.5;to.fo=.85;
  hud();cursor();C.scrollIntoView({block:"center",behavior:calm?"auto":"smooth"});
}
function endReplay(){rp=null;$("exit").hidden=true;$("v3").hidden=false;$("tip").classList.remove("on");home();caption();hud()}
const at3=(g,u)=>[mix(g.a[0],g.b[0],u),mix(g.a[1],g.b[1],u),g.z1*u+Math.sin(u*Math.PI)*g.h+.11];
function drawReplay(now){
  const dt=Math.min(60,now-rp.last),n=rp.seg.length,s=rp.s;rp.last=now;
  if(rp.i<n){rp.u+=dt/rp.seg[rp.i].ms;if(rp.u>=1){rp.i++;rp.u=0;if(rp.i>=n&&s.goal)flash(s.player)}}
  const g=rp.seg[Math.min(rp.i,n-1)],u=rp.i>=n?1:rp.u;
  const col=q=>{if(!q.w)return"150,175,200";if(q.shot)return s.goal?RGB.gold:"255,255,255";const v=q.w[8];return v>4?"105,255,180":v<-4?"255,95,95":"150,190,220"};
  let num=0;
  rp.seg.forEach((q,i)=>{
    if(q.w)num++;
    if(i>rp.i)return;
    const e=i<rp.i?1:u,pts=[];for(let k=0;k<=14;k++)pts.push(pr(...at3(q,e*k/14)));
    if(!q.w)x.setLineDash([3,5]);
    x.shadowColor=`rgb(${col(q)})`;x.shadowBlur=q.w?10:0;line(pts,`rgba(${col(q)},${q.w?.9:.4})`,q.shot?3.5:q.w?2.8:1.5);x.setLineDash([]);x.shadowBlur=0;
    if(q.w){const p=pr(q.a[0],q.a[1]),own=q.w[1],tm=own?s.team:s.team==="home"?"away":"home";dot(p,8,DK[tm],`rgb(${RGB[tm]})`,1.8);text(num,p[0],p[1],F(700,11),"#fff")}
  });
  const b=at3(g,u),q=pr(...b),sh=pr(b[0],b[1],0),r=Math.max(3.6,.42*q[2]);
  x.beginPath();x.ellipse(sh[0],sh[1],r,r*.45,0,0,TAU);x.fillStyle="rgba(0,0,0,.5)";x.fill();
  x.shadowColor="#fff";x.shadowBlur=16;dot(q,r,"#fff");x.shadowBlur=0;
  const cl=g.shot||rp.i>=n;to.zoom=cl?(port?2.3:2.7):port?1.45:1.5;to.fo=cl?1:.85;to.fx=cl?mix(b[0],s.gx,.6):clamp(mix(b[0],s.gx,.35),12,93);to.fy=mix(b[1],34,.4);
  const w=rp.i>=n?rp.seg[n-1].w:(g.w||(rp.seg[rp.i+1]||{}).w);
  if(w&&w!==rp.shown){rp.shown=w;const v=w[8]/10;$("cap").innerHTML=`<b>${esc(chain.n[w[2]])}</b><span>${KIND(w)} · <bdi dir="ltr">${v>=0?"+":"−"}${Math.abs(v).toFixed(1)}</bdi> ${tr("pts of scoring chance","נק' אחוז לסיכוי להבקיע")}</span>`;
    $("tip").innerHTML=shotLine(s);$("tip").classList.add("on")}
}

// ---------- loop
let prev=0;
let open=false,seen_=true,run=false;
const wake=()=>{if(!run&&open&&seen_){run=true;prev=performance.now();if(rp)rp.last=prev;requestAnimationFrame(frame)}};
function frame(now){
  if(!open||!seen_){run=false;return}
  const dt=Math.min(80,now-prev);prev=now;
  for(const k in cam)cam[k]=calm?to[k]:cam[k]+(to[k]-cam[k])*Math.min(1,dt*.0055);
  if(st.play){
    const o=st.t;st.t=Math.min(END,st.t+dt/1000*2.4);
    G.forEach(g=>{if(g.t>o&&g.t<=st.t)flash(mm(g.t)+" "+g.who)});
    if(st.t>=END)stop();
    hud();cursor();
  }
  fit();x.clearRect(0,0,VW,VH);pitch();
  if(!rp&&st.on.territory)territory();
  lines();
  if(rp)drawReplay(now);
  else{
    if(st.on.flow)flow(now);
    if(st.on.takeons)takeons();
    if(st.on.network)network();
    if(st.on.shots)shots();
    if(!port){
      const a=pr(88,72),b=pr(17,72);
      text(NM.home+" →",a[0],a[1]+6,F(600,14),`rgba(${RGB.home},.95)`);text("← "+NM.away,b[0],b[1]+6,F(600,14),`rgba(${RGB.away},.85)`);
    }else{const a=pr(-3,34);text(NM.home+" ↑",a[0],a[1]+8,F(600,13),`rgba(${RGB.home},.95)`)}
  }
  requestAnimationFrame(frame);
}
function flash(b){const g=$("goal");g.innerHTML=tr("GOAL","שער!")+"<small></small>";g.lastChild.textContent=b;g.classList.remove("on");void g.offsetWidth;g.classList.add("on")}
function hud(){
  const[a,b]=score(st.t),q=xgAt(st.t),w=wp(st.t),pc=v=>v>0&&v<.01?"<1%":v>.99&&v<1?">99%":Math.round(v*100)+"%";
  $("sh").textContent=a;$("sa").textContent=b;$("mn").textContent=st.t>=END-.01?tr("Full time","סיום"):mm(st.t);
  $("hs").textContent=`xG ${U.xg(q[0])}`+(opt.probs?` · ${tr("win","ניצחון")} ${pc(w[0])}`:"");$("as").textContent=`xG ${U.xg(q[1])}`+(opt.probs?` · ${tr("win","ניצחון")} ${pc(w[2])}`:"");
  [...$("wp").children].forEach((e,i)=>e.style.flexGrow=Math.max(w[i],.004)*100);
  $("wp").setAttribute("aria-label",`${tr("Win probability","סיכויי ניצחון")}: ${NM.home} ${pc(w[0])}, ${tr("draw","תיקו")} ${pc(w[1])}, ${NM.away} ${pc(w[2])}`);
  $("tl").setAttribute("aria-valuenow",Math.round(st.t));$("tl").setAttribute("aria-valuetext",mm(st.t));
}
function caption(){
  if(rp)return;
  const o=st.on,n=[o.flow&&tr("main passing lanes","נתיבי המסירות העיקריים"),o.shots&&tr("shots (taller = better chance)","בעיטות (גבוה יותר = הזדמנות טובה יותר)"),o.network&&tr("who passed to whom","מי מסר למי"),o.territory&&tr("who had the ball where","מי החזיק בכדור ואיפה"),o.takeons&&tr("take-ons","דריבלים")].filter(Boolean);
  $("cap").innerHTML=`<b>${st.span?tr("Last 10 minutes","10 הדקות האחרונות"):tr("From kick-off","מתחילת המשחק")}</b>`+(port?"":`<span>${n.join(" · ")||tr("Pick a layer below","בחרו שכבה למטה")}</span>`);
}

// ---------- timeline: xG race above, win probability ribbon below; drag to move through the match
let TW=0;const tx=t=>34+(TW-46)*t/END;
function timeline(){
  const e=$("tl");TW=e.clientWidth;
  const H=e.clientHeight,top=22,bot=H-46,mx=Math.max(...xgAt(END))*1.08,y=v=>bot-(bot-top)*v/mx;
  const race=k=>{let v=0,d=`M${tx(0)} ${y(0)}`;S.filter(s=>s.team===k).sort((a,b)=>a.t-b.t).forEach(s=>{d+=`H${tx(s.t)}`;v+=s.xg;d+=`V${y(v)}`});return d+`H${tx(END)}`};
  let g="",m="";const N=Math.floor(TW/4),h=14,Y=bot+8;
  for(let i=0;i<N;i++){const w=wp(i/N*END),X=tx(i/N*END),q=tx((i+1)/N*END)-X+.4;let o=0;["var(--lp-h)","#4a5a70","var(--lp-a)"].forEach((c,k)=>{g+=`<rect x="${X}" y="${Y+h*o}" width="${q}" height="${h*w[k]}" fill="${c}" shape-rendering="crispEdges"/>`;o+=w[k]})}
  for(let t=0;t<=90;t+=15)m+=`<text x="${tx(t)}" y="${H-7}" text-anchor="middle">${t}'</text>`;
  const gl=G.map(s=>`<circle cx="${tx(s.t)}" cy="${y(xgAt(s.t)[s.team==="home"?0:1])}" r="5" fill="var(--lp-g)" stroke="#0a1322" stroke-width="2"/>`).join("");
  e.innerHTML=`<svg><text x="8" y="15">xG</text><text x="6" y="${Y+11}">${tr("Win","סיכוי")}</text><line x1="${tx(45)}" x2="${tx(45)}" y1="${top}" y2="${bot}" stroke="var(--line)"/><path d="${race("home")}V${bot}H${tx(0)}Z" fill="rgba(${RGB.home},.14)"/><path d="${race("away")}" fill="none" stroke="var(--lp-a)" stroke-width="2"/><path d="${race("home")}" fill="none" stroke="var(--lp-h)" stroke-width="2.5"/>${gl}${g}${m}<g class="lp-cur"><rect y="0" width="${TW}" height="${bot+23}" fill="#0a1322" opacity=".68"/><line y1="4" y2="${bot+24}" stroke="var(--accent)" stroke-width="2"/><circle cy="8" r="6" fill="var(--accent)"/></g></svg>`;
  cursor();
}
function cursor(){const g=$("tl").querySelector(".lp-cur"),X=tx(st.t);if(!g)return;g.children[0].setAttribute("x",X);g.children[1].setAttribute("x1",X);g.children[1].setAttribute("x2",X);g.children[2].setAttribute("cx",X)}
function stop(){st.play=false;$("play").textContent="▶";$("play").setAttribute("aria-label",tr("Play the match","הפעלת המשחק"))}
function clear(){st.pick=null;$("tip").classList.remove("on")}
function seek(t){if(rp)endReplay();st.t=clamp(t,0,END);clear();hud();cursor()}
const tl=$("tl"),sk=e=>seek((e.clientX-tl.getBoundingClientRect().left-34)/(TW-46)*END);
tl.onpointerdown=e=>{tl.setPointerCapture(e.pointerId);stop();sk(e)};
tl.onpointermove=e=>{if(e.buttons)sk(e)};
tl.onkeydown=e=>{const d={ArrowRight:1,ArrowLeft:-1,PageUp:10,PageDown:-10}[e.key];if(d){e.preventDefault();stop();seek(st.t+d)}};
$("play").onclick=()=>{if(rp)endReplay();if(st.play)return stop();if(st.t>=END-.1)st.t=0;clear();st.play=true;$("play").textContent="❚❚";$("play").setAttribute("aria-label",tr("Pause","השהיה"))};
$("v3").onclick=e=>{e.currentTarget.setAttribute("aria-pressed",!is3d());user=0;home()};
$("exit").onclick=endReplay;
const GROUPS=[];
function group(id,o,get,set){
  const row=o.map(([k,en,h])=>{const b=document.createElement("button");b.type="button";b.onclick=()=>{set(k);clear();if(rp)endReplay();sync();caption()};$(id).append(b);return{b,k,en,h}});
  GROUPS.push({row,get});
}
const sync=()=>GROUPS.forEach(g=>g.row.forEach(r=>{r.b.textContent=tr(r.en,r.h);r.b.setAttribute("aria-pressed",!!g.get(r.k))}));
group("lay",[["flow","Pass flow","זרימת מסירות"],["shots","Shots","בעיטות"],["network","Network","רשת מסירות"],["territory","Territory","שליטה בשטח"],["takeons","Take-ons","דריבלים"]].filter(l=>has||l[0]==="shots"||l[0]==="takeons"&&Dr.length),k=>st.on[k],k=>st.on[k]=!st.on[k]);
group("side",[["both","Both","שתי הקבוצות"],["home",NM.home,NM.home],["away",NM.away,NM.away]],k=>st.side===k,k=>st.side=k);
group("win",[[0,"From kick-off","מתחילת המשחק"],[10,"Last 10 min","10 דקות אחרונות"]],k=>st.span===k,k=>st.span=k);
function chips(){
  const l=chain?S.filter(s=>chain.s.some(c=>c.j===s.j)&&(s.goal||s.xg>=.1)):[];
  $("rh").hidden=$("rp").hidden=!l.length;$("chips").textContent="";
  l.forEach(s=>{const b=document.createElement("button");b.type="button";b.style.setProperty("--c",`var(--lp-${s.team==="home"?"h":"a"})`);if(s.goal)b.className="g";
    b.innerHTML=`${mm(s.t)} ${esc(s.player)} <em>${s.goal?tr("Goal","שער"):"xG "+U.xg(s.xg)}</em>`;b.onclick=()=>replay(s.j);$("chips").append(b)});
}
function labels(){
  [$("lay").parentNode,$("rh"),$("rp"),$("chips")].forEach(e=>e.dir=he()?"rtl":"ltr");
  sync();chips();caption();hud();timeline();if(rp)rp.shown=null;else clear();
  $("exit").textContent=tr("Back to match","חזרה למשחק");$("rh").textContent=tr("Replay a chance in 3D","שידור חוזר בתלת־ממד");
  $("rp").textContent=tr("The move that led to the shot, action by action, then the shot itself. Where each action starts and ends is real; the ball's height on the way is an estimate.","המהלך שהוביל לבעיטה, פעולה אחרי פעולה, ואז הבעיטה עצמה. נקודות ההתחלה והסיום של כל פעולה אמיתיות; גובה הכדור בדרך הוא הערכה.");
  C.setAttribute("aria-label",tr("Match pitch. Drag to turn it, tap a mark for details.","מגרש המשחק. גררו כדי לסובב, הקישו על סימון לפרטים."));
  $("tl").setAttribute("aria-label",tr("Match minute","דקת המשחק"));$("play").setAttribute("aria-label",st.play?tr("Pause","השהיה"):tr("Play the match","הפעלת המשחק"));
  [["lay","Layers","שכבות"],["side","Team","קבוצה"],["win","Time span","טווח זמן"]].forEach(q=>$(q[0]).setAttribute("aria-label",tr(q[1],q[2])));
}

// ---------- drag turns the pitch; a tap picks a shot, a player or a passing lane
let dn=null;
C.onpointerdown=e=>{dn={x:e.clientX,y:e.clientY,u:user,m:0};C.setPointerCapture(e.pointerId)};
C.onpointermove=e=>{if(!dn)return;const d=e.clientX-dn.x;dn.m=Math.max(dn.m,Math.abs(d)+Math.abs(e.clientY-dn.y));if(dn.m>6&&!rp){user=clamp(dn.u-d*.005,-.9,.9);home()}};
C.onpointercancel=()=>dn=null;
C.onpointerup=e=>{
  if(!dn)return;
  const m=dn.m;dn=null;if(m>6||rp)return;
  const r=C.getBoundingClientRect(),X=e.clientX-r.left,Y=e.clientY-r.top,d=p=>p?Math.hypot(p[0]-X,p[1]-Y):1e9;let b=null,t="";
  if(st.on.shots){const s=seen().sort((a,b)=>d(a.p)-d(b.p))[0];if(s&&d(s.p)<20){b={shot:s};t=shotLine(s)}}
  if(!b&&st.on.network){const n=nodes.slice().sort((a,b)=>d(a.p)-d(b.p))[0];if(n&&d(n.p)<24){b={node:n.name};t=`<b>${n.num} ${esc(n.name)}</b> · ${n.n} ${tr("passes made or received","מסירות שמסר או קיבל")}`}}
  if(!b&&st.on.flow){
    let q=null,z=22;lanes.forEach(l=>{for(let i=0;i<=20;i++){const v=d(pr(...lp(l,i/20)));if(v<z){z=v;q=l}}});
    if(q){const c={};q.g.forEach(p=>c[p.pl]=(c[p.pl]||0)+1);const w=Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,2).map(v=>v[0]+" "+v[1]).join(", ");b={lane:q};t=`<b>${esc(NM[q.s])}: ${q.n} ${tr("similar passes","מסירות דומות")}</b> · ${tr("most from","הכי הרבה:")} ${esc(w)}`}
  }
  st.pick=b;$("tip").innerHTML=t;$("tip").classList.toggle("on",!!b);
};
new ResizeObserver(size).observe($("tl"));
if(window.IntersectionObserver)new IntersectionObserver(e=>{seen_=e[e.length-1].isIntersecting;wake()}).observe(C);
new MutationObserver(labels).observe(document.documentElement,{attributes:true,attributeFilter:["data-site-lang"]});
$("wp").hidden=!opt.probs;labels();
opt.chain(c=>{chain=c;chips()});
return{open(){open=true;size();Object.assign(cam,to);if(!calm)cam.tilt=0;wake()},close(){open=false;stop();if(rp)endReplay()}};
};
