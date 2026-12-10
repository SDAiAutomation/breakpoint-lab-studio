#!/usr/bin/env python3
"""Writes tools/sheets/vdg_solution.tex (Explainer 12: Van de Graaff accelerator, Bac 2023 Polynésie J2 Exo 3), marks.json
and live.json. Figure = engine/figure.html's vdg column (no proton: the live overlay runs it), scaled K, shifted DY so the
exercise's figure morphs onto it. Edit this script, not the .tex.
    tools/sheets/build_vdg.sh
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(HERE, "..", "..", "configs", "explainer_12_vdg_figure_en.json")))
K, DY, SX = 0.85, 110, 10
# geometry = SYS.vdg.geom in engine/figure.html (exercise px)
MX, DOME, COL, BASE, PAINT = 250, (250, 772, 82), (196, 304, 862, 1198), (156, 344, 1198, 1234), (204, 296, 1296, 1364)
ZX0, ZX1, ZY0, ZY1, X, hw, ys, src, zexit = 478, 902, 720, 1296, 690, 150, [842, 922, 1002, 1128, 1208], 796, 1290
hole = 14
e, m, U, N = 1.6e-19, 1.67e-27, 3.0e6, 69
v = math.sqrt(2 * e * U / m); v1 = math.sqrt(2 * e * U / N / m)
L = []
a, b = COL[2], COL[3]
L.append(r"\fill[colbg] (%d,%d) rectangle (%d,%d);" % (COL[0], a, COL[1], b))
L += [r"\draw[line width=0.5pt,ink,opacity=0.28] (%d,%d) -- (%d,%d);" % (COL[0] + 3, y, COL[1] - 3, y) for y in range(a + 12, b, 13)]
L.append(r"\fill[tubebg] (%d,%d) rectangle (%d,%d);" % (MX - 13, a, MX + 13, b))
L += [r"\draw[line width=0.45pt,ink,opacity=0.55] (%d,%d) -- (%d,%d);" % (MX - 13, y, MX + 13, y) for y in range(a + 12, b, 13)]
L.append(r"\draw[line width=0.7pt] (%d,%d) rectangle (%d,%d); \draw[line width=1pt] (%d,%d) rectangle (%d,%d);" % (MX - 13, a, MX + 13, b, COL[0], a, COL[1], b))
L.append(r"\fill[basec] (%d,%d) rectangle (%d,%d); \node[anchor=west,font=\pop\fontsize{8.5}{8.5}\selectfont] at (%d,%d) {0 V};" % (BASE[0], BASE[2], BASE[1], BASE[3], BASE[1] + 14, (BASE[2] + BASE[3]) // 2))
L.append(r"\shade[inner color=white,outer color=domec] (%d,%d) circle (%d); \draw[line width=1pt] (%d,%d) circle (%d);" % (DOME[0] - 20, DOME[1] - 22, 0, DOME[0], DOME[1], DOME[2]))
L[-1] = r"\shade[ball color=domec!60] (%d,%d) circle (%d); \draw[line width=1pt] (%d,%d) circle (%d);" % (DOME[0], DOME[1], DOME[2], DOME[0], DOME[1], DOME[2])
L.append(r"\node[font=\pop\fontsize{8}{8}\selectfont] at (%d,%d) {+3.0 MV};" % (DOME[0], DOME[1] + 6))
L.append(r"\draw[beam,line width=0.7pt,dash pattern=on 5 off 7] (%d,%d) -- (%d,%d);" % (MX, DOME[1] + DOME[2], MX, PAINT[2] - 4))
x0, x1, pa, pb = PAINT
L.append(r"\fill[framec] (%d,%d) rectangle (%d,%d); \fill[skyc] (%d,%d) rectangle (%d,%d);" % (x0, pa, x1, pb, x0 + 9, pa + 9, x1 - 9, pb - 9))
L.append(r"\fill[hillc] (%d,%d) -- (%d,%d) -- (%d,%d) -- (%d,%d) -- (%d,%d) -- cycle; \fill[sunc] (%d,%d) circle (6);" % (x0 + 9, pb - 9, x0 + 34, pa + 30, x0 + 52, pb - 24, x0 + 66, pa + 26, x1 - 9, pb - 9, x1 - 24, pa + 22))
L.append(r"\node[anchor=west,sub,font=\pop\fontsize{7.5}{7.5}\selectfont] at (%d,%d) {painting};" % (x1 + 12, (pa + pb) // 2))
L.append(r"\draw[sub,line width=0.6pt,dash pattern=on 6 off 6] (%d,%d) rectangle (%d,%d); \draw[sub,line width=0.6pt,dash pattern=on 6 off 6] (%d,%d) -- (%d,%d) (%d,%d) -- (%d,%d);" % (MX - 17, a - 4, MX + 17, b + 4, MX + 17, a - 4, ZX0, ZY0, MX + 17, b + 4, ZX0, ZY1))
L.append(r"\draw[fill=white,line width=1pt,rounded corners=8pt] (%d,%d) rectangle (%d,%d);" % (ZX0, ZY0, ZX1, ZY1))
L.append(r"\node[sub,font=\pop\fontsize{6.3}{6.3}\selectfont] at (%d,%d) {inside the tube: 69 capacitors};" % ((ZX0 + ZX1) // 2, ZY0 + 30))
L.append(r"\draw[fill=fill,line width=1pt] (%d,%d) rectangle (%d,%d); \node[font=\pop\fontsize{6.5}{6.5}\selectfont] at (%d,%d) {source};" % (X - 50, src - 18, X + 50, src + 18, X, src))
for i, y in enumerate(ys):
    L.append(r"\draw[line width=2.6pt] (%d,%d) -- (%d,%d); \draw[line width=2.6pt] (%d,%d) -- (%d,%d); \node[anchor=east,sub,font=\pop\fontsize{5.8}{5.8}\selectfont] at (%d,%d) {%s};" % (X - hw, y, X - hole, y, X + hole, y, X + hw, y, X - hw - 16, y, ["1", "2", "3", "69", "70"][i]))
L.append(r"\draw[line width=0.7pt,sub,dash pattern=on 3 off 10] (%d,%d) -- (%d,%d);" % (X, ys[2] + 20, X, ys[3] - 20))
L += [r"\fill[sub] (%d,%d) circle (4);" % (X + dx, ys[2] + 38 + j * 26) for dx in (-100, 100) for j in range(3)]
L += [r"\draw[line width=1pt,-{Latex[length=5pt]}] (%d,%d) -- (%d,%d);" % (X + dx, p + 12, X + dx, q - 10) for p, q in [(ys[0], ys[1]), (ys[3], ys[4])] for dx in (-100, 100)]
L.append(r"\node[anchor=west] at (%d,%d) {$\vec E$};" % (X + hw + 6, (ys[0] + ys[1]) // 2 - 2))
L.append(r"\draw[line width=1.4pt,acc,-{Latex[length=5pt]}] (%d,%d) -- (%d,%d); \node[acc,anchor=east] at (%d,%d) {$v_1$};" % (X - 34, ys[1] + 8, X - 34, ys[1] + 56, X - 44, ys[1] + 34))
L.append(r"\draw[F,acc] (%d,%d) -- (%d,%d); \node[acc,anchor=west] (vl) at (%d,%d) {$v$};" % (X + 34, ys[4] + 14, X + 34, ys[4] + 74, X + 46, ys[4] + 44))
FIG = "\\newcommand{\\FIGBASE}{%\n  " + "\n  ".join(L) + "\n}\n\\newcommand{\\FIGASK}{\\node[acc,anchor=west] at (%d,%d) {$= ?$};}" % (X + 72, ys[4] + 44)
T = lambda x, y: [round(K * x + SX, 1), round(K * y - DY, 1)]
MARKS = {k: [K * q[0] + SX, K * q[1] - DY, K * q[2], K * q[3], q[4]] for k, q in {
    "v": [X + 14, ys[4] + 6, 210, 80, "#6B3FC4"], "U": [DOME[0] - 92, DOME[1] - 92, 184, 184, "#2A62A8"], "v1": [X - 110, ys[1] + 2, 100, 62, "#6B3FC4"]}.items()}
LIVE = {"kind": "accel", "X": T(X, 0)[0], "ys": [T(0, y)[1] for y in ys], "exit": T(0, zexit - 12)[1], "N": N, "U1": U / N / 1e3,
        "v1": v1, "vw1": 2.9e6, "mx": T(MX, 0)[0], "my": [T(0, a)[1], T(0, b)[1], T(0, 1290)[1]], "zr": 12,
        "readout": [790, 486, 216, 252], "tag": [794, 772]}
RES = r"""\node[acc,anchor=west,font=\LARGE] at (%d,%d) {$v \approx 2.4\times10^{7}$ m/s};""" % (ZX0 + 10, ZY1 + 46)
OUTD = os.path.join(HERE, "..", "..", "assets", "sheets", "explainer_12"); os.makedirs(OUTD, exist_ok=True)
json.dump(MARKS, open(os.path.join(OUTD, "marks.json"), "w"), indent=1); json.dump(LIVE, open(os.path.join(OUTD, "live.json"), "w"), indent=1)
BOX = r"draw=%s,line width=1.4pt,rounded corners=6pt,inner sep=6pt"
TEX = r"""%% Explainer 12 (Van de Graaff accelerator, Bac 2023 Polynésie J2 Exo 3). GENERATED by tools/sheets/make_vdg.py:
%% edit the script, not this file. physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
\definecolor{bluec}{HTML}{2F6DB5}
\newcommand{\FIG}{\begin{scope}[shift={(0.10,%(SH).2f)},x=0.0085cm,y=-0.0085cm,every node/.style={font=\Large}]}
\definecolor{colbg}{HTML}{ECE6D6}\definecolor{tubebg}{HTML}{F7F8FA}\definecolor{basec}{HTML}{5B636C}\definecolor{domec}{HTML}{8C949D}
\definecolor{beam}{HTML}{D2453A}\definecolor{framec}{HTML}{B8862E}\definecolor{skyc}{HTML}{BFD7E6}\definecolor{hillc}{HTML}{6E9A55}\definecolor{sunc}{HTML}{F6DC92}
%(FIG)s
\begin{document}
%% 1: title
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {Solution};
\end{tikzpicture}
%% 2: the figure
\begin{tikzpicture}\page\FIG\FIGBASE\end{scope}\end{tikzpicture}
%% 3: the unknown's '= ?' (replaced by the result)
\begin{tikzpicture}\page\FIG\FIGASK\end{scope}\end{tikzpicture}
%% 4: (1) system and force
\begin{tikzpicture}\page
  \step{1}{System}
  \WL{7.0}{Proton, Earth frame}
  \WL{6.15}{Force: \ $\vec F = e\vec E$, downward}
  \NL{5.35}{weight $mg \approx 10^{-26}$ N: negligible}
