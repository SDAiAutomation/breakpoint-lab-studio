#!/usr/bin/env python3
"""Physics check of an Exam Sheet episode (exercise + solution) before any render.

    python3 tools/physics_check.py configs/<exercise>.json [configs/<solution>.json]

The exercise config's "physics" block is the single source (equations shown on screen, result, limits, answer,
vectors). Checks:
  1. the equations (each = 0) solved numerically for random parameters give the stated result (catches a sign error);
  2. the limit cases hold (e.g. m2 = 0: free fall);
  3. the answer: the stated value for the case, and the right choice letter among cfg.choices (the others differ);
  4. directions: every vector drawn on the exercise figure points the way its body really moves in the animation,
     and the solved value is positive along it (a vector drawn against the motion fails);
  5. the solution's LaTeX: every acceleration arrow (\\draw[F,acc] ... {$a_i...$}) points the same way as on the
     exercise figure.
Exit code 1 on any failure (tools/merge_parts.sh runs it first).
"""
import json
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []


def fail(m):
    FAILS.append(m)


def ev(expr, env):
    return eval(expr, {"__builtins__": {}, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "pi": math.pi}, dict(env))


def solve(P, env):
    """the equations are linear in the unknowns: build A x = b by finite differences, solve by Gaussian elimination"""
    U, E = P["unknowns"], P["equations"]
    z = dict(env, **{u: 0.0 for u in U})
    b = [-ev(e, z) for e in E]
    A = [[ev(e, dict(z, **{u: 1.0})) + b[i] for u in U] for i, e in enumerate(E)]
    n = len(U)
    M = [A[i] + [b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            return None
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [M[r][k] - f * M[c][k] for k in range(n + 1)]
    return {U[i]: M[i][n] / M[i][i] for i in range(n)}


def env_for(P, sets, rnd=None):
    e = {}
    for k, v in P["params"].items():
        e[k] = (rnd.uniform(*v) if rnd else (v[0] + v[1]) / 2) if isinstance(v, list) else v
    for k, v in (sets or {}).items():
        e[k] = ev(str(v), e)
    return e


def check(ex_cfg, so_cfg=None, motion=None):
    P = ex_cfg["physics"]
    rnd = random.Random(6)
    for _ in range(20):
        e = env_for(P, None, rnd)
        s = solve(P, e)
        if s is None:
            fail("equations: singular system")
            break
        for u, expr in P["result"].items():
            want = ev(expr, e)
            if abs(s[u] - want) > 1e-6 * max(1, abs(want)):
                fail("equations give %s = %.4g, the stated result %s gives %.4g (m1=%.2f m2=%.2f)" % (u, s[u], expr, want, e.get("m1", 0), e.get("m2", 0)))
                break
    for L in P.get("limits", []):
        e = env_for(P, L["set"])
        s = solve(P, e)
        for u in P["result"]:
            if u in L and s and abs(s[u] - ev(L[u], e)) > 1e-6:
                fail("limit %s (%s): %s = %.4g, expected %s" % (L["set"], L.get("why", ""), u, s[u], L[u]))
    A = P.get("answer")
    if A:
        e = env_for(P, A["set"])
        s = solve(P, e)
        for u in P["result"]:
            if u in A and abs(s[u] - ev(A[u], e)) > 1e-6:
                fail("answer: %s = %.4g, stated %s" % (u, s[u], A[u]))
        ch = ex_cfg.get("choices")
        if ch:
            vals = [ev(re.sub(r"(\d)([a-zA-Z(])", r"\1*\2", c), e) for c in ch]       # "2g/5" -> 2*g/5
            u = [k for k in P["result"] if k in A][0]
            right = [i for i, v in enumerate(vals) if abs(v - s[u]) < 1e-6]
            if len(right) != 1:
                fail("choices %s: %d match the answer (need exactly 1)" % (ch, len(right)))
            elif "choice" in A and chr(65 + right[0]) != A["choice"]:
                fail("choices: the right one is %s, the solution says %s" % (chr(65 + right[0]), A["choice"]))
    case = env_for(P, P.get("case"))
    sc = solve(P, case)
    drawn = {}
    if motion:
        for v in motion["vectors"]:
            drawn[v["name"]] = v["dir"]
        for name, V in P.get("vectors", {}).items():
            if name not in drawn:
                fail("vector %s is in the physics but not drawn on the exercise figure (every unknown on the figure)" % name)
                continue
            real = motion["motion"].get(V["body"])
            if real and drawn[name] != real:
                fail("vector %s drawn %s on the exercise, but %s moves %s in the animation" % (name, drawn[name], V["body"], real))
            if sc and sc[V["unknown"]] < 0:
                fail("vector %s: the solved %s = %.3g is negative along the drawn arrow (draw it the way it really goes)" % (name, V["unknown"], sc[V["unknown"]]))
    if so_cfg and so_cfg.get("tex"):
        tex = open(os.path.join(ROOT, so_cfg["tex"])).read()
        for m in re.finditer(r"\\draw\[F,acc\]\s*\(([-\d.]+),([-\d.]+)\)\s*--\s*\(([-\d.]+),([-\d.]+)\);\s*\\node[^{]*\{\$(a_\d)", tex):
            y0, y1, name = float(m.group(2)), float(m.group(4)), m.group(5)
            d = "up" if y1 > y0 else "down"
            if name in drawn and drawn[name] != d:
                fail("solution figure: %s points %s, the exercise draws it %s" % (name, d, drawn[name]))
    return FAILS


def motion_of(cfg_path):
    from playwright.sync_api import sync_playwright
    cfg = json.load(open(cfg_path))
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = b.new_page()
        pg.goto("file://" + os.path.join(ROOT, "engine", "figure.html"))
        pg.evaluate("() => window.ready")
        pg.evaluate("c => window.setup(c)", cfg)
        r = pg.evaluate("() => window.physicsReport()")
        b.close()
    return r


if __name__ == "__main__":
    ex = json.load(open(sys.argv[1]))
    so = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
    if "physics" not in ex:
        print("physics check: no physics block in %s" % sys.argv[1])
        sys.exit(1)
    check(ex, so, motion_of(sys.argv[1]))
    if FAILS:
        print("PHYSICS CHECK FAILED (%d):" % len(FAILS))
        for f in FAILS:
            print("  " + f)
        sys.exit(1)
    print("physics check: ok")
