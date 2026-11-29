# 術語規範 / Terminology policy

本目錄控制簡轉繁之後的用字與用詞。目標是**中性繁體中文**：台灣與香港玩家都能自然閱讀。
This directory controls wording after Simplified→Traditional conversion. Target: **neutral
Traditional Chinese** that reads naturally to both Taiwan and Hong Kong players.

## 流程 / Pipeline

1. 官方簡中 `source/chi/strings.yml` → OpenCC **`s2tw`**（只做字形轉換與台灣異體字：為、裡、著、群、峰、眾、啟、床；不轉詞彙）。
   OpenCC `s2tw` (character forms only, Taiwan variant set; no vocabulary conversion).
2. `phrases.yml`：單次掃描、最長匹配替換。`from` 必須寫成 **s2tw 輸出**的樣子；`to` 即最終文字（不會再被其他規則處理）；`"X": "X"` 為保護規則（例：`地圖標` 防止 `圖標→圖示` 誤傷「地圖標籤」）。
   Single-pass longest-match. Keys are s2tw output; values are final; identity rules are guards.
3. `overrides.yml`：逐條覆寫（id → 最終文字），最後套用。Per-key final text, applied last.
4. `allowlist.txt`：`validate.py` 會把「看似簡體」的字（s2tw 會改、t2s 不改）列為殘留；確認屬正當繁體用法的字放這裡。
   Chars that the residue heuristic flags but are legitimate in context.

新增規則前先數出現次數、逐一看上下文；之後跑 `pixi run python scripts/build.py` 與 `scripts/validate.py`（殘留字應為 0）。
Before adding a rule, count and eyeball every match; afterwards build + validate (residue must be 0).

## 原則 / Principles

| 範疇 Area | 規則 Rule |
|---|---|
| 字形 Character forms | 跟隨 OpenCC `s2tw`（台灣標準字形）。香港讀者亦普遍使用／看得懂（裡、著、群、為）。Follow s2tw; these forms are common in HK too. |
| 一對多錯轉 Conversion errors | 只用多字上下文修正，不寫高風險單字規則。Fix with multi-char context only. |
| 音譯用字 Transliteration chars | 外文人名地名一律用原音譯字：布雷斯特（非佈）、塔蘭托（非託）、里窩那（非裡）、科爾松（非鬆）。 |
| 介面詞彙 UI vocabulary | 大陸專用詞改為台港皆用之詞：滑鼠、螢幕、選單、設定、預設、資訊、資料夾、檔案、載入、儲存（遊戲存檔義）、使用者介面、程式、圖示、游標、解析度、自訂、建立、除錯、機率、品質、小提示、Enter鍵、底線、字元、啟用。 |
| 保留 Kept as-is | 兩地皆通的詞不改：坦克、裝甲、步兵、擲彈兵、摩托化、集團軍、方面軍、戰鬥群、補給網絡、存檔、視圖、撤銷、點擊、支持、統計數據、幀率、回放、炮。 |
| 一般敘事 Narrative | 「保存兵力／實力」維持「保存」；只有存檔意義才改「儲存」。 |
| 人名地名 Proper names | 大陸譯名若與台灣或香港其中一方相同即保留（多為香港用法）；兩地都不用時改用最通行者：斯大林→史達林（含史達林格勒、史達林諾）、丘吉爾→邱吉爾。 Keep the source name if it matches TW or HK usage; change only when it matches neither. |

### 已決定的取捨 / Decisions made

- **網絡 vs 網路**：遊戲內只有「補給網絡／後勤網絡」（非網際網路），保留 **網絡**（台灣用於非電腦網絡亦通）。若日後出現 internet 義，用「網路」。
- **裡 vs 裏**、**著 vs 着**、**啟 vs 啓**：採 s2tw（裡、著、啟）。
- **臺 vs 台**：維持 s2tw 輸出「臺」（舞臺、平臺），兩地皆可讀。
- **窗口**：「讓一切變大」窗口設置等兩處原文把 *Windows settings* 誤譯為窗口 → `Windows設定`；其餘 → 視窗。

## 待維護者決定 / Open decisions

以下兩地用法不同，目前**維持原文（大陸／香港）譯名**，未加規則。如要改，加一條 phrases 規則即可（並檢查複合詞，如「意軍」「意屬」）。
Currently kept as in source; flip by adding a phrase rule.

| 原文 Source (count) | 台灣 TW | 香港 HK | 現狀 Now |
|---|---|---|---|
| 意大利 (253) | 義大利 | 意大利 | 保留 意大利（另有 意軍、意屬 等縮寫） |
| 澳大利亞 (32) | 澳洲／澳大利亞 | 澳洲／澳大利亞 | 保留；可考慮全改「澳洲」 |
| 新西蘭 (14) | 紐西蘭 | 新西蘭 | 保留 |
| 艾森豪威爾 (1) / 艾森豪 (1) | 艾森豪 | 艾森豪威爾 | 兩者並存，未統一 |
| 埃塞俄比亞、索馬里、厄立特里亞、肯尼亞、尼日利亞、加納、吉布提、馬耳他 | 衣索比亞、索馬利亞、厄利垂亞、肯亞、奈及利亞、迦納、吉布地、馬爾他 | 同原文（肯雅除外） | 保留 |
| 赫魯曉夫等蘇德將領譯名（曼施坦因、古德里安、凱塞林…） | 多有不同譯法 | 多同原文 | 保留 |
| 坦克殲擊車 (8)／殲擊 | 驅逐戰車 | 坦克殲擊車 | 保留（軍事術語，暫不動） |
| 引號 “ ” ‘ ’ | 「 」『 』 | 「 」『 』 | **未轉換**；兩地慣用直角引號，建議在 build 以字元對照處理，而非 phrases |
| 炮 vs 砲 | 砲（軍事） | 炮 | 保留 炮 |
| 臺 vs 台 | 臺（正式）／台（常用） | 台 | 保留 臺 |
