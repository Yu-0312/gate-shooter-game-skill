# 設計筆記：平衡、主題轉換、自訂玩法、上線

## 1. 節奏與平衡（細節見 balance.md）
- 一局 = 3–5 章，每章 45–60 秒的路段＋ 15–30 秒的 Boss 戰；過關回 25% 血、防線計數減半、換天色、顯示下一章；最後一章之後輪迴。
- 開局 4 秒內就有第一對門與第一波小怪，之後每 ~7 秒一對門；每章有 3–5 個事件（福地、伏擊、喘息、菁英、群襲、牆）。
- 玩家強度來源：門（主要，數值小）→ 武器升級 → Boss 三選一 → 收藏品（長期）→ 基地強化（長期）。
- 失敗來源：撞怪、敵人子彈與紅圈、Boss 招式、漏怪（站著不動會漏）。
- **每次改數值都要重跑 `scripts/balance_sim.py`**，硬性目標要全過（含站著不動、武器差距、成長爆發）。

### 常見修改要求 → 改哪裡
| 使用者說 | 改這些 |
|---|---|
| 第一次增益後就無敵 / 成長太快 | 隊員門改 +1/+2、`memberRatio` 降低、`gateStepTime` 提高、三選一與強化數值降低（balance.md §3） |
| 增益變大太快（打一下門就從 5% 跳到 10%） | 引擎預設每格 +1%（`OPS[op].step`、`cost`）；門面數值 +5–8%、射速 +4–6%；`gateMaxMul` 1.35 |
| 增益想要更多種 | 加分裂門（`op:'split'`）、法環門（`op:'orbit'`，要寫 `orbit.model`）、每個收藏分類一扇法寶門（`op:'item', cat`）；突破加分裂（epic）與法環（rare）；`pickItemChance` 讓三選一出現法寶卡 |
| 小怪不攻擊 / 只有第一種會遠程 | 每種敵人都寫 `attack`，一半以上遠程（shoot、spread、lob、slash），近戰型給兩招（例：月牙劍氣＋突進）；`atkRangePad` ≥ 8；之後重跑模擬，太難就降每發 dmg、拉長 waves.every |
| 一下就把小怪秒掉 | 先看 R_over_E；太高 = 成長太快（上一列）；或 `adapt` .65–.7、敵人 `ttk` |
| 站著不動也能打很遠 | 回元門改 `healPct` 小數值並降低權重、`stageHeal` 降低、`enemyHoming` 降低、Boss 紅圈 / 震波傷害提高 |
| 防線被突破一直扣武器 / 飛劍，玩起來不爽 | 突破只扣血：引擎預設 `eatSquad:false`，敵人不要寫 `eatsSquad:true`；扣血看得見（「突破防線 −n」、血條閃紅、邊緣閃紅）；難度用 `collideMul`、`leakDmg` 調 |
| 只閃子彈、閃怪也能過 / 沒打掉的怪沒有懲罰 | 斬妖數（`quotaShare` 或 `stages[].quota`）：殺不夠妖王不出現；漏怪反噬（`leakDmg`）：每隻漏怪扣血、螢幕邊緣閃紅。模擬的 evade bot 必須停在第 2 關以內（balance.md §3） |
| 圖示用 emoji、看起來像原型 | 主題不寫 emoji；突破與強化寫 `glyph`（ui.md 的圖示表），收藏品與武器有模型就會自動用 3D 縮圖；check_game 會擋 emoji |
| 玩家只要一直閃就能過關（躲怪大戰） | 漏怪扣最大元氣 6%（`leakPct`）、靠近的敵人撲向主角（`homeLate`）；bot 的漏怪率看報告 |
| 打門的數字停在某個值不動，像 bug | 拿掉硬上限：`gateEscalate` 讓每格越來越貴，但永遠會動 |
| 想在戰鬥中自己決定什麼時候用道具 | 快捷鍵列：Q 符咒、E 丹藥（臨陣服用）、R 防具主動技、Space 大招 |
| 撿到第二隻同伴沒反應 | 同伴不限數量，三隻合體升星 |
| 怪物種類太少、每章重複 | 依陣營 × 階級列陣容表（見下方 §陣容），每章 2 種新敵人＋1 種新特性，中段一個名號菁英 |
| 沒有長期目標、打完不想再玩 | `realm` 修為境界（練氣→築基…一到九層、突破丹瓶頸），結算顯示修為與升層 |
| 丹藥看起來都一樣 | 每種丹藥換容器與丹形（葫蘆、玉瓶、丹爐、錦盒…），效果也要不同（xp、revive、突破丹） |
| 打完主線就只剩輪迴 | 加 2–3 個域外章節（副本）：新天色、新陣營、新 Boss，再進輪迴 |
| 首頁看起來陽春、像原型（3D 場景空空的、標題是一般字） | 跑 `scripts/key_art.py` 做主視覺：程序繪製的背景＋模型渲染的主角立繪＋金色 logo；構圖與配色寫在 `keyArt`（ui.md §7） |
| 路面上有一塊固定的暗色方塊、光暈外圍有黑邊 | 高畫質 AO 把特效層和光暈當成實體；引擎已排除，主題自訂的 ShaderMaterial 物件要設 `transparent:true` 或 `userData.noAO=true`（vfx.md §6） |
| 侍從 / 同伴很粗糙、跟主角不像同一款遊戲 | 用主角的頭、五官和比例變化出來（cloudsword 的 `DISCIPLE()`），不要另外用幾顆球拼小人（modeling.md §4） |
| 射程想要成長感 | `balance.range` 設短（20–26）、加 `rangeAdd` 門與突破、`rangeMax` 上限 |
| 起始武器差太多 | balance_sim 的「各武器進度」→ 只調那把的 dmg（±.05） |
| 想要不同起始流派 | weapons 加 `sect`、`tag` 與 chain / slow / burn / pierce（不要用追蹤） |
| 敵人太硬、打不動 | curve 照建議值調低、`ttkScale` .85–.9、該關 `hp` |
| 怪太多、一直漏 | 該關 `waves.every` 拉長、`size` 調小、拿掉 pincer；pressure ≤ .8；`leakDecay` 調短 |
| 敵人攻擊太兇 / 太弱 | enemies[].attack.every、dmg、windup（越長越好躲）；balance.atkGrowth、dmgGrowth。太兇時先降 dmg，不要先降頻率 |
| 攻擊特效不好看、看不清楚 | 先看 `vfx_gallery.py` 的圖：路面太亮就調暗（vfx.md §1）；子彈換合適的 `fx`、加大顏色對比；霧太濃、泛光太強會讓特效糊掉 |
| 整個畫面泛白 / 泛粉、跟參考作品比起來灰灰的 | `environment` 的 skyHorizon、fog 改清透，路面調深，`style.grade` 提高 sat/con；大招與符咒的 flash 不超過 .5 |
| 敵人出招前整隻變紅很醜 | 引擎已改成出手點蓄力光；想更明顯就加長 `windup`、換更亮的 `attack.color` |
| 想一次做完整款遊戲 | 依 SKILL.md 的階段：先拆解參考、定美術與特效、做第一章標杆，通過檢查後才量產 |
| 想要特效 / 音效更豐富 | 音效：`sfx` 寫 ZzFX 參數（引擎已內建 ZzFX）；特效：hooks 裡用 `burst`、`ring`、`bolt`、`floater` 組合，或在 onInit 加自訂 three.js 物件 |
| Boss 太被動、打不到玩家 | `attacks` 加 bullets / wave / sweep / meteor、`atkEvery` 調小、`combo` 調高 |
| Boss 太兇 / 太快死 / 太硬 | bosses[].dmg、atkEvery、combo；bosses[].ttk、shield；`stages[].bossHp` |
| 圖鑑太少 | 加 itemCats 與 items（每類 3–5 件、各有模型與故事），見 §1.1 |
| 想要故事 / 宗門 | `story` 序章終章、`stages[].story`（chapter、title、faction、text）、`reward` 首通獎勵 |
| 關卡太長 / 太短；想要更多關 | stages[].length（500–650 建議）；多加章節時 curve 也要補長度 |
| 手機卡 | 設定有畫質選項；主題端減少 props（every 加大）、particles:'none'、收藏品模型 res 降到 40–52 |
| 畫面元素重疊 | 不要在主題裡加固定位置的 HTML；跑 check_game.py，版面檢查必須 0 個問題 |

