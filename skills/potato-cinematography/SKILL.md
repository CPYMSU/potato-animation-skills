---
name: potato-cinematography
description: 選擇固定鏡頭、推拉和平移，避免無目的運鏡。用於動畫電影、遊戲 CG 與舊片補鏡。
---

# 電影攝影

既有影片用[後期虛擬攝影機](../potato-film-orchestrator/VIRTUAL_CAMERA.md)，下文 from/to 僅供靜態母版。交代環境時可保持固定機位。

先說明觀眾應看見什麼。告別可固定鏡頭，揭示城池可由小視窗拉回全景，人物做決定時可推近。若無新資訊，省略 camera。
from 和 to 為母版上的 [左,上,寬,高]，必須全程位於母版內且符合輸出畫幅。合成完 B 後整體移動，首尾緩動。縮小取景會降低可見細節。需要繞拍、改透視或揭露未畫區域時，另畫新機位。禁止由單張圖臆造背面。

遵循[製片流程](../potato-film-orchestrator/SKILL.md)與[失敗處置](../potato-film-orchestrator/FAILURES.md)。每張新母版僅看一次，成片由作者審看，不自動逐格驗收或聽音。
