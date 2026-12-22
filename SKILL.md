---
name: gate-shooter-game
description: 依一句題材描述製作可玩的 Three.js 穿門射擊遊戲，適用於左右移動、自動射擊、穿過數字門壯大隊伍、挑戰 Boss 的手機跑道玩法。也可改善既有穿門遊戲的角色、敵群、場景、首頁、動作、效能與離線發行包。
---

# 穿門射擊遊戲製作 · v1.4

## 一句話建立新遊戲

讀 [一句話流程](references/one-line.md)。由代理從原句推定主角、目標、對手、場景與節奏，直接動手完成。未指定時採繁中、手機直式優先、三關、本機存檔。把推定的設計記在工作區，無須使用者填表。使用參考遊戲的操作與節奏，角色、名稱、圖像和音效另行原創，或採用使用者提供的素材。

1. **先產出可玩的第一版。** 從 Skill 根目錄執行以下範例，把描述替換成使用者原句，將 GAME_DIR 設成工作區內新目錄的絕對路徑。以參數傳遞原句，避免拼接為程式碼。

   ```sh
   python3 scripts/one_line.py '做一款深海穿門遊戲，駕駛潛艇挑戰章魚王' "${GAME_DIR:?請指定遊戲輸出目錄}" --offline
   ```

2. **核對每個具體要求。** 腳本能混搭深海、星際、甜點的主角、敵群和環境。遇到其他題材，依原句自行撰寫設計與幾何資料，用 `--direction idea.json --models models.json` 重建。參照 [紙鶴範例](assets/starter/origami.models.json) 設計原創角色、動作、對手和地標，超出資料格式的道具、攻擊與音色改在 `theme.js` 實作。若腳本回退到星際預覽，繼續完成原題材。手改後用 `build_game.py` 重建，保留原始檔與存檔 ID。
3. **統一首頁與實戰。** 以 `brief.json` 約定背面三個辨識特徵、敵群分工、各首領輪廓和區域地標。用 `art/prompts.json` 製作專屬素材，另建真正能轉向、蓄力、出招的立體模型。先看首頁與第一關的實際手機尺寸，再調整其他章節。若缺少插畫工具，交付即時 3D 首頁並說明限制。

## 改善既有遊戲

先定位建置來源與使用者已核准的內容，留存同視角基準。直接改主題、模型或共用引擎，保留未要求改動的玩法、存檔與首頁。只在需要重新設計時使用新作產生器。

- **材質、動作、手機效能**依 [行動裝置與動作驗收](references/release-motion.md) 檢查紋理縮小後是否閃爍、蓄力是否可讀、降低動態效果是否生效。動作控制在視覺層，另外檢查碰撞、發射點與血條。
- **戰鬥造型與場景**讀 [戰鬥美術](references/combat-art.md) 和 [模型語法](references/modeling.md)。玩家優先背面，敵人與首領優先正面。可用 `assets/character-kit.js` 的 GateForms、fitGateRoster 建立曲面和分配採樣。
- **首頁與構圖**讀 [主視覺製作](references/premium-art.md)、[視覺檢查](references/visual-direction.md) 和 [介面](references/ui.md)。`scripts/art_prompts.py` 產生提示，`scripts/pack_art.py` 將素材打包至主題同名的 `.art/`。程序合成與預覽可用 `key_art.py`、`render_page.py`。
- **玩法與調校**依 [主題欄位](references/theme-schema.md)、[設計筆記](references/design-notes.md)、[特效](references/vfx.md) 和 [平衡](references/balance.md) 修改。`assets/themes/cloudsword.js` 是完整範例。查舊工具時參閱 [引擎流程](references/engine-workflow-v1.md)，建模與首頁做法以本版美術文件為準。

## 驗收與交付

- 在開發版 `index.html` 測試選武器、移動、穿門、敵人反擊、首領、升級、失敗重來與存檔。用 `check_game.py` 查流程與版面，`model_showroom.py` 查正背面，`combat_review.py` 與 `combat_gallery.py` 比對實戰。更動平衡後跑 `balance_sim.py`，改特效後用 `vfx_gallery.py`。
- 修改共用功能後，依影響範圍執行 `tests/geometry.mjs`、`tests/combat.mjs`、`tests/motion.mjs`、`tests/one_line.mjs` 或 `tests/offline.py`。新題材另測自己的輸出。區分網格檢查、瀏覽器縮放、模擬器與手機實測，列出未跑項目。
- 依 [離線發行包](references/offline.md) 由開發版重新產生 `release.html`。保留測試頁供驗收，交付玩家版、可重建來源、美術素材和測試證據。斷網冷啟動與實機效能分開驗證。合併正式分支、公開部署、送審與發佈依使用者已授權範圍操作，按實際結果回報。
