"""Habillage 2D (sous-titres, étiquettes, badges…) + encodage de la vidéo muette.

    python scripts/overlays.py projets/<slug> [--animatic]

Entrées : build/frames/<beat>/f_####.png (rendu Blender), build/anchors/<beat>.json
          (--animatic : fonds générés, aucun rendu 3D nécessaire)
Sorties : build/video_silent.mp4, build/contact_sheet.jpg
"""
import argparse
import json
import math
import os
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import load_project, beat_durations  # noqa: E402

FONTS = os.path.join(HERE, "..", "assets", "fonts")
YELLOW = (255, 204, 51, 255)
RED = (235, 64, 52, 255)
GREEN = (80, 200, 110, 255)
WHITE = (255, 255, 255, 255)
OUTLINE = (40, 28, 10, 255)
KIND_COLOR = {"no": RED, "time": RED, "warn": (255, 170, 40, 255), "ok": GREEN}

# Mise en page (fractions de la hauteur) — zones sûres Breakpoint Lab (CLAUDE.md du dépôt) :
# textes dans le bandeau du haut (y 260-600 sur 1920), rien d'important au-dessus de 250 ni sous 1440,
# et rien à droite entre y≈900 et 1440 (boutons de l'appli).
Y_TAG = 0.137
Y_CAPTION = 0.175
Y_MARK = 0.715
SAFE_TOP, SAFE_BOTTOM = 250 / 1920, 1440 / 1920
RIGHT_ZONE = (864 / 1080, 900 / 1920, 1440 / 1920)  # x min, y min, y max
Y_KARAOKE = 0.215          # légende mot à mot (style v2), centre vertical, dans le bandeau du haut
KARAOKE_FILL = (255, 200, 40, 255)
KARAOKE_STROKE = (60, 25, 0, 255)


def _norm(w):
    return "".join(ch for ch in w.lower() if ch.isalnum())


