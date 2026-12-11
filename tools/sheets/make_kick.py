#!/usr/bin/env python3
"""Writes tools/sheets/kick_solution.tex (Explainer 13: goalkeeper's kick, Bac 2022 Sept. Métropole Exercise A),
marks.json and live.json. Figure = engine/figure.html's 'kick' system (side view + pitch from above) without the ball
(the live overlay flies it), scaled K and shifted so the exercise's figure morphs onto it. Edit this script, not the .tex.
    tools/sheets/build_kick.sh
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
K, DY, SX = 0.85, 115, 10
v0, al, g, dK = 23.0, math.radians(22), 9.81, 16.5
S, d0, yg, X0, ts, TX, TY0, TW = 20, 13, 840, 90, 9, 90, 960, 45
Ps = lambda d, h: (X0 + S * (d - d0), yg - S * h)
Pt = lambda d: (TX + ts * d, TY0 + ts * TW / 2)
T = 2 * v0 * math.sin(al) / g; D = v0 * v0 * math.sin(2 * al) / g
W, H = 90 * ts, TW * ts; cy = TY0 + H / 2
L = []
g0, g1 = Ps(d0, 0), Ps(d0 + 45, 0)
L.append(r"\node[anchor=west,sub,font=\pop\fontsize{6.5}{6.5}\selectfont] at (%.1f,676) {SIDE VIEW (true scale) $\cdot$ distances from the kick};" % g0[0])
L.append(r"\fill[grass] (%.1f,%.1f) rectangle (%.1f,%.1f); \draw[line width=1pt] (%.1f,%.1f) -- (%.1f,%.1f);" % (g0[0], yg, g1[0], yg + 12, g0[0], yg, g1[0], yg))
Kx = Ps(dK, 0)[0]
for rr in (0, 10, 20, 30, 40):
    xx = Ps(dK + rr, 0)[0]
    L.append(r"\draw[line width=0.9pt] (%.1f,%.1f) -- (%.1f,%.1f); \node[font=\pop\fontsize{6.5}{6.5}\selectfont] at (%.1f,%.1f) {%s};" % (xx, yg + 12, xx, yg + 22, xx, yg + 38, ("%d m" % rr) if rr else "0"))
bx, by = Kx, yg - 13
L.append(r"\draw[sub,line width=0.6pt,dash pattern=on 5 off 6] (%.1f,%.1f) -- (%.1f,%.1f);" % (bx, by, bx + 150, by))
L.append(r"\draw[line width=0.8pt] (%.1f,%.1f) arc[start angle=0,end angle=%.2f,radius=84];" % (bx + 84, by, -22.0))
L.append(r"\node[anchor=west] at (%.1f,%.1f) {$\alpha$};" % (bx + 92, by - 14))
ex, ey = bx + 150 * math.cos(al), by - 150 * math.sin(al)
L.append(r"\draw[F,acc] (%.1f,%.1f) -- (%.1f,%.1f); \node[acc,anchor=west] at (%.1f,%.1f) {$v_0$};" % (bx, by, ex, ey, ex + 6, ey - 10))
L.append(r"\draw[sub,line width=0.6pt,dash pattern=on 6 off 6] (%.1f,%.1f) -- (%.1f,%.1f) (%.1f,%.1f) -- (%.1f,%.1f);" % (g0[0], yg + 12, Pt(d0)[0], TY0, g1[0], yg + 12, Pt(d0 + 45)[0], TY0))
for i in range(10):
    L.append(r"\fill[%s] (%.1f,%.1f) rectangle (%.1f,%.1f);" % ("grass" if i % 2 else "grassl", TX + i * W / 10, TY0, TX + (i + 1) * W / 10, TY0 + H))
pa, ga = 40.3 * ts, 18.3 * ts
L.append(r"\draw[white,line width=1.1pt] (%.1f,%.1f) rectangle (%.1f,%.1f); \draw[white,line width=1.1pt] (%.1f,%.1f) circle (%.1f); \draw[white,line width=1.1pt] (%.1f,%.1f) -- (%.1f,%.1f);" % (TX, TY0, TX + W, TY0 + H, TX + W / 2, cy, 9.15 * ts, TX + W / 2, TY0, TX + W / 2, TY0 + H))
for x0, w in [(TX, 16.5), (TX + W - 16.5 * ts, 16.5)]:
    L.append(r"\draw[white,line width=1.1pt] (%.1f,%.1f) rectangle (%.1f,%.1f);" % (x0, cy - pa / 2, x0 + w * ts, cy + pa / 2))
for x0 in [TX, TX + W - 5.5 * ts]:
    L.append(r"\draw[white,line width=1.1pt] (%.1f,%.1f) rectangle (%.1f,%.1f);" % (x0, cy - ga / 2, x0 + 5.5 * ts, cy + ga / 2))
gw = 7.32 * ts
for gx in [TX - 18, TX + W]:
    L.append(r"\draw[fill=netc,line width=0.8pt] (%.1f,%.1f) rectangle (%.1f,%.1f);" % (gx, cy - gw / 2, gx + 18, cy + gw / 2))
L.append(r"\node[font=\pop\fontsize{6}{6}\selectfont] at (%.1f,%.1f) {goal};" % (TX + W + 9, cy - gw / 2 - 16))
Kt = Pt(dK)[0]; E = TX + W; yd = TY0 + H * 0.30
L.append(r"\draw[line width=1pt,{Latex[length=5pt]}-{Latex[length=5pt]}] (%.1f,%.1f) -- (%.1f,%.1f); \draw[line width=0.9pt] (%.1f,%.1f) -- (%.1f,%.1f);" % (Kt, yd, E - 2, yd, Kt, yd - 12, Kt, yd + 12))
L.append(r"\node[fill=white,rounded corners=3pt,inner sep=3pt,font=\pop\fontsize{8.5}{8.5}\selectfont] at (%.1f,%.1f) {goal: 73.5 m};" % ((Kt + E) / 2, yd))
L.append(r"\draw[fill=beam,line width=0.7pt] (%.1f,%.1f) circle (9); \node[fill=white,rounded corners=2pt,inner sep=2pt,font=\pop\fontsize{7}{7}\selectfont] at (%.1f,%.1f) {kick};" % (Kt, cy, Kt, cy + 33))
L.append(r"\draw[white,line width=0.8pt,dash pattern=on 8 off 8,-{Latex[length=4pt]}] (%.1f,%.1f) -- (%.1f,%.1f);" % (Kt + 14, cy, Kt + 160, cy))
FIG = "\\newcommand{\\FIGBASE}{%\n  " + "\n  ".join(L) + "\n}\n\\newcommand{\\FIGASK}{\\draw[acc,line width=0.9pt] (%.1f,%.1f) -- (%.1f,%.1f); \\draw[acc,line width=1pt,-{Latex[length=5pt]}] (%.1f,%.1f) -- (%.1f,%.1f); \\node[acc,anchor=west,font=\\pop\\fontsize{8.5}{8.5}\\selectfont] at (%.1f,%.1f) {d = ?};}" % (Kx, yg + 60, Kx, yg + 80, Kx, yg + 70, Kx + 120, yg + 70, Kx + 128, yg + 70)
xl = Ps(dK + D, 0)[0]; xlt = Pt(dK + D)[0]; ydm = cy + 62
RES = (r"\draw[acc,line width=0.9pt] (%.1f,%.1f) -- (%.1f,%.1f) (%.1f,%.1f) -- (%.1f,%.1f); \draw[acc,line width=1.1pt,{Latex[length=5pt]}-{Latex[length=5pt]}] (%.1f,%.1f) -- (%.1f,%.1f);" % (Kx, yg + 64, Kx, yg + 88, xl, yg + 64, xl, yg + 88, Kx, yg + 76, xl, yg + 76)
       + r"\node[fill=white,text=acc,rounded corners=2pt,inner sep=1pt,font=\large] at (%.1f,%.1f) {$d \approx 37$ m};" % ((Kx + xl) / 2 + 60, yg + 76)
       + r"\draw[err,line width=1.3pt] (%.1f,%.1f) -- (%.1f,%.1f) (%.1f,%.1f) -- (%.1f,%.1f);" % (xl - 8, yg - 8, xl + 8, yg + 8, xl - 8, yg + 8, xl + 8, yg - 8)
       + r"\draw[acc,line width=1.1pt,{Latex[length=5pt]}-{Latex[length=5pt]}] (%.1f,%.1f) -- (%.1f,%.1f); \draw[acc,line width=0.9pt] (%.1f,%.1f) -- (%.1f,%.1f);" % (Kt, ydm, xlt, ydm, xlt, cy - 10, xlt, ydm + 10)
       + r"\node[fill=white,rounded corners=3pt,inner sep=3pt,text=acc,font=\pop\fontsize{8.5}{8.5}\selectfont] at (%.1f,%.1f) {37 m};" % ((Kt + xlt) / 2, ydm)
       + r"\draw[err,line width=1.3pt] (%.1f,%.1f) -- (%.1f,%.1f) (%.1f,%.1f) -- (%.1f,%.1f);" % (xlt - 8, cy - 8, xlt + 8, cy + 8, xlt - 8, cy + 8, xlt + 8, cy - 8))
Tr = lambda x, y: [round(K * x + SX, 1), round(K * y - DY, 1)]
MARKS = {k: [K * q[0] + SX, K * q[1] - DY, K * q[2], K * q[3], q[4]] for k, q in {
    "v0": [bx - 10, ey - 30, 200, 80, "#6B3FC4"], "d": [Kx - 10, yg + 50, Ps(dK + D, 0)[0] - Kx + 20, 44, "#6B3FC4"], "goal": [Kt, yd - 26, E - Kt, 52, "#2A62A8"]}.items()}
LIVE = {"kind": "kick", "K": K, "SX": SX, "DY": DY, "v0": v0, "al": al, "g": g, "dK": dK, "S": S, "d0": d0, "yg": yg, "X0": X0, "ts": ts, "TX": TX, "cy": cy,
        "r": 11, "readout": [522, 940, 262, 114], "tag": [560, 492], "real": 56.0, "goal": 73.5}
OUTD = os.path.join(HERE, "..", "..", "assets", "sheets", "explainer_13"); os.makedirs(OUTD, exist_ok=True)
json.dump(MARKS, open(os.path.join(OUTD, "marks.json"), "w"), indent=1); json.dump(LIVE, open(os.path.join(OUTD, "live.json"), "w"), indent=1)
BOX = r"draw=%s,line width=1.4pt,rounded corners=6pt,inner sep=6pt"
TEX = r"""%% Explainer 13 (goalkeeper's kick, Bac 2022 Sept. Métropole Exercise A). GENERATED by tools/sheets/make_kick.py:
%% edit the script, not this file. physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
\newcommand{\FIG}{\begin{scope}[shift={(0.10,%(SH).2f)},x=0.0085cm,y=-0.0085cm,every node/.style={font=\Large}]}
\definecolor{grass}{HTML}{6FAE58}\definecolor{grassl}{HTML}{78B762}\definecolor{netc}{HTML}{F4F4F0}\definecolor{beam}{HTML}{D2453A}
%(FIG)s
\begin{document}
%% 1: title
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {Solution};
\end{tikzpicture}
%% 2: the figure
\begin{tikzpicture}\page\FIG\FIGBASE\end{scope}\end{tikzpicture}
%% 3: the unknown (replaced by the result)
\begin{tikzpicture}\page\FIG\FIGASK\end{scope}\end{tikzpicture}
%% 4: (1) system and force
\begin{tikzpicture}\page
  \step{1}{System}
  \WL{7.0}{Ball, Earth frame}
  \WL{6.15}{Free fall: only its weight $\vec P = m\vec g$}
\end{tikzpicture}
%% 5: (2) Newton's 2nd law
\begin{tikzpicture}\page
  \step{2}{Newton}
  \WL{7.0}{$m\vec a = m\vec g \ \Rightarrow\ \vec a = \vec g$}
  \WL{6.15}{$a_x = 0 \qquad a_y = -g$}
\end{tikzpicture}
%% 6: (3) equations of motion
\begin{tikzpicture}\page
  \step{3}{Equations}
  \node[anchor=west,font=\large] at (0.9,7.3) {$v_x = v_0\cos\alpha \qquad v_y = -g\,t + v_0\sin\alpha$};
  \node[anchor=west,%(BG)s,font=\Large] at (0.9,6.42) {$x = v_0\cos\alpha\; t$};
  \node[anchor=west,%(BG)s,font=\Large] at (0.9,5.3) {$y = -\frac{1}{2}g\,t^2 + v_0\sin\alpha\; t$};
\end{tikzpicture}
%% 7: the common mistake
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,7.85) {Common mistake};
  \node[font=\Large,sub] (w) at (5.4,6.9) {$t = \dfrac{v_0\sin\alpha}{g} \ \Rightarrow\ d = 19$ m};
  \draw[err,line width=1.8pt] (w.west) -- (w.east);
  \NL{5.75}{that time only reaches the top:}
  \NL{5.1}{the fall takes as long again}
