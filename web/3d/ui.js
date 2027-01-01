// The 3D screen of Puppet Studio: its home page, the 3D characters, the bones of a character and the webcam motion capture.
// index.html loads this file when 3D Studio is opened, and gives it what it needs in A. Stories, scripts, voices and export are the same as in 2D.
import {SLOTS,DIRS,packFrame,mixFrames,unpackFrame} from './rig.js';
import {loadFinder,LINES,Mapper,evenOut} from './mocap.js';

export function make(A){
const {S,$,esc,rid,lc,nice,api,toast,T3,app,clamp}=A;
const COL={lArm:'#ff7a3d',lFore:'#ffb13d',rArm:'#2f9bff',rFore:'#7cc4ff',lThigh:'#e94fa8',lShin:'#ff9bd2',rThigh:'#2bb673',rShin:'#8ce0b4',body:'#ffffff'}; // the same color on the person, on the character and in the bone list
const ref=ch=>T3.model(ch.model),copy=o=>JSON.parse(JSON.stringify(o));
// every 3D character there is: saved ones, and the two built-in ones unless they were changed and saved
const everyone=()=>{const l=A.lib();return[...A.BUILT3.filter(([n])=>!l.some(c=>lc(c.name)===lc(n))).map(([n])=>({...A.built3(n),id:'built:'+n})),...l]};

// ---------- home ----------
function home(){const list=S.projects.filter(A.is3).sort((a,b)=>b.updated-a.updated);
  app.innerHTML=`<section class="hero"><div><h2>Make the same stories in 3D</h2>
    <p>Import a 3D character, or use the two built-in ones. Scripts, manifests, voices, camera and export work as in 2D Studio.</p>
    <form id="newp3"><input id="np-name" placeholder="Project name" aria-label="Project name" autocomplete="off"><select id="np-aspect" aria-label="Video shape"><option value="9:16">Vertical 9:16 (Shorts)</option><option value="16:9">Wide 16:9</option></select><button class="main">New 3D project</button><label class="btn ghost" style="background:#22145e;color:#ffd23f;border-color:#ffd23f">Import manifest<input type="file" data-manifest="new" accept=".json,.zip,image/*" multiple hidden></label></form>
    <p class="hint" style="color:#fff">A story made for 2D can be imported here too. It becomes a 3D project, and the 2D one stays as it is.</p></div>
    <canvas id="heroc" width="960" height="540" aria-label="Sample 3D scene"></canvas></section>
    <div class="tiles"><button class="tile" data-act="go3" data-id="mocap"><i>🎥</i><div><b>Motion capture</b><span>Stand in front of the webcam and a 3D character moves like you</span></div></button>
      <button class="tile" data-act="go3" data-id="chars"><i>🧍</i><div><b>3D characters</b><span>Import GLB, glTF or VRM files and match their bones</span></div></button></div>
    ${A.projCards(list)}`;
  $('newp3').onsubmit=e=>{e.preventDefault();const p=A.newProject3($('np-name').value.trim(),$('np-aspect').value);S.projects.push(p);A.save(p,1);Object.assign(S,{pid:p.id,sid:p.scenes[0].id,tab:'scenes',view:'project'});A.render()};
  demo();A.wireCards()}
function demo(){const c=$('heroc'),p=A.newProject3('demo','16:9');p.scenes[0].cast.forEach((x,i)=>x.x=i?64:36);const comp=A.compile(p.scenes[0],p),g=c.getContext('2d'),t0=performance.now();
  const f=now=>{if(!document.contains(c))return;g.setTransform(960/1707,0,0,540/960,0,0);A.drawScene(g,p.scenes[0],p,comp,((now-t0)/1000)%(comp.total+1));requestAnimationFrame(f)};requestAnimationFrame(f)}

// ---------- 3D characters ----------
const importBar=()=>`<div class="flex" style="margin-top:12px"><label class="btn main" style="flex-direction:row;align-items:center">Import 3D character<input type="file" id="m3-file" accept=".glb,.gltf,.vrm,.bin,.zip,image/*" multiple hidden></label><label class="btn ghost" style="flex-direction:row;align-items:center">Import a folder<input type="file" id="m3-dir" webkitdirectory multiple hidden></label></div>
    <p class="hint" id="m3-msg" role="status"></p>
    <p class="hint">Use a rigged <b>GLB</b>, <b>glTF</b> or <b>VRM</b> file, one file per character. The file name becomes the character's name. Bones with the usual names (Mixamo, VRM, Blender Rigify, Unreal) are found on their own. Blink, talk and smile need blend shapes in the model. An FBX file has to be exported as GLB first, for example in Blender. A zip or folder can hold many characters.</p>`;
const builtLeft=p=>A.BUILT3.filter(([n])=>!A.lib().some(c=>lc(c.name)===lc(n))&&!(p&&p.chars.some(c=>lc(c.name)===lc(n))));
function wireImport(p){const go=async e=>{const fl=[...e.target.files];e.target.value='';if(fl.length)await importFiles(fl,p)};$('m3-file').onchange=go;$('m3-dir').onchange=go;
  const left=p?builtLeft(p):[];if(left.length){const b=document.createElement('div');b.className='flex';b.style.marginTop='8px';b.innerHTML=left.map(([n])=>`<button class="small" data-act="b3add" data-id="${esc(n)}">Add ${esc(n)} (built in)</button>`).join('');$('m3-msg').before(b)}}
function chars(){const l=everyone();app.innerHTML=`<div class="tabs"><button data-act="go3" data-id="home">← 3D Studio</button><span class="sep"></span><button data-act="go3" data-id="mocap">Motion capture</button></div>
   <div class="card"><div class="phead"><h2>3D characters</h2><span class="count">${l.length}</span></div><div class="chars">${l.map(c=>`<div class="card"><canvas data-t3="${esc(c.id)}" width="300" height="400"></canvas><b>${esc(c.name)}</b><span class="hint" data-t3i="${esc(c.id)}" style="margin:0"></span><span class="flex" style="justify-content:center"><button class="small" data-act="t3edit" data-id="${esc(c.id)}">Edit</button>${c.id.startsWith('built:')?'':`<button class="small danger" data-act="libdel" data-id="${esc(c.id)}" aria-label="Delete ${esc(c.name)} for good">✕</button>`}</span></div>`).join('')}</div>${importBar()}
   <p class="hint">These characters are kept for every 3D project. 2D characters are separate, and stay in 2D Studio.</p></div>`;
  wireImport(null);pics()}
const about=ch=>{const m=ref(ch),i=T3.info(ch);if(T3.problem(ch))return'Could not be read';if(!i)return'Loading…';const n=Object.keys(T3.slotsOf(ch)).length;return T3.canPose(ch)?`${n} bones matched${i.face.includes('open')?', face moves':''}`:'No skeleton found'};
function pics(){const l=everyone();document.querySelectorAll('canvas[data-t3]').forEach(c=>{const ch=l.find(x=>x.id===c.dataset.t3);if(ch){A.drawThumb(c,ch);const i=document.querySelector(`[data-t3i="${CSS.escape(ch.id)}"]`);if(i)i.textContent=about(ch)}})}

// ---------- import ----------
const ext=n=>(/\.[^.]+$/.exec(n)||[''])[0].toLowerCase(),base=n=>String(n).replace(/\\/g,'/').split('/').pop(),bare=n=>base(n).replace(/\.[^.]+$/,'');
const b64=f=>new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=()=>no(new Error(f.name+' could not be read'));r.readAsDataURL(f)});
// a .gltf with its .bin and pictures beside it becomes one file
async function pack(f,all){let j;try{j=JSON.parse(await f.text())}catch(e){throw new Error(f.name+' is not a valid glTF file')}
  for(const x of[...(j.buffers||[]),...(j.images||[])])if(x.uri&&!/^data:/.test(x.uri)){const n=lc(base(decodeURIComponent(x.uri))),q=all.find(y=>lc(y.name)===n);if(!q)throw new Error(`${f.name} needs the file ${base(decodeURIComponent(x.uri))}. Pick all its files together, or import the folder`);x.uri=(await b64(q)).replace(/^data:[^;,]*/,'data:'+(x.mimeType||({'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'})[ext(q.name)]||'application/octet-stream'))}
  return new File([JSON.stringify(j)],f.name,{type:'model/gltf+json'})}
