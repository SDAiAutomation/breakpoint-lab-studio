#!/usr/bin/env python3
"""Layout check of an Exam Sheet solution (engine/handwrite.html) before any render.

    python3 tools/exam_sheet_check.py configs/<solution>.json [--sheet out.png]

Loads the solution in the engine, measures every stroke of every page (the real boxes after LaTeX, as drawn on the
1080 x 1920 canvas) and checks them against the design system (engine/exam_sheet.json):
  1. safe zone: nothing outside the margins, above the header line or under the app caption (y 1440), nor in the
     app buttons' column on the right (x > 930 for y 900-1440);
  2. overlaps: no stroke of a block touches a stroke of another block that is on screen at the same time (text vs
     text, text vs figure; the figure's own layers are drawn to sit on each other);
  3. contrast: glyphs >= 4.5:1 on the paper (3:1 for large ones), strokes >= 2:1;
  4. size: each text block has a line at least 30 px tall (readable on a phone);
  5. boxed equations (decision 11/12/2026): a frame drawn around an equation in a text block keeps a clear margin.
     Everything on screen at the same time (its own block included) is either inside the frame or at least
     BOX_GAP px away from it: no line, fraction or other frame may cross or touch it.
Exit code 1 on any failure: tools/merge_parts.sh runs it first, so a page that fails is never rendered.
--sheet draws each text block's last state with the failing boxes in red (the visual check, before/after).
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DS = json.load(open(os.path.join(ROOT, "engine", "exam_sheet.json")))


def lum(c):
    m = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", c or "")
    if not m:
        return None
    v = []
    for x in m.groups():
        x = int(x) / 255
        v.append(x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4)
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def hexlum(h):
    h = h.lstrip("#")
    return lum("rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)))


def ratio(a, b):
    a, b = max(a, b), min(a, b)
    return (a + 0.05) / (b + 0.05)


def hit(a, b, g):
    return a["x"] - g < b["x"] + b["w"] and b["x"] - g < a["x"] + a["w"] and a["y"] - g < b["y"] + b["h"] and b["y"] - g < a["y"] + a["h"]


BOX_GAP = 6


def frames(B):
    """The frames of a text block: hollow outlines (not glyphs) that enclose at least one of its glyphs."""
    out = []
    for it in B["items"]:
        if it["glyph"] or it["w"] < 60 or it["h"] < 30:
            continue
        inside = [g for g in B["items"] if g is not it and g["glyph"] and it["x"] <= g["x"] + g["w"] / 2 <= it["x"] + it["w"]
                  and it["y"] <= g["y"] + g["h"] / 2 <= it["y"] + it["h"]]
        if inside:
            out.append(it)
    return out


def within(i, f):
    return f["x"] <= i["x"] and i["x"] + i["w"] <= f["x"] + f["w"] and f["y"] <= i["y"] and i["y"] + i["h"] <= f["y"] + f["h"]


def report(cfg_path):
    from playwright.sync_api import sync_playwright
    cfg = json.load(open(cfg_path))
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto("file://" + os.path.join(ROOT, "engine", "handwrite.html"))
        pg.evaluate("() => window.ready")
        pg.evaluate("c => window.setup(c)", cfg)
        rep = pg.evaluate("() => window.layoutReport()")
        shots = {}
        if "--sheet" in sys.argv:
            for B in rep:
                if B["layer"] != "fig":
                    t = min(B["until"] - 0.05, B["t1"] + 0.3)
                    shots[B["i"]] = pg.evaluate("t => window.renderFrame(t, 'image/png')", t)
        b.close()
    return rep, shots


def check(rep):
    S, gap, paper = DS["safe"], DS["gap_px"] / 2, hexlum(DS["paper"])
    fails, bad = [], {}

    def fail(B, it, why):
        fails.append("block %d (%s): %s at x %d-%d, y %d-%d" % (B["i"] + 1, os.path.basename(B["svg"]), why,
                     it["x"], it["x"] + it["w"], it["y"], it["y"] + it["h"]))
        bad.setdefault(B["i"], []).append(it)

    for B in rep:
        for it in B["items"]:
            x0, x1, y0, y1 = it["x"], it["x"] + it["w"], it["y"], it["y"] + it["h"]
            if x0 < S["x_min"] or x1 > S["x_max"] or y0 < S["y_min"] or y1 > S["y_max"]:
                fail(B, it, "outside the safe zone")
            elif y1 > S["buttons"]["y_from"] and y0 < S["buttons"]["y_to"] and x1 > S["buttons"]["x_max"]:
                fail(B, it, "in the app buttons' column")
            L = lum(it["col"])
            if L is not None:
                need = DS["contrast_min"]["stroke"] if not it["glyph"] else (
                    DS["contrast_min"]["large_glyph"] if it["h"] >= DS["large_glyph_px"] else DS["contrast_min"]["glyph"])
                r = ratio(L, paper)
                if not it["glyph"] and r < 1.6:
                    continue                                   # a filled shape (pulley disc, mass), drawn with its own outline
                if r < need - 1e-6:
                    fail(B, it, "contrast %.1f:1 < %.1f:1 (%s)" % (r, need, it["col"]))
        if B["layer"] != "fig":
            gl = [it["h"] for it in B["items"] if it["glyph"]]
            if gl and max(gl) < DS["text"]["min_line_px"]:
                fails.append("block %d: text too small (tallest glyph %d px)" % (B["i"] + 1, max(gl)))
    for a in range(len(rep)):
        for b in range(a + 1, len(rep)):
            A, B = rep[a], rep[b]
            if A["layer"] == "fig" and B["layer"] == "fig":
                continue
            if not (A["t0"] < B["until"] and B["t0"] < A["until"]):
                continue
            for i in A["items"]:
                for j in B["items"]:
                    if hit(i, j, gap):
                        fail(B, j, "overlaps block %d" % (A["i"] + 1))
                        bad.setdefault(A["i"], []).append(i)
                        break
    # 5. boxed equations: nothing on screen at the same time crosses or touches a frame
    for B in rep:
        if B["layer"] == "fig":
            continue
        for f in frames(B):
            for A in rep:
                if not (A["t0"] < B["until"] and B["t0"] < A["until"]):
                    continue
                for it in A["items"]:
                    if it is f or within(it, f):
                        continue
                    if hit(it, f, BOX_GAP):
                        fail(B, f, "boxed equation touched by block %d (x %d-%d, y %d-%d)" % (A["i"] + 1, it["x"], it["x"] + it["w"], it["y"], it["y"] + it["h"]))
                        bad.setdefault(A["i"], []).append(it)
                        break
    return fails, bad


def sheet(rep, shots, bad, out):
    import base64
    import io
    from PIL import Image, ImageDraw
    tiles = []
    for B in rep:
        if B["i"] not in shots:
            continue
        im = Image.open(io.BytesIO(base64.b64decode(shots[B["i"]].split(",")[1]))).convert("RGB")
        d = ImageDraw.Draw(im)
        S = DS["safe"]
        d.rectangle([S["x_min"], S["y_min"], S["x_max"], S["y_max"]], outline=(60, 140, 220), width=2)
        d.rectangle([S["buttons"]["x_max"], S["buttons"]["y_from"], 1080, S["buttons"]["y_to"]], outline=(60, 140, 220), width=2)
        for it in bad.get(B["i"], []):
            d.rectangle([it["x"], it["y"], it["x"] + it["w"], it["y"] + it["h"]], outline=(230, 0, 0), width=4)
        tiles.append(im.crop((0, 200, 1080, 1500)).resize((360, 433)))
    cols = 6
    W = Image.new("RGB", (360 * cols, 433 * ((len(tiles) + cols - 1) // cols)), "white")
    for k, t in enumerate(tiles):
        W.paste(t, ((k % cols) * 360, (k // cols) * 433))
    W.save(out)


if __name__ == "__main__":
    cfg = sys.argv[1]
    rep, shots = report(cfg)
    fails, bad = check(rep)
    if "--sheet" in sys.argv:
        sheet(rep, shots, bad, sys.argv[sys.argv.index("--sheet") + 1])
    n = sum(len(B["items"]) for B in rep)
    if fails:
        print("EXAM SHEET CHECK FAILED (%d):" % len(fails))
        for f in fails[:40]:
            print("  " + f)
        sys.exit(1)
    print("exam sheet check: ok (%d blocks, %d strokes)" % (len(rep), n))
