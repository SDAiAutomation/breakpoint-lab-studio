// Shared exam-figure systems (Breakpoint Lab · Explainers): drawing helpers + SYS.<name> {geom, state, bodies, draw}.
// Loaded by engine/figure.html (the exercise) AND engine/handwrite.html (the solution draws the SAME figure, scaled,
// and replays it live): one source for every figure. Needs globals c (2D context), W, H, clamp, sm from the page.
// ask(id, text, x, y, size, col): an unknown on the figure; once the solution reveals it (ANSWER[id] = {text, a}),
// the result is drawn boxed in its place (results always on the figure, at the figure's own scale).
const INK='#16181c',SUB='#5b636c',PAPER='#fbfaf6',FILL='#d9d9d6',GOLD='#A86E00';
const LW=4.2;   // line weight (exam figure: one weight for outlines, thinner for hatching and dimensions)

// ---------------------------------------------------------------- text: italic letters, upright digits, "_1" subscript
function runs(s){const r=[];let i=0;while(i<s.length){const ch=s[i];
  if(ch==='{'){const j=s.indexOf('}',i);r.push({t:s.slice(i+1,j)});i=j+1;continue;}       // {upright: units, words}
  if(ch==='_'){r.push({t:s[i+1],sub:true});i+=2;continue;}
  if(ch==='^'){let j=i+1;while(j<s.length&&/[0-9⁻\-−]/.test(s[j]))j++;r.push({t:s.slice(i+1,j).replace('-','−'),sup:true});i=j;continue;}   // 10^-27: exponent
  if(/[A-Za-zμθαω]/.test(ch)){r.push({t:ch,it:true});i++;continue;}
  if(ch==='='||ch==='+'||ch==='·'){r.push({t:` ${ch} `});i++;continue;}
  r.push({t:ch});i++;}return r;}
const mf=(r,s)=>`${r.it?'italic ':''}400 ${r.sub||r.sup?Math.round(s*0.66):s}px LM`;
const dyr=(r,s)=>r.sub?s*0.24:r.sup?-s*0.40:0;
function mathB(s,x,y,size){let px=x;for(const r of runs(s)){c.font=mf(r,size);c.fillStyle=INK;c.fillText(r.t,px,y+dyr(r,size));px+=c.measureText(r.t).width;}}
function mwidth(s,size){let w=0;for(const r of runs(s)){c.font=mf(r,size);w+=c.measureText(r.t).width;}return w;}
function math(s,x,y,size,col=INK,align='center',a=1){if(a<=0)return;const w=mwidth(s,size);let px=align==='center'?x-w/2:align==='right'?x-w:x;
  c.save();c.globalAlpha=a;c.fillStyle=col;c.textBaseline='alphabetic';
  for(const r of runs(s)){c.font=mf(r,size);c.fillText(r.t,px,y+dyr(r,size));px+=c.measureText(r.t).width;}c.restore();return w;}
function sans(s,x,y,size,col=INK,a=1,align='center'){if(a<=0)return;c.save();c.globalAlpha=a;c.font=`700 ${size}px P, DJ`;c.textAlign=align;c.textBaseline='middle';c.fillStyle=col;c.fillText(s,x,y);c.restore();}

// ---------------------------------------------------------------- drawing primitives (exam style)
function line(x0,y0,x1,y1,w=LW,col=INK,dash=null){c.save();c.strokeStyle=col;c.lineWidth=w;c.lineCap='round';if(dash)c.setLineDash(dash);c.beginPath();c.moveTo(x0,y0);c.lineTo(x1,y1);c.stroke();c.restore();}
function hatch(x0,x1,y,below=false){line(x0,y,x1,y,LW);const d=below?1:-1;for(let x=x0+6;x<=x1;x+=22)line(x,y,x-16,y+d*20,2.2);}
function arrowHead(x,y,dx,dy,size=20,col=INK){const l=Math.hypot(dx,dy)||1;dx/=l;dy/=l;c.save();c.fillStyle=col;c.beginPath();c.moveTo(x,y);
  c.lineTo(x-dx*size-dy*size*0.38,y-dy*size+dx*size*0.38);c.lineTo(x-dx*size+dy*size*0.38,y-dy*size-dx*size*0.38);c.closePath();c.fill();c.restore();}
function arrow(x0,y0,x1,y1,w=2.6,col=INK,size=18){line(x0,y0,x1-(x1-x0)*0.02,y1-(y1-y0)*0.02,w,col);arrowHead(x1,y1,x1-x0,y1-y0,size,col);}
function pulley(x,y,r,ang){c.save();c.lineWidth=LW;c.strokeStyle=INK;c.fillStyle=PAPER;
  c.beginPath();c.arc(x,y,r,0,7);c.fill();c.stroke();c.lineWidth=2.4;c.beginPath();c.arc(x,y,r*0.80,0,7);c.stroke();   // groove
  for(let k=0;k<3;k++){const a=ang+k*2*Math.PI/3;line(x+Math.cos(a)*r*0.16,y+Math.sin(a)*r*0.16,x+Math.cos(a)*r*0.78,y+Math.sin(a)*r*0.78,2.4);}   // spokes: they turn with the rope
  c.fillStyle=INK;c.beginPath();c.arc(x,y,r*0.13,0,7);c.fill();c.fillStyle=PAPER;c.beginPath();c.arc(x,y,r*0.05,0,7);c.fill();c.restore();}
function mass(x,y,w,h,label){c.save();c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.fillRect(x-w/2,y,w,h);c.strokeRect(x-w/2,y,w,h);c.restore();math(label,x,y+h/2+16,48);}
function hook(x,y0,y1){line(x,y0,x,y1,LW);c.save();c.fillStyle=INK;c.beginPath();c.arc(x,y0,6,0,7);c.fill();c.restore();}
function circled(s,x,y){c.save();c.lineWidth=2.4;c.strokeStyle=INK;c.fillStyle=PAPER;c.beginPath();c.arc(x,y,24,0,7);c.fill();c.stroke();c.restore();math(s,x,y+12,34);}
// a dimension line from y0 to y1 at x, with extension lines towards the measured point (xm), label on one side
function dimV(x,y0,y1,label,side,xm){line(xm,y1,x+12*side,y1,1.6,SUB,[8,6]);line(x,y0,x,y1,2.4);arrowHead(x,y0,0,-1,16);arrowHead(x,y1,0,1,16);
  line(x-12,y0,x+12,y0,2.4);math(label,x+side*16,(y0+y1)/2+14,44,INK,side>0?'left':'right');}
function coord(x,y,len,label,side=1){arrow(x,y,x,y+len,2.6);line(x-12,y,x+12,y,2.6);math(label,x+side*18,y+len*0.55,42,INK,side>0?'left':'right');}

// a vertical vector of the exercise (an acceleration, violet), drawn from y0 to y1 and recorded with its direction
function vecV(name,x,y0,y1){arrow(x,y0,x,y1,3.2,'#7A4FD0',20);VEC.push({name,dir:y1>y0?'down':'up',dx:0,dy:Math.sign(y1-y0)});}
function vec(name,x0,y0,x1,y1,col='#7A4FD0'){arrow(x0,y0,x1,y1,3.2,col,20);const l=Math.hypot(x1-x0,y1-y0);VEC.push({name,dx:(x1-x0)/l,dy:(y1-y0)/l});}
// ---------------------------------------------------------------- systems
const SYS={};
// a movable pulley holds m2; the rope runs from the ceiling anchor A down around it, up over the fixed pulley, down to m1
SYS.pulley_compound={
  geom(cfg){const X0=cfg.x0??410,r=68,yc=640;          // ceiling line
    return {r,yc,A:X0-r,P2x:X0,P1x:X0+2*r,P1y:yc+110,m1x:X0+3*r,y1_0:cfg.y1_0??900,y2_0:cfg.y2_0??1050};},
  state(cfg,u){const G=this.geom(cfg),d1=(cfg.travel??300)*u*u;return {G,d1,y1:G.y1_0+d1,y2:G.y2_0-d1/2};},
  bodies(s){return {m1:[s.G.m1x,s.y1],m2:[s.G.P2x,s.y2]};},
  draw(cfg,s){const G=s.G,r=G.r;
    hatch(G.A-110,G.m1x+250,G.yc);
    // fixed pulley: bracket from the ceiling
    line(G.P1x,G.yc,G.P1x,G.P1y,LW);pulley(G.P1x,G.P1y,r,s.d1/r);
    // rope: anchor A -> down the left of the movable pulley; its right side -> up to the fixed pulley; over it; down to m1
    c.save();c.fillStyle=INK;c.beginPath();c.arc(G.A,G.yc,7,0,7);c.fill();c.restore();
    line(G.A,G.yc,G.A,s.y2,LW*0.85);line(G.P2x+r,s.y2,G.P2x+r,G.P1y,LW*0.85);line(G.m1x,G.P1y,G.m1x,s.y1,LW*0.85);
    pulley(G.P2x,s.y2,r,-(G.y2_0-s.y2)/r);
    // m2 hangs from the movable pulley's axle, m1 from the rope's free end
    hook(G.P2x,s.y2,s.y2+r+46);mass(G.P2x,s.y2+r+46,150,112,'m_2');
    hook(G.m1x,s.y1,s.y1+26);mass(G.m1x,s.y1+26,120,112,'m_1');
    circled('A',G.A-44,G.yc+40);
    // the unknowns, drawn where they are measured: x1 = ceiling -> top of m1, x2 = ceiling -> axle of the movable pulley
    // (dimension lines that grow / shrink with the motion), the asked acceleration a1 = ? beside m1, and a2 beside m2
    VEC.length=0;
    dimV(G.m1x+235,G.yc,s.y1+26,'x_1',1,G.m1x+62);
    dimV(G.P2x-150,G.yc,s.y2,'x_2',-1,G.P2x-8);
    vecV('a_1',G.m1x+92,s.y1+40,s.y1+140);math('a_1 = ?',G.m1x+108,s.y1+112,40,'#7A4FD0','left');
    // a2: the movable pulley's (and m2's) acceleration, drawn the way it really goes (up: the animation shows it)
    {const ty=s.y2+r+46;vecV('a_2',G.P2x-98,ty+102,ty+12);math('a_2',G.P2x-114,ty+70,40,'#7A4FD0','right');}
    arrow(G.A-200,G.yc+60,G.A-200,G.yc+160,2.6);math('g',G.A-182,G.yc+130,46,INK,'left');}
};

// a block S slides down a frictionless incline AB (angle alpha) from rest at A; a rope parallel to the incline unwinds from
// a pulley (radius r, inertia J) at the top, so the pulley spins as S goes down. Engine units: px of the 1080 canvas.
SYS.incline_pulley={
  geom(cfg){const al=(cfg.alpha_deg??30)*Math.PI/180,A=[300,720],L=cfg.L??520,u=[Math.cos(al),Math.sin(al)],n=[Math.sin(al),-Math.cos(al)],
      w=100,h=64,r=56,yg=A[1]+L*u[1];
    // the pulley sits up-slope of A, the rope leaving its top tangentially, parallel to the incline (as in exam figures)
    const Pc=[A[0]+n[0]*(h/2-r)-u[0]*(r+50),A[1]+n[1]*(h/2-r)-u[1]*(r+50)];
    return {al,A,L,u,n,w,h,r,yg,B:[A[0]+L*u[0],yg],Pc,s0:150};},
  state(cfg,k){const G=this.geom(cfg),s=G.s0+(cfg.travel??290)*k*k;
    return {G,s,C:[G.A[0]+G.u[0]*s+G.n[0]*G.h/2,G.A[1]+G.u[1]*s+G.n[1]*G.h/2]};},
  bodies(st){return {S:st.C};},
  draw(cfg,st){const G=st.G,{A,B,u,n,w,h,r,Pc}=G,C=st.C;
    // the support: incline AB, the wedge's back, the ground (hatched below), the pulley's post
    hatch(A[0]-150,B[0]+110,G.yg,true);line(A[0],A[1],B[0],B[1],LW);line(A[0],A[1],A[0],G.yg,LW);
    line(Pc[0],Pc[1],Pc[0],G.yg,LW*0.8);line(Pc[0]-26,G.yg,Pc[0]+26,G.yg,LW);
    // rope: from the pulley's bottom tangent, parallel to the incline, to the block's up-slope face
    const T0=[Pc[0]+n[0]*r,Pc[1]+n[1]*r],Q=[C[0]-u[0]*w/2,C[1]-u[1]*w/2];line(T0[0],T0[1],Q[0],Q[1],LW*0.85);
    pulley(Pc[0],Pc[1],r,(st.s-G.s0)/r);   // the rope leaves the top going down the incline: the pulley turns clockwise
    // the block (rotated with the incline)
    c.save();c.translate(C[0],C[1]);c.rotate(G.al);c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.fillRect(-w/2,-h/2,w,h);c.strokeRect(-w/2,-h/2,w,h);c.restore();
    math('S',C[0],C[1]+16,44);
    // points, angle, pulley
    // A = where S starts (a tick on the incline under its back face), B = the bottom
    {const a0=[A[0]+u[0]*(G.s0-w/2),A[1]+u[1]*(G.s0-w/2)];line(a0[0]-n[0]*14,a0[1]-n[1]*14,a0[0]+n[0]*10,a0[1]+n[1]*10,3);math('A',a0[0]-n[0]*44-u[0]*30,a0[1]-n[1]*44-u[1]*30+16,46);}
    math('B',B[0]+6,B[1]+52,46);
    c.save();c.lineWidth=2.4;c.strokeStyle=INK;c.beginPath();c.arc(B[0],B[1],78,Math.PI,Math.PI+G.al);c.stroke();c.restore();
    math('α',B[0]-112,B[1]-14,44);
    math('J',Pc[0]-r-34,Pc[1]+14,46);
    // the unknown tension T = ? (orange, along the rope, towards the pulley) and the block's acceleration a (violet,
    // down the incline: the way S really goes)
    VEC.length=0;
    arrow(Q[0],Q[1],Q[0]-u[0]*120,Q[1]-u[1]*120,3.4,'#E8A10C',20);math('T = ?',Q[0]-u[0]*92+n[0]*58,Q[1]-u[1]*92+n[1]*58,42,'#946000');
    // (under the incline, so that the forces drawn on S in the solution never cross it)
    // a is constant: its arrow stays put, above the incline's lower half (clear of the forces drawn on S in the solution)
    {const o=[A[0]+u[0]*420+n[0]*170,A[1]+u[1]*420+n[1]*170];vec('a',o[0]-u[0]*10,o[1]-u[1]*10,o[0]+u[0]*110,o[1]+u[1]*110);math('a',o[0]+u[0]*50+n[0]*30,o[1]+u[1]*50+n[1]*30+14,42,'#7A4FD0');}
    arrow(B[0]+100,A[1]-80,B[0]+100,A[1]+20,2.6);math('g',B[0]+82,A[1]-10,46,INK,'right');}
};

// a winch: a solid cylinder (M, r) turning freely about a fixed horizontal axle, a rope wound on it holding a mass m,
// released from rest. The mass falls, the cylinder turns clockwise (the rope leaves its right side going down).
SYS.winch={
  geom(cfg){const Cc=[470,790],r=100,w=128,h=96;return {Cc,r,w,h,yc:600,mx:Cc[0]+r,top0:960};},
  state(cfg,k){const G=this.geom(cfg),d=(cfg.travel??210)*k*k;return {G,d,top:G.top0+d,ang:d/G.r};},
  bodies(st){return {m:[st.G.mx,st.top]};},
  rotations(st){return {cyl:st.ang};},
  draw(cfg,st){const G=st.G,{Cc,r,w,h,mx}=G;
    hatch(Cc[0]-150,Cc[0]+150,G.yc,false);
    // the stand: a fork from the ceiling to the axle
    line(Cc[0]-60,G.yc,Cc[0],Cc[1],LW*0.8);line(Cc[0]+60,G.yc,Cc[0],Cc[1],LW*0.8);
    // rope: from the cylinder's right side straight down to the mass
    line(mx,Cc[1],mx,st.top,LW*0.85);
    // the solid cylinder (end view), a radius mark that turns with it, the axle
    c.save();c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.beginPath();c.arc(Cc[0],Cc[1],r,0,7);c.fill();c.stroke();c.restore();
    line(Cc[0],Cc[1],Cc[0]+r*Math.cos(Math.PI+st.ang),Cc[1]+r*Math.sin(Math.PI+st.ang),2.6);
    c.save();c.fillStyle=INK;c.beginPath();c.arc(Cc[0],Cc[1],9,0,7);c.fill();c.fillStyle=PAPER;c.beginPath();c.arc(Cc[0],Cc[1],3.5,0,7);c.fill();c.restore();
    math('M',Cc[0]-r-44,Cc[1]+16,48);
    // the radius r, fixed, under the axle
    {const t=Math.PI+st.ang,mxr=Cc[0]+r*0.55*Math.cos(t),myr=Cc[1]+r*0.55*Math.sin(t);math('r',mxr+24*Math.sin(t),myr-24*Math.cos(t)+14,42,SUB);}
    // the hanging mass
    c.save();c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.fillRect(mx-w/2,st.top,w,h);c.strokeRect(mx-w/2,st.top,w,h);c.restore();
    math('m',mx,st.top+h/2+16,48);
    // what is asked: a = ? (violet, down: the way m goes); the cylinder's angular acceleration (curved violet arrow, clockwise)
    VEC.length=0;vec('a',mx+w/2+34,st.top+8,mx+w/2+34,st.top+108);math('a = ?',mx+w/2+54,st.top+76,42,'#7A4FD0','left');
    {const R=r+30,a0=Math.PI*0.55,a1=Math.PI*0.86;   // lower left, clear of the stand and the rope
     c.save();c.strokeStyle='#7A4FD0';c.lineWidth=3.2;c.beginPath();c.arc(Cc[0],Cc[1],R,a0,a1);c.stroke();c.restore();
     arrowHead(Cc[0]+R*Math.cos(a1),Cc[1]+R*Math.sin(a1),-Math.sin(a1),Math.cos(a1),20,'#7A4FD0');VEC.push({name:'alpha',rot:1});
     math('α',Cc[0]+(R+30)*Math.cos(Math.PI*0.68),Cc[1]+(R+30)*Math.sin(Math.PI*0.68)+14,42,'#7A4FD0');}
    arrow(Cc[0]-250,G.yc+60,Cc[0]-250,G.yc+160,2.6);math('g',Cc[0]-232,G.yc+120,46,INK,'left');}
};