\end{tikzpicture}
%% 5: (2) work of the electric force
\begin{tikzpicture}\page
  \step{2}{Work}
  \NL{7.05}{work of $\vec F$, first $\to$ last plate:}
  \WL{6.2}{$W(\vec F) = q\,U = e\,U$}
  \NL{5.35}{each capacitor gives the same energy}
\end{tikzpicture}
%% 6: (3) kinetic energy theorem
\begin{tikzpicture}\page
  \step{3}{Theorem}
  \NL{7.05}{kinetic energy theorem, from rest:}
  \WL{6.3}{$E_c(\text{exit}) - 0 = W = e\,U$}
  \node[anchor=west,%(BG)s,font=\LARGE] at (0.9,5.45) {$\tfrac{1}{2}\,m\,v^2 = e\,U$};
\end{tikzpicture}
%% 7: the common mistake
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,7.85) {Common mistake};
  \node[font=\Large,sub] (w) at (5.4,6.95) {$v = 69 \times v_1 = 2.0\times10^{8}$ m/s}; \draw[err,line width=1.8pt] (w.west) -- (w.east);
  \NL{6.05}{each capacitor adds energy,}
  \NL{5.3}{not speed: speeds don't add up}
\end{tikzpicture}
%% 8: (4) solve: isolate v
\begin{tikzpicture}\page
  \step{4}{Solve}
  \node[font=\LARGE] at (4.7,7.3) {$v^2 = \dfrac{2\,e\,U}{m}$};
  \node[%(BG)s,font=\LARGE] at (4.7,5.75) {$v = \sqrt{\dfrac{2\,e\,U}{m}}$};
\end{tikzpicture}
%% 9: (4) numbers
\begin{tikzpicture}\page
  \step{4}{Solve}
  \node[font=\large] at (4.7,7.05) {$v = \sqrt{\dfrac{2 \times 1.6\times10^{-19} \times 3.0\times10^{6}}{1.67\times10^{-27}}}$};
  \node[anchor=west,font=\LARGE] at (1.3,6.25) {$= \sqrt{5.7\times10^{14}}$};
\end{tikzpicture}
%% 10: the result
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] (ph) at (0.9,5.4) {$v \approx$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=5pt,font=\LARGE] at (ph.east) {$2.4\times10^{7}$ m/s};
\end{tikzpicture}
%% 11: the result on the figure (replaces page 3)
\begin{tikzpicture}\page\FIG
  %(RES)s
