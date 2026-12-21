"""The two share pictures: assets/social-preview.png (1280x640, the GitHub repository) and assets/og.png
(1200x630, the card WhatsApp / Telegram / X show under a link to the site; make_pages.py points every page at it).
Both show the season's goals from every live
competition on one pitch, each a line from where it was struck to where it crossed the goal line.
Own goals are left out (they are not shots). Run by hand when they should be redrawn, then upload the first in the
repository's Settings, General, Social preview (GitHub has no other way). Needs playwright and the web fonts.

    py tools/make_social.py [season start, default 2026-07-10]
"""
import glob
import json
import os
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

import pack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
# file, viewport, scale (1280x672 at 0.9375 = 1200x630), text
PICTURES = [
    ("social-preview.png", (1280, 640), 1, "{n} goals from 2026/27, six competitions,<br>each drawn from where it was struck."),
    ("og.png", (1280, 672), 0.9375, "Six competitions, match by match:<br>xG, shot maps, odds and every player."),
]


def live():
    for p in sorted(glob.glob(os.path.join(ROOT, "leagues", "*", "league.json"))):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        if lg.get("status") != "planned" and not lg.get("hidden"):
            yield os.path.basename(os.path.dirname(p))


def goals(since):
    """[x, y, goal-mouth y, goal-mouth z, xG] of every goal since that date."""
    out = []
    for key in live():
        for p in glob.glob(os.path.join(ROOT, key, "matches_detail", "*.js")):
            with open(p, encoding="utf-8") as fh:
                head = fh.read(1500)
            i = head.find('"date":"')
            if i < 0 or head[i + 8:i + 18] < since:
                continue
            out += [[s["x"], s["y"], s["gy"], s["gz"], s["xg"]] for s in pack.read_detail(p)["shots"] if s["goal"]]
    return out


