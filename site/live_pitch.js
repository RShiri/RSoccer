/* The live pitch: one question at a time about the match (chances, attacks, passes, dribbles, shape, control, defence, players),
   a range of minutes that every question reads, a step-by-step 3D replay of each chance, and "Match story": the goals, the big
   chances and the red cards one after the other (tell()).
   An optional view of the Match Centre (match.js wireLive), loaded only when it is opened. On for the seasons in
   league.json "live_pitch" (make_pages.py writes them as <html data-live-pitch>).
   SVG with its own small camera: pr(x, y, height) turns metres on the pitch into a point on the screen; the same code draws the saved image and video.
   opt: crest(name), deltaE(a, b), probs(minute, [home, away]) or null, acc [home, away] pass accuracy or null,
   chain(cb) -> the moves file (pv/chains), extra(cb) -> defending, momentum, market values (pv/live, tools/live_extra.py).
   Styles: "the live pitch" at the end of match.css. */
window.LIVE_PITCH=function(host,M,opt){
"use strict";
const U=window.RS_U,esc=U.esc,ROOT=document.documentElement,L=105,W=68,END=Math.max(90,M.maxMin||90,...(M.shots||[]).map(s=>Math.ceil(s.min+(s.sec||0)/60))),NM={home:M.home.name,away:M.away.name};
const mix=(a,b,t)=>a+(b-a)*t,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),calm=matchMedia("(prefers-reduced-motion:reduce)").matches,touch=matchMedia("(hover:none)").matches;
const wx=(s,v)=>(s==="home"?v:100-v)*L/100,wy=(s,v)=>(s==="home"?100-v:v)*W/100,OTHER={home:"away",away:"home"};
const mm=t=>Math.floor(Math.min(t,END-.01))+"'",sur=n=>String(n||"").split(" ").pop(),bd=s=>`<bdi>${esc(s)}</bdi>`,mi2=s=>"\u2066"+s+"\u2069",mi=t=>mi2(mm(t));

/* ---------- the match, in one shape ---------- */
const flat=s=>["starters","subs"].flatMap((k,i)=>((M.lineups&&M.lineups[s]||{})[k]||[]).map(p=>({...p,st:!i,mins:p.mins||0})));
/* pictures: art.js, a portrait or the shirt he wore */
const LN={home:flat("home"),away:flat("away")},LU={},NUM={},PH={};for(const s in LN)LN[s].forEach(p=>{LU[p.name]={...p,s};NUM[p.name]=p.num;PH[p.name]=RS_ART.src(p.photo,NM[s],{num:p.num??""})});
const KEY=1,AST=2,CRS=4,THR=8,PRG=16,X={df:[],gk:[],mom:[],mv:{},form:["",""],S:null,ev:[]};
const P=(M.passes||[]).filter(p=>p.x!=null&&p.ex!=null).map(p=>{const s=p.team,o={s,t:p.min+(p.sec||0)/60,ok:p.ok,pl:p.player,rc:p.recv,x:wx(s,p.x),y:wy(s,p.y),X:wx(s,p.ex),Y:wy(s,p.ey),r:[0,p.x,p.y,p.ex,p.ey],f:(p.key?KEY:0)|(p.assist?AST:0)|(p.cross?CRS:0)|(p.through?THR:0)|(p.prog?PRG:0)};o.len=Math.hypot(o.X-o.x,o.Y-o.y);return o});
/* the scorers' list credits assists the pass feed leaves unmarked: the scorer's last pass received from that player */
(M.goals||[]).forEach(g=>{if(!g.assist)return;const c=P.filter(p=>p.s===g.team&&p.pl===g.assist&&p.rc===g.scorer&&p.ok&&p.t>=g.min-1&&p.t<g.min+1);if(c.length)c[c.length-1].f|=AST});
const S=(M.shots||[]).map((s,j)=>({...s,s:s.team,xg:s.xg||0,j,t:s.min+(s.sec||0)/60,X:wx(s.team,s.x),Y:wy(s.team,s.y),gX:wx(s.team,100),gY:s.gy==null?W/2:wy(s.team,s.gy),z:clamp((s.gz||0)/38*2.44,0,5),c:null}));
const OG=(M.goals||[]).filter(g=>g.own).map(g=>({team:g.team,t:g.min+.5,who:g.scorer}));
const G=S.filter(s=>s.goal).map(s=>({team:s.team,t:s.t,who:s.player})).concat(OG.map(g=>({...g,own:1}))).sort((a,b)=>a.t-b.t);
const DR=(M.dribbles||[]).map(d=>({...d,s:d.team,t:d.min+(d.sec||0)/60,X:wx(d.team,d.ex??d.x),Y:wy(d.team,d.ey??d.y),x0:wx(d.team,d.x),y0:wy(d.team,d.y)}));
const HEAT=M.heat||{home:{},away:{}},has=P.length>0;let DF=[],CN=[];
const eur=n=>n?`€${n>=1e7?Math.round(n/1e6):(n/1e6).toFixed(1)}m`:"",face=n=>PH[n]?`<img class="ph" src="${esc(PH[n])}" alt="" width="34" height="34" loading="lazy">`:'<i class="ph"></i>';

