---
name: potato-ai-layered-scene
description: 動畫生成前隔離固定底圖與動態物件，按已核准的輪廓和雜湊逐格合成。Use to plan independent CG layers or verify fixed-camera RGB and RGBA composites.
---

# 固定底圖與獨立動態圖層

**動畫製作預設 Production，優先於下文舊版審查步驟。** 依[並行製片](../potato-film-orchestrator/SKILL.md)執行。只對每份新場景原圖、整張動作圖集各看一次美術及劇本符合度。保留文字連戲檢查。免逐格、逐鏡試播、聽音、二次複審及逐項等人簽核。成片交作者完整觀看。下文重檢只供指定問題的 Diagnostic，試驗只在明確要求 Research 時做。

新製 2D 人物或動物動作，預設依[單圖完整姿勢](../potato-action-sheet/SKILL.md)處理。人物與動物各以完整姿勢作獨立層。只有有意互動才共組，固定底圖不進原畫表。


在生成動畫素材前，依[鏡頭表](../potato-film/references/SHOTS.md)和[導演稿](../potato-kling-direction/SKILL.md)確認遮擋與接觸。先試最難的姿勢，例如手指鬆開後，指縫間能否看見原本的河面。

## 一鏡一張乾淨底圖

- 按物件記 ID、類型、版本、SHA-256、世界座標、深度、錨點、前後遮擋、動作範圍、接觸格與依賴。固定牆壁、家具、燈殼畫進底圖，一次補齊動作後會露出的區域。同鏡逐格沿用這一版底圖。若場景改版，重驗受影響的鏡頭。
- 人物、動物、持物、活動門扇、植物、水、煙、光、倒影與影子分層。固定的前景遮擋物另放一層。共同動作可成組，組內不帶底圖。替換手或眼睛時，角色底層不能殘留舊姿勢。
- 生成圖先作候選。每層以獨立核准的輪廓限制 alpha，保留髮絲、指縫、透明孔與接觸陰影。禁止用矩形裁切代替輪廓，禁止從生成結果的差分反推允許改動區。固定亂數種子仍要查像素。
- 每格從同一底圖開始，由遠到近疊加。只對核准的動態組[選擇性插幀](../potato-gpu-animation/SKILL.md)，眨眼、接觸與遮擋切換用受保護的原畫。光效與反射另依格號和固定種子控制。

## 固定鏡頭的本機合成器

使用 Python 和 Pillow。先統一至 sRGB，輸入均為單幀、同畫布 PNG。將可信檔案放在清單旁或子目錄，路徑相對於清單。只列本機已核准素材。

| `manifest.json` 欄位 | 內容 |
|---|---|
| `plate` | RGB 底圖的 `path`、`sha256` |
| `frames` | 正整數，格號從 1 開始 |
| `layers` | 由遠到近的陣列，各層提供唯一 `id`、`kind` 和 `frames` 陣列 |
| `layers[].kind` | `character`、`animal`、`prop`、`foreground`、`light`、`shadow`、`reflection` 或 `effect` |
| `layers[].frames[]` | 每格填 RGBA 圖的 `path`、`sha256` 和灰階 L 遮罩的 `mask`、`mask_sha256`。遮罩值是該像素容許的最大 alpha。隱藏時給全透明圖，固定前景可重用同一檔案 |

核准時另存清單原始位元組的 SHA-256 小寫十六進位值。渲染時傳入這筆已存紀錄，禁止從當前待驗檔案自動更新。從倉庫根目錄執行，將 `$approved` 設為已存值，輸出目錄必須尚未存在。

~~~powershell
python skills/potato-ai-layered-scene/scripts/compose.py manifest.json $approved out
~~~

工具拒絕雜湊不符、錯誤畫布、缺格、整幅授權及超出遮罩的 alpha。每格檢查未覆蓋區與底圖逐像素相同，再寫出 `000001.png` 起的序列與 `report.json`。可用[合成測試](scripts/test_compose.py)查看最小清單、遮擋順序和重算結果。

## 運鏡及交接

合成器只處理固定相機與全畫布圖層。推拉用高解析度底圖和固定變換。橫移先補齊各深度平面會露出的區域。環繞鏡頭先驗證代理幾何與投影，無法驗證時拆鏡。遮罩繪製、運鏡及色彩管理另行處理。

運鏡前依[底圖檢查](../potato-cg-acting/PLATE_LOCK.md)核對固定區及動作區內的細節。運鏡後對照使用同一相機參數渲染的乾淨參考。報告 `REVIEW_REQUIRED` 表示仍待[人工審片](../potato-human-review/SKILL.md)，由人確認輪廓、光影、接觸與節奏。
