# YouBike V1.0 數學模型審查稿

依據[符號總表](../input/YouBike_V1.0_Model_Notation.md)。以下為可審查的條件式推導。靜態版與滾動版、兩組情境口徑均待裁決，見[審查表](YouBike_V1.0_Model_Review.md)。沒有填補缺失資料或宣告最優解。

## 索引與新增符號

沿用 N、S、BS、O、V、R。I、J 遍歷 N，K 遍歷 V，P 遍歷 R。以下每式標示自由索引，求和依此範圍，純量無索引。O 作下標值時指基地節點。新增記號集中如下，均為提案。pause(Op) 為操作前額外等待分鐘，db、de 為借車與空位門檻差額。

- Dst 為去掉位置 1 的 R，Arc 為確認可走的不同節點有向弧，非弧 x 固定零。Last 指 RMax。run(K,P) 表示使用此移動，job(K,P) 表示有裝卸，lag(K,P) 為出發前等待分鐘，lead(K) 標出最晚完成者。
- 為避免預設同站只能取或卸，候選做法按每輛完成時移交。Step 為每停靠的操作序號，從 1 至待確認的有限上界 HMax（不能直接用 Load 限制累計操作）。Op 代表一個 (K,P,Step)，P 屬 Dst。plus(I,Op)、minus(I,Op) 表示取、卸一輛，used(Op) 表示操作有效，clock(Op)、cargo(Op) 為完成分鐘與車載輛數。prev 指同停靠前一操作，首筆以前值另定。
- Rank 為全網事件順位，從 1 至 Op 的總個數，End 為末順位。assign(Op,Rank) 排列事件，stamp(Rank)、stock(I,Rank) 為時刻及事後庫存。空操作也排序但不改庫存。tie 時須能逐筆執行，允許不同車組同時工作，未設定月台互斥。移交時點、同時事件規則及 HMax 均須審查。
- low(I)、high(I) 表示兩類缺口啟用。AllowB(I)、AllowE(I) 為待核准缺口上限。TimeRef、CostRef 為正的分鐘、CU 尺度。metric、effloss、ScaleS、ScaleV 為新口徑的服務損失、車組損失及各自同單位正尺度。所有尺度為外部常數。
- 箭頭為二元指示限制，逗號並列者同時成立。時間為連續量，沒有設定任務截止時間。

## 路徑與時程

**01 行駛時間**｜(I,J) 屬 Arc，min。距離除以正速度，於求解前計算。

$$
\mathrm{TT}(I,J)=\mathrm{Dist}(I,J)/\mathrm{SPD}
$$

**02 初始位置**｜I,J,K，位置 1。每車一處，無移動、無作業，時間從零開始（min），載量為輛。

$$
\begin{aligned}
\sum_I \mathrm{ORG}(I,K)&=1,\quad y(I,K,1)=\mathrm{ORG}(I,K),\\
x(I,J,K,1)&=\mathrm{pick}(I,K,1)=u(I,K,1)=0,\\
a(K,1)&=f(K,1)=0,\quad q(K,1)=\mathrm{Init}(K)
\end{aligned}
$$

**03 連續移動**｜I,K，P 屬 Dst，二元。只由前一位置出發，未使用的尾端保留末位置。允許重訪及途經基地，不強制返場。

$$
\begin{aligned}
\mathrm{run}(K,P)&=\sum_{I,J}x(I,J,K,P),\\
\sum_J x(I,J,K,P)&\le y(I,K,P-1),\\
y(I,K,P)&=y(I,K,P-1)-\sum_J x(I,J,K,P)+\sum_J x(J,I,K,P),\\
\mathrm{run}(K,P)&\le \mathrm{run}(K,P-1)\quad(P>2)
\end{aligned}
$$

**04 抵達時間**｜K，P 屬 Dst，min。等待置於前站出發前，尾端不增加時間。若允許到站後排隊，可將無其他影響的等待前移。

