---
name: potato-production-recovery
description: 恢復中斷任務，依時間碼定位。用於動畫長片、短片及既有 CG 潤色。
---

# 續作與局部返修

重跑同一 build。先保留已完成的分段，修 missing 或 errors。作者給時間碼時用 locate 查鏡頭與 deps，先辨認是否共享。僅改一處就複製新 ID 並只更換該引用。懷疑損壞時把該 key 的快取和對應成片移到備份後重建。禁止刪除母版。

**影片優先依[整景連續圖集](../potato-scene-sheet/SKILL.md)製作。** 按鏡頭分工，同鏡所有角色、動物和環境一次共同生成。下文分層與單角色流程限既有素材、遊戲精靈或明確指定。**動畫製作預設 Production，優先於下文舊版審查步驟。** 依[並行製片](../potato-film-orchestrator/SKILL.md)執行。只對每張新整景圖集各看一次美術及劇本符合度。保留文字連戲檢查。免逐格、逐鏡試播、聽音、二次複審及逐項等人簽核。成片交作者完整觀看。下文重檢只供指定問題的 Diagnostic，試驗只在明確要求 Research 時做。
