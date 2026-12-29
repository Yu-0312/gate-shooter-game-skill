# Gate Shooter Game

用一句話告訴 Codex 你想玩什麼，做出一款可以在手機瀏覽器玩的 **Three.js 穿門射擊遊戲**。

我一開始做的是《萬劍雲渡》。玩家御劍往前飛，邊躲火球邊選門，看要多幾把飛劍還是加火力。後來我把這套做法整理成 `gate-shooter-game` 這個 Skill。同一套移動、穿門跟存檔規則，換成深海題材，操作的就變成潛艇，穿過門後跟上來的是一群引路燈魚。

| 選一把劍出發 | 從背影認出劍士 | 在圖鑑查看角色 |
| :---: | :---: | :---: |
| ![《萬劍雲渡》首頁，可選擇三種飛劍](docs/images/cloudsword-home.png) | ![第一關九霄雲棧，劍士閃避迎面飛來的火球](docs/images/cloudsword-combat.png) | ![萬寶圖鑑中的雲渡劍士與本命飛劍](docs/images/cloudsword-collection.png) |

上圖是《萬劍雲渡》在 iPhone 模擬器上的畫面。這款七章範例有專屬插畫和模型，完整重建指令見下方。新題材預設從三關、即時 3D 首頁開始。

## 在 Codex 裡用一句話開局

在 macOS 或 Linux 終端機安裝一次。若已經裝過同名 Skill，請沿用原本的目錄，避免重複安裝。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/Yu-0312/gate-shooter-game-skill.git "$HOME/.agents/skills/gate-shooter-game"
```

在你想存放新遊戲的專案裡開啟 Codex，貼上下面這一句。也可以輸入 `$` 從清單選取 `gate-shooter-game`。如果清單還沒更新，重新啟動 Codex 再試一次。另見 [Codex Skills 安裝位置與呼叫方式](https://developers.openai.com/codex/skills/)。

> $gate-shooter-game 做一款深海穿門遊戲，駕駛黃銅潛艇穿過珊瑚峽谷，擊退章魚王救回小鯨，給我可以離線玩的版本。

想換題材，另開一個專案，叫用同一個 Skill。

> $gate-shooter-game 做一款《糖星特快》，駕駛飛梭沿著銀河追擊馬卡龍伯爵，任務是找回星星糖。

第二句把三件事拆開了。飛梭決定你操作的角色，銀河決定沿途的景色，馬卡龍伯爵決定你會碰到哪一群敵人。你可以在生成的 `direction.json` 裡看到 `pilot: jet`、`world: orbit` 和 `foes: pastry`。

## 在終端機直接試玩

基本建置只用 Python 3 標準函式庫。加上 `--offline` 還需要 Node.js 18 以上和 npm，第一次會連網下載鎖定版本的 Three.js 與 esbuild。遊玩需要支援 WebGL 2 的瀏覽器。

以下指令從剛才安裝的 Skill 目錄執行。如果你把儲存庫下載到別處，請改用自己的路徑。遊戲會存到家目錄下的 `gate-demos`，每款各用一個資料夾。

```sh
cd "$HOME/.agents/skills/gate-shooter-game"
python3 scripts/one_line.py '做一款深海穿門遊戲，駕駛潛艇挑戰章魚王' "$HOME/gate-demos/reef" --offline
```

用瀏覽器開啟 `~/gate-demos/reef/release.html`，就能試玩《深海回聲》。左右拖曳或按 A、D 移動，武器會自動射擊。第一局可以先看血條下方的編隊數量，穿過「編隊＋2」的門後，再對照身後多了幾隻燈魚。

只想試開發版，可以省略 `--offline`，然後用下面的指令啟動本機伺服器，打開 [開發頁](http://127.0.0.1:8000/)。在終端機按 Ctrl+C 可停止伺服器。

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$HOME/gate-demos/reef"
```

| 生成檔案 | 什麼時候用 |
| --- | --- |
| `index.html` | 開發、除錯與自動測試。會從 CDN 載入 Three.js。 |
| `release.html` | 加上 `--offline` 才會產生。可單獨交給玩家，內嵌依賴、素材和第三方授權聲明。 |
| `direction.json` | 核對題材、主角、任務、難度和存檔識別碼。 |
| `theme.js` | 修改武器、關卡、角色和敵人行為的原始檔。 |
| `brief.json`、`art/prompts.json` | 規劃角色特徵、首頁構圖和戰鬥遠景。專屬插畫需要另行製作。 |
| `models.json` | 傳入 `--models` 時保留的自訂造型資料。 |

