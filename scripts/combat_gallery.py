"""Package exported WebGL captures into an offline, side-by-side review page."""
import argparse, base64, json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('manifest',help='JSON list with label, after, optional before and portrait')
p.add_argument('output')
args=p.parse_args()
manifest=Path(args.manifest)
out=Path(args.output)
out.mkdir(parents=True,exist_ok=True)
tabs=[]
for i,tab in enumerate(json.loads(manifest.read_text())):
    items=[]
    for key in ['after','before']:
        if key not in tab:continue
        frames=json.loads((manifest.parent/tab[key]).read_text())
        if not frames or key=='before' and [x['name'] for x in frames]!=[x['name'] for x in items]:
            p.error('empty or mismatched series '+tab['label'])
        for j,frame in enumerate(frames):
            if key=='after':items.append({'name':frame['name']})
            prefix,encoded=frame['src'].split(',',1)
            if prefix!='data:image/jpeg;base64':p.error('expected a JPEG export')
            data=base64.b64decode(encoded,validate=True)
            if not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):p.error('incomplete JPEG')
            name=f'{i}-{j}-{key}.jpg'
            (out/name).write_bytes(data)
            items[j][key]=name
    tabs.append(dict(label=tab['label'],items=items,portrait=bool(tab.get('portrait'))))
if not tabs:p.error('at least one series required')
page="""<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>戰鬥美術對照</title>
<style>
*{box-sizing:border-box}body{background:#0b1621;color:#e8e9dd;font:16px/1.55 system-ui;margin:0}
main{max-width:1500px;margin:auto;padding:clamp(14px,3vw,44px)}header{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
h1{font:600 clamp(22px,3vw,32px) Georgia,serif;margin:0}p{color:#b6c7d1;font-size:14px}nav,footer{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
button,select{background:#192f40;color:#edf3ed;padding:9px 14px;border:1px solid #486175;border-radius:7px;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#f1cf8d;color:#112634}
select{flex:1;min-width:0}section{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));margin:18px 0}
figure{margin:auto;width:100%;max-width:900px}figcaption{color:#edcb8a;margin-bottom:6px;font-size:14px}img{width:100%;height:auto;max-height:65vh;object-fit:contain;display:block;border-radius:6px}
footer{margin:20px auto;max-width:650px;flex-wrap:nowrap}footer button{font-size:20px;line-height:1}small{color:#92bbbd}
</style>
<main><header><h1>戰鬥美術對照</h1><small>Three.js　／　WebGL</small></header>
<p>以遊戲引擎擷取的測試畫面，隱藏操作介面。敵人站位固定，天門數值與場景擺設會隨機變化。點圖查看原尺寸。</p>
<nav></nav><footer><button aria-label="上一張">←</button><select aria-label="選擇畫面"></select><button aria-label="下一張">→</button></footer><section></section></main>
<script>
const tabs=__DATA__,nav=document.querySelector('nav'),list=document.querySelector('select'),area=document.querySelector('section');
let series;
function render(){
 const item=series.items[list.selectedIndex];area.replaceChildren();
 for(const key of ['before','after']){
  if(!item[key])continue;
  const f=document.createElement('figure'),cap=document.createElement('figcaption'),a=document.createElement('a'),img=new Image();
  cap.textContent=(key==='before'?'原版':'新版')+'　'+item.name;
  a.href=img.src=item[key];img.alt=cap.textContent;a.target='_blank';a.rel='noopener';
  a.append(img);f.append(cap,a);area.append(f);
 }
}
function choose(i){
 series=tabs[i];list.replaceChildren();
 series.items.forEach((it,j)=>list.add(new Option((j+1)+' / '+series.items.length+'　'+it.name)));
 Array.from(nav.children).forEach((b,j)=>b.setAttribute('aria-pressed',i===j));render();
}
tabs.forEach((t,i)=>{const b=document.createElement('button');b.textContent=t.label;b.onclick=()=>choose(i);nav.append(b)});
function step(d){list.selectedIndex=(list.selectedIndex+list.length+d)%list.length;render()}
document.querySelectorAll('footer button').forEach((b,i)=>b.onclick=()=>step(i?1:-1));list.onchange=render;
document.onkeydown=e=>{if(e.target!==list&&['ArrowLeft','ArrowRight'].includes(e.key))step(e.key==='ArrowLeft'?-1:1)};
choose(0);
</script></html>"""
(out/'index.html').write_text(page.replace('__DATA__',json.dumps(tabs,ensure_ascii=False).replace('<','\\u003c')))
print('Saved',sum(len(t['items']) for t in tabs),'views in',out)
