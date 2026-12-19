---
name: potato-compute-scheduler
description: 限制 CPU、GPU 與服務並發。用於動畫長片、短片及既有 CG 潤色。
---

# 運算排程

先用 --jobs 2。每個合成工作持有底圖、圖集、畫布與編碼器，按可用記憶體調整，記憶體不足降至 1。單張 RTX 5090 同時只排一件重型插幀或超分，CPU 可同時處理其他素材。外部佇列由統籌另行限流。GPU 不可用時直接按 holds 出片。

**動畫製作預設 Production，優先於下文舊版審查步驟。** 依[並行製片](../potato-film-orchestrator/SKILL.md)執行。只對每份新場景原圖、整張動作圖集各看一次美術及劇本符合度。保留文字連戲檢查。免逐格、逐鏡試播、聽音、二次複審及逐項等人簽核。成片交作者完整觀看。下文重檢只供指定問題的 Diagnostic，試驗只在明確要求 Research 時做。
