# GPU 自動遮罩

只選一條。已有 groups、foreground、核准分層或只需底板時跳過本頁。輸入為同機位的 3–96 張完整關鍵原畫，沿用[範例](reverse.json)，不輸入成片重複停格。每張 GPU 一次一個任務。任何模式只在本機讀取原畫，首次使用從上游下載相應權重，禁止上傳素材。

## 預設人物與動物

用獨立 Python 3.11 環境，已安裝可用的 PyTorch 與 torchvision CUDA 組合就沿用。以下是 RTX 5090 可試的 Blackwell 版本組合，需相容驅動。未實機驗證。

~~~powershell
python -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
python -m pip install numpy pillow
python scripts/auto_masks.py movie/reverse.json --out movie/masks
~~~

預設 semantic 使用 torchvision Mask R-CNN ResNet50 FPN V2 的 COCO_V1 權重，由 torchvision 快取。輸出人物、鳥、貓、狗、馬、羊、牛、象、熊、斑馬、長頸鹿的二值候選遮罩。按同類框重疊做短距離關聯，沒有自動辨認人物姓名。不同畫風、小動物、遮擋、交叉、快速位移和虛構生物可能漏檢或換號。--score 預設 0.5。沒有檢出時保留報告並停止，不自動啟動第二個模型或假報成功。

## 只有運動分層需要時才選 ToonDecompose

作者點名或需要按一致運動分組時才用。只補裝 Git、scipy 和 opencv-python-headless，使用上面同一 Python 環境。直接運行這一條，無須先跑 semantic。

~~~powershell
python -m pip install scipy opencv-python-headless
python scripts/auto_masks.py movie/reverse.json --out movie/toon --mode toon --components 3
~~~

components 包含一層背景，3 代表嘗試分出兩個運動層。階段 0、1 會執行 RAFT 光流及逐鏡模型擬合，讀取 label.npy，背景約定為索引 0。運動層不代表人物或動物的語義類別。靜止主體或缺乏可辨運動的稀疏姿勢未必能分離。僅在明確需要完整材質學習時改用 --mode toon-full，執行 0、1、2、4、5、6，略過獨立預覽步驟 3，取最後的透明通道再二值化。保留原始中間結果與日誌供指定診斷。工作高度沿用上游 256 像素，遮罩映回原尺寸，不增加細節。耗時、記憶體和磁碟需求高，不承諾速度。

## 交付

兩條路徑都自動生成遮罩、reverse.json、detection.json 和 layers/film.json。檢查缺件列表即可。missing 是該張完全沒有檢出的索引，部分漏檢仍可能存在。每次指定新的輸出目錄。重用結果直接讀 layers/film.json，切勿重跑網路。只需草剪時執行以下命令，將 masks 換成實際目錄。

~~~sh
python scripts/studio.py build movie/masks/layers/film.json --out movie/work
~~~

自動差分仍是草稿，未知區與二值透明邊緣限制見[反向分層](DECOMPOSITION.md)。同一工作目錄保留輸入副本，禁止提交到公開倉庫。權重及外部程式來源見[第三方說明](vendor/toondecompose/NOTICE.md)。
