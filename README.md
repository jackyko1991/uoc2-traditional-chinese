# Unity of Command II 繁體中文翻譯 / Traditional Chinese Translation

[繁體中文](#繁體中文) · [English](#english)

---

## 繁體中文

這是《Unity of Command II》（Steam app 809230）的**繁體中文**翻譯模組，以 Steam 工作坊發布。

翻譯以遊戲官方的簡體中文文字為基礎，經 [OpenCC](https://github.com/BYVoid/OpenCC) 簡轉繁，再套用社群維護的用詞表（`glossary/`）與逐條修正，採用中性的繁體中文用語。
涵蓋**本體與所有 DLC** 的文字（DLC 文字都在本體的語言檔中，沒有購買 DLC 也不會有影響）。

### 安裝（玩家）

1. **建議**：在 Steam 工作坊訂閱本模組：<https://steamcommunity.com/sharedfiles/filedetails/?id=PUBLISHED_FILE_ID>
2. **手動安裝**：把 `uoc2_tc` 資料夾複製到
   `%LOCALAPPDATA%\.uoc2\_packages\uoc2_tc`
3. 啟動遊戲，在 **選項 → 語言** 選擇 **繁體中文**，然後重新啟動遊戲。

> **注意：與簡體中文模組衝突。** 本模組取代遊戲原本的「中文」（`chi`）語言欄位，因此不能和同樣取代這個欄位的簡體中文模組（例如工作坊 [3742542328](https://steamcommunity.com/sharedfiles/filedetails/?id=3742542328)）同時使用。請先取消訂閱這類模組。

### 參與貢獻

**遊戲文字絕不會放進 git 或 GitHub Releases。** 本儲存庫只包含腳本、用詞表、逐條修正和測試；翻譯後的文字只在你的電腦上產生，並只透過 Steam 工作坊發布。

需求：已安裝本遊戲，以及 [pixi](https://pixi.sh)。

```sh
pixi run fetch          # 從本機遊戲安裝複製 chi/eng 字串到 source/（自動偵測不到時請設定 UOC2_DIR），並下載思源黑體繁體版字型
pixi run build          # source/ → dist/uoc2_tc/
pixi run validate       # 先 build，再檢查鍵值、佔位符、字型字元等
pixi run test           # 以合成測試資料執行 pytest（不需要遊戲）
pixi run install-local  # 複製到 %LOCALAPPDATA%\.uoc2\_packages\uoc2_tc 供遊戲內測試
```

例如：`UOC2_DIR="E:\SteamLibrary\steamapps\common\Unity of Command 2"`

#### 提議用詞修改

- 一般用詞（套用到所有字串）：編輯 `glossary/phrases.yml`。
- 單一字串的修正：編輯 `glossary/overrides.yml`（以字串 id 為鍵，優先權最高）。
- 詳細規則請見 [`glossary/README.md`](glossary/README.md)。

歡迎開 Issue 回報錯字或不自然的翻譯，也歡迎直接送 Pull Request。CI 只會以合成測試資料執行測試。

### 維護者：發布

```sh
pixi run release
```

這個指令會依序 build → validate → 複製到本機模組資料夾 → （確認後）以遊戲附帶的 `prep.exe steam_ws_upload` 上傳到 Steam 工作坊。工作坊頁面的文字和縮圖放在 `workshop/`。

### 授權

腳本與用詞表採用 MIT 授權（見 [LICENSE](LICENSE)）。遊戲文字與素材版權屬 2x2 Games 所有，不包含在本儲存庫中。

---

## English

A **Traditional Chinese** (neutral 繁體中文) translation mod for *Unity of Command II* (Steam app 809230), published on the Steam Workshop.

The translation is based on the game's official Simplified Chinese text, converted with [OpenCC](https://github.com/BYVoid/OpenCC), then refined with a community-maintained glossary (`glossary/`) and per-string overrides.
It covers the text of the **base game and all DLC** (the DLC strings live in the base language file, so it is harmless if you don't own the DLC).

### Install (players)

1. **Recommended:** subscribe on the Steam Workshop: <https://steamcommunity.com/sharedfiles/filedetails/?id=PUBLISHED_FILE_ID>
2. **Manual:** copy the `uoc2_tc` folder to
   `%LOCALAPPDATA%\.uoc2\_packages\uoc2_tc`
3. Start the game, choose **Options → Language → 繁體中文**, then restart the game.

> **Conflict with Simplified Chinese mods.** This mod replaces the game's "Chinese" (`chi`) language slot, so it cannot be used together with Simplified Chinese mods that replace the same slot (for example Workshop item [3742542328](https://steamcommunity.com/sharedfiles/filedetails/?id=3742542328)). Unsubscribe from those first.

### Contributing

**Game text never goes into git or GitHub Releases.** This repository holds only scripts, the glossary, overrides and tests. The translated text is generated on your own machine and distributed only through the Steam Workshop.

Requirements: a local install of the game, and [pixi](https://pixi.sh).

```sh
pixi run fetch          # copy chi/eng strings from your game install into source/ (set UOC2_DIR if not auto-detected) and download Noto Sans CJK TC
pixi run build          # source/ -> dist/uoc2_tc/
pixi run validate       # runs build, then checks keys, placeholders, font coverage, etc.
pixi run test           # pytest on synthetic fixtures (no game needed)
pixi run install-local  # copy to %LOCALAPPDATA%\.uoc2\_packages\uoc2_tc for in-game testing
```

#### Proposing term changes

- General terms (applied to every string): edit `glossary/phrases.yml`.
- A fix for one specific string: edit `glossary/overrides.yml` (keyed by string id, highest priority).
- See [`glossary/README.md`](glossary/README.md) for the rules.

Issues reporting typos or awkward wording are welcome, as are pull requests. CI runs tests on synthetic fixtures only.

### Maintainers: releasing

```sh
pixi run release
```

This runs build → validate → copy to the local mod folder → (after confirmation) upload to the Steam Workshop using the game's bundled `prep.exe steam_ws_upload`. The Workshop page text and thumbnail live in `workshop/`.

### License

Scripts and glossary are MIT licensed (see [LICENSE](LICENSE)). Game text and assets are © 2x2 Games and are not included in this repository.
