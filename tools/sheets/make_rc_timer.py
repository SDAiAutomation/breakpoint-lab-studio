#!/usr/bin/env python3
"""Writes tools/sheets/rc_timer_solution.tex (Explainer 09: staircase light timer, RC charging, Bac S Polynésie 2005)
and its marks.json. The figure = engine/figure.html's rc_timer geometry (last pose: K closed, full curve, lamp off), in
the engine's px shifted DY up, so the exercise's figure morphs exactly onto it. Edit this script, not the .tex.
    python3 tools/sheets/make_rc_timer.py && cd tools/sheets && xelatex -output-directory ../../work/sheets rc_timer_solution.tex
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); DY = 175; K = 0.9   # solution px = K*exercise px + (54, -DY)
E, U, SPAN = 30.0, 20.0, 4.0
yt, yb, xg, xr, xp = 748, 928, 200, 600, 730; ym = (yt + yb) / 2
ox, oy, gw, gh = 190, 1296, 660, 210
X = lambda x: ox + gw * x / SPAN; Y = lambda u: oy - gh * u / E
x0 = -math.log(1 - U / E); xa = X(x0); yv = oy + 40
xend = SPAN * (1 - 0.6 / 4.6) / (1 - 0.6 / 4.6)        # the exercise's last frame: the hold at the end of the run (k = 1)
curve = " -- ".join("(%.1f,%.1f)" % (X(SPAN * i / 120), Y(E * (1 - math.exp(-SPAN * i / 120)))) for i in range(121))
FIG = r"""\newcommand{\FIGBASE}{%%
  %% wires (K closed)
  \draw[line width=2.3pt] (%(xg)d,%(yt)d) -- (290,%(yt)d) -- (370,%(yt)d) -- (440,%(yt)d); \draw[line width=2.3pt] (540,%(yt)d) -- (%(xp)d,%(yt)d);
  \draw[line width=2.3pt] (%(xg)d,%(yb)d) -- (%(xp)d,%(yb)d);
  \fill (290,%(yt)d) circle (6); \fill (370,%(yt)d) circle (6); \node at (330,%(yK)d) {$K$};
  %% generator
  \draw[line width=2.3pt] (%(xg)d,%(yt)d) -- (%(xg)d,%(g1).1f); \draw[line width=2.3pt] (%(xg)d,%(g2).1f) -- (%(xg)d,%(yb)d);
  \draw[line width=1.8pt] (%(xg0)d,%(g1).1f) -- (%(xg1)d,%(g1).1f); \draw[line width=5pt] (%(xs0)d,%(g2).1f) -- (%(xs1)d,%(g2).1f);
  \node[anchor=east] at (%(xEl)d,%(ym).1f) {$E$}; \node[sub,font=\pop\fontsize{8}{8}\selectfont] at (%(xpl)d,%(ypl).1f) {+};
  %% R
  \draw[line width=2.3pt,fill=paper] (440,%(r0)d) rectangle (540,%(r1)d); \node at (490,%(yR)d) {$R$};
  %% C, its charges, u_C
  \draw[line width=2.3pt] (%(xr)d,%(yt)d) -- (%(xr)d,%(g1).1f); \draw[line width=2.3pt] (%(xr)d,%(g2).1f) -- (%(xr)d,%(yb)d);
  \draw[line width=2.8pt] (%(c0)d,%(g1).1f) -- (%(c1)d,%(g1).1f); \draw[line width=2.8pt] (%(c0)d,%(g2).1f) -- (%(c1)d,%(g2).1f);
  \node[font=\pop\fontsize{8}{8}\selectfont] at (%(xq)d,%(yq1).1f) {+}; \node[font=\pop\fontsize{8}{8}\selectfont] at (%(xq)d,%(yq2).1f) {$-$};
  \node[anchor=west] at (%(xCl)d,%(ym).1f) {$C$};
  \draw[line width=1.5pt,uc,-{Latex[length=6pt]}] (%(xu)d,%(u0).1f) -- (%(xu)d,%(u1).1f); \node[uc,anchor=east] at (%(xul)d,%(yul2).1f) {$u_C$};
  %% P
  \draw[line width=2.3pt] (%(xp)d,%(yt)d) -- (%(xp)d,%(p1).1f); \draw[line width=2.3pt] (%(xp)d,%(p2).1f) -- (%(xp)d,%(yb)d);
  \fill (%(xp)d,%(p1).1f) circle (5.5); \fill (%(xp)d,%(p2).1f) circle (5.5);
  \draw[line width=2pt] (%(xb)d,%(pb0).1f) -- (%(xb)d,%(pb1).1f); \draw[line width=1.5pt] (%(xb)d,%(ym).1f) -- (%(xb2)d,%(ym).1f);
  \node at (%(xPl)d,%(yPl).1f) {$P$};
  %% M and the lamp (off)
  \draw[line width=1.1pt,sub,dash pattern=on 7 off 6] (%(xp)d,%(yt)d) -- (865,%(yt)d) -- (865,%(m0).1f); \draw[line width=1.1pt,sub,dash pattern=on 7 off 6] (%(xp)d,%(yb)d) -- (865,%(yb)d) -- (865,%(m1).1f);
  \draw[line width=1.7pt,fill=paper,rounded corners=4] (830,%(m0).1f) rectangle (900,%(m1).1f); \node at (865,%(ym).1f) {$M$};
  \draw[line width=1.5pt] (900,%(ym).1f) -- (947,%(ym).1f); \draw[line width=1.8pt,fill=paper] (975,%(ym).1f) circle (28);
  \draw[line width=1.7pt] (955,%(l0).1f) -- (995,%(l1).1f); \draw[line width=1.7pt] (955,%(l1).1f) -- (995,%(l0).1f);
  %% the graph
  \draw[line width=1.5pt,-{Latex[length=6pt]}] (%(ox)d,%(oy)d) -- (%(xax)d,%(oy)d); \draw[line width=1.5pt,-{Latex[length=6pt]}] (%(ox)d,%(oy)d) -- (%(ox)d,%(yax)d);
  \node at (%(xtl)d,%(ytl)d) {$t$}; \node[anchor=east] at (%(xl)d,%(yul)d) {$u_C$}; \node[anchor=east,font=\large] at (%(xl)d,%(y0l)d) {$0$};
  \draw[line width=1.1pt,sub,dash pattern=on 10 off 8] (%(ox)d,%(yE).1f) -- (%(xgw)d,%(yE).1f); \node[anchor=east] at (%(xl2)d,%(yE).1f) {$E$};
  \draw[line width=1.1pt,err,dash pattern=on 10 off 8] (%(ox)d,%(yU).1f) -- (%(xgw)d,%(yU).1f); \node[anchor=east,err] at (%(xl2)d,%(yU).1f) {$U$};
  \draw[line width=1.9pt,line join=round] %(curve)s;
  %% asked: t0
  \draw[line width=1pt,acc,dash pattern=on 6 off 6] (%(xa).1f,%(yU).1f) -- (%(xa).1f,%(oy)d);
  \draw[line width=1.8pt,acc] (%(ox)d,%(yv)d) -- (%(xa).1f,%(yv)d); \draw[line width=1.8pt,acc] (%(ox)d,%(yv0)d) -- (%(ox)d,%(yv1)d); \draw[line width=1.8pt,acc] (%(xa).1f,%(yv0)d) -- (%(xa).1f,%(yv1)d);
}
\newcommand{\FIGASK}{\node[acc,anchor=west] at (%(xtq).1f,%(yv)d) {$t_0 = ?$};}""" % dict(xg=xg, yt=yt, yb=yb, xp=xp, xr=xr, ym=ym, yK=yt - 58, g1=ym - 12, g2=ym + 12, xg0=xg - 40, xg1=xg + 40, xs0=xg - 20, xs1=xg + 20,
            xEl=xg - 50, xpl=xg + 56, ypl=ym - 30, r0=yt - 20, r1=yt + 20, yR=yt + 46, c0=xr - 40, c1=xr + 40, xq=xr + 16, yq1=ym - 38, yq2=ym + 40,
            xCl=xr + 44, xu=xr - 62, u0=ym + 62, u1=ym - 6, xul=xr - 70, yul2=ym + 34, p1=ym - 22, p2=ym + 22, xb=xp + 20, pb0=ym - 30, pb1=ym + 30, xb2=xp + 44,
            xPl=xp + 38, yPl=ym + 58, m0=ym - 34, m1=ym + 34, l0=ym - 20, l1=ym + 20, ox=ox, oy=oy, xax=ox + gw + 40, yax=oy - gh - 70, xtl=ox + gw + 34, ytl=oy + 32,
            xl=ox - 8, yul=oy - gh - 62, y0l=oy + 24, yE=Y(E), yU=Y(U), xgw=ox + gw, xl2=ox - 8, curve=curve, xa=xa, yv=yv, yv0=yv - 12, yv1=yv + 12, xtq=xa + 14)
# step 2: the current i (clockwise: out of E's + plate, through K and R, into C's upper plate) and u_R (against i)
CONV = r"""\draw[F,acc,line width=2.2pt] (%(i0)d,%(yi)d) -- (%(i1)d,%(yi)d); \node[acc] at (%(il)d,%(yil)d) {$i$};
  \draw[line width=1.5pt,uc,-{Latex[length=6pt]}] (535,%(yr)d) -- (445,%(yr)d); \node[uc] at (490,%(yrl)d) {$u_R$};""" % dict(
    i0=560, i1=650, yi=yt, il=605, yil=yt - 34, yr=yt - 34, yrl=yt - 66)
# step 6: the result on the graph
RES = r"""\node[acc,anchor=west] at (%(xtq).1f,%(yv)d) {$t_0 \approx 22\ \text{s}$}; \fill[err] (%(xa).1f,%(yU).1f) circle (8);""" % dict(
    x0=xa + 10, x1=xa + 160, y0=yv - 30, y1=yv + 30, xtq=xa + 14, yv=yv, xa=xa, yU=Y(U))
def box(x, y, w, h, col):
    return [K * x + 54, K * y - DY, K * w, K * h, col]
MARKS = {"circuit": box(150, yt - 80, 840, yb - yt + 100, "#2A62A8"), "C": box(xr - 110, ym - 60, 200, 120, "#2F6DB5"),
         "Ri": box(430, yt - 60, 240, 150, "#6B3FC4"), "curve": box(ox - 10, Y(E) - 20, gw + 20, oy - Y(E) + 30, "#2F6DB5"),
         "cross": box(xa - 40, Y(U) - 40, 80, 80, "#C0392B"), "t0": box(ox - 10, yv - 30, xa - ox + 230, 60, "#6B3FC4"),
         "lamp": box(935, ym - 50, 80, 100, "#C0392B")}
T = lambda x, y: [round(K * x + 54, 1), round(K * y - DY, 1)]
LIVE = {"ox": T(ox, oy)[0], "oy": T(ox, oy)[1], "gw": K * gw, "gh": K * gh, "span": SPAN, "E": E, "U": U, "tau": 20.0,
        "lamp": T(975, ym) + [K * 28], "P": T(xp + 20, ym), "readout": [570, 880, 250, 100],
        "paths": [[T(xg, ym - 12), T(xg, yt), T(xr, yt), T(xr, ym - 12)], [T(xr, ym + 12), T(xr, yb), T(xg, yb), T(xg, ym + 12)]],
        "flow": 1400, "dots": 9}
OUTD = os.path.join(HERE, "..", "..", "assets", "sheets", "explainer_09")
os.makedirs(OUTD, exist_ok=True); json.dump(MARKS, open(os.path.join(OUTD, "marks.json"), "w"), indent=1)
json.dump(LIVE, open(os.path.join(OUTD, "live.json"), "w"), indent=1)
TEX = r"""%% Explainer 09 (staircase light timer: RC charging, Bac S Polynésie 2005). GENERATED by tools/sheets/make_rc_timer.py:
%% edit the script, not this file. physics-check: y-down
\documentclass[tikz,border=0pt]{standalone}
\usepackage{examsheet}
\newfontfamily\pop[Path=../../engine/fonts/]{Poppins-Bold.ttf}
\definecolor{uc}{HTML}{2F6DB5}
\newcommand{\FIG}{\begin{scope}[shift={(0.54,%(SH).2f)},x=0.009cm,y=-0.009cm,every node/.style={font=\Large}]}
%(FIG)s
\begin{document}
%% 1: title
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{19}{19}\selectfont] at (5.4,15.32) {Solution};
\end{tikzpicture}
%% 2: the figure
\begin{tikzpicture}\page\FIG\FIGBASE\end{scope}\end{tikzpicture}
%% 3: the unknown's label (replaced by the result, page 15)
\begin{tikzpicture}\page\FIG\FIGASK\end{scope}\end{tikzpicture}
%% 3: (1) circuit
\begin{tikzpicture}\page
  \step{1}{Circuit}
  \WL{7.0}{$K$ closed at $t = 0$: $C$ charges}
  \NL{6.15}{$u_C(0) = 0$ \ (C empty), \ $P$ released}