// a solid sphere (M, R) rolls without slipping down an incline from rest at A (drop h to B). Engine px.
SYS.rolling_sphere={
  geom(cfg){const al=(cfg.alpha_deg??30)*Math.PI/180,A=[260,720],L=cfg.L??560,u=[Math.cos(al),Math.sin(al)],n=[Math.sin(al),-Math.cos(al)],R=48,yg=A[1]+L*u[1];
    return {al,A,L,u,n,R,yg,B:[A[0]+L*u[0],yg],s0:150};},
  state(cfg,k){const G=this.geom(cfg),s=G.s0+(cfg.travel??300)*k*k;return {G,s,C:[G.A[0]+G.u[0]*s+G.n[0]*G.R,G.A[1]+G.u[1]*s+G.n[1]*G.R],ang:(s-G.s0)/G.R};},
  bodies(st){return {S:st.C};},
  rotations(st){return {ball:st.ang};},
  draw(cfg,st){const G=st.G,{A,B,u,n,R}=G,C=st.C;
    hatch(A[0]-120,B[0]+110,G.yg,true);line(A[0],A[1],B[0],B[1],LW);line(A[0],A[1],A[0],G.yg,LW);
    // A = where the ball starts (a tick under it), its height h above B (dimension on the left)
    const a0=[A[0]+u[0]*G.s0,A[1]+u[1]*G.s0];line(a0[0]-n[0]*14,a0[1]-n[1]*14,a0[0]+n[0]*10,a0[1]+n[1]*10,3);math('A',a0[0]-n[0]*44-u[0]*26,a0[1]-n[1]*44-u[1]*26+16,46);
    math('B',B[0]+6,B[1]+52,46);
    c.save();c.lineWidth=2.4;c.strokeStyle=INK;c.beginPath();c.arc(B[0],B[1],78,Math.PI,Math.PI+G.al);c.stroke();c.restore();math('α',B[0]-112,B[1]-14,44);
    // the ball, with a radius mark turning with it (R rides on it)
    c.save();c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.beginPath();c.arc(C[0],C[1],R,0,7);c.fill();c.stroke();c.restore();
    {const t=-Math.PI/2+st.ang;line(C[0],C[1],C[0]+R*Math.cos(t),C[1]+R*Math.sin(t),2.6);c.save();c.fillStyle=INK;c.beginPath();c.arc(C[0],C[1],5,0,7);c.fill();c.restore();
     math('R',C[0]+R*0.5*Math.cos(t)+20*Math.cos(t-Math.PI/2),C[1]+R*0.5*Math.sin(t)+20*Math.sin(t-Math.PI/2)+12,36,SUB);}
    // asked: the speed at B (violet, down the incline, near B)
    // (under the incline, near B: clear of the ball's path and of the forces drawn on it in the solution)
    VEC.length=0;{const o=[B[0]-u[0]*230-n[0]*40,B[1]-u[1]*230-n[1]*40];vec('v',o[0],o[1],o[0]+u[0]*90,o[1]+u[1]*90);
     math('v_B = ?',o[0]-14,o[1]+14,42,'#7A4FD0','right');}
    arrow(B[0]+100,A[1]-80,B[0]+100,A[1]+20,2.6);math('g',B[0]+82,A[1]-10,46,INK,'right');}
};

// a staircase timer (Bac S Polynésie 2005): generator E, switch K, resistor R, capacitor C, push button P across C,
// and the module M that keeps the lamp on while u_C < U; under it, the graph u_C(t) traced live (no time scale: E and
// U only), the lamp lit until the curve crosses U. One cycle = 4 τ of charging (u_C = E(1 − e^(−t/τ))).
SYS.rc_timer={
  geom(cfg){return {E:cfg.E??30,U:cfg.U??20,span:cfg.span_tau??4,
    yt:748,yb:928,xg:200,xr:600,xp:730,ox:190,oy:1296,gw:660,gh:210};},
  state(cfg,k){const G=this.geom(cfg),x=G.span*k;return {G,x,u:G.E*(1-Math.exp(-x)),k};},
  bodies(st){return {};},
  draw(cfg,st){const G=st.G,{yt,yb,xg,xr,xp}=G,ym=(yt+yb)/2,on=st.u<G.U;
    // loop: top wire through K and R, generator on the left, C and P on the right
    line(xg,yt,290,yt);line(370,yt,440,yt);line(540,yt,xp,yt);line(xg,yb,xp,yb);
    // generator: long thin plate (+) over the short thick one
    line(xg,yt,xg,ym-12);line(xg,ym+12,xg,yb);line(xg-40,ym-12,xg+40,ym-12,3.2);line(xg-20,ym+12,xg+20,ym+12,9);
    math('E',xg-58,ym+16,48,INK,'right');sans('+',xg+56,ym-30,30,SUB);
    // K: closes at the start of each run
    const a=-0.5*(1-sm(0,0.035,st.k));c.save();c.strokeStyle=INK;c.lineWidth=LW;c.lineCap='round';c.beginPath();c.moveTo(290,yt);
    c.lineTo(290+80*Math.cos(a),yt+80*Math.sin(a));c.stroke();c.fillStyle=INK;c.beginPath();c.arc(290,yt,6,0,7);c.arc(370,yt,6,0,7);c.fill();c.restore();
    math('K',330,yt-46,46);
    // R
    c.save();c.fillStyle=PAPER;c.strokeStyle=INK;c.lineWidth=LW;c.fillRect(440,yt-20,100,40);c.strokeRect(440,yt-20,100,40);c.restore();math('R',490,yt+62,46);
    // C, its charges appearing as it charges, and u_C (arrow from the lower to the upper plate)
    line(xr,yt,xr,ym-12);line(xr,ym+12,xr,yb);line(xr-40,ym-12,xr+40,ym-12,5);line(xr-40,ym+12,xr+40,ym+12,5);
    const q=st.u/G.E;if(q>0.02){sans('+',xr+16,ym-38,26,INK,q);sans('−',xr+16,ym+40,26,INK,q);}
    math('C',xr+52,ym+16,48,INK,'left');
    arrow(xr-62,ym+62,xr-62,ym-6,2.6,'#2F6DB5',16);math('u_C',xr-76,ym+48,40,'#2F6DB5','right');
    // P: a push button across C (open: a bar over a gap)
    line(xp,yt,xp,ym-22);line(xp,ym+22,xp,yb);c.save();c.fillStyle=INK;c.beginPath();c.arc(xp,ym-22,5.5,0,7);c.arc(xp,ym+22,5.5,0,7);c.fill();c.restore();
    line(xp+20,ym-30,xp+20,ym+30,3.6);line(xp+20,ym,xp+44,ym,2.6);
    math('P',xp+38,ym+74,44,INK,'center');
    // M reads u_C (thin leads) and powers the lamp
    c.save();c.setLineDash([7,6]);line(xp,yt,865,yt,2,SUB);line(865,yt,865,ym-34,2,SUB);line(xp,yb,865,yb,2,SUB);line(865,yb,865,ym+34,2,SUB);c.restore();
    c.save();c.fillStyle=PAPER;c.strokeStyle=INK;c.lineWidth=3;c.beginPath();c.roundRect(830,ym-34,70,68,8);c.fill();c.stroke();c.restore();math('M',865,ym+15,40);
    line(900,ym,947,ym,2.6);
    if(on){c.save();c.fillStyle='rgba(255,205,40,0.55)';c.beginPath();c.arc(975,ym,44,0,7);c.fill();c.restore();
      for(let i=0;i<8;i++){const t=i*Math.PI/4;line(975+38*Math.cos(t),ym+38*Math.sin(t),975+50*Math.cos(t),ym+50*Math.sin(t),2.4,'#D99A00');}}
    c.save();c.fillStyle=on?'#FFD84A':PAPER;c.strokeStyle=INK;c.lineWidth=3.2;c.beginPath();c.arc(975,ym,28,0,7);c.fill();c.stroke();c.restore();
    line(975-20,ym-20,975+20,ym+20,3);line(975-20,ym+20,975+20,ym-20,3);
    // the graph u_C(t): E and U marked (no time scale), the curve traced live, a dot on it
    const {ox,oy,gw,gh}=G,X=x=>ox+gw*x/G.span,Y=u=>oy-gh*u/G.E,x0=-Math.log(1-G.U/G.E);
    arrow(ox,oy,ox+gw+40,oy,2.6);arrow(ox,oy,ox,oy-gh-70,2.6);math('t',ox+gw+34,oy+44,42);math('u_C',ox-14,oy-gh-56,40,INK,'right');math('0',ox-14,oy+36,36,INK,'right');
    line(ox,Y(G.E),ox+gw,Y(G.E),2,SUB,[10,8]);math('E',ox-16,Y(G.E)+14,40,INK,'right');
    line(ox,Y(G.U),ox+gw,Y(G.U),2,'#C0392B',[10,8]);math('U',ox-16,Y(G.U)+14,40,'#C0392B','right');
    c.save();c.strokeStyle=INK;c.lineWidth=3.4;c.lineJoin='round';c.beginPath();for(let i=0;i<=120;i++){const x=st.x*i/120;const px=X(x),py=Y(G.E*(1-Math.exp(-x)));i?c.lineTo(px,py):c.moveTo(px,py);}c.stroke();
    c.fillStyle='#2F6DB5';c.beginPath();c.arc(X(st.x),Y(st.u),9,0,7);c.fill();c.restore();
    // asked: t0, the lamp's time on (from 0 to the crossing with U), violet under the time axis
    VEC.length=0;{const xa=X(x0),yv=oy+40;line(ox,yv,xa,yv,3.2,'#7A4FD0');line(ox,yv-12,ox,yv+12,3.2,'#7A4FD0');line(xa,yv-12,xa,yv+12,3.2,'#7A4FD0');
      c.save();c.setLineDash([6,6]);line(xa,Y(G.U),xa,oy,1.8,'#7A4FD0');c.restore();math('t_0 = ?',xa+22,yv+14,40,'#7A4FD0','left');
      VEC.push({name:'t0',dx:1,dy:0});}}
};

// a basketball free throw (Bac 2024 Métropole J2, Exo 1): the ball leaves the hand at M (height Hm) with v0 at alpha
// and flies on its parabola to the rim's centre C (height Ha, L further); only mg acts (no air). Side view, metres
// scaled to px; one cycle = the flight from M to C (k = 0 -> 1, x linear in time like the real motion).
SYS.free_throw={
  geom(cfg){const s=cfg.px_per_m??140,x0=cfg.x0??150,yg=cfg.ground_y??1310,Hm=cfg.Hm??2.30,Ha=cfg.Ha??3.05,L=cfg.L??4.6,al=(cfg.alpha_deg??49.5)*Math.PI/180,g=cfg.g??9.8;
    const v0=Math.sqrt(g*L*L/(2*Math.cos(al)**2*(L*Math.tan(al)+Hm-Ha)));
    return {s,x0,yg,Hm,Ha,L,al,g,v0,P:(x,y)=>[x0+s*x,yg-s*y],R:cfg.ball_r??22};},
  state(cfg,k){const G=this.geom(cfg),T=G.L/(G.v0*Math.cos(G.al)),t=T*k,x=G.v0*Math.cos(G.al)*t,y=G.Hm+G.v0*Math.sin(G.al)*t-0.5*G.g*t*t;return {G,k,x,y,C:G.P(x,y)};},
  bodies(st){return {B:st.C};},
  draw(cfg,st){const G=st.G,P=G.P,M=P(0,G.Hm),C=P(G.L,G.Ha),r=0.225*G.s;
    hatch(G.x0-110,C[0]+0.375*G.s+24,G.yg,true);
    // the hoop: rim (side view: a segment 0.45 m wide), net, backboard and its pole
    const xb=C[0]+0.375*G.s;line(xb,P(0,3.95)[1],xb,P(0,2.90)[1],7);line(xb+22,P(0,2.95)[1],xb+22,G.yg,6,SUB);line(xb,P(0,3.0)[1],xb+22,P(0,3.0)[1],4,SUB);
    line(C[0]+r,C[1],xb,C[1],3.2,'#C8551E');
    c.save();c.strokeStyle='#8a8f96';c.lineWidth=1.8;for(let i=0;i<=4;i++){const xa=C[0]-r+i*2*r/4,xb2=C[0]-r*0.6+i*1.2*r/4;c.beginPath();c.moveTo(xa,C[1]);c.lineTo(xb2,C[1]+0.42*G.s);c.stroke();}
    c.beginPath();c.moveTo(C[0]-r*0.6,C[1]+0.42*G.s);c.lineTo(C[0]+r*0.6,C[1]+0.42*G.s);c.stroke();c.restore();
    line(C[0]-r,C[1],C[0]+r,C[1],5,'#C8551E');
    c.save();c.fillStyle=INK;c.beginPath();c.arc(C[0],C[1],5,0,7);c.fill();c.restore();math('C',C[0]-6,C[1]-30,44,INK,'right');
    // M (the hand releases the ball here): a tick, the launch height as a dimension on the left
    c.save();c.fillStyle=INK;c.beginPath();c.arc(M[0],M[1],5,0,7);c.fill();c.restore();math('M',M[0]-30,M[1]+14,44,INK,'right');
    line(M[0]-74,M[1],M[0]-74,G.yg,2,SUB,[8,7]);arrow(M[0]-74,G.yg-60,M[0]-74,M[1]+4,2.2,SUB,14);math('H_m',M[0]-62,(M[1]+G.yg)/2+14,38,SUB,'left');
    // the path so far (dashed) and the ball with its weight
    c.save();c.strokeStyle='rgba(22,24,28,0.45)';c.lineWidth=2.4;c.setLineDash([9,8]);c.beginPath();
    for(let i=0;i<=60;i++){const T=G.L/(G.v0*Math.cos(G.al))*st.k*i/60,x=G.v0*Math.cos(G.al)*T,y=G.Hm+G.v0*Math.sin(G.al)*T-0.5*G.g*T*T,p=P(x,y);i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]);}c.stroke();c.restore();
    const B=st.C;c.save();c.fillStyle='#E07A2E';c.strokeStyle=INK;c.lineWidth=2.6;c.beginPath();c.arc(B[0],B[1],G.R,0,7);c.fill();c.stroke();
    c.lineWidth=1.6;c.beginPath();c.moveTo(B[0]-G.R,B[1]);c.lineTo(B[0]+G.R,B[1]);c.moveTo(B[0],B[1]-G.R);c.lineTo(B[0],B[1]+G.R);c.stroke();c.restore();
    arrow(B[0],B[1],B[0],B[1]+84,3,'#2E8B57',18);math('mg',B[0]+14,B[1]+80,38,'#2E8B57','left');
    // asked: v0 at M (violet), its angle alpha with the horizontal
    VEC.length=0;{const l=130,e=[M[0]+l*Math.cos(G.al),M[1]-l*Math.sin(G.al)];line(M[0],M[1],M[0]+110,M[1],1.8,SUB,[6,6]);
      c.save();c.strokeStyle=INK;c.lineWidth=2.2;c.beginPath();c.arc(M[0],M[1],62,-G.al,0);c.stroke();c.restore();math('α',M[0]+84,M[1]-16,40);
      vec('v_0',M[0],M[1],e[0],e[1]);math('v_0 = ?',e[0]+28,e[1]-26,42,'#7A4FD0','right');}}
};

