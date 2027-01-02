"""Predicted line-ups in the first illustration style. XI maps match -> [home keys, away keys] in matches.py order."""
from first import *
from face import *
messy='M114,180 C102,158 102,126 116,108 C114,88 138,84 148,74 C160,58 182,68 196,58 C214,50 232,64 248,64 C268,64 286,82 286,102 C300,120 298,156 286,180 C284,166 280,156 272,148 L262,154 L252,142 L238,150 L224,138 L208,148 L192,137 L176,148 L160,139 L146,151 L134,145 C122,154 117,166 114,180 Z'
fringe='M112,190 C102,160 102,116 122,98 C136,76 168,68 198,68 C238,66 272,82 284,108 C296,126 296,166 288,190 C286,180 283,174 278,170 L268,182 L256,168 L243,184 L230,169 L215,186 L200,170 L186,185 L172,169 L158,183 L145,168 L132,181 L122,171 C117,176 114,182 112,190 Z'
long='M108,214 C92,186 92,128 112,104 C126,72 166,58 202,60 C242,58 280,76 290,108 C306,134 306,184 292,214 C290,194 286,182 278,172 C266,182 252,178 244,160 C226,182 196,178 186,156 C170,178 144,182 134,168 C120,178 112,194 108,214 Z'
slick='M116,178 C104,152 104,118 122,100 C138,76 168,68 200,67 C234,67 264,80 280,102 C295,120 295,152 284,178 C281,162 276,152 266,145 C244,136 222,138 200,137 C178,138 156,136 134,146 C124,153 119,164 116,178 Z'
def q(skin,hair,path=quiff,**k):
  d=dict(skin=skin,hair=hair,hairpath=path,flow=up,nhair=80,sides=.35);d.update(k);return d
def cr(skin,hair,top=66,hl=146,b=12,n=14,seed=1,size=13,lo=6,w=82,hi=None,cnt=100,tw=5.5,**k):
  d=dict(skin=skin,hair=hair,hi=hi,flow=up,sides=.35,w=w,hairpath=curly(w,top,hl,178,b,n,seed,8,lo),tex=curltex(seed,(95,top-10,305,184),cnt,size,tw));d.update(k);return d
def bz(skin,hair,t=.62,top=96,hl=142,w=83,**k):
  "buzz cut"
  c=mix(skin,hair,t);d=dict(skin=skin,hair=c,hi=mix(c,'#ffffff',.06),hairpath=cap(w,top,hl,178,4),flow=up,nhair=0,sides=.3,w=w,brow=hair,bcol=hair);d.update(k);return d
