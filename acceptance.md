# 萬劍雲渡 v1.3 戰鬥美術驗收

2026-12-20。對照基準為 v1.2，保留既有首頁背景、角色立繪與字標。網頁需網路載入 Three.js 0.170.0。

## 實作與驗證

- 玩家背面、正面、19 種敵人和 7 位首領共 28 張模型近照。重建劍士、妖狐、蒼狼和兩種狐后形態。其他陣營沿用既有骨架，補強服裝、臉部或武器，並調整首領的輪廓。
- 使用內建 imagegen 生成戰鬥專用遠景，原始提示見 Skill 的 assets/themes/cloudsword.art/vista.json。遠景是共用的平面圖，隨各章變色與輕微橫移。橋、燈、旗、浮空塔、封印柱、星盤、天門、敵人和角色由 WebGL 渲染。
- Chrome 以獨立測試頁擷取七章敵群與首領的桌面、390×844 直式渲染。另測每個首領一次蓄力與攻擊，從對戰距離開始，縮短初次等待，推進引擎至出招。共 63 個新版視角，另有 42 張舊版供比對。圖庫僅呈現 WebGL 畫布，隨機門值與景物位置、桌面視窗高度和鏡位調整會造成構圖差異。
- 正常遊戲以 Chrome 手機視窗開始再切回桌面。左右移動、穿門、受傷、拾取回氣丹、暫停和結算正常。282 m、斬妖 4、三柄飛劍、49 分。回首頁後重載仍見該筆分數。後續微調遠景物件淡出、衣襬滾邊，保留骨龍肋骨解析度，再以獨立測試頁重新渲染。測試期間查無主控台 error。
- JavaScript 語法、Python 編譯、Skill 格式及 Git 空白檢查通過。與 v1.2 比對設定，balance、gates、realm、upgrades、武器、關卡、敵人、首領的戰鬥參數及存檔 ID 保持一致。引擎仍按模型高度決定發射點和血條位置。
- Three.js 建立三種主角共 227 個非鏡射展開前的零件。另檢查 34 個完整模型配方，每個取 4 個動畫時間點，檢查合併後頂點資料、邊界及錯誤截面拒絕。新版玩家 19,016 個三角形，赤尾妖狐 5,784、蒼狼 5,768、魔教護法 61,612。護法採樣調整前為 137,504，最後補回衣襬滾邊。這些數值只描述網格。

## 未驗證

未以實體手機測幀率、耗電與發熱。未逐關手動通關、遍歷每個招式、重跑完整平衡模擬和全尺寸自動排版檢查。太空與甜點使用既有角色元件測試，沒有建置完整新題材。即時模型保留首頁辨識特徵，插畫紋理與刺繡仍較細緻。

## 從 Skill 根目錄重跑

```sh
npm install --prefix /tmp/gsg-three three@0.170.0 --no-audit --no-fund
node tests/geometry.mjs /tmp/gsg-three/node_modules/three
node tests/combat.mjs /tmp/gsg-three/node_modules/three themes/cloudsword.js
python3 scripts/build_game.py assets/themes/cloudsword.js out/game.html
python3 scripts/combat_review.py out/game.html out/review.html
```

從本機伺服器開啟 review.html，依序點選模型、敵群、首領與出招，下載各組結果。圖庫輸入格式見 references/combat-art.md。開啟 game.html 另測操作與介面。
