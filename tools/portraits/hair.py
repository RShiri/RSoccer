"""One line describes a player: `spec("K k s")` -> the arguments of face.portrait(). See CODES.

Style, hair colour, beard, then optional marks. Written from a front photo of the player, never from memory or a guess.
"""
from face import *
from people import up, tz, fwd
from xi import messy, fringe, long, slick, quiff, band
from first import part, pt

CODES = """
style  Z bald       U buzz cut      C short crop     F fringe         Q quiff         P side part     M middle part
       S slicked    T tousled       K curls          k short curls    A afro          L long locs     l locs, chin length
       W short twists   R cornrows  N bun            V neck length   G long straight  H long curls, past the jaw    O mohawk        X spiky      I curly fringe
       D head scarf   J loose curls to the ears, open forehead   E loose curls to the jaw
       B big wave swept to the side   Y shaggy, over the ears   c crop with a short fringe   q combed over, hard parting   d fringe swept across
       j high top    a round, between k and A   u very short with a square hairline   z receding      w waves swept back to the neck
       y locs that fall over the forehead   r cornrows with tails on the neck
colour k black      d dark brown    b brown          n light brown    y blond         w bleached      r ginger     g grey     p pink
beard  0 none       t light stubble s stubble        m moustache      g moustache and chin   M trimmed beard   c chin only   B short full beard    L long full beard
marks  ~ wavy ends (style V)   h white headband   H black headband   e blue or grey eyes   v green eyes   f curls over the forehead (J E H), parted (V)    u moustache not joined to the chin   + heavy eyebrows   - thin eyebrows   ^ high hair   _ flat hair
       low=1.04 any part of the head (face.HEAD), when the measured photo misleads
       i ears that stand out   form=square the kind of head (heads.TYPES), when the measured one misleads
       first=raphinha (exact = with the first head too) the player's first drawing instead (the user chose it); the codes before it are then only a description
       < skin darker than the photo's light shows   > lighter
"""
COL = dict(k=("#1b1412", "#4a3c35"), d=("#33241c", "#654a3a"), b=("#553a28", "#8b6446"), n=("#8a6340", "#bd9364"), y=("#c39a55", "#ecd08e"),
           w=("#d9c79a", "#f6ecc8"), r=("#a4562a", "#d98a4e"), p=("#d77f93", "#f2b3bf"), g=("#77716c", "#aaa49d"))
side = 'M114,184 C103,152 104,112 126,96 C130,88 142,82 152,82 C172,58 240,54 272,82 C299,104 299,152 286,184 C283,164 279,152 270,142 C232,148 182,138 154,110 C148,130 136,142 128,149 C120,158 117,170 114,184 Z'
spiky = 'M114,182 C102,158 102,130 112,112 L106,96 L126,98 L126,74 L146,84 L156,60 L172,76 L190,52 L204,74 L224,54 L232,76 L254,62 L258,84 L280,80 L276,100 L296,106 L288,122 C298,142 294,162 286,182 C282,164 278,154 270,146 C246,140 222,146 200,142 C178,146 154,138 132,147 C122,154 117,166 114,182 Z'


LOOSE = ('M116,186 C104,176 100,160 106,148 C94,138 96,118 110,112 C106,94 122,80 138,84 C144,66 166,60 180,70 C192,56 216,56 226,68 C242,58 264,66 268,84 '
         'C286,82 298,98 292,114 C306,122 306,142 294,150 C300,164 296,178 284,186 C284,170 280,158 272,148 C268,134 252,124 236,126 C222,116 206,122 198,128 '
         'C186,118 166,120 156,130 C142,128 130,138 128,150 C120,160 116,172 116,186 Z')


def _waves(seed):
    """Combed back from an open forehead in loose waves."""
    def f(h, hd, hl):
        o, R = "", random.Random(seed)
        for i in range(34):
            x = 112 + 176 * (i % 17) / 16 + R.uniform(-5, 5)
            y = 150 - 26 * (1 - ((x - 200) / 92) ** 2) + R.uniform(-12, 8) - (30 if i > 16 else 0)
            k = (x - 200) / 92
            dx, dy = k * 22, -34 + abs(k) * 10
            w = 7 * (1 if i % 2 else -1)
            o += (f'<path d="M{x:.1f},{y:.1f} q{dx * .25 + w:.1f},{dy * .25:.1f} {dx * .5:.1f},{dy * .5:.1f} q{dx * .25 - w:.1f},{dy * .25:.1f} {dx * .5:.1f},{dy * .5:.1f}" '
                  f'stroke="{hl if i % 3 == 0 else hd}" stroke-width="{4 if i % 3 == 0 else 5.5}"/>')
        return o
    return f


