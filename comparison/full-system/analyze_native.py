"""Compare only CSV files exported by AnyLogic's native Simulation experiment."""
from pathlib import Path
import csv, math, statistics
from collections import Counter
ROOT=Path(__file__).resolve().parent
TAGS=['Base','Parity','Zone']

def load(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))
def need(x,msg):
    if not x: raise AssertionError(msg)
def close(a,b):
    return math.isclose(a,b,rel_tol=1e-8,abs_tol=1e-4)
def write(name,rows):
    if not rows:return
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader();out.writerows(rows)
def p95(values):
    return sorted(values)[math.ceil(.95*len(values))-1]
def measure(tag,scope,rides):
    if not rides: return
    w=[float(r['wait_s']) for r in rides]; t=[float(r['ride_s']) for r in rides]
    counts=Counter(r['car'] for r in rides)
    return dict(strategy=tag,scope=scope,rides=len(rides),A=counts['0'],B=counts['1'],C=counts['2'],
        mean_wait_s=round(statistics.mean(w),4),median_wait_s=round(statistics.median(w),4),p95_wait_s=round(p95(w),4),
        max_wait_s=round(max(w),4),over60_pct=round(100*sum(x>60 for x in w)/len(w),4),
        mean_ride_s=round(statistics.mean(t),4),mean_wait_ride_s=round(statistics.mean(w)+statistics.mean(t),4))
def main():
    summaries=[]; metrics=[]; lift_rows=[]; trip_stats=[]
    same_files=['scenario.csv','periods.csv','residence.csv','timetable.csv','planned_MON.csv','3d/liftforecast-resident.dae']
    base={name:(ROOT/'Base'/name).read_bytes() for name in same_files}
    for tag in TAGS:
        d=ROOT/tag
        cfg,=load(d/'scenario.csv'); key=f"{tag}_{cfg['weekday']}_{cfg['seed']}"
        for name in same_files:
            need(base[name]==(d/name).read_bytes(),f'{tag} inputs differ: {name}')
        for kind in ('summary','rides','trips','lifts'):
            need((d/f'{key}_{kind}.csv').exists(),f'Missing native export {tag}: {kind}')
        s,=load(d/f'{key}_summary.csv')
        rides=load(d/f'{key}_rides.csv');trips=load(d/f'{key}_trips.csv');lifts=load(d/f'{key}_lifts.csv')
        need(float(s['sim_s'])==18000.0,f'{tag} not complete')
        need(all(s[k]=='true' for k in ('large_enabled','small_enabled','phone_enabled')),f'{tag} impacts disabled')
        need(all(int(s[k])>0 for k in ('large_reads','small_passenger_reads','phone_reads')),f'{tag} impact not exercised')
        need(len(rides)==int(s['transported']),f'{tag} ride count')
        need(len(trips)==int(s['finished']),f'{tag} trip count')
        need(int(s['boarded'])>=len(rides),f'{tag} boarding count')
        need(int(s['waiting'])==0 and int(s['boarded'])==len(rides),f'{tag} remaining queue/riders')
        need(len(lifts)==3 and sum(int(x['riders']) for x in lifts)==len(rides),f'{tag} lift counts')
        for r in rides:
            start,board,alight,w,rt=[float(r[k]) for k in ('release_s','board_s','alight_s','wait_s','ride_s')]
            car,f,t=[int(r[k]) for k in ('car','from_floor','to_floor')]
            need(0<=start<=board<=alight<=86400.0001 and w>=0 and w<=board-start+1e-4 and close(rt,alight-board),r)
            need(min(f,t) in (1,2) and 3<=max(f,t)<=12,r)
            if car==2:
                # Freight accepts calls only while open. Accepted occupants may finish later.
                need(min(f,t)==1 and 28800-1e-4<=board<=50400+1e-4,r)
            elif tag=='Parity':need(car==int(max(f,t)%2==0),r)
            elif tag=='Zone':need(car==int(max(f,t)<8),r)
            else:need(car in (0,1),r)
        for col in ['wait_s','ride_s']:
            need(close(sum(float(r[col]) for r in rides),float(s[col])),f'{tag} {col} mismatch')
        td=[float(r['end_s'])-float(r['start_s']) for r in trips]
        need(all(x>=0 for x in td) and close(sum(td),float(s['travel_s'])),f'{tag} trip times mismatch')
        modes=Counter(r['mode'] for r in trips)
        need(sum(modes[k] for k in ('A','B','C'))==len(rides) and modes['stairs']==int(s['stairs']),f'{tag} modes mismatch')
        need(sum(r['late']=='true' for r in trips)==int(s['late']),f'{tag} late count mismatch')
        need(sum(int(r['class_start_s'])>=0 for r in trips)==int(s['class_finished']),f'{tag} class count mismatch')
        scopes={'all':rides,'morning_release':[r for r in rides if 30600<=float(r['release_s'])<31800],
                'low':[r for r in rides if max(int(r['from_floor']),int(r['to_floor']))<8],
                'high':[r for r in rides if max(int(r['from_floor']),int(r['to_floor']))>=8],
                'down':[r for r in rides if int(r['from_floor'])>2],'up':[r for r in rides if int(r['from_floor'])<=2]}
        for floor in range(3,13):scopes[f'{floor}F']=[r for r in rides if max(int(r['from_floor']),int(r['to_floor']))==floor]
        metrics.extend(v for scope,g in scopes.items() if (v:=measure(tag,scope,g)))
        summaries.append(dict(strategy=tag,**s));lift_rows.extend(dict(strategy=tag,**r) for r in lifts)
        trip_stats.append(dict(strategy=tag,completed=len(trips),A=modes['A'],B=modes['B'],C=modes['C'],stairs=modes['stairs'],
            mean_door_to_door_s=round(statistics.mean(td),4),p95_door_to_door_s=round(p95(td),4),
            class_finished=s['class_finished'],late=s['late'],late_pct=round(100*int(s['late'])/int(s['class_finished']),4)))
        print(tag,'validated',len(rides),'rides',len(trips),'completed trips')
    write('native_summary.csv',summaries);write('native_metrics.csv',metrics);write('native_lifts.csv',lift_rows);write('native_trips.csv',trip_stats)
    for row in metrics:
        if row['scope'] in ('all','morning_release','low','high'):print(row)
    for row in trip_stats:print(row)
if __name__=='__main__':main()
