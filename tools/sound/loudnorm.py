#!/usr/bin/env python3
"""Two-pass loudness normalisation of a finished mix (EBU R128 measure, then a linear gain + true-peak limiter).

    python3 tools/sound/loudnorm.py in.wav out.wav [--target -15] [--tp -1.0] [--measure]

Target: -15 LUFS integrated, true peak <= -1 dBTP (Instagram / TikTok / Shorts play phones loud; the platforms turn
louder files down, not quieter ones up). --measure prints the result's loudness and true peak after writing it.
"""
import argparse
import json
import re
import subprocess


def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    s = r[r.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s).group(1))
    return i, tp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--target", type=float, default=-15.0)
    ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--measure", action="store_true")
    a = ap.parse_args()
    i, _ = measure(a.src)
    gain = a.target - i
    lim = 10 ** ((a.tp - 0.3) / 20)                                   # 0.3 dB margin: the limiter works on samples, not true peaks
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-af",
                    f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={lim:.4f}:level=0:attack=1:release=50,aresample=48000",
                    "-c:a", "pcm_s24le", a.dst], check=True)
    i2, tp2 = measure(a.dst)
    if a.measure or True:
        print(json.dumps({"in_lufs": i, "gain_db": round(gain, 2), "out_lufs": i2, "true_peak_dbtp": tp2}))
        print(f"{i2:.1f} LUFS, true peak {tp2:.1f} dBTP" + (" ok" if abs(i2 - a.target) <= 1.0 and tp2 <= a.tp else " OUT OF TARGET"))


if __name__ == "__main__":
    main()
