---
name: potato-cel-animation
description: 複用靜態底圖，替換口型、眼瞼與完整動作。適用於動畫、遊戲 CG 和既有影片補鏡。
---

# 賽璐璐差分合成

同一固定機位已有多張壓平的完整原畫且需要圖層時，可按[反向分層](../potato-film-orchestrator/DECOMPOSITION.md)恢復候選底板與差分。保留不確定性標記。

保留完整核准母版。只在工作副本上清除要替換的原眼、嘴或道具，畫完整下方膚色、衣料與陰影。清潔底圖作 master。每個狀態都交完整輪廓的 RGBA 差分，或單色灰階覆蓋圖，四周透明。按 cels 從後往前疊合，前景遮擋可作末軌單張長停格。不得把矩形皮膚貼到未清底的原畫。
身體承重改變時畫完整姿勢，拒絕拆肢旋轉。多層都須來自同一 Layout。若無乾淨露底或合適差分，保留母版並註明待製，或使用專製短段。

使用[前製與合成規格](../potato-film-orchestrator/PREPRODUCTION.md)，沿用[製片流程](../potato-film-orchestrator/SKILL.md)。每張新原畫僅看一次，完整觀感交作者。
