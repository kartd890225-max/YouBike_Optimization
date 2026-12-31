* TASK-002 compact successor formulation. scripts/fast.py writes scenario.inc.
$include scenario.inc
Binary Variables xb(col);
Integer Variables xi(col);
Positive Variables xc(col);
Free Variable objective;
Equations sameRow(rr), upperRow(rr), valueEq;

$macro lhs sum(mapB(rr,col),coef(rr,col)*xb(col))+sum(mapI(rr,col),coef(rr,col)*xi(col))+sum(mapC(rr,col),coef(rr,col)*xc(col))
sameRow(rr)$exact(rr).. lhs =e= rhs(rr);
upperRow(rr)$(not exact(rr)).. lhs =l= rhs(rr);
valueEq.. objective =e= xc('z');

xi.up(intCol)=hi(intCol);
xc.lo(realCol)=lo(realCol);
xc.up(realCol)=hi(realCol);
xb.l(binCol)=warm(binCol);
xi.l(intCol)=warm(intCol);
xc.l(realCol)=warm(realCol);
objective.l=warm('z');
Model dispatch /all/;
option optcr=0.10, optca=0, limrow=0, limcol=0, solprint=off;
dispatch.optfile=0;
solve dispatch using mip minimizing objective;
File result /raw.csv/;
put result;
put dispatch.solvestat:0:0 ',' dispatch.modelstat:0:0 ',' dispatch.objval:0:12 ',' dispatch.objest:0:12 /;
if(dispatch.modelstat=1 or dispatch.modelstat=8,
 loop(binCol,put binCol.tl:0 ',' xb.l(binCol):0:12 /;);
 loop(intCol,put intCol.tl:0 ',' xi.l(intCol):0:12 /;);
 loop(realCol,put realCol.tl:0 ',' xc.l(realCol):0:12 /;);
);
putclose result;
