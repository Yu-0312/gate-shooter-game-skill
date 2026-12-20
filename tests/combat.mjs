// Exercise the real primitive, merge, instantiation and animation code outside WebGL.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const dir=path.resolve(process.argv[2]||'/tmp/gsg-three/node_modules/three');
const THREE=await import(pathToFileURL(path.join(dir,'build/three.module.js')));
const {RoundedBoxGeometry}=await import(pathToFileURL(path.join(dir,'examples/jsm/geometries/RoundedBoxGeometry.js')));
const read=f=>fs.readFileSync(path.join(root,'assets',f),'utf8');
const engine=read('engine.html'),extract=engine.slice(engine.indexOf('function partGeo('),engine.indexOf('function setTint('));
const {T,makeModel,animModel,partGeo,mirrorPart}=new Function('THREE','RoundedBoxGeometry',`
const window={}, DEG=Math.PI/180,PBR=true, MAT={},clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t;
${read('character-kit.js')}
${read(process.argv[3]||'themes/cloudsword.js')}
const T=window.THEME,P=T.palette,ST={bevel:.16,sculptRes:64,outline:0,...T.style};
${extract}
return {T,makeModel,animModel,partGeo,mirrorPart};`)(THREE,RoundedBoxGeometry);
const sample={s:'loft',sections:[[0,0,0,.2,.1],[.1,.5,0,.18,.12],[.31,.9,.1,.01,.01]],seg:12};
const g=partGeo(sample);
assert.equal(g.index.count,3*(12*4+2*10));
for(const i of g.index.array)assert(i<g.attributes.position.count);
assert.deepEqual(mirrorPart(mirrorPart(sample,true),true).sections,sample.sections);
for(const sections of [[],[sample.sections[0],sample.sections[0]],[[0,0,0,-.1],[1,0,0,.1]],[[0,NaN,0,.1],[1,0,0,.2]]])
 assert.throws(()=>partGeo({...sample,sections}),/loft/);
const cast=[T.player,T.unit,...T.enemies,...T.bosses,...T.environment.props,T.gateStyle].filter(x=>x?.model);
const results=[];
for(const [i,d] of cast.entries()){
 const name=d.id||d.name||'prop'+i;
 const o=makeModel(d.model,d.size||d.scale&&!Array.isArray(d.scale)&&d.scale||1);
 o.userData.t0=0;
 let triangles=0,meshes=0;
 o.traverse(m=>{
  if(!m.isMesh)return;
  meshes++;
  const a=m.geometry.attributes;
  for(const key of ['position','normal','color','em','rm']){
   assert(a[key].array.every(Number.isFinite),name+' '+key);
   assert.equal(a.position.count,a[key].count);
  }
  triangles+=a.position.count/3;
 });
 assert(triangles>0,name+' is empty');
 const size=new THREE.Vector3();
 for(const sec of [0,.23,.68,1.24]){
  animModel(o,sec);
  const box=new THREE.Box3().setFromObject(o);
  assert(!box.isEmpty()&&box.getSize(size).toArray().every(x=>Number.isFinite(x)&&x>0),name+' bounds');
 }
 results.push({name,meshes,triangles});
}
console.table(results);
console.log('PASS',cast.length,'models, 4 animation samples each, merged geometry and invalid loft rejection');
