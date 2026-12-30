# V1.0 TASK-003

S3 依研究者最新決策，採 EXP003 最佳已知可行值 94.08 min、275.88208 CU 正規化，時間與成本各半。此設定取代歷史文件的全域最優參考值要求。原限制式不變。

[比較表](results/task003/comparison.csv) 的 S3 為通過逐列驗證及重播的 S1 起始方案，尚無正式求解 Gap。雲端無 GAMS。本機執行 `python scripts/fast.py --gams "C:\GAMS\54\gams.exe"`，預設 HiGHS、300 秒、10%。Colab 使用 `!python scripts/fast.py --prepare`。離線使用 `python scripts/fast.py --decode <S3原始CSV路徑>`。每次輸出至新建的 output/fast-*，以終端印出的路徑為準。
