#!/usr/bin/env python3
"""Writes tools/sheets/v_groove_solution.tex (Explainer 11: ball in a V-groove with two walls at alpha and beta, statics
under three forces), marks.json and live.json. Figure = engine/figure.html's v_groove geometry at rest, shifted DY up
(K = 1). Edit this script, not the .tex.
    tools/sheets/build_v_groove.sh
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(HERE, "..", "..", "configs", "explainer_11_v_groove_figure_en.json")))
DY = 440
al, be = math.radians(cfg["alpha_deg"]), math.radians(cfg["beta_deg"]); r = cfg["ball_r"]; cx = cfg["cx_v"]
yt = cfg["top_y"] - DY; nd = cfg["notch_depth"]; vy = yt + nd; bh = cfg["block_h"]; x0, x1 = cfg["block_x0"], cfg["block_x1"]
uL = (-math.cos(al), -math.sin(al)); uR = (math.cos(be), -math.sin(be)); bxy = (uL[0] + uR[0], uL[1] + uR[1]); bl = math.hypot(*bxy)
d = r / math.sin((math.pi - al - be) / 2); O = (cx + d * bxy[0] / bl, vy + d * bxy[1] / bl)
wl, wr = nd / math.tan(al), nd / math.tan(be); ppn = cfg["px_per_N"]; mg = cfg["m"] * cfg["g"]
R1 = mg * math.sin(be) / math.sin(al + be); R2 = mg * math.sin(al) / math.sin(al + be); L = mg * ppn
n1 = (math.sin(al), -math.cos(al)); n2 = (-math.sin(be), -math.cos(be))
A = (O[0] - r * n1[0], O[1] - r * n1[1]); Bc = (O[0] - r * n2[0], O[1] - r * n2[1])
a1 = (A[0] + n1[0] * R1 * ppn, A[1] + n1[1] * R1 * ppn); a2 = (Bc[0] + n2[0] * R2 * ppn, Bc[1] + n2[1] * R2 * ppn)
poly = [(x0, yt + bh), (x0, yt), (cx - wl, yt), (cx, vy), (cx + wr, yt), (x1, yt), (x1, yt + bh)]
P = " -- ".join("(%.1f,%.1f)" % p for p in poly) + " -- cycle"
def inside(x, y):   # inside the block, outside the V notch
    if not (x0 + 2 < x < x1 - 2 and yt + 2 < y < yt + bh - 2):
        return False
    if y >= vy:
        return True
    return not (cx - (vy - y) / math.tan(al) - 2 < x < cx + (vy - y) / math.tan(be) + 2)
hat = ""
for k in range(-bh, x1 - x0 + bh, 18):          # 45° hatching, cut analytically to the section (the layout check measures each stroke)
    run = None
    for i in range(401):
        f = i / 400; x, y = x0 + k + bh * f, yt + bh - bh * f
        if inside(x, y):
            run = run or (x, y); end = (x, y)
        elif run:
            hat += r"\draw[line width=0.7pt,hat] (%.1f,%.1f) -- (%.1f,%.1f);" % (run + end); run = None
    if run:
        hat += r"\draw[line width=0.7pt,hat] (%.1f,%.1f) -- (%.1f,%.1f);" % (run + end)
ticks = "".join(r"\draw[line width=1.1pt] (%.1f,%.1f) -- (%.1f,%.1f);" % (x, yt + bh, x - 16, yt + bh + 20) for x in range(int(x0 - 50 + 6), int(x1 + 50), 22))
def rmark(Pt, n, sg):
    t = (-n[1] * sg, n[0] * sg); q = 14
    return r"\draw[line width=0.8pt,sub] (%.1f,%.1f) -- (%.1f,%.1f) -- (%.1f,%.1f);" % (Pt[0] + t[0] * q, Pt[1] + t[1] * q, Pt[0] + t[0] * q + n[0] * q, Pt[1] + t[1] * q + n[1] * q, Pt[0] + n[0] * q, Pt[1] + n[1] * q)
la = (cx + 74 * math.cos(math.pi + al / 2), vy + 74 * math.sin(math.pi + al / 2)); lb = (cx + 88 * math.cos(-be / 2), vy + 88 * math.sin(-be / 2))
FIG = r"""\newcommand{\FIGBASE}{%%
  \draw[line width=2.3pt] (%(h0).1f,%(hy).1f) -- (%(h1).1f,%(hy).1f); %(ticks)s
  \fill[blk] %(P)s; %(hat)s
  \draw[line width=2.3pt,line join=round] %(P)s;
  \draw[line width=3.2pt,line join=round] (%(n0).1f,%(yt).1f) -- (%(cx).1f,%(vy).1f) -- (%(n1).1f,%(yt).1f);
  \draw[line width=0.9pt,sub,dash pattern=on 6 off 6] (%(v0).1f,%(vy).1f) -- (%(v1).1f,%(vy).1f);
  \draw[line width=1.1pt] ([shift={(-48,0)}]%(cx).1f,%(vy).1f) arc[start angle=180,end angle=%(ea).1f,radius=48];
  \draw[line width=1.1pt] ([shift={(62,0)}]%(cx).1f,%(vy).1f) arc[start angle=0,end angle=%(eb).1f,radius=62];
  \node[font=\large] at (%(lax).1f,%(lay).1f) {$\alpha$}; \node[font=\large] at (%(lbx).1f,%(lby).1f) {$\beta$};
  \shade[inner color=white,outer color=ballc,shading=radial] (%(ox).1f,%(oy).1f) circle (%(r)d); \draw[line width=2.3pt] (%(ox).1f,%(oy).1f) circle (%(r)d);
  \fill (%(ox).1f,%(oy).1f) circle (5); \node[anchor=west,font=\large] at (%(olx).1f,%(oly).1f) {$O$};
  \draw[F,mgc] (%(ox).1f,%(oy).1f) -- (%(ox).1f,%(my).1f); \node[mgc,anchor=east,font=\large] at (%(mlx).1f,%(mly).1f) {$m g$};
  %(rm)s
  \draw[F,acc] (%(ax).1f,%(ay).1f) -- (%(e1x).1f,%(e1y).1f); \node[acc,anchor=east] at (%(l1x).1f,%(ly).1f) {$R_1$};
  \draw[F,acc] (%(bx).1f,%(by).1f) -- (%(e2x).1f,%(e2y).1f); \node[acc,anchor=west] at (%(l2x).1f,%(ly).1f) {$R_2$};
  \fill (%(ax).1f,%(ay).1f) circle (5); \fill (%(bx).1f,%(by).1f) circle (5);
  \node[anchor=east,font=\large] at (%(alx).1f,%(aly).1f) {$A$}; \node[anchor=west,font=\large] at (%(blx).1f,%(bly).1f) {$B$};
}
\newcommand{\FIGASK}{\node[acc] at (%(qx)d,%(qy)d) {$R_1 = ?$ \quad $R_2 = ?$};}""" % dict(
    h0=x0 - 50, h1=x1 + 50, hy=yt + bh, ticks=ticks, P=P, hat=hat, n0=cx - wl, n1=cx + wr, cx=cx, vy=vy, yt=yt,
    v0=cx - 120, v1=cx + 130, ea=180 + math.degrees(al), eb=-math.degrees(be), lax=la[0], lay=la[1] - 2, lbx=lb[0], lby=lb[1] - 2,
    ox=O[0], oy=O[1], r=r, olx=O[0] + 10, oly=O[1] - 14, my=O[1] + L, mlx=O[0] - 10, mly=O[1] + L - 14,
    rm=rmark(A, n1, 1) + rmark(Bc, n2, -1), ax=A[0], ay=A[1], bx=Bc[0], by=Bc[1], e1x=a1[0], e1y=a1[1], e2x=a2[0], e2y=a2[1],
    l1x=cx - wl - 24, l2x=cx + wr + 24, ly=yt - 30, alx=A[0] - 12, aly=A[1] + 24, blx=Bc[0] + 10, bly=Bc[1] + 28,
    qx=(x0 + x1) // 2, qy=yt + bh + 58)
RES = r"""\node[acc] at (%d,%d) {$R_1 = 10\ \text{N}$ \quad $R_2 = 17.3\ \text{N}$};""" % ((x0 + x1) // 2, yt + bh + 58)
MARKS = {"R": [(x0 + x1) / 2 - 230, yt + bh + 28, 460, 62, "#6B3FC4"], "Rs": [A[0] - 40, O[1] - 40, Bc[0] - A[0] + 80, Bc[1] - O[1] + 80, "#6B3FC4"],
         "walls": [cx - wl - 10, yt - 20, wl + wr + 20, nd + 40, "#2A62A8"], "mg": [O[0] - 60, O[1], 120, L + 30, "#2E8B57"]}
LIVE = {"kind": "forces", "O": list(O), "Ac": list(A), "Bc": list(Bc), "n1": list(n1), "n2": list(n2), "ppn": ppn, "tppn": 7.0,
        "mg": mg, "R1": R1, "R2": R2, "A": [905, O[1] - 60], "label": [60, O[1] - 60], "tlabel": [770, O[1] + 120]}
OUTD = os.path.join(HERE, "..", "..", "assets", "sheets", "explainer_11"); os.makedirs(OUTD, exist_ok=True)
json.dump(MARKS, open(os.path.join(OUTD, "marks.json"), "w"), indent=1); json.dump(LIVE, open(os.path.join(OUTD, "live.json"), "w"), indent=1)
TEX = r"""%% Explainer 11 (ball in a V-groove, walls at alpha and beta, statics under three forces). GENERATED by tools/sheets/make_v_groove.py:
%% edit the script, not this file. physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
\definecolor{mgc}{HTML}{237A4B}\definecolor{blk}{HTML}{EFECE4}\definecolor{ballc}{HTML}{A9B4C6}\definecolor{hat}{HTML}{D6D2C9}
\newcommand{\FIG}{\begin{scope}[shift={(0,%(SH).2f)},x=0.01cm,y=-0.01cm,every node/.style={font=\Large}]}
%(FIG)s
\begin{document}
%% 1: title
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {Solution};
\end{tikzpicture}
%% 2: the figure
\begin{tikzpicture}\page\FIG\FIGBASE\end{scope}\end{tikzpicture}
%% 3: the unknowns (replaced by the result)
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
  \NL{5.4}{$\vec R_1$ at $\alpha$, \ $\vec R_2$ at $\beta$ from the vertical}
