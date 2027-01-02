// 2.5D characters for 2D Studio: a person made of painted flat layers that are moved by their own depth.
// The moves, the camera, the bubbles and the recording stay in index.html. This file gets "how the body is held" (p), adds breathing, gaze,
// blinking and living hands, and draws the layers. Arms and legs are one picture each and bend softly, like cloth, not like a hinge.
window.Rig25=(()=>{
const PI=Math.PI,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t,soft=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
const hash=n=>{const x=Math.sin(n*127.1+11.7)*43758.5453;return x-Math.floor(x)};
const wob=(t,s)=>(Math.sin(t+s)+Math.sin(t*1.618+s*2.1)+Math.sin(t*.47+s*3.7))/3; // slow, never repeats soon, the same at the same time
const EYE=[18.6,5];
// How one body differs from another. These are the sizes of Bapi, a boy of 10; a character's json may give its own in "rig".
// shx, shy: shoulder; legx: hip joint; head, eye, hand, mouth: scale; lid: how far the eyes are closed at rest; stride: short steps in a long skirt; stoop: bent forward;
// from: where the leg picture starts; sk0, sk1: top and hem of the skirt, from the hip; tall: what is worn above the hair; lashes, gap (a missing tooth), seam (the sleeve starts at a clear edge, as under a waistcoat): 1 or 0
const RIG={thigh:[70,30,110],shin:[66,30,110],sole:[14,8,20],torso:[118,70,170],up:[56,30,80],fore:[52,30,80],shx:[38,20,60],shy:[-98.5,-150,-50],legx:[17.5,6,34],head:[1,.6,1.3],eye:[1,.6,1.3],hand:[1,.7,1.4],mouth:[1,.6,1.4],lid:[0,0,.4],stride:[1,.2,1],stoop:[0,-.3,.3],from:[26,-20,60],sk0:[-20,-90,40],sk1:[80,20,180],tall:[0,0,60],lashes:[0,0,1],gap:[0,0,1],seam:[0,0,1]};
const RIG0=Object.fromEntries(Object.entries(RIG).map(([k,v])=>[k,v[0]]));
const NEED=['face','hair','body','palm','back','arm_l','arm_r','leg_l','leg_r'];

// ---------- pictures: smaller copies are kept, so that small drawings are smooth and quick ----------
const SMALL=new WeakMap();
function fit(im,px){let l=SMALL.get(im);if(!l)SMALL.set(im,l=[im]);let i=0;while(im.naturalWidth/2**(i+1)>=px*.98&&i<4){i++;if(!l[i]){const a=l[i-1],c=document.createElement('canvas');c.width=Math.max(1,Math.round((a.naturalWidth||a.width)/2));c.height=Math.max(1,Math.round((a.naturalHeight||a.height)/2));const g=c.getContext('2d');g.imageSmoothingQuality='high';g.drawImage(a,0,0,c.width,c.height);l[i]=c}}return l[i]}
const BUF={};const buf=(k,w,h)=>{const c=BUF[k]||(BUF[k]=document.createElement('canvas'));if(c.width<w||c.height<h){c.width=Math.max(w,c.width);c.height=Math.max(h,c.height)}const g=c.getContext('2d');g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';g.clearRect(0,0,w,h);g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';return g};

// ---------- the small movements of a living person ----------
function gaze(t,talk){const L=1.55,k=Math.floor(t/L),spot=i=>{if(hash(i)<.45+talk*.35)return[0,0];return[(hash(i+.3)*2-1)*.9,(hash(i+.6)*2-1)*.5+.05]},at=t-k*L-hash(k+.9)*.8,a=spot(k-1),b=spot(k),e=soft(0,.08,at),h=soft(-.05,.6,at);
  return{x:lerp(a[0],b[0],e),y:lerp(a[1],b[1],e),hx:lerp(a[0],b[0],h),hy:lerp(a[1],b[1],h),far:Math.hypot(a[0]-b[0],a[1]-b[1]),at}}
function blinkAt(t){const L=2.9,k=Math.floor(t/L),one=x=>x<0||x>.26?0:x<.08?soft(0,.08,x):1-soft(.11,.26,x),x=t-k*L-hash(k+.17)*2.2;return Math.max(one(x),hash(k+.71)<.22?one(x-.32):0)}
function life(p){const t=p.T||0,talk=p.talkA||0,g=gaze(t,talk),look=clamp(1-Math.hypot(p.lookX||0,p.lookY||0),0,1),
    still=(p.riding?0:1)*(1-clamp(p.sitK||0,0,1))*(1-clamp((Math.abs((p.hL||0)+.05)+Math.abs((p.hR||0)-.05)+Math.abs(p.kL||0)+Math.abs(p.kR||0))*5+(p.lift||0)/12,0,1));
  return{t,talk,g,look,still,breath:Math.sin(t*1.75),dx:wob(t*.45,1.3)*6.5*still,blink:p.zzz>0?0:Math.max(blinkAt(t),g.far>.8&&look>.5&&g.at>0&&g.at<.16?.75:0),
    yaw:wob(t*.8,2)*.10+g.hx*look*.24,pitch:wob(t*.7,5)*.10+g.hy*look*.22+talk*.16*Math.sin(t*3.9)*Math.sin(t*1.3),tilt:wob(t*.55,7)*.03+talk*.045*wob(t*1.9,3)}}

// ---------- hands ----------
// fingers from the first to the little one: how far each is closed (0 straight, 1 in the fist), how far they stand apart; the thumb: along, across or up; the side you see
const GRIP={relax:{c:[.20,.26,.32,.38],s:.10,th:[.30,.35],v:0},open:{c:[.02,0,.02,.05],s:1,th:[1,0],v:1},flat:{c:[.03,.03,.03,.04],s:.0,th:[.25,.05],v:1},fist:{c:[1,1,1,1],s:0,th:[.2,1],v:1},loose:{c:[.58,.64,.68,.72],s:0,th:[.35,.6],v:0},
  point:{c:[0,.95,1,1],s:0,th:[.3,.9],v:1},thumb:{c:[1,1,1,1],s:0,th:[1.25,-.15],v:1},hold:{c:[.5,.54,.57,.6],s:.1,th:[.6,.5],v:1},hips:{c:[.16,.16,.2,.26],s:.35,th:[.9,.1],v:0},scratch:{c:[.42,.45,.48,.5],s:.5,th:[.6,.3],v:0},wiggle:{c:[.2,.2,.2,.2],s:.7,th:[.8,.1],v:1},
  count1:{c:[0,1,1,1],s:.2,th:[.2,1],v:1},count2:{c:[0,0,1,1],s:1.2,th:[.2,1],v:1},count3:{c:[0,0,0,1],s:1,th:[.2,1],v:1},count4:{c:[0,0,0,0],s:.9,th:[.1,1],v:1},count5:{c:[0,0,0,0],s:1.1,th:[1.1,0],v:1}};
const FING=[[5.0,14.4,14.4,2.15,.20],[1.75,15.6,16.0,2.2,.055],[-1.75,15.3,15.0,2.12,-.085],[-5.0,13.6,11.8,1.9,-.25]];
// a soft round finger: strokes from the dark edge to the light middle, each a little nearer to the light
function tube(g,pts,r,skin,lx,ly,dim=0){const go=(w,c,o)=>{g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.moveTo(pts[0][0]+lx*o,pts[0][1]+ly*o);for(let i=1;i<pts.length-1;i++)g.quadraticCurveTo(pts[i][0]+lx*o,pts[i][1]+ly*o,(pts[i][0]+pts[i+1][0])/2+lx*o,(pts[i][1]+pts[i+1][1])/2+ly*o);const e=pts[pts.length-1];g.lineTo(e[0]+lx*o,e[1]+ly*o);g.stroke()};
  g.lineCap=g.lineJoin='round';go(r*2+.75,'rgba(70,30,16,.40)',0);go(r*2,skin[1],0);for(let i=1;i<=7;i++){g.globalAlpha=.26;go(r*(2-i*.14),skin[2],.035*i*r)}for(let i=0;i<8;i++){g.globalAlpha=.15*(1-dim);go(r*(1.15-i*.13),skin[3],(.24+.025*i)*r)}g.globalAlpha=.16*(1-dim);go(r*.34,skin[4],.44*r);g.globalAlpha=1}
function hand(g,D,P,ang,side,now,L){const{sk}=D,a=GRIP.relax,b=GRIP[now.name]||a,o=GRIP.open,k=now.k,tk=now.talk,t=L.t,n=side>0?1:0,mix=(x,y,z)=>lerp(lerp(x,z,tk*.85),y,k),free=1-k*(now.name==='open'?.3:now.name==='relax'?0:.8);
  const v=clamp(mix(now.up,Math.max(b.v,now.up*(b.v?1:0)),1),0,1),mb=-side,mp=side;let m=lerp(mb,mp,soft(.15,.85,v));
  if(now.name==='thumb'&&k>.5)m=Math.sin(ang)*-1>0?-Math.abs(m):Math.abs(m);   // the thumb always looks up
  if(Math.abs(m)<.30)m=m<0?-.30:.30;const palm=v>=.5;
  const spread=mix(a.s,b.s,o.s)+.16*wob(t*.9,n*3+4)*free,c=i=>clamp(mix(a.c[i],b.c[i],o.c[i])+(.10*wob(t*1.25,i*.9+n*5)+.07*Math.max(0,wob(t*.9,i*2.3+n)))*free+(now.name==='wiggle'?k*.38*(.5+.5*Math.sin(t*9-i*1.05)):0),-.03,1);
  g.save();g.translate(P[0],P[1]);g.rotate(-ang+(.10*wob(t*.8,n*4+1)+(tk>0?tk*.22*Math.sin(t*5.2+n):0))*(1-k*.7)*1);g.scale(m*D.r.rig.hand,D.r.rig.hand);
  // where the light comes from, seen from the hand
  const wx=-.55,wy=-.75,ca=Math.cos(ang),sa=Math.sin(ang),lx=(wx*ca-wy*sa)*Math.sign(m),ly=wx*sa+wy*ca,F=FING.map(([x,y,l,r,fan],i)=>{const cv=c(i),th=[1.22*cv,2.62*cv,3.5*cv],seg=[.45,.31,.24],fa=fan*(.30+.85*spread)+(palm?0:-.14*cv);let q=[x*(.88+.12*spread),y-1.5],pts=[[q[0],q[1]-2.5],q],f=fa;
      seg.forEach((s,j)=>{const w=l*s*Math.cos(th[j]);f+=palm?0:-.20*cv;q=[q[0]+Math.sin(f)*w,q[1]+Math.cos(f)*w+(cv>.8&&j?-.3:0)];pts.push(q)});return{pts,r,cv,f,i}});
  const one=u=>{tube(g,u.pts,u.r,sk,lx,ly,clamp(u.cv*.3,0,.3));const e=u.pts[u.pts.length-1],d=u.pts[u.pts.length-2];if(!palm&&u.cv<.6){const an=Math.atan2(e[1]-d[1],e[0]-d[0]);g.save();g.translate(e[0],e[1]);g.rotate(an);g.fillStyle='rgba(120,62,38,.55)';g.beginPath();g.ellipse(.1,0,1.75,1.32,0,0,7);g.fill();g.fillStyle='#e6b294';g.beginPath();g.ellipse(.15,0,1.5,1.08,0,0,7);g.fill();g.fillStyle='rgba(255,240,225,.6)';g.beginPath();g.ellipse(-.1,-.25,.7,.3,0,0,7);g.fill();g.restore()}
    else if(palm&&u.cv<.5){g.strokeStyle='rgba(112,52,30,.42)';g.lineWidth=.42;for(const j of[2,3]){const q=u.pts[j],pr=u.pts[j-1],an=Math.atan2(q[1]-pr[1],q[0]-pr[0]);g.save();g.translate(q[0],q[1]);g.rotate(an);g.beginPath();g.moveTo(-.1,-u.r*.72);g.quadraticCurveTo(.5,0,-.1,u.r*.72);g.stroke();g.restore()}}};
  F.filter(u=>!(palm&&u.cv>.55)).reverse().forEach(one);D.pic(g,palm?'palm':'back');
  const late=F.filter(u=>palm&&u.cv>.55);if(late.length){g.fillStyle='rgba(80,34,18,.28)';for(const u of late){g.beginPath();g.ellipse(u.pts[1][0],9.5,3.2,5.4,0,0,7);g.fill()}late.reverse().forEach(one)}
  const[out,over]=[mix(a.th[0],b.th[0],o.th[0])+.10*wob(t*1.05,n*3+2)*free+(now.name==='wiggle'?k*.2*Math.sin(t*9+1):0),mix(a.th[1],b.th[1],o.th[1])],A=lerp(.10+.78*out,-.55,clamp(over,0,1)),B=lerp(A-.25,-1.25,clamp(over,0,1)),j0=[5.4,4.6],j1=[j0[0]+Math.sin(A+.25)*6.4,j0[1]+Math.cos(A+.25)*6.4*(1-.25*Math.max(0,over))],j2=[j1[0]+Math.sin(lerp(A,B,.4))*5.2,j1[1]+Math.cos(lerp(A,B,.4))*5.2],j3=[j2[0]+Math.sin(B)*4.2,j2[1]+Math.cos(B)*4.2];
  if(out>1.1){j1[1]-=3*(out-1.1)*6;j2[1]-=3.4*(out-1.1)*9;j3[1]-=3.6*(out-1.1)*12}
  tube(g,[j0,j1,j2,j3],2.5,sk,lx,ly);const an=Math.atan2(j3[1]-j2[1],j3[0]-j2[0]);if(!palm||over>.5){g.save();g.translate(j3[0],j3[1]);g.rotate(an);g.fillStyle='#dfa887';g.beginPath();g.ellipse(.3,-.2,1.6,1.15,0,0,7);g.fill();g.restore()}
  g.restore()}

// ---------- limbs ----------
// draws a limb picture in thin slices along a soft curve: l1 and l2 long, held at angles a1 and a2 (0 hangs down). Gives the end back
function bend(g,D,name,S,a1,a2,l1,l2,from,to,wide=1,cloth=0){const[im,ax,ay,w]=D.get(name),h=w*(im.naturalHeight||im.height)/(im.naturalWidth||im.width),pic=fit(im,w*D.px),iw=pic.naturalWidth||pic.width,ih=pic.naturalHeight||pic.height,R=13,da=a2-a1,at=s=>a1+da*soft(l1-R,l1+R,s);
  let x=S[0]+Math.sin(a1)*from,y=S[1]+Math.cos(a1)*from,end=null;const pts=[],go=(s,ds)=>{const a=at(s+ds/2);pts.push([s,x,y,a,ds]);x+=Math.sin(a)*ds;y+=Math.cos(a)*ds};
  const n=Math.max(1,Math.ceil(Math.abs(da)*(cloth?40:16))),b0=l1-R,b1=l1+R;go(from,b0-from);for(let i=0;i<n;i++)go(b0+(b1-b0)*i/n,(b1-b0)/n);end=[x+Math.sin(a2)*(l1+l2-b1),y+Math.cos(a2)*(l1+l2-b1)];go(b1,to-b1);
  for(const[s,px,py,a,ds]of pts){const sy=(ay*h+s)/h*ih,over=.5+Math.abs(da)*.9+(cloth?w*.5*Math.abs(da)/n:0),sh=(ds+over)/h*ih;if(sy+sh<0||sy>ih)continue;const y0=Math.max(0,sy),y1=Math.min(ih,sy+sh);if(y1-y0<.01)continue;
    g.save();g.translate(px,py);g.rotate(-a);g.drawImage(pic,0,y0,iw,y1-y0,-ax*w*wide,(y0-sy)/ih*h,w*wide,(y1-y0)/ih*h);g.restore()}
  return{end,a:a2}}
function knee(H,F,l1,l2,dir){const dx=F[0]-H[0],dy=F[1]-H[1],d=clamp(Math.hypot(dx,dy),5,l1+l2-.01),a=Math.atan2(dx,dy),b=Math.acos(clamp((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1)),a1=a+dir*b,K=[H[0]+Math.sin(a1)*l1,H[1]+Math.cos(a1)*l1];return[a1,Math.atan2(F[0]-K[0],F[1]-K[1])]}

// ---------- the whole body in numbers ----------
function pose(p,R=RIG0){const{thigh:THIGH,shin:SHIN,sole:SOLE,torso:TORSO}=R,L=life(p),f=clamp(p.facing||0,-1,1),af=Math.abs(f),st=lerp(R.stride,1,clamp(p.sitK||0,0,1)),hs=[(p.hL||0)*st,(p.hR||0)*st],ks=[(p.kL||0)*st,(p.kR||0)*st],drop=i=>THIGH*Math.cos(hs[i])+SHIN*Math.cos(hs[i]+ks[i]);
  let hipY=-(p.lift||0)-Math.max(drop(0),drop(1))-SOLE+(p.riding?13:0);const legX=[-R.legx,R.legx].map(x=>x*(1-.35*af)),feet=[0,1].map(i=>[legX[i]+THIGH*Math.sin(hs[i])+SHIN*Math.sin(hs[i]+ks[i]),hipY+drop(i)]),hip=[L.dx,hipY+.35*L.still+Math.abs(L.dx)*.03];
  const legs=[0,1].map(i=>{const H=[legX[i]+hip[0],hip[1]];if(L.still>.01){const[a,b]=knee(H,feet[i],THIGH,SHIN,f>.3?1:f<-.3?-1:i?1:-1),w=L.still;return{H,a1:lerp(hs[i],a,w),a2:lerp(hs[i]+ks[i],b,w)}}return{H,a1:hs[i],a2:hs[i]+ks[i]}});
  const lean=(p.lean||0)+R.stoop*(Math.abs(f)>.05?f:.35)-L.dx*.0045+wob(L.t*.6,9)*.008+(p.sway||0)*.5,cs=Math.cos(lean),sn=Math.sin(lean),high=1-(p.bob||0)*.005+L.breath*.0045-(p.squash||0)*.03+(p.stretch||0),at=(x,y)=>[hip[0]+x*cs-y*high*sn,hip[1]+x*sn+y*high*cs];
  const arms=[-1,1].map(s=>{const i=s>0,a=i?p.sR:p.sL,e=i?p.eR:p.eL,a0=.12*s,e0=-.1*s,rest=1-soft(.05,.45,Math.abs(a-a0)+Math.abs(e-e0)),t=L.t,n=i?1:0;let u=a,w=e;
      u=lerp(u,s*(.135+.014*L.breath+.035*wob(t*.9,n*4)),rest);w=lerp(w,-s*(.16+.06*wob(t*.8,n*5+2)),rest);
      const tk=rest*L.talk*soft(-.35,.35,wob(t*1.15,n*2.6+.4)+(i?.12:-.05)),beat=.5*Math.sin(t*5.2+n)+.5*Math.sin(t*3.1+n*2);u=lerp(u,s*(.30+.07*beat),tk);w=lerp(w,s*(1.55+.28*beat),tk);
      const gr=p[i?'gripR':'gripL']||(p.thumb>.05&&i?['thumb',p.thumb]:null);if(gr&&gr[0]==='thumb'){u=lerp(u,s*.42,gr[1]);w=lerp(w,-s*2.05,gr[1])}
      const S=at((s*R.shx)*(1-.16*af)+f*3,R.shy-(p.shrug||0)*.55-L.breath*.5),a1=u+lean,a2=u+w+lean;
      return{s,S,a1,a2,hold:{name:gr?gr[0]:'relax',k:gr?gr[1]:0,talk:tk,up:soft(.15,.75,-Math.cos(a2))}}});
  const q=clamp(f*.78+(p.shake||0)*.055+(p.lookX||0)*.30+L.yaw,-1,1),w=clamp((p.nod||0)*.075+(p.lookY||0)*.42+L.pitch,-1,1),N=at(0,-TORSO-2),ha=(lean-R.stoop*f)*.55+(p.headTilt||0)+L.tilt+(p.sway||0)*.3;
  return{R,L,f,af,hip,legs,lean,high,at,arms,yaw:q,pitch:w,N,ha,shrug:(p.shrug||0)*.25}}
function joints(p,r){if(r&&r.rig.goat)return goatJoints(p);const R=(r&&r.rig)||RIG0,{thigh:THIGH,shin:SHIN,up:UP,fore:FORE}=R,o=pose(p,R),J={hipY:o.hip[1],neck:o.N};o.legs.forEach((l,i)=>{J['hip'+i]=l.H;J['knee'+i]=[l.H[0]+Math.sin(l.a1)*THIGH,l.H[1]+Math.cos(l.a1)*THIGH];J['foot'+i]=[J['knee'+i][0]+Math.sin(l.a2)*SHIN,J['knee'+i][1]+Math.cos(l.a2)*SHIN]});
  o.arms.forEach((a,i)=>{J['sh'+i]=a.S;J['el'+i]=[a.S[0]+Math.sin(a.a1)*UP,a.S[1]+Math.cos(a.a1)*UP];J['hand'+i]=[J['el'+i][0]+Math.sin(a.a2)*FORE,J['el'+i][1]+Math.cos(a.a2)*FORE]});J.head=[o.N[0]+Math.sin(o.ha)*52*R.head,o.N[1]-Math.cos(o.ha)*52*R.head];return J}

// ---------- face ----------
const FEEL={happy:{c:.85,o:0,lid:.10,low:.34,brow:.25},laugh:{c:1,o:.75,lid:0,low:0,arch:1,brow:.45},surprised:{c:0,o:.62,r:.85,lid:-.24,low:0,brow:1},angry:{c:-.55,o:0,lid:.20,low:.15,brow:-.35,ang:1},sad:{c:-.8,o:0,lid:.20,low:0,brow:.15,ang:-.9},scared:{c:-.45,o:.22,lid:-.16,low:0,brow:.7,ang:-.6}};
function eye(g,D,s,o,gx,gy,far,arch){g.save();g.scale(far*(s<0?-1:1),1);const W=10.2,up=7.3*o,lo=5.5*Math.min(1,o*1.5)*D.low,sg=s<0?-1:1,C=.9;
  // closed, or laughing
  const lash=(yc,yo,th)=>{g.fillStyle=D.r.lash;g.beginPath();g.moveTo(-W,C+.5);g.bezierCurveTo(-W*.55,yc-th*.5,W*.35,yc-th,W+.4,-C-.2+yo);g.lineTo(W+1.9,-C-1.7+yo);g.bezierCurveTo(W*.45,yc-th*2.2,-W*.5,yc-th*1.6,-W,C+.5);g.fill()};
  if(o<.10){g.strokeStyle=D.r.lash;g.lineCap='round';g.lineWidth=1.5;g.beginPath();g.moveTo(-W,2);g.quadraticCurveTo(0,arch?-7.5:7.2,W,arch?1.6:1.2);g.stroke();g.globalAlpha=.35;g.lineWidth=.8;g.strokeStyle='#4a2414';g.beginPath();g.moveTo(-W*.7,arch?4.2:6.2);g.quadraticCurveTo(0,arch?1:9.4,W*.8,arch?4:5.6);g.stroke();g.restore();return}
  const top=-up*1.33,bot=lo*1.33+.4,tilt=D.ang||0,shape=()=>{g.beginPath();g.moveTo(-W,C);g.bezierCurveTo(-W*.62,top+2.4*Math.max(0,tilt),W*.30,top+2.4*Math.max(0,-tilt)*.8,W,-C+2*Math.max(0,-tilt));g.bezierCurveTo(W*.55,bot,-W*.45,bot+.6,-W,C);g.closePath()};
  g.save();shape();g.clip();let q=g.createLinearGradient(0,-8,0,7);q.addColorStop(0,'#a8978c');q.addColorStop(.38,'#e6dcd2');q.addColorStop(1,'#f6efe7');g.fillStyle=q;g.fillRect(-12,-12,24,24);
  q=g.createRadialGradient(-W,C,0,-W,C,5);q.addColorStop(0,'rgba(196,110,92,.75)');q.addColorStop(1,'rgba(196,110,92,0)');g.fillStyle=q;g.fillRect(-12,-12,24,24);
  const ix=gx*4.3*sg,iy=gy*2.9-.5;g.save();g.translate(ix,iy);g.scale(sg*(1-.10*Math.abs(gx)),1);D.pic(g,'iris');g.restore();
  q=g.createLinearGradient(0,top*.75,0,top*.75+6.5);q.addColorStop(0,'rgba(40,18,10,.62)');q.addColorStop(1,'rgba(40,18,10,0)');g.fillStyle=q;g.fillRect(-12,-12,24,24);
  g.fillStyle='rgba(255,255,255,.96)';g.beginPath();g.ellipse(ix*.82-2.0*sg,iy-2.3,1.55,1.75,.3,0,7);g.fill();g.fillStyle='rgba(255,236,210,.55)';g.beginPath();g.ellipse(ix*.9+2.3*sg,iy+2.5,1.15,.8,-.5,0,7);g.fill();g.restore();
  g.strokeStyle='rgba(96,44,26,.62)';g.lineWidth=.62;g.lineCap='round';g.beginPath();g.moveTo(W,-C+2*Math.max(0,-tilt));g.bezierCurveTo(W*.55,bot,-W*.45,bot+.6,-W,C);g.stroke();
  g.strokeStyle='rgba(255,214,186,.35)';g.lineWidth=.5;g.beginPath();g.moveTo(W*.7,bot*.52+.9);g.quadraticCurveTo(0,bot*.80+1.3,-W*.7,bot*.55+1.3);g.stroke();
  // the upper lashes: thin inside, thick outside
  g.fillStyle=D.r.lash;g.beginPath();const t1=top+2.4*Math.max(0,tilt),t2=top+2.4*Math.max(0,-tilt)*.8,ye=-C+2*Math.max(0,-tilt);g.moveTo(-W-.2,C+.2);g.bezierCurveTo(-W*.62,t1,W*.30,t2,W,ye);g.lineTo(W+2.0,ye-1.7);g.bezierCurveTo(W*.42,t2-2.5,-W*.60,t1-1.7,-W-.2,C+.2);g.fill();
  if(D.r.rig.lashes){g.strokeStyle=D.r.lash;g.lineWidth=.75;for(const[u,l,d]of[[.99,2.5,.05],[.84,2.6,.50],[.66,2.2,.90]]){const x=lerp(-W*.1,W+1.4,u),y=lerp(t2*.78,ye-1.2,soft(.35,1,u));g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+l*.6*Math.cos(d),y-l*.15-l*.5*Math.sin(d),x+l*Math.cos(d),y-l*.35-l*Math.sin(d));g.stroke()}}g.restore()}
function mouth(g,D,c,o,r,far){const W=lerp(10.6+c*1.5,6.2,r)*(1-.12*o)*far,yc=-c*3.0,mid=c*2.0,yU=mid-o*3.0*(1+r*.3),yL=mid+o*12.5+.15,lipU=2.5+.5*r,lipL=3.5+.6*r-Math.max(0,c)*.5,U=2*yU-yc,V=2*yL-yc;
  const line=(y,rev)=>rev?g.bezierCurveTo(W*.55,lerp(yc,y,.72),-W*.55,lerp(yc,y,.72),-W,yc):g.bezierCurveTo(-W*.55,lerp(yc,y,.72),W*.55,lerp(yc,y,.72),W,yc);
  let q=g.createRadialGradient(0,yL+lipL+2.6,0,0,yL+lipL+2.6,8);q.addColorStop(0,'rgba(96,42,24,.42)');q.addColorStop(1,'rgba(96,42,24,0)');g.save();g.scale(1,.42);g.translate(0,(yL+lipL+2.6)*(1/.42-1));g.fillStyle=q;g.fillRect(-12,yL+lipL-9,24,24);g.restore();
  if(o>.03){g.save();g.beginPath();g.moveTo(-W,yc);line(U);line(V,1);g.closePath();g.clip();q=g.createLinearGradient(0,yU,0,yL);q.addColorStop(0,'#2a0a0a');q.addColorStop(1,'#6e2420');g.fillStyle=q;g.fillRect(-16,-16,32,40);
    g.fillStyle='#c9665f';g.beginPath();g.ellipse(0,yL+1.0,W*.62,4.0*Math.min(1,o*2),0,0,7);g.fill();g.fillStyle='rgba(255,190,175,.35)';g.beginPath();g.ellipse(-1,yL-1.0,W*.34,1.1,0,0,7);g.fill();
    q=g.createLinearGradient(0,yU,0,yU+3.4);q.addColorStop(0,'#cfc0ae');q.addColorStop(.5,'#f7f0e4');g.fillStyle=q;g.beginPath();g.moveTo(-W*.82,-16);g.lineTo(-W*.82,yU+1.6);g.quadraticCurveTo(0,yU+lerp(3.9,2.2,r)+.5,W*.82,yU+1.6);g.lineTo(W*.82,-16);g.fill();
    g.strokeStyle='rgba(120,80,60,.22)';g.lineWidth=.35;for(const x of[-5.1,-2.6,0,2.6,5.1]){g.beginPath();g.moveTo(x*far,yU-3);g.lineTo(x*far,yU+3);g.stroke()}if(D.r.rig.gap){g.fillStyle='#31100e';g.beginPath();g.roundRect(.2,yU-3,2.5,lerp(3.9,2.2,r)+4.6,.6);g.fill()}g.restore()}
  // upper lip with its bow, then the fuller lower lip
  q=g.createLinearGradient(0,yU-lipU-1,0,yU+.6);q.addColorStop(0,'#b0634a');q.addColorStop(1,'#8a3f30');g.fillStyle=q;g.beginPath();g.moveTo(-W,yc);g.bezierCurveTo(-W*.6,lerp(yc,U,.55)-lipU*.9,-W*.28,yU-lipU*1.25,-1.5,yU-lipU*1.02);g.quadraticCurveTo(0,yU-lipU*.62,1.5,yU-lipU*1.02);g.bezierCurveTo(W*.28,yU-lipU*1.25,W*.6,lerp(yc,U,.55)-lipU*.9,W,yc);line(U,1);g.fill();
  q=g.createLinearGradient(0,yL-.5,0,yL+lipL+.4);q.addColorStop(0,'#a3523f');q.addColorStop(.45,'#c67860');q.addColorStop(1,'#a2573f');g.fillStyle=q;g.beginPath();g.moveTo(-W*.96,yc+.15);line(V);{const y=yc+(yL+lipL-yc)*1.38;g.bezierCurveTo(W*.62,y,-W*.62,y,-W*.96,yc+.15)}g.fill();
  g.fillStyle='rgba(255,214,190,.34)';g.beginPath();g.ellipse(-1.2,yL+lipL*.48,W*.30,lipL*.20,0,0,7);g.fill();
  g.strokeStyle='rgba(66,22,16,.85)';g.lineWidth=o>.03?.45:.85;g.lineCap='round';g.beginPath();g.moveTo(-W-.5,yc-.2);line(U);g.stroke();
  for(const s of[-1,1]){q=g.createRadialGradient(s*(W+.6),yc,0,s*(W+.6),yc,2.6);q.addColorStop(0,'rgba(84,34,20,.55)');q.addColorStop(1,'rgba(84,34,20,0)');g.fillStyle=q;g.beginPath();g.arc(s*(W+.6),yc,2.6,0,7);g.fill()}}
function head(g,D,o,p){const L=o.L,q=o.yaw,w=o.pitch,aq=Math.abs(q),k=p.feel?clamp(p.feelA??1,0,1):0,F=FEEL[p.feel]||{},fv=n=>(F[n]||0)*k,at=(x,y,d,fn,sx=1,r=0,sy=1)=>{g.save();g.translate(x+q*d,y+w*d*.5);if(r)g.rotate(r);if(sx!==1||sy!==1)g.scale(sx,sy);fn();g.restore()};
  const talk=clamp(p.mouth||0,0,1),rnd=p.talkA?soft(-.2,.7,Math.sin(L.t*6.3)+.6*Math.sin(L.t*10.1))*.75:0,laugh=p.feel==='laugh'?k:0,open=clamp(Math.max(talk*(p.loud?1:.72)*(laugh?0:1),fv('o')*(p.feel==='laugh'?.55+.45*Math.max(talk,.4):1)),0,1.1),sm=p.smile||0,cur=clamp(Math.abs(sm)>.05?sm:lerp(.34-.1*(p.talkA||0),F.c??.34,k),-1,1.1);
  for(const s of[-1,1]){const far=s*q>0;at(s*42.5-(far?q*9:-q*1.5),4,0,()=>D.pic(g,s<0?'ear_l':'ear_r'),far?1-.45*aq:1+.10*aq,0)}
  at(0,0,1.6,()=>D.pic(g,'face'),1-.035*aq,0,1+open*.028);
  for(const s of[-1,1]){const fx=1-.20*s*q;at(s*EYE[0]*(1-.06*aq),EYE[1],8,()=>{D.pic(g,s<0?'lids_l':'lids_r');D.low=1-fv('low')-(sm>0?sm*.25:0);D.ang=fv('ang')||p.browAng*.8||0;
      const given=s<0?p.eyeL:p.eyeR,e0=clamp((given??1)-fv('lid')-Math.max(0,(p.lookY||0)+L.g.y*L.look)*.16-.02-D.r.rig.lid,0,1.3)*(1-L.blink),e=F.arch&&k>.4?lerp(e0,0,soft(.4,.8,k)):e0;
      g.scale(1.10*D.r.rig.eye,1.12*D.r.rig.eye);eye(g,D,s,e,clamp((p.lookX||0)*.85+L.g.x*L.look*.85-L.yaw*.9*(1-Math.abs(p.lookX||0)),-1,1),clamp((p.lookY||0)*.8+L.g.y*L.look*.8-L.pitch*.6,-1,1),fx,F.arch&&k>.4)})}
  at(0,0,8.5,()=>D.pic(g,'mark'));const br=Math.max(p.brow||0,fv('brow'))+Math.min(0,fv('brow'))+L.talk*(.14+.26*Math.max(0,wob(L.t*2.3,4)))-L.blink*.12,ba=p.browAng||fv('ang');
  for(const s of[-1,1])at(s*(EYE[0]+.6-ba*1.0)*(1-.05*aq),EYE[1]-14.2-br*4.6+Math.max(0,ba)*2.6,8.6,()=>D.pic(g,s<0?'brow_l':'brow_r'),1-.16*s*q,-s*ba*.26);
  at(0,29.5,9.2,()=>{const k=D.r.rig.mouth;if(k!==1)g.scale(k,k);mouth(g,D,cur,open,Math.max(rnd*(talk>.05?1:0),fv('r')),1-.10*aq)},1-.0*aq);if(D.r.layers.tache)at(0,23.5-open*1.6,10.4,()=>D.pic(g,'tache'),1-.09*aq,0,1+.05*cur);at(0,0,12.5,()=>D.pic(g,'nose'),1-.08*aq);if(D.r.layers.specs)at(0,EYE[1]+1.5,11.5,()=>D.pic(g,'specs'),1-.05*aq);
  // the fringe throws a soft shadow and swings a little behind the head
  at(0,0,4.6,()=>D.pic(g,'hair'),1+.01*aq,wob(L.t*1.1,6)*.008-(p.shake||0)*.004)}

// ---------- drawing ----------
// I: pictures by layer name, r: what the character's file says. Feet at (p.x, ground). Gives back where the top of the head is
function draw(ctx,I,r,p,s,ground){if(r.rig.goat)return goat(ctx,I,r,p,s,ground);if(NEED.some(k=>!I[k])||Object.keys(r.layers).some(k=>!I[k]))return null;const R=r.rig,{thigh:THIGH,shin:SHIN,sole:SOLE,torso:TORSO,up:UP,fore:FORE,head:HD}=R,skirt=r.layers.skirt,high=Math.max(470,THIGH+SHIN+TORSO+UP+FORE+108);const T=ctx.getTransform(),kx=Math.hypot(T.a,T.b)*s,px=x=>T.a*(p.x+x*s)+T.c*ground+T.e,X0=Math.max(0,Math.floor(px(-215))),X1=Math.min(ctx.canvas.width,Math.ceil(px(215))),yy=y=>T.d*(ground+y*s)+T.b*p.x+T.f,Y0=Math.max(0,Math.floor(yy(-high-(p.lift||0)))),Y1=Math.min(ctx.canvas.height,Math.ceil(yy(30))),w=X1-X0,h=Y1-Y0,o=pose(p,R),L=o.L;
  const top=()=>{const d=-122*HD-R.tall;return{x:o.N[0]-Math.sin(o.ha)*d,y:o.N[1]+Math.cos(o.ha)*d}};
  // shadow on the ground: wide and soft, and darker right under each foot
  const air=clamp(1-(p.lift||0)/260,.25,1);ctx.save();ctx.translate(p.x,ground);ctx.scale(s,s*.2);const blob=(x,y,rr,a)=>{const q=ctx.createRadialGradient(x,y,0,x,y,rr);q.addColorStop(0,`rgba(40,20,14,${a})`);q.addColorStop(.55,`rgba(40,20,14,${a*.42})`);q.addColorStop(1,'rgba(40,20,14,0)');ctx.fillStyle=q;ctx.beginPath();ctx.arc(x,y,rr,0,7);ctx.fill()};
  const feet=o.legs.map(l=>[l.H[0]+Math.sin(l.a1)*THIGH+Math.sin(l.a2)*SHIN,l.H[1]+Math.cos(l.a1)*THIGH+Math.cos(l.a2)*SHIN]);blob(14,6,84*air,.34*air);feet.forEach((f,i)=>{const up=clamp(1+(f[1]+SOLE)/26,0,1);if(up>0)blob(f[0]+(o.f>.3?8:o.f<-.3?-8:i?7:-7),0,27,.5*up)});ctx.restore();
  if(w<2||h<2)return top();
  const M=g=>g.setTransform(T.a*s,T.b*s,T.c*s,T.d*s,T.a*p.x+T.c*ground+T.e-X0,T.b*p.x+T.d*ground+T.f-Y0),B=buf('a',w,h);M(B);
  const D={r,px:kx,sk:r.skin,low:1,ang:0,get:k=>[I[k],...r.layers[k]],pic(g,k){const im=I[k],l=r.layers[k];if(!im||!l)return;const[ax,ay,W]=l,H=W*im.naturalHeight/im.naturalWidth;g.drawImage(fit(im,W*kx),-ax*W,-ay*H,W,H)}};
  const on=(g,x,y,a,k,sx=1,sy=1)=>{g.save();g.translate(x,y);g.rotate(a);g.scale(sx,sy);D.pic(g,k);g.restore()};
  // a group of layers on a sheet of its own: first it throws a soft shadow on what is already there, then it is laid on top
  const lay=(fn,dx,dy,bl,al,dark=0)=>{const c=buf('b',w,h);M(c);fn(c);if(dark){c.setTransform(1,0,0,1,0,0);c.globalCompositeOperation='source-atop';c.fillStyle=`rgba(58,24,22,${dark})`;c.fillRect(0,0,w,h);c.globalCompositeOperation='source-over'}
    B.save();B.setTransform(1,0,0,1,0,0);if(al){B.globalCompositeOperation='source-atop';B.shadowColor=`rgba(52,20,12,${al})`;B.shadowBlur=bl*kx*2;B.shadowOffsetX=dx*kx+w*2;B.shadowOffsetY=dy*kx;B.drawImage(c.canvas,0,0,w,h,-w*2,0,w,h);B.shadowColor='transparent';B.globalCompositeOperation='source-over'}B.drawImage(c.canvas,0,0,w,h,0,0,w,h);B.restore()};
  if(p.sitK>.05&&!p.riding){B.globalAlpha=Math.min(1,p.sitK*1.5);const y=o.hip[1]+16,q=B.createLinearGradient(-58,0,58,0);q.addColorStop(0,'#a87346');q.addColorStop(1,'#6b4226');B.fillStyle=q;B.beginPath();B.roundRect(-58,y,116,Math.max(6,-y),8);B.fill();B.fillStyle='rgba(255,220,170,.35)';B.fillRect(-54,y+1,108,3);B.globalAlpha=1}
  const side=o.f>.35?1:o.f<-.35?-1:0; // the side that is further away: the right of the picture when looking to the right
  const leg=i=>{const l=o.legs[i],n=i?'r':'l',far=side&&(i?1:-1)===side;lay(g=>{const e=bend(g,D,'leg_'+n,l.H,l.a1,l.a2,THIGH,SHIN,R.from,SHIN+THIGH+6,1,R.from<0?1:0),d=side||(i?1:-1),F=e.end||feet[i];
      if(side||!I['toes_'+n])on(g,F[0],F[1]-1,side?-l.a2*.55:0,'foot_'+n,d,1);else on(g,F[0],F[1]-1,-l.a2*.4,'toes_'+n);on(g,l.H[0],l.H[1],-l.a1*.97,'shorts_'+n,1-.10*o.af,1)},2.5,2,3,far?0:.34,far?.24:0)};
  const arm=i=>{const a=o.arms[i],n=i?'r':'l',far=side&&a.s===side;lay(g=>{const e=bend(g,D,'arm_'+n,a.S,a.a1,a.a2,UP,FORE,23,UP+FORE+5),H=e.end;hand(g,D,H,a.a2,a.s,a.hold,L);
      const q=buf('c',w,h);M(q);on(q,a.S[0],a.S[1],-a.a1*.96,'sleeve_'+n);if(!far&&!R.seam){q.globalCompositeOperation='destination-out';q.translate(a.S[0]-a.s*23,a.S[1]+12);q.scale(1,2.1);const m=q.createRadialGradient(0,0,11,0,0,19);m.addColorStop(0,'#000');m.addColorStop(1,'rgba(0,0,0,0)');q.fillStyle=m;q.beginPath();q.arc(0,0,20,0,7);q.fill();q.globalCompositeOperation='source-over'}g.save();g.setTransform(1,0,0,1,0,0);g.drawImage(q.canvas,0,0,w,h,0,0,w,h);g.restore()},3.2,3.4,4,far?0:.42,far?.24:0)};
  const C=()=>{B.translate(o.hip[0],o.hip[1]);B.rotate(o.lean)},order=side>0?[1,0]:[0,1];
  B.save();C();B.scale(1-.14*o.af,1);D.pic(B,'hips');B.restore();order.forEach(leg);
  if(side)arm(side>0?1:0);
  const H=g=>{g.translate(o.N[0],o.N[1]);g.rotate(o.ha);g.translate(0,-52*HD+o.pitch*1.5+o.shrug);if(HD!==1)g.scale(HD,HD)};
  B.save();H(B);B.translate(-o.yaw*6,-o.pitch*3);D.pic(B,'hairback');B.restore();
  // a skirt is one wide picture that follows both legs at once
  if(skirt)lay(g=>{const a=o.legs[0],b=o.legs[1],sp=Math.abs(a.a1-b.a1);bend(g,D,'skirt',o.hip,lerp((a.a1+b.a1)/2,o.lean*-1,.15)+wob(L.t*1.1,8)*.012,(a.a2+b.a2)/2+wob(L.t*1.1,7.4)*.02,THIGH,SHIN,R.sk0,R.sk1,(1-.10*o.af)*(1+.22*Math.min(1.2,sp)),1)},1,3,4,.34);
  lay(g=>{g.translate(o.hip[0],o.hip[1]);g.rotate(o.lean);g.scale((1-.14*o.af)*(1+L.breath*.004),o.high);g.translate(o.f*2,0);D.pic(g,'body')},0,4,4,.45);
  // the two ends of the gamucha swing a little after the body
  lay(g=>{g.translate(o.hip[0],o.hip[1]);g.rotate(o.lean);for(const[x,y,k,d]of[[-R.shx*.513,R.shy-7.5,'scarf_l',1],[R.shx*.513,R.shy-7.5,'scarf_r',2]]){if(!I[k])continue;g.save();g.translate(x*(1-.20*o.af)+o.f*6.5,y*o.high-L.breath*.4);g.rotate(-o.lean*.9+wob(L.t*1.15,d*3)*.022+(p.sway||0)*.6);g.transform(1,0,wob(L.t*1.5,d*5)*.02-(p.walkV||0)*.12,1,0,0);D.pic(g,k);g.restore()}},2.2,2.6,2.8,.50);
  // braids hang down from the head and swing after it
  if(r.layers.braid_l)lay(g=>{for(const[s,k]of[[-1,'braid_l'],[1,'braid_r']]){const u=o.ha,c=Math.cos(u),n=Math.sin(u),x=s*31*HD-o.yaw*5,y=(-52+26)*HD;g.save();g.translate(o.N[0]+x*c-y*n,o.N[1]+x*n+y*c);g.rotate(s*.045+o.lean*.3-(p.sway||0)*.9-(p.shake||0)*.05+wob(L.t*1.3,s*3+1)*.03);D.pic(g,k);g.restore()}},2,3,3,.42);
  lay(g=>{H(g);head(g,D,o,p)},0,5,5,.0);
  for(const i of side?[side>0?0:1]:[0,1])arm(i);
  // one light over the whole figure: warm from the upper left, a little darker to the lower right, and a thin bright edge
  B.setTransform(1,0,0,1,0,0);B.globalCompositeOperation='source-atop';const x=T.a*p.x+T.e-X0,y=T.d*ground+T.f-Y0;let q=B.createLinearGradient(x-70*kx,y-400*kx,x+80*kx,y);q.addColorStop(0,'rgba(255,214,150,.13)');q.addColorStop(.45,'rgba(255,214,150,0)');q.addColorStop(1,'rgba(56,22,34,.20)');B.fillStyle=q;B.fillRect(0,0,w,h);B.globalCompositeOperation='source-over';
  const E=buf('b',w,h),e=Math.max(.7,.7*kx);E.drawImage(B.canvas,0,0,w,h,0,0,w,h);E.globalCompositeOperation='destination-out';E.drawImage(B.canvas,0,0,w,h,e,e*.8,w,h);E.clearRect(0,0,w,e+1);E.clearRect(0,0,e+1,h);E.globalCompositeOperation='source-in';E.fillStyle='rgba(255,222,168,.24)';E.fillRect(0,0,w,h);E.globalCompositeOperation='source-over';B.drawImage(E.canvas,0,0,w,h,0,0,w,h);
  ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.imageSmoothingQuality='high';ctx.drawImage(B.canvas,0,0,w,h,X0,Y0,w,h);ctx.restore();return top()}

// ---------- a goat: seen from the side, on four legs. It looks to the right; the picture is turned over when it goes to the left ----------
const GNEED=['body','neck','head','jaw','ear','legf','legb','tail'];
const GL={f:[46,-112],b:[-62,-118],lf:[50,50],lb:[56,52],neck:[62,-140],len:62};
function goatPose(p){const L=life(p),f=clamp(p.facing||0,-1,1),dir=f<-.5?-1:1,turn=1-.82*Math.exp(-(((f+.5)/.2)**2)),t=L.t,talk=clamp(p.mouth||0,0,1);
  // the head goes down to eat when it looks down, or nods
  const down=clamp((p.lookY||0)*1.0,0,1),up=clamp(-(p.lookY||0),0,1),sit=clamp(p.sitK||0,0,1),na=lerp(.50,1.98,down)-.28*up+(p.nod||0)*.02+wob(t*.55,2)*.045+(p.lean||0)*dir*.5+L.talk*.05*Math.sin(t*3),
    ha=lerp(-.02,.50,down)-.20*up+(p.nod||0)*.025+(p.headTilt||0)*.5+wob(t*.8,5)*.05*(1-down*.5)+talk*-.10;
  const q=L.still*.5*wob(t*.4,1),h=[p.hL||0,p.hR||0],k=[Math.abs(p.kL||0),Math.abs(p.kR||0)].map(v=>Math.min(v,1.3)*(1-sit)),legs=[['f',1,h[1],k[1]],['b',1,h[0],k[0]],['b',0,h[1],k[1]],['f',0,h[0],k[0]]].map(([w,far,a,b])=>{a=a*dir*(1-sit)*.8;const[l1,l2]=w==='f'?GL.lf:GL.lb;return{w,far,a1:a+(w==='b'?.10:0)+b*.35,a2:a-b*1.0-(w==='b'?.10:0),l1,l2}});
  const reach=l=>l.l1*Math.cos(l.a1)+l.l2*Math.cos(l.a2)+12+(l.w==='f'?0:-2),tall=Math.max(...legs.map(l=>reach(l)+(l.w==='f'?0:-4))),y=-(p.lift||0)-tall+112+sit*62+Math.abs(p.bob||0)*.3*(Math.abs(p.hL||0)>.1?1:.3),gait=(p.sway||0)*.5*dir;
  return{L,dir,turn,na,ha,down,legs,y,x:0,rot:gait*.35+(p.lean||0)*.3,sit,talk,q}}
function goatJoints(p){const o=goatPose(p),N=[GL.neck[0]+Math.sin(o.na)*GL.len,GL.neck[1]+o.y-Math.cos(o.na)*GL.len],d=o.dir,J={hipY:GL.b[1]+o.y,neck:[GL.neck[0]*d,GL.neck[1]+o.y]};for(const i of[0,1]){J['hip'+i]=[GL.b[0]*d,GL.b[1]+o.y];J['knee'+i]=[GL.b[0]*d,-60];J['foot'+i]=[GL.b[0]*d,0];J['sh'+i]=[GL.f[0]*d,GL.f[1]+o.y];J['el'+i]=[GL.f[0]*d,-60];J['hand'+i]=[GL.f[0]*d,0]}J.head=[(N[0]+18)*d,N[1]-4];return J}
function goat(ctx,I,r,p,s,ground){if(GNEED.some(k=>!I[k])||Object.keys(r.layers).some(k=>!I[k]))return null;const T=ctx.getTransform(),kx=Math.hypot(T.a,T.b)*s,o=goatPose(p),L=o.L,t=L.t,sx=o.dir*o.turn,N=[GL.neck[0]+Math.sin(o.na)*GL.len,GL.neck[1]+o.y-Math.cos(o.na)*GL.len],top={x:(N[0]+10)*sx,y:Math.min(N[1]-62,-175+o.y)};
  const X0=Math.max(0,Math.floor(T.a*(p.x-190*s)+T.e)),X1=Math.min(ctx.canvas.width,Math.ceil(T.a*(p.x+190*s)+T.e)),Y0=Math.max(0,Math.floor(T.d*(ground-(330+(p.lift||0))*s)+T.f)),Y1=Math.min(ctx.canvas.height,Math.ceil(T.d*(ground+30*s)+T.f)),w=X1-X0,h=Y1-Y0;
  const air=clamp(1-(p.lift||0)/260,.25,1);ctx.save();ctx.translate(p.x,ground);ctx.scale(s*sx,s*.17);const blob=(x,y,rr,a)=>{const q=ctx.createRadialGradient(x,y,0,x,y,rr);q.addColorStop(0,`rgba(40,20,14,${a})`);q.addColorStop(.55,`rgba(40,20,14,${a*.42})`);q.addColorStop(1,'rgba(40,20,14,0)');ctx.fillStyle=q;ctx.beginPath();ctx.arc(x,y,rr,0,7);ctx.fill()};blob(-4,8,128*air,.36*air);
  for(const l of o.legs){const j=GL[l.w],fx=j[0]+Math.sin(l.a1)*l.l1+Math.sin(l.a2)*l.l2,fy=j[1]+o.y+Math.cos(l.a1)*l.l1+Math.cos(l.a2)*l.l2+12,u=clamp(1+fy/26,0,1);if(u>0&&o.sit<.5)blob(fx+4,l.far?-22:6,21,.5*u)}ctx.restore();if(w<2||h<2)return top;
  const M=g=>g.setTransform(T.a*s*sx,0,0,T.d*s,T.a*p.x+T.e-X0,T.d*ground+T.f-Y0),B=buf('a',w,h);M(B);B.translate(0,0);
  const D={r,px:kx,get:k=>[I[k],...r.layers[k]],pic(g,k){const im=I[k],l=r.layers[k];if(!im||!l)return;const[ax,ay,W]=l,H=W*im.naturalHeight/im.naturalWidth;g.drawImage(fit(im,W*kx),-ax*W,-ay*H,W,H)}};
  const lay=(fn,dx,dy,bl,al,dark=0)=>{const c=buf('b',w,h);M(c);fn(c);if(dark){c.setTransform(1,0,0,1,0,0);c.globalCompositeOperation='source-atop';c.fillStyle=`rgba(52,26,24,${dark})`;c.fillRect(0,0,w,h);c.globalCompositeOperation='source-over'}
    B.save();B.setTransform(1,0,0,1,0,0);if(al){B.globalCompositeOperation='source-atop';B.shadowColor=`rgba(52,20,12,${al})`;B.shadowBlur=bl*kx*2;B.shadowOffsetX=dx*kx+w*2;B.shadowOffsetY=dy*kx;B.drawImage(c.canvas,0,0,w,h,-w*2,0,w,h);B.shadowColor='transparent';B.globalCompositeOperation='source-over'}B.drawImage(c.canvas,0,0,w,h,0,0,w,h);B.restore()};
  const on=(g,x,y,a,k,ax=1,ay=1)=>{g.save();g.translate(x,y);g.rotate(a);g.scale(ax,ay);D.pic(g,k);g.restore()},leg=l=>{const j=GL[l.w];lay(g=>{g.translate(0,o.y);if(o.sit>.5)return on(g,j[0]+(l.w==='f'?-4:14),j[1]+(l.w==='f'?33:30),l.w==='f'?-1.42:-1.36,'leg'+l.w,.9,.66);bend(g,D,'leg'+l.w,[j[0]+(l.far?9:0)-(l.w==='b'&&l.far?2:0),j[1]+(l.far?-3:0)],l.a1,l.a2,l.l1,l.l2,-26,l.l1+l.l2+14)},2,2,3,l.far?0:.28,l.far?.34:0)};
  const body=()=>lay(g=>{g.translate(0,o.y);g.rotate(o.rot*.3);g.scale(1,1+L.breath*.008);D.pic(g,'body')},0,3,5,.40);
  // tail: short flicks now and then
  const fl=soft(.35,.9,wob(t*.9,4))*Math.sin(t*21)*.35;
  leg(o.legs[0]);leg(o.legs[1]);lay(g=>on(g,-86,-152+o.y,.1+fl+wob(t*.7,3)*.12,'tail'),0,0,0,0);
  const ear=(k,x,y,far)=>{const fk=soft(.5,.95,wob(t*.8,far?6:1))*Math.sin(t*17)*.30;lay(g=>{g.translate(N[0],N[1]);g.rotate(o.ha);on(g,x,y,(far?.25:-.05)+fk-o.down*.5+wob(t*.6,far?2:3)*.07+o.talk*.1,'ear',far?.86:1,far?.9:1)},1.5,2,2.5,far?0:.40,far?.26:0)};
  if(o.sit>.5){leg(o.legs[2]);leg(o.legs[3])}body();if(o.sit<=.5){leg(o.legs[2]);leg(o.legs[3])}
  ear('ear',2,-16,1);
  lay(g=>on(g,GL.neck[0],GL.neck[1]+o.y,o.na-.50,'neck'),-2,4,6,.30);
  // the bell hangs straight down from the strap
  if(I.bell)lay(g=>{const u=.60,a=o.na,x=GL.neck[0]+Math.sin(a)*GL.len*u+Math.cos(a)*17,y=GL.neck[1]+o.y-Math.cos(a)*GL.len*u+Math.sin(a)*17;on(g,x,y,wob(t*1.6,2)*.08+(p.sway||0)*3*Math.sin(t*9)*.6,'bell')},1.5,2,2,.40);
  const chew=Math.max(o.down,soft(.1,.5,wob(t*.33,6)))*(o.talk>.05?0:1),cj=.5+.5*Math.sin(t*8.2);
  lay(g=>{g.translate(N[0],N[1]);g.rotate(o.ha);on(g,17+chew*Math.cos(t*8.2)*1.2,9,.02+chew*cj*.11+o.talk*.34,'jaw');D.pic(g,'head');
    // the eye: a goat has a lying pupil
    const op=clamp((p.eyeR??1)*(1-L.blink)-(p.feel==='laugh'?.6:0)+(p.feel==='surprised'||p.feel==='scared'?.2:0)-o.down*.12,0,1.2),ex=21,ey=-11.5;g.save();g.translate(ex,ey);g.rotate(.12);if(op>.12){g.save();g.beginPath();g.ellipse(0,0,6.6,5.3*op,0,0,7);g.clip();let q=g.createRadialGradient(-1,1,1,0,0,7);q.addColorStop(0,'#f0b552');q.addColorStop(.7,'#b8741f');q.addColorStop(1,'#4a2a0c');g.fillStyle=q;g.fillRect(-8,-8,16,16);const gx=(L.g.x*L.look+(p.lookX||0)*o.dir)*1.5,gy=L.g.y*.8+o.down*1.4;g.fillStyle='#120804';g.beginPath();g.roundRect(gx-3.7,gy-1.45,7.4,2.9,1.3);g.fill();q=g.createLinearGradient(0,-5,0,1);q.addColorStop(0,'rgba(40,18,8,.7)');q.addColorStop(1,'rgba(40,18,8,0)');g.fillStyle=q;g.fillRect(-8,-6,16,7);g.fillStyle='rgba(255,255,255,.95)';g.beginPath();g.ellipse(gx*.6-2.2,-1.9,1.3,1.1,0,0,7);g.fill();g.restore();
      g.strokeStyle='#2a140a';g.lineCap='round';g.lineWidth=1.3;g.beginPath();g.ellipse(0,0,6.8,5.5*op,0,Math.PI*1.02,Math.PI*1.98);g.stroke();g.lineWidth=.6;g.beginPath();g.ellipse(0,0,6.8,5.5*op,0,.1,Math.PI-.1);g.stroke()}else{g.strokeStyle='#2a140a';g.lineCap='round';g.lineWidth=1.2;g.beginPath();g.moveTo(-6.6,.4);g.quadraticCurveTo(0,4.6,6.6,.4);g.stroke()}
    g.strokeStyle='rgba(50,24,12,.85)';g.lineWidth=.7;for(const[a,l]of[[-.5,3.4],[-.9,3.6],[-1.3,3.2]]){const c=Math.cos(a)*6.8,n=Math.sin(a)*5.5*Math.max(op,-.4);g.beginPath();g.moveTo(c,op>.12?n:2);g.lineTo(c+Math.cos(a)*l,(op>.12?n:2)+Math.sin(a)*l*(op>.12?1:-.6));g.stroke()}g.restore()},-1,4,5,.34);
  ear('ear',-3,-15,0);
  B.setTransform(1,0,0,1,0,0);B.globalCompositeOperation='source-atop';const gx=T.a*p.x+T.e-X0,gy=T.d*ground+T.f-Y0,q=B.createLinearGradient(gx-70*kx,gy-280*kx,gx+80*kx,gy);q.addColorStop(0,'rgba(255,214,150,.13)');q.addColorStop(.45,'rgba(255,214,150,0)');q.addColorStop(1,'rgba(56,22,34,.20)');B.fillStyle=q;B.fillRect(0,0,w,h);B.globalCompositeOperation='source-over';
  ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.imageSmoothingQuality='high';ctx.drawImage(B.canvas,0,0,w,h,X0,Y0,w,h);ctx.restore();return top}
// what the character's json says, checked
function clean(o){if(!o||o.look!=='2.5d'||!o.layers||typeof o.layers!=='object')return null;const layers={};for(const[k,v]of Object.entries(o.layers).slice(0,60))if(/^[a-z]+(_[lr])?$/.test(k)&&Array.isArray(v)&&v.length===3&&v.every(Number.isFinite))layers[k]=[clamp(v[0],-1,2),clamp(v[1],-1,2),clamp(v[2],1,400)];
  const hex=(c,d)=>/^#[0-9a-f]{6}$/i.test(c)?c:d,d=['#5f2f1a','#8c4f2c','#b87445','#d99c68','#efc092'];return Object.keys(layers).length?{layers,skin:d.map((c,i)=>hex((o.skin||[])[i],c)),lash:hex(o.lash,'#1c0f0a'),rig:{...Object.fromEntries(Object.entries(RIG).map(([k,[d,lo,hi]])=>{const v=(o.rig||{})[k];return[k,Number.isFinite(v)?clamp(v,lo,hi):d]})),...(o.body==='goat'&&{goat:1})}}:null}
const full=r=>r&&!r.rig?{...r,rig:RIG0}:r;
return{draw:(c,I,r,...a)=>draw(c,I,full(r),...a),joints:(p,r)=>joints(p,full(r)),clean,NEED,NEEDS:o=>o&&o.body==='goat'?GNEED:NEED,GRIPS:Object.keys(GRIP)}})();
