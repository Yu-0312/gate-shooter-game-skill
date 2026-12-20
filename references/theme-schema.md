# THEME 欄位說明

主題檔就是一段 JS：`window.THEME = { ... };`（可以在後面再寫輔助函式，但不能有 `</script>`）。
沒寫的欄位會用引擎預設值。座標：x 左右（-左 +右）、y 上、z 前後（**-z 是前方**，敵人從 -z 來）。橋寬預設 14（x ∈ -7..7）。

## meta
| 欄位 | 說明 |
|---|---|
| id | 英數小寫，localStorage 前綴（每款遊戲要不同） |
| title / titleEn / titleSplit | 中文主標（titleSplit = 前幾個字用白色，其餘用 accent 色）／英文副標 |
| subtitle | 開始鈕上方的模式標籤，例「無盡天門 · 單騎御劍」 |
| tagline | 操作提示 |
| author / authorHandle / authorLabel / url | 作者列（空字串則隱藏）；url 會印在戰報上 |
| lang | `zh-Hant` / `zh-Hans` / `en` / `ja`… |
| avatar | 頭像（emoji 或一個字） |
| currency / codexUnit | 貨幣名、圖鑑量詞 |

## style（畫面風格）
```
shading:'pbr'(預設，寫實材質＋環境反射＋色調映射) | 'toon'(卡通平塗＋描邊)
bloom:.4  bloomRadius:.55  bloomThreshold:1  glow:3(發光零件亮度)  exposure:1  env:.85(環境反射強度)
rim:.2(邊緣光)  rimColor  outline(pbr 預設 0、toon 預設 1)  shadows:true  ao:true(高畫質時螢幕空間 AO)  bevel:.16(一般 box 的自動圓角比例)  sculptRes:64
grade:{ sat:1.08(飽和), con:1.05(對比), vig:.14(暗角), warm:0(冷暖 -1..1) }   最後一道調色，讓畫面清楚不泛灰
```
畫質設定：桌機預設「精細」（陰影 2048、泛光、AO），手機預設「標準」（陰影 1024、泛光），「流暢」關閉陰影與後製。

## palette
`bg panel accent accent2 danger good text muted outline` — CSS 色碼。accent = 主按鈕/分數色，accent2 = 第二強調（子彈/護盾/門預設色），outline = 模型描邊色。

## strings
覆蓋 UI 文字。完整 key（含預設繁中）：start leaderboard howto codex shop settings paused resume restart settle retry home poster close combo kills left right bossIncoming bossDown shieldBreak enrage pick pickSub gameOver lineBroken fallen newBest score distance maxCombo bosses earned namePh anon you ult ultReady perfect hp moveHint fullBoard localBoard sens quality qLow qStd qHigh fx sfx bgm level maxed dmg rate range multishot pierce crit overflow player unit enemy boss currency weapon aimForward aimHoming aimLock stageN loop ambush ambushSub elite eliteUp eliteDown treasure treasureSub rest restSub weaponUp newWeapon armor
收藏與故事：rCommon rRare rEpic rLegend equip unequip carry equipped locked owned collected source srcElite srcBoss srcChest srcStage srcAny got runItems tabChars tabEnemies tabBosses loadout empty count stars talisman consumed back unknownName story cont chapter（含 {n}）epilogue prologue challenge loopChapter（含 {n}）。
**做英文或簡中遊戲時，所有 key 都要覆蓋**（預設是繁中）。

## howto
字串陣列，「玩法」視窗逐條顯示。要寫到：移動、門（含射程門與回元門）、起始選擇的差異、敵人攻擊怎麼躲、Boss 招式怎麼躲、防線（站著不動會漏怪）、收藏與符咒、大招。

## story（故事線）
```
story: { prologue:{ title:'天門裂', text:'三百年前……\n今夜……\n你是……' },   // 第一次開局時顯示
         epilogue:{ title:'雲渡歸來', text:'……' } }                       // 打倒最後一章 Boss、進入輪迴前顯示
```
每一章寫在 `stages[].story`。故事卡只在第一次到達時出現（遊戲暫停，按「繼續」），之後可以在圖鑑的「劇情」分頁重讀；設定裡可以關閉。bot 模擬時不會出現。

