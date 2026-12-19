---
name: potato-temporal-analysis
description: 估計時間中位數、支持度與變化頻率。適用於同機位動畫的反向分層、素材復用及補鏡。
---

# 時間變化統計

只選原始關鍵畫，不解碼逐格重複樣本。每張權重相同，holds 只管播放。support 亮處代表更常接近中位數，frequency 亮處代表較常被輸出為差分。動作慢或長期被擋時兩者都可能偏誤。不要當成物件分類結果。

依[分層規格與命令](../potato-film-orchestrator/DECOMPOSITION.md)執行。每鏡一個獨立目錄。只做素材處理，免逐格審看及重複生成，最終觀感交作者。
