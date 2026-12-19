---
name: potato-production-recovery
description: 恢復中斷任務，依時間碼定位。用於動畫長片、短片及既有 CG 潤色。
---

# 續作與局部返修

同一固定機位已有多張壓平的完整原畫且需要圖層時，可按[反向分層](../potato-film-orchestrator/DECOMPOSITION.md)恢復候選底板與差分。保留不確定性標記。

重跑同一 build。先保留已完成的分段，修 missing 或 errors。作者給時間碼時用 locate 查鏡頭與 deps，先辨認是否共享。僅改一處就複製新 ID 並只更換該引用。懷疑損壞時把該 key 的快取和對應成片移到備份後重建。禁止刪除母版。

**影片預設 [A+B 製作](../potato-film-orchestrator/SKILL.md)，優先於下文舊流程。** 每鏡一張完整母版，安全區域加環境微動。C 運鏡和 D 表演按需選用。先讀[失敗原因](../potato-film-orchestrator/FAILURES.md)。禁止預設 24 格整景、拆肢、分開生成再拼接。每張新原畫只看一次美術及劇本符合度。成片由作者觀看，免逐鏡、逐格、聽音與重複審查。只對指定問題診斷，另有要求才研究。
