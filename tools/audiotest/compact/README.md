# 300 Grand Compact 量測

錄音是付費音源(不可再散布),只能在有音源的電腦上執行;音源資料夾只讀,輸出放在 repo 以外的資料夾,不要 commit 錄音或單音輸出。

需要 Node 22、Chrome,在 `tools/audiotest` 執行 `npm i --no-save playwright@1.56.1`(不必下載瀏覽器),`CHROME` 指向 chrome 執行檔。

- `node samples.mjs <音源資料夾> <輸出資料夾>`:逐一解碼每個鍵 × 力度層 × 踏板的琴音,寫 `samples.tsv`(音量、起音位置、亮度、左右差),並列出:跟 index.html `compactVelocity` 表的差、比左右鄰鍵突然大/小聲或亮/暗的錄音。
- `node ab.mjs <音源資料夾> <輸出資料夾> <版本,版本…> [樂譜] [--sec N] [--space N]`:用不同 git 版本彈同一份樂譜(預設 `ballad.musicxml`),列出響度、各八度、左右差、跟前一版的差。
- `gen_ballad.py`:產生測試譜(自己寫的,沒有版權問題)。
