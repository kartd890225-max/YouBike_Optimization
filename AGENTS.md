# YouBike 開發規範

- Speed First。先讀 PROJECT_STATUS.md 與 input/YouBike_V1.0_Model_Notation.md，僅做指定任務。保留交接檔，衝突列入審查，新增符號與假設須分列並待核准。
- 集合、索引大寫，參數首字大寫並保留縮寫，變數小寫，括號索引。檢查 GAMS 不分大小寫的重名。BS 含 B1，P 從 1 起。統一 km、min、輛、空位個數與 CU。
- 本機 VS Code + PowerShell，根目錄 `C:\Peter\CYCU\115-1\Operations_Research\YouBike_Optimization`。使用者已確認 `C:\GAMS\54\gams.exe` 可解 LP、MIP。雲端使用 Python 3.12.14，不安裝 GAMS。
- 公式須有編號、LaTeX、中文名稱與意義、索引、單位。核對線性、守恆、中間容量、邊界與不可行案例。區分示例、驗算與實際求解，庫存差額不可當作借還需求。
- 交付前檢查差異，更新狀態與變更紀錄，只提交本次檔案，回報 commit 與未決事項。依審查節點停止。
