---
name: potato-film-orchestrator
description: 統籌新片、舊片潤色、並行合成和續作。用於動畫長片、短片及既有 CG 潤色。
---

# 多線程動畫製片

先辨認新製或潤色，鎖好不可變更內容，依下方操作交付可播放版本。


## 舊片與已有完整原畫

同機位至少三張原畫需要恢復圖層時選用[反向分層流程](DECOMPOSITION.md)。已有乾淨圖層就直接沿用。新作保留 A+B，禁止為分層重抽整景或強制逐幀分析。

- [多幀空間對齊](../potato-frame-registration/SKILL.md)負責將同機位關鍵畫對齊首張底板。
- [時間變化統計](../potato-temporal-analysis/SKILL.md)負責估計時間中位數、支持度與變化頻率。
- [動畫反向分解](../potato-sprite-decomposition/SKILL.md)負責從已合成原畫提取底板、殘差和可選物件軌。
- [動作與漂移區分](../potato-motion-separation/SKILL.md)負責用保護區、允許區與門檻抑制非預期變化。
- [候選底板恢復](../potato-background-recovery/SKILL.md)負責排除前景後從可見樣本估計靜態底板。
- [透明差分提取](../potato-alpha-extraction/SKILL.md)負責產生對齊畫布的 RGBA 差分圖。
- [遮擋與露底修復](../potato-occlusion-recovery/SKILL.md)負責標示無可見樣本的區域並接收補畫。
- [Blender 二維圖層](../potato-blender-2d/SKILL.md)負責把估計底板和差分律表匯入可編輯 VSE 軌道。

## 開畫前

先讀[共用前製與律表](PREPRODUCTION.md)。同一鏡頭共用決定稿、構圖與色票。完整母版優先，需局部演出時用定位差分。

- [角色決定稿](../potato-design-lock/SKILL.md)負責鎖定角色三視圖、身高、服裝及易錯特徵。
- [共用構圖藍圖](../potato-layout-engine/SKILL.md)負責確立地平線、鏡頭和定位點，匯出共用 SVG。
- [賽璐璐差分合成](../potato-cel-animation/SKILL.md)負責複用靜態底圖，替換口型、眼瞼與完整動作。
- [律表](../potato-exposure-sheet/SKILL.md)負責按格排定原畫、停格、拍二拍三和聲畫落點。
- [數位定位](../potato-registration/SKILL.md)負責用局部定位點和畫面錨點對齊關鍵姿勢。
- [色彩指定](../potato-color-script/SKILL.md)負責管理日夜色票並以指定 RGB 合成單色差分。
- [作畫監督](../potato-animation-supervisor/SKILL.md)負責依決定稿一次檢視新增原畫，記錄偏差與局部修正。
- [Blender 空間預演](../potato-3d-previs/SKILL.md)負責用共用 Layout 建立透視攝影機、地面與站位灰模。

## 預設 A+B 製作

先讀[失敗原因與處置](FAILURES.md)，用[鏡頭選擇](../potato-shot-routing/SKILL.md)逐事件決定。每鏡一張完整母版，安全區域做環境微動。沒有必要可靜止。按劇情增選 C 攝影、D 特殊表演。按獨立鏡頭並行。完成後保留已核准清單、素材版本、效果參數、鏡頭 ID 與作者回饋，供同類鏡頭復用。

- [完整電影原畫](../potato-cinematic-master/SKILL.md)負責建立並鎖定全幅母版，固定人物身份、構圖與光影。
- [環境生命感](../potato-living-environment/SKILL.md)負責規劃局部光線、微粒、水紋與環境動態。
- [共用風場](../potato-motion-field/SKILL.md)負責統一風向、速度、陣風與可重現的粒子參數。
- [電影攝影](../potato-cinematography/SKILL.md)負責選擇固定鏡頭、推拉和平移，避免無目的運鏡。
- [必要動作判斷](../potato-selective-motion/SKILL.md)負責分辨環境微動與必須畫出來的角色表演。
- [原畫保護](../potato-art-preservation/SKILL.md)負責處理允許遮罩、遮擋露底與局部返修。
- [自動選擇鏡頭方案](../potato-shot-routing/SKILL.md)負責依劇情動詞與現有素材選擇 A+B、C 或 D。
- [電影剪輯與情緒節奏](../potato-cinematic-editing/SKILL.md)負責設計動作切點、聲畫銜接與跨鏡情緒。

## 分工索引

- [全片設定](../potato-production-bible/SKILL.md)負責統一角色、環境與畫面比例。
- [共用原畫庫](../potato-asset-library/SKILL.md)負責去重空景、動作圖集與音源。
- [製片任務依賴](../potato-task-graph/SKILL.md)負責從劇本與資產生成可派發任務。
- [並行原畫與合成](../potato-parallel-production/SKILL.md)負責分配並行工作與單一檔案負責人。
- [場景分層合成](../potato-scene-assembler/SKILL.md)負責安排底圖、整姿圖集、遮擋與特效。
- [全片時間軸](../potato-film-timeline/SKILL.md)負責組裝章節、鏡頭和總混音。
- [運算排程](../potato-compute-scheduler/SKILL.md)負責限制 CPU、GPU 與服務並發。
- [續作與局部返修](../potato-production-recovery/SKILL.md)負責恢復中斷任務，依時間碼定位。
- [製作進度表](../potato-production-dashboard/SKILL.md)負責讀取進度、缺件、卡點與人工審片狀態。
- [素材與快取管理](../potato-storage-manager/SKILL.md)負責規劃磁碟空間與保留版本。
- [製作成本預估](../potato-production-economics/SKILL.md)負責按缺件用量估算生成成本。