$$
\begin{aligned}
a(K,P)&=f(K,P-1)+\mathrm{lag}(K,P)+\sum_{I,J}\mathrm{TT}(I,J)x(I,J,K,P),\\
\mathrm{run}(K,P)=0&\Rightarrow \mathrm{lag}(K,P)=0
\end{aligned}
$$

**05 作業啟用**｜Op，節點限制對每個 I，二元。每步至多一輛，只能在到訪的非基地節點操作，空步後不得重啟。

$$
\begin{aligned}
\mathrm{used}(\mathrm{Op})&=\sum_I(\mathrm{plus}(I,\mathrm{Op})+\mathrm{minus}(I,\mathrm{Op}))\le \mathrm{run}(K,P),\\
\mathrm{plus}(I,\mathrm{Op})+\mathrm{minus}(I,\mathrm{Op})&\le y(I,K,P),\quad \mathrm{plus}(O,\mathrm{Op})+\mathrm{minus}(O,\mathrm{Op})=0,\\
\mathrm{job}(K,P)&=\mathrm{used}(K,P,1),\quad \mathrm{used}(\mathrm{Op})\le \mathrm{used}(\mathrm{prev})\quad(\mathrm{Step}>1)
\end{aligned}
$$

**06 逐輛時間與載重**｜Op，min、輛。首步的 clock(prev) 取抵達時間加一次 ST 乘 job，cargo(prev) 取前位置 q。作業中若需等待可用新增的 pause(Op) 分鐘，待確認是否允許，禁用時固定零。

$$
\begin{aligned}
\mathrm{clock}(\mathrm{Op})&=\mathrm{clock}(\mathrm{prev})+\mathrm{pause}(\mathrm{Op})+\sum_I(\mathrm{PT}\,\mathrm{plus}(I,\mathrm{Op})+\mathrm{UT}\,\mathrm{minus}(I,\mathrm{Op})),\\
\mathrm{used}(\mathrm{Op})=0&\Rightarrow \mathrm{pause}(\mathrm{Op})=0,\\
\mathrm{cargo}(\mathrm{Op})&=\mathrm{cargo}(\mathrm{prev})+\sum_I(\mathrm{plus}(I,\mathrm{Op})-\mathrm{minus}(I,\mathrm{Op})),\\
0&\le \mathrm{cargo}(\mathrm{Op})\le \mathrm{Load}(K)
\end{aligned}
$$

**07 停靠彙總**｜K，P 屬 Dst，取卸量另對 I，輛、min。末步含補零步，載重遞推由 06 加總得到。

$$
\begin{aligned}
\mathrm{pick}(I,K,P)&=\sum_H \mathrm{plus}(I,K,P,\mathrm{Step}),\quad u(I,K,P)=\sum_H \mathrm{minus}(I,K,P,\mathrm{Step}),\\
q(K,P)&=\mathrm{cargo}(K,P,\mathrm{HMax})=q(K,P-1)+\sum_I(\mathrm{pick}(I,K,P)-u(I,K,P)),\\
f(K,P)&=\mathrm{clock}(K,P,\mathrm{HMax})
\end{aligned}
$$

## 跨車組庫存

**08 全網排序**｜Op,Rank，二元、min。每筆恰佔一順位，每順位一筆。以完成時間排序，不能直接用不同車組的 P 比較先後。

$$
\begin{aligned}
\sum_L \mathrm{assign}(\mathrm{Op},\mathrm{Rank})&=1,\quad\sum_F \mathrm{assign}(\mathrm{Op},\mathrm{Rank})=1,\\
\mathrm{assign}(\mathrm{Op},\mathrm{Rank})=1&\Rightarrow \mathrm{stamp}(\mathrm{Rank})=\mathrm{clock}(\mathrm{Op}),\\
\mathrm{stamp}(\mathrm{Rank})&\ge \mathrm{stamp}(\mathrm{Rank}-1)\quad(\mathrm{Rank}>1)
\end{aligned}
$$

