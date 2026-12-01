#!/usr/bin/env python3
"""Physics and layout check of an explainer built with the kit (engine "explainer_kit"), run before any render.

    python3 tools/explainer_check.py configs/explainer_03_elevator_en.json

Physics (from the config's numbers, the same ones the engine draws the arrows from):
  - every force has a source-backed name, a symbol, a direction and a magnitude >= 0 in every phase;
  - for every body and every phase: the sum of its forces = m · a (Newton's 2nd law), within 1e-6;
  - every acceleration arrow points the same way as its body's a (or is zero when a = 0);
  - the config has a source and a sources_detail (the law named on screen).
Layout (from proj.json, every 5th pose): anchors and arrow tips inside the scene area (x 40-1040, y 600-1440), bodies
off the app's right-hand buttons (x > 864 between y 900 and 1440).
Exit code 1 with the list of problems if anything fails.
"""
import json
import math
import sys


def ev(expr, v):
    if isinstance(expr, (int, float)):
        return float(expr)
    return float(eval(str(expr), {"__builtins__": {}, "math": math, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos,
                                   "tan": math.tan, "pi": math.pi}, dict(v)))


def phases(cfg):
    ph = (cfg.get("physics") or {}).get("phases") or [{"t0": 0, "t1": (cfg.get("timing") or {}).get("end", 12)}]
    base = {k: v for k, v in (cfg.get("physics") or {}).items() if k != "phases"}
    for p in ph:
        v = dict(base)
        v.update({k: x for k, x in p.items() if isinstance(x, (int, float)) and k not in ("t0", "t1")})
        yield p, v


def unit(d):
    l = math.hypot(d[0], d[1]) or 1.0
    return d[0] / l, d[1] / l


