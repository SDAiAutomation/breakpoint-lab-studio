#!/usr/bin/env python3
"""Non-regression of the Exam Sheet layout check (tools/exam_sheet_check.py).

    python3 tests/test_exam_sheet.py

1. every handwritten solution config (engine "handwrite") passes the check;
2. the check still catches what it must: a page pushed into the app buttons, two blocks on top of each other, a pale
   glyph (synthetic reports, no browser needed).
"""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import exam_sheet_check as X  # noqa: E402

FAIL = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAIL.append(msg)


for p in sorted(glob.glob(os.path.join(ROOT, "configs", "explainer_*.json"))):
    if json.load(open(p)).get("engine") == "handwrite":
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "exam_sheet_check.py"), p], capture_output=True, text=True)
        check(r.returncode == 0, "%s passes the layout check %s" % (os.path.basename(p), r.stdout.strip()[-200:]))

ink = "rgb(22, 24, 28)"
def blk(i, items, layer="text", t0=0, until=10):
    return {"i": i, "svg": "s%d.svg" % i, "layer": layer, "t0": t0, "t1": t0 + 1, "until": until, "items": items}
def it(x, y, w=40, h=40, col=ink, glyph=True):
    return {"x": x, "y": y, "w": w, "h": h, "col": col, "glyph": glyph}

f, _ = X.check([blk(0, [it(900, 1200)])])
check(any("buttons" in s for s in f), "a glyph in the app buttons' column fails")
f, _ = X.check([blk(0, [it(100, 1430)])])
check(any("safe zone" in s for s in f), "a glyph under the app caption fails")
f, _ = X.check([blk(0, [it(100, 1000)]), blk(1, [it(120, 1010)], t0=2)])
check(any("overlaps" in s for s in f), "two blocks on screen together that touch fail")
f, _ = X.check([blk(0, [it(100, 1000)], until=2), blk(1, [it(120, 1010)], t0=2)])
check(not any("overlaps" in s for s in f), "a block replacing a cleared one may use the same place")
f, _ = X.check([blk(0, [it(100, 1000, h=20, col="rgb(170, 170, 170)")])])
check(any("contrast" in s for s in f), "a pale small glyph fails")

print("\n%d failure(s)" % len(FAIL))
sys.exit(1 if FAIL else 0)