## stages（關卡 = 章節，3–5 關）
每關有自己的敵人池、波次、事件、門、Boss、天色、故事與首通獎勵。打倒該關 Boss 並三選一後進入下一關；最後一關之後從 `balance.loopFrom` 輪迴（HUD 顯示「輪迴 I」）。設計方法與目標值見 **references/balance.md**。
```
{ name:'落霞劍坪', intro:'血蝠與毒蛛加入，小心遠程攻擊',   // 進關 toast
  length:560,                         // 公尺，走完出 Boss
  boss:'bonedragon',                  // bosses[].id
  enemies:{ fox:3, skel:2, bat:2, spider:1 },          // 敵人池與權重（沒寫 → 用 enemies[].minDist 篩選全部）
  waves:{ every:2.4, size:[2,3], patterns:{ cluster:3, line:1, column:2, v:1 }, bossMul:4 },
  events:[ { at:.35, type:'ambush' }, { at:.58, type:'rest' }, { at:.75, type:'elite', enemy:'spider' } ],
  gates:{ every:75, mul:1, negChance:.3, pool:['swords','qi','spd'] },   // 全可省略
  hp:1, dmg:1, bossHp:1,              // 這關的敵人血量 / 傷害 / Boss 血量倍率
  quota:18,                           // 斬妖數：殺夠這麼多隻，走完這關時妖王才會出現（不寫就用 balance.quotaShare 估算）
  story:{ chapter:'第二章', title:'落霞劍坪', faction:'白骨魔宗', text:'兩句：發生什麼事 + 這關要注意什麼' },
  reward:'tal_thunder',               // 第一次打倒這關 Boss 必掉的收藏品 id；也可以是陣列，例如 ['tal_thunder','pill_zhuji']（突破丹常放在這裡）
  outer:true,                         // 域外（副本）章節：放在主線之後、輪迴之前；故事卡的 chapter 寫「域外 · 其一」
  env:{ skyTop, skyHorizon, skyBottom, sun, cloudColor, clouds, hemiSky, hemiGround, ground, ground2, farTint, light, particleColor, rim, fogNear, fogFar } }
```
- 波次間隔在關卡內會從 1.25 倍漸縮到 0.72 倍（關內升溫）。
- **patterns**：`cluster` 一群、`line` 橫排（≥3）、`column` 縱列、`pincer` 左右夾擊、`v` 雁行、`swarm` 2 倍數量 0.6 血的最弱敵人、`wall` 一排較硬的敵人（不含坦克）。
- **events**（`at` = 關卡進度 0–1）：`ambush` 兩波夾擊（`size`）、`elite` 菁英（`enemy`、`count`）、`treasure` 一對都是好門（`mul`）、`rest` 喘息 `dur` 秒、或任何 pattern 名稱（`size`、`enemy` 指定敵人，例 `{type:'wall', enemy:'golem', size:.8}`）。`hooks.onEvent(ev, api)` 回傳 true 可自訂。
- **env** 欄位同 environment（只寫要變的），過關時 2.5 秒平滑轉換天空、霧、光、地面與遠景色。
- 舊格式（字串陣列）仍可用，但沒有關卡差異。

## balance（預設值）
```
基本：roadWidth:14  speed:11(m/s)  spawnDist:105  maxSquad:36(畫面上最多畫幾把；人數與戰力沒有上限)  startSquad:1  playerHp:100  leakLimit:10
      fireRate:3.5(發/秒/人)  damage:10  range:42(主題應設短，如 24)  rangeMax:46(之後只加 rangeSoft 三成，不硬切)  armorMax:40(減傷的漸近線)  projSpeed:62  multishot:1
      gateEvery:75  firstGate:6  negChance:.35  enemyApproach:.55  ultCharge:40  ultShield:3  comboWindow:1.6  starStep:.2
曲線：curve:[1,5,18,48,110,230]（範本主題改成 [1,2.3,3.8,5.9,8.3,11.5]）  growth:2.1  memberRatio:.2  squadExp:.6(隊員只增不減，用遞減控制戰力)
      adapt:.6  adaptMin:.7  adaptMax:4  adaptBoss:.7  ttkScale:1  bossTtk:24
門：  gateStepTime:.8  gateEscalate:.35(打門每多長一格，下一格貴 35%；沒有上限)  gateSquadGrowth:.25  negScale:.6
防線：quotaShare:.4(沒寫 quota 時，斬妖數 = 這關預計出怪數 × 這個比例)  leakPct:6(每隻漏過防線的敵人扣最大元氣的 %，比被撞到還痛)  leakEliteMul:3  homeLate:2.2(敵人進入最後 20 m 時往主角路線撲的加成)  commitZ:14(最後這幾公尺不再蛇行、橫移、瞬移，直接衝)  leakBossMul:.5(Boss 戰中漏怪反噬的倍率)  bossLeakKeep:.5(妖王出現時左右防線計數乘上這個值)
增益：splitMax:3(分裂最多幾層)  splitDmg:.35(每道分裂彈 = 原彈傷害×)  orbitMax:4(法環最多幾把)  orbitDmg:1.4(法環每次斬擊 = 火力×)
      compMerge:3(同一種同伴湊滿幾隻合體升一星)  compStarMul:3.3(每升一星，戰力 ×)  pickItemChance:.6(Boss 後三選一出現法寶卡的機率)
      pillCarry:3(開局最多帶幾顆丹藥進場)  buffDur:15(丹藥強化的預設秒數)  copyLv:[1,2,4,7,11](同伴收集到這些數量時升到 Lv1–5)
敵人：eliteHp:4  eliteSize:1.3  eliteHeal:.04  dmgGrowth:.14  atkGrowth:.1  collideMul:.75(撞上劍陣扣血 = 敵人 damage × 這個值)  eatSquad:false(全部敵人撞上都吃隊員；不建議)  enemyHoming:.9  homeDist:42
      atkRangePad:16(敵人在「玩家射程＋這個值」內開始出手；範本主題用 8)
      waveScale:1  bossWaveMul:4  speedGrowth:.07  speedMax:.3  leakDecay:20  stageHeal:.25  loopHp:1.15  loopFrom:0
Boss：bossAtkEvery:1.9  bossCombo:.25  bossWind:.4  bossTrack:.8  bossRangePad:4  zoneTime:1.7  meteorTime:1.25  waveSpeed:13  bulletSpeed:17  bossShotSpeed:12
```
敵人與 Boss 的血量由 `ttk` × 設計曲線 × 自適應算出（公式、目標值與調整方法見 **references/balance.md**），不要手寫 hp。

