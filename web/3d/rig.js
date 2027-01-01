// 3D characters for Puppet Studio: loads a model, finds its bones and draws it into the same 2D stage as everything else.
// The moves, camera, bubbles and recording stay in index.html. This file only turns "how the body is held" into turned bones.
import * as THREE from 'three';
import {GLTFLoader} from '/vendor/three/addons/loaders/GLTFLoader.js';
import {DRACOLoader} from '/vendor/three/addons/loaders/DRACOLoader.js';
import {MeshoptDecoder} from '/vendor/three/addons/libs/meshopt_decoder.module.js';
import {RoomEnvironment} from '/vendor/three/addons/environments/RoomEnvironment.js';

const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t,V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),Q=()=>new THREE.Quaternion();
const X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1),TALL=400; // a character of size 100 is 400 stage units high, like the 2D ones
const rotX=a=>Q().setFromAxisAngle(X,a),rotY=a=>Q().setFromAxisAngle(Y,a),rotZ=a=>Q().setFromAxisAngle(Z,a);

// ---------- which bone is which ----------
// l and r are the character's own left and right
export const SLOTS=[['hips','Hips'],['spine','Spine'],['chest','Chest'],['neck','Neck'],['head','Head'],['lShoulder','Left shoulder (collar)'],['lArm','Left upper arm'],['lFore','Left forearm'],['lHand','Left hand'],
  ['rShoulder','Right shoulder (collar)'],['rArm','Right upper arm'],['rFore','Right forearm'],['rHand','Right hand'],['lThigh','Left thigh'],['lShin','Left shin'],['lFoot','Left foot'],['rThigh','Right thigh'],['rShin','Right shin'],['rFoot','Right foot'],['jaw','Jaw']];
const LIMBS=[['lArm','lFore'],['lFore','lHand'],['rArm','rFore'],['rFore','rHand'],['lThigh','lShin'],['lShin','lFoot'],['rThigh','rShin'],['rShin','rFoot']];
export const DIRS=LIMBS.map(x=>x[0]);
const SKIP=/twist|roll|^ik|ik$|pole|target|ctrl|control|finger|thumb|index|middle|ring|pinky|little|toe|nub|end$|helper|hair|skirt|eye|breast|bust|tongue|teeth|weapon|cloth|sec$/;
export function boneWords(name){let t=String(name).replace(/^.*mixamorig\d*[:_]?/i,'').replace(/^(valvebiped|bip0*1|biped|armature|def|org)[\s_.:|-]+/i,'').replace(/([a-z0-9])([A-Z])/g,'$1 $2').replace(/([A-Z])([A-Z][a-z])/g,'$1 $2').toLowerCase().split(/[^a-z]+/).filter(Boolean);
  if(t.includes('sec'))return{side:'',word:'sec'}; // VRM hair and cloth bones
  t=t.filter(x=>!['j','bip','bone','jnt','joint','def','c'].includes(x));let side='';
  t=t.flatMap(x=>{for(const s of['left','right'])if(x.startsWith(s)&&x.length>s.length)return[s,x.slice(s.length)];return[x]});
  t=t.filter(x=>{if(x==='left'||x==='l'){side='l';return false}if(x==='right'||x==='r'){side='r';return false}return true});return{side,word:t.join('')}}
const KIND=[['hips',/^(hips?|pelvis|roothips?)$/],['neck',/^neck$/],['head',/^head$/],['jaw',/^(lower)?jaw$/],['Shoulder',/^(shoulder|clavicle|collar(bone)?)$/],['Fore',/^(fore|lower)arm$|^armlower$|^elbow$/],['Arm',/^(upper|up)?arm$|^armupper$/],
  ['Hand',/^(hand|wrist|palm)$/],['Thigh',/^(up|upper)leg$|^legupper$|^thigh$/],['Shin',/^lowerleg$|^leglower$|^(shin|calf|knee)$/],['leg',/^leg$/],['Foot',/^(foot|ankle)$/]];