def check(cfg):
    errs = []
    F = {f.get("id", f"#{i}"): f for i, f in enumerate(cfg.get("forces") or [])}
    if not F:
        errs.append("no forces")
    for fid, f in F.items():
        for key in ("at", "dir", "mag", "col", "name", "sym"):
            if key not in f:
                errs.append(f"force {fid}: missing '{key}'")
    if not cfg.get("source") or not cfg.get("sources_detail"):
        errs.append("source / sources_detail missing")
    for p, v in phases(cfg):
        tag = p.get("label") or f"t {p.get('t0', 0)}-{p.get('t1', '')}"
        if p.get("check") is False:                                      # a phase without arrows (e.g. the spring's push)
            continue
        for fid, f in F.items():
            try:
                m = ev(f["mag"], v)
            except Exception as e:                                       # noqa: BLE001
                errs.append(f"[{tag}] force {fid}: cannot evaluate '{f.get('mag')}': {e}")
                continue
            if m < -1e-9:
                errs.append(f"[{tag}] force {fid}: magnitude {m:.3f} < 0 (flip its direction instead)")
        for b in cfg.get("bodies") or []:
            sx = sy = 0.0
            for fid in b["forces"]:
                f = F.get(fid)
                if f is None:
                    errs.append(f"body {b['at']}: unknown force '{fid}'")
                    continue
                ux, uy = unit(f["dir"])
                m = ev(f["mag"], v)
                sx, sy = sx + m * ux, sy + m * uy
            mass = ev(b["m"], v)
            ax, ay = (ev(x, v) for x in b["a"])
            if abs(sx - mass * ax) > 1e-6 or abs(sy - mass * ay) > 1e-6:
                errs.append(f"[{tag}] body {b['at']}: sum of forces ({sx:.4f}, {sy:.4f}) != m·a ({mass * ax:.4f}, {mass * ay:.4f})")
            for A in cfg.get("accel") or []:
                if A["at"] != b["at"]:
                    continue
                ux, uy = unit(A["dir"])
                a_arrow = ev(A["mag"], v)
                if abs(a_arrow * ux - ax) > 1e-6 or abs(a_arrow * uy - ay) > 1e-6:
                    errs.append(f"[{tag}] accel arrow on {b['at']} ({a_arrow * ux:.3f}, {a_arrow * uy:.3f}) != body a ({ax:.3f}, {ay:.3f})")
    # answer arrows (hook "choices"): two opposite directions, the right one = the direction of the force asked about
    H = cfg.get("hook")
    H0 = (H[0] if isinstance(H, list) else H) if H else None
    ch = (H0 or {}).get("choices")
    if ch:
        dirs = [unit(d) for d in ch.get("dirs", [])]
        if len(dirs) != 2:
            errs.append("choices: exactly two arrows")
        else:
            if abs(dirs[0][0] * dirs[1][0] + dirs[0][1] * dirs[1][1] + 1) > 1e-6:
                errs.append("choices: the two arrows must point in opposite directions")
            fid, ans = ch.get("force"), ch.get("answer")
            if fid not in F or ans not in (0, 1):
                errs.append("choices: 'force' must name a force and 'answer' be 0 or 1")
            else:
                ph = next((p for p, v in phases(cfg) if p.get("t0", 0) <= H0["t"] < p.get("t1", 1e9)), None)
                v = next((v for p, v in phases(cfg) if p is ph), dict(cfg.get("physics") or {}))
                fd = unit(F[fid]["dir"])
                if ev(F[fid]["mag"], v) <= 0:
                    errs.append(f"choices: force {fid} is zero when the answer is revealed")
                elif abs(fd[0] * dirs[ans][0] + fd[1] * dirs[ans][1] - 1) > 1e-6:
                    errs.append(f"choices: the right arrow ({ans}) does not point along force {fid}")
    # layout
    P = (cfg.get("proj") or {}).get("poses") or {}
    if not P:
        errs.append("proj.poses missing (run the scene with --proj-only or a stills run first)")
    u = cfg.get("unit", 100)
    bodies = {b["at"] for b in cfg.get("bodies") or []}
    for key in sorted(P)[::5]:
        e = P[key]
        for name, (x, y) in e.items():
            if name.startswith("_"):                                     # helper points (dimension ends): checked on the stills
                continue
            if not (40 <= x <= 1040 and 600 <= y <= 1440):
                errs.append(f"{key}: anchor {name} at ({x:.0f}, {y:.0f}) outside the scene area")
            if name in bodies and x > 864 and 900 <= y <= 1440:
                errs.append(f"{key}: body {name} under the app buttons (x {x:.0f})")
        t = int(key[1:]) / 30.0
        ph = next((p for p, _ in phases(cfg) if p.get("t0", 0) <= t < p.get("t1", 1e9)), None)
        v = next((v for p, v in phases(cfg) if p is ph), dict(cfg.get("physics") or {}))
        if ph is not None and ph.get("check") is False:
            continue
        for fid, f in F.items():
            if f["at"] not in e:
                continue
            x, y = e[f["at"]]
            ux, uy = unit(f["dir"])
            L = abs(ev(f["mag"], v)) * f.get("u", u)
            tx, ty = x + ux * L, y - uy * L
            if not (40 <= tx <= 1040 and 600 <= ty <= 1440):
                errs.append(f"{key}: tip of {fid} at ({tx:.0f}, {ty:.0f}) outside the scene area")
    # answer arrows on screen: each arrow + its label inside the scene area while they show (until the first reveal)
    if ch and P:
        gap, L = ch.get("gap", 40), ch.get("len", 150)
        ox, oy = ch.get("at_px", [0, 0])
        for key in sorted(P):
            t = int(key[1:]) / 30.0
            if t < ch.get("from", 0.2) or t > H0["t"] + 0.7 or ch.get("at") not in P[key]:
                continue
            x, y = P[key][ch["at"]]
            for i, (dx, dy) in enumerate(ch["dirs"]):
                ux, uy = unit([dx, dy])
                tip = (x + ox + ux * (gap + L + 56), y + oy - uy * (gap + L + 56))
                half = 26 * len(ch["labels"][i]) / 2                                     # label ~26 px per letter at 44 px
                if not (40 <= tip[0] - half and tip[0] + half <= 1040 and 600 <= tip[1] - 22 and tip[1] + 22 <= 1440):
                    errs.append(f"{key}: answer arrow '{ch['labels'][i]}' outside the scene area ({tip[0]:.0f}, {tip[1]:.0f})")
    return errs


def main():
    cfg = json.load(open(sys.argv[1]))
    errs = check(cfg)
    if errs:
        print("explainer check FAILED:")
        for e in dict.fromkeys(errs):
            print("  -", e)
        sys.exit(1)
    n = len(list(phases(cfg)))
    print(f"explainer check OK: {len(cfg.get('forces') or [])} forces, {len(cfg.get('bodies') or [])} bodies, {n} phase(s), "
          f"Newton's 2nd law holds in every phase, layout inside the safe area")


if __name__ == "__main__":
    main()
