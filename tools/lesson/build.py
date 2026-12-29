#!/usr/bin/env python3
"""Private lesson videos: render every text line (LaTeX) of a lesson config to a PNG (white background, drawn with
'multiply' on the paper), write the manifest next to them and the config's `assets` field.
    python3 tools/lesson/build.py configs/private/lesson_gravitation_fr.json"""
import json, os, subprocess, sys, hashlib
from PIL import Image
cfg_path = sys.argv[1]; cfg = json.load(open(cfg_path))
out = os.path.abspath(os.path.join('work', 'lesson', cfg['id'])); os.makedirs(out, exist_ok=True)
SIZES = {'XL': '\\huge', 'L': '\\LARGE', 'M': '\\Large', 'S': '\\large', 'T': '\\Huge'}
PRE = r"""\documentclass[border=4pt]{standalone}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage{lmodern}\usepackage{amsmath,amssymb}\usepackage{xcolor}
\usepackage{icomma}
\definecolor{ink}{HTML}{16181C}\definecolor{sub}{HTML}{4A5058}\definecolor{blu}{HTML}{1E5AA8}\definecolor{grn}{HTML}{1B7F43}
\definecolor{red}{HTML}{C0392B}\definecolor{gold}{HTML}{966200}
\begin{document}\color{ink}"""
def render(tex, size):
    key = hashlib.md5((size + tex).encode()).hexdigest()[:12]; png = os.path.join(out, key + '.png')
    if not os.path.exists(png):
        body = PRE + '{' + SIZES[size] + ' ' + tex + '}' + r'\end{document}'
        open(os.path.join(out, key + '.tex'), 'w').write(body)
        r = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', key + '.tex'], cwd=out, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout[-1500:]); sys.exit('latex failed: ' + tex)
        subprocess.run(['pdftoppm', '-png', '-r', '210', '-singlefile', key + '.pdf', key], cwd=out, check=True)
    w, h = Image.open(png).size
    return {'file': png, 'w': w, 'h': h}
assets = {}
for s in cfg['scenes']:
    a = {'title': render('\\textsf{\\textbf{' + s['title'] + '}}', 'T'), 'lines': [render(l['tex'], l['size']) for l in s['lines']]}
    assets[s['id']] = a
cfg['assets'] = assets
json.dump(cfg, open(cfg_path, 'w'), ensure_ascii=False, indent=1)
print('lesson assets:', sum(len(a['lines']) + 1 for a in assets.values()), 'images in', out)