### 1.1 各題材的收藏分類（圖鑑）
每款遊戲 6–8 類、共 25 件以上，每類 3–5 件，涵蓋四種稀有度。「可出戰」的類別會在戰場上出現，一定要有模型。
| 題材 | 可裝備（被動） | 出戰夥伴 | 消耗 / 主動 |
|---|---|---|---|
| 仙俠修真 | 防具、兵刃（本命劍胚）、法器 | 靈寵、侍從（劍童、藥童、護法） | 丹藥、符咒 |
| 武俠江湖 | 護甲、兵器、暗器、秘笈 | 坐騎、門客 | 藥膏、令牌 |
| 現代軍事 | 防彈衣、主武器配件、戰術裝置 | 軍犬、無人機、隊友 | 補給、支援卡（空襲、煙霧） |
| 殭屍末日 | 護具、改裝零件、背包 | 狗、倖存者 | 藥品、陷阱 |
| 海盜冒險 | 衣裝、刀槍、航海儀 | 鸚鵡、猴子、船員 | 朗姆酒、藏寶圖 |
| 機甲科幻 | 裝甲、武裝模組、核心 | 浮游砲、維修機 | 能量電池、戰術晶片 |
| 甜點童話 | 圍裙、廚具、魔法調味 | 甜點精靈、學徒 | 糖果、食譜卡 |
- 被動效果遵守 balance.md §8 的預算。出戰夥伴只往前射或給光環，不追蹤。
- 每件都寫一句 `lore`：用一個具體細節，例如「劍身薄得能映出天光」，比形容詞堆疊好。
- 章節首通獎勵挑「下一章很有用」的東西，例如第 1 章給第一隻寵物、第 2 章給第一張符咒。

