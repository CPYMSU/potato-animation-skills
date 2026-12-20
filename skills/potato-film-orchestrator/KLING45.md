# 可靈 4.5 Preview 網頁交接

若預計後期運鏡，先在原畫保留裁切空間。回片後只想改攝影或節奏時，直接以原片走[虛擬攝影機](VIRTUAL_CAMERA.md)。變速後用該版 film.json 回接混音，勿套用原始時長的 --clip。

先沿用[畫風卡](LOOK.md)填 style。一鏡預設 timing 為 free，建議填 performance 取代逐拍正文，未填則依次輸出動作描述。只有必須同步時選 windows 並省略 performance。兩種模式都保留內部 beats。見[接劍破陣](IMPACT.md)。

已有合格成片直接沿用。靜態或環境微動保留 A+B。人物連續走路、轉身、抓放、飛鳥落手、戰鬥或魔法等較難的 D 鏡頭，優先準備一份可靈圖生影片稿。不可為同一鏡頭同時啟動骨骼、分層、插幀和雲端生成。原畫由作者指定的 Astra 製作，配音沿用 ElevenLabs。

優先執行[分鏡與送件核對](STORY_PREFLIGHT.md)。以下無 --board 的命令只作草稿及回接示範。麥田四拍範例若指定全部必送，須另選相容多圖模式或按因果重排。

## 給 Codex 的交付順序

1. 取得劇本事件、核准的單幅手繪首幀與前後鏡狀態。核對一次人物左右、接觸點、服裝和光向。無圖可先寫稿，明確列出待補素材。不要交 24 格拼圖。只有落幅確有構圖要求才加同機位尾幀。若作者只要文字，直接交提示詞即可。
2. 依[十秒範例](kling45.json)組織每一拍。寫明誰做什麼、重心和接觸、環境反應、結束姿勢。首幀已給定的外觀只寫保持項。沿用原畫筆觸、角色比例、色票及地標。預設固定機位和一鏡到底。多鏡切換須有劇情理由。事件超載時沿自然切點分段，保留結尾狀態與下一鏡起點。禁止偷偷刪拍、補時或改口白。
3. 未通過時只出 draft.txt 供修改，通過離線核對才交付 prompt.txt 和 settings.json。只把正文貼入網頁。原始音效與聲音錨點放在 sound_cues 供後期使用，按原本 24 fps、鏡內首格為 1 計算。提示中的秒數是導演意圖，無法保證生成結果逐格命中。不要臆測實際積分、帳戶可用功能或成片品質。
4. 打開[官方工作台](https://kling.ai/app)，選 Video Generation → Kling 4.5 Preview → Keyframes。把單幅原畫放入 First frame，需要時加入 Last frame。文字模式留空。預設 480p Draft、一個結果，核對費用。若作者尚未授權上傳和消耗積分，停在交接包。此程式不接 API、不登入、不上傳、不扣點數。
5. 作者看樣片後才準備正式版。沿用同一提示和素材，帳戶支援才選 1080p。禁止自動重抽、逐格審片或自動升規。需要修正只改作者指出的動作或時段。不同次生成的動作可能不同。返回成片使用 clip，保留原始下載檔，不把生成聲音與外部配音重疊。

## 從精簡版或完整版使用

在 potato-film-orchestrator 目錄執行。複製 kling45.json 到 movie/shot.json，填入實際鏡號與首幀檔案。範例不含正式圖。路徑以清單目錄為根。每次指定新的輸出資料夾。

~~~sh
python scripts/kling45.py movie/shot.json --out movie/draft01
~~~

無分鏡時狀態為 draft_only，無審核紀錄時為 blocked。首尾圖狀態記在 frames。若採純文字，mode 改為 text 並刪除 first_frame 和 last_frame。要指定首尾幀，mode 保持 first 並添加 last_frame。每張圖片上限 30 MB，寬高比介於 2:5 與 5:2。不要提供中間幀或 Omni Reference。aspect 可選 Auto、21:9、16:9、4:3、1:1、3:4、9:16。

原導演稿的 beats 為鏡內 1 起算的閉區間，須連續覆蓋全部格數。只有 windows 模式會在正文列出全段概略秒數。多鏡 join=continue 須原句承接前一個 ending，join=cut 另填 transition。整次生成 3–45 整秒。原半秒紙船稿只是局部節拍，必須與相鄰動作一起安排，禁止自動延長。正文遵守官方 16,000 token 上限，工具不估算平台分詞。

~~~sh
python scripts/kling45.py movie/shot.json --final --out movie/final-settings
python scripts/kling45.py movie/shot.json --final --clip movie/return.mp4 --mix movie/master.wav --out movie/take01
python scripts/studio.py build movie/take01/film.json --out movie/work
~~~

--final 只準備設定，不轉高畫質。--clip 用 ffprobe 讀影像尺寸及時長，與計畫偏差達半格就停止，不擅改剪輯。返回清單以第一鏡 ID 標記整段，其他 ID 在 settings.json。整片工程僅替換對應段落，不重算其他鏡頭。--mix 為這一段的完整混音，省略時合成輸出無聲。下載原檔保留原始聲音。合成器會統一至 24 fps，該數字不是可靈的輸出保證。

[可靈官方功能與限制](https://kling.ai/feature/kling-4-5-preview)若更新，依指定模型當時的網頁為準，不自動切換模型。
