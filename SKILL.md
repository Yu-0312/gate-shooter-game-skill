---
name: gate-shooter-game
description: 依使用者敘述製作或改善 Three.js 穿門射擊遊戲，包含戰鬥角色建模、敵群與 Boss、關卡場景、分層首頁、跨題材美術與驗收工具。用於像 Swordfront、Gatefront 的左右移動、自動射擊、穿門成長玩法，以及既有遊戲的建模或首頁精緻化。
---

# 穿門射擊遊戲製作 · v1.3

將使用者敘述整理成主題資料，製作可遊玩的 HTML 與一致的角色、首頁美術。先完成首頁和第一關，再擴內容。依目標裝置實際驗收；PBR、SDF 或生成圖都不是品質通過證據。

## 選擇工作路線

- **遊戲內角色、敵人、Boss、場景或換題材**先讀 [combat-art.md](references/combat-art.md)。從玩家背面與敵方正面決定造型，在實戰視角驗收一般敵群、首領、蓄力出招和不同章節。共用方法，另做符合題材的造型與地標。

- **建模、首頁、轉換題材**：先讀 [premium-art.md](references/premium-art.md)。用同一份角色設計產生立繪、模型、背景；再讀 [visual-direction.md](references/visual-direction.md) 的尺寸與構圖檢查。
- **新增主題／玩法**：讀 [theme-schema.md](references/theme-schema.md) 與 [design-notes.md](references/design-notes.md)。`assets/themes/cloudsword.js` 是具體範例，不要將其仙俠名詞、角色或配色帶進無關題材。
- **模型語法**：讀 [modeling.md](references/modeling.md)。軟體積可以 sculpt；硬質裝甲適合曲面加板件。`assets/character-kit.js` 提供三個可修改的原創造型起點、GateForms 曲面工具及 fitGateRoster 採樣設定；不是所有題材共用一個頭盔。
- **特效／平衡**：讀 [vfx.md](references/vfx.md)、[balance.md](references/balance.md)。保留原有玩法的不變量，改鏡頭後仍需實玩檢查。
- **完整既有流程與檢查工具說明**：讀 [engine-workflow-v1.md](references/engine-workflow-v1.md)。其中強制程序首頁、全角色只能雕塑等舊美術限制，由本版 premium-art.md 取代。

## 實作與驗收

1. 寫出美術契約、第一關操作結果與驗收方式。確認使用者要的仍是穿門射擊玩法。
2. 寫主題／模型。共通的相機、渲染、版面修引擎，保持未指定新選項時的舊行為；別只修改產出的 HTML。
3. 建置：`python3 scripts/build_game.py assets/themes/cloudsword.js out/game.html`。`--no-art` 供模型開發，正式首頁使用經檢查的 `.art/` 素材。
4. 對模型正背面、實際戰鬥尺寸、首頁橫直式、選武器、穿門、失敗、重開與存檔留證據。`scripts/check_game.py` 是完整自動檢查；`scripts/model_showroom.py` 可用一般瀏覽器操作造型展示。兩者驗證範圍不同。
5. 修改平衡後跑 `balance_sim.py`；修改特效後看 `vfx_gallery.py`。工具未執行時如實標示。實作和驗收分成兩次檢查，不把作者的完成摘要當證據。

## 可重用的美術工具

- `scripts/combat_review.py built.html review.html` 建立獨立戰鬥驗收頁。搭配 `scripts/combat_gallery.py series.json out/gallery` 查看新舊渲染。以 `tests/combat.mjs` 檢查實際合併網格、動畫邊界與三角形數。

- `scripts/art_prompts.py brief.json out/art`：同一份主題契約輸出角色、橫式、直式背景和建模提示；不呼叫 API。
- `scripts/pack_art.py manifest.json theme.art`：檢查 alpha 與焦點座標，轉碼素材，保留核准字標。
- `scripts/key_art.py`：程序渲染備選路線，支援 `--render-json` 與 `--keep-logo`。
- `scripts/render_page.py`：產生從遊戲 UI 匯出渲染的開發頁，不作正式發佈檔。

圖像工具可用時用專用原創主視覺；若不可用，交付程序預覽並說明限制。圖像生成與 3D 建模是不同產物。換題材須換造型結構、道具、場景、語言與音效；色票變更只能算變體。

## 交付

附可試玩 HTML、可重建的主題和美術來源、測試結果及未驗證範圍。現有單檔仍需網路載入 CDN 的 Three.js；未實際打包斷網測試前不能宣稱離線。公開部署沿用使用者授權，外部發佈狀態須實際確認。