## 預設 Production

1. 新作沿用編劇、分鏡的文字因果和空間審查。潤色先複製專案清單，註明不可改動的劇情、鏡頭、音軌與資產。只修改指定部分。只有扁平影片時先按剪輯點另存保留段，缺少分層素材時說明需重作的範圍。
2. 優先保留已核准片段。新製及返修鏡頭用[完整母版](../potato-cinematic-master/SKILL.md)。按鏡頭並行，同一鏡內人、動物、道具、前後景與影子交同一位原畫負責人。原畫按作者指定的 6.3 Astra 準備，配音沿用 ElevenLabs。服務不可用時列缺件，先做其餘工作。
3. 統籌將缺件按 owner 並行分配。交付單包含 ID、參考版本、畫面要求、路徑和單一寫入者。檔案穩定後重新 plan 或 build。單次 build 期間不修改輸入。同一輸出目錄一次只啟動一位統籌。多代理可用且獲授權才委派。本機 --jobs 只管合成，無法啟動雲端繪圖、Kling、配音服務或 GPU 插幀。
4. 只開啟 pending_art 對應的新原圖，各看一次美術和劇本符合度。每張母版或選用圖集算一次，不拆格審查。用 originals 的內容摘要作鍵，在清單 art_reviews 記錄實際結果，例如 {"摘要":"pass"}。相同圖共用一次檢視，修改後自動重新列出。明顯畫錯只退該資產並列具體理由。未看的圖不能填 pass。未通過仍可交付有註記的草剪。
5. 只做輸入尺寸、檔案、編碼結果、容器格數與音軌存在等便宜檢查。禁止自動抽成片格、逐格比像素、逐鏡反覆看預演、聽音、強制試驗或等待作者分段批准。製作規則優先於舊工具的細查建議。作者觀看完整版本，未回覆就維持 awaiting_human_review，結束本輪。僅在指定問題或時間碼時進入 Diagnostic，限該範圍。Research 需明確要求。
6. 回報成片位置、未審原圖、缺件、重用數、實際執行的工作和待人工判斷項目。未授權不付費、不上傳影片、不發行。

## 實際執行

需 Python 3.10+、Pillow、PATH 內的 FFmpeg（libx264、setts、AAC）與 ffprobe。從此模組目錄執行。先把 [example.json](example.json) 複製到專案根目錄為 film.json，以下以 movie 為例。只有清單也能先排缺件。

~~~sh
python scripts/studio.py plan movie/film.json --out movie/work
python scripts/studio.py build movie/film.json --out movie/work --jobs 3
python scripts/studio.py locate movie/film.json --out movie/work --seconds 5.25
~~~

- 使用專用 work 目錄。plan.json 與 index.html 是最新快照，plan 會更新快照，保留既有影片。所有輸入位於清單所在目錄或子目錄，排除 work。只登記當前使用的素材。每個路徑一個 ID。整數 fps，偶數寬高，鏡頭 ID 使用英文、數字、底線或短橫。
- 舊分層專案見 [layered-example.json](layered-example.json)。plate 尺寸同輸出。sheet 使用等大透明格，按行從左到右。holds 是各格停留幀數，可省尾部空格，預設每格一幀。layers 後層蓋前層。xy 和 to 為格子左上角像素位置，線性移動。start 和 end 是鏡內起含終不含格號。loop 預設關閉，播完停最後姿勢。
- 潤色時可用 {"id":"keep01","clip":"old01","frames":96}，對應資產 {"kind":"clip","path":"old/01.mp4"}。從片頭取指定長度，過短報錯。保留源檔，輸出會統一畫幅、幀率並重新編碼。**不帶入片段內嵌聲音**。要留原聲先提供原片完整混音或剪輯後的新混音作 audio。未指定則輸出無聲版，音訊不足補靜音，過長裁尾。無需每次換聲重算畫面。
- 多線程負責不同鏡頭，各自呼叫單執行緒 x264 編碼器。相同配方只編一次。中斷時只保留完整分段，重跑相同命令即可續作。缺件時先完成可做的分段並以非零狀態結束。補齊後重跑。快取假設本機完好，請勿手改。plan 的 cache_bytes 包括現有成片。變更程式的渲染語義時增加 VERSION。

## A+B 清單與相容性

- [預設範例](example.json)的 field 是完整不透明 RGB 圖，air 是等尺寸黑白或 8 位灰階允許遮罩，兩者均為 1920 × 1080。範例取 144 幀，即 6 秒。未附創作資產，可直接 plan 列缺件。工作母版尺寸須與 size 相符，原始高解析度檔另存。
- A 使用 master 指向完整原畫。B 使用 motion.mask 引用 mask，黑區保護，白區允許。省略 motion 就靜止。此版本內建暖色飄塵，wind 為每秒位移，seed 控制粒子初始位置，density 為粒子數 1–1000，opacity 為 1–255，gust 為 0–1。其他風浪、衣角、反光、光照等按環境模組另製，不能把未製作的效果報為完成。
- C 為選用 camera，from 和 to 是 [左,上,寬,高] 的同畫幅裁切框，reason 需填敘事理由。內建平移與推拉，不自動生成景深或視差。D 局部表演用 cels，複雜動作用 clip 導入專製短段，音訊統一走總混音。master 不接受 layers，禁止用矩形貼片補表演。
- plan.json 的 routes 顯示各鏡實際配方。無需運鏡或微粒時移除對應欄位及未使用資產。保留鏡頭 ID、原畫與核准參數。多線程以鏡頭為單位，禁止按主體拆分同鏡。舊版 [24 格](scene-example.json) 和 [分層](layered-example.json) 可原樣續作，不強制轉換。
