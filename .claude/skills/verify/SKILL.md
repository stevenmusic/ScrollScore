---
name: verify
description: ScrollScore 固定驗收。改過 index.html、piano/、drums/ 之後,開 PR 或 push main 前跑;合併後確認網站更新。
---

# 固定驗收

在 repo 根目錄跑,約 2 分鐘。缺套件時先 `cd tools/audiotest && npm ci`(雲端環境有預裝的 playwright)。

```
git fetch origin main
node tools/audiotest/verify/verify.mjs              # 跟 origin/main 比
```

| 項目 | 通過條件 |
|---|---|
| 古典和鼓 | 固定樂譜的每個音(力度、時間、鼓實際打擊值)和踏板跟基準完全相同;piano/、drums/、聲音參數沒變 |
| 快慢平滑 | 非古典測試曲:速度線反向 ≤ 35%、相鄰兩拍最多加快 ≤ 5%(基準本來就超過時,不能比基準差) |
| 快的音不趕 | 密的拍子比中位數快 ≤ 4%、快速音相鄰差 p90 ≤ 5% |
| 載入 | 不比基準慢超過 25% + 0.3 秒(雲端 CPU 放慢 4 倍,**不是 iPhone 實測**,不要回報成手機秒數) |
| 頁面錯誤 | 0 |

- 選項:`--base <ref>`、`--score 某樂譜`(多檢查自己的譜)、`--skip-load`。
- **失敗就先修,不要改門檻讓它過。** 如果是這次本來就要改(例如明確要求改鼓或古典),在回報裡寫出哪幾項失敗、差多少、為什麼是預期的。
- 改到畫面時另外跑 `tools/audiotest/layout_check.mjs`、`human_check.mjs`;改到匯出時跑 `fast_export_check.mjs`(見 tools/audiotest/README.md)。
- 這個驗收不量音色好不好聽,也沒有真人比對;改演奏規則另外跑 `tools/audiotest/human_eval/run.py`。

## 合併後

```
git fetch origin main && node tools/audiotest/verify/verify.mjs --site
```

等網站換成 main 的版本(最多 8 分鐘)。通過才算完成。
