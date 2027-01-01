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


# Published before rule 5 (6 px margin around boxed equations, 11/12/2026). A published episode is never
# re-rendered, so these stay as they are; any other failure (or a new one here) still fails the test.
PUBLISHED_BEFORE_RULE5 = {
    "explainer_06_pulley_solution_en.json", "explainer_06_pulley_solution_hook_en.json",
    "explainer_10_free_throw_solution_en.json", "explainer_11_v_groove_solution_en.json",
    "explainer_12_vdg_solution_en.json", "explainer_14_car_solution_en.json",
}

for p in sorted(glob.glob(os.path.join(ROOT, "configs", "explainer_*.json"))):
    if json.load(open(p)).get("engine") == "handwrite":
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "exam_sheet_check.py"), p], capture_output=True, text=True)
        if os.path.basename(p) in PUBLISHED_BEFORE_RULE5 and r.returncode != 0:
            bad = [l for l in r.stdout.splitlines() if "boxed equation touched" not in l
                   and "EXAM SHEET CHECK FAILED" not in l and l.strip()]
            check(not bad, "%s (published before rule 5): only 6 px margin issues %s" % (os.path.basename(p), bad[:2]))
            continue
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

# the physics check (tools/physics_check.py) catches the errors made on episode 06 before they were seen by eye
import copy  # noqa: E402
import physics_check as PC  # noqa: E402
for p in sorted(glob.glob(os.path.join(ROOT, "configs", "explainer_*.json"))):
    c = json.load(open(p))
    if c.get("engine") == "figure" and "physics" in c:
        so = p.replace("_figure", "_solution")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "physics_check.py"), p] + ([so] if os.path.exists(so) else []), capture_output=True, text=True)
        check(r.returncode == 0, "%s passes the physics check %s" % (os.path.basename(p), r.stdout.strip()[-200:]))
EX = json.load(open(os.path.join(ROOT, "configs", "explainer_06_pulley_figure_hook_en.json")))
MOT = {"vectors": [{"name": "a_1", "dir": "down"}, {"name": "a_2", "dir": "up"}], "motion": {"m1": "down", "m2": "up"}}
def pc(ex, mot=MOT):
    PC.FAILS.clear()
    return list(PC.check(ex, None, mot))
check(pc(EX) == [], "episode 06 as published passes")
bad = copy.deepcopy(MOT); bad["vectors"][1]["dir"] = "down"
check(any("a_2 drawn down" in f for f in pc(EX, bad)), "a2 drawn down while m2 goes up fails (the 04/12 error)")
e2 = copy.deepcopy(EX); e2["physics"]["equations"][1] = "m2*g - 2*T - m2*a2"
check(any("stated result" in f for f in pc(e2)), "a sign error in Newton's law for m2 fails")
e3 = copy.deepcopy(EX); e3["physics"]["equations"][2] = "a2 + a1/2"
check(len(pc(e3)) > 0, "the constraint with the wrong sign fails")
e4 = copy.deepcopy(EX); e4["physics"]["answer"]["choice"] = "A"
check(any("the right one is B" in f for f in pc(e4)), "a wrong answer letter fails")
e5 = copy.deepcopy(EX); m5 = copy.deepcopy(MOT); m5["vectors"] = m5["vectors"][:1]
check(any("not drawn" in f for f in pc(e5, m5)), "an unknown missing from the figure fails (the a2 omission)")

print("\n%d failure(s)" % len(FAIL))
sys.exit(1 if FAIL else 0)
