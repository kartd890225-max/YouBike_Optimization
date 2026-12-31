* Run via scripts/run.py in a scenario-specific directory.
$include data.inc
alias(N,I,J);
alias(V,K);
alias(R,P);
alias(Evt,L);
sets Station(N), Arc(N,N), Move(N,N), Pos(R), Slot(Evt);
Station(I)=not O(I);
Arc(I,J)=not O(J) or sameas(I,J);
Move(I,J)=Arc(I,J) and not sameas(I,J);
Pos(P)=ord(P)>1;
Slot(L)=ord(L)>1;

* Public set S vs s, Evt vs evt, V vs v collide in GAMS.
binary variables x(N,N,V,R), y(N,V,R), dir(V,R), visitEvent(N,V,R,Evt);
integer variables pick(N,V,R), u(N,V,R), q(V,R);
positive variables startAt(V,R), f(V,R), tmax, ep(N,V,R,Evt),
 eu(N,V,R,Evt), stock(N,Evt), es(N,Evt), ef(N,Evt);
free variable z;
$macro moved(kk,pp) sum(Move(I,J),x(I,J,kk,pp))
$macro duration(kk,pp) (ST*moved(kk,pp)+sum(Station(I),PT*pick(I,kk,pp)+UT*u(I,kk,pp)))
$macro activeTime(kk) sum(Pos(P),duration(kk,P)+sum(Move(I,J),TT(I,J)*x(I,J,kk,P)))
$macro totalCost sum(K,Rate(K)*((1-Wr)*activeTime(K)+Wr*tmax))

y.fx(I,K,'1')=ORG(I,K);
q.up(K,P)=Load(K);
q.fx(K,'1')=Init(K);
q.fx(K,P)$(ord(P)=card(R))=0;
startAt.up(K,P)=TBound;
f.up(K,P)=TBound;
startAt.fx(K,'1')=0;
f.fx(K,'1')=0;
tmax.up=TBound;
es.up(Station,Slot)=TBound;
ef.up(Station,Slot)=TBound;
stock.up(Station,L)=Cap(Station);
stock.fx(Station,'1')=Inv(Station);
stock.lo(S,L)$(ord(L)=card(Evt))=MinB(S);
stock.up(S,L)$(ord(L)=card(Evt))=Cap(S)-MinE(S);

equations
 depart(N,V,R), arrive(N,V,R), prefix(V,R), locate(N,V,R),
 minQty(V,R), maxQty(V,R), takeOnly(V,R), giveOnly(V,R), balance(V,R),
 link(N,V,R), singleVisit(N,Evt), compact(N,Evt), takeSum(N,V,R), giveSum(N,V,R),
 eventCap(N,V,R,Evt), inventory(N,Evt), travel(V,R), service(V,R), freeze(V,R),
 sequenceEq(N,Evt), intervalEq(N,Evt), startLo(N,V,R,Evt), startHi(N,V,R,Evt),
 finishLo(N,V,R,Evt), finishHi(N,V,R,Evt), makespan(V), objective;

* R1-R8. Non-arcs, depot operations and position 1 operations omitted.
depart(I,K,P)$Pos(P).. sum(J$Arc(I,J),x(I,J,K,P))=e=y(I,K,P-1);
arrive(J,K,P)$Pos(P).. sum(I$Arc(I,J),x(I,J,K,P))=e=y(J,K,P);
prefix(K,P)$(ord(P)>2).. moved(K,P)=l=moved(K,P-1);
locate(Station,K,Pos).. pick(Station,K,Pos)+u(Station,K,Pos)=l=Load(K)*y(Station,K,Pos);
minQty(K,Pos).. sum(Station,pick(Station,K,Pos)+u(Station,K,Pos))=g=moved(K,Pos);
maxQty(K,Pos).. sum(Station,pick(Station,K,Pos)+u(Station,K,Pos))=l=Load(K)*moved(K,Pos);
takeOnly(K,Pos).. sum(Station,pick(Station,K,Pos))=l=Load(K)*dir(K,Pos);
giveOnly(K,Pos).. sum(Station,u(Station,K,Pos))=l=Load(K)*(1-dir(K,Pos));
balance(K,P)$Pos(P).. q(K,P)=e=q(K,P-1)+sum(Station,pick(Station,K,P)-u(Station,K,P));