\end{tikzpicture}
%% 8: (4) solve: flight time
\begin{tikzpicture}\page
  \step{4}{Solve}
  \WL{7.0}{$y = 0$: \ $t\left(-\tfrac12\,g\,t + v_0\sin\alpha\right) = 0$}
  \node[anchor=west,%(BG)s,font=\Large] at (0.9,5.7) {$t = \dfrac{2\,v_0\sin\alpha}{g}$};
\end{tikzpicture}
%% 9: (4) solve: distance
\begin{tikzpicture}\page
  \step{4}{Solve}
  \node[anchor=west,font=\Large] at (0.9,6.95) {$t = \dfrac{2\times 23\times\sin 22^\circ}{9.81} = 1.76$ s};
  \WL{6.05}{$d = 23 \times \cos 22^\circ \times 1.76$}
\end{tikzpicture}
%% 10: the result
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] (ph) at (0.9,5.22) {$d \approx$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=5pt,font=\LARGE] at (ph.east) {$37$ m};
\end{tikzpicture}
%% 11: the result on the figure (replaces page 3)
\begin{tikzpicture}\page\FIG
  %(RES)s
\end{scope}\end{tikzpicture}
%% 12: the bet's answer
\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (10.0,14.72) {Answer A};
\end{tikzpicture}
%% 13: (5) check: no goal, and the real kick
\begin{tikzpicture}\page
  \step{5}{Check}
  \WL{7.0}{$37$ m $< 73.5$ m: no goal}
  \NL{6.2}{filmed in the exam: $56$ m in $3.5$ s}
  \NL{5.45}{the spin (5 turns/s) lifts the ball}