## player
`{ name, desc, scale, model }` — model 見 modeling.md。主角約 2 單位高、面朝 -z、槍口/劍尖朝 -z。**玩家看到的是主角背面**，背面細節最重要。

## unit（隊員）
```
{ name, desc, counter:'柄', model, scale:.7, spacing:1.1,
  formation:'ring'|'wedge'|'grid'|'line',
  tiers:['凡鐵陣','精鋼陣','靈光陣','天罡陣'] }   // 每 10 人換一個陣名
```
隊員跟著主角、也會開火。人數沒有上限：超過 maxSquad 的部分不再多畫，但照樣算進戰力（`squadEff`）、HUD 的計數照樣增加。

## projectile / bossProjectile
`{ model }`。子彈模型沿 -z 方向擺（例：capsule 用 `r:[90,0,0]` 躺平）。子彈全部合成一個 instanced mesh，**只用 e:1 的發光零件效果最好**。bossProjectile 是 Boss 彈幕的球。

## weapons（起始武器 = 陣營／宗門／兵種，2–4 把）
首頁選擇（記在 localStorage），局內穿過「法器門」換武器，拿到同一把就升級。**起始武器全部往前直射**，差在命中效果；強度要相近（balance_sim 會檢查武器差距）。
```
{ id:'thunder', name:'紫電劍', sect:'雷霄宗', tag:'傳導', color:'#c58bff', iconModel:SWORD_ITEM(...)(選單與 HUD 的武器圖示，渲染成 3D 縮圖), desc:'雷電從命中的妖物傳到附近兩隻',
  aim:'forward',                      // 起始武器一律 forward；'homing' / 'lock' 只留給特殊玩法，而且永遠只追敵人、不追門
  dmg:.72, rate:1, multishot:0, spread:.06, pierce:0, speed:1, range:1,
  chain:{ n:2, range:5, falloff:.55 },   // 傳導：從命中目標跳到附近 n 隻，每跳傷害 ×falloff
  slow:{ pct:.35, dur:1.6 },             // 減速：移動與出手變慢（Boss 只吃 40%）
  burn:{ pct:.4, dur:2 },                // 灼燒：dur 秒內再造成 pct 倍傷害，會疊加
  levelDmg:.15,                          // 每升一級火力 +15%
  perks:{ 3:{ chainN:1 }, 5:{ rate:.12 } },   // dmg/rate 是比例，其餘是加值；效果強化：chainN slowPct slowDur burnPct
  model:[...] }                          // 子彈模型（沿 -z 擺），沒寫就用 projectile
```
- 三個效果各選一個（或用 pierce、multishot 做出差異）。數值參考 balance.md §7：冰 dmg 1.1、火 .76、雷 .72。
- 首頁卡片顯示「sect · tag」，HUD 左下顯示武器、等級和 tag。

## gates
```
{ id, label:'劍數', glyph:'swords'(標籤旁的線條圖示，預設依 op), op:'squadAdd', values:[1,1,2], color:'#2fd3ff',
  weight:1, minDist:0, minStage:0, neg:true, negChance:.35, step, costMul, maxValue, shootable:true, scale:true }
```
- 每次生成一對門（左右各一，不同種類）。`values` 隨機取一；`neg` 允許出現紅門（值取負；squadMul 變 ÷）。分裂、法環門請寫 `neg:false`。
- **打門會一格一格長，沒有上限**：每累積「一小段火力」數值 +step，每多長一格，下一格貴 `gateEscalate`（35%），進度條一直在動。預設 step：隊員 1、％類 1、射程 `rangeAdd` 0.5 m、分裂與法環不能打大。每格的價格看 `OPS[op].cost`（％類 .35、隊員 1.6、分裂與法環 10），再乘上 `costMul`。不再有上限（`maxValue` 已移除）。
- `minDist`：跑多遠後才會出現（例：倍增門 150 m 後）；`minStage`：第幾關（0 起）之後才出現。
- 武器門：`{ id:'w2', label:'法器', op:'weapon', weapon:'thunder', weight:.18, minDist:200 }` — 不能射、不會變紅，門上顯示武器名與顏色；一對門不會兩扇都是武器門。
- 法寶門：`{ id:'g_pet', op:'item', cat:'pet', weight:.14, minDist:150 }` — 每個收藏分類寫一種。生成時依關卡擲出一件該類收藏（越後面越容易出高稀有度），門上顯示分類名、圖示和名稱，顏色是稀有度色；不能射、不會變紅。穿過後**本局立刻生效**並收進圖鑑（防具/兵刃/法器套用 ops，靈寵/侍從加入出戰，丹藥立刻服下，符咒補充次數）。一對門最多一扇特殊門（武器或法寶）。
- 數值要小（balance.md §3）：隊員 +1/+2、火力 +5–8%、射速 +4–6%、**射程 `rangeAdd` +2/+3 m**、回元用 **`healPct` 6–8%** 且權重低；分裂、法環固定 +1。

