#!/usr/bin/env python3
"""Package inspected, generated artwork without cropping or altering its content.
manifest: hero, landscape, portrait and vista (optional), focus:{head,feet,core}, provenance.
Paths are relative to the manifest. Existing approved logo is preserved.
"""
import argparse,json
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('out');a=p.parse_args()
f=Path(a.manifest);m=json.loads(f.read_text());out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
focus=m['focus']
for key,n in [('head',2),('feet',2),('core',4)]:
 v=focus[key]
 if len(v)!=n or any(not isinstance(x,(int,float)) or not 0<=x<=1 for x in v):p.error('invalid normalized focus '+key)
if focus['head'][1]>=focus['feet'][1]:p.error('head must be above feet')
c=focus['core']
if c[0]>=c[2] or c[1]>=c[3]:p.error('empty core')
hero=Image.open(f.parent/m['hero'])
if hero.mode!='RGBA':p.error('hero needs genuine RGBA transparency')
h=hero.getchannel('A').histogram()
if h[0]/(hero.width*hero.height)<.05:p.error('hero has insufficient transparent padding; regenerate cutout')
hero.save(out/'hero.webp',quality=92,method=6)
for name,key in [('land','landscape'),('port','portrait' if m.get('portrait') else 'landscape')]:
 Image.open(f.parent/m[key]).convert('RGB').save(out/(name+'.webp'),quality=90,method=6)
if m.get('vista'):
 with Image.open(f.parent/m['vista']) as vista:
  if vista.width<=vista.height:p.error('vista requires a landscape image')
  vista.convert('RGB').save(out/'vista.webp',quality=90,method=6)
meta={'hero':{**focus,'size':list(hero.size),'box':[0,0,1,1]},'provenance':m.get('provenance',{})}
if (out/'logo.webp').exists():meta['logo']=list(Image.open(out/'logo.webp').size)
(out/'art.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print('Packaged artwork:',out)
