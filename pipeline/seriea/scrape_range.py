"""Scrape a range of WhoScored ids in batches, each batch a fresh scrape_whoscored.py process
(Chrome on this machine dies every ~20-40 page loads; a fresh driver per batch survives that).

    py seriea/scrape_range.py 2026-27 1980600 1980950 [--batch 25]

Ids that turn out to be another competition ("not in schedule") or empty are recorded in
seriea/ws_range_<season>.json so a second run only retries the ones that failed to load.
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _kill_own_drivers(parent_pid):
    """Kill chromedrivers (and their Chrome) left by THIS batch only. A blanket
    `taskkill /IM chromedriver.exe` also killed the EPL/UCL scrapes running next to it."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='chromedriver.exe'\" | "
          f"Where-Object {{ $_.ParentProcessId -eq {parent_pid} }} | ForEach-Object {{ $_.ProcessId }}")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    for pid in r.stdout.split():
        subprocess.run(["taskkill", "/PID", pid, "/T", "/F"], capture_output=True)


def main():
    season, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    batch = int(sys.argv[sys.argv.index("--batch") + 1]) if "--batch" in sys.argv else 25
    state_p = HERE / f"ws_range_{season}.json"
    st = json.loads(state_p.read_text()) if state_p.exists() else {}
    todo = [str(i) for i in range(lo, hi + 1) if st.get(str(i)) not in ("saved", "other", "done")]
    print(f"{len(todo)} ids to try", flush=True)
    for k in range(0, len(todo), batch):
        chunk = todo[k:k + batch]
        p = subprocess.Popen([sys.executable, "-u", str(HERE / "scrape_whoscored.py"), "--season", season, "--ids", ",".join(chunk)],
                             cwd=str(HERE.parent), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
        out, _ = p.communicate()
        _kill_own_drivers(p.pid)
        for line in out.splitlines():
            m = re.match(r"\[\d+/\d+\] (\d+): (.*)", line)
            if not m:
                continue
            wsid, rest = m.groups()
            st[wsid] = ("saved" if "->" in rest else "other" if "not in" in rest else
                        "done" if "already" in rest else "nodata")
        for wsid in chunk:
            st.setdefault(wsid, "crash")
        state_p.write_text(json.dumps(st, indent=0))
        c = {v: sum(1 for x in st.values() if x == v) for v in set(st.values())}
        print(f"batch {k // batch + 1}: {chunk[0]}..{chunk[-1]} -> {c}", flush=True)


if __name__ == "__main__":
    main()