// the json next to a model: how its bones, colors and poses are set
function clean(o){const k=A.cleanPack(o)||{poses:[]},r={poses:k.poses||[]};if(k.voice)r.voice=k.voice;if(k.about)r.about=k.about;if(!o||typeof o!=='object')return r;
  if(isFinite(o.turn))r.turn=clamp(+o.turn,-180,180);const pairs=(v,ok)=>v&&typeof v==='object'?Object.fromEntries(Object.entries(v).slice(0,80).filter(ok)):null;
  const b=pairs(o.bones,([s,n])=>SLOTS.some(x=>x[0]===s)&&typeof n==='string'&&n.length<200),t=pairs(o.tint||o.colors,([n,c])=>n.length<100&&/^#[0-9a-f]{6}$/i.test(c));if(b)r.bones=b;if(t)r.tint=t;return r}
const packFor=(path,packs)=>{const dir=String(path).split('/').slice(0,-1).join('/'),same=packs.filter(x=>x.path.split('/').slice(0,-1).join('/')===dir),n=lc(bare(path));const x=same.find(x=>lc(bare(x.path))===n)||(dir&&same.length===1?same[0]:null);return clean(x&&(x.pack||x.json))};
const fresh=(name,m,k)=>({id:rid(),name,kind:'model',model:{id:m.id,url:m.url},bones:k.bones||{},turn:k.turn||0,tint:k.tint||{},poses:k.poses||[],voice:k.voice&&!k.voice.startsWith('hi_')?k.voice:A.defVoice(),...(k.about&&{about:k.about})});
async function importFiles(fl,p){const say=t=>{const m=$('m3-msg');if(m)m.textContent=t;toast(t)},items=[],packs=[],bad=[];
  for(const f of fl)if(ext(f.name)==='.json'&&f.size<65536)try{packs.push({path:f.webkitRelativePath||f.name,pack:JSON.parse(await f.text())})}catch(e){}
  const todo=fl.filter(f=>['.glb','.gltf','.vrm','.zip'].includes(ext(f.name)));let n=0;
  if(!todo.length){const o=fl.find(f=>/\.(fbx|obj|blend|dae|3ds|max)$/i.test(f.name));say(o?`${o.name}: this kind of file can't be used. Export it as GLB first, for example in Blender (File, Export, glTF 2.0).`:'No 3D model found. Pick a GLB, glTF or VRM file.');return}
  for(const f of todo){n++;say(`Importing ${f.name} (${n} of ${todo.length})…`);
    try{if(ext(f.name)==='.zip'){const r=await api('/api/import_zip?models=1',{method:'POST',body:f});r.files.forEach(x=>A.dropAsset(x));packs.push(...r.packs.map(x=>({path:x.path,pack:x.json})));items.push(...r.models.map(x=>({path:x.path,ref:{id:x.id,url:x.url}})))}
      else{const g=ext(f.name)==='.gltf'?await pack(f,fl):f,r=await api(`/api/upload?kind=model&name=${encodeURIComponent(f.name)}`,{method:'POST',body:g});items.push({path:f.webkitRelativePath||f.name,ref:r})}}catch(e){bad.push(`${f.name}: ${e.message}`)}}
  const made=[];
  for(const it of items){const m=await T3.model(it.ref).done;if(m.state==='error'){bad.push(`${base(it.path)}: ${m.error}`);A.dropAsset(it.ref);continue}
    const k=packFor(it.path,packs),name=nice(bare(it.path));let c=p&&p.chars.find(x=>lc(x.name)===lc(name)),old=!!c;
    if(!c){const l=A.lib().find(x=>lc(x.name)===lc(name));if(l){old=true;c={...copy(l),id:rid(),libId:l.id};if(p)p.chars.push(c)}}
    if(c){c.model={id:it.ref.id,url:it.ref.url};c.bones=k.bones||{};c.tint=k.tint||{};c.turn=k.turn||0;for(const z of k.poses)c.poses=(c.poses||[]).filter(y=>y.name!==z.name).concat(z)}
    else{c=fresh(name,it.ref,k);if(p)p.chars.push(c)}
    A.libPut(c);made.push([c,old])}
  if(p)A.save(p,1);A.libSync();A.render();toast('');
  const row=([c,old])=>{const i=T3.info(c),pose=T3.canPose(c),miss=['head','lArm','lFore','rArm','rFore','lThigh','lShin','rThigh','rShin'].filter(s=>!T3.slotsOf(c)[s]);return`<li><b>${esc(c.name)}</b>${old?' (new model, same name)':''}: ${pose?`${Object.keys(T3.slotsOf(c)).length} bones matched${miss.length?'. Not found: '+esc(miss.map(s=>SLOTS.find(x=>x[0]===s)[1]).join(', '))+'. Pick them in Edit, Bones':''}`:'no skeleton was found, so it moves as one piece'}${i.face.length?'. The face can move':'. The face stays still, because the model has no blend shapes for it'}${i.tris>150000?`. It is very detailed (${Math.round(i.tris/1000)} thousand triangles), so playing may be slow`:''}.</li>`};
  $('mbody').innerHTML=`<h2>${made.length?`${made.length} 3D character${made.length>1?'s':''} ready`:'Nothing was imported'}</h2>${made.length?`<ul class="implist">${made.map(row).join('')}</ul>`:''}${bad.length?`<ul class="err">${bad.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}
    <p class="hint">Press Edit on a character to turn it, change colors, pick bones or choose its voice.</p><div class="flex"><button class="main" data-act="closem">OK</button></div>`;$('modal').hidden=false}

// ---------- manifests ----------
// 3D characters and motions in a story's zip. A character or motion you already have is never changed
async function mfChars(p,got){const added=[],kept=[],cast=new Set(got.m.scenes.flatMap(s=>Array.isArray(s.cast)?s.cast:[]).map(e=>lc(typeof e==='string'?e:e&&(e.character||e.name))));
  for(const x of got.models||[]){const name=nice(bare(x.path)),r={id:x.id,url:x.url};if(!cast.has(lc(name))||[...p.chars,...A.lib()].some(c=>lc(c.name)===lc(name))){if(cast.has(lc(name)))kept.push(name);A.dropAsset(r);continue}
    const c=fresh(name,r,packFor(x.path,got.packs||[]));p.chars.push(c);A.libPut(c);added.push(name)}
  for(const m of got.motions||[])if(!A.motions().some(x=>x.name===m.name))await api('/api/motions/'+rid(),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(m)});
  await A.loadMotions();return{added,kept}}
// a role without a 3D character of its own: a built-in one plays it. "characters_3d" of the manifest can pick which, and its colors
function stand(p,m,who,twin){const d=Object.entries(m.characters_3d&&typeof m.characters_3d==='object'?m.characters_3d:{}).find(([n])=>lc(n)===lc(who)),o=d&&d[1]&&typeof d[1]==='object'?d[1]:null,self=A.BUILT3.find(([n])=>lc(n)===lc(who));
  const c=A.built3(self?self[0]:who,o&&typeof o.model==='string'?o.model:self?self[0]:A.BUILT3[p.chars.length%A.BUILT3.length][0]);if(o){const k=clean(o);Object.assign(c,{tint:k.tint||{},turn:k.turn||0,poses:k.poses,...(k.about&&{about:k.about})})}else if(!self)c.guess=1;
  if(twin){if(!(c.poses||[]).length)c.poses=copy(twin.poses||[]);for(const k of['voice','voiceDesc','voiceWords'])if(twin[k])c[k]=twin[k]}return c}
function forManifest(p,files){const characters={},used=new Set(p.scenes.flatMap(s=>s.cast.map(c=>c.charId)));
  for(const c of p.chars)if(c.kind==='model'&&used.has(c.id)){const k={...(c.turn&&{turn:c.turn}),...(Object.keys(c.bones||{}).length&&{bones:c.bones}),...(Object.keys(c.tint||{}).length&&{tint:c.tint}),...((c.poses||[]).length&&{poses:c.poses}),...(c.about||{})};
    if(c.model.id)files.push({id:c.model.id,model:c.name,pack:{name:c.name,...k}});else characters[c.name]={model:bare(c.model.url),...k}}
  return{characters:Object.keys(characters).length?characters:null,motions:[...new Set(p.scenes.flatMap(s=>A.compile(s,p).lines).filter(l=>l.name==='motion').map(l=>l.args.m.id))]}}

// ---------- a 3D character in the Edit window ----------
const boneRow=(ch,i,s,label)=>{const mine=(ch.bones||{})[s],auto=i.auto[s];return`<label><span><span class="dot" style="background:${COL[s]||'transparent'}"></span>${esc(label)}</span><select data-bone="${s}"><option value="*"${mine===undefined?' selected':''}>${auto?'Auto: '+esc(auto):'Not found'}</option><option value=""${mine===''?' selected':''}>Leave out</option>${i.names.map(n=>`<option value="${esc(n)}"${mine===n?' selected':''}>${esc(n)}</option>`).join('')}</select></label>`};
const boneTable=ch=>{const i=T3.info(ch);return i?`<div class="bones">${SLOTS.map(([s,l])=>boneRow(ch,i,s,l)).join('')}</div>`:`<p class="hint">${esc(T3.problem(ch)||'Loading the model…')}</p>`};
function wireBones(box,ch,done){box.querySelectorAll('[data-bone]').forEach(el=>el.onchange=()=>{ch.bones={...(ch.bones||{})};if(el.value==='*')delete ch.bones[el.dataset.bone];else ch.bones[el.dataset.bone]=el.value;done()})}
function editBlock(ch){return`<div id="e3"><div class="flex"><label class="btn ghost" style="flex-direction:row;align-items:center">Choose another 3D file<input type="file" id="e3-file" accept=".glb,.gltf,.vrm" hidden></label><label style="flex:1;min-width:160px">Turn (if it looks the wrong way)<input type="range" id="e3-turn" min="-180" max="180" step="5" value="${+ch.turn||0}"></label></div><p class="hint" id="e3-msg" role="status"></p>
    <div id="e3-tint"></div><details class="fold" id="e3-bd"${S.boneOpen?' open':''}><summary><b>Bones</b><span class="sum" id="e3-bs"></span></summary><p class="hint" style="margin-top:4px">The app finds the bones by their names. If an arm or leg moves wrongly, pick the right bone here. Left and right are the character's own.</p><div id="e3-bones"></div><button class="small" id="e3-auto" style="margin-top:8px">Find them again</button></details></div>`}
let shown='';
function wireEdit(){const ch=A.edit();shown='';if(!ch)return;$('e3-turn').oninput=e=>{ch.turn=+e.target.value;A.edPreview()};$('e3-bd').ontoggle=e=>{S.boneOpen=e.target.open};$('e3-auto').onclick=()=>{ch.bones={};shown='';editInfo();A.edPreview()};
  $('e3-file').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;const say=t=>{if($('e3-msg'))$('e3-msg').textContent=t};say('Uploading…');
    try{const g=ext(f.name)==='.gltf'?await pack(f,[f]):f,r=await api(`/api/upload?kind=model&name=${encodeURIComponent(f.name)}`,{method:'POST',body:g}),m=await T3.model(r).done;if(m.state==='error'){A.dropAsset(r);throw new Error(m.error)}if(A.edit()!==ch)return;ch.model={id:r.id,url:r.url};ch.bones={};ch.tint={};shown='';say('');editInfo();A.edPreview()}catch(err){say(err.message)}};
  editInfo()}
function editInfo(){const ch=A.edit();if(!ch||ch.kind!=='model'||!$('e3'))return;const i=T3.info(ch),bad=T3.problem(ch),key=ch.model.url+!!i+bad;if(key===shown)return;shown=key;const again=()=>{const n=Object.keys(T3.slotsOf(ch)).length;$('e3-bs').textContent=i?`${n} of ${SLOTS.length} matched`:''};
  $('e3-msg').textContent=bad||(i?`${i.names.length} bones, ${i.tris.toLocaleString()} triangles. ${i.face.length?'The face can move.':'The model has no blend shapes, so the face stays still.'}`:'Loading the model…');
  $('e3-bones').innerHTML=boneTable(ch);wireBones($('e3-bones'),ch,()=>{again();A.edPreview()});again();
  $('e3-tint').innerHTML=i&&i.tints.length?`<div class="flex">${i.tints.slice(0,14).map(([n,c])=>`<label>${esc(nice(n))}<input type="color" data-tint="${esc(n)}" value="${esc((ch.tint||{})[n]||c)}"></label>`).join('')}</div>`:'';
  $('e3-tint').querySelectorAll('[data-tint]').forEach(el=>el.oninput=()=>{ch.tint={...(ch.tint||{}),[el.dataset.tint]:el.value};A.edPreview()})}

// ---------- webcam motion capture ----------
let M=null; // the open page
function leave(){if(M){M.gone=1;stopCam();clearInterval(M.iv);M=null}}
function stopCam(){if(!M)return;if(M.stream)M.stream.getTracks().forEach(t=>t.stop());if(M.v){M.v.pause();M.v.onended=null;if(M.url)URL.revokeObjectURL(M.url)}M.stream=M.v=M.url=null;M.map.clear();M.res=null}
const who=()=>everyone().find(c=>c.id===S.mcChar)||everyone()[0];
function mocap(){const l=everyone(),ch=who();S.mcChar=ch.id;M={map:new Mapper(),ch:copy(ch),v:null,F:null,seen:null,mode:'idle',rec:[],take:null,play:null,raws:[],iv:0};M.map.mirror=S.mcMirror!==false;M.map.smooth=S.mcSmooth??.5;
  app.innerHTML=`<div class="tabs"><button data-act="go3" data-id="home">← 3D Studio</button><span class="sep"></span><button data-act="go3" data-id="chars">3D characters</button></div>
   <div class="mc"><div class="stack"><div class="card"><div class="shead"><h2>1. You</h2><div class="seen" id="mc-seen"><span>Body</span><span>Legs</span><span>Feet</span></div></div>
     <div class="mcbox"><canvas id="mc-cam" width="960" height="540" aria-label="Camera picture with the skeleton"></canvas><div class="mcbig" id="mc-big">Turn on the camera to start</div></div>
     <div class="flex" style="margin-top:10px"><button class="main" id="mc-on">Turn on camera</button><select id="mc-dev" aria-label="Camera" hidden></select><label class="btn ghost" style="flex-direction:row;align-items:center">Use a video file<input type="file" id="mc-file" accept="video/*" hidden></label></div>
     <p class="hint" id="mc-msg" role="status">Stand 2 to 3 metres away, so that your whole body is in the picture, with good light on you. One person at a time.</p>
     <p class="hint">The camera picture stays on this computer. Only the movement is saved, never the video.</p></div>
    <div class="card"><h2>3. Record a motion</h2><div class="flex"><button class="ghost" id="mc-cal" disabled>Stand straight (set up)</button><label class="row">Length<select id="mc-len">${[3,5,8,10,15,20,30,60].map(n=>`<option value="${n}"${n===(S.mcLen||5)?' selected':''}>${n}s</option>`).join('')}</select></label><button class="main" id="mc-rec" disabled>Record</button></div>
     <p class="hint" id="mc-rmsg" role="status">First press Stand straight: stand still, arms down, and look at the camera. Then the app knows your size, and can follow steps and jumps.</p>
     <div id="mc-take" hidden><div class="flex" style="margin-top:8px"><input id="mc-name" placeholder="Name, like bhangra" aria-label="Name of the motion" autocomplete="off" maxlength="30" style="flex:1;min-width:150px"><button class="main small" id="mc-save">Save motion</button><button class="small ghost" id="mc-drop">Throw away</button></div></div></div></div>
   <div class="stack"><div class="card"><div class="shead"><h2>2. Your character</h2><select id="mc-who" aria-label="3D character">${l.map(c=>`<option value="${esc(c.id)}"${c.id===ch.id?' selected':''}>${esc(c.name)}</option>`).join('')}</select></div>
     <canvas id="mc-char" width="720" height="800" aria-label="3D character"></canvas>
     <div class="flex" style="margin-top:10px"><label class="row"><input type="checkbox" id="mc-mir"${M.map.mirror?' checked':''}>Mirror</label><label class="row"><input type="checkbox" id="mc-lines"${S.mcLines?' checked':''}>Show bones</label><label class="row" style="flex:1;min-width:150px">Smooth<input type="range" id="mc-sm" min="0" max="1" step="0.05" value="${M.map.smooth}" style="flex:1"></label></div>
     <details class="fold" id="mc-bd" style="margin-top:8px"${S.boneOpen?' open':''}><summary><b>Match the bones</b><span class="sum" id="mc-bs"></span></summary><p class="hint" style="margin-top:4px">Each part of your body moves one bone of the character. They are found on their own. If a part moves wrongly, pick another bone: the colors are the same as on your skeleton.</p><div id="mc-bones"></div><div class="flex" style="margin-top:8px"><button class="small main" id="mc-bsave">Save for this character</button><button class="small ghost" id="mc-bauto">Find them again</button></div></details></div>
    <div class="card"><h2>Saved motions</h2><div id="mc-list"></div></div></div></div>`;
  $('mc-on').onclick=()=>M.v?off():camera();$('mc-dev').onchange=e=>{S.mcDev=e.target.value;camera()};$('mc-file').onchange=e=>{const f=e.target.files[0];e.target.value='';if(f)video(f)};
  $('mc-who').onchange=e=>{S.mcChar=e.target.value;M.ch=copy(who());M.boneKey='';bones()};$('mc-mir').onchange=e=>{S.mcMirror=M.map.mirror=e.target.checked;M.map.clear();M.map.cal=null};$('mc-lines').onchange=e=>{S.mcLines=e.target.checked};$('mc-sm').oninput=e=>{S.mcSmooth=M.map.smooth=+e.target.value};$('mc-len').onchange=e=>{S.mcLen=+e.target.value};
  $('mc-cal').onclick=()=>count(3,()=>{M.raws=[];M.map.facing();M.mode='cal';M.until=performance.now()+1300;big('Hold still')});$('mc-rec').onclick=()=>M.mode==='rec'?endRec():count(M.isFile?0:3,()=>{M.rec=[];M.play=null;M.mode='rec';M.t0=performance.now();$('mc-rec').textContent='Stop';if(M.isFile&&M.v){M.v.currentTime=0;M.v.play()}});
  $('mc-save').onclick=keep;$('mc-drop').onclick=()=>{M.take=M.play=null;$('mc-take').hidden=true;rmsg('')};$('mc-bd').ontoggle=e=>{S.boneOpen=e.target.open};$('mc-bsave').onclick=saveBones;$('mc-bauto').onclick=()=>{M.ch.bones={};M.boneKey='';bones()};
  bones();list();const me=M,tick=()=>{if(me.gone||!document.contains($('mc-cam'))){if(M===me)leave();return}try{frame()}catch(e){if(!me.err){me.err=1;console.error(e);msg('The skeleton finder stopped: '+e.message)}}requestAnimationFrame(tick)};requestAnimationFrame(tick)}
const msg=t=>{const m=$('mc-msg');if(m)m.textContent=t},rmsg=t=>{const m=$('mc-rmsg');if(m)m.textContent=t},big=(t,num)=>{const b=$('mc-big');if(b&&b.textContent!==String(t)){b.textContent=t;b.classList.toggle('num',!!num)}};
function bones(){if(!M)return;const i=T3.info(M.ch),key=M.ch.model.url+!!i+T3.problem(M.ch);if(key===M.boneKey)return;M.boneKey=key;const again=()=>{$('mc-bs').textContent=i?`${Object.keys(T3.slotsOf(M.ch)).length} of ${SLOTS.length} matched`:''};$('mc-bones').innerHTML=boneTable(M.ch);wireBones($('mc-bones'),M.ch,again);again()}
async function saveBones(){const c=copy(M.ch);if(String(c.id).startsWith('built:')){c.id=rid()}else c.libId=c.id;await A.libPut(c);A.libSync();S.mcChar=c.libId;M.ch={...c,id:c.libId};const s=$('mc-who');s.innerHTML=everyone().map(x=>`<option value="${esc(x.id)}"${x.id===c.libId?' selected':''}>${esc(x.name)}</option>`).join('');toast(`Bones saved for ${c.name}`)}
function buttons(){const on=!!(M&&M.v);$('mc-on').textContent=on?'Turn off':'Turn on camera';$('mc-on').className=on?'ghost':'main';$('mc-cal').disabled=$('mc-rec').disabled=!on}
function off(){clearInterval(M.iv);M.mode='idle';stopCam();M.F=null;big('Turn on the camera to start');msg('The camera is off.');$('mc-rec').textContent='Record';buttons()}
async function ready(me){if(!me.finder){big('Getting the skeleton finder ready…');me.finder=await loadFinder()}}
async function camera(){const me=M;stopCam();me.isFile=false;me.map.cal=null;big('Turning on the camera…');$('mc-on').disabled=true;
  try{if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia)throw new Error('This browser cannot use the camera. Try Chrome or Edge.');
    const st=await navigator.mediaDevices.getUserMedia({audio:false,video:{width:{ideal:1280},height:{ideal:720},frameRate:{ideal:30},...(S.mcDev?{deviceId:{ideal:S.mcDev}}:{facingMode:'user'})}});if(me.gone){st.getTracks().forEach(t=>t.stop());return}me.stream=st;
    const v=document.createElement('video');v.muted=true;v.playsInline=true;v.srcObject=st;await v.play();await ready(me);if(me.gone||me.stream!==st){st.getTracks().forEach(t=>t.stop());return}me.v=v;st.getVideoTracks()[0].onended=()=>{if(!me.gone&&me.stream===st){off();msg('The camera was unplugged or taken by another program.')}};
    const d=(await navigator.mediaDevices.enumerateDevices()).filter(x=>x.kind==='videoinput'),s=$('mc-dev');if(me.gone)return;s.hidden=d.length<2;const now=st.getVideoTracks()[0].getSettings().deviceId;s.innerHTML=d.map((x,i)=>`<option value="${esc(x.deviceId)}"${x.deviceId===now?' selected':''}>${esc(x.label||'Camera '+(i+1))}</option>`).join('');
    big('');msg('Stand straight in front of the camera, so that your whole body can be seen.')}
  catch(e){if(me.gone)return;stopCam();big('No camera');msg(e.name==='NotAllowedError'?'The camera was blocked. Press the camera sign next to the address at the top, choose Allow, then try again.':e.name==='NotFoundError'?'No camera was found. Plug one in, or use a video file.':e.name==='NotReadableError'?'The camera is busy in another program, like Zoom or Teams. Close it and try again.':'Could not start: '+e.message)}
  $('mc-on').disabled=false;buttons()}
async function video(f){const me=M;stopCam();me.isFile=true;me.map.cal=null;const url=URL.createObjectURL(f),v=document.createElement('video');v.muted=true;v.playsInline=true;v.src=url;me.url=url;big('Opening the video…');
  try{await new Promise((ok,no)=>{v.onloadeddata=ok;v.onerror=()=>no(new Error('this browser cannot play the video'))});await ready(me);if(me.gone)return;me.v=v;me.url=url;$('mc-mir').checked=me.map.mirror=false;v.onended=()=>{if(me.mode==='rec')endRec()};await v.play();big('');msg('Playing the video. Record starts it again from the beginning. Mirror is off for videos.')}catch(e){if(me.gone)return;stopCam();big('');msg('Could not open it: '+e.message)}buttons()}
function count(n,fn){clearInterval(M.iv);M.play=null;M.mode='count';const me=M;if(!n){big('');fn();return}big(n,1);M.iv=setInterval(()=>{n--;if(me.gone||!me.v){clearInterval(me.iv);return}if(n>0)big(n,1);else{clearInterval(me.iv);big('');fn()}},1000)}
function frame(){const now=performance.now(),v=M.v;
  if(v&&v.readyState>=2&&v.currentTime!==M.vt){M.vt=v.currentTime;const t=Math.max(now,(M.lt||0)+1);M.lt=t;M.res=M.finder.detectForVideo(v,t);const r=M.map.read(M.res,v.videoWidth/v.videoHeight,M.isFile?v.currentTime:now/1000);M.F=r&&r.F;M.seen=r&&r.seen;
    if(M.mode==='cal'&&r)M.raws.push(M.map.raw);
    if(M.mode==='rec'&&M.F)M.rec.push({t:M.isFile?v.currentTime:now/1000,F:M.F});
    document.querySelectorAll('#mc-seen span').forEach((e,i)=>e.classList.toggle('on',!!M.seen&&!!M.seen[['body','legs','feet'][i]]));if(M.mode==='idle')big(M.F?'':'I cannot see you yet')}
  if(M.mode==='cal'&&now>M.until&&(M.raws.length>11||now>M.until+4000)){M.mode='idle';big('');rmsg(M.map.calibrate(M.raws)?`Set up is done.${M.map.cal.feet?'':' Your feet were not in the picture, so jumps are not followed. Move back a little for that.'} Press Record when you are ready.`:'I could not see you well enough. Stand so that your face and body are in the picture, then try again.')}
  if(M.mode==='rec'){const s=(now-M.t0)/1000,max=+$('mc-len').value;rmsg(`Recording… ${s.toFixed(1)} of ${max}s`);if(s>=max)endRec()}
  drawCam(v);drawChar(now)}
function drawCam(v){const c=$('mc-cam'),g=c.getContext('2d');if(!v){g.fillStyle='#15161a';g.fillRect(0,0,c.width,c.height);return}const h=Math.round(960*v.videoHeight/v.videoWidth)||540,H=Math.min(h,960),W=Math.round(H*v.videoWidth/v.videoHeight)||960;if(c.width!==W||c.height!==H){c.width=W;c.height=H}
  const mir=M.map.mirror;g.save();if(mir){g.translate(W,0);g.scale(-1,1)}g.drawImage(v,0,0,W,H);const P=M.res&&M.res.landmarks&&M.res.landmarks[0];
  if(P&&M.F){const ok=i=>(P[i].visibility??1)>.4,side=new Map([['11,13','Arm'],['13,15','Fore'],['12,14','Arm'],['14,16','Fore'],['23,25','Thigh'],['25,27','Shin'],['24,26','Thigh'],['26,28','Shin']]);g.lineCap='round';g.lineWidth=Math.max(4,H/90);
    for(const[a,b]of LINES){if(!ok(a)||!ok(b))continue;const k=side.get(a+','+b),left=(a%2===1)!==(mir!==M.map.flip);g.strokeStyle=k?COL[(left?'l':'r')+k]:COL.body;g.beginPath();g.moveTo(P[a].x*W,P[a].y*H);g.lineTo(P[b].x*W,P[b].y*H);g.stroke()}
    g.fillStyle='#fff';g.strokeStyle='#1d1b22';g.lineWidth=2;for(const i of new Set(LINES.flat()))if(ok(i)){g.beginPath();g.arc(P[i].x*W,P[i].y*H,Math.max(4,H/110),0,7);g.fill();g.stroke()}}
  g.restore();if(M.mode==='rec'){g.fillStyle='#d7263d';g.beginPath();g.arc(W-28,28,12,0,7);g.fill()}}
function drawChar(now){const c=$('mc-char'),g=c.getContext('2d'),k=c.height/560;g.setTransform(k,0,0,k,0,0);const w=c.width/k;g.fillStyle='#bfe3ee';g.fillRect(0,0,w,560);g.fillStyle='#a9cf9a';g.fillRect(0,470,w,90);
  const p=A.poseAt('x',now/1000,{init:{x:{x:0,facing:0,sit:0}},lines:[]});let F=null;if(M.play){const n=M.play.frames.length-1,t=Math.max(0,(now-M.play.t0)/1000*30)%(n+15);F=unpackFrame(M.play.frames[Math.min(n,Math.floor(t))]);F.dx-=M.play.frames[0][37]/10}else if(M.F)F=M.F;
  if(F)p.live=F;p.x=w/2+clamp(F?F.dx:0,-w/2+60,w/2-60);g.fillStyle='rgba(0,0,0,.16)';g.beginPath();g.ellipse(p.x,500,70*clamp(1-(F?F.lift:0)/300,.4,1),14,0,0,7);g.fill();
  if(!T3.draw(g,M.ch,p,1,500)){g.fillStyle='#1d1b22';g.font='800 20px Nunito,sans-serif';g.textAlign='center';g.fillText(T3.problem(M.ch)?'This model could not be read':'Loading the character…',w/2,280);g.textAlign='left';return}
  if(M.play){g.fillStyle='rgba(20,16,28,.72)';g.beginPath();g.roundRect(12,12,g.measureText('').width+150,34,10);g.fill();g.fillStyle='#fff';g.font='800 16px Nunito,sans-serif';g.fillText('Playing the motion',24,35)}
  if(S.mcLines&&T3.canPose(M.ch)){const J=T3.joints(M.ch,p),at=([x,y])=>[p.x+x,500+y],ln=(a,b,col)=>{g.strokeStyle=col;g.lineWidth=5;g.lineCap='round';g.beginPath();g.moveTo(...at(a));g.lineTo(...at(b));g.stroke()};ln(J.neck,J.head,COL.body);ln(J.neck,[(J.hip0[0]+J.hip1[0])/2,(J.hip0[1]+J.hip1[1])/2],COL.body);ln(J.sh0,J.sh1,COL.body);ln(J.hip0,J.hip1,COL.body);
    for(const[i,s]of[[0,'r'],[1,'l']]){ln(J['sh'+i],J['el'+i],COL[s+'Arm']);ln(J['el'+i],J['hand'+i],COL[s+'Fore']);ln(J['hip'+i],J['knee'+i],COL[s+'Thigh']);ln(J['knee'+i],J['foot'+i],COL[s+'Shin'])}}}
function endRec(){M.mode='idle';$('mc-rec').textContent='Record';big('');const fr=evenOut(M.rec,mixFrames);M.rec=[];if(fr.length<15){rmsg('I did not see you long enough. Stand in the picture and try again.');return}
  const x0=fr[0].dx;fr.forEach(f=>f.dx-=x0);M.take=fr.map(packFrame);M.play={frames:M.take,t0:performance.now()};$('mc-take').hidden=false;rmsg(`Recorded ${((fr.length-1)/30).toFixed(1)}s. It plays on the character now. Give it a name to keep it.`);$('mc-name').focus()}
async function keep(){const n=$('mc-name'),name=lc(n.value).replace(/[^\p{L}\p{M}\p{N}_ -]+/gu,' ').replace(/\s+/g,' ').trim();if(!name||!M.take){n.focus();rmsg('Type a name first.');return}if(/\d+(\.\d+)?s$/.test(name)){rmsg('A name cannot end with a time like 3s. Use another one.');return}const old=A.motions().find(m=>m.name===name);if(old){rmsg(`There is already a motion called "${name}". Use another name, or delete that one first.`);n.focus();return}
  const b=$('mc-save'),me=M,id=rid();b.disabled=true;try{const d={name,frames:M.take};await api('/api/motions/'+id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});await A.loadMotions();if(me.gone)return;M.take=null;n.value='';$('mc-take').hidden=true;rmsg(`Saved. In the script of a 3D story, write: ${M.ch.name}: motion ${name}`);list()}catch(e){rmsg('Not saved: '+e.message)}if(!me.gone)b.disabled=false}