## 讓紙鶴真的飛起來

`one_line.py` 會在本機比對關鍵字，內建深海、星際、甜點三組題材，可以混搭。遇到不認得的描述，腳本會提示並先做一份星際預覽。這也是直接跑腳本跟請 Codex 用 Skill 製作新題材的差別，後者還能依照你的描述補寫角色和場景。

例如只寫「紙鶴穿越星河送信」，腳本可能會給你一架飛梭。要重建《折星郵路》，用 [設計檔](assets/starter/origami.direction.json) 指定任務與配色，再用 [模型檔](assets/starter/origami.models.json) 定義紙翼、墨燕和紙燈的形狀。

```sh
python3 scripts/one_line.py '做一款讓紙鶴穿越星河送信的穿門遊戲' "$HOME/gate-demos/crane" \
  --direction assets/starter/origami.direction.json \
  --models assets/starter/origami.models.json --offline
```

要做自己的角色，先從模型檔的 `player` 改起，再檢查背面輪廓和轉向。完整欄位見 [一句話製作流程](references/one-line.md) 和 [模型語法](references/modeling.md)。

## 修改後怎麼重建

手改 `theme.js` 後，從這份檔案重新打包。直接用 `one_line.py --force` 會覆蓋手改內容。同一款遊戲更新時保留 `gameId`，另做新遊戲則換一個，避免共用存檔。

```sh
GAME="$HOME/gate-demos/reef"
python3 scripts/build_game.py "$GAME/theme.js" "$GAME/index.html"
python3 scripts/build_offline.py "$GAME/index.html" "$GAME/release.html"
```

要重建上方的 **《萬劍雲渡》網頁版**，請直接使用庫內的 [七章主題](assets/themes/cloudsword.js) 和 [專屬美術](assets/themes/cloudsword.art/)。建置工具會自動讀取主題旁邊的 `.art` 目錄。

```sh
GAME="$HOME/gate-demos/cloudsword"
python3 scripts/build_game.py assets/themes/cloudsword.js "$GAME/index.html"
python3 scripts/build_offline.py "$GAME/index.html" "$GAME/release.html" --notices "$GAME/ThirdParty.txt"
```

## 測試和延伸閱讀

先跑 `node tests/one_line.mjs`，檢查預設題材、混搭和自訂造型的生成結果。要測試實際網格、角色動作和離線建置，從儲存庫根目錄執行以下指令。

<details>
<summary>展開完整測試指令</summary>

```sh
npm ci --prefix scripts/offline --ignore-scripts --no-fund --no-audit
THREE="scripts/offline/node_modules/three"
node tests/geometry.mjs "$THREE"
node tests/combat.mjs "$THREE"
node tests/motion.mjs "$THREE"
node tests/one_line.mjs "$THREE" --offline
python3 tests/offline.py
```

</details>

新遊戲仍要實玩，尤其是穿門時的隊形變化、首領出招前的提示、失敗重來和重新開啟後的存檔。離線 HTML 不包含原生 App 專案或簽署流程。實體手機的幀率、溫度和耗電需要另測。

- [Skill 入口](SKILL.md) · [版本紀錄](CHANGELOG.md) · [範例驗收紀錄](acceptance.md)
- [主題欄位](references/theme-schema.md) · [關卡平衡](references/balance.md) · [戰鬥美術](references/combat-art.md)
- [首頁插畫](references/premium-art.md) · [動作與手機驗收](references/release-motion.md) · [離線封裝](references/offline.md)
- [《萬劍雲渡》製作筆記](https://vocus.cc/article/6b2a585bfd897800015d261e) · [從零寫一個教學版 Skill](https://vocus.cc/article/6b2a5892fd897800015d34d9)

## 授權說明

第三方元件各有其授權條款，詳見 [元件聲明](scripts/offline/NOTICES.txt) 和離線建置輸出的聲明。此儲存庫目前未另行指定專案授權，使用或散布原始碼與遊戲美術前請先確認授權範圍。
