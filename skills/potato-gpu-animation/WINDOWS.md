# 本機執行手冊

以下 PowerShell 範例從公開倉庫根目錄執行。若已安裝到專案，將所有 skills/ 前綴換成實際技能父目錄。用已裝 Pillow、numpy 的 Python 3.10+。使用本機已核准的 [RIFE ncnn Vulkan](https://github.com/nihui/rife-ncnn-vulkan) 執行檔及配套權重，先確認版本、模型授權和驅動。不要自動下載。以下路徑是範例。

~~~powershell
$skill = "skills/potato-gpu-animation"
$rife = "C:/Tools/rife/rife-ncnn-vulkan.exe"
$model = "C:/Tools/rife/rife-v4.6"  # 改為實際安裝且與程式相容的模型目錄
$job = "film/out/boat-v01"
nvidia-smi
& $rife -h
ffmpeg -hide_banner -encoders | Select-String nvenc
python -B -m unittest discover -s "$skill/scripts"
python -B -m unittest discover -s "skills/potato-cg-acting/scripts"
~~~

確認 Vulkan 實際裝置名稱與索引，不能假定 GPU 0 一定是 5090。記錄 RIFE 裝置日誌及另一終端 nvidia-smi -l 1 的負載。列出編碼器不代表編碼可用，另做真實短片測試。每步失敗就停該鏡排查。

## 裝置編號

以下範例讀取已在本機核對的編號，缺少任一值時先完成裝置探測。不可把 NVIDIA 的索引直接套到 Vulkan。

~~~powershell
if ($env:POTATO_RIFE_DEVICE -notmatch '^[0-9]+$' -or $env:POTATO_NVENC_DEVICE -notmatch '^[0-9]+$') { throw "verify both device indices first" }
$vk = [int]$env:POTATO_RIFE_DEVICE
$nv = [int]$env:POTATO_NVENC_DEVICE
~~~

## 先鎖定無運鏡的工作格

按[固定底圖與動作時序](../potato-cg-acting/PLATE_LOCK.md)產生 plate-lock.json、逐格動作遮罩及固定取樣，核准後把 plate_guard 加入 shot.json。命令列實際輸出、比較與合成預設要求此項。example.json 僅示範時間表。只有完全重繪的整格鏡頭及舊測試資料能註明原因使用 --full-frame。此選項不能略過已綁定的檢查。安裝同一份專案內的 potato-cg-acting 與 potato-gpu-animation，使用 Pillow 和 NumPy。

## 時間表

先把 [example.json](example.json) 複製為工作目錄下的 shot.json，補齊原畫。分層鏡頭再按上節綁定檢查，切勿用範例覆蓋已綁定的時間表。示例只含時間表，需放入對應 工作格。每列依次為 1 起算的格號、相對於 JSON 的圖片路徑、從這格到下張原畫之間的操作。

- hold 複製本格直到下張原畫前一格。相鄰兩格直接換畫。最後一格必須列出 end，可重用上一張檔案。
- mid 僅限兩張原畫相差兩格。只在正中央執行一次 RIFE。protected 為含首尾的區間，端點也不能碰。示例 12 格，原畫 9 格，補第 2、4、11 格，第 6 至 9 格保護。
- 基準版使用同一份 shot.json 加 --baseline。每次使用全新輸出目錄。沒有 --out 只檢查輸入，沒有實際推理。

~~~powershell
python "$skill/scripts/interpolate.py" "$job/shot.json"
python "$skill/scripts/interpolate.py" "$job/shot.json" --baseline --out "$job/base"
python "$skill/scripts/interpolate.py" "$job/shot.json" --out "$job/frames" --exe $rife --model $model --gpu $vk
~~~

檢查 report.json 的格數、雜湊與狀態。報告中的 GPU 是請求索引，實際裝置須另查。程式逐對啟動引擎，先量測載入時間，不能預設即時速度。失敗不發布半套序列。若模型缺失或顯存不足，保留基準版，縮小預覽診斷，母版仍須按目標解析度另跑。

## 驗收與預覽

若有多個鏡頭或同一動作反覆出現，通過單鏡試段後，依[多鏡插幀佇列](REEL.md)檢查全片切點、保護格與重用位置，再以同一個 Vulkan 索引依序運算。

以下以 12 格 1280×720 工作格為例。真實鏡頭要修改首尾格、事件格及檢查區。先測單鏡無聲預覽，最終音軌、字幕與無損母版依[電影輸出規範](../potato-film/references/RENDER.md)處理。

~~~powershell
python "skills/potato-cg-acting/scripts/check.py" "$job/frames" "$job/review" 1 12 7 0 0 1280 720
ffmpeg -n -framerate 24 -start_number 1 -i "$job/frames/%06d.png" -c:v h264_nvenc -gpu $nv -pix_fmt yuv420p "$job/preview.mp4"
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=width,height,avg_frame_rate,nb_read_frames,duration "$job/preview.mp4"
~~~

期望 12 格、24/1、0.5 秒。無 NVENC 可改用 libx264 做 CPU 預覽並註明。逐格工具只提示部分矩形變化，無法辨認所有穿插。原畫逐位元保留指插幀輸出 PNG 階段，後期特效與有損影片另驗。未通過視覺審查不得標示交付。

## V3 局部更新與比較

在前述環境中執行。先跑測試。基準與候選用同一份精畫時間表，輸出與審查目錄每次換新。首次執行省略 --reuse。範例沿用前文 $job、$skill、$rife、$model。

~~~powershell
python -m unittest discover -s "$skill/scripts"
python "$skill/scripts/interpolate.py" "$job/shot.json" --baseline --out "$job/hold-v2"
python "$skill/scripts/interpolate.py" "$job/shot.json" --exe $rife --model $model --gpu $vk --revision 1 --reuse "$job/frames" --out "$job/rife-v2"
python "$skill/scripts/continuity.py" "$job/hold-v2" "$job/rife-v2" "$job/qa-v2" --fixed 0 0 40 40
python "$skill/scripts/composite.py" "$job/rife-v2" "$job/final-v2" "$job/water" "$job/front" --reuse "$job/final-v1"
~~~

--fixed 座標需換成真正靜止的區域。water、front 由製作端另供連號 RGBA 圖層，未使用時跳過合成。比較不同 RIFE 模型時換 --model 和輸出目錄，保持原畫、計畫、解析度及時間不變。每個版本獨立跑 continuity.py。計算快取命中格與重算格可用以下指令。

~~~powershell
(Get-Content -Raw "$job/rife-v2/report.json" | ConvertFrom-Json).frames | Group-Object reused
(Get-Content -Raw "$job/final-v2/report.json" | ConvertFrom-Json).frames | Where-Object { -not $_.reused } | Select-Object frame,kind
~~~

## 效能記錄

先記作業系統、驅動、程式與配套權重版本、各自摘要、Vulkan 實際裝置名及索引、NVENC 索引。保留外部工具和模型各自的來源與適用條款。沒有實測的裝置留空。單張卡按鏡排隊。

| 鏡號 | 尺寸 | 後端與模型 | 實算中點 | 快取格 | 含讀寫總秒數 | 顯存峰值與取樣範圍 | 採用格與捨棄理由 |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

比較時統一來源、畫布、輸出格數及快取條件。整卡取樣峰值可能包含其他程式。以端點間的髮絲、指縫、陰影、眼線和輪廓判斷每個中點。無改善就改為停格或補畫。按新時間表重出基準與選用版。

## 最終核對

~~~powershell
python "$skill/scripts/interpolate.py" "$job/shot.json" --compare "$job/hold-v2" "$job/rife-v2"
if ($LASTEXITCODE) { throw "shot comparison" }
~~~

此模式只讀取兩套同計畫輸出、報告與原圖，比對時間表、逐格依賴、雜湊與來源。報告中的 identical_to_endpoint 須目視確認。不得用原畫保留率代替插幀品質。只使用可信工作區的快取，驅動或執行環境調整後更換 --revision。腳本可辨識帶原報告的中點，移到其他資料夾的檔案仍要查來源登記。原畫、候選及選定中點分庫保存。

Windows 的插幀與合成先在選定輸出目錄的父層建立唯一的工作子目錄，沿用該位置的權限。敏感素材請放在自己的私人工作區。用實際瀏覽器開啟原圖及輸出格各一張，確認審片頁讀得到兩者。

Windows 發生分享違規時只對目錄最終改名的錯誤碼 5、32 有限重試。確認輸出目錄尚未存在，任何錯誤均不得覆寫已封存版本。合成後依[多區逐格檢查](../potato-cg-acting/SKILL.md)和[母版規格](../potato-film/references/RENDER.md)驗收。

### 固定底圖的前景插幀

場景與人物分層的鏡頭，先完成[工作格鎖定與中點覆核](../potato-cg-acting/PLATE_LOCK.md)。使用 `"mid_layer": "foreground"` 會多保存一份 `rife/` 原始中點。預留這些檔案的空間，保留連同 `report.json` 的目錄結構。只允許合成後通過底圖逐像素比對的工作格進入後期。
