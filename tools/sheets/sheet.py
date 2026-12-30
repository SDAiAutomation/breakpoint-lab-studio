#!/usr/bin/env python3
"""Engine v3 (Exam Sheet): ONE declarative spec -> the solution's TeX, its SVG pages, marks and the solution config.

    python3 tools/sheets/sheet.py configs/explainer_NN_<slug>_sheet.json [--no-build]

What it replaces: one make_<slug>.py per episode with hand-placed coordinates and a TikZ copy of the figure.
  * The figure is NOT redrawn: the solution draws the exercise's own SYS figure (engine/systems.js), scaled K and shifted
    (figure.K/SX/DY); the morph from the exercise is computed from it; the unknown (ask(id, ...) in the SYS) turns into
    the boxed result on the figure ("answers"), at the figure's own scale, so the result is always on the figure.
  * Text is laid out by LaTeX, never by hand: every screen is ONE stack (step title, then its lines) anchored at the top
    of the writing zone; a screen written in several parts typesets the whole stack on every page with the other parts
    as \\phantom, so a part never moves and never overlaps. Lines are spaced so a boxed result (\\R{...}) keeps its
    clearance (rule 5). A line wider than the zone is scaled to fit (warning); a stack taller than the zone stops the build.
  * The final card is a template (title, rows label + equation, the key row boxed and large, the trap, the method).
  * Content checks (stop the build): chapter in the exercise's kicker; mechanics -> a "Forces" step with the forces on
    the figure and a "Newton" step; every answer revealed; the bet's letter = the physics block's; a source; the card.
  * The episode number lives here only ("num"): the exercise's and the solution's series lines follow it.

Spec (JSON):
  num, slug, chapter, mechanics (bool), exercise (config path),
  figure {K, SX, DY, k, answers {id: text}},  marks {name: [x, y, w, h, colour]} (figure px),
  screens [ {step, lines [...], parts [[...], [...]], fig [tikz in figure px], highlight [marks], hold, cue {...},
             reveal (answer id: the boxed result on the figure appears with this screen's last part), answer ("B"),
             type: "mistake" {wrong, why [...]} } ],
  card {title, rows [{label, eq, key}], trap [lines], method (bool, default true)}
  A line is LaTeX text ($...$ for math); "~" prefix = a note (smaller, grey); \\R{...} = the boxed result.
"""
import json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MECH = ("newton", "dynamics", "mechanics", "forces", "oscillations", "motion", "statics", "energy", "projectile", "rotation")
ZONE_TOP, ZONE_BOTTOM = 7.42, 4.92        # cm (y up): the writing zone under the figure (px 1178 .. 1415, above the caption)
TEXT_W = 8.2                               # cm: x 0.9 .. 9.1 (the app buttons start at x 9.3 between px y 900 and 1440)


def die(msg):
    sys.exit("sheet: " + msg)


def words(s):
    """reading load of a line: its words + one per formula"""
    maths = re.findall(r"\$[^$]*\$", s)
    text = re.sub(r"\$[^$]*\$|\\[a-zA-Z]+", " ", s)
    return len(re.findall(r"[A-Za-z0-9.]+", text)) + len(maths)


def line_tex(l):
    if l.startswith("~"):
        return r"\NLv{%s}" % l[1:].strip()
    return r"\WLv{%s}" % l


def stack(parts, show):
    """all parts' lines; those not in `show` as phantoms (same layout on every page of the screen)"""
    out = []
    for i, p in enumerate(parts):
        for l in p:
            t = line_tex(l)
            out.append(t if i in show else r"\PH{%s}" % t)
    return "\n    ".join(out)


def page_stack(title, parts, show, kind="step", top=ZONE_TOP):
    body = stack(parts, show)
    head = ""
    if title is not None and kind == "step":
        head = r"\stepat{%.2f}{%s}{%s}" % ((top + 0.45,) + title)
    elif kind == "mistake":
        head = r"\node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,%.2f) {Common mistake};" % (top + 0.45)
    return r"""\begin{tikzpicture}\page
  %s
  \STACK{%s}{%s}{
    %s}
\end{tikzpicture}""" % (head if 0 in show or kind == "mistake" else "", top, ZONE_BOTTOM, body)