/* ---------- colours: the clubs' own, lifted when too dark for the pitch; the goal mark is the page's accent. All three stay apart ---------- */
const rgb=c=>{const n=parseInt(String(c).slice(1),16);return[n>>16&255,n>>8&255,n&255]},hex=a=>"#"+a.map(v=>Math.round(v).toString(16).padStart(2,"0")).join(""),lum=a=>(.2126*a[0]+.7152*a[1]+.0722*a[2])/255;
function lift(c){let a=rgb(c);const m=Math.max(...a,1);if(lum(a)<.36)a=a.map(v=>v*255/m);for(let i=0;i<20&&lum(a)<.36;i++)a=a.map(v=>v+(255-v)*.08);return hex(a)}
const far=(a,b)=>opt.deltaE(a,b)>=32,COL={home:lift(M.home.color)};
COL.away=[lift(M.away.color),"#e6efff","#ffb454","#58c4ff","#ff5a85"].find(c=>far(c,COL.home))||"#e6efff";
let AC="#ffc247",TH={mid:"#5a606b",hot:255};
function look(){
  const c=ROOT.getAttribute("data-site-style")!=="a",a=getComputedStyle(ROOT).getPropertyValue("--accent").trim();TH={mid:c?"#5d7a8c":"#5a606b",hot:255};
  AC=[/^#[0-9a-f]{6}$/i.test(a)?a:"#ffc247","#ffc247","#5dffb0","#4df0ff","#ff7af0"].find(q=>far(q,COL.home)&&far(q,COL.away))||"#ffc247";
  for(const[k,v]of[["--h",COL.home],["--a",COL.away],["--g",AC]])host.style.setProperty(k,v);
}

/* ---------- the frame ---------- */
host.innerHTML=`<div class="top"><div class="hud"><div class="tm"><img src="${esc(opt.crest(NM.home))}" alt="" width="44" height="44"><div>${bd(NM.home)}<i style="background:var(--h)"></i></div></div><div class="scr" data-e="score" dir="ltr"></div><div class="tm r"><img src="${esc(opt.crest(NM.away))}" alt="" width="44" height="44"><div>${bd(NM.away)}<i style="background:var(--a)"></i></div></div></div></div>
<div class="sts" data-e="stats"></div>
<div class="nav" data-e="nav" role="group"></div>
<div class="hdr"><div class="hx"><div class="q" role="heading" aria-level="3" data-e="h1"></div><p class="sub" data-e="sub"></p></div><div class="flt"><div class="sg" data-e="side" role="group"></div><select data-e="type"></select><select data-e="who"></select><select data-e="cmp"></select><i class="gap"></i><button type="button" data-e="face" class="tg"></button><button type="button" data-e="over" class="tg"></button><button type="button" data-e="d3" class="tg"></button></div></div>
<div class="pc" data-e="card" hidden></div>
<div class="mn" data-e="mn"><div class="mg">
<div class="stg" data-e="stage"><svg data-e="p" role="img"></svg><div class="flash" data-e="goal" aria-hidden="true"></div><div class="cap" data-e="cap" aria-live="polite"></div><div class="tip" data-e="tip"></div></div>
<div class="side"><div class="lh" role="heading" aria-level="4" data-e="lh"></div><p data-e="lp"></p><svg data-e="g" aria-hidden="true"></svg><ol class="list" data-e="list"></ol><div class="ctl" data-e="ctl" hidden><button type="button" data-e="prev"></button><button type="button" data-e="pp"></button><button type="button" data-e="next"></button><button type="button" data-e="exit"></button></div><div class="ctl ctl2"><span class="sg" data-e="spd" role="group"><button type="button" data-x="0.5" aria-pressed="false">0.5x</button><button type="button" data-x="1" aria-pressed="true">1x</button><button type="button" data-x="2" aria-pressed="false">2x</button></span><button type="button" data-e="vid"></button></div></div></div>
<div class="time"><div class="tbr"><button type="button" data-e="story"></button><button type="button" data-e="play"></button><span class="pres" data-e="pres"></span><span class="rng" data-e="rng"></span><div class="sg" data-e="tls" role="group"></div></div><p class="tn" data-e="tn"></p><div class="tw"><svg data-e="t" aria-hidden="true"></svg><div data-e="evs"></div><div class="hd" data-e="ha" tabindex="0" role="slider" aria-valuemin="0"></div><div class="hd" data-e="hb" tabindex="0" role="slider" aria-valuemin="0"></div></div></div></div>
<div class="acts"><button type="button" data-e="shr"></button><button type="button" data-e="img"></button></div>
<div data-e="numb" hidden><div class="q" role="heading" aria-level="3" data-e="numh"></div><div class="nums" data-e="nums"></div></div>
<details><summary data-e="ts"></summary><div class="scx"><table data-e="tab"></table></div></details>`;
const E={};host.querySelectorAll("[data-e]").forEach(e=>E[e.dataset.e]=e);const $=i=>E[i]||host.querySelector(`[data-e="${i}"]`);
look();

/* ---------- words ---------- */
const HB={home:"\u2068"+NM.home+"\u2069",away:"\u2068"+NM.away+"\u2069"};
const TX={
en:{...NM,story:"Match story",sstop:"Stop",chap:"The match in moments",chapp:"Pick a moment to jump to it.",cmp:"Compare with",vsav:"Save story",onatt:t=>`${t} attack`,men:(t,n)=>`${t} play on with ${n}`,by:n=>`assist ${n}`,evn:"Goals, cards and substitutions are under the chart. Pick one to see the minutes around it.",evk:{g:"Goal",og:"Own goal",pen:"Penalty missed",y:"Yellow card",yy:"Second yellow card",r:"Red card",s:"Substitution"},sub1:(a,b)=>`${b} for ${a}`,whole:"Whole match",inn:v=>`${v} in numbers`,leg:"Brighter means more touches. Circles are shots, arrows key passes, diamonds dribbles, squares defending.",
 pm:{touch:"Touches",pass:"Passes",key:"Key passes",shots:"Shots",xg:"xG",drib:"Dribbles",tk:"Tackles won",ic:"Interceptions",rc:"Recoveries",ae:"Aerials won",fo:"Fouls",saves:"Saves",conc:"Goals conceded",clear:"Clearances",long:"Long passes"},
 nr:{chances:["Shots","Shots on target","xG per shot","Shots from inside the box","Headers","Shots after corners and free kicks"],attacks:["Passes into the final third","Down the left","Through the middle","Down the right","Completed passes into the box","Completed crosses","Passes played in the attacking third"],passes:["Passes completed","Progressive passes completed","Key passes","Through balls","Long passes completed (30 m or more)","Average completed pass, in metres"],dribbles:["Dribbles completed","Success rate","Dribbles in the final third","Players who tried one"],shape:["Average position, in metres from own goal","Width between the widest two players, in metres","Pairs with 10 passes or more","Formation (FotMob)","Market value of the starting eleven (FotMob)"],control:["Share of all completed passes","Share near their own goal","Share in the middle third","Share near the opponent\u2019s goal"],defence:["Ball wins near the opponent\u2019s goal","Passes allowed per defensive action (lower: more pressing)","Tackles won","Interceptions","Ball recoveries","Shots blocked","Clearances","Aerial duels won","Offsides"]},lanes:(t,n,p)=>`${t}: the busiest lane had ${n} passes, most from ${p}`,over:"Show shots",d3:"3D",tall:" Taller means a better chance. Drag to turn the pitch.",turn:" Drag to turn the pitch.",lanesub:"Completed passes. Each arrow groups similar ones; wider means more.",og:"Own goal",gfl:"GOAL",ft:"Full time",et:"Extra time",nums:"Pressing and defending",numr:["Passes played in the attacking third","Completed passes into the box","Ball wins near the opponent\u2019s goal","Passes allowed per defensive action (lower: more pressing)","Tackles won","Interceptions","Ball recoveries","Shots blocked","Clearances","Aerial duels won","Offsides","Market value of the starting eleven (FotMob)"],views:{chances:"Chances",attacks:"Attacks",passes:"Passes",dribbles:"Dribbles",shape:"Shape",control:"Control",defence:"Defence",players:"Players"},
 speed:"Speed",video:"Save video",busy:n=>`Recording ${n}%`,saved:"Saved",fail:"Could not save",image:"Save image",share:"Copy link",copied:"Link copied",faces:"Faces",xgot:"after the shot",body:{"Left Foot":"left foot","Right Foot":"right foot",Head:"header"},led:["","a shot followed within 20 seconds","a goal followed within 20 seconds"],line:n=>`Average ball win: ${n} m from own goal`,
 def:(t,h,n)=>`${t} won the ball ${h} m from their own goal on average, ${n} times high up the pitch`,defw:(p,n)=>`${p}: ${n} defensive actions`,defn:(t,n,w,k)=>`${t}: ${n} ${k}${w==null?"":`, ${w} won`}`,pd:q=>`Defending: tackles ${q.t} (${q.w} won), interceptions ${q.i}, recoveries ${q.r}, aerials won ${q.a}, fouls ${q.f} (small squares).`,
 both:"Both",all:"All players",draw:"Draw",tls:["xG","Win chance","Momentum"],momn:"FotMob momentum: the taller the bar, the more that team pressed forward",
 mouth:"Where the shots on target went",
 types:{chances:{all:"All shots",goal:"Goals",on:"On target",big:"xG 0.10 or more"},passes:{prog:"Progressive",key:"Key passes",assist:"Assists",third:"Ending in the final third",cross:"Crosses",through:"Through balls",box:"Into the box",z14:"To the edge of the box",ok:"Completed",fail:"Incomplete",all:"All passes"},dribbles:{all:"All dribbles",ok:"Successful",fail:"Unsuccessful"},attacks:{third:"Into the final third",all:"All passing lanes"},shape:{top:"Strongest links",n3:"3 passes or more",n5:"5 passes or more",n10:"10 passes or more"},defence:{win:"Ball wins",tackle:"Tackles",inter:"Interceptions",recov:"Recoveries",block:"Blocks",clear:"Clearances",aerial:"Aerial duels",foul:"Fouls",high:"High ball wins",all:"All defending"}},
 count:(a,b,c,d,w)=>`${NM.home}: ${b} ${w}, ${a} successful. ${NM.away}: ${d}, ${c} successful`,one:(t,a,b,w)=>`${t}: ${b} ${w}, ${a} successful`,wp:{prog:"progressive passes",key:"key passes",assist:"assists",third:"passes ending in the final third",cross:"crosses",through:"through balls",box:"passes into the box",z14:"passes to the edge of the box",ok:"completed passes",fail:"incomplete passes",all:"passes"},wd:"dribbles",wf:{all:"dribbles",ok:"successful dribbles",fail:"unsuccessful dribbles"},plain:(a,b,w)=>`${NM.home}: ${a} ${w}. ${NM.away}: ${b}`,
 of:(a,b)=>`${a} of ${b} successful`,start:"Starting eleven",subs:"Came on",mins:n=>`${n} min`,g:n=>n>1?n+" goals":"goal",a:n=>n>1?n+" assists":"assist",yc:"yellow card",rc:"red card",best:"best on the pitch",rating:"rating",
 pl:(p,n,m,r)=>`${p}: ${n} touches in ${m} minutes, rating ${r}`,pr:(p,n)=>`${p}: ${n} actions in these minutes`,ps:q=>`Passes ${q.ok} of ${q.n}, key passes ${q.key}, dribbles ${q.dok} of ${q.d}, shots ${q.s} (${q.xg} xG). Brighter means more touches; circles are shots, arrows are key passes, diamonds are dribbles.`,recv:"to",other:"עברית",
 stats:["xG","Shots","Pass accuracy","Win chance"],full:"Full match",p1:"1st half",p2:"2nd half",l15:"Last 15 min",play:"Play",pause:"Pause",
 rng:(a,b)=>`Minutes ${Math.floor(a)} to ${Math.floor(b)}`,from:"Start of the time range",to:"End of the time range",
 sub:{chances:"Bigger circle, better chance. @ is a goal, solid was on target, hollow missed or was blocked.",passes:"Dashed passes did not arrive, @ marks an assist. The dot is where each pass started.",dribbles:"A solid diamond got past the opponent, a hollow one did not. The line shows where the run went.",defence:"Solid dots won the ball or the duel, hollow ones did not. Ringed: won within 40 m of the opponent's goal. @: a shot followed within 20 seconds.",players:"",attacks:"Completed passes into the final third. Each arrow groups similar ones; wider means more.",shape:"Players stand at their average position. Wider lines mean more passes between the two.",control:"Each square takes the colour of the team that passed more there. Grey is even, brighter means more passes."},
 chances:(n,x,m,y)=>`${NM.home}: ${n} ${n===1?"shot":"shots"} worth ${x}\u00a0xG. ${NM.away}: ${m} worth ${y}`,
 attacks:(t,f,p)=>`${t} attacked mostly ${f}: ${p}% of passes into the final third`,few:(t,n)=>`${t}, passes into the final third: ${n}`,fl:["down the left","through the middle","down the right"],
 shape:(p,n)=>`${p} was the hub, with ${n} passes made or received`,control:(t,p,q)=>`${t} played ${p}% of the passes, and ${q}% of those near the opponent's goal`,
 none:"Nothing matches here. Try a wider time range or another filter.",
 lh:{chances:"Best chances",passes:"Who made them",dribbles:"Who tried most",defence:"Who won it back",players:"Line-ups",attacks:"Main routes",shape:"Strongest links",control:"Who passed where"},lp:{chances:"Pick one to replay the move step by step.",passes:"Pick a player to see only their passes.",dribbles:"Pick a player to see only their dribbles.",defence:"Pick a player to see only their defending.",players:"Pick a player to see their match.",attacks:"Who used each route most, and how many passes it had.",shape:"Completed passes between two players, both ways.",control:"Share of completed passes in each third."},
 goal:"Goal",saved:"Saved",blocked:"Blocked",off:"Off target",post:"Hit the woodwork",win15:"15-min window",sit:{"Open Play":"open play",Corner:"from a corner","From Corner":"from a corner","Set Piece":"set piece","Direct Free Kick":"direct free kick","Free Kick":"direct free kick",Penalty:"penalty","Fast Break":"fast break","Throw-in":"after a throw-in"},thirds:[`${NM.home}'s third`,"Middle third",`${NM.away}'s third`],most:(p,n,m)=>`${bd(p)}<small>${n} of ${m}</small>`,times:"passes",
 attack:"attack",team:"Team",rh:s=>`The move: ${s}`,rp:"The number is how much each action changed the chance of scoring, in percentage points. Ball height is an estimate.",prev:"Back",next:"Next",exit:"Close",
 k:["Pass","Take-on","Shot","Lost pass"],df:{1:"Tackle",2:"Interception",3:"Recovery",4:"Block",5:"Clearance",6:"Aerial",7:"Keeper",8:"Beaten in a tackle",9:"Block",20:"Foul"},duel:"Duel",
 ts:"All shots as a table",th:["Minute","Player","Team","xG","Result"],cell:(a,b)=>`${a} of ${b} passes`,replay:touch?"Tap again to replay":"Click to replay",slide:t=>`Minute ${Math.floor(t)}`},
he:{...NM,story:"סיפור המשחק",sstop:"עצירה",chap:"המשחק ברגעים",chapp:"בחירה ברגע קופצת אליו.",cmp:"השוואה אל",vsav:"שמירת הסיפור",onatt:t=>`\u2068${t}\u2069 בהתקפה`,men:(t,n)=>`\u2068${t}\u2069 ממשיכה עם ${n} שחקנים`,by:n=>`בישול: \u2068${n}\u2069`,evn:"שערים, כרטיסים וחילופים מופיעים מתחת לגרף. בחירה באירוע מציגה את הדקות שסביבו.",evk:{g:"שער",og:"שער עצמי",pen:"פנדל שהוחמץ",y:"כרטיס צהוב",yy:"כרטיס צהוב שני",r:"כרטיס אדום",s:"חילוף"},sub1:(a,b)=>`\u2068${b}\u2069 במקום \u2068${a}\u2069`,whole:"כל המשחק",inn:v=>`${v} במספרים`,leg:"בהיר יותר אומר יותר נגיעות. עיגול הוא בעיטה, חץ הוא מסירת מפתח, מעוין הוא דריבל וריבוע הוא פעולת הגנה.",
 pm:{touch:"נגיעות",pass:"מסירות",key:"מסירות מפתח",shots:"בעיטות",xg:"xG",drib:"דריבלים",tk:"תיקולים מוצלחים",ic:"חטיפות",rc:"השבות כדור",ae:"מאבקי אוויר שנוצחו",fo:"עבירות",saves:"הצלות",conc:"שערי חובה",clear:"הרחקות",long:"מסירות ארוכות"},
 nr:{chances:["בעיטות","בעיטות למסגרת","xG לבעיטה","בעיטות מתוך הרחבה","נגיחות","בעיטות אחרי קרן ובעיטה חופשית"],attacks:["מסירות לשליש האחרון","משמאל","מהמרכז","מימין","מסירות מוצלחות לתוך הרחבה","הרמות מוצלחות","מסירות בשליש ההתקפי"],passes:["מסירות מוצלחות","מסירות מקדמות מוצלחות","מסירות מפתח","מסירות עומק","מסירות ארוכות מוצלחות (30 מטר ומעלה)","מסירה מוצלחת ממוצעת, במטרים"],dribbles:["דריבלים מוצלחים","אחוז הצלחה","דריבלים בשליש האחרון","שחקנים שניסו"],shape:["מיקום ממוצע, במטרים מהשער שלה","רוחב בין שני השחקנים הקיצוניים, במטרים","צמדים עם 10 מסירות ומעלה","מערך (FotMob)","שווי השוק של ההרכב הפותח (FotMob)"],control:["חלק מכל המסירות המוצלחות","חלק ליד השער שלה","חלק בשליש האמצעי","חלק ליד שער היריבה"],defence:["חילוצי כדור ליד שער היריבה","מסירות יריבה לכל פעולת הגנה (נמוך: יותר לחץ)","תיקולים מוצלחים","חטיפות","השבות כדור","בעיטות שנחסמו","הרחקות","מאבקי אוויר שנוצחו","נבדלים"]},lanes:(t,n,p)=>`${t}: בנתיב העמוס ביותר היו ${n} מסירות, רובן של \u2068${p}\u2069`,over:"הצגת בעיטות",d3:"תלת־ממד",tall:" גבוה יותר הוא הזדמנות טובה יותר. גרירה מסובבת את המגרש.",turn:" גרירה מסובבת את המגרש.",lanesub:"מסירות מוצלחות. כל חץ מאחד מסירות דומות, ורחב יותר אומר יותר.",og:"שער עצמי",gfl:"שער!",ft:"סיום",et:"הארכה",nums:"לחץ והגנה",numr:["מסירות בשליש ההתקפי","מסירות מוצלחות לתוך הרחבה","חילוצי כדור ליד שער היריבה","מסירות יריבה לכל פעולת הגנה (נמוך: יותר לחץ)","תיקולים מוצלחים","חטיפות","השבות כדור","בעיטות שנחסמו","הרחקות","מאבקי אוויר שנוצחו","נבדלים","שווי השוק של ההרכב הפותח (FotMob)"],views:{chances:"מצבים",attacks:"התקפות",passes:"מסירות",dribbles:"דריבלים",shape:"מבנה",control:"שליטה",defence:"הגנה",players:"שחקנים"},
 speed:"מהירות",video:"שמירת וידאו",busy:n=>`מקליט ${n}%`,saved:"נשמר",fail:"השמירה נכשלה",image:"שמירת תמונה",share:"העתקת קישור",copied:"הקישור הועתק",faces:"פנים",xgot:"אחרי הבעיטה",body:{"Left Foot":"רגל שמאל","Right Foot":"רגל ימין",Head:"נגיחה"},led:["","בעיטה תוך 20 שניות","שער תוך 20 שניות"],line:n=>`חילוץ ממוצע: ${n} מטר מהשער`,
 def:(t,h,n)=>`${t} חילצה כדורים בממוצע ${h} מטר מהשער שלה, ${n} מהם גבוה במגרש`,defw:(p,n)=>`\u2068${p}\u2069: ${n} פעולות הגנה`,defn:(t,n,w,k)=>`\u2068${t}\u2069: ${n} ${k}${w==null?"":`, ${w} הצליחו`}`,pd:q=>`הגנה: תיקולים ${q.t} (${q.w} הצליחו), חטיפות ${q.i}, השבות כדור ${q.r}, מאבקי אוויר שנוצחו ${q.a}, עבירות ${q.f} (ריבועים קטנים).`,
 both:"שתיהן",all:"כל השחקנים",draw:"תיקו",tls:["xG","סיכוי ניצחון","מומנטום"],momn:"מומנטום של FotMob: עמודה גבוהה יותר אומרת לחץ התקפי גדול יותר",
 mouth:"לאן הלכו הבעיטות למסגרת",
 types:{chances:{all:"כל הבעיטות",goal:"שערים",on:"למסגרת",big:"xG של 0.10 ומעלה"},passes:{prog:"מקדמות",key:"מסירות מפתח",assist:"בישולים",third:"לשליש האחרון",cross:"הרמות",through:"מסירות עומק",box:"לתוך הרחבה",z14:"לקו הרחבה",ok:"מוצלחות",fail:"לא מוצלחות",all:"כל המסירות"},dribbles:{all:"כל הדריבלים",ok:"מוצלחים",fail:"לא מוצלחים"},attacks:{third:"לשליש האחרון",all:"כל נתיבי המסירות"},shape:{top:"החיבורים החזקים",n3:"3 מסירות ומעלה",n5:"5 מסירות ומעלה",n10:"10 מסירות ומעלה"},defence:{win:"חילוצי כדור",tackle:"תיקולים",inter:"חטיפות",recov:"השבות כדור",block:"חסימות",clear:"הרחקות",aerial:"מאבקי אוויר",foul:"עבירות",high:"חילוצים גבוהים",all:"כל פעולות ההגנה"}},
 count:(a,b,c,d,w)=>`${HB.home}: ${b} ${w}, ${a} הצליחו. ${HB.away}: ${d}, ${c} הצליחו`,one:(t,a,b,w)=>`${t}: ${b} ${w}, ${a} הצליחו`,wp:{prog:"מסירות מקדמות",key:"מסירות מפתח",assist:"בישולים",third:"מסירות שהסתיימו בשליש האחרון",cross:"הרמות",through:"מסירות עומק",box:"מסירות לתוך הרחבה",z14:"מסירות לקו הרחבה",ok:"מסירות מוצלחות",fail:"מסירות לא מוצלחות",all:"מסירות"},wd:"דריבלים",wf:{all:"דריבלים",ok:"דריבלים מוצלחים",fail:"דריבלים לא מוצלחים"},plain:(a,b,w)=>`${HB.home}: ${a} ${w}. ${HB.away}: ${b}`,
 of:(a,b)=>`${a} מתוך ${b} הצליחו`,start:"ההרכב הפותח",subs:"נכנסו מהספסל",mins:n=>`${n} דק׳`,g:n=>n>1?n+" שערים":"שער",a:n=>n>1?n+" בישולים":"בישול",yc:"כרטיס צהוב",rc:"כרטיס אדום",best:"הטוב במגרש",rating:"ציון",
 pl:(p,n,m,r)=>`\u2068${p}\u2069: ${n} נגיעות ב־${m} דקות, ציון ${r}`,pr:(p,n)=>`\u2068${p}\u2069: ${n} פעולות בדקות האלה`,ps:q=>`מסירות: ${q.ok} מתוך ${q.n}. מסירות מפתח: ${q.key}. דריבלים: ${q.dok} מתוך ${q.d}. בעיטות: ${q.s} (${q.xg} xG). בהיר יותר אומר יותר נגיעות. עיגול הוא בעיטה, חץ הוא מסירת מפתח ומעוין הוא דריבל.`,recv:"אל",other:"English",
 stats:["xG","בעיטות","דיוק מסירות","סיכוי ניצחון"],full:"כל המשחק",p1:"מחצית ראשונה",p2:"מחצית שנייה",l15:"רבע שעה אחרונה",play:"הפעלה",pause:"עצירה",
 rng:(a,b)=>`דקות ${Math.floor(a)} עד ${Math.floor(b)}`,from:"תחילת טווח הזמן",to:"סוף טווח הזמן",
 sub:{chances:"עיגול גדול יותר הוא הזדמנות טובה יותר. @ הוא שער, מלא הלך למסגרת, חלול החטיא או נחסם.",passes:"קו מקווקו הוא מסירה שלא הגיעה, ו־@ הוא בישול. הנקודה מסמנת את תחילת המסירה.",dribbles:"מעוין מלא עבר את היריב, וחלול לא עבר. הקו מראה לאן נמשכה הריצה.",defence:"נקודה מלאה: הכדור או המאבק נוצח, חלולה: לא. עם טבעת: עד 40 מטר משער היריבה. @: הגיעה בעיטה תוך 20 שניות.",players:"",attacks:"מסירות מוצלחות לתוך השליש האחרון. כל חץ מאחד מסירות דומות, ורחב יותר אומר יותר.",shape:"כל שחקן עומד במיקום הממוצע שלו. קו רחב יותר אומר יותר מסירות בין השניים.",control:"כל ריבוע מקבל את הצבע של הקבוצה שמסרה בו יותר. אפור הוא שוויון, ובהיר יותר אומר יותר מסירות."},
 chances:(n,x,m,y)=>`${HB.home}: ${n} בעיטות בשווי \u2066${x} xG\u2069. ${HB.away}: ${m} בשווי ${y}`,
 attacks:(t,f,p)=>`${t} תקפה בעיקר ${f}: ${p}% מהמסירות לשליש האחרון`,few:(t,n)=>`${t}, מסירות לשליש האחרון: ${n}`,fl:["משמאל","מהמרכז","מימין"],
 shape:(p,n)=>`במרכז המשחק: \u2068${p}\u2069, עם ${n} מסירות שיצאו ממנו או הגיעו אליו`,control:(t,p,q)=>`${t}: ${p}% מכל המסירות, ו־${q}% מאלה שליד שער היריבה`,
 none:"אין כאן תוצאות. אפשר להרחיב את טווח הזמן או לשנות את הסינון.",
 lh:{chances:"ההזדמנויות הטובות",passes:"מי מסר",dribbles:"מי ניסה הכי הרבה",defence:"מי חילץ",players:"הרכבים",attacks:"הנתיבים העיקריים",shape:"החיבורים החזקים",control:"מי מסר איפה"},lp:{chances:"בחירה בהזדמנות מציגה את המהלך שלב אחרי שלב.",passes:"בחירה בשחקן מציגה רק את המסירות שלו.",dribbles:"בחירה בשחקן מציגה רק את הדריבלים שלו.",defence:"בחירה בשחקן מציגה רק את ההגנה שלו.",players:"בחירה בשחקן מציגה את המשחק שלו.",attacks:"מי השתמש בכל נתיב הכי הרבה, וכמה מסירות היו בו.",shape:"מסירות מוצלחות בין שני שחקנים, בשני הכיוונים.",control:"חלק המסירות המוצלחות בכל שליש."},
 goal:"שער",saved:"נעצרה",blocked:"נחסמה",off:"מחוץ למסגרת",post:"פגעה במסגרת",win15:"חלון של 15 דק׳",sit:{"Open Play":"משחק פתוח",Corner:"אחרי קרן","From Corner":"אחרי קרן","Set Piece":"מצב נייח","Direct Free Kick":"בעיטה חופשית","Free Kick":"בעיטה חופשית",Penalty:"פנדל","Fast Break":"מתפרצת","Throw-in":"אחרי הוצאת חוץ"},thirds:[`השליש של ${HB.home}`,"השליש האמצעי",`השליש של ${HB.away}`],most:(p,n,m)=>`${bd(p)}<small>${n} מתוך ${m}</small>`,times:"מסירות",
 attack:"תוקפת",team:"קבוצה",rh:s=>`המהלך: ${s}`,rp:"המספר מראה בכמה נקודות אחוז כל פעולה שינתה את הסיכוי לשער. גובה הכדור הוא הערכה.",prev:"הקודם",next:"הבא",exit:"סגירה",
 k:["מסירה","דריבל","בעיטה","מסירה שאבדה"],df:{1:"תיקול",2:"חטיפה",3:"השבת כדור",4:"חסימה",5:"הרחקה",6:"מאבק אווירי",7:"שוער",8:"תיקול שנכשל",9:"חסימה",20:"עבירה"},duel:"מאבק",
 ts:"כל הבעיטות בטבלה",th:["דקה","שחקן","קבוצה","xG","תוצאה"],cell:(a,b)=>`${a} מתוך ${b} מסירות`,replay:touch?"לחיצה נוספת מציגה את המהלך":"לחיצה מציגה את המהלך",slide:t=>`דקה ${Math.floor(t)}`}};
let lg=U.he()?"he":"en";const T=()=>TX[lg];

/* ---------- state ---------- */
const VIEWS=["chances",...(has?["attacks","passes"]:[]),...(DR.length?["dribbles"]:[]),...(has?["shape","control","defence","players"]:[])],TWO=["chances","passes","dribbles"],ONE=["attacks","shape","defence","players"];
const top=s=>(LN[s].slice().sort((a,b)=>(b.rating||0)-(a.rating||0))[0]||{}).name;
const st={v:"chances",over:false,d3:false,side:"home",tw:{chances:"both",passes:"home",dribbles:"both"},ty:{attacks:"third",chances:"all",passes:"prog",dribbles:"all",shape:"top",defence:"win"},sp:1,faces:true,who:"",cmp:"",pl:{home:top("home"),away:top("away")},tl:"xg",a:0,b:END,play:false,hot:null};
let rp=null,sty=null,sk=0,user=0;
const inR=t=>t>=st.a&&t<=st.b,end=s=>s.goal?"goal":s.onTarget?"saved":s.blocked?"blocked":s.post?"post":"off";

/* the page's own win-probability model (match.js buildWinProb), read at the end of the range */
function wp(t){
  const go=k=>G.filter(g=>g.t<=t&&g.team===k).length,h=go("home"),a=go("away");
  if(t>=END-.01||!opt.probs)return[+(h>a),+(a>h)];
  const q=opt.probs(Math.min(t,89.5),[h,a]);return[q[0]/100,q[2]/100];
}
const pc=v=>v>0&&v<.01?"<1%":v>.99&&v<1?">99%":Math.round(v*100)+"%";

/* ---------- camera: flat for reading, tilted only for a replay ---------- */
const PITCH={x0:-3,x1:108,y0:-3,y1:71};
let cam={yaw:0,tilt:0,...PITCH},to={...cam},VW=0,VH=0,port=false,K=1,ox=0,oy=0;
function raw(X,Y,Z){const a=X-52.5,b=Y-34,c=Math.cos(cam.yaw),s=Math.sin(cam.yaw),u=a*c-b*s,v=a*s+b*c,ct=Math.cos(cam.tilt),sn=Math.sin(cam.tilt),d=150/(150-v*sn-Z*ct);return[u*d,(v*ct-Z*sn)*d,d]}
function fit(){
  let a=1e9,b=-1e9,c=1e9,e=-1e9;
  for(const X of[cam.x0,cam.x1])for(const Y of[cam.y0,cam.y1])for(const Z of[0,cam.tilt*(rp?3:st.v==="chances"||st.over?8:3)]){const p=raw(X,Y,Z);a=Math.min(a,p[0]);b=Math.max(b,p[0]);c=Math.min(c,p[1]);e=Math.max(e,p[1])}
  K=Math.min(VW/(b-a),VH/(e-c));ox=(a+b)/2;oy=(c+e)/2;
}
const pr=(X,Y,Z=0)=>{const p=raw(X,Y,Z);return[VW/2+(p[0]-ox)*K,VH/2+(p[1]-oy)*K,p[2]*K]};
const f1=n=>n.toFixed(1),pts=a=>a.map(p=>f1(p[0])+" "+f1(p[1])).join("L"),pl=(a,c,w,x="")=>`<path d="M${pts(a)}" fill="none" stroke="${c}" stroke-width="${w}" ${x}/>`;
const arc=(cx,cy,r,a,b)=>Array.from({length:33},(_,i)=>{const q=a+(b-a)*i/32;return pr(cx+Math.cos(q)*r,cy+Math.sin(q)*r)});
const lab=(x,y,s,o="")=>`<text class="l" x="${f1(x)}" y="${f1(y)}" text-anchor="middle" ${o}>${esc(s)}</text>`;
function pitch(){
  const c="var(--ln)",q=a=>a.map(p=>pr(...p));let o="";
  for(let i=0;i<10;i+=2)o+=`<path d="M${pts(q([[i*10.5,0],[i*10.5+10.5,0],[i*10.5+10.5,W],[i*10.5,W]]))}Z" fill="var(--mow)"/>`;
  o+=pl(q([[0,0],[L,0],[L,W],[0,W],[0,0]]),c,1.3)+pl(q([[52.5,0],[52.5,W]]),c,1.3)+pl(arc(52.5,34,9.15,0,6.2832),c,1.3);
  for(const[g,d]of[[0,1],[L,-1]]){
    for(const[w,h]of[[16.5,20.16],[5.5,9.16]])o+=pl(q([[g,34-h],[g+d*w,34-h],[g+d*w,34+h],[g,34+h]]),c,1.3);
    o+=pl(arc(g+d*11,34,9.15,d>0?-.927:Math.PI-.927,d>0?.927:Math.PI+.927),c,1.3);
    if(cam.tilt>.1){
      for(let i=0;i<=6;i++){const y=30.34+i*1.22;o+=pl(q([[g,y,2.44],[g-d*2,y,2.44],[g-d*2,y,0]]),c,.7)}
      for(let i=0;i<=3;i++)o+=pl(q([[g-d*2,30.34,i*.81],[g-d*2,37.66,i*.81]]),c,.7);
      o+=pl(q([[g,30.34,0],[g,30.34,2.44],[g,37.66,2.44],[g,37.66,0]]),"var(--hi)",2.4);
    }else o+=pl(q([[g,30.34],[g-d*1.8,30.34],[g-d*1.8,37.66],[g,37.66]]),"var(--hi)",2);
  }
  return o;
}

/* ---------- the four questions. Each returns marks for the pitch, a headline and a list; hit points go in `hits` ---------- */
let hits=[],cells=null;const two=s=>st.tw[st.v]==="both"||st.tw[st.v]===s;
const cls=id=>st.hot!=null&&st.hot!==id?"off":"";
const up=s=>pr(s.X,s.Y,cam.tilt>.1?1.2+s.xg*13:0);
function chances(){
  const ty=st.ty.chances,a=S.filter(s=>inR(s.t)&&two(s.team)&&(!st.who||s.player===st.who)&&(ty==="all"||ty==="goal"&&s.goal||ty==="on"&&(s.onTarget||s.goal)||ty==="big"&&s.xg>=.1)).sort((p,q)=>q.xg-p.xg),k=port?26:clamp(VW/32,18,28),used=[];let o="",t="";
  const at=a.map(s=>({s,b:pr(s.X,s.Y),p:up(s),r:Math.max(4.5,k*Math.sqrt(s.xg))}));
  for(const{s,b,p,r}of at){
    const c=s.goal?AC:COL[s.team],full=s.goal||s.onTarget;
    if(cam.tilt>.1)o+=`<g class="${cls(s.j)}">${pl([b,p],c,s.goal?4:2.5,'opacity=".55"')}</g>`;if(s.goal)o+=`<g class="${cls(s.j)}">${pl([b,pr(s.gX,s.gY,s.z)],AC,1.5,'opacity=".7"')}</g>`;
    o+=`<circle class="${cls(s.j)}" cx="${f1(p[0])}" cy="${f1(p[1])}" r="${f1(r)}" fill="${full?c:"var(--pit)"}" stroke="${full?"var(--pit)":c}" stroke-width="2"/>`;
    hits.push({id:s.j,p:[p],r:Math.max(24,r),tip:`<b>${bd(s.player)} ${mi(s.t)}</b>${T()[end(s)]}, xG ${s.xg.toFixed(2)}<br><span>${[T().sit[s.sit],T().body[s.body],s.xg_fotmob!=null&&`FotMob xG ${s.xg_fotmob.toFixed(2)}`,s.xgot_model&&s.onTarget&&`${s.xgot_model.toFixed(2)} ${T().xgot}`].filter(Boolean).join(", ")}</span>${s.c?`<br><span>${T().replay}</span>`:""}`,go:s.c?()=>replay(s.j):null});
  }
  for(const{s,p,r}of at)if(s.goal||s.xg>=.3){
    const n=sur(s.player)+" "+mm(s.t),w=n.length*7.6,free=(x,y)=>x-w/2>2&&x+w/2<VW-2&&y>16&&y<VH-6&&!used.some(u=>Math.abs(u[0]-x)<(u[2]+w)/2+4&&Math.abs(u[1]-y)<17)&&!at.some(q=>q.s!==s&&Math.abs(q.p[0]-x)<w/2+q.r&&Math.abs(q.p[1]-y+5)<q.r+7);
    const cand=[];for(let d=0;d<90;d+=9)for(const v of[[0,r+16+d],[0,-r-8-d],[w/2+r+6+d*.5,5],[-w/2-r-6-d*.5,5],[w/2,r+14+d],[-w/2,r+14+d],[w/2,-r-6-d],[-w/2,-r-6-d]])cand.push([p[0]+v[0],p[1]+v[1]]);
    const q=cand.find(v=>free(...v));
    if(q){used.push([q[0],q[1],w]);const far=Math.hypot(q[0]-p[0],q[1]-5-p[1])>r+w/2+16;t+=`<g class="${cls(s.j)}">${far?pl([p,[q[0],q[1]-5]],"var(--ln2)",1):""}${lab(...q,n)}</g>`}
  }
  const sm=k=>{const q=a.filter(s=>s.team===k);return[q.length,q.reduce((z,s)=>z+s.xg,0).toFixed(2)]};
  return{mouth:a.filter(s=>s.onTarget||s.goal),o:o+t,h:a.length?st.tw[st.v]==="both"&&!st.who?T().chances(...sm("home"),...sm("away")):`${st.who||T()[st.tw[st.v]]}: ${a.length} ${T().stats[1].toLowerCase()}, ${a.reduce((z,s)=>z+s.xg,0).toFixed(2)}\u00a0xG`:"",list:a.map(s=>({id:s.j,go:s.c?()=>replay(s.j):null,h:`<span class="dt ${s.goal?"g":s.onTarget?"":"o"}" style="--c:${COL[s.team]}"></span><span>${bd(s.player)}<small>${mi(s.t)} ${T()[end(s)]}, ${esc(NM[s.team])}</small></span><span class="vl">${s.xg.toFixed(2)}</span>`})).concat(ty==="all"||ty==="goal"?OG.filter(g=>inR(g.t)&&two(g.team)&&!st.who).map((g,i)=>({id:"og"+i,h:`<span class="dt g"></span><span>${bd(g.who)}<small>${mi(g.t)} ${T().og}, ${esc(NM[g.team])}</small></span><span class="vl"></span>`})):[])};
}
let memo={k:"",v:null};const entry=p=>p.ok&&inR(p.t)&&(st.ty.attacks==="all"?p.len>9:p.r[1]<66.7&&p.r[3]>=66.7);
/* a route = the pass with the most look-alikes (start and end within 11 m); take them out, repeat */
function routes(){
  const key=[st.a.toFixed(1),st.b.toFixed(1),st.side,st.ty.attacks].join();if(memo.k===key)return memo.v;
  const near=(p,q)=>(p.x-q.x)**2+(p.y-q.y)**2<121&&(p.X-q.X)**2+(p.Y-q.Y)**2<121,out=[];
  let a=P.filter(p=>p.s===st.side&&entry(p));
  while(out.length<(st.ty.attacks==="all"?12:8)&&a.length){
    let best=null,n=0;for(const p of a){let c=0;for(const q of a)if(near(p,q))c++;if(c>n){n=c;best=p}}
    if(n<3)break;
    const g=a.filter(q=>near(best,q)),m=f=>g.reduce((z,q)=>z+q[f],0)/n,by={};g.forEach(p=>by[p.pl]=(by[p.pl]||0)+1);
    out.push({n,g,x:m("x"),y:m("y"),X:m("X"),Y:m("Y"),top:Object.entries(by).sort((p,q)=>q[1]-p[1])[0]});a=a.filter(q=>!g.includes(q));
  }
  memo={k:key,v:out};return out;
}
function attacks(){
  const r=routes(),mx=Math.max(1,...r.map(l=>l.n)),c=COL[st.side];let o="",t="";
  if(st.hot!=null&&r[st.hot])r[st.hot].g.forEach(p=>o+=pl([pr(p.x,p.y),pr(p.X,p.Y)],c,1,'opacity=".55"'));
  for(let i=r.length-1;i>=0;i--){
    const l=r[i],a=pr(l.x,l.y),b=pr(l.X,l.Y),d=Math.hypot(b[0]-a[0],b[1]-a[1])||1,ux=(b[0]-a[0])/d,uy=(b[1]-a[1])/d,w=2.5+11*l.n/mx,h=Math.min(d*.5,w*.9+9),e=[b[0]-ux*h,b[1]-uy*h],hw=w/2+5,z=(p,k)=>[p[0]-uy*k,p[1]+ux*k],m=[a[0]-ux*8,a[1]-uy*8];
    o+=`<path class="${cls(i)}" d="M${pts([z(a,w*.22),z(e,w/2),z(e,hw),b,z(e,-hw),z(e,-w/2),z(a,-w*.22)])}Z" fill="${c}" fill-opacity="${(.5+.5*l.n/mx).toFixed(2)}" stroke="var(--pit)" stroke-width="2"/>`;
    t+=`<g class="${cls(i)}"><circle cx="${f1(m[0])}" cy="${f1(m[1])}" r="12" fill="var(--nod)" stroke="${c}" stroke-width="1.5"/><text x="${f1(m[0])}" y="${f1(m[1]+5)}" text-anchor="middle">${i+1}</text></g>`;
    hits.push({id:i,r:22,p:[0,.2,.4,.6,.8,1].map(u=>[mix(a[0],b[0],u),mix(a[1],b[1],u)]),tip:`<b>${l.n} ${T().times}</b>${bd(l.top[0])}, ${l.top[1]}`});
  }
  const f=[0,0,0];P.forEach(p=>{if(p.s===st.side&&entry(p))f[p.r[4]>66.7?0:p.r[4]<33.3?2:1]++});
  const n=f[0]+f[1]+f[2],i=f.indexOf(Math.max(...f));
  let z="";if(n>=10&&st.ty.attacks==="third")f.forEach((v,j)=>{const s=st.side,y0=j*33.33,q=(x,y)=>pr(wx(s,x),wy(s,100-y)),e=q(94,y0+16.7);z+=`<path d="M${pts([q(66.7,y0+.4),q(100,y0+.4),q(100,y0+32.9),q(66.7,y0+32.9)])}Z" fill="${c}" fill-opacity="${(.04+.3*v/n).toFixed(2)}"/>`;t+=`<text class="l" x="${f1(e[0])}" y="${f1(e[1]+9)}" text-anchor="middle" style="font:700 ${port?22:28}px var(--d)">${Math.round(v/n*100)}%</text>`});
  return{o:z+o+t,sub:st.ty.attacks==="all"?T().lanesub:"",h:st.ty.attacks==="all"?r.length?T().lanes(T()[st.side],r[0].n,r[0].top[0]):"":n&&n<10?T().few(T()[st.side],n):n?T().attacks(T()[st.side],T().fl[i],Math.round(f[i]/n*100)):"",list:r.map((l,i)=>({id:i,h:`<span class="nb">${i+1}</span><span>${T().most(...l.top,l.n)}</span><span class="vl">${l.n}</span>`}))};
}
function shape(){
  const m={},e={};
  P.forEach(p=>{if(p.s!==st.side||!p.ok||!inR(p.t))return;for(const[n,x,y]of[[p.pl,p.x,p.y],[p.rc,p.X,p.Y]])if(n){const q=m[n]=m[n]||{name:n,n:0,x:0,y:0};q.n++;q.x+=x;q.y+=y}if(p.rc&&p.rc!==p.pl){const k=[p.pl,p.rc].sort().join("|");e[k]=(e[k]||0)+1}});
  const v=Object.values(m).sort((a,b)=>b.n-a.n).slice(0,11),on={},c=COL[st.side];v.forEach(q=>{q.p=pr(q.x/q.n,q.y/q.n);on[q.name]=q});
  const links=Object.entries(e).map(([k,n])=>({k,n,a:on[k.split("|")[0]],b:on[k.split("|")[1]]})).filter(l=>l.a&&l.b).sort((a,b)=>b.n-a.n).filter((l,i)=>st.ty.shape==="top"?i<16:l.n>=+st.ty.shape.slice(1)),mx=links[0]?.n||1,mn=v[0]?.n||1;
  const lit=l=>st.hot==null||st.hot===l.k||st.hot===l.a.name||st.hot===l.b.name,near=q=>st.hot==null||st.hot===q.name||links.some(l=>lit(l)&&(l.a===q||l.b===q)),used=[];let o="",t="";
  links.forEach(l=>o+=pl([l.a.p,l.b.p],c,1+8*l.n/mx,`class="${lit(l)?"":"off"}" stroke-linecap="round" stroke-opacity="${(.3+.5*l.n/mx).toFixed(2)}"`));
  /* players whose average spots coincide are pushed apart just enough to read both */
  v.forEach(q=>q.r=((port?10:11)+7*Math.sqrt(q.n/mn))*(st.faces?1.25:1));
  for(let z=0;z<20;z++)for(const a of v)for(const b of v)if(a!==b){const x=b.p[0]-a.p[0],y=b.p[1]-a.p[1],d=Math.hypot(x,y)||1,k=(a.r+b.r+3-d)/2;if(k>0){a.p[0]-=x/d*k;a.p[1]-=y/d*k;b.p[0]+=x/d*k;b.p[1]+=y/d*k}}
  v.forEach(q=>{
    const s=sur(q.name),w=s.length*7.8,X=clamp(q.p[0],w/2+4,VW-w/2-4),spots=[[X,q.p[1]+q.r+15],[X,q.p[1]-q.r-7],[q.p[0]+q.r+w/2+5,q.p[1]+5],[q.p[0]-q.r-w/2-5,q.p[1]+5]];
    const free=([x,y])=>x-w/2>2&&x+w/2<VW-2&&!used.some(u=>Math.abs(u[0]-x)<(u[2]+w)/2+3&&Math.abs(u[1]-y)<16)&&!v.some(z=>z!==q&&Math.abs(z.p[0]-x)<w/2+z.r&&Math.abs(z.p[1]-y+5)<z.r+6),y=spots.find(free);if(y)used.push([...y,w]);
    o+=`<g class="${near(q)?"":"off"}"><circle cx="${f1(q.p[0])}" cy="${f1(q.p[1])}" r="${f1(q.r)}" fill="${st.faces&&!shot&&PH[q.name]?"#e6ebdd":"var(--nod)"}" stroke="${c}" stroke-width="2.5"/>${st.faces&&!shot&&PH[q.name]?`<image href="${esc(PH[q.name])}" x="${f1(q.p[0]-q.r+1.5)}" y="${f1(q.p[1]-q.r+1.5)}" width="${f1(q.r*2-3)}" height="${f1(q.r*2-3)}" style="clip-path:circle(50%)"/>`:`<text x="${f1(q.p[0])}" y="${f1(q.p[1]+5)}" text-anchor="middle">${NUM[q.name]??""}</text>`}</g>`;
    if(y||st.hot===q.name)t+=`<g class="${near(q)?"":"off"}">${lab(...(y||spots[0]),s)}</g>`;hits.push({id:q.name,r:28,p:[q.p],tip:`<b>${bd(q.name)}</b>${q.n} ${T().times}`});
  });
  return{o:o+t,h:v.length?T().shape(v[0].name,v[0].n):"",list:links.slice(0,8).map((l,i)=>({id:l.k,h:`<span class="nb">${i+1}</span><span>${bd(l.a.name)}<small>${bd(l.b.name)}</small></span><span class="vl">${l.n}</span>`}))};
}
const blend=(a,b,t)=>"#"+[1,3,5].map(i=>Math.round(mix(parseInt(a.slice(i,i+2),16),parseInt(b.slice(i,i+2),16),t)).toString(16).padStart(2,"0")).join("");
function control(){
  const nx=12,ny=8,g=Array.from({length:nx*ny},()=>({home:0,away:0})),th=[0,1,2].map(()=>({home:0,away:0})),all={home:0,away:0};
  P.forEach(p=>{if(!p.ok||!inR(p.t))return;g[clamp(Math.floor(p.y/W*ny),0,ny-1)*nx+clamp(Math.floor(p.x/L*nx),0,nx-1)][p.s]++;th[clamp(Math.floor(p.x/35),0,2)][p.s]++;all[p.s]++});
  const mx=Math.max(1,...g.map(c=>c.home+c.away)),cw=L/nx,ch=W/ny,k=.3;let o="";cells={nx,ny,g};
  g.forEach((c,i)=>{const n=c.home+c.away;if(!n)return;const x=i%nx*cw,y=Math.floor(i/nx)*ch,d=(c.home-c.away)/n;
    o+=`<path d="M${pts([[x+k,y+k],[x+cw-k,y+k],[x+cw-k,y+ch-k],[x+k,y+ch-k]].map(q=>pr(...q)))}Z" fill="${blend(TH.mid,COL[d>0?"home":"away"],Math.abs(d))}" fill-opacity="${(.2+.7*Math.sqrt(n/mx)).toFixed(2)}" ${st.hot===i?'stroke="var(--hi)" stroke-width="2"':""}/>`});
  const n=all.home+all.away,s=all.home>=all.away?"home":"away",far=th[s==="home"?2:0];
  return{o,h:n?T().control(T()[s],Math.round(all[s]/n*100),Math.round(far[s]/Math.max(1,far.home+far.away)*100)):"",rows:n?th.map((q,i)=>{const z=q.home+q.away||1,h=Math.round(q.home/z*100);return`<li class="rw">${T().thirds[i]}<div class="br" dir="ltr"><i style="width:${h}%;background:${COL.home}"></i><i style="flex:1;background:${COL.away}"></i></div><small dir="ltr"><span>${esc(T().home)} ${h}%</span><span>${esc(T().away)} ${100-h}%</span></small></li>`}).join(""):""};
}
/* one row per player under the current filter; picking one narrows the pitch to them */
function people(a,ok){
  const m={};a.forEach(q=>{const n=q.pl||q.player,p=m[n]=m[n]||{n,s:q.s,t:0,k:0};p.t++;if(ok(q))p.k++});
  return Object.values(m).sort((p,q)=>q.t-p.t||q.k-p.k).map(p=>({id:"p:"+p.n,go:()=>{st.who=st.who===p.n?"":p.n;st.hot=null;render()},on:st.who===p.n,h:`<span class="dt" style="--c:${COL[p.s]}"></span><span>${bd(p.n)}<small>${T().of(p.k,p.t)}</small></span><span class="vl">${p.t}</span>`}));
}
const head2=(a,ok,ty,w)=>{const n=k=>a.filter(q=>q.s===k).length,g=k=>a.filter(q=>q.s===k&&ok(q)).length,flat=ty==="ok"||ty==="fail"||ty==="assist";if(!a.length)return"";const nm=st.who||(st.tw[st.v]!=="both"&&T()[st.tw[st.v]]);return nm?flat?`${nm}: ${a.length} ${w}`:T().one(nm,a.filter(ok).length,a.length,w):flat?T().plain(n("home"),n("away"),w):T().count(g("home"),n("home"),g("away"),n("away"),w)};
const TYPE={all:()=>1,ok:p=>p.ok,fail:p=>!p.ok,prog:p=>p.f&PRG,key:p=>p.f&(KEY|AST),assist:p=>p.f&AST,cross:p=>p.f&CRS,through:p=>p.f&THR,box:p=>p.r[3]>=83&&p.r[4]>=21.1&&p.r[4]<=78.9&&!(p.r[1]>=83&&p.r[2]>=21.1&&p.r[2]<=78.9),z14:p=>p.r[3]>=66.7&&p.r[3]<83&&p.r[4]>=33.3&&p.r[4]<=66.7,third:p=>p.r[3]>=66.7};
function passes(){
  const ty=st.ty.passes,base=P.filter(p=>inR(p.t)&&two(p.s)&&TYPE[ty](p)),a=base.filter(p=>!st.who||p.pl===st.who),dense=a.length>250;let o="",t="";
  a.forEach((p,i)=>{const as=p.f&AST,c=as?AC:COL[p.s],q=[pr(p.x,p.y),pr(p.X,p.Y)],hot=st.hot===i,op=hot||as?1:dense?.3:.72;
    const z=pl(q,hot?"var(--hi)":c,hot||as?3:dense?1:1.7,`stroke-opacity="${op}"${p.ok?"":' stroke-dasharray="5 4"'}`)+`<circle cx="${f1(q[0][0])}" cy="${f1(q[0][1])}" r="${dense?1.6:3}" fill="${c}" fill-opacity="${op}"/>`;if(hot||as)t+=z;else o+=z;
    hits.push({id:i,r:12,p:[.08,.3,.5,.7,.92].map(u=>[mix(q[0][0],q[1][0],u),mix(q[0][1],q[1][1],u)]),tip:`<b>${bd(p.pl)} ${mi(p.t)}</b>${p.rc?`${T().recv} ${bd(p.rc)}<br>`:""}<span>${[T().types.passes[p.ok?"ok":"fail"],...["assist","key","cross","through","prog"].filter(k=>k==="key"?p.f&KEY&&!(p.f&AST):TYPE[k](p)).map(k=>T().types.passes[k])].join(", ")}</span>`})});
  return{o:o+t,h:head2(a,p=>p.ok,ty,T().wp[ty]),list:people(base,p=>p.ok)};
}
const diamond=(p,r,c,full)=>`<path d="M${f1(p[0])} ${f1(p[1]-r)}l${r} ${r}l${-r} ${r}l${-r} ${-r}Z" fill="${full?c:"var(--pit)"}" stroke="${full?"var(--pit)":c}" stroke-width="2"/>`;
function dribbles(){
  const ty=st.ty.dribbles,base=DR.filter(d=>inR(d.t)&&two(d.s)&&(ty==="all"||!!d.ok===(ty==="ok"))),a=base.filter(d=>!st.who||d.player===st.who);let o="",t="";
  a.forEach((d,i)=>{const p=pr(d.x0,d.y0),c=COL[d.s];if(d.ok)o+=`<g class="${cls(i)}">${pl([p,pr(d.X,d.Y)],c,2.5,'stroke-linecap="round" stroke-opacity=".75"')}</g>`;t+=`<g class="${cls(i)}">${diamond(p,8,c,d.ok)}</g>`;
    hits.push({id:i,r:20,p:[p],tip:`<b>${bd(d.player)} ${mi(d.t)}</b>${T().types.dribbles[d.ok?"ok":"fail"]}`})});
  return{o:o+t,h:head2(a,d=>d.ok,ty,T().wf[ty]),list:people(base,d=>d.ok)};
}
const DT={all:()=>1,win:d=>d.ok&&d.sub<4,high:d=>d.hi,tackle:d=>d.sub===1,inter:d=>d.sub===2,recov:d=>d.sub===3,block:d=>d.sub===4||d.sub===9,clear:d=>d.sub===5,aerial:d=>d.sub===6,foul:d=>d.sub===20};
/* where each side wins the ball back */
function defence(){
  const s=st.side,ty=st.ty.defence,t=T(),base=DF.filter(d=>d.s===s&&inR(d.t)&&!X.gk.includes(d.pl)&&DT[ty](d)),a=base.filter(d=>!st.who||d.pl===st.who),w=base.filter(d=>d.ok&&d.sub<4),c=COL[s];let o="",tx2="";
  a.forEach((d,i)=>{const p=pr(d.x,d.y),win=d.ok||d.sub===4||d.sub===5,g=d.hi&&d.shot;
    o+=`<g class="${cls(i)}">${d.hi?`<circle cx="${f1(p[0])}" cy="${f1(p[1])}" r="11" fill="none" stroke="${g?AC:"var(--hi)"}" stroke-width="1.6"/>`:""}<circle cx="${f1(p[0])}" cy="${f1(p[1])}" r="6.5" fill="${g?AC:win?c:"var(--pit)"}" stroke="${win?"var(--pit)":c}" stroke-width="1.5"/></g>`;
    hits.push({id:i,r:18,p:[p],tip:`<b>${bd(d.pl)} ${mi(d.t)}</b>${t.df[d.sub]}${d.shot&&d.hi?`<br><span>${t.led[d.shot]}</span>`:""}`})});
  const h=w.length?w.reduce((z,d)=>z+d.own,0)/w.length:0;
  if(w.length&&(ty==="win"||ty==="all")&&!st.who){const X=s==="home"?h:L-h,p=pr(X,0),q=pr(X,W),n=t.line(h.toFixed(0));tx2=pl([p,q],"var(--hi)",2,'stroke-dasharray="7 5"')+(port?lab(VW/2,p[1]-8,n):lab(clamp(p[0],n.length*4,VW-n.length*4),VH-22,n))}
  return{o:o+tx2,h:!a.length?"":ty!=="win"&&ty!=="all"||st.who?ty==="all"?t.defw(st.who,a.length):t.defn(st.who||t[s],a.length,ty==="tackle"||ty==="aerial"?a.filter(d=>d.ok).length:null,t.types.defence[ty].toLowerCase()):t.def(t[s],h.toFixed(0),w.filter(d=>d.hi).length),list:people(base,d=>d.ok).map((q,i)=>["tackle","aerial"].includes(ty)?q:{...q,h:q.h.replace(/<small>.*?<\/small>/,"")})};
}
/* a player's match: touches as one-hue heat, plus shots, key passes and dribbles */
const cv=document.createElement("canvas");let heatKey="",heatURL="";
function heat(q,side){
  const G=port?[68,105]:[105,68];cv.width=G[0];cv.height=G[1];const g=new Float32Array(G[0]*G[1]),R=11,x=cv.getContext("2d"),im=x.createImageData(...G);let m=0;
  for(const[a,b]of q){const X=port?b:a,Y=port?105-a:b;for(let j=Math.max(0,Math.floor(Y-R));j<Math.min(G[1],Y+R);j++)for(let i=Math.max(0,Math.floor(X-R));i<Math.min(G[0],X+R);i++){const v=g[j*G[0]+i]+=Math.exp(-((i-X)**2+(j-Y)**2)/34);if(v>m)m=v}}
  const c=[1,3,5].map(i=>parseInt(COL[side].slice(i,i+2),16));g.forEach((v,i)=>{const u=v/(m||1),w=Math.max(0,u-.6)*1.1;for(let k=0;k<3;k++)im.data[i*4+k]=mix(c[k],TH.hot,w);im.data[i*4+3]=u<.06?0:235*Math.pow(u,.8)});x.putImageData(im,0,0);return cv.toDataURL();
}
function players(){
  const s=st.side,L2=LN[s],p=LU[st.pl[s]]||{name:"",mins:0},n=p.name,t=T(),full=st.a===0&&st.b===END,mp=P.filter(q=>q.pl===n&&inR(q.t)),rc=P.filter(q=>q.rc===n&&q.ok&&inR(q.t)),ds=DR.filter(d=>d.player===n&&inR(d.t)),sh=S.filter(q=>q.player===n&&inR(q.t));
  const h=(HEAT[s]||{})[n]||[],q=full&&h.length?Array.from({length:h.length/2},(_,i)=>[wx(s,h[i*2]),wy(s,h[i*2+1])]):[...mp.map(z=>[z.x,z.y]),...rc.map(z=>[z.X,z.Y]),...ds.map(z=>[z.x0,z.y0]),...sh.map(z=>[z.X,z.Y])];
  const key=[n,st.a,st.b,port].join();if(key!==heatKey){heatKey=key;heatURL=heat(q,s)}
  const a=pr(0,port?0:0),b=pr(L,W),x0=Math.min(a[0],b[0]),y0=Math.min(a[1],b[1]);let o=q.length?`<image href="${heatURL}" x="${f1(x0)}" y="${f1(y0)}" width="${f1(Math.abs(b[0]-a[0]))}" height="${f1(Math.abs(b[1]-a[1]))}" preserveAspectRatio="none"/>`:"";
  mp.filter(z=>z.f&(KEY|AST)).forEach(z=>{const e=pr(z.X,z.Y),f=pr(z.x,z.y),d=Math.hypot(e[0]-f[0],e[1]-f[1])||1,ux=(e[0]-f[0])/d,uy=(e[1]-f[1])/d,c=z.f&AST?AC:"var(--hi)";o+=pl([f,e],c,2)+`<path d="M${pts([[e[0]-ux*9-uy*5,e[1]-uy*9+ux*5],e,[e[0]-ux*9+uy*5,e[1]-uy*9-ux*5]])}Z" fill="${c}"/>`;hits.push({id:"k"+z.t,r:16,p:[f,[mix(f[0],e[0],.5),mix(f[1],e[1],.5)],e],tip:`<b>${t.types.passes[z.f&AST?"assist":"key"]} ${mi(z.t)}</b>${t.recv} ${bd(z.rc||"")}`})});
  const dd=DF.filter(d=>d.pl===n&&inR(d.t));
  dd.forEach((d,i)=>{const z=pr(d.x,d.y),w=d.ok||d.sub===4||d.sub===5;o+=`<rect x="${f1(z[0]-4.5)}" y="${f1(z[1]-4.5)}" width="9" height="9" fill="${w?"var(--hi)":"var(--pit)"}" stroke="${w?"var(--pit)":"var(--hi)"}" stroke-width="1.5"/>`;hits.push({id:"x"+i,r:14,p:[z],tip:`<b>${t.df[d.sub]} ${mi(d.t)}</b>`})});
  ds.forEach(d=>{const z=pr(d.x0,d.y0);o+=diamond(z,7,"var(--hi)",d.ok);hits.push({id:"d"+d.t,r:16,p:[z],tip:`<b>${mi(d.t)}</b>${t.types.dribbles[d.ok?"ok":"fail"]}`})});
  sh.forEach(z=>{const e=pr(z.X,z.Y),r=Math.max(6,24*Math.sqrt(z.xg)),f=z.goal||z.onTarget;o+=`<circle cx="${f1(e[0])}" cy="${f1(e[1])}" r="${f1(r)}" fill="${z.goal?AC:f?"var(--hi)":"var(--pit)"}" stroke="${f?"var(--pit)":"var(--hi)"}" stroke-width="2"/>`;hits.push({id:"s"+z.j,r:Math.max(18,r),p:[e],tip:`<b>${t[end(z)]} ${mi(z.t)}</b>xG ${z.xg.toFixed(2)}`,go:z.c?()=>replay(z.j):null})});
  const row=z=>({id:"l:"+z.name,on:z.name===n,go:()=>{st.pl[s]=z.name;render()},h:`<span class="who">${face(z.name)}<b>${z.num}</b></span><span>${bd(z.name)}<small>${[z.pos&&z.pos!=="Sub"&&mi2(z.pos),t.mins(z.mins),z.mins&&X.mv[z.name]&&mi2(eur(X.mv[z.name])),z.motm&&t.best,z.g&&t.g(z.g),z.a&&t.a(z.a),z.yc&&t.yc,z.rc&&t.rc].filter(Boolean).join(", ")}</small></span><span class="vl ${z.motm?"best":""}">${z.rating?.toFixed(1)??""}</span>`});
  return{o,h:full?t.pl(n,q.length,p.mins,p.rating?.toFixed(1)??"–"):t.pr(n,q.length),sub:t.leg,list:[{sep:t.start+(X.form[s==="home"?0:1]?`, ${mi2(esc(X.form[s==="home"?0:1]))}`:"")},...L2.filter(z=>z.st).map(row),{sep:t.subs},...L2.filter(z=>!z.st&&z.mins).map(row)]};
}
/* the player's numbers in the chosen minutes; a second player can stand beside them */
function figures(n){
  const p=LU[n],s=p.s,full=st.a===0&&st.b===END,h=(HEAT[s]||{})[n]||[],mp=P.filter(q=>q.pl===n&&inR(q.t)),ds=DR.filter(d=>d.player===n&&inR(d.t)),sh=S.filter(q=>q.player===n&&inR(q.t)),dd=DF.filter(d=>d.pl===n&&inR(d.t)),c=(a,f)=>a.filter(f).length,of=a=>c(a,q=>q.ok)+"/"+a.length,on=p.on||0,out=p.off||END;
  return{touch:full&&h.length?h.length/2:mp.length+c(P,q=>q.rc===n&&q.ok&&inR(q.t))+ds.length+sh.length,pass:of(mp),key:c(mp,q=>q.f&(KEY|AST)),shots:sh.length,xg:sh.reduce((v,q)=>v+q.xg,0).toFixed(2),drib:of(ds),...(DF.length?{tk:of(dd.filter(DT.tackle)),ic:c(dd,DT.inter),rc:c(dd,DT.recov),ae:of(dd.filter(DT.aerial)),fo:c(dd,DT.foul),clear:c(dd,DT.clear)}:{}),saves:(M.saves||[]).filter(q=>q.player===n&&inR(q.min+(q.sec||0)/60)).length,conc:G.filter(g=>g.team!==s&&g.t>=on&&g.t<=out&&inR(g.t)).length,long:of(mp.filter(q=>q.len>=30))};
}
const isGK=n=>LU[n]&&LU[n].pos==="GK"||X.gk.includes(n),num1=z=>parseFloat(String(z).split("/")[0].replace(/[^\d.]/g,""))||0;
const row2=(l,h,a,c1,c2,flat)=>{const x=num1(h),y=num1(a);return`<div class="num"><b><bdi dir="ltr">${h}</bdi></b><span dir="auto">${l}</span><b><bdi dir="ltr">${a}</bdi></b>${flat?"":`<div class="br" dir="ltr"><i style="width:${x+y?x/(x+y)*100:50}%;background:${c1}"></i><i style="flex:1;background:${c2}"></i></div>`}</div>`};
function card(){
  const b=$("card"),t=T(),n=st.pl[st.side];b.hidden=st.v!=="players"||!!rp||!!sty||!LU[n];if(b.hidden)return;if(st.cmp===n)st.cmp="";
  const gk=isGK(n)&&(!st.cmp||isGK(st.cmp)),q=figures(n),has2=k=>q[k]!=null,keys=(gk?["touch","pass","long","saves","conc","clear"]:["touch","pass","key","shots","xg","drib"]).filter(has2),more=["tk","ic","rc","ae",gk?"drib":"clear","fo"].filter(has2);
  const who=(n,r)=>{const p=LU[n];return`<div class="pw${r?" r":""}" style="--c:${COL[p.s]}">${face(n)}<div><b>${bd(n)}</b><small>${[p.num&&"#"+p.num,p.pos&&p.pos!=="Sub"&&p.pos,esc(NM[p.s])].filter(Boolean).map(mi2).join(", ")}</small><small>${[t.mins(p.mins),X.mv[n]&&mi2(eur(X.mv[n])),p.g&&t.g(p.g),p.a&&t.a(p.a),p.yc&&t.yc,p.rc&&t.rc].filter(Boolean).join(", ")}</small></div><span class="rt${p.motm?" best":""}">${p.rating?.toFixed(1)??"–"}<small>${t.rating}</small></span></div>`};
  if(!st.cmp){b.innerHTML=who(n)+`<div class="pk">${keys.map(k=>`<div><b><bdi dir="ltr">${q[k]}</bdi></b><span>${t.pm[k]}</span></div>`).join("")}</div>`+(more.length?`<p class="pm">${more.map(k=>`<span>${t.pm[k]} <b><bdi dir="ltr">${q[k]}</bdi></b></span>`).join("")}</p>`:"");return}
  const z=figures(st.cmp),c1=COL[st.side],c2=LU[st.cmp].s===st.side?"var(--mut)":COL[LU[st.cmp].s];
  b.innerHTML=`<div class="p2">${who(n)}${who(st.cmp,1)}</div><div class="nums">${keys.concat(more).map(k=>row2(t.pm[k],q[k],z[k],c1,c2)).join("")}</div>`;
}
/* the numbers that belong to the question on screen */
function numbers(){
  const v=st.v,t=T(),b=$("numb"),l=t.nr[v],Q=X.S,H=f=>["home","away"].map(f),c=(a,f)=>a.filter(f).length,of=a=>c(a,q=>q.ok)+"/"+a.length,pct=(a,n)=>n?Math.round(a/n*100)+"%":"–";let w=null,flat=[];
  if(v==="chances")w=H(k=>{const a=S.filter(s=>s.team===k&&inR(s.t)),x=a.reduce((z,s)=>z+s.xg,0);return[a.length,c(a,s=>s.onTarget||s.goal),a.length?(x/a.length).toFixed(2):"–",c(a,s=>s.x>=84.3&&s.y>=20.4&&s.y<=79.6),c(a,s=>/^Head/.test(s.body||"")),c(a,s=>/Corner|Set Piece|Free Kick/.test(s.sit||""))]});
  else if(v==="attacks")w=H(k=>{const a=P.filter(p=>p.s===k&&inR(p.t)),e=a.filter(p=>p.ok&&p.r[1]<66.7&&p.r[3]>=66.7),n=e.length;return[n,pct(c(e,p=>p.r[4]>66.7),n),pct(c(e,p=>p.r[4]<=66.7&&p.r[4]>=33.3),n),pct(c(e,p=>p.r[4]<33.3),n),c(a,p=>p.ok&&TYPE.box(p)),of(a.filter(TYPE.cross)),c(a,p=>p.r[1]>=66.7)]});
  else if(v==="passes")w=H(k=>{const a=P.filter(p=>p.s===k&&inR(p.t)),o=a.filter(p=>p.ok);return[of(a),of(a.filter(TYPE.prog)),c(a,TYPE.key),c(a,TYPE.through),of(a.filter(p=>p.len>=30)),o.length?(o.reduce((z,p)=>z+p.len,0)/o.length).toFixed(1):"–"]});
  else if(v==="dribbles")w=H(k=>{const a=DR.filter(d=>d.s===k&&inR(d.t));return[of(a),pct(c(a,d=>d.ok),a.length),c(a,d=>d.x>=66.7),new Set(a.map(d=>d.player)).size]});
  else if(v==="shape"){flat=[3];w=H((k,i)=>{const m={},e={};let n=0,x=0;P.forEach(p=>{if(p.s!==k||!p.ok||!inR(p.t))return;n++;x+=k==="home"?p.x:L-p.x;const q=m[p.pl]=m[p.pl]||[0,0];q[0]++;q[1]+=p.y;if(p.rc&&p.rc!==p.pl){const j=[p.pl,p.rc].sort().join("|");e[j]=(e[j]||0)+1}});const y=Object.values(m).sort((a,b)=>b[0]-a[0]).slice(0,11).map(q=>q[1]/q[0]);return[n?Math.round(x/n):"–",n?Math.round(Math.max(...y)-Math.min(...y)):"–",c(Object.values(e),q=>q>=10),X.form[i]||null,X.tot&&X.tot[i]?eur(X.tot[i]):null]})}
  else if(v==="control"){const th=[0,0,0,0].map(()=>[0,0]);P.forEach(p=>{if(!p.ok||!inR(p.t))return;const k=p.s==="home"?0:1;th[0][k]++;th[1+clamp(Math.floor(p.x/35),0,2)][k]++});const s=(q,k)=>pct(q[k],q[0]+q[1]);w=[[s(th[0],0),s(th[1],0),s(th[2],0),s(th[3],0)],[s(th[0],1),s(th[3],1),s(th[2],1),s(th[1],1)]]}
  else if(v==="defence"&&Q)w=H(k=>[Q[k].high,Q[k].ppda,Q[k].tk.join("/"),Q[k].ic,Q[k].rc,Q[k].bl,Q[k].cl,Q[k].ae,Q[k].of]);
  b.hidden=!w||!!sty;if(b.hidden)return;
  $("numh").innerHTML=esc(t.inn(t.views[v]))+(v==="defence"&&(st.a>0||st.b<END)?`<small>${t.whole}</small>`:"");
  $("nums").innerHTML=l.map((n,i)=>w[0][i]==null||w[1][i]==null?"":row2(n,w[0][i],w[1][i],COL.home,COL.away,flat.includes(i))).join("");
}
/* the goal as the shooter sees it */
function mouth(a){
  const g=$("g");g.toggleAttribute("hidden",!a);if(!a)return;const w=g.clientWidth||330,k=(w-60)/7.32,b=112,x=y=>w/2+(50-y)*.68*k,q=v=>b-v/38*2.44*k;let o=`<path d="M${x(54.8)} ${b}V${q(38)}H${x(45.2)}V${b}" fill="none" stroke="var(--hi)" stroke-width="3"/><path d="M8 ${b}H${w-8}" stroke="var(--line2)"/><text x="${w/2}" y="129" text-anchor="middle">${T().mouth}</text>`;
  a.slice().sort((p,z)=>z.xg-p.xg).forEach(s=>o+=`<circle data-j="${s.j}" class="${cls(s.j)}" cx="${f1(clamp(x(s.gy),12,w-12))}" cy="${f1(clamp(q(s.gz||0),10,b-5))}" r="${f1(Math.max(5,17*Math.sqrt(s.xg)))}" fill="${s.goal?AC:COL[s.team]}" stroke="var(--plate)" stroke-width="2"/>`);
  g.innerHTML=o;g.querySelectorAll("circle").forEach(c=>{const j=+c.dataset.j;c.onpointerenter=()=>hot(j);c.onpointerleave=()=>hot(null)});
}
const VIEW={chances,attacks,passes,dribbles,shape,control,defence,players};

/* the shots on top of any other question */
const OVER=["attacks","passes","dribbles","shape","control","defence"];
function shotsOver(){
  const one=ONE.includes(st.v)?st.side:null,k=port?20:26;
  return S.filter(s=>inR(s.t)&&(one?s.team===one:!TWO.includes(st.v)||two(s.team))).sort((a,b)=>b.xg-a.xg).map(s=>{const b=pr(s.X,s.Y),p=up(s),c=s.goal?AC:"var(--hi)",r=Math.max(4.5,k*Math.sqrt(s.xg)),f=s.goal||s.onTarget;
    hits.push({id:"o"+s.j,r:Math.max(18,r),p:[p],tip:`<b>${bd(s.player)} ${mi(s.t)}</b>${T()[end(s)]}, xG ${s.xg.toFixed(2)}`,go:s.c?()=>replay(s.j):null});
    return(cam.tilt>.1?pl([b,p],c,2,'opacity=".5"'):"")+`<circle cx="${f1(p[0])}" cy="${f1(p[1])}" r="${f1(r)}" fill="${f?c:"var(--pit)"}" fill-opacity="${f?.95:.8}" stroke="${f?"var(--pit)":c}" stroke-width="2"/>`}).join("");
}

/* ---------- drawing ---------- */
function drawPitch(){
  fit();hits=[];cells=null;let o=pitch(),r=null;const flatV=cam.tilt<.1&&Math.abs(cam.yaw-(port?-Math.PI/2:0))<.05;
  if(rp)o+=replayMarks();
  else{
    r=VIEW[st.v]();o+=r.o;if(st.over&&OVER.includes(st.v))o+=shotsOver();
    if(!port&&flatV){const one=ONE.includes(st.v),z=(s,x)=>lab(x,VH-5,s,'style="fill:var(--mut)"'),n=k=>lg==="he"?`${T()[k]} ${T().attack}`:`${T()[k]} ${T().attack}`;
      if(!one||st.side==="home")o+=z(n("home"),VW*.75)+arrow(VW*.75+n("home").length*4+12,1);if(!one||st.side==="away")o+=z(n("away"),VW*.25)+arrow(VW*.25-n("away").length*4-12,-1)}
  }
  $("p").innerHTML=o;return r;
}
const arrow=(x,d)=>`<path d="M${x-7*d} ${VH-10}h${13*d}m${-5*d} -4l${5*d} 4l${-5*d} 4" fill="none" stroke="var(--mut)" stroke-width="1.8"/>`;
function lists(r){
  const l0=$("list"),top=l0.scrollTop,fi=l0.contains(document.activeElement)?document.activeElement.dataset.i:null;lists2(r);l0.scrollTop=top;if(fi!=null)l0.querySelector(`[data-i="${fi}"]`)?.focus({preventScroll:true});
}
function lists2(r){
  const t=T(),l=$("list");$("lh").textContent=t.lh[st.v];$("lp").textContent=t.lp[st.v];
  if(r.rows!=null){l.innerHTML=r.rows||`<li class="none">${t.none}</li>`;return}
  l.innerHTML=r.list.map((q,i)=>q.sep?`<li class="sep">${q.sep}</li>`:`<li><button type="button" data-i="${i}"${q.on?' aria-current="true"':""}>${q.h}</button></li>`).join("")||`<li class="none">${t.none}</li>`;
  l.querySelectorAll("button").forEach(b=>{const q=r.list[b.dataset.i];b.dataset.id=q.id;b.onpointerenter=b.onfocus=()=>hot(q.id);b.onpointerleave=b.onblur=()=>hot(null);b.onclick=q.go||(()=>hot(q.id))});
}
function hot(id){if(rp||st.hot===id)return;st.hot=id;const r=drawPitch();if(r.mouth)$("g").querySelectorAll("circle").forEach(c=>c.setAttribute("class",cls(+c.dataset.j)));$("list").querySelectorAll("button").forEach(b=>b.classList.toggle("hot",id!=null&&b.dataset.id===String(id)));mark()}
function stats(){
  const t=T(),c=(k,f)=>S.filter(s=>s.team===k&&inR(s.t)).reduce((z,s)=>z+f(s),0),all=st.a===0&&st.b===END,w=wp(st.b);
  const p=k=>{if(all&&opt.acc&&opt.acc[k==="home"?0:1]!=null)return Math.round(opt.acc[k==="home"?0:1])+"%";const a=P.filter(p=>p.s===k&&inR(p.t));return a.length?Math.round(a.filter(q=>q.ok).length/a.length*100)+"%":"–"};
  const v=[[c("home",s=>s.xg).toFixed(2),c("away",s=>s.xg).toFixed(2)],[c("home",()=>1),c("away",()=>1)],has&&[p("home"),p("away")],opt.probs&&[pc(w[0]),pc(w[1])]];
  $("stats").innerHTML=v.map((q,i)=>q?`<div><b><bdi dir="ltr">${esc(q[0])}</bdi></b><span>${t.stats[i]}</span><b><bdi dir="ltr">${esc(q[1])}</bdi></b></div>`:"").join("");
  const g=k=>G.filter(s=>s.team===k&&s.t<=st.b).length;$("score").innerHTML=`${g("home")}<i>:</i>${g("away")}<small dir="auto">${st.b>=END-.01?t.ft:mi(st.b)}</small>`;
}
function render(){
  const r=drawPitch();stats();cursor();
  const h=sty?T().chap:rp?T().rh(`\u2066${rp.s.player} ${mm(rp.s.t)}\u2069, ${T()[end(rp.s)]}`):r.h||T().none;$("h1").textContent=h;$("p").setAttribute("aria-label",h);
  $("sub").innerHTML=sty?esc(T().chapp):rp?esc(T().rp):esc((r.sub||T().sub[st.v])+(st.d3&&st.v!=="players"?st.v==="chances"?T().tall:T().turn:"")).replace(/@/g,'<i class="sw"></i>');if(!sty){mouth(!rp&&r.mouth);if(!rp)lists(r)}$("mn").classList.toggle("rp",!!rp||!!sty);card();numbers();
  filters();
  $("nav").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.v===st.v));
  $("pres").querySelectorAll("[data-a]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.a===st.a&&+b.dataset.b===st.b));
}

