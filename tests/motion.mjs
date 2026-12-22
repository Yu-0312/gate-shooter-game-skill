// CPU regression tests against the live engine functions. Does not simulate GPU timing.
// node tests/motion.mjs /path/to/node_modules/three
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const assets = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../assets');
const dir = process.argv[2] || '/tmp/gsg-three/node_modules/three';
const THREE = await import(pathToFileURL(path.resolve(dir, 'build/three.module.js')));
const {RoundedBoxGeometry} = await import(pathToFileURL(path.resolve(dir, 'examples/jsm/geometries/RoundedBoxGeometry.js')));
const read = name => fs.readFileSync(path.join(assets, name), 'utf8');
const engine = read('engine.html');
function source(from, until) {
  const i = engine.indexOf(from), j = engine.indexOf(until, i);
  assert(i >= 0 && j > i, 'Missing engine section ' + from);
  return engine.slice(i, j);
}
const settings = {reduceMotion:false};
const {T, makeModel, bindDrape, animModel, poseCombatant, spawnEnemy, removeEnemy, MAT, finishMap, makeFinishMap} =
new Function('THREE','RoundedBoxGeometry','settings',`
  const window={}, DEG=Math.PI/180, clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), lerp=(a,b,t)=>a+(b-a)*t;
  ${read('character-kit.js')}
  ${read('themes/cloudsword.js')}
  const T=window.THEME, P=T.palette, E=T.environment;
  ${source('const ST=Object.assign(', 'renderer.toneMapping=')}
  ${source('const grad=new THREE.DataTexture', 'function circleTex(')}
  // Inventory, shadow, damage and targeting are unrelated to enemy-pool ownership.
  const G={uid:0,t:0,enemies:[]}, H={}, scene=new THREE.Scene();
  const seeEnemy=()=>{}, addShadow=()=>{}, enemyHp=()=>100, pickAtk=()=>null, rand=(x,y)=>(x+y)/2;
  ${source('const enemyPool={}', 'function dieAnim(')}
  return {T,makeModel,bindDrape,animModel,poseCombatant,spawnEnemy,removeEnemy,MAT,finishMap,makeFinishMap};
`)(THREE, RoundedBoxGeometry, settings);

function pose(root) {
  root.updateMatrixWorld(true);
  const values=[];
  root.traverse(node => values.push(...node.matrixWorld.elements));
  assert(values.every(Number.isFinite),'non-finite pose');
  return values;
}
function meshes(root) {
  const out=[];
  root.traverse(node => { if (node.isMesh) out.push(node.geometry); });
  return out;
}
function displacement(a, b) {
  let d=0;
  for(let i=0;i<a.length;i++) d=Math.max(d,Math.abs(a[i]-b[i]));
  return d;
}
function validate(root) {
  const finishes=new Set();
  for(const geo of meshes(root)) {
    for (const key of ['position','restPoint','normal','color','finish','em','rm']) {
      const a=geo.attributes[key];
      assert.equal(a.count,geo.attributes.position.count,key);
      assert(a.array.every(Number.isFinite),key);
    }
    for (const id of geo.attributes.finish.array) {
      assert(id>=0 && id<=4 && Number.isInteger(id));
      finishes.add(id);
    }
  }
  return finishes;
}

