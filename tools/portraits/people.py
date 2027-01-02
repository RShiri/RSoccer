from face import *
def ob(R):
  x,y=R.uniform(95,300),R.uniform(66,200);px,py=232,70
  a=math.atan2(y+30-py,(x-px)*1.5);return x-math.cos(a)*20,y-math.sin(a)*20,a
def up(R):
  x,y=R.uniform(105,300),R.uniform(95,180);return x,y,-1.57+(x-215)*.007
def tz(R):
  x,y=R.uniform(110,310),R.uniform(66,160);return x,y,2.75-(x-200)*.004+(y-110)*-.004
P={}
P['odegaard']=dict(skin='#efb594',hair='#c9974b',eye='#5b7f93',brow='#8a6230',bw=8,w=82,jaw=58,chin=392,shirt='#d01a2b',trim='#fff',flow=ob,nhair=70,
 hairpath='M110,228 C98,190 96,150 112,122 C120,92 150,66 186,68 C210,54 262,62 280,92 C304,112 306,160 296,232 C290,214 288,200 284,186 C276,196 268,200 262,212 C262,186 250,160 228,132 C214,150 190,168 168,176 C178,164 182,158 184,150 C160,166 138,180 124,186 C116,198 112,212 110,228 Z')
P['rice']=dict(skin='#f0bba0',hair='#3b2a22',eye='#5d7684',bw=12,w=82,jaw=66,chin=396,shirt='#d01a2b',trim='#fff',flow=up,sides=.35,beard='stub',bcol='#4a3022',bden=.95,nhair=70,
 hairpath='M116,176 C104,150 104,116 120,98 C124,80 146,76 154,68 C166,54 190,62 204,52 C222,46 240,60 254,62 C274,66 288,84 290,104 C300,126 296,152 284,176 C282,160 276,148 266,142 C240,150 226,142 204,146 C180,150 156,142 136,146 C126,152 120,162 116,176 Z')
P['lewis-potter']=dict(skin='#eeb698',hair='#a97f4c',eye='#6a8496',brow='#7d5a33',bw=10,w=80,jaw=62,chin=394,shirt='#d8232f',trim='#fff',flow=tz,sides=.45,beard='stub',bcol='#8f6436',bden=.55,nhair=80,
 hairpath='M114,178 C96,168 92,150 104,138 C88,128 100,104 118,106 C116,84 144,84 152,74 C168,58 186,70 200,60 C222,54 236,66 250,68 C276,72 290,92 290,112 C300,134 294,156 284,176 C280,162 276,152 266,146 C254,160 240,154 230,148 C222,164 200,162 192,152 C182,170 160,170 152,158 C142,176 124,178 114,178 Z')
P['thiago']=dict(skin='#7a4a33',hair=None,hairpath=None,flow=None,eye='#3a2114',brow='#1d1310',bw=11,w=86,jaw=72,chin=394,shirt='#d8232f',trim='#fff',beard='full',bcol='#231814',nose=1.25,lip='#8c4a42')
BA=dict(shirt='#1b4fa8',stripes='#a3123f',trim='#f2c230')
def fwd(R):
  x,y=R.uniform(108,292),R.uniform(75,170);return x,y-25,1.57+(x-200)*-.002+.18
def locs():
  o=''
  for i,(x,y,X,Y) in enumerate([(122,118,84,330),(126,150,100,366),(134,170,116,392),(278,118,316,330),(274,150,300,366),(266,170,284,392)]):
    s=1 if X>200 else -1;d=f'M{x},{y} C{x+s*26},{y+30} {X+s*4},{Y-110} {X},{Y}'
    o+=f'<path d="{d}" stroke="{INK}" stroke-width="23"/><path d="{d}" stroke="#33231c" stroke-width="13"/><path d="{d}" stroke="#5b4133" stroke-width="13" stroke-dasharray="3 12" stroke-linecap="butt"/>'
  return o