\end{tikzpicture}
%% 6: (3) equilibrium
\begin{tikzpicture}\page
  \step{3}{Equilibrium}
  \node[font=\LARGE] at (4.7,6.75) {$m\vec g + \vec R_1 + \vec R_2 = \vec 0$};
\end{tikzpicture}
%% 7: (4) on x
\begin{tikzpicture}\page
  \step{4}{Axis x}
  \WL{7.0}{$R_1\sin\alpha - R_2\sin\beta = 0$}
\end{tikzpicture}
%% 8: (5) on y
\begin{tikzpicture}\page
  \step{5}{Axis y}
  \WL{7.0}{$R_1\cos\alpha + R_2\cos\beta - mg = 0$}
\end{tikzpicture}
%% 9: the common mistake
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,7.85) {Common mistake};
  \node[font=\Large,sub] (w) at (5.4,7.0) {the steep wall pushes harder}; \draw[err,line width=1.8pt] (w.west) -- (w.east);
  \NL{6.1}{a steep wall pushes almost sideways:}
  \NL{5.3}{it lifts little, the gentle one lifts most}
\end{tikzpicture}
%% 10: (6) solve: R1 from x, into y
\begin{tikzpicture}\page
  \step{6}{Solve}
  \NL{7.05}{from $x$:}
  \node[font=\Large] at (4.7,6.3) {$R_1 = R_2\,\dfrac{\sin\beta}{\sin\alpha}$};
  \NL{5.3}{into $y$, then multiply by $\sin\alpha$:}