function filters(){
  const t=T(),v=st.v,tw=TWO.includes(v),s=$("side"),off=false,busyV=!!rp||!!sty;$("type").parentNode.inert=busyV;$("type").parentNode.classList.toggle("dis",busyV);$("cmp").hidden=off||v!=="players";if(v==="players")cmpList();s.hidden=off||!(tw||ONE.includes(v));$("type").hidden=off||!t.types[v];$("face").hidden=off||v!=="shape";$("over").hidden=off||!OVER.includes(v);$("over").setAttribute("aria-pressed",st.over);$("d3").hidden=off||v==="players";$("d3").setAttribute("aria-pressed",st.d3);$("face").setAttribute("aria-pressed",st.faces);$("who").hidden=off||!tw;
  s.querySelectorAll("button").forEach(b=>{b.hidden=!tw&&b.dataset.s==="both";b.setAttribute("aria-pressed",b.dataset.s===(tw?st.tw[st.v]:st.side))});if(!t.types[v])return;
  const k=[v,lg,st.tw[st.v]].join();if($("type").dataset.k!==k){
    $("type").dataset.k=k;$("type").innerHTML=Object.entries(t.types[v]).map(([a,b])=>`<option value="${a}">${b}</option>`).join("");
    if(tw)$("who").innerHTML=`<option value="">${t.all}</option>`+["home","away"].filter(two).map(z=>`<optgroup label="${esc(t[z])}">${LN[z].filter(p=>p.mins).map(p=>`<option>${esc(p.name)}</option>`).join("")}</optgroup>`).join("")}
  $("type").value=st.ty[v];if(tw)$("who").value=st.who;
}
function cmpList(){const o=OTHER[st.side],n=st.pl[st.side],k=[lg,st.side,n].join();if($("cmp").dataset.k!==k){$("cmp").dataset.k=k;$("cmp").innerHTML=`<option value="">${T().cmp}…</option>`+[o,st.side].map(z=>`<optgroup label="${esc(T()[z])}">${LN[z].filter(p=>p.mins&&p.name!==n).map(p=>`<option>${esc(p.name)}</option>`).join("")}</optgroup>`).join("")}$("cmp").value=st.cmp===n?"":st.cmp}
$("cmp").onchange=e=>{st.cmp=e.target.value;render()};
$("face").onclick=()=>{st.faces=!st.faces;render()};$("over").onclick=()=>{st.over=!st.over;render()};$("d3").onclick=()=>{st.d3=!st.d3;user=0;tipOff();home();render();loop()};
$("type").onchange=e=>{st.ty[st.v]=e.target.value;st.hot=null;render()};$("who").onchange=e=>{st.who=e.target.value;st.hot=null;render()};

