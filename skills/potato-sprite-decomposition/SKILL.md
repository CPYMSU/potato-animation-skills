---
name: potato-sprite-decomposition
description: 從已合成原畫提取底板、殘差和可選物件軌。適用於同機位動畫的反向分層、素材復用及補鏡。
---

# 動畫反向分解

固定鏡頭已有至少三張同尺寸完整畫且缺少分層時啟用。先複用既有底板與律表。缺遮罩而必須按人或動物分軌時選[自動遮罩](../potato-film-orchestrator/MASKS.md)，否則只產出共用差分軌，有逐張遮罩時用 groups 分配演員、白鴿、陰影等軌道。每個像素只分給一軌。保存原畫，禁止把估計層當成原始工程。

依[分層規格與命令](../potato-film-orchestrator/DECOMPOSITION.md)執行。每鏡一個獨立目錄。只做素材處理，免逐格審看及重複生成，最終觀感交作者。
