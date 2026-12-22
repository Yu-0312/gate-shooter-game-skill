#!/usr/bin/env python3
"""Create a local UI for exporting key-art renders with a normal browser.
Usage: render_page.py BUILT.html OUT.html
Serve OUT.html over localhost, click its export button, then feed the downloaded
JSON to key_art.py --render-json. This tool does not operate the browser.
"""
import pathlib,sys
source,out=map(pathlib.Path,sys.argv[1:3])
ui='''<button id="exportArt" style="position:fixed;bottom:12px;left:45%;z-index:999;background:#123;color:white;padding:12px;border:1px solid gold">匯出主視覺渲染資料</button>
<script>document.querySelector('#exportArt').onclick=async function(){this.disabled=true;this.textContent='渲染中';try{await new Promise(r=>requestAnimationFrame(r));const A=window.__game;if(!A)throw Error('請等待遊戲載入');A.stopLoop();const info={title:A.T.meta.title,sub:A.T.meta.titleEn,env:A.E,ka:A.T.keyArt};const data={info,r:A.keyArt({w:1500,h:1500}),vr:info.ka.villain?A.keyArt({w:1500,h:1500,subject:'villain'}):null};const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data)],{type:'application/json'}));a.download='cloudsword-art-render.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);this.textContent='渲染資料已匯出';}catch(e){this.textContent=e.message;}finally{this.disabled=false;}};</script>'''
out.write_text(source.read_text().replace('</body>',ui+'</body>'))