\end{tikzpicture}
%% 11: (6) the bracket is sin(alpha + beta)
\begin{tikzpicture}\page
  \step{6}{Solve}
  \node[font=\large] at (4.7,7.0) {$R_2\,(\sin\beta\cos\alpha + \cos\beta\sin\alpha) = mg\sin\alpha$};
  \NL{6.15}{bracket: \ $\sin\beta\cos\alpha + \cos\beta\sin\alpha$}
  \NL{5.4}{$= \sin(\alpha + \beta)$ \ (addition formula)}
\end{tikzpicture}
%% 12: (6) the two results
\begin{tikzpicture}\page
  \step{6}{Solve}
  \node[font=\Large] at (4.7,6.95) {$R_2 = \dfrac{mg\sin\alpha}{\sin(\alpha + \beta)}$};
  \node[font=\Large] at (4.7,5.7) {$R_1 = R_2\,\dfrac{\sin\beta}{\sin\alpha} = \dfrac{mg\sin\beta}{\sin(\alpha + \beta)}$};
\end{tikzpicture}
%% 13: numbers, R1
\begin{tikzpicture}\page
  \step{6}{Solve}
  \NL{7.05}{$\sin(\alpha + \beta) = \sin 90^\circ = 1$}
  \node[anchor=west,font=\LARGE] (p1) at (0.9,6.15) {$R_1 = 20 \times 0.5 =$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=4pt,font=\LARGE] at (p1.east) {$10\ \text{N}$};
