# Potato Animation Skills

[五份資料分開製作](skills/potato-film-orchestrator/FIVE_FILES.md) · [單鏡提示詞示例](skills/potato-film-orchestrator/05-kling/wheatfield_01.json)。缺少本鏡獨立提示時，不拼接分鏡或設定代替。

已有影片可用[後期虛擬攝影機](skills/potato-film-orchestrator/VIRTUAL_CAMERA.md)調整推拉、跟拍、停格、變速與命中震動。提供 RTX CUDA、NVENC 與 CPU 路徑。

[選定全片畫風](skills/potato-film-orchestrator/LOOK.md) → [設計張力與打擊感](skills/potato-film-orchestrator/IMPACT.md) → 以簡短動作描述交接。

[分鏡與送件核對](skills/potato-film-orchestrator/STORY_PREFLIGHT.md)先檢查每拍的意義、實際送圖及跨段接點。未通過只出草稿。

## Kling 4.5 Preview 網頁交接

[操作與回接](skills/potato-film-orchestrator/KLING45.md) · [麥田告別 10 秒範例](skills/potato-film-orchestrator/kling45.json)。精簡版已內建，保留手繪首幀，輸出提示詞和設定，下載片段可接回既有時間軸。全程無 API。

## 建議只安裝一個入口

~~~sh
python tools/install.py ../my-film/.agents/skills --minimal
~~~

使用 $potato-film-orchestrator。66 個模組是備選庫。預設沿用核准畫面，缺什麼才啟用對應流程。只在需要人物或動物分軌且沒有遮罩時讀[自動遮罩](skills/potato-film-orchestrator/MASKS.md)。工具不會自行輪流試模型。已安裝完整版的專案不必重裝整套，按同樣規則選用。安裝器不覆寫舊版本。


**66 個給 Codex 的 2D 動畫製作 Skill**，搭配可獨立執行的 Python 工具與離線逐格審片頁。涵蓋角色設定、動態分鏡、表演、底圖驗證、選擇性插幀、合成、聲音和交付。

