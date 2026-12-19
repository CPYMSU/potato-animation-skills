# 分鏡與交接核對

先按[逐鏡與場景審查](SHOT_REVIEW.md)檢查整條觀看路徑。預演後用同版 --production 複驗，草稿輸出不能作正式製作依據。

在本 Skill 根目錄用 Python 3.10 或更新版本執行。只讀 JSON，不呼叫網路或生成服務。下列例子用[末班船](../example.json)，四鏡共 240 格。

```sh
python -B scripts/check_board.py example.json
python -B scripts/check_board.py example.json --html ferry.html
python -B -m unittest discover -s scripts
```

先用[漫畫連讀頁](COMIC.md)看動作如何接續，再開啟 `ferry.html`，從鏡號進入俯視機位圖、動作證據及逐句配音提示。輸出採新檔，已存在時另取版本名。私稿、圖、HTML 和回覆都放作者授權的專案。HTML 會包含引用的原句與嵌入的預覽圖。

## 從原文建立索引

| 欄位 | 要填的內容 |
| --- | --- |
| `title`、`fps`、`range` | 片段標題、幀率和絕對首尾格，含尾格 |
| `sources` | 原文段落、版本修訂與配音稿的代號和原句 |
| `initial`、`end_state` | 以短文字記錄開頭事實和下一場必要條件。開頭不能偷填入場後才發生的事 |
| `cast` | 代號對應 `name` 和 `visual`。發聲人物加 `language` 和 `voice` |
| `events` | 依故事當前剪輯順序。每項有唯一 `id`、原文 `source`、`intent`、前提 `need`、變化 `then`、必要畫內人物 `see`。沒有變化仍寫空物件。用 `protect` 指定接觸原格，`plan` 要求機位，`require_pose` 另鎖朝向 |
| `shots` | 每鏡的 `id`、`frames`、`camera`、`first`、`last`、`sound` 和 `beats`。全片時間線不可留洞。刻意黑場也要寫明 |
| `beats` | 對應事件 `id`、格號 `at`、可見或可聽證據 `proof`、畫內名單 `visible`、`mode`、必要時的 [`plan`](CAMERA.md)。有原格可附 `image`，用同目錄以下 PNG 或 JPEG 預覽的相對路徑，單張 12 MiB 以內 |
| `lines` | 每句的 `id`、`source`、`speaker`、`listener`、`frames`、純台詞 `words`、表演 `direction`、空間聲 `mix`。跨切鏡台詞只登一次。無台詞用空陣列，仍以每鏡 `sound` 交代環境 |

`mode` 用 `protected`、`hold`、`mid` 或 `end`。這裡標示敘事與動作意圖，輸出 GPU 前另建[逐鏡原畫時間表](../../potato-gpu-animation/SKILL.md)。敘事上需要保護一段動作時，列出接觸、維持、分離等各拍，將整段傳給時間表。不得直接拿一個事件的格號當作可跨越整段的插幀授權。

## 檢查失敗如何處理

先看鏡號與事件，再對照原句與前一鏡的結果。例如交接前「兩人共握」缺席，就確認是漏了一拍、順序顛倒，還是本來應該讓包掉落。保留原稿與修訂資料，修正拍法後用新檔重跑。若一場在交代過去，讓事件以放映順序進入，對當時的狀態另命名，勿把回憶的結果寫回現在。

工具檢查已登記事件是否依序且只出現一次，不能自行得知漏登的原意、人物臉是否走樣或實際聲線好不好。`HUMAN_REVIEW_PENDING` 意味已能交人查看。作者說自己審時，保留所有未確認狀態。
