"""Paired demand replay. Run at repository root with Python 3.10+ and Java 17."""
from pathlib import Path
import tempfile,subprocess,shutil,csv,statistics,math,os
from collections import defaultdict
JDK=Path(os.environ.get('JAVA_HOME',r'G:\Program Files\AnyLogic 8.9 Personal Learning Edition\jre'))/'bin'
def demand():
 s=Path('DormCampusSchedule.alp').read_text('utf8')
 def part(a,b):return s[s.index(a):s.index(b,s.index(a))]
 src='class Demand {\n'+part('private static final int CAMPUS_DAY_MINUTES','private String campusClock')+part('private static final class DemandGroup','private boolean freightTripAllowed(Student')+"""
 public static void main(String[] args) throws Exception {
 var dir=java.nio.file.Path.of(".");
 var cfg=rows(dir.resolve("scenario.csv"),"weekday,seed,freight_share,idle_trip_chance,urgent_stair_share").get(0);
 double freight=share(cfg[2]),idle=share(cfg[3]);
 for(String day:new String[]{"MON","TUE","WED","THU","FRI"})for(int k=0;k<5;k++) {
 long seed=Long.parseLong(cfg[1])+k;
 var trips=buildDemand(dir,day,0,1440,seed,freight,share(cfg[4]));
 var rng=new java.util.Random(seed ^ 0x4652454554494D45L);
 var residents=initializeResidents(dir,trips,rng);
 StringBuilder out=new StringBuilder();
 for(int tick=0;tick<36000;tick++){
 int t=tick*12/5;
 for(var r:residents.values()){
 if(r.activeTrip!=null && t>=r.activeTrip.due+90)r.complete(r.activeTrip.toFloor,t);
 var x=r.decide(t,idle,freight,rng);
 if(x!=null)out.append(t+","+x.fromFloor+","+x.toFloor+","+x.person.hashCode()+","+(x.stairBank>=0?3:x.freight&&freightTripAllowed(day,t,x.fromFloor,x.toFloor)?2:0)+"\\n");
 }}
 java.nio.file.Files.writeString(java.nio.file.Path.of(args[0],day+"_"+seed+".csv"),out);
 }}
}"""
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'Demand.java'
  p.write_text(src,'utf8')
  subprocess.run([shutil.which('javac') or JDK/'javac.exe','-encoding','UTF-8',p],check=True)
  subprocess.run([shutil.which('java') or JDK/'java.exe','-cp',tmp,'Demand',tmp],check=True)
  for f in sorted(Path(tmp).glob('*.csv')):
   yield f.stem,[tuple(map(int,r)) for r in csv.reader(f.open())]

class Car:
 def __init__(self,i):
  self.i=i
  self.cap=(10,10,12)[i]
  self.floor=1
  self.direction=0
  self.q=defaultdict(list)
  self.inside=[]
  self.due=0
  self.moving=0
 def score(self,f):
  delta=self.floor-f
  if self.i==2:
   approach=4*abs(delta)+14*(delta*self.direction>0)+6
  else:
   approach=0 if not delta and not self.moving else (29 if self.direction else 17)
   if self.q.get(f) and delta*self.direction<0:
    approach=4+8*len({x for x in list(self.q)+[p[2] for p in self.inside] if min(f,self.floor)<x<max(f,self.floor)})
  return approach+4+.8*len(self.inside)+16*(self.i!=2 and len(self.inside)==self.cap)
 def step(self,t,done):
  self.floor+=self.moving
  self.moving=0
  f=self.floor
  stop=False
  for p in self.inside[:]:
   if p[2]==f:
    done.append((*p,self.i,t-p[3]))
    self.inside.remove(p)
    stop=True
  if not self.inside and f in self.q:
   self.direction=1 if self.q[f][0][2]>f else -1
  for p in self.q.get(f,[])[:]:
   if len(self.inside)<self.cap and (p[2]-f)*self.direction>0:
    self.inside.append((*p,t))
    self.q[f].remove(p)
    stop=True
  if f in self.q and not self.q[f]: del self.q[f]
  if stop:
   self.due=t+7
   return
  if not self.inside and not self.q:
   self.direction=0
   self.due=None
   return
  if not self.inside and not any((x-f)*self.direction>0 for x in self.q):
   self.direction=1 if min(self.q,key=lambda x:self.q[x][0][0])>f else -1
  self.moving=self.direction
  self.due=t+4
  assert 1<=f+self.moving<=12

def simulate(rows,policy,screen=True):
 cars=[Car(i) for i in range(3)]
 done=[]
 turn=stairs=k=0
 for c in cars:c.due=None
 while True:
  t=min([c.due for c in cars if c.due is not None]+[rows[k][0] if k<len(rows) else math.inf])
  if t==math.inf:break
  while k<len(rows) and rows[k][0]==t:
   _,f,g,h,planned=rows[k];k+=1
   home=max(f,g)
   allowed=[[0,1],[int(home%2==0)],[int(home<8)]][policy]
   if planned==3:
    stairs+=1
    continue
   if f<=2 and screen:
    b=h%11
    pref=2 if planned==2 else allowed[h%len(allowed)]
    cost={i:cars[i].score(f)+4*(g-f)+(0 if i==pref else 4) for i in allowed}
    if f==1 and 28800<=t<50400:cost[2]=cars[2].score(f)+4*(g-f)+18
    cost[3]=12+(g-f)*(18+b*1.1)
    best=min(cost,key=cost.get)
    i=best if cost[best]+3+.45*b<cost[pref] else pref
    if i==3:
     stairs+=1
     continue
   elif planned==2:i=2
   elif policy:i=allowed[0]
   else:i=next((j for j in allowed if cars[j].q.get(f)),turn)
   assert i==2 or i in allowed
   if i!=2 and not any(c.q.get(f) for c in cars[:2]):turn=1-turn
   c=cars[i]
   c.q[f].append((t,f,g))
   if c.due is None:c.due=t
  for c in cars:
   if c.due==t:c.step(t,done)
 assert len(done)+stairs==len(rows)
 return done,stairs

def metrics(done):
 w=[p[3]-p[0] for p in done]
 r=[p[5] for p in done]
 mean=statistics.mean
 return [len(w),*[sum(p[4]==i for p in done) for i in range(3)],mean(w),sorted(w)[math.ceil(.95*len(w))-1],mean(r),mean(w)+mean(r),100*sum(x>60 for x in w)/len(w)]
def run():
 dst=Path('comparison')
 head=['rides','A','B','C','wait_s','p95_s','ride_s','total_s','over60_pct']
 pooled=defaultdict(list)
 with (dst/'runs.csv').open('w',newline='') as file:
  out=csv.writer(file)
  out.writerow(['day_seed','screen','policy','trips','stairs']+head)
  for name,rows in demand():
   for screen in [True,False]:
    for i,label in enumerate(['Base','Parity','Zone']):
     done,stairs=simulate(rows,i,screen)
     out.writerow([name,int(screen),label,len(rows),stairs]+metrics(done))
     for scope,pred in [('all',lambda p:True),('morning',lambda p:30600<=p[0]<31800),('low',lambda p:max(p[1:3])<8),('high',lambda p:max(p[1:3])>=8)]:
      pooled[int(screen),scope,label].extend(filter(pred,done))
 with (dst/'estimates.csv').open('w',newline='') as file:
  out=csv.writer(file)
  out.writerow(['screen','scope','policy']+head)
  for key,data in sorted(pooled.items()):out.writerow([*key,*[round(x,3) for x in metrics(data)]])
if __name__=='__main__':run()