// All four atlas channels are distinct, deterministic and survive the actual merge and shader patches.
const swatches=makeModel(['stone','metal','cloth','jade','fur'].map(m=>({s:'box',d:[.3],m})));
assert.deepEqual([...validate(swatches)].sort(),[0,1,2,3,4]);
assert.equal(finishMap.minFilter,THREE.LinearMipmapLinearFilter);
assert(finishMap.generateMipmaps && finishMap.wrapS===THREE.RepeatWrapping && finishMap.wrapT===THREE.RepeatWrapping);
const data=finishMap.image.data;
assert.deepEqual(data,makeFinishMap().image.data);
const channels=Array.from({length:4},(_,k)=>data.filter((_,i)=>i%4===k));
for (const [i,channel] of channels.entries()) {
  assert(new Set(channel).size>40,'flat finish');
  for (const prior of channels.slice(0,i)) assert(!channel.every((x,j)=>x===prior[j]));
}
for (const material of [MAT.body,MAT.plane]) {
  const sh={...THREE.ShaderLib.standard,uniforms:{}};
  material.onBeforeCompile(sh);
  assert.equal(sh.uniforms.finishMap.value,finishMap);
  assert.match(sh.vertexShader,/attribute float finish/);
  assert.match(sh.vertexShader,/vFinish=vec3\(restPoint/);
  assert.match(sh.fragmentShader,/texture2D\(finishMap,/);
  assert.match(sh.fragmentShader,/roughnessFactor=clamp/);
}

// The moving hero owns only the flexible meshes. The portrait and next instance retain the prototype.
const custom=makeModel([{s:'box',p:[.2,0,0],mx:true,a:{step:[.4],cast:[10],turn:[4]}}]);
animModel(custom, .1, 1, 1, -1);
pose(custom); // Partial channel arrays are legal for new themes. Mirroring must stay finite.

const model=()=>makeModel(T.player.model,T.player.scale||1);
const hero=model(), portrait=model();
hero.userData.t0=0;
const rest=meshes(portrait).map(g=>g.attributes.position.array.slice());
bindDrape(hero);
const strips=hero.userData.anims.flatMap(j=>j.userData.strips||[]);
assert(strips.length>=3,'cape and ribbons');
const shared=new Set(meshes(portrait).map(g=>g.attributes.position));
assert(strips.every(({attr})=>!shared.has(attr) && attr.usage===THREE.DynamicDrawUsage));
assert(meshes(hero).some(g=>shared.has(g.attributes.position)),'rigid geometry is shared');
const sample=(turn,action)=>{ animModel(hero,.37,1,turn,action); return pose(hero); };
const neutral=sample(0,0), left=sample(-1,0), right=sample(1,0), first=sample(1,1);
assert(displacement(left,right)>.08 && displacement(neutral,left)>.04,'steering');
assert(displacement(first,right)>.1,'cast');
const cloth=()=>strips.map(s=>[s.attr.array.slice(),s.normal.array.slice()]);
const initial=cloth();
const bend=()=>Math.max(...strips.map(s=>displacement(s.attr.array,s.source)));
const fullBend=bend();
assert(fullBend>.01);
assert(strips.some(s=>displacement(s.restN,s.normal.array)>.01),'normals should follow the fabric');
for(const {source,attr} of strips) {
  const restPoint=meshes(hero).find(g=>g.attributes.position===attr).attributes.restPoint;
  assert.notEqual(restPoint,attr);
  assert.deepEqual(restPoint.array,source,'finish should stay anchored as fabric bends');
}
for(const {source,attr,weight} of strips) {
  for(let i=0;i<weight.length;i++) if(weight[i]===0) {
    for(let j=i*3;j<i*3+3;j++) assert.equal(attr.array[j],source[j],'detached seam');
  }
}
settings.reduceMotion=true;
const reducedTurn=displacement(sample(1,0),sample(-1,0));
assert(reducedTurn<displacement(left,right)*.55 && bend()<fullBend*.55,'reduced motion');
settings.reduceMotion=false;
for (let i=0;i<360;i++) animModel(hero,i/30,1.4,Math.sin(i),Math.cos(i));
assert.deepEqual(sample(1,1),first,'joint drift');
assert.deepEqual(cloth(),initial,'cloth drift');
validate(hero);
for(const copy of [portrait,model()]) {
  for (const [i,g] of meshes(copy).entries()) assert.deepEqual(g.attributes.position.array,rest[i],'prototype mutated');
}

const beasts=T.enemies.filter(e=>['fox','wolf'].includes(e.id));
assert.equal(beasts.length,2);
for (const def of beasts) {
  const actor=spawnEnemy(def,1,-32);
  const root=actor.o;
  root.userData.t0=0;
  validate(root);
  const feet=root.userData.anims.filter(j=>j.userData.a.step);
  assert.equal(feet.length,4);
  const cycle=1/feet[0].userData.a.f;
  const lifted=()=>feet.map(f=>f.position.y>f.userData.basePos.y+.001);
  animModel(root,0);
  const stance=lifted();
  assert.equal(stance.filter(Boolean).length,2);
  const lift=feet[0].position.y-feet[0].userData.basePos.y;
  assert(lift>0);
  animModel(root,cycle/2);
  assert.deepEqual(lifted(),stance.map(x=>!x),'alternating footfalls');
  animModel(root,cycle/4);
  const z=feet.map(f=>f.position.z-f.userData.basePos.z);
  assert(z[0]*z[1]<0 && z[2]*z[3]<0,'paired feet move oppositely');
  settings.reduceMotion=true;
  animModel(root,0);
  const vertical=(feet[0].position.y-feet[0].userData.basePos.y)/lift;
  animModel(root,cycle/4);
  const horizontal=(feet[0].position.z-feet[0].userData.basePos.z)/z[0];
  assert(horizontal>0 && horizontal<.5 && Math.abs(vertical-horizontal)<1e-6,'consistent reduced gait');
  settings.reduceMotion=false;
  poseCombatant(actor,0,.55);
  const fresh=pose(root);
  actor.wind=.12;
  poseCombatant(actor,.03,.55);
  assert(root.userData.inner.rotation.x>.05);
  removeEnemy(actor);
  const next=spawnEnemy(def,1,-32);
  assert.equal(next.o,root,'pool reused same instance');
  assert.deepEqual(pose(root),fresh,'stale attack on recycled model');
}

const def=T.bosses.find(b=>b.id==='ninetail');
const boss={def,o:makeModel(def.model,def.size),t:.32,wind:.05,kick:0};
validate(boss.o);
const inner=boss.o.userData.inner;
poseCombatant(boss,0,.6,true);
const wind=inner.rotation.x;
assert(wind>.1,'wind-up');
settings.reduceMotion=true;
poseCombatant(boss,0,.6,true);
assert(inner.rotation.x>0 && inner.rotation.x<wind*.5);
settings.reduceMotion=false;
boss.wind=0; boss.kick=.17;
poseCombatant(boss,.17,.6,true);
assert(inner.rotation.x<-.05,'release');
poseCombatant(boss,0,.6,true);
assert(Math.abs(inner.rotation.x)<1e-8,'recovery');
assert.deepEqual(boss.o.position.toArray(),[0,0,0],'animation leaked to gameplay position');

// Simulate frame intervals, not hardware. Include portrait, landscape, overrides and idle samples.
function quality(width,height,touch) {
  return new Function('innerWidth','innerHeight','matchMedia',`
    const renderer={setPixelRatio(p){this.ratio=p;},setSize(){}},devicePixelRatio=3;
    const settings={quality:'auto'}, G={mode:'play',t:5}, camera={updateProjectionMatrix(){}};
    let menuF, hudBottomTop, calls=0;
    function setupPost(){calls++;}
    ${source('const mobile=matchMedia(', 'let composer=')}
    resize();
    return {G,settings,currentTier,frames(n,ms){for(let i=0;i<n;i++)adapt(ms);},
      calls:()=>calls,pixels:()=>renderer.ratio**2*innerWidth*innerHeight};
  `)(width,height,()=>({matches:touch}));
}
const high=quality(3840,2160,false), phone=quality(852,393,true), narrow=quality(390,844,false);
assert.equal(high.currentTier(),'high');
assert(high.pixels()<=3150001);
for(const q of [phone,narrow]) assert.equal(q.currentTier(),'std');
high.frames(60,40); high.frames(60,16); high.frames(60,40);
assert.equal(high.currentTier(),'high','one slow window should not demote');
high.frames(60,40);
assert.equal(high.currentTier(),'std');
assert(high.pixels()<=1620001);
high.frames(240,40);
assert.equal(high.currentTier(),'low');
assert(high.pixels()<=840001 && high.calls()===3);
phone.G.mode='pause'; phone.frames(180,40); phone.G.mode='play'; phone.frames(180,600);
phone.settings.quality='high'; phone.frames(200,40); phone.settings.quality='auto';
assert.equal(phone.currentTier(),'std');
phone.frames(120,40);
assert.equal(phone.currentTier(),'low');
console.log('PASS atlas, shader patches, flexible mesh isolation, 360 motion samples, pooled gait, boss attack, reduced motion and adaptive pixel budgets');
