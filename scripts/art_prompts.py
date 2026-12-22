#!/usr/bin/env python3
"""Turn an art-direction JSON into consistent hero/environment prompts. No generation API calls."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('brief');p.add_argument('out');a=p.parse_args()
b=json.loads(Path(a.brief).read_text())
keys=['theme','subject','silhouette','equipment','palette','materials','world','pose']
for k in keys:
 if not isinstance(b.get(k),str) or not b[k].strip():p.error(f'missing nonempty string: {k}')
shared=f"Original game art direction: {b['theme']}. Palette: {b['palette']}. Materials: {b['materials']}. Premium stylized 3D action-game key art, clean silhouette, detailed bevels, controlled specular, warm key and cool fill, no text, no watermark."
prompts={
'vista':shared+f" Separate 2:1 distant matte for gameplay. World: {b['world']}. Destination centered at x 50%, y 22%, landmarks in upper third. Open, quiet and low contrast in lower two thirds. No road, floor, characters, near props, gates, lettering or interface. Keep a clear, narrow central crop for portrait.",
'combat':{k:b.get(k,'Define from the subject before production') for k in ['rear','enemyRoles','bossForms','regionProps','telegraph']},

'hero':shared+f" Transparent full-body character cutout, full equipment in frame with padding. Subject: {b['subject']}. Silhouette: {b['silhouette']}. Equipment: {b['equipment']}. Pose: {b['pose']}. No scenery, no UI. Genuine transparent alpha. Preserve these identity traits when deriving alternate views.",
'landscape':shared+f" Environment plate ONLY, wide landscape. World: {b['world']}. No characters. Quiet dark left 35% for title/CTA; center 45–72% reserved for separately composited hero; right 23% quiet for secondary panel. Foreground, middle distance, far silhouette clearly separated.",
'portrait':shared+f" Environment plate ONLY, portrait. World: {b['world']}. No characters. Open upper-middle for hero, calm lower 45% for title/CTA. Use the landscape asset as a continuity reference; same landmarks, lighting direction, time of day and palette. Do not put tiny text or baked UI in the image.",
'model_contract':f"Match subject: {b['subject']}; silhouette: {b['silhouette']}; equipment: {b['equipment']}; palette: {b['palette']}; materials: {b['materials']}. Review front, back and gameplay scale. Art is not a mesh; implement volume and articulated pieces separately."
}
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
(out/'prompts.json').write_text(json.dumps(prompts,ensure_ascii=False,indent=2))
print(out/'prompts.json')