### 1.2 故事線與勢力
- 序章交代「誰、為什麼出發、要去哪」，3–4 句；每章 2 句：這裡發生什麼事＋這關要注意什麼（等於關卡提示）。
- 每章挑戰一個勢力（宗門、妖族、敵軍部隊、敵對公司），勢力名稱顯示在故事卡和圖鑑。
- 起始武器可以包裝成玩家「加入的宗門／部隊／流派」，例如冰魄宗、雷霄宗、烈陽宗。
- 終章收尾，並交代為什麼會輪迴，例如「天門每隔一段時間就會再度開啟」。

## 2. 主題轉換範例（描述 → 設計稿）
**「殭屍末日，主角是拿霰彈槍的大叔，隊友是倖存者」**
- 標題「屍潮公路」/ DEAD ROAD；隊員＝倖存者（量詞「人」），陣型 wedge。
- 門：倖存者 +N、彈藥 射速％、霰彈 彈道 +1、急救包 回血；紅門＝「感染 -3」。
- 敵人：蹣跚喪屍 walk、奔跑者 dash、胖子 brute（撞上扣血加倍：damage 高）、爬行者 zigzag、烏鴉 fly。
- Boss：巨型變異體（summon + zone）、裝甲屍王（lane + charge）。大招「空襲」。
- 場景：黃昏 #ff8a4d→#3a2a4a、廢棄車輛、路燈、燃燒油桶（embers 粒子）、遠方廢墟。音樂小調五聲 [0,3,5,7,10]、tempo 128。

**「可愛甜點王國，主角是拿湯匙的小廚師，隊員是會飛的馬卡龍」**
- 門：馬卡龍 +N、糖霜 火力％、彩虹糖 彈道；紅門「蛀牙 -20%」。
- 敵人：酸檸檬 zigzag、苦瓜兵、黑巧克力騎士（高血）、蒼蠅 fly。Boss：焦糖巨龍、苦味魔王。
- 場景：粉藍天空、餅乾橋面、糖果柱、棒棒糖樹、奶油雲（petals 粒子用粉色）。