\end{tikzpicture}
%% 4: (2) conventions on the figure
\begin{tikzpicture}\page\FIG
  %(CONV)s
\end{scope}\end{tikzpicture}
%% 5: (2) conventions, written
\begin{tikzpicture}\page
  \step{2}{Conventions}
  \WL{7.0}{Receiver convention for $R$ and $C$}
  \NL{6.15}{$u_R = R\,i$ \ \ and \ \ $q = C\,u_C$}
\end{tikzpicture}
%% 6: (3) laws
\begin{tikzpicture}\page
  \step{3}{Laws}
  \WL{7.0}{Loop law: \ $E = u_R + u_C$}
  \WL{6.1}{$i = \dfrac{dq}{dt} = C\,\dfrac{du_C}{dt}$}
\end{tikzpicture}
%% 7: (4) the differential equation
\begin{tikzpicture}\page
  \step{4}{Equation}
  \node[font=\LARGE] at (4.7,6.95) {$RC\,\dfrac{du_C}{dt} + u_C = E$};
  \NL{5.75}{$\tau = RC = 10^{5} \times 2\times10^{-4} = 20\ \text{s}$}
\end{tikzpicture}
%% 8: (5) its solution
\begin{tikzpicture}\page
  \step{5}{Solution}
  \node[font=\LARGE] at (4.7,6.95) {$u_C = E\left(1 - e^{-t/\tau}\right)$};
  \NL{5.85}{from $0$ up to $E$: the curve}
