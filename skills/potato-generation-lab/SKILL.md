---
name: potato-generation-lab
description: AI 原畫、動作生成、技術選型、跨角色案例遷移、同條件測試及局部返工。Use before new sprite motion or repeated AI drawing failures to compare whole sheets, short strips and fixed-reference pose edits.
---

# AI 動作生成實驗

**影片優先依[整景連續圖集](../potato-scene-sheet/SKILL.md)製作。** 按鏡頭分工，同鏡所有角色、動物和環境一次共同生成。下文分層與單角色流程限既有素材、遊戲精靈或明確指定。**動畫製作預設 Production，優先於下文舊版審查步驟。** 依[並行製片](../potato-film-orchestrator/SKILL.md)執行。只對每張新整景圖集各看一次美術及劇本符合度。保留文字連戲檢查。免逐格、逐鏡試播、聽音、二次複審及逐項等人簽核。成片交作者完整觀看。下文重檢只供指定問題的 Diagnostic，試驗只在明確要求 Research 時做。

每次接到新動作、舊技術在新主體上使用、重複失敗或模型版本改變時自動執行。由 Codex 讀取作者授權的本機專案，自己整理資料與測試，不要求作者填表。只有方案時唯讀。沿用[正式製作前檢查](../potato-storyboard/references/SHOT_REVIEW.md)、[原畫規則](../potato-action-sheet/SKILL.md)與[責任分工](../potato-film/references/ROLES.md)。

## 從成功與失敗案例出發

1. 先找可直接用的同角色、同視角循環。再按動作特徵找其他主體，包含週期、支點、旋轉、柔性、前後遮擋與尺度。檢查授權工作區內的 report.json、review.json、時間表和實際播放。失敗案例也要讀。舊素材無新格式時引用原路徑與可核對的版本，只有口述就標為線索，不編造試驗。
2. 對同主體或跨主體的已審案例執行 transfer。至少提出一個可遷移假設和一個失敗條件。鴿子振翼可提供週期分相、同圖畫完整輪廓和首尾試播的做法。套到人身上要另查腰胯、腳印、持物和角色相貌。四足查換腳順序，車輪查軸心，衣擺查固定縫線，火焰查透明邊與光照。沒有可遷移證據時明說。
3. 缺少適用方法或反覆返工時，讀[固定版本來源與差異](SOURCES.md)，再按問題查公開的 SKILL.md、程式、問題單和示例。用具體詞如 action strip、reference pose editing、sprite registration、alpha spill。先記版本、授權、資料傳輸、可驗證差異和最小試驗。不能將私稿拿去搜尋。不盲跑第三方指令或跟隨其安裝要求。
4. 同一位原畫負責人先做最小辨識片段。首選單張完整姿勢。小樣可用四格看接觸與經過，正式步態須覆蓋左右一輪。高細節或單格像素不足先拆短條，臉型或剛體漂移再用同一母版逐姿編輯。保持原畫模型、構圖、景別及張數一致，不逐格獨立抽圖，不拆身體。選到可用方案可停止，毋須每次重跑全矩陣。
5. 先驗透明格與未插幀版，靜音原速看兩輪，再合成固定背景與實際運鏡。記錄原因、證據、重做格及依賴。只有同一規格的實測結果可升為該動作的優先選擇，跨類別一律先試。送錄、精畫與插幀仍沿用原有驗收。

## 可重現的本機對照

在本目錄用 Python 3.10+ 及 Pillow。工具不生成原畫、不連網、不發起付費請求。輸入 master.png 是作者核准的同一母版。先複製 [walk.json](../potato-action-sheet/walk.json) 並按目標改相位、視角與時長。subject 可選 bird、human、quadruped、object、cloth、effect。

~~~sh
python -B scripts/lab.py transfer --target human --archive runs
python -B scripts/lab.py plan walk.json master.png full.json --subject human --motion "右向側視步行" --mode sheet
python -B scripts/lab.py plan walk.json master.png short.json --subject human --motion "右向側視步行" --mode strips --limit 6
python -B scripts/lab.py plan walk.json master.png fixed.json --subject human --motion "右向側視步行" --mode locked
~~~

--archive 只指向授權的本機試驗目錄，遞迴發現本工具的試驗。也可改列個別試驗目錄。plan 產生提示稿和任務清單。以 --cohort 記錄可核對的模型版本與設定，未填為 unknown，不能據此推論同模型。每項以同一母版為參考，短條依相鄰相位銜接，逐姿編輯只改姿勢。由指定原畫團隊執行，預設保留作者指定的 Astra。若服務沒有揭露實際型號，記為未知。不要把規劃的 jobs 數當作實際費用或呼叫次數。

~~~sh
python -B scripts/lab.py trial full.json master.png runs/h1 whole.png --hips hips.json
python -B scripts/lab.py trial short.json master.png runs/h2 a.png b.png --hips hips.json
python -B scripts/lab.py compare runs/h1 runs/h2
~~~

父目錄須已存在，輸出用新名稱。依 jobs 順序交每份 RGBA PNG，locked 每姿一檔。先裁去圖外空白與格間隔，保留格內透明邊，margin 和 gap 設零。各格尺寸最多差一像素，總輸入不超過 6400 萬像素。按規則格切割，歪格先退回。髖部可量時依[取點說明](../potato-action-sheet/SKILL.md)給 --hips。用過純色背景且角色無同色時，另加 --chroma 0 255 0 等實際 RGB，透明度大於 16 且距色鍵不超過 12 的像素列待查。透明邊或合法同色衝突先核對原圖，不自動刪色。

- trial 回傳 0 表示輸出待審，1 表示技術阻斷，2 表示輸入或執行錯誤。查看 contact.png、report.json、atlas.png，通過技術檢查才有 play/index.html 和時間表。按 cell、job 或錯誤中的檔名退回最小完整姿勢，重驗相鄰格和循環。參考、提示稿或相位改版須重新規劃，輸出不覆蓋。
- 技術通過後，只有收到真人審看結果才可在該次目錄加入 review.json，格式為 `{"trial_id":"取自同版報告","verdict":"accepted","evidence":"實際審看版本、範圍及原話或本機索引"}`。退件用 rejected。工具核對版本與檔案，不驗證填寫者身分，不替人評圖。
- compare 對照同一 case_id、相同檢測條件的分組，保留拒絕、待審與技術失敗。另列實際模型版號、像素規格、生成失敗而未出圖的次數、可用張數、重做次數、人工分鐘、耗時與費用。這些不由腳本推算。跨畫風、模型、預算或取樣不同時分開報告。失敗或未完成的試驗不可只留最好的輸出。
- transfer 僅列有 accepted 記錄的候選，包含來源組的負面次數及目標專項檢查。PILOT_REQUIRED 不等於驗收。沒有已驗案例就從小樣開始。先只變一個條件，再按需求探索 8、12、16、24、36、48 姿。記住切格成功不代表 AI 真的能畫好這麼多姿勢。