[下載正式版](https://github.com/CPYMSU/potato-animation-skills/releases/latest) · [English quick start](README.en.md) · [製作總覽](skills/potato-film/SKILL.md) · [背景檢查原理](skills/potato-cg-acting/PLATE_LOCK.md) · [MIT](LICENSE)

## 固定鏡頭反向分層

[從原畫恢復候選底板與差分](skills/potato-film-orchestrator/DECOMPOSITION.md)。需 NumPy 與 Pillow。自動輸出律表與變化圖。提供遮罩可分物件軌，選用 Blender VSE 編輯。只處理指定鏡頭，無需逐幀審片。

## 共用構圖與差分表演

[八項前製與合成能力](skills/potato-film-orchestrator/PREPRODUCTION.md)讓原畫、灰模與差分使用同一份空間和時間資料。從[兩秒對白清單](skills/potato-film-orchestrator/dialogue.json)開始，沒有素材也可先匯出 SVG 和 Blender 灰模。舊清單可原樣續作。

## A+B

[完整母版與環境微動](skills/potato-film-orchestrator/SKILL.md)是預設流程，攝影和表演按劇情添加。先讀[失敗案例](skills/potato-film-orchestrator/FAILURES.md)與[新版範例](skills/potato-film-orchestrator/example.json)。保留舊專案，24 格整景只供選用。

## 新作與舊片潤色

使用 [$potato-film-orchestrator](skills/potato-film-orchestrator/SKILL.md)。新增 12 個分工模組，提供可執行的離線多線程合成、缺件分派清單、續作與版本化輸出。請從 [main 下載](https://github.com/CPYMSU/potato-animation-skills/archive/refs/heads/main.zip)。

預設只看每張新母版一次。成片交作者觀看。以下逐格檢視、試播與實驗為按需選項。

## 先找可遷移的方法

[AI 動作生成實驗](skills/potato-generation-lab/SKILL.md)把已審的飛鳥、人物、四足動物、物件、布料與特效案例列為候選。用同一母版與相位表對照單圖、短條、母版編輯。跨類別重新驗收。[研究來源、差異和授權](skills/potato-generation-lab/SOURCES.md)列出五個固定版本。第三方程式片段按各自授權散布。

## 遊戲精靈與既有分層專案

需要拆層時用[完整動作圖集](skills/potato-action-sheet/SKILL.md)。讓同一位原畫負責人一次畫整套姿勢，再切格試播。走路先試 4 × 3，如需診斷可逐格檢查身腿與腳底，飛行檢查翼根。參照[分工表](skills/potato-film/references/ROLES.md)與[本機任務](skills/potato-action-sheet/team.json)。工作規則隨各模組安裝，不覆蓋專案 AGENTS.md。舊版請試裝到新目錄再整合。

## 編劇與改稿

製作前只核對文字分鏡的因果、空間與轉場。

使用[編劇入口](skills/potato-screenwriter/SKILL.md)。可以直接給口述或劇本，例如「請用 $potato-screenwriter 找出觀眾不知道為何換場的地方，保留懸念，給最小改稿」。[離線檢查範例](skills/potato-screenwriter/CHECK.md)沿用末班船分鏡。分開核對章節選單和劇中揭露的時間，避免標題早說出答案。舊安裝請先試裝到新目錄，再比較本機修改。

## 把故事排成分鏡漫畫

先用[分鏡導演](skills/potato-film-orchestrator/DIRECTION.md)選擇觀眾視角、揭曉順序和切點。含一場三鏡六格的無對白示例。最小安裝也可用。

先看[連讀頁](skills/potato-storyboard/references/COMIC.md)，再打開機位與配音工作頁。下列範例只有文字格稿和機位圖。加入本機圖片後可用 `--require-images` 檢查缺圖。配聲試演後，再查[腳底支撐](skills/potato-cg-acting/WALK.md)、[臉部合成](skills/potato-cg-acting/FACE.md)和[多鏡插幀位置](skills/potato-gpu-animation/REEL.md)。

~~~sh
python skills/potato-storyboard/scripts/check_board.py skills/potato-storyboard/example.json --comic ferry.html
python skills/potato-storyboard/scripts/check_board.py skills/potato-storyboard/example.json --html camera.html
~~~

## 把分鏡落到每一格

用[離線導演稿](skills/potato-kling-direction/SKILL.md)把動作和聲音寫到同一個鏡號。下例對照半秒的紙船動作與插幀時間表。第 6 格碰水，第 6–9 格禁止插幀。指令只輸出文字，不會連線到 Kling。

~~~sh
python skills/potato-kling-direction/scripts/direction.py skills/potato-kling-direction/example.json --timeline skills/potato-gpu-animation/example.json
~~~

生成素材前依[分層合成規格](skills/potato-ai-layered-scene/SKILL.md)區分固定底圖與活動物件。固定鏡頭可用本機合成器按核准清單依序疊圖，檢查每層的透明度與遮罩。手移開後，再用下面的底圖檢查確認原處顏色。

## 先試一次背景檢查

角色的手移開後，原處的藍色突然變淺。若兩個剪輯版本沿用同一組偏色原畫，兩版互相比對可能得到零差異。這套流程把**每格**都對回獨立保存的乾淨底圖，並能鎖住動作區內暫時不能變的細節。

用 Python 3.10 以上版本，在解壓或複製後的倉庫根目錄執行。建議使用獨立虛擬環境。只有閱讀或安裝 Skill 時可省略套件安裝。

~~~sh
python -m pip install -r requirements.txt
python tools/demo.py demo-out
~~~

測試資料為 12 格、24 fps 的合成色塊，無須 GPU、帳號、付費服務或遊戲檔案。重跑時另選一個新目錄。

| 打開檔案 | 可驗證的結果 |
|---|---|
| `demo-out/review/index.html` | 用「下一處警示」跳到第 7、9 格，對照原圖與差異。兩個刻意引入的偏差都只有一個色階 |
| `demo-out/blocked.json` | 第 7 格在動作區外改動一個藍色像素，第 9 格在方塊碰到燈以前改動燈色。第 10 格接觸後才允許亮燈 |
| `demo-out/clean-review/index.html` | 看乾淨版本的 12 格。沒有數值警示，仍保留目視項 |
| `demo-out/shot.json` 與 `demo-out/plate-lock.json` | 查看可執行時間表、遮罩、取樣及雜湊如何連接 |

審片頁直接在瀏覽器本機打開。保留輸出目錄的相對結構。方向鍵逐格查看，空白鍵播放或暫停。零差異要求適用於運鏡、光效與有損壓縮之前的固定區。最終影片另查解碼色彩、運動和聲畫同步。

## 人看成片，助理負責找原因和修正

[人工審片](skills/potato-human-review/SKILL.md)把「數值檢查」「本人看過」「本人認可」分開。人在畫面上點一下，寫「這裡突然變亮」。也可以直接在對話裡說。助理負責定位、排查、修改和送回同格複看。

- 按 `M` 只記格號。可寫多段，例如 `4–6、9–10`。方向鍵檢查前後格，正在輸入時保留文字編輯功能。
- 審片筆記只留在本機。按「複製給助理」後貼回對話，或匯出 JSON 備份。重新匯入限同版。片段的自動播放和警示數都不會改變本人看過的紀錄。
- 開啟 `demo-out/clean-review/index.html#frame=7&check=&zoom=2`，按「看修前」比較同一格的兩個版本。詳見[審片交接](skills/potato-human-review/HANDOFF.md)。

## 安裝到動畫專案

把 `../my-short` 改成目標專案路徑。兩條指令先檢查目的地，再複製 66 個相鄰的 Skill 目錄。若有同名目錄，安裝程式會在複製前停止。原專案已有同名 Skill 時，請用獨立專案試用這一版。

~~~sh
python tools/install.py ../my-short/.agents/skills --dry-run
python tools/install.py ../my-short/.agents/skills
~~~

在目標專案開啟新的 Codex 工作階段，試試以下請求。

> 使用 $potato-film，把我的劇本排成 30 秒的分鏡。請列出接觸和遮擋哪幾格需要補畫，先不生成新素材。

> 使用 $potato-cg-acting，根據我提供的底圖、工作格和動作遮罩，找出手移開後的背景色偏，產生離線審片頁。

說明中的 `skills/` 路徑從本倉庫根目錄起算。安裝到專案後替換成 `.agents/skills/`。`tools/` 以及範例命令留在下載目錄。`potato-gpu-animation` 會載入旁邊的 `potato-cg-acting`，請保持相鄰。使用指令列工具時只讀取可信來源的本機計畫、檔案和程式。

## 十三個核心 Skill

| Skill | 適用工作 |
|---|---|
| [potato-film](skills/potato-film/SKILL.md) | 從劇本到交付，含[三十秒鏡頭表](skills/potato-film/references/TEST_SHOT.md) |
| [potato-screenwriter](skills/potato-screenwriter/SKILL.md) | 動畫與遊戲編劇 |
| [potato-story-causality](skills/potato-story-causality/SKILL.md) | 場景因果與轉場 |
| [potato-character-arc](skills/potato-character-arc/SKILL.md) | 角色選擇與轉變 |
| [potato-dialogue](skills/potato-dialogue/SKILL.md) | 角色台詞與潛台詞 |
| [potato-dramatic-tension](skills/potato-dramatic-tension/SKILL.md) | 戲劇張力與節奏 |
| [potato-story-continuity](skills/potato-story-continuity/SKILL.md) | 敘事狀態與知情順序 |
| [potato-foreshadowing](skills/potato-foreshadowing/SKILL.md) | 伏筆與揭密 |
| [potato-script-doctor](skills/potato-script-doctor/SKILL.md) | 劇本診斷與複審 |
| [potato-storyboard](skills/potato-storyboard/SKILL.md) | 原文、分鏡漫畫、機位、動作與跨場核對 |
| [potato-kling-direction](skills/potato-kling-direction/SKILL.md) | 離線導演稿、首幀續動、動作與聲音落格 |
| [potato-voice-direction](skills/potato-voice-direction/SKILL.md) | 角色選聲、逐句演出提示、空間及語種 |
| [potato-human-review](skills/potato-human-review/SKILL.md) | 逐格人工目視、點選位置、原話傳回、修後同格複看和[其他感官工作](skills/potato-human-review/EXAMPLES.md) |
| [potato-character-model-sheet](skills/potato-character-model-sheet/SKILL.md) | 造型、表情、比例、道具與跨鏡參照 |
| [potato-animation-previs](skills/potato-animation-previs/SKILL.md) | 動態分鏡、姿勢節奏與接觸保護格 |
| [potato-generation-lab](skills/potato-generation-lab/SKILL.md) | AI 動作生成對照、方法遷移與退件追蹤 |
| [potato-action-sheet](skills/potato-action-sheet/SKILL.md) | 完整角色動作圖集、透明切格、腰胯檢查與試播 |
| [potato-cg-acting](skills/potato-cg-acting/SKILL.md) | 眨眼、抓放、遮擋、底圖鎖定和審片頁 |
| [potato-ai-layered-scene](skills/potato-ai-layered-scene/SKILL.md) | 固定底圖、獨立遮罩、前後遮擋與可重算合成 |
| [potato-gpu-animation](skills/potato-gpu-animation/SKILL.md) | 原畫停格基準、RIFE 中點、前景合成與獨立讀回 |
| [potato-animation-continuity](skills/potato-animation-continuity/SKILL.md) | 比較固定區、單格閃爍與跨鏡漂移 |
| [potato-render-cache](skills/potato-render-cache/SKILL.md) | 根據相依內容和雜湊做局部重算 |
| [potato-cutscene](skills/potato-cutscene/SKILL.md) | 遊戲過場、跳過、重看、低動態與存檔隔離 |

## 六個製作配套 Skill

| Skill | 適用工作 |
|---|---|
| [potato-art-director](skills/potato-art-director/SKILL.md) | 精靈、動作可讀性、服飾、色彩與特效 |
| [potato-scene-director](skills/potato-scene-director/SKILL.md) | 完整場景構圖、鏡位與分層 |
| [potato-interactive-scene](skills/potato-interactive-scene/SKILL.md) | 深度線、停靠點、物件接觸和局部動畫 |
| [potato-scene-quality-audit](skills/potato-scene-quality-audit/SKILL.md) | 實際場景和目視審查 |
| [potato-audio-production](skills/potato-audio-production/SKILL.md) | 配音編目、聲音落點、字幕與混音 |
| [potato-persistent](skills/potato-persistent/SKILL.md) | 任務依賴、斷點續作、證據與費用帳本 |

## 選用診斷流程

1. 先按[時間表範例](skills/potato-gpu-animation/example.json)準備 24 fps 的單鏡資料、原畫和連號停格樣本。單鏡格號從 1 開始。切鏡、眨眼、握住、放開與遮擋轉換保留原畫。
2. 依[背景與細節鎖定](skills/potato-cg-acting/PLATE_LOCK.md)準備乾淨底圖與逐格核准遮罩。用 `plate_guard.py` 驗證，通過後把 `plate_guard` 綁定加入時間表。禁止從畫面差異反推允許改變的範圍。
3. 先做無插幀基準，再按[Windows 手冊](skills/potato-gpu-animation/WINDOWS.md)為合適的格段選用本機 RIFE。GPU 推理、FFmpeg 編碼、繪圖與配音服務各自可選。這個倉庫不會下載模型或送出付費請求。
4. 用[逐格工具](skills/potato-cg-acting/SKILL.md)查看工作格，再看加上環境與聲音的解碼成片。驗證結果 `BACKGROUND_STABLE` 僅涵蓋受檢範圍。`REVIEW_REQUIRED` 表示仍需目視。

## 驗證整套工具

~~~sh
python tools/verify.py
~~~

此指令在臨時目錄試裝、檢查內部連結、執行測試並重跑色偏範例。預設略過瀏覽器測試。可另備 Node.js、Playwright、相符的瀏覽器及指向其 `node_modules` 的 `NODE_PATH`，執行 `python tools/verify.py --browser chromium` 或 `--browser webkit`。自動測試用替身檢查推理介面。實際 GPU、編碼器和實機畫質須依目標環境驗證。

本公開版只含可重用的工作方法、程式和測試資料。未附遊戲原始碼、未公開劇本、原畫、成片、聲音、私人紀錄、第三方權重或可執行檔。外部工具、模型及使用者提供的素材沿用各自條款。
