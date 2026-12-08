"""Harvest every WhoScored match id of one Serie A season from its season Fixtures page.

    py seriea/harvest_ids.py <fixtures-url> [--passes 3] [--out seriea/ws_ids_2026-27.txt]

The calendar pages back with #dayChangeBtn-prev. Some pages render an empty table at random
(AJAX lag), so each pass uses a FRESH driver and the result is the union of all passes, saved
after every page. Only links whose slug says serie-a count (the page also links other leagues).
"""
import argparse, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from seriea.scrape_whoscored import make_driver, _cal_label

LINK = re.compile(r'/[Mm]atches/(\d+)/[^"\']*serie-a', re.I)


def one_pass(url, ids, out, max_pages=60):
    from selenium.webdriver.common.by import By
    d = make_driver()
    try:
        d.get(url); time.sleep(9)
        last_label, same = None, 0
        for step in range(max_pages):
            time.sleep(2)
            found = LINK.findall(d.page_source)
            new = [i for i in dict.fromkeys(found) if i not in ids]
            ids.update(new)
            Path(out).write_text("\n".join(sorted(ids)) + "\n", encoding="utf-8")
            label = _cal_label(d).replace("\n", " ")
            print(f"  page {step} [{label}]: {len(set(found))} on page, +{len(new)} (total {len(ids)})", flush=True)
            if re.search(r"\b(Jul|Jun)\b.*2026|2026.*\b(Jul|Jun)\b", label) or "Jul 2026" in label:
                break
            same = same + 1 if label == last_label else 0
            last_label = label
            if same >= 2:
                print("  calendar stopped moving"); break
            btn = [e for e in d.find_elements(By.CSS_SELECTOR, "#dayChangeBtn-prev") if e.is_displayed()]
            if not btn:
                print("  no previous button"); break
            d.execute_script("arguments[0].click();", btn[0]); time.sleep(5)
    finally:
        try: d.quit()
        except Exception: pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url"); ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--out", default="seriea/ws_ids_2026-27.txt"); ap.add_argument("--want", type=int, default=0)
    a = ap.parse_args()
    ids = set(Path(a.out).read_text().split()) if Path(a.out).exists() else set()
    for p in range(a.passes):
        print(f"pass {p + 1}"); 
        try: one_pass(a.url, ids, a.out)
        except Exception as exc: print("  pass failed:", exc)
        if a.want and len(ids) >= a.want: break
    print("harvest:", len(ids), "ids ->", a.out)


if __name__ == "__main__":
    main()
