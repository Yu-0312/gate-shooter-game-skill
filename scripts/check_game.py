#!/usr/bin/env python3
"""Headless smoke + layout test for a built game.

usage: check_game.py GAME.html [--out DIR] [--no-boss] [--no-layout]

* Serves three.js from a local npm copy (the CDN is often unreachable from a sandbox).
* Stops the render loop and steps the game clock deterministically via window.__game.
* Layout: on 8 screen sizes (phone portrait/landscape, tablet, desktop), checks that the hero / squad
  never sits under a UI panel, UI panels and toasts never overlap each other, nothing is cut off by the
  screen edge and no text is squeezed into a thin column (menu, and in-game with a 7-digit score).
* Sheets: 0_models.jpg (every character, front + back) and 0_items.jpg (every collectible as the codex shows it).
* Story: a fresh profile must see the prologue / chapter card on its first run (1b_story.jpg).
* Codex: category tabs, owned items, item detail with equip button (1c_codex.jpg, 1d_codex_item.jpg); one item of every
  category is granted and equipped, so pets / followers / the talisman button are on screen during the layout test.
* Plays: menu -> run (weaving, talisman) -> forced boss -> ultimate -> boss kill -> upgrade pick -> next chapter -> death.
* Theme rules: every enemy has an attack and at least half attack at range; a breach costs HP (at most one enemy eats
  squad members); split and orbit exist in gates or upgrades;
  every collection category has a treasure gate (op:'item').
* Fails (exit 1) on page/console errors, overlaps, or any stage that does not happen.
* Writes screenshots (0_models, menu, codex, play, boss, pick, over, phone) to --out.
"""
import argparse, json, pathlib, subprocess, sys

# visible text nodes that contain pictographic emoji (stars ★☆ and arrows are fine; real games draw their icons)
NO_EMOJI_JS = r"""(()=>{ const re=/\p{Extended_Pictographic}/u, ok=new Set(['★','☆','✦','✧','→','←','↑','↓','×','✓','·','©','®','™']); const out=[];
 const vis=el=>{ for(let p=el;p&&p!==document.body;p=p.parentElement){ const cs=getComputedStyle(p); if(cs.display==='none'||cs.visibility==='hidden'||parseFloat(cs.opacity)<.05) return false; } return true; };
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let n; while((n=w.nextNode())){ const t=n.nodeValue; if(!t||!t.trim()) continue; for(const ch of t){ if(re.test(ch)&&!ok.has(ch)){ if(vis(n.parentElement)) out.push(ch+' in "'+t.trim().slice(0,24)+'"'); break; } } }
 return [...new Set(out)]; })()"""

THREE_VER = "0.170.0"
CACHE = pathlib.Path("/tmp/gsg-three")
VIEWPORTS = [(1280, 800), (1920, 1080), (1024, 768), (1366, 640), (844, 390), (390, 844), (768, 1024), (360, 640), (760, 900)]


def three_root():
    d = CACHE / "node_modules" / "three"
    if not (d / "build" / "three.module.js").exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run(["npm", "i", f"three@{THREE_VER}", "--prefix", str(CACHE), "--silent", "--no-audit", "--no-fund"], check=True)
    return d


def three_dir():  # kept for older helper scripts
    return three_root() / "build"


def route_three(page):
    root = three_root()
    def handler(r):
        rel = r.request.url.split(f"three@{THREE_VER}/", 1)[-1].split("?")[0]
        f = root / rel
        if f.is_file():
            r.fulfill(path=str(f), content_type="application/javascript")
        else:
            r.abort()
    page.route("**/cdn.jsdelivr.net/npm/three@*/**", handler)


def inter(a, b):
    w = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
    h = min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
    return max(0, w) * max(0, h)


def shrink(r, f):
    dx, dy = (r["x1"] - r["x0"]) * f, (r["y1"] - r["y0"]) * f
    return {"x0": r["x0"] + dx, "x1": r["x1"] - dx, "y0": r["y0"] + dy, "y1": r["y1"] - dy}