**「仙俠御劍（像劍陣天門）」**
- 隊員＝飛劍（量詞「柄」），陣名 tiers：凡鐵陣→精鋼陣→靈光陣→天罡陣；子彈＝劍氣。
- 門：劍數 +N、劍氣 火力％、劍速 射速％、萬劍 ×2；紅門「心魔」。
- 敵人：妖狐、骷髏劍客、毒蛛、蝙蝠妖。Boss：九尾妖狐、骨龍、魔尊。大招「劍罰」：雷擊＋巨劍。
- 場景：日出金色天空、白玉石橋、石燈籠、松樹浮島、雲海（ground 白色、groundY -20）、petals 櫻花。音樂五聲 tempo 96。

## 3. 自訂玩法（hooks）範例

### 3-1 武器：內建＋融合延伸
武器是內建的（`weapons` 欄位＋ `op:'weapon'` 的法器門，見 theme-schema.md）。要做劍陣天門的「異劍融合」，在換武器時加一個額外獎勵即可：
```js
hooks: {
  onStart(api){ api.G.fused = 0; api.G.lastW = api.G.wpn.w.id; },
  onGate(gate, api){                       // 在門的效果套用之後呼叫
    const G = api.G;
    if(gate.def.op === 'weapon' && G.wpn.w.id !== G.lastW && G.fused < 3){
      G.fused++; G.S.pierce += 1;
      api.toast('融合！', '穿透 +1', '#ffd84a');
    }
    G.lastW = G.wpn.w.id;
  }
}
```

### 3-2 金幣磁吸 / 掉落物
```js
hooks: {
  onStart(api){ api.G.coins = []; },
  onKill(e, api){ if(Math.random() < .3){ const o = api.makeModel([{s:'cyl',d:[.25,.25,.06],r:[90,0,0],c:'#ffd84a',e:1}]); o.position.set(e.x,.6,e.z); api.scene.add(o); api.G.coins.push({o,x:e.x,z:e.z}); } },
  onUpdate(dt, api){ const G = api.G; for(const c of G.coins){ c.z += G.sp*dt; const dx = G.px-c.x; if(Math.abs(dx) < 4 && c.z > -12){ c.x += dx*dt*6; c.z += (0-c.z)*dt*6; }
      c.o.position.set(c.x,.6,c.z); c.o.rotation.y += dt*6;
      if(Math.abs(c.z) < 1 && Math.abs(c.x-G.px) < 1.2){ c.got = true; G.score += 50; G.runCur += 1; api.snd.play('ui'); }
      if(c.got || c.z > 8){ api.scene.remove(c.o); c.dead = true; } }
    G.coins = G.coins.filter(c => !c.dead); }
}
```

### 3-3 自訂 Boss 招式（例：從天而降的巨劍，一排紅圈）
先用內建的 10 種招式（bullets / wave / sweep / barrage / zone / meteor / lane / cross / charge / summon）組合；真的需要主題專屬招式再寫 hook：
```js
bosses: [{ ..., attacks:['bullets','wave','swordRain','summon'] }],
hooks: { onBossAttack(kind, b, api){ if(kind !== 'swordRain') return false;
  const dm = b.def.dmg * (1 + api.B.dmgGrowth * api.G.si);
  for(let i=0;i<5;i++) api.addZone('circle', -api.LIM + i*(api.LIM*2/4), -2 - (i%2)*3, 1.6, 1.1 + i*.12, dm*.6, 'swordRain');
  return true; } }
```
自訂招式也要遵守：有預警、能躲、單次傷害 ≤ Boss dmg。