\end{tikzpicture}
%% 14: the exam sheet, on the whole page
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{16}{16}\selectfont] at (5.4,14.95) {Remember this};
  \node[font=\pop\fontsize{12}{12}\selectfont,gold] at (5.4,14.25) {Exam sheet \#13 \ $\cdot$ \ Projectile};
  \node[anchor=west,font=\large,sub] at (0.9,13.3) {Equations of motion};
  \node[font=\LARGE] at (4.7,12.6) {$x = v_0\cos\alpha\; t$};
  \node[font=\LARGE] at (4.7,11.75) {$y = -\tfrac12\,g\,t^2 + v_0\sin\alpha\; t$};
  \node[anchor=west,font=\large,sub] at (0.9,10.85) {Flight time (back to the ground)};
  \node[font=\LARGE] at (4.7,9.95) {$t = \dfrac{2\,v_0\sin\alpha}{g}$};
  \node[anchor=west,font=\large,sub] at (0.9,8.95) {Range};
  \node[%(BG)s,font=\LARGE] at (4.7,7.95) {$d = \dfrac{v_0^{2}\,\sin 2\alpha}{g}$};
  \node[draw=err,line width=1.4pt,rounded corners=8pt,inner sep=7pt,font=\large,err] at (4.7,6.45) {Trap: time to the top $\times\,2$ = flight time};
  \node[font=\large] at (4.7,5.5) {\textcolor{gold}{1}\,System \ \textcolor{gold}{2}\,Newton \ \textcolor{gold}{3}\,Equations};
  \node[font=\large] at (4.7,5.05) {\textcolor{gold}{4}\,Solve \ \textcolor{gold}{5}\,Check};
\end{tikzpicture}
\end{document}
""" % dict(FIG=FIG, RES=RES, SH=19.2 + DY / 100, BG=BOX % "gold")
open(os.path.join(HERE, "kick_solution.tex"), "w").write(TEX)
print("ok T = %.3f s, d = %.2f m" % (T, D))
