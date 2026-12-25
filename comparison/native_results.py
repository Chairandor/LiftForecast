"""Validate and compare completed AnyLogic runs only. No simulation."""
import math, csv, statistics, sys
from pathlib import Path
root=Path(__file__).resolve().parent
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def require(ok,label):
    if not ok: raise ValueError(label)
def main():
    output=[]
    summaries=[]
    for tag in ['Base','Parity','Zone']:
        directory=root/tag
        cfg,=read(directory/'scenario.csv')
        key=tag+'_'+cfg['weekday']+'_'+cfg['seed']
        if tag=='Base':
            inputs=[(directory/name).read_bytes() for name in ['periods.csv','scenario.csv','residence.csv','timetable.csv']]
        require(inputs==[(directory/name).read_bytes() for name in ['periods.csv','scenario.csv','residence.csv','timetable.csv']], 'Inputs differ')
        summary,=read(directory/(key+'_summary.csv'))
        rides=read(directory/(key+'_rides.csv'))
        require(float(summary['sim_s'])==18000 and len(rides)==int(summary['transported'])>0,key+' incomplete')
        require(int(summary['boarded'])==len(rides) and int(summary['waiting'])==0,key+' pending passengers')
        samples=[]
        for row in rides:
            t,w,r=map(float,[row['campus_s'],row['wait_s'],row['ride_s']])
            i,f,g=map(int,[row['car'],row['from_floor'],row['to_floor']])
            h=max(f,g)
            require(i in range(3) and 1<=min(f,g)<=2 and 3<=h<=12 and 0<=w+r<=t+1e-6 and t<=86400.001 and min(w,r)>=0,row)
            if i==2: require(2 not in (f,g) and 28800-1e-5<=t-r<=50400+1e-5,row)
            elif tag=='Zone': require(i==int(h<8),row)
            elif tag=='Parity': require(i==int(h%2==0),row)
            samples.append((w,r,h,i,t-r,f))
        for j,col in enumerate(['wait_s','ride_s']):
            require(math.isclose(sum(x[j] for x in samples),float(summary[col]),abs_tol=1e-4),col)
        summaries.append([key,*summary.values()])
        for scope,group in [('all',samples),('morning_board',[x for x in samples if 30600<=x[4]<31800]),('low',[x for x in samples if x[2]<8]),('high',[x for x in samples if x[2]>=8]),('down',[x for x in samples if x[5]>2]),('up',[x for x in samples if x[5]<=2])]:
            if not group: continue
            w=sorted(x[0] for x in group)
            n=len(w)
            avg=statistics.mean(w)
            ride=statistics.mean(x[1] for x in group)
            output.append([key,scope,n,*[sum(x[3]==i for x in group) for i in range(3)],*[round(x,4) for x in (avg,statistics.median(w),w[math.ceil(.95*n)-1],ride,avg+ride,100*sum(v>60 for v in w)/n)]])
    for name,head,rows in [('native_metrics',['run','scope','n','A','B','C','mean_wait_s','median_wait_s','p95_wait_s','mean_ride_s','mean_total_s','over60_pct'],output),('native_counts',['run',*summary.keys()],summaries)]:
        with (root/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
            writer=csv.writer(f)
            writer.writerow(head)
            writer.writerows(rows)
        for row in rows: print(*row)
if __name__=='__main__': main()
