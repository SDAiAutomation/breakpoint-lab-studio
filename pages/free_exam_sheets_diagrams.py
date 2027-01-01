# Rebuilds the force diagrams of free-exam-sheets.html with exact geometry (same convention as the videos: every force
# starts at the body's center, N normal to the surface, mg vertical, lengths to scale) and fixes the equations.
import math, re
Y,R,B,G,W,M,IN='#ffd60a','#ff5a5a','#57a8ff','#3ddc8e','#f5f7ff','#aab6dc','#c6cfef'
MK={Y:'yellow',R:'red',B:'blue',G:'green',W:'white',M:'muted'}
def L(x1,y1,x2,y2,c=M,w=2,dash=None,op=None,cap='round'):
    d=f' stroke-dasharray="{dash}"' if dash else ''; o=f' opacity="{op}"' if op else ''
    return f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}"{d}{o}/>'
def A(x1,y1,x2,y2,c,w=3.2,dash=None):   # force arrow: shaft stops under the head
    dx,dy=x2-x1,y2-y1;n=math.hypot(dx,dy);ux,uy=dx/n,dy/n;hl=13;hw=6.5
    bx,by=x2-ux*hl,y2-uy*hl
    s=L(x1,y1,bx+ux*1.5,by+uy*1.5,c,w,dash,cap='butt')
    p=f'<path d="M{x2:.1f} {y2:.1f}L{bx-uy*hw:.1f} {by+ux*hw:.1f}L{bx+uy*hw:.1f} {by-ux*hw:.1f}Z" fill="{c}"/>'
    dot=f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="3.2" fill="{c}"/>'
    return s+p+dot
def T(x,y,s,c,vec=True,size=25,anchor='start',sub=None):
    w=len(s)*size*0.52
    x0={'start':x,'middle':x-w/2,'end':x-w}[anchor]
    t=f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" font-size="{size}" text-anchor="{anchor}" class="m">{s}'
    if sub: t+=f'<tspan font-size="{size*0.62:.0f}" dy="5" font-style="normal">{sub}</tspan>'
    t+='</text>'
    if vec:   # the vector arrow over the letter(s)
        yy=y-size*0.86; x1=x0+1; x2=x0+w+1
        t+=f'<path d="M{x1:.1f} {yy:.1f}H{x2-1:.1f}" stroke="{c}" stroke-width="1.5"/><path d="M{x2+2:.1f} {yy:.1f}l-5 -3v6z" fill="{c}"/>'
    return t
def S(x,y,s,c=M,size=12.5,anchor='start'):
    return f'<text x="{x:.1f}" y="{y:.1f}" fill="{c}" class="small" font-size="{size}" text-anchor="{anchor}">{s}</text>'
def arc(cx,cy,r,a0,a1,c=M):   # angles in degrees, math orientation (y up)
    x0,y0=cx+r*math.cos(math.radians(a0)),cy-r*math.sin(math.radians(a0));x1,y1=cx+r*math.cos(math.radians(a1)),cy-r*math.sin(math.radians(a1))
    return f'<path d="M{x0:.1f} {y0:.1f}A{r} {r} 0 0 0 {x1:.1f} {y1:.1f}" stroke="{c}" stroke-width="1.8" fill="none"/>'
def hatch_h(x0,x1,y,step=16,c=M):
    return L(x0,y,x1,y,c,2.2)+''.join(L(x,y,x-9,y+10,c,1.3,op='.6') for x in range(int(x0)+12,int(x1),step))
