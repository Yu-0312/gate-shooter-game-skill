# 離線發行包

每款遊戲保留可編輯的主題、插畫和測試頁。完成戰鬥、平衡和版面檢查後，另建給玩家的單檔 HTML。以下範例可替換為任何由同版 `build_game.py` 產出的開發頁。

```sh
python3 scripts/build_game.py assets/themes/cloudsword.js out/dev.html
python3 scripts/build_offline.py out/dev.html out/index.html --notices out/ThirdPartyNotices.txt
python3 tests/offline.py
```

- 用 Python 3、Node.js 18 以上與 npm。建置會在暫存目錄用 `npm ci --ignore-scripts` 安裝鎖定版本的 Three.js r170 和 esbuild。第一次要能連上 npm，之後可加 `--cache-only` 強制只用 npm 快取。
- 插畫直接沿用開發頁的 WebP 資料，沒插畫的即時首頁也能打包。只用自行審查過的主題程式，清空 `leaderboard.endpoint`，圖片改用內嵌資料。使用者的描述須先轉成資料，不能當 JavaScript 執行。
- 發行頁移除 CDN、模組對照表和全域 `window.__game`，保留主題的事件 hooks。榜單只讀寫本機。CSP 禁止網路連線，僅允許雜湊符合的程式碼和本機產生的圖像。修改原始檔後請重新建置，勿讓網站主機再改寫 HTML 或注入追蹤程式。
- 授權聲明內嵌於 `#third-party-notices`。`--notices` 可另存同一份 UTF-8 檔給原生 App 顯示。Three.js 聲明取自鎖定套件，`scripts/offline/NOTICES.txt` 收錄 ZzFX 與 Lucide 含 Feather 的授權，分別取自 npm `zzfx@1.4.0` 和 `lucide@1.0.0` 的 LICENSE。
- 自動測試涵蓋有無插畫、重建一致性、腳本語法、CSP 雜湊和錯誤輸入。另請在目標裝置斷網冷啟動，實玩移動、數值門、首領、重開、存檔、返回前景及分享。確認不支援 WebGL 2 時會出現可重試的提示。記錄實機機型、系統、幀率、溫度和失敗案例。