// a ball resting in a V-groove cut in a block (two smooth walls at alpha to the horizontal): three forces, mg and the
// two wall reactions, each normal to its wall, all through the ball's centre O. One cycle: the ball drops into the V,
// bounces a little and settles (k 0 -> 1); the reactions appear once it touches.
SYS.v_groove={
  // walls: left at alpha, right at beta (to the horizontal); the ball's centre sits on the bisector of the V, r from both
  geom(cfg){const al=(cfg.alpha_deg??60)*Math.PI/180,be=(cfg.beta_deg??cfg.alpha_deg??60)*Math.PI/180,r=cfg.ball_r??100,cx=cfg.cx_v??540,yt=cfg.top_y??960,nd=cfg.notch_depth;
    const vy=yt+nd,uL=[-Math.cos(al),-Math.sin(al)],uR=[Math.cos(be),-Math.sin(be)],bx=uL[0]+uR[0],by=uL[1]+uR[1],bl=Math.hypot(bx,by),half=(Math.PI-al-be)/2,d=r/Math.sin(half);
    const O=[cx+d*bx/bl,vy+d*by/bl],mg=cfg.m*cfg.g,R1=mg*Math.sin(be)/Math.sin(al+be),R2=mg*Math.sin(al)/Math.sin(al+be);
    const n1=[Math.sin(al),-Math.cos(al)],n2=[-Math.sin(be),-Math.cos(be)];
    return {al,be,r,cx,yt,vy,O,wl:nd/Math.tan(al),wr:nd/Math.tan(be),bx0:cfg.block_x0,bx1:cfg.block_x1,bh:cfg.block_h??330,mgN:mg,ppn:cfg.px_per_N??5,R1,R2,n1,n2,
      A:[O[0]-r*n1[0],O[1]-r*n1[1]],B:[O[0]-r*n2[0],O[1]-r*n2[1]]};},
  state(cfg,k){const G=this.geom(cfg);let y;const y0=G.O[1]-200;
    if(k<0.42){const u=k/0.42;y=y0+(G.O[1]-y0)*u*u;}else{const u=(k-0.42)/0.38;y=u<1?G.O[1]-34*Math.abs(Math.sin(Math.PI*u*1.5))*Math.exp(-3.2*u):G.O[1];}
    return {G,k,c:[G.O[0],y],rest:k>=0.8};},
  bodies(st){return {B:st.c};},
  draw(cfg,st){const G=st.G,{cx,yt,vy,wl,wr,bh,al,be}=G,x0=G.bx0,x1=G.bx1;
    hatch(x0-50,x1+50,yt+bh,true);
    // the block with its V notch: a section view (light fill + 45° hatching), the notch faces drawn thicker
    const outline=()=>{c.beginPath();c.moveTo(x0,yt+bh);c.lineTo(x0,yt);c.lineTo(cx-wl,yt);c.lineTo(cx,vy);c.lineTo(cx+wr,yt);c.lineTo(x1,yt);c.lineTo(x1,yt+bh);c.closePath();};
    c.save();outline();c.fillStyle='#EFECE4';c.fill();c.clip();c.strokeStyle='rgba(22,24,28,0.16)';c.lineWidth=1.6;
    for(let k=-bh;k<x1-x0+bh;k+=18){c.beginPath();c.moveTo(x0+k,yt+bh);c.lineTo(x0+k+bh,yt);c.stroke();}c.restore();
    c.save();outline();c.strokeStyle=INK;c.lineWidth=LW;c.lineJoin='round';c.stroke();c.restore();
    line(cx-wl,yt,cx,vy,LW+1.2);line(cx,vy,cx+wr,yt,LW+1.2);
    // the two angles at the vertex, between the horizontal (dashed) and each wall: alpha (left), beta (right), drawn in the section
    line(cx-120,vy,cx+130,vy,1.6,SUB,[6,6]);c.save();c.strokeStyle=INK;c.lineWidth=2;c.beginPath();c.arc(cx,vy,48,Math.PI,Math.PI+al);c.stroke();
    c.beginPath();c.arc(cx,vy,62,2*Math.PI-be,2*Math.PI);c.stroke();c.restore();
    math('α',cx+74*Math.cos(Math.PI+al/2),vy+74*Math.sin(Math.PI+al/2)+12,36,INK,'center');math('β',cx+88*Math.cos(-be/2),vy+88*Math.sin(-be/2)+12,36,INK,'center');
    // the ball: shaded sphere, its centre O
    const B=st.c,r=G.r,dy=B[1]-G.O[1];c.save();const gr=c.createRadialGradient(B[0]-r*0.35,B[1]-r*0.4,r*0.08,B[0],B[1],r);
    gr.addColorStop(0,'#FFFFFF');gr.addColorStop(0.45,'#D6DCE6');gr.addColorStop(1,'#9AA6B8');c.fillStyle=gr;c.beginPath();c.arc(B[0],B[1],r,0,7);c.fill();
    c.strokeStyle=INK;c.lineWidth=LW;c.stroke();c.fillStyle=INK;c.beginPath();c.arc(B[0],B[1],5,0,7);c.fill();c.restore();math('O',B[0]+12,B[1]-12,36,INK,'left');
    // weight at O; each reaction at its contact point (A left wall, B right wall), normal to the wall, its line through O
    const L=G.mgN*G.ppn;arrow(B[0],B[1],B[0],B[1]+L,3.4,'#237A4B',20);math('mg',B[0]-12,B[1]+L-8,38,'#237A4B','right');
    VEC.length=0;const a=sm(0.8,0.92,st.k);
    if(a>0){c.save();c.globalAlpha=a;const A=[G.A[0],G.A[1]+dy],Bp=[G.B[0],G.B[1]+dy];
      for(const [P,n,sg] of [[A,G.n1,1],[Bp,G.n2,-1]]){const t=[-n[1]*sg,n[0]*sg],q=14;c.save();c.strokeStyle=SUB;c.lineWidth=1.6;c.beginPath();
        c.moveTo(P[0]+t[0]*q,P[1]+t[1]*q);c.lineTo(P[0]+t[0]*q+n[0]*q,P[1]+t[1]*q+n[1]*q);c.lineTo(P[0]+n[0]*q,P[1]+n[1]*q);c.stroke();c.restore();}
      vec('R_1',A[0],A[1],A[0]+G.n1[0]*G.R1*G.ppn,A[1]+G.n1[1]*G.R1*G.ppn);vec('R_2',Bp[0],Bp[1],Bp[0]+G.n2[0]*G.R2*G.ppn,Bp[1]+G.n2[1]*G.R2*G.ppn);
      c.save();c.fillStyle=INK;c.beginPath();c.arc(A[0],A[1],5,0,7);c.arc(Bp[0],Bp[1],5,0,7);c.fill();c.restore();
      math('A',A[0]-14,A[1]+30,34,INK,'right');math('B',Bp[0]+12,Bp[1]+32,34,INK,'left');
      math('R_1 = ?',cx-wl-24,yt-22,40,'#7A4FD0','right');math('R_2 = ?',cx+wr+24,yt-22,40,'#7A4FD0','left');c.restore();}}
};

// a Van de Graaff accelerator (Bac 2023 Polynésie J2 Exo 3). Left: the real machine (high-voltage dome at +3.0 MV,
// insulating column with the accelerating tube, grounded base at 0 V, beam onto a painting to analyse). Right: a zoom
// "inside the tube" = the exam's model, a stack of plane capacitors (plates 1, 2, 3 ... 69, 70, field E, proton from O).
// The proton moves in both views at once: uniform acceleration, n = 69 (t/T)^2 capacitors crossed; in the machine its
// height is the true one (z proportional to n), in the zoom the 66 middle capacitors are cut.
SYS.vdg={
  geom(cfg){const M={x:250,dome:[250,772,82],col:[196,304,862,1198],base:[156,344,1198,1234],paint:[204,296,1296,1364]};
    const Z={x0:478,x1:902,y0:720,y1:1296,X:690,hw:150,ys:[842,922,1002,1128,1208],src:796,exit:1290};return {M,Z,N:cfg.n_caps??69};},
  yZ(G,n){const ys=G.Z.ys,N=G.N;if(n<=2)return ys[0]+(ys[2]-ys[0])*n/2;if(n<=N-1)return ys[2]+(ys[3]-ys[2])*(n-2)/(N-3);if(n<=N)return ys[3]+(ys[4]-ys[3])*(n-N+1);return ys[4]+(G.Z.exit-12-ys[4])*Math.min(1,n-N);},
  yM(G,n){const [x0,x1,a,b]=G.M.col;if(n<=G.N)return a+(b-a)*n/G.N;return b+(1290-b)*Math.min(1,n-G.N);},
  state(cfg,k){const G=this.geom(cfg),kk=0.86,n=k<kk?G.N*(k/kk)**2:G.N+(k-kk)/(1-kk);return {G,k,n};},
  bodies(st){return {p:[st.G.Z.X,this.yZ(st.G,st.n)]};},
  draw(cfg,st){const {M,Z}=st.G,n=st.n;
    // ---- the machine
    {const [x0,x1,a,b]=M.col;c.save();c.fillStyle='#ECE6D6';c.strokeStyle=INK;c.lineWidth=3;c.fillRect(x0,a,x1-x0,b-a);
     for(let y=a+12;y<b;y+=13){c.strokeStyle='rgba(22,24,28,0.28)';c.lineWidth=1.6;c.beginPath();c.moveTo(x0+3,y);c.lineTo(x1-3,y);c.stroke();}
     c.fillStyle='#F7F8FA';c.fillRect(M.x-13,a,26,b-a);c.strokeStyle=INK;c.lineWidth=2;c.strokeRect(M.x-13,a,26,b-a);
     for(let y=a+12;y<b;y+=13){c.strokeStyle='rgba(22,24,28,0.55)';c.lineWidth=1.4;c.beginPath();c.moveTo(M.x-13,y);c.lineTo(M.x+13,y);c.stroke();}
     c.lineWidth=3;c.strokeRect(x0,a,x1-x0,b-a);c.restore();}
    {const [bx0,bx1,a,b]=M.base;c.save();c.fillStyle='#5B636C';c.fillRect(bx0,a,bx1-bx0,b-a);c.restore();sans('0 V',bx1+14,(a+b)/2,28,INK,1,'left');}
    {const [x,y,r]=M.dome;c.save();const g=c.createRadialGradient(x-r*0.35,y-r*0.4,r*0.1,x,y,r);g.addColorStop(0,'#FFFFFF');g.addColorStop(0.55,'#C9CED4');g.addColorStop(1,'#8C949D');
     c.fillStyle=g;c.strokeStyle=INK;c.lineWidth=3;c.beginPath();c.arc(x,y,r,0,7);c.fill();c.stroke();c.restore();sans('+3.0 MV',x,y+8,30,INK);}
    // beam (dashed red) from the dome to the painting
    line(M.x,M.dome[1]+M.dome[2],M.x,M.paint[2]-4,2,'#D2453A',[5,7]);
    {const [x0,x1,a,b]=M.paint;c.save();c.fillStyle='#B8862E';c.fillRect(x0,a,x1-x0,b-a);c.fillStyle='#BFD7E6';c.fillRect(x0+9,a+9,x1-x0-18,b-a-18);
     c.fillStyle='#6E9A55';c.beginPath();c.moveTo(x0+9,b-9);c.lineTo(x0+34,a+30);c.lineTo(x0+52,b-24);c.lineTo(x0+66,a+26);c.lineTo(x1-9,b-9);c.closePath();c.fill();
     c.fillStyle='#F6DC92';c.beginPath();c.arc(x1-24,a+22,6,0,7);c.fill();c.restore();sans('painting',x1+12,(a+b)/2,24,SUB,1,'left');}
    // the proton in the machine (true height)
    c.save();c.fillStyle='#D2453A';c.strokeStyle=INK;c.lineWidth=1.8;c.beginPath();c.arc(M.x,this.yM(st.G,n),8,0,7);c.fill();c.stroke();c.restore();
    // ---- the zoom: frame + lines from the tube
    c.save();c.strokeStyle=SUB;c.lineWidth=1.6;c.setLineDash([6,6]);c.strokeRect(M.x-17,M.col[2]-4,34,M.col[3]-M.col[2]+8);
    c.beginPath();c.moveTo(M.x+17,M.col[2]-4);c.lineTo(Z.x0,Z.y0);c.moveTo(M.x+17,M.col[3]+4);c.lineTo(Z.x0,Z.y1);c.stroke();c.restore();
    c.save();c.fillStyle='#FFFFFF';c.strokeStyle=INK;c.lineWidth=2.6;c.beginPath();c.roundRect(Z.x0,Z.y0,Z.x1-Z.x0,Z.y1-Z.y0,18);c.fill();c.stroke();c.restore();
    sans('inside the tube: 69 capacitors',(Z.x0+Z.x1)/2,Z.y0+30,24,SUB);
    const {X,hw,ys}=Z,hole=14;
    c.save();c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=2.6;c.fillRect(X-50,Z.src-18,100,36);c.strokeRect(X-50,Z.src-18,100,36);c.restore();sans('source',X,Z.src,20,INK);
    ys.forEach((y,i)=>{line(X-hw,y,X-hole,y,LW+1.2);line(X+hole,y,X+hw,y,LW+1.2);sans(['1','2','3','69','70'][i],X-hw-16,y,22,SUB,1,'right');});
    line(X,ys[2]+20,X,ys[3]-20,2,SUB,[3,10]);for(const dx of [-100,100])for(let j=0;j<3;j++){c.save();c.fillStyle=SUB;c.beginPath();c.arc(X+dx,ys[2]+38+j*26,4,0,7);c.fill();c.restore();}
    for(const [a,b] of [[ys[0],ys[1]],[ys[3],ys[4]]])for(const dx of [-100,100])arrow(X+dx,a+12,X+dx,b-10,2.4,INK,14);
    {const ex=X+hw+8,ey=(ys[0]+ys[1])/2+14;const w=mwidth('E',38);math('E',ex,ey,38,INK,'left');arrow(ex,ey-32,ex+2+w,ey-32,2,INK,10);}
    for(let j=1;j<12;j++){const kj=j/12;if(kj>=st.k)break;const sj=this.state(cfg,kj);c.save();c.globalAlpha=0.22;c.fillStyle='#C0392B';c.beginPath();c.arc(X,this.yZ(st.G,sj.n),8,0,7);c.fill();c.restore();}
    const yz=this.yZ(st.G,n);c.save();c.fillStyle='#D2453A';c.strokeStyle=INK;c.lineWidth=2.2;c.beginPath();c.arc(X,yz,14,0,7);c.fill();c.stroke();c.restore();sans('+',X,yz+1,22,'#fff');
    if(n>2.3&&n<st.G.N-0.5)sans(Math.ceil(n)+'/69',X+22,yz,22,SUB,1,'left');
    VEC.length=0;
    arrow(X-34,ys[1]+8,X-34,ys[1]+56,2.8,'#7A4FD0',15);math('v_1',X-48,ys[1]+46,36,'#7A4FD0','right');
    vec('v',X+34,ys[4]+14,X+34,ys[4]+74);math('v = ?',X+52,ys[4]+56,40,'#7A4FD0','left');}
};