function list(){const el=$('mc-list');if(!el)return;const l=[...A.motions()].reverse();el.innerHTML=l.length?`<div class="plist">${l.map(m=>`<div class="prow"><span class="pname">${esc(m.name)}<small>${m.dur.toFixed(1)}s · ${esc(M.ch.name)}: motion ${esc(m.name)}</small></span><button class="small" data-act="moplay" data-id="${esc(m.id)}">Play</button><button class="small danger" data-act="motiondel" data-id="${esc(m.id)}" aria-label="Delete ${esc(m.name)}">✕</button></div>`).join('')}</div>`:'<p class="hint">None yet. Recorded motions work with every 3D character, in every 3D story.</p>'}

// ---------- buttons ----------
function act(a,id,p,b){
  if(a==='b3add'){const c=A.built3(id);p.chars.push(c);A.save(p,1);A.render()}
  else if(a==='t3edit'){const c=everyone().find(x=>x.id===id);if(c)A.openEditor(id.startsWith('built:')?{...copy(c),id:rid()}:{...copy(c),libId:c.id})}
  else if(a==='moplay'){if(M.play&&M.play.id===id){M.play=null;b.textContent='Play';return true}document.querySelectorAll('[data-act=moplay]').forEach(x=>x.textContent='Play');const d=T3.motionData(id),go=()=>{if(d.state==='loading')return setTimeout(go,60);if(M&&d.state==='ready'){M.play={id,frames:d.d.frames,t0:performance.now()};b.textContent='Stop'}};go()}
  else if(a==='motiondel'){const m=A.motions().find(x=>x.id===id);if(!m)return true;const used=S.projects.filter(q=>A.is3(q)&&q.scenes.some(s=>A.compile(s,q).lines.some(l=>l.name==='motion'&&l.args.m.id===id))).map(q=>q.name);
    A.confirmBox(`Delete the motion "${esc(m.name)}" for good?${used.length?` It is used in: ${esc(used.join(', '))}. Those lines will stop working.`:''}`,async()=>{try{await api('/api/motions/'+encodeURIComponent(id),{method:'DELETE'})}catch(e){toast('Not deleted: '+e.message);return}T3.dropMotion(id);await A.loadMotions();if(M){if(M.play&&M.play.id===id)M.play=null;list()}})}
  else return false;return true}
return{show:v=>v==='mocap'?mocap():v==='chars'?chars():(S.view='home',home()),leave,loaded:()=>{pics();editInfo();bones()},importBar,wireImport,mfChars,stand,forManifest,editBlock,wireEdit,act,test:()=>M,camera,importFiles}
}