const depth=o=>{let n=0;while(o=o.parent)n++;return n},above=o=>{const a=[];while(o){a.push(o);o=o.parent}return a};
const meet=(a,b)=>{if(!a||!b)return null;const s=new Set(above(a));return above(b).find(x=>s.has(x)&&x!==b&&x!==a)||null};
export function findBones(bones,vrm){const got={},all=new Set(bones),legs={};
  for(const b of[...bones].sort((a,c)=>depth(a)-depth(c))){const{side,word}=boneWords(b.userData.name||b.name);if(!word||SKIP.test(word))continue;
    for(const[k,re]of KIND)if(re.test(word)){if(k==='leg'){if(side&&!legs[side])legs[side]=b}else{const slot=/^[A-Z]/.test(k)?side&&side+k:k;if(slot&&!got[slot])got[slot]=b}break}}
  for(const s of['l','r']){const g=k=>got[s+k];
    if(legs[s]){if(!g('Thigh'))got[s+'Thigh']=legs[s];else if(!g('Shin'))got[s+'Shin']=legs[s]} // Mixamo says UpLeg and Leg, others Leg and Knee
    if(!g('Arm')&&g('Shoulder')&&g('Fore')){got[s+'Arm']=g('Shoulder');delete got[s+'Shoulder']}}
  const inside=x=>x&&all.has(x)?x:null;
  if(!got.hips)got.hips=inside(meet(got.lThigh,got.rThigh));
  // Blender's Rigify calls the neck and head spine.004 to spine.006: they are what goes up from where the arms meet
  if(!got.head){let c=inside(meet(got.lArm,got.rArm));if(c&&c!==got.hips){const arms=new Set([...above(got.lArm),...above(got.rArm)]),up=[];for(let n=c;n;){n=n.children.find(x=>all.has(x)&&!arms.has(x)&&!SKIP.test(boneWords(x.userData.name||x.name).word)&&/spine|neck|head/.test(boneWords(x.userData.name||x.name).word));if(n)up.push(n)}if(up.length){got.head=up[up.length-1];if(!got.neck&&up.length>1)got.neck=up[0]}}}
  if(got.hips){const top=got.neck||got.head||inside(meet(got.lArm,got.rArm)),path=top?above(top).slice(1):[],cut=path.indexOf(got.hips),mid=cut>=0?path.slice(0,cut).reverse():[]; // from just above the hips up to just below the neck
    const c=inside(meet(got.lArm,got.rArm));got.spine=mid[0]||null;got.chest=c&&c!==got.hips&&c!==got.spine?c:mid.length>1?mid[mid.length-1]:null}
  if(!got.neck&&got.head&&got.head.parent&&got.head.parent!==got.chest&&got.head.parent!==got.spine&&all.has(got.head.parent)&&got.head.parent!==got.hips)got.neck=got.head.parent;
  Object.assign(got,vrm||{});for(const k in got)if(!got[k])delete got[k];return got}

// ---------- face: blend shapes, by their usual names (ARKit, VRM, Ready Player Me and plain words) ----------
const FACE=[['blinkL',/eyeblink_?l(eft)?$|eyesclosed$|blink_?l(eft)?$|^blink$|fcleyeclose(l)?$|^eyesclose$/],['blinkR',/eyeblink_?r(ight)?$|eyesclosed$|blink_?r(ight)?$|^blink$|fcleyeclose(r)?$|^eyesclose$/],
  ['open',/jawopen$|mouthopen$|^(vrcv|viseme)?aa$|^a$|fclmtha$|^moutha$/],['smile',/mouthsmile(l|r|left|right)?$|^smile$|^happy$|fclmth(joy|fun)$/],['sad',/mouthfrown(l|r|left|right)?$|^frown$|^sad$|fclmthsorrow$/],
  ['up',/browinnerup$|browouterup(l|r|left|right)?$|^browsup$|^browup$|fclbrwsurprised$/],['down',/browdown(l|r|left|right)?$|^browsdown$|fclbrwangry$/]];
function findFace(root){const ch={};root.traverse(o=>{if(!o.morphTargetDictionary)return;for(const[n,i]of Object.entries(o.morphTargetDictionary)){const w=n.toLowerCase().replace(/[^a-z]/g,'');for(const[k,re]of FACE)if(re.test(w))(ch[k]=ch[k]||[]).push([o,i])}});return ch}

