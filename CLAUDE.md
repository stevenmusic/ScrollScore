# ScrollScore 專案規則

- 彈成什麼樣(好聽的標準、哪些不能動):[PRODUCT.md](PRODUCT.md)。跟這份文件裡的舊記錄衝突時,以 PRODUCT.md 與較新的決定為準。
- 改完跑固定驗收:`.claude/skills/verify/SKILL.md`。

## 技術棧

- 單檔 HTML,OpenSheetMusicDisplay (OSMD) 2.0.0 渲染 MusicXML;Web Audio API 合成鋼琴、鼓
- 取樣:piano/(Accurate-Salamander)、drums/(Naked Drums)、guitar/;程式庫先讀 vendor/,讀不到才退回 CDN
- 匯出影片:WebCodecs 快速匯出,不行才用 MediaRecorder 即時錄影
- App:app/(Capacitor),網站:GitHub Pages(main)

## 歷史紀錄:動哪一塊,先讀哪一個檔案

原本寫在這裡的完整紀錄(每條規則的原因、量測數字、踩過的坑、參數)都原文搬到 `docs/history/`。下面的「現行規則」只是摘要。
**改某一塊之前先讀對應的檔案**;檔案很大,先 `grep` 函式名或參數名,只讀那幾條。其他地方寫「見『某某』」的,在 docs/history 裡 grep 標題。

| 要動什麼 | 讀 docs/history/ |
| --- | --- |
| 鼓的聲音、混音、母帶、鼓組面板 | drums.md |
| 匯入(MusicXML、Guitar Pro)、鼓譜記譜、符桿方向 | import-notation.md |
| 內建鋼琴取樣、力度文字、基本力度 | piano-builtin.md |
| 自己的音源(?pro):SFZ、300 Grand、撥弦 | user-piano.md |
| 鋼琴音色、母帶、響度、殘響、踏板共鳴、力度曲線 | piano-mix.md |
| 吉他 | guitar.md |
| 匯出影片、iPhone 匯出的坑 | export-video.md |
| 樂譜大小、播放軸、鍵盤版面 | screen-layout.md |
| 時間軸、彈性速度、古典/非古典、段落、裝飾音、踏板 | performance-basic.md |
| 流行鋼琴力度規則與真人校正 | performance-pop.md |
| 演奏網路(NN)、快慢、踏板網路、技巧、EXPR | performance-nn.md |
| 快速音型、律動、和弦先後、觸鍵變化 | performance-timing.md |
| 排版:隱藏記號、圓滑線、避讓、載入錯誤、排版檢查 | engraving-1.md |
| 排版:Bravura、延音線、力度對齊、和弦名稱、段落框 | engraving-2.md |
| 快取、響度標準化、排程、測試工具、設定面板、頂欄、封面、審查修正 | app-ui.md |

有新的紀錄就加在對應的 docs/history 檔案;只有「以後一定要照做」的規則才寫進本檔,寫一兩行。

## 現行規則

### 聲音與演奏
- **鼓凍結**:取樣、力度、人性化、混音、銅鈸長度、播放行為都定案。使用者回報具體問題(哪一首、哪裡、聽起來怎樣)才改。不混用不同鼓組取樣;鼓的殘響雜訊用固定種子(不要 Math.random);drums/ 銅鈸已補尾巴,跟 drum-samples repo 不同
- **鋼琴音色凍結**(取樣、混音、殘響、母帶):回報具體問題或明確要求才改
- **演奏表情**(力度、快慢、踏板、觸鍵、技巧)開放持續改進,只限非古典鋼琴;**換網站預設彈法前要使用者同意**
- 網站預設(非古典):演奏網路的力度 + 踏板網路 + 鋼琴技巧 + 兩手配合 + 樂句弧線快慢(POP_ARC)+ 整句漸強漸弱與表情記號(EXPR)+ rubato(左手穩、旋律推拉)。快慢網路只在 ?nn=1,POP_LINE 只在 ?line=1 / ?nn=1。回舊做法:?nn=0(也關 EXPR)、?hands=0(也關 rubato)、?arc=0、?expr=0、?rubato=0
- 改動要是看樂譜結構的通用規則,不針對某首歌、某小節寫死。古典不受流行演奏改動影響(改完用固定驗收逐位元確認);顯示與排版的修正所有樂譜都套用
- 照譜彈:不加譜上沒有的音;譜上的踏板、速度、力度記號照做
- 重建取樣要用同一套處理(piano/build/pf_build.py、stereo_fix.py);重做取樣要重跑 xlag.py
- 內建鋼琴音色改了:重跑 tools/audiotest/tone_ref.mjs,把參考表貼回
- DynamicsCompressor 參數改了要重測 makeupDb;換殘響 IR 要在 App 裡量回送響度校正
- 取樣檔重新產生:SAMPLE_CACHE 版本號一定要加一
- 改 tools/audiotest/pop_net/ 的檔案要重跑 inject.py;改演奏模型特徵,JS 與 Python 一起改並重訓(彈性速度:rubato_features.mjs、rubato_train.py)
- 訓練只用可商用授權的資料,非商業授權的先問;測試用的 MAESTRO、ASAP、GMD、翻彈資料不放 repo
- 使用者的商業音源只讀他自己的檔案,不能放進網站或 App
- 已決定不要的東西不要加回:「圓滑/踏板」播放開關、空間感滑桿、踏板聲滑桿、音符頭發亮(NOTE_GLOW 關著)、封面大小選項
- **iPhone/Safari 不用 AudioWorklet**(會有雜訊),只用原生節點