// a goalkeeper's clearance (Bac 2022 Sept. Métropole, Exercise A, football): ball kicked from the edge of his box at
// v0 = 23 m/s, alpha = 22 deg. Two views with the same pitch: side view at true scale (zoom on 12..61 m) and the whole
// pitch seen from above (90 m x 45 m, goal 73.5 m from the kick). In the exercise only the start of the flight plays
// (the landing point is the question), then it loops.
SYS.kick={
  geom(cfg){const v0=cfg.v0??23,al=(cfg.alpha_deg??22)*Math.PI/180,g=cfg.g??9.81,dK=16.5,S=cfg.side_px_per_m??20,d0=13,yg=840,X0=90,ts=9,TX=90,TY0=960,TW=45;
    return {v0,al,g,dK,S,d0,yg,X0,ts,TX,TY0,TW,Ps:(d,h)=>[X0+S*(d-d0),yg-S*h],Pt:(d)=>[TX+ts*d,TY0+ts*TW/2],T:2*v0*Math.sin(al)/g};},
  // cfg.kick: a goalkeeper runs up and strikes the ball (k 0 .. kick_frac), then the flight; cam() starts close on the
  // strike and pulls back to the whole figure while the ball flies (figure.html follows sys.cam when it exists)
  state(cfg,k){const G=this.geom(cfg),f=cfg.flight_frac??0.32,kk=cfg.kick?(cfg.kick_frac??0.3):0,k0=0.8*kk,u=clamp((k-k0)/(0.7-k0),0,1),t=G.T*f*u,x=G.v0*Math.cos(G.al)*t,y=G.v0*Math.sin(G.al)*t-0.5*G.g*t*t;
    return {G,k,t,x,y,kp:kk?clamp(k/kk,0,1.6):2,fade:k>0.82?clamp(1-(k-0.82)/0.18,0,1):1};},
  cam(cfg,st){if(!cfg.kick)return null;const kk=cfg.kick_frac??0.3,e=sm(kk*0.85,kk+0.22,st.k),z0=cfg.kick_zoom??3.0,c0=cfg.kick_cam??[250,650];
    return {z:z0+(1-z0)*e,cx:c0[0]+((cfg.cx||540)-c0[0])*e,cy:c0[1]+(640-c0[1])*e};},
  // the goalkeeper, side view, facing the pitch: a jointed figure (hips, knees, ankles, shoulders, elbows), drawn at a
  // readable size (the ball is drawn larger than true scale too). p: 0..1 the strike (run-up, plant, backswing, contact
  // at 0.8, follow-through), > 1 settles back. Foot at contact = the ball.
  keeper(G,p){const R=13,K=G.Ps(G.dK,0),bx=K[0],gy=G.yg,L1=23,L2=23,deg=Math.PI/180;
    const lerp=(a,b,u)=>a+(b-a)*u,kf=(ks,u)=>{for(let i=1;i<ks.length;i++)if(u<=ks[i][0]){const q=(u-ks[i-1][0])/(ks[i][0]-ks[i-1][0]),e=q*q*(3-2*q);return ks[i-1][1].map((v,j)=>lerp(v,ks[i][1][j],e));}return ks[ks.length-1][1];};
    // pose = [hipX offset from the ball, kick thigh, kick knee, plant thigh, plant knee, torso lean, arm front, arm back] (degrees, + = forward)
    const run=u=>{const ph=u*2*Math.PI*2;return [lerp(-72,-40,u),32*Math.sin(ph),-45-25*Math.max(0,Math.sin(ph+1.2)),-32*Math.sin(ph),-45-25*Math.max(0,-Math.sin(ph+1.2)),12,-35*Math.sin(ph),35*Math.sin(ph)];};
    let P;if(p<0.5)P=run(p/0.5);
    else P=kf([[0.5,run(1)],[0.62,[-30,-48,-95,4,-10,8,-30,40]],[0.74,[-26,-58,-110,6,-12,4,-40,55]],[0.8,[-24,20,-18,6,-10,-4,-50,60]],[0.92,[-22,62,-5,4,-8,-14,-55,70]],[1.25,[-20,8,-8,2,-6,0,-15,15]],[1.6,[-20,6,-10,-2,-8,0,-10,10]]],p);
    const hx=bx+P[0],hy=gy-L1-L2-4+(p<0.5?2*Math.abs(Math.sin(p/0.5*2*Math.PI*2)):0),lean=P[5]*deg;
    const leg=(th,kn)=>{const a=th*deg,b=(th+kn)*deg,k=[hx+L1*Math.sin(a),hy+L1*Math.cos(a)],f=[k[0]+L2*Math.sin(b),k[1]+L2*Math.cos(b)];return {k,f,b};};
    const kick=leg(P[1],P[2]),plant=leg(P[3],P[4]),T=30,sh=[hx+T*Math.sin(lean),hy-T*Math.cos(lean)],hd=[sh[0]+9*Math.sin(lean),sh[1]-13];
    const arm=(an)=>{const a=an*deg,e=[sh[0]+14*Math.sin(a),sh[1]+14*Math.cos(a)],w=[e[0]+13*Math.sin(a+0.6),e[1]+13*Math.cos(a+0.6)];return {e,w};};
    const A1=arm(P[6]),A2=arm(P[7]);
    // drawn with volumes: tapered limbs (capsules), a shaped torso, shorts, socks with a band, boots with studs, big gloves,
    // a profile head (ear, nose, hair). Far limbs one shade darker.
    const SKIN='#8A5536',SKIN2='#6E4229',KIT='#F2A01F',KIT2='#C77F12',KITL='#FFC65A',SHO='#23272e',SHO2='#14171c',SOCK='#F2A01F',SOCK2='#C77F12',BOOT='#15171b',GLOVE='#F4F6F2',GLOVE2='#2FA36B',OUTL='#15181e';
    const cap=(a,b,w1,w2,col)=>{const dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,nx=-dy/L,ny=dx/L;c.save();c.fillStyle=col;c.strokeStyle=OUTL;c.lineWidth=1.3;
      c.beginPath();c.moveTo(a[0]+nx*w1/2,a[1]+ny*w1/2);c.lineTo(b[0]+nx*w2/2,b[1]+ny*w2/2);c.arc(b[0],b[1],w2/2,Math.atan2(ny,nx),Math.atan2(ny,nx)+Math.PI,true);
      c.lineTo(a[0]-nx*w1/2,a[1]-ny*w1/2);c.arc(a[0],a[1],w1/2,Math.atan2(-ny,-nx),Math.atan2(-ny,-nx)+Math.PI,true);c.closePath();c.fill();c.stroke();c.restore();};
    const mid=(a,b,u)=>[a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u];
    const bootD=(L,far)=>{const f=L.f,a=L.b+Math.PI/2,dx=Math.sin(L.b+Math.PI/2),dy=Math.cos(L.b+Math.PI/2);c.save();c.translate(f[0],f[1]);c.rotate(-L.b);
      c.fillStyle=far?'#0c0d10':BOOT;c.strokeStyle=OUTL;c.lineWidth=1.2;c.beginPath();c.moveTo(-4,-3);c.quadraticCurveTo(-5,4,-3,5);c.lineTo(10,5);c.quadraticCurveTo(13,4,12,1);c.quadraticCurveTo(8,-3,3,-4);c.closePath();c.fill();c.stroke();
      c.fillStyle='#e9e9e4';for(const sx of [-2,3,8])c.fillRect(sx,5,2,2);c.restore();};
    const legD=(L,far)=>{const kn=L.k,an=L.f;cap([hx,hy],kn,13,10,far?SKIN2:SKIN);cap(mid(kn,an,0.12),an,9.6,7,far?SOCK2:SOCK);
      cap(mid(kn,an,0.2),mid(kn,an,0.26),9.6,9.4,far?'#8f5a0b':'#FFFFFF');               // the sock's band (thin)
      cap([hx,hy],mid([hx,hy],kn,0.5),15,13,far?SHO2:SHO);bootD(L,far);};
    const armD=(A,far)=>{cap(sh,A.e,9,8,far?KIT2:KIT);cap(A.e,A.w,8,6.5,far?KIT2:KIT);
      c.save();c.fillStyle=GLOVE;c.strokeStyle=OUTL;c.lineWidth=1.3;c.beginPath();c.ellipse(A.w[0],A.w[1],6.2,5.4,0,0,7);c.fill();c.stroke();
      c.fillStyle=GLOVE2;c.beginPath();c.ellipse(A.w[0],A.w[1],6.2,2,0,0,7);c.fill();c.restore();};
    c.save();c.fillStyle='rgba(22,24,28,0.18)';c.beginPath();c.ellipse(hx,gy+2,26,4,0,0,7);c.fill();c.restore();
    legD(plant,true);armD(A2,true);
    // torso: a shirt shape from the hips to the shoulders, collar and number
    {const ux=Math.sin(lean),uy=-Math.cos(lean),nx=-uy,ny=ux,hw=8,cw=10.5,b0=[hx-ux*2,hy-uy*2],t0=[sh[0]+ux*2,sh[1]+uy*2];
     c.save();c.fillStyle=KIT;c.strokeStyle=OUTL;c.lineWidth=1.4;c.beginPath();c.moveTo(b0[0]+nx*hw,b0[1]+ny*hw);c.quadraticCurveTo(hx+ux*16+nx*(cw+2),hy+uy*16+ny*(cw+2),t0[0]+nx*cw,t0[1]+ny*cw);
     c.quadraticCurveTo(t0[0]+ux*4,t0[1]+uy*4,t0[0]-nx*cw,t0[1]-ny*cw);c.quadraticCurveTo(hx+ux*16-nx*(cw+1),hy+uy*16-ny*(cw+1),b0[0]-nx*hw,b0[1]-ny*hw);c.closePath();c.fill();c.stroke();
     c.strokeStyle=KITL;c.lineWidth=2;c.beginPath();c.moveTo(t0[0]+nx*4,t0[1]+ny*4);c.lineTo(b0[0]+nx*4,b0[1]+ny*4);c.stroke();
     c.translate(hx+ux*16,hy+uy*16);c.rotate(lean);c.font='700 11px P, DJ';c.textAlign='center';c.textBaseline='middle';c.fillStyle='#ffffff';c.strokeStyle=KIT2;c.lineWidth=2;c.strokeText('1',-3,0);c.fillText('1',-3,0);c.restore();}
    cap([hx,hy+1],[hx+2*Math.sin(lean),hy-5],18,17,SHO);                                   // waist of the shorts
    // neck and head in profile (facing +x): ear, nose, hair
    cap(sh,[hd[0]-1,hd[1]+5],6,6,SKIN);
    c.save();c.translate(hd[0],hd[1]);c.rotate(lean*0.6);c.fillStyle=SKIN;c.strokeStyle=OUTL;c.lineWidth=1.3;c.beginPath();c.ellipse(0,0,8,8.6,0,0,7);c.fill();c.stroke();
    c.beginPath();c.moveTo(7.5,-1);c.lineTo(10,2.5);c.lineTo(7.4,3.4);c.fill();
    c.fillStyle='#1a120d';c.beginPath();c.ellipse(-1.5,-4,8.6,5.6,-0.15,Math.PI*0.95,Math.PI*2.05);c.fill();
    c.fillStyle=SKIN2;c.beginPath();c.ellipse(-2,0.5,1.8,2.6,0,0,7);c.fill();c.fillStyle='#1a120d';c.beginPath();c.arc(4.2,-0.8,1,0,7);c.fill();c.restore();
    legD(kick,false);armD(A1,false);
    return {foot:kick.f};},
  bodies(st){const G=st.G;return {B:G.Ps(G.dK+st.x,st.y)};},
  ball(x,y,r,a=1){c.save();c.globalAlpha=a;c.fillStyle='#FFFFFF';c.strokeStyle=INK;c.lineWidth=2.2;c.beginPath();c.arc(x,y,r,0,7);c.fill();c.stroke();
    c.fillStyle=INK;c.beginPath();for(let i=0;i<5;i++){const q=-Math.PI/2+i*2*Math.PI/5;c.lineTo(x+r*0.42*Math.cos(q),y+r*0.42*Math.sin(q));}c.closePath();c.fill();c.restore();},
  draw(cfg,st){const G=st.G,{Ps,Pt,ts,TX,TY0,TW}=G;
    // ---- side view (true scale, 12 m .. 61 m)
    const g0=Ps(G.d0,0),g1=Ps(G.d0+45,0);
    c.save();c.fillStyle='#6FAE58';c.fillRect(g0[0],G.yg,g1[0]-g0[0],12);c.restore();line(g0[0],G.yg,g1[0],G.yg,2.6);
    sans('SIDE VIEW (true scale) · distances from the kick',g0[0],676,22,SUB,cfg.kick?sm((cfg.kick_frac??0.3)*0.9,(cfg.kick_frac??0.3)+0.2,st.k):1,'left');
    for(const r of [0,10,20,30,40]){const x=Ps(G.dK+r,0)[0];line(x,G.yg+12,x,G.yg+22,2.4,INK);sans(r?r+' m':'0',x,G.yg+38,22,INK);}
    {const K=Ps(G.dK,0),r=13,B0=[K[0],K[1]-r];line(B0[0],B0[1],B0[0]+150,B0[1],1.6,SUB,[5,6]);
     c.save();c.strokeStyle=INK;c.lineWidth=2;c.beginPath();c.arc(B0[0],B0[1],84,-G.al,0);c.stroke();c.restore();math('α',B0[0]+96,B0[1]-12,34,INK,'left');
     VEC.length=0;vec('v_0',B0[0],B0[1],B0[0]+150*Math.cos(G.al),B0[1]-150*Math.sin(G.al));math('v_0',B0[0]+150*Math.cos(G.al)+8,B0[1]-150*Math.sin(G.al)-8,36,'#7A4FD0','left');}
    // the unknown d: an arrow "d = ?"; once the solution reveals it (ANSWER.d), the true range is drawn on both views
    // (dimension from the kick to the landing point, a cross where it lands), at the figure's own scale
    {const GB=cfg._base?this.geom(cfg._base):G,x0=Ps(G.dK,0)[0],yd=G.yg+70,R=ANSWER.d,a=R?clamp(R.a??1,0,1):0,D=GB.v0*GB.v0*Math.sin(2*GB.al)/GB.g,xl=Ps(G.dK+D,0)[0];   // the answer is the exercise's, even during a replay with other values
     if(a<1){c.save();c.globalAlpha=1-a;line(x0,yd-10,x0,yd+10,2.4,'#7A4FD0');arrow(x0,yd,x0+120,yd,2.6,'#7A4FD0',12);c.restore();sans('d = ?',x0+134,yd,28,'#7A4FD0',1-a,'left');}
     if(a>0){c.save();c.globalAlpha=a;const A='#6B3FC4',X='#C0392B';line(x0,yd-12,x0,yd+12,2.2,A);line(xl,yd-12,xl,yd+12,2.2,A);arrow((x0+xl)/2,yd,x0,yd,2.6,A,12);arrow((x0+xl)/2,yd,xl,yd,2.6,A,12);
       line(xl-9,G.yg-9,xl+9,G.yg+9,3,X);line(xl-9,G.yg+9,xl+9,G.yg-9,3,X);
       const cy=G.TY0+G.ts*G.TW/2,k0=Pt(G.dK)[0],kl=Pt(G.dK+D)[0],ym=cy+62;arrow((k0+kl)/2,ym,k0,ym,2.6,A,12);arrow((k0+kl)/2,ym,kl,ym,2.6,A,12);line(kl,cy-10,kl,ym+10,2,A);
       line(kl-9,cy-9,kl+9,cy+9,3,X);line(kl-9,cy+9,kl+9,cy-9,3,X);c.restore();
       ask('d','',(x0+xl)/2,yd,26);ask('d','',(k0+kl)/2,ym,24);}}
    // the ball in the side view (+ trail), kept inside the figure (a steep replay must not cross the header)
    c.save();c.beginPath();c.rect(-2000,690,g1[0]+2016,4000);c.clip();
    for(let j=1;j<8;j++){const kj=j/8*Math.min(st.k,0.7);const sj=this.state(cfg,kj);if(kj>=st.k)break;const p=Ps(G.dK+sj.x,sj.y);c.save();c.globalAlpha=0.2*st.fade;c.fillStyle=INK;c.beginPath();c.arc(p[0],p[1]-13,7,0,7);c.fill();c.restore();}
    {const p=Ps(G.dK+st.x,st.y);if(cfg.kick)this.keeper(G,st.kp);this.ball(p[0],p[1]-13,13,st.fade);}
    c.restore();
    // zoom lines from the side view to the top view's centre line
    {const a=Pt(G.d0),b=Pt(G.d0+45);c.save();c.strokeStyle=SUB;c.lineWidth=1.4;c.setLineDash([6,6]);c.beginPath();c.moveTo(g0[0],G.yg+12);c.lineTo(a[0],TY0);c.moveTo(g1[0],G.yg+12);c.lineTo(b[0],TY0);c.stroke();c.restore();}
    // ---- the pitch from above (90 m x 45 m)
    const W=90*ts,H=TW*ts,cy=TY0+H/2;
    c.save();for(let i=0;i<10;i++){c.fillStyle=i%2?'#6FAE58':'#78B762';c.fillRect(TX+i*W/10,TY0,W/10,H);}c.restore();
    const wl=(x0,y0,x1,y1)=>line(x0,y0,x1,y1,2.4,'#FFFFFF');
    c.save();c.strokeStyle='#FFFFFF';c.lineWidth=2.6;c.strokeRect(TX,TY0,W,H);c.beginPath();c.arc(TX+W/2,cy,9.15*ts,0,7);c.stroke();
    const pa=40.3*ts,ga=18.3*ts;c.strokeRect(TX,cy-pa/2,16.5*ts,pa);c.strokeRect(TX+W-16.5*ts,cy-pa/2,16.5*ts,pa);c.strokeRect(TX,cy-ga/2,5.5*ts,ga);c.strokeRect(TX+W-5.5*ts,cy-ga/2,5.5*ts,ga);c.restore();
    wl(TX+W/2,TY0,TX+W/2,TY0+H);
    for(const side of [0,1]){const gx=side?TX+W:TX-18,gw=7.32*ts;c.save();c.fillStyle='#F4F4F0';c.strokeStyle=INK;c.lineWidth=2;c.fillRect(gx,cy-gw/2,18,gw);c.strokeRect(gx,cy-gw/2,18,gw);c.restore();}
    sans('goal',TX+W+9,cy-7.32*ts/2-16,20,INK);
    
    // kick point and the distance to the goal
    {const K=Pt(G.dK),E=[TX+W,cy];const yd=TY0+H*0.30;line(K[0],yd,E[0]-4,yd,2.6,INK);arrow(K[0]+40,yd,K[0],yd,2.6,INK,12);arrow(E[0]-44,yd,E[0]-2,yd,2.6,INK,12);
     line(K[0],yd-12,K[0],yd+12,2.4);
     c.save();c.fillStyle='rgba(255,255,255,0.92)';c.beginPath();c.roundRect((K[0]+E[0])/2-118,yd-22,236,44,10);c.fill();c.restore();sans('goal: 73.5 m',(K[0]+E[0])/2,yd,28,INK);
     c.save();c.fillStyle='#D2453A';c.strokeStyle=INK;c.lineWidth=2;c.beginPath();c.arc(K[0],cy,9,0,7);c.fill();c.stroke();c.restore();
     c.save();c.fillStyle='rgba(255,255,255,0.92)';c.beginPath();c.roundRect(K[0]-50,cy+16,100,34,8);c.fill();c.restore();sans('kick',K[0],cy+33,22,INK);
     line(K[0]+14,cy,K[0]+150,cy,2.2,'#FFFFFF',[8,8]);arrow(K[0]+130,cy,K[0]+160,cy,2.2,'#FFFFFF',10);}
    // the ball's shadow on the pitch
    {const p=Pt(G.dK+st.x);c.save();c.globalAlpha=0.55*st.fade;c.fillStyle='#1d2b17';c.beginPath();c.ellipse(p[0],cy,7,4,0,0,7);c.fill();c.restore();}
    // cfg.show_landing (a replay with other values): where this kick lands, marked on the pitch with its distance
    if(cfg.show_landing&&st.k>=0.69){const p=Pt(G.dK+st.x),A='#C0392B';line(p[0]-9,cy-9,p[0]+9,cy+9,3,A);line(p[0]-9,cy+9,p[0]+9,cy-9,3,A);
      c.save();c.fillStyle='rgba(255,255,255,0.94)';c.beginPath();c.roundRect(p[0]-58,cy-62,116,40,9);c.fill();c.strokeStyle=A;c.lineWidth=2;c.stroke();c.restore();
      sans(Math.round(st.x)+' m',p[0],cy-42,26,A);}
  }
};

