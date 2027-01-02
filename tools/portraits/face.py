"""Cartoon portraits in the style of Ram's avatar: bold ink outline, flat colour, cel shading, hair strands. Drawn from scratch, frontal."""
import random,math
INK='#17110e'
BODY='M18,500 C22,452 62,432 138,414 C160,462 240,462 262,414 C338,432 378,452 382,500 Z'
def mix(a,b,t):
  A=[int(a[i:i+2],16) for i in(1,3,5)];B=[int(b[i:i+2],16) for i in(1,3,5)];return '#%02x%02x%02x'%tuple(round(x+(y-x)*t) for x,y in zip(A,B))
def face(w,jaw,chin):
  l,r=200-w,200+w;jl,jr=200-jaw,200+jaw
  return f'M{l},205 C{l-2},95 {r+2},95 {r},205 C{r+1},250 {r-3},285 {jr+6},{chin-62} C{jr-8},{chin-26} {200+34},{chin} 200,{chin} C{200-34},{chin} {jl+8},{chin-26} {jl-6},{chin-62} C{l+3},285 {l-1},250 {l},205 Z'
def strands(seed,pts,n,col,w,ln,ang,jit=.12,curl=.18):
  R=random.Random(seed);o=''
  for _ in range(n):
    x,y,a=pts(R);a+=R.uniform(-jit,jit);L=ln*R.uniform(.6,1.25);c=R.uniform(-curl,curl)
    x2,y2=x+math.cos(a)*L,y+math.sin(a)*L;mx,my=(x+x2)/2-math.sin(a)*L*c,(y+y2)/2+math.cos(a)*L*c;h=w*R.uniform(.5,.9);nx,ny=-math.sin(a)*h,math.cos(a)*h
    o+=f'<path d="M{x:.1f},{y:.1f} Q{mx+nx:.1f},{my+ny:.1f} {x2:.1f},{y2:.1f} Q{mx-nx:.1f},{my-ny:.1f} {x:.1f},{y:.1f} Z" fill="{col}"/>'
  return o