### ops（門、突破、強化共用）
（另外兩個給丹藥用：`xp` 本局修為 +n%、`revive` 元氣歸零時復活 n 次，回到 50% 元氣、短暫無敵、清除敵彈）
| op | 效果 |
|---|---|
| squadAdd / squadMul | 隊員 +n / ×n |
| damage / fireRate / range | 火力 / 射速 / 射程 +n% |
| rangeAdd | 射程 +n 公尺（超過 balance.rangeMax 之後只加三成，不會硬停） |
| healPct | 回復 n% 元氣（建議用這個，不用固定值的 heal） |
| armor | 受到的傷害 −n%（以 armorMax 為漸近線：一直在加、越加越少） |
| multishot / pierce | 彈道數 +n / 穿透 +n |
| split | 分裂 +n 層：命中敵人後分出 n+1 道小子彈（左右各偏 0.5 弧度，傷害 × splitDmg），最多 splitMax（到頂後分裂門與分裂卡不再出現） |
| orbit | 法環 +n 把：武器模型繞著主角旋轉（模型用 `orbit.model`），斬中近身敵人（每隻 0.35 秒一次，傷害 = 火力 × orbitDmg）並擋掉敵彈，最多 orbitMax（到頂後法環門與法環卡不再出現） |
| item | 立刻取得並套用一件收藏品（value = 收藏品 id）；門用 `cat` 指定分類，突破卡由引擎自動產生 |
| crit | 暴擊率 +n%（暴擊 ×2） |
| heal / maxHp | 回血 / 生命上限 |
| ultGain / ultCharge | 大招充能速度 +n% / 立即充能 n% |
| projSpeed | 子彈速度 +n% |
| shield | n 秒無敵護盾 |
| leakHeal | 左右防線計數各 -n |
| currency | 結算貨幣 +n%（強化用） |
| startSquad | 開局隊員 +n（只在 shop） |
| weapon | 換成 `weapon` 指定的武器（同一把則升級） |
| weaponLv | 目前武器等級 +n（突破用） |
| 其他任意字串 | 交給 `hooks.onOp(op, value, source, api)` |

## enemies
```
{ id, name, desc, model, ttk:.8(設計曲線上的玩家要幾秒打死，見 balance.md), speed:2, size:1, radius:.7, score:10, damage:10,
  home(靠向主角的速度，預設 balance.enemyHoming), noHome:false,
  weight:1, minDist:0, group:[1,4], behavior:'walk', fly:false, flyH:1.6, animSpeed:1,
  fx:'#色碼'(這隻敵人的特效色：死亡碎片、預設子彈色), smoke:'#色碼'(死亡的煙色，預設主題 fx.smoke), fx2:'#色碼'(死亡靈光色),
  eatsSquad:false(撞上劍陣時吃掉隊員，預設不會：突破只扣血；只給一種特殊敵人並在 desc 寫清楚), eat:1(eatsSquad 時吃幾個), ultCharge:1 }
```
behavior：`walk` 直走、`zigzag` 左右蛇行、`dash` 忽快忽慢衝刺、`chase` 追主角、`strafe` 大幅橫移、`hop` 一跳一停（殭屍）。

### 特性（讓不同敵人有不同打法；有特性的敵人 desc 要寫出來）
```
rank:'魔教護法', rankColor:'#ffd66b'     // 頭上的名牌；事件也可以給：{ type:'elite', enemy:'senior', rank:'天劍宗大師兄', title:'攔路' }
armor:.3                                 // 每一下少 30%（石像、傀儡、重甲）
shield:{ hp:.6, color:'#7fd8ff', size:1 }  // 正面能量盾，血量 = 最大血量 × hp；先打破盾（「破盾」），盾的亮度隨剩餘量變暗
summon:{ enemy:'mojiao', n:2, every:7, max:4 }   // 在射程內定期召喚，地上出現法陣；同時最多 max 隻
heal:{ pct:12, radius:5, every:5, color:'#7dff9a' }  // 定期替附近敵人（含自己）回最大血量的 pct%
blink:{ every:3.5, dist:3.2 }            // 化煙消失、出現在左右 3.2 公尺外並往前一點
split:{ enemy:'mite', n:2 }              // 被擊殺時分裂成 n 隻小敵人（分裂出來的不會再分裂）
```

### attack（敵人反擊，**每一種敵人都要有攻擊，至少一半是遠程**）
```
attack: { type:'shoot'|'spread'|'lob'|'slash'|'charge', every:3(秒), windup:.55(預警時間：敵人停步、出手點蓄力發光), range:48, minRange:6,
          dmg, speed:12, count(幾發；shoot 也可以連發), spread:.2(弧度), size:.3, color, y:.55(從身高幾成處發射),
          radius:1.5(lob 落點紅圈), dur(lob 飛行秒數 / charge 衝刺秒數), width:2.2(slash 月牙寬度), model(自訂子彈模型),
          fx:'orb'|'fire'|'poison'|'sonic'|'slash'|'lava'|'ice'|'soul'|'petal'(子彈特效，見 vfx.md §4), zoneColor(落點法陣色，預設危險紅) }
attack: [ { type:'slash', every:3.4, dmg:6, width:2.2, w:2 }, { type:'charge', every:4, w:1 } ]   // 多招：每次出手依權重 w 隨機換一招
```
- `shoot` 瞄準主角（`count` 2 以上會小角度連發）；`spread` 扇形多發；子彈可以被玩家打掉，也會被法環擋下。
- `lob` 拋物線投擲，落點先出現紅圈（可閃避，也能觸發極限閃避）。
- `slash` 月牙劍氣：一道月牙形的劍氣（兩層＋殘影），朝主角飛來，寬度 `width`；硬，要打好幾下才會消失。
- 出手前 `windup` 秒，敵人停步，出手點出現攻擊色的蓄力光與往內聚的火花（不再整隻變紅）。
- `charge` 蓄力後朝主角突進。
- 敵人進入「玩家射程 + atkRangePad」後 0.25–0.9 秒就出第一招，之後每 `every` 秒一次；攻擊頻率會隨關卡上升（atkGrowth）。
- 每發傷害偏低（3–6，石魔類 8–12），用次數製造壓力；dmg 會再乘上關卡傷害倍率。`hooks.onEnemyAttack(e, attack, api)` 回傳 true 可完全自訂。`fly:true` 會浮空（敵人模型的 y=0 就是浮空高度中心，可不做腳）。
`size` 會整體放大模型與碰撞半徑。

