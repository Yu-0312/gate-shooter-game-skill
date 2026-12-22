// node tests/one_line.mjs [path/to/node_modules/three] [--offline]
// No browser. The optional Three.js directory enables real geometry and animation checks.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join, relative, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root=resolve(dirname(fileURLToPath(import.meta.url)), '..');
const assets=join(root,'assets');
const read=file=>readFileSync(file,'utf8');
const kit=read(join(assets,'character-kit.js'));
const engine=read(join(assets,'engine.html'));
const tmp=mkdtempSync(join(tmpdir(),'gate-starter-'));
const argv=process.argv.slice(2), three=argv.find(s=>!s.startsWith('--'));
const run=(args,success=true)=>{
  const result=spawnSync('python3',['scripts/one_line.py',...args],{cwd:root,encoding:'utf8'});
  assert.equal(result.status===0,success,result.stderr);
  return result;
};

function checkTheme(folder) {
  const source=read(join(folder,'theme.js'));
  const html=read(join(folder,'index.html'));
  const d=JSON.parse(read(join(folder,'direction.json')));
  const prompt=JSON.parse(read(join(folder,'art/prompts.json')));
  assert(prompt.hero.includes(d.hero));
  assert(prompt.vista.includes(d.landscape));
  assert(html.includes('<title>'+d.title+'</title>'));
  assert(html.includes(source.trim()));
  assert(!html.includes('window.__ART='));
  const T=new Function('const window={};\n'+kit+'\n'+source+'\nreturn window.THEME')();
  assert.equal(T.meta.id,d.gameId);
  assert.equal(T.meta.title,d.title);
  assert.equal(T.meta.subtitle,d.mission);
  assert.equal(T.player.name,d.hero);
  assert.equal(T.stages.length,3);
  assert.equal(T.weapons.length,3);
  assert(T.weapons.every(w=>w.aim==='forward'));
  assert(T.enemies.length===6 && T.enemies.every(e=>e.attack));
  assert.equal(new Set(T.bosses.map(b=>b.attacks.join(','))).size,3);
  const seen=new Set();
  for(const stage of T.stages){
    const pool=Object.keys(stage.enemies);
    assert(pool.every(id=>T.enemies.some(e=>e.id===id)));
    assert(pool.filter(id=>!seen.has(id)).length>=2);
    pool.forEach(id=>seen.add(id));
    assert(T.bosses.some(b=>b.id===stage.boss));
    assert(T.items.some(item=>item.id===stage.reward));
    assert(T.environment.props.some(p=>p.regions.includes(stage.env.region)));
  }
  for(const op of ['split','orbit','squadAdd','item','rangeAdd','healPct']) assert(T.gates.some(g=>g.op===op));
  // Exercise the actual engine's wave demand formula, independent of WebGL and the playing bot.
  const pressureFn=engine.slice(engine.indexOf('function stagePool('),engine.indexOf('function spawnWave('));
  const pressure=new Function('T','const B=T.balance, STAGES=T.stages, EBY=Object.fromEntries(T.enemies.map(e=>[e.id,e])), ttkOf=e=>e.ttk, clamp=(x,a,b)=>Math.max(a,Math.min(b,x));\n'
    + pressureFn + '\nreturn STAGES.map((_,i)=>stagePressure(i));')(T);
  assert(pressure.every((n,i)=>n>=.35&&n<=1.04&&(!i||n>pressure[i-1])),pressure.join(','));
  if(three) {
    const tested=spawnSync(process.execPath,['tests/combat.mjs',resolve(three),relative(assets,join(folder,'theme.js'))],{cwd:root,encoding:'utf8'});
    assert.equal(tested.status,0,tested.stderr);
    assert.match(tested.stdout,/PASS 15 models/);
  }
  console.log(d.title,d.pilot,d.foes,d.world,d.pace,'wave pressure',pressure.join(' / '));
  return T;
}

