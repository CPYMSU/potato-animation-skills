---
name: potato-production-dashboard
description: 讀取進度、缺件、卡點與人工審片狀態。用於動畫長片、短片及既有 CG 潤色。
---

# 製作進度表

開啟 index.html，重新整理取得快照。用 plan.json 統計完成、重用、等待、失敗與待看原圖數。按缺件 ID 反查受影響鏡頭。彙報最阻礙交付的缺件、負責人及輸出位置。awaiting_human_review 只代表可交人看。

**影片預設 [A+B 製作](../potato-film-orchestrator/SKILL.md)，優先於下文舊流程。** 每鏡一張完整母版，安全區域加環境微動。C 運鏡和 D 表演按需選用。先讀[失敗原因](../potato-film-orchestrator/FAILURES.md)。禁止預設 24 格整景、拆肢、分開生成再拼接。每張新原畫只看一次美術及劇本符合度。成片由作者觀看，免逐鏡、逐格、聽音與重複審查。只對指定問題診斷，另有要求才研究。