/* ---------- timeline: the xG race, and the range that every view reads ---------- */
let TW=0;const X0=14,X1=56,tx=t=>X0+(TW-X0-X1)*t/END,TB=138,TT=30;
/* goals, cards and substitutions under the chart: a row for each team, neighbours share a button */
const CARD={y:"#ffd23f",r:"#ff3b4e"},RANK=["r","yy","og","g","pen","y","s"];let EV=[];
function gather(){EV=G.map(g=>({s:g.team,k:g.own?"og":"g",t:g.t,a:g.who})).concat(S.filter(s=>!s.goal&&s.sit==="Penalty").map(s=>({s:s.team,k:"pen",t:s.t,a:s.player})),(X.ev||[]).map(e=>({s:e[0]?"away":"home",k:e[1],t:e[2],a:e[3],b:e[4]}))).sort((a,b)=>a.t-b.t)}
const tell1=e=>`${mi(e.t)} ${T().evk[e.k]}: ${e.k==="s"?esc(T().sub1(e.a,e.b)):bd(e.a)}`;
const glyph=(k,c)=>`<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">${{g:`<circle cx="8" cy="8" r="6" fill="${AC}"/>`,og:`<circle cx="8" cy="8" r="5" fill="none" stroke="${AC}" stroke-width="3"/>`,miss:`<circle cx="8" cy="8" r="5" fill="none" stroke="${c}" stroke-width="2.4"/>`,pen:`<path d="M3 3l10 10M13 3L3 13" stroke="${AC}" stroke-width="2.6"/>`,y:`<rect x="4" y="2" width="8" height="12" rx="1" fill="${CARD.y}"/>`,r:`<rect x="4" y="2" width="8" height="12" rx="1" fill="${CARD.r}"/>`,yy:`<rect x="2" y="1" width="8" height="11" rx="1" fill="${CARD.y}"/><rect x="6" y="4" width="8" height="11" rx="1" fill="${CARD.r}"/>`,s:`<path d="M5 14V3M2 6l3-3 3 3M11 2v11M8 10l3 3 3-3" fill="none" stroke="${c}" stroke-width="2"/>`}[k]}</svg>`;
function note(h){$("tn").innerHTML=h||(st.tl==="mo"?esc(T().momn):EV.length?esc(T().evn):"")}
function happen(){
  const q=[];for(const s of["home","away"]){let l=null;EV.filter(e=>e.s===s).forEach(e=>{const x=tx(e.t);if(l&&x-l.x<26)l.e.push(e);else q.push(l={s,x,e:[e]})})}
  $("evs").innerHTML=["home","away"].map((s,i)=>`<img src="${esc(opt.crest(NM[s]))}" alt="" width="18" height="18" style="left:${f1(tx(END)+20)}px;top:${TB+30+i*28}px">`).join("")+q.map((c,i)=>{const e=c.e.slice().sort((a,b)=>RANK.indexOf(a.k)-RANK.indexOf(b.k))[0];return`<button type="button" class="ev" data-i="${i}" style="left:${f1(c.x)}px;top:${TB+26+(c.s==="home"?0:28)}px" aria-label="${c.e.map(tell1).join("; ").replace(/<[^>]+>/g,"")}">${glyph(e.k,COL[c.s])}${c.e.length>1?`<small>${c.e.length}</small>`:""}</button>`}).join("");
  $("evs").querySelectorAll("button").forEach(b=>{const c=q[b.dataset.i],h=c.e.map(tell1).join(" · ");b.onpointerenter=b.onfocus=()=>note(h);b.onpointerleave=b.onblur=()=>note(st.evd);b.onclick=()=>{stop();st.win=false;$("win").setAttribute("aria-pressed",false);const m=(c.e[0].t+c.e[c.e.length-1].t)/2,a=clamp(m-7.5,0,END-15);range(a,a+15);st.evd=h;note(h)}});
}
/* two end labels never sit on each other */
const apart=([a,b])=>{const d=16-Math.abs(a-b);if(d<=0)return[a,b];const s=a<=b?1:-1,lo=Math.max(0,Math.max(a,b)+d/2-TB);return[a-s*d/2-lo,b+s*d/2-lo]};
function timeline(){
  TW=$("t").clientWidth;const tot=k=>S.reduce((z,s)=>z+(s.team===k?s.xg:0),0),mx=Math.max(tot("home"),tot("away"),.3)*1.06,y=v=>TB-(TB-TT)*v/mx,used=[];
  let o="";for(let i=0;i<=(END>105?END:90);i+=15)o+=`<line x1="${tx(i)}" x2="${tx(i)}" y1="${TT-8}" y2="${TB}" stroke="${i===45?"var(--line2)":"var(--line)"}"/><text class="ax" x="${tx(i)}" y="${TB+20}" text-anchor="middle">${i}'</text>`;
  if(st.tl==="wp"){
    const N=190,Y=v=>TB-(TB-TT)*v,p=[0,1,2].map(()=>[]);for(let i=0;i<=N;i++){const q=i/N*END,w=wp(q);[w[0],1-w[0]-w[1],w[1]].forEach((v,k)=>p[k].push(`${tx(q).toFixed(1)} ${Y(v).toFixed(1)}`))}
    const e=wp(END),l=[[e[0],COL.home,pc(e[0])],[e[1],COL.away,pc(e[1])]];[0,.5,1].forEach(v=>o+=`<line x1="${tx(0)}" x2="${tx(END)}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/>`);
    o+=`<path d="M${p[1].join("L")}" fill="none" stroke="var(--dim)" stroke-width="2"/><path d="M${p[2].join("L")}" fill="none" stroke="${COL.away}" stroke-width="2.5"/><path d="M${p[0].join("L")}" fill="none" stroke="${COL.home}" stroke-width="2.5"/>`;
    const ye=apart(l.map(q=>Y(q[0])));l.forEach(([v,c,s],i)=>o+=`<circle cx="${tx(END)+15}" cy="${ye[i]}" r="3.5" fill="${c}"/><text x="${tx(END)+22}" y="${ye[i]+5}">${s}</text>`);
    const m=wp(3),dy=Y(1-m[0]-m[1]);o+=`<text class="ax" x="${tx(4)}" y="${dy-8}">${T().draw}</text>`;
    G.forEach(s=>{const v=wp(Math.min(s.t+.01,END))[s.team==="home"?0:1];o+=`<circle cx="${tx(s.t)}" cy="${Y(v)}" r="6" fill="${AC}" stroke="var(--plate)" stroke-width="2"/>`});
  }else if(st.tl==="mo"){
    const m=(TT+TB)/2-8,bw=Math.max(2,(TW-X0-X1)/END-1.5);X.mom.forEach(([q,v])=>{const h=Math.abs(v)/100*(m-TT+8);o+=`<rect x="${tx(q).toFixed(1)}" y="${(v>0?m-h:m).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" fill="${COL[v>0?"home":"away"]}"/>`});
    o+=`<path d="M${tx(0)} ${m}H${tx(END)}" stroke="var(--mut)"/>`;G.forEach(s=>o+=`<circle cx="${tx(s.t)+3}" cy="${s.team==="home"?TT-14:TB-6}" r="6" fill="${AC}" stroke="var(--plate)" stroke-width="2"/>`);
  }else{const ye=apart([y(tot("home")),y(tot("away"))]);for(const k of["away","home"]){
    let v=0,d=`M${tx(0)} ${y(0)}`,g="";
    S.filter(s=>s.team===k).concat(OG.filter(g=>g.team===k).map(g=>({t:g.t,xg:0,goal:1,player:g.who,og:1}))).sort((a,b)=>a.t-b.t).forEach(s=>{
      d+=`H${tx(s.t).toFixed(1)}`;v+=s.xg;d+=`V${y(v).toFixed(1)}`;
      if(s.goal){const n=sur(s.player)+" "+mm(s.t)+(s.og?" (OG)":""),w=n.length*7.6,X=Math.min(tx(s.t)+4,tx(END)-w-4);let Y=y(v)-12;while(Y>14&&used.some(u=>X<u[0]+u[2]&&X+w>u[0]&&Math.abs(u[1]-Y)<17))Y-=17;used.push([X,Y,w]);g+=`<circle cx="${tx(s.t)}" cy="${y(v)}" r="6" fill="${AC}" stroke="var(--plate)" stroke-width="2"/><text x="${X}" y="${Y}">${esc(n)}</text>`}
    });
    o+=`<path d="${d}H${tx(END)}" fill="none" stroke="${COL[k]}" stroke-width="2.5"/>${g}<circle cx="${tx(END)+15}" cy="${ye[k==="home"?0:1]}" r="3.5" fill="${COL[k]}"/><text x="${tx(END)+22}" y="${ye[k==="home"?0:1]+5}">${v.toFixed(2)}</text>`;
  }}
  EV.filter(e=>e.k==="r"||e.k==="yy").forEach(e=>o+=`<path d="M${tx(e.t)} ${TT-8}V${TB}" stroke="${CARD.r}" stroke-width="2" stroke-dasharray="4 4"/>`);happen();
  $("t").innerHTML=o+`<text class="ax" x="${tx(END)+22}" y="${TB+20}">${st.tl==="xg"?"xG":""}</text><g data-e="sh"><rect y="0" height="${TB}" fill="var(--plate)" opacity=".78"/><rect y="0" height="${TB}" fill="var(--plate)" opacity=".78"/><line data-e="mk" y1="${TT-8}" y2="${TB}" stroke="var(--hi)" stroke-width="1.5" opacity="0"/></g>`;
}
function cursor(){
  const g=$("sh");if(!g)return;const a=tx(st.a),b=tx(st.b),[r,q]=g.children;
  r.setAttribute("width",Math.max(0,a));q.setAttribute("x",b);q.setAttribute("width",Math.max(0,tx(END)+2-b));
  for(const[i,t,n]of[["ha",st.a,"from"],["hb",st.b,"to"]]){const e=$(i);e.style.left=tx(t)+"px";e.setAttribute("aria-label",T()[n]);e.setAttribute("aria-valuenow",Math.round(t));e.setAttribute("aria-valuemax",END);e.setAttribute("aria-valuetext",T().slide(t))}
  $("rng").textContent=T().rng(st.a,st.b);mark();
}
function mark(){const m=$("mk");if(!m)return;const s=rp?rp.s:st.v==="chances"&&typeof st.hot==="number"&&S[st.hot];m.setAttribute("opacity",s?1:0);if(s){m.setAttribute("x1",tx(s.t));m.setAttribute("x2",tx(s.t))}}
const GAP=3,tAt=e=>(e.clientX-$("t").getBoundingClientRect().left-X0)/(TW-X0-X1)*END;
let qd=false;function queue(){if(qd)return;qd=true;requestAnimationFrame(()=>{qd=false;render()})}
function range(a,b){if(sty)enough();else if(rp)close();if(st.evd){st.evd="";note()}st.a=a;st.b=b;st.hot=null;tipOff();queue()}
for(const i of["ha","hb"]){
  const e=$(i),set=t=>i==="ha"?range(clamp(t,0,st.b-GAP),st.b):range(st.a,clamp(t,st.a+GAP,END));
  e.onpointerdown=v=>{stop();e.setPointerCapture(v.pointerId)};e.onpointermove=v=>{if(e.hasPointerCapture(v.pointerId))set(tAt(v))};
  e.onkeydown=v=>{const d={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1,PageUp:10,PageDown:-10,Home:-999,End:999}[v.key];if(d){v.preventDefault();stop();set((i==="ha"?st.a:st.b)+d)}};
}
let dg=null;const tl=$("t");
tl.onpointerdown=e=>{stop();const t=tAt(e);if(t<st.a||t>st.b){const w=st.b-st.a,a=clamp(t-w/2,0,END-w);range(a,a+w)}dg={t,a:st.a,w:st.b-st.a};tl.setPointerCapture(e.pointerId)};
tl.onpointermove=e=>{if(!dg||dg.w>END-1)return;const a=clamp(dg.a+tAt(e)-dg.t,0,END-dg.w);range(a,a+dg.w)};tl.onpointerup=tl.onpointercancel=()=>dg=null;
const ICON={play:'<svg viewBox="0 0 13 14" aria-hidden="true"><path d="M1 0l12 7-12 7z"/></svg>',pause:'<svg viewBox="0 0 13 14" aria-hidden="true"><path d="M1 0h4v14H1zM8 0h4v14H8z"/></svg>'};
const playB=()=>{const k=st.play?"pause":"play";$("play").innerHTML=ICON[k]+T()[k]};
let pt=0;
function stop(){st.play=false;playB()}
function flash(s){const g=$("goal");g.innerHTML=esc(T().gfl)+`<small>${bd(s)}</small>`;g.classList.remove("on");void g.offsetWidth;g.classList.add("on")}
function tick(n){if(!st.play)return;const d=Math.min(80,n-pt),o=Math.floor(st.b*2);pt=n;const o2=st.b;st.b=Math.min(END,st.b+d/1000*2.4);G.forEach(g=>{if(g.t>o2&&g.t<=st.b)flash(mm(g.t)+" "+g.who+(g.own?` (${T().og})`:""))});if(st.win)st.a=Math.max(0,st.b-15);if(st.b>=END)stop();if(Math.floor(st.b*2)!==o||!st.play)render();else cursor();if(st.play)requestAnimationFrame(tick)}
$("play").onclick=()=>{if(st.play)return stop();if(sty)enough();else if(rp)close();if(st.win&&(st.b>=END-.1||st.b-st.a>15.1)){st.a=0;st.b=.5}else if(st.b>=END-.1)st.b=st.a+.5;st.hot=null;st.play=true;pt=performance.now();playB();requestAnimationFrame(tick)};