try {
  const rows=[
    ['做一款《潮汐之歌》，駕駛潛艇在深海挑戰章魚王','sub','normal'],
    ['An easy space mail shooter','jet','easy'],
    ['做一款高難度的糖果蛋糕穿門冒險','tart','hard']
  ];
  const roster=[];
  for(const [line,pilot,pace] of rows) {
    const folder=join(tmp,pilot);
    run([line, folder,...(pilot==='sub'&&argv.includes('--offline')?['--offline']:[])]);
    const d=JSON.parse(read(join(folder,'direction.json')));
    assert.equal(d.pilot,pilot);
    assert.equal(d.pace,pace);
    roster.push(checkTheme(folder));
    run([line,folder],false);
    if(pilot==='sub'&&argv.includes('--offline')) {
      const release=read(join(folder,'release.html'));
      assert(!/cdn\.jsdelivr\.net|window\.__game|importmap/.test(release));
      assert(release.includes("connect-src 'none'"));
    }
  }
  assert.equal(new Set(roster.map(t=>t.meta.id)).size,3);
  // Ignore color values when proving families are structurally different.
  const shapes=o=>JSON.stringify(o,(k,v)=>k==='c'&&typeof v==='string'?undefined:typeof v==='string'&&v.startsWith('#')?'':v);
  for(const fn of [t=>t.player.model,t=>t.unit.model,t=>t.enemies.map(e=>e.model),t=>t.bosses.map(b=>b.model),t=>t.environment.props,t=>t.gateStyle.model])
    assert.equal(new Set(roster.map(t=>shapes(fn(t)))).size,3);
  const patch=join(tmp,'patch.json');
  const mixed=join(tmp,'mixed');
  const desc='做一款《星河宴會》，駕駛飛梭，任務是護送點心到月球';
  const data={world:'orbit',foes:'pastry',pilot:'jet',gameId:'galaxybanquet',hero:'晨星號',titleEn:'GALAXY BANQUET'};
  writeFileSync(patch,JSON.stringify(data));
  run([desc,mixed,'--direction',patch]);
  const game=checkTheme(mixed);
  assert.equal(game.meta.subtitle,'護送點心到月球');
  assert.deepEqual(game.player.model,roster[1].player.model);
  assert.deepEqual(game.environment,roster[1].environment);
  assert.equal(shapes(game.bosses.map(b=>b.model)),shapes(roster[2].bosses.map(b=>b.model)));
  const previous=read(join(mixed,'theme.js'));
  run([desc,mixed,'--direction',join(mixed,'direction.json'),'--force']);
  assert.equal(read(join(mixed,'theme.js')),previous);
  const crane=join(tmp,'crane');
  const line='做一款讓紙鶴穿越星河送信的穿門遊戲';
  run([line,crane,'--direction','assets/starter/origami.direction.json','--models','assets/starter/origami.models.json']);
  const paper=checkTheme(crane);
  const saved=join(crane,'models.json');
  const parts=JSON.parse(read(saved));
  assert.deepEqual(parts,JSON.parse(read(join(assets,'starter/origami.models.json'))));
  assert.deepEqual(paper.player.model,parts.player);
  assert.deepEqual(paper.unit.model,parts.unit);
  assert.deepEqual(paper.gateStyle.model,parts.gate);
  assert.deepEqual(paper.environment.props.map(p=>p.model),parts.props);
  assert.deepEqual(paper.enemies.map(e=>e.model),parts.enemies);
  assert.deepEqual(paper.bosses.map(e=>e.model),parts.bosses);
  const first=read(join(crane,'theme.js'));
  run([line,crane,'--direction',join(crane,'direction.json'),'--models',saved,'--force']);
  assert.equal(read(join(crane,'theme.js')),first);
  const partial=join(tmp,'partial');
  writeFileSync(patch,JSON.stringify({bosses:[null,parts.bosses[1],null]}));
  run(['space',partial,'--models',patch]);
  const rebuilt=new Function('const window={};\n'+kit+'\n'+read(join(partial,'theme.js'))+'\nreturn window.THEME')();
  assert.deepEqual(rebuilt.bosses[0].model,roster[1].bosses[0].model);
  assert.deepEqual(rebuilt.bosses[1].model,parts.bosses[1]);
  const sample=parts.player[0];
  for(const bad of [{player:[]},{bosses:[parts.player]},{props:[]},{player:[{...sample,c:'</script>'}]},
      {player:[{...sample,hooks:'alert(1)'}]},{unit:[{...sample,a:{constructor:1}}]},
      {player:[{...sample,d:[0,1,2]}]},{player:[{...sample,p:[0,1,1e20]}]},
      {player:[{...sample,a:{spin:[0,0,99999]}}]}, {player:[{...sample,m:'eval()'}]},
      {gate:[{s:'group',c:Array(129).fill(sample)}]}, {unit:[{s:'group',mx:1,c:[]}]},
      '{"player":[{"__proto__":{"x":5}}]}',JSON.stringify({player:[sample]}).replace('0.345','1e999')]) {
    writeFileSync(patch,typeof bad==='string'?bad:JSON.stringify(bad));
    run([line,join(tmp,'badModel'),'--models',patch],false);
  }
  const fallback=join(tmp,'fallback');
  const result=run(['unknown topic </script><script>alert(1)</script>',fallback]);
  assert.match(result.stderr,/orbit preview/);
  assert(!read(join(fallback,'theme.js')).includes('alert(1)'));
  for(const bad of [{world:'invalid'},{hero:'</script>'},{hero:[]},{bosses:['one']},{colors:['blue']},
                     {title:'" onclick="x'},{gameId:'../escape'},{hooks:'alert(1)'},{pace:'???'}]) {
    writeFileSync(patch,JSON.stringify(bad));
    run([desc,join(tmp,'bad'),'--direction',patch],false);
  }
  console.log('PASS 3 families, mixed direction, original JSON models, stage references, reproducibility, unsafe overrides'+(three?', 75 models':''));
} finally {
  rmSync(tmp,{recursive:true,force:true});
}