## bosses
```
{ id, name, title:'巢母', desc, model, ttk:22(設計曲線上的玩家要幾秒打死), shield:.35(護盾=血量比例), size:3, radius:1.1,
  score:6000, reward:15(貨幣), dmg:16, enrageAt:45(秒後狂暴), hold:30(最遠停在多遠；引擎會讓它停在玩家射程內), track:.8(橫向追玩家的比例),
  attacks:['bullets','wave','meteor','summon','zone'],   // 4–8 種，陣列重複 = 權重
  atkEvery:1.9, combo:.25(接招機率), atkColor:'#ff3d6e'(招式顏色),
  minion:'敵人id', summonN:4, summonHp:.6, zoneR:2.6, meteorR:1.6, waveGap:3.3,
  shieldColor, fly, flyH, animSpeed, fx:'orb'(Boss 子彈的特效種類，見 vfx.md §4；範例：狐后 fire、骨龍 soul) }
```
內建招式：`bullets` 三連發瞄準彈、`wave` 震波牆（找缺口）、`sweep` 掃射、`barrage` 扇形彈幕（可被打掉）、`zone` 紅圈（第一個在主角腳下）、`meteor` 流星雨、`lane` 半邊車道、`cross` 左右先後、`charge` 重擊半邊、`summon` 召喚。
每招前 0.4 秒閃光預警、可連招、狂暴更密；引擎會自動避免不可能躲的組合。傷害倍率與設計規則見 **balance.md §6**（紅圈、震波這類「站著不動一定中」的招式傷害較高）。自訂招式名交給 `hooks.onBossAttack`（回傳 true）。
每關的 Boss 招式要不一樣，越後面越多種、越密（範本：2.1 s/.15 → 1.6 s/.4）。

## upgrades（Boss 後三選一）
`{ id, name, desc, glyph:'zap', op, value }`（glyph 見 ui.md 的圖示表；不寫就依 op 自動選） 或多重效果 `ops:[['maxHp',15],['healPct',30]]`；`rarity:'common'|'rare'|'epic'|'legend'`（框色，標籤用稀有度名稱），`weight`。
數值 +12–20%，不要給倍增或 +30%（balance.md §3）。分裂寫成 epic、法環寫成 rare；到上限的突破不會再出現。
三選一有 `pickItemChance` 的機率把第三張換成一張**法寶卡**（擲一件收藏品，標籤是「分類 · 稀有度」），選了立刻生效。

## orbit（法環的模型）
`orbit: { name:'劍輪', model:[...], scale:1, color:'#9ff0ff', speed:2.6 }` — 模型中心在原點、尖端朝 −z（像一把平放的劍或一片飛刃）。沒寫就用武器的 `model`，再沒有就用子彈模型。

## realm（修為境界，長期成長）
```js
realm: {
  names: ['練氣','築基','金丹','元嬰','化神'], layers: 9, layerNames: ['一層',…,'九層'],
  xpBase: 100, xpGrowth: 1.1, realmXpMul: 2,          // 第 lv 層升級要 xpBase × xpGrowth^lv × realmXpMul^(境界序)
  atkPerLayer: 1, atkPerRealm: 4, hpPerLayer: 1,      // 每層攻擊 +1%、每個大境界再 +4%、每層元氣 +1
  breakItems: { 1: 'pill_zhuji', 2: 'pill_jiejin' },  // 進入第 1 個（築基）、第 2 個（金丹）境界要的突破丹
  xp: { kill: 1, elite: 6, boss: 40, stage: 30, per100m: 2 }   // 每局結算的修為
}
```
首頁頭像下方是境界與修為條（滿了而且有突破丹時亮起「突破」鈕），結算畫面顯示「修為 +n」與升層。API：`realm()`、`realmGain(xp)`、`realmBreak()`、`setRealm(lv, xp)`。

