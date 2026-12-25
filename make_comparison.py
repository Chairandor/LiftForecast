from pathlib import Path
import xml.etree.ElementTree as ET
import shutil
base=Path('DormCampusSchedule.alp').read_text('utf8')
def change(a,b):
 global base
 assert base.count(a)==1,a
 base=base.replace(a,b)
change('private int currentPassengerAssignment(Student student) {','''private static final String POLICY = "POLICY_TAG";
private long demandSeed;
private StringBuilder logRows = new StringBuilder("campus_s,car,from_floor,to_floor,wait_s,ride_s\\n");
private int requiredCar(Student s) {
    int floor = Math.max(s.originFloor, s.destinationFloor) + 1;
    if ("Parity".equals(POLICY)) return floor % 2 == 1 ? 0 : 1;
    if ("Zone".equals(POLICY)) return floor >= 8 ? 0 : 1;
    return -1;
}
public void saveResults() {
    String key = POLICY + "_" + serviceWeekday + "_" + demandSeed;
    try {
        java.nio.file.Files.writeString(DEMAND_DIR.resolve(key + "_rides.csv"), logRows);
        java.nio.file.Files.writeString(DEMAND_DIR.resolve(key + "_summary.csv"),
            "sim_s,boarded,transported,stairs,reads,switches,waiting,wait_s,ride_s\\n"
            + time()+","+boardedCount+","+transportedCount+","+stairsFinished+","+publicScreenReads+","
            +publicScreenSwitches+","+screenWaiting.size()+","+toCampusSeconds(waitSeconds)+","+toCampusSeconds(rideSeconds)+"\\n");
    } catch (java.io.IOException ex) { throw new java.io.UncheckedIOException(ex); }
}
private int currentPassengerAssignment(Student student) {
    if (requiredCar(student) >= 0) return requiredCar(student);''')
change('long seed = Long.parseLong(config[1]);','long seed = Long.parseLong(config[1]); demandSeed = seed;')
change('int choice = preferred;','''int required = requiredCar(student);
    if (required >= 0 && preferred < 2) preferred = required;
    int choice = preferred;''')
change('if (i == 2 && !freightTripAllowed(student))','if ((i < 2 && required >= 0 && i != required) || (i == 2 && !freightTripAllowed(student)))')
change('student.passengerCar = student.screenTravel;', 'student.passengerCar = requiredCar(student) < 0 ? student.screenTravel : requiredCar(student);')
change('student.boardedAt = time();','''student.boardedAt = time();
if (student.activeLift < 2 && requiredCar(student) >= 0 && requiredCar(student) != student.activeLift)
    throw new IllegalStateException("Wrong passenger car");
student.measuredWait = student.waitBeforeSwitch + (student.waitStartedAt < 0 ? 0 : time()-student.waitStartedAt);''')
change('int screenTravel = -1;', 'double measuredWait;\nint screenTravel = -1;')
change('rideSeconds += time() - student.boardedAt;', '''logRows.append(toCampusSeconds(time())).append(",").append(student.activeLift).append(",")
    .append(student.originFloor+1).append(",").append(student.destinationFloor+1).append(",")
    .append(toCampusSeconds(student.measuredWait)).append(",").append(toCampusSeconds(time()-student.boardedAt)).append("\\n");
rideSeconds += time() - student.boardedAt;''')
change('<SeedValue>42</SeedValue>', '<SeedValue>42</SeedValue>\n        <AfterSimulationRunCode><![CDATA[root.saveResults();]]></AfterSimulationRunCode>')
for tag in ['Base','Parity','Zone']:
 d=Path('comparison')/tag
 d.mkdir(parents=True,exist_ok=True)
 for p in Path('.').glob('*.csv'):
    if not p.name.startswith('planned_'): shutil.copyfile(p,d/p.name)
 s=base.replace('POLICY_TAG',tag).replace('DormCampusLiftGuide','Lift'+tag).replace('dorm_campus_lift_guide','lift_'+tag.lower()).replace('realTimeScaled','virtualTime').replace('A/B 客梯同组',{'Base':'A/B 原策略','Parity':'A 单 B 双','Zone':'A 高 B 低'}[tag])
 ET.fromstring(s)
 (d/('Lift'+tag+'.alp')).write_bytes(s.encode())


