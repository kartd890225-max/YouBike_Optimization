# TASK-002 驗收紀錄

基準 work @ a3b270a。PR #1 於同步時為 open、未合併，main @ c5a41c3。依據 [Final 符號表](YouBike_V1.0_Model_Notation_Final.md) 與 [Final 模型](YouBike_V1.0_Mathematical_Model_Final.md)。歷史推導不進入程式。

## 可重現入口

Python 3.12 標準庫。從專案根目錄以 PowerShell 執行。正式輸入見[距離來源](../input/distance_matrix.md)。第一列為 I,A,B,C,D,E,B1,O，後七列首欄為起點，欄標為終點，含對角零與全部有向距離。來源需標明資料版本、路網或估計方式。不可代入未知距離。

```powershell
python -m unittest discover -s scripts -v
python scripts/run.py input/distance_matrix.csv --source "原研究簡報第9頁「設施間距離參數」，直線距離 × 1.3，km" --prepare
python scripts/run.py input/distance_matrix.csv --source "原研究簡報第9頁「設施間距離參數」，直線距離 × 1.3，km" --gams "C:\GAMS\54\gams.exe"
```

每次建立獨立 output/run-*，保留輸入、來源與 construction 構造重播。各情境生成 data.inc 和 bounds.csv。正式執行另存 solve.log、solve.lst、raw.csv，有解才重播產生 routes、events、final、crews 四個 CSV。routes 省略已驗證的終止自環。comparison.csv 記錄狀態、可行目標、最佳界、相對差距（分母為目標絕對值，下限 1e-12）、重算時間成本及當時已證明的參考值。模型狀態 8 僅作可行解。S3 只接受前兩次正常結束、模型最優、正目標、界差小於 1e-5 且重播相符的結果。

## 實作與安全界

GAMS 的 S、Evt、V 分別保留給集合，s、evt、v 改用 startAt、visitEvent、moved，dur 用 duration。所有非基地站 × 非初始位置 × 非初始事件均可能成立。限制式只生成這些組合及合法弧。無逐輛、時間格或營運上限。事件量由指派與唯一搬運量連動。S1、S2、S3 共用同一方程組，只切換時間、成本係數及安全界。

依 Final 第 5 節，構造 16 次作業共 200 min，V1 全程忙碌，V2、V3 待命。T0 為 200 加全程 km 乘 2.4，C0 為 T0 乘 1.74 CU/min。W 為 0.9 CU/min。時間、成本係數分別為 a、b 時，成本至少為 W 乘工期，因此不劣於構造的目標除以 a 加 b 乘 W 即得安全工期上界（分子取構造目標）。每次移動含作業至少 5 min 加最短合法移動時間。以有理數整除上界後加初始位置得到 RMax，三組全部操作數加一得到 EvtMax。連動時間差不超過 TBound，故 MTime 同值。輸出至 GAMS 時時間界向上取下一個浮點數。正式上界見下表。

## 實測

雲端執行 `python -m unittest discover -s scripts -v`，以下各項均通過。含合成小例及正式矩陣，共 17 項。超容量案例初次因同站重疊提前被拒，錯開測試時序後確認由庫存限制拒絕。

| 測試 test_ | 實際結果 |
|---|---|
| empty_unload | 拒絕空載卸車 |
| overload | 拒絕超載 |
| mixed | 拒絕同次取卸 |
| zero | 拒絕無作業移動 |
| restart | 拒絕終止後重啟 |
| overlap | 拒絕同站重疊 |
| negative_then_legal | 拒絕中途負庫存 |
| over_capacity_then_legal | 拒絕中途超容量 |
| order | 接受跨車組 P 倒序且 L 正確 |
| idle | 重算兩組待命費相符 |
| e | E 合法區間 5 至 12，構造終值 12 |
| terminal | 拒絕末載非零 |
| conservation | 91 通過，多一輛拒絕 |
| bounds | 三情境零距離、正距離、整除邊界符合安全界 |
| s3_guard | 缺參考值時拒絕 S3 |
| prepare | 暫存目錄成功生成兩份 include、16 筆路線，拒絕缺列矩陣 |
| official_matrix | 49 格、對稱、對角、單位換算、正式安全界均相符，刻意破壞對稱時拒絕 |

雲端 PATH 查無 gams，無法確認版本與授權，未安裝。未執行 GAMS 小例及正式編譯求解。

## 正式距離與上界

已執行上列測試與 --prepare。七個節點列欄一致，21 對距離相等，對角皆零。依研究者提供的 km 單位，O 到 C 的 2.51 km 換算為 6.024 min。最短弧 C 到 E 為 0.09 km，最短作業含移動為 5.216 min。Final 單車組構造通過重播，27.2 km、65.28 min 行駛、200 min 作業，T0 為 265.28 min，C0 為 461.5872 CU。

| GAMS 情境 | RMax | EvtMax | TBound 與 MTime（min） |
|---|---:|---:|---:|
| S1 | 51 | 151 | 265.28 |
| S2 | 99 | 295 | 512.874666… |

## Python 獨立交叉求解

另於隔離環境安裝 OR-Tools 9.14.6206。以下命令使用空白輸出目錄名，每情境 35 秒，四個工作執行緒。平行搜尋的路線與界可能隨執行而變化。

```sh
python -m pip install ortools==9.14.6206
python scripts/crosscheck.py output/verified --seconds 35
```

- CP-SAT 以一分鐘 125 個整數單位精確表示時間，不建立時間格。給定路線與站內順序後，最早開始時刻由前驅完成時間與行程決定。全部時長都能整除成此單位，左移不增成本與工期，因此保留最優值。
- 站內每次作業各有唯一前驅與後繼（含首尾）。同站僅允許一條鏈，正作業時間排除環，沿鏈傳遞庫存。獨立重播再依時間還原 L。裝卸由有號載量差決定，不允許同次雙向。
- 首輪取得一組通過重播的 98.08 min、275.88208 CU 可行解，作為第二輪 PLAN 的起點與目標上界。S1 每組忙碌時間不超過此工期。S2 的成本至少為各組自身忙碌分鐘乘以該組的 0.7 倍費率加 0.9 的合計係數。分別除以 5.216 min 取整得到 comparison.csv 的各組操作數上界（不含初始位置）。此推導只排除無法改善構造的方案，未改動 GAMS 安全索引。
- A、B、D 至少淨補 9、25、4 輛。全體至少取卸 76 輛次、取車 5 批、卸車 7 批。作業至少 188 分鐘，另加至少一次基地出發及 11 段最短移動，合計至少 196.328 忙碌分鐘。工期至少為其三分之一。成本展開後，各組忙碌係數為 0.84、0.70、0.56，工期係數為 0.9。以工期分攤 0.16、0.30、0.44 至各組忙碌時間，得總成本至少 196.328 CU。

### 第二輪結果

[比較表與逐情境 CSV、solve.txt 搜尋日誌](../results/task002/) 已保存。兩組 CP-SAT 狀態均為 FEASIBLE，達到時限，通過獨立重播與輸出核對。相對差距為可行目標與下界之差除以可行目標。

| 情境 | 可行目標 | 最佳下界 | 相對差距 | 工期 min | 成本 CU |
|---|---:|---:|---:|---:|---:|
| S1 | 94.08 | 65.448 | 30.43% | 94.08 | 277.7936 |
| S2 | 275.88208 | 196.328 | 28.84% | 98.08 | 275.88208 |

兩者皆未證明最優。S2 保留起始方案。未將任何可行值當作正式參考值，未執行 S3。GAMS 求解與授權狀態仍待本機驗證。
