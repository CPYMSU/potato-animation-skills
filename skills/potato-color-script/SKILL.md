---
name: potato-color-script
description: 管理日夜色票並以指定 RGB 合成單色差分。適用於動畫、遊戲 CG 和既有影片補鏡。
---

# 色彩指定

用 palettes 按情境定義 #RRGGBB，角色名與部位構成唯一色鍵，底色、主影、次影、高光分開。以 shot.palette 選版本。cel.swatch 只用於單通道灰階覆蓋圖。白色取指定色、灰色混合、黑色保留底圖。多色分多軌，已上色 RGBA 原樣使用。
同一光照版本沿用同一色票。照明改變時另立版本，記下事件。色碼控制適用於合成前的指定區域，運鏡、混色和有損壓縮都可能改變輸出值。

使用[前製與合成規格](../potato-film-orchestrator/PREPRODUCTION.md)，沿用[製片流程](../potato-film-orchestrator/SKILL.md)。每張新原畫僅看一次，完整觀感交作者。
