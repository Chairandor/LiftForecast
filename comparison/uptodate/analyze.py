"""Verify and summarize six native AnyLogic experiments; no simulation here."""
from pathlib import Path
import csv, json, math, statistics, hashlib
from collections import Counter
root=Path(__file__).resolve().parent
manifest=json.loads((root/'manifest.json').read_text())
settings=manifest['settings']
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def out(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def assertclose(a,b):
    assert math.isclose(a,b,abs_tol=1e-4,rel_tol=1e-8),(a,b)
def pq(values,q):
    return sorted(values)[math.ceil(q*len(values))-1] if values else math.nan
def mean(x):return round(statistics.mean(x),4) if x else math.nan
rows=[];floor_rows=[];lift_rows=[];summary_rows=[]
for name,(policy,large,small,phone) in settings.items():
    d=root/name
    if not (d/f'{policy}_MON_42_summary.csv').exists():
        print('PENDING',name);continue
    for p,h in manifest['input_sha256'].items():
        assert hashlib.sha256((d/p).read_bytes()).hexdigest()==h,(name,p)
    assert (d/'planned_MON.csv').read_bytes()==(root/'Off'/'planned_MON.csv').read_bytes()
    prefix=f'{policy}_MON_42_'
    s,=read(d/(prefix+'summary.csv'))
    rides=read(d/(prefix+'rides.csv'));trips=read(d/(prefix+'trips.csv'));lifts=read(d/(prefix+'lifts.csv'))
    assert float(s['sim_s'])==18000,(name,s)
    assert [s[k]=='true' for k in ('large_enabled','small_enabled','phone_enabled')]==[large,small,phone],(name,s)
    for k,v in [('large_reads',large),('phone_reads',phone)]:
        assert (int(s[k])>0)==v,(name,k,s[k],v)
    if small:assert int(s['small_passenger_reads'])>0
    assert len(rides)==int(s['transported']) and len(trips)==int(s['finished'])
    assert int(s['boarded'])>=len(rides)
    assert sum(int(l['riders']) for l in lifts)==len(rides)
    counts=Counter(r['car'] for r in rides);modes=Counter(t['mode'] for t in trips)
    assert sum(modes[k] for k in ('A','B','C'))==len(rides)
    assert modes['stairs']==int(s['stairs'])
    wait=[float(r['wait_s']) for r in rides];ride=[float(r['ride_s']) for r in rides]
    dur=[float(t['end_s'])-float(t['start_s']) for t in trips]
    assertclose(sum(ride),float(s['ride_s']))
    if int(s['boarded'])==len(rides):assertclose(sum(wait),float(s['wait_s']))
    assertclose(sum(dur),float(s['travel_s']))
    assert sum(t['late']=='true' for t in trips)==int(s['late'])
    assert sum(int(t['class_start_s'])>=0 for t in trips)==int(s['class_finished'])
    for r in rides:
        f,t,car=[int(r[k]) for k in ('from_floor','to_floor','car')]
        assert min(f,t) in (1,2) and 3<=max(f,t)<=12
        if car==2:
            assert min(f,t)==1 and 28800-1e-4<=float(r['board_s'])<=50400+1e-4,(name,r)
        elif policy=='Parity':assert car==int(max(f,t)%2==0),(name,r)
        elif policy=='Zone':assert car==int(max(f,t)<8),(name,r)
        else:assert car in (0,1)
    for label,g in [('low_3_7',[r for r in rides if max(int(r['from_floor']),int(r['to_floor']))<8]),('high_8_12',[r for r in rides if max(int(r['from_floor']),int(r['to_floor']))>=8]),('morning_release',[r for r in rides if 30600<=float(r['release_s'])<31800])]+[(f'{i}F',[r for r in rides if max(int(r['from_floor']),int(r['to_floor']))==i]) for i in range(3,13)]:
        floor_rows.append(dict(experiment=name,scope=label,rides=len(g),mean_wait_s=mean([float(r['wait_s']) for r in g]),mean_ride_s=mean([float(r['ride_s']) for r in g])))
    lift_rows.extend(dict(experiment=name,**l) for l in lifts)
    rows.append(dict(experiment=name,policy=policy,large=large,small=small,phone=phone,completed=len(trips),boarded=s['boarded'],rides=len(rides),A=counts['0'],B=counts['1'],C=counts['2'],stairs=modes['stairs'],stairs_pct=round(100*modes['stairs']/len(trips),4),mean_wait_s=round(float(s['wait_s'])/int(s['boarded']),4),mean_ride_s=round(float(s['ride_s'])/int(s['transported']),4),mean_trip_s=mean(dur),P90_wait_s=pq(wait,.9),P95_wait_s=pq(wait,.95),max_wait_s=max(wait),peak_queue=s['peak_queue'],late=s['late'],class_completed=s['class_finished'],late_pct=round(100*int(s['late'])/int(s['class_finished']),4),queue_end=s['waiting'],onboard_end=int(s['boarded'])-len(rides),full_left_behind=sum(int(l['full_left_behind']) for l in lifts),AB_distance_m=sum(float(l['distance_m']) for l in lifts[:2]),phone_reads=s['phone_reads'],phone_stairs=s['phone_stairs'],phone_deferrals=s['phone_deferrals']))
    summary_rows.append(dict(experiment=name,**s))
    print('VALIDATED',name,rows[-1])
if rows:
    out(root/'results.csv',rows);out(root/'floor_metrics.csv',floor_rows);out(root/'lift_metrics.csv',lift_rows);out(root/'summary_raw.csv',summary_rows)
print('Completed',len(rows),'of',len(settings))
