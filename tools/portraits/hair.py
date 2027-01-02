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
       W short twists   R cornrows  N bun            V neck length   G long straight  H long curls    O mohawk        X spiky      I curly fringe
       D head scarf
colour k black      d dark brown    b brown          n light brown    y blond         w bleached      r ginger     g grey
beard  0 none       t light stubble s stubble        m moustache      g moustache and chin   B short full beard    L long full beard
marks  ~ wavy ends (style V)   h white headband   H black headband   e blue or grey eyes   v green eyes   + heavy eyebrows   - thin eyebrows   ^ high hair   _ flat hair
       < skin darker than the photo's light shows   > lighter
"""
COL = dict(k=("#1b1412", "#4a3c35"), d=("#33241c", "#654a3a"), b=("#553a28", "#8b6446"), n=("#8a6340", "#bd9364"), y=("#c39a55", "#ecd08e"),
           w=("#d9c79a", "#f6ecc8"), r=("#a4562a", "#d98a4e"), g=("#77716c", "#aaa49d"))
side = 'M114,184 C103,152 104,112 126,96 C130,88 142,82 152,82 C172,58 240,54 272,82 C299,104 299,152 286,184 C283,164 279,152 270,142 C232,148 182,138 154,110 C148,130 136,142 128,149 C120,158 117,170 114,184 Z'
spiky = 'M114,182 C102,158 102,130 112,112 L106,96 L126,98 L126,74 L146,84 L156,60 L172,76 L190,52 L204,74 L224,54 L232,76 L254,62 L258,84 L280,80 L276,100 L296,106 L288,122 C298,142 294,162 286,182 C282,164 278,154 270,146 C246,140 222,146 200,142 C178,146 154,138 132,147 C122,154 117,166 114,182 Z'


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
    marks = "".join(marks)
    skin = mix(skin, "#3d1d10", .2 * marks.count("<"))
    skin = mix(skin, "#fbdcc4", .25 * marks.count(">"))
    col = COL[c]
    own = COL["d"] if c == "w" or (c == "y" and "+" in marks) else col
    dark = sum(int(skin[i:i + 2], 16) for i in (1, 3, 5)) < 330
    bc = COL["k"][0] if dark else mix(own[0], "#6b3a20", .12)
    d = dict(skin=skin, hair=col[0], hi=col[1], brow=COL["k"][0] if dark else mix(own[0], "#1a0d00", .25), sides=.35, nhair=80, flow=up, young=1,
             bw=11 + 3 * ("+" in marks) - 3 * ("-" in marks), eye="#5f8299" if "e" in marks else "#6f8a62" if "v" in marks else "#2e190f" if dark else "#5a3a1e")
    h = dict(hairw=1.03, hairh=1.0)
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
        d.update(**curl(36, 146, 13, 19, 11, 230, out=32, lo=7))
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
        d.update(hairpath=slick, nhair=100, behind=_lobes(col, 325, 1 if "~" in marks else 0))
    elif st == "H":
        d.update(**curl(54, 150, 16, 13, 16, 110, out=18), behind=_lobes(col, 372, 1))
    elif st == "O":
        d.update(hairpath='M140,150 C136,110 146,66 172,52 C192,40 220,42 236,58 C256,76 264,112 260,150 C240,140 160,140 140,150 Z', sides=.5)
    elif st == "D":
        d.update(hair="#1b1b1e", hi="#333338", hairpath=cap(84, 78, 152, 186, 8), nhair=0)
    else:
        raise ValueError("style " + st)
    if "^" in marks and st != "G":
        h["hairh"] = 1.18
    if "_" in marks:
        h["hairh"] = .84
    if "h" in marks or "H" in marks:
        d["extra"] = d.get("extra", "") + band("#f4f6f8" if "h" in marks else "#1b1b1e", 156, 11)
    if beard == "t":
        d.update(beard="stub", bcol=bc, bden=.5)
    elif beard == "s":
        d.update(beard="stub", bcol=bc, bden=1.3)
    elif beard == "m":
        d.update(tash=bc)
    elif beard == "g":
        d.update(goat=(bc, .7, 1))
    elif beard in "BL" and beard != "0":
        d.update(beard="full", bcol=bc, long_beard=beard == "L")
    d["head"] = h
    return d
