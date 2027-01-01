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
    return eval(expr, {"__builtins__": {}, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "pi": math.pi, "exp": math.exp, "log": math.log, "tan": math.tan, "atan": math.atan}, dict(env))


def solve(P, env):
    """the equations are linear in the unknowns: build A x = b by finite differences, solve by Gaussian elimination;
    "nonlinear": true (exp, log...): Newton's method from "guess" (each step is the same linear solve)"""
    if P.get("nonlinear"):
        U = P["unknowns"]
        x = {u: ev(P.get("guess", {}).get(u, "1"), env) for u in U}
        for _ in range(100):
            f = [ev(e, dict(env, **x)) for e in P["equations"]]
            J = []
            for i, e in enumerate(P["equations"]):
                row = []
                for u in U:
                    h = 1e-7 * max(1.0, abs(x[u]))
                    row.append((ev(e, dict(env, **dict(x, **{u: x[u] + h}))) - f[i]) / h)
                J.append(row)
            d = solve({"unknowns": U, "equations": None, "_A": J, "_b": [-v for v in f]}, {})
            if d is None:
                return None
            x = {u: x[u] + d[u] for u in U}
            if max(abs(d[u]) for u in U) < 1e-12 * max(1.0, max(abs(v) for v in x.values())):
                break
        return x
    U, E = P["unknowns"], P["equations"]
    if "_A" in P:
        A, b = P["_A"], P["_b"]
        n = len(U)
        M = [A[i] + [b[i]] for i in range(n)]
        return _gauss(U, M)
    z = dict(env, **{u: 0.0 for u in U})
    b = [-ev(e, z) for e in E]
    A = [[ev(e, dict(z, **{u: 1.0})) + b[i] for u in U] for i, e in enumerate(E)]
    n = len(U)
    M = [A[i] + [b[i]] for i in range(n)]
    return _gauss(U, M)


def _gauss(U, M):
    n = len(U)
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
            tol = A.get("tol", 0) * abs(s[u]) or 1e-6          # "tol": relative tolerance for a rounded answer (e.g. 0.005 = 0.5 %)
            if u in A and abs(s[u] - ev(A[u], e)) > tol:
                fail("answer: %s = %.4g, stated %s" % (u, s[u], A[u]))
        ch = ex_cfg.get("choices")
        if ch:
            vals = A.get("choice_values") or [ev(re.sub(r"(\d)([a-zA-Z(])", r"\1*\2", c), e) for c in ch]       # "2g/5" -> 2*g/5
            u = [k for k in P["result"] if k in A][0]
            tl = A.get("tol", 0) * abs(s[u]) or 1e-6
            right = [i for i, v in enumerate(vals) if abs(v - s[u]) < tl]
            if len(right) != 1:
                fail("choices %s: %d match the answer (need exactly 1)" % (ch, len(right)))
            elif "choice" in A and chr(65 + right[0]) != A["choice"]:
                fail("choices: the right one is %s, the solution says %s" % (chr(65 + right[0]), A["choice"]))
    case = env_for(P, P.get("case"))
    sc = solve(P, case)
    drawn, dvec = {}, {}
    D = {"up": (0, -1), "down": (0, 1)}
    if motion:
        for v in motion["vectors"]:
            if "rot" in v:                                       # a curved arrow: its sense (+1 clockwise on screen)
                dvec[v["name"]] = ("rot", v["rot"]); drawn[v["name"]] = "rot"; continue
            dvec[v["name"]] = (v["dx"], v["dy"]) if "dx" in v else D[v["dir"]]
            drawn[v["name"]] = v.get("dir") or ("down" if dvec[v["name"]][1] > 0 else "up")
        for name, V in P.get("vectors", {}).items():
            if name not in drawn:
                fail("vector %s is in the physics but not drawn on the exercise figure (every unknown on the figure)" % name)
                continue
            real = motion["motion"].get(V["body"])
            if dvec[name][0] == "rot":
                if not real or real.get("rot", 0) * dvec[name][1] <= 0:
                    fail("curved arrow %s turns %s, but %s turns %s in the animation" % (name, dvec[name][1], V["body"], (real or {}).get("rot")))
            elif isinstance(real, dict):
                rv = (real["dx"], real["dy"])
                if dvec[name][0] * rv[0] + dvec[name][1] * rv[1] <= 0.2:
                    fail("vector %s drawn (%.2f, %.2f) on the exercise, but %s moves (%.2f, %.2f) in the animation" % (name, dvec[name][0], dvec[name][1], V["body"], rv[0], rv[1]))
            elif real and drawn[name] != real:
                fail("vector %s drawn %s on the exercise, but %s moves %s in the animation" % (name, drawn[name], V["body"], real))
            if sc and V.get("unknown") and sc[V["unknown"]] < 0:
                fail("vector %s: the solved %s = %.3g is negative along the drawn arrow (draw it the way it really goes)" % (name, V["unknown"], sc[V["unknown"]]))
    if so_cfg and so_cfg.get("tex"):
        tex = open(os.path.join(ROOT, so_cfg["tex"])).read()
        ydown = "physics-check: y-down" in tex          # figure drawn in the engine's px (y down) instead of cm (y up)
        for m in re.finditer(r"\\draw\[F,acc\]\s*\(([-\d.]+),([-\d.]+)\)\s*--\s*\(([-\d.]+),([-\d.]+)\);\s*\\node[^{]*\{\$([a-z](?:_\d)?)", tex):
            x0, y0, x1, y1, name = float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)
            dx, dy = x1 - x0, (y1 - y0) if ydown else (y0 - y1)
            l = math.hypot(dx, dy) or 1
            if name in dvec and (dx * dvec[name][0] + dy * dvec[name][1]) / l <= 0.2:
                fail("solution figure: %s points (%.2f, %.2f), the exercise draws it (%.2f, %.2f)" % (name, dx / l, dy / l, dvec[name][0], dvec[name][1]))
            elif name not in dvec and motion and name != "alpha":
                fail("solution figure: %s is drawn but not on the exercise figure" % name)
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
