"""draw(id, line, measures, kit) -> the drawing of one player: hair.py's line + his measured proportions + his shirt."""
from face import portrait, mix
from hair import spec
from heads import NORM, head


# the style's own skin tones, dark to light: a photo's light and colour cast vary too much to be copied as they are
TONES = ["#3d261c", "#50321f", "#6a432e", "#87563b", "#a56c49", "#c08459", "#d69c73", "#e5b088", "#efbd9a", "#f5cbae", "#f9d8c0"]


def _lum(c):      # red counts most: a flushed face is not a darker one
    return sum(w * int(c[i:i + 2], 16) for w, i in ((.5, 1), (.35, 3), (.15, 5)))


def skin_of(m):
    """The tone as light as the photo's skin, with a fifth of the photo's own hue."""
    c = m.get("skin", "#d9a586")
    l = _lum(c)  # noqa: E741
    l = l + max(0, min(l, 190) - 150) * .35  # noqa: E741
    L = [_lum(t) for t in TONES]
    l = max(L[0], min(L[-2], l))  # noqa: E741
    k = next(i for i in range(len(L) - 1) if l <= L[i + 1] + .01)
    return mix(mix(TONES[k], TONES[k + 1], (l - L[k]) / (L[k + 1] - L[k])), c, .18)


def args(line, m, kit=None):
    first = next((t[6:] for t in line.split() if t.startswith("first=")), None)
    if first:       # the first drawing of this player (people.py / first.py / xi.py) was the better likeness: kept as it was
        from xi import P
        return {**{k: v for k, v in P[first].items() if k not in ("shirt", "trim", "stripes")}, **(kit or dict(shirt="#3b4a5a", trim="#ffffff"))}
    d = spec(line, skin_of(m), seed=sum(map(ord, line)) + int(m.get("low", 0) * 1e4) % 7)
    form = next((t[5:] for t in line.split() if t.startswith("form=")), None)
    h = head(m, form) if m else {}
    h.update(d["head"])
    d["head"] = h
    if m:
        d["lips"] = max(.6, min(1.6, 1 + .22 * (m["lips"] - NORM["lips"][0]) / NORM["lips"][1]))
        d["grin"] = int(m["smile"] > .45 and m["gap"] > .035 and "c" not in line.split()[3:])
        if "j" in line.split()[3:]:
            d["grin"] = .5
        d["smile"] = m["smile"] * .9
    d.update(kit or dict(shirt="#3b4a5a", trim="#ffffff"))
    d["hair"] = d["hair"] or "#1d1310"
    return d


def draw(key, line, m, kit=None):
    return portrait("p" + str(key), **args(line, m, kit))
