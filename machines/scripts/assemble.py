"""Montage final : vidéo muette + voix calées par beat + musique + bruitages.

    python scripts/assemble.py projets/<slug>

Sortie : projets/<slug>/build/<slug>.mp4
- musique : champ "music" (chemin relatif au dossier du skill ou du projet), mixée à -22 dB
- bruitage par beat : "sfx": {"file": "assets/sfx/impact.wav", "at": 0.5, "gain": -6}
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import load_project, beat_durations  # noqa: E402


def resolve(path, project):
    for base in (project, ROOT):
        p = os.path.join(base, path)
        if os.path.exists(p):
            return p
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    a = ap.parse_args()
    proj = load_project(a.project)
    build = os.path.join(a.project, "build")
    with open(os.path.join(build, "timings.json")) as fh:
        timings = json.load(fh)["beats"]
    durs = beat_durations(a.project, proj)
    total = sum(durs.values())

    inputs = ["-i", os.path.join(build, "video_silent.mp4")]
    filters, mix = [], []
    t = 0.0
    idx = 1
    for b in proj["beats"]:
        tb = timings.get(b["id"])
        if tb:
            inputs += ["-i", os.path.join(a.project, tb["audio"])]
            ms = int(t * 1000)
            filters.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{idx}]")
            mix.append(f"[v{idx}]")
            idx += 1
        sfxs = b.get("sfx") or []
        if isinstance(sfxs, dict):
            sfxs = [sfxs]
        for sfx in sfxs:
            p = resolve(sfx["file"], a.project) or resolve(os.path.join("build", sfx["file"]), a.project)
            if p:
                inputs += ["-i", p]
                ms = int((t + sfx.get("at", 0.0) * durs[b["id"]]) * 1000)
                filters.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
                               f"volume={sfx.get('gain', -6)}dB,adelay={ms}|{ms}[s{idx}]")
                mix.append(f"[s{idx}]")
                idx += 1
            else:
                print(f"  ! bruitage introuvable : {sfx['file']}")
        t += durs[b["id"]]


    music = resolve(proj["music"], a.project) if proj.get("music") else None
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        filters.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,volume=-22dB,"
                       f"afade=t=out:st={max(0, total - 1.5):.2f}:d=1.5[m]")
        mix.append("[m]")
        idx += 1

    out = os.path.join(build, f"{proj.get('slug', 'video')}.mp4")
    if mix:
        filters.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,"
                       f"atrim=0:{total:.3f},alimiter=limit=0.95[aout]")
        cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filters),
               "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
               "-t", f"{total:.3f}", "-movflags", "+faststart", out]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-c:v", "copy", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(f"-> {out}  ({total:.1f} s)")


if __name__ == "__main__":
    main()
