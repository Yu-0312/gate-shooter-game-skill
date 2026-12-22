# 從一句話做到穿門射擊遊戲

使用者只需描述想玩的畫面或玩法。由代理把這句話轉為可重建的主題、遊戲檔和實測結果。預設繁中、手機直式優先、左右拖曳、自動射擊、三關與本機存檔。使用者指定的規則優先，遇到輕微空白自行決定並在交付時列明。

## 先做可玩的版本

在 Skill 根目錄執行，將輸出目錄改成使用者工作區內的新資料夾。下例直接產生深海穿門遊戲。

```sh
python3 scripts/one_line.py '做一款《深海回聲》，駕駛黃銅潛艇穿越珊瑚峽谷，擊退章魚王尋回失聯的小鯨。' out/echo --offline
```

- `index.html` 用於開發及測試，從 CDN 載入 Three.js。加上 `--offline` 另產生 `release.html`，建置需要 Node 與 npm，首次安裝可能需要網路。開啟發行檔確認可離線遊玩。
- `theme.js` 含可改的模型、關卡、武器、敵人、首領與環境。保存這份原始檔，改完以 `build_game.py` 重建。重跑 `one_line.py --force` 會覆蓋手改內容。
- `direction.json` 記錄實際採用的設定。用 `--direction` 傳入完整檔或部分覆寫。輸出新作時換唯一 `gameId`，更新同一遊戲則保留，避免遺失存檔。
- `brief.json` 和 `art/prompts.json` 提供角色、橫式、直式與戰鬥遠景的美術契約。預覽使用即時 3D 首頁。依 [premium-art.md](premium-art.md) 完成專用美術與合成驗收。

腳本在本機比對題材、玩家載具、敵方陣營、難度、`《標題》` 和「任務是…」等明確指示。未匹配時會提示並先產生星際試玩版。代理須逐項對照使用者原句，補足缺漏或改錯。勿把未匹配的預覽當作成品。原句當純文字資料處理，使用參數陣列或妥善跳脫，避免拼接執行使用者文字。

## 換題材時由代理補齊設計

1. 從原句抓出主角、目標、關卡場所、主要對手、攻擊方式與難度。在 [預設資料](../assets/starter/directions.json) 取相近結構。分別選擇 `pilot`（sub、jet、tart）、`world` 與 `foes`（各可用 reef、orbit、pastry），以及 `pace`（easy、normal、hard）。可自由混搭。
2. 在工作區撰寫 `idea.json`。名稱連同故事、貨幣、武器、環境與主視覺契約一起改。六名敵人的順序為直射、扇形、突進、持盾、瞬移、支援。三名首領依序教玩家找缺口、離開落點、控制援軍。配色固定五個六位十六進位色值，依序為主色、亮面、暗面、能量、警示。
3. 優先把新造型寫入 `models.json` 並以 `--models` 套用。若超出支援的幾何類型，再編輯 `theme.js` 的 `starterModels` 或組裝前的覆寫區。依 [combat-art.md](combat-art.md) 自製輪廓與材質。文字欄位描述美術目標，實際幾何仍需實作。檢查 `models.player`、`unit`、`foe(i)`（0–5 一般敵人，6–8 首領）、`scenery(i)`（0–2 地標）和 `gate`。新角色的背部要能辨識，敵方正面要看得出威脅，玩家 `a.turn` 與 `a.cast` 隨轉向和射擊動作，敵方 `a.cast` 隨蓄力、釋放而動。
4. 若題材需要地面行走、投擲或其他玩法，連同 `starterGame` 的移動、浮空、攻擊距離、武器命中與音色一起改。新增關卡要補敵群、地區地標與首通獎勵。非繁中遊戲依 [theme-schema.md](theme-schema.md) 補完 UI 字串。不可將純換色、改名或借用別款遊戲的角色當作換題材完成。

例如「讓星際快遞員駕駛飛梭闖過甜點怪物，護送點心到月球」。以下 `idea.json` 即可組合星際航道、飛梭與甜點敵群。

```json
{
  "world": "orbit",
  "foes": "pastry",
  "pilot": "jet",
  "gameId": "galaxybanquet",
  "title": "星河宴會",
  "titleEn": "GALAXY BANQUET",
  "hero": "晨星號",
  "mission": "護送點心到月球",
  "opening": "月球晚宴快開始了。糖霜怪封鎖航道，最後一批點心還在你的貨艙。",
  "ending": "點心準時落在長桌上。舷窗外又亮起了下一張訂單。"
}
```

```sh
python3 scripts/one_line.py '讓星際快遞員駕駛飛梭闖過甜點怪物，護送點心到月球' out/banquet --direction idea.json
python3 scripts/build_game.py out/banquet/theme.js out/banquet/index.html
python3 scripts/build_offline.py out/banquet/index.html out/banquet/release.html
```

## 用資料重建全新造型

「做一款讓紙鶴穿越星河送信的穿門遊戲」可以直接使用 [折星郵路的設計](../assets/starter/origami.direction.json) 和 [全部 15 個造型](../assets/starter/origami.models.json)。保留原有星空光線與遊戲規則，紙翼、墨燕、紙燈與星盤等改由描述檔建立。代理可照此方式自行設計其他題材，使用者無須提供 JSON。

```sh
python3 scripts/one_line.py '做一款讓紙鶴穿越星河送信的穿門遊戲' out/crane --direction assets/starter/origami.direction.json --models assets/starter/origami.models.json --offline
```

- 建置後保存 `direction.json` 和 `models.json`，下次把兩個檔案分別交給 `--direction` 和 `--models` 即可重建。每次改造型後另看實際畫面，確認背面、展翼與碰撞寬度一致。
- `player`、`unit`、`gate` 各是一組零件陣列。`enemies`、`bosses`、`props` 分別放 6、3、3 組零件陣列。未指定的類別、陣列中的 `null` 沿用預設。只寫要替換的部分即可。
- 零件依 [模型語法](modeling.md) 使用 `s`、`c`、`d`、`p`、`r`、數值 `sc`、`mx`、`m`、`rough`、`metal`、`e`、`a`。支援 box、sphere、octa、dodeca、ico、cyl（三個尺寸），cone、capsule、torus、cloth（兩個尺寸），tube（一個半徑與三維 pts），extrude（二維 pts 和 depth），loft（sections 每列 x、y、z、雙半徑），group（c 為子零件）。實體顏色用 #RRGGBB。動畫可用 swing、turn、cast、spin、f、ph、bob、pulse、sync。
- 描述檔上限 512 KiB、五層群組、鏡射展開後 1,024 個零件。解析器只接受列出的資料欄位。參數須為有限數值，禁止嵌入程式、HTML 或原型屬性。

## 最少要驗收的內容

- `node tests/one_line.mjs` 測試三種預設、混搭、原創折紙模型、欄位驗證、重建與波次壓力。加上 `/path/to/node_modules/three --offline` 可測 75 個模型實例的幾何與四個時間點，並驗證一份離線包。使用 Three.js 0.170.0。
- 針對本次生成檔另測 `scripts/check_game.py`、`scripts/balance_sim.py` 與 `scripts/combat_review.py`。波次估算不能取代實玩。直式與橫式查看首頁、首波、穿門、每個首領蓄力、三選一、死亡重來，確認重新整理後存檔保留。
- 交付試玩檔、可重建來源、美術與測試範圍。交代有無專屬立繪、是否已校準平衡和實機驗證。離線包僅代表本機可載入，送審、公開部署與實機效能各自驗證。