\end{tikzpicture}
%% 9: the common mistake
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{15}{15}\selectfont,err] at (5.4,7.85) {Common mistake};
  \node[font=\LARGE,sub] (w) at (5.4,7.0) {$t_0 = \tau = 20\ \text{s}$}; \draw[err,line width=1.8pt] (w.west) -- (w.east);
  \node[font=\LARGE] at (5.4,6.1) {$u_C(\tau) = 0.63\,E = 19\ \text{V} < U$};
  \NL{5.25}{at $\tau$ the light is still on}
\end{tikzpicture}
%% 10: (6) solve
\begin{tikzpicture}\page
  \step{6}{Solve}
  \WL{7.0}{Off when $u_C(t_0) = U$:}
  \WL{5.95}{$e^{-t_0/\tau} = \dfrac{E - U}{E}$}
\end{tikzpicture}
%% 11: (6) the formula
\begin{tikzpicture}\page
  \step{6}{Solve}
  \node[font=\LARGE] at (4.7,6.85) {$t_0 = \tau\,\ln\dfrac{E}{E - U}$};
\end{tikzpicture}
%% 12: numbers
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] at (0.9,5.5) {$t_0 = 20\,\ln 3$};
\end{tikzpicture}
%% 13: the result
\begin{tikzpicture}\page
  \node[anchor=west,font=\LARGE] (ph) at (0.9,5.5) {\phantom{$t_0 = 20\,\ln 3$}};
  \node[anchor=west,font=\LARGE] (eq) at (ph.east) {$\approx$};
  \node[anchor=west,draw=ink,line width=1.4pt,rounded corners=5pt,inner sep=5pt,font=\LARGE] at (eq.east) {$22\ \text{s}$};