HTML = r'''<!doctype html><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,700;1,800&family=Barlow:wght@500;600&display=block" rel="stylesheet">
<style>*{margin:0;box-sizing:border-box}body{width:1280px;height:100vh;position:relative;overflow:hidden;background:#0c0d10;color:#eceef1}
canvas{position:absolute;left:0;top:0;width:1280px;height:672px}
h1{position:absolute;left:58px;top:36px;font:italic 800 184px/.86 "Barlow Condensed";letter-spacing:-.015em}h1 i{color:#d7ff3a}
p{position:absolute;left:66px;top:214px;font:600 32px/1.28 Barlow;color:#eceef1}
</style><canvas id="c" width="2560" height="1344"></canvas><h1>R<i>SOCCER</i></h1><p id="p"></p>
<script>
window.draw=async(G,text)=>{await document.fonts.ready;
const X=document.getElementById("c").getContext("2d");X.scale(2,2);
// metres: u = distance from the goal line, v = across (0 = centre), z = height. The camera stands behind the shooters.
const cam={u:44,v:0,z:19},look={u:0,v:0,z:1.2},F=1560,CX=905,CY=312;
const n=a=>{const l=Math.hypot(...a);return a.map(x=>x/l)},cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dt=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const f=n([look.u-cam.u,look.v-cam.v,look.z-cam.z]),r=n(cr([0,0,1],f)),up=cr(f,r);
const P=(u,v,z=0)=>{const d=[u-cam.u,v-cam.v,z-cam.z],k=dt(d,f);return k<.6?null:[CX+F*dt(d,r)/k,CY-F*dt(d,up)/k,k]};
const path=(pts,close)=>{X.beginPath();let on=0;pts.forEach(q=>{const s=P(...q);if(!s){on=0;return}on?X.lineTo(s[0],s[1]):X.moveTo(s[0],s[1]);on=1});if(close)X.closePath()};
const seg=(a,b,m=40)=>Array.from({length:m+1},(_,i)=>a.map((x,j)=>x+(b[j]-x)*i/m));
for(let i=-2;i<9;i++){path([...seg([i*5.5,-60,0],[i*5.5,60,0]),...seg([i*5.5+5.5,60,0],[i*5.5+5.5,-60,0])],1);X.fillStyle=i<0?"#0f1311":i%2?"#12251a":"#15301f";X.fill()}
X.strokeStyle="rgba(236,238,241,.42)";X.lineWidth=2;
[[[0,-34],[0,34]],[[0,-20.16],[16.5,-20.16]],[[16.5,-20.16],[16.5,20.16]],[[16.5,20.16],[0,20.16]],[[0,-9.16],[5.5,-9.16]],[[5.5,-9.16],[5.5,9.16]],[[5.5,9.16],[0,9.16]],[[0,-34],[60,-34]],[[0,34],[60,34]]].forEach(([a,b])=>{path(seg([...a,0],[...b,0]));X.stroke()});
path(Array.from({length:41},(_,i)=>{const a=-.9273+1.8546*i/40;return[11+9.15*Math.cos(a),9.15*Math.sin(a),0]}).filter(q=>q[0]>=16.5));X.stroke();
// fade to the ground colour at the far side
let g=X.createLinearGradient(0,0,0,640);g.addColorStop(0,"#0c0d10");g.addColorStop(.3,"rgba(12,13,16,.8)");g.addColorStop(.55,"rgba(12,13,16,0)");X.fillStyle=g;X.fillRect(0,0,1280,672);
// net
X.strokeStyle="rgba(236,238,241,.2)";X.lineWidth=1;for(let i=0;i<=18;i++){const v=-3.66+7.32*i/18;path([[0,v,2.44],[-1,v,2.44],[-2,v,0]]);X.stroke()}for(let i=0;i<=6;i++){const z=2.44*i/6,u=-2+i/6;path([[0,-3.66,z],[u,-3.66,z],[u,3.66,z],[0,3.66,z]]);X.stroke()}
// goals
X.globalCompositeOperation="lighter";
const Q=G.filter(s=>s[2]!=null).map(s=>{const u=(100-s[0])*1.05,v=(s[1]-50)*.68,w=(s[2]-50)*.7625,z=s[3]*2.44/38;return{u,v,w:Math.max(-3.6,Math.min(3.6,w)),z:Math.max(.05,Math.min(2.4,z)),xg:s[4],d:Math.hypot(u,v-w)}}).sort((a,b)=>a.d-b.d);
Q.forEach(q=>{const h=Math.min(1.3,q.d*.05),pts=Array.from({length:25},(_,i)=>{const t=i/24;return[q.u*(1-t),q.v+(q.w-q.v)*t,q.z*t+4*h*t*(1-t)]});const s=P(q.u,q.v),e=P(0,q.w,q.z);if(!s)return;
 const L=X.createLinearGradient(s[0],s[1],e[0],e[1]);L.addColorStop(0,"rgba(215,255,58,.05)");L.addColorStop(1,`rgba(215,255,58,${q.d>16?.3:.085})`);X.strokeStyle=L;X.lineWidth=q.d>16?1.3:.9;path(pts);X.stroke()});
X.globalCompositeOperation="source-over";
Q.forEach(q=>{const s=P(q.u,q.v);if(!s)return;const R=Math.max(1.2,Math.sqrt(q.xg)*150/s[2]);X.beginPath();X.ellipse(s[0],s[1],R,R*.5,0,0,7);X.fillStyle="rgba(215,255,58,.4)";X.fill()});
Q.forEach(q=>{const s=P(0,q.w,q.z);X.beginPath();X.arc(s[0],s[1],1.7,0,7);X.fillStyle="rgba(243,255,196,.6)";X.fill()});
X.strokeStyle="#fff";X.lineWidth=6;X.lineJoin="round";path([[0,-3.66,0],[0,-3.66,2.44],[0,3.66,2.44],[0,3.66,0]]);X.stroke();
document.getElementById("p").innerHTML=text;
};</script>
'''


def main():
    G = goals(sys.argv[1] if len(sys.argv) > 1 else "2026-07-10")
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, (w, h), scale, text in PICTURES:
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
            pg.set_content(HTML, wait_until="networkidle")
            pg.evaluate("([G, t]) => draw(G, t)", [G, text.format(n=f"{len(G):,}")])
            out = os.path.join(OUT, name)
            pg.screenshot(path=out)
            if name == "og.png":           # WhatsApp skips a heavy picture: 256 colours, about a third of the size
                Image.open(out).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(out, optimize=True)
            print(f"{len(G)} goals -> {name} {Image.open(out).size}, {os.path.getsize(out) // 1024} KB")
        b.close()


if __name__ == "__main__":
    main()
