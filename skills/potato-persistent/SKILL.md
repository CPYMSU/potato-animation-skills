---
name: potato-persistent
description: 追蹤多鏡頭動畫製作和交接的任務、依賴、費用及驗收檔案。Use for resuming an animation pipeline or checking local shot evidence across revisions.
---

# 動畫製作統籌

新動作或反覆返工前自動查[AI 動作生成實驗](../potato-generation-lab/SKILL.md)。先找跨主體成功與退件案例，同一母版小試整圖、短條或定姿編輯。只遷移方法，不沿用別的角色的驗收。

新製 2D 人物或動物動作，預設依[單圖完整姿勢](../potato-action-sheet/SKILL.md)處理。採用[可驗證任務範例](../potato-action-sheet/team.json)，同一圖集只派一位原畫負責人。切格、動作複核和合成按依賴接手。

涉及動畫製作或續作時，自動按[逐鏡與場景審查](../potato-storyboard/references/SHOT_REVIEW.md)核對每鏡及跨章切點。文字分鏡先查，預演後在正式製作前跑同版 `check_board.py --production`（帶分鏡及審查表）。未通過時保留舊素材，先修受影響段落。純諮詢與非動畫工作不觸發製作。

新動畫先安排[分鏡漫畫與機位圖](../potato-storyboard/SKILL.md)和[逐句聲音設計](../potato-voice-direction/SKILL.md)。製作清單分列連讀、動態分鏡、步態試演、正式演出與成片。跨鏡重用的動作逐處檢查[插幀時間表](../potato-gpu-animation/REEL.md)。

動畫及視聽工作依[人工審片](../potato-human-review/SKILL.md)分派。逐格目視與觀感決定留給人，代理負責材料、定位、技術驗證及返工。帳本的技術完成不會改變人工狀態。換版、續作時保留舊版原話，另列新版本待複看區段。

這是供動畫使用的本機帳本。先確認本次目標、工作區、現有素材、版本、限制與交付邊界。原先的範例、帳本或其他專案的設定均不代表新授權。

| 層級 | 邊界 |
|---|---|
| Design | 提供方案。可唯讀檢查契約，不初始化帳本或付費生成 |
| Development | 製作與驗證指定的本機成果 |
| Integration | 在指定位置整合測過的版本，回讀提交 |
| Release | 僅將明確授權的檔案發布到指定平台，另查公開端 |

## 把鏡頭變成可續作的工作

1. 依[分工表](../potato-film/references/ROLES.md)為每項工作寫可目視的驗收條件、上游、權重、獨立寫入路徑和負責人。不同版本使用不同目錄。先挑一段會顯露接觸、遮擋或色偏的片段驗證流程。
2. 用[命令手冊](references/ledger.md)檢查[零預算範例](references/example.json)。只有在授權製作時才初始化。單一主控負責更新帳本，一張 GPU 先用一個佇列。工具本身只記錄狀態和雜湊。
3. 恢復時先看狀態、歷史、上游輸入及在途費用。確認工作是否仍在進行。證據過期時只重開受影響項與下游，保留其他成果。
4. 收件先核對輸入與實際成果，按[審查卡](references/review-card.md)記錄觀察。檔案雜湊不能判斷美術品質。修正後重跑相同場景，保留舊版及退件理由。
5. 報告已確認成果、索引、發現、權重、支出、待審格與未測裝置。帳本和個人證據留在工作區。只有本次明確要求公開的檔案才能進入發布內容。
