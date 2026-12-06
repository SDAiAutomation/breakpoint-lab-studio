"""Fonctions partagées (sans dépendance Blender)."""
import json
import os

WORDS_PER_SEC = 2.7


def load_project(project_dir):
    with open(os.path.join(project_dir, "script.json"), encoding="utf-8") as fh:
        proj = json.load(fh)
    proj.setdefault("fps", 30)
    proj.setdefault("resolution", [1080, 1920])
    proj.setdefault("voice", {"engine": "none"})
    ids = [b["id"] for b in proj["beats"]]
    if len(ids) != len(set(ids)):
        raise ValueError("ids de beats en double")
    return proj


def estimate(text, pad=0.25):
    return max(1.2, len(text.split()) / WORDS_PER_SEC + pad)


def beat_durations(project_dir, proj):
    """Durée de chaque beat : timings.json (voix réelle) sinon estimation, sinon `duration` forcée."""
    path = os.path.join(project_dir, "build", "timings.json")
    timings = {}
    if os.path.exists(path):
        with open(path) as fh:
            timings = json.load(fh)["beats"]
    pad = proj["voice"].get("pad", 0.25)
    out = {}
    for b in proj["beats"]:
        if "duration" in b:
            out[b["id"]] = float(b["duration"])
        elif b["id"] in timings:
            out[b["id"]] = timings[b["id"]]["dur"]
        else:
            out[b["id"]] = estimate(b.get("text", ""), pad)
    return out
