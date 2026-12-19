---
name: potato-compute-scheduler
description: 限制 CPU、GPU 與服務並發。用於動畫長片、短片及既有 CG 潤色。
---

# 運算排程

先用 --jobs 2。每個合成工作持有底圖、圖集、畫布與編碼器，按可用記憶體調整，記憶體不足降至 1。單張 RTX 5090 同時只排一件重型插幀或超分，CPU 可同時處理其他素材。外部佇列由統籌另行限流。GPU 不可用時直接按 holds 出片。

**影片預設 [A+B 製作](../potato-film-orchestrator/SKILL.md)，優先於下文舊流程。** 每鏡一張完整母版，安全區域加環境微動。C 運鏡和 D 表演按需選用。先讀[失敗原因](../potato-film-orchestrator/FAILURES.md)。禁止預設 24 格整景、拆肢、分開生成再拼接。每張新原畫只看一次美術及劇本符合度。成片由作者觀看，免逐鏡、逐格、聽音與重複審查。只對指定問題診斷，另有要求才研究。