/* ---------- replay: one move, one step at a time, with the reader in control ---------- */
const kind=a=>a[0]===3?T().df[a[9]]||T().duel:a[0]===0&&!a[7]?T().k[3]:T().k[a[0]];
function move(j,last){
  const s=S[j],steps=s.c.a.slice(last?-last:0).map(a=>{const p=[wx(s.team,a[3]),wy(s.team,a[4])],q=a[0]===2?(s.blocked?[p[0]+(s.gX-p[0])*.3,p[1]+(s.gY-p[1])*.3]:[s.gX,s.gY]):a[0]===3?p:[wx(s.team,a[5]),wy(s.team,a[6])],d=Math.hypot(q[0]-p[0],q[1]-p[1]);return{a:p,b:q,w:a,shot:a[0]===2,z1:a[0]===2?(s.blocked?.4:s.z):0,h:a[0]===2?.6:a[0]===0?(d>28?d*.13:d*.02):0,ms:a[0]===2?1100:a[0]===3?500:420+d*20,who:CN[a[2]]||"",own:a[1]}});
  const xs=steps.flatMap(q=>[q.a[0],q.b[0]]).concat(s.gX),ys=steps.flatMap(q=>[q.a[1],q.b[1]]).concat(34),g=s.team==="home"?1:-1;
  let x0=Math.min(...xs)-5,x1=Math.max(...xs)+5,y0=Math.min(...ys)-6,y1=Math.max(...ys)+6;
  if(x1-x0<42){if(g>0)x0=x1-42;else x1=x0+42}if(y1-y0<36){const c=(y0+y1)/2;y0=c-18;y1=c+18}
  return{s,steps,i:0,u:calm?1:0,run:!calm,g,box:{yaw:-.3*g,tilt:.92,x0,x1,y0,y1}};
}
function start(j,last){rp=move(j,last);const{x0,x1,y0,y1}=rp.box,g=rp.g;$("vid").disabled=!!busy;to={yaw:port?-Math.PI/2*g:-.3*g,tilt:port?.5:.92,x0,x1,y0,y1};if(port&&g<0&&!calm)cam.yaw=Math.PI/2;if(calm)cam={...to}}
function replay(j){
  const s=S[j];if(!s.c)return;stop();tipOff();st.hot=null;start(j);
  $("ctl").hidden=false;stepList();render();(port?$("ctl"):$("stage")).scrollIntoView({block:port?"end":"nearest",behavior:calm?"auto":"smooth"});$("next").focus({preventScroll:true});loop();
}
function stepList(){
  const t=T();$("lh").textContent=`${t[end(rp.s)]}, xG ${rp.s.xg.toFixed(2)}`;$("lp").textContent=t[rp.s.team];
  $("list").innerHTML=rp.steps.map((q,i)=>{const v=q.w[8]/10;return`<li><button type="button" data-i="${i}"><span class="nb">${i+1}</span><span>${bd(q.who)}<small>${kind(q.w)}</small></span><span class="vl">${Math.abs(v)<.05?"0.0":(v>0?"+":"−")+Math.abs(v).toFixed(1)}</span></button></li>`}).join("");
  $("list").querySelectorAll("button").forEach(b=>b.onclick=()=>step(+b.dataset.i));here();
}
function here(){
  if(sty){$("pp").textContent=T()[sty.hold?"play":"pause"];return}
  const l=$("list");l.querySelectorAll("button").forEach((b,i)=>{if(i===rp.i){b.setAttribute("aria-current","step");l.scrollTop=b.offsetTop-l.offsetTop-l.clientHeight/2+24}else b.removeAttribute("aria-current")});
  $("prev").disabled=!rp.i;$("next").disabled=rp.i>=rp.steps.length-1;$("pp").textContent=T()[rp.run?"pause":"play"];
}
function step(i){rp.i=clamp(i,0,rp.steps.length-1);rp.u=calm?1:0;rp.run=false;here();loop()}
$("prev").onclick=()=>sty?tell(Math.max(0,sty.i-1)):step(rp.i-1);$("next").onclick=()=>sty?sty.i<sty.l.length-1?tell(sty.i+1):enough():step(rp.i+1);$("exit").onclick=()=>sty?enough():close(true);
$("pp").onclick=()=>{if(sty){sty.hold=!sty.hold;if(rp)rp.run=!sty.hold;here();loop();return}rp.run=!rp.run;if(rp.run&&rp.i>=rp.steps.length-1&&rp.u>=1){rp.i=0;rp.u=0}here();loop()};
function close(focus){if(!rp)return;const j=rp.s.j;rp=null;$("ctl").hidden=true;home();if(port)cam={...to};render();loop();if(focus){const b=$("list").querySelector(`[data-id="${j}"]`);if(b)b.focus({preventScroll:true})}}
const pos=(q,u)=>[mix(q.a[0],q.b[0],u),mix(q.a[1],q.b[1],u),q.z1*u+Math.sin(u*Math.PI)*q.h];
function replayMarks(){
  let o="";const s=rp.s,tm=q=>q.own?s.team:OTHER[s.team];
  rp.steps.forEach((q,i)=>{
    if(i>rp.i)return;const e=i<rp.i?1:rp.u,cur=i===rp.i,b=i&&rp.steps[i-1];
    if(b&&!b.shot&&Math.hypot(b.b[0]-q.a[0],b.b[1]-q.a[1])>1)o+=pl([pr(...b.b),pr(...q.a)],"var(--ln2)",1.5,'stroke-dasharray="2 5"');
    o+=pl(Array.from({length:17},(_,k)=>pr(...pos(q,e*k/16))),q.shot&&s.goal?AC:COL[tm(q)],cur?5:3,`stroke-linecap="round" opacity="${cur?1:.6}"`);
  });
  const seen=[];
  for(let i=rp.i;i>=0;i--){const q=rp.steps[i],p=pr(...q.a);if(seen.some(z=>Math.hypot(z[0]-p[0],z[1]-p[1])<22))continue;seen.push(p);o+=`<g opacity="${i===rp.i?1:.75}"><circle cx="${f1(p[0])}" cy="${f1(p[1])}" r="11" fill="var(--nod)" stroke="${COL[tm(q)]}" stroke-width="2"/><text x="${f1(p[0])}" y="${f1(p[1]+5)}" text-anchor="middle">${i+1}</text></g>`}
  const q=rp.steps[rp.i],b=pos(q,rp.u),g=pr(b[0],b[1]),z=pr(b[0],b[1],b[2]+.2),r=Math.max(5,.4*z[2]),n=pr(...q.a),w=q.who.length*7.8+12;
  o+=`<ellipse cx="${f1(g[0])}" cy="${f1(g[1])}" rx="${f1(r)}" ry="${f1(r*.5)}" fill="rgba(0,0,0,.55)"/><circle cx="${f1(z[0])}" cy="${f1(z[1])}" r="${f1(r)}" fill="var(--ball)" stroke="var(--ballo)" stroke-width="1.5"/>`;
  return o+lab(clamp(n[0],w/2,VW-w/2),n[1]+30>VH-6?n[1]-20:n[1]+30,q.who);
}
function home(){const d=st.d3&&!sty&&st.v!=="players";to={yaw:(port?-Math.PI/2:0)+(d?user:0),tilt:d?(port?.6:.82):0,...PITCH};if(calm)cam={...to}}
let looping=false,lt=0;
function loop(){if(!looping){looping=true;lt=performance.now();requestAnimationFrame(frame)}}
function frame(n){
  const d=clamp(n-lt,0,60);lt=n;let mv=false;
  for(const k in cam){const e=to[k]-cam[k];if(Math.abs(e)>.002){cam[k]+=e*(1-Math.exp(-d*.007));mv=true}else cam[k]=to[k]}
  if(rp){
    if(rp.u<1){rp.u=Math.min(1,rp.u+d*st.sp/rp.steps[rp.i].ms);mv=true}
    else if(rp.run){if(rp.i<rp.steps.length-1){rp.i++;rp.u=0;mv=true}else rp.run=false;here()}
  }
  drawPitch();if(mv)requestAnimationFrame(frame);else looping=false;
}

