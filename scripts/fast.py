"""TASK-003. Generate the same sparse MILP for GAMS, PySCIPOpt or highspy."""
import argparse
import csv
import math
import subprocess
import tempfile
from pathlib import Path
from run import ROOT, CAP, INV, LOAD, RATE, MIN, EPS, matrix, replay, export, write, check

STATIONS = list(CAP)[:-1]
TT = {ij:float(d*12/5) for ij,d in matrix(ROOT/'input/distance_matrix.csv').items()}
DIST = matrix(ROOT/'input/distance_matrix.csv')
FIRST = min(TT['O',i] for i in STATIONS)
LEG = min(TT[i,j] for i in STATIONS for j in STATIONS if i!=j)
WEIGHTS = [.7*r for r in RATE.values()]


def read_csv(path):
    with path.open(newline='') as file:
        return list(csv.DictReader(file))


def seed(name):
    folder = ROOT/'results/task002'/name
    events = read_csv(folder/'events.csv')
    ranks = {(e['K'],int(e['P'])):int(e['L']) for e in events}
    rows = [(r['K'],int(r['P']),r['origin'],r['destination'],int(r['pick']),int(r['u']),
             float(r['start']),float(r['finish']),int(r['after']),ranks[r['K'],int(r['P'])])
            for r in read_csv(folder/'routes.csv')]
    report = replay(DIST,rows)
    for actual,expected in zip(report[3:],(events,read_csv(folder/'final.csv'),read_csv(folder/'crews.csv'))):
        check(len(actual)==len(expected),'row count')
        for row,stored in zip(actual,expected):
            for v,s in zip(row,stored.values(),strict=True):
                check(v==s if isinstance(v,str) else abs(v-float(s))<EPS,'seed CSV mismatch')
    return rows,report


