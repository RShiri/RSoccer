#!/usr/bin/env python3
"""Zip the raw scrapes (the only data that cannot be rebuilt) for the external-drive backup.

    py tools/backup_raw.py                      # every source below -> C:/Users/<you>/RSoccer_backup
    py tools/backup_raw.py --out E:/backup      # somewhere else
    py tools/backup_raw.py --verify             # re-check every zip against its SHA256SUMS

One zip per competition and season (<key>_<season>.zip). Each zip carries SHA256SUMS.txt (one line per
file) so the copy on the drive can be checked later, and BACKUP_MANIFEST.txt next to the zips lists
every zip with its file count and size. A zip that already exists with the same file list and hashes
is left alone. The backup folder is outside OneDrive on purpose (GBs of JSON should not sync).
"""
import argparse
import hashlib
import os
import sys
import zipfile

DESK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCES = [   # (zip prefix, folder holding <season>/ subfolders, or a flat folder with season given)
    ("laliga", os.path.join(DESK, "XLALIGA", "laliga", "matches"), None),
    ("epl", os.path.join(DESK, "XEPL", "epl", "matches"), None),
    ("ucl", os.path.join(DESK, "XUCL", "ucl", "matches"), None),
    ("seriea", os.path.join(DESK, "XSERIEA", "seriea", "matches"), None),
    ("ligue1", os.path.join(DESK, "XLIGUE1", "ligue1", "matches"), None),
    ("bundesliga", os.path.join(DESK, "XBUNDESLIGA", "bundesliga", "matches"), None),
    ("wc", os.path.join(DESK, "XWORLDCUPTWIT", "wc2026", "matches"), "2026"),
    # an older-format copy of La Liga 2025/26 left in the World Cup repo: kept as its own zip
    ("laliga-xworldcuptwit-copy", os.path.join(DESK, "XWORLDCUPTWIT", "laliga", "matches"), None),
]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jobs():
    for prefix, folder, flat in SOURCES:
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


def make(out):
    os.makedirs(out, exist_ok=True)
    rows = []
    for prefix, season, folder in jobs():
        names = files_of(folder)
        if not names:
            continue
        sums = "".join(f"{sha(os.path.join(folder, n))}  {n}\n" for n in names)
        zp = os.path.join(out, f"{prefix}_{season}.zip")
        if existing_ok(zp, sums):
            state = "unchanged"
        else:
            tmp = zp + ".part"
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
                z.writestr("SHA256SUMS.txt", sums)
                for n in names:
                    z.write(os.path.join(folder, n), n)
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
    make(a.out)


if __name__ == "__main__":
    main()