## keyArt（首頁主視覺，scripts/key_art.py）
全部選填，不寫就用預設構圖：
```js
keyArt: {
  companions: ['pet_fox', 'fol_swordboy'],   // 站在主角兩側的同伴（收藏品 id，要有 companion 模型）
  compX: 1.35, compY: .05, compZ: .5, compScale: 1.25,
  halo: 19, haloScale: .6, haloR: 1.3, arc: [-28, 208], haloY: 1.5, haloZ: -1.35,   // 背後的隊員光環（0 = 不要）
  mount: true, mountScale: 2.0, mountYaw: -.35,                                      // 腳下的坐騎（放大的隊員模型）
  fov: 26, dist: 11.2, camY: .85, lookY: 1.12, yaw: .5, t: 0,                        // 鏡頭、主角朝向、動畫姿勢的時間
  key: '#fff2dc', rim: '#ffc978', fill: '#9cc2ff', keyI: 2.6, rimI: 4.2, fillI: .55, hemiI: .4, exposure: .86, glow: 1.15,
  title: '萬劍雲渡', subtitle: 'CLOUDSWORD · TEN THOUSAND BLADES', seal: '劍',        // logo 文字（預設 meta.title / meta.titleEn）、印章字（'' = 不要）
  palette: { skyTop, skyMid, skyHorizon, warm, far, rock, moss, tree, blossom, blossomCore, bark, roof, red, gold, lamp, cloudShade, rim, spark },
  sunLand: [.52, .36], sunPort: [.5, .2], seed: 1,                                   // 光束中心（相對座標）、隨機種子
  haloR: 1.1, mountScale: 1.6, mountYaw: -.75,                 // 構圖要緊：光環半徑、坐騎大小與朝向（越側越短）
  heroModel: HERO_POSE,                                   // 封面用的主角姿勢模型（踏劍前傾、劍指），不寫就用 player.model
  stream: { n: 14, r: 2.2, a0: -150, a1: 40, y0: .2, y1: 2.6, z0: -2.2, z1: 1.6, scale: .7 },   // 繞過主角的飛劍流（key_art.py 會畫殘影）
  villain: { boss: 'demonking', yaw: -.25, haze: .3, side: 'right', face: [.14, .3], facePort: .07 },   // 主角背後的巨大反派（獨立一層 vil.webp）：Boss id、轉向、霧；side 是放在主角哪一側；face 是臉高占視窗高的範圍（橫式），facePort 是直式的最小值；頁面自己找位置
                                                   // 臉的位置來自模型的 `s:'eye'` 零件（引擎留下眼睛標記，key_art.py 以兩眼為中心框出頭臉）；沒有眼睛的 Boss 用剪影最上面 32% 當臉
  titleColors: [['#eef8ff', '#5aa8f0', '#173a8c'], ['#fff2b8', '#ff9a2a', '#a8380e']], titleSplit: 2,       // 雙色標題：每段 [亮, 中, 暗]，從第 titleSplit 個字換色
  palette: { skyTop, skyMid, skyHorizon, warm, cloudShade, cloudLit, rim, streak, villainTint, villainAura,     // 配色（任何一項都可以省略）
             backlit: .45, petals: 55, branch: .72, silhouette: .7 },     // 近雲背光程度、花瓣數、花枝大小（0 = 不畫）、反派壓暗成剪影的程度
  streaks: 16, paint: .4, grade: { sat: 1.12, con: 1.08, vig: .28 }       // 天空流光數、畫風濾鏡強度、最後的調色
}
```
API：`keyArt(o)` 回傳 `{black, white, head, feet, box}`（兩張 PNG 與主角在畫面中的位置）。

## glyphs（自訂線條圖示）
`glyphs: { yinyang:'<circle cx="12" cy="12" r="10"/><path d="..."/>' }` — 24×24、線寬 2 的 SVG 內容，之後在 `glyph` 欄位用名字引用。內建圖示見 `references/ui.md`。

## fx（主題層級的特效色）
`fx: { smoke:'#5e5470'(敵人死亡的煙), soul:'#ffe39a'(死亡時往上飄的靈光) }` — 其餘特效顏色來自各攻擊的 `color`、敵人的 `fx`、武器的 `color`。規格與審法見 `references/vfx.md`。

## sfx（音效覆寫）
`sfx: { split:[...], orbit:[...], item:[...], talisman:[...], slash:[...], zap:[...], 任何名稱:[...] }` — 值是 ZzFX 參數陣列（https://killedbyapixel.github.io/ZzFX/ 可以調好再複製）。引擎內建這六個；其他音效（shot、hit、kill、boss…）用 Web Audio 合成，也可以用同名覆寫。

