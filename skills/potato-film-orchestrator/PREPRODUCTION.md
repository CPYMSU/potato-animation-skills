# 從決定稿到差分表演

[製片入口](SKILL.md)仍以 A+B 為預設。新作先鎖角色與空間。對白、眨眼等需要表演時再加 D 差分。已核准片段保留，舊清單不強制補資料。

## 先做兩秒對白

把[範例](dialogue.json)複製到專案作 film.json。以下指令從本模組目錄執行。需 Python 3.10+、Pillow、FFmpeg 與 ffprobe。Blender 可選。

~~~sh
python scripts/studio.py plan movie/film.json --out movie/work
blender -b --factory-startup --python-exit-code 1 -P scripts/previs.py -- movie/film.json gate movie/work/gate.blend
python scripts/studio.py build movie/film.json --out movie/work --jobs 2
python scripts/studio.py locate movie/film.json --out movie/work --seconds 1.25
~~~

- 先 plan 即可取得 layout-gate.svg、plan.json 和進度頁。無需先畫圖。灰模命令須使用全新的 .blend 目的地。輸出的站位框方便各組對位，非交付原畫。設定圖、角色原畫和聲音沒有隨範例提供，按專案替換。
- 對照 designs 中的 references 和 rules，鎖定版本。這些是代理讀取的參考資料。程式檢查欄位和版本一致性，無法判斷畫中的人是否像設定稿。參考圖變更時升版，禁止沿用同名覆寫。所有分工使用同一份已凍結的清單與 SVG。
- 以同一構圖製作一張完整 A。保留原檔，工作副本將口眼下方清底。套用所有靜止差分時應還原核准外觀。眼皮要包含完整睫毛與眼線狀態。可沿用相同母版，不必把沒有差分的角色拆層。
- 兩秒共 48 格。口型軌按 12、6、3、6、21 換畫。眼睛軌睜 30 格、閉 3 格、再睜 15 格。兩軌共用 4 張差分與 1 張底圖。無需 48 張新圖。多鏡頭並行，單鏡由一位負責人整合。對白與表演節點依劇本調整，範例不含自動音素辨識。

## 資料契約

| 欄位 | 用法 |
|---|---|
| layouts | 共同畫幅採 size。horizon 為像素高度，lens_mm 為焦距，anchors 是絕對像素定位點。blocks 描述站位框。每次變更構圖改 ID |
| designs | 角色或服裝識別碼，含 version、references、rules。每張 cel 必須與軌道角色、版本、鏡頭 layout 一致 |
| master | 有差分時，母版資產和 shot 須同時指定同一 layout。不能混用舊 layers |
| cel | 含透明背景的 RGBA 圖或帶 swatch 的 L 灰階圖。peg 是圖內定位點。左上角為畫面定位點減 peg。整張圖須在畫框內 |
| palettes | 每個情境含多個 #RRGGBB 色鍵。shot.palette 決定情境。只改未引用色票不會重算畫面 |
| cels | 依序由後向前。每軌含 design、anchor、exposures。每段 asset 和 hold 必填，anchor 可覆蓋該段定位點。空段填 null。以整格跳換，不外插 |
| registered | plan.json 列出各鏡引用的設定、圖層位置與累積結束格。零起算，區間含起點不含終點 |

合成順序為工作母版、定位差分、受遮罩限制的氣氛效果、整體運鏡、分段編碼、總混音。B 的遮罩要避開動作經過的全部保護區。相同輸入沿用快取，定位、律表、使用中色票或素材修改會更新受影響鏡頭。改共用設定會使引用它的鏡頭重建，僅修改一鏡時另建版本。

## 審查界線

[作畫監督](../potato-animation-supervisor/SKILL.md)只對新增原畫做一次美術與劇本核對。程式負責欄位、尺寸、接點、幀數和檔案。定位點保證數值對齊，不保證畫在定位點上的內容正確。沒有對齊的圖或沒有清底的原畫應修正來源。禁止以貼片、拉伸、反覆重抽或全片逐幀驗收補救。作者看完整成片後按時間碼修正。