def portrait(id,skin,hair,hairpath,flow,beard=None,bcol=None,bden=1,eye='#5a3a1e',brow=None,bw=11,w=86,jaw=66,chin=392,shirt='#c8102e',trim='#fff',hi=None,nose=1,eyes=1,mous=True,ear=1,sides=None,nhair=60,brow_y=0,smile=0,lip=None,lips=1,young=0,tex=None,behind='',extra='',goat=None,stripes=None):
  sh=mix(skin,'#4a1408',.27);dk=mix(skin,'#3a0f05',.5);lt=mix(skin,'#ffffff',.22);hd=mix(hair,'#1a0d00',.5) if hair else INK;hl=hi or (mix(hair,'#ffffff',.22) if hair else INK);brow=brow or hd;bcol=bcol or hair
  F=face(w,jaw,chin);l,r=200-w,200+w;o=f'<defs><clipPath id="f{id}"><path d="{F}"/></clipPath>'
  if hairpath:o+=f'<clipPath id="h{id}"><path d="{hairpath}"/></clipPath>'
  B=''
  if beard:
    c=chin
    if beard=='full':B=f'M{l+1},248 C{l+10},262 {l+14},285 {l+22},300 C{l+40},304 166,300 200,304 C234,300 {r-40},304 {r-22},300 C{r-14},285 {r-10},262 {r-1},248 C{r+4},290 {r-2},330 {r-16},{c-34} C{r-32},{c+6} 228,{c+22} 200,{c+22} C172,{c+22} {l+32},{c+6} {l+16},{c-34} C{l+2},330 {l-4},290 {l+1},248 Z'
    else:B=f'M{l+1},252 C{l+8},275 {l+14},305 {l+24},320 C{l+40},326 164,306 200,308 C236,306 {r-40},326 {r-24},320 C{r-14},305 {r-8},275 {r-1},252 C{r+1},285 {r-4},310 {200+jaw+8},{c-58} C{200+jaw-6},{c-22} 234,{c+3} 200,{c+3} C166,{c+3} {200-jaw+6},{c-22} {200-jaw-8},{c-58} C{l+4},310 {l-1},285 {l+1},252 Z'
    o+=f'<clipPath id="b{id}"><path d="{B}"/></clipPath>'
  o+='</defs><g fill="none" stroke-linecap="round" stroke-linejoin="round">'
  o+=behind
  # neck + shirt
  o+=f'<path d="M{200-58},340 L{200-62},430 C170,470 230,470 {200+62},430 L{200+58},340 Z" fill="{sh}" stroke="{INK}" stroke-width="7"/><path d="M{200-58},352 C170,{chin+34} 230,{chin+34} {200+58},352 L{200+60},405 C230,{chin+44} 170,{chin+44} {200-60},405 Z" fill="{dk}"/>'
  o+=f'<path d="M18,500 C22,452 62,432 {200-62},414 C160,462 240,462 {200+62},414 C338,432 378,452 382,500 Z" fill="{shirt}"/>'+(f'<clipPath id="s{id}"><path d="{BODY}"/></clipPath><g clip-path="url(#s{id})">'+''.join(f'<rect x="{x}" y="400" width="34" height="110" fill="{stripes}"/>' for x in range(13,400,68))+'</g>' if stripes else '')+f'<path d="{BODY}" stroke="{INK}" stroke-width="7"/><path opacity=".45" d="M290,426 C330,440 372,452 378,500 L318,500 C316,470 306,446 290,426 Z" fill="#000"/><path d="M{200-64},413 C158,466 242,466 {200+64},413" stroke="{INK}" stroke-width="24"/><path d="M{200-64},413 C158,466 242,466 {200+64},413" stroke="{trim}" stroke-width="13"/>'
  # ears
  for s in(-1,1):
    x=200+s*(w+2);o+=f'<path d="M{x},222 C{x+s*26},204 {x+s*28},246 {x+s*17},268 C{x+s*11},286 {x+s*3},284 {x-s*2},276 Z" fill="{skin if s<0 else sh}" stroke="{INK}" stroke-width="6"/><path d="M{x+s*5},232 C{x+s*17},226 {x+s*16},246 {x+s*8},262" stroke="{dk}" stroke-width="4"/>'
  if sides:o+=''
  o+=f'<path d="{F}" fill="{skin}"/><g clip-path="url(#f{id})">'
  o+=f'<path d="M{r+10},100 L{r-34},130 C{r-16},190 {r-30},230 {r-20},262 C{r-22},310 {r-50},350 222,{chin+8} L{r+20},{chin+8} Z" fill="{sh}"/><path d="M128,150 C150,128 190,128 210,140 C190,150 150,160 134,182 Z" fill="{lt}" opacity=".55"/>'
  if not young:o+=f'<path d="M{l+22},276 C{l+30},292 {l+40},298 {l+48},300" stroke="{sh}" stroke-width="5"/>'
  if sides:o+=f'<path d="M{l-6},120 L{l+26},128 C{l+16},160 {l+14},190 {l+15},222 L{l+6},262 L{l-6},262 Z M{r+6},120 L{r-26},128 C{r-16},160 {r-14},190 {r-15},222 L{r-6},262 L{r+6},262 Z" fill="{mix(hair,skin,sides)}"/>'+strands(id+'s',lambda R:(R.choice([l+R.uniform(0,15),r-R.uniform(0,15)]),R.uniform(130,240),1.57),60,mix(hd,skin,sides*.6),2.4,13,0)
  o+='</g>'
  if beard:
    if beard=='full':
      o+=f'<path d="{B}" fill="{bcol}" stroke="{INK}" stroke-width="6"/><g clip-path="url(#b{id})">'
      pt=lambda R:(lambda x,y:(x,y,1.57+(200-x)*.006))(R.uniform(l,r),R.uniform(255,chin+14))
      o+=strands(id+'1',pt,150,mix(bcol,'#000000',.5),4,20,0)+strands(id+'2',pt,90,mix(bcol,'#ffffff',.2),2.6,16,0)+'</g>'
    else:
      o+=f'<path d="{B}" fill="{mix(skin,bcol,.42*bden)}"/><g clip-path="url(#b{id})">'
      pt=lambda R:(lambda x,y:(x,y,1.57+(200-x)*.006))(R.uniform(l,r),R.uniform(255,chin))
      o+=strands(id+'1',pt,int(260*bden),mix(bcol,skin,.15),2.2,8,0)+'</g>'
  o+=f'<path d="{F}" stroke="{INK}" stroke-width="7"/>' if beard!='full' else f'<path d="M{l},252 L{l},205 M{r},252 L{r},205" stroke="{INK}" stroke-width="7"/>'
  # moustache
  if beard and mous:
    o+=f'<path d="M200,303 C184,296 160,304 148,328 C164,322 182,318 200,318 C218,318 236,322 252,328 C240,304 216,296 200,303 Z" fill="{bcol if beard=="full" else mix(skin,bcol,min(1,.62*bden))}" {"stroke=%r stroke-width=%r"%(INK,"4") if beard=="full" else ""}/>'
  if goat:
    gc=mix(skin,goat[0],goat[1]);o+=f'<path d="M200,305 C184,300 164,308 152,326 C150,334 151,342 154,350 L161,350 C160,342 160,336 162,331 C176,321 190,317 200,317 C210,317 224,321 238,331 C240,336 240,342 239,350 L246,350 C249,342 250,334 248,326 C236,308 216,300 200,305 Z" fill="{gc}"/><path d="M170,372 C180,362 190,360 200,360 C210,360 220,362 230,372 C228,{chin-6} 214,{chin+1} 200,{chin+1} C186,{chin+1} 172,{chin-6} 170,372 Z" fill="{gc}"/>'+(f'<path d="M154,346 C158,362 164,370 172,378 L176,370 C168,362 164,354 161,346 Z M246,346 C242,362 236,370 228,378 L224,370 C232,362 236,354 239,346 Z" fill="{gc}"/>' if len(goat)>2 else '')
  # mouth
  lp=lip or mix(skin,'#b0302e',.4);m=smile*7
  o+=f'<path d="M164,{334-m} C180,{334-7*lips} 192,{334-9*lips} 200,{334-5*lips} C208,{334-9*lips} 220,{334-7*lips} 236,{334-m} C222,{345+7*lips} 178,{345+7*lips} 164,{334-m} Z" fill="{lp}" stroke="{INK}" stroke-width="4"/><path d="M160,{334-m} C180,{338} 220,{338} 240,{334-m}" stroke="{INK}" stroke-width="5"/><path d="M184,363 C194,367 206,367 216,363" stroke="{dk}" stroke-width="4"/>'
  # nose
  nw=22*nose;o+=f'<path d="M212,228 C216,250 218,262 {200+nw+2},282 C{200+nw+4},294 {200+nw-8},296 {200+nw-12},292 C208,300 192,300 {200-nw+12},292 L200,286 Z" fill="{sh}"/><path d="M{200-nw},276 C{200-nw-6},292 {200-nw+6},298 {200-nw+12},291 C192,301 208,301 {200+nw-12},291 C{200+nw-6},298 {200+nw+6},292 {200+nw},276 M189,246 C187,256 184,264 {200-nw+3},271" stroke="{INK}" stroke-width="4.5"/>'
  # eyes
  for s in(-1,1):
    c=200+s*41;a,b=c-s*21,c+s*23;h=12*eyes
    o+=f'<path d="M{a},240 C{c-s*8},{236-h} {c+s*12},{236-h} {b},236 C{c+s*10},{246+h*.45} {c-s*10},{247+h*.45} {a},240 Z" fill="#fff"/><clipPath id="e{id}{s}"><path d="M{a},240 C{c-s*8},{236-h} {c+s*12},{236-h} {b},236 C{c+s*10},{246+h*.45} {c-s*10},{247+h*.45} {a},240 Z"/></clipPath><g clip-path="url(#e{id}{s})"><circle cx="{c+1}" cy="237" r="10.5" fill="{eye}" stroke="{INK}" stroke-width="3"/><circle cx="{c+1}" cy="237" r="4.5" fill="{INK}"/><circle cx="{c-3}" cy="233" r="3" fill="#fff"/></g><path d="M{a},240 C{c-s*8},{236-h} {c+s*12},{236-h} {b},236" stroke="{INK}" stroke-width="6.5"/><path d="M{a+s*5},243 C{c-s*6},{249+h*.35} {c+s*8},{248+h*.35} {b-s*2},239" stroke="{INK}" stroke-width="2.6"/><path d="M{a+s*4},{225-h*.3} C{c-s*4},{219-h*.4} {c+s*10},{219-h*.4} {b-s*2},{225-h*.3}" stroke="{dk}" stroke-width="3"/><path d="M{a+s*4},256 C{c},262 {c+s*8},261 {b-s*6},254" stroke="{sh}" stroke-width="4"/>'
    y=213+brow_y;o+=f'<path d="M{a-s*3},{y-2} C{c-s*6},{y-8} {c+s*14},{y-11} {b+s*9},{y+5} C{c+s*14},{y-10+bw*.75} {c-s*4},{y-7+bw} {a-s*2},{y-2+bw} Z" fill="{brow}" stroke="{INK}" stroke-width="2.5"/>'
  # hair
  if hairpath:
    o+=f'<path d="{hairpath}" fill="{hair}"/><g clip-path="url(#h{id})">'+(tex(hair,hd,hl) if tex else strands(id+'a',flow,nhair,hd,7,62,0)+strands(id+'b',flow,int(nhair*.55),hl,5,50,0))+f'</g><path d="{hairpath}" stroke="{INK}" stroke-width="7"/>'
  return o+extra+'</g>'