### 3-4 自訂大招（例：時間停止 3 秒）
```js
hooks: { onUlt(api){ api.G.freeze = 3; api.flash('#ffffff', .8); api.toast('時停', '', '#fff'); return true; },
  onEnemyUpdate(e, dt, api){ if(api.G.freeze > 0){ e.z -= (api.G.sp*api.B.enemyApproach + e.speed)*dt; } },  // 抵銷移動
  onUpdate(dt, api){ if(api.G.freeze > 0) api.G.freeze -= dt; } }
```

### 3-5 隊員換造型（每 10 人換外觀）
隊員模型是共用的，要換外觀可以在 onOp/onGate 後遍歷 `api.G.members`，把 `m.o` 換成新的 `api.makeModel(...)`（記得 scene.remove 舊的、scene.add 新的，並設定 position）。

## 4. 上線
- 產出的 HTML 是單一檔案，three.js 從 jsDelivr 載入。可直接上傳到 GitHub Pages（repo → Settings → Pages）、Cloudflare Pages（拖曳上傳）、Netlify Drop。
- 要離線可用：把 importmap 的網址改成同目錄的 `three.module.js`（從 npm 的 three@0.170.0/build/ 複製）。
- 預覽圖（社群分享卡）：在 `<head>` 加 `og:title / og:description / og:image`，og:image 可以用遊戲內「戰報」下載的圖。

### 線上排行榜（Cloudflare Worker + KV 範例）
```js
// wrangler.toml 綁定 KV：[[kv_namespaces]] binding = "BOARD"
export default {
  async fetch(req, env){
    const cors = { 'access-control-allow-origin':'*', 'access-control-allow-headers':'content-type' };
    if(req.method === 'OPTIONS') return new Response(null, { headers:cors });
    let list = JSON.parse(await env.BOARD.get('top') || '[]');
    if(req.method === 'POST'){
      const b = await req.json();
      const name = String(b.name||'').slice(0,14).replace(/[<>]/g,'') || '無名氏';
      const score = Math.floor(+b.score||0);
      if(score > 0 && score < 1e9 && score <= (b.dist||0)*5000 + 1e5){   // 粗略防作弊：分數不可能遠超距離
        list.push({ name, score, t:Date.now() }); list.sort((a,c)=>c.score-a.score); list = list.slice(0,100);
        await env.BOARD.put('top', JSON.stringify(list));
      }
    }
    return new Response(JSON.stringify(list.slice(0,50)), { headers:{ ...cors, 'content-type':'application/json' } });
  }
};
```
主題設定 `leaderboard:{ endpoint:'https://你的-worker.workers.dev/' }`。若要週榜，在 KV key 加上週次（例 `top-2026-W51`）。


## 陣容：陣營 × 階級（萬劍雲渡的例子）
| 陣營 | 階級與特性 | 出現章節 |
|---|---|---|
| 妖族 | 赤尾妖狐（遠程）、蒼狼（衝刺、爪風、撲擊）、青丘巫祝（治療同伴）、血蝠（低空連發）、玄毒蛛（扇形＋毒囊） | 一、二、四 |
| 亡靈 | 骷髏劍客（月牙、突進）、殭屍（hop、屍毒、裝甲）、怨魂（瞬移、魂彈） | 二、三、域外一、三 |
| 魔教 | 弟子（三枚暗器，直走的雜兵）→ 刀衛（斗笠、衝刺、血色刀氣）→ 護法（鐵甲、正面護盾、拋擲血火，名牌）→ 血煞長老（召喚弟子、扇形血彈，名牌） | 三、域外一 |
| 正道 | 天劍宗大師兄（被妖后魅惑的名號菁英：快速月牙、突進、花瓣劍氣） | 四 |
| 域外 | 天魔（瞬移、扇形）、虛空蟲母（死後分裂）→ 虛空蟲、魔眼（遠距狙擊）、星骸傀儡（裝甲、拋隕石）；Boss：血煞老祖、噬界之眼、天魔王 | 域外一、二、三 |
寫法：先填這張表，確定每章至少 2 種新敵人、每章 1 種新特性、每章一個名號菁英，再去建模。高階的模型從低階的擴充（加護甲、披風、光環、換主色），階級一眼看得出來。