\end{tikzpicture}
%% 14: numbers, R2
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] (p2) at (0.9,5.25) {$R_2 = 20 \times 0.866 \approx$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=4pt,font=\LARGE] at (p2.east) {$17.3\ \text{N}$};
\end{tikzpicture}
%% 15: the result on the figure (replaces page 3)
\begin{tikzpicture}\page\FIG
  %(RES)s
\end{scope}\end{tikzpicture}
%% 16: the bet's answer
\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (8.5,8.1) {Answer B};
\end{tikzpicture}
%% 17: (7) check
\begin{tikzpicture}\page
  \step{7}{Check}
  \WL{7.0}{$\alpha = \beta$: \ $R = mg/(2\cos\alpha)$ \checkmark}
  \WL{6.15}{$\alpha + \beta = 90^\circ$: \ $R_1^2 + R_2^2 = (mg)^2$}
  \WL{5.3}{$100 + 300 = 400$ \checkmark}
\end{tikzpicture}
%% 18: the exam sheet, on the whole page
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{16}{16}\selectfont] at (5.4,14.55) {Remember this};
  \node[font=\pop\fontsize{12}{12}\selectfont,gold] at (5.4,13.85) {Exam sheet \#11 \ $\cdot$ \ Statics, 3 forces};
  \node[anchor=west,font=\large,sub] at (0.9,12.75) {At rest};
  \node[font=\huge] at (4.7,11.95) {$\sum \vec F = \vec 0$};
  \node[anchor=west,font=\large,sub] at (0.9,11.05) {Smooth wall: $\vec R \perp$ wall, at the contact};
  \node[anchor=west,font=\large,sub] at (0.9,10.45) {Ball in a V (walls at $\alpha$, $\beta$)};
  \node[draw=gold,line width=1.4pt,rounded corners=6pt,inner sep=6pt,font=\Large] at (4.7,9.45) {$R_1 = \dfrac{mg\sin\beta}{\sin(\alpha+\beta)}$};
  \node[draw=gold,line width=1.4pt,rounded corners=6pt,inner sep=6pt,font=\Large] at (4.7,7.8) {$R_2 = \dfrac{mg\sin\alpha}{\sin(\alpha+\beta)}$};
  \node[draw=err,line width=1.4pt,rounded corners=8pt,inner sep=7pt,font=\Large,err] at (4.7,6.35) {Trap: steeper wall $\neq$ bigger push};
  \node[font=\large] at (4.7,5.45) {\textcolor{gold}{1}\,System \ \textcolor{gold}{2}\,Forces \ \textcolor{gold}{3}\,Equilibrium \ \textcolor{gold}{4}\,Axis $x$};
  \node[font=\large] at (4.7,5.0) {\textcolor{gold}{5}\,Axis $y$ \ \textcolor{gold}{6}\,Solve \ \textcolor{gold}{7}\,Check};
\end{tikzpicture}
\end{document}
""" % dict(FIG=FIG, RES=RES, SH=19.2)   # px above already include -DY
open(os.path.join(HERE, "v_groove_solution.tex"), "w").write(TEX)
print("ok R1 = %.2f N, R2 = %.2f N" % (R1, R2))
