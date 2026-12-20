# v1.2 驗收紀錄 · 2026-12-20

## 已通過

- JavaScript 主題、角色元件、引擎語法檢查；Python 工具編譯；skill-creator quick_validate。
- 以執行版本 Three.js 0.170.0 實際建立三題材共 215 個模型零件：座標與法線有限、包圍盒有效；披風有曲面深度、索引不越界。
- 載入展示頁，實際渲染仙俠、太空救援、甜點守衛的正背面共 6 張，匯出渲染 JSON。這是造型元件測試，不代表兩款其他題材完整遊戲。
- 主題 `balance`、`gates`、`upgrades`、`realm`、敵人/Boss/物品/武器/關卡規則，以及存檔 `meta.id` 與 v1.1 比對未變。
- 原創背景、透明立繪分層包裝；實際 PNG alpha 約 59% 完全透明，WebP 保留 alpha。pack_art.py 已用實際素材執行。
- Chrome 桌機、390×844、360×640 首頁目視驗收：主角、標題、主按鈕完整顯示；修正武器說明在明亮背景上對比不足。
- 選赤霄劍，按鈕 pressed 與說明更新，開始遊戲使用所選武器；手機戰鬥 HUD 與角色未重疊。
- 實玩到第一關妖王出場：569m、18 斬妖、5 柄飛劍、233 分。觀察到穿門成長、橫移、擊殺、受傷、拾取與暫停。結算顯示上述數值、靈玉 +5、修為 +28。
- 返回首頁再重新載入，靈玉 5、修為 28、所選赤霄劍與新增收藏均保留。該次執行未出現 console error。

## 驗證邊界

- 未擊敗這次實玩中的妖王、未重跑全部關卡與長時間平衡模擬。
- 尚無實體手機效能／發熱數據。桌機視窗模擬手機不能代替實機效能。
- 其他兩題材已驗證造型變體；尚未另造兩款包含專用首頁、完整文字與敵人陣容的新遊戲。
- 插畫中的刺繡與微小紋理未逐一變成模型貼圖。封面和模型共享輪廓、裝備與配色，精度不同。
- 現有 Three.js 由 CDN 載入，單檔不等於離線。

## 重跑

```sh
npm install --prefix /tmp/gsg-three three@0.170.0 --no-audit --no-fund
node tests/geometry.mjs /tmp/gsg-three/node_modules/three
python3 scripts/art_prompts.py references/cloudsword-art-brief.json out/prompts
python3 scripts/build_game.py assets/themes/cloudsword.js out/game.html
python3 scripts/model_showroom.py out/game.html out/model-review.html
```

從 localhost 開啟 model-review.html，點展示與下載。開啟 game.html，按上方實玩路徑檢查。
