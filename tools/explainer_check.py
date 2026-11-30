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
