---
name: potato-cutscene
description: 規劃與驗收遊戲內過場、插畫膠卷和引擎演出，涵蓋跳過、重看、字幕、無障礙與存檔隔離。Use for in-engine cutscenes, storyboard timing and replay safety.
---

# 遊戲內過場

新動作或反覆返工前自動查[AI 動作生成實驗](../potato-generation-lab/SKILL.md)。先找跨主體成功與退件案例，同一母版小試整圖、短條或定姿編輯。只遷移方法，不沿用別的角色的驗收。

新製 2D 人物或動物動作，預設依[單圖完整姿勢](../potato-action-sheet/SKILL.md)處理。引擎用整姿序列與穩定樞軸，分開記錄播放節拍和世界位移。

涉及動畫製作或續作時，自動按[逐鏡與場景審查](../potato-storyboard/references/SHOT_REVIEW.md)核對每鏡及跨章切點。文字分鏡先查，預演後在正式製作前跑同版 `check_board.py --production`（帶分鏡及審查表）。未通過時保留舊素材，先修受影響段落。純諮詢與非動畫工作不觸發製作。

拆鏡前先按[編劇流程](../potato-screenwriter/SKILL.md)核對換場原因、人物知情與台詞目的。鎖稿時保留原文，分列疑點和候選。沿用事件與台詞 ID。

新作先交[可連讀的分鏡漫畫和機位圖](../potato-storyboard/SKILL.md)，再接有時間碼的預演。互動分支各自記下選項前後的在場人物、道具和玩家可知資訊。用[角色選聲](../potato-voice-direction/SKILL.md)對照分支情境。

交付實際進入、播放、跳過和重播的畫面。控制邏輯由助理驗證，鏡頭銜接、字幕和動作觀感由人按[人工審片](../potato-human-review/EXAMPLES.md)評看。

先寫一句過場結束時玩家能看懂的改變，以及恢復操作後可以做的事。純影片與預告使用[電影流程](../potato-film/SKILL.md)。設計請求只交付方案。

1. 依[形式與規則](references/FORMS.md)選插畫膠卷或引擎演出。出現角色時按[美術總監](../potato-art-director/SKILL.md)核對表演。遇到遮擋、接觸與眼口變化，使用[逐格檢查](../potato-cg-acting/SKILL.md)。
2. 做一張[分鏡表](references/STORYBOARD.md)，用動作、聲音和視線引導注意。短過場可先以 30–75 秒規劃。若包了數個事件，按玩家可恢復控制的地方拆段。參考[修橋演出](references/BRIDGE.md)。
3. 流程先結算進度再播放。過場只讀已確認的結果。第一次就能跳過，支援 Esc、手把與觸控。重看和中斷均不得重發獎勵或改寫演出前的資料。
4. 按[交付清單](references/DELIVERY.md)驗證字幕、無聲降級、橫直畫面與減少動態。出錯時恢復音訊與控制。