// ---------- loading ----------
const MODELS={};let onLoad=()=>{},loader=null;
export const setOnLoad=f=>{onLoad=f};
function getLoader(){if(!loader){loader=new GLTFLoader();const d=new DRACOLoader();d.setDecoderPath('/vendor/three/addons/libs/draco/');loader.setDRACOLoader(d);loader.setMeshoptDecoder(MeshoptDecoder)}return loader}
export function model(ref){if(!ref||!ref.url)return null;let m=MODELS[ref.url];if(!m){m=MODELS[ref.url]={state:'loading',rigs:{}};
    m.done=load(ref.url).then(x=>{Object.assign(m,x);m.state='ready'},e=>{m.state='error';m.error=/KTX2|basisu/i.test(e.message)?'This model has KTX2 pictures, which are not supported. Export it with PNG or JPG textures.':'This 3D model could not be read: '+e.message}).then(()=>{onLoad(ref.url);return m})}
  return m}
async function load(url){const g=await getLoader().loadAsync(url),root=g.scene,json=g.parser.json,bones=[],drop=[];let skinned=false,nodes=[];
  root.traverse(o=>{if(o.isLight||o.isCamera)drop.push(o);if(o.isSkinnedMesh)skinned=true;if(o.isBone)bones.push(o);else if(o!==root&&o.name)nodes.push(o);
    if(o.isMesh){o.frustumCulled=false;o.castShadow=o.receiveShadow=true;for(const m of[].concat(o.material))if(m.transparent&&m.opacity===1&&m.alphaTest===0){m.alphaTest=.02;m.depthWrite=true}}});
  drop.forEach(o=>o.removeFromParent());let list=skinned?bones:nodes; // a robot made of separate pieces has no bones, but its pieces can be turned just the same
  const ids=[];const ex=json.extensions||{},vh=ex.VRMC_vrm?Object.entries((ex.VRMC_vrm.humanoid||{}).humanBones||{}).map(([k,b])=>[k,b.node]):ex.VRM?((ex.VRM.humanoid||{}).humanBones||[]).map(b=>[b.bone,b.node]):[];
  const VN={hips:'hips',spine:'spine',upperChest:'chest',chest:'chest',neck:'neck',head:'head',jaw:'jaw'};for(const[s,l]of[['left','l'],['right','r']])Object.assign(VN,{[s+'Shoulder']:l+'Shoulder',[s+'UpperArm']:l+'Arm',[s+'LowerArm']:l+'Fore',[s+'Hand']:l+'Hand',[s+'UpperLeg']:l+'Thigh',[s+'LowerLeg']:l+'Shin',[s+'Foot']:l+'Foot'});
  const vrm={};for(const[k,i]of vh)if(VN[k]&&!(k==='chest'&&vrm.chest))vrm[VN[k]]=await g.parser.getDependency('node',i);
  root.updateMatrixWorld(true);root.traverse(o=>{o.userData.rest0=[o.position.clone(),o.quaternion.clone()]});
  const named=list.map(b=>({name:b.userData.name||b.name,bone:b})).filter(x=>x.name),tints=new Map();
  root.traverse(o=>{if(o.isMesh)for(const m of[].concat(o.material))if(m.name&&m.color&&!m.map)tints.set(m.name,(tints.get(m.name)||[]).concat(m))});
  let tris=0;root.traverse(o=>{if(o.isMesh){const q=o.geometry;tris+=(q.index?q.index.count:q.attributes.position.count)/3}});
  return{root,list:list.length?list:[],names:named.map(x=>x.name),byName:new Map(named.map(x=>[x.name,x.bone]).reverse()),auto:findBones(list,vrm),face:findFace(root),tints,base:new Map([...tints.values()].flat().map(m=>[m,m.color.clone()])),box:new THREE.Box3().setFromObject(root,true),tris:Math.round(tris)}}
