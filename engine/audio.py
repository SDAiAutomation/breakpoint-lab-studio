"""Procedural sound for a Contrôle Qualité episode, driven by the engine timeline.

    python qc/audio.py timeline.json out.wav

Events (from qc/engine.html buildTimeline): round, approach, ramp, ok, question,
break (material/kind), stamp (green/red), card, explain, cta;
drop engine: drop, land (heavy/light, speed), pump;
snap engine: snap (n breaks, speed), bend, twist;
impact engine: scratch, swing, clank, shatter (speed);
geyser engine: fizz (t0, t1, gain).
"""
import json
import sys

import numpy as np
from scipy.signal import lfilter

SR = 44100


def lp(x, a):
    return lfilter([a], [1, -(1 - a)], x)


def env(n, att, dec):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(att, 1e-4)) * np.exp(-t / dec)


def sm(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


_SAMPLES = {}


def load_sample(path):
    """mono float -1..1 at SR (any format ffmpeg reads), cached"""
    if path not in _SAMPLES:
        import subprocess
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                             check=True, capture_output=True).stdout
        _SAMPLES[path] = np.frombuffer(raw, dtype=np.int16).astype(float) / 32768.0
    return _SAMPLES[path]


def main(tl_path, out_path):
    tl = json.load(open(tl_path, encoding="utf-8"))
    dur = float(tl["duration"])
    n_all = int(dur * SR)
    out = np.zeros(n_all)
    side = np.zeros(n_all)                                         # stereo: L = out + side, R = out - side (pan -1..1)
    tt = np.arange(n_all) / SR
    rng = np.random.default_rng(11)

    def add(sig, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        j = min(n_all, i + len(sig))
        if 0 <= i < n_all:
            out[i:j] += gain * sig[: j - i]
            if pan:
                side[i:j] += 0.6 * pan * gain * sig[: j - i]

    def noise(sec):
        return rng.standard_normal(int(sec * SR))

    out += lp(rng.standard_normal(n_all), 0.02) * 0.02          # room tone
    load = np.zeros(n_all)                                        # normalised load 0..1 over time
    motor_on = np.zeros(n_all)
    for e in tl["events"]:
        if e["type"] == "approach":
            m = (tt >= e["t0"]) & (tt < e["t1"])
            motor_on[m] = 1
        if e["type"] == "ramp":
            m = (tt >= e["t0"]) & (tt < e["t1"])
            motor_on[m] = 1
            prev = 0.0 if e["from"] == 0 else e["frac"] * e["from"] / max(e["to"], 1e-9)
            load[m] = prev + (e["frac"] - prev) * sm(e["t0"], e["t1"], tt[m])
    # hold the load between ramps until the break
    breaks = [e["t"] for e in tl["events"] if e["type"] == "break"]
    rounds = [e["t"] for e in tl["events"] if e["type"] == "round"]
    for i, r0 in enumerate(rounds):
        b = breaks[i] if i < len(breaks) else dur
        seg = (tt >= r0) & (tt < b)
        idx = np.where(seg)[0]
        cur = 0.0
        for k in idx:
            if load[k] > 0:
                cur = load[k]
            else:
                load[k] = cur
    act = lp(motor_on, 0.0015)
    f = 50 + 45 * load
    ph = 2 * np.pi * np.cumsum(f) / SR
    motor = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph + 0.3)
    hiss = lp(rng.standard_normal(n_all), 0.25) * 0.35
    out += act * (motor * 0.15 + hiss * 0.1)
    held = lp((load > 0).astype(float), 0.001)
    out += held * np.sin(2 * np.pi * 46 * tt) * 0.05 * (0.4 + load)

    for e in tl["events"]:
        ty = e["type"]
        if ty == "round":
            s = lp(noise(0.5), 0.12) * np.sin(np.pi * np.arange(int(0.5 * SR)) / (0.5 * SR))
            add(s, e["t"], 0.3)
        elif ty == "approach":
            n = int(0.4 * SR)
            t = np.arange(n) / SR
            add(np.sin(2 * np.pi * (110 - 40 * t) * t) * env(n, 0.002, 0.08) + rng.standard_normal(n) * env(n, 0.0005, 0.01) * 0.5, e["t1"], 0.5)
        elif ty == "ok":
            n = int(0.6 * SR)
            t = np.arange(n) / SR
            add((np.sin(2 * np.pi * 1318.5 * t) + 0.6 * np.sin(2 * np.pi * 1975.5 * t)) * env(n, 0.003, 0.16), e["t"], 0.17)
        elif ty == "question":
            k = 0
            t0 = e["t0"] + 0.05
            while t0 < e["t1"] - 0.1:
                n = int(0.05 * SR)
                t = np.arange(n) / SR
                add(np.sin(2 * np.pi * (2400 if k % 2 == 0 else 1800) * t) * env(n, 0.0005, 0.008), t0, 0.33)
                t0 += 0.25
                k += 1
            q = (tt > e["t0"]) & (tt < e["t1"])
            out[q] += np.sin(2 * np.pi * (60 + 30 * sm(e["t0"], e["t1"], tt[q])) * tt[q]) * 0.08 * sm(e["t0"], e["t1"], tt[q])
        elif ty == "go":                                           # start gate
            m = int(0.25 * SR)
            tm = np.arange(m) / SR
            add(np.sin(2 * np.pi * 1760 * tm) * env(m, 0.002, 0.08), e["t"], 0.3)
            add(lp(rng.standard_normal(int(0.05 * SR)), 0.5) * env(int(0.05 * SR), 0.0005, 0.01), e["t"], 0.5)
        elif ty == "race":                                         # balls rolling: rumble that grows with speed
            t0, t1, sp = e["t0"], e["t1"], e.get("speed", 1)
            m = (tt >= t0) & (tt < t1 + 0.05)
            k = np.clip((tt[m] - t0) / max(t1 - t0, 1e-3), 0, 1)
            a = 0.02 if sp == 1 else 0.008                         # slow motion: deeper rumble
            out[m] += lp(rng.standard_normal(int(m.sum())), a) * (0.25 + 0.75 * k) * 2.2
            for j, tf in enumerate(sorted(e["finishes"])):
                mm = int(0.5 * SR)
                tm = np.arange(mm) / SR
                f0 = (1318.5, 1046.5, 880.0)[min(j, 2)] * (1 if sp == 1 else 0.5)
                add(np.sin(2 * np.pi * f0 * tm) * env(mm, 0.002, 0.15) + 0.4 * np.sin(4 * np.pi * f0 * tm) * env(mm, 0.002, 0.06), tf, 0.22)
        elif ty == "fizz":                                         # geyser engine: CO2 rushing out (hiss + gurgle)
            m = (tt >= e["t0"]) & (tt < e["t1"])
            k = (tt[m] - e["t0"]) / max(e["t1"] - e["t0"], 1e-3)
            nz = rng.standard_normal(int(m.sum()))
            hiss = nz - lp(nz, 0.25)
            env_ = np.minimum(1, k / 0.04) * (1 - k) ** 0.8
            gurgle = np.sin(2 * np.pi * (90 + 40 * np.sin(2 * np.pi * 6 * tt[m])) * tt[m])
            out[m] += (hiss * 0.30 + lp(nz, 0.05) * 0.5 + gurgle * 0.06) * env_ * e.get("gain", 1)
        elif ty == "scratch":                                      # impact engine: diamond point scraping steel
            m = (tt >= e["t0"]) & (tt < e["t1"])
            k = (tt[m] - e["t0"]) / max(e["t1"] - e["t0"], 1e-3)
            nz = rng.standard_normal(int(m.sum()))
            hi = nz - lp(nz, 0.45)
            a = np.minimum(1, k / 0.05) * np.minimum(1, (1 - k) / 0.05)
            out[m] += (hi * 0.22 + np.sin(2 * np.pi * (3100 + 400 * np.sin(2 * np.pi * 7 * tt[m])) * tt[m]) * 0.05) * a
        elif ty == "swing":                                        # impact engine: hammer released, short whoosh
            n = int(0.2 * SR)
            add(lp(rng.standard_normal(n), 0.08) * env(n, 0.06, 0.08), e["t"], 0.35)
        elif ty == "clank":                                        # impact engine: steel on steel
            sp = e.get("speed", 1); slow = 1.0 / max(sp, 0.1)
            n = int(1.2 * slow ** 0.5 * SR); tm = np.arange(n) / SR
            ring = sum(np.sin(2 * np.pi * f / slow ** 0.4 * tm) * w for f, w in ((1250, 0.5), (2730, 0.35), (4210, 0.2)))
            add(ring * env(n, 0.0005, 0.25 * slow ** 0.5), e["t"], 0.45)
            k = int(0.03 * slow * SR); cl = rng.standard_normal(k)
            add(cl * env(k, 0.0002, 0.006 * slow), e["t"], 1.0)
            m2 = int(0.3 * SR); t2 = np.arange(m2) / SR
            add(np.sin(2 * np.pi * 70 * t2) * env(m2, 0.001, 0.08), e["t"], 0.6)
        elif ty == "shatter":                                      # impact engine: diamond splitting, tinkling shards
            sp = e.get("speed", 1); slow = 1.0 / max(sp, 0.1)
            k = int(0.012 * slow * SR); cl = rng.standard_normal(k); cl = cl - lp(cl, 0.4)
            add(cl * env(k, 0.0001, 0.003 * slow), e["t"], 1.4)
            m2 = int(0.3 * SR); t2 = np.arange(m2) / SR
            add(np.sin(2 * np.pi * 70 * t2) * env(m2, 0.001, 0.08), e["t"], 0.5)
            for j in range(14):                                    # shards landing on the steel bench
                tj = e["t"] + (0.12 + 0.05 * j + 0.02 * rng.random()) * slow
                q = int(0.08 * SR); tq = np.arange(q) / SR; f = (4200 + 2600 * rng.random()) / slow ** 0.3
                add(np.sin(2 * np.pi * f * tq) * env(q, 0.0002, 0.02), tj, 0.10 * (1 - j / 16))
        elif ty == "snap":                                         # snap engine: dry spaghetti cracking
            sp = e.get("speed", 1)
            slow = 1.0 / max(sp, 0.1)                              # slow motion: longer, lower, cracks spread apart
            def crack(t0, gain):
                n = int(0.004 * slow * SR) + 8
                cl = rng.standard_normal(n)
                cl = cl - lp(cl, 0.35 if sp == 1 else 0.15)       # crisp high-pass click
                add(cl * env(n, 0.0001, 0.0012 * slow), t0, 1.6 * gain)
                m = int(0.09 * slow * SR)
                tm = np.arange(m) / SR
                f = 2600 / (slow ** 0.35)
                add(np.sin(2 * np.pi * f * tm) * env(m, 0.0002, 0.012 * slow ** 0.6), t0, 0.35 * gain)   # woody "tick" ring
                k = int(0.03 * slow * SR)
                cr = rng.standard_normal(k)
                add((cr - lp(cr, 0.2)) * env(k, 0.0005, 0.008 * slow), t0 + 0.001 * slow, 0.6 * gain)   # fibres tearing
            crack(e["t"], 1.0)
            for j in range(e.get("n", 1) - 1):                    # each extra break, a few ms later in real time
                crack(e["t"] + (0.006 + 0.004 * j) * slow * 8, 0.8)
            n = int(0.35 * slow * SR)                              # air whip of the pieces
            add(lp(rng.standard_normal(n), 0.05) * env(n, 0.01 * slow, 0.08 * slow), e["t"], 0.25)
        elif ty == "bend":                                         # snap engine: creak building up until the break
            m = (tt >= e["t0"]) & (tt < e["t1"])
            k = (tt[m] - e["t0"]) / max(e["t1"] - e["t0"], 1e-3)
            cr = rng.standard_normal(int(m.sum()))
            out[m] += (cr - lp(cr, 0.3)) * 0.04 * k ** 2
            for j in range(int(18 * (e["t1"] - e["t0"]))):        # tiny fibre crackles, denser near the end
                u = (j / max(1, int(18 * (e["t1"] - e["t0"])))) ** 0.5
                if rng.random() < u:
                    q = int(0.002 * SR)
                    c2 = rng.standard_normal(q)
                    add((c2 - lp(c2, 0.4)) * env(q, 0.0001, 0.0006), e["t0"] + u * (e["t1"] - e["t0"]) * 0.98, 0.25 * u)
        elif ty == "twist":                                        # snap engine: clamp turning, ratchet clicks
            tc = e["t0"] + 0.2
            while tc < e["t1"] - 0.3:
                q = int(0.012 * SR)
                c2 = rng.standard_normal(q)
                add((c2 - lp(c2, 0.3)) * env(q, 0.0002, 0.002), tc, 0.35)
                tq = np.arange(q) / SR
                add(np.sin(2 * np.pi * 1800 * tq) * env(q, 0.0002, 0.003), tc, 0.12)
                tc += 0.11
        elif ty == "land":                                         # drop engine: impact on the base plate
            sp = e.get("speed", 1)
            if e.get("weight") == "heavy":                          # bowling ball: deep thud + short ring
                n = int(0.9 / max(sp, 0.25) * SR)
                t = np.arange(n) / SR
                f = (62 - 20 * t) * (1 if sp == 1 else 0.6)
                add(np.sin(2 * np.pi * f * t) * env(n, 0.001, 0.16 / max(sp, 0.25) ** 0.5), e["t"], 1.0)
                add(lp(rng.standard_normal(n), 0.25) * env(n, 0.0004, 0.025 / sp ** 0.5), e["t"], 0.7)
                m = int(0.6 * SR)
                tm = np.arange(m) / SR
                add(np.sin(2 * np.pi * 410 * (1 if sp == 1 else 0.6) * tm) * env(m, 0.002, 0.12), e["t"], 0.08)
            else:                                                   # feather: barely a whisper
                n = int(0.25 * SR)
                add(lp(rng.standard_normal(n), 0.15) * env(n, 0.01, 0.05), e["t"], 0.12)
        elif ty == "pump":                                         # vacuum pump: motor hum + hiss that fades out
            m = (tt >= e["t0"]) & (tt < e["t1"])
            k = (tt[m] - e["t0"]) / max(e["t1"] - e["t0"], 1e-3)
            a = np.minimum(1, k / 0.08) * (1 - k) ** 1.5
            out[m] += (np.sin(2 * np.pi * 50 * tt[m]) * 0.05 + lp(rng.standard_normal(int(m.sum())), 0.3) * 0.35) * a
        elif ty == "drop":                                         # trap doors snap open
            m = int(0.06 * SR)
            add(lp(rng.standard_normal(m), 0.6) * env(m, 0.0005, 0.01), e["t"], 0.5)
        elif ty == "break" and e.get("kind") == "hold":            # poke that the can survives: a tiny metal tick
            q = int(0.12 * SR); tq = np.arange(q) / SR
            add(np.sin(2 * np.pi * 2300 * tq) * env(q, 0.0003, 0.02), e["t"], 0.25)
            m = int(0.01 * SR); c2 = rng.standard_normal(m)
            add((c2 - lp(c2, 0.4)) * env(m, 0.0001, 0.002), e["t"], 0.4)
        elif ty == "break" and e.get("material") == "can":         # thin aluminium shell buckling: pop + crumple
            t_b = e["t"]
            n = int(0.5 * SR); t = np.arange(n) / SR
            add(np.sin(2 * np.pi * (140 - 70 * t) * t) * env(n, 0.001, 0.07), t_b, 0.9)       # body thump
            k = int(0.02 * SR); cl = rng.standard_normal(k); cl = cl - lp(cl, 0.3)
            add(cl * env(k, 0.0001, 0.004), t_b, 1.5)                                         # the snap
            for j in range(26):                                                               # folds crumpling
                tj = t_b + 0.004 + 0.13 * (j / 26) ** 1.4 + 0.004 * rng.random()
                q = int(0.008 * SR); c2 = rng.standard_normal(q); c2 = c2 - lp(c2, 0.25)
                add(c2 * env(q, 0.0001, 0.0018), tj, 0.7 * (1 - j / 30))
                tq = np.arange(q * 6) / SR
                add(np.sin(2 * np.pi * (1800 + 2200 * rng.random()) * tq) * env(q * 6, 0.0002, 0.01), tj, 0.08)
        elif ty == "break" and e.get("kind") == "drop":            # small impact: tick + one shell crack
            n = int(0.4 * SR)
            t = np.arange(n) / SR
            add(np.sin(2 * np.pi * (180 - 60 * t) * t) * env(n, 0.001, 0.05), e["t"], 0.6)
            add(lp(rng.standard_normal(n), 0.7) * env(n, 0.0003, 0.018), e["t"], 0.8)
        elif ty == "break":
            t_b = e["t"]
            for k in range(14):                                       # stress creaks
                t0 = t_b - 0.95 + (k / 14) ** 0.7 * 0.93
                m = int(0.03 * SR)
                add(lp(rng.standard_normal(m), 0.5) * env(m, 0.0005, 0.006), t0, 0.12 + 0.3 * k / 14)
            concrete = e.get("material") == "concrete"
            n = int(0.9 * SR)
            t = np.arange(n) / SR
            if concrete:
                boom = np.sin(2 * np.pi * (70 - 35 * t) * t) * env(n, 0.002, 0.18)
                crunch = rng.standard_normal(n) * env(n, 0.0004, 0.07)
                for _ in range(40):
                    i = int(rng.uniform(0, 0.35) * SR)
                    m = int(0.01 * SR)
                    if i + m < n:
                        crunch[i:i + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / (0.0025 * SR)) * rng.uniform(0.4, 1.0)
                snap = 1.3 if e.get("kind") == "traction" else 1.0
                add(boom, t_b, 1.0)
                add(lp(crunch, 0.35), t_b, 0.9 * snap)
                for _ in range(14):                                  # debris landing
                    m = int(0.025 * SR)
                    add(lp(rng.standard_normal(m), 0.4) * np.exp(-np.arange(m) / (0.004 * SR)), t_b + 0.25 + rng.uniform(0, 0.8), 0.35)
            else:
                crack = rng.standard_normal(n) * env(n, 0.0003, 0.03)
                add(crack, t_b, 0.9)
                add(np.sin(2 * np.pi * (90 - 50 * t) * t) * env(n, 0.002, 0.12), t_b, 0.8)
                m = int(0.45 * SR)
                tm = np.arange(m) / SR
                add(lp(rng.standard_normal(m), 0.08) * env(m, 0.01, 0.12) * (1 + 0.6 * np.sin(2 * np.pi * 23 * tm)), t_b + 0.05, 1.2)
        elif ty == "clack":                                        # cradle engine: hardened steel balls knocking (crisp click + short ring)
            sp = e.get("speed", 1); slow = 1.0 / max(sp, 0.1); gn = e.get("gain", 1.0)
            k = int(0.004 * slow * SR) + 8; cl = rng.standard_normal(k); cl = cl - lp(cl, 0.5)
            add(cl * env(k, 0.0001, 0.0012 * slow), e["t"], 1.3 * gn)
            n = int(0.18 * slow ** 0.6 * SR); tm = np.arange(n) / SR
            ring = sum(np.sin(2 * np.pi * f / slow ** 0.35 * tm) * w for f, w in ((3870, 0.5), (6150, 0.3), (8420, 0.15)))
            add(ring * env(n, 0.0002, 0.022 * slow ** 0.6), e["t"], 0.35 * gn)
            m2 = int(0.06 * SR); t2 = np.arange(m2) / SR
            add(np.sin(2 * np.pi * 180 / slow ** 0.3 * t2) * env(m2, 0.0005, 0.012 * slow), e["t"], 0.25 * gn)
        elif ty == "coil":                                         # slinky engine: one turn closing on the next (metal tick / plastic tap)
            sp = e.get("speed", 1); slow = 1.0 / max(sp, 0.1); gn = e.get("gain", 0.5); metal = e.get("material") != "plastic"
            k = int(0.003 * slow * SR) + 8; cl = rng.standard_normal(k); cl = cl - lp(cl, 0.6 if metal else 0.3)
            add(cl * env(k, 0.0001, 0.0008 * slow), e["t"], (0.55 if metal else 0.45) * gn)
            if metal:
                n = int(0.08 * slow ** 0.6 * SR); tm = np.arange(n) / SR
                add(np.sin(2 * np.pi * 5200 / slow ** 0.35 * tm) * env(n, 0.0002, 0.010 * slow ** 0.6), e["t"], 0.10 * gn)
        elif ty == "coilland":                                     # slinky engine: the collapsed stack hits the floor
            sp = e.get("speed", 1); slow = 1.0 / max(sp, 0.1); gn = e.get("gain", 0.8); metal = e.get("material") != "plastic"
            n = int(0.25 * slow ** 0.5 * SR); t2 = np.arange(n) / SR
            add(np.sin(2 * np.pi * (95 / slow ** 0.3) * t2) * env(n, 0.001, 0.05 * slow ** 0.5), e["t"], 0.8 * gn)
            m = int(0.20 * slow ** 0.6 * SR); nz = rng.standard_normal(m); nz = nz - lp(nz, 0.5 if metal else 0.2)
            add(nz * env(m, 0.0005, 0.04 * slow ** 0.6), e["t"], (0.45 if metal else 0.3) * gn)
            if metal:
                tm = np.arange(m) / SR
                add(sum(np.sin(2 * np.pi * f / slow ** 0.35 * tm) * w for f, w in ((2900, 0.5), (4700, 0.3))) * env(m, 0.0005, 0.05 * slow ** 0.6), e["t"], 0.15 * gn)
        elif ty == "replay":
            # rewind whoosh, then the break again, pitched down and stretched (slow motion)
            m = int(0.5 * SR)
            tm = np.arange(m) / SR
            wn = rng.standard_normal(m)
            k = tm / 0.5                                   # filter opens up as the whoosh rises
            add(((1 - k) * lp(wn, 0.05) + k * lp(wn, 0.3)) * k ** 2, e["t0"] - 0.1, 0.35)
            if "tbreak" not in e:                          # physics replays: the race sound is its own event
                continue
            n = int(2.0 * SR)
            t = np.arange(n) / SR
            boom = np.sin(2 * np.pi * (40 - 15 * t) * t) * env(n, 0.01, 0.55)
            rumble = lp(rng.standard_normal(n), 0.03) * env(n, 0.02, 0.6)
            add(boom, e["tbreak"], 0.9)
            add(rumble, e["tbreak"], 1.4)
            for _ in range(10):
                mm = int(0.08 * SR)
                add(lp(rng.standard_normal(mm), 0.08) * np.exp(-np.arange(mm) / (0.02 * SR)), e["tbreak"] + rng.uniform(0.1, 0.9), 0.5)
        elif ty == "stamp":
            t0 = e["t"] + 0.17
            n = int(0.6 * SR)
            t = np.arange(n) / SR
            add(np.sin(2 * np.pi * (70 - 20 * t) * t) * env(n, 0.001, 0.1) + lp(rng.standard_normal(n), 0.3) * env(n, 0.0005, 0.025) * 0.8, t0, 1.0)
            if e.get("color") == "green":
                for k, fr in enumerate((784, 1046.5)):
                    m = int(0.35 * SR)
                    tm = np.arange(m) / SR
                    add(np.sin(2 * np.pi * fr * tm) * env(m, 0.003, 0.12), t0 + 0.1 + 0.11 * k, 0.2)
            else:
                m = int(0.5 * SR)
                tm = np.arange(m) / SR
                add(lp(np.sign(np.sin(2 * np.pi * 180 * tm)) * env(m, 0.005, 0.25), 0.2), t0 + 0.08, 0.2)
        elif ty == "card":
            m = int(0.35 * SR)
            add(lp(rng.standard_normal(m), 0.1) * np.sin(np.pi * np.arange(m) / m), e["t"], 0.22)
        elif ty == "explain":
            m = int(0.5 * SR)
            add(lp(rng.standard_normal(m), 0.12) * np.sin(np.pi * np.arange(m) / m), e["t0"], 0.3)
            for k in range(3):                                       # soft ticks as lines appear
                mm = int(0.12 * SR)
                tm = np.arange(mm) / SR
                add(np.sin(2 * np.pi * 880 * tm) * env(mm, 0.002, 0.04), e["t0"] + 0.8 + 2.0 * k, 0.15)
        elif ty == "chime":                                        # a reveal: two soft bell notes (the 2nd reveal a step higher)
            base = 880.0 * (1.122 ** e.get("n", 0))
            for k, (f0, dt) in enumerate(((base, 0.0), (base * 1.335, 0.09))):
                m = int(0.9 * SR)
                tm = np.arange(m) / SR
                bell = (np.sin(2 * np.pi * f0 * tm) + 0.35 * np.sin(2 * np.pi * 2.76 * f0 * tm) * np.exp(-tm / 0.08)) * env(m, 0.003, 0.32)
                add(bell, e["t"] + dt, 0.16)
            m = int(0.5 * SR)                                       # under it, a soft low thump: the reveal lands
            tm = np.arange(m) / SR
            add(np.sin(2 * np.pi * (72 - 22 * tm / 0.5) * tm) * np.exp(-tm / 0.14) * env(m, 0.004, 0.45), e["t"], 0.55)
        elif ty == "slide":                                        # sliding: soft scrape, loudness follows the body's speed
            v = np.asarray(e["v"], float)
            ts = e["t"] + np.arange(len(v)) * e["dt"]
            sp = np.interp(tt, ts, v, left=0, right=0) * (tt >= e.get("from", 0))
            grit = lp(rng.standard_normal(n_all), 0.18) - lp(rng.standard_normal(n_all), 0.02)
            grit *= 1 + 0.5 * (rng.random(n_all) < 0.002)           # a few grains catching
            amp = lp(np.where(sp > 0.01, 0.35 + 0.65 * np.sqrt(sp), 0.0), 0.002)   # still heard when it slides slowly
            sig = grit * amp * 0.05
            out += sig
            if "x" in e:                                            # panned with the body's position on screen
                side += 0.6 * sig * np.interp(tt, ts, np.asarray(e["x"], float), left=0, right=0)
        elif ty == "spin":                                         # exam figure: pulley bearings ticking, faster as the rope speeds up
            v = np.asarray(e["v"], float)
            ts = e["t"] + np.arange(len(v)) * e["dt"]
            sp = np.interp(tt, ts, v, left=0, right=0)
            rate = 3.0 + 22.0 * sp                                  # ticks per second
            ph = np.cumsum(rate) / SR
            idx = np.nonzero(np.diff(np.floor(ph)) > 0)[0]
            m = int(0.012 * SR)
            tm = np.arange(m) / SR
            for i in idx:
                tick = np.sin(2 * np.pi * 2400 * tm) * np.exp(-tm / 0.0025) + 0.5 * lp(rng.standard_normal(m), 0.3) * np.exp(-tm / 0.002)
                add(tick, i / SR, 0.04 + 0.05 * sp[i])
            rope = lp(rng.standard_normal(n_all), 0.05) * (0.02 + 0.05 * sp)   # the rope running over the groove
            out += rope
        elif ty == "hum":                                          # elevator: motor hum + air rush, loudness and pitch follow the car's speed
            v = np.asarray(e["v"], float)
            ts = e["t"] + np.arange(len(v)) * e["dt"]
            sp = lp(np.interp(tt, ts, v, left=0, right=0) * (tt >= e.get("from", 0)), 0.002)
            f0 = 55.0 + 25.0 * sp                                   # a low drone rising slightly with speed
            ph = 2 * np.pi * np.cumsum(f0) / SR
            drone = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph + 0.3)
            air = lp(rng.standard_normal(n_all), 0.06) - lp(rng.standard_normal(n_all), 0.01)
            amp = np.where(sp > 0.01, 0.30 + 0.70 * sp, 0.0)
            out += (0.030 * drone + 0.05 * air * sp) * amp
        elif ty == "ding":                                         # elevator arrival bell: two soft tones, high then low
            for f0, dt in ((1318.5, 0.0), (1046.5, 0.32)):
                m = int(1.4 * SR)
                tm = np.arange(m) / SR
                bell = (np.sin(2 * np.pi * f0 * tm) + 0.25 * np.sin(2 * np.pi * 2.0 * f0 * tm) * np.exp(-tm / 0.15)) * env(m, 0.002, 0.55)
                add(bell, e["t"] + dt, 0.22)
        elif ty == "sample":                                       # a recorded sound from the repo (explainers: the
            add(load_sample(e["file"]), e["t"], float(e.get("gain", 0.5)), float(e.get("pan", 0)))   # characters' voices, the "Remember this!" signature)
        elif ty == "cta":
            m = int(0.3 * SR)
            tm = np.arange(m) / SR
            add(np.sin(2 * np.pi * (500 + 900 * tm) * tm) * env(m, 0.002, 0.07), e["t"], 0.3)

    fade = np.minimum(1, tt / 0.05) * np.minimum(1, (dur - tt) / 0.4)
    L, R = np.tanh((out + side) * fade * 1.4), np.tanh((out - side) * fade * 1.4)
    k = max(np.max(np.abs(L)), np.max(np.abs(R))) * 1.12
    pl, pr = (L / k * 32767).astype(np.int16), (R / k * 32767).astype(np.int16)
    import wave
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.stack([pl, pr], 1).tobytes())
    print(f"audio {dur:.2f} s -> {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