def svg(body,bg='#1b2016'):return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 500" width="400" height="500"><rect width="400" height="500" fill="{bg}"/>{body}</svg>'

def scallop(pts,b):
  """closed outline through pts with outward bumps of depth b"""
  o=f'M{pts[0][0]:.1f},{pts[0][1]:.1f} ';n=len(pts)
  for i in range(n):
    x,y=pts[i];u,v=pts[(i+1)%n];dx,dy=u-x,v-y;L=math.hypot(dx,dy) or 1;k=b
    o+=f'C{x+dx*.1+dy/L*k:.1f},{y+dy*.1-dx/L*k:.1f} {u-dx*.1+dy/L*k:.1f},{v-dy*.1-dx/L*k:.1f} {u:.1f},{v:.1f} '
  return o+'Z'
def curly(w,top,hl,side,b=13,n=13,seed=1,out=12,lo=5):
  R=random.Random(seed);P=[];cy=side
  for i in range(n+1):
    a=math.pi-math.pi*i/n;P.append((200+(w+out)*math.cos(a)*(1+.03*R.uniform(-1,1)),cy-(cy-top)*abs(math.sin(a))**.8+R.uniform(-3,3)))
  P.append((200+w-8,hl+14))
  for i in range(1,lo):P.append((200+(w-12)*(1-2*i/lo),hl+R.uniform(-5,6)))
  P.append((200-w+8,hl+14));return scallop(P,b)
