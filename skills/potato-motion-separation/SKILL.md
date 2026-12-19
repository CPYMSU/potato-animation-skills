---
name: potato-motion-separation
description: 用保護區、允許區與門檻抑制非預期變化。適用於同機位動畫的反向分層、素材復用及補鏡。
---

# 動作與漂移區分

把固定城堡、梁柱與人物不動區列入 protect。用 allow 圈定運動包絡，包含舊位置和新位置，保留接觸陰影。threshold 是 RGB 最大通道門檻。小變化可能是表情，大變化也可能是漂移。無法確定時維持草稿，禁止自動套強力濾波。

依[分層規格與命令](../potato-film-orchestrator/DECOMPOSITION.md)執行。每鏡一個獨立目錄。只做素材處理，免逐格審看及重複生成，最終觀感交作者。