**09 逐筆節點平衡**｜I,Op,Rank，輛。取車扣庫存，卸車加庫存。所有中間狀態均受限，包含 B1 與零容量基地。

$$
\begin{aligned}
\mathrm{stock}(I,0)&=\mathrm{Inv}(I),\\
\mathrm{assign}(\mathrm{Op},\mathrm{Rank})=1&\Rightarrow \mathrm{stock}(I,\mathrm{Rank})=\mathrm{stock}(I,\mathrm{Rank}-1)-\mathrm{plus}(I,\mathrm{Op})+\mathrm{minus}(I,\mathrm{Op}),\\
0&\le \mathrm{stock}(I,\mathrm{Rank})\le \mathrm{Cap}(I),\quad h(I)=\mathrm{stock}(I,\mathrm{End})
\end{aligned}
$$

**10 期末與守恆核對**｜首行對 I，次行全網，輛。09 與 07 相加後內部搬運抵消。末載尚未規定歸零，必須計入。

$$
\begin{aligned}
h(I)&=\mathrm{Inv}(I)+\sum_{K,P}(u(I,K,P)-\mathrm{pick}(I,K,P)),\\
\sum_I h(I)+\sum_K q(K,\mathrm{Last})&=\sum_I \mathrm{Inv}(I)+\sum_K \mathrm{Init}(K)
\end{aligned}
$$

## 服務、時間與成本

**11 精確缺口**｜I 屬 S，輛、個。新增簡寫 db、de 為有號差額。一輛佔一格。兩組指示各選一支，配合非負域得到正部，與目標無關。

$$
\begin{aligned}
\mathrm{db}(I)&=\mathrm{MinB}(I)-h(I),\quad \mathrm{de}(I)=\mathrm{MinE}(I)-\mathrm{Cap}(I)+h(I),\\
\mathrm{low}(I)=1&\Rightarrow g(I)=\mathrm{db}(I),\quad \mathrm{low}(I)=0\Rightarrow(g(I)=0,\ \mathrm{db}(I)\le0),\\
\mathrm{high}(I)=1&\Rightarrow e(I)=\mathrm{de}(I),\quad \mathrm{high}(I)=0\Rightarrow(e(I)=0,\ \mathrm{de}(I)\le0)
\end{aligned}
$$

**12 共用服務要求（候選）**｜I 屬 S，輛、個。零上限即硬門檻。上限需先核准，若原快照已通過，時間或成本目標可選零調度。

$$
g(I)\le \mathrm{AllowB}(I),\qquad e(I)\le \mathrm{AllowE}(I)
$$

**13 整體工期**｜K，min。至少一組達到上界，未出勤者自身工期零。

$$
t(K)=f(K,\mathrm{Last}),\quad \mathrm{tmax}\ge t(K),\quad\sum_K \mathrm{lead}(K)=1,\quad
\mathrm{lead}(K)=1\Rightarrow \mathrm{tmax}=t(K)
$$

**14 里程與工時**｜K，km、min。只按實際作業停靠計準備時間。

$$
\begin{aligned}
d(K)&=\sum_{I,J,P} \mathrm{Dist}(I,J)x(I,J,K,P),\\
m(K)&=\sum_{I,J,P} \mathrm{TT}(I,J)x(I,J,K,P),\\
l(K)&=\sum_{P\in \mathrm{Dst}} \mathrm{ST}\,\mathrm{job}(K,P)+\sum_{I,P}(\mathrm{PT}\,\mathrm{pick}(I,K,P)+\mathrm{UT}\,u(I,K,P))
\end{aligned}
$$

式 14 的弧求和僅取 Arc。

**15 待命與成本**｜K，min、CU。從共同工期扣行駛、作業即得途中及完工後全部待命，未出勤者也計。