def karaoke_img(chunk_words, fnt, highlight, s):
    """Morceau de légende : blanc, mots-clés en jaune ; contour sombre fin + ombre douce."""
    parts = []
    for w in chunk_words:
        col = KARAOKE_FILL if _norm(w) in highlight else (255, 255, 255, 255)
        parts.append(text_img(w.upper(), fnt, col, stroke=round(5 * s), stroke_fill=(18, 18, 22, 255), shadow=True))
    pad = round(5 * s) + 8                      # marge interne de text_img de chaque côté
    space = int(fnt.size * 0.26) - 2 * pad
    w = sum(p.width for p in parts) + space * (len(parts) - 1)
    h = max(p.height for p in parts)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in parts:
        img.alpha_composite(p, (x, (h - p.height) // 2))
        x += p.width + space
    return img


def karaoke_chunks(text, words, max_words=3):
    """Regroupe les mots horodatés en morceaux de 1 à 3 mots (coupure après la ponctuation)."""
    toks = text.split()
    if len(toks) == len(words):
        words = [dict(w, w=t) for w, t in zip(words, toks)]
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w["w"][-1:] in ",.?!:;":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return [([x["w"] for x in c], c[0]["s"]) for c in chunks]


def arrow_img(length, color=(255, 214, 0, 255), s=1.0):
    """Flèche jaune pointant vers +x (pointe à droite), contour sombre."""
    L, W, H = int(length * s), int(26 * s), int(58 * s)
    img = Image.new("RGBA", (L + 12, H + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cy = (H + 12) / 2
    head = int(L * 0.42)
    poly = [(6, cy - W / 2), (L - head + 6, cy - W / 2), (L - head + 6, cy - H / 2), (L + 6, cy),
            (L - head + 6, cy + H / 2), (L - head + 6, cy + W / 2), (6, cy + W / 2)]
    d.polygon(poly, fill=color, outline=(60, 25, 0, 255), width=max(2, int(4 * s)))
    return img


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONTS, f"Inter-{weight}.otf"), size)


class Style:
    def __init__(self, w):
        s = w / 1080
        self.s = s
        self.caption = font("SemiBold", round(40 * s))
        self.label = font("ExtraBold", round(40 * s))
        self.badge = font("ExtraBold", round(42 * s))
        self.big = font("ExtraBold", round(120 * s))
        self.question = font("ExtraBold", round(130 * s))
        self.tag = font("SemiBold", round(24 * s))
        self.mark = font("SemiBold", round(26 * s))


def text_img(text, fnt, fill, stroke=0, stroke_fill=OUTLINE, shadow=False):
    pad = stroke + 8
    l, t, r, b = fnt.getbbox(text, stroke_width=stroke)
    img = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if shadow:
        d.text((pad - l + 4, pad - t + 5), text, font=fnt, fill=(0, 0, 0, 110), stroke_width=stroke,
               stroke_fill=(0, 0, 0, 110))
    d.text((pad - l, pad - t), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return img


def caption_img(text, st, max_chars=30):
    lines = textwrap.wrap(text, max_chars) or [""]
    f = st.caption
    asc, desc = f.getmetrics()
    lh = asc + desc
    widths = [f.getlength(x) for x in lines]
    px, py = round(26 * st.s), round(12 * st.s)
    w = int(max(widths) + 2 * px)
    h = int(lh * len(lines) + 2 * py)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=round(12 * st.s), fill=(28, 28, 30, 185))
    for i, line in enumerate(lines):
        d.text(((w - widths[i]) / 2, py + i * lh), line, font=f, fill=WHITE)
    return img


def icon(kind, size, color):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(3, size // 9)
    m = size * 0.18
    if kind == "no":
        d.line((m, m, size - m, size - m), fill=color, width=lw)
        d.line((m, size - m, size - m, m), fill=color, width=lw)
    elif kind == "time":
        d.ellipse((m, m * 1.3, size - m, size - m * 0.7), outline=color, width=lw)
        c = (size / 2, size / 2 + m * 0.3)
        d.line((c[0], c[1], c[0], c[1] - size * 0.2), fill=color, width=lw)
        d.line((size / 2 - size * 0.12, m * 0.6, size / 2 + size * 0.12, m * 0.6), fill=color, width=lw)
    elif kind == "warn":
        d.polygon([(size / 2, m * 0.7), (size - m * 0.6, size - m), (m * 0.6, size - m)], outline=color, width=lw)
        d.line((size / 2, size * 0.4, size / 2, size * 0.62), fill=color, width=lw)
        d.ellipse((size / 2 - lw / 2, size * 0.7, size / 2 + lw / 2, size * 0.7 + lw), fill=color)
    elif kind == "ok":
        d.line((m, size * 0.55, size * 0.42, size - m * 1.2, size - m, m * 1.2), fill=color, width=lw,
               joint="curve")
    return img


def badge_img(badge, st):
    kind = badge.get("kind", "no")
    col = KIND_COLOR.get(kind, RED)
    txt = text_img(badge["text"].upper(), st.badge, col, stroke=round(3 * st.s))
    ic = icon(kind, int(txt.height * 0.75), col)
    img = Image.new("RGBA", (ic.width + txt.width, txt.height), (0, 0, 0, 0))
    img.alpha_composite(ic, (0, (txt.height - ic.height) // 2))
    img.alpha_composite(txt, (ic.width, 0))
    return img


def fade(img, k):
    if k >= 1:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda a: int(a * max(0.0, k))))
    return out


def appear(f, n, t0, frames=6):
    f0 = round(t0 * (n - 1))
    return 0.0 if f < f0 else min(1.0, (f - f0 + 1) / frames)


def placeholder(beat, w, h, n, f, st):
    """Fond d'animatic : ciel / sol + description du plan."""
    dark = beat.get("set") in ("workbench", "studio_dark")
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    horizon = int(h * 0.55)
    for y in range(h):
        if dark:
            c = (12, 12, 14) if y < horizon else (24, 20, 18)
        elif y < horizon:
            k = y / horizon
            c = (int(110 + 110 * k), int(160 + 70 * k), int(220 + 20 * k))
        else:
            k = (y - horizon) / (h - horizon)
            c = (int(205 - 40 * k), int(125 - 30 * k), int(75 - 20 * k))
        d.line((0, y, w, y), fill=c)
    props = ", ".join(p.get("name", p["type"]) for p in beat.get("props", []))
    anims = ", ".join(a["type"] for a in beat.get("anim", []))
    cam = beat.get("camera", {})
    info = [f"{beat['id']}  ·  set: {beat.get('set', 'site')}", f"props: {props or '-'}",
            f"cam: {cam.get('preset', 'medium')} → {cam.get('target', '-')}", f"anim: {anims or '-'}"]
    y = int(h * 0.30)
    for line in info:
        d.text((w * 0.08, y), line, font=st.tag, fill=(255, 255, 255))
        y += int(st.tag.size * 1.5)
    p = f / max(1, n - 1)
    d.rectangle((0, h - 6, int(w * p), h), fill=(255, 204, 51))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--animatic", action="store_true")
    a = ap.parse_args()

    proj = load_project(a.project)
    W, H = proj["resolution"]
    fps = proj["fps"]
    st = Style(W)
    build = os.path.join(a.project, "build")
    durs = beat_durations(a.project, proj)
    timings = {}
    if os.path.exists(os.path.join(build, "timings.json")):
        with open(os.path.join(build, "timings.json")) as fh:
            timings = json.load(fh)["beats"]
    out = os.path.join(build, "video_silent.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                           "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    mark = text_img(proj.get("watermark", ""), st.mark, (255, 255, 255, 150)) if proj.get("watermark") else None
    thumbs = []

    for beat in proj["beats"]:
        n = max(2, round(durs[beat["id"]] * fps))
        fdir = os.path.join(build, "frames", beat["id"])
        anchors = {}
        apath = os.path.join(build, "anchors", beat["id"] + ".json")
        if os.path.exists(apath) and not a.animatic:
            with open(apath) as fh:
                anchors = json.load(fh)
        if not a.animatic and not os.path.isdir(fdir):
            sys.exit(f"images manquantes pour {beat['id']} : lancer build_scene.py ou utiliser --animatic")
        rendered = sorted(os.listdir(fdir)) if not a.animatic else []

        style = proj.get("captions", "box")
        karaoke = []
        if style == "karaoke" and beat.get("text"):
            tb = timings.get(beat["id"], {})
            words = tb.get("words") or []
            if not words:
                ws = beat["text"].split()
                dd = durs[beat["id"]] * 0.92 / max(1, len(ws))
                words = [{"w": w, "s": i * dd, "e": (i + 1) * dd} for i, w in enumerate(ws)]
            kfont = font("ExtraBold", round(62 * st.s))
            hl = {_norm(w) for w in proj.get("highlight", [])}
            if hl:
                karaoke = [(karaoke_img(ws, kfont, hl, st.s), t0) for ws, t0 in karaoke_chunks(beat["text"], words)]
            else:
                karaoke = [(text_img(" ".join(ws).upper(), kfont, KARAOKE_FILL, stroke=round(6 * st.s),
                                     stroke_fill=KARAOKE_STROKE, shadow=True), t0)
                           for ws, t0 in karaoke_chunks(beat["text"], words)]
        cap = caption_img(beat.get("text", ""), st) if beat.get("text") and style != "karaoke" else None
        arrows = [(ar, arrow_img(ar.get("length", 130), s=st.s)) for ar in beat.get("arrows", [])]
        labels = [(lab, text_img(lab["text"].upper(), st.label, YELLOW, stroke=round(3 * st.s)))
                  for lab in beat.get("labels", [])]
        badge = beat.get("badge")
        bimg = badge_img(badge, st) if badge else None
        big = beat.get("big")
        if isinstance(big, str):
            big = {"text": big}
        bigimg = text_img(big["text"], st.big, WHITE, shadow=True) if big else None
        q = beat.get("question")
        if q is True:
            q = {}
        qimg = text_img("?", st.question, (240, 214, 170, 255), stroke=round(4 * st.s)) if q is not None and q is not False else None
        # badge et gros chiffre se placent sous la légende (qui fait 1 à 3 lignes)
        y_kar = proj.get("caption_y", Y_KARAOKE)
        if style == "karaoke":
            below = y_kar + (karaoke[0][0].height / 2 / H if karaoke else 0.03) + 12 * st.s / H
        else:
            below = (int(H * Y_CAPTION) + (cap.height if cap else 0) + round(16 * st.s)) / H
        tag = beat.get("tag")
        timg = text_img(tag.upper(), st.tag, (255, 255, 255, 230), stroke=1, stroke_fill=(0, 0, 0, 160)) if tag else None

        for f in range(n):
            if a.animatic:
                base = placeholder(beat, W, H, n, f, st)
            else:
                src = rendered[min(f, len(rendered) - 1)]
                base = Image.open(os.path.join(fdir, src)).convert("RGB")
                if base.size != (W, H):
                    base = base.resize((W, H), Image.LANCZOS)
            canvas = base.convert("RGBA")
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer)

            for lab, img in labels:
                k = appear(f, n, lab.get("t0", 0.1))
                if k <= 0:
                    continue
                pts = anchors.get(lab.get("anchor"))
                if pts:
                    x, y, vis = pts[min(f, len(pts) - 1)]
                    if not vis or not (-0.05 < x < 1.05 and -0.05 < y < 1.05):
                        continue
                else:
                    x, y = lab.get("pos", (0.5, 0.45))
                ax, ay = x * W, y * H
                side = lab.get("side") or ("right" if ax < W * 0.6 else "left")
                sgn = 1 if side == "right" else -1
                dx, dy = lab.get("dx", 90) * st.s, lab.get("dy", -60) * st.s
                tx = ax + sgn * dx
                ty = ay + dy
                bx = tx if sgn > 0 else tx - img.width
                by = int(max(below * H + 70 * st.s, min(SAFE_BOTTOM * H - img.height, ty - img.height / 2)))
                in_right_zone = (bx + img.width > RIGHT_ZONE[0] * W
                                 and by + img.height > RIGHT_ZONE[1] * H and by < RIGHT_ZONE[2] * H)
                if sgn > 0 and in_right_zone:  # boutons de l'appli : étiquette à gauche
                    sgn = -1
                    tx = ax - dx
                    bx = tx - img.width
                bx = max(20, min(W - img.width - 20, bx))
                end = (bx + 6 if sgn > 0 else bx + img.width - 6, by + img.height / 2)
                lw = max(2, round(3 * st.s))
                d.line((ax, ay, end[0], end[1]), fill=(255, 204, 51, int(255 * k)), width=lw)
                r = 6 * st.s
                d.ellipse((ax - r, ay - r, ax + r, ay + r), fill=(255, 204, 51, int(255 * k)), outline=OUTLINE)
                layer.alpha_composite(fade(img, k), (int(bx), by))

            if bimg:
                k = appear(f, n, badge.get("t0", 0.25))
                if k > 0:
                    px, py = badge.get("pos", (0.5, below))
                    layer.alpha_composite(fade(bimg, k), (int(px * W - bimg.width / 2), int(py * H)))
            if bigimg:
                k = appear(f, n, big.get("t0", 0.05), 4)
                if k > 0:
                    px, py = big.get("pos", (0.12, below))
                    layer.alpha_composite(fade(bigimg, k), (int(px * W), int(py * H)))
            if qimg:
                k = appear(f, n, q.get("t0", 0.2))
                if k > 0:
                    px, py = q.get("pos", (0.74, 0.40))
                    bob = math.sin(f / fps * 4) * 8 * st.s
                    layer.alpha_composite(fade(qimg, k), (int(px * W), int(py * H + bob)))
            for ar, img in arrows:
                k = appear(f, n, ar.get("t0", 0.1), 5)
                if k <= 0:
                    continue
                pts = anchors.get(ar.get("anchor"))
                if pts:
                    x, y, vis = pts[min(f, len(pts) - 1)]
                    if not vis:
                        continue
                else:
                    x, y = ar.get("pos", (0.5, 0.5))
                ang = {"right": 180, "left": 0, "up": 90, "down": -90, "up_right": 135, "up_left": 45,
                       "down_right": -135, "down_left": -45}.get(ar.get("from", "right"), 180)
                bob = (math.sin(f / fps * 7) + 1) * 10 * st.s
                rimg = fade(img, k).rotate(-ang, expand=True, resample=Image.BICUBIC)
                gap = 24 * st.s + bob
                cx = x * W - math.cos(math.radians(ang)) * (img.width / 2 + gap)
                cy = y * H - math.sin(math.radians(ang)) * (img.width / 2 + gap)
                layer.alpha_composite(rimg, (int(cx - rimg.width / 2), int(cy - rimg.height / 2)))
            if karaoke:
                tl = f / fps
                cur = None
                for img, t0 in karaoke:
                    if tl + 1e-3 >= t0:
                        cur = (img, t0)
                if cur is None:
                    cur = karaoke[0]
                img, t0 = cur
                pop = min(1.0, max(0.0, (tl - t0) * fps / 3 + 0.4))
                im = img if pop >= 1 else img.resize((max(1, int(img.width * (0.9 + 0.1 * pop))),
                                                      max(1, int(img.height * (0.9 + 0.1 * pop)))))
                layer.alpha_composite(im, ((W - im.width) // 2, int(H * y_kar - im.height / 2)))
            if timg:
                layer.alpha_composite(timg, (int(W * 0.08), int(H * Y_TAG)))
            if cap:
                k = appear(f, n, 0.0, 4)
                yoff = int((1 - k) * 14 * st.s)
                layer.alpha_composite(fade(cap, k), ((W - cap.width) // 2, int(H * Y_CAPTION) + yoff))
            if mark:
                layer.alpha_composite(mark, ((W - mark.width) // 2, int(H * Y_MARK)))

            canvas.alpha_composite(layer)
            frame = canvas.convert("RGB")
            ff.stdin.write(frame.tobytes())
            if f == int(n * 0.6):
                thumbs.append(frame.resize((W // 4, H // 4)))
        print(f"  {beat['id']} : {n} images")

    ff.stdin.close()
    ff.wait()
    cols = 6
    rows = math.ceil(len(thumbs) / cols)
    tw, th = thumbs[0].size
    sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
    sheet.save(os.path.join(build, "contact_sheet.jpg"), quality=85)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