\end{scope}\end{tikzpicture}
%% 12: the bet's answer
\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (10.0,14.72) {Answer C};
\end{tikzpicture}
%% 13: (5) check
\begin{tikzpicture}\page
  \step{5}{Check}
  \WL{7.0}{$69\times$ energy \ $\Rightarrow$ \ $\sqrt{69}\times$ speed}
  \WL{6.15}{$\sqrt{69}\times 2.9\times10^{6} = 2.4\times10^{7}$ \checkmark}
  \NL{5.35}{art analysis needs $2.3$ to $3.1\times10^{7}$ m/s \checkmark}
\end{tikzpicture}
%% 14: the exam sheet, on the whole page
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{16}{16}\selectfont] at (5.4,14.55) {Remember this};
  \node[font=\pop\fontsize{12}{12}\selectfont,gold] at (5.4,13.85) {Exam sheet \#12 \ $\cdot$ \ Electric work};
  \node[anchor=west,font=\large,sub] at (0.9,12.75) {Work of the electric force};
  \node[font=\huge] at (4.7,11.95) {$W = q\,U$};
  \node[anchor=west,font=\large,sub] at (0.9,11.0) {Kinetic energy theorem};
  \node[font=\LARGE] at (4.7,10.2) {$\tfrac12 m v^2 - \tfrac12 m v_0^2 = q\,U$};
  \node[anchor=west,font=\large,sub] at (0.9,9.15) {From rest};
  \node[%(BG)s,font=\LARGE] at (4.7,8.1) {$v = \sqrt{\dfrac{2\,q\,U}{m}}$};
  \node[draw=err,line width=1.4pt,rounded corners=8pt,inner sep=7pt,font=\large,err] at (4.7,6.6) {Trap: $\times n$ energy $\Rightarrow$ $\times\sqrt{n}$ speed};
  \node[font=\large] at (4.7,5.55) {\textcolor{gold}{1}\,System \ \textcolor{gold}{2}\,Work \ \textcolor{gold}{3}\,Theorem};
  \node[font=\large] at (4.7,5.1) {\textcolor{gold}{4}\,Solve \ \textcolor{gold}{5}\,Check};
\end{tikzpicture}
\end{document}
""" % dict(FIG=FIG, RES=RES, SH=19.2 + DY / 100, BG=BOX % "gold")
open(os.path.join(HERE, "vdg_solution.tex"), "w").write(TEX)
print("ok v = %.4g, v1 = %.4g" % (v, v1))
