---
name: potato-film
description: 規劃與製作 2D 動畫短片、預告及離線 CG。Use for storyboards, animatics, shot direction, animation production, compositing, audio and delivery review.
---

# 2D 動畫電影製作

新動作或反覆返工前自動查[AI 動作生成實驗](../potato-generation-lab/SKILL.md)。先找跨主體成功與退件案例，同一母版小試整圖、短條或定姿編輯。只遷移方法，不沿用別的角色的驗收。

新製 2D 人物或動物動作，預設依[單圖完整姿勢](../potato-action-sheet/SKILL.md)處理。同一動作由一人整張繪製。按[分工表](references/ROLES.md)交接。

涉及動畫製作或續作時，自動按[逐鏡與場景審查](../potato-storyboard/references/SHOT_REVIEW.md)核對每鏡及跨章切點。文字分鏡先查，預演後在正式製作前跑同版 `check_board.py --production`（帶分鏡及審查表）。未通過時保留舊素材，先修受影響段落。純諮詢與非動畫工作不觸發製作。

拆鏡前先按[編劇流程](../potato-screenwriter/SKILL.md)核對換場原因、人物知情與台詞目的。鎖稿時保留原文，分列疑點和候選。沿用事件與台詞 ID。

新作先從[原文拆鏡](../potato-storyboard/SKILL.md)開始。先交可連讀的[分鏡漫畫](../potato-storyboard/references/COMIC.md)和獨立機位圖，依[角色與場景選聲](../potato-voice-direction/SKILL.md)附逐句表演提示。再配聲試演，核對支撐、視線與反應，之後才精畫、合成與插幀。

依分鏡漫畫和機位圖，用[離線導演稿](../potato-kling-direction/SKILL.md)逐鏡寫動作、聲音和落幅。只需 Kling 文字稿或首幀續動稿時，交稿即止。

生成動畫素材前先按[分層合成規格](../potato-ai-layered-scene/SKILL.md)鎖定每鏡底圖。動態物件各有獨立的透明層與核准遮罩，逐格沿用同一底圖。

按[人工審片](../potato-human-review/SKILL.md)分工。人逐格看並決定表演和成片是否成立。助理準備原速片、逐格頁和同格對照，照原話排查與回修。未收到本人明確回覆，報告只列技術結果與待人看的版本。

先確認觀眾應從這一場看懂什麼，記下劇本版號、長度、交付媒介與授權範圍。只要求方案時，在對話中交付分鏡或工作清單。這套工具以每秒 24 格為基準，成片從 0 起算，單鏡工作格從 1 起算。

## 先做一段看得出難度的試片

挑一個能暴露問題的表演。若手從臉前越過，再把道具放下，先看遮擋前、接觸中和鬆手後的三張。定下視線、節奏及聲音落點後，再補動作。長片可參考[三十秒試片](references/TEST_SHOT.md)。依專案要求決定何時擴展，記錄哪些項目尚待審看。

1. 對照[能力盤點](references/CAPABILITY.md)整理可用原畫、空景、聲帶與缺件。保留修改前的版本。除非另有授權，素材、聲音與個人工作記錄留在本機。
2. 用[鏡頭表](references/SHOTS.md)選擇插畫、引擎或表演鏡頭。先定[場景構圖](../potato-scene-director/SKILL.md)和[角色造型](../potato-character-model-sheet/SKILL.md)，再以[預演](../potato-animation-previs/SKILL.md)驗證節奏。需要遊戲內觸發、跳過或重看時讀[過場](../potato-cutscene/SKILL.md)。
3. 依[人物表演](../potato-cg-acting/SKILL.md)和[拆件動畫](references/PUPPET.md)選擇換畫或分層。按[底圖與接觸檢查](../potato-cg-acting/PLATE_LOCK.md)鎖定乾淨底圖。比對齊全的工作格後才加入相機、雨霧、粒子及調色。若選用[插幀](../potato-gpu-animation/SKILL.md)，同時提供原畫停格版。
4. 先做[連續性檢查](../potato-animation-continuity/SKILL.md)，再檢視合成結果與最終解碼畫面。修改原畫或聲軌時按[快取規則](../potato-render-cache/SKILL.md)定位受影響的格。核對[美術](../potato-art-director/SKILL.md)、[聲音](references/AUDIO.md)、[輸出](references/RENDER.md)與[驗收](references/ACCEPTANCE.md)。
5. 按[製作流程](references/PIPELINE.md)存檔交接。長任務可用[分工表](references/ROLES.md)和[本機帳本](../potato-persistent/SKILL.md)保存版本與證據。

## 重現與審看

- 畫面由鏡號、格號、素材、固定種子和參數決定。重算同一格時先驗證無損工作圖。影片解碼後另查色域、時間碼與聲音同步。
- 執行引擎鏡頭時，以隔離的演出資料播放，關閉存檔、網路、輸入、交易和獎勵。工具、權重和渲染快取留在製作環境。
- 只使用原創或有授權的素材。記錄真實繪製來源，缺件標為待補。工具通過、目視通過和作者確認分開記錄。
