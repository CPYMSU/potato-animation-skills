# 用事件表複核單條觀看路徑

由助理從原稿標註，保留原文定位。這支程式讀 JSON，不讀自然語言。從倉庫根目錄執行，僅需 Python 標準庫。

~~~sh
python skills/potato-screenwriter/scripts/check_story.py skills/potato-screenwriter/example.json --board skills/potato-storyboard/example.json
~~~

複製[末班船範例](example.json)到工作區。每條分支、重試、跳過各用一份。version 和 path 標明稿次及路徑。scenes 依播放順序，id 用章場號。goal、obstacle、choice、result 可寫內在阻力、停留或觀看角度改變。後續場的 bridge.from 指上一場，why 寫可見依據。mode 可用 cause 因果、parallel 平行、ellipsis 省略、memory 回憶、excerpt 選段。原因未知就留缺，不要編造。

beats 用唯一事件 id 和 action。每句另列 line ID、speaker 和 intent。可選 --board 僅比對整條路徑的 events 與 lines ID 和順序。多句共用一事件或局部節選請另做人工映射，不改鎖定分鏡。

initial 明列起始值。每拍先查 need 再套用 then，缺值與 unknown 不同。知情鍵用「對象.命題」，如 hero.origin 和 audience.origin。用 unknown、suspect、known 表示未聞、懷疑、確認。not_before 指定最早可寫入 known 的場次，並不強迫揭露。其他狀態以字串精確比對。plant 埋入唯一線索，pay 在後一拍或以後回收。跨章未收的在頂層 defer 用線索 ID 對應預計章節和理由。

退出碼 2 表示輸入或配對錯誤，1 表示需複核，0 只表示已標資料未觸發規則。漏標、錯標、空泛理由與審美仍須按[複審流程](../potato-script-doctor/SKILL.md)檢查。

## 檢查選單比劇情先說出口的事

可選的 `labels` 逐筆記錄唯一 `id`、出現位置 `surface` 和實際文字 `text`。省略 `after` 表示觀眾進場就能看見，填入事件 ID 表示該事件完成後才可見。即使末章尚未播到，只要能在選章頁看到它，就要從開場核對。播放檔的章節標籤也要從輸出檔讀回。內部導演稿與觀眾版分開交付。

1. 在 `not_before` 為觀眾的秘密指定最早可以揭露的場次。在真正明說的事件用 `then` 寫入 `known`。
2. 可在 `reveal_terms` 提供各語言會說穿秘密的短語。檢查時先以 NFKC 統一字形、忽略大小寫與空白。若標題換了說法，手工在那一筆的 `reveals` 裡列出知情鍵。兩種標註會合併檢查。
3. 試把範例的 `menu-2` 標題改成「學徒只為送包」，開場就會報警。`recap` 在 `depart` 完成後才出現，能保留原句。尚在懷疑或整條路徑都沒揭曉時，不會放行同一提示。

只檢查列出的內容與字串。程式不會自動掃畫面、理解比喻或辨別圖片、旋律暗示，仍要按實際介面與首次觀看順序複查。
