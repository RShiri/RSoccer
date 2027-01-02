"""First illustration style (Ram's choice), all 16 key players."""
from people import *
FI=dict(shirt='#5a2a92',trim='#ffffff');LA=dict(shirt='#7dc1ea',trim='#ffffff');ES=dict(shirt='#1f63b8',stripes='#f4f6f8',trim='#1f63b8');RM=dict(shirt='#f3f4f2',trim='#c9a548');GE=dict(shirt='#1d4fb4',trim='#e8642c')
quiff='M116,176 C104,150 104,116 120,98 C124,80 146,76 154,68 C166,54 190,62 204,52 C222,46 240,60 254,62 C274,66 288,84 290,104 C300,126 296,152 284,176 C282,160 276,148 266,142 C240,150 226,142 204,146 C180,150 156,142 136,146 C126,152 120,162 116,176 Z'
part='M112,206 C98,176 94,134 112,108 C126,78 166,62 204,70 C246,60 282,82 292,112 C306,140 302,178 288,206 C287,188 284,174 276,164 C254,158 228,138 210,106 C194,138 156,160 128,166 C118,176 114,190 112,206 Z'
def pt(R):
  x,y=R.uniform(100,300),R.uniform(74,190);s=1 if x>208 else -1;return x-s*14,y-14,1.57-s*.75
P.update({
'pellegrino':dict(skin='#efbc98',hair='#96703f',hi='#dcb271',brow='#6b4a2c',eye='#6d7f6a',bw=10,w=82,jaw=63,chin=398,flow=up,sides=.45,nhair=80,hairpath=quiff,**FI),
'jimenez':dict(skin='#f1c2a4',hair='#2b201c',hi='#5b4a42',brow='#2b1d17',bw=12,w=85,jaw=68,chin=392,young=1,nose=1.05,flow=up,sides=.4,hairpath=curly(84,72,150,178,13,12,41,9,6),tex=curltex(41,(90,55,310,182),95,13,6),**FI),
'zaccagni':dict(skin='#dfa67f',hair='#231a17',bw=13,w=82,jaw=64,chin=398,flow=tz,sides=.25,beard='stub',bcol='#271b16',bden=1,nhair=90,hairpath=cap(81,76,142,182,6),**LA),
'noslin':dict(skin='#744932',hair='#1b1310',hi='#4b3a31',brow='#140d0a',eye='#2a1710',bw=10,w=84,jaw=64,chin=392,nose=1.25,lips=1.35,lip='#8f4f46',flow=up,sides=.4,hairpath=curly(80,82,144,174,9,17,35,4,8),tex=curltex(35,(100,70,300,178),130,8,4.5),**LA),
'roberto':dict(skin='#e6b189',hair='#6f4e31',hi='#c59a60',brow='#2c1d14',bw=13,w=82,jaw=64,chin=395,young=1,flow=up,sides=.4,goat=('#3a281e',.2),nhair=85,hairpath='M116,178 C106,150 106,118 122,102 C132,80 160,74 176,70 C196,58 222,62 238,66 C264,68 284,84 288,108 C298,128 294,154 284,178 C281,162 276,150 266,144 C246,138 228,144 206,140 C182,138 158,146 136,148 C124,154 119,164 116,178 Z',**ES),
'javi':dict(skin='#e3ab83',hair='#251b18',hi='#57463e',brow='#1a1310',bw=14,w=81,jaw=61,chin=398,flow=up,sides=.3,beard='stub',bcol='#271c17',bden=.9,smile=.6,hairpath=curly(81,58,148,178,15,11,39,8,5),tex=curltex(39,(92,45,308,182),95,15,6),**ES),
'mbappe':dict(skin='#8d5a3c',hair='#1d1411',hi='#4d3b33',brow='#170f0c',eye='#2b1810',bw=9,w=84,jaw=64,chin=390,nose=1.25,lips=1.25,lip='#98574c',smile=.9,flow=up,sides=.3,hairpath=curly(81,86,142,176,8,19,43,3,9),tex=curltex(43,(102,74,298,178),150,7,4),**RM),
'guler':dict(skin='#eab892',hair='#2a1e1a',hi='#5d4b42',brow='#1f1613',bw=13,w=80,jaw=59,chin=392,young=1,flow=pt,smile=.5,nhair=80,hairpath=part,**RM),
'satriano':dict(skin='#dda47c',hair='#1f1817',hi='#564840',brow='#17110f',bw=13,w=83,jaw=65,chin=392,young=1,flow=up,sides=.3,goat=('#241b18',.22),nhair=90,hairpath='M115,178 C104,150 106,112 126,94 C148,72 182,70 206,64 C240,58 276,76 284,102 C296,124 294,154 285,178 C282,162 277,151 267,145 C244,137 222,143 200,140 C176,139 152,136 133,146 C122,153 118,164 115,178 Z',**GE),
'mojica':dict(skin='#7d4d34',hair='#1f1613',hi='#54423a',brow='#150e0b',eye='#2a1710',bw=10,w=81,jaw=58,chin=393,nose=1.2,lips=1.3,lip='#9a574c',flow=up,goat=('#170f0c',.6),hairpath=curly(82,56,146,184,13,14,49,9,7),tex=curltex(49,(90,42,310,188),130,11,5),**GE)})