def svg(body,h=210): return f'<svg viewBox="0 0 360 {h}" fill="none" stroke-linejoin="round">{body}</svg>'
D={}
# ---- #22 elevator: speeding up going up, N = 72 kg x g > mg
b=L(92,8,92,200,M,1.4,'4 6',.55)+L(268,8,268,200,M,1.4,'4 6',.55)
b+=f'<rect x="108" y="14" width="144" height="178" rx="8" stroke="{M}" stroke-width="2.2"/>'
b+=f'<circle cx="180" cy="54" r="12" stroke="{W}" stroke-width="2.6"/>'+L(180,66,180,118,W,2.6)+L(180,80,160,104,W,2.6)+L(180,80,200,104,W,2.6)+L(180,118,165,158,W,2.6)+L(180,118,195,158,W,2.6)
b+=f'<rect x="144" y="158" width="72" height="22" rx="5" stroke="{M}" stroke-width="2"/><rect x="156" y="162" width="48" height="14" rx="3" fill="#123224"/>'+S(180,173.5,'72 kg','#7CFFB2',11,'middle')
b+=A(180,98,180,26,B)+T(188,40,'N',B)+A(180,98,180,158,G)+T(122,148,'mg',G,anchor='start')
b+=A(300,160,300,70,W,2.6)+T(310,118,'a',W)+S(300,182,'speeding up',M,11,'middle')
D['22']=svg(b)
# ---- ramp (at rest): N normal, f up the slope, mg vertical, all from the block's center
th=math.radians(25);x0,y0=30,182;u=(math.cos(th),-math.sin(th));n=(-math.sin(th),-math.cos(th))
E=(x0+300*u[0],y0+300*u[1])
b=L(x0,y0,330,y0,M,2.2)+L(x0,y0,E[0],E[1],M,2.6)+L(E[0],E[1],E[0],y0,M,1.6)
b+=''.join(L(x0+s*u[0],y0+s*u[1],x0+s*u[0]-6,y0+s*u[1]+12,M,1.2,op='.55') for s in range(20,300,20))
b+=arc(x0,y0,46,0,25)+T(x0+54,y0-8,'θ',M,vec=False,size=19)
C=(x0+165*u[0],y0+165*u[1]);Gc=(C[0]+n[0]*20,C[1]+n[1]*20)
b+=f'<g transform="rotate(-25 {Gc[0]:.1f} {Gc[1]:.1f})"><rect x="{Gc[0]-30:.1f}" y="{Gc[1]-20:.1f}" width="60" height="40" rx="4" stroke="{W}" stroke-width="2.6"/></g>'
mg=72;b+=A(*Gc,Gc[0],Gc[1]+mg,G)+T(Gc[0]+10,Gc[1]+mg-6,'mg',G)
Nl=mg*math.cos(th);b+=A(*Gc,Gc[0]+n[0]*Nl,Gc[1]+n[1]*Nl,B)+T(Gc[0]+n[0]*Nl-26,Gc[1]+n[1]*Nl+14,'N',B)
fl=mg*math.sin(th);b+=A(*Gc,Gc[0]+u[0]*fl*1.0,Gc[1]+u[1]*fl,R)+T(Gc[0]+u[0]*fl+8,Gc[1]+u[1]*fl-6,'f',R)
D['ramp']=svg(b,200)
# ---- #26 banked curve: center to the left, N normal to the road, its horizontal part to the center
th=math.radians(20);x0,y0=52,188;u=(math.cos(th),-math.sin(th));n=(-math.sin(th),-math.cos(th));E=(x0+290*u[0],y0+290*u[1])
b=L(16,y0,x0,y0,M,2.2)+L(x0,y0,E[0],E[1],M,2.6)+L(E[0],E[1],E[0],y0,M,1.6)+L(x0,y0,E[0],y0,M,1.4,'4 5',.5)
b+=''.join(L(x0+s*u[0],y0+s*u[1],x0+s*u[0]-6,y0+s*u[1]+12,M,1.2,op='.55') for s in range(20,290,20))
b+=L(22,14,22,200,M,1.4,'5 6',.7)+S(30,26,'center of the turn',M,12.5)
b+=arc(x0,y0,46,0,20)+T(x0+54,y0-6,'θ',M,vec=False,size=19)
C=(x0+175*u[0],y0+175*u[1]);Gc=(C[0]+n[0]*24,C[1]+n[1]*24)
b+=(f'<g transform="rotate(-20 {Gc[0]:.1f} {Gc[1]:.1f})" stroke="{W}" stroke-width="2.4">'
    f'<rect x="{Gc[0]-34:.1f}" y="{Gc[1]-8:.1f}" width="68" height="22" rx="7"/><path d="M{Gc[0]-20:.1f} {Gc[1]-8:.1f}l8 -14h24l8 14"/>'
    f'<circle cx="{Gc[0]-20:.1f}" cy="{Gc[1]+16:.1f}" r="8" stroke="{IN}"/><circle cx="{Gc[0]+20:.1f}" cy="{Gc[1]+16:.1f}" r="8" stroke="{IN}"/></g>')
