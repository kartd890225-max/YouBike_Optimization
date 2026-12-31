"""Optional OR-Tools 9.14.6206 integer cross-check, independent of GAMS."""
import argparse
from pathlib import Path
from ortools.sat.python import cp_model
from run import CAP, INV, LOAD, MIN, ROOT, check, export, matrix, replay, write

NODES = list(CAP)
STATIONS = NODES[:-1]
SCALE = 125  # 0.008 min divides every travel and service duration exactly
# Warm start from a previous feasible run. Only the station order matters.
PLAN = [
    ('V2','E',3), ('V1','C',8), ('V3','E',4), ('V2','B',-3),
    ('V1','B',-8), ('V2','B1',6), ('V3','D',-4), ('V3','B1',4),
    ('V2','B',-6), ('V1','C',8), ('V3','A',-4), ('V3','E',1),
    ('V2','C',4), ('V1','B',-8), ('V3','A',-1), ('V2','A',-4),
]

def ticks(dist):
    times = {ij:d*300 for ij,d in dist.items()}
    check(all(t.denominator==1 for t in times.values()), 'unsupported precision')
    return {ij:int(t) for ij,t in times.items()}


def seed(dist):
    tt = ticks(dist)
    free = dict.fromkeys(CAP,0)
    state = {k:('O',0,0) for k in LOAD}
    rows = []
    position = dict.fromkeys(LOAD,1)
    for k,j,n in PLAN:
        position[k] += 1
        i,t,q = state[k]
        s = max(t+tt[i,j],free[j])
        f = s+SCALE*(3+2*abs(n))
        state[k] = j,f,q+n
        free[j] = f
        rows.append((k,position[k],i,j,max(0,n),max(0,-n),s/SCALE,f/SCALE,q+n,None))
    return rows