/* ---------- the match story: goals, own goals, missed penalties, red cards and the biggest other chances, in order ---------- */
function moments(){
  const a=[],big=[];
  S.forEach(s=>{const m={t:s.t,k:s.goal?"g":s.sit==="Penalty"?"pen":"miss",s,team:s.team,who:s.player};(m.k==="miss"?big:a).push(m)});
  OG.forEach(g=>a.push({t:g.t,k:"og",team:g.team,who:g.who}));EV.filter(e=>e.k==="r"||e.k==="yy").forEach(e=>a.push({t:e.t,k:e.k,team:e.s,who:e.a}));
  big.sort((p,q)=>q.s.xg-p.s.xg);const n=clamp(10-a.length,a.length?0:3,5);
  return a.concat(big.filter((m,i)=>m.s.xg>=.2||!a.length&&i<3).slice(0,n)).sort((p,q)=>p.t-q.t);
}
const goals=t=>["home","away"].map(k=>G.filter(g=>g.team===k&&g.t<=t).length);
const word=m=>m.k==="miss"?T()[end(m.s)]:m.k==="g"&&m.s.sit==="Penalty"?`${T().evk.g}, ${T().sit.Penalty}`:T().evk[m.k];
function under(m){
  const t=T();if(m.k==="r"||m.k==="yy")return t.men(NM[m.team],11-new Set(EV.filter(e=>(e.k==="r"||e.k==="yy")&&e.s===m.team&&e.t<=m.t&&LU[e.a]&&LU[e.a].mins).map(e=>e.a)).size);
  const g=m.k==="g"&&(M.goals||[]).find(g=>g.scorer===m.who&&Math.abs(g.min-Math.floor(m.t))<=1);
  return[m.k==="miss"||m.k==="pen"?"\u2068"+NM[m.team]+"\u2069":`\u2066${NM.home} ${goals(m.t+.01).join(":")} ${NM.away}\u2069`,g&&g.assist&&t.by(g.assist),m.s&&`\u2066xG ${m.s.xg.toFixed(2)}\u2069`].filter(Boolean).join(", ");
}
function cap(h,s,k,c){const e=$("cap");e.dir=lg==="he"?"rtl":"ltr";e.style.setProperty("--c",c||AC);e.innerHTML=h?`${k&&k!=="g"&&k!=="og"?glyph(k,c):""}<div><b>${h}</b><span>${esc(s||"")}</span></div>`:"";e.classList.toggle("on",!!h);e.classList.toggle("win",k==="g"||k==="og")}
function chapters(){
  const t=T(),l=$("list");$("lh").textContent=t.chap;$("lp").textContent=t.chapp;$("g").toggleAttribute("hidden",true);
  l.innerHTML=sty.l.map((m,i)=>`<li><button type="button" data-i="${i}"${i===sty.i?' aria-current="step"':""}>${glyph(m.k,COL[m.team])}<span>${bd(m.who)}<small>${word(m)}, ${bd(NM[m.team])}</small></span><span class="vl">${mm(m.t)}</span></button></li>`).join("");
  l.querySelectorAll("button").forEach(b=>b.onclick=()=>tell(+b.dataset.i));const b=l.querySelector("[aria-current]");if(b)l.scrollTop=b.offsetTop-l.offsetTop-l.clientHeight/2+24;
}
/* waits, without counting the time it is paused; false when the reader went elsewhere */
const pass=(ms,k,f,done)=>new Promise(q=>{let l=performance.now(),u=0;const z=n=>{if(k!==sk)return q(false);if(!sty.hold)u+=clamp(n-l,0,100);l=n;if(f)f(Math.min(1,u/ms));if(done?done():u>=ms)q(true);else requestAnimationFrame(z)};requestAnimationFrame(z)});
async function tell(i){
  const k=++sk,full=()=>rp&&rp.i===rp.steps.length-1&&rp.u>=1;sty.hold=false;here();
  for(;i<sty.l.length;i++){
    const m=sty.l[i],b0=i?sty.l[i-1].t+.01:0;sty.i=i;rp=null;cap("");home();st.a=0;st.b=Math.max(.3,b0);render();loop();chapters();let was=-1;
    if(!await pass(calm?60:750,k,u=>{st.b=Math.max(.3,mix(b0,m.t-.02,u));cursor();const h=Math.floor(u*6);if(h!==was){was=h;stats();if(cam.tilt<.05)drawPitch()}}))return;
    if(m.s&&m.s.c){start(m.s.j,6);render();loop();cap(mi(m.t)+" "+esc(T().onatt(NM[m.team])),"","",COL[m.team]);if(!await pass(1e9,k,null,full))return}
    st.b=Math.min(END,m.t+.01);stats();cursor();if(!rp)drawPitch();
    cap(`${mi(m.t)} ${word(m)}: ${bd(m.who)}`,under(m),m.k==="miss"?"":m.k,COL[m.team]);
    if(!await pass(m.k==="miss"?1500:2300,k))return;
  }
  rp=null;home();st.b=END;render();loop();cap(`\u2066${esc(NM.home)} ${goals(END).join(":")} ${esc(NM.away)}\u2069`,T().ft);
  if(await pass(2600,k))enough();
}
/* the story ends: back to the whole match */
function enough(){if(!sty)return;sk++;sty=null;rp=null;cap("");$("ctl").hidden=true;st.a=0;st.b=END;home();if(port)cam={...to};if(!busy)$("vid").textContent=T().video;$("story").innerHTML=ICON.play+esc(T().story);render();loop()}
$("story").onclick=()=>{
  if(sty)return enough();stop();if(rp)close();tipOff();Object.assign(st,{v:"chances",who:"",win:false,hot:null,evd:""});st.tw.chances="both";st.ty.chances="all";$("win").setAttribute("aria-pressed",false);note();
  sty={l:moments(),i:0,hold:false};$("ctl").hidden=false;$("prev").disabled=$("next").disabled=false;$("vid").disabled=!!busy;if(!busy)$("vid").textContent=T().vsav;$("story").innerHTML=ICON.pause+esc(T().sstop);$("stage").scrollIntoView({block:"nearest",behavior:calm?"auto":"smooth"});tell(0);
};

