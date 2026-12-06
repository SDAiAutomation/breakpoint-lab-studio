"""Voix off : un fichier audio par beat + build/timings.json.

    python scripts/voice.py projets/<slug> [--engine elevenlabs|edge|none] [--force]

- elevenlabs : ELEVENLABS_API_KEY dans l'environnement, voice.voice_id dans script.json
- edge       : pip install edge-tts (gratuit), voice.voice_id = ex. "en-US-GuyNeural"
- none       : silence, durée estimée (pour tester le rythme)
Les fichiers déjà générés pour un texte identique sont réutilisés (cache).
"""
import argparse
import asyncio
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_project, estimate  # noqa: E402


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def tts_elevenlabs(text, path, voice):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY manquante")
    vid = voice.get("voice_id") or sys.exit("voice.voice_id manquant dans script.json")
    body = json.dumps({
        "text": text,
        "model_id": voice.get("model_id", "eleven_multilingual_v2"),
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "speed": voice.get("speed", 1.0)},
    }).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128",
        data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as fh:
        fh.write(r.read())


def tts_edge(text, path, voice):
    import edge_tts
    speed = voice.get("speed", 1.0)
    rate = f"{round((speed - 1) * 100):+d}%"
    asyncio.run(edge_tts.Communicate(text, voice.get("voice_id", "en-US-GuyNeural"), rate=rate).save(path))


def silence(path, dur):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{dur:.3f}", "-c:a", "libmp3lame", "-q:a", "6", path], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--engine")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    proj = load_project(a.project)
    voice = proj["voice"]
    engine = a.engine or voice.get("engine", "none")
    pad = voice.get("pad", 0.25)
    vdir = os.path.join(a.project, "build", "voice")
    os.makedirs(vdir, exist_ok=True)
    tpath = os.path.join(a.project, "build", "timings.json")
    old = {}
    if os.path.exists(tpath):
        with open(tpath) as fh:
            old = json.load(fh).get("beats", {})

    beats, t = {}, 0.0
    for b in proj["beats"]:
        text = b.get("text", "").strip()
        h = hashlib.sha1(f"{engine}|{voice.get('voice_id')}|{voice.get('speed', 1)}|{text}".encode()).hexdigest()[:12]
        path = os.path.join(vdir, b["id"] + ".mp3")
        cached = (not a.force and old.get(b["id"], {}).get("hash") == h and os.path.exists(path))
        if not cached:
            if engine == "none" or not text:
                silence(path, max(0.1, estimate(text, 0) if text else 0.5))
            elif engine == "elevenlabs":
                tts_elevenlabs(text, path, voice)
            elif engine == "edge":
                tts_edge(text, path, voice)
            else:
                sys.exit(f"moteur inconnu : {engine}")
            print(f"  voix {b['id']} : {text[:60]}")
        speech = probe(path)
        dur = float(b["duration"]) if "duration" in b else max(1.0, speech + pad)
        beats[b["id"]] = {"start": round(t, 3), "dur": round(dur, 3), "speech": round(speech, 3),
                          "audio": os.path.relpath(path, a.project), "hash": h}
        t += dur
    with open(tpath, "w") as fh:
        json.dump({"engine": engine, "total": round(t, 3), "beats": beats}, fh, indent=1)
    print(f"durée totale : {t:.1f} s ({len(beats)} beats)")


if __name__ == "__main__":
    main()
