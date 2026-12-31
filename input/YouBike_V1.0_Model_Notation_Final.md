# YouBike V1.0 — Model Notation（研究決策定案版）
2026-12-31｜中壢區 PBL｜靜態整合 MILP，尚未求解驗證。

## 集合與索引
|代號|English|中文|舉例|
|---|---|---|---|
|N|Nodes|全部節點|A,B,C,D,E,B1,O|
|S|Public Stations|公共站點|A 至 E|
|BS|Buffer Stations|中繼站|B1|
|O|Depot|基地子集合|O 節點；不存車|
|V|Vehicle Crews|車組|V1,V2,V3|
|R|Route Positions|路徑位置集合|1 至 RMax|
|Evt|Station Event Positions|站點事件位置集合|1 為初始，2 為第一事件|
|I,J|Node Indices|起訖節點索引|I=C,J=B|
|K|Crew Index|車組索引|K=V1|
|P|Route Position Index|車組位置索引|P=1 初始，2 第一站|
|L|Event Position Index|站點事件索引|L=2 第一批裝卸|

GAMS 不區分大小寫；O 集合與 O 元素可區分，避免另宣告同名符號。所有參數首字母大寫，既有縮寫保留；變數小寫。

## 基礎資料
|節點|名稱|Cap|Inv|最終庫存範圍|
|---|---|---:|---:|---|
|A|中和路|60|6|15–45|
|B|中原大學|99|0|25–74|
|C|後站|98|60|25–73|
|D|中原大學土木館|21|2|6–15|
|E|美樂路|17|13|5–12|
|B1|中繼站|20|10|0–20|
|O|基地|0|0|0|
公共站取自 2026-12-08 17:30:48 快照；C 使用有效容量。基地、中繼站及營運參數為研究假設。總車91、容量315。

## 參數
|代號|English|中文／單位|舉例|
|---|---|---|---|
|Cap(I)|Capacity|有效容量，輛|Cap(B)=99|
|Inv(I)|Initial Inventory|初始庫存，輛|Inv(C)=60|
|Br|Bike Ratio|最低借車比例|0.25|
|Er|Empty Dock Ratio|最低空位比例|0.25|
|MinB(I)|Minimum Bikes|最低車數|ceil(99×0.25)=25|
|MinE(I)|Minimum Empty Docks|最低空位|E 為5|
|Dist(I,J)|Distance|節點距離 km|Dist(O,B)，由輸入取得|
|SPD|Speed|速度 km/min|25/60|
|TT(I,J)|Travel Time|行駛分鐘|Dist/SPD|
|Load(K)|Load Capacity|車組容量|V1/V2/V3=8/6/4|
|Init(K)|Initial Load|初始載量|皆0|
|ORG(I,K)|Origin|初始位置映射|ORG(O,V1)=1|
|PT|Pickup Time|取車 min/輛|2|
|UT|Unloading Time|卸車 min/輛|2|
|ST|Setup Time|準備 min/次|3|
|Rate(K)|Operating Cost Rate|CU/min|1.2/1.0/0.8|
|Wr|Waiting Cost Ratio|待命比例|0.3|
|Alpha,Beta|Objective Weights|時間、成本權重|各0.5，和為1|
|TimeRef,CostRef|Reference Objectives|S1、S2 最佳目標值|實際求解後取得|
|RMax|Route Position Index Bound|安全路徑索引上界|由可行解推導，不固定10|
|EvtMax|Event Index Bound|事件索引上界|1+card(V)(RMax−1)|
|TBound|Safe Time Bound|求解技術時間上界 min|由可行解推導|
|MTime|Time Linking Bound|時間連動 Big-M|TBound|

## 核心及必要輔助變數
|代號|English|中文／型態|舉例|
|---|---|---|---|
|x(I,J,K,P)|Route Decision|路徑，二元|x(O,B1,V1,2)=1|
|y(I,K,P)|Vehicle Position|位置，二元|y(B1,V1,2)=1|
|pick(I,K,P)|Pickup Quantity|取車，非負整數|pick(B1,V1,2)=8|
|u(I,K,P)|Unloading Quantity|卸車，非負整數|u(B,V1,3)=8|
|q(K,P)|Vehicle Load|作業後載量，非負整數|q(V1,2)=8|
|dir(K,P)|Operation Direction|取1、卸0，二元|dir(V1,2)=1|
|s(K,P)|Service Start|作業開始分鐘，連續|假設10|
|f(K,P)|Service Finish|作業完成分鐘，連續|取8輛時29|
|tmax|Makespan|整體完成分鐘，連續|最後車組完成時間|
|evt(I,K,P,L)|Event Assignment|站點事件指派，二元|V1 的P2 為B1 的L2|
|ep(I,K,P,L)|Event Pickup|事件取車量，非負連續|指派時等於pick|
|eu(I,K,P,L)|Event Unload|事件卸車量，非負連續|指派時等於u|
|stock(I,L)|Event Inventory|事件後庫存，非負連續|B1 初始10取8後2|
|es(I,L),ef(I,L)|Event Start/Finish|事件開始／完成分鐘，連續|10、29|
|z|Solver Objective|GAMS 單一求解目標，連續|依情境切換|

事件量與庫存由整數裝卸及唯一指派保證整數，不必再宣告整數。事件索引不是時間期別。h(I) 可直接取最後事件庫存，無須獨立變數。

## 衍生值與結果指標（不另建求解變數）
|代號|English|中文|舉例|
|---|---|---|---|
|a(K,P)|Arrival Time|抵達時間|前站完成+行駛|
|t(K)|Completion Time|自身完成時間|f(K,RMax)|
|h(I)|Final Inventory|最終庫存|stock(I,EvtMax)|
|m(K)|Moving Time|行駛分鐘|各段TT加總|
|l(K)|Service Time|裝卸與準備分鐘|取8卸8共38|
|w(K)|Waiting Time|等待與待命分鐘|tmax−m−l|
|d(K)|Driving Distance|總里程 km|各段Dist加總|
|c(K)|Operating Cost|營運成本 CU|Rate×(m+l+Wr×w)|
|g(I),e(I)|Service Gaps|最終車數、空位缺口|合法解均0|
|z1,z2,z3|Objective Values|時間、成本、正規化綜合值|依目標公式計算|
|v(K,P)|Visit Expression|實際移動指示的線性簡寫|sum(I≠J,x)，非獨立變數|
|dur(K,P)|Service Duration Expression|作業時間線性簡寫|ST×v+PT×取+UT×卸|

移除 op；原 d(K,P) 改 dir，原事件 a 改 evt，避免命名衝突。所有車組（含未出勤）均計待命成本。
