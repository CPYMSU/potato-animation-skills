---
name: potato-shot-routing
description: 依劇情動詞與現有素材選擇 A+B、C 或 D。用於動畫電影、遊戲 CG 與舊片補鏡。
---

# 自動選擇鏡頭方案

同一固定機位已有多張壓平的完整原畫且需要圖層時，可按[反向分層](../potato-film-orchestrator/DECOMPOSITION.md)恢復候選底板與差分。保留不確定性標記。

影片開畫前遵循[共用前製規格](../potato-film-orchestrator/PREPRODUCTION.md)。同一構圖與設定版本下才可分工。口型、眨眼等局部表演可用清底母版與定位差分，按律表換畫。

複雜連續表演尚無合格片段時優先按[可靈網頁交接](../potato-film-orchestrator/KLING45.md)準備 D，已有核准片段直接復用。

在建立清單時按順序判斷，留下決策原因。
1. 已核准且不需改動的片段用 clip。只改聲音就沿用畫面。
2. 新鏡頭優先完整母版 A。可安全添加環境動態時加 B。無運動理由或無安全遮罩時保持 A。B 已要求但缺檔時標記 blocked，不得默默跳過。
3. 有揭示、聚焦或空間敘事才加 C。需要肢體改姿勢、發生接觸或改變遮擋才切出 D。含多個節拍的事件可串接 A+B、D、A+B+C。
4. 例：監獄開門先畫完整牢門與兩人，術式與鎖舌轉動用 D，再切至牢中幻影和門外真身，確保因果可讀。麥田告別以 A+B 為主，真正揮手時才加 D。
5. 將鏡頭 ID、原因、依賴、鎖定項和原畫負責人寫入清單與 note。編劇代理讀劇本做選擇，studio.py 依清單執行並輸出 routes，不自行理解自然語言。

遵循[製片流程](../potato-film-orchestrator/SKILL.md)與[失敗處置](../potato-film-orchestrator/FAILURES.md)。每張新母版僅看一次，成片由作者審看，不自動逐格驗收或聽音。
