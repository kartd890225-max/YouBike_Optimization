"""Final V1.0. Standard library only. Run from any directory."""
import argparse
import csv
import math
import shutil
import subprocess
import tempfile
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAP = dict(A=60, B=99, C=98, D=21, E=17, B1=20, O=0)
INV = dict(A=6, B=0, C=60, D=2, E=13, B1=10, O=0)
LOAD = dict(V1=8, V2=6, V3=4)
RATE = dict(V1=1.2, V2=1., V3=.8)
MIN = {i: (c+3)//4 if i in 'ABCDE' else 0 for i,c in CAP.items()}
EPS = 1e-5
W = F(9,10)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def matrix(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    check(len(rows)==8 and all(len(r)==8 for r in rows), '7x7 with headers')
    check(rows[0][0] in ('I','km'), 'expected I or km header')
    check(set(rows[0][1:])==set(CAP)=={r[0] for r in rows[1:]}, 'nodes')
    dist = {(r[0],j): F(v) for r in rows[1:] for j,v in zip(rows[0][1:],r[1:])}
    check(all(v>=0 and (i!=j or v==0) for (i,j),v in dist.items()), 'distance')
    check(all(v==dist[j,i] for (i,j),v in dist.items()), 'asymmetric distance')
    return dist


def construct(dist):
    # Exact arithmetic for the feasible upper bound, including idle V2 and V3.
    here, time, route = 'O', F(0), []
    for src,dst,n in [('C','B',8)]*3 + [('C','B',1),('C','A',8),('C','A',1),('E','D',1),('B1','D',3)]:
        for j,bikes in [(src,n),(dst,-n)]:
            start = time + dist[here,j]*F(12,5)
            time = start + 3 + 2*n
            route.append(('V1',len(route)+2,here,j,max(bikes,0),max(-bikes,0),start,time,max(bikes,0),None))
            here = j
    return route, time, time*F(87,50)


def bounds(dist, scenario, refs=None):
    route,t,c = construct(dist)
    report = replay(dist,route)
    check(abs(report[0]-t)<EPS and abs(report[1]-c)<EPS, 'construction')
    delta = 5+min(v*F(12,5) for (i,j),v in dist.items() if i!=j and j!='O')
    if scenario=='S3':
        check(refs and min(refs)>0, 'positive proven references required')
        a,b = (F(1,2)/r for r in refs)
    else:
        a,b = (1,0) if scenario=='S1' else (0,1)
    bound = (a*t+b*c)/(a+b*W)
    r = 1+bound//delta
    return t,c,delta,r,1+3*(r-1),bound,a,b


def conserve(stock, onboard):
    check(sum(stock.values())+sum(onboard.values())==91, 'conservation')


def replay(dist, rows, rmax=None):
    # Rows carry actual GAMS arc, timing, load and event rank. No solver inventory used.
    state = {k:['O',0,0,False,0,0,0,1] for k in LOAD}
    routes,events,final,crews = [],[],[],[]
    visits = {i:[] for i in CAP}
    for k,p,i,j,take,give,start,end,after,rank in rows:
        here,q,prev,done,km,move,service,last = state[k]
        check(i==here and p==last+1, 'continuity')
        check(all(math.isfinite(v) and abs(v-round(v))<EPS and round(v)>=0
                  for v in (take,give,after)), 'integer')
        take,give,after = map(round,(take,give,after))
        if i==j:
            check(not (take or give or rank) and abs(start-prev)<EPS and abs(end-prev)<EPS and after==q, 'padding')
            state[k][3],state[k][-1] = True,p
            continue
        check(not done, 'restart')
        check(j!='O' and j in CAP, 'destination')
        check(not (take and give), 'mixed')
        check(take+give>0, 'empty visit')
        check(0<=q+take-give<=LOAD[k], 'load')
        check(after==q+take-give, 'reported load')
        leg = float(dist[i,j])
        arrival = prev+leg*2.4
        duration = 3+2*(take+give)
        check(start+EPS>=arrival and abs(end-start-duration)<EPS, 'time')
        visits[j].append((start,end,k,p,take,give,rank))
        routes.append((k,p,i,j,take,give,q,after,arrival,start,end,start-arrival,leg))
        state[k] = [j,after,end,False,km+leg,move+leg*2.4,service+duration,p]
    tmax = max(v[2] for v in state.values())
    cost = 0
    for k,(here,q,t,done,d,m,l,last) in state.items():
        check(not rmax or last==rmax, 'missing positions')
        check(q==0, 'terminal load')
        w = tmax-m-l
        check(w>=-EPS, 'waiting')
        c = RATE[k]*(m+l+.3*w)
        cost += c
        crews.append((k,here,t,d,m,l,w,c))
    stock = INV.copy()
    for i,items in visits.items():
        prev = 0
        for slot,(start,end,k,p,take,give,rank) in enumerate(sorted(items),2):
            check(start+EPS>=prev, 'overlap')
            check(rank is None or abs(rank-slot)<EPS, 'rank')
            before = stock[i]
            stock[i] += give-take
            check(0<=stock[i]<=CAP[i], 'inventory')
            events.append((i,slot,k,p,start,end,before,stock[i]))
            prev = end
        check(MIN[i]<=stock[i]<=CAP[i]-MIN[i], 'service '+i)
        final.append((i,INV[i],stock[i],CAP[i]-stock[i],MIN[i],CAP[i]-MIN[i]))
    conserve(stock,{k:v[1] for k,v in state.items()})
    return tmax,cost,routes,events,final,crews


def number(x):
    return format(float(x),'.17g')


def include(dist,info):
    t,c,delta,r,e,bound,a,b = info
    data = [f'Sets R /1*{r}/, Evt /1*{e}/, N /A,B,C,D,E,B1,O/, S(N) /A,B,C,D,E/,',
            ' BS(N) /B1/, O(N) /O/, V /V1,V2,V3/;',
            'Scalars SPD, PT /2/, UT /2/, ST /3/, Wr /0.3/, Br /0.25/, Er /0.25/,',
            f' TimeCoef /{number(a)}/, CostCoef /{number(b)}/, TBound /{number(math.nextafter(float(bound),math.inf))}/, MTime;',
            'Parameters Init(V), ORG(N,V), MinB(N), MinE(N), TT(N,N);']
    for name,domain,values in [('Cap','N',CAP),('Inv','N',INV),('Load','V',LOAD),('Rate','V',RATE),
                               ('Dist','N,N',{i+'.'+j:number(v) for (i,j),v in dist.items()})]:
        data.append(f'Parameter {name}({domain}) /')
        data.extend(f'{key} {value}' for key,value in values.items())
        data.append('/;')
    data.extend(["ORG('O',V)=1; Init(V)=0; SPD=25/60; MTime=TBound;",
                 'MinB(S)=ceil(Br*Cap(S)); MinE(S)=ceil(Er*Cap(S));',
                 'alias(N,Dest); TT(N,Dest)=Dist(N,Dest)/SPD;'])
    return '\n'.join(data)+'\n'


def write(path, header, rows):
    with path.open('w',newline='',encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([float(v) if isinstance(v,F) else v for v in row])


def export(folder,report):
    for name,header,rows in zip(('routes','events','final','crews'),(
            'K P origin destination pick u before after arrival start finish wait km',
            'station L K P start finish before after','station Inv h empty lower upper',
            'K terminal t d m l w c'),report[2:]):
        write(folder/(name+'.csv'),header,rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('km',type=Path)
    parser.add_argument('--source',required=True)
    parser.add_argument('--gams',default='gams')
    parser.add_argument('--prepare',action='store_true')
    args = parser.parse_args()
    dist = matrix(args.km)
    check(sum(CAP.values())==315 and sum(INV.values())==91 and
          all(2*MIN[i]<=CAP[i] and 0<=INV[i]<=CAP[i] for i in CAP),'snapshot')
    root = Path(tempfile.mkdtemp(prefix='run-',dir=ROOT/'output'))
    print(root,flush=True)
    shutil.copyfile(args.km,root/'km.csv')
    (root/'source.txt').write_text(args.source,encoding='utf8')
    construction = root/'construction'
    construction.mkdir()
    export(construction,replay(dist,construct(dist)[0]))
    refs,summary = {},[]
    for scenario in ('S1','S2','S3'):
        if scenario=='S3' and len(refs)!=2:
            print('S3 blocked: missing proven references')
            break
        folder = root/scenario
        folder.mkdir()
        info = bounds(dist,scenario,list(refs.values()))
        _,_,_,r,_,bound,a,b = info
        write(folder/'bounds.csv','T0 C0 delta RMax EvtMax TBound MTime TimeCoef CostCoef',
              [[*map(number,info[:6]),number(bound),number(a),number(b)]])
        (folder/'data.inc').write_text(include(dist,info),encoding='ascii')
        if args.prepare:
            continue
        subprocess.run([args.gams,str(ROOT/'model/youbike.gms'),'lo=2','lf=solve.log','o=solve.lst'],
                       cwd=folder,check=True)
        with (folder/'raw.csv').open() as stream:
            reader = csv.reader(stream)
            solve,status,obj,best,reported = next(reader)
            accepted = int(status) in (1,8)
            gap = abs(float(obj)-float(best))/max(abs(float(obj)),1e-12) if accepted else ''
            entry = [scenario,solve,status,obj if accepted else '',best,gap,'','','','', 'pending']
            summary.append(entry)
            def save():
                write(root/'comparison.csv','scenario solveStatus modelStatus incumbent bound relativeGap tmax cost TimeRef CostRef replay',summary)
            save()
            if not accepted:
                entry[-1]='no solution'
                save()
                continue
            rows = [(k,int(p),i,j,*map(float,values)) for k,p,i,j,*values in reader]
        report = replay(dist,rows,r)
        time,cost = report[:2]
        export(folder,report)
        tight = abs(float(reported)-time)<EPS
        check(time<=float(bound)+EPS and float(reported)>=time-EPS, 'makespan')
        expected = float(a)*time+float(b)*cost
        slack = (float(reported)-time)*(float(a)+float(b)*float(W))
        check(abs(float(obj)-expected-slack)<EPS, 'objective')
        proven = int(solve)==1 and int(status)==1 and tight and float(obj)>0 and abs(float(obj)-float(best))<EPS
        if scenario!='S3' and proven:
            refs[scenario] = F(obj)
        entry[6:] = [time,cost,*[number(refs[s]) if s in refs else "" for s in ("S1","S2")],
                     'pass' if tight else 'slack tmax']
        save()


if __name__=='__main__':
    main()
