---
name: potato-task-graph
description: 從劇本與資產生成可派發任務。用於動畫長片、短片及既有 CG 潤色。
---

# 製片任務依賴

按事件 ID 建 shots，逐項列 master 或 clip 與 frames，B 依賴 motion.mask，舊版才用 plate 和 layers。執行 plan。將 missing 依 owner 分派，shots[].deps 是直接依賴。無依賴的缺件可並行，ready 可合成，blocked 等其所需資產，cached 跳過。音軌只阻擋總裝。禁止為復用動作另建繪圖任務。

**影片預設 [A+B 製作](../potato-film-orchestrator/SKILL.md)，優先於下文舊流程。** 每鏡一張完整母版，安全區域加環境微動。C 運鏡和 D 表演按需選用。先讀[失敗原因](../potato-film-orchestrator/FAILURES.md)。禁止預設 24 格整景、拆肢、分開生成再拼接。每張新原畫只看一次美術及劇本符合度。成片由作者觀看，免逐鏡、逐格、聽音與重複審查。只對指定問題診斷，另有要求才研究。