// a car's suspension (Bac S 2006 Asie, Exercise II): the car drives over a speed bump and bounces; its body is modelled
// by a mass m on a spring k (6.0e5 N/m) with a damper. The exam's curve (car A2) is y(t) = 10 e^(-t/0.32) cos(2 pi t/T),
// T = 0.325 s (2T = 0.65 s on the graph), drawn as the car bounces (slow motion x2). Scene, model and graph share y(t).
const CAR={T:0.325,tau:0.32,A:10,y(t,cfg){const T=(cfg&&cfg.T)||this.T,tau=(cfg&&cfg.tau)||this.tau;return t<0?0:this.A*Math.exp(-t/tau)*Math.cos(2*Math.PI*t/T);},   // cfg.T, cfg.tau: a replay with other values (e.g. twice the mass)
  geom(){return {RY:900,W1:200,W2:440,wr:30,px:2.6,MX:[680,840],MB:850,MG:930,GX0:150,GS:450,GY:1190,GC:12.5,tmax:1.6};},
  body(c,G,off,ink){const y=off;c.save();c.lineJoin='round';
    // suspension springs (wheel hub -> body)
    for(const wx of [G.W1,G.W2]){c.strokeStyle='#4A5058';c.lineWidth=2.4;c.beginPath();const y0=G.RY-G.wr,y1=846+y;for(let i=0;i<=8;i++){const yy=y0+(y1-y0)*i/8;c.lineTo(wx+(i%2?9:-9)*(i&&i<8?1:0),yy);}c.stroke();}
    c.fillStyle='#2F6DB5';c.strokeStyle=ink;c.lineWidth=3;c.beginPath();c.moveTo(150,846+y);c.lineTo(150,808+y);c.quadraticCurveTo(152,796+y,170,794+y);c.lineTo(226,792+y);c.lineTo(262,752+y);c.lineTo(392,752+y);c.lineTo(434,792+y);
    c.lineTo(476,796+y);c.quadraticCurveTo(492,800+y,492,816+y);c.lineTo(492,846+y);c.closePath();c.fill();c.stroke();
    c.fillStyle='#D5E6F3';c.beginPath();c.moveTo(240,790+y);c.lineTo(268,760+y);c.lineTo(322,760+y);c.lineTo(322,790+y);c.closePath();c.fill();c.stroke();
    c.beginPath();c.moveTo(334,790+y);c.lineTo(334,760+y);c.lineTo(388,760+y);c.lineTo(418,790+y);c.closePath();c.fill();c.stroke();
    c.fillStyle='#F2C14E';c.fillRect(478,806+y,12,10);c.restore();},
  wheels(c,G,ang,ink){for(const wx of [G.W1,G.W2]){c.save();c.fillStyle='#22262C';c.beginPath();c.arc(wx,G.RY-G.wr,G.wr,0,7);c.fill();c.fillStyle='#B9C0C8';c.beginPath();c.arc(wx,G.RY-G.wr,13,0,7);c.fill();
    c.strokeStyle='#5B636C';c.lineWidth=3;for(let i=0;i<3;i++){const a=ang+i*2.094;c.beginPath();c.moveTo(wx,G.RY-G.wr);c.lineTo(wx+12*Math.cos(a),G.RY-G.wr+12*Math.sin(a));c.stroke();}c.restore();}},
  model(c,G,off,ink){const [x0,x1]=G.MX,bt=G.MB+off,sx=x0+42,dx=x1-42;c.save();c.strokeStyle=ink;c.lineWidth=2.6;
    c.beginPath();const n=10;for(let i=0;i<=n;i++){const yy=G.MG+(bt-G.MG)*i/n;c.lineTo(sx+(i%2?14:-14)*(i&&i<n?1:0),yy);}c.stroke();
    const mid=(G.MG+bt)/2;c.strokeRect(dx-14,mid-4,28,G.MG-mid+4);c.beginPath();c.moveTo(dx,bt);c.lineTo(dx,mid+18);c.moveTo(dx-10,mid+18);c.lineTo(dx+10,mid+18);c.stroke();
    c.fillStyle='#E9EDF2';c.fillRect(x0,bt-70,x1-x0,70);c.strokeRect(x0,bt-70,x1-x0,70);c.restore();}
};
SYS.car={
  geom(cfg){return CAR.geom();},
  state(cfg,k){const G=this.geom(cfg),cyc=cfg.cycle??4.6,tc=k*cyc,hit=cfg.hit??0.9,tp=(tc-hit)/2;return {G,k,tc,tp,tr:Math.max(tp,0),yc:CAR.y(tp,cfg)};},
  bodies(st){return {M:[760,st.G.MB-35-st.yc*st.G.px]};},
  draw(cfg,st){const G=st.G,off=-st.yc*G.px;
    sans('THE CAR (slow motion ×2)',80,690,22,SUB,1,'left');sans('MODEL',G.MX[0],690,22,SUB,1,'left');
    // road, dashes scrolling, the speed bump passing under the front wheel at 'hit'
    line(80,G.RY,560,G.RY,3);const v=260,sh=(st.tc*v)%60;for(let x=80-sh;x<560;x+=60)if(x>80)line(x,G.RY+14,Math.min(x+28,560),G.RY+14,3,'#B9C0C8');
    {const hit=cfg.hit??0.9,bx=G.W2+(hit-st.tc)*v;if(bx>60&&bx<600){c.save();c.fillStyle='#E8A33D';c.strokeStyle=INK;c.lineWidth=2.4;c.beginPath();c.moveTo(bx-36,G.RY);c.quadraticCurveTo(bx,G.RY-26,bx+36,G.RY);c.closePath();c.fill();c.stroke();c.restore();}}
    CAR.body(c,G,off,INK);CAR.wheels(c,G,st.tc*v/G.wr,INK);
    // the model: ground, spring k, damper, mass m
    line(G.MX[0]-10,G.MG,G.MX[1]+10,G.MG,3);for(let x=G.MX[0];x<G.MX[1]+10;x+=16)line(x,G.MG,x-10,G.MG+12,2,SUB);
    CAR.model(c,G,off,INK);math('m',760,G.MB-35+off+2,38,INK);math('k',G.MX[0]+18,(G.MG+G.MB+off)/2+12,34,INK,'right');
    ask('m','m = ?',760,G.MG+36,28);
    // the graph y(t)
    const X=t=>G.GX0+G.GS*t,Y=y=>G.GY-G.GC*y;
    for(let yy=-12;yy<=12;yy+=4){line(G.GX0,Y(yy),X(G.tmax),Y(yy),1,'#D9DCE0');sans(String(yy),G.GX0-12,Y(yy),20,SUB,1,'right');}
    for(let tt=0;tt<=1.6001;tt+=0.2){line(X(tt),Y(12),X(tt),Y(-12),1,'#D9DCE0');if(tt>0)sans(tt.toFixed(1),X(tt),Y(0)+20,20,SUB);}
    arrow(G.GX0,Y(-12.5),G.GX0,Y(13.5),2.4,INK,12);arrow(G.GX0,Y(0),X(G.tmax)+30,Y(0),2.4,INK,12);
    sans('y (cm)',G.GX0+12,Y(13.5),22,INK,1,'left');sans('t (s)',X(G.tmax)+26,Y(0)-22,22,INK,1,'right');
    {const a=X(0),b=X(2*CAR.T),yy=Y(-9.8);arrow(a+30,yy,a,yy,2.6,'#C0392B',12);arrow(b-30,yy,b,yy,2.6,'#C0392B',12);line(a,yy,b,yy,2.6,'#C0392B');
     line(b,Y(0),b,yy+8,1.8,'#C0392B',[5,5]);sans('2T = 0.65 s',(a+b)/2,yy+26,26,'#C0392B');}
    if(st.tp>0){const tm=Math.min(st.tp,G.tmax);c.save();c.strokeStyle='#2F6DB5';c.lineWidth=3.4;c.beginPath();for(let i=0;i<=200;i++){const tt=tm*i/200;i?c.lineTo(X(tt),Y(CAR.y(tt,cfg))):c.moveTo(X(tt),Y(CAR.y(tt,cfg)));}c.stroke();
      c.fillStyle='#2F6DB5';c.beginPath();c.arc(X(tm),Y(CAR.y(tm,cfg)),7,0,7);c.fill();c.restore();}
    VEC.length=0;}
};

// a bank vault's lock (Cambridge IGCSE Physics, digital electronics: the strongroom of a bank): D = A AND B,
// E = NOT C, F = D AND E; the door opens only when F = 1. Three switches A, B, C; wires coloured by their logic level
// (orange = 1, grey = 0, dark = not shown yet). Shared drawing (VAULT) used by the exercise and the live overlay.
const VAULT={on:'#F0A22E',onDark:'#B7791F',off:'#A3AAB2',ink:'#16181D',
  sw:{A:[160,800],B:[160,860],C:[160,1080]},door:[835,960,78],
  wires(){return {A:[[210,800],[380,800]],B:[[210,860],[380,860]],C:[[210,1080],[400,1080]],D:[[480,830],[540,830],[540,925],[600,925]],E:[[488,1080],[540,1080],[540,985],[600,985]],F:[[700,955],[757,955]]};},
  len(pts){let L=0;for(let i=1;i<pts.length;i++)L+=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);return L;},
  at(pts,s){for(let i=1;i<pts.length;i++){const l=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);if(s<=l){const k=s/l;return [pts[i-1][0]+(pts[i][0]-pts[i-1][0])*k,pts[i-1][1]+(pts[i][1]-pts[i-1][1])*k];}s-=l;}return pts[pts.length-1];},
  part(pts,p){const L=this.len(pts)*p,out=[pts[0]];let s=0;for(let i=1;i<pts.length;i++){const l=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);if(s+l>=L){out.push(this.at(pts,L));return out;}out.push(pts[i]);s+=l;}return out;},
  poly(c,pts,col,w){c.save();c.strokeStyle=col;c.lineWidth=w;c.lineJoin='round';c.lineCap='round';c.beginPath();pts.forEach((p,i)=>i?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.stroke();c.restore();},
  // a wire: base (grey = 0, dark = unknown), then the lit part (fraction p) in orange with a soft glow and moving dots
  wire(c,pts,lvl,p,t){if(lvl===null){this.poly(c,pts,this.ink,3);return;}this.poly(c,pts,lvl?'#E7D3B0':this.off,lvl?5:4);
    if(!lvl||p<=0)return;const q=this.part(pts,Math.min(1,p));c.save();c.shadowColor='rgba(240,162,46,0.55)';c.shadowBlur=14;this.poly(c,q,this.on,6);c.restore();
    const L=this.len(pts)*Math.min(1,p);c.save();c.fillStyle='#FFF4DC';for(let s=(t*140)%44;s<L;s+=44){const a=this.at(pts,s);c.beginPath();c.arc(a[0],a[1],3.2,0,7);c.fill();}c.restore();},
  gateFill(c,lvl){return lvl===1?'#FDE7C2':'#FFFFFF';},
  andGate(c,x,yc,lvl){c.save();c.fillStyle=this.gateFill(c,lvl);c.strokeStyle=this.ink;c.lineWidth=3.2;if(lvl===1){c.shadowColor='rgba(240,162,46,0.6)';c.shadowBlur=18;}
    c.beginPath();c.moveTo(x,yc-55);c.lineTo(x+45,yc-55);c.arc(x+45,yc,55,-Math.PI/2,Math.PI/2);c.lineTo(x,yc+55);c.closePath();c.fill();c.shadowBlur=0;c.stroke();c.restore();},
  notGate(c,lvl){c.save();c.fillStyle=this.gateFill(c,lvl);c.strokeStyle=this.ink;c.lineWidth=3.2;if(lvl===1){c.shadowColor='rgba(240,162,46,0.6)';c.shadowBlur=18;}
    c.beginPath();c.moveTo(400,1035);c.lineTo(400,1125);c.lineTo(468,1080);c.closePath();c.fill();c.shadowBlur=0;c.stroke();c.fillStyle='#FFFFFF';c.beginPath();c.arc(478,1080,9,0,7);c.fill();c.stroke();c.restore();},
  labels(c,font){c.save();c.fillStyle=this.ink;c.textAlign='center';c.textBaseline='middle';c.font=font(22);c.fillText('AND',425,830);c.fillText('AND',645,955);c.font=font(18);c.fillText('NOT',425,1080);c.restore();},
  switch_(c,p,x01,lvl){const [x,y]=p;c.save();c.fillStyle=lvl?'#FFF1DA':'#EEF0F2';c.strokeStyle=this.ink;c.lineWidth=2.6;c.beginPath();c.roundRect(x-34,y-17,84,34,17);c.fill();c.stroke();
    const kx=x-17+50*x01;c.fillStyle=lvl?this.on:'#FFFFFF';if(lvl){c.shadowColor='rgba(240,162,46,0.7)';c.shadowBlur=12;}c.beginPath();c.arc(kx,y,13,0,7);c.fill();c.shadowBlur=0;c.stroke();c.restore();},
  // the vault: steel frame, gold interior (seen when the door opens), round door (hinge on the left) with bolts and a
  // 4-spoke wheel, a beacon on top. open: 0..1, spin: wheel angle, shake: px, beacon: null | 'red' | 'green', t: time
  vault(c,o){const [x,y,r]=this.door,ink=this.ink,{open=0,spin=0,shake=0,beacon=null,t=0}=o;c.save();
    c.fillStyle='#6E767F';c.strokeStyle=ink;c.lineWidth=3;c.beginPath();c.roundRect(x-r-12,y-r-12,2*r+24,2*r+24,16);c.fill();c.stroke();
    // interior (dark recess, glowing gold bars)
    c.fillStyle='#2A2E35';c.beginPath();c.arc(x,y,r,0,7);c.fill();
    if(open>0){c.save();c.globalAlpha=Math.min(1,open*1.5);const g=c.createRadialGradient(x,y,4,x,y,r);g.addColorStop(0,'rgba(255,214,120,0.95)');g.addColorStop(1,'rgba(255,214,120,0)');c.fillStyle=g;c.beginPath();c.arc(x,y,r,0,7);c.fill();
      for(const [bx,by] of [[-28,18],[0,18],[28,18],[-14,0],[14,0],[0,-18]]){c.fillStyle='#E8B53A';c.strokeStyle='#8A5E0A';c.lineWidth=2;c.beginPath();c.moveTo(x+bx-15,y+by+8);c.lineTo(x+bx+15,y+by+8);c.lineTo(x+bx+11,y+by-8);c.lineTo(x+bx-11,y+by-8);c.closePath();c.fill();c.stroke();}c.restore();}
    // the door (rotates about a vertical hinge on its left edge: seen in perspective as a narrowing ellipse)
    const k=Math.cos(open*Math.PI*0.47),cx=x-r+r*k+shake;
    c.save();c.translate(cx,y);c.scale(Math.max(0.04,k),1);
    const gd=c.createRadialGradient(-22,-26,8,0,0,r);gd.addColorStop(0,'#F1F3F5');gd.addColorStop(0.6,'#BFC5CC');gd.addColorStop(1,'#8C949D');
    c.fillStyle=gd;c.strokeStyle=ink;c.lineWidth=3.2;c.beginPath();c.arc(0,0,r,0,7);c.fill();c.stroke();
    c.strokeStyle='rgba(22,24,29,0.35)';c.lineWidth=2;c.beginPath();c.arc(0,0,r-16,0,7);c.stroke();
    c.fillStyle='#5B636C';for(let i=0;i<12;i++){const a=i*Math.PI/6;c.beginPath();c.arc((r-8)*Math.cos(a),(r-8)*Math.sin(a),3.6,0,7);c.fill();}
    c.strokeStyle=ink;c.lineWidth=5;c.lineCap='round';for(let i=0;i<4;i++){const a=spin+i*Math.PI/2;c.beginPath();c.moveTo(0,0);c.lineTo(34*Math.cos(a),34*Math.sin(a));c.stroke();
      c.fillStyle=ink;c.beginPath();c.arc(34*Math.cos(a),34*Math.sin(a),5,0,7);c.fill();}
    c.lineWidth=3;c.beginPath();c.arc(0,0,24,0,7);c.stroke();c.fillStyle='#D0D5DB';c.beginPath();c.arc(0,0,9,0,7);c.fill();c.stroke();c.restore();
    // beacon on top: grey when idle, rotating red when locked, steady green when open
    const bx=x,by=y-r-34;c.fillStyle='#4A5058';c.fillRect(bx-18,by+10,36,10);
    const bc=beacon==='red'?'#E0392B':beacon==='green'?'#2FB463':'#C9CED4';
    if(beacon==='red'){c.save();c.globalAlpha=0.35;c.fillStyle='#FF5A47';const a=t*7;for(const s of [0,Math.PI]){c.beginPath();c.moveTo(bx,by);c.arc(bx,by,95,a+s-0.25,a+s+0.25);c.closePath();c.fill();}c.restore();}
    if(beacon==='green'){c.save();const g2=c.createRadialGradient(bx,by,4,bx,by,60);g2.addColorStop(0,'rgba(47,180,99,0.6)');g2.addColorStop(1,'rgba(47,180,99,0)');c.fillStyle=g2;c.beginPath();c.arc(bx,by,60,0,7);c.fill();c.restore();}
    c.fillStyle=bc;c.strokeStyle=ink;c.lineWidth=2.6;c.beginPath();c.arc(bx,by+10,17,Math.PI,0);c.closePath();c.fill();c.stroke();
    c.restore();}
};
SYS.vault={
  geom(cfg){return {};},
  // the exercise: the switches try the 8 codes in turn (F stays hidden): each new code slides the knobs, lights the
  // input wires that are at 1 (current flowing), and someone tries the door's wheel
  // cfg.code [A, B, C] (a replay in the solution, set by a cue): the knobs slide from cfg.prev to the code, the current
  // runs through the circuit (inputs, then D and E, then F), then the door opens (F = 1) or the beacon flashes red
  state(cfg,k){if(cfg.code){const cl=x=>Math.max(0,Math.min(1,x)),[a,b,cc]=cfg.code,prev=cfg.prev||[0,0,0],Dv=a&b,Ev=1-cc,Fv=Dv&Ev,e=cl(k/0.12),ee=e*e*(3-2*e);
      return {k,t:k*(cfg.dur||2.6),code:true,cur:cfg.code,Dv,Ev,Fv,x:cfg.code.map((v,j)=>prev[j]+(v-prev[j])*ee),pIn:cl((k-0.1)/0.2),pDE:cl((k-0.32)/0.18),pF:cl((k-0.52)/0.14),
        spin:Fv?cl((k-0.64)/0.2)*Math.PI*4:0,open:Fv?(o=>o*o*(3-2*o))(cl((k-0.84)/0.16)):0,beacon:k>0.64?(Fv?'green':'red'):null,shake:!Fv&&k>0.64&&k<0.86?5*Math.sin(k*120):0};}
    const codes=[1,2,3,4,5,6,7,0],T=cfg.cycle??4.4,t=k*T,dt=T/8,i=Math.min(7,Math.floor(t/dt)),tl=t-i*dt;
    const bits=v=>[(v>>2)&1,(v>>1)&1,v&1],cur=bits(codes[i]),prev=bits(i?codes[i-1]:0),e=Math.min(1,tl/0.16),ee=e*e*(3-2*e);
    return {k,t,tl,cur,x:cur.map((b,j)=>prev[j]+(b-prev[j])*ee),lit:Math.min(1,Math.max(0,(tl-0.12)/0.25))};},
  bodies(st){return {};},
  draw(cfg,st){const V=VAULT,W=V.wires(),[a,b,cc]=st.cur,font=s=>`700 ${s}px P, DJ`;
    sans('THE VAULT’S LOCK',90,700,22,SUB,1,'left');
    if(st.code){const k=st.k,{Dv,Ev,Fv}=st;
      V.wire(c,W.A,a,st.pIn,st.t);V.wire(c,W.B,b,st.pIn,st.t);V.wire(c,W.C,cc,st.pIn,st.t);
      V.wire(c,W.D,k>0.3?Dv:null,st.pDE,st.t);V.wire(c,W.E,k>0.3?Ev:null,st.pDE,st.t);V.wire(c,W.F,k>0.5?Fv:null,st.pF,st.t);
      V.andGate(c,380,830,k>0.45?Dv:0);V.andGate(c,600,955,k>0.64?Fv:0);V.notGate(c,k>0.45?Ev:0);V.labels(c,font);
      V.switch_(c,V.sw.A,st.x[0],a);V.switch_(c,V.sw.B,st.x[1],b);V.switch_(c,V.sw.C,st.x[2],cc);
      for(const [n,p] of Object.entries(V.sw))math(n,p[0]-42,p[1]+12,40,INK,'right');
      [[a,800],[b,860],[cc,1080]].forEach(([v,y])=>sans(String(v),236,y-20,22,v?'#B7791F':SUB));
      math('D',510,818,36,INK,'center');math('E',512,1068,36,INK,'center');math('F',722,936,36,INK,'center');
      if(k>0.3){sans(String(Dv),560,875,24,Dv?'#B7791F':SUB);sans(String(Ev),562,1035,24,Ev?'#B7791F':SUB);}
      if(k>0.5)sans(String(Fv),740,985,24,Fv?'#B7791F':SUB);
      V.vault(c,{t:st.t,spin:st.spin,open:st.open,beacon:st.beacon,shake:st.shake});
      if(k>=0.97)sans(Fv?'OPEN':'LOCKED',835,1070,28,Fv?'#16845B':'#C0392B');else sans('VAULT',835,1070,24,INK);
      ask('F','F = ?',835,1118,30);VEC.length=0;return;}
    V.wire(c,W.A,a,st.lit,st.t);V.wire(c,W.B,b,st.lit,st.t);V.wire(c,W.C,cc,st.lit,st.t);V.wire(c,W.D,null);V.wire(c,W.E,null);V.wire(c,W.F,null);
    V.andGate(c,380,830,0);V.andGate(c,600,955,0);V.notGate(c,0);V.labels(c,font);
    V.switch_(c,V.sw.A,st.x[0],a);V.switch_(c,V.sw.B,st.x[1],b);V.switch_(c,V.sw.C,st.x[2],cc);
    for(const [k,p] of Object.entries(V.sw))math(k,p[0]-42,p[1]+12,40,INK,'right');
    [[a,800],[b,860],[cc,1080]].forEach(([v,y])=>sans(String(v),236,y-20,22,v?'#B7791F':SUB));
    math('D',510,818,36,INK,'center');math('E',512,1068,36,INK,'center');math('F',722,936,36,INK,'center');
    const jig=0.22*Math.sin(st.tl*28)*Math.exp(-st.tl*7);V.vault(c,{spin:jig,t:st.t});
    sans('VAULT',835,1070,24,INK);if(ANSWER.F)ask('F','F = ?',835,1118,30);else sans('F = ?',835,1118,30,'#7A4FD0',0.75+0.25*Math.sin(st.t*6));VEC.length=0;}
};


