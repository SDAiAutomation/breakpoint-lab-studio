#!/usr/bin/env python3
"""Writes tools/sheets/v_groove_solution.tex (Explainer 11: ball in a V-groove, statics under 3 forces), marks.json and
live.json. Figure = engine/figure.html's v_groove geometry at rest, shifted DY up (K = 1). Edit this script, not the .tex.
    tools/sheets/build_v_groove.sh
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(HERE, "..", "..", "configs", "explainer_11_v_groove_figure_en.json")))
DY = 420
al = math.radians(cfg["alpha_deg"]); r = cfg["ball_r"]; cx = cfg["cx_v"]; yt = cfg["top_y"] - DY; nd = cfg["notch_depth"]
vy = yt + nd; O = (cx, vy - r / math.cos(al)); w = nd / math.tan(al); bw, bh = cfg["block_w"], cfg["block_h"]
x0, x1 = cx - bw / 2, cx + bw / 2; ppn = cfg["px_per_N"]; mg = cfg["m"] * cfg["g"]; R = mg / (2 * math.cos(al))
L, Lr = mg * ppn, R * ppn
e1 = (O[0] + Lr * math.sin(al), O[1] - Lr * math.cos(al)); e2 = (O[0] - Lr * math.sin(al), O[1] - Lr * math.cos(al))
ticks = "".join(r"\draw[line width=1.1pt] (%.1f,%.1f) -- (%.1f,%.1f);" % (x, yt + bh, x - 16, yt + bh + 20) for x in range(int(x0 - 60 + 6), int(x1 + 60), 22))
arcs = ""
for sgn in (-1, 1):
    px = cx + sgn * w
    arcs += r"\draw[line width=0.9pt,sub,dash pattern=on 6 off 6] (%.1f,%.1f) -- (%.1f,%.1f);" % (px, yt, px - sgn * 70, yt)
    if sgn < 0:
        arcs += r"\draw[line width=1.1pt] ([shift={(46,0)}]%.1f,%.1f) arc[start angle=0,end angle=-%.1f,radius=46];" % (px, yt, math.degrees(al))
    else:
        arcs += r"\draw[line width=1.1pt] ([shift={(-46,0)}]%.1f,%.1f) arc[start angle=180,end angle=%.1f,radius=46];" % (px, yt, 180 + math.degrees(al))
    arcs += r"\node[font=\large] at (%.1f,%.1f) {$\alpha$};" % (px - sgn * 58, yt + 28)
n1 = (math.sin(al), -math.cos(al)); n2 = (-math.sin(al), -math.cos(al))
A = (O[0] - r * n1[0], O[1] - r * n1[1]); Bc = (O[0] - r * n2[0], O[1] - r * n2[1])
a1 = (A[0] + n1[0] * Lr, A[1] + n1[1] * Lr); a2 = (Bc[0] + n2[0] * Lr, Bc[1] + n2[1] * Lr)
def inside(x, y):   # inside the block, outside the V notch
    if not (x0 + 2 < x < x1 - 2 and yt + 2 < y < yt + bh - 2):
        return False
    return not (y < vy and abs(x - cx) < (vy - y) / math.tan(al) + 2)
hat = ""
for k in range(-bh, bw + bh, 18):          # 45° hatching, cut analytically to the section (the layout check measures each stroke)
    run = None
    for i in range(401):
        f = i / 400; x, y = x0 + k + bh * f, yt + bh - bh * f
        if inside(x, y):
            run = run or (x, y); end = (x, y)
        elif run:
            hat += r"\draw[line width=0.7pt,hat] (%.1f,%.1f) -- (%.1f,%.1f);" % (run + end); run = None
    if run:
        hat += r"\draw[line width=0.7pt,hat] (%.1f,%.1f) -- (%.1f,%.1f);" % (run + end)
def rmark(P, n, sg):
    t = (-n[1] * sg, n[0] * sg); q = 14
    return r"\draw[line width=0.8pt,sub] (%.1f,%.1f) -- (%.1f,%.1f) -- (%.1f,%.1f);" % (P[0] + t[0] * q, P[1] + t[1] * q, P[0] + t[0] * q + n[0] * q, P[1] + t[1] * q + n[1] * q, P[0] + n[0] * q, P[1] + n[1] * q)
FIG = r"""\newcommand{\FIGBASE}{%%
  \draw[line width=2.3pt] (%(h0).1f,%(hy).1f) -- (%(h1).1f,%(hy).1f); %(ticks)s
  \fill[blk] (%(x0).1f,%(hy).1f) -- (%(x0).1f,%(yt).1f) -- (%(n0).1f,%(yt).1f) -- (%(cx).1f,%(vy).1f) -- (%(n1).1f,%(yt).1f) -- (%(x1).1f,%(yt).1f) -- (%(x1).1f,%(hy).1f) -- cycle; %(hat)s
  \draw[line width=2.3pt,line join=round] (%(x0).1f,%(hy).1f) -- (%(x0).1f,%(yt).1f) -- (%(n0).1f,%(yt).1f) -- (%(cx).1f,%(vy).1f) -- (%(n1).1f,%(yt).1f) -- (%(x1).1f,%(yt).1f) -- (%(x1).1f,%(hy).1f) -- cycle;
  \draw[line width=3.2pt,line join=round] (%(n0).1f,%(yt).1f) -- (%(cx).1f,%(vy).1f) -- (%(n1).1f,%(yt).1f);
  %(arcs)s
  \shade[inner color=white,outer color=ballc,shading=radial] ([shift={(%(sx).1f,%(sy).1f)}]%(ox).1f,%(oy).1f) circle (%(r2)d); \fill[white,opacity=0] (%(ox).1f,%(oy).1f) circle (%(r)d); \draw[line width=2.3pt] (%(ox).1f,%(oy).1f) circle (%(r)d);
  \fill (%(ox).1f,%(oy).1f) circle (5); \node[anchor=west,font=\large] at (%(olx).1f,%(oly).1f) {$O$};
  \draw[F,mgc] (%(ox).1f,%(oy).1f) -- (%(ox).1f,%(my).1f); \node[mgc,anchor=west,font=\large] at (%(mlx).1f,%(mly).1f) {$m g$};
  %(rm)s
  \draw[F,acc] (%(ax).1f,%(ay).1f) -- (%(e1x).1f,%(e1y).1f); \node[acc,anchor=east] at (%(l1x).1f,%(ly).1f) {$R_1$};
  \draw[F,acc] (%(bx).1f,%(by).1f) -- (%(e2x).1f,%(e2y).1f); \node[acc,anchor=west] at (%(l2x).1f,%(ly).1f) {$R_2$};
  \fill (%(ax).1f,%(ay).1f) circle (5); \fill (%(bx).1f,%(by).1f) circle (5);
  \node[anchor=east,font=\large] at (%(alx).1f,%(aly).1f) {$A$}; \node[anchor=west,font=\large] at (%(blx).1f,%(aly).1f) {$B$};
}
\newcommand{\FIGASK}{\node[acc] at (%(cx)d,%(qy)d) {$R_1 = R_2 = ?$};}""" % dict(
    h0=x0 - 60, h1=x1 + 60, hy=yt + bh, ticks=ticks, x0=x0, x1=x1, yt=yt, n0=cx - w, n1=cx + w, cx=cx, vy=vy, arcs=arcs, hat=hat,
    ox=O[0], oy=O[1], r=r, sx=0, sy=0, r2=r, olx=O[0] + 10, oly=O[1] - 14, my=O[1] + L, mlx=O[0] + 10, mly=O[1] + L - 6,
    rm=rmark(A, n1, 1) + rmark(Bc, n2, -1), ax=A[0], ay=A[1], bx=Bc[0], by=Bc[1], e1x=a1[0], e1y=a1[1], e2x=a2[0], e2y=a2[1],
    l1x=cx - w - 24, l2x=cx + w + 24, ly=yt - 30, alx=A[0] - 12, blx=Bc[0] + 12, aly=A[1] + 30, qy=yt + bh + 58)
# the "= ?" of R2 is drawn with its own name so that page 3's label replaces the whole "R2" label cleanly: the base keeps R_2 hidden under it
RES = r"""\node[acc] at (%d,%d) {$R_1 = R_2 = 20\ \text{N}$};""" % (cx, yt + bh + 58)
MARKS = {"R": [cx - 190, yt + bh + 28, 380, 62, "#6B3FC4"], "Rs": [A[0] - 40, O[1] - 40, Bc[0] - A[0] + 80, A[1] - O[1] + 70, "#6B3FC4"], "walls": [cx - w - 30, yt - 20, 2 * w + 60, nd + 40, "#2A62A8"],
         "mg": [O[0] - 40, O[1], 120, L + 30, "#2E8B57"]}
LIVE = {"kind": "forces", "O": list(O), "Ac": list(A), "Bc": list(Bc), "ppn": ppn, "tppn": 7.5, "al": al, "mg": mg, "R": R, "A": [820, O[1] - 60], "label": [60, O[1] + 40], "tlabel": [800, O[1] + 140]}
OUTD = os.path.join(HERE, "..", "..", "assets", "sheets", "explainer_11"); os.makedirs(OUTD, exist_ok=True)
json.dump(MARKS, open(os.path.join(OUTD, "marks.json"), "w"), indent=1); json.dump(LIVE, open(os.path.join(OUTD, "live.json"), "w"), indent=1)
TEX = r"""%% Explainer 11 (ball in a V-groove, statics under three forces). GENERATED by tools/sheets/make_v_groove.py:
%% edit the script, not this file. physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
\definecolor{mgc}{HTML}{237A4B}\definecolor{blk}{HTML}{EFECE4}\definecolor{ballc}{HTML}{A9B4C6}\definecolor{hat}{HTML}{D6D2C9}
\newcommand{\FIG}{\begin{scope}[shift={(0,19.2)},x=0.01cm,y=-0.01cm,every node/.style={font=\Large}]}
%(FIG)s
\begin{document}
%% 1: title
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {Solution};
\end{tikzpicture}
%% 2: the figure
\begin{tikzpicture}\page\FIG\FIGBASE\end{scope}\end{tikzpicture}
%% 3: the unknowns' '= ?' (replaced by the result)
\begin{tikzpicture}\page\FIG\FIGASK\end{scope}\end{tikzpicture}
%% 4: (1) system
\begin{tikzpicture}\page
  \step{1}{System}
  \WL{7.0}{The ball, at rest (Earth frame)}
  \WL{6.15}{Smooth walls: each $\vec R \perp$ its wall}