BIGWAVE = ('M116,178 C106,160 104,132 114,112 C112,86 136,62 168,58 C206,42 258,50 282,76 C304,92 300,112 288,118 C294,140 294,162 284,178 C282,162 278,150 270,142 '
           'C254,148 236,140 222,128 C206,142 176,148 152,140 C134,142 120,158 116,178 Z')
CROP = ('M115,182 C104,154 105,118 126,102 C142,84 172,80 200,80 C230,80 260,84 276,102 C296,118 296,154 285,182 C283,172 280,164 275,160 L264,164 L252,158 L239,165 '
        'L226,159 L212,166 L199,160 L186,166 L173,159 L160,165 L148,158 L136,164 L125,160 C120,164 117,172 115,182 Z')
COMB = ('M115,182 C104,154 104,118 122,100 C128,92 136,88 142,90 C164,66 234,62 268,82 C298,102 298,152 285,182 C283,164 279,152 270,142 C236,134 190,126 150,112 '
        'C146,124 140,138 130,148 C121,156 117,168 115,182 Z')
SWEPT = ('M113,190 C101,158 103,112 126,94 C148,68 210,58 252,72 C290,84 304,128 288,190 C286,180 284,172 280,168 C262,176 240,170 226,158 C212,170 184,168 172,152 '
         'C160,160 140,156 132,146 C122,158 116,172 113,190 Z')
SHAG = ('M106,236 C90,206 88,140 108,108 C124,74 166,58 202,62 C244,58 282,78 294,110 C312,142 308,206 294,236 C290,222 288,206 284,190 L272,180 L260,188 L246,164 L232,184 '
        'L216,162 L200,182 L184,162 L170,184 L154,164 L142,186 L128,178 L116,190 C112,206 110,222 106,236 Z')
HIGHTOP = ('M118,176 C110,150 108,110 112,72 C112,56 126,48 146,46 C182,40 220,40 254,46 C276,48 288,58 288,74 C292,110 290,150 282,176 C280,160 276,148 268,142 '
           'C240,136 160,136 132,142 C124,148 120,160 118,176 Z')
SQUARE = ('M113,188 C102,150 106,92 200,90 C294,92 298,150 287,188 L282,174 L276,142 C250,137 150,137 124,142 L118,174 Z')
RECEDE = ('M113,190 C102,150 110,92 200,88 C290,92 298,150 287,190 C284,176 282,166 278,160 C276,136 262,116 244,112 C232,122 214,126 200,126 C186,126 168,122 156,112 '
          'C138,116 124,136 122,160 C118,166 116,176 113,190 Z')


def _dome(skin):
    """The skull itself, where the hair leaves it open."""
    return f'<path d="M112,210 C98,110 140,86 200,84 C260,86 302,110 288,210 Z" fill="{skin}" stroke="{INK}" stroke-width="7"/>'


def _comb(R):
    x, y = R.uniform(140, 290), R.uniform(74, 170)
    return (x - 24, y - 4, .22 + (y - 90) * .004) if R.random() > .12 else (R.uniform(114, 134), y, 1.75)


def _wave(R):
    x, y = R.uniform(112, 284), R.uniform(66, 160)
    return x - 16, y + 12, -.95 + (x - 112) * .0055


def _across(R):
    return R.uniform(100, 270), R.uniform(66, 168), .55


def _tails(col):
    o = ""
    for s in (-1, 1):
        for a, b, Y in ((70, 92, 318), (58, 78, 340), (46, 62, 330)):
            d = f"M{200 + s * a},220 C{200 + s * (a + 34)},250 {200 + s * (b + 10)},290 {200 + s * b},{Y}"
            o += (f'<path d="{d}" stroke="{INK}" stroke-width="18"/><path d="{d}" stroke="{col[0]}" stroke-width="10"/>'
                  f'<path d="{d}" stroke="{col[1]}" stroke-width="8" stroke-dasharray="3 9" stroke-linecap="butt"/>')
    return o