// ---------------------------------------------------------------- a shop sign held by two cables (statics, ΣF = 0)
// Two cables of length L from the ceiling anchors A and B meet at the knot O, which carries the sign (mass m) on a short
// vertical wire. Exercise: the anchors slide apart (the cables flatten from cfg.al0_deg to cfg.alpha_deg, the sign
// rises), then it rests: T = ? on each cable. Tensions from O along the cables, weight mg from the sign's centre G.
// st.ad (angle, deg) and st.T (N) feed the readouts of the solution's cues; cfg.sweep (cue) restarts the slide.
SYS.sign={
  geom(cfg){const L=cfg.cable_px??346,yc=cfg.ceil_y??720,cx=cfg.cx_s??540;return {L,yc,cx,sw:cfg.sign_w??300,sh:cfg.sign_h??150,drop:cfg.drop_px??64,ppn:cfg.px_per_N??1.4,mg:cfg.m*cfg.g};},
  state(cfg,k){const G=this.geom(cfg),a1=(cfg.alpha_deg??30),a0=(cfg.al0_deg??72),fk=cfg.flat_k??0.7,u=Math.min(1,k/fk),e=u*u*(3-2*u),ad=a0+(a1-a0)*e,al=ad*Math.PI/180;
    const sway=k<fk?0:6*Math.sin((k-fk)*40)*Math.exp(-(k-fk)*9);
    const O=[G.cx,G.yc+G.L*Math.sin(al)],Lh=G.L*Math.cos(al);return {G,k,ad,al,O,A:[G.cx-Lh,G.yc],B:[G.cx+Lh,G.yc],T:G.mg/(2*Math.sin(al)),sway,rest:k>=fk,rv:cfg._rv??0};},
  bodies(st){return {O:st.O};},
  draw(cfg,st){const G=st.G,{O,A,B}=st,sw=G.sw,sh=G.sh;
    hatch(G.cx-450,G.cx+450,G.yc,false);
    // anchors (small rings) and the two cables
    for(const P of [A,B]){c.save();c.fillStyle=PAPER;c.strokeStyle=INK;c.lineWidth=3;c.beginPath();c.arc(P[0],P[1]+9,9,0,7);c.fill();c.stroke();c.restore();}
    line(A[0],A[1]+16,O[0],O[1],LW*0.8);line(B[0],B[1]+16,O[0],O[1],LW*0.8);
    // the angle alpha of each cable to the horizontal (dashed), at O on the right
    line(O[0]-150,O[1],O[0]+150,O[1],1.6,SUB,[6,6]);
    c.save();c.strokeStyle=INK;c.lineWidth=2.2;c.beginPath();c.arc(O[0],O[1],62,-st.al,0);c.stroke();c.restore();
    math('α',O[0]+88*Math.cos(-st.al/2)+4,O[1]+88*Math.sin(-st.al/2)+14,38,INK,'center');
    // the wire and the sign (it swings a little when it stops)
    const gx=O[0]+st.sway,top=O[1]+G.drop;line(O[0],O[1],gx,top,LW*0.8);
    c.save();c.translate(gx,top+sh/2);c.rotate(st.sway*0.004);
    c.fillStyle='#F3E9D2';c.strokeStyle=INK;c.lineWidth=LW;c.beginPath();c.roundRect(-sw/2,-sh/2,sw,sh,10);c.fill();c.stroke();
    c.strokeStyle='rgba(22,24,28,0.35)';c.lineWidth=2;c.beginPath();c.roundRect(-sw/2+10,-sh/2+10,sw-20,sh-20,6);c.stroke();
    c.font='700 54px P, DJ';c.textAlign='center';c.textBaseline='middle';c.fillStyle=INK;c.fillText(cfg.sign_text||'CAFÉ',0,-24);c.fillStyle=INK;c.beginPath();c.arc(0,0,5,0,7);c.fill();math('G',12,30,30,INK,'left');c.restore();
    math('m',gx-sw/2-18,top+sh/2+16,44,INK,'right');
    c.save();c.fillStyle=INK;c.beginPath();c.arc(O[0],O[1],6,0,7);c.fill();c.restore();math('O',O[0]-16,O[1]+34,36,INK,'right');
    // no force arrows on the figure itself: the solution's Forces step draws them (T1, T2 along the cables, mg at G)
    VEC.length=0;
    // the answer (funnel-test exercise): T1, T2 along the cables (yellow), mg at G (green), drawn to scale (px_per_N)
    if(st.rv>0){c.save();c.globalAlpha=st.rv;const TL=st.T*G.ppn,ML=G.mg*G.ppn;
      for(const [P,nm,al] of [[A,'T₁','right'],[B,'T₂','left']]){const d=[P[0]-O[0],P[1]-O[1]],n=Math.hypot(d[0],d[1]),E=[O[0]+d[0]/n*TL,O[1]+d[1]/n*TL];
        arrow(O[0],O[1],E[0],E[1],5,TNS,24);math(nm,E[0]+(al==='right'?-10:10),E[1]+40,44,TNS,al);}
      arrow(gx,top+sh/2,gx,top+sh/2+ML,5,WGT,24);math('mg',gx+18,top+sh/2+ML-8,44,WGT,'left');c.restore();}
    if(st.rest&&(!cfg.hide_ask||(ANSWER.T&&(ANSWER.T.a??1)>0))){ask('T','T = ?',G.cx,G.yc+44,40);}}
};


// ---------------------------------------------------------------- incline + hanging mass over a pulley (Terminale "systèmes articulés")
// B (mass mB) slides UP a frictionless incline (angle alpha), pulled by a rope over a light pulley at the top; A (mass mA)
// hangs on the other side and falls. Both move with the same a (inextensible rope). The rope tension is the unknown.
SYS.incline_hang={
  geom(cfg){const al=(cfg.alpha_deg??30)*Math.PI/180,yg=cfg.ground_y??1250,L=cfg.L??600,P0=[cfg.x0??140,yg],
      u=[Math.cos(al),-Math.sin(al)],n=[-Math.sin(al),-Math.cos(al)],T=[P0[0]+L*u[0],yg+L*u[1]],w=104,h=66,r=44;
    const Pc=[T[0]+u[0]*(r*0.9)+n[0]*(h/2-r),T[1]+u[1]*(r*0.9)+n[1]*(h/2-r)];   // the rope (at mid-block height) is tangent to its top
    return {al,yg,L,P0,u,n,T,w,h,r,Pc,sB0:cfg.sB0??150,aw:88,ay0:cfg.a_y0??130};},
  state(cfg,k){const G=this.geom(cfg),d=(cfg.travel??230)*k*k,sB=G.sB0+d;
    return {G,d,sB,CB:[G.P0[0]+G.u[0]*sB+G.n[0]*G.h/2,G.P0[1]+G.u[1]*sB+G.n[1]*G.h/2],CA:[G.Pc[0]+G.r,G.Pc[1]+G.ay0+d]};},
  bodies(st){return {B:st.CB,A:st.CA};},
  draw(cfg,st){const G=st.G,{P0,T,u,n,w,h,r,Pc}=G,CB=st.CB,CA=st.CA;
    hatch(P0[0]-60,T[0]+230,G.yg,true);line(P0[0],P0[1],T[0],T[1],LW);line(T[0],T[1],T[0],G.yg,LW);
    // the pulley on a short bracket at the top corner
    line(T[0],T[1],Pc[0],Pc[1],LW*0.7);
    const t1=[Pc[0]+n[0]*r,Pc[1]+n[1]*r],Q=[CB[0]+u[0]*w/2,CB[1]+u[1]*w/2];line(Q[0],Q[1],t1[0],t1[1],LW*0.85);
    line(Pc[0]+r,Pc[1],CA[0],CA[1]-G.aw/2,LW*0.85);
    pulley(Pc[0],Pc[1],r,-st.d/r);
    // B on the incline (rotated), A hanging
    c.save();c.translate(CB[0],CB[1]);c.rotate(-G.al);c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.fillRect(-w/2,-h/2,w,h);c.strokeRect(-w/2,-h/2,w,h);c.restore();
    math('B',CB[0],CB[1]+16,44);
    c.save();c.fillStyle=FILL;c.strokeStyle=INK;c.lineWidth=LW;c.fillRect(CA[0]-G.aw/2,CA[1]-G.aw/2,G.aw,G.aw);c.strokeRect(CA[0]-G.aw/2,CA[1]-G.aw/2,G.aw,G.aw);c.restore();
    math('A',CA[0],CA[1]+16,44);
    c.save();c.lineWidth=2.4;c.strokeStyle=INK;c.beginPath();c.arc(P0[0],P0[1],82,-G.al,0);c.stroke();c.restore();
    math('α',P0[0]+112,P0[1]-14,44);
    arrow(T[0]+250,T[1]-170,T[0]+250,T[1]-70,2.6);math('g',T[0]+232,T[1]-120,46,INK,'right');
    VEC.length=0;
    // the unknown: the rope's tension (asked on the hanging rope, above A)
    ask('T','T = ?',CA[0]+G.aw/2+70,CA[1]-G.aw/2-50,40);}
};