\end{tikzpicture}
%% 5: (2) forces
\begin{tikzpicture}\page
  \step{2}{Forces}
  \WL{7.0}{$m\vec g$ at $O$, \ $\vec R_1$ at $A$, \ $\vec R_2$ at $B$}
  \NL{6.15}{$\vec R \perp$ wall, line through $O$}
  \NL{5.4}{so $\vec R$ makes $\alpha$ with the vertical}
\end{tikzpicture}
%% 6: (3) equilibrium
\begin{tikzpicture}\page
  \step{3}{Equilibrium}
  \node[font=\LARGE] at (4.7,6.75) {$m\vec g + \vec R_1 + \vec R_2 = \vec 0$};
\end{tikzpicture}
%% 7: (4) on x
\begin{tikzpicture}\page
  \step{4}{Axis x}
  \WL{7.0}{$R_1\sin\alpha - R_2\sin\alpha = 0$}
  \WL{6.15}{$\Rightarrow\ R_1 = R_2 = R$}
\end{tikzpicture}
%% 8: (5) on y
\begin{tikzpicture}\page
  \step{5}{Axis y}
  \WL{7.0}{$R\cos\alpha + R\cos\alpha - mg = 0$}
  \WL{6.15}{$2R\cos\alpha = mg$}
\end{tikzpicture}
%% 9: the common mistake
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,7.85) {Common mistake};
  \node[font=\LARGE,sub] (w) at (5.4,7.0) {$R = mg/2 = 10\ \text{N}$}; \draw[err,line width=1.8pt] (w.west) -- (w.east);
  \NL{6.1}{only true on a flat floor ($\alpha = 0$)}
  \NL{5.3}{tilted walls lift less: they push harder}
