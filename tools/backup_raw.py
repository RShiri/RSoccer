#!/usr/bin/env python3
"""Zip the raw scrapes (the only data that cannot be rebuilt) for the external-drive backup.

    py tools/backup_raw.py                      # every source below -> C:/Users/<you>/RSoccer_backup
    py tools/backup_raw.py --out E:/backup      # somewhere else
    py tools/backup_raw.py --verify             # re-check every zip against its SHA256SUMS

One zip per competition and season (<key>_<season>.zip). Each zip carries SHA256SUMS.txt (one line per
file) so the copy on the drive can be checked later, and BACKUP_MANIFEST.txt next to the zips lists
every zip with its file count and size. A zip that already exists with the same file list and hashes
is left alone. The backup folder is outside OneDrive on purpose (GBs of JSON should not sync).

The competitions come from leagues/*/league.json ("source" + "pkg"), so a new one is backed up by itself.
A changed zip replaces the old one only if no file name went missing and the raw size did not shrink by
more than 10% (a source folder emptied by mistake must not wipe the backup); the old zip is kept as
<zip>.prev. A refused zip is reported and the run exits 1.
"""
import argparse
import glob
import hashlib
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESK = os.path.dirname(ROOT)
EXTRA = [   # not on RSoccer, still backed up: (zip prefix, folder, season of a flat folder or None)
    ("wc", os.path.join(DESK, "XWORLDCUPTWIT", "wc2026", "matches"), "2026"),
    # an older-format copy of La Liga 2025/26 left in the World Cup repo: kept as its own zip
    ("laliga-xworldcuptwit-copy", os.path.join(DESK, "XWORLDCUPTWIT", "laliga", "matches"), None),
]
SHRINK = 0.10      # a new zip may hold up to 10% less raw data than the one it replaces, never fewer names


def sources(root=ROOT):
    """(zip prefix, folder holding <season>/ subfolders, or a flat folder with season given), one per competition
    in leagues/*/league.json (its pipeline's <repo>/<pkg>/matches), then EXTRA."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, "leagues", "*", "league.json"))):
        with open(p, encoding="utf-8") as fh:
            lg = json.load(fh)
        if lg.get("source") and not lg.get("static"):
            repo = os.path.dirname(os.path.normpath(os.path.join(root, lg["source"])))
            out.append((lg["key"], os.path.join(repo, lg.get("pkg") or lg["key"], "matches"), None))
    return out + EXTRA


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jobs():
    for prefix, folder, flat in sources():
        if not os.path.isdir(folder):
            continue
        if flat:
            yield prefix, flat, folder
            continue
        for s in sorted(os.listdir(folder)):
            if os.path.isdir(os.path.join(folder, s)):
                yield prefix, s, os.path.join(folder, s)


def files_of(folder):
    return sorted(f for f in os.listdir(folder) if os.path.isfile(os.path.join(folder, f)))


def existing_ok(zp, sums):
    if not os.path.exists(zp):
        return False
    try:
        with zipfile.ZipFile(zp) as z:
            return z.read("SHA256SUMS.txt").decode("utf-8") == sums
    except (zipfile.BadZipFile, KeyError):
        return False


def zip_contents(zp):
    """{name: raw size} of a zip's data files (SHA256SUMS.txt left out), or None if unreadable."""
    try:
        with zipfile.ZipFile(zp) as z:
            return {i.filename: i.file_size for i in z.infolist() if i.filename != "SHA256SUMS.txt"}
    except (OSError, zipfile.BadZipFile):
        return None


def replace_ok(old, new):
    """(ok, why) for replacing a zip holding `old` ({name: size}) with one holding `new`."""
    if old is None:
        return True, ""
    lost = sorted(set(old) - set(new))
    if lost:
        return False, f"{len(lost)} file(s) would be lost (e.g. {lost[0]})"
    a, b = sum(old.values()), sum(new.values())
    if a and b < a * (1 - SHRINK):
        return False, f"raw size would shrink {a / 1e6:.0f} -> {b / 1e6:.0f} MB"
    return True, ""


def make(out):
    os.makedirs(out, exist_ok=True)
    rows, refused = [], []
    for prefix, season, folder in jobs():
        names = files_of(folder)
        if not names:
            continue
        sums = "".join(f"{sha(os.path.join(folder, n))}  {n}\n" for n in names)
        zp = os.path.join(out, f"{prefix}_{season}.zip")
        if existing_ok(zp, sums):
            state = "unchanged"
        else:
            ok, why = replace_ok(zip_contents(zp) if os.path.exists(zp) else None,
                                 {n: os.path.getsize(os.path.join(folder, n)) for n in names})
            if not ok:
                print(f"  {os.path.basename(zp)}: NOT replaced, {why}; the old zip is kept", flush=True)
                refused.append(os.path.basename(zp))
                continue
            tmp = zp + ".part"
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
                z.writestr("SHA256SUMS.txt", sums)
                for n in names:
                    z.write(os.path.join(folder, n), n)
            if os.path.exists(zp):
                os.replace(zp, zp + ".prev")     # one older copy, in case the new one is wrong after all
            os.replace(tmp, zp)
            state = "written"
        raw = sum(os.path.getsize(os.path.join(folder, n)) for n in names)
        rows.append((os.path.basename(zp), len(names), raw, os.path.getsize(zp), folder))
        print(f"  {os.path.basename(zp)}: {len(names)} files, {raw / 1e6:.0f} MB -> {os.path.getsize(zp) / 1e6:.0f} MB ({state})",
              flush=True)
    with open(os.path.join(out, "BACKUP_MANIFEST.txt"), "w", encoding="utf-8") as fh:
        fh.write("RSoccer raw-data backup. Each zip holds SHA256SUMS.txt; check with: py tools/backup_raw.py --verify --out <this folder>\n\n")
        for z, n, raw, size, folder in rows:
            fh.write(f"{z}\t{n} files\traw {raw / 1e6:.0f} MB\tzip {size / 1e6:.0f} MB\tfrom {folder}\n")
    print(f"backup_raw: {len(rows)} zips in {out}, {sum(r[3] for r in rows) / 1e9:.2f} GB")
    if refused:
        print(f"backup_raw: {len(refused)} zip(s) refused: {', '.join(refused)}")
    return refused


def verify(out):
    bad = 0
    for zp in sorted(f for f in os.listdir(out) if f.endswith(".zip")):
        with zipfile.ZipFile(os.path.join(out, zp)) as z:
            sums = z.read("SHA256SUMS.txt").decode("utf-8").splitlines()
            for line in sums:
                h, n = line.split("  ", 1)
                if hashlib.sha256(z.read(n)).hexdigest() != h:
                    print("  BAD", zp, n)
                    bad += 1
        print(f"  {zp}: {len(sums)} files checked")
    print("verify:", "all good" if not bad else f"{bad} bad files")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "RSoccer_backup"))
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    if a.verify:
        sys.exit(1 if verify(a.out) else 0)
    sys.exit(1 if make(a.out) else 0)


if __name__ == "__main__":
    main()