## itemCats / items / drops（收藏圖鑑）
圖鑑的分頁 = itemCats ＋ 人物 ＋ 敵人 ＋ Boss ＋ 劇情。收藏品存在 localStorage，第一次拿到某一類時會自動裝備。
```
itemCats: [ { id:'armor', name:'防具', glyph:'shirt' },                     // slot:true（預設）＝ 可裝備一件
            { id:'pet', name:'靈寵', glyph:'paw-print' },
            { id:'pill', name:'丹藥', glyph:'pill', consumable:true },     // 開局帶 pillCarry 顆進場，戰鬥中按 E 服用（用掉才扣數量）
            { id:'talisman', name:'符咒', glyph:'scroll', active:true } ],   // 每局有次數，按 Q 或右下按鈕施放
items: [
  { id:'armor_turtle', cat:'armor', name:'玄龜甲', rarity:'common'|'rare'|'epic'|'legend',
    model:[...],                           // 3D 模型：圖鑑、法寶門、三選一、通知、掉落、符咒鈕都用它的渲染縮圖（沒有模型就畫成分類圖示卡）
    ops:[['armor',5],['maxHp',5]],         // 被動效果（同 gates 的 op），開局套用，★ 每多一顆 +20%
    desc:'受到的傷害減少。', lore:'一句小故事', src:'第四章首通'(可省略，未取得時顯示的來源) , minStage:0, noDrop:false },
  { id:'pill_zhuji', cat:'pill', name:'築基丹', breakthrough:true, ... },   // 突破丹：不能當開局丹藥，只在 realm.breakItems 指定的突破時消耗
  { id:'pet_fox', cat:'pet', ..., companion:{ model, scale:.42, fly:false, flyH:1.3, side:-1|1,
      every:1.4, dmg:.22(每發 = 基礎火力×dmg), n:1(每次幾發), pierce:0, size:1, color:'#bff4ff', desc:'在身旁吐出冰晶',
      aura:{ healPct:3, shield:1.2, ult:10, every:10 } } },   // 出戰：跟在主角身旁往前射擊（不追蹤）；aura 定時回血／護盾／充能
  { id:'tal_thunder', cat:'talisman', ..., active:{ kind:'thunder'|'fire'|'frost'|'shield'|'heal'|'gale', dmgMul:8, value:3, charges:2, color, desc } },
  // 丹藥：use 是按 E 服用時的效果。ops 立即生效（回血、整局加成），buff 是限時強化（秒數 dur，到時自動收回）
  { id:'pill_peiyuan', cat:'pill', ..., use:{ buff:[['damage', 30]], dur:15 } },
  { id:'pill_qi', cat:'pill', ..., use:{ ops:[['healPct', 35]] } },
  { id:'pill_huanhun', cat:'pill', ..., ops:[['revive', 1]], auto:'revive' },   // auto：放在丹囊裡，倒下時自動服用
  // 防具：skill 是按 R 的主動技（冷卻 cd 秒）；oneShot:true 是一次性防具，發動後碎掉、從背包扣一件
  { id:'armor_turtle', cat:'armor', ..., ops:[['armor', 5]], skill:{ name:'龜甲護體', ops:[['shield', 3]], cd:25, color:'#9fe8c8' } },
  { id:'armor_paper', cat:'armor', ..., oneShot:true, skill:{ name:'替身', ops:[['shield', 6], ['clearBullets', 1]], buff:[['damage', 20]], dur:6 } } ]
drops: { elite:.3, boss:1, treasure:1, bossRarity:{ common:15, rare:45, epic:32, legend:8 }, eliteRarity:{...}, treasureRarity:{...} }
rarity: { common:{ n:'凡品', c:'#c8d0dc' }, ... }            // 可選：改稀有度名稱與顏色（也可用 strings.rCommon…）
```
- 稀有度預設：普通、稀有、史詩、傳說；重複取得會升星（最多 ★5），丹藥則是數量 +1。
- 取得方式：法寶門、三選一的法寶卡、菁英 30%、Boss 必掉、寶箱事件必掉、`stages[].reward` 首通必掉。掉落物會飛向主角，toast 顯示名稱與稀有度；結算畫面列出本局獲得。
- **局中取得的立刻生效**（ops × 稀有度星級倍率；靈寵/侍從加入出戰，滿了改成火力 +6%；丹藥立刻服下；符咒補充次數或換成新符咒），同時存進圖鑑，可以設成下一局的開局配置。
- 主動符咒的 `kind`：`thunder` 雷擊畫面上所有敵人、`fire` 全體灼燒、`frost` 全體大幅減速、`shield` 無敵 value 秒、`heal` 回 value% 血、`gale` 清除敵彈並擊退；其他名稱交給 `hooks.onTalisman`。
- 加成預算見 balance.md §8；用 `balance_sim.py --gear` 驗證。

## ultimate
`{ name, color, dmgMul:40(對每隻敵人造成 火力×dmgMul), bossPct:.12(Boss 最大血量比例) }`。釋放時有雷擊、衝擊波、閃光與 ultShield 秒護盾。要換成別的表現 → `hooks.onUlt` 回傳 true 取代預設。

## shop（基地強化，永久）
`{ id, name, desc, glyph, op, value, max:5, cost:[60,120,...] }`（沒給 cost 會用 baseCost×1.6^lv）。

## gateStyle
`{ post:'#e9eef8' }` 門柱顏色；或 `{ model:[...] }` 自訂整個門框（寬約 3.5、高約 3.5，會被橫向拉伸成門寬）。

## environment
```
skyTop skyHorizon skyBottom sun sunDir:[x,y,z](天空中太陽的位置)  clouds:.45(天空雲量 0–1)  cloudColor
lightDir:[x,y,z](陰影光方向)  fogNear fogFar  hemiSky hemiGround hemi:.5  light
road roadTile roadEdge roadLine roadStyle:'tiles'|'planks'|'metal'|'plain'  roadRough  bridge(橋身石磚色) rail railPost railGlow(null=不要發光條)
  （路面要比角色和特效暗兩個色階以上，見 vfx.md §1；萬劍雲渡 road '#3b4255'、roadTile '#2a3041'）
groundType:'clouds'(雲海)|'water'(水面)|'lava'|'solid'  ground ground2(第二色)  groundY
far:[ { kind:'spire'(石林/尖塔)|'mount'|'mesa'|'cloud', color(頂部色) base(底部霧色) count h:[min,max] x:[min,max] z:[min,max] y center } ]  遠景剪影，會自然帶霧色漸層
particles:'none'|'snow'|'petals'|'embers'|'rain'|'stars'  particleColor particleSize particleCount
props:[ { model, every:30(間距 m), side:'both'|'left'|'right', x:[2,10](離橋邊距離), y:[0,0], scale:[1,1], rotY:true, faceRoad:false } ]
```
props 會循環捲動。近處（x 2–8）放燈柱/旗幟/石燈，中景（x 10–30, y 負值）放建築/山/船，遠景（x 30+，scale 大）放地標。每種 prop 都會產生「360/every × 邊數」個實例，**every 不要小於 15**。