def limits(a,b,upper):
    # Relax each actual haul vector to a componentwise smaller one summing to 38.
    # For n visits, service >= 3n + max(4h,2n). Idle crews need no first trip.
    horizon = 0
    counts = [0]*3
    lower = math.inf
    def busy(h,n):
        return 0 if not n else FIRST+(n-1)*LEG+3*n+max(4*h,2*n)
    for x in range(39):
        for y in range(39-x):
            haul = [x,y,38-x-y]
            ns = [2*math.ceil(h/c) for h,c in zip(haul,LOAD.values())]
            work = [busy(h,n) for h,n in zip(haul,ns)]
            def time_limit():
                return (upper-b*sum(w*t for w,t in zip(WEIGHTS,work)))/(a+.9*b)
            lower = min(lower,(a+.9*b)*max(work)+b*sum(w*t for w,t in zip(WEIGHTS,work)))
            if max(work)>time_limit()+EPS:
                continue
            horizon = max(horizon,time_limit())
            for j in range(3):
                saved = work[j]
                n = ns[j]
                while True:
                    work[j] = busy(haul[j],n)
                    if max(work)>time_limit()+EPS:
                        break
                    counts[j] = max(counts[j],n)
                    n += 1
                work[j] = saved
    check(horizon>0,'bounds')
    # No two consecutive visits at the same station. Each event takes >=5 minutes.
    slots = min(sum((n+1)//2 for n in counts),math.floor((horizon-FIRST+EPS)/5))
    return horizon+EPS,counts,slots,lower


class Model:
    def __init__(self):
        self.cols = {}
        self.rows = []

    def var(self,key,value,ub=1,kind='B',lb=0):
        check(key not in self.cols,key)
        self.cols[key] = (kind,lb,ub,value)
        return key

    def row(self,terms,rhs=0,eq=False):
        combined = {}
        for term in terms:
            coef,key = term if isinstance(term,tuple) else (1,term)
            combined[key] = combined.get(key,0)+coef
        self.rows.append(({x:v for x,v in combined.items() if v},rhs,eq))

    def verify(self,values):
        for key,(kind,lb,ub,_) in self.cols.items():
            v = values[key]
            check(lb-EPS<=v<=ub+EPS and (kind=='C' or abs(v-round(v))<=EPS),key)
        for idx,(terms,rhs,eq) in enumerate(self.rows):
            error = sum(c*values[k] for k,c in terms.items())-rhs
            check(abs(error)<=EPS if eq else error<=EPS,f'row {idx}: {error}')

    def start(self):
        return {k:v[-1] for k,v in self.cols.items()}


def build(a,b,initial):
    rows,report = initial
    time,cost = report[:2]
    upper = a*time+b*cost
    T,counts,slots,lower = limits(a,b,upper)
    m = Model()
    var,row = m.var,m.row
    def eq(terms,rhs=0):
        row(terms,rhs,True)
    def link(x,y,flag,big):
        row([x,(-1,y),(big,flag)],big)
        row([y,(-1,x),(big,flag)],big)
    var('z',upper,upper+EPS,'C',lower-EPS)
    var('t',time,T,'C')
    obj = [(-1,'z'),(a+.9*b,'t')]
    warm = {(k,p):r for r in rows for k,p in [r[:2]]}
    ev = {(k,p):(i,l,pre,post) for i,l,k,p,s,f,pre,post in report[3]}
    chains = {i:[(k,p) for j,l,k,p,*_ in report[3] if j==i] for i in STATIONS}
    visits = []
    heads,tails,locations = ({i:[] for i in STATIONS} for _ in range(3))
    allqty = []
    for k,n in zip(LOAD,counts):
        cap = LOAD[k]
        prev = 'O'
        last = 0
        for p in range(2,n+2):
            tag = f'{k}_{p}'
            active = (k,p) in warm
            _,_,i,j,take,give,s,f,q,_ = warm.get((k,p),(k,p,prev,prev,0,0,last,last,0,0))
            on = var('on'+tag,int(active))
            direction = var('dir'+tag,int(take>0))
            amount = var('qty'+tag,take+give,cap,'I')
            load = var('q'+tag,q,cap,'C')
            pickup = var('pick'+tag,take,cap,'C')
            start = var('s'+tag,s,T,'C')
            end = var('f'+tag,f,T,'C')
            loc = {d:var('y'+tag+d,int(j==d and active)) for d in STATIONS}
            eq([*loc.values(),(-1,on)])
            row([direction,(-1,on)])
            row([on,(-1,amount)])
            row([amount,(-cap,on)])
            row([pickup,(-1,amount)])
            row([pickup,(-cap,direction)])
            row([amount,(-1,pickup),(cap,direction),(-cap,on)])
            # q'=q+2*pick-qty. Direction implies pick is either qty or zero.
            bal = [load,(-2,pickup),amount]
            travel = []
            if p==2:
                eq([direction,(-1,on)])
                travel = [(TT['O',d],v) for d,v in loc.items()]
                row([(FIRST,on),(-1,start)])
                row([start,(-T,on)])
            else:
                row([on,(-1,oldon)])
                bal.append((-1,oldload))
                row([oldload,(-cap,on)])
                arcs = {(u,v):var('x'+tag+u+'_'+v,int(active and (i,j)==(u,v)),1,'C')
                        for u in STATIONS for v in STATIONS if u!=v}
                for d in STATIONS:
                    row([*[x for (u,v),x in arcs.items() if u==d],(-1,oldloc[d])])
                    eq([*[x for (u,v),x in arcs.items() if v==d],(-1,loc[d])])
                travel = [(TT[u,v],x) for (u,v),x in arcs.items()]
                row([start,(-1,oldend),(-T,on)])
                travel.append((1,oldend))
            eq(bal)
            row([*travel,(-1,start)])
            eq([end,(-1,start),(-3,on),(-2,amount)])
            row([(FIRST+5+(p-2)*(5+LEG),on),(-1,end)])
            if p==n+1:
                eq([load])
                row([end,(-1,'t')])
            obj.extend((b*.7*RATE[k]*c,x) for c,x in travel if not x.startswith('f'))
            obj.extend([(b*.7*RATE[k]*3,on),(b*.7*RATE[k]*2,amount)])
            allqty.append((-1,amount))
            prev,last,oldon,oldloc,oldload,oldend = j,f,on,loc,load,end
            station,rank,pre,post = ev.get((k,p),(None,None,0,0))
            before = var('pre'+tag,pre,99,'C')
            after = var('post'+tag,post,99,'C')
            eq([after,(-1,before),(2,pickup),(-1,amount)])
            for stock in [before,after]:
                row([stock,*[(-CAP[d],x) for d,x in loc.items()]])
            ins,outs = [],[]
            for d in STATIONS:
                head = var('head'+tag+d,int(d==station and rank==2))
                tail = var('tail'+tag+d,int(d==station and rank==len(chains[d])+1))
                heads[d].append(head)
                tails[d].append(tail)
                locations[d].append(loc[d])
                ins.append(head)
                outs.append(tail)
                row([head,(-1,loc[d])])
                row([tail,(-1,loc[d])])
            # A head fixes initial stock, a tail fixes the public service interval.
            row([before,*[(99-INV[d],x) for d,x in zip(STATIONS,ins)]],99)
            row([(-1,before),*[(INV[d],x) for d,x in zip(STATIONS,ins)]])
            row([after,*[(99-CAP[d]+MIN[d],x) for d,x in zip(STATIONS,outs)]],99)
            row([(-1,after),*[(MIN[d],x) for d,x in zip(STATIONS,outs)]])
            visits.append((k,p,tag,on,loc,start,end,before,after,ins,outs,station,rank))
    row(allqty,-76)
    eq(obj)
    for d in STATIONS:
        eq([*heads[d],*[(-1,x) for x in tails[d]]])
        row(heads[d],1)
        if not MIN[d]<=INV[d]<=CAP[d]-MIN[d]:
            eq(heads[d],1)
        row(locations[d],slots)
        need = {'A':9,'B':25,'C':20,'D':4,'E':1,'B1':0}[d]
        row([(-1,x) for x in locations[d]],-math.ceil(need/8))
    # Successor arcs encode event order. Positive durations rule out cycles.
    for k,p,tag,on,loc,s,f,pre,post,ins,outs,d,r in visits:
        for kk,pp,key,enabled,where,start,end,before,after,incoming,outgoing,j,l in visits:
            if k==kk and pp<=p+1:
                continue
            edge = var('arc'+tag+'_'+key,int(d is not None and j==d and l==r+1))
            outs.append(edge)
            incoming.append(edge)
            row([f,(-1,start),(T,edge)],T)
            link(post,before,edge,99)
            for i in STATIONS:
                row([loc[i],edge,(-1,where[i])],1)
    for k,p,tag,on,loc,s,f,pre,post,ins,outs,d,r in visits:
        eq([*ins,(-1,on)])
        eq([*outs,(-1,on)])
    m.verify(m.start())
    return m,counts,T,slots


def native(m,backend,folder,seconds):
    log = str(folder/'solve.log')
    if backend=='scip':
        import pyscipopt as sc
        solver = sc.Model()
        solver.hideOutput()
        solver.setLogfile(log)
        solver.setRealParam('limits/time',seconds)
        solver.setRealParam('limits/gap',.1)
        variables = {k:solver.addVar(k,t,lb,ub) for k,(t,lb,ub,_) in m.cols.items()}
        for terms,rhs,equal in m.rows:
            expr = sc.quicksum(v*variables[k] for k,v in terms.items())
            solver.addCons(expr==rhs if equal else expr<=rhs)
        solver.setObjective(variables['z'])
        sol = solver.createSol()
        for k,v in m.start().items():
            solver.setSolVal(sol,variables[k],v)
        check(solver.checkSol(sol,completely=True) and solver.addSol(sol),'SCIP rejected start')
        solver.optimize()
        status = str(solver.getStatus())
        return status,solver.getDualbound(),{k:solver.getVal(x) for k,x in variables.items()}
    import highspy as hp
    solver = hp.Highs()
    solver.setOptionValue('log_to_console',False)
    solver.setOptionValue('log_file',log)
    solver.setOptionValue('time_limit',seconds)
    solver.setOptionValue('mip_rel_gap',.1)
    solver.setOptionValue('mip_abs_gap',0.)
    solver.setOptionValue('threads',4)
    index = {k:i for i,k in enumerate(m.cols)}
    for k,(kind,lb,ub,_) in m.cols.items():
        solver.addCol(float(k=='z'),lb,ub,0,[],[])
        if kind!='C':
            solver.changeColIntegrality(index[k],hp.HighsVarType.kInteger)
    for terms,rhs,equal in m.rows:
        solver.addRow(rhs if equal else -hp.kHighsInf,rhs,len(terms),
                      [index[k] for k in terms],list(terms.values()))
    check(solver.setSolution(len(index),list(index.values()),list(m.start().values()))==hp.HighsStatus.kOk,
          'HiGHS rejected start')
    solver.run()
    status = solver.modelStatusToString(solver.getModelStatus()).lower()
    sol = solver.getSolution()
    return status,solver.getInfo().mip_dual_bound,dict(zip(index,sol.col_value)) if sol.value_valid else None


def decode(values,counts):
    rows = []
    for k,n in zip(LOAD,counts):
        i = 'O'
        for p in range(2,n+2):
            tag = f'{k}_{p}'
            if values['on'+tag]<.5:
                break
            j, = [d for d in STATIONS if values['y'+tag+d]>.5]
            take = round(values['pick'+tag])
            rows.append((k,p,i,j,take,round(values['qty'+tag])-take,values['s'+tag],
                         values['f'+tag],values['q'+tag],None))
            i = j
    return rows


def emit(m,folder):
    check(len({k.lower() for k in m.cols})==len(m.cols),'duplicate key')
    def block(f,title,items):
        f.write(title+' /\n')
        for line in items:
            f.write(line+'\n')
        f.write('/;\n')
    with (folder/'scenario.inc').open('w',encoding='ascii') as f:
        block(f,'Set col',m.cols)
        f.write(f'Set rr /r1*r{len(m.rows)}/;\n')
        for t,label in [('B','binCol'),('I','intCol'),('C','realCol')]:
            block(f,'Set '+label+'(col)',(k for k,c in m.cols.items() if c[0]==t))
            block(f,'Set map'+t+'(rr,col)',(f'r{i}.{k}' for i,(terms,_,_) in enumerate(m.rows,1)
                                             for k in terms if m.cols[k][0]==t))
        block(f,'Set exact(rr)',(f'r{i}' for i,(_,_,e) in enumerate(m.rows,1) if e))
        for j,name in enumerate(['lo','hi','warm'],1):
            block(f,'Parameter '+name+'(col)',(f'{k} {c[j]:.16g}' for k,c in m.cols.items()))
        block(f,'Parameter rhs(rr)',(f'r{i} {r:.16g}' for i,(_,r,_) in enumerate(m.rows,1)))
        block(f,'Parameter coef(rr,col)',(f'r{i}.{k} {x:.16g}' for i,(terms,_,_) in enumerate(m.rows,1)
                                          for k,x in terms.items()))


def gams(m,args,folder):
    emit(m,folder)
    solver = args.solver
    subprocess.run([args.gams,str(ROOT/'model/fast.gms'),'mip='+solver,'reslim='+str(args.seconds),
                    'lo=4','o=solve.lst','lf=solve.log'],cwd=folder,check=True)
    return read_raw(folder/'raw.csv',m)


def read_raw(path,m):
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.reader(f)
        solve,status,obj,dual = (x.strip() for x in next(reader))
        check(int(status) not in (4,5,10,19),'infeasible contradicts verified start')
        values = {}
        for key,value in reader:
            key = key.strip()
            check(key not in values,'duplicate column '+key)
            values[key] = float(value)
        if status in ('1','8'):
            check(values.keys()==m.cols.keys(),'missing or unexpected raw columns')
            m.verify(values)
            check(abs(values['z']-float(obj))<EPS,'GAMS objective')
        else:
            check(not values,'unexpected solution for model status')
        return f'{solve}/{status}',float(dual),values or None


def proven_optimum(status,source,t,reported,z,bound):
    return (source=='solver' and status in ('optimal','1/1') and z>0
            and abs(reported-t)<EPS and abs(z-bound)<EPS)


EXP = ROOT/'results/task002-gams/EXP003'
TIME_REF, COST_REF = 94.08, 275.88208
A, B = .5/TIME_REF, .5/COST_REF


def score(report):
    return A*report[0]+B*report[1]


def verify_solution(m,counts,v,a,b):
    m.verify(v)
    rows = decode(v,counts)
    report = replay(DIST,rows)
    t,c = report[:2]
    check(v['t']>=t-EPS and abs(a*t+b*c+(a+.9*b)*(v['t']-t)-v['z'])<EPS,
          'objective replay')
    return rows,report


def comparison(name,status,source,report,bound):
    t,c = report[:2]
    z = {'S1':t,'S2':c,'S3':score(report)}[name]
    if bound is not None:
        check(math.isfinite(bound) and bound<=z+EPS,'invalid bound')
    gap = max(0,z-bound)/z if bound is not None else None
    crews = report[5]
    return [name,status,source,t,c,score(report),z,bound,gap,
            gap<=.1 if gap is not None else None,sum(r[3] for r in crews),
            sum(r[5] for r in crews),sum(r[6] for r in crews),TIME_REF,COST_REF]


def exp003():
    plans,summary = {},[]
    for name,a,b,ref in [('S1',1,0,TIME_REF),('S2',0,1,COST_REF)]:
        m,n,_,_ = build(a,b,seed(name))
        status,bound,v = read_raw(EXP/name/'raw.csv',m)
        check(v is not None,'missing EXP003 solution')
        plans[name] = verify_solution(m,n,v,a,b)
        report = plans[name][1]
        check(abs(a*report[0]+b*report[1]-ref)<EPS,'EXP003 reference mismatch')
        summary.append(comparison(name,status,'EXP003',report,bound))
    best = min(plans,key=lambda k:score(plans[k][1]))
    return plans[best],best,summary


def main():
    p = argparse.ArgumentParser(description='S3 with fixed best-known feasible EXP003 references')
    p.add_argument('--scenario',choices=['S1','S2','S3'],default='S3')
    p.add_argument('--gams',default='gams')
    p.add_argument('--solver',choices=['highs','scip'],default='highs')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--native',action='store_true')
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--decode',type=Path,metavar='RAW_CSV')
    p.add_argument('--seconds',type=int,default=300)
    args = p.parse_args()
    check(args.seconds>0,'seconds')
    name = args.scenario
    if name=='S3':
        initial,best,summary = exp003()
        a,b = A,B
        source = 'EXP003 '+best+' seed'
    else:
        initial,best,summary = seed(name),name,[]
        a,b = (1.,0.) if name=='S1' else (0.,1.)
        source = 'TASK002 '+best+' seed'
    def objective(report):
        return a*report[0]+b*report[1]
    m,counts,T,slots = build(a,b,initial)
    root = Path(tempfile.mkdtemp(prefix='fast-',dir=ROOT/'output'))
    print(root,flush=True)
    folder = root/name
    (folder/'seed').mkdir(parents=True)
    export(folder/'seed',initial[1])
    write(folder/'bounds.csv','RMaxV1 RMaxV2 RMaxV3 EvtMax TBound MTime rows columns TimeCoef CostCoef seed upper lower',
          [[*[n+1 for n in counts],slots+1,T,T,len(m.rows),len(m.cols),a,b,best,objective(initial[1]),m.cols['z'][1]]])
    if args.prepare:
        emit(m,folder)
        status,bound,v = 'PREPARED',None,None
    elif args.decode:
        status,bound,v = read_raw(args.decode,m)
    elif args.native:
        status,bound,v = native(m,args.solver,folder,args.seconds)
    else:
        status,bound,v = gams(m,args,folder)
    report = initial[1]
    if v is not None:
        _,candidate = verify_solution(m,counts,v,a,b)
        if objective(candidate)<objective(report)-1e-10:
            report,source = candidate,name+' solver'
    elif bound is not None and (not math.isfinite(bound) or abs(bound)>=1e19):
        bound = None
    export(folder,report)
    summary.append(comparison(name,status,source,report,bound))
    write(root/'comparison.csv','scenario status source tmax cost z3 objective bestBound relativeGap gap10Met km serviceMin waitingMin TimeRef CostRef',summary)
    print(summary[-1])


if __name__=='__main__':
    main()
