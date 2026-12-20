#!/usr/bin/env python3
"""VFX gallery: freeze the game at the moments where effects matter and put them on one contact sheet.

usage: vfx_gallery.py GAME.html [--out DIR] [--ref IMG ...] [--size 1280x800]

Moments (each a 1280x800 frame, cropped to the action):
  play       — a normal fight a few seconds in (bot plays)
  volley     — the squad firing into a cluster, impacts landing
  death      — the frame after a cluster dies
  w_<id>     — each weapon's special effect (chain / burn / slow) on a cluster
  e_<id>     — each enemy's attack in flight (windup, projectile, landing zone)
  b_<kind>   — each boss attack the first boss uses
  ult, tal   — ultimate and talisman
  split, orbit — split shots and the orbit ring
Writes DIR/vfx_<moment>.jpg and DIR/vfx_sheet.jpg. With --ref, the reference images are added to the
sheet's first row so the effects can be judged side by side with the target look (Phase 3 / 4 of SKILL.md).
"""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from check_game import route_three
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("game"); ap.add_argument("--out", default="vfx_out"); ap.add_argument("--ref", nargs="*", default=[])
ap.add_argument("--size", default="1280x800"); ap.add_argument("--only", default="")
a = ap.parse_args()
W, H = map(int, a.size.split("x")); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
CROP = (int(W*.16), int(H*.06), int(W*.84), int(H*.86))  # the road ahead of the hero
only = set(x for x in a.only.split(",") if x)

SETUP = """(()=>{ const g=__game; g.resetCollection(); const ns=(g.T.id||'game');
  try{ localStorage.setItem(ns+':chSeen', JSON.stringify(Object.fromEntries(['pro','epi',...g.STAGES.map((_,i)=>i)].map(k=>[k,1])))); }catch(e){}
  g.setBot('idle'); g.start(); g.setBot(null); g.stopLoop(); g.sim(.3); /* a bot run skips the story cards */ g.G.hp=g.G.maxHp=1e7; return g.G.mode; })()"""
CLEAR = """(()=>{ const g=__game; for(const e of [...g.G.enemies]) g.killEnemy(e,false); g.G.gates.length=0; for(const o of g.G.orbs||[]){ o.dead=true; } if(g.clearZones) g.clearZones(); g.sim(.6);
  for(const e of [...g.G.enemies]) g.killEnemy(e,false); g.G.hp=g.G.maxHp=1e7; g.G.tx=0; g.G.px=0; g.sim(.05); })()"""

