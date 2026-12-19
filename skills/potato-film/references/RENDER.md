# 離線渲染與交付

## 時間和畫面

每秒 24 格。全片格號從零起，每鏡插幀表從 1 起。第一格的時間為 0。全片 30 秒應有 720 格，最後一格從 719/24 秒開始，結束於 30 秒。時間戳以整數或有理數計算。切鏡前後各看 12 格，不跨鏡補間。片內逐格標記若用 ASS，開始與下一格的結束邊界一律按整數向下取整到百分之一秒，從實際燒錄影像反查。靜態顯示與播放中的時間指示分開驗證。

| 用途 | 規格 |
|---|---|
| 角色原畫 | 保留原色與透明度的 PNG，原圖獨立封存 |
| RIFE 輸入 | 先合成到同尺寸不透明 RGB8 工作格。保留需要後加的環境特效 |
| 精剪母版 | 3840×2160，ProRes 422 HQ，10 bit，PCM 24 bit 48 kHz |
| 觀看版 | H.264 High，AAC，BT.709，色度 4∶2∶0。桌面字幕版與乾淨版、無字幕 UHD、行動字幕版分開標記 |
| 字幕 | 依對白切句，乾淨版附繁中及英文 SRT |

像素較小的原畫可作 UHD 合成。分開記錄來源畫素和輸出畫布。V1 保持原檔不變。獨立工作區內每鏡每版另開輸出目錄，母版、預覽、快取和模型都不進遊戲或 Git。

## 合成與重現

輸出由鏡號、固定種子、格號、素材版本和參數決定。先等待圖、字體及聲源就緒，缺件即記錄並停該鏡。對相同輸入重算後按像素和來源雜湊核對。使用遊戲畫面的鏡頭才需無存檔的獨立片場頁，用固定的模擬物件、攝影機、光照及縮放，不啟動輸入、網路、收據、電臺、HUD 或自動畫質降級。用 seek 設定時間並逐格匯出，不靠即時錄屏。

RIFE 的輸入和輸出由[部署手冊](../../potato-gpu-animation/WINDOWS.md)驗證。環境合成後再跑[逐格檢測](../../potato-cg-acting/SKILL.md)。編碼前後分開比較。無損工作格比對 SHA-256，有損影片逐格回讀時間、畫面、字幕和音軌。

## Windows 編碼參考

- 以 FFmpeg 7.1 為例，H.264 可用 h264_nvenc、High、p5、hq、VBR、CQ 15，行動版 CQ 19，GOP 48。RGB 工作格輸出時轉成 BT.709 有限範圍，檢查像素值、容器與位元流的色彩標示。
- ProRes 使用 prores_ks profile 3，畫素格式 yuv422p10le。字幕僅加入指定副本。先解碼第一格與完整檔案，核對影片及音訊的 SHA-256，聲音另查雙聲道、起訖採樣、真峰值和整合響度。
- 如 ProRes 位元流已正確標記而 MOV 容器缺少明確的原色和轉換函數，先查兩者的實際值。只有確定資料本身已為 BT.709 時才可使用下列無重編碼的重新封裝。若影像色域錯誤，回到合成修正。保留原始母版，在新檔核對 colr/nclc 三值皆為 1 及解碼後兩條流雜湊完全相同才換檔。

~~~powershell
ffmpeg -nostdin -n -i "$job/master.mov" -map 0:v -map 0:a -c copy -bsf:v prores_metadata=color_primaries=bt709:color_trc=bt709:colorspace=bt709 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +write_colr+faststart "$job/tagged.mov"
if ($LASTEXITCODE) { throw "remux" }
foreach ($file in 'master.mov','tagged.mov') {
  ffmpeg -v error -nostdin -i "$job/$file" -map 0:v -pix_fmt yuv422p10le -map 0:a -c:a pcm_s24le -f streamhash -hash sha256 -
  if ($LASTEXITCODE) { throw "decode $file" }
}
~~~

逐格定位用影片時間戳對齊已解碼畫面，再對照同格 PNG。速率改變和切換片源時取消舊回呼。播放格號僅供定位，瀏覽器可能預先排入待顯示畫面。逐格審看用[離線 PNG 比對](../../potato-cg-acting/SKILL.md)確認。
