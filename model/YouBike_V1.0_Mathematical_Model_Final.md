# YouBike V1.0 — Mathematical Model（定案規格）
2026-12-31｜一次性靜態整合 MILP｜尚未執行求解。

## 研究範圍
五公共站、一中繼站、一基地、三車組。無民眾借還、預測、滾動重解、排班或人為工時／里程／拜訪次數上限。站到站直達，每次實際拜訪必須裝卸至少一輛，單次只取或只卸；可重複拜訪。基地不存車，完成後原地停留且空載。同站批次作業不重疊，不同站可並行。25% 借車及空位門檻僅於整體完成時強制。全部車組待命計費。

## 簡寫與索引
P=2,...,RMax；L=2,...,EvtMax；事件僅 I∈S∪BS。P−1、L−1 為前一索引。v(K,P)=Σ_{I≠J}x(I,J,K,P)；dur(K,P)=ST v(K,P)+PT Σ_I pick(I,K,P)+UT Σ_I u(I,K,P)。兩者為線性表達式，不新增變數。

## 1 路徑與載量
初始固定 y(I,K,1)=ORG(I,K)，q(K,1)=Init(K)，s(K,1)=f(K,1)=0；P=1 不建立 x、pick、u、dir、evt 等作業變數。

- R1：Σ_J x(I,J,K,P)=y(I,K,P−1)。
- R2：Σ_I x(I,J,K,P)=y(J,K,P)。
- R3：v(K,P+1)≤v(K,P)（P<RMax）。自環僅為終止填補，不可重新出發。
- R4：固定 x(I,O,K,P)=0（I≠O）；基地 pick=u=0。基地無裝卸，因此不允許實際停靠基地；未出勤可留 O。
- R5：pick(I,K,P)+u(I,K,P)≤Load(K)y(I,K,P)。
- R6：v(K,P)≤Σ_I[pick(I,K,P)+u(I,K,P)]≤Load(K)v(K,P)。
- R7：Σ_I pick≤Load(K)dir(K,P)；Σ_I u≤Load(K)(1−dir(K,P))。
- R8：q(K,P)=q(K,P−1)+Σ_I(pick−u)，0≤q(K,P)≤Load(K)，q(K,RMax)=0。

x,y,dir 二元；pick,u,q 非負整數。R1/R2 由初始唯一位置歸納得到每期唯一弧及位置，不重複建立唯一性限制。R6 同時排除無作業停靠與自環裝卸。R7/R8 確保單向作業及全程車載合法。

## 2 站點事件與庫存
每個實際停靠對應一個站點批次事件。以下所有事件變數只對 I∈S∪BS 建立。

- B1：Σ_L evt(I,K,P,L)=Σ_{J≠I}x(J,I,K,P)。
- B2：Σ_{K,P}evt(I,K,P,L)≤1。
- B3：Σ_{K,P}evt(I,K,P,L+1)≤Σ_{K,P}evt(I,K,P,L)（L<EvtMax）。避免事件空洞。
- B4：Σ_L ep(I,K,P,L)=pick(I,K,P)；Σ_L eu(I,K,P,L)=u(I,K,P)。
- B5：ep+eu≤Load(K)evt；ep,eu≥0。
- B6：stock(I,1)=Inv(I)；stock(I,L)=stock(I,L−1)+Σ_{K,P}(eu−ep)。
- B7：0≤stock(I,L)≤Cap(I)；公共站 MinB(I)≤stock(I,EvtMax)≤Cap(I)−MinE(I)。

evt 二元。ep/eu 與 stock 可為連續：唯一指派及整數 pick/u 保證整數值。未用事件無搬運，庫存保持。基地庫存固定0，不建立事件。h(I)=stock(I,EvtMax)；h(O)=0。單向批次作業且同站不重疊，事件前後容量合法即保證批次內單調變化合法。

## 3 時間與順序
所有時間變數非負且≤TBound；TT(I,I)=0。

