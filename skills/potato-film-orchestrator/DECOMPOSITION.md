# 固定鏡頭的反向分層

只在已有完整關鍵畫且需要分層時啟用。未改動的核准片段直接沿用。每鏡一位負責人，獨立鏡頭可並行。先拆切點，排除推拉、視差、換機位及大幅光照改變。不要為了分析去重畫背景或把影片的重複停格全數輸入。

需要自動產生人物與動物遮罩時，只選[一條自動遮罩路徑](MASKS.md)。已有可用遮罩就直接沿用。

## 實作

從本模組目錄執行。Python 3.10+、NumPy 和 Pillow 用於分解，FFmpeg 和 ffprobe 用於編碼。Blender 可選，匯出在 4.3.2 實測。複製[最小範例](reverse.json)到專案，填入同鏡頭的 3–96 張有序不透明原圖。所有路徑相對於輸入清單且位於其目錄內。寬高一致且為偶數。目標資料夾需為新路徑。

~~~sh
python scripts/decompose.py movie/reverse.json --out movie/take01
python scripts/studio.py build movie/take01/film.json --out movie/work --jobs 2
blender -b --factory-startup --python-exit-code 1 -P scripts/blender_layers.py -- movie/take01/film.json movie/take01/shot.blend
~~~

每張原畫只計一次，holds 決定停格時長，預設每張兩格。先依序配準，排除已知前景與移出畫布的樣本。逐像素估計各通道中位數，選最接近的實際觀測色為候選底板。以最大 RGB 通道差和遮罩取得二值差分。輸出綁定既有律表格式。產生的 Layout 只有原點定位用，焦距和地平線是占位值，勿用於反推攝影機。

## 可選設定

| 欄位 | 使用方式 |
|---|---|
| radius | 預設 0，整數搜尋半徑上限 16 px。以第一張為基準作整數平移，無旋轉或縮放。sample=[dx,dy] 表示由來源 (x+dx,y+dy) 讀取 |
| register | 首張座標中的穩定區灰階圖。搜尋使用截斷色差與小位移優先。at_limit 表示達到搜尋邊界，不代表配準成功 |
| threshold | 預設 18，範圍 0–255。差異大於門檻才進入殘差。設 0 且無平移與遮罩時可保留全部可重建色差，也保留漂移 |
| clean | 已補好的不透明完整底圖，與首張對齊。優先於估計值。未提供時 protect 內採用首張 |
| allow、protect | 首張座標下的允許區與保護區。保護優先。灰階圖以 128 為分界。保護區也會排除真實動作，勿蓋住需改變的部分 |
| foreground | 各來源座標的遮罩路徑陣列。可填 null。排除該處底板估計，強制納入有效允許區的差分 |
| groups | 各物件一組來源遮罩，例如 {"hero":["h1.png","h2.png","h3.png"],"bird":[null,"b2.png","b3.png"]}。數量與原畫相同。重疊處先列者取得像素，其餘變化歸殘差。只保留可見面 |

## 讀取輸出

- base.png 是候選底板。unknown.png 白區沒有可用觀測。無 clean 時暫以首張佔位，禁止把佔位當補畫。若從未標出長期遮擋，人物可能留在底板，即使 unknown 是全黑也不能斷定背景完整。
- support.png 是接近時間中位數的樣本佔所有原畫的比例。uncertain.png 標出比例不高於一半或從未可見處。frequency.png 表示納入差分的頻率。以上均為統計圖，不代表物件語義或準確率。
- report.json 記錄通道、位移與待補像素。film.json、base.png、layer*.png 可直接組裝。全畫幅差分透明區為零，無變化以空曝光表示。全幅都被判為改變時停止，先排查切點、門檻或遮罩。移動半透明細節前另做軟遮罩和去底色。VSE 專案引用外部圖片，需保留相對路徑。
- 匯出的底板和差分是衍生資料。不要讓 pending_art 觸發逐張差分複審。只看必要的新補畫，原畫審查沿用來源紀錄。保持 draft，不得自動填 pass。分解時需同時容納多張來源，記憶體隨像素與原畫數增加，長段按機位拆分。

## 研究來源與界線

[ToonDecompose](https://github.com/lllyasviel/ToonDecompose) 探討卡通物件與運動變換的恢復。[Fast Sprite Decomposition](https://cyberagentailab.github.io/sprite-decompose/) 研究利用標註與靜態紋理的分解。decompose.py 保留獨立統計實作。另備可選的 ToonDecompose 上游程式及語義遮罩入口，權重於本機首次使用時取得。