def st(c,den=.9):return dict(beard='stub',bcol=c,bden=den)
P['roberto'].update(hair='#4b3a2b',hi='#dcc79a',beard='stub',bcol='#4a3526',bden=.7,hairpath=slick);P['roberto'].pop('goat',0)
P['javi']=q('#e3ab83','#2a1e19',messy,hi='#57463e',brow='#1a1310',bw=14,w=81,jaw=61,chin=396,goat=('#271c17',.62,1),**st('#271c17',.55),**ES)
GK=dict(shirt='#1f8a86',trim='#123f45')
P.update({
'fortuno':q('#eab491','#33251d',cap(83,84,146,184,8),bw=13,w=84,jaw=67,chin=394,**st('#3a2a20',.45),**GK),
'riedel':cr('#f0bd9f','#a8793f',70,148,10,15,11,11,6,hi='#dfb878',brow='#8a6334',eye='#6a8496',bw=9,jaw=64,chin=396,young=1,**ES),
'drkusic':dict(skin='#e8b08c',hair=None,hairpath=None,flow=None,brow='#33241c',bw=11,w=84,jaw=66,chin=398,goat=('#3a291f',.75,1),**ES),
'hartman':bz('#bd8358','#1d1512',.7,98,146,bw=11,jaw=66,chin=392,goat=('#17100d',.9,1),**{**st('#17100d',.75),**ES}),
'hilali':cr('#b87c53','#1a1210',62,150,13,13,17,14,6,hi='#4b3931',brow='#140e0b',bw=12,jaw=61,chin=394,nose=1.1,lips=1.15,goat=('#17100d',.6,1),**ES),
'lozano':q('#f0bb9a','#5b4230',messy,hi='#937052',brow='#4a3424',eye='#6f8a6e',bw=10,w=80,jaw=62,chin=400,**st('#5b4230',.3),**ES),
'zarate':q('#edb593','#3f2a1d',part,flow=pt,hi='#7b5a42',brow='#33211a',bw=13,w=82,jaw=65,chin=398,smile=.8,**st('#4a3222',.35),**ES),
'hinojo':q('#e2a981','#2a1c16',fringe,flow=fwd,hi='#5d463a',brow='#1f1511',bw=14,w=79,jaw=57,chin=390,young=1,**ES),
'zaragoza':q('#e9b38f','#5a3a26',cap(82,88,148,182,4),hi='#84593c',brow='#3d281b',bw=11,w=81,jaw=61,chin=396,goat=('#4a3020',.5),**st('#4a3020',.35),**ES)})
XI={'espanyol-barcelona':['fortuno riedel drkusic hartman hilali lozano zarate hinojo javi zaragoza roberto'.split(),'joan-garcia kounde cubarsi eric-garcia espart rodri pedri yamal fermin gordon raphinha'.split()]}
GF=dict(shirt='#22242a',trim='#e06a2b');GL=dict(shirt='#3fbf4f',trim='#1d6b2b')
P.update({
'de-gea':q('#efbd9d','#4a3526',cap(80,92,142,182,4),hi='#6b4f3b',bw=10,w=80,jaw=60,chin=404,eye='#6f7f70',beard='full',bcol='#6b4a30',**GF),
'dodo':cr('#a8714b','#b9a67c',72,146,11,14,61,11,6,hi='#efe3bd',brow='#1d1410',bw=11,jaw=62,chin=390,nose=1.15,lips=1.15,goat=('#1a120e',.6,1),**FI),
'dragusin':q('#efbb99','#3a281d',slick,hi='#6a4c38',bw=13,w=84,jaw=66,chin=398,beard='full',bcol='#4b3222',**FI),
'viery':cr('#b57e57','#1a1210',84,142,8,17,63,7,8,hi='#45342c',brow='#150f0c',bw=12,w=83,jaw=65,chin=392,nose=1.15,lips=1.15,goat=('#1a120e',.35),**FI),
'ndour':q('#8d5b3f','#1a1210',cap(82,82,140,178,4),tex=rows(8,74,140,32,76,12),brow='#140d0a',bw=10,jaw=61,chin=392,nose=1.2,lips=1.25,lip='#98574c',goat=('#140d0a',.6,1),**FI),
'fagioli':q('#eab591','#3a281e',part,flow=pt,hi='#6b4d3a',bw=12,w=80,jaw=61,chin=394,**st('#4a3224',.25),**FI),
'brescianini':q('#f4c6ab','#b06a35',messy,hi='#dc9a5c',brow='#8a5430',eye='#6f8ba0',bw=9,w=81,jaw=63,chin=400,**st('#a5633a',.7),**FI),
'atta':cr('#9a6444','#191110',64,148,14,13,67,14,6,hi='#4b3a32',brow='#140d0a',bw=12,jaw=61,chin=394,nose=1.2,lips=1.25,lip='#9d5b50',goat=('#140d0a',.6,1),**FI),
'njie':q('#4e3024','#140e0c',cap(81,78,140,186,4),tex=rows(9,76,140,38,72,11),brow='#0e0908',eye='#22130d',bw=10,jaw=60,chin=394,nose=1.3,lips=1.4,lip='#7c463d',**FI),
'mandas':cr('#ecb795','#221916',74,146,12,14,71,12,6,hi='#54433b',brow='#1c1412',bw=13,w=83,jaw=64,chin=400,**st('#2c201b',.6),**GL),
'mussolini':q('#dea67f','#32221a',messy,hi='#644838',brow='#211611',bw=14,w=79,jaw=58,chin=396,young=1,goat=('#2c1f18',.25),**LA),
'provstgaard':cr('#f3c5a8','#cfa65e',66,148,13,13,73,14,6,hi='#f0d596',brow='#a67c44',eye='#6088a0',bw=9,w=82,jaw=64,chin=396,young=1,**LA),
'leite':q('#dfa880','#2a1d18',messy,hi='#5d463b',brow='#1a1210',bw=16,w=82,jaw=64,chin=398,**st('#2b1f19',.75),**LA),
'tavares':q('#56362a','#140e0c',cap(83,80,140,180,4),tex=rows(8,76,140,34,74,12),brow='#0e0908',eye='#22130d',bw=10,jaw=62,chin=394,nose=1.3,lips=1.35,lip='#7c463d',beard='full',bcol='#120c0a',**LA),
'frattesi':q('#eeb693','#8a5f3c',cap(82,86,148,182,6),hi='#b88a5e',brow='#6d4a2f',eye='#70899a',bw=10,w=81,jaw=62,chin=396,**st('#94643f',.75),**LA),
'belahyane':cr('#d29a70','#1b1310',78,146,11,15,77,10,6,hi='#4b3a33',brow='#150f0c',bw=13,w=81,jaw=61,chin=392,young=1,goat=('#1b1310',.5,1),**LA),
'taylor':q('#f0bd9c','#9a6a3c',long,flow=tz,hi='#cda06a',brow='#7a5330',eye='#6a8a9a',bw=10,w=80,jaw=62,chin=398,**st('#9a6a3c',.7),**LA),
'isaksen':q('#f4c5a9','#d3ab66',messy,hi='#f2d99d',brow='#a8824a',eye='#6790a8',bw=9,w=81,jaw=61,chin=394,young=1,smile=.8,**LA)})
XI['fiorentina-lazio']=['de-gea dodo dragusin viery jimenez ndour fagioli brescianini atta njie pellegrino'.split(),'mandas mussolini provstgaard leite tavares frattesi belahyane taylor isaksen noslin zaccagni'.split()]
AG=dict(shirt='#35b85a',trim='#14532a');AR=dict(shirt='#d01a2b',trim='#fff');BR=dict(shirt='#d8232f',stripes='#f6f6f4',trim='#1a1a1a')
P['lewis-potter'].update(BR);P['thiago'].update(BR)
def curtain(col):
  "shoulder-length curls behind the head"
  R=random.Random(5);o=''
  for s in(-1,1):
    for i in range(9):
      x=200+s*(98+R.uniform(-4,16));y=150+i*26;o+=f'<circle cx="{x:.0f}" cy="{y}" r="27" fill="{col}" stroke="{INK}" stroke-width="6"/>'
    for i in range(9):o+=f'<circle cx="{200+s*98}" cy="{150+i*26}" r="24" fill="{col}"/><path d="M{200+s*92},{146+i*26} q{s*18},-8 {s*16},12" stroke="{mix(col,"#ffffff",.25)}" stroke-width="5"/>'
  return o