mg=66;Nl=mg/math.cos(th);Tp=(Gc[0]+n[0]*Nl,Gc[1]+n[1]*Nl)
b+=A(*Gc,Gc[0],Gc[1]+mg,G)+T(Gc[0]+10,Gc[1]+mg-4,'mg',G)
b+=A(*Gc,*Tp,B)+T(Tp[0]+10,Tp[1]+10,'N',B)
D['26']=svg(b)
# ---- #27 conical pendulum: T along the string, mg vertical, T's horizontal part to the axis
P=(170,22);th=math.radians(30);Lp=150;r=Lp*math.sin(th);h=Lp*math.cos(th);Cc=(P[0],P[1]+h);Bb=(P[0]+r,Cc[1])
b=L(P[0]-60,P[1],P[0]+60,P[1],M,2.2)+''.join(L(x,P[1],x-8,P[1]-9,M,1.3,op='.6') for x in range(P[0]-50,P[0]+61,14))
b+=L(P[0],P[1],P[0],Cc[1]+30,M,1.4,'4 5',.65)+L(P[0],P[1],Cc[0]-r,Cc[1],M,1.2,'4 5',.45)
b+=f'<ellipse cx="{Cc[0]}" cy="{Cc[1]:.1f}" rx="{r:.1f}" ry="16" stroke="{M}" stroke-width="1.6" stroke-dasharray="5 5" opacity=".75"/>'
b+=L(P[0],P[1],Bb[0],Bb[1],W,2.2)+f'<circle cx="{Bb[0]:.1f}" cy="{Bb[1]:.1f}" r="11" stroke="{W}" stroke-width="2.6"/>'
b+=arc(P[0],P[1],38,-90,-60)+T(P[0]+6,P[1]+56,'θ',M,vec=False,size=18)+L(Cc[0],Cc[1],Bb[0]-12,Bb[1],M,1.2,'3 4',.6)+T(Cc[0]+r/2-6,Cc[1]+22,'r',M,vec=False,size=18)
mg=58;Tl=mg/math.cos(th);d=((P[0]-Bb[0])/Lp,(P[1]-Bb[1])/Lp);Tt=(Bb[0]+d[0]*Tl,Bb[1]+d[1]*Tl)
b+=A(*Bb,*Tt,Y)+T(Tt[0]-30,Tt[1]+4,'T',Y)+A(*Bb,Bb[0],Bb[1]+mg,G)+T(Bb[0]+10,Bb[1]+mg-4,'mg',G)
D['27']=svg(b,245)
# ---- #28 hanging sign: alpha to the horizontal (as in the video), T = mg at 30 degrees, drawn to scale
al=math.radians(30);a1=(40,22);a2=(320,22);O=(180,22+140*math.tan(al))
b=hatch_h(24,336,22)
for p in (a1,a2): b+=f'<circle cx="{p[0]}" cy="{p[1]+5}" r="4.5" stroke="{M}" stroke-width="1.6"/>'
b+=L(a1[0],a1[1]+9,O[0],O[1],W,2.2)+L(a2[0],a2[1]+9,O[0],O[1],W,2.2)+L(O[0]-6,O[1],O[0]+110,O[1],M,1.2,'4 5',.6)
b+=arc(O[0],O[1],34,0,30)+T(O[0]+40,O[1]+20,'α',M,vec=False,size=20)
b+=L(O[0],O[1],O[0],O[1]+26,W,2.2)+f'<rect x="{O[0]-52}" y="{O[1]+26:.1f}" width="104" height="44" rx="6" stroke="{W}" stroke-width="2.6"/>'
mg=62;Gp=(O[0],O[1]+48)
for p,nm,anc in ((a1,'T','end'),(a2,'T','start')):
    dv=(p[0]-O[0],p[1]-O[1]);nn=math.hypot(*dv);E=(O[0]+dv[0]/nn*mg,O[1]+dv[1]/nn*mg)
    b+=A(*O,*E,Y)+T(E[0]+(-10 if anc=='end' else 10),E[1]-6,'T',Y,anchor=anc,sub='1' if anc=='end' else '2')