### 樂器與授權
- 只保留鋼琴、吉他、鼓組;吉他目前不在樂器選單(授權與缺音),guitar/classical/ 不能刪(HarmonyMap、HarmonyHands 從這裡讀)
- 新增音色或程式庫要加到「關於與授權」並查授權可否商用(Pettinhouse 等禁止上傳伺服器的不能用)

### 畫面與匯出
- 樂譜、匯出的位置照使用者選的靠上/置中/靠下,不要自作主張改;播放時樂譜不加額外的滑動
- 長中文句子用 setPhrasedText() 的「|」標換行點;檢查 tools/audiotest/text_wrap_check.mjs
- 對話框 CSS 注意共用規則的順序;新 HTML 頁面要加 -webkit-text-size-adjust:100%
- 使用者選定的樣子:文字按鈕圓角方形(--radius-btn)、只有圖示的圓形;幾選一用 .ios-seg 分段鈕;改版面細節前看 app-ui.md、screen-layout.md
- 匯出方式 EXPORT_MODE = { fast: true, loudnessPrepass: true };鼓的匯出維持約 −15.3 LUFS,不追 −14;匯出的直式鋼琴影片不畫鍵盤
- 鼓譜記譜規則目前停用(DRUM_ENGRAVING_RULES = false),照原檔排版
- 測試鼓譜照 Weinberg/PAS 與 MuseScore 4 預設鼓組記譜(細節見 app-ui.md「測試鼓譜的記譜規則」)