// the bones of this character: found by name, with the user's own choices on top. '' means: leave this one out
export function slotsOf(ch){const m=model(ch.model);if(!m||m.state!=='ready')return{};const out={...m.auto};for(const[k,n]of Object.entries(ch.bones||{})){if(!n)delete out[k];else if(m.byName.has(n))out[k]=m.byName.get(n)}return out}
export const boneName=b=>b?b.userData.name||b.name:'';
function rigOf(ch){const m=model(ch.model);if(!m||m.state!=='ready')return null;const key=JSON.stringify([ch.bones||{},+ch.turn||0]);if(m.rigs[key])return m.rigs[key];
  reset(m);m.root.removeFromParent();const b=slotsOf(ch),R={m,b,rest:{},dir:{}},norm=new THREE.Group(),at=o=>o.getWorldPosition(V());norm.add(m.root);norm.updateMatrixWorld(true);
  // which way does it look? From its left and right side
  let yaw=0;const pair=[['lArm','rArm'],['lThigh','rThigh']].find(([l,r])=>b[l]&&b[r]);
  if(pair){const s=at(b[pair[0]]).sub(at(b[pair[1]])),f=s.cross(Y);yaw=Math.atan2(f.x,f.z);const q=Math.round(yaw/(Math.PI/2))*Math.PI/2;if(Math.abs(yaw-q)<.35)yaw=q}
  norm.rotation.y=-yaw+(+ch.turn||0)*Math.PI/180;const size=m.box.getSize(V()),k=TALL/(size.y||1);norm.scale.setScalar(k);norm.updateMatrixWorld(true);
  const mid=b.hips?at(b.hips):m.box.getCenter(V()).applyMatrix4(norm.matrixWorld);norm.position.set(-mid.x,-m.box.min.y*k,-mid.z);norm.updateMatrixWorld(true);R.norm=norm;R.width=Math.max(size.x,size.z)*k;
  for(const s in b)R.rest[s]={q:b[s].getWorldQuaternion(Q()),p:at(b[s])};
  for(const[s,c]of LIMBS)if(b[s]){let e=b[c]?R.rest[c].p.clone():null;if(!e){const kid=b[s].children.find(x=>at(x).distanceTo(R.rest[s].p)>4);e=kid?at(kid):null}
    R.dir[s]=e&&e.distanceTo(R.rest[s].p)>.5?e.sub(R.rest[s].p).normalize():s.endsWith('Fore')&&R.dir[s[0]+'Arm']?R.dir[s[0]+'Arm'].clone():V(0,-1,0)}
  R.limbs=DIRS.filter(s=>b[s]).length;R.headUp=R.rest.head?Math.max(20,TALL-R.rest.head.p.y):60;return m.rigs[key]=R}
function reset(m){m.root.traverse(o=>{const r=o.userData.rest0;if(r){o.position.copy(r[0]);o.quaternion.copy(r[1])}})}