def _locfringe(col, seed):
    """Free locs from the top of the head: short ones over the forehead, longer ones beside the face."""
    o, R = "", random.Random(seed)
    for i in (0, 12, 2, 10, 1, 11, 4, 8, 3, 9, 5, 7, 6):
        t = i / 6 - 1
        x, X = 200 + 46 * t, 200 + 118 * t + R.uniform(-7, 7)
        Y = 168 + 100 * abs(t) ** 1.8 + R.uniform(-20, 16)
        d = f"M{x:.1f},{84 + 8 * abs(t):.1f} C{x + 46 * t:.1f},{70 + 22 * abs(t):.1f} {X + 14 * t:.1f},{104 + 20 * abs(t):.1f} {X + R.uniform(-5, 5):.1f},{Y:.1f}"
        o += (f'<path d="{d}" stroke="{INK}" stroke-width="21"/><path d="{d}" stroke="{mix(col[0], "#ffffff", .06)}" stroke-width="12"/>'
              f'<path d="{d}" stroke="{mix(col[1], col[0], .3)}" stroke-width="11" stroke-dasharray="3 11" stroke-linecap="butt"/>')
    return o


def _side(R):
    x, y = R.uniform(108, 296), R.uniform(66, 180)
    return (x - 24, y - 6, .25 + (y - 90) * .004) if x > 150 else (x, y - 20, 1.75)


def _lobes(col, low, wavy):
    o = ""
    for s in (-1, 1):
        X = lambda d: 200 + s * d  # noqa: E731
        if wavy:
            pts = [(X(66), 110), (X(108), 130), (X(122), 180), (X(118), 230), (X(128), 280), (X(118), 330), (X(122), low), (X(70), low + 6), (X(62), 300)]
            d = scallop(pts if s > 0 else pts[::-1], 12)
        else:
            d = f"M{X(60)},110 C{X(120)},120 {X(112)},220 {X(112)},{low - 40} C{X(112)},{low - 10} {X(100)},{low} {X(60)},{low} Z"
        o += f'<path d="{d}" fill="{col[0]}" stroke="{INK}" stroke-width="7"/>'
        if wavy:
            o += curltex(7 + s, (min(X(70), X(112)), 150, max(X(70), X(112)), low - 8), 26, 13, 6)(col[0], mix(col[0], "#1a0d00", .5), col[1])
        else:
            o += strands(f"lb{s}", lambda R: (X(R.uniform(72, 104)), R.uniform(160, low - 60), 1.57), 26, mix(col[0], "#1a0d00", .5), 6, 50, 0)
            o += strands(f"lc{s}", lambda R: (X(R.uniform(72, 104)), R.uniform(160, low - 60), 1.57), 12, col[1], 4, 44, 0)
    return o


def _locs(col, low):
    o = ""
    for x, y, X, Y in [(74, 110, 112, .8), (70, 140, 96, .92), (64, 165, 80, 1)]:
        for s in (-1, 1):
            a, b, yy = 200 + s * x, 200 + s * X, 200 + (low - 200) * Y
            d = f"M{a},{y} C{a + s * 28},{y + 30} {b + s * 4},{yy - 70} {b},{yy:.0f}"
            o += (f'<path d="{d}" stroke="{INK}" stroke-width="23"/><path d="{d}" stroke="{mix(col[0], "#ffffff", .07)}" stroke-width="13"/>'
                  f'<path d="{d}" stroke="{mix(col[1], col[0], .35)}" stroke-width="13" stroke-dasharray="3 12" stroke-linecap="butt"/>')
    return o