## 上架 App Store(2026-10)
- 包裝:app/(Capacitor 8.5.3,說明見 app/README.md,App Store Connect 填寫內容見 app/APP_STORE.md)。npm run build(build-www.mjs)把 index.html、privacy.html、support.html、vendor/、samples/、piano/、drums/ 複製到 app/www(不放 guitar/、tools/、build/ 腳本,約 226MB);ios/ 是 cap add ios 產生的專案,Info.plist 加了 NSPhotoLibraryAddUsageDescription(存影片到相簿,沒有會當掉)、ITSAppUsesNonExemptEncryption false、arm64;AppDelegate 設 AVAudioSession .playback(靜音開關)。編譯送審要在 Mac 上用 Xcode
- 本地原生外掛 AudioRoute(2026-10,手機喇叭偵測;app/ios/App/App/AudioRoutePlugin.swift + ScrollScoreViewController.swift):詳見「母帶處理第二版」的 D;只讀 AVAudioSession 目前路由,不用隱私權清單的必要理由 API,PrivacyInfo.xcprivacy 不用改。沒在 Mac 編譯過,改動 ios/ 後要實測
- 隱私權清單(2026-10):ios/App/App/PrivacyInfo.xcprivacy(已加進 Xcode 專案的 Resources)= 不追蹤、不收集資料、FileTimestamp C617.1。Capacitor 本身有附,但 @capacitor/filesystem 8.1.5(stat 會讀檔案建立/修改時間)和 @capacitor-community/media 9.1.0 都沒附,Apple 掃到必要理由 API 沒宣告會退件(ITMS-91053)。新增原生外掛要檢查它有沒有附、用到哪些必要理由 API
- App 圖示:使用者畫的 logo(app/assets/logo-original.png),make_icon.py 把四個角的白色補成背景漸層、裁成 1024 RGB(iOS 自己裁圓角,圖不能先畫圓角/白邊);啟動畫面 splash.svg
- window.IN_NATIVE_APP(Capacitor 原生環境):不載入 Google Fonts(用系統字型,隱私權政策寫 App 版不連外部字型)、匯出標題不抓字型
- 程式庫先讀本機 vendor/(OSMD 2.0.0、JSZip 3.10.1、alphaTab 1.8.4,跟 npm 同一份,附授權檔),讀不到才退回 jsDelivr;App 離線可用、不從網路下載程式碼(審核規則 2.5.2)。升級程式庫要同時換 vendor/ 檔案與 CDN 網址
- iPhone 靜音開關:ensureAudio() 設 navigator.audioSession.type = "playback"(Safari/WKWebView 17+)
- 匯出影片:deliverExportedVideo()——App(有 Filesystem + Media 外掛)直接存相簿:saveVideoToPhotosNative() 把影片分 3MB base64 寫到 Cache 的 exports/、Media.saveVideo、刪暫存檔,showShareOverlay 顯示「存到照片中 → 已存到照片」(另有「分享」);失敗時退回分享。網頁版 iOS(navigator.canShare 支援檔案)跳 #shareOverlay,使用者點「儲存影片」才呼叫 navigator.share(一定要在點擊當下);其他平台照舊 <a download>。外掛:@capacitor/filesystem 8.1.5、@capacitor-community/media 9.1.0(app/package.json)
- 設定面板最下面「關於與授權」(#aboutCredits):CC BY 要求在使用者看得到的地方標示來源與「有修改」;鋼琴、鼓、音樂廳殘響、OSMD/VexFlow、alphaTab、JSZip、演奏參考資料(ASAP、MAESTRO、GMD)。新增音色或程式庫要加在這裡。彈性速度模型是用 ASAP(CC BY-NC-SA 4.0)訓練的 200 棵決策樹,不含原始資料,依 CC 的立場訓練通常不算改作,風險低
- support.html:支援頁(中英;快速開始、匯出影片、常見問題、聯絡信箱 steventsaimusic@gmail.com;使用者決定的折衷:不主動要求樂譜檔,只說「可以選擇附上,只用來重現問題、處理完刪除、不分享或用在其他地方」,避免讓人覺得要拿他們的譜,也保留修問題的管道),App Store 支援網址 https://stevenmusic.github.io/ScrollScore/support.html(審核規則 1.5 要求支援網址有聯絡方式);設定面板「關於與授權」有連結。App 行為改了(按鈕名稱、匯出流程、常見問題)要同步改
- privacy.html:隱私權政策(中英),網址 https://stevenmusic.github.io/ScrollScore/privacy.html。App 不收集任何資料(App 隱私選「不收集資料」);使用者主動寄信(含自願附上的檔案)只用來回覆與處理問題、附件處理完刪除,隱私權政策與支援頁說法要一致;有新增連線或資料處理要同步改
- 範例樂譜:開始畫面一排按鈕(小星星內建在 SAMPLE_MUSICXML;歡樂頌、搖滾鼓、放克鼓在 samples/,build_samples.py 產生,標題 {{TITLE}} 依語言替換)。網路上的 MusicXML 多半有排版版權、ASAP 不可商用,所以範例都是自己寫/產生的

## 合作方式(使用者要求,2026-10)
- **回覆一律用中文**(使用者要求,2026-10):跟使用者的說明、回報、每次更新的條列都用中文
- **所有改動都要是通用規則(使用者要求,2026-10:「記得所有改動未來要套用到所有非古典歌曲」)**:使用者用某一首歌(例如〈甲乙丙丁〉)回報問題時,找出背後的通用原因、寫成看樂譜結構判斷的規則,任何非古典歌曲自動套用;不能針對某首歌、某個小節或某個音寫死。古典曲(classicalProbInfo().p ≥ 0.5)不受影響,除非改的是顯示/排版(那些對所有樂譜都套用)。〈甲乙丙丁〉的小節號只寫在註解與這份文件當測試結果
  - 套用範圍(2026-10 使用者:「古典歌曲也要(如果是通用改動)」):**古典也套用**——和弦記號的和聲安排(張力、樂句弧線、會解決的倚音加重、局部扣平均;有 <harmony> 就用,不分風格,古典譜很少有)、旋律凹處放輕 melodyDip(所有曲子;古典另外保留「跟前 8 個旋律音比」的起伏,非古典用 popMelodyContour)、段落內往高潮推 + 重複樂句更投入 sectionShapes(有段落記號就用)、小調判斷、演奏順序的段落、所有顯示排版的修正。**只用在非古典**(風格本身不同,不是漏掉):旋律 +4/伴奏 −3 與段落力度表(POP909 量的)、右手單音音型內聲部 isInnerSingle 與左手夾心音 isLHFiller(古典的分解和弦/對位會把真的旋律音判成伴奏)、左手手指延音(巴哈對位會糊,測過)、彈性速度只放慢不加快、結尾 11 項特徵(古典照使用者要求用「曲尾照旋律線條」pianoEndContour)。實測 melodyDip 對古典:莫札特 K331-3 484/2844 個音變輕(平均 −0.8)、巴哈 BWV846 右手分解和弦較低的音變輕(198/549,平均 −2.5,最多 −10)、蕭邦敘事曲 910/5156(−0.9)
- **不要全部照做,有疑慮先討論**:使用者的要求如果有缺點、有更好的做法或會影響其他功能,先說明理由與建議(可以給折衷方案),讓使用者決定後再改;沒有疑慮的就直接做

## Git 流程
- 所有改動完成後直接 commit 並 push 到 main，不用先問我
- 走 PR 的話,檢查(固定驗收)過就合併,不必再問(使用者 2026-12-24:「以後PR一律合併」)
- **每次都要 push 到 main(使用者 2026-11 再次強調:「每次都要記得push到main」)**:網站(GitHub Pages)只讀 main。工作環境指定了別的分支(例如 claude/…)時,照樣在那個分支開發、push,**同一次一定也 push 到 main**(git push origin HEAD:main;main 有別人的新改動時先 fetch、合併、處理衝突再推)。2026-11 曾經只推分支、沒推 main,使用者開網頁聽到的一直是舊版

## 絕不能做的事
- 不要把單檔拆成多檔案，除非我明確要求（PWA部署依賴單檔架構）
- 改 OSMD 版本前先確認 CDN 版本號存在且穩定

## 已知踩過的坑
- OSMD 1.8.4 的 cursor 不會處理反覆記號，2.0.0 版本才支援
- 移調要先設定 osmd.TransposeCalculator 再設 osmd.Sheet.Transpose，否則不會生效
- 移調(transposeMusicXML,2026-10 使用者回報 F## 與 F# 同小節時 F# 被寫錯):① 新調號超過 ±7 換等音調時,音符拼法要用同一個五度圈位移量(以前調號換了、音符沒換:5 升降半音變 2 降調號 + E##、F###);每個調號區段各自算 ② OSMD 對移調後的臨時記號常算錯(G# 後的 G 不畫還原、F## 後的 F# 不畫升),所以每小節照「同譜表、同八度、同字母,跟調號/前一個音不同才寫」重寫全部 <accidental>,跨小節延音線接過來的第一個音不寫,原檔的提醒用臨時記號保留(換成新符號)。③ 重升/重降移調後變成三升/三降時改寫成相鄰字母的等音(F### → G#)。檢查:15 個調 × ±12 半音 + 隨機雙譜表/和弦/中途換調,OSMD 畫出來的臨時記號 0 錯、音高全部 = 原音 + N
- −/＋/↺ 按鈕(移調 #transDown/#transUp/#transReset、速度 #tempoDown/#tempoUp)用 SVG 線條圖示(.btn-ico,16×16、stroke currentColor),不用文字符號(使用者 2026-10:「移調箭頭怎麼沒有在方框的中間」——↺ 在 iPhone 借別的字型、偏上偏右,各平台位置都不一樣)
- 移調旁的 ↺(#transReset,使用者要求 2026-10):一鍵回到原調;**一直顯示、原調時變暗(disabled)**(使用者要求:不要隱藏,按鈕位置不要跳動)。−/＋/↺ 一樣大(32px,觸控 36px;以前照字寬,− 比 ＋ 窄),#transVal 固定寬 4.6em(「原調」「+11 半音」「Original」同寬)。寬 < 380 樂器選單與移調那組換兩列(移調那組固定 200px)。以前的寫法:注意 .btn 的 display 會蓋掉 hidden 屬性,要寫 #transReset[hidden]{display:none}(第一版漏掉:原調時也一直顯示、320 寬超出面板,layout_check 抓到);寬 < 360 有移調時選單自己一列(:has)
- 匯出影片時 SVG 點陣化要切成4000px的tile，避免iOS canvas尺寸限制

## 所有工具共用的規則(使用者要求,2026-10;FingerDrill、ScrollScore、HarmonyMap、HarmonyHands、BackingTrack、SightScore、LessonNotes、LoudNorm 都一樣)
- **版面要適配所有尺寸**:折疊機 280、SE 320、各種手機直式與橫式、iPad 直橫、筆電、桌機、1080p。
  沒有橫向捲動、元素不超出畫面、按鈕文字不被截斷、點擊區域至少 28×28、頂欄品牌名與按鈕不重疊、底部固定列不蓋住內容。
  改了畫面就用 Playwright 逐一尺寸檢查(做法可照抄 FingerDrill 的 `tools/test/layout.mjs`,19 種尺寸)
- **模擬真人操作,確認沒有 bug**:觸控隨機點、連點、按住、拖曳、旋轉螢幕、重新整理、切語言/主題、播放中做別的事……
  每一步檢查狀態一致、沒有 console 錯誤(做法可照抄 FingerDrill 的 `tools/test/human.mjs`,換幾個隨機種子跑)
- **每次更新(每次 push)都用中文條列說明改了什麼、為什麼改**