// ---------- the shape of the body in one moment ----------
// hips, chest and head are turns, the limbs are directions, all seen from the character itself: +z is where it looks, +x is its own left
const DOWN={lArm:V(.14,-1,.03).normalize(),rArm:V(-.14,-1,.03).normalize(),lFore:V(.05,-1,.12).normalize(),rFore:V(-.05,-1,.12).normalize(),lThigh:V(0,-1,0),rThigh:V(0,-1,0),lShin:V(0,-1,0),rShin:V(0,-1,0)};
export const still=()=>({yaw:0,hips:Q(),chest:Q(),head:Q(),dirs:Object.fromEntries(DIRS.map(k=>[k,DOWN[k].clone()])),lift:0,dx:0,sit:0});
// from the numbers of the 2D engine, so that every move of the script works here too
function fromMoves(p){const f=clamp(p.facing||0,-1,1),yaw=f*(p.riding&&!p.inCar?1.3:1.02),F=still(),back=rotY(-yaw),own=v=>v.applyQuaternion(back),fwd=V(Math.sin(yaw),0,Math.cos(yaw)),bow=p.bow||0,lean=(p.lean||0)-(f<-.01?-1:1)*bow;
  F.yaw=yaw+(p.spin||0);F.sit=p.sitK||0;
  const roll=a=>Q().setFromAxisAngle(own(V(0,0,1)),-a),pitch=rotX(bow*1.5);
  F.chest=pitch.clone().multiply(roll(lean));F.hips=rotX(bow*.5).multiply(roll(lean*.4+(p.sway||0)*.6));
  F.head=F.chest.clone().slerp(Q(),.35).multiply(rotY((p.shake||0)*.055+(p.lookX||0)*.4-yaw*.28)).multiply(rotX((p.nod||0)*.04+(p.lookY||0)*.24)).multiply(rotZ(-(p.headTilt||0)*(Math.cos(yaw)>=0?1:-1)));
  // the 2D arm called L is on the left of the screen, which is the right arm of someone who looks at you
  for(const[s,a0,e0,inn]of[['r',p.sL,p.eL,1],['l',p.sR,p.eR,-1]]){const a1=a0+lean,a2=a1+e0,up=own(V(Math.sin(a1),-Math.cos(a1),0)),lo=own(V(Math.sin(a2),-Math.cos(a2),0)),high=clamp(up.y,0,1);
    const in1=Math.max(0,up.x*inn),in2=Math.max(0,lo.x*inn);up.z+=in1*.55+.03;lo.z+=in2*(high>.2?.35:.85)*(s==='l'?1:.82)+.1*Math.max(0,-lo.y);up.x-=inn*.10*Math.max(0,-up.y);if(bow)for(const v of[up,lo])v.applyQuaternion(rotX(bow*.35));
    F.dirs[s+'Arm']=up.normalize();F.dirs[s+'Fore']=lo.normalize()}
  const sit=clamp(F.sit,0,1),axis=V(1,0,0).multiplyScalar(1-sit).add(fwd.clone().multiplyScalar((f<-.01?-1:1)*sit)),leg=a=>own(axis.clone().multiplyScalar(Math.sin(a)).add(V(0,-Math.cos(a),0))).normalize();
  for(const[s,h,k]of[['r',p.hL,p.kL],['l',p.hR,p.kR]]){const t=leg(h),n=leg(h+k);if(sit>.05)t.x+=(s==='l'?.14:-.14)*sit;F.dirs[s+'Thigh']=t.normalize();F.dirs[s+'Shin']=n}
  return F}
export function blend(F,M,w){if(!M||w<=0)return F;w=clamp(w,0,1);const out={yaw:F.yaw*(1-w),hips:F.hips.clone().slerp(M.hips,w),chest:F.chest.clone().slerp(M.chest,w),head:F.head.clone().slerp(M.head,w),dirs:{},lift:lerp(F.lift,M.lift,w),dx:0,sit:F.sit*(1-w)};
  for(const k of DIRS){const v=F.dirs[k].clone().lerp(M.dirs[k],w);out.dirs[k]=v.lengthSq()>1e-4?v.normalize():M.dirs[k].clone()}return out}