/* ---------- saving: the same drawing code, rendered off screen with its own camera ---------- */
const VARS=["pit","nod","hi","plate","ln","ln2","mut","dim","line","line2","mow","ink","ball","ballo","bg","h","a","g"];
let busy=null,shot=false;
function off(w,h,c,fn){const k=[cam,VW,VH,port,rp,st.hot];cam=c;shot=true;VW=w;VH=h;port=false;st.hot=null;let r;try{r=fn()}finally{shot=false;[cam,VW,VH,port,rp,st.hot]=k}return r}
function sheet(w,h,top,head,body,sc){
  const cs=getComputedStyle(host),he=lg==="he",g=k=>(sc||goals(rp?rp.s.t+.01:END))[k==="home"?0:1],X=x=>he?w-x:x;
  const fs=Math.min(36,(w-80)*1.9/head.length);
  return`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h+top+34}" viewBox="0 0 ${w} ${h+top+34}"><style>svg{${VARS.map(v=>`--${v}:${cs.getPropertyValue("--"+v)}`).join(";")}}text{font:600 17px Arial,sans-serif;fill:var(--ink)}text.l{paint-order:stroke;stroke:var(--pit);stroke-width:5px;stroke-linejoin:round}</style><rect width="100%" height="100%" fill="var(--pit)"/>
<image href="${CREST.home}" x="${X(40)-(he?48:0)}" y="22" width="48" height="48"/><text x="${X(102)}" y="55" direction="${he?"rtl":"ltr"}" style="font-size:26px;font-weight:700">${esc(`${T().home} ${he?`${g("away")} : ${g("home")}`.split(" : ").reverse().join(" : "):`${g("home")} : ${g("away")}`} ${T().away}`)}</text><image href="${CREST.away}" x="${X(w-40)-(he?0:48)}" y="22" width="48" height="48"/>
<text x="${X(40)}" y="${top-18}" direction="${he?"rtl":"ltr"}" style="font-size:${fs.toFixed(0)}px;font-weight:700">${esc(head)}</text><g transform="translate(0 ${top})"><rect width="${w}" height="${h}" fill="var(--pit)"/>${body}</g><text x="${w-24}" y="${h+top+23}" text-anchor="end" style="font-size:14px;fill:var(--mut)">All rights reserved to @RShiri</text></svg>`;
}
const paint=async(x,svg)=>{const i=new Image();i.src="data:image/svg+xml;charset=utf-8,"+encodeURIComponent(svg);await i.decode();x.drawImage(i,0,0)};
/* the crests go into the picture as data: an SVG drawn as an image loads nothing by itself */
const BLANK="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==",CREST={home:BLANK,away:BLANK};let crests=null;
const getCrests=()=>crests||(crests=Promise.all(["home","away"].map(async k=>{try{const r=await fetch(opt.crest(NM[k]));if(!r.ok)return;const b=await r.blob();CREST[k]=await new Promise(q=>{const f=new FileReader();f.onload=()=>q(f.result);f.readAsDataURL(b)})}catch(e){}})));
const slug=s=>String(s).normalize("NFD").replace(/[^A-Za-z0-9]+/g,"-").replace(/^-|-$/g,"").toLowerCase();
function save(name,blob){const a=document.createElement("a");a.download=name;a.href=URL.createObjectURL(blob);document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
const say=(b,s,k)=>{b.textContent=s;clearTimeout(b.tm);if(k)b.tm=setTimeout(()=>b.textContent=T()[k],2200)};
$("img").onclick=async()=>{
  const b=$("img"),w=1400,h=917,head=$("h1").textContent,r=rp;
  try{
    await getCrests();const svg=off(w,h,r?{...r.box}:{yaw:st.d3?user:0,tilt:st.d3&&st.v!=="players"?.82:0,...PITCH},()=>{fit();return sheet(w,h,132,head,pitch()+(r?replayMarks():VIEW[st.v]().o+(st.over&&OVER.includes(st.v)?shotsOver():"")))});drawPitch();
    const c=document.createElement("canvas");c.width=w;c.height=h+166;await paint(c.getContext("2d"),svg);
    await save(`${slug(NM.home)}-${slug(NM.away)}-${r?"move-"+Math.floor(r.s.t):st.v}.png`,await new Promise(q=>c.toBlob(q,"image/png")));say(b,T().saved,"image");
  }catch(e){say(b,T().fail,"image")}
};
/* one move, or the whole story: a list of clips, each drawn at the moment the recorder asks for */
$("vid").onclick=async()=>{
  if(!(rp||sty)||busy)return;const b=$("vid"),w=1280,h=720,sp=st.sp,c=document.createElement("canvas");c.width=w;c.height=h+166;busy=1;b.disabled=true;
  const story=!!sty,first=rp,clips=(story?sty.l:[{s:rp.s}]).map(m=>{
    const r=story?m.s&&m.s.c?move(m.s.j,6):null:{...first},ms=r?r.steps.map(q=>q.ms/sp+120):[],run=ms.reduce((a,v)=>a+v,0);
    return{m,r,ms,run,all:run+(story?r?1700:2300:1300)};
  });if(story)clips.push({m:null,r:null,ms:[],run:0,all:2300});
  const big=(y,z,s)=>`<text x="${w/2}" y="${y}" text-anchor="middle" direction="${lg==="he"?"rtl":"ltr"}" style="font-size:${z}px;font-weight:700">${esc(s)}</text>`;
  const draw=(q,n)=>{
    const{m,r,ms,run}=q,after=n>=run;let i=0,z=n;while(i<ms.length-1&&z>ms[i])z-=ms[i++];const e=r&&r.steps[i],v=e?e.w[8]/10:0;
    const head=!m?T().ft:!story?`${mm(r.s.t)} ${e.who}, ${kind(e.w)}  ${v>=0?"+":"−"}${Math.abs(v).toFixed(1)}`:after?`${mi(m.t)} ${word(m)}: \u2068${m.who}\u2069`:`${mi(m.t)} ${T().onatt(NM[m.team])}`;
    const sc=goals(!m?END:!story?r.s.t+.01:after?m.t+.01:m.t-.02);
    return off(w,h,r?{...r.box}:{yaw:0,tilt:0,...PITCH},()=>{
      rp=r?{...r,i,u:clamp(z/(ms[i]-120),0,1)}:null;fit();let o=pitch()+(r?replayMarks():"");
      if(!r&&m)o+=`<g transform="translate(${w/2-72} ${h/2-170}) scale(9)">${glyph(m.k,COL[m.team])}</g>`+big(h/2+50,42,m.who)+big(h/2+94,25,under(m));
      if(!m)o+=big(h/2+45,130,goals(END).join(" : "));
      return sheet(w,h,132,head,o,sc)});
  };
  try{
    await getCrests();
    const x=c.getContext("2d"),mt=["video/mp4;codecs=avc1.4d0028","video/mp4","video/webm;codecs=vp9","video/webm"].find(m=>MediaRecorder.isTypeSupported(m)),parts=[],all=clips.reduce((a,q)=>a+q.all,0);
    const at=n=>{let i=0;while(i<clips.length-1&&n>=clips[i].all)n-=clips[i++].all;return draw(clips[i],n)};
    await paint(x,at(0));
    const rec=new MediaRecorder(c.captureStream(30),{mimeType:mt,videoBitsPerSecond:5e6}),over=new Promise(q=>rec.onstop=q);rec.ondataavailable=e=>e.data.size&&parts.push(e.data);rec.start(500);
    const t0=performance.now();let n=0;while((n=performance.now()-t0)<all){await paint(x,at(n));say(b,T().busy(Math.min(99,Math.round(n/all*100))));await new Promise(q=>setTimeout(q,12))}
    rec.stop();await over;const f=new Blob(parts,{type:mt.split(";")[0]}),ext=mt.includes("mp4")?"mp4":"webm";save(story?`${slug(NM.home)}-${slug(NM.away)}-story.${ext}`:`${first.s.goal?"goal":"shot"}-${slug(sur(first.s.player))}-${Math.floor(first.s.t)}.${ext}`,f);say(b,T().saved,sty?"vsav":"video");
  }catch(e){say(b,T().fail,sty?"vsav":"video")}
  busy=null;b.disabled=false;
};
$("spd").querySelectorAll("button").forEach(b=>b.onclick=()=>{st.sp=+b.dataset.x;$("spd").querySelectorAll("button").forEach(c=>c.setAttribute("aria-pressed",c===b))});
$("shr").onclick=async()=>{
  const u=new URL(location.href),q=u.searchParams;u.hash="";q.set("view","live");q.set("lv",st.v);if(st.a>0||st.b<END)q.set("lt",Math.round(st.a)+"-"+Math.round(st.b));else q.delete("lt");
  try{await navigator.clipboard.writeText(u.href);say($("shr"),T().copied,"share")}catch(e){say($("shr"),T().fail,"share")}
};

/* ---------- pointer on the pitch: nearest mark wins ---------- */
const tip=$("tip");function tipOff(){tip.classList.remove("on")}
const cellTip=(c,n)=>["home","away"].map(k=>`<b>${esc(NM[k])} ${Math.round(c[k]/n*100)}%</b><span>${T().cell(c[k],n)}</span>`).join("");
function find(e){
  const r=$("p").getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
  if(cells&&cam.tilt>.1){
    let b=null,m=30;cells.g.forEach((c,i)=>{const n=c.home+c.away;if(!n)return;const p=pr((i%cells.nx+.5)*L/cells.nx,(Math.floor(i/cells.nx)+.5)*W/cells.ny),d=Math.hypot(p[0]-x,p[1]-y);if(d<m){m=d;b={id:i,p:[[x,y]],tip:cellTip(c,n)}}});return near(b);
  }
  if(cells){
    const o=pr(0,0),q=pr(L,W),u=port?(y-o[1])/(q[1]-o[1]):(x-o[0])/(q[0]-o[0]),v=port?(x-o[0])/(q[0]-o[0]):(y-o[1])/(q[1]-o[1]);if(u<0||u>=1||v<0||v>=1)return null;
    const i=Math.floor(v*cells.ny)*cells.nx+Math.floor(u*cells.nx),c=cells.g[i],n=c.home+c.away;return near(n?{id:i,p:[[x,y]],tip:cellTip(c,n)}:null);
  }
  return near(null);
  function near(b){let m=1e9;for(const h of hits)for(const p of h.p){const d=Math.hypot(p[0]-x,p[1]-y);if(d<h.r&&d<m){m=d;b={...h,p:[p]}}}return b}
}
function over(e){
  if(rp||sty)return null;const h=find(e);$("p").style.cursor=h&&h.go?"pointer":"";hot(h?h.id:null);if(!h){tipOff();return null}
  tip.innerHTML=h.tip;tip.dir=lg==="he"?"rtl":"ltr";tip.classList.add("on");
  const w=tip.offsetWidth,q=tip.offsetHeight,p=h.p[0];tip.style.transform=`translate(${clamp(p[0]-w/2,6,VW-w-6)}px,${p[1]-q-26<4?Math.min(p[1]+26,VH-q-4):p[1]-q-26}px)`;return h;
}
let dn=null,moved=false;
$("p").onpointerdown=e=>{moved=false;if(st.d3&&!rp&&!sty&&st.v!=="players")dn={x:e.clientX,u:user}};
$("p").onpointermove=e=>{
  if(dn&&(e.buttons||e.pointerType!=="mouse")){const d=e.clientX-dn.x;if(Math.abs(d)>6||moved){if(!moved){moved=true;$("p").setPointerCapture(e.pointerId);tipOff();st.hot=null}user=clamp(dn.u-d*.005,-1.1,1.1);home();cam={...to};if(!looping)loop();return}}
  if(e.pointerType==="mouse")over(e);
};
$("p").onpointerup=$("p").onpointercancel=()=>dn=null;$("p").onpointerleave=e=>{if(e.pointerType==="mouse"){hot(null);tipOff()}};
let tap=null;$("p").onclick=e=>{if(rp||sty||moved)return;const h=find(e);if(h&&h.go&&(e.pointerType==="mouse"||tap===h.id)){tap=null;h.go()}else{over(e);tap=h?h.id:null}};

/* ---------- set up ---------- */
function words(){
  const t=T();host.dir=lg==="he"?"rtl":"ltr";host.lang=lg;
  $("nav").innerHTML=VIEWS.filter(v=>v!=="defence"||DF.length).map(v=>`<button type="button" data-v="${v}">${t.views[v]}</button>`).join("");$("nav").querySelectorAll("button").forEach(b=>b.onclick=()=>go(b.dataset.v));
  $("side").setAttribute("aria-label",t.team);$("side").innerHTML=["both","home","away"].map(s=>`<button type="button" data-s="${s}" style="--c:${COL[s]||AC}">${esc(t[s])}</button>`).join("");$("side").querySelectorAll("button").forEach(b=>b.onclick=()=>{if(TWO.includes(st.v)){st.tw[st.v]=b.dataset.s;if(st.who&&!two(LU[st.who].s))st.who=""}else{st.side=b.dataset.s;st.who=""}st.hot=null;tipOff();render()});
  $("pres").innerHTML=[["full",0,END],["p1",0,46],["p2",46,END],["l15",END-15,END],...(END>105?[["et",90,END]]:[])].map(q=>`<button type="button" class="pre" data-a="${q[1]}" data-b="${q[2]}">${t[q[0]]}</button>`).join("");$("pres").querySelectorAll("button").forEach(b=>b.onclick=()=>{stop();st.win=false;$("win").setAttribute("aria-pressed",false);range(+b.dataset.a,+b.dataset.b)});$("pres").insertAdjacentHTML("beforeend",`<button type="button" class="pre" data-e="win" aria-pressed="${!!st.win}">${t.win15}</button>`);$("win").onclick=()=>{stop();st.win=!st.win;$("win").setAttribute("aria-pressed",st.win);const e=st.b;range(st.win?Math.max(0,e-15):0,st.win?e:END)};
  for(const k of["prev","next","exit"])$(k).textContent=t[k];$("img").textContent=t.image;if(!busy)$("vid").textContent=sty?t.vsav:t.video;$("shr").textContent=t.share;$("face").textContent=t.faces;$("over").textContent=t.over;$("d3").textContent=t.d3;$("numh").textContent=t.nums;$("spd").setAttribute("aria-label",t.speed);note(st.evd);$("story").innerHTML=ICON[sty?"pause":"play"]+esc(sty?t.sstop:t.story);playB();$("ts").textContent=t.ts;
  $("type").dataset.k="";$("type").setAttribute("aria-label",t.views.chances);$("who").setAttribute("aria-label",t.views.players);$("cmp").setAttribute("aria-label",t.cmp);$("cmp").dataset.k="";
  $("tls").innerHTML=t.tls.map((n,i)=>[n,["xg","wp","mo"][i]]).filter(q=>q[1]==="xg"||(q[1]==="wp"?opt.probs:X.mom.length)).map(([n,k])=>`<button type="button" data-t="${k}" aria-pressed="${st.tl===k}">${n}</button>`).join("");$("tls").querySelectorAll("button").forEach(b=>b.onclick=()=>{st.tl=b.dataset.t;$("tls").querySelectorAll("button").forEach(c=>c.setAttribute("aria-pressed",c===b));note();timeline();cursor()});
  $("tab").innerHTML=`<thead><tr>${t.th.map(h=>`<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${S.map(s=>`<tr><td class="num">${mi(s.t)}</td><td>${bd(s.player)}</td><td>${esc(t[s.team])}</td><td class="num">${s.xg.toFixed(2)}</td><td>${t[end(s)]}</td></tr>`).join("")}</tbody>`;
  if(sty)chapters();else if(rp)stepList();
}
function go(v){if(sty)enough();else if(rp)close();st.v=v;st.who="";st.hot=null;tipOff();home();render();loop()}
const redraw=()=>{lg=U.he()?"he":"en";look();heatKey="";tipOff();words();if(!TW)return;timeline();render()};
new MutationObserver(redraw).observe(ROOT,{attributes:true,attributeFilter:["data-site-style","data-site-lang"]});
function size(){
  const w=$("stage").clientWidth;if(!w||w===VW)return;port=innerWidth<=700;VW=w;VH=Math.round(port?w*1.42:w*.655);
  $("p").setAttribute("viewBox",`0 0 ${VW} ${VH}`);$("p").style.height=VH+"px";if(!rp){home();cam={...to}}timeline();render();
}
host.addEventListener("keydown",e=>{if(e.key==="Escape")sty?enough():rp&&close(true)});
/* a shared link opens on its question and minutes: ?lv=passes&lt=15-60 */
{const q=new URLSearchParams(location.search),v=q.get("lv"),m=/^(\d+)-(\d+)$/.exec(q.get("lt")||"");if(VIEWS.includes(v))st.v=v;if(m&&+m[2]-m[1]>=GAP&&+m[2]<=END){st.a=+m[1];st.b=+m[2]}}
gather();words();new ResizeObserver(size).observe($("stage"));
opt.chain(c=>{CN=c.n||[];(c.s||[]).forEach(q=>{if(S[q.j]&&q.a&&q.a.length)S[q.j].c=q});if(TW&&!rp)render()});
opt.extra(x=>{Object.assign(X,x);gather();
  /* a player who was sent off played until then */
  EV.forEach(e=>{const p=LU[e.a];if((e.k==="r"||e.k==="yy")&&p&&p.mins){p.off=e.t;p.mins=Math.max(1,Math.min(p.mins,Math.round(e.t-(p.on||0))));LN[p.s].find(z=>z.name===e.a).mins=p.mins}});
  DF=(x.df||[]).map(d=>{const s=d[0]?"away":"home";return{s,x:wx(s,d[1]),y:wy(s,d[2]),own:d[1]*1.05,pl:d[3],t:d[4],sub:d[5],ok:!!d[6],hi:!!d[7],shot:d[8]}});words();if(TW){timeline();render()}});
return{open(){size()},close(){stop();tipOff();if(sty)enough();else if(rp)close()}};
};