def build(spec_path, run_tex=True, sandbox=None):
    S = json.load(open(spec_path))
    num, slug = int(S["num"]), S["slug"]
    ex_path = os.path.join(ROOT, S["exercise"])
    EX = json.load(open(ex_path))
    F = S["figure"]
    K, SX, DY = F["K"], F["SX"], F["DY"]
    errs = []
    # ------------------------------------------------------------------ content checks
    ch = S["chapter"]
    if ch.upper() not in (EX.get("kicker") or "").upper():
        errs.append("the chapter '%s' is not in the exercise's kicker (%r)" % (ch, EX.get("kicker")))
    steps = []
    for sc in S["screens"]:
        if sc.get("step") and sc["step"] not in steps:
            steps.append(sc["step"])
    mech = S.get("mechanics", any(k in ch.lower() for k in MECH))
    if mech:
        fs = [sc for sc in S["screens"] if sc.get("step", "").lower().startswith("forces")]
        if not fs or not any(sc.get("fig") or sc.get("fig_cm") for sc in fs):
            errs.append("mechanics: a 'Forces' step drawing the forces on the figure is required")
        if not any("newton" in sc.get("step", "").lower() for sc in S["screens"]):
            errs.append("mechanics: a 'Newton' step (forces -> Newton's law -> the equation) is required")
    for aid in F.get("answers", {}):
        if not any(sc.get("reveal") == aid for sc in S["screens"]):
            errs.append("answer '%s' is never revealed on the figure (a screen with \"reveal\": \"%s\")" % (aid, aid))
    if not F.get("answers"):
        errs.append("figure.answers: the result must be drawn on the figure")
    else:
        sysjs = open(os.path.join(ROOT, "engine", "systems.js")).read()
        for aid in F["answers"]:
            if "ask('%s'" % aid not in sysjs:
                errs.append("SYS.%s never calls ask('%s', ...): the result has no place on the figure" % (EX.get("system"), aid))
    letter = next((sc["answer"] for sc in S["screens"] if sc.get("answer")), None)
    want = ((EX.get("physics") or {}).get("answer") or {}).get("choice")
    if not letter:
        errs.append("no screen gives the bet's answer (\"answer\": \"B\")")
    elif want and want != letter:
        errs.append("the answer says %s, the physics block says %s" % (letter, want))
    if not EX.get("source"):
        errs.append("the exercise has no source")
    if not EX.get("physics"):
        errs.append("the exercise has no physics block")
    C = S.get("card")
    if num >= 26 and not (C or {}).get("send"):
        errs.append('from ep 26 the card needs "send": a named recipient, e.g. "Send this to the classmate who\'d write T = mg" (decided 30/12/2026)')
    if not C or not (any(r.get("key") for r in C.get("rows", [])) or any(r.get("table") for r in C.get("rows", []))) or not C.get("trap"):
        errs.append("card: rows with one key row, and the trap, are required")
    if errs:
        die("content check failed:\n  - " + "\n  - ".join(errs))

    # ------------------------------------------------------------------ pages and blocks
    pages, blocks = [], []
    svgdir = "assets/sheets/explainer_%02d" % num
    if sandbox:                            # a dry run (published episodes): everything under work/v3/<slug>/, no config touched
        svgdir = os.path.relpath(os.path.join(sandbox, "svg"), ROOT)

    def add(tex, **b):
        pages.append(tex)
        b.setdefault("gap", 0.002)
        blocks.append(b)
        return len(blocks)

    # the method's title: "Solution" until ep 25; from ep 26 the answer is given at ~3 s, so the part that follows is the WHY,
    # a promise named per topic ("Why it turns"), decided 30/12/2026 (blocking from ep 27)
    why = S.get("why_title")
    if num >= 27 and not (why or "").endswith("?"):
        die('from ep 27 the spec needs "why_title" ending with "?" (e.g. "Why does it turn?"): the method explains the answer given at ~3 s')
    add(r"""\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {%s};
\end{tikzpicture}""" % (why or "Solution"), layer="text", instant=True, hold=1.35)
    first, cues, step_no = True, [], {n: i + 1 for i, n in enumerate(steps)}
    for sc in S["screens"]:
        kind = sc.get("type", "step")
        parts = sc.get("parts") or [sc.get("lines", [])]
        if kind == "mistake":
            parts = [[r"\WRONG{%s}" % sc["wrong"]] + ["~" + w for w in sc["why"]]]
        title = (step_no[sc["step"]], sc["step"]) if sc.get("step") else None
        for i in range(len(parts)):
            tex = page_stack(title, parts, {i}, kind, S.get("text_top", ZONE_TOP))
            nw = sum(words(l) for l in parts[i])
            b = dict(layer="text", hold=sc.get("hold", round(min(3.2, max(1.5, 0.6 + 0.22 * nw)), 2)) if i == len(parts) - 1 else 0.6)
            if i == 0 and not first:
                b["clear"] = True
            if title:
                b["step"] = title[0]
            if kind == "mistake":
                b["hold"] = sc.get("hold", 2.2)
            if sc.get("highlight") and i == len(parts) - 1:
                b["highlight"] = sc["highlight"]
            if sc.get("reveal") and i == len(parts) - 1:
                b["reveal"] = sc["reveal"]
                b["chime"] = 1
            n = add(tex, **b)
            first = False
        if sc.get("fig") or sc.get("fig_cm"):
            n = add(r"""\begin{tikzpicture}\page\FIG
  %s
\end{scope}
  %s
\end{tikzpicture}""" % ("\n  ".join(sc.get("fig", [])), "\n  ".join(sc.get("fig_cm", []))), layer="fig", hold=sc.get("fig_hold", 1.0), **({"step": title[0]} if title else {}))
        if sc.get("answer") and sc.get("answer_badge", True):   # answer_badge false: the answer was already given at ~3 s (funnel test)
            n = add(r"""\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (9.1,15.32) {Answer %s};
\end{tikzpicture}""" % sc["answer"], layer="text", instant=True, hold=1.3, chime=2, **({"step": title[0]} if title else {}))
        if sc.get("cue"):
            q = dict(sc["cue"])
            q["after"] = n
            cues.append(q)
    # the card
    rows = []
    for r in C["rows"]:
        if r.get("table"):                 # {"cols": "lccl", "head": [...], "rows": [[...], ...]}: e.g. gates with \GATE{and}
            T = r["table"]
            body = r"\textcolor{sub}{%s}\\[-2pt]\hline " % r"} & \textcolor{sub}{".join(T["head"]) if T.get("head") else ""
            body += r"\\".join(" & ".join(row) for row in T["rows"])
            rows.append(r"\CARDTABLE{%s}{%s}" % (T.get("cols", "l" * len(T["rows"][0])), body))
            continue
        if r.get("label"):
            rows.append(r"\CARDLABEL{%s}" % r["label"])
        rows.append((r"\CARDKEY{%s}" if r.get("key") else r"\CARDEQ{%s}") % r["eq"])
    rows.append(r"\CARDTRAP{%s}" % r"\\".join(C["trap"]))
    if C.get("method", True):
        ms = [r"\textcolor{gold}{%d}\,%s" % (i + 1, s) for i, s in enumerate(steps)]
        h = (len(ms) + 1) // 2
        rows.append(r"\CARDMETHOD{%s}" % r" \ ".join(ms[:h]))
        if ms[h:]:
            rows.append(r"\CARDMETHOD{%s}" % r" \ ".join(ms[h:]))
    # share + follow, on the card, right under the sheet people save (decided 30/12/2026): a named recipient, then the series promise
    cta = ""
    if C.get("send"):
        cta = ("\n" + r"  \node[font=\pop\fontsize{10}{12}\selectfont,acc,align=center,text width=8.4cm] at (5.05,5.72) {\language=255\hyphenpenalty=10000 \textcolor{err}{$\rightarrow$} %s};" % C["send"]
               + "\n" + r"  \node[font=\pop\fontsize{10}{10}\selectfont,align=center] at (5.05,4.98) {%s};" % (
                   # "Next trap <day>: <topic> · Follow" (Muse, 30/12/2026): ready in card.next, shown only with "next_on": true (Saliou's go)
                   ("%s · Follow" % C["next"]) if (C.get("next") and S.get("next_on")) else C.get("follow", "Follow for the next trap")))
    add(r"""\begin{tikzpicture}\page
  \node[font=\pop\fontsize{16}{16}\selectfont] at (5.05,14.95) {Remember this};
  \node[font=\pop\fontsize{12}{12}\selectfont,gold] at (5.05,14.25) {Exam sheet \#%d \ $\cdot$ \ %s};
  \CARD{13.8}{%s}{
    %s}%s
\end{tikzpicture}""" % (num, C["title"], "6.62" if cta else "4.95", "\n    ".join(rows), cta), layer="text", clear=True, clear_fig=True, signature=True,
        hold=C.get("hold", 3.0), step=len(steps) + 1)

    # ------------------------------------------------------------------ TeX
    figscope = r"\newcommand{\FIG}{\begin{scope}[shift={(%.4f,%.4f)},x=%.5fcm,y=-%.5fcm,every node/.style={font=\Large}]}" % (
        SX / 100, 19.2 + DY / 100, K / 100, K / 100)
    tex = r"""%% Explainer NUM (SLUG). GENERATED by tools/sheets/sheet.py from SPEC: edit the spec, not this file.
%% physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
FIGSCOPE
PREAMBLE
\begin{document}
PAGES
\end{document}
""".replace("NUM", str(num)).replace("SLUG", slug).replace("SPEC", os.path.relpath(spec_path, ROOT)).replace(
        "FIGSCOPE", figscope).replace("PREAMBLE", S.get("preamble", "")).replace("PAGES", "\n".join(pages))
    gen = sandbox or os.path.join(ROOT, "tools", "sheets", "gen")
    os.makedirs(gen, exist_ok=True)
    tex_path = os.path.join(gen, "%s_solution.tex" % slug)
    open(tex_path, "w").write(tex)
    os.makedirs(os.path.join(ROOT, svgdir), exist_ok=True)
    marks = {k: [K * v[0] + SX, K * v[1] - DY, K * v[2], K * v[3], v[4]] for k, v in S.get("marks", {}).items()}
    json.dump(marks, open(os.path.join(ROOT, svgdir, "marks.json"), "w"), indent=1)
    if run_tex:
        wd = os.path.join(ROOT, "work", "sheets")
        os.makedirs(wd, exist_ok=True)
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory", wd, tex_path],
                           cwd=os.path.join(ROOT, "tools", "sheets"), capture_output=True, text=True)
        log = r.stdout
        if r.returncode:
            die("xelatex failed:\n" + "\n".join(l for l in log.splitlines() if l.startswith("!") or "Error" in l)[:2000])
        bad = [l for l in log.splitlines() if "SHEETERR" in l]
        for l in log.splitlines():
            if "SHEETWARN" in l:
                print("warning:", l.split("SHEETWARN", 1)[1].strip())
        if bad:
            die("layout:\n  " + "\n  ".join(bad))
        pdf = os.path.join(wd, "%s_solution.pdf" % slug)
        for i in range(1, len(pages) + 1):
            subprocess.run(["pdftocairo", "-svg", "-f", str(i), "-l", str(i), pdf, os.path.join(ROOT, svgdir, "sol_%d.svg" % i)], check=True)
    # ------------------------------------------------------------------ the configs
    series = ("BREAKPOINT LAB · EXAM SHEET #%d" if (num >= 26 or S.get("exam_sheet")) else "BREAKPOINT LAB · EXPLAINER %d") % num   # from ep 26: a numbered collection to complete (follows)
    if EX.get("series") != series and not sandbox:
        EX["series"] = series
        json.dump(EX, open(ex_path, "w"), indent=1, ensure_ascii=False)
        open(ex_path, "a").write("\n")
    so_path = os.path.join(ROOT, "configs", "explainer_%02d_%s_solution_en.json" % (num, slug))
    old = json.load(open(so_path)) if os.path.exists(so_path) else {}
    if sandbox:
        so_path = os.path.join(sandbox, "solution.json")
    SO = {
        "id": "explainer-%02d-%s-solution-en" % (num, slug), "engine": "handwrite", "_generated": "tools/sheets/sheet.py " + os.path.relpath(spec_path, ROOT),
        "series": series + (" · WHY" if S.get("why_title") else " · SOLUTION"), "series_suffix": ("EXAM SHEET #%d" if (num >= 26 or S.get("exam_sheet")) else "EXPLAINER %d") % num, "handle": "@BreakpointLabTV",
        "tail": 0.6, "keywords": S.get("keywords", old.get("keywords", "")), "sound": {"mode": "synth"},
        "text_speed": S.get("text_speed", 4000), "fig_speed": S.get("fig_speed", 4600),   # faster for the funnel test (~25 s)
        "start": 0.0, "min_item": S.get("min_item", 0.011),
        "intro": {"img": "../work/explainer_%02d_ex_last.png" % num, "dur": 0.9, "E": [540, 960], "cut": EX.get("intro_cut", 660)},
        "tex": os.path.relpath(tex_path, ROOT), "pencil": {"gain": [0.1, 0.06], "gap": [0.55, 0.25]},
        "marks": "../%s/marks.json" % svgdir, "paper_style": "grid", "ink": {"ink": "#1E2F6E", "sub": "#3A4E86"},
        "hand_img": {"img": "../assets/hand/hand_short.png", "tip": [247.5, 255.3], "scale": 0.48, "write": True},
        "text_bold": 0.7, "grid_alpha": 0.6, "steps": steps + ["Exam sheet"],
        "figure": {"from": "../" + os.path.relpath(ex_path, ROOT), "K": K, "SX": SX, "DY": DY, "k": F.get("k", 1),
                   "answers": F.get("answers", {}), "cues": cues},
        "blocks": [dict(svg="../%s/sol_%d.svg" % (svgdir, i + 1), **b) for i, b in enumerate(blocks)],
    }
    for k in ("cover_question", "cover_bet", "description", "caption", "send_line"):
        if k in EX or k in old:
            SO[k] = old.get(k, EX.get(k))
    json.dump(SO, open(so_path, "w"), indent=1, ensure_ascii=False)
    open(so_path, "a").write("\n")
    print("sheet: %d pages, %d steps -> %s" % (len(pages), len(steps), os.path.relpath(so_path, ROOT)))
    return so_path


if __name__ == "__main__":
    sb = None
    if "--sandbox" in sys.argv:
        sb = os.path.join(ROOT, "work", "v3", os.path.basename(sys.argv[1]).replace("_sheet.json", ""))
        os.makedirs(sb, exist_ok=True)
    build(sys.argv[1], "--no-build" not in sys.argv, sb)