def _curls(col, low, seed, spread=1.0):
    """Loose curls that hang beside the face, each lock on its own: the outline stays open, not a round cloud."""
    o, R = f'<path d="M110,196 C98,110 150,84 200,84 C250,84 302,110 290,196 Z" fill="{col[0]}"/>', random.Random(seed)
    for i in range(18):                                         # single curls that stick out
        t = i % 9 / 8
        a = math.pi * (-.1 + .42 * t if i < 9 else 1.1 - .42 * t)
        x, y, q = 200 + 96 * math.cos(a), 146 - 74 * math.sin(a), R.uniform(7, 10)
        cx, cy = x + math.cos(a) * q * 1.5, y - math.sin(a) * q * 1.5
        o += f'<path d="M{x:.1f},{y:.1f} C{cx + q:.1f},{cy - q:.1f} {cx - q:.1f},{cy - q * 1.4:.1f} {cx - q * .6:.1f},{cy + q * .3:.1f}" stroke="{col[0]}" stroke-width="6"/>'
    n = 4 if low < 260 else 5
    for s in (-1, 1):
        for i in range(n):
            t = i / (n - 1)                                     # 0 = the outermost lock, from the top of the head
            x, y = 200 + s * (52 + 30 * t), 92 + 52 * t
            X = 200 + s * (122 - 30 * t) * spread + R.uniform(-4, 4)
            Y = low - (46 * (1 - t) if low < 330 else 26 * (1 - t)) + R.uniform(-9, 9)
            k = max(3, round((Y - y) / 30))
            pts = []
            for j in range(k * 2 + 1):
                u = j / (k * 2)
                bx = x + (X - x) * min(1, 1.5 * u ** .6)
                pts.append((bx + s * (13 if j % 2 else -9) * (.3 + u), y + (Y - y) * u))
            d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f} " + "".join(f"Q{a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f} " for a, b in zip(pts[1::2], pts[2::2]))
            e = pts[-1]
            d += f"q{-s * 2},9 {-s * 11},5"                      # the end curls in
            o += (f'<path d="{d}" stroke="{INK}" stroke-width="25"/><path d="{d}" stroke="{col[0]}" stroke-width="14"/>'
                  f'<path d="{d}" stroke="{col[1]}" stroke-width="3.5"/>')
    return o


def _nape(col, low, seed):
    """Hair that shows behind the ears and ends on the neck in separate flicks."""
    o, R = "", random.Random(seed)
    for s in (-1, 1):
        d = f"M{200 + s * 60},150 C{200 + s * 104},150 {200 + s * 106},190 {200 + s * 103},235 "
        x0, y0 = 103, 235
        for x, y in ((118, low - 48), (102, low - 34), (115, low - 14), (94, low - 8), (100, low + 10), (70, low - 2)):
            x, y = x + R.uniform(-3, 3), y + R.uniform(-4, 4)
            d += f"Q{200 + s * (x0 + x) / 2 - s * 7:.1f},{(y0 + y) / 2 + 6:.1f} {200 + s * x:.1f},{y:.1f} "
            x0, y0 = x, y
        o += f'<path d="{d}L{200 + s * 50},{low - 60} Z" fill="{col[0]}" stroke="{INK}" stroke-width="7"/>'
        for k in range(5):
            a = 78 + k * 7
            o += f'<path d="M{200 + s * (a + 2)},{205 + k * 6} Q{200 + s * (a + 10)},{low - 62} {200 + s * a},{low - 24 - k * 6}" stroke="{col[1]}" stroke-width="3.5"/>'
    return o


def _cloud(col, seed):
    """The part of an afro that stands out beside the ears."""
    pts = [(200 + 126 * math.cos(a), 150 - 118 * math.sin(a)) for a in (math.pi * (1.2 - 1.4 * i / 22) for i in range(23))]
    return (f'<path d="{scallop(pts, 11)}" fill="{col[0]}" stroke="{INK}" stroke-width="7"/>'
            + curltex(seed % 7 + 3, (88, 120, 120, 214), 22, 11, 5)(*[col[0], mix(col[0], "#1a0d00", .5), col[1]])
            + curltex(seed % 7 + 4, (280, 120, 312, 214), 22, 11, 5)(*[col[0], mix(col[0], "#1a0d00", .5), col[1]]))