def main():
    shots = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": W, "height": H})
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        route_three(pg); pg.goto(pathlib.Path(a.game).resolve().as_uri()); pg.wait_for_function("window.__game", timeout=180000)
        ev = pg.evaluate
        def snap(name, crop=CROP):
            if only and name not in only: return
            ev("__game.render()"); f = out / f"vfx_{name}.jpg"; pg.screenshot(path=str(f), quality=88, clip={"x": crop[0], "y": crop[1], "width": crop[2]-crop[0], "height": crop[3]-crop[1]})
            shots.append((name, f))
        ev("__game.stopLoop()"); ev(SETUP)
        # 1. a normal fight
        ev("__game.setBot('good'); __game.sim(6); __game.setBot(null)"); snap("play", (0, 0, W, H))
        enemies = ev("__game.T.enemies.map(e=>({id:e.id, atk:[].concat(e.attack||[]).map(x=>x.type)}))")
        weapons = ev("__game.WEAPONS.map(w=>({id:w.id, fx:[w.chain?'chain':'',w.burn?'burn':'',w.slow?'slow':''].join('')}))")
        def cluster(eid, n=5, z=-15, spread=1.1):
            ev(f"""(()=>{{ const g=__game, d=g.T.enemies.find(e=>e.id==='{eid}'); for(let i=0;i<{n};i++) g.spawnEnemy(d,(i-({n}-1)/2)*{spread},{z}-(i%2)*1.2); }})()""")
        first = enemies[0]["id"]
        # 2. volley + impacts, 3. death
        ev(CLEAR); ev("__game.setSquad(6)"); cluster(first, 6, -13)
        def until(cond, step=1/30, n=40):
            for _ in range(n):
                if ev(cond): return True
                ev(f"__game.sim({step})")
            return False
        until("__game.G.shots.some(s=>s.z<-5&&!s.dead)"); snap("volley")
        until("__game.G.enemies.some(e=>e.hits>0)"); ev("__game.sim(.04)"); snap("impact")
        ev("(()=>{ const g=__game; for(const e of [...g.G.enemies]) g.killEnemy(e,true); g.sim(1/30); })()"); snap("death")
        ev("__game.sim(.12)"); snap("death2")
        # 4. weapon effects
        for w in weapons:
            ev(CLEAR); ev(f"__game.applyOp('weapon','{w['id']}')"); ev("__game.setSquad(4)")
            cluster(first, 6, -12, 1.4); until("__game.G.enemies.filter(e=>e.hits>0).length>=2", n=60); ev("__game.sim(.05)"); snap(f"w_{w['id']}")
        # 5. enemy attacks
        for e in enemies:
            if not e["atk"]: continue
            ev(CLEAR); ev("__game.setSquad(1)")
            ev(f"""(()=>{{ const g=__game, d=g.T.enemies.find(x=>x.id==='{e['id']}'); g.spawnEnemy(d,-2.2,-24); g.spawnEnemy(d,2.2,-26); g.spawnEnemy(d,0,-22); }})()""")
            got = False
            for i in range(60):
                ev("(()=>{ const g=__game; g.G.fireAcc=-1e9; g.sim(1/15); })()")  # hold fire so the attackers live
                n = ev("(__game.G.orbs||[]).filter(o=>!o.dead).length + (__game.G.zones||[]).length")
                if n and not got:
                    until("(__game.G.orbs||[]).some(o=>!o.dead&&o.z>-15)||(__game.G.zones||[]).some(z=>z.t>.4)", 1/15, 30); snap(f"e_{e['id']}"); got = True; break
            if not got: snap(f"e_{e['id']}")
        # 6. split / orbit
        ev(CLEAR); ev("__game.applyOp('weapon', __game.WEAPONS[0].id); __game.applyOp('split',2); __game.applyOp('orbit',3); __game.setSquad(4)")
        cluster(first, 7, -11, 1.2); ev("__game.sim(.4)"); snap("split")
        cluster(first, 4, -3, 1.6); ev("__game.sim(.25)"); snap("orbit")
        # 7. boss attacks
        ev(CLEAR); ev("__game.forceBoss()")
        for i in range(80):
            ev("__game.sim(.2)")
            if ev("!!(__game.G.boss&&__game.G.boss.phase==='fight')"): break
        kinds = ev("(()=>{ const b=__game.G.boss; if(!b) return []; const m=b.def.moves||b.def.attacks||[]; return [...new Set([].concat(m).map(x=>typeof x==='string'?x:(x.type||x.k||x.kind)))].filter(Boolean); })()") or []
        for k in kinds[:8]:
            ev("(()=>{ const g=__game; for(const o of g.G.orbs||[]) o.dead=true; g.sim(.4); g.G.hp=g.G.maxHp=1e7; })()")
            ev(f"__game.bossAttack('{k}')"); ev("__game.sim(.55)"); snap(f"b_{k}")
        # 8. ultimate and talisman
        ev("(()=>{ const g=__game; g.G.ult=100; g.fireUlt(); g.sim(.25); })()"); snap("ult", (0, 0, W, H))
        tal = ev("(__game.ITEMS.find(i=>i.cat==='talisman')||{}).id||''")
        if tal:
            ev(f"(()=>{{ const g=__game; g.sim(1.5); g.gainItem('{tal}','test'); g.equipItem('{tal}'); g.applyGear&&g.applyGear(); g.useTalisman(); g.sim(.25); }})()"); snap("tal", (0, 0, W, H))
        b.close()
    # contact sheet
    from PIL import Image, ImageDraw
    tiles = [(pathlib.Path(r).stem, pathlib.Path(r)) for r in a.ref] + shots
    tw, th = 420, 300; cols = 4; rows = (len(tiles)+cols-1)//cols
    sheet = Image.new("RGB", (cols*tw, rows*(th+22)), (18, 20, 28)); d = ImageDraw.Draw(sheet)
    for i, (name, f) in enumerate(tiles):
        im = Image.open(f).convert("RGB"); im.thumbnail((tw, th)); x, y = (i % cols)*tw, (i//cols)*(th+22)
        sheet.paste(im, (x+(tw-im.width)//2, y+22)); d.text((x+6, y+4), ("REF " if i < len(a.ref) else "") + name, fill=(255, 220, 120) if i < len(a.ref) else (200, 220, 255))
    sheet.save(out/"vfx_sheet.jpg", quality=88)
    print(json.dumps({"shots": [n for n, _ in shots], "errors": errs[:5], "sheet": str(out/"vfx_sheet.jpg")}))
    return 1 if errs else 0

sys.exit(main())