P['joan-garcia']=dict(skin='#e9b592',hair='#2c211c',bw=12,w=84,jaw=66,chin=396,shirt='#178f6a',trim='#0d5a43',flow=up,sides=.3,beard='stub',bcol='#33241c',bden=.72,nhair=110,hairpath=cap(82,88,146,184,8))
P['kounde']=dict(skin='#a86f4a',hair='#33231c',eye='#3a2114',bw=10,w=82,jaw=60,chin=394,flow=up,nose=1.15,lips=1.25,lip='#a0584e',goat=('#2a1a13',.62),behind=locs(),hairpath=cap(83,84,140,190),tex=rows(8,76,140,34,70,13),**BA)
P['cubarsi']=dict(skin='#e6b08a',hair='#33241b',bw=14,w=83,jaw=66,chin=392,flow=fwd,young=1,sides=.4,nhair=80,hairpath='M114,182 C106,160 104,120 122,102 C134,78 166,70 196,70 C236,66 272,82 282,106 C296,124 294,160 286,182 C284,172 282,166 276,162 L268,172 L258,158 L246,174 L234,160 L220,175 L206,161 L192,175 L178,161 L164,174 L152,160 L142,172 L132,160 C122,166 118,172 114,182 Z',**BA)
P['eric-garcia']=dict(skin='#ecb793',hair='#3a2920',bw=12,w=82,jaw=64,chin=396,flow=up,sides=.35,beard='stub',bcol='#4a3226',bden=.95,smile=1,nhair=80,hairpath='M116,176 C106,150 106,122 120,106 C130,84 156,78 168,76 C184,66 204,74 216,68 C240,66 262,76 274,92 C292,106 294,150 284,176 C282,162 278,154 268,148 C250,140 232,146 214,142 C190,138 160,142 134,148 C124,154 120,164 116,176 Z',**BA)
P['espart']=dict(skin='#dca57c',hair='#1d1615',bw=15,w=82,jaw=62,chin=390,flow=up,young=1,sides=.35,hairpath=curly(82,62,148,178,15,11,4,8,5),tex=curltex(3,(95,50,305,180),90,15,6),hi='#4d4040',**BA)
P['rodri']=dict(skin='#d9a078',hair='#1f1815',bw=13,w=80,jaw=64,chin=402,flow=up,sides=.2,beard='stub',bcol='#2a1d17',bden=.95,nhair=80,hairpath='M118,178 C108,150 108,118 124,102 C138,80 170,74 200,74 C232,72 264,82 276,102 C292,118 292,150 282,178 C280,160 278,150 268,142 C246,134 226,140 200,138 C176,140 152,134 132,142 C122,150 120,160 118,178 Z',**BA)
P['pedri']=dict(skin='#e0a982',hair='#241b18',bw=14,w=79,jaw=58,chin=392,flow=fwd,young=1,sides=.45,nhair=80,goat=('#3a2a22',.16),hairpath='M120,176 C108,152 108,118 124,102 C132,82 160,70 182,74 C206,60 246,68 262,84 C286,92 294,130 282,176 C280,164 278,156 270,150 C262,160 252,162 244,152 C236,172 218,174 210,156 C200,178 180,176 176,158 C164,174 148,170 146,154 C132,158 124,164 120,176 Z',**BA)
P['yamal']=dict(skin='#a9714c',hair='#4a3220',hi='#e6c070',eye='#3a2114',bw=11,w=80,jaw=58,chin=388,flow=up,young=1,nose=1.15,lips=1.35,lip='#a95f56',sides=.3,hairpath=curly(80,40,142,182,17,12,7,16,5),tex=curltex(5,(85,25,315,180),150,14,7,'#e6c070'),extra='<path d="M119,168 C150,146 250,146 281,168" stroke="#17110e" stroke-width="13"/><path d="M119,168 C150,146 250,146 281,168" stroke="#fff" stroke-width="6.5"/>',**BA)
P['fermin']=dict(skin='#ebb58f',hair='#7a5433',bw=13,brow='#4a301c',w=81,jaw=61,chin=390,flow=up,young=1,sides=.4,hairpath=curly(80,72,148,176,12,12,9,4,6),tex=curltex(8,(95,55,305,180),100,13,6),hi='#b98a55',**BA)
P['gordon']=dict(skin='#f4c3a8',hair='#9a5f35',eye='#5b84a0',brow='#7a4a28',bw=9,w=79,jaw=58,chin=392,young=1,flow=tz,nhair=70,hairpath='M114,206 C102,186 96,160 106,140 C96,120 112,98 130,98 C134,76 166,66 184,76 C204,56 240,64 250,80 C276,78 296,104 288,124 C304,140 300,180 288,208 C286,190 284,178 278,170 C270,178 260,176 256,164 C246,178 228,174 222,158 C212,174 190,172 184,156 C174,176 152,176 148,160 C138,176 126,172 122,176 C118,186 116,196 114,206 Z',**BA)
P['raphinha']=dict(skin='#c08a60',hair='#231915',eye='#4a2c18',bw=10,w=80,jaw=58,chin=398,flow=up,nose=1.05,lips=1.1,lip='#a8625a',sides=.5,goat=('#1f1511',.85,1),hairpath=cap(80,88,140,176),tex=rows(7,70,140,30,76,12),**BA)
XI=['joan-garcia','kounde','cubarsi','eric-garcia','espart','rodri','pedri','yamal','fermin','gordon','raphinha']
if __name__=='__main__':
  import sys
  for k,v in P.items():
    r=dict(v);r['hair']=r['hair'] or '#1d1310';open(k+'.svg','w').write(svg(portrait(k,**r)))