// ---------------------------------------------------------------- a satellite passing over two towns (gravitation, Terminale)
// Earth (centre O, radius R) seen in a cut through the orbit plane, the orbit at altitude h, two towns on the surface an
// arc L apart (angle at the centre theta = L/R). The shuttle sweeps the orbit; the time between the two towns is asked.
// Not to scale: the drawn angle and altitude are exaggerated (cfg.th_draw, cfg.r_ratio).
SYS.orbit_pass={
  geom(cfg){const O=[cfg.ox??540,cfg.oy??1040],R=cfg.r_earth_px??270,r=R*(cfg.r_ratio??1.22),th=cfg.th_draw??0.66;
    return {O,R,r,th,a0:-Math.PI/2-th/2,a1:-Math.PI/2+th/2};},
  state(cfg,k){const G=this.geom(cfg),a=G.a0-0.32+(G.th+0.77)*k;return {G,k,a,S:[G.O[0]+G.r*Math.cos(a),G.O[1]+G.r*Math.sin(a)]};},
  bodies(st){return {S:st.S};},
  draw(cfg,st){const G=st.G,{O,R,r,a0,a1}=G;
    // the whole Earth (centre O, mass M, radius R) and the whole orbit
    // the real Earth (Apollo 17 photo), clipped to the disc; a thin ink outline keeps the exam-sheet look
    c.save();c.beginPath();c.arc(O[0],O[1],R,0,7);c.clip();
    if(typeof EARTH_IMG!=='undefined'&&EARTH_IMG.complete&&EARTH_IMG.naturalWidth)c.drawImage(EARTH_IMG,O[0]-R*1.01,O[1]-R*1.01,R*2.02,R*2.02);
    else{c.fillStyle='#2c5c94';c.fill();}
    c.fillStyle='rgba(10,20,40,0.28)';c.fillRect(O[0]-R,O[1]-R,2*R,2*R);c.restore();   // a touch darker: white labels stay readable
    c.save();c.strokeStyle=INK;c.lineWidth=LW;c.beginPath();c.arc(O[0],O[1],R,0,7);c.stroke();
    c.strokeStyle='rgba(22,24,28,0.45)';c.setLineDash([10,8]);c.lineWidth=2.2;c.beginPath();c.arc(O[0],O[1],r,0,7);c.stroke();c.setLineDash([]);c.restore();
    for(const a of [a0,a1]){line(O[0],O[1],O[0]+r*Math.cos(a),O[1]+r*Math.sin(a),1.8,SUB,[7,6]);}
    c.save();c.beginPath();c.arc(O[0],O[1],R-2,0,7);c.clip();for(const a of [a0,a1])line(O[0],O[1],O[0]+R*Math.cos(a),O[1]+R*Math.sin(a),2.4,'#ffffff',[7,6]);c.restore();   // white inside the photo
    c.save();c.strokeStyle='#C0392B';c.lineWidth=6;c.beginPath();c.arc(O[0],O[1],R,a0,a1);c.stroke();
    c.strokeStyle='#ffffff';c.lineWidth=2.8;c.beginPath();c.arc(O[0],O[1],78,a0,a1);c.stroke();c.restore();
    c.save();c.shadowColor='rgba(0,0,0,0.7)';c.shadowBlur=6;
    math('θ',O[0],O[1]-98,40,'#ffffff','center');
    c.fillStyle='#ffffff';c.beginPath();c.arc(O[0],O[1],6,0,7);c.fill();math('O',O[0]+16,O[1]+26,36,'#ffffff','left');
    c.font='700 30px P, DJ';c.fillStyle='#ffffff';c.textAlign='center';c.fillText(cfg.earth_label||'EARTH',O[0],O[1]+R*0.55);
    c.font='600 26px P, DJ';c.fillStyle='#e8eef6';c.fillText(cfg.earth_sub||'mass M · radius R',O[0],O[1]+R*0.55+38);
    math('L',O[0],O[1]-R+36,38,'#FF8A7A','center');c.restore();
    for(const [a,n,al] of [[a0,cfg.town_a||'Cherbourg','right'],[a1,cfg.town_b||'Nice','left']]){const x=O[0]+R*Math.cos(a),y=O[1]+R*Math.sin(a);
      c.save();c.fillStyle='#C0392B';c.beginPath();c.arc(x,y,8,0,7);c.fill();c.restore();
      c.save();c.font='700 26px P, DJ';c.textAlign=al;c.textBaseline='middle';const tx=x+(al==='right'?-18:18),ty=y-30;c.lineJoin='round';c.strokeStyle=PAPER;c.lineWidth=7;c.strokeText(n,tx,ty);c.fillStyle=INK;c.fillText(n,tx,ty);c.restore();}
    const S=st.S,tx=-Math.sin(st.a),ty=Math.cos(st.a),ox=Math.cos(st.a),oy=Math.sin(st.a),VL=cfg.v_len??150;   // velocity: tangent to the orbit, in the direction of motion
    arrow(S[0]+tx*26,S[1]+ty*26,S[0]+tx*VL,S[1]+ty*VL,4.4,'#1F6FD1',24);
    const vx=S[0]+tx*(VL-34)+ox*36,vy=S[1]+ty*(VL-34)+oy*36;   // its name on the outer side of the arrow
    math('v',vx,vy+14,44,'#1F6FD1','center');line(vx-10,vy-24,vx+12,vy-24,2.6,'#1F6FD1');arrowHead(vx+14,vy-24,1,0,10,'#1F6FD1');
    c.save();c.translate(S[0],S[1]);c.rotate(st.a+Math.PI/2);c.scale(cfg.sat_scale??1.7,cfg.sat_scale??1.7);c.fillStyle='#d9dde3';c.strokeStyle=INK;c.lineWidth=2.4;
    c.fillRect(-10,-10,20,20);c.strokeRect(-10,-10,20,20);c.fillStyle='#2b4f8a';c.fillRect(-38,-6,24,12);c.fillRect(14,-6,24,12);c.strokeRect(-38,-6,24,12);c.strokeRect(14,-6,24,12);c.restore();
    math('h',O[0]+(R+r)/2*Math.cos(a1+0.42)+10,O[1]+(R+r)/2*Math.sin(a1+0.42)+12,36,INK,'left');line(O[0]+R*Math.cos(a1+0.42),O[1]+R*Math.sin(a1+0.42),O[0]+r*Math.cos(a1+0.42),O[1]+r*Math.sin(a1+0.42),2,INK);
    c.save();c.font='700 22px P, DJ';c.fillStyle=SUB;c.textAlign='left';c.fillText('not to scale',60,O[1]+r-10);c.restore();
    VEC.length=0;
    ask('dt','Δt = ?',O[0]-r*1.12,O[1]-r*0.95,38);}
};

// ---------------------------------------------------------------- skater on a quarter pipe (energy): Bac S Antilles 2017, Exo II part 4
// A skater rolls on flat ground at v_K, rides up a frictionless quarter pipe, stops at height h (v = 0) and rolls back.
// Motion from energy conservation, v^2 = v_K^2 - 2 g y, integrated once per geometry (k 0..1: in, up, stop at k = 0.5,
// down, out). Live energy bars (KE, PE, Em). Unknown: ask('h'). cfg.mass: a heavier rider (drawn broader), same h.
const SKATE={cache:{},
  sim(G){const key=[G.vK,G.R,G.s,G.g,G.x0,G.xr].join(),C=this.cache[key];if(C)return C;
    const pts=[],dt=0.0005,Lf=(G.xr-G.x0)/G.s;let t=0,x=0;
    while(x<Lf){pts.push({t,s:x,th:0});x+=G.vK*dt;t+=dt;}                       // flat, s in metres from x0
    let th=0;for(;;){const y=G.R*(1-Math.cos(th)),v2=G.vK*G.vK-2*G.g*y;if(v2<=1e-6)break;pts.push({t,s:Lf,th});th+=Math.sqrt(v2)/G.R*dt;t+=dt;}
    const Tup=t,R={pts,Tup,Tstop:Tup,thStop:th};this.cache[key]=R;return R;},
  at(G,tt){const S=this.sim(G),T=S.Tup,u=tt<=T?tt:2*T-tt,P=S.pts;let lo=0,hi=P.length-1;while(hi-lo>1){const m=(lo+hi)>>1;if(P[m].t<u)lo=m;else hi=m;}const p=P[lo];
    const th=p.th,onRamp=th>0,x=onRamp?G.xr+G.Rp*Math.sin(th):G.x0+p.s*G.s,y=onRamp?G.yg-G.Rp*(1-Math.cos(th)):G.yg;
    const hm=G.R*(1-Math.cos(th)),v=Math.sqrt(Math.max(0,G.vK*G.vK-2*G.g*hm));return {x,y,th,hm,v,dir:tt<=T?1:-1};}};
SYS.skate={
  geom(cfg){const s=cfg.px_per_m??260,yg=cfg.ground_y??1290,xr=cfg.ramp_x??470,R=cfg.ramp_R??1.3,g=cfg.g??9.8,vK=cfg.vK??4.5;
    return {s,yg,xr,R,Rp:R*s,g,vK,x0:cfg.start_x??130,deck:cfg.deck_x??860,hJ:vK*vK/(2*g)};},
  state(cfg,k){const G=this.geom(cfg),S=SKATE.sim(G),T=2*S.Tup,tt=clamp(k,0,1)*T,P=SKATE.at(G,tt),m=cfg.mass??75;
    return {G,k,...P,m,Ec:0.5*m*P.v*P.v,Ep:m*G.g*P.hm,Em:0.5*m*G.vK*G.vK,top:Math.abs(tt-S.Tup)<0.06*T};},
  bodies(st){return {S:[st.x,st.y]};},
  skater(x,y,th,broad){const cap=(a,b,w1,w2,col)=>{const dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,nx=-dy/L,ny=dx/L;c.save();c.fillStyle=col;c.strokeStyle=INK;c.lineWidth=1.6;
      c.beginPath();c.moveTo(a[0]+nx*w1/2,a[1]+ny*w1/2);c.lineTo(b[0]+nx*w2/2,b[1]+ny*w2/2);c.arc(b[0],b[1],w2/2,Math.atan2(ny,nx),Math.atan2(ny,nx)+Math.PI,true);
      c.lineTo(a[0]-nx*w1/2,a[1]-ny*w1/2);c.arc(a[0],a[1],w1/2,Math.atan2(-ny,-nx),Math.atan2(-ny,-nx)+Math.PI,true);c.closePath();c.fill();c.stroke();c.restore();};
    const SKIN='#8A5536',SKIN2='#6E4229',TEE='#2F6DB5',TEE2='#24569E',PANT='#3b4250',PANT2='#2a3039',SHOE='#f2f2ee',DECK='#C0392B',WH='#F5C400',k=broad?1.22:1;
    c.save();c.translate(x,y);c.rotate(-th);                                       // local frame: board along +x, up = -y
    // the board: deck with kicktails, trucks, wheels
    c.save();c.lineCap='round';c.strokeStyle=INK;c.lineWidth=2;c.fillStyle=DECK;c.beginPath();c.moveTo(-46,-24);c.quadraticCurveTo(-40,-17,-30,-17);c.lineTo(30,-17);c.quadraticCurveTo(40,-17,46,-24);
    c.lineTo(46,-19);c.quadraticCurveTo(40,-12,30,-12);c.lineTo(-30,-12);c.quadraticCurveTo(-40,-12,-46,-19);c.closePath();c.fill();c.stroke();
    for(const wx of [-26,26]){c.fillStyle='#9aa0a8';c.fillRect(wx-6,-12,12,4);c.fillStyle=WH;c.beginPath();c.arc(wx,-6,6.5,0,7);c.fill();c.stroke();c.fillStyle=INK;c.beginPath();c.arc(wx,-6,1.8,0,7);c.fill();}c.restore();
    // the rider, knees bent, arms out
    const fb=[-17,-19],ff=[17,-19],kb=[-14,-62],kf=[22,-60],hip=[2,-100],sh=[10,-168],hd=[16,-192];
    cap(fb,kb,12,13,PANT2);cap(kb,hip,15,18,PANT2);
    c.save();c.fillStyle=SHOE;c.strokeStyle=INK;c.lineWidth=1.4;c.beginPath();c.ellipse(fb[0],fb[1]-1,13,6,0,0,7);c.fill();c.stroke();c.restore();
    cap(sh,[-30,-130],11,10,TEE2);cap([-30,-130],[-52,-112],9,8,SKIN2);
    // torso
    c.save();c.fillStyle=TEE;c.strokeStyle=INK;c.lineWidth=1.6;c.beginPath();c.moveTo(hip[0]-14*k,hip[1]+4);c.quadraticCurveTo(hip[0]-20*k,hip[1]-40,sh[0]-15*k,sh[1]);
    c.quadraticCurveTo(sh[0],sh[1]-7,sh[0]+15*k,sh[1]+2);c.quadraticCurveTo(hip[0]+24*k,hip[1]-38,hip[0]+16*k,hip[1]+4);c.closePath();c.fill();c.stroke();c.restore();
    cap([hip[0]-14*k,hip[1]+2],[hip[0]+16*k,hip[1]+2],12,12,PANT);
    cap(hip,kf,18,15,PANT);cap(kf,ff,13,12,PANT);
    c.save();c.fillStyle=SHOE;c.strokeStyle=INK;c.lineWidth=1.4;c.beginPath();c.ellipse(ff[0]+2,ff[1]-1,13,6,0,0,7);c.fill();c.stroke();c.restore();
    cap(sh,[44,-142],11,10,TEE);cap([44,-142],[70,-128],9,8,SKIN);
    cap(sh,[hd[0]-2,hd[1]+10],9,9,SKIN);
    c.save();c.translate(hd[0],hd[1]);c.fillStyle=SKIN;c.strokeStyle=INK;c.lineWidth=1.6;c.beginPath();c.ellipse(0,0,13,14,0,0,7);c.fill();c.stroke();
    c.fillStyle='#E9A23B';c.beginPath();c.moveTo(-14,-2);c.quadraticCurveTo(-14,-18,2,-18);c.quadraticCurveTo(14,-18,15,-6);c.lineTo(22,-5);c.lineTo(14,-2);c.closePath();c.fill();c.stroke();   // cap (peak forward)
    c.fillStyle=INK;c.beginPath();c.arc(7,1,1.7,0,7);c.fill();c.fillStyle=SKIN2;c.beginPath();c.ellipse(-4,2,2.4,3.4,0,0,7);c.fill();c.restore();
    c.restore();},
  draw(cfg,st){const G=st.G,{s,yg,xr,Rp,deck}=G,top=yg-Rp,J=SKATE.sim(G).thStop,xJ=xr+Rp*Math.sin(J),yJ=yg-Rp*(1-Math.cos(J));
    // ground and the quarter pipe (wood, steel coping)
    c.save();c.fillStyle='#EEF0F2';c.fillRect(60,yg,deck-30,26);c.restore();line(60,yg,deck+30,yg,4,INK);
    c.save();c.fillStyle='#EBD3A8';c.strokeStyle=INK;c.lineWidth=4;c.lineJoin='round';c.beginPath();c.moveTo(xr,yg);c.arc(xr,yg-Rp,Rp,Math.PI/2,0,true);c.lineTo(deck,top);c.lineTo(deck,yg);c.closePath();c.fill();c.stroke();
    c.strokeStyle='rgba(120,80,30,0.25)';c.lineWidth=2;for(let i=1;i<5;i++){c.beginPath();c.moveTo(xr+Rp+i*0,top+i*Rp/5);c.lineTo(deck,top+i*Rp/5);c.stroke();}
    c.fillStyle='#C9CED6';c.beginPath();c.arc(xr+Rp,top,7,0,7);c.fill();c.stroke();c.restore();
    sans('quarter pipe · no friction',xr+Rp/2,yg+52,22,SUB,1);
    // K (where v_K is measured) and J (the highest point reached), the level of J, the unknown height
    line(xr-60,yg-8,xr-60,yg+8,3,INK);math('K',xr-60,yg+40,32,INK,'center');
    const rv=ANSWER.h?clamp(ANSWER.h.a??1,0,1):0;
    c.save();c.setLineDash([9,7]);line(xJ+14,yJ,deck+28,yJ,2,'#6B3FC4');c.restore();
    c.save();c.fillStyle='#6B3FC4';c.beginPath();c.arc(xJ,yJ,6,0,7);c.fill();c.restore();math('J',xJ-26,yJ-22,32,'#6B3FC4','center');
    {const xd=deck+28;line(xd,yg,xd,yJ,2.4,'#6B3FC4');arrowHead(xd,yJ,0,-1,16,'#6B3FC4');arrowHead(xd,yg,0,1,16,'#6B3FC4');
     ask('h','h = ?',xd-96,(yg+yJ)/2,30);}
    // energy bars: KE, PE, and their sum Em (constant: no friction)
    {const bx=110,by=960,bh=200,bw=48,gap=26,f=v=>bh*clamp(v/st.Em,0,1);sans('ENERGY',bx+(3*bw+2*gap)/2,by-bh-28,22,SUB,1);
     [['KE',st.Ec,'#2F6DB5'],['PE',st.Ep,'#16845B'],['Em',st.Em,'#A86E00']].forEach(([n,v,col],i)=>{const x=bx+i*(bw+gap);
       c.save();c.fillStyle='#ffffff';c.strokeStyle='rgba(22,24,28,0.5)';c.lineWidth=2;c.fillRect(x,by-bh,bw,bh);c.strokeRect(x,by-bh,bw,bh);c.fillStyle=col;c.fillRect(x+3,by-f(v),bw-6,f(v));c.restore();
       sans(n,x+bw/2,by+22,22,col,1);});}
    // the rider (on the flat: the v_K arrow with him)
    this.skater(st.x,st.y,st.th,(cfg.mass??75)>100);
    if(st.th===0&&st.dir>0){const ay=st.y-215;vec('vK',st.x+40,ay,st.x+150,ay,'#6B3FC4');math('v_K',st.x+160,ay-4,32,'#6B3FC4','left');}
    if(st.top)sans('v = 0',xJ-200,yJ-120,28,'#C0392B',1);
    VEC.length=0;}
};

