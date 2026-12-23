# 300 Grand Compact 量測

錄音是付費音源(不可再散布),只能在有音源的電腦上執行;音源資料夾只讀,輸出放在 repo 以外的資料夾,不要 commit 錄音或單音輸出。

需要 Node 22、Chrome,在 `tools/audiotest` 執行 `npm i --no-save playwright@1.56.1`(不必下載瀏覽器),`CHROME` 指向 chrome 執行檔。

- `node samples.mjs <音源資料夾> <輸出資料夾>`:逐一解碼每個鍵 × 力度層 × 踏板的琴音,寫 `samples.tsv`(音量、起音位置、亮度、左右差),並列出:跟 index.html `compactVelocity` 表的差、比左右鄰鍵突然大/小聲或亮/暗的錄音。另寫 `keys.tsv`(每個鍵 × 踏板一列:前 1 秒音量、K 加權響度 kl、前四泛音 h1~h4,相對同層所有鍵中位數,12 層取中位)。加 `--fix` 先套用 App 的逐鍵修正 `compactKeyTone` 再量(輸出 `*-fix.tsv`)。
- `python3 fit_keys.py keys.tsv`(要 numpy):從 `keys.tsv` 算出 index.html `compactKeys` 的表,印在最後。`keys.tsv` 一定要用沒加 `--fix` 的。
- `node ab.mjs <音源資料夾> <輸出資料夾> <版本,版本…> [樂譜] [--sec N] [--space N]`:用不同 git 版本彈同一份樂譜(預設 `ballad.musicxml`),列出響度、各八度、左右差、跟前一版的差。
- `gen_ballad.py`:產生測試譜(自己寫的,沒有版權問題)。

## 第二輪:換層與放鍵聲
- `node layers.mjs <輸出資料夾>`:讀 `samples-fix.tsv`,每個鍵換力度層時音量/亮度跳多少(實際層差 − `compactVelocity` 的表),寫 `layers.tsv`
- `node releases.mjs <音源資料夾> <輸出資料夾>`:制音器聲、機械聲比琴音大多少、拖多長、哪些鍵突出,寫 `releases.tsv`
- `boot.mjs`:共用的頁面載入。都只寫數字,不存聲音
- `node export.mjs <輸出資料夾> > export.txt`:把 `layers.tsv`、`releases.tsv` 縮成幾行數字
- `python3 fit_layers.py export.txt`(要 numpy):算出 index.html 的 `compactLayerFix`(每鍵每層)、`compactDamperFix`(制音器聲),並列出修正前後的差
- `node export_tone.mjs <輸出資料夾>`:每個鍵的亮度、左右差、響度(12 層中位),看中頻與寬度哪些鍵突出

## 第三輪:中頻、亮度、左右寬度
- `node tone.mjs <音源資料夾> <輸出資料夾>`:照 App 實際播放(左右對齊、逐鍵修正之後)量每個鍵的高頻比例、左右差、前四泛音、衰減。取代 `export_tone.mjs`:那個的亮度用半八度頻帶,71 以上每 6 個鍵跳一格(83、89、95 看起來偏暗是假的),左右差也是對齊之前的
- `python3 fit_tone.py tone.txt`(tone.txt = `tone.mjs --nofix` 印的內容):算出 index.html 的 `compactToneFix`(亮度、左右差、1.5 秒與 3.5 秒音量,各修一半),stderr 印修正前後離鄰鍵超過 3 dB 的鍵數。不加 `--nofix` 再跑一次就是修正後的複測

`node pedal.mjs <音源資料夾|builtin> <輸出資料夾>`:每個音單獨彈,量放踏板/放鍵後音量怎麼收(踩 1 秒、踩 3 秒、不踩按 1 秒;一張表一種,跟放開前 0.1 秒比)。只印數字,中途的 WAV 量完就刪。`builtin` = 內建鋼琴,當比較基準。

第四輪結論:高音放開後的制音器聲、機械聲,單獨彈時量得到小突起,但在測試譜裡修正前後只差 −41 dB、各項統計一樣,聽不出來,所以沒有改聲音。

`node balance.mjs <音源資料夾> [樂譜]`:每個同時起音的旋律與伴奏,比「照力度想要的音量差」和「錄音實際的音量差」,列出伴奏蓋過旋律的地方、哪些鍵偏大偏小。用 `render.mjs` 的環境變數 `PROBE`(載入完執行一段程式就結束,不合成聲音)。只印數字。

`python3 fit_balance.py`(要 numpy):算 index.html 的 `compactBalance`(高低音平衡)。量到的數字寫在檔案裡。
