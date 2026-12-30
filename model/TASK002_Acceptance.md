# TASK-002 驗收紀錄

基準 work @ a3b270a。PR #1 於同步時為 open、未合併，main @ c5a41c3。依據 [Final 符號表](YouBike_V1.0_Model_Notation_Final.md) 與 [Final 模型](YouBike_V1.0_Mathematical_Model_Final.md)。歷史推導不進入程式。

## 可重現入口

Python 3.12 標準庫。從專案根目錄以 PowerShell 執行。正式輸入待補，以下檔名為預期位置。第一列為 km,A,B,C,D,E,B1,O，後七列首欄為起點，欄標為終點，含對角零與全部有向距離。來源需標明資料版本、路網或估計方式。不可代入未知距離。

```powershell
python -m unittest discover -s scripts -v
python scripts/run.py input/dist_km.csv --source "填入實際來源" --prepare
python scripts/run.py input/dist_km.csv --source "填入實際來源" --gams "C:\GAMS\54\gams.exe"
```

每次建立獨立 output/run-*，保留輸入、來源與 construction 構造重播。各情境生成 data.inc 和 bounds.csv。正式執行另存 solve.log、solve.lst、raw.csv，有解才重播產生 routes、events、final、crews 四個 CSV。routes 省略已驗證的終止自環。comparison.csv 記錄狀態、可行目標、最佳界、相對差距（分母為目標絕對值，下限 1e-12）、重算時間成本及當時已證明的參考值。模型狀態 8 僅作可行解。S3 只接受前兩次正常結束、模型最優、正目標、界差小於 1e-5 且重播相符的結果。

## 實作與安全界

GAMS 的 S、Evt、V 分別保留給集合，s、evt、v 改用 startAt、visitEvent、moved，dur 用 duration。所有非基地站 × 非初始位置 × 非初始事件均可能成立。限制式只生成這些組合及合法弧。無逐輛、時間格或營運上限。事件量由指派與唯一搬運量連動。S1、S2、S3 共用同一方程組，只切換時間、成本係數及安全界。

依 Final 第 5 節，構造 16 次作業共 200 min，V1 全程忙碌，V2、V3 待命。T0 為 200 加全程 km 乘 2.4，C0 為 T0 乘 1.74 CU/min。W 為 0.9 CU/min。時間、成本係數分別為 a、b 時，成本至少為 W 乘工期，因此不劣於構造的目標除以 a 加 b 乘 W 即得安全工期上界（分子取構造目標）。每次移動含作業至少 5 min 加最短合法移動時間。以有理數整除上界後加初始位置得到 RMax，三組全部操作數加一得到 EvtMax。連動時間差不超過 TBound，故 MTime 同值。輸出至 GAMS 時時間界向上取下一個浮點數。正式距離與來源缺失，尚無正式數值。

## 實測

雲端執行 `python -m unittest discover -s scripts -v`，以下各項均通過。合成矩陣僅用於單元測試。超容量案例初次因同站重疊提前被拒，錯開測試時序後確認由庫存限制拒絕。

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

雲端 PATH 查無 gams，無法確認版本與授權，未安裝。未執行 GAMS 小例、正式 S1/S2/S3 或等價求解，無求解紀錄或最優性聲明。待取得矩陣並在可用 GAMS 環境先測小例，再驗收正式情境。
