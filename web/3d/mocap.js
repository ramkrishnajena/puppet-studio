// Webcam motion capture: finds the skeleton of a person in a video (Google MediaPipe, on this computer) and turns it into the
// shape a 3D character should take. Nothing of the picture is saved or sent anywhere.
import {THREE,DIRS,still} from './rig.js';
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),Y=V(0,1,0);

let finder=null;
export function loadFinder(){if(!finder)finder=(async()=>{const mp=await import('/vendor/mediapipe/vision_bundle.mjs'),files=await mp.FilesetResolver.forVisionTasks('/vendor/mediapipe/wasm');
    const make=delegate=>mp.PoseLandmarker.createFromOptions(files,{baseOptions:{modelAssetPath:'/vendor/mediapipe/pose_landmarker_full.task',delegate},runningMode:'VIDEO',numPoses:1,minPoseDetectionConfidence:.5,minPosePresenceConfidence:.5,minTrackingConfidence:.5});
    try{return await make('GPU')}catch(e){return await make('CPU')}})().catch(e=>{finder=null;throw e});return finder}

// the 33 points of MediaPipe: which two are joined when the skeleton is drawn
export const LINES=[[11,12],[11,23],[12,24],[23,24],[11,13],[13,15],[12,14],[14,16],[15,19],[16,20],[23,25],[25,27],[24,26],[26,28],[27,31],[28,32],[7,8],[0,7],[0,8]];
const SWAP=[0,4,5,6,1,2,3,8,7,10,9,12,11,14,13,16,15,18,17,20,19,22,21,24,23,26,25,28,27,30,29,32,31];
const PARTS={lArm:[11,13],lFore:[13,15],rArm:[12,14],rFore:[14,16],lThigh:[23,25],lShin:[25,27],rThigh:[24,26],rShin:[26,28]};

// takes the shaking out of a number that changes over time, and still follows fast moves (the "1 euro" filter)
class Calm{constructor(){this.x=null;this.d=0}
  next(x,dt,cut,beta){if(this.x===null){this.x=x;return x}const a=c=>1/(1+1/(2*Math.PI*c*dt)),d=(x-this.x)/dt;this.d+=(d-this.d)*a(1);this.x+=(x-this.x)*a(cut+beta*Math.abs(this.d));return this.x}}

const basis=(x,y)=>{const u=y.clone().normalize(),s=x.clone().addScaledVector(u,-x.dot(u)).normalize(),z=s.clone().cross(u);return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(s,u,z))};
const HEAD0=new THREE.Quaternion().setFromAxisAngle(V(1,0,0),.3); // the nose is lower than the ears, also in a face that looks straight