\end{tikzpicture}
%% 14: the result on the graph
\begin{tikzpicture}\page\FIG
  %(RES)s
\end{scope}\end{tikzpicture}
%% 15: the bet's answer
\begin{tikzpicture}\page
  \node[anchor=east,draw=acc,line width=1.4pt,rounded corners=12pt,inner sep=4pt,font=\pop\fontsize{14}{14}\selectfont,acc] at (8.5,8.1) {Answer B};
\end{tikzpicture}
%% 16: (7) check
\begin{tikzpicture}\page
  \step{7}{Check}
  \WL{7.0}{$t_0 \approx 1.1\,\tau$: just after $\tau$ \checkmark}
  \WL{6.15}{Graph: meets $U$ at $22$ s \checkmark}
  \WL{5.3}{Press $P$: $u_C = 0$, timer restarts}
\end{tikzpicture}
%% 18: the exam sheet, on the whole page (the figure fades out: "clear_fig")
\begin{tikzpicture}\page
  \node[font=\pop\fontsize{16}{16}\selectfont] at (5.4,14.55) {Remember this};
  \node[font=\pop\fontsize{12}{12}\selectfont,gold] at (5.4,13.85) {Exam sheet \#09 \ $\cdot$ \ RC charging};
  \node[anchor=west,font=\large,sub] at (0.9,12.7) {Time constant};
  \node[font=\huge] at (4.7,11.85) {$\tau = RC$};
  \node[anchor=west,font=\large,sub] at (0.9,10.75) {Capacitor voltage};
  \node[font=\huge] at (4.7,9.8) {$u_C = E\left(1 - e^{-t/\tau}\right)$};
  \node[anchor=west,font=\large,sub] at (0.9,8.6) {Reaches $U$ at};
  \node[font=\huge] at (4.7,7.6) {$t_0 = \tau\,\ln\dfrac{E}{E - U}$};
  \node[draw=err,line width=1.4pt,rounded corners=8pt,inner sep=7pt,font=\Large,err] at (4.7,6.25) {Trap: $u_C(\tau) \approx 0.63\,E$, not $U$};
  \node[font=\large] at (4.7,5.45) {\textcolor{gold}{1}\,Circuit \ \textcolor{gold}{2}\,Conventions \ \textcolor{gold}{3}\,Laws \ \textcolor{gold}{4}\,Equation};
  \node[font=\large] at (4.7,5.0) {\textcolor{gold}{5}\,Solution \ \textcolor{gold}{6}\,Solve \ \textcolor{gold}{7}\,Check};
\end{tikzpicture}
\end{document}
""" % dict(FIG=FIG, CONV=CONV, RES=RES, SH=19.2 + DY / 100)
open(os.path.join(HERE, "rc_timer_solution.tex"), "w").write(TEX)
print("ok")