def layout_issues(L, tag):
    out = []
    ui = L["ui"]
    hero = shrink(L["hero"], .08)
    ha = max(1, (hero["x1"] - hero["x0"]) * (hero["y1"] - hero["y0"]))
    for u in ui:
        a = inter(hero, u)
        if a > ha * .03:
            out.append(f"{tag}: character overlaps {u['n']} ({a/ha:.0%} of the character)")
    for i in range(len(ui)):
        for j in range(i + 1, len(ui)):
            a = inter(ui[i], ui[j])
            if a > 4:
                out.append(f"{tag}: {ui[i]['n']} overlaps {ui[j]['n']} ({a:.0f}px²)")
    for sp in L.get("spill", []):  # text that spills out of its card / panel
        out.append(f"{tag}: text spills out of its box: {sp}")
    for u in ui:  # clipped by the screen edge, or text squeezed into a thin column
        if u["x0"] < -2 or u["y0"] < -2 or u["x1"] > L["w"] + 2 or u["y1"] > L["h"] + 2:
            out.append(f"{tag}: {u['n']} is cut off by the screen edge ({u['x0']:.0f},{u['y0']:.0f})-({u['x1']:.0f},{u['y1']:.0f})")
        w_, h_ = u["x1"] - u["x0"], u["y1"] - u["y0"]
        if w_ < 130 and h_ > max(64, 2.2 * w_):
            out.append(f"{tag}: {u['n']} is squeezed into a {w_:.0f}×{h_:.0f}px column")
    if L.get("heroBody"):   # the home-screen hero must read as the main subject (ui.md §7)
        want = .28 if (L.get("homePort") or L["h"] < 560) else .40
        if L["heroBody"] / L["h"] < want:
            out.append(f"{tag}: the hero on the home screen is too small: body {L['heroBody'] / L['h']:.0%} of the screen height (want ≥ {want:.0%}); tighten the key-art composition")
    V = L.get("vil")
    if V:   # the villain behind the hero must read: its face in open sky, inside the window, big enough (ui.md §7)
        port = L.get("homePort") or L["h"] < 560; fh = (V["y1"] - V["y0"]) / L["h"]
        if V.get("missing"):
            out.append(f"{tag}: the villain layer found no open sky for its face (hidden); free some sky beside the hero or shrink the decorations")
        else:
            if V["vis"] < .8:
                out.append(f"{tag}: the villain's face is mostly hidden ({V['vis']:.0%} visible) by the UI or the hero")
            if fh < (.07 if port else .1):
                out.append(f"{tag}: the villain's face is too small to read ({fh:.0%} of the screen height)")
            if V["x0"] < -1 or V["y0"] < -1 or V["x1"] > L["w"] + 1 or V["y1"] > L["h"] + 1:
                out.append(f"{tag}: the villain's face is cut off by the screen edge")
    if hero["x0"] < -40 or hero["x1"] > L["w"] + 40 or hero["y0"] < -40 or hero["y1"] > L["h"] + 40:
        out.append(f"{tag}: character partly off-screen {L['hero']}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game")
    ap.add_argument("--out", default="game_check")
    ap.add_argument("--no-boss", action="store_true")
    ap.add_argument("--no-layout", action="store_true")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    errors, report = [], {}

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"])
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        route_three(pg)
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.on("console", lambda m: m.type == "error" and errors.append(f"console: {m.text}"))

        pg.goto(pathlib.Path(a.game).resolve().as_uri())
        pg.wait_for_function("window.__game", timeout=60000)
        ev = lambda js: pg.evaluate(js)
        ev("__game.stopLoop()")
        report["sculptMs"] = ev("__game.sculptMs")
        # home key art (SKILL.md standard 13): a painted still with the hero cut-out and logo, no live 3D behind the menu
        ka = ev("({art:!!window.__ART, shown:!document.getElementById('keyArt').classList.contains('hide'), canvas:getComputedStyle(document.getElementById('gl')).visibility, hero:((document.getElementById('kaHero')||{}).getAttribute&&document.getElementById('kaHero').getAttribute('src')||'').length, logo:!!document.querySelector('#hTitle img.logo')})")
        report["key_art"] = ka
        if not ka["art"]: report.setdefault("notes", []).append("no key art: the home screen is the live 3D scene — run scripts/key_art.py and rebuild")
        elif not (ka["shown"] and ka["canvas"] == "hidden" and ka["hero"] > 0): errors.append(f"key art is embedded but not shown on the home screen: {ka}")
        ev("__game.advance(1)")

        # model review sheet: every model, from the side the player sees + another angle
        sheet = ev("__game.sheet(300)")
        html = "<body style='margin:0;background:#2a3042;font:14px sans-serif;color:#fff;display:flex;flex-wrap:wrap'>" + "".join(
            f"<div style='margin:6px;text-align:center'><img src='{m['front']}' width=300><img src='{m['side']}' width=300><div>{m['n']}</div></div>" for m in sheet) + "</body>"
        sp = b.new_page(viewport={"width": 1260, "height": 900}); sp.set_content(html)
        sp.screenshot(path=str(out / "0_models.jpg"), quality=80, full_page=True); sp.close()
        report["models"] = len(sheet)
        # collectible sheet: every item as it appears in the codex (front 3/4 view on its stand)
        items = ev("__game.ITEMS.map(it=>({n:it.name,c:it.cat,r:it.rarity,img:__game.itemImg(it,220)}))")
        report["items"] = len(items)
        if items:
            html = "<body style='margin:0;background:#2a3042;font:13px sans-serif;color:#fff;display:flex;flex-wrap:wrap'>" + "".join(
                f"<div style='margin:5px;text-align:center;width:200px'><img src='{m['img']}' width=200><div>{m['n']}<br><small>{m['c']} · {m['r']}</small></div></div>" for m in items) + "</body>"
            sp = b.new_page(viewport={"width": 1260, "height": 900}); sp.set_content(html)
            sp.screenshot(path=str(out / "0_items.jpg"), quality=80, full_page=True); sp.close()
            cats = ev("__game.CATS.map(c=>c.id)")
            for c in cats:
                if sum(1 for m in items if m["c"] == c) < 3: errors.append(f"collection category {c} has fewer than 3 items")
        ev("__game.render()")
        # story: a fresh profile sees the prologue / chapter card on the first start
        ev("__game.resetCollection(); __game.toMenu(); __game.start(); __game.advance(.3)")
        has_story = ev("!!(__game.T.story||__game.STAGES.some(s=>s.story))")
        shown = 0
        for _ in range(3):
            if ev("!document.querySelector('#mStory').classList.contains('hide')"):
                if shown == 0: pg.screenshot(path=str(out / "1b_story.jpg"), quality=70)
                shown += 1; ev("document.querySelector('#stGo').click()"); ev("__game.advance(.2)")
        report["story_cards"] = shown
        if has_story and not shown: errors.append("story defined but no story card appeared on the first run")
        if ev("__game.G.mode") != "play": errors.append(f"after the story cards the game is in mode {ev('__game.G.mode')}")
        ev("__game.toMenu(); __game.advance(.3)")
        # give the test profile one item of every category so companions and the talisman button are on screen
        ev("(()=>{ for(const c of __game.CATS){ const it=__game.ITEMS.find(i=>i.cat===c.id); if(it){ __game.gainItem(it.id,'test'); __game.equipItem(it.id); } } })()")

        # layout on many screen sizes (menu + HUD)
        if not a.no_layout:
            lay = []
            for (w, h) in VIEWPORTS:
                pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(250)
                ev("__game.toMenu(); __game.advance(.4)"); pg.wait_for_timeout(120); ev("__game.advance(.2)")
                lay += layout_issues(ev("__game.layout()"), f"menu {w}x{h}")
                pg.screenshot(path=str(out / f"L_menu_{w}x{h}.jpg"), quality=60)
                ev("__game.start(); __game.advance(.5); __game.G.score=9876543"); pg.wait_for_timeout(120)  # worst-case score width
                for x in (-6.2, 0, 6.2):  # squad at both edges and centre
                    ev(f"__game.setX({x}); __game.advance(1.2)")
                    lay += layout_issues(ev("__game.layout()"), f"play {w}x{h} x={x}")
                pg.screenshot(path=str(out / f"L_play_{w}x{h}.jpg"), quality=60)
            report["layout_issues"] = lay
            errors += lay
            pg.set_viewport_size({"width": 1280, "height": 800}); pg.wait_for_timeout(250)
            ev("__game.toMenu(); __game.advance(.5)")

        pg.screenshot(path=str(out / "1_menu.jpg"), quality=70); _e=ev(NO_EMOJI_JS); _e and errors.append(f"emoji used as icons on 1_menu: {_e[:8]}")
        ev("document.querySelector('#tCodex').click()")
        report["codex_thumbs"] = ev("[...document.querySelectorAll('#infoBody img')].filter(i=>i.src.startsWith('data:image')).length")
        report["codex_tabs"] = ev("document.querySelectorAll('#infoBody .ctabs button').length")
        pg.screenshot(path=str(out / "1c_codex.jpg"), quality=70); _e=ev(NO_EMOJI_JS); _e and errors.append(f"emoji used as icons on 1c_codex: {_e[:8]}")
        if ev("__game.ITEMS.length") and report["codex_tabs"] < 4: errors.append("codex has items but no category tabs")
        ev("(()=>{ const c=[...document.querySelectorAll('#infoBody .cx')].find(x=>!x.classList.contains('lock')); if(c) c.click(); })()")
        pg.screenshot(path=str(out / "1d_codex_item.jpg"), quality=70)
        ev("document.querySelector('#infoClose').click(); __game.render()")

        ev("__game.start()")
        for i in range(24):  # 12 s of weaving
            ev(f"__game.setX({[-4, 4, 0, -2, 3, -5][i % 6]}); __game.advance(0.5)")
        report["after_12s"] = ev("__game.snapshot()")
        report["companions"] = ev("(__game.G.comps||[]).length")
        if ev("__game.ITEMS.some(i=>i.companion)") and report["companions"] == 0: errors.append("an equipped pet/follower did not join the run")
        if ev("!!__game.G.tal"):
            n0 = ev("__game.G.tal.n"); ev("__game.useTalisman(); __game.advance(.3)")
            if ev("__game.G.tal.n") != n0 - 1: errors.append("talisman did not fire")
        # standard 19: hotkeys — E takes a pill from the pouch, R fires the armour skill (buttons must be on screen)
        hk = ev("""(()=>{ const G=__game.G, r={}; const cnt=()=>(G.pouch||[]).reduce((s,q)=>s+((__game.ITEMS.find(i=>i.id===q.id)||{}).auto?0:q.n),0);
            r.pouchBefore=cnt(); r.pillBtn=!document.querySelector('#bPill').classList.contains('hide'); r.armBtn=!document.querySelector('#bArm').classList.contains('hide');
            dispatchEvent(new KeyboardEvent('keydown',{code:'KeyE'})); dispatchEvent(new KeyboardEvent('keyup',{code:'KeyE'})); r.pouchAfter=cnt();
            r.arm=!!G.arm; dispatchEvent(new KeyboardEvent('keydown',{code:'KeyR'})); dispatchEvent(new KeyboardEvent('keyup',{code:'KeyR'})); r.armUsed=!G.arm||G.arm.cd>0; return r; })()""")
        report["hotkeys"] = hk; ev("document.querySelector('#toast').innerHTML=''")   # the test's own toasts are not part of the layout
        if hk["pouchBefore"] > 0 and hk["pouchAfter"] != hk["pouchBefore"] - 1: errors.append(f"E did not take a pill from the pouch: {hk}")
        if hk["pouchBefore"] > 0 and not hk["pillBtn"]: errors.append("pills were carried but the pill button (E) is not on screen")
        if hk["arm"] and not hk["armUsed"]: errors.append(f"R did not fire the armour skill: {hk}")
        if ev("__game.ITEMS.some(i=>i.cat&&__game.CATS.find(c=>c.id===i.cat&&c.consumable)&&!i.breakthrough&&!i.use&&!i.auto)"): report.setdefault("notes", []).append("some pills have no `use`: E applies their `ops` instantly; consider a heal or a timed buff (theme-schema.md)")
        # standard 17: no visible caps — the squad keeps counting past maxSquad, a gate keeps growing under fire
        cap = ev("""(()=>{ const g=__game, G=g.G, B=g.B, p0=g.powerRatio(); g.applyOp('squadAdd',B.maxSquad+5); return {squad:G.squad, max:B.maxSquad, drawn:G.members.length+1, grew:g.powerRatio()>p0}; })()""")
        report["squad_cap"] = cap
        if cap["squad"] <= cap["max"] or not cap["grew"]: errors.append(f"the squad stops at maxSquad ({cap}); past it the count and power must keep growing")
        gt = ev("(()=>{ const G=__game.G; const g=G.gates.find(x=>!x.used&&x.shootable&&x.def.op==='squadAdd')||G.gates.find(x=>!x.used&&x.shootable); if(!g) return null; g.__chk=1; return g.value; })()")
        if gt is not None:
            for i in range(16):
                ev("(()=>{ const G=__game.G; const g=G.gates.find(x=>x.__chk); if(!g) return; g.z=-9; g.grp.position.z=-9; G.px=G.tx=g.x; G.enemies.forEach(e=>e.dead=true); G.orbs.forEach(o=>o.dead=true); })()"); ev("__game.advance(.5)")
            gv = ev("(()=>{ const g=__game.G.gates.find(x=>x.__chk); return g?g.value:null; })()")
            report["gate_growth"] = [gt, gv]
            if gv is not None and gv - gt < 3: errors.append(f"a gate under 8 s of focused fire only went {gt} → {gv}: gates must keep growing (gateEscalate, no cap)")
        # standard 18: an enemy that gets past the line must hurt (≥ 4% of max HP)
        lk = ev("""(()=>{ const G=__game.G; G.shieldT=0; G.invulnT=0; G.hp=G.maxHp; if(!G.enemies.some(e=>!e.dead&&!e.elite)) __game.spawnWave(); return 1; })()""")
        ev("__game.advance(.1)")
        lk = ev("""(()=>{ const G=__game.G; G.shieldT=0; const e=G.enemies.find(e=>!e.dead&&!e.elite&&!e.from); if(!e) return null; const h0=G.hp; e.x=__game.B.roadWidth/2-.6; e.z=3.4; __game.advance(.05); return (h0-G.hp)/G.maxHp; })()""")
        report["leak_cost"] = lk
        if lk is not None and lk < .04: errors.append(f"an enemy that got past the line cost only {lk:.1%} of max HP; breaches must hurt (leakPct ≥ 4) or the game turns into dodging")
        # standard 20: companions are not limited to one; three of a kind merge into the next star
        cm = ev("""(()=>{ const g=__game, G=g.G; const it=g.ITEMS.find(i=>i.companion); if(!it) return null; const n0=G.comps.length; for(let k=0;k<3;k++) g.gainItem(it.id,'gate'); return {before:n0, after:G.comps.length, star:Math.max(0,...G.comps.map(c=>c.lv||1))}; })()""")
        report["companion_merge"] = cm
        if cm and cm["star"] < 2: errors.append(f"three of the same companion did not merge into a 2-star companion: {cm}")
        ev("__game.G.hp=__game.G.maxHp")
        pg.screenshot(path=str(out / "2_play.jpg"), quality=70)
        if report["after_12s"]["mode"] != "play":
            errors.append(f"run ended too early: {report['after_12s']}")
        if ev("(__game.T.enemies||[]).some(e=>e.attack)") and report["after_12s"]["enemyAttacks"] == 0:
            errors.append("enemies have attacks defined but none attacked in 12 s")
        # commercial UI: no emoji as icons anywhere on screen (SKILL.md standard 12, references/ui.md)
        emo = ev(NO_EMOJI_JS)
        if emo: errors.append(f"emoji used as icons in the play UI: {emo[:8]}")
        # the effect layers must be drawing during a fight (SKILL.md standard 10, references/vfx.md)
        fxn = ev("(()=>{ const g=__game; if(!g.FXA) return -1; g.render(); return g.FXA.n; })()")
        report["fx_quads"] = fxn
        if fxn == 0: errors.append("no effect sprites were drawn during the first 12 s of play")
        # every enemy fights back, at least half of them at range (SKILL.md standard 7)
        atk = ev("""(__game.T.enemies||[]).map(e=>{ const L=[].concat(e.attack||[]); return {id:e.id, n:L.length, ranged:L.some(a=>['shoot','spread','lob','slash'].includes(a.type))}; })""")
        if atk:
            silent = [a["id"] for a in atk if a["n"] == 0]
            if silent: errors.append(f"enemies without any attack: {silent}")
            if sum(a["ranged"] for a in atk) * 2 < len(atk): errors.append(f"fewer than half of the enemies attack at range: {atk}")
        # a breach costs HP, never the squad the player built up (SKILL.md, core loop): at most one special enemy may eat members
        eaters = ev("[(__game.B.eatSquad?'balance.eatSquad':null), ...(__game.T.enemies||[]).filter(e=>e.eatsSquad).map(e=>e.id)].filter(Boolean)")
        if "balance.eatSquad" in eaters: errors.append("balance.eatSquad is on: every enemy that reaches the squad eats members; breaches should cost HP instead")
        elif len(eaters) > 1: errors.append(f"more than one enemy eats squad members on contact: {eaters}; keep it to one special enemy and say so in its desc")
        # roster variety (SKILL.md standard 7): a big roster, new enemies every chapter, factions with ranks
        ros = ev("""(()=>{ const st=__game.STAGES||[], en=__game.T.enemies||[]; const pools=st.map(s=>[...new Set([...Object.keys(s.enemies||{}), ...((s.events||[]).filter(e=>e.enemy).map(e=>e.enemy))])]);
                  const traits=['shield','summon','heal','blink','split','armor'].filter(t=>en.some(e=>e[t])).concat(en.some(e=>e.behavior==='hop')?['hop']:[]);
                  return {n:en.length, pools, ranks:en.filter(e=>e.rank).length, named:st.filter(s=>(s.events||[]).some(e=>e.rank)).length, traits, outer:st.filter(s=>s.outer).length}; })()""")
        report["roster"] = {"enemies": ros["n"], "ranked": ros["ranks"], "traits": ros["traits"], "named_elites": ros["named"], "outer_chapters": ros["outer"]}
        pools = ros["pools"]; seen = set(); stale = []
        for i, pl in enumerate(pools):
            new = [x for x in pl if x not in seen]
            if i and len(new) < 2 and not (i >= len(pools) - 1 and ros["outer"] == 0): stale.append(f"chapter {i+1}: only {len(new)} new enemy types")
            seen.update(pl)
        if len(pools) >= 4 and ros["n"] < 12: errors.append(f"roster too small: {ros['n']} enemy types for {len(pools)} chapters (want 12+, 14+ with outer-domain chapters)")
        if stale: errors.append("chapters repeat the same enemies: " + "; ".join(stale))
        if len(pools) >= 4 and len(ros["traits"]) < 4: errors.append(f"only {len(ros['traits'])} enemy traits in use ({ros['traits']}); use shield/summon/heal/blink/split/armor/hop so chapters play differently")
        # buff variety (SKILL.md standard 8): split, orbit and a treasure gate per collection category
        ops = ev("""(()=>{ const g=(__game.T.gates||[]), u=(__game.T.upgrades||[]); const all=[...g.map(x=>x.op),...u.flatMap(x=>x.ops?x.ops.map(o=>o[0]):[x.op])];
                  return {split:all.includes('split'), orbit:all.includes('orbit'), cats:(__game.CATS||[]).map(c=>c.id), itemGates:g.filter(x=>x.op==='item').map(x=>x.cat)}; })()""")
        if not ops["split"] or not ops["orbit"]: errors.append(f"gates/upgrades lack split or orbit: {ops}")
        missing = [c for c in ops["cats"] if c not in ops["itemGates"]]
        if ops["cats"] and missing: errors.append(f"no treasure gate (op:'item') for categories: {missing}")
        facing = ev("__game.G.enemies.filter(e=>e.z<-8).map(e=>Math.cos(e.o.rotation.y))")
        if facing and max(facing) > -0.5:
            errors.append(f"some enemies are not facing the player: cos(yaw)={facing}")

        if not a.no_boss:
            ev("__game.G.hp=__game.G.maxHp=99999; __game.forceBoss()")
            for _ in range(24):
                ev("__game.advance(0.5)")
                s = ev("__game.snapshot()")
                if s["boss"] and s["boss"]["phase"] == "fight":
                    break
            ev("__game.advance(3)")
            report["boss"] = ev("__game.snapshot()")
            pg.screenshot(path=str(out / "3_boss.jpg"), quality=70)
            if not report["boss"]["boss"]:
                errors.append("boss never appeared")
            else:
                ev("__game.G.ult=100; __game.fireUlt(); __game.advance(0.4)")
                ev("__game.G.boss && (__game.G.boss.shield=0, __game.G.boss.hp=1)")
                for _ in range(20):
                    ev("__game.advance(0.25)")
                    if ev("__game.G.mode") == "pick":
                        break
                pg.screenshot(path=str(out / "4_pick.jpg"), quality=70); _e=ev(NO_EMOJI_JS); _e and errors.append(f"emoji used as icons on 4_pick: {_e[:8]}")
                if ev("__game.G.mode") != "pick":
                    errors.append("upgrade picker did not open after boss")
                else:
                    ev("document.querySelector('#pickList button').click()")
                    ev("__game.advance(.3)")
                    if ev("!document.querySelector('#mStory').classList.contains('hide')"):  # next chapter card
                        pg.screenshot(path=str(out / "4c_chapter.jpg"), quality=70)
                        ev("document.querySelector('#stGo').click()")
                    ev("__game.advance(2.5)")
                    report["stage_after_boss"] = ev("__game.G.si")
                    if report["stage_after_boss"] != 1:
                        errors.append("did not advance to stage 2 after the boss")
                    pg.screenshot(path=str(out / "4b_stage2.jpg"), quality=70)

        ev("__game.G.hp=1; __game.G.maxHp=100; __game.G.invulnT=0; __game.G.shieldT=0; __game.hurt(50)")
        ev("__game.advance(1.2)"); pg.wait_for_timeout(1200)
        report["over"] = ev("__game.snapshot()")
        pg.screenshot(path=str(out / "5_over.jpg"), quality=70)
        if report["over"]["mode"] != "over" or not ev("!document.querySelector('#mOver').classList.contains('hide')"):
            errors.append("game-over screen did not show")

        pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(300)
        ev("document.querySelector('#oHome').click(); __game.advance(0.5)")
        pg.screenshot(path=str(out / "6_phone_menu.jpg"), quality=70)
        ev("__game.start(); __game.advance(4)")
        pg.screenshot(path=str(out / "7_phone_play.jpg"), quality=70)
        b.close()

    report["errors"] = errors
    print(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"screenshots in {out}/")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