b+=A(*Gp,Gp[0],Gp[1]+mg,G)+T(Gp[0]+10,Gp[1]+mg-4,'mg',G)
D['28']=svg(b,232)
# ---- #29 book pressed on a wall: F (hand) to the wall, N from the wall, f up along the wall, mg down
b=L(96,10,96,196,M,2.4)+''.join(L(96,y,84,y-10,M,1.3,op='.6') for y in range(22,196,16))
b+=f'<rect x="96" y="58" width="40" height="92" rx="4" stroke="{W}" stroke-width="2.6"/>'
Gc=(116,104);mg=58
b+=A(*Gc,Gc[0],Gc[1]+mg,G)+T(Gc[0]+30,Gc[1]+mg-2,'mg',G)+A(*Gc,Gc[0],Gc[1]-mg,R)+T(Gc[0]+30,Gc[1]-mg+20,'f',R)
b+=A(Gc[0],Gc[1]+22,Gc[0]+96,Gc[1]+22,B)+T(Gc[0]+104,Gc[1]+30,'N',B)
b+=A(Gc[0]+190,Gc[1]-30,Gc[0]+22,Gc[1]-30,Y)+T(Gc[0]+196,Gc[1]-22,'F',Y)
D['29']=svg(b,200)
# ---- #30 two crates (light one in front), contact force on the front crate C = m2 a
b=hatch_h(14,346,176)
b+=f'<rect x="96" y="92" width="84" height="84" rx="5" stroke="{W}" stroke-width="2.6"/><rect x="180" y="124" width="52" height="52" rx="5" stroke="{W}" stroke-width="2.6"/>'
b+=T(122,142,'m',IN,vec=False,size=26,sub='1')+T(192,158,'m',IN,vec=False,size=22,sub='2')
b+=A(20,134,92,134,Y)+T(38,120,'F',Y)
b+=A(206,112,272,112,B)+T(280,120,'C',B)
b+=A(120,58,186,58,W,2.4)+T(194,64,'a',W)
D['30']=svg(b,190)

h=open('/home/claude/work/fes/orig.html').read()
svgs=re.findall(r'<svg viewBox="0 0 240 124".*?</svg>',h,flags=re.S)
order=['22','ramp','26','27','28','29','30']
assert len(svgs)==7
for s_old,k in zip(svgs,order): h=h.replace(s_old,D[k],1)
# diagram text styles: real math italic for labels, mono for small captions
h=h.replace('''  .diagram text{
    font-family:"KaTeX_Math","STIX Two Math","Times New Roman",serif;
    font-style:italic;font-size:16px;
  }
  .diagram text.small{font-size:12.5px;font-style:normal;font-family:"IBM Plex Mono",monospace;letter-spacing:.02em}
  .diagram text.sub{font-size:11px}''','''  .diagram text.m{font-family:"KaTeX_Math","STIX Two Math","Cambria Math","Times New Roman",serif;font-style:italic;font-weight:400}
  .diagram text.small{font-style:normal;font-family:"IBM Plex Mono",monospace;font-weight:600;letter-spacing:.02em}''')
h=h.replace('.diagram svg{width:100%;max-width:360px;height:auto;display:block}','.diagram svg{width:100%;max-width:420px;height:auto;display:block}')
h=h.replace('.card.featured .diagram svg{max-width:440px}','.card.featured .diagram svg{max-width:460px}')
# equations never cut on a phone: no horizontal scroll, the JS below shrinks a line that is too wide
h=h.replace('''    padding:10px 16px 12px;overflow-x:auto;overflow-y:hidden;
    scrollbar-width:none;''','''    padding:10px 16px 12px;overflow:hidden;''')
h=h.replace('  .eq .tex{color:var(--text);white-space:nowrap}','  .eq .tex{color:var(--text);white-space:nowrap;display:block;width:100%;text-align:center}')
h=h.replace('  .eq .katex{font-size:1.28em}','  .eq .katex{font-size:1.3em}')
h=h.replace('  .eq .katex-display{margin:0;padding:2px 0}','  .eq .katex-display{margin:0;padding:4px 0}')
# equations: same convention as the videos
h=h.replace('data-tex="\\textcolor{#57a8ff}{N}=\\textcolor{#3ddc8e}{mg}\\cos\\theta,\\qquad \\textcolor{#ff5a5a}{f}=\\textcolor{#3ddc8e}{mg}\\sin\\theta" data-display="1">N = mg cos θ, f = mg sin θ',
            'data-tex="\\text{At rest: }\\ \\textcolor{#57a8ff}{N}=\\textcolor{#3ddc8e}{mg}\\cos\\theta,\\quad \\textcolor{#ff5a5a}{f}=\\textcolor{#3ddc8e}{mg}\\sin\\theta" data-display="1">At rest: N = mg cos θ, f = mg sin θ')