def solve(dist, scenario, folder, seconds, workers):
    tt = ticks(dist)
    initial = seed(dist)
    time,cost,*_ = replay(dist,initial)
    limits = [round(time*SCALE),round(cost*SCALE*50)]
    by_time = scenario=='S1'
    horizon = limits[0] if by_time else limits[1]//45
    delta = 5*SCALE+min(t for (i,j),t in tt.items() if i!=j and j!='O')
    model = cp_model.CpModel()
    bit = lambda: model.new_bool_var('')
    var = lambda ub: model.new_int_var(0,ub,'')
    makespan = var(horizon)
    visits, routes, work = [],{},[]
    final = [model.new_int_var(MIN[i],CAP[i]-MIN[i],'') for i in STATIONS]
    first = [[] for _ in STATIONS]
    last = [[] for _ in STATIONS]
    seedmap = {(k,p):row for row in initial for k,p in [row[:2]]}
    ends = []
    for k,weight in zip(LOAD,[42,35,28]):
        # Cost >= (45 + weight) * this crew's busy ticks.
        count = (horizon if by_time else limits[1]//(45+weight))//delta
        routes[k] = []
        prev,finish,load,active = 6,0,0,1
        busy = []
        for p in range(2,count+2):
            on = bit()
            node = var(6)
            travel = var(max(tt.values()))
            model.add_allowed_assignments([prev,node,on,travel] if p>2 else [node,on,travel],
                [(a,b,int(a!=b),tt[i,j]) if p>2 else (b,int(a!=b),tt[i,j])
                 for a,i in enumerate(NODES) for b,j in enumerate(NODES)
                 if (p>2 or i=='O') and (i==j or j!='O')])
            model.add(on<=active)
            q,amount = var(LOAD[k]),var(LOAD[k])
            model.add_abs_equality(amount,q-load)
            model.add(amount>=on)
            model.add(amount<=LOAD[k]*on)
            start,end = var(horizon),var(horizon)
            model.add(start>=finish+travel)
            model.add(start==finish).only_enforce_if(~on)
            duration = SCALE*(3*on+2*amount)
            model.add(end==start+duration)
            busy.append(travel+duration)
            before,after = var(99),var(99)
            model.add(after==before+load-q)
            model.add_element(node,list(CAP.values()),cap:=var(99))
            model.add(before<=cap)
            model.add(after<=cap)
            incoming,outgoing = [],[]
            for idx,i in enumerate(STATIONS):
                head,tail = bit(),bit()
                first[idx].append(head)
                last[idx].append(tail)
                incoming.append(head)
                outgoing.append(tail)
                model.add(node==idx).only_enforce_if([head])
                model.add(node==idx).only_enforce_if([tail])
                model.add(before==INV[i]).only_enforce_if(head)
                model.add(after==final[idx]).only_enforce_if(tail)
            for other,loc,s,f,pre,post,ins,outs,enabled in visits:
                # Same crew visits are already ordered.
                for reverse in range(1 if other==k else 2):
                    edge = bit()
                    model.add(node==loc).only_enforce_if(edge)
                    if reverse:
                        outgoing.append(edge)
                        ins.append(edge)
                        model.add(s>=end).only_enforce_if(edge)
                        model.add(pre==after).only_enforce_if(edge)
                    else:
                        incoming.append(edge)
                        outs.append(edge)
                        model.add(start>=f).only_enforce_if(edge)
                        model.add(before==post).only_enforce_if(edge)
            visits.append((k,node,start,end,before,after,incoming,outgoing,on))
            routes[k].append((on,node,start,end,q))
            hint = seedmap.get((k,p))
            model.add_hint(on,int(hint is not None))
            if hint:
                for x,v in zip((node,start,end,q),(NODES.index(hint[3]),round(hint[6]*SCALE),
                                                   round(hint[7]*SCALE),hint[8])):
                    model.add_hint(x,v)
            prev,finish,load,active = node,end,q,on
        model.add(load==0)
        ends.append(finish)
        work.append(weight*sum(busy))
    for *_,ins,outs,on in visits:
        model.add(sum(ins)==on)
        model.add(sum(outs)==on)
    for idx,i in enumerate(STATIONS):
        unused = bit()
        model.add(sum(first[idx])+unused==1)
        model.add(sum(last[idx])+unused==1)
        model.add(final[idx]==INV[i]).only_enforce_if(unused)
    model.add(sum(final)==91)
    model.add_max_equality(makespan,ends)
    objective = makespan if by_time else 45*makespan+sum(work)
    unit = SCALE if by_time else SCALE*50
    model.add(objective<=limits[0 if by_time else 1])
    # 38 net deliveries, >=5 pickups and >=2+4+1 deliveries.
    busy_floor = 188*SCALE + 11*(delta-5*SCALE) + min(tt['O',i] for i in STATIONS)
    model.add(objective >= ((busy_floor+2)//3 if by_time else 50*busy_floor))
    model.minimize(objective)
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = workers
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.log_search_progress = True
    solver.parameters.log_to_stdout = False
    folder.mkdir()
    with (folder/'solve.log').open('w') as log:
        solver.log_callback = lambda msg: print(msg,file=log)
        status = solver.solve(model)
    check(status not in (cp_model.MODEL_INVALID,cp_model.INFEASIBLE),solver.status_name(status))
    rows = initial
    source = 'verified seed'
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        source = 'CP-SAT'
        rows = []
        for k,route in routes.items():
            i,load = 'O',0
            for p,variables in enumerate(route,2):
                on,node,s,f,q = map(solver.value,variables)
                if on:
                    j = NODES[node]
                    rows.append((k,p,i,j,max(q-load,0),max(load-q,0),s/SCALE,f/SCALE,q,None))
                    i,load = j,q
    result = replay(dist,rows)
    z = result[0 if by_time else 1]
    if source=='CP-SAT':
        check(abs(solver.objective_value/unit-z)<1e-5,'objective')
    export(folder,result)
    lower = solver.best_objective_bound/unit
    return [scenario,solver.status_name(status),source,z,lower,(z-lower)/z,*result[:2],
            *map(len,routes.values())]


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--seconds',type=float,default=30)
    args = parser.parse_args()
    args.folder.mkdir()
    dist = matrix(ROOT/'input/distance_matrix.csv')
    results = []
    for name in ('S1','S2'):
        row = solve(dist,name,args.folder/name,args.seconds,4)
        print(row,flush=True)
        results.append(row)
        write(args.folder/'comparison.csv','scenario status source incumbent bound relativeGap tmax cost visitsV1 visitsV2 visitsV3',results)
