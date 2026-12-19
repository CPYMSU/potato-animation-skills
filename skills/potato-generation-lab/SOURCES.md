# 來源、修改與研究缺口

本版鎖定以下 Git 提交。版本連結可直接回查原文。整合的是本機工作流，沒有引入外部模型、金鑰、安裝腳本、引擎服務、範例角色或使用者原畫。更新時先比較新提交與下列版本，核對授權、NOTICE、輸入輸出及副作用，再決定是否採用。

## 直接改編

1. [karem505/character-animation-skill](https://github.com/karem505/character-animation-skill/blob/6fb1cdb1071c32d381ea0ee995014f9b0b6d96fd/SKILL.md)。原作把單圖多姿勢、以固定母版逐格編輯和已有素材轉換分開。從 [spritesheet_to_animation.py](https://github.com/karem505/character-animation-skill/blob/6fb1cdb1071c32d381ea0ee995014f9b0b6d96fd/scripts/spritesheet_to_animation.py) 擷取 bounds 的整數分界，從 [generate_spritesheet.py](https://github.com/karem505/character-animation-skill/blob/6fb1cdb1071c32d381ea0ee995014f9b0b6d96fd/scripts/generate_spritesheet.py) 改寫 build_prompt，增加明確相位、非循環結尾、透明安全區。沒有複製網路生成、金鑰與轉檔器。Copyright (c) 2026 Karem。[MIT 全文](licenses/Karem-MIT.md)。
2. [Clad3815/character-sprite-maker](https://github.com/Clad3815/character-sprite-maker/blob/0f5f2ae88bf5cd32d3a001e4121f2f773ae5f176/SKILL.md)。參考逐動作返工與成品驗證流程。從 [validate_atlas.py](https://github.com/Clad3815/character-sprite-maker/blob/0f5f2ae88bf5cd32d3a001e4121f2f773ae5f176/scripts/validate_atlas.py) 擷取 color_distance、iter_rgba_pixels、visible_chroma_key_leaks，移除原請求格式、命令入口與其餘檢查。改用本地每格編號和失敗任務位置。原專案 Clad3815/character-sprite-maker，[Apache License 2.0 全文](licenses/Clad3815-Apache-2.0.md)。[原授權檔](https://github.com/Clad3815/character-sprite-maker/blob/0f5f2ae88bf5cd32d3a001e4121f2f773ae5f176/LICENSE.txt)。

上述部分集中在 [upstream.py](scripts/upstream.py)，另行保留各自授權與修改標記。散布時一併攜帶本頁和 licenses 目錄。其餘原創程式沿用主倉庫 MIT。

## 方法參照，獨立實作

- [BOMBWCC/pixel-sprite-frames](https://github.com/BOMBWCC/pixel-sprite-frames/blob/bfaa91de22deb16446d3ac1b4d4273abd5889478/SKILL.md)。由動作分列和短條策略得到對照組。原作對單條設八格上限，本版將 2 至 8 格設成可調的短條試驗參數。此提交未在常用根目錄授權檔確認可重用條款，不複製程式、美術或提示詞。
- [fal-ai-community/skills](https://github.com/fal-ai-community/skills/blob/d002845b98ab6c19757cab9d73f5865407baa940/skills/fal-gamedev/SKILL.md)。參照四格、固定朝向、每格有明確動作的最小試驗。把此方法用在相位表。根目錄 MIT，未複製服務指令、程式與模型設定。
- [SummerEngine/summer](https://github.com/SummerEngine/summer/blob/1980257964b815c852d20bcb4c90b565ec19d988/plugins/claude/skills/sprite-sheet/SKILL.md)。參照單圖切格失敗後改走受控逐姿編輯，以及區分整圖與引擎播放的驗收方式。根目錄 MIT，未複製引擎介面、程式或原提示詞。

## 我們補的缺口

這五份材料對適用主體、格數、母版控制和完成條件各有不同。它們沒有提供能直接回答本專案問題的同一組 Astra 對照資料。單圖成功一次，不能推論對任何主體、解析度和幀數都更好。

- [lab.py](scripts/lab.py) 將同一母版、主體、動作、相位表與播放速度鎖成一個案例，支援三條路徑。非整除格線只補右側或底部透明像素，不任意縮放原畫。
- 將逐格色鍵殘留、[完整姿勢與腰胯](../potato-action-sheet/SKILL.md)、停留格、來源雜湊、人工回覆與局部返工接在一起。待審、退件、技術阻斷分開計數。
- 跨主體時沿用方法候選，重建該主體的失敗檢查。鳥翼、髖腿、四足接地、剛體、布料和特效各自重測。樣本只證明該次輸入和輸出，不做全域排名。
- 回歸測試使用合成色塊，僅驗資料與程式。沒有測量 Astra 美術成功率，沒有宣稱優於上述專案。