// ---------------------------------------------------------------- a car on a banked curve, no friction (circular motion)
// Exam cut: the road's cross-section, banked at theta (the centre of the turn to the left, on the axis), the car seen
// from behind; a small top view shows it going round (the motion from frame 0). Only two forces: mg (green) and N (blue,
// normal to the road); N's horizontal part points to the centre: it makes the car turn. st.rv (0..1): the answer drawn.
const NRM='#1F5FBF',WGT='#1B7F43';
SYS.banked={
  geom(cfg){const th=(cfg.theta_deg??22)*Math.PI/180,B0=[cfg.bx??330,cfg.by??1262],L=cfg.road??600,u=[Math.cos(th),-Math.sin(th)],n=[-Math.sin(th),-Math.cos(th)],
      ax=cfg.axis_x??170,sc=cfg.car_s??330,C=[B0[0]+u[0]*sc,B0[1]+u[1]*sc],hb=cfg.car_h??62,wr=24,G=[C[0]+n[0]*(wr*1.6+hb/2),C[1]+n[1]*(wr*1.6+hb/2)];
    return {th,B0,L,u,n,ax,C,G,hb,wr,E:[B0[0]+u[0]*L,B0[1]+u[1]*L],P:[cfg.plan_x??330,cfg.plan_y??760],pr:cfg.plan_r??100};},
  state(cfg,k){const G=this.geom(cfg);return {G,k,phi:-Math.PI/2+2*Math.PI*(cfg.laps??1.25)*k,rv:cfg._rv??0};},
  bodies(st){return {car:st.G.G};},
  draw(cfg,st){const G=st.G,{th,B0,u,n,ax,C,hb,wr,E,P,pr}=G,Gc=G.G;
    // top view: the turn, the car going round it (counter-clockwise), the centre on the axis
    c.save();c.strokeStyle='rgba(22,24,28,0.30)';c.lineWidth=30;c.beginPath();c.arc(P[0],P[1],pr,0,7);c.stroke();
    c.strokeStyle=INK;c.lineWidth=2.2;for(const rr of [pr-15,pr+15]){c.beginPath();c.arc(P[0],P[1],rr,0,7);c.stroke();}c.restore();
    c.save();c.fillStyle=INK;c.beginPath();c.arc(P[0],P[1],5,0,7);c.fill();c.restore();
    {const a=st.phi,x=P[0]+pr*Math.cos(a),y=P[1]+pr*Math.sin(a);c.save();c.translate(x,y);c.rotate(a);c.fillStyle='#C0392B';c.strokeStyle=INK;c.lineWidth=2;
      c.beginPath();c.roundRect(-11,-20,22,40,6);c.fill();c.stroke();c.fillStyle='#e9eef3';c.fillRect(-8,-14,16,8);c.restore();
      c.save();c.strokeStyle='rgba(192,57,43,0.55)';c.lineWidth=3;c.beginPath();c.arc(P[0],P[1],pr,a+0.12,a+0.75);c.stroke();c.restore();}   // its trail
    c.save();c.font='600 24px P, DJ';c.fillStyle=SUB;c.textAlign='left';c.fillText(cfg.plan_label||'seen from above',P[0]+pr+34,P[1]+8);c.restore();
    // the cut: the axis of the turn (centre to the left), the banked road, the ground
    line(ax,G.B0[1]-470,ax,B0[1]+40,2.2,SUB,[12,9]);sans(cfg.axis_label||'center',ax,G.B0[1]-494,24,SUB,1);
    c.save();c.fillStyle='rgba(22,24,28,0.07)';c.beginPath();c.moveTo(B0[0],B0[1]);c.lineTo(E[0],E[1]);c.lineTo(E[0],B0[1]);c.closePath();c.fill();c.restore();
    for(let x=B0[0]+24;x<E[0]-4;x+=24){const yt=B0[1]-(x-B0[0])*Math.tan(th);line(x,yt,x-16,yt+20,2.2);}
    line(ax-30,B0[1],B0[0],B0[1],LW);line(B0[0],B0[1],E[0],E[1],LW);line(E[0],E[1],E[0],B0[1],LW*0.7);line(B0[0],B0[1],E[0],B0[1],LW*0.7);
    c.save();c.lineWidth=2.4;c.strokeStyle=INK;c.beginPath();c.arc(B0[0],B0[1],92,-th,0);c.stroke();c.restore();math('θ',B0[0]+120,B0[1]-10,44);
    // r: from the axis to the car
    {const yr=Gc[1];line(ax,yr,Gc[0]-20,yr,2.2,SUB,[10,7]);arrowHead(ax,yr,-1,0,16,SUB);c.save();c.fillStyle=SUB;c.beginPath();c.arc(Gc[0],yr,4,0,7);c.fill();c.restore();math('r',(ax+Gc[0])/2-40,yr-14,42,INK);}
    // the car from behind, tilted with the road
    c.save();c.translate(C[0],C[1]);c.rotate(-th);
    c.fillStyle='#2a2e36';for(const x of [-58,58]){c.beginPath();c.roundRect(x-14,-wr*2,28,wr*2,8);c.fill();}
    c.fillStyle='#C0392B';c.strokeStyle=INK;c.lineWidth=3;c.beginPath();c.roundRect(-86,-wr*1.6-hb,172,hb,14);c.fill();c.stroke();
    c.beginPath();c.moveTo(-58,-wr*1.6-hb);c.lineTo(-40,-wr*1.6-hb-46);c.lineTo(40,-wr*1.6-hb-46);c.lineTo(58,-wr*1.6-hb);c.closePath();c.fill();c.stroke();
    c.fillStyle='#dfe7ee';c.beginPath();c.moveTo(-44,-wr*1.6-hb-6);c.lineTo(-32,-wr*1.6-hb-38);c.lineTo(32,-wr*1.6-hb-38);c.lineTo(44,-wr*1.6-hb-6);c.closePath();c.fill();
    c.fillStyle='#F5C400';for(const x of [-70,54])c.fillRect(x,-wr*1.6-hb+14,16,10);c.restore();
    // v into the page (the car drives away from us, round the turn)
    c.save();c.fillStyle='#ffffff';c.strokeStyle=INK;c.lineWidth=2.6;const vx=Gc[0]+n[0]*0+u[0]*0,vy=Gc[1];c.beginPath();c.arc(vx,vy,15,0,7);c.fill();c.stroke();
    c.beginPath();c.moveTo(vx-9,vy-9);c.lineTo(vx+9,vy+9);c.moveTo(vx+9,vy-9);c.lineTo(vx-9,vy+9);c.stroke();c.restore();
    sans(cfg.nofric||'no friction',E[0]-90,B0[1]+42,26,'#C0392B',1);
    // the answer (exercise reveal): mg and N, and N's horizontal part towards the centre
    VEC.length=0;
    if(st.rv>0){c.save();c.globalAlpha=st.rv;const NL=200,ML=NL*Math.cos(th);
      arrow(Gc[0],Gc[1],Gc[0],Gc[1]+ML,5,WGT,24);math('mg',Gc[0]+16,Gc[1]+ML-4,44,WGT,'left');
      arrow(Gc[0],Gc[1],Gc[0]+n[0]*NL,Gc[1]+n[1]*NL,5,NRM,24);math('N',Gc[0]+n[0]*NL*0.6+36,Gc[1]+n[1]*NL*0.6+8,46,NRM,'left');
      const T=[Gc[0]+n[0]*NL,Gc[1]+n[1]*NL];line(Gc[0],T[1],Gc[0],Gc[1]-40,1.8,NRM,[6,6]);arrow(Gc[0],T[1],T[0],T[1],4,NRM,20);   // N's horizontal part, to the centre
      sans(cfg.to_centre||'to the center',T[0]-16,T[1]+2,24,NRM,1,'right');c.restore();}
    // the asked result
    if(!cfg.hide_ask||(ANSWER.th&&(ANSWER.th.a??1)>0))ask('th','tan θ = ?',cfg.ask_x??735,cfg.ask_y??925,38);}   // hide_ask: no calculation in the hook, the result appears at Solve
};

// ---------------------------------------------------------------- conical pendulum (circular motion)
// A bob on a string of length L turns on a horizontal circle (seen slightly from above: an ellipse); the string sweeps a
// cone of half-angle theta. Only two forces: the tension T (yellow, along the string) and mg (green). T's horizontal part
// points to the axis: it makes the bob turn. st.rv (0..1): the answer drawn (on the bob, at the right of the cone).
const TNS='#D99000';
SYS.conical={
  geom(cfg){const th=(cfg.theta_deg??30)*Math.PI/180,P=[cfg.px??540,cfg.py??700],L=cfg.Lpx??420,r=L*Math.sin(th),h=L*Math.cos(th);
    return {th,P,L,r,h,C:[P[0],P[1]+h],ry:cfg.ry??62};},
  state(cfg,k){const G=this.geom(cfg),fk=cfg.freeze_k??1,x=Math.min(1,k/fk),e=fk<1?1-Math.pow(1-x,1.6):x,phi=2*Math.PI*(cfg.laps??1.5)*e;   // freeze_k: the bob slows to a stop at the right of the cone (the answer is drawn there)
    return {G,k,phi,rv:cfg._rv??0,B:[G.C[0]+G.r*Math.cos(phi),G.C[1]+G.ry*Math.sin(phi)]};},
  bodies(st){return {bob:st.B};},
  draw(cfg,st){const G=st.G,{th,P,L,r,C,ry}=G,B=st.B,front=Math.sin(st.phi)>0;
    // ceiling + pivot
    line(P[0]-120,P[1]-4,P[0]+120,P[1]-4,LW);for(let x=P[0]-110;x<=P[0]+120;x+=22)line(x,P[1]-4,x-16,P[1]-24,2.2);
    // the cone (faint), the axis, the circle (back half dashed lighter)
    line(P[0],P[1],C[0]-r,C[1],1.8,'rgba(22,24,28,0.30)',[8,7]);line(P[0],P[1],C[0]+r,C[1],1.8,'rgba(22,24,28,0.30)',[8,7]);
    line(P[0],P[1],P[0],C[1]+ry+40,2.2,SUB,[12,9]);sans(cfg.axis_label||'axis',P[0]+16,C[1]+ry+46,24,SUB,1,'left');
    c.save();c.strokeStyle='rgba(22,24,28,0.35)';c.lineWidth=2.4;c.setLineDash([9,8]);c.beginPath();c.ellipse(C[0],C[1],r,ry,0,Math.PI,2*Math.PI);c.stroke();
    c.setLineDash([]);c.strokeStyle=INK;c.beginPath();c.ellipse(C[0],C[1],r,ry,0,0,Math.PI);c.stroke();c.restore();
    // r, L, theta
    line(C[0],C[1],C[0]+r-6,C[1],2,SUB,[6,6]);math('r',C[0]+r/2,C[1]+46,42,INK);
    math('L',(P[0]+C[0]-r)/2-58,(P[1]+C[1])/2-10,42,INK,'right');
    c.save();c.lineWidth=2.4;c.strokeStyle=INK;c.beginPath();c.arc(P[0],P[1],80,Math.PI/2-th,Math.PI/2);c.stroke();c.restore();math('θ',P[0]+24,P[1]+120,42);
    // its trail, the string and the bob (the bob behind the axis is drawn before it would be hidden: keep it simple, always on top)
    c.save();c.strokeStyle='rgba(192,57,43,0.55)';c.lineWidth=4;c.beginPath();c.ellipse(C[0],C[1],r,ry,0,st.phi-0.75,st.phi-0.1);c.stroke();c.restore();
    line(P[0],P[1],B[0],B[1],3,INK);
    c.save();c.fillStyle='#C0392B';c.strokeStyle=INK;c.lineWidth=3;const br=front?30:26;c.beginPath();c.arc(B[0],B[1],br,0,7);c.fill();c.stroke();
    c.fillStyle='rgba(255,255,255,0.45)';c.beginPath();c.arc(B[0]-9,B[1]-10,8,0,7);c.fill();c.restore();
    c.save();c.fillStyle=INK;c.beginPath();c.arc(P[0],P[1],7,0,7);c.fill();c.restore();
    VEC.length=0;
    if(st.rv>0){c.save();c.globalAlpha=st.rv;const TL=210,u=[P[0]-B[0],P[1]-B[1]],n=Math.hypot(u[0],u[1]),d=[u[0]/n,u[1]/n],T=[B[0]+d[0]*TL,B[1]+d[1]*TL],ML=TL*Math.cos(th);
      arrow(B[0],B[1],B[0],B[1]+ML,5,WGT,24);math('mg',B[0]+18,B[1]+ML-6,44,WGT,'left');
      arrow(B[0],B[1],T[0],T[1],5,TNS,24);math('T',B[0]+d[0]*TL*0.55+30,B[1]+d[1]*TL*0.55+6,46,TNS,'left');
      line(B[0],T[1],B[0],B[1]-36,1.8,TNS,[6,6]);arrow(B[0],T[1],T[0],T[1],4,TNS,20);sans(cfg.to_center||'to the center',T[0]-14,T[1]-26,24,TNS,1,'right');c.restore();}
    if(!cfg.hide_ask||(ANSWER.th&&(ANSWER.th.a??1)>0))ask('th','tan θ = ?',cfg.ask_x??790,cfg.ask_y??860,38);}
};

// ---------------------------------------------------------------- apparent weight: a person on a scale in an elevator speeding up, going up
// The cabin rises (floor marks of the shaft scroll down, faster and faster: it accelerates); the scale shows "?? kg" until the
// answer, then N/g. Two forces on the person: mg (green) and N (blue, from the scale), N > mg. st.rv (0..1): the answer drawn.
SYS.elevator_scale={
  geom(cfg){return {X0:cfg.x0??340,X1:cfg.x1??740,Y0:cfg.y0??770,Y1:cfg.y1??1262,m:cfg.m??60,g:cfg.g??10,a:cfg.a??2};},
  state(cfg,k){const G=this.geom(cfg),T=cfg.duration??4.4,t=k*T;return {G,k,off:(cfg.v0??60)*t+0.5*(cfg.acc_px??70)*t*t,rv:cfg._rv??0};},
  bodies(st){return {person:[540,1025]};},
  draw(cfg,st){const G=st.G,{X0,X1,Y0,Y1}=G;
    // the shaft: two walls with floor marks scrolling down (the cabin goes up)
    const SB=cfg.shaft_bottom??1290,ST=cfg.shaft_top??700;for(const x of [X0-40,X1+40])line(x,ST,x,SB,LW*0.8,SUB);
    c.save();c.font='600 22px P, DJ';c.fillStyle=SUB;c.textAlign='right';
    for(let j=-2;j<9;j++){const y=640+((j*150+st.off)%1050+1050)%1050;if(y<ST||y>SB)continue;line(X0-40,y,X0-100,y,5,SUB);line(X1+40,y,X1+100,y,5,SUB);}c.restore();
    // the cable and the cabin
    line(540,ST,540,Y0,3,INK);c.save();c.fillStyle='#F2F0EA';c.strokeStyle=INK;c.lineWidth=LW;c.beginPath();c.rect(X0,Y0,X1-X0,Y1-Y0);c.fill();c.stroke();c.restore();
    // the acceleration, given in the question (up, speeding up)
    arrow(X1-62,1070,X1-62,900,5,INK,22);math('a',X1-46,930,42,INK,'left');
    sans(cfg.acc_label||'speeding up',X1-74,1104,21,SUB,1);
    // the person (a plain pictogram), 60 kg
    c.save();c.fillStyle='#8A9099';c.beginPath();c.arc(540,905,30,0,7);c.fill();c.beginPath();c.roundRect(500,942,80,170,22);c.fill();
    c.fillRect(512,1100,22,106);c.fillRect(546,1100,22,106);c.restore();
    sans(cfg.m_label||'you: 60 kg',X0+20,860,26,INK,1,'left');
    // the scale, its display on its front face
    c.save();c.fillStyle='#d9dde3';c.strokeStyle=INK;c.lineWidth=3;c.beginPath();c.roundRect(448,1206,184,56,9);c.fill();c.stroke();
    c.fillStyle='#1f2a24';c.beginPath();c.roundRect(486,1213,108,42,7);c.fill();c.restore();
    c.save();c.font='700 27px DJ, P';c.textAlign='center';c.textBaseline='middle';const shown=cfg._rv===undefined||st.rv>0.5;   // the solution (no _rv) already knows the answer
    c.fillStyle=shown?'#7CFFB2':'#9fb5a8';c.fillText(shown?(cfg.reading||'72 kg'):'?? kg',540,1235);c.restore();
    VEC.length=0;
    if(st.rv>0){c.save();c.globalAlpha=st.rv;const ML=150,NL=ML*(G.g+G.a)/G.g;
      arrow(540,1025,540,1025+ML,5,WGT,24);math('mg',560,1025+ML-6,44,WGT,'left');
      arrow(540,1025,540,1025-NL,5,NRM,24);math('N',560,1025-NL+30,46,NRM,'left');c.restore();}
    if(!cfg.hide_ask||(ANSWER.N&&(ANSWER.N.a??1)>0))ask('N','N = ?',cfg.ask_x??700,cfg.ask_y??735,38);}
};

const VEC=[];
const ANSWER={};
function ask(id,text,x,y,size=28,col='#7A4FD0'){const r=ANSWER[id];const a=r?clamp(r.a??1,0,1):0;
  if(a<1)sans(text,x,y,size,col,1-a);
  if(a>0){c.save();c.globalAlpha=a;c.font=`700 ${Math.round(size*1.15)}px P, DJ`;const w=c.measureText(r.text).width+28,h=size*1.15+20;
    c.fillStyle='#ffffff';c.strokeStyle='#6B3FC4';c.lineWidth=3;c.beginPath();c.roundRect(x-w/2,y-h/2,w,h,10);c.fill();c.stroke();c.restore();
    sans(r.text,x,y+1,Math.round(size*1.15),'#6B3FC4',a);}}
