# 動漫導演參考

## 一個動作要寫到多細

以斷橋救援為例。上一鏡已經斬斷吊索，切回時讓繩頭還在回彈。這一鏡要讓觀眾看見救人付出的代價。

> 斷索抽回，兩支火矢一左一右追上橋頭的守衛和弓手。弓手只剩一支箭。他已經瞄準飛向自己的那支，聽到同伴的喊聲，突然轉身，一箭把守衛面前的火矢撞出橋外。另一支釘穿他的披風，把他扯倒。守衛回頭，第一次看清是誰救了他。

先瞄準飛向自己的火矢，再改向救人，觀眾才看得出弓手做了取捨。轉身用了幾步、布料如何展開、鏡頭何時貼近都可自由發揮。若試片只見火光，優先補足兩條箭路的空間關係。若清楚看見轉身卻看不出代價，補一張披風被釘住的落幅。每次只處理缺失的資訊。

## 按問題查閱

從實際的鏡頭問題選一項。下列名稱是 Kling MCP 的工作流程識別碼。需更新時才用 `skill_catalog` 查詢相應 id，依回傳的 files 讀取必要文件。網頁交接與本機工具均可離線使用。不要因查閱流程而啟動生成。

| 需要解決的問題 | 官方工作流程 | 借用的方法 |
|---|---|---|
| 短片導演 | `film-animated-short` | 決定整段要讓觀眾明白什麼，選擇原畫先行或連續長鏡。 |
| 刀劍編排 | `general-guofeng-action` | 借用握劍、接觸、借力與衣料慣性的安排，沿用當前角色與畫風。 |
| 分鏡與空間 | `film-short-drama-production` | 核對出入場、接觸點和前後鏡狀態。短動作讓模型自行完成過渡。 |
| 跨鏡人物 | `film-anime-series` | 保留臉型、衣裝、道具和劇情狀態，避免場外角色提前入鏡。 |
| 分鏡漫畫 | `general-comic-to-motion` | 從漫畫挑出能說清方向、接觸與結果的主畫面，刪去讀者註解。 |
| 成片拆解 | `film-shot-recreation` | 用自己的成片回查構圖與時間。標清哪些是原始命令、哪些是實際看到的動作。 |
| 4.5 多圖 | `kling-45-preview-multi-image-ref-video` | 僅供另選 MCP 路線時研究各圖區的分工。網頁首尾幀流程沿用單幅圖，必送中間動作圖時依送件核對另行分段或選相容模式。 |

[官方 4.0 參考圖指南](https://kling.ai/quickstart/kling-4-model-user-guide?lang=en) · [官方 MCP 輸入規格](https://github.com/klingai-dev/chatgpt-plugin/blob/main/plugins/Kling%20AI/skills/kling-ai/references/mcp-contract.md) · [本庫送件核對](../../potato-film-orchestrator/STORY_PREFLIGHT.md)

## 社群方法索引

- [戰鬥設計與動作分鏡](https://github.com/qualsenWeb/fight-video-create-skill/blob/main/SKILL.md#L164-L176)　打擊後對手的位移能否接到下一個動作。
- [Kling 提示詞生成器](https://github.com/maciejdzierzek/kling-ai-prompt-generator/blob/main/skills/kling-ai/SKILL.md#L157-L183)　為參考圖指定任務，再選擇要寫明的節奏。
- [動畫打擊格](https://github.com/ChromaBlend/higgsfield-seedance-skills/blob/main/skills/08-anime-action/SKILL.md#L68-L100)　這份針對 Seedance。只借用打擊格和速度線的表現方式。
- [分鏡板轉影片](https://github.com/CY-CHENYUE/storyboard-video-prompt-cy/blob/main/SKILL.md#L29-L35)　區分給導演看的註解版和給影片模型的乾淨畫面。

只引用方法與出處。外部範例的畫風、鏡數、模型參數與付款流程均不自動沿用。
