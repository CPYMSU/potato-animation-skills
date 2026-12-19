---
name: potato-background-recovery
description: 排除前景後從可見樣本估計靜態底板。適用於同機位動畫的反向分層、素材復用及補鏡。
---

# 候選底板恢復

有乾淨同機位底圖就提供 clean。否則從可見樣本中挑最靠近中位數的實際顏色。候選值未必屬於背景。用 uncertain 只定位疑點，對長時間停留的人物先提供遮罩，再決定是否需要補畫。

依[分層規格與命令](../potato-film-orchestrator/DECOMPOSITION.md)執行。每鏡一個獨立目錄。只做素材處理，免逐格審看及重複生成，最終觀感交作者。
