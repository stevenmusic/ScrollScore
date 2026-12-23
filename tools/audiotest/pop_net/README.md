# 流行鋼琴演奏網路(NN_PERF)

目前在網站上**預設關閉**(NN_PERF.on = false),網址加 `?nn=1` 才用。

只看樂譜(音高、位置、速度),預測真人翻彈流行歌時每個音多大聲、每拍快慢、同時彈的音誰先誰後。只用在非古典的鋼琴。
資料:AILabs.tw Pop1K7(Hsiao et al.,zenodo 13167761,CC BY 4.0;1747 首 YouTube 流行鋼琴翻彈的自動轉譜)。資料不放 repo。

## App 用到的檔案
| 檔案 | 內容 |
|---|---|
| `velmodel.mjs` | 力度網路的 JS(特徵、TCN + 注意力、GRU 起伏) |
| `timing.mjs` | 速度、先後兩個網路的 JS |
| `app_glue.js` | 接進 App 的部分:設定 NN_PERF、樂譜 → 網路輸入、混合規則 |
| `inject.py` | 把上面三個 + 模型權重(int8 → base64)寫進 index.html 的 `/* NN_PERF 開始 */`~`結束` 區塊:`python3 inject.py 力度model.json tempo.json async.json`。**改了這裡的檔案一定要重跑**。目前的權重 = 專案檔案 pop_net_train/round3/(m_N64.json、tempo.json、async.json) |

## 重新訓練(train/;路徑寫死 /home/user/work,約 3~4 小時、4 核 CPU)
1. `build.py`:Pop1K7 → `pop.pkl`(每首的音、力度、對齊的拍)。測試曲 = `md5(曲名) % 10 == 0`(fold 0),驗證曲 = fold 1。
2. 力度 `vel/`:`prep.py`(去重複、資料增強:疏化、3/4、6/8、裁短)→ `train2.py`(老師模型)→ `gbt2.py`/`gbtpred.py`(樹模型)→ `teach3.py`(老師平均)→ `train2.py --teach`(濃縮成小模型)→ `export.py <tag> 1`。`jobs.sh` 會從存檔接著訓練。
3. 速度、先後 `timing/`:`fp.py` → `prepa.py`/`traina2.py`(速度)、`prepb.py`/`trainb.py`/`trainh.py`(先後)→ `export.py`;`ref.py` + `RUNTIME.md` 是執行規格。
4. 檢查 `app/`:`make_xml.py`(翻彈 → 樂譜)、`dump_nn.mjs`(App 用不同設定彈驗證曲)、`vscore.py`(跟真人比)、`spot.py`(單獨突出的音)、`regress.mjs`(古典、鼓逐位元不變、移調、改速度)、`mksyn.py`(3/4、6/8、弱起、反覆… 測試譜)。

訓練時一定要排除的:測試曲,以及跟測試曲是同一首歌的其他翻彈(`pop_exclude.txt`)。
Pop1K7 約一半是固定拍(像編曲軟體輸出),力度不一定是真人彈的:訓練時抽樣比例降到 0.2~0.3(全拿掉會過度擬合、全用會學到假的)。
設定(NN_PERF 的混合比例)只用驗證曲挑,測試曲只在最後看。

## 第二輪(2026-12-23):跟真人比、找弱點、再調
力度網路本身沒有再變準(加和聲、樂句特徵,驗證誤差都沒有進步),所以改的是「網路沒預測到的那部分」怎麼補:
1. `vel/r2/gen2.py`、`export2.py`:起伏改成有記憶。真人同一個音型再出現時,偏離平均的方式會重複(同樣的小節相關 0.73),以前的亂數每次都不同(0.08)。
   `python export2.py 舊model.json 新model.json` 只換 `ar`(24 個輸入),`vel/ref_export.py` 裡的 sample 是舊版(16 個輸入),執行規格以 gen2.ctx 與 velmodel.mjs 為準(兩邊差 < 1e-6)。
2. `app/judge.py`:訓練一個分類器分辨「真人 / App」(4 小節一段、拿掉小節平均、照歌分組交叉驗證);AUC 0.5 = 分不出來。它指出左右手差太多,`app/mid.py` 量各手。
3. `app/cons.py` 同樣小節彈得多像、`app/mel.py` 旋律相鄰音、`app/spd.py` 中途忽慢忽快。

## 第三~六輪(2026-12-23,使用者:「連續多輪優化」)
每輪都只用 38 首驗證曲(vs.txt)挑設定,最後用另外 38 首(vf.txt)確認一次。
- **第三輪:起伏換成逐音生成的小 GRU**(`vel/r3/`:gen3.py 32 項記憶、data.py、dec.py 訓練、smp.py 抽樣、export3.py、par3.py 檢查 JS = Python,差 < 4e-7)。照彈的順序,每個音看「前面的音實際比預期大聲多少」決定下一個音的分布。
  每個音的 NLL:舊的抽樣 0.346 → 混合分布 0.305 → GRU 0.25;拿掉記憶 0.356(記憶是主要來源)。用的是 N64。
- **第四輪:旋律不必永遠最大聲**。App 規則讓旋律一定比同時的每個音大聲;真人有 22% 的和弦不是這樣。NN_PERF.onTop 放寬,tau 0.7 → 1、line 1.3 → 1.15,太突出的音只留四成(lineTop)。
- **第五輪:找新資料、速度**。EMOPIA(Zenodo 寫 CC BY 4.0,作者 GitHub 寫不可商用)、PIAST(MIT / CC BY-NC 互相矛盾)、PianoCoRe / PERiScoPe / Aria-MIDI(NC)都不用。
  速度:真人樂譜看不出來的快慢,同樣的小節再出現時只有約 0.36 會重複,其餘是慢慢飄。加進去(`timing/r5/`)速度裁判 0.95 → 0.85~0.91,但跟真人的相關變低(0.333 → 0.277~0.316)、忽快忽慢變多,**沒有採用**。
- **第六輪:更嚴格的逐音裁判**(`app/ncrit.py`:看每個音跟前後、和弦裡、另一手、上一小節同一個音的關係)。逐條關掉 App 規則後,把三個保護放寬到真人九成以內:onTop −5、bassOct 3(八度低音可以比上面大 3)、accUp 5 / accDown 7(只在網路開著時)。
- 確認(38 首沒挑過的;原本 → 第二輪 → 現在):judge 0.924 → 0.817 → 0.638、ncrit(4 小節)0.982 → 0.961 → 0.781(0.5 = 分不出來);
  每小節相關 0.533 → 0.738 → 0.738、全部音 0.496 → 0.657 → 0.643、小節內 0.519 → 0.596 → 0.562(起伏照真人的大小加滿,一定會掉一點);特別突出的音不比真人多(`app/outl.py`)。
- 還差的:每小節大小聲起伏 App 10.3 / 真人 6.0(使用者選的動態,不動)、小節速度起伏 1.5% / 3.1%。