export class Mapper{
  constructor(){this.mirror=true;this.smooth=.5;this.cal=null;this.flip=false;this.clear()}
  clear(){this.f=null;this.wide=0;this.flip=false;this.t=0;this.last=still();this.want=null;this.seen={}}
  // the finder sometimes takes left for right, as if the person stood with the back to the camera. Nobody turns around between two
  // pictures: a real turn goes through a side view. So a sudden swap is a mistake, and is turned back until it swaps again
  sides(I,t){const d=I[11].x-I[12].x,tall=Math.abs(I[23].y+I[24].y-I[11].y-I[12].y)/2||.3,big=tall*.3,is=Math.abs(d)>big?Math.sign(d):0;
    if(this.front){this.front=false;if(is){const f=is<0;if(f!==this.flip)this.f=null;this.flip=f}}else if(is&&this.wide&&is!==this.wide&&t-this.wideT<.3)this.flip=!this.flip;
    if(is){this.wide=is;this.wideT=t}}
  facing(){this.front=true}
  // res: what MediaPipe found, aspect: width / height of the video, t: seconds. Returns {F, seen} or null when nobody is there
  read(res,aspect,t){const W=res&&res.worldLandmarks&&res.worldLandmarks[0],I=res&&res.landmarks&&res.landmarks[0];if(!W||!I)return null;
    const dt=clamp(t-this.t,.005,.25);if(t-this.t>.6){this.f=null;this.wide=0;this.flip=false}this.sides(I,t);this.t=t;if(!this.f)this.f={};const flip=this.flip;const cut=3.2*(1-this.smooth)+.35,f=(k,x,b)=>(this.f[k]=this.f[k]||new Calm()).next(x,dt,cut,b);
    const src=i=>this.mirror!==flip?SWAP[i]:i,sx=this.mirror?-1:1,vis=i=>{const p=I[src(i)];return p.x<-.05||p.x>1.05||p.y<-.05||p.y>1.05?0:p.visibility??1};
    const P=Array.from({length:33},(_,i)=>{const q=W[src(i)];return V(f('x'+i,q.x,6)*sx,-f('y'+i,q.y,6),-f('z'+i,flip?-q.z:q.z,4))}),im=i=>{const q=I[src(i)];return[f('u'+i,q.x,4)*aspect*sx,f('v'+i,q.y,4)]};
    const upright=this.cal&&this.cal.fix;if(upright)for(const p of P)p.applyQuaternion(upright);
    const mid=(a,b)=>P[a].clone().add(P[b]).multiplyScalar(.5),sh=mid(11,12),body=Math.min(vis(11),vis(12))>.4,hips=Math.min(vis(23),vis(24))>.4,legs=hips&&Math.min(vis(25),vis(26))>.4,feet=legs&&Math.max(vis(27),vis(28))>.4;if(!body)return null;
    const F=still(),L=this.last,spine=hips?sh.clone().sub(mid(23,24)):Y.clone();
    F.chest=basis(P[11].clone().sub(P[12]),spine);F.hips=hips?basis(P[23].clone().sub(P[24]),spine.clone().normalize().lerp(Y,.5)):new THREE.Quaternion().slerp(F.chest,.3);
    const ear=mid(7,8),ahead=P[0].clone().sub(ear),side=P[7].clone().sub(P[8]);let raw=null;if(Math.max(vis(7),vis(8))>.3&&vis(0)>.3&&ahead.lengthSq()>1e-5){const s=side.normalize(),z=ahead.addScaledVector(s,-ahead.dot(s)).normalize(),u=z.clone().cross(s);raw=new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(s,u,z))}
    if(raw)F.head=raw.clone().multiply((this.cal&&this.cal.head?this.cal.head:HEAD0).clone().invert());else F.head=F.chest.clone();const nk=F.head.angleTo(F.chest);if(nk>1.15)F.head=F.chest.clone().slerp(F.head,1.15/nk); // a neck turns no further than this
    const part={},seen={};for(const k of DIRS){const[a,b]=PARTS[k],leg=k.includes('T')||k.includes('S'),ok=Math.min(vis(a),vis(b))>.4&&(!leg||legs);part[k]=ok;
      if(ok){const d=seen[k]=P[b].clone().sub(P[a]).normalize(),c=this.cal&&this.cal.limb&&this.cal.limb[k];F.dirs[k]=c?d.clone().applyQuaternion(new THREE.Quaternion().slerp(c.q,clamp((d.dot(c.at)+.3)/1.1,0,1))):d}
      else F.dirs[k]=L.dirs[k].clone().lerp(F.dirs[k],clamp(dt*3,0,1)).normalize()} // not in the picture: that arm or leg goes back to rest, softly
    // where the person stands and jumps, measured against the picture of them standing straight
    const a=im(11),b=im(12),h1=im(23),h2=im(24),k1=im(27),k2=im(28),cx=hips?(h1[0]+h2[0])/2:(a[0]+b[0])/2,foot=Math.max(k1[1],k2[1]),torso=hips?Math.hypot((a[0]+b[0]-h1[0]-h2[0])/2,(a[1]+b[1]-h1[1]-h2[1])/2):0;
    const now={x:cx,foot,tall:torso*3.3||Math.hypot(a[0]-b[0],a[1]-b[1])*4.4,feet,hips};
    if(this.cal&&this.cal.tall){const c=this.cal,u=400/c.tall;F.dx=c.hips===hips?clamp((cx-c.x)*u,-600,600):L.dx;const up=feet&&c.feet?(c.foot-foot)*u:0;F.lift=up>14?Math.min(260,up-8):0}
    this.raw={P,dirs:seen,spine:spine.clone(),head:raw,now,hips};this.last=F;this.seen={body,hips,legs,feet,part};return{F,seen:this.seen}}
  // call it while the person stands straight and looks at the camera: list is what raw was during about a second
  calibrate(list){const g=list.filter(r=>r&&r.head);if(g.length<5)return false;const mean=f=>{const v=V();g.forEach(r=>v.add(f(r)));return v.normalize()},avg=f=>g.reduce((s,r)=>s+f(r),0)/g.length;
    const old=this.cal&&this.cal.fix?this.cal.fix:new THREE.Quaternion(),hips=g.filter(r=>r.hips).length>g.length/2,fix=hips?new THREE.Quaternion().setFromUnitVectors(mean(r=>r.spine),Y).multiply(old):old;
    const turn=new THREE.Quaternion().multiplyQuaternions(fix,old.clone().invert()),h=g[g.length-1].head.clone();for(const r of g)h.slerp(r.head,1/g.length);
    // how deep an arm or leg reaches is a guess from one camera. Here it hangs straight down, so what is left over is the mistake
    const limb={};for(const k of DIRS){const l=g.filter(r=>r.dirs[k]);if(l.length<g.length/2)continue;const at=V();l.forEach(r=>at.add(r.dirs[k]));at.normalize().applyQuaternion(turn);if(at.y>-.25)continue;limb[k]={at,q:new THREE.Quaternion().setFromUnitVectors(at,V(at.x,at.y,0).normalize())}}
    this.cal={fix,limb,head:turn.multiply(h),x:avg(r=>r.now.x),foot:avg(r=>r.now.foot),tall:avg(r=>r.now.tall),feet:g.filter(r=>r.now.feet).length>g.length/2,hips};return true}
}

// frames taken whenever the camera gave one, turned into exactly 30 in a second
export function evenOut(list,mix,fps=30){if(list.length<2)return[];const t0=list[0].t,end=list[list.length-1].t-t0,out=[];let i=0;for(let k=0;k<=Math.floor(end*fps);k++){const t=t0+k/fps;while(i<list.length-2&&list[i+1].t<=t)i++;const a=list[i],b=list[i+1];out.push(mix(a.F,b.F,clamp((t-a.t)/Math.max(.001,b.t-a.t),0,1)))}return out}