def _twists(col):
    o = ""
    R = random.Random(5)
    for ring, n, L in ((1, 17, 30), (.62, 11, 26)):
        for i in range(n):
            a = math.pi * (1 - i / (n - 1)) * 1.06 - .09
            x, y = 200 + 80 * ring * math.cos(a), 146 - 62 * ring * math.sin(a)
            q = a + R.uniform(-.3, .3)
            X, Y = x + L * math.cos(q), y - L * math.sin(q)
            d = f"M{x:.1f},{y:.1f} Q{(x + X) / 2 + 5 * math.sin(q):.1f},{(y + Y) / 2 - 3:.1f} {X:.1f},{Y:.1f}"
            o += (f'<path d="{d}" stroke="{INK}" stroke-width="19"/><path d="{d}" stroke="{col[0]}" stroke-width="11"/>'
                  f'<path d="{d}" stroke="{col[1]}" stroke-width="9" stroke-dasharray="2.5 9" stroke-linecap="butt"/>')
    return o


def spec(line, skin, seed=1):
    st, c, beard, *marks = line.split()
    own_shape = {k: float(v) for k, v in (m.split("=") for m in marks if "=" in m and m[:5] != "form=")}
    marks = "".join(m for m in marks if "=" not in m)
    skin = mix(skin, "#3d1d10", .2 * marks.count("<"))
    skin = mix(skin, "#fbdcc4", .25 * marks.count(">"))
    col = COL[c]
    own = COL["d"] if c == "w" or (c == "y" and "+" in marks) else col
    dark = sum(int(skin[i:i + 2], 16) for i in (1, 3, 5)) < 330
    bc = COL["k"][0] if dark else mix(own[0], "#6b3a20", .12)
    d = dict(skin=skin, hair=col[0], hi=col[1], brow=COL["k"][0] if dark else mix(own[0], "#1a0d00", .25), sides=.35, nhair=80, flow=up, young=1,
             bw=11 + 3 * ("+" in marks) - 3 * ("-" in marks), eye="#5f8299" if "e" in marks else "#6f8a62" if "v" in marks else "#2e190f" if dark else "#5a3a1e")
    h = dict(hairw=1.02, hairh=.95)
    curl = lambda top, hl, b, n, size, cnt, w=84, out=10, lo=6: dict(  # noqa: E731
        hairpath=curly(w, top, hl, 180, b, n, seed % 7 + 2, out, lo), tex=curltex(seed % 7 + 2, (86, top - 12, 314, 186), cnt, size, 5.5 if size > 9 else 4.5))
    if st == "Z":
        d.update(hair=None, hairpath=None, flow=None, sides=None)
        h.update(up=1.3, brow=-6)      # no hair on top: the skull itself
    elif st == "U":
        t = mix(skin, col[0], .74 if not dark else .8)
        d.update(hair=t, hi=mix(t, "#ffffff", .06), hairpath=cap(84, 92, 142, 180, 4), nhair=0, sides=.3)
    elif st == "C":
        d.update(hairpath=cap(84, 82, 144, 184, 7), nhair=110)
    elif st == "F":
        d.update(hairpath=fringe, flow=fwd)
    elif st == "Q":
        d.update(hairpath=quiff)
    elif st == "P":
        d.update(hairpath=side, flow=_side, nhair=90)
    elif st == "M":
        d.update(hairpath=part, flow=pt)
        h["hairw"] = 1.07
    elif st == "S":
        d.update(hairpath=slick, nhair=100)
    elif st == "T":
        d.update(hairpath=messy)
        h["hairw"] = 1.05
    elif st == "X":
        d.update(hairpath=spiky)
    elif st == "K":
        d.update(**curl(64, 148, 14, 13, 14, 100))
        h["hairw"] = 1.04
    elif st == "k":
        d.update(**curl(80, 144, 9, 18, 8, 130, out=6, lo=8))
    elif st == "I":
        d.update(**curl(66, 168, 15, 12, 15, 105, out=14, lo=5))
        h["hairw"] = 1.04
    elif st == "A":
        d.update(**curl(36, 146, 13, 19, 11, 230, out=32, lo=7), behind=_cloud(col, seed))
    elif st == "W":
        d.update(hairpath=cap(83, 86, 146, 182), sides=.4, extra=_twists(col))
    elif st in "Ll":
        d.update(hairpath=cap(84, 78, 140, 192), tex=rows(8, 76, 140, 34, 70, 13), behind=_locs(col, 400 if st == "L" else 318))
    elif st == "R":
        d.update(hairpath=cap(83, 86, 140, 180), tex=rows(8, 74, 140, 32, 76, 12))
    elif st == "N":
        bun = f'<circle cx="200" cy="62" r="27.0" fill="{col[0]}" stroke="{INK}" stroke-width="7"/><path d="M182,58 C190,44 212,44 219,60 M186,70 C196,60 208,62 214,74" stroke="{col[1]}" stroke-width="4"/>'
        d.update(hairpath=slick, nhair=110, behind=bun)
        h["hairh"] = .8
    elif st == "G":
        d.update(hairpath=part if "^" not in marks else slick, flow=pt if "^" not in marks else up, behind=_lobes(col, 392, 0))
        h["hairw"] = 1.06
    elif st == "V":
        d.update(hairpath=part if "f" in marks else slick, flow=pt if "f" in marks else up, nhair=100,
                 behind=_lobes(col, 325, 1) if "~" in marks else _nape(col, 338, seed))
    elif st in "JEH":
        low = dict(J=254, E=300, H=378)[st]
        if "f" in marks:
            d.update(**curl(62, 164, 15, 12, 15, 105, out=12, lo=5))
        else:
            d.update(hairpath=LOOSE, tex=_waves(seed), sides=.25)
        d.update(behind=_curls(col, low, seed, .96 if st == "J" else 1.0))
    elif st == "B":
        d.update(hairpath=BIGWAVE, flow=_wave, nhair=90)
    elif st == "Y":
        d.update(hairpath=SHAG, flow=fwd, nhair=100)
        h["hairw"] = 1.02
    elif st == "c":
        d.update(hairpath=CROP, flow=fwd, nhair=90)
    elif st == "q":
        d.update(hairpath=COMB, flow=_comb, nhair=100, sides=.45, behind=_dome(skin))
    elif st == "d":
        d.update(hairpath=SWEPT, flow=_across, nhair=100)
    elif st == "j":
        d.update(hairpath=HIGHTOP, tex=curltex(seed % 7 + 2, (100, 40, 300, 180), 190, 8, 4.5), sides=.5)
    elif st == "a":
        d.update(**curl(56, 146, 11, 18, 9, 190, out=14, lo=8))
        h["hairw"] = 1.03
    elif st == "u":
        d.update(hairpath=SQUARE, nhair=0, sides=.55, hi=mix(col[0], "#ffffff", .08))
    elif st == "z":
        d.update(hairpath=RECEDE, nhair=90, behind=_dome(skin))
    elif st == "w":
        d.update(hairpath=LOOSE, tex=_waves(seed), behind=_nape(col, 332, seed), sides=.3)
    elif st == "y":
        d.update(hairpath=cap(84, 80, 140, 188), tex=rows(8, 76, 140, 34, 70, 13), extra=_locfringe(col, seed))
    elif st == "r":
        d.update(hairpath=cap(83, 86, 140, 180), tex=rows(8, 74, 140, 32, 76, 12), behind=_tails(col))
    elif st == "O":
        d.update(hairpath='M140,150 C136,110 146,66 172,52 C192,40 220,42 236,58 C256,76 264,112 260,150 C240,140 160,140 140,150 Z', sides=.5)
    elif st == "D":
        d.update(hair="#1b1b1e", hi="#333338", hairpath=cap(84, 78, 152, 186, 8), nhair=0)
    else:
        raise ValueError("style " + st)
    if "i" in marks:
        h["ear"] = 1.3
    if "^" in marks and st != "G":
        h["hairh"] = 1.06
    if "_" in marks:
        h["hairh"] = .84
    if "h" in marks or "H" in marks:
        d["extra"] = d.get("extra", "") + band("#f4f6f8" if "h" in marks else "#1b1b1e", 156, 11)
    if beard == "t":
        d.update(beard="stub", bcol=bc, bden=.5)
    elif beard == "s":
        d.update(beard="stub", bcol=bc, bden=1.3)
    elif beard == "M":
        d.update(beard="trim", bcol=bc)
    elif beard == "c":
        d.update(chin_tuft=bc)
    elif beard == "m":
        d.update(tash=bc)
    elif beard == "g":
        d.update(goat=(bc, .88 if "+" in marks else .7) + (() if "u" in marks else (1,)))
    elif beard in "BL" and beard != "0":
        d.update(beard="full", bcol=bc, long_beard=beard == "L")
    d["head"] = {**h, **own_shape}
    return d
