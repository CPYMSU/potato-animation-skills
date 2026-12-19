---
name: potato-animation-previs
description: CG animatic, pose-to-pose blocking, timing sheets and contact planning. 用於動態分鏡、動作預演與保護格設計。
---

# 精畫前先看節奏

新動作或反覆返工前自動查[AI 動作生成實驗](../potato-generation-lab/SKILL.md)。先找跨主體成功與退件案例，同一母版小試整圖、短條或定姿編輯。只遷移方法，不沿用別的角色的驗收。

新製 2D 人物或動物動作，預設依[單圖完整姿勢](../potato-action-sheet/SKILL.md)處理。先排每格完整姿勢與實際停留格，再測循環接縫和支撐腳。

涉及動畫製作或續作時，自動按[逐鏡與場景審查](../potato-storyboard/references/SHOT_REVIEW.md)核對每鏡及跨章切點。文字分鏡先查，預演後在正式製作前跑同版 `check_board.py --production`（帶分鏡及審查表）。未通過時保留舊素材，先修受影響段落。純諮詢與非動畫工作不觸發製作。

先排[分鏡漫畫](../potato-storyboard/references/COMIC.md)，把每個事件 ID 連到動態分鏡格段。使用[逐句聲音提示](../potato-voice-direction/SKILL.md)和現有聲帶試時間。步行另用固定機位試[腳掌承重](../potato-cg-acting/WALK.md)，再加入跟拍。

沿用[導演稿](../potato-kling-direction/SKILL.md)的鏡號與動作節拍。先看起幅能否直接進入第一拍，再將保護區和聲音落格對到同版時間表。預演改動後同步更新文字稿。

預演先交正常速度的片段，讓人判斷視線、停頓、切點和情緒，再按[人工審片](../potato-human-review/SKILL.md)提供逐格版本。預演獲肯定的範圍不延伸到新繪的動作。

參照[角色設定](../potato-character-model-sheet/SKILL.md)及[人物表演](../potato-cg-acting/SKILL.md)。方案唯讀。製作時以已核准草圖或 原畫團隊提供的低成本姿勢預演，保留舊版。

1. 每鏡記「鏡號、設定版號、首尾格、動作目的、運鏡、聲音落點、主體尺度」。24 fps，每鏡從 1 開始，第 f 格時間為 (f−1)/24 秒。剪接處拆鏡。
2. 先畫起勢、預備、主動作、延續、收勢。逐姿勢註明重心、手腳路徑、持物手、前後順序、露出區、接觸點與固定區。先驗最難的三張。手移開時關閉手層，下巴和軀幹須完整。
3. 用[時間表範例](../potato-gpu-animation/example.json)填入實際格號與 PNG。每段預設 hold，最後一格 end。觸水、抓放、領片交疊、眼皮切換和重心急轉設 protected，範圍含端點。每次動作換畫均提供獨立原畫。只有預計允許插幀的位置才寫 mid。
4. 依[本機手冊](../potato-gpu-animation/WINDOWS.md)用 --baseline 生成預演序列，編成預覽，疊加暫用音訊對時。先原速靜音看能否讀懂動作，再聽聲音看停頓、重量與切點。逐格確認接觸前、中、後。若節奏錯誤先改時間表，若姿勢不清才補草圖。
5. 鎖定時間表、草圖版本、聲音落點、審看結果後交 原畫團隊精畫。更換草圖為精畫後重新產生同一時間表的基準版。禁止用插幀救錯誤的接觸或節奏。

紙船半秒示例沿用 12 格範例，1、3、5 格下降，6 觸水、7 鬆指、8 離手、9 確認間隙，10、12 撤手。若到第 10 格仍有遮擋切換，就取消第 11 格插幀並補畫。示例不代表現有影片已通過。
