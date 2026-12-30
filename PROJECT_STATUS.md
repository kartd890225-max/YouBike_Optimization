# YouBike V1.0 進度

TASK-002 依 [Final 符號](input/YouBike_V1.0_Model_Notation_Final.md) 和 [Final 模型](model/YouBike_V1.0_Mathematical_Model_Final.md) 開發。正式[距離矩陣與來源](input/distance_matrix.md)已納入，17 項 Python 測試通過，已生成 S1、S2 資料並以 CP-SAT 交叉求解。

[驗收紀錄與命令](model/TASK002_Acceptance.md) · [交叉求解比較](results/task002/comparison.csv)

雲端無 GAMS，仍待 GAMS 小例、正式編譯求解與最優性證明。S3 需兩個已證明的正最優值。停在 TASK-002。

加速版入口為 scripts/fast.py，搭配 model/fast.gms。21 項測試通過，Python HiGHS 與 SCIP 已驗證完整起始解。[最新比較](results/task002-fast/comparison.csv) 仍為限時可行解，待本機 GAMS 驗證及最優性證明。