// turns a bone so that, seen from the character, it is its rest turn followed by q
function turn(R,s,q){const b=R.b[s];if(!b)return;const up=Q();if(b.parent){b.parent.updateWorldMatrix(true,false);b.parent.getWorldQuaternion(up)}b.quaternion.copy(up.invert().multiply(q.clone().multiply(R.rest[s].q)));b.updateMatrixWorld(true)}
function shift(b,d){const m=b.parent.matrixWorld,a=b.getWorldPosition(V()).add(d);b.position.copy(a.applyMatrix4(m.clone().invert()));b.updateMatrixWorld(true)}
const holder=new THREE.Group();
function setPose(R,ch,p){const{m,b}=R;reset(m);holder.clear();R.norm.add(m.root);holder.add(R.norm);holder.position.set(0,0,0);holder.rotation.set(0,0,0);holder.scale.set(1,1,1);holder.updateMatrixWorld(true);
  let F=fromMoves(p);if(p.live)F=blend(F,p.live,1);else if(p.motion){const mo=motionFrame(p.motion.id,p.motion.t);if(mo)F=blend(F,mo,p.motion.w)}
  let y=0;
  if(R.limbs>=2){turn(R,'hips',F.hips);turn(R,'spine',F.hips.clone().slerp(F.chest,b.chest?.5:1));turn(R,'chest',F.chest);
    const body=b.spine||b.chest;if(body&&p.bob)shift(body,V(0,-clamp(p.bob,-14,14)*.45,0));
    if(p.shrug)for(const[s,z]of[['lShoulder',1],['rShoulder',-1]])turn(R,s,F.chest.clone().multiply(rotZ(z*p.shrug*.03)));
    turn(R,'neck',F.chest.clone().slerp(F.head,.4));turn(R,'head',F.head);
    for(const s of['l','r']){let top=F.chest;for(const k of['Arm','Fore']){if(!b[s+k])continue;const d=R.dir[s+k].clone().applyQuaternion(top);top=Q().setFromUnitVectors(d,F.dirs[s+k]).multiply(top);turn(R,s+k,top)}
      top=F.hips;for(const k of['Thigh','Shin']){if(!b[s+k])continue;const d=R.dir[s+k].clone().applyQuaternion(top);top=Q().setFromUnitVectors(d,F.dirs[s+k]).multiply(top);turn(R,s+k,top)}
      turn(R,s+'Foot',Q().slerp(top,.45))}
    // the lower foot stands on the ground
    const low=Math.min(...['lFoot','rFoot'].filter(s=>b[s]).map(s=>b[s].getWorldPosition(V()).y-R.rest[s].p.y));if(isFinite(low))y=-low;
    if(p.riding&&b.hips)y=lerp(y,93-b.hips.getWorldPosition(V()).y,clamp(p.mountK??1,0,1))}
  face(R,p);const sq=p.squash||0;holder.position.set(p.jx||0,y+(p.lift||0)+F.lift,0);holder.rotation.y=F.yaw;holder.scale.set(1+sq*.05,1-sq*.06+(p.stretch||0),1+sq*.05);
  if(R.limbs<2){holder.position.y-=(p.sitK||0)*30;holder.rotation.z=-((p.lean||0)*.5+(p.sway||0)+(p.nod||0)*.004+(p.headTilt||0)*.35);holder.scale.y-=(p.bob||0)*.006}
  const tint=ch.tint||{};for(const[n,l]of m.tints)for(const x of l){if(tint[n])x.color.set(tint[n]);else x.color.copy(m.base.get(x))}
  holder.updateMatrixWorld(true);return F}
function face(R,p){const set=(k,v)=>{for(const[o,i]of R.m.face[k]||[])o.morphTargetInfluences[i]=Math.max(o.morphTargetInfluences[i],clamp(v,0,1))};for(const l of Object.values(R.m.face))for(const[o,i]of l)o.morphTargetInfluences[i]=0;
  const feel=p.feel||'',talk=p.mouth||0,sm=p.smile||0,T=p.T||0,auto=feel!=='surprised'&&T%3.7>3.57?1:0,shut=e=>Math.max(auto,1-clamp(e??1,0,1));
  set('blinkR',shut(p.eyeL));set('blinkL',shut(p.eyeR));set('open',Math.max(talk,feel==='surprised'?.35:0));
  set('smile',Math.max(sm,feel==='happy'||feel==='laugh'?.9:!feel&&!p.live&&sm>=0?.25:0));set('sad',Math.max(-sm,feel==='sad'?1:feel==='angry'?.7:feel==='scared'?.5:0));
  set('up',Math.max(p.brow||0,-(p.browAng||0),feel==='surprised'?1:feel==='scared'||feel==='sad'?.8:0));set('down',Math.max(p.browAng||0,feel==='angry'?1:0));
  if(!R.m.face.open&&R.b.jaw)turn(R,'jaw',holderHead(R).multiply(rotX(talk*.35)))}
const holderHead=R=>R.b.head?R.b.head.getWorldQuaternion(Q()).multiply(R.rest.head.q.clone().invert()):Q();

