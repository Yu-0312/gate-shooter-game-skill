#!/usr/bin/env python3
"""Fast-forward balance simulation for a built game.

usage: balance_sim.py GAME.html [--out DIR] [--runs 2] [--minutes 7] [--profiles good,average,idle,evade] [--gear id,id,...] [--realm N]

Bots play the real game logic (no rendering, game clock stepped at 30 fps):
  good    – takes the better gate, dodges red zones, shots and waves, fires the ultimate well
  average – picks the worse gate 35% of the time, reacts late, ignores some shots
  idle    – never moves and never casts (standing still must lose by stage 2)
  evade   – dodges everything like a good player but never lines up with monsters (evading alone must lose by stage 2:
            the kill quota keeps the boss away and every monster that slips past hurts)
Every weapon is tried in turn. Each run starts from an empty collection; --gear grants and equips
the listed items first (to check that gear stays inside the balance budget). Telemetry from the engine (kills, time-to-kill, kill distance,
damage taken, leaks, boss fights, power vs. expected power) is aggregated per stage and checked
against the targets in references/balance.md. Writes balance_report.md, balance.json and
balance.png to --out. Exit code 1 if any HARD target fails.
"""
import argparse, json, pathlib, statistics as st, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_game import route_three

TARGETS = {  # metric: (low, high, hard?)
    "ttk_med":      (.45, 1.6, True),    # median seconds a normal enemy survives inside weapon range
    "instant":      (0, .35, True),      # share of normal kills that die < 0.25 s after entering range  (降維打擊 indicator)
    "kill_dist":    (9, 32, False),      # median distance (m) at which normal enemies die
    "boss_dur":     (12, 45, True),      # seconds per boss fight
    "R_over_E":     (.6, 3.2, False),    # player power vs. designed curve
    "dmg_taken":    (.08, .9, False),    # good bot: damage taken per stage / max HP
    "pressure":     (.4, 1.0, False),    # regular-wave demand: seconds of focused fire per second at R=E (see balance.md)
    "leak_rate":    (0, .25, False),     # good bot: share of enemies that got past the line (SKILL.md standard 18)
    "leak_hp":      (.1, .6, False),     # good bot: share of HP lost to breaches (0.25–0.5 is healthy)
}


def pct(a, q):
    if not a: return None
    a = sorted(a); k = (len(a) - 1) * q; f = int(k); c = min(f + 1, len(a) - 1)
    return a[f] + (a[c] - a[f]) * (k - f)


def run_one(pg, bot, weapon, minutes, game_id, gear=(), realm=0):
    pg.evaluate(f"localStorage.setItem({json.dumps(game_id + ':weapon')}, {json.dumps(json.dumps(weapon))})")
    pg.evaluate(f"__game.setRealm && __game.realm() && __game.setRealm({int(realm)}, 0)")
    pg.evaluate(f"(()=>{{ __game.resetCollection(); for(const id of {json.dumps(list(gear))}){{ __game.gainItem(id,'sim'); __game.equipItem(id); }} }})()")
    pg.evaluate(f"__game.toMenu(); __game.setBot({json.dumps(bot)}); __game.start()")
    t0 = time.time()
    for _ in range(int(minutes * 60 / 20)):
        mode = pg.evaluate("__game.sim(20)")
        if mode == "over":
            break
    tel = pg.evaluate("__game.tel()")
    tel["wall"] = round(time.time() - t0, 1)
    tel["bot"] = bot; tel["weapon"] = weapon
    pg.evaluate("__game.setBot(null)")
    return tel