\end{tikzpicture}
%% 10: (6) solve
\begin{tikzpicture}\page
  \step{6}{Solve}
  \node[font=\LARGE] at (4.7,6.75) {$R = \dfrac{mg}{2\cos\alpha}$};
\end{tikzpicture}
%% 11: numbers
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] at (0.9,5.45) {$R = \dfrac{2.0 \times 10}{2 \times 0.5}$};
\end{tikzpicture}
%% 12: the result
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] (ph) at (0.9,5.45) {\phantom{$R = \dfrac{2.0 \times 10}{2 \times 0.5}$}};
  \node[anchor=west,font=\LARGE] (eq) at (ph.east) {$=$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=5pt,font=\LARGE] at (eq.east) {$20\ \text{N}$};
\end{tikzpicture}
%% 13: the result on the figure (replaces page 3)
\begin{tikzpicture}\page\FIG
  %(RES)s
\end{scope}\end{tikzpicture}
%% 14: the bet's answer
\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (8.5,8.1) {Answer B};
\end{tikzpicture}
%% 15: (7) check
\begin{tikzpicture}\page
  \step{7}{Check}
  \WL{7.0}{$\alpha = 0$ (flat): $R = mg/2$ \checkmark}
  \WL{6.15}{$R = mg$: 3 equal forces at $120^\circ$}
  \WL{5.3}{their triangle closes \checkmark}
