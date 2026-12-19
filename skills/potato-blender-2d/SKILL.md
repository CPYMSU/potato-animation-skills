---
name: potato-blender-2d
description: 把估計底板和差分律表匯入可編輯 VSE 軌道。適用於同機位動畫的反向分層、素材復用及補鏡。
---

# Blender 二維圖層

輸入 decompose.py 原始輸出。底板在通道一，殘差在通道二，其餘按 groups 順序分軌。以影像條帶的長度保持原畫節奏，播放自第一格開始。整包保存素材與相對路徑。需要原生 Grease Pencil 筆觸時另行描繪，不將點陣圖自動向量化。

依[分層規格與命令](../potato-film-orchestrator/DECOMPOSITION.md)執行。每鏡一個獨立目錄。只做素材處理，免逐格審看及重複生成，最終觀感交作者。
