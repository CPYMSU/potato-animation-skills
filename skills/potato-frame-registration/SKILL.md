---
name: potato-frame-registration
description: 將同機位關鍵畫對齊首張底板。適用於同機位動畫的反向分層、素材復用及補鏡。
---

# 多幀空間對齊

先按切點拆鏡，選穩定地標作 register 白區，避開人物、水面與風動物。已對齊填 radius=0。小抖動可用 2–4 像素搜尋。每張直接對首張，避免累積誤差。若 at_limit 持續為真或透視改變，停止套用固定鏡頭解法，改用原始 Layout 或另做對位。

依[分層規格與命令](../potato-film-orchestrator/DECOMPOSITION.md)執行。每鏡一個獨立目錄。只做素材處理，免逐格審看及重複生成，最終觀感交作者。
