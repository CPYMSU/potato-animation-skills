# 送件前先讀故事

按[五份資料分工](FIVE_FILES.md)準備本鏡 05。下方 movie/shot.json 旁須有 movie/05-kling/鏡號.json。勾選 payload_checked 時同時確認正文無設定、小傳、下一鏡或製作筆記。

沿用[分鏡導演](DIRECTION.md)定下的視點與揭曉時機。無聲連讀時指出觀眾首次看懂轉折的格子。過早洩底、主動選擇看似意外、空間跳轉沒有接點時，先改最早出錯的一格。併入現有紀錄，不增審查輪次。

將[畫風卡](LOOK.md)與[動作落點](IMPACT.md)合併到同一次靜態連讀。以實際送圖及精簡正文核對角色、目標、方向、接觸與後果。內部有圖而外部無從得知的關鍵事件要補回正文或調整送件。

適用於會交給外部模型的劇情片段。只核對新原畫與實際送件組合一次，不重跑成片檢測。純諮詢、文字構思與自由試寫可以先交草稿。任何送件、消耗積分或正式發行仍依作者指示。

## 畫多少張取決於畫面改變了什麼

每一拍先寫「如果刪掉這張，觀眾會少知道什麼」。新增危險、角色看見線索、物件換手、能力受限、做出選擇或後果落地都需要畫面。說明不出差別就合併。停頓必須寫明在等什麼，讓觀眾看見反應。可以用每秒一張規劃密集動作，安靜的五秒也可以只用一張。因果、接觸與方向變化優先於秒數配額。

1. 先排空間。人物從哪裡來，危險從哪裡發出，誰面向誰，誰還不能出現。道具形狀、材質、持有者與受力方向分開記。動作卡用真正做出該動作的畫面。角色立繪、場景概念圖或後段英雄姿勢不可冒充動作卡。
2. 一個選擇至少要看見兩個選項、一項限制、主動放棄的動作及其代價。攻擊要先有發射源、路徑、接觸和結果。用前後對照表現動搖，例如原本握緊的手在看到對方負傷後鬆開。不能只寫「他很震驚」。
3. 只看 board.html 的圖片順序，先不開提示，說出原因、選擇和後果，再展開文字對照。先修第一處看不懂的圖。這是靜態原畫的一次審查。可由能看圖的 Codex 完成，不要求作者逐張簽核。無實圖、無法看圖或只見檔名時不可填通過。
4. 再看模型實際收到的子集。逐一對照圖號、模型、模式、解析度、順序、提示詞、參照用途及介面容量。核對前段實際成片接點，連續動作沿用接點畫面。跨空間硬切時保留聲音、具體物件或視線接點，不把錯誤場景硬塞進新段。正式提交前比對網頁縮圖和設定，工具無法讀取外部網頁。
5. 材料版本變更只複查變更處與接點。新輸出目錄保留舊版。若作者說不花點數，停在離線包。比較模型時鎖定已成功原稿、實圖順序、提示詞、時長及可固定的其他設定，每次只改一個可用變量。不把同時換模型、畫質、圖和故事的結果歸因於單一原因。

## 操作

在此模組目錄執行。分鏡圖相對於 shot.json 所在目錄。以下是 4.5 首尾方式。只給文字稿時省略 --board，輸出 draft.txt。無圖時先交待畫表。

~~~sh
python scripts/kling45.py movie/shot.json --board movie/board.json --out movie/check01
python scripts/kling45.py movie/shot.json --board movie/board.json --review movie/review.json --out movie/check02
~~~

- [範例分鏡](wheat-board.json)對應[十秒稿](kling45.json)。panel.beat 必須精確對應 [鏡號,起格,迄格]。meaning 是觀眾獲得的資訊，visible 是實際可見證據，cast 是登場者，forbidden 是本段禁入名單。requires 使用前面出現的卡號。opening 為初始狀態，每拍先比 before 再套用 after。locks 全段固定，ending 至少達成列出的結果。只有 hold 且有 pause_reason 才能保留狀態。跨段 segment 從 1 起算，續段 previous 包含 source、timecode、frame、sha256、state 及 join。continue 比對實際接點圖與開場，cut 需 bridge 說明及 carry 繼承欄位名陣列。
- 若 4.5 無法承載 must_send 的中間卡或 needs_intermediate 為真，停下調整分段。已確認有多圖介面時，另用 --multi movie/inputs.json；shot.json 保留 mode=first 並移除 first_frame、last_frame。inputs.json 形如 {"model":"Kling 4.0","resolution":"1080p","verified_limit":0,"files":["art/a.png","art/b.png"]}。依實際工作區填上限，0 代表未核實。這是本機清單，不保證該帳戶支援指定組合。多圖預設每張必送，只有清楚標為 must_send=false 的內部卡可省。聲音與精確秒數沿用原剪輯。
- preflight.json 和 board.html 用於本地對照。將 review-template.json 另存為 review.json，按實際看見的內容填 observation，確認 matches_action、cast_and_props_correct。全段靜音可讀且送件內容一致才標記 silent_read、payload_checked。不可盲填。圖片、分鏡、提示文字、模型設定綁定摘要。未完成只出 draft.txt；reviewed_offline 才出 prompt.txt，這不等同付款批准。程式檢查資料一致性，不能自動辨認人物、理解因果或證明人工陳述真實。
