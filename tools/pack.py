#!/usr/bin/env python3
"""Packed match files: the same object, about a third of the bytes.

    window.MATCH_DETAIL = {..., "_n": [names], "_b": [bool keys], "_nk": [name keys]}

* a list of 4+ dicts that all have the same keys becomes {"_k": [keys], "_v": [[values], ...]};
* inside those records, the values of a "name key" (player, recv, scorer, assist, ...) become an index
  into "_n", and the values of a "bool key" become 0/1;
* a key counts as a bool key / name key only if, in every record of the file, its value is a bool
  (or null) / a string (or null).

site/match.js `unpack()` and `unpack()` below give back exactly the original object; `pack_file` checks
that round trip before it writes anything, and writes only when the bytes change (so a rebuild that
changes nothing adds nothing to git).
"""
import json
import os

NAME_KEYS = ("player", "recv", "scorer", "assist", "name", "from", "to", "team_name", "opp")


def _records(o, out):
    """Every list that will be packed, depth first."""
    if isinstance(o, list):
        if len(o) >= 4 and all(isinstance(x, dict) for x in o) and all(set(x) == set(o[0]) for x in o):
            out.append(o)
            for x in o:
                for v in x.values():
                    _records(v, out)
        else:
            for x in o:
                _records(x, out)
    elif isinstance(o, dict):
        for v in o.values():
            _records(v, out)


def _key_kinds(obj):
    seen = {}
    lists = []
    _records(obj, lists)
    for lst in lists:
        for rec in lst:
            for k, v in rec.items():
                s = seen.setdefault(k, set())
                s.add("none" if v is None else "bool" if isinstance(v, bool) else "str" if isinstance(v, str)
                      else "other")
    bools = sorted(k for k, s in seen.items() if s <= {"bool", "none"} and "bool" in s)
    names = sorted(k for k, s in seen.items() if k in NAME_KEYS and s <= {"str", "none"} and "str" in s)
    return bools, names


def pack(obj):
    bools, nkeys = _key_kinds(obj)
    bset, nset = set(bools), set(nkeys)
    names, index = [], {}

    def nm(v):
        if v not in index:
            index[v] = len(names)
            names.append(v)
        return index[v]

    def p(o):
        if isinstance(o, list):
            if len(o) >= 4 and all(isinstance(x, dict) for x in o) and all(set(x) == set(o[0]) for x in o):
                keys = list(o[0])
                rows = []
                for x in o:
                    row = []
                    for k in keys:
                        v = x[k]
                        if k in nset and isinstance(v, str):
                            v = nm(v)
                        elif k in bset and isinstance(v, bool):
                            v = int(v)
                        else:
                            v = p(v)
                        row.append(v)
                    rows.append(row)
                return {"_k": keys, "_v": rows}
            return [p(x) for x in o]
        if isinstance(o, dict):
            return {k: p(v) for k, v in o.items()}
        return o

    out = p(obj)
    if isinstance(out, dict):
        out["_n"], out["_b"], out["_nk"] = names, bools, nkeys
    return out


def unpack(d):
    if not isinstance(d, dict) or "_n" not in d:
        return d
    names, bset, nset = d["_n"], set(d.get("_b") or []), set(d.get("_nk") or [])

    def u(o):
        if isinstance(o, list):
            return [u(x) for x in o]
        if not isinstance(o, dict):
            return o
        if "_k" in o and "_v" in o:
            ks = o["_k"]
            res = []
            for row in o["_v"]:
                r = {}
                for k, v in zip(ks, row):
                    if k in nset and isinstance(v, int) and not isinstance(v, bool):
                        v = names[v]
                    elif k in bset and v in (0, 1) and not isinstance(v, bool):
                        v = v == 1
                    else:
                        v = u(v)
                    r[k] = v
                res.append(r)
            return res
        return {k: u(v) for k, v in o.items() if k not in ("_n", "_b", "_nk")}

    return u(d)


def read_js(path):
    """(prefix, object) of a `window.X = {...};` file, packed or not."""
    s = open(path, encoding="utf-8").read()
    i = s.index("=")
    return s[:i + 1], json.loads(s[i + 1:].strip().rstrip(";"))


def read_detail(path):
    return unpack(read_js(path)[1])


def write_if_changed(path, text):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            if fh.read() == text:
                return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return True


def pack_file(src, dst, fix=None):
    """Pack one match file src -> dst. `fix(obj)` may edit the object first. Returns True if dst changed."""
    prefix, obj = read_js(src)
    obj = unpack(obj)
    if fix:
        fix(obj)
    packed = pack(obj)
    if unpack(json.loads(json.dumps(packed))) != obj:
        raise ValueError("pack round trip failed: " + src)
    text = prefix.strip() + " " + json.dumps(packed, separators=(",", ":"), ensure_ascii=False) + ";\n"
    return write_if_changed(dst, text)