## audio
`{ root:196(Hz), scale:[0,2,4,7,9], tempo:118, wave:'triangle'|'square'|'sawtooth'|'sine', prog:[0,0,3,4](每小節根音的音階級數), shotFreq }`
五聲：[0,2,4,7,9]；小調五聲：[0,3,5,7,10]；和風：[0,1,5,7,8]；阿拉伯：[0,1,4,5,7,8,11]。

## leaderboard / leaderboardSeeds
- `leaderboardSeeds: [['名字', 分數], ...]`：沒有後端時的假排行，讓首頁不空。
- `leaderboard: { endpoint:'https://.../scores' }`：GET 回傳 `[{name,score}]`，POST `{name,score,dist,kills,game}`。見 design-notes.md。

## hooks（自訂玩法）
所有 hook 第一個參數之後都會拿到 `api`。回傳 `true` 的 hook 會「取代」預設行為（onUlt、onBossAttack）。
```
onInit(api) onStart(api) onUpdate(dt,api) onVolley(api)
onSpawn(enemy,api) onEnemyUpdate(enemy,dt,api) onKill(enemy,api) onLeak(enemy,side,api)
onGate(gate,api) onOp(op,value,source,api) onHurt(dmg,src,api) onPerfectDodge(api)
onBossSpawn(boss,api) onBossUpdate(boss,dt,api) onBossAttack(kind,boss,api) onBossDefeat(def,api)
onEnemyAttack(enemy,attack,api) onUlt(api) onGameOver(reason,api)
onStage(stage,api)（進入新關）  onEvent(ev,api)（關卡事件，回傳 true 取代預設）
onItem(item,source,api)（取得收藏品）  onTalisman(item,api)（自訂符咒效果）
```
### api
```
THREE scene camera G T B P STR W LIM SPAWN_Z
makeModel(recipe,scale) animModel(obj,t) spawnEnemy(def,x,z,{hpMul,spMul}) killEnemy(e) spawnGatePair(z)
spawnBoss() applyOp(op,v) addZone('circle'|'lane',x,z,size,dur,dmg) spawnOrb(x,z,vx,vz,dmg)
burst(x,y,z,color,n,speed,size,life) bolt(x,z,color) ring(x,z,color,R) toast(text,sub,color) floater(text,x,y,z,color) clearZones()
圖示（ui.md）：glyph(name) drawGlyph(ctx,name,x,y,size,color) weaponImg(w,size) itemImg(it,size) iconHTML(obj,kind) GLYPH  關卡：stageQuota() bossProgress()
特效（vfx.md）：fxP(layer,{...}) fxQ(layer,...) FXF FXA FXM fxHit fxWeaponHit fxDie fxBoom fxShock fxStrike fxLightning fxRune fxPillar fxFlames fxIce fxHeal fxGale fxPop fxMuzzle
flash(color,alpha) shake(v) hurt(d) addUlt(v) setSquad(n) snd.play(name) snd.tone(f,dur,{type,vol,slide}) diff() dmgVal() rateVal() rangeVal()
start() toMenu() fireUlt() pause(bool) openPick()
WEAPONS STAGES wStat() powerRatio() expP() curStage() stageP() advanceStage() runEvent(ev) spawnWave(pattern,mul,enemyId)
bossAttack(kind) BOSS_ATTACKS spawnWall(boss,dmg) stagePressure(i) pressures()
ITEMS CATS gainItem(id,src) applyItemNow(item,src) rollItemFor(gateDef) syncOrbit() equipItem(id) unequip(cat) inv() equipped() useTalisman() dropItem(x,z,kind,id) collectProgress() openCodex(tab) showStory(card,then) chapterCard(i) zzfxBuild(...params)
（測試用）stopLoop() startLoop() advance(sec) sim(sec)(快轉不繪圖) setBot('good'|'average'|'idle'|'evade'|null) tel() layout() render() setX(x) forceBoss()(直接進 Boss，斬妖數也補滿) snapshot() sheet(size) resetCollection()  sculptMs（模型生成耗時）
```
### G（遊戲狀態，hooks 可讀寫）
`mode('menu'|'play'|'pause'|'pick'|'over') t dist sp px tx hp maxHp squad overflow score kills combo maxCombo bosses ult leaks{L,R} si(目前關卡 0 起) wpn{w,lv} adaptS enemies[] gates[] zones[] walls[](震波) orbs[] shots[] members[] comps[](出戰的靈寵/侍從) tal{it,n}(符咒) pickups[] runItems[] boss tel(遙測) S{dmgPct ratePct rangePct rangeAdd multishot pierce crit armor ultPct projPct curPct split orbit}`
- enemy：`{def,o(Object3D),x,y,z,hp,maxHp,r,speed,t,beh,dead, slowT,slowK(減速), burnPool,burnT(灼燒)}`
- gate：`{def,value,prog,x,w,z,used,pair}`；boss：`{def,o,hp,maxHp,shield,maxShield,x,z,r,phase,stagger,enraged}`
- 自訂資料可以直接掛在 `G` 上（例 `api.G.myFusion = {}`），`onStart` 時重設。