* B1-B7
link(Station,K,Pos).. sum(Slot,visitEvent(Station,K,Pos,Slot))=e=sum(J$Move(J,Station),x(J,Station,K,Pos));
singleVisit(Station,Slot).. sum((K,Pos),visitEvent(Station,K,Pos,Slot))=l=1;
compact(Station,L)$(ord(L)>2).. sum((K,Pos),visitEvent(Station,K,Pos,L)-visitEvent(Station,K,Pos,L-1))=l=0;
takeSum(Station,K,Pos).. sum(Slot,ep(Station,K,Pos,Slot))=e=pick(Station,K,Pos);
giveSum(Station,K,Pos).. sum(Slot,eu(Station,K,Pos,Slot))=e=u(Station,K,Pos);
eventCap(Station,K,Pos,Slot).. ep(Station,K,Pos,Slot)+eu(Station,K,Pos,Slot)=l=Load(K)*visitEvent(Station,K,Pos,Slot);
inventory(Station,L)$Slot(L).. stock(Station,L)=e=stock(Station,L-1)+sum((K,Pos),eu(Station,K,Pos,L)-ep(Station,K,Pos,L));

* T1-T6
travel(K,P)$Pos(P).. startAt(K,P)=g=f(K,P-1)+sum(Move(I,J),TT(I,J)*x(I,J,K,P));
service(K,Pos).. f(K,Pos)=e=startAt(K,Pos)+duration(K,Pos);
freeze(K,P)$Pos(P).. startAt(K,P)-f(K,P-1)=l=TBound*moved(K,P);
sequenceEq(Station,L)$(ord(L)>2).. es(Station,L)=g=ef(Station,L-1);
intervalEq(Station,Slot).. ef(Station,Slot)=g=es(Station,Slot);
startLo(Station,K,Pos,Slot).. es(Station,Slot)-startAt(K,Pos)=g=-MTime*(1-visitEvent(Station,K,Pos,Slot));
startHi(Station,K,Pos,Slot).. es(Station,Slot)-startAt(K,Pos)=l=MTime*(1-visitEvent(Station,K,Pos,Slot));
finishLo(Station,K,Pos,Slot).. ef(Station,Slot)-f(K,Pos)=g=-MTime*(1-visitEvent(Station,K,Pos,Slot));
finishHi(Station,K,Pos,Slot).. ef(Station,Slot)-f(K,Pos)=l=MTime*(1-visitEvent(Station,K,Pos,Slot));
makespan(K).. tmax=g=sum(P$(ord(P)=card(R)),f(K,P));
objective.. z=e=TimeCoef*tmax+CostCoef*totalCost;
model dispatch /all/;
option optcr=0, optca=0, limrow=0, limcol=0;
solve dispatch using mip minimizing z;

file results /raw.csv/;
results.pw=512;
put results;
put dispatch.solvestat:0:0 ',' dispatch.modelstat:0:0 ',' dispatch.objval:0:12 ',' dispatch.objest:0:12 ',' tmax.l:0:12 /;
if(dispatch.modelstat=1 or dispatch.modelstat=8,
 loop((K,Pos,I,J)$(Arc(I,J) and x.l(I,J,K,Pos)>0.5),
  put K.tl:0 ',' Pos.tl:0 ',' I.tl:0 ',' J.tl:0 ',' pick.l(J,K,Pos):0:8 ',' u.l(J,K,Pos):0:8 ','
      startAt.l(K,Pos):0:12 ',' f.l(K,Pos):0:12 ',' q.l(K,Pos):0:8 ','
      sum(L$Slot(L),ord(L)*visitEvent.l(J,K,Pos,L)):0:8 /;
 );
);
putclose results;