def band(col,y=150,w=17):return f'<path d="M117,{y+16} C150,{y-6} 250,{y-6} 283,{y+16}" stroke="{INK}" stroke-width="{w+7}"/><path d="M117,{y+16} C150,{y-6} 250,{y-6} 283,{y+16}" stroke="{col}" stroke-width="{w}"/>'
wrap=dict(hair='#1b1b1e',hairpath=cap(83,78,152,186,8),flow=up,nhair=0,hi='#333338')
P.update({
'lunin':bz('#efbf9f','#5b4331',.72,92,144,bw=10,w=82,jaw=65,chin=400,eye='#6f8796',**AG),
'valverde':q('#e9b28d','#2b1f1a',slick,hi='#58453b',brow='#1d1512',bw=13,w=82,jaw=63,chin=396,smile=.5,**st('#3a2920',.5),**RM),
'konate':bz('#5a382a','#130e0c',.8,92,142,w=85,bw=11,jaw=68,chin=394,eye='#22130d',nose=1.3,lips=1.35,lip='#80493f',goat=('#100b09',.75,1),**RM),
'rudiger':bz('#5f3c2c','#130e0c',.85,90,142,w=84,bw=11,jaw=66,chin=394,eye='#22130d',nose=1.3,lips=1.2,lip='#80493f',beard='full',**{**RM,'bcol':'#14100e'}),
'cucurella':cr('#e3aa84','#2b1d18',56,148,16,12,83,16,5,w=84,hi='#5b463b',brow='#1c1310',bw=14,jaw=62,chin=396,behind=curtain('#2b1d18'),**st('#2b1d18',.9),**RM),
'bernardo':q('#e9b48f','#2c201b',slick,hi='#5a473d',brow='#1e1613',bw=13,w=79,jaw=58,chin=400,nose=1.1,**st('#33251e',1),**RM),
'tchouameni':cr('#6d4532','#15100e',58,146,12,14,87,11,6,hi='#40322b',brow='#0f0a09',eye='#26150f',bw=10,jaw=61,chin=392,nose=1.25,lips=1.3,lip='#8a4e44',smile=.8,goat=('#110c0a',.55,1),**RM),
'bellingham':cr('#a46c49','#1b1310',76,142,8,17,89,7,8,hi='#47372f',brow='#140e0b',bw=12,jaw=61,chin=396,nose=1.15,lips=1.15,goat=('#1b1310',.5,1),**RM),
'diomande':q('#4b2e22','#15100e',cap(81,78,142,188,4),tex=rows(9,76,142,38,72,11),behind=locs(),brow='#0e0908',eye='#22130d',bw=10,jaw=60,chin=392,nose=1.3,lips=1.35,lip='#7c463d',goat=('#100b09',.5),**RM),
'soria':bz('#dfa680','#2c201a',.78,88,142,w=84,bw=14,jaw=67,chin=396,**{**st('#33251d',.55),'shirt':'#f0d22f','trim':'#22306f'}),
'dakonam':bz('#4d3024','#120d0b',.8,94,140,w=86,bw=11,jaw=69,chin=394,eye='#22130d',nose=1.35,lips=1.3,lip='#7c463d',goat=('#100b09',.5,1),**GE),
'boselli':cr('#e9b590','#6a4a31',70,148,12,14,91,13,6,hi='#9a7350',brow='#4a3323',eye='#71856f',bw=11,jaw=64,chin=396,**st('#6a4a31',.95),**GE),
'romero':q('#cf9870','#1b1412',cap(83,86,146,182,6),hi='#4a3c35',brow='#130e0c',bw=14,w=84,jaw=67,chin=394,young=1,nose=1.1,**GE),
'carvajal':q('#e2a981','#2b1f1a',cap(80,92,140,180,2),hi='#57453b',bw=12,w=80,jaw=61,chin=396,eye='#5a5a3a',beard='full',bcol='#2f211a',**GE),
'mangala':bz('#55352a','#120d0b',.85,86,142,w=83,bw=11,jaw=64,chin=394,eye='#22130d',nose=1.3,lips=1.3,lip='#7c463d',beard='full',**{**GE,'bcol':'#14100e'}),
'gudelj':q('#eab48f','#3a2b22',long,flow=tz,hi='#68503f',brow='#2c201a',bw=12,w=83,jaw=65,chin=398,beard='full',bcol='#5a4130',extra=band('#1d1d20',146,12),**GE),
'andres-garcia':q('#dfa57c','#2a1e19',fringe,flow=fwd,hi='#5a473d',brow='#1a1310',bw=15,w=82,jaw=64,chin=392,smile=1,young=1,goat=('#2a1e19',.35),**GE),
'unal':q('#dfa680','#2c1f1a',part,flow=pt,hi='#5d493f',brow='#1a1210',bw=14,w=80,jaw=60,chin=400,goat=('#2c1f1a',.55,1),**GE),
'raya':q('#dfa57d','#1e1614',slick,hi='#4b3e38',brow='#140e0d',bw=14,w=81,jaw=62,chin=396,beard='full',bcol='#211815',shirt='#8e36b8',trim='#3c1452'),
'white':q('#efba98','#5a3f2b',messy,hi='#916c4b',brow='#4a3324',eye='#6d8490',bw=10,w=81,jaw=63,chin=396,**st('#5a3f2b',.95),**AR),
'saliba':cr('#8d5b40','#17100e',74,142,8,17,97,7,8,w=81,hi='#43342d',brow='#110b09',bw=10,jaw=60,chin=398,nose=1.2,lips=1.2,lip='#95564b',goat=('#140d0b',.5,1),**AR),
'gabriel':bz('#8b583d','#17100e',.8,88,142,w=83,bw=11,jaw=64,chin=396,nose=1.2,lips=1.15,lip='#95564b',goat=('#140d0b',.85,1),**AR),
'calafiori':q('#eab692','#3c2a1f',cap(81,84,140,186,2),hi='#70543f',brow='#2f2119',bw=12,w=80,jaw=61,chin=400,**st('#4a3426',.6),**AR),
'guimaraes':q('#c98f68','#1c1412',cap(82,84,144,182,8),hi='#4a3b34',brow='#140e0c',bw=13,w=83,jaw=65,chin=394,nose=1.1,**st('#1c1412',.9),**AR),
'madueke':dict(skin='#5e3b2c',brow='#0f0a08',eye='#22130d',bw=10,w=83,jaw=62,chin=392,nose=1.3,lips=1.35,lip='#8a4e44',smile=.8,goat=('#100b09',.45),**wrap,**AR),
'tzolis':q('#eab38c','#55392a',quiff,hi='#8a6448',brow='#3a261b',bw=13,w=81,jaw=62,chin=396,young=1,**st('#55392a',.3),**AR),
'havertz':q('#eeba98','#2d211c',messy,hi='#5c4a40',brow='#211714',bw=13,w=79,jaw=58,chin=400,**st('#33261f',.55),**AR),
'kelleher':q('#f1c0a0','#8b6239',long,flow=tz,hi='#c0945e',brow='#6a4829',eye='#6b8796',bw=10,w=81,jaw=63,chin=396,beard='full',bcol='#9a6a40',**AG),
'kayode':cr('#4d3024','#130e0c',82,140,8,18,101,7,8,hi='#382a24',brow='#0e0908',eye='#22130d',bw=10,jaw=62,chin=392,nose=1.35,lips=1.35,lip='#7c463d',young=1,**BR),
'van-den-berg':q('#f2c2a4','#a06a40',quiff,hi='#d09a66',brow='#835734',eye='#6b8a9c',bw=9,w=80,jaw=61,chin=400,**st('#a06a40',.6),**BR),
'ajer':q('#eeba98','#8a6540',slick,hi='#bb9363',brow='#6b4b2e',eye='#6b8a9c',bw=10,w=81,jaw=64,chin=400,beard='full',bcol='#80583a',**BR),
'janelt':q('#edb896','#3a2a21',messy,hi='#69503f',brow='#2a1d17',bw=12,w=80,jaw=61,chin=398,**st('#3f2d23',.65),**BR),
'yarmoliuk':q('#efbd9c','#7a583a',fringe,flow=fwd,hi='#a98158',brow='#5a3f29',eye='#6b8a9c',bw=10,w=82,jaw=64,chin=392,young=1,**BR),
'ouattara':cr('#50321f','#130e0c',74,142,9,17,103,8,8,hi='#3a2c25',brow='#0e0908',eye='#22130d',bw=10,jaw=62,chin=392,nose=1.35,lips=1.3,lip='#7c463d',goat=('#100b09',.6,1),**BR),
'damsgaard':q('#f1c1a3','#7f5d3f',cap(81,94,136,178,2),hi='#a98560',brow='#6a4b31',eye='#6b8a9c',bw=10,w=80,jaw=61,chin=396,**st('#80593a',.95),**BR),
'anthony':bz('#70462f','#140f0d',.8,90,142,w=82,bw=10,jaw=62,chin=394,eye='#26150f',nose=1.25,lips=1.25,lip='#8a4e44',smile=.5,goat=('#110c0a',.6,1),**BR)})
XI['real-madrid-getafe']=['lunin valverde konate rudiger cucurella bernardo tchouameni guler bellingham diomande mbappe'.split(),'soria dakonam boselli romero carvajal mangala gudelj mojica andres-garcia unal satriano'.split()]
XI['arsenal-brentford']=['raya white saliba gabriel calafiori guimaraes rice madueke odegaard tzolis havertz'.split(),'kelleher kayode van-den-berg ajer lewis-potter janelt yarmoliuk ouattara damsgaard anthony thiago'.split()]
