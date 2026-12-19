---
name: potato-exposure-sheet
description: 按格排定原畫、停格、拍二拍三和聲畫落點。適用於動畫、遊戲 CG 和既有影片補鏡。
---

# 律表

每軌 exposures 按時間先後書寫。hold 是正整數，拍一填 1，拍二填 2，拍三填 3，靜止可持續任意格。各軌獨立編排且總格數等於鏡頭 frames。asset 為 null 表示該軌暫時透明。不要讓清底後的眼睛無故消失。
依對白時間戳、閉口、重音、呼吸和接觸決定切點。保留起勢與結果。不同口型與眨眼不必同步。用 plan.json 的 registered.tracks 查詢累積終點，不自動聽音或抽格。

使用[前製與合成規格](../potato-film-orchestrator/PREPRODUCTION.md)，沿用[製片流程](../potato-film-orchestrator/SKILL.md)。每張新原畫僅看一次，完整觀感交作者。
