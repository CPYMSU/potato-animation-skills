---
name: potato-task-graph
description: 從劇本與資產生成可派發任務。用於動畫長片、短片及既有 CG 潤色。
---

# 製片任務依賴

按事件 ID 建 shots，逐項列 plate 或 clip、layers 和 frames。執行 plan。將 missing 依 owner 分派，shots[].deps 是直接依賴。無依賴的缺件可並行，ready 可合成，blocked 等其所需資產，cached 跳過。音軌只阻擋總裝。禁止為復用動作另建繪圖任務。

**動畫製作預設 Production，優先於下文舊版審查步驟。** 依[並行製片](../potato-film-orchestrator/SKILL.md)執行。只對每份新場景原圖、整張動作圖集各看一次美術及劇本符合度。保留文字連戲檢查。免逐格、逐鏡試播、聽音、二次複審及逐項等人簽核。成片交作者完整觀看。下文重檢只供指定問題的 Diagnostic，試驗只在明確要求 Research 時做。