def summarize(runs, maxhp):
    per = {}
    for r in runs:
        T = r["tel"]
        for k in T["kills"]:
            d = per.setdefault(k["s"], {"ttk": [], "dist": [], "inst": 0, "n": 0, "elite": 0, "dmg": {}, "leaks": 0, "boss": [], "RE": [], "adapt": [], "runs": set(), "gk": 0, "gl": 0, "gdl": 0, "gdt": 0})
            if r["bot"] == "good": d["gk"] += 1
            d["runs"].add(id(r))
            if k["el"]:
                d["elite"] += 1; continue
            if k.get("src", "shot") != "shot":  # 大招與撞擊擊殺不算進 TTK
                continue
            d["ttk"].append(k["ttk"]); d["dist"].append(k["d"]); d["n"] += 1
            if k["ttk"] < .25: d["inst"] += 1
        for h in T["hurts"]:
            d = per.setdefault(h["s"], {"ttk": [], "dist": [], "inst": 0, "n": 0, "elite": 0, "dmg": {}, "leaks": 0, "boss": [], "RE": [], "adapt": [], "runs": set(), "gk": 0, "gl": 0, "gdl": 0, "gdt": 0})
            if r["bot"] == "good":
                d["dmg"][id(r)] = d["dmg"].get(id(r), 0) + h["d"]; d["gdt"] += h["d"]
                if h.get("k") == "leak": d["gdl"] += h["d"]
        for l in T["leaks"]:
            if l["s"] in per:
                per[l["s"]]["leaks"] += 1
                if r["bot"] == "good": per[l["s"]]["gl"] += 1
        for bs in T["bosses"]:
            if bs["s"] in per: per[bs["s"]]["boss"].append(bs["dur"])
        for sm in T["samples"]:
            if sm["s"] in per:
                per[sm["s"]]["RE"].append(sm["R"] / max(.01, sm["E"])); per[sm["s"]]["adapt"].append(sm["a"])
    rows = []
    for s_ in sorted(per):
        d = per[s_]
        good_dmg = [v / maxhp for v in d["dmg"].values()]
        rows.append({"stage": s_ + 1, "kills": d["n"], "elite_kills": d["elite"],
                     "ttk_med": pct(d["ttk"], .5), "ttk_p25": pct(d["ttk"], .25), "ttk_p75": pct(d["ttk"], .75),
                     "instant": (d["inst"] / d["n"]) if d["n"] else None, "kill_dist": pct(d["dist"], .5),
                     "boss_dur": pct(d["boss"], .5), "boss_n": len(d["boss"]), "leaks": d["leaks"],
                     "R_over_E": pct(d["RE"], .5), "adapt": pct(d["adapt"], .5), "dmg_taken": (st.mean(good_dmg) if good_dmg else None),
                     "leak_rate": (d["gl"] / (d["gk"] + d["gl"])) if (d["gk"] + d["gl"]) >= 10 else None, "leak_hp": (d["gdl"] / d["gdt"]) if d["gdt"] > 0 else None})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game"); ap.add_argument("--out", default="balance")
    ap.add_argument("--runs", type=int, default=2); ap.add_argument("--minutes", type=float, default=7)
    ap.add_argument("--profiles", default="good,average,idle,evade")
    ap.add_argument("--gear", default="", help="comma-separated item ids to equip for every run")
    ap.add_argument("--realm", type=int, default=0, help="cultivation level (layers) for every run, e.g. 12 = second realm, layer four")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    runs, errors = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": 960, "height": 600}); route_three(pg)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(pathlib.Path(a.game).resolve().as_uri()); pg.wait_for_function("window.__game", timeout=90000)
        pg.evaluate("__game.stopLoop()")
        info = pg.evaluate("({id:__game.T.meta.id, weapons:__game.WEAPONS.map(w=>w.id), stages:__game.STAGES.map(s=>s.name), hp:__game.B.playerHp, pressure:__game.pressures()})")
        for prof in a.profiles.split(","):
            for i in range(a.runs):
                w = info["weapons"][i % len(info["weapons"])]
                r = run_one(pg, prof, w, a.minutes, info["id"], [g for g in a.gear.split(",") if g], a.realm); runs.append(r)
                ov = r["tel"].get("over") or {}
                print(f"{prof:8s} {w:10s} → stage {r['si']+1}, {r['dist']} m, bosses={r['bosses']}, end={ov.get('reason','alive')}{' (boss fight)' if ov.get('boss') else ''}, {r['wall']}s", flush=True)
        b.close()

    rows = summarize(runs, info["hp"])
    for r in rows:
        if r["stage"] <= len(info["pressure"]): r["pressure"] = info["pressure"][r["stage"] - 1]
    for i, v in enumerate(info["pressure"][1:], 1):
        if v < info["pressure"][i - 1] - .1: print(f"note: stage {i+1} pressure {v} is lower than stage {i} ({info['pressure'][i-1]})")
    fails, warns = [], []
    for r in rows:
        for k, (lo, hi, hard) in TARGETS.items():
            v = r.get(k)
            if v is None: continue
            if k == "dmg_taken" and r["stage"] > 4: continue
            if k in ("ttk_med", "instant", "kill_dist") and r["kills"] < 30: continue   # too few samples to judge
            if k == "leak_rate" and v > .4 and r["stage"] <= len(info["stages"]): fails.append(f"stage {r['stage']}: the good bot lets {v:.0%} of enemies through (≤ 25% wanted): narrower waves, wider squad, or stronger homeLate"); continue
            if k == "boss_dur" and r["boss_n"] < 2: continue
            if not (lo <= v <= hi):
                loop = r["stage"] > len(info["stages"])   # endless loop stages may escalate past the targets
                (fails if hard and not loop else warns).append(f"stage {r['stage']}{' (loop)' if loop else ''}: {k}={v:.2f} (target {lo}–{hi})")
    reach = {prof: [r["si"] + 1 for r in runs if r["bot"] == prof] for prof in a.profiles.split(",")}
    if "good" in reach and reach["good"]:
        if st.median(reach["good"]) < 3: fails.append(f"good bot: median run ends before stage 3: {reach['good']}")
        for w in info["weapons"]:
            best = max([r["si"] + 1 for r in runs if r["bot"] == "good" and r["weapon"] == w], default=99)
            if best < 3: fails.append(f"weapon {w}: no good-bot run reached stage 3 (weapon too weak or stage 2 too hard)")
    if "average" in reach and all(x > 6 for x in reach["average"]): warns.append(f"average bot never died ({reach['average']}): too easy?")
    if "average" in reach and all(x < 2 for x in reach["average"]): warns.append(f"average bot always died in stage 1 ({reach['average']}): too hard?")
    # standing still and dodging-only must lose. Bots are random, so one lucky run in ~10 is tolerated (it does not make
    # the strategy viable), but more than that, or any run reaching stage 5, fails.
    def lazy(prof, fix):
        L = reach.get(prof) or []
        if not L: return
        far = [x for x in L if x >= 3]
        if max(L) >= 5 or len(far) > max(1, int(len(L) * .1)):
            fails.append(f"{prof} bot reached stage 3+ in {len(far)}/{len(L)} runs (max {max(L)}): {fix}")
        elif far:
            warns.append(f"{prof} bot: one lucky run reached stage {max(far)} ({len(far)}/{len(L)}); fine if it stays rare")
    lazy("idle", "standing still is viable — less healing, less enemy homing, more aimed attacks")
    lazy("evade", "not killing is viable — raise stage quota (quotaShare) or leakDmg")
    # weapon parity: starting weapons differ in function, not in strength.
    # Progress is capped at "cleared every designed stage": a run that keeps looping to stage 9 says nothing more
    # about the weapon than one that cleared the last stage, and the long tail would swing a 5-run median by stages.
    par = {}; cap = len(info["stages"]) + 1
    for w in info["weapons"]:
        L = [min(cap, r["si"] + 1 + min(.99, (r["dist"] % 600) / 600)) for r in runs if r["bot"] == "good" and r["weapon"] == w]
        if L: par[w] = round(st.mean(L), 2)   # mean, not median: outcomes are bimodal (early death vs. snowball) and a 5-run median flips by stages
    if len(par) > 1 and min(len([r for r in runs if r["bot"] == "good" and r["weapon"] == w]) for w in par) >= 3:
        gap = max(par.values()) - min(par.values())
        (fails if gap >= 1.5 else warns if gap >= .9 else []).append(f"weapon parity: mean progress per weapon {par} (gap {gap:.2f} stages)")
    # no power spike: the first buffs must not multiply power (the 'invincible after the first gate' problem)
    early, boss1 = [], []
    for r in runs:
        if r["bot"] != "good": continue
        S_ = r["tel"].get("samples", [])
        r0 = S_[0]["R"] if S_ else 1   # power at the start of the run (shop upgrades and gear included)
        e = [x for x in S_ if x["s"] == 0 and x["t"] >= 20]
        if e: early.append(e[0]["R"] / max(.01, r0))
        b1 = [x for x in S_ if x["s"] == 0 and x.get("p", 0) < 1]
        if b1: boss1.append(b1[-1]["R"] / max(.01, r0))
    spike = {"R_at_20s": round(st.median(early), 2) if early else None, "R_before_boss1": round(st.median(boss1), 2) if boss1 else None}
    if spike["R_at_20s"] and spike["R_at_20s"] > 1.8: fails.append(f"power spike: good bot already has {spike['R_at_20s']}× starting power after 20 s (target ≤ 1.8)")
    if spike["R_before_boss1"] and spike["R_before_boss1"] > 3.2: fails.append(f"power spike: {spike['R_before_boss1']}× starting power before the first boss (target ≤ 3.2)")
    if errors: fails += [f"page error: {e}" for e in errors[:5]]

    # suggested expected-power curve: median power of the AVERAGE bot when each stage starts
    curve = [1.0]
    for i in range(1, 12):
        vals = [x["R"] for r in runs if r["bot"] == ("average" if any(q["bot"] == "average" for q in runs) else r["bot"]) for x in r["tel"]["stages"] if x["s"] == i]
        if not vals: break
        curve.append(round(st.median(vals), 2))
    curve = [round(max(curve[i], curve[i - 1] * 1.15), 2) if i else curve[0] for i in range(len(curve))]
    cols = ["stage", "pressure", "kills", "elite_kills", "ttk_med", "instant", "kill_dist", "boss_dur", "leaks", "leak_rate", "leak_hp", "R_over_E", "adapt", "dmg_taken"]
    import collections
    ends = collections.Counter()
    for r in runs:
        ov = r["tel"].get("over") or {}
        ends[(r["bot"], (ov.get("s", r["si"])) + 1, ov.get("reason", "alive") + ("@boss" if ov.get("boss") else ""))] += 1
    fmtv = lambda v: "—" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))
    md = ["# 平衡模擬報告", "", f"遊戲：{info['id']}　關卡：{' / '.join(info['stages'])}　武器：{', '.join(info['weapons'])}", "",
          "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(fmtv(r.get(c)) for c in cols) + " |" for r in rows]
    md += ["", "## 每局", ""] + [f"- {r['bot']} · {r['weapon']}：到達第 {r['si']+1} 關，{r['dist']} m，結束原因 {(r['tel'].get('over') or {}).get('reason','存活')}{'（Boss 戰中）' if (r['tel'].get('over') or {}).get('boss') else ''}" for r in runs]
    md += ["", "## 死因統計（bot, 關卡, 原因）", ""] + [f"- {k[0]} · 第 {k[1]} 關 · {k[2]}：{v} 局" for k, v in sorted(ends.items())]
    md += ["", "## 成長與武器", "", f"- 好手開局 20 秒的戰力：{spike['R_at_20s']}×（上限 1.8）；第一隻 Boss 前：{spike['R_before_boss1']}×（上限 3.2）",
           f"- 各武器（好手）平均進度：{par}（封頂在通關全部 {cap - 1} 關，輪迴不算）", f"- 站著不動的 bot 到達：{reach.get('idle')}（≤ 2；最多一成的局運氣好到第 3–4 關，不能到第 5 關）", f"- 只閃不打的 bot 到達：{reach.get('evade')}（同上）"]
    md += ["", "## 建議戰力曲線（一般玩家每關開始時的戰力）", "", f"`balance: {{ curve: {json.dumps(curve)} }}` — 寫進主題的 balance.curve 後重新模擬。"]
    md += ["", "## 目標檢查", ""] + ([f"- ❌ {f}" for f in fails] or ["- ✅ 所有硬性目標通過"]) + [f"- ⚠️ {w}" for w in warns]
    md += ["", "目標定義見 references/balance.md。pressure = 一般波次每秒需要的集火秒數（戰力剛好等於曲線時）；ttk_med = 普通敵人從受到 15% 傷害到死亡的秒數中位數；instant = 0.25 秒內被秒殺的比例；R_over_E = 玩家戰力 / 設計曲線。"]
    (out / "balance_report.md").write_text("\n".join(md), encoding="utf-8")
    (out / "balance.json").write_text(json.dumps({"rows": rows, "curve": curve, "runs": [{k: v for k, v in r.items() if k != 'tel'} for r in runs], "fails": fails, "warns": warns}, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
        S = [r["stage"] for r in rows]
        ax[0].plot(S, [r["ttk_med"] or 0 for r in rows], "o-", label="TTK median (s)"); ax[0].axhspan(TARGETS["ttk_med"][0], TARGETS["ttk_med"][1], color="g", alpha=.12); ax[0].set_title("Time to kill (normal enemies)"); ax[0].set_xlabel("stage")
        ax[1].plot(S, [r["instant"] or 0 for r in rows], "o-", color="C3"); ax[1].axhline(TARGETS["instant"][1], color="C3", ls="--"); ax[1].set_title("Instant-kill share (<0.25 s)"); ax[1].set_xlabel("stage")
        for r in runs:
            sm = r["tel"]["samples"]
            ax[2].plot([x["t"] for x in sm], [x["R"] / max(.01, x["E"]) for x in sm], lw=1, label=f"{r['bot']}·{r['weapon']}")
        ax[2].axhspan(TARGETS["R_over_E"][0], TARGETS["R_over_E"][1], color="g", alpha=.1); ax[2].set_title("Player power / designed curve"); ax[2].set_xlabel("seconds"); ax[2].legend(fontsize=7)
        fig.tight_layout(); fig.savefig(out / "balance.png", dpi=90)
    except Exception as e:
        print("chart skipped:", e)
    print("\n".join(md[-(len(fails) + len(warns) + 8):]))
    print(f"report: {out/'balance_report.md'}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
