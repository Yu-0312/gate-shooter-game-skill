"""Create a separate, save-isolated combat contact sheet from a built game."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser()
p.add_argument('html')
p.add_argument('out')
args=p.parse_args()
src=Path(args.html).read_text()
marker='requestAnimationFrame(frame);\n</script>'
assert src.count(marker)==1 and 'const store={get(' in src
src=src.replace('const store={get(', 'const localStorage={getItem:()=>null,setItem:()=>{}};\nconst store={get(',1)
src=src.replace('const LB=T.leaderboard||{};', 'const LB={};')
ui=r"""
// Fixed shot positions. No simulated results are saved.
settings.story=settings.sfx=settings.bgm=false;
API.stopLoop();
const panel=document.createElement('section');
panel.id='inspection';
panel.innerHTML='<header><button id="waves">敵群</button><button id="lords">首領</button><button id="cast">模型</button><button id="strike">出招</button><button id="saveShots" disabled>下載</button><span id="report">固定鏡位 · 不寫入進度</span></header><main></main>';
document.body.append(panel);
const sheet=panel.querySelector('main'), status=$('#report');
let shots=[];
function collect(name,src){
 if(!src||src.length<200) throw Error('渲染失敗 '+name);
 shots.push({name,src});
 const fig=document.createElement('figure'), im=new Image(), label=document.createElement('figcaption');
 im.src=src; im.alt=label.textContent=name; fig.append(im,label); sheet.append(fig);
}
function stageShot(i,boss,strike){
 startRun(); clearRun(); G.timers=[];G.waveT=60;
 G.si=i; G.stage=stageLabel(); G.hint=0; G.t=1; G.shake=0;
 const s=curStage(); envTo(s.env,true);
 player.rotation.set(0,0,0); player.position.set(0,0,0); player.userData.t0=0; animModel(player,1,1.4);
 if(boss){
  spawnBoss();const b=G.boss;if(!b)throw Error('主題沒有首領');
  b.phase='fight';b.z=-clamp(wStat().range-B.bossRangePad,14,b.def.hold||30);
  b.o.position.set(0,b.y,b.z); b.o.userData.t0=0; animModel(b.o,1);
 }else{
  const pool=stagePool(s,1e9);
  if(pool.length) [[-2,-4],[1.6,-5],[.3,-10],[-3.6,-12],[4.4,-11]].forEach(([x,z],j)=>{
    const e=spawnEnemy(pool[j%pool.length].def,x,z);
    e.o.scale.setScalar(1);e.o.userData.t0=0;animModel(e.o,1);
  });
  spawnGatePair(-27);
 }
 hudT=0;updateHud(.1);measureHud();
 for(let k=0;k<40;k++) updateCamera(.1);
 if(strike){
  // Start at fighting distance, then advance the real wind-up and chosen attack.
  const b=G.boss;b.atkT=.05;
  API.sim(.15,30);
  if(!(b.wind>0))throw Error(b.def.name+' 缺少蓄力');
  API.sim(b.wind+.29,30);
  if(b.wind>0||!Number.isFinite(b.o.position.z))throw Error(b.def.name+' 出招異常');
 }
 updateBars();updateShotsMesh();draw();
 collect(s.name+(boss?' · '+G.boss.def.name+(strike?' · 出招':''):' · 敵群'),canvas.toDataURL('image/jpeg',.94));
}
async function review(mode){
 panel.querySelectorAll('button').forEach(b=>b.disabled=true);
 sheet.className=mode; sheet.replaceChildren(); shots=[];
 try{
  if(mode==='cast'){
   const list=[[T.player,'背面',.24],[T.player,'正面',Math.PI-.32],...[...(T.bosses||[]),...(T.enemies||[])].map(d=>[d,'',Math.PI-.23])];
   for(const [d,n,a] of list){
    await new Promise(requestAnimationFrame);
    collect(d.name+n,thumb(d.model,1,512,a,'inspection',2.08));
   }
  }else{
   for(let i=0;i<STAGES.length;i++){
    status.textContent='渲染 '+(i+1)+' / '+STAGES.length;
    await new Promise(requestAnimationFrame);
    stageShot(i,mode!=='waves',mode==='strike');
   }
  }
  status.textContent=shots.length+' 張 · 固定鏡位';
 }catch(e){status.textContent=e.message;console.error(e)}
 finally{panel.querySelectorAll('button').forEach(b=>b.disabled=false)}
}
for(const mode of ['waves','lords','cast','strike']) $('#'+mode).onclick=()=>review(mode);
$('#saveShots').onclick=()=>{
 const link=document.createElement('a');link.download='combat-'+sheet.className+'.json';
 link.href=URL.createObjectURL(new Blob([JSON.stringify(shots)],{type:'application/json'}));
 link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
};
</script>
<style>
#inspection{position:fixed;inset:0;z-index:99999;background:#101827;color:#f7ebd6;overflow:auto;touch-action:pan-y}
#inspection header{position:sticky;top:0;padding:8px;background:#0b1524;font:14px system-ui;z-index:1}
#inspection button{background:#ead096;color:#121826;border-radius:6px;padding:9px 14px;margin:3px;border:0;cursor:pointer}
#inspection button:disabled{opacity:.5}
#inspection main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,540px),1fr));gap:10px;padding:12px}
#inspection main.cast{grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}
#inspection figure{margin:0}#inspection img{display:block;width:100%}#inspection figcaption{font:15px system-ui;padding:6px}
</style>"""
Path(args.out).write_text(src.replace(marker,ui))