$$
w(K)=\mathrm{tmax}-m(K)-l(K),\qquad c(K)=\mathrm{Rate}(K)(m(K)+l(K)+\mathrm{Wr}\,w(K))
$$

**16 交接檔情境切換**｜純量。先由 13、15 取得 min、CU，再各除固定基準得到無量綱加權值。正規化方式為候選，權重非負且不全零。每次只啟用一個最小化目標，共用 01–15。

$$
\begin{aligned}
\mathrm{z1}&=\mathrm{tmax},\quad \mathrm{z2}=\sum_K c(K),\quad \mathrm{z3}=\mathrm{Alpha}\,\mathrm{z1}/\mathrm{TimeRef}+\mathrm{Beta}\,\mathrm{z2}/\mathrm{CostRef},\\
\mathrm{S1}&:\min \mathrm{z1},\qquad \mathrm{S2}:\min \mathrm{z2},\qquad \mathrm{S3}:\min \mathrm{z3}
\end{aligned}
$$

**17 新需求情境切換（替代提案）**｜純量，正規化後無量綱。若「優先」採字典序，先求第一項最小值，固定該值再求第二項。服務可考慮按各站門檻缺口加權，效率可考慮成本或工期，指標、權重與尺度未核准前不能數值化。保留原 z1、z2、z3 定義，不將新目標寫回原符號。

$$
\begin{aligned}
\mathrm{S1} &: \min_{\mathrm{lex}}(\mathrm{metric}/\mathrm{ScaleS},\mathrm{effloss}/\mathrm{ScaleV}),\\
\mathrm{S2} &: \min_{\mathrm{lex}}(\mathrm{effloss}/\mathrm{ScaleV},\mathrm{metric}/\mathrm{ScaleS}),\\
\mathrm{S3} &: \min (\mathrm{Alpha}\,\mathrm{metric}/\mathrm{ScaleS}+\mathrm{Beta}\,\mathrm{effloss}/\mathrm{ScaleV})
\end{aligned}
$$

**18 變數域**｜各符號沿用上式全部合法索引和單位。二元為無量綱，數量整數，時間、里程、成本與目標連續。db、de 為有號整數表達式。17 的兩項損失須另指定線性或可線性化形式。

$$
\begin{aligned}
x,y,\mathrm{run},\mathrm{job},\mathrm{plus},\mathrm{minus},\mathrm{used},\mathrm{assign},\mathrm{lead},\mathrm{low},\mathrm{high}&\in\{0,1\},\\
\mathrm{pick},u,q,h,g,e,\mathrm{cargo},\mathrm{stock}&\in\mathbb Z_{\ge0},\\
a,f,t,\mathrm{tmax},m,l,w,d,c,\mathrm{z1},\mathrm{z2},\mathrm{z3},\mathrm{lag},\mathrm{pause},\mathrm{clock},\mathrm{stamp}&\in\mathbb R_{\ge0}
\end{aligned}
$$

初值須滿足節點及車載上下限。所有指示式均可將蘊含的等式拆成雙向不等式，每一方向以非負鬆弛量放寬，並令鬆弛與啟用旗標構成 SOS1（至多一者非零，零分支用互補旗標）。可直接使用支援指示限制的 MILP 求解器。若只接受純線性矩陣，需先導出有效界，見審查表。

## 五分鐘滾動候選（與靜態範圍衝突）

新增 Cycle 為外層更新序號，非停靠索引。Now 為界點，Bike、Onboard 為實際節點及車載狀態，Taken、Given 為區間內實際完成的調度取卸，External 為有號外生淨流入，Remain 為剩餘時間，Due 為已鎖定動作的預計結束時刻。這些是執行紀錄或下一輪輸入，數量為整數。括號末項為界點或區間序號。

**19 更新界點**｜Cycle 從 0 至 12，min。前 12 個界點重規劃，末點結算。候選採左開右閉，初始快照已含零時事件。60 分鐘為觀察長度，規劃視窗另議。

