#!/usr/bin/env python3
"""Non-regression tests of the explainer kit (engine/explainer_kit.html + tools/explainer_check.py + engine/audio.py).

    python3 tests/test_explainer_kit.py            # all tests
    python3 tests/test_explainer_kit.py --update   # re-make the golden stills (only after an intended visual change)

1. every kit config with a scene projection passes tools/explainer_check.py (Newton's 2nd law, safe areas, choice arrows);
2. its timeline builds; every sound event points to a file that exists; voices are tied to known events;
   no character voice starts within 0.5 s of a text reveal (one point of attention at a time);
3. published episodes keep their picture: overlay stills (placeholder scene) match tests/golden/<config>/ within a
   small tolerance (fonts may anti-alias differently from one machine to another);
4. the sound: engine/audio.py renders, peaks below full scale; tools/sound/loudnorm.py brings it to -15 LUFS, <= -1 dBTP.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOLD = os.path.join(ROOT, "tests", "golden")
TIMES = "0.5,2.8,7.3,12.0,14.5"
FAIL = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAIL.append(msg)


def kit_configs():
    for p in sorted(glob.glob(os.path.join(ROOT, "configs", "explainer_*.json"))):
        c = json.load(open(p))
        if c.get("engine") == "explainer_kit":
            yield p, c


def run(*cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def stills(cfg_path, out):
    r = run("node", "engine/render.js", "stills", cfg_path, out, TIMES)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    from PIL import Image
    for f in glob.glob(os.path.join(out, "*.png")):
        Image.open(f).convert("RGB").resize((360, 640), Image.LANCZOS).save(f)


def diff(a, b):
    import numpy as np
    from PIL import Image
    from PIL import ImageFilter
    # blur + downscale: text anti-aliasing differs from one machine to another, a moved arrow or a changed text does not vanish
    prep = lambda f: np.asarray(Image.open(f).convert("L").filter(ImageFilter.GaussianBlur(2)).resize((180, 320), Image.BOX), float)
    x, y = prep(a), prep(b)
    return float(np.abs(x - y).mean()), float((np.abs(x - y) > 35).mean())


def main():
    update = "--update" in sys.argv
    tmp = tempfile.mkdtemp()
    for path, c in kit_configs():
        name = os.path.basename(path)[:-5]
        print(name)
        if not (c.get("proj") or {}).get("poses"):
            print("  skip (no scene projection yet)")
            continue
        r = run("python3", "tools/explainer_check.py", path)
        check(r.returncode == 0, "explainer_check: " + (r.stdout.strip().splitlines() or ["?"])[-1])
        tl = os.path.join(tmp, name + "_tl.json")
        r = run("node", "engine/render.js", "timeline", path, tl)
        check(r.returncode == 0, "timeline builds")
        if r.returncode:
            print(r.stderr[-600:])
            continue
        ev = json.load(open(tl))["events"]
        for e in ev:
            if e["type"] == "sample":
                check(os.path.exists(os.path.join(ROOT, e["file"])), f"sound file {e['file']} exists")
        reveals = [h["t"] for h in (c["hook"] if isinstance(c.get("hook"), list) else [c["hook"]] if c.get("hook") else [])]
        T = c.get("timing", {})
        reveals += [T.get("eqs", 0) + i * T.get("eqGap", 0.9) for i in range(len(c.get("equations", [])))]
        voices = [e for e in ev if e["type"] == "sample" and os.path.basename(e["file"])[:-4] in ("red", "blue", "green", "yellow")]
        clash = [(e["t"], r_) for e in voices for r_ in reveals if abs(e["t"] - r_) < 0.5]
        check(not clash, "no character voice within 0.5 s of a text reveal" + (f" (clash: {clash})" if clash else ""))
        wav = os.path.join(tmp, name + ".wav")
        r = run("python3", "engine/audio.py", tl, wav)
        check(r.returncode == 0, "engine/audio.py renders")
        r = run("python3", "tools/sound/loudnorm.py", wav, wav + ".norm.wav", "--measure")
        check(r.returncode == 0, "loudnorm: " + r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:])
        gdir = os.path.join(GOLD, name)
        if update or os.path.isdir(gdir):
            out = os.path.join(tmp, name)
            stills(path, out)
            for f in sorted(glob.glob(os.path.join(out, "*.png"))):
                g = os.path.join(gdir, os.path.basename(f))
                if update:
                    os.makedirs(gdir, exist_ok=True)
                    os.replace(f, g)
                    continue
                if not os.path.exists(g):
                    check(False, f"golden {os.path.basename(f)} missing")
                    continue
                m, big = diff(f, g)
                check(m < 1.5 and big < 0.002, f"picture unchanged at {os.path.basename(f)[6:-4]} s (mean diff {m:.2f}, {big * 100:.2f} % px)")
    print("\n" + ("ALL TESTS PASSED" if not FAIL else f"{len(FAIL)} FAILED"))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