def curltex(seed,box,n,size=13,w=5,tip=None):
  def f(h,hd,hl):
    R=random.Random(seed);o='';hl=tip or hl
    for i in range(n):
      x,y=R.uniform(box[0],box[2]),R.uniform(box[1],box[3]);q=size*R.uniform(.6,1.15);a=R.uniform(0,6.28);c=hd if i%2==0 else hl
      p=lambda t,k:(x+math.cos(a+t)*q*k,y+math.sin(a+t)*q*k);A,B,C,D=p(0,1),p(1.5,1.35),p(2.9,1.2),p(4.2,.8)
      o+=f'<path d="M{A[0]:.1f},{A[1]:.1f} C{B[0]:.1f},{B[1]:.1f} {C[0]:.1f},{C[1]:.1f} {D[0]:.1f},{D[1]:.1f}" stroke="{c}" stroke-width="{w*R.uniform(.6,1):.1f}"/>'
    return o
  return f
def cap(w,top,hl,side=196,sq=0):
  l,r=200-w-3,200+w+3
  return f'M{l},{side} C{l-5},{top+50} {l+16-sq},{top} 200,{top} C{r-16+sq},{top} {r+5},{top+50} {r},{side} C{r-6},{side-14} {r-9},{hl+20} {r-20},{hl+6} C{r-44},{hl-5} {l+44},{hl-5} {l+20},{hl+6} C{l+9},{hl+20} {l+6},{side-14} {l},{side} Z'
def rows(n,hlx,hly,vx,vy,w,tick=9,light=None):
  def f(h,hd,hl):
    o=''
    for i in range(n):
      t=i/(n-1)*2-1;x=200+t*hlx;y=hly+abs(t)**2.2*34;X=200+t*vx;cx=200+t*hlx*1.12;cy=(y+vy)/2-8
      o+=f'<path d="M{x:.1f},{y+12:.1f} Q{cx:.1f},{cy:.1f} {X:.1f},{vy}" stroke="{INK}" stroke-width="{w+5}"/><path d="M{x:.1f},{y+12:.1f} Q{cx:.1f},{cy:.1f} {X:.1f},{vy}" stroke="{mix(h,"#ffffff",.13)}" stroke-width="{w}"/><path d="M{x:.1f},{y+12:.1f} Q{cx:.1f},{cy:.1f} {X:.1f},{vy}" stroke="{hd}" stroke-width="{w}" stroke-dasharray="3 {tick}" stroke-linecap="butt"/>'
    return o
  return f