$$
\mathrm{Now}(\mathrm{Cycle})=5\,\mathrm{Cycle},\qquad (\mathrm{Now}(\mathrm{Cycle}),\mathrm{Now}(\mathrm{Cycle}+1)]\quad(0\le \mathrm{Cycle}<12)
$$

**20 實際承接**｜I,K，Cycle 為 0 至 11，輛。以新增簡寫 Cx 代表 Cycle。初值 Bike、Onboard 分別取 Inv、Init。僅節點 S 可記錄民眾借還，其他外生修正須另查來源。

$$
\begin{aligned}
\mathrm{Bike}(I,\mathrm{Cx}+1)&=\mathrm{Bike}(I,\mathrm{Cx})+\mathrm{External}(I,\mathrm{Cx})\\
&\quad+\sum_K(\mathrm{Given}(I,K,\mathrm{Cx})-\mathrm{Taken}(I,K,\mathrm{Cx})),\\
\mathrm{Onboard}(K,\mathrm{Cx}+1)&=\mathrm{Onboard}(K,\mathrm{Cx})+\sum_I(\mathrm{Taken}(I,K,\mathrm{Cx})-\mathrm{Given}(I,K,\mathrm{Cx})),\\
0\le \mathrm{Bike}(I,\mathrm{Cx}+1)&\le \mathrm{Cap}(I),\quad 0\le \mathrm{Onboard}(K,\mathrm{Cx}+1)\le \mathrm{Load}(K)
\end{aligned}
$$

**21 跨期守恆**｜Cx 為 0 至 11，輛。新增 total 為納管總量。外部淨流量非零時不可固定為 91。僅有快照時，20 反推的殘差可能含量測誤差，無法辨識借還總量或未滿足需求。

$$
\begin{aligned}
\mathrm{total}(\mathrm{Cx})&=\sum_I \mathrm{Bike}(I,\mathrm{Cx})+\sum_K \mathrm{Onboard}(K,\mathrm{Cx}),\\
\mathrm{total}(\mathrm{Cx}+1)-\mathrm{total}(\mathrm{Cx})&=\sum_I \mathrm{External}(I,\mathrm{Cx})
\end{aligned}
$$

**22 未完動作**｜K，Cx 為 0 至 11，min。以已知排程或更新後的預估值預處理，無鎖定動作時剩餘為零。

$$
\mathrm{Remain}(K,\mathrm{Cx}+1)=\max\{0,\mathrm{Due}(K,\mathrm{Cx})-\mathrm{Now}(\mathrm{Cx}+1)\}
$$

每輪只執行到下一界點。以下為不可中斷已開始動作時的候選接法，未核准前不視為研究設定。

1. 用 20 取代下一輪 Inv、Init。保留實際位置、目的地、行駛或準備或裝卸階段、剩餘量、已付準備時間及鎖定指令，取消未執行且未鎖定的計畫。空閒者把 ORG 改為現址。
2. 在途者以目的地作為下一輪位置 1 的可用點，將 02 的 a、f 改為剩餘行駛時間並在 14 加回該段剩餘工時及里程。若須在該處作業，開放位置 1 的 05–09，以到達時刻及 Init 為前值，將 run 啟用條件換為固定到站旗標，14 同計位置 1 的準備費時。禁止在到達前移交。
3. 站內作業者同樣開放位置 1，抵達時間設零。固定尚須完成的操作前綴，06、14 用剩餘準備或單車剩餘時間替代已開始項的全額，完成才移交。02 的零作業、固定末載與完成時刻改由 06–07 算出。等待是否可取消須確認。
4. 若取得逐筆外生紀錄，將其按實際時刻插入 08–09，固定該事件的節點增減且不改車載，10 加入累計外生量。只有區間淨值時僅可核對邊界。未提供預測時不可把未來實績送入當期決策。若按快照重解靜態模型，須先核准視窗內外生變化的處理方式。實驗成本只加總已執行片段，跨窗待命終點待定。