h=h.replace('data-tex="2\\textcolor{#ffd60a}{T}\\cos\\theta=\\textcolor{#3ddc8e}{mg}\\ \\Longrightarrow\\ \\textcolor{#ffd60a}{T}=\\dfrac{\\textcolor{#3ddc8e}{mg}}{2\\cos\\theta}" data-display="1">T = mg/(2cos θ)',
            'data-tex="2\\textcolor{#ffd60a}{T}\\sin\\alpha=\\textcolor{#3ddc8e}{mg}\\ \\Longrightarrow\\ \\textcolor{#ffd60a}{T}=\\dfrac{\\textcolor{#3ddc8e}{mg}}{2\\sin\\alpha}" data-display="1">T = mg/(2 sin α)')
h=h.replace('data-tex="\\textcolor{#ff5a5a}{f}\\le\\mu_{s}\\textcolor{#57a8ff}{N}=\\mu_{s}\\textcolor{#ffd60a}{F}\\ \\Longrightarrow\\ \\mu_{s}\\ge\\dfrac{\\textcolor{#3ddc8e}{mg}}{\\textcolor{#ffd60a}{F}}" data-display="1">μ ≥ mg/F',
            'data-tex="\\begin{gathered}\\textcolor{#ff5a5a}{f}=\\textcolor{#3ddc8e}{mg},\\qquad \\textcolor{#57a8ff}{N}=\\textcolor{#ffd60a}{F}\\\\ \\text{holds if }\\ \\textcolor{#3ddc8e}{mg}\\le\\mu_{s}\\textcolor{#ffd60a}{F}\\end{gathered}" data-display="1">f = mg, N = F; holds if mg ≤ μF')
h=h.replace('data-tex="\\textcolor{#ffd60a}{T}\\cos\\theta=\\textcolor{#3ddc8e}{mg},\\qquad \\textcolor{#ffd60a}{T}\\sin\\theta=\\dfrac{mv^{2}}{r}"',
            'data-tex="\\begin{gathered}\\textcolor{#ffd60a}{T}\\cos\\theta=\\textcolor{#3ddc8e}{mg},\\qquad \\textcolor{#ffd60a}{T}\\sin\\theta=\\dfrac{mv^{2}}{r}\\\\ \\tan\\theta=\\dfrac{v^{2}}{gr}\\end{gathered}"')
h=h.replace('data-tex="\\tan\\theta=\\dfrac{v^{2}}{gr}" data-display="1">tan θ = v²/(gr)',
            'data-tex="\\begin{gathered}\\textcolor{#57a8ff}{N}\\cos\\theta=\\textcolor{#3ddc8e}{mg},\\qquad \\textcolor{#57a8ff}{N}\\sin\\theta=\\dfrac{mv^{2}}{r}\\\\ \\tan\\theta=\\dfrac{v^{2}}{gr}\\end{gathered}" data-display="1">tan θ = v²/(gr)')
h=h.replace('<p class="hook">Two ropes share the weight — <em>but each one pulls more than half</em>. The flatter the ropes, the harder they pull.</p>',
            '<p class="hook">Two cables share the weight — <em>but each one pulls more than half</em>. The flatter the cables, the harder they pull.</p>')
h=h.replace('<h3>The hanging sign</h3>','<h3>The two-cable sign</h3>')
# JS: shrink an equation that does not fit the card (phones), instead of scrolling or cutting it
h=h.replace('''        } catch (e) { /* keep fallback text */ }
      });
    }''','''        } catch (e) { /* keep fallback text */ }
      });
    }
    function fit() {
      document.querySelectorAll('.eq .tex').forEach(function (el) {
        var k = el.querySelector('.katex'); if (!k) return;
        k.style.fontSize = '';
        var avail = el.clientWidth, need = k.scrollWidth;
        if (need > avail && avail > 0) k.style.fontSize = (1.3 * avail / need * 0.98).toFixed(3) + 'em';
      });
    }
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit); else fit();
    window.addEventListener('resize', fit);''')
open('/home/claude/work/fes/free-exam-sheets.html','w').write(h)
print('ok', len(h))