- T1：s(K,P)≥f(K,P−1)+Σ_{I,J}TT(I,J)x(I,J,K,P)。
- T2：f(K,P)=s(K,P)+dur(K,P)。
- T3：s(K,P)−f(K,P−1)≤TBound v(K,P)。自環時間凍結。
- T4：es(I,L+1)≥ef(I,L)；ef(I,L)≥es(I,L)；首事件 L=2，無初始事件作業時間。
- T5：−MTime(1−evt)≤es(I,L)−s(K,P)≤MTime(1−evt)；同樣連動 ef(I,L)−f(K,P)。每個雙邊式拆成兩條線性式。
- T6：tmax≥f(K,RMax)。

未使用事件時間可取前一事件完成時間，不影響車組。抵達 a 由前站完成+行駛計算；等待為 s−a。V1.0 不區分等待地點。所有目標對 tmax 具有正係數，故最優解中 T6 取實際最大完成時間；非最優 incumbent 需獨立重算並檢查。

## 4 成本及目標
m(K)=Σ TT x；l(K)=Σ dur；w(K)=tmax−m(K)−l(K)；c(K)=Rate(K)[m(K)+l(K)+Wr w(K)]。
等價線性成本 C=Σ_K Rate(K)[(1−Wr)(m(K)+l(K))+Wr tmax]。

S1：min z=tmax；S2：min z=C；S3：min z=Alpha tmax/TimeRef+Beta C/CostRef。
TimeRef=S1 已證明最優值，CostRef=S2 已證明最優值；兩者必須正值。Alpha=Beta=0.5；若參考值未證明最優，不得宣稱正式 S3 已按定義完成。各情境共用同一模型與服務要求。z1,z2,z3 可於結果重算，不建立三套重複限制。

## 5 安全上界（不設營運上限）
先以可驗證的構造方案取得 T0,C0。可行構造：V1 依序執行 C→B 搬8、8、8、1，C→A 搬8、1，E→D 搬1，B1→D 搬3；每一批先到來源再到目的，批間直達下一來源；V2/V3 待命。C 最終26，E12，B1 7，A15，B25，D6，總91。此為可行路線構造而非最優解；須由完整距離矩陣計時及核算。共16次作業，V1 裝卸76輛次，作業200分鐘，行駛另計。若資料變動，重新構造並驗證。

令 W=Wr Σ Rate>0，tauMin 為不同合法節點間最小正 TT。S1 的 TBound1=T0；S2 的 TBound2=C0/W。S3 使用同一可行方案的 Z0=Alpha T0/TimeRef+Beta C0/CostRef，TBound3=Z0/(Alpha/TimeRef+Beta W/CostRef)。證明：C≥W tmax，任何不劣於可行方案的解皆滿足相應上界。

每次實際停靠至少一輛，最少耗時 delta=ST+min(PT,UT)+tauMin；若存在合法零距離弧，改用 tauMin=0，delta 仍為正。RMax=1+floor(TBound/delta)，實作需向上保守處理浮點誤差。EvtMax=1+card(V)(RMax−1)。MTime=TBound，因所有連動時間均在[0,TBound]。S1/S2 可先共用兩者較大上界，取得參考值後再為 S3 推導；若需三情境完全相同有限索引，取三者最大並重建，無須改變研究可行解定義。不可僅因尾端未用或連續兩次目標相同就宣稱上界充分。

## 6 驗收與精簡
守恆由 B4/B6/R8 推導：Σ h+Σ q(K,RMax)=Σ Inv+Σ Init=91。全程以批次內逐輛單調變化或事件重播檢查。g=max(0,MinB−h)，e=max(0,MinE−Cap+h)，合法解均0。d=Σ Dist x；t=f(K,RMax)。不重複建立守恆、op、a、m、l、w、d、c、h、g、e 等獨立決策變數。

事件指派模型是本次選定的精確線性化方式，可能有較大規模；可在保持同一可行集合與目標下採稀疏域、固定零值、縮減冗餘或等價更小模型。未實測求解效能。若距離矩陣為直線估計，時間及成本亦為估計。V1.0 不含現場工時休息、道路臨停等條件，不作實際派工保證。