// ---------- recorded motions ----------
const MO={};
export function motionData(id){let m=MO[id];if(!m){m=MO[id]={state:'loading'};fetch('/files/motions/'+encodeURIComponent(id)+'.json').then(r=>{if(!r.ok)throw 0;return r.json()}).then(d=>{m.d=d;m.state='ready';onLoad(id)}).catch(()=>{m.state='error';onLoad(id)})}return m}
export const putMotion=(id,d)=>{MO[id]={state:'ready',d}},dropMotion=id=>{delete MO[id]};
// one moment as 38 whole numbers: three turns, eight directions, how high the jump is and how far the person moved sideways
export function packFrame(F){const r=v=>Math.round(v*1000);return[F.hips,F.chest,F.head].flatMap(q=>[r(q.x),r(q.y),r(q.z),r(q.w)]).concat(DIRS.flatMap(k=>F.dirs[k].toArray().map(r)),[Math.round(F.lift*10),Math.round(F.dx*10)])}
export function unpackFrame(a){const F=still(),q=i=>new THREE.Quaternion(a[i],a[i+1],a[i+2],a[i+3]).normalize();F.hips=q(0);F.chest=q(4);F.head=q(8);DIRS.forEach((k,i)=>{F.dirs[k].set(a[12+i*3],a[13+i*3],a[14+i*3]);if(F.dirs[k].lengthSq()<1)F.dirs[k].copy(DOWN[k]);F.dirs[k].normalize()});F.lift=a[36]/10;F.dx=a[37]/10;return F}
export function motionFrame(id,t){const m=motionData(id);if(m.state!=='ready')return null;const fr=m.d.frames,x=clamp(t*m.d.fps,0,fr.length-1),i=Math.floor(x),A=unpackFrame(fr[i]);return i+1<fr.length?{...blend(A,unpackFrame(fr[i+1]),x-i),dx:A.dx}:A}
export function mixFrames(A,B,w){const dx=lerp(A.dx,B.dx,w),F=blend(A,B,w);F.dx=dx;return F}

// ---------- drawing ----------
let GL=null,scene,cam,stool,sun,sky,mood=null,glError='';
// the light follows the average colour of the background (red, green, blue from 0 to 1). null: the normal daylight
export const setMood=m=>{mood=m};
function light(){const m=mood||[1,1,1],top=Math.max(...m,.05),lum=.3*m[0]+.59*m[1]+.11*m[2],k=mood?clamp((lum-.12)/.38,0,1):1,tint=new THREE.Color(m[0]/top,m[1]/top,m[2]/top),w=mood?lerp(.55,.35,k):0;
  sky.color.set(0xffffff).lerp(tint,w);sun.color.set(0xfff3e0).lerp(tint,w*.8);sky.intensity=mood?lerp(.62,1,k):1.15;sun.intensity=mood?lerp(1.45,2.25,k):2.1;scene.environmentIntensity=mood?lerp(.26,.42,k):.45}
function gl(){if(GL||glError)return GL;try{GL=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'})}catch(e){glError='This browser cannot show 3D. Turn on hardware acceleration in the Chrome settings (System), then reload the page.';return null}
  GL.setPixelRatio(1);GL.setSize(1080,1920,false);GL.setScissorTest(true);GL.shadowMap.enabled=true;GL.shadowMap.type=THREE.PCFShadowMap;scene=new THREE.Scene();
  const pm=new THREE.PMREMGenerator(GL);scene.environment=pm.fromScene(new RoomEnvironment(),.04).texture;scene.environmentIntensity=.45;pm.dispose();
  sky=new THREE.HemisphereLight(0xffffff,0xb9a7c9,1.15);scene.add(sky);sun=new THREE.DirectionalLight(0xfff3e0,2.1);sun.position.set(-320,720,620);sun.target.position.set(0,190,0);sun.castShadow=true;sun.shadow.mapSize.set(1024,1024);
  Object.assign(sun.shadow.camera,{left:-330,right:330,top:330,bottom:-330,near:200,far:1700});sun.shadow.bias=-.0006;sun.shadow.normalBias=1.6;sun.shadow.radius=3;const rim=new THREE.DirectionalLight(0xbfd6ff,1.1);rim.position.set(420,380,-420);scene.add(sun,sun.target,rim,holder);
  stool=new THREE.Mesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshStandardMaterial({color:0x8d5a34,roughness:.8,transparent:true}));stool.receiveShadow=true;stool.visible=false;scene.add(stool);
  cam=new THREE.OrthographicCamera(-1,1,1,-1,1,4000);cam.position.set(0,0,2000);return GL}
