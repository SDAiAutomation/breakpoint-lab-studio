"""Pipeline complet.

    python scripts/make_video.py projets/<slug>              # voix + 3D + habillage + montage
    python scripts/make_video.py projets/<slug> --animatic   # sans Blender (test rythme/textes)
    python scripts/make_video.py projets/<slug> --draft      # 3D en demi-résolution, rapide
    options : --voice none|edge|elevenlabs  --engine eevee|cycles  --beats b03,b04  --skip-voice

Blender : variable d'environnement BLENDER (sinon "blender" dans le PATH).
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd):
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--voice")
    ap.add_argument("--engine", default="cycles")
    ap.add_argument("--samples", default="0")
    ap.add_argument("--beats", default="")
    ap.add_argument("--skip-voice", action="store_true")
    a = ap.parse_args()
    py = sys.executable

    if not a.skip_voice:
        cmd = [py, os.path.join(HERE, "voice.py"), a.project]
        if a.voice:
            cmd += ["--engine", a.voice]
        run(cmd)

    if not a.animatic:
        blender = os.environ.get("BLENDER") or shutil.which("blender")
        if not blender:
            sys.exit("Blender introuvable : définir BLENDER=/chemin/vers/blender ou utiliser --animatic")
        cmd = [blender, "-b", "--factory-startup", "-P", os.path.join(HERE, "build_scene.py"), "--",
               a.project, "--engine", a.engine, "--samples", a.samples]
        if a.draft:
            cmd.append("--draft")
        if a.beats:
            cmd += ["--beats", a.beats]
        run(cmd)

    cmd = [py, os.path.join(HERE, "overlays.py"), a.project]
    if a.animatic:
        cmd.append("--animatic")
    run(cmd)
    run([py, os.path.join(HERE, "assemble.py"), a.project])


if __name__ == "__main__":
    main()