\end{tikzpicture}
%% 16: the exam sheet, on the whole page
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{16}{16}\selectfont] at (5.4,14.55) {Remember this};
  \node[font=\pop\fontsize{12}{12}\selectfont,gold] at (5.4,13.85) {Exam sheet \#11 \ $\cdot$ \ Statics, 3 forces};
  \node[anchor=west,font=\large,sub] at (0.9,12.75) {At rest};
  \node[font=\huge] at (4.7,11.95) {$\sum \vec F = \vec 0$};
  \node[anchor=west,font=\large,sub] at (0.9,10.9) {3 forces: their lines meet at one point};
  \node[anchor=west,font=\large,sub] at (0.9,10.2) {Smooth wall: $\vec R \perp$ wall};
  \node[anchor=west,font=\large,sub] at (0.9,9.2) {Ball in a V (walls at $\alpha$)};
  \node[draw=gold,line width=1.4pt,rounded corners=6pt,inner sep=7pt,font=\huge] at (4.7,8.1) {$R = \dfrac{mg}{2\cos\alpha}$};
  \node[draw=err,line width=1.4pt,rounded corners=8pt,inner sep=7pt,font=\Large,err] at (4.7,6.4) {Trap: each wall $\neq mg/2$};
  \node[font=\large] at (4.7,5.45) {\textcolor{gold}{1}\,System \ \textcolor{gold}{2}\,Forces \ \textcolor{gold}{3}\,Equilibrium \ \textcolor{gold}{4}\,Axis $x$};
  \node[font=\large] at (4.7,5.0) {\textcolor{gold}{5}\,Axis $y$ \ \textcolor{gold}{6}\,Solve \ \textcolor{gold}{7}\,Check};
\end{tikzpicture}
\end{document}
""" % dict(FIG=FIG, RES=RES)
open(os.path.join(HERE, "v_groove_solution.tex"), "w").write(TEX)
print("ok R = %.2f N" % R)