export const problem=ch=>{gl();const m=model(ch.model);return glError||(m&&m.state==='error'?m.error:'')};
export function warm(ch){const m=model(ch.model);return m&&m.state==='loading'?1:0}
export function info(ch){const m=model(ch.model);return m&&m.state==='ready'?{names:m.names,auto:Object.fromEntries(Object.entries(m.auto).map(([k,b])=>[k,boneName(b)])),face:Object.keys(m.face),tints:[...m.tints.keys()].map(n=>[n,'#'+m.base.get(m.tints.get(n)[0]).getHexString()]),tris:m.tris}:null}
// where the joints are, in the same units and with the same names as rigJoints() of the 2D engine
function jointsNow(R){const b=R.b,g=(s,d)=>{if(!b[s])return d;const v=b[s].getWorldPosition(V());return[v.x,-v.y]},J={},hip=g('hips',[0,-160]);J.hipY=hip[1];
  for(const[i,s]of[[0,'r'],[1,'l']]){J['hip'+i]=g(s+'Thigh',hip);J['knee'+i]=g(s+'Shin',J['hip'+i]);J['foot'+i]=g(s+'Foot',J['knee'+i]);J['sh'+i]=g(s+'Arm',[0,-240]);J['el'+i]=g(s+'Fore',J['sh'+i]);J['hand'+i]=g(s+'Hand',J['el'+i])}
  J.neck=g('neck',b.head?g('head'):[0,-260]);if(b.head){const v=V(0,R.headUp*.5,0).applyQuaternion(holderHead(R)).add(b.head.getWorldPosition(V()));J.head=[v.x,-v.y]}else J.head=[J.neck[0],J.neck[1]-50];return J}
export function joints(ch,p){const R=rigOf(ch);if(!R)return null;setPose(R,ch,p);return jointsNow(R)}
export const canPose=ch=>{const R=rigOf(ch);return!!R&&R.limbs>=2};
// draws the character with its feet at (p.x, ground) of a 2D canvas that is moved and scaled by T. Only the part that can be seen is drawn, in the real pixels of that canvas, so a zoom stays sharp
export function draw(ctx,ch,p,s,ground){const R=rigOf(ch);if(!R||!gl())return null;setPose(R,ch,p);const T=ctx.getTransform(),W=ctx.canvas.width,H=ctx.canvas.height,half=Math.max(230,R.width*.75),top=(p.lift||0)+holder.position.y+600;
  const px=x=>T.a*(p.x+x*s)+T.e,py=y=>T.d*(ground-y*s)+T.f,x0=Math.max(0,Math.floor(px(-half))),x1=Math.min(W,Math.ceil(px(half))),y0=Math.max(0,Math.floor(py(top))),y1=Math.min(H,Math.ceil(py(-60))),w=x1-x0,h=y1-y0;
  const hd=R.b.head?R.b.head.getWorldPosition(V()).add(V(0,R.headUp,0).applyQuaternion(holderHead(R))):V(0,holder.position.y+TALL*holder.scale.y,0),out={x:hd.x,y:-hd.y};
  if(w<2||h<2)return out;const size=GL.getSize(new THREE.Vector2());if(w>size.x||h>size.y){GL.setSize(Math.max(w,size.x),Math.max(h,size.y),false);size.set(Math.max(w,size.x),Math.max(h,size.y))}
  const seat=p.sitK>.05&&!p.riding&&!p.live&&R.b.hips&&R.limbs>=2;stool.visible=!!seat;if(seat){const v=R.b.hips.getWorldPosition(V()),t=Math.max(8,v.y-24);stool.scale.set(118,t,92);stool.position.set(v.x,t/2,v.z-8);stool.rotation.y=holder.rotation.y;stool.material.opacity=Math.min(1,p.sitK*1.5)}
  const ux=x=>((x-T.e)/T.a-p.x)/s,uy=y=>(ground-(y-T.f)/T.d)/s;cam.left=ux(x0);cam.right=ux(x1);cam.top=uy(y0);cam.bottom=uy(y1);cam.updateProjectionMatrix();
  GL.setViewport(0,0,w,h);GL.setScissor(0,0,w,h);GL.setClearColor(0,0);GL.clear();light();GL.render(scene,cam);
  ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.drawImage(GL.domElement,0,size.y-h,w,h,x0,y0,w,h);ctx.restore();return out}
export {THREE};
