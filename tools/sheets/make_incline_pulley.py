#!/usr/bin/env python3
"""Writes tools/sheets/incline_pulley_solution.tex (Explainer 07), the figure computed from the same geometry as
engine/figure.html (system incline_pulley, first pose), so the exercise's figure morphs exactly onto it.
    python3 tools/sheets/make_incline_pulley.py && cd tools/sheets && xelatex -output-directory ../../work/sheets incline_pulley_solution.tex
"""
import math, os
al = math.radians(30); A = (300.0, 720.0); L = 520.0
u = (math.cos(al), math.sin(al)); n = (math.sin(al), -math.cos(al)); w, h, r = 100.0, 64.0, 56.0; yg = A[1] + L * u[1]
B = (A[0] + L * u[0], yg); s0 = 150.0
P = lambda p, a, q=(0, 0), b=0: (p[0] + a * q[0], p[1] + a * q[1]) if b == 0 else None
def add(*terms):
    x = y = 0.0
    for k, v in terms:
        x += k * v[0]; y += k * v[1]
    return (x, y)
Pc = add((1, A), (h / 2 - r, n), (-(r + 50), u))
C = add((1, A), (s0, u), (h / 2, n))
T0 = add((1, Pc), (r, n)); Q = add((1, C), (-w / 2, u))
a0 = add((1, A), (s0 - w / 2, u))
o = add((1, A), (420, u), (170, n))
f = lambda p: "(%.1f,%.1f)" % p
corners = [add((1, C), (sx * w / 2, u), (sy * h / 2, n)) for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
hatch = "\n".join(r"  \draw[line width=1.2pt] (%d,%.1f) -- (%d,%.1f);" % (x, yg, x - 16, yg + 20) for x in range(156, int(B[0] + 110), 22))
arc = " -- ".join(f((B[0] + 78 * math.cos(math.pi + t * al / 12), B[1] + 78 * math.sin(math.pi + t * al / 12))) for t in range(13))
FIG = r"""\newcommand{\FIGBASE}{%%
  \draw[line width=2.3pt] (%(x0)d,%(yg).1f) -- (%(x1).1f,%(yg).1f);
%(hatch)s
  \draw[line width=2.3pt] (300,720) -- %(B)s; \draw[line width=2.3pt] (300,720) -- (300,%(yg).1f);
  \draw[line width=1.9pt] (%(pcx).1f,%(pcy).1f) -- (%(pcx).1f,%(yg).1f); \draw[line width=2.3pt] (%(pcx).1f-26,%(yg).1f) -- (%(pcx).1f+26,%(yg).1f);
  \draw[line width=2pt] %(T0)s -- %(Q)s;
  \draw[line width=2.3pt,fill=paper] (%(pcx).1f,%(pcy).1f) circle (0.56cm); \draw[line width=1.2pt] (%(pcx).1f,%(pcy).1f) circle (0.448cm);
  \foreach \a in {0,120,240}{\draw[line width=1.2pt] ($(%(pcx).1f,%(pcy).1f)+(\a:0.09cm)$) -- ($(%(pcx).1f,%(pcy).1f)+(\a:0.437cm)$);}
  \fill (%(pcx).1f,%(pcy).1f) circle (0.073cm); \fill[paper] (%(pcx).1f,%(pcy).1f) circle (0.028cm);
  \draw[line width=2.3pt,fill=fill] %(c0)s -- %(c1)s -- %(c2)s -- %(c3)s -- cycle; \node at %(C)s {$S$};
  \draw[line width=1.5pt] %(t0)s -- %(t1)s; \node at %(Alab)s {$A$}; \node at (%(bx).1f,%(by).1f) {$B$};
  \draw[line width=1.2pt] %(arc)s; \node at (%(alx).1f,%(aly).1f) {$\alpha$}; \node at (%(jx).1f,%(jy).1f) {$J$};
  \draw[line width=1.2pt,-{Latex[length=5pt]}] (%(gx).1f,640) -- (%(gx).1f,740); \node[left] at (%(gx).1f-6,700) {$g$};
  \draw[F,tens] %(Q)s -- %(Tt)s; \node[tensT] at %(Tlab)s {$T = ?$};
  \draw[F,acc] %(oa)s -- %(ob)s; \node[acc] at %(olab)s {$a$};
}""" % dict(x0=B[0] - 110 - 450 + 0 if False else int(A[0] - 150), x1=B[0] + 110, yg=yg, hatch=hatch, B=f(B), pcx=Pc[0], pcy=Pc[1], T0=f(T0), Q=f(Q),
            c0=f(corners[0]), c1=f(corners[1]), c2=f(corners[2]), c3=f(corners[3]), C=f(C),
            t0=f(add((1, a0), (-14, n))), t1=f(add((1, a0), (10, n))), Alab=f(add((1, a0), (-44, n), (-30, u), (0, (0, 0))) if True else 0),
            bx=B[0] + 6, by=B[1] + 36, arc=arc, alx=B[0] - 112, aly=B[1] - 30, jx=Pc[0] - r - 34, jy=Pc[1] - 2, gx=B[0] + 100,
            Tt=f(add((1, Q), (-120, u))), Tlab=f(add((1, Q), (-92, u), (58, n), (-14, (0, 1)))),
            oa=f(add((1, o), (-10, u))), ob=f(add((1, o), (110, u))), olab=f(add((1, o), (50, u), (30, n), (-2, (0, 1)))))
# forces on S, from its centre (course convention): weight P down, normal R perpendicular to the incline
FORCES = r"""\draw[ext,line width=0.9pt,rounded corners=6pt,err] %(d0)s -- %(d1)s -- %(d2)s -- %(d3)s -- cycle;
  \draw[F,wgt] %(C)s -- %(Pt)s; \node[wgt,right] at %(Plab)s {$m\vec g$};
  \draw[F,norm] %(C)s -- %(Rt)s; \node[norm,right] at %(Rlab)s {$\vec N$};""" % dict(
    d0=f(add((1, C), (-w / 2 - 22, u), (-h / 2 - 16, n))), d1=f(add((1, C), (w / 2 + 22, u), (-h / 2 - 16, n))),
    d2=f(add((1, C), (w / 2 + 22, u), (h / 2 + 16, n))), d3=f(add((1, C), (-w / 2 - 22, u), (h / 2 + 16, n))),
    C=f(C), Pt=f(add((1, C), (120, (0, 1)))), Plab=f(add((1, C), (108, (0, 1)), (6, (1, 0)))),
    Rt=f(add((1, C), (118, n))), Rlab=f(add((1, C), (112, n), (8, (1, 0)))))
# the frame: a separate axes triad in the wedge (x along the incline, the way S moves; y perpendicular, out of it)
O = (590.0, 720.0)   # in the free space above the incline's lower half
AXES = r"""\draw[line width=1.6pt,-{Latex[length=6pt]}] %(O)s -- %(X)s; \node at %(XL)s {$x$};
  \draw[line width=1.6pt,-{Latex[length=6pt]}] %(O)s -- %(Y)s; \node at %(YL)s {$y$};
  \fill %(O)s circle (0.05cm); \node at %(OL)s {\large $O$};""" % dict(O=f(O), X=f(add((1, O), (110, u))), XL=f(add((1, O), (128, u), (-16, n))),
    Y=f(add((1, O), (90, n))), YL=f(add((1, O), (104, n), (-14, u))), OL=f(add((1, O), (-22, n), (-12, u))))
# the weight projected on the axes (dashed components, the course's convention)
mgx, mgy = add((1, C), (120 * math.sin(al), u)), add((1, C), (-120 * math.cos(al), n))
COMP = r"""\draw[line width=0.8pt,wgt,dash pattern=on 3pt off 2pt] %(Pt)s -- %(mgx)s; \draw[line width=0.8pt,wgt,dash pattern=on 3pt off 2pt] %(Pt)s -- %(mgy)s;
  \draw[line width=1.6pt,wgt,-{Latex[length=6pt]}] %(C)s -- %(mgx)s; \draw[line width=1.6pt,wgt,-{Latex[length=6pt]}] %(C)s -- %(mgy)s;
  %% (no labels on the components: the projections page names them while they glow on the figure)""" % dict(
    Pt=f(add((1, C), (120, (0, 1)))), mgx=f(mgx), mgy=f(mgy), C=f(C), lx=f(add((1, mgx), (85, u), (28, n))), ly=f(add((1, mgy), (-30, n), (-12, (1, 0)))))
import json
def box(pts, pad=18, col="#000"):
    xs = [p[0] for p in pts]; ys = [p[1] - 190 for p in pts]
    return [min(xs) - pad, min(ys) - pad, max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad, col]
MARKS = {"mg": box([C, add((1, C), (128, (0, 1)))], col="#1B7F43"),
         "N": box([C, add((1, C), (126, n))], col="#2A62A8"),
         "T": box([Q, add((1, Q), (-124, u))], col="#E8A10C"),
         "axes": box([O, add((1, O), (125, u)), add((1, O), (100, n))], col="#16181C"),
         "mgx": box([C, mgx], col="#1B7F43"), "mgy": box([C, mgy], col="#1B7F43"),
         "block": box(corners, pad=14, col="#C0392B")}
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sheets", "explainer_07"), exist_ok=True)
json.dump(MARKS, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sheets", "explainer_07", "marks.json"), "w"), indent=1)
TEX = r"""%% Explainer 07 (block on an incline, rope unwinding from a pulley with inertia): the solution written by hand, one block
%% per page on the 1080 x 1920 canvas. GENERATED by tools/sheets/make_incline_pulley.py (the figure = engine/figure.html's
%% incline_pulley geometry, first pose): edit the script, not this file. physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
\definecolor{norm}{HTML}{2A62A8}
%% the figure in the engine's px (y down), shifted 190 px up: engine (x, y) -> canvas (x, y - 190)
\newcommand{\FIG}{\begin{scope}[shift={(0,21.1)},x=0.01cm,y=-0.01cm,every node/.style={font=\Large}]}
%(FIG)s
\begin{document}
%% 1: title (at once)
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {Solution};
\end{tikzpicture}
%% 2: the figure (at once: it comes from the exercise)
\begin{tikzpicture}\page\FIG\FIGBASE\end{scope}\end{tikzpicture}
%% 3: (1) system
\begin{tikzpicture}\page
  \step{1}{System}
  \WL{7.0}{The block $S$ alone}
  \NL{6.15}{the pulley is another system (inertia $J$)}
\end{tikzpicture}
%% 4: (2) frame
\begin{tikzpicture}\page
  \step{2}{Frame}
  \WL{7.0}{Ground frame, assumed inertial}
  \WL{6.1}{Axes: $x$ along the incline, $y \perp$}
\end{tikzpicture}
%% 5: (3) forces on the figure
\begin{tikzpicture}\page\FIG
  %(FORCES)s
\end{scope}\end{tikzpicture}
%% 6: (3) forces, written
\begin{tikzpicture}\page
  \step{3}{Forces}
  \WL{7.0}{$S$: weight \textcolor{wgt}{$m\vec g$}, \textcolor{norm}{$\vec N$}, \textcolor{tensT}{$\vec T$}}
  \NL{6.15}{no friction: normal force $\vec N \perp$ incline}
\end{tikzpicture}
%% 7: (4) work of each force from A to B
\begin{tikzpicture}\page
  \step{4}{Work}
  \WL{7.0}{$W_g = mg \cdot AB \sin\alpha$}
  \WL{6.15}{$W_N = 0$ \ \ ($\vec N \perp$ motion)}
  \WL{5.3}{$W_T = -\,T \cdot AB$}
\end{tikzpicture}
%% 8: the common mistake
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,7.85) {Common mistake};
  \node[font=\LARGE,sub] (w) at (2.7,6.65) {$T = mg\sin\alpha$}; \draw[err,line width=1.8pt] (w.west) -- (w.east);
  \node[font=\LARGE] at (6.9,6.65) {$T < mg\sin\alpha$};
  \NL{5.35}{$S$ speeds up, so $T$ is smaller}
\end{tikzpicture}
%% 9: (5) work-energy theorem
\begin{tikzpicture}\page
  \step{5}{Work–energy theorem}
  \node[anchor=west,font=\LARGE] at (0.9,6.85) {$\tfrac{1}{2}mv_B^2 = mg\,AB\sin\alpha - T\,AB$};
  \NL{5.55}{$\Delta K = W_{\text{net}}$ from $A$ (rest) to $B$}
\end{tikzpicture}
%% 10: (6) solve, letters
\begin{tikzpicture}\page
  \step{6}{Solve}
  \node[font=\LARGE] at (4.7,6.85) {$T = m\left(g\sin\alpha - \dfrac{v_B^2}{2\,AB}\right)$};
\end{tikzpicture}
%% 11: (6) solve, numbers
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] at (0.9,5.5) {$T = 0.2\,(5 - 2)$};
\end{tikzpicture}
%% 12: the result
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] (ph) at (0.9,5.5) {\phantom{$T = 0.2\,(5 - 2)$}};
  \node[anchor=west,font=\LARGE] (eq) at (ph.east) {$=$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=5pt,font=\LARGE] at (eq.east) {$0.6\ \text{N}$};
\end{tikzpicture}
%% 13: (7) check
\begin{tikzpicture}\page
  \step{7}{Check}
  \WL{7.0}{Units: \ $[m\,g] = \text{N}$ \ \checkmark}
  \WL{6.15}{$v_B = 0$: \ $T = mg\sin\alpha$ \ (balance) \checkmark}
  \WL{5.3}{$T > 0$: \ $v_B < \sqrt{2g\,AB\sin\alpha}$ \ \checkmark}
\end{tikzpicture}
%% 14: the exam sheet
\begin{tikzpicture}\page
  \node[anchor=west,font=\pop\fontsize{14}{14}\selectfont] at (0.9,8.2) {Remember this \ \textcolor{gold}{Exam sheet \#07}};
  \node[font=\Huge] at (2.97,6.78) {$\Delta K = W_{\text{net}}$};
  \node[anchor=west,font=\Large,align=left] at (5.38,6.78) {$W_N = 0$ ($\perp$)\\[2pt] $W_T = -T \cdot AB$\\[2pt] $T < mg\sin\alpha$};
  \node[anchor=west,font=\large] at (0.9,5.45) {\textcolor{gold}{1}\,System \ \textcolor{gold}{2}\,Frame \ \textcolor{gold}{3}\,Forces \ \textcolor{gold}{4}\,Work};
  \node[anchor=west,font=\large] at (0.9,5.0) {\textcolor{gold}{5}\,$\Delta K = W_{\text{net}}$ \ \textcolor{gold}{6}\,Solve \ \textcolor{gold}{7}\,Check};
\end{tikzpicture}
%% 15: (2) the axes on the figure
\begin{tikzpicture}\page\FIG
  %(AXES)s
\end{scope}\end{tikzpicture}
%% 16: (3) the weight projected on the axes (figure)
\begin{tikzpicture}\page\FIG
  %(COMP)s
\end{scope}\end{tikzpicture}
%% 17: (3) projections, written
\begin{tikzpicture}\page
  \step{3}{Projections on $(x, y)$}
  \WL{7.0}{$x$: \ \textcolor{wgt}{$mg\sin\alpha$}, \ \textcolor{norm}{$0$}, \ \textcolor{tensT}{$-T$}}
  \WL{6.15}{$y$: \ \textcolor{wgt}{$-mg\cos\alpha$}, \ \textcolor{norm}{$+N$}, \ \textcolor{tensT}{$0$}}
  \NL{5.35}{only the $x$ parts do work along $AB$}
\end{tikzpicture}
%% 18: the bet's answer
\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (8.5,8.1) {Answer C};
\end{tikzpicture}
\end{document}
""" % dict(FIG=FIG, FORCES=FORCES, AXES=AXES, COMP=COMP)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "incline_pulley_solution.tex"), "w").write(TEX)
print("ok", "C", C, "Pc", Pc)
