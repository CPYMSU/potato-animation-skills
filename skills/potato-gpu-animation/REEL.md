# 多鏡插幀佇列

[scripts/reel.py](scripts/reel.py) 把各鏡的局部時間表對回全片格號，檢查切點與接觸，再逐項輸出原畫停格版和候選版。每項只算一次，可在同一軌上多次使用。剪接、聲音、透明度還原和影片編碼由合成端處理。

## 先分清兩種前景

- **工作格含固定背景**。每鏡按[固定底圖檢查](../potato-cg-acting/PLATE_LOCK.md)綁定 `plate_guard`。若只想採用模型畫出的動作區，在 `shot.json` 加 `"mid_layer": "foreground"`。候選目錄保留 `rife/` 原始推理。合成後的工作格須再通過底圖比對。
- **只有獨立前景，尚未合入場景**。僅對該項在佇列裡寫 `"foreground_only": true`。仍須提供同尺寸、不透明的 RGB8 PNG。若原畫有透明度，先由製作端準備可還原的工作格並驗證端點，勿直接傳 RGBA 或把底色帶回畫面。此宣告無法證明素材已分層。既有鎖定、同目錄的 `plate-lock.json` 和 `mid_layer` 的要求仍然有效。合回場景後要再鎖定底圖、查輪廓及露出的背景。

## 一次運算，兩次出現

在 `film/reel.json` 編排一段獨立的飄帶。以下只適用於已分開的前景。

~~~json
{
  "fps": 24,
  "range": [300, 319],
  "cuts": [310],
  "protected": [[300, 302], [310, 312]],
  "layers": [
    {"plan": "ribbon/shot.json", "track": "cloth", "starts": [303, 314], "foreground_only": true}
  ]
}
~~~

在 `film/ribbon/shot.json` 指向同目錄的兩張原畫。

~~~json
{
  "shot": "ribbon",
  "fps": 24,
  "frames": 3,
  "protected": [],
  "keys": [[1, "left.png", "mid"], [3, "right.png", "end"]]
}
~~~

- 全片 `range`、`starts` 和全片 `protected` 都用非負整數絕對格號。範圍含首尾。`cuts` 列每次換鏡後的第一格，省略本段起點。`starts` 與 `cuts` 各自遞增、不重複。
- 單鏡 `keys` 和單鏡 `protected` 由第 1 格起算。**全片格號＝放置起點＋局部格號−1**。本例只算局部第 2 格，在全片第 304、315 格各用一次。
- `mid` 只補相距兩格的兩張原畫之間那一格。中點及左右端點三格均不得碰到任一層級的保護區。若第 305 格是鬆手，第一段就得改為原畫或 `hold`。第二段仍要試插幀時，拆成兩份有不同 `shot` 識別碼的時間表。
- 按[人物表演](../potato-cg-acting/SKILL.md)保護眨眼、腳掌換支點、抓放及遮擋切換。工具不會自行辨認這些動作。放置區間包含停格，整段不得跨切點或超出範圍。同軌不可重疊，不同軌可同時出現。`track` 只識別軌道，前後遮擋順序由合成端指定。
- `plan` 相對於佇列檔，限其所在目錄及子目錄。每個 `shot` 在佇列中只登記一次。同一動作重複使用時，把所有起點寫入該項的 `starts`。

## 預檢、執行和續作

從倉庫根目錄執行。先按[Windows 手冊](WINDOWS.md)確認 Python 套件、RIFE、模型與實測 Vulkan 索引。先在不啟動 GPU 的情況下檢查全部項目。

~~~powershell
$queue = "skills/potato-gpu-animation/scripts/reel.py"
$plan = "film/reel.json"
python -B $queue $plan
if ($LASTEXITCODE) { throw "Check the reel plan" }
~~~

兩張工作格就緒時，本例末行為 `PLAN_ONLY 1 layers, 1 midpoints, 2 timeline frames`。預檢不建輸出目錄，也未驗收像素。確認裝置及試段後，在同一終端沿用手冊中的 `$rife`、`$model`、`$vk`。

~~~powershell
$out = "film/out/reel-v01"
python -B $queue $plan --out $out --exe $rife --model $model --gpu $vk
if ($LASTEXITCODE) { throw "Keep the failed run for diagnosis" }
Get-Content -Raw -Encoding UTF8 "$out/reel.json" | ConvertFrom-Json |
    Select-Object status, planned_midpoints, candidate_frames
~~~

只有原畫或停格可省去後端參數。每次指定尚不存在的輸出目錄。程式依 `layers` 順序建立 `0001/original`、`0001/candidate` 等目錄，兩側各有逐格 PNG 和 `report.json`，已綁定的鏡頭另有 `background.json`。全部輸入與輸出回讀比對完成後才寫出頂層 `reel.json`。

遇到失敗保留診斷，追回原畫、裝置或鎖定檔。修正後改用新目錄重跑。佇列不會自動續算。要單獨重試，另存一份只含受影響項目的佇列，沿用原絕對格號、切點和保護區。只完成其中一項不能當作整批完成。交接前核對所有採用項目的來源、雜湊和放置點。不要把殘留目錄當作已完成索引。

## 交人審看

`HUMAN_REVIEW_PENDING` 表示等待人工判斷。`planned_midpoints` 計算各項局部中點數，`candidate_frames` 是去重後的全片格號。依 `layers[].track`、`starts`、`mid` 和 `candidate_midpoints` 回查每個出現位置，連同 `comparison` 的端點重複與前景警示送入[人工審片](../potato-human-review/SKILL.md)。比對原畫停格版、候選版和合成後的畫面。即使重用同一張中點，也要逐處看接觸、遮擋、色差與節奏。記錄審片人實際看到的範圍及採用意見，未回覆的格保留待審。
