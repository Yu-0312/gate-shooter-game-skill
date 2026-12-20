// Build real geometries with the same Three.js version as the runtime; no browser required.
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const threeRoot=path.resolve(process.argv[2]||'/tmp/gsg-three/node_modules/three');
const THREE=await import(pathToFileURL(path.join(threeRoot,'build/three.module.js')));
const {RoundedBoxGeometry}=await import(pathToFileURL(path.join(threeRoot,'examples/jsm/geometries/RoundedBoxGeometry.js')));
const engine=fs.readFileSync(path.join(root,'assets/engine.html'),'utf8');
const code=engine.slice(engine.indexOf('function partGeo('),engine.indexOf('function partMatrix('));
const partGeo=new Function('THREE','RoundedBoxGeometry','ST','DEG',code+';return partGeo')(THREE,RoundedBoxGeometry,{bevel:.12},Math.PI/180);
const context=vm.createContext({window:{}});vm.runInContext(fs.readFileSync(path.join(root,'assets/character-kit.js'),'utf8'),context);
let count=0;
for(const kind of ['sword','space','candy']){
 const model=context.window.GateCharacterKit.createHero({kind});
 function walk(parts){for(const p of parts){if(p.s==='group'){walk(p.c);continue}const g=partGeo(p);for(const attr of ['position','normal'])assert.ok([...g.getAttribute(attr).array].every(Number.isFinite),kind+' non-finite '+p.s+' '+attr);g.computeBoundingBox();assert.ok(g.boundingBox.min.distanceTo(g.boundingBox.max)>0);g.dispose();count++;}}
 walk(model);
}
const cloth=partGeo({s:'cloth',d:[.54,1.03],flare:1.24,curve:.25,fold:.05});
const pos=cloth.getAttribute('position'),norm=cloth.getAttribute('normal');
assert.ok(norm.array.some(x=>Math.abs(x)>.1));
const depths=Array.from({length:pos.count},(_,i)=>pos.getZ(i));assert.ok(Math.max(...depths)-Math.min(...depths)>.2,'cape must have real depth');
for(let i=0;i<cloth.index.count;i++)assert.ok(cloth.index.array[i]<pos.count,'invalid index');
console.log('PASS:',count,'model component geometries across 3 themes; finite normals, valid bounds; curved cape depth and indices');
