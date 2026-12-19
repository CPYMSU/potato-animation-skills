---
name: potato-kling-direction
description: Kling 4.5 Preview 網頁圖生影片、首尾幀、離線導演稿、首幀續動與多鏡接續，對照分鏡、聲音與保護格。Use to plan shot prompts or check an offline 24 fps directing draft.
---

# 從分鏡寫到可畫的動作

預設只寫一段自然動作，保留方向、因果、接觸和後果。格號供剪輯，步幅與細部運鏡交給模型。 見[畫風選擇](../potato-film-orchestrator/LOOK.md)與[打擊感設計](../potato-film-orchestrator/IMPACT.md)。

**影片預設 [A+B 製作](../potato-film-orchestrator/SKILL.md)，優先於下文舊流程。** 每鏡一張完整母版，安全區域加環境微動。C 運鏡和 D 表演按需選用。先讀[失敗原因](../potato-film-orchestrator/FAILURES.md)。禁止預設 24 格整景、拆肢、分開生成再拼接。每張新原畫只看一次美術及劇本符合度。成片由作者觀看，免逐鏡、逐格、聽音與重複審查。只對指定問題診斷，另有要求才研究。



沿用已選的劇本、角色、聲帶、鏡號與美術基準。只詢問方法時唯讀。只需提示稿時直接交文字。可靈（Kling）指稿件用途。本工具在本機整理文字，不登入、上傳或送出生成請求，無法保證外部模型逐格遵循。

對外生成前先做[送件核對](../potato-film-orchestrator/STORY_PREFLIGHT.md)。模型工作區、實際圖片和上段接點未核對前只交草稿。

## Kling 4.5 Preview 首選入口

需要實際在可靈網頁創作時，直接依[網頁交接流程](../potato-film-orchestrator/KLING45.md)處理，使用[麥田範例](../potato-film-orchestrator/kling45.json)。只交一份可貼上的正文與設定。無須另外跑下方舊版工具或其他模組。若只需要提示詞，直接給正文。既有核准片段不重做。

## 選用的內部格表工作流

新作先用[分鏡漫畫](../potato-storyboard/references/COMIC.md)與獨立機位圖定鏡。製作備註按漫畫頁格、事件 ID、鏡號、鏡內格段和全片格段對照，接入[逐句表演提示](../potato-voice-direction/SKILL.md)。不同語種沿用各自聲軌。多鏡交[佇列](../potato-gpu-animation/REEL.md)前，逐次核對放置位置與保護格。本工具只檢查鏡內格。

- 已有劇本就找出這場戲讓觀眾看懂的變化。已有分鏡就逐鏡轉寫，不另起故事。已有試片問題就定位首個錯格，只改相關動作和兩端接點。保留原稿、時間碼及修訂依據。
- 純文字稿 text 需交代開場誰在哪裡、面向哪裡、手上有什麼、運動朝向及受力支點。單首幀稿 first 先看實際指定畫面，再由其當下姿勢往後寫。若缺圖，交付待核草稿並列需核對的手、朝向和空間，不聲稱看過。舊版格表只描述起始畫面。4.5 交接時可附尾幀，其餘圖留作內部參考。多鏡可共用一條稿，切鏡才換鏡號。
- 按[角色設定](../potato-character-model-sheet/SKILL.md)分清角色自身左右與畫面左右。指定首幀、造型參考、姿勢參考、落幅構圖各記用途及適用鏡號。四格圖只選指定區域，未拆出單圖時註明。最終姿勢寫入正文，不承諾與參考圖像素一致。
- 已鎖定內容不擅改。兩個版本相抵觸時，記下衝突鏡號和受影響格段，保留未受影響部分。不得將外部範例、平台上限或案例中的人物帶入本作。

## 寫一鏡

1. 先排演員再決定取景。用一句話寫觀眾視線先落在哪裡、最後看到什麼。固定重心、移動方向、前後層與受力物。多人戲按穩定特徵辨認，追逐或交鋒先確立雙方距離和退路。
2. 每拍寫發力部位、運動路徑、接觸對象、可見反應。高速動作也要交代接觸前輪廓、力如何傳遞、失衡和收勢。一次鏡頭運動服務一個可讀變化，不為分拍加剪接。停頓可以保留。
3. 標清聲源與落格、說話人和聽者反應。先後關係依現有聲軌核對，聲音跨鏡時標延續，不重播。共同風格只寫一次。字幕、台詞和音色沿用本場定稿。
4. 寫下最後仍可見的位置、視線、物件歸屬、餘勢和環境變化。下一鏡沿用該狀態，鏡位變化寫在 camera。若刻意跳時或轉場，交代新的空間定位。
5. 對讀第一拍與首幀、最後一拍與次鏡。輸出可直接複製的正文。另附製作備註，列鏡號、原畫需求、[分層清單](../potato-ai-layered-scene/SKILL.md)、固定區、接觸格與審片位置。不要把路徑、待辦、檢查結果混進提示稿。

## 三個容易返工的瞬間

|動作|稿件應讓人看到什麼|交給製作端|
|---|---|---|
|放船|船底先碰水，重量移到水上，手指鬆開，間隙出現後手才撤走|依[紙船示例](example.json)試寫。觸水前不出漣漪，撤手後確認手後方的水面恢復原色|
|整領|右拇指托住領片背面，食指在前。布料隨指尖抬起，鬆手後領尖回落|指縫露出原衣料，領尖動作不早於接觸。摺痕與手的陰影分層|
|眨眼|視線停在紙船，眼皮合攏再睜開，視線仍在船上|眼皮全程保護，原畫互斥換格，核對膚色及眼角位置|

以上為寫法示例，實片依作者指定的左右手及聲音修訂。技術回歸沿用[驗收表](../potato-film/references/ACCEPTANCE.md)，不把示例格號套用到舊片。

## 選用本機工具

從倉庫根目錄執行。只需 Python 標準庫。範例無須圖片、GPU 或金鑰。

~~~powershell
$d = "skills/potato-kling-direction"
python "$d/scripts/direction.py" "$d/example.json" --timeline "skills/potato-gpu-animation/example.json"
python -m unittest discover -s "$d/scripts"
~~~

依 example.json 填入獨立稿件。每鏡從 1 計，24 fps，含首末格。beats 逐行填起格、迄格、類型、可見動作。move 表示一般動作，實際插幀由時間表決定。protected 表示逐格設計，hold 表示有意停住，二者都需列入時間表保護區。無聲用空陣列。後續鏡頭填 join 為 continue 時將上鏡 ending 原句複製到 opening，若用 cut 則附 transition。逐鏡重複 --timeline，按 shot 配對。省略時間表時只檢查稿件結構。--out 可另存新文字檔，預設輸出至終端。

工具只比對明寫的格段、聲音位置與接續字串，不理解畫面或動作語意。半秒例稿供內部節奏設計，不可直接作為 4.5 的完整生成請求。技術通過不代表作者已審。

## 方法出處

參考 Diko 的[影視工作流程](https://github.com/zhaidike123456ai-ux/diko-ai-film-director/tree/41d6da8cdbb2320be4ace34cf281956a48fbbda3/.agents/skills)中總導演、導演、美術與 Kling 四個模組，並保留[上游來源說明](https://github.com/zhaidike123456ai-ux/diko-ai-film-director/blob/41d6da8cdbb2320be4ace34cf281956a48fbbda3/THIRD_PARTY_NOTICES.md)連結。本專案自寫規則、紙船例稿及檢查程式，不依賴外部 Skill 或安裝器。
