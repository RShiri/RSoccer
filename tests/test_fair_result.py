"""site/util.js RS_U.fairResult(): who should have won (the table's Fair Pts). Needs node."""
import json
import os
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = """
global.window = {}; global.document = {documentElement: {getAttribute: () => null}, readyState: "complete", querySelector: () => null, querySelectorAll: () => [], addEventListener() {}};
require(process.argv[1]);
console.log(JSON.stringify(window.RS_U.fairResult(JSON.parse(process.argv[2]))));
"""
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def fair(xh, xa, shots=(10, 10), sot=(4, 4), big=(2, 2), box=(8, 8)):
    m = {"xg_home": xh, "xg_away": xa, "stats": {"shots": shots, "sot": sot, "big_chances": big}, "box": box}
    r = subprocess.run(["node", "-e", JS, os.path.join(ROOT, "site", "util.js"), json.dumps(m)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_clear_gap_and_close():
    assert fair(2.67, 0.77) == {"r": 1, "why": "xg"}
    assert fair(1.0, 1.4) == {"r": -1, "why": "xg"}          # exactly the line: a win
    assert fair(1.9, 1.85) == {"r": 0, "why": "level"}


def test_total_dominance_only():
    assert fair(1.9, 1.85, (24, 8), (9, 3), (5, 1), (20, 9)) == {"r": 1, "why": "dom"}
    assert fair(1.9, 1.85, (24, 8), (9, 3)) == {"r": 0, "why": "level"}                     # two of four is not enough
    assert fair(1.9, 1.85, (24, 8), (9, 3), (1, 4), (20, 9)) == {"r": 0, "why": "level"}    # the other side led in one


def test_missing_numbers():
    assert fair(None, 1.2) is None
    assert fair(1.0, 1.1, (20, 5), (8, 2), (None, None), None) == {"r": 0, "why": "level"}
