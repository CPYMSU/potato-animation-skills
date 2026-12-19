# 用事件表複核單條觀看路徑

由助理從原稿標註，保留原文定位。這支程式讀 JSON，不讀自然語言。從倉庫根目錄執行，僅需 Python 標準庫。

~~~sh
python skills/potato-screenwriter/scripts/check_story.py skills/potato-screenwriter/example.json --board skills/potato-storyboard/example.json
~~~

複製[末班船範例](example.json)到工作區。每條分支、重試、跳過各用一份。version 和 path 標明稿次及路徑。scenes 依播放順序，id 用章場號。goal、obstacle、choice、result 可寫內在阻力、停留或觀看角度改變。後續場的 bridge.from 指上一場，why 寫可見依據。mode 可用 cause 因果、parallel 平行、ellipsis 省略、memory 回憶、excerpt 選段。原因未知就留缺，不要編造。

beats 用唯一事件 id 和 action。每句另列 line ID、speaker 和 intent。可選 --board 僅比對整條路徑的 events 與 lines ID 和順序。多句共用一事件或局部節選請另做人工映射，不改鎖定分鏡。

initial 明列起始值。每拍先查 need 再套用 then，缺值與 unknown 不同。知情鍵用「對象.命題」，如 hero.origin 和 audience.origin。用 unknown、suspect、known 表示未聞、懷疑、確認。not_before 指定最早可寫入 known 的場次，並不強迫揭露。其他狀態以字串精確比對。plant 埋入唯一線索，pay 在後一拍或以後回收。跨章未收的在頂層 defer 用線索 ID 對應預計章節和理由。

退出碼 2 表示輸入或配對錯誤，1 表示需複核，0 只表示已標資料未觸發規則。漏標、錯標、空泛理由與審美仍須按[複審流程](../potato-script-doctor/SKILL.md)檢查。
