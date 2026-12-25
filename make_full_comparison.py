from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent
DEST=ROOT/'comparison'/'full-system'
REF='a4ec09ccd29c48baee47b8a745217f01018d8ab8'

def blob(path):
    return subprocess.check_output(['git','show',f'{REF}:{path}'],cwd=ROOT)

source=blob('DormCampusSchedule.alp').decode('utf-8')

def edit(old,new):
    global source
    n=source.count(old)
    if n!=1: raise ValueError((old,n))
    source=source.replace(old,new)

edit('private int currentPassengerAssignment(Student student) {',r'''private static final String POLICY = "POLICY_TAG";
private long demandSeed;
private int smallPassengerReads, smallFreightReads;
private StringBuilder rideRows = new StringBuilder("person,release_s,board_s,alight_s,car,from_floor,to_floor,wait_s,ride_s\n");
private StringBuilder tripRows = new StringBuilder("person,start_s,end_s,from_floor,to_floor,mode,class_start_s,late\n");
private static int requiredCar(int from, int to) {
    int floor=Math.max(from,to);
    if(floor<=2) return -1;
    if("Parity".equals(POLICY)) return floor%2==1 ? 0 : 1;
    if("Zone".equals(POLICY)) return floor>=8 ? 0 : 1;
    return -1;
}
private static int requiredCar(Student s) {
    return requiredCar(s.originFloor+1,s.destinationFloor+1);
}
private static String policyDisplay() {
    return "Parity".equals(POLICY) ? "单双层 A单/B双" :
           "Zone".equals(POLICY) ? "高低层 A 8-12/B 3-7" : "原策略 A/B共用";
}
private static java.util.List<java.util.List<PhoneRider>> policyPhoneQueue(
        java.util.List<java.util.List<PhoneRider>> waiting, int index) {
    java.util.List<java.util.List<PhoneRider>> filtered=new java.util.ArrayList<>(13);
    for(int floor=0;floor<waiting.size();floor++) {
        java.util.List<PhoneRider> here=new java.util.ArrayList<>();
        for(PhoneRider rider: waiting.get(floor)) {
            int need=requiredCar(floor,rider.destination());
            if(need<0 || need==index) here.add(rider);
        }
        filtered.add(here);
    }
    return filtered;
}
public void saveResults() {
    String key=POLICY+"_"+serviceWeekday+"_"+demandSeed;
    try {
        java.nio.file.Files.writeString(DEMAND_DIR.resolve(key+"_rides.csv"),rideRows);
        java.nio.file.Files.writeString(DEMAND_DIR.resolve(key+"_trips.csv"),tripRows);
        java.nio.file.Files.writeString(DEMAND_DIR.resolve(key+"_summary.csv"),
          "sim_s,boarded,transported,stairs,waiting,wait_s,ride_s,finished,travel_s,class_finished,late,peak_queue,peak_s,peak_clear_s,large_enabled,small_enabled,phone_enabled,large_reads,large_reviews,large_switches,small_passenger_reads,small_freight_reads,phone_reads,phone_stairs,phone_deferrals\n"+
          time()+","+boardedCount+","+transportedCount+","+stairsFinished+","+screenWaiting.size()+","+toCampusSeconds(waitSeconds)+","+toCampusSeconds(rideSeconds)+","+
          finishedTravel+","+travelCampusSeconds+","+finishedClassDepartures+","+lateClassDepartures+","+peakQueueSize+","+peakQueueTime+","+peakQueueClearedAt+","+
          publicScreenDecisions+","+smallScreenDecisions+","+phoneDecisions+","+publicScreenReads+","+publicScreenRevisions+","+publicScreenSwitches+","+
          smallPassengerReads+","+smallFreightReads+","+phoneReads+","+phoneStairDepartures+","+phoneDeferrals+"\n");
        StringBuilder metrics=new StringBuilder("car,distance_m,operating_s,occupied_resource_s,riders,no_transfer_stops,full_left_behind\n");
        for(int i=0;i<3;i++) {
            LiftRunMetrics m=runLifts[i];
            metrics.append(i).append(",").append(m.distanceMeters).append(",").append(m.operatingSeconds).append(",")
                .append(m.occupiedResourceSeconds).append(",").append(m.completedRides).append(",")
                .append(m.noTransferStops).append(",").append(m.fullLeftBehind).append("\n");
        }
        java.nio.file.Files.writeString(DEMAND_DIR.resolve(key+"_lifts.csv"),metrics);
    } catch(java.io.IOException ex){throw new java.io.UncheckedIOException(ex);}
}
private int currentPassengerAssignment(Student student) {
    if(requiredCar(student)>=0) return requiredCar(student);''')
edit('long seed = Long.parseLong(config[1]);','long seed = Long.parseLong(config[1]); demandSeed=seed;')
edit('private boolean phoneDecisions = false;','private boolean phoneDecisions = true;')
edit('int choice = preferred;', '''int required=requiredCar(student);
    if(required>=0 && preferred>=0 && preferred<2) preferred=required;
    int choice = preferred;''')
edit('if (i == 2 && (student.changedHall || !freightTripAllowed(student)))',
     'if ((i<2 && required>=0 && i!=required) || (i == 2 && (student.changedHall || !freightTripAllowed(student))))')
edit('private int chooseAtPassengerSmallScreens(Student student) {','private int chooseAtPassengerSmallScreens(Student student) {\n    smallPassengerReads++;\n    int required=requiredCar(student);')
edit('double a = smallScreenWait(frame, 0, from);\n    double b = smallScreenWait(frame, 1, from);\n    boolean hasSpace = smallScreenCarHasSpace(frame.car(0)) || smallScreenCarHasSpace(frame.car(1));',
     '''double a = required==1 ? Double.POSITIVE_INFINITY : smallScreenWait(frame, 0, from);
    double b = required==0 ? Double.POSITIVE_INFINITY : smallScreenWait(frame, 1, from);
    boolean hasSpace = (required!=1 && smallScreenCarHasSpace(frame.car(0))) ||
                       (required!=0 && smallScreenCarHasSpace(frame.car(1)));''')
edit('if (!Double.isFinite(best)) return currentPassengerAssignment(student);','if (required>=0 || !Double.isFinite(best)) return currentPassengerAssignment(student);')
edit('if (student.freightHallExit > 0) return student.freightHallExit;','if (student.freightHallExit > 0) return student.freightHallExit;\n    if(smallScreenDecisions) smallFreightReads++;')
edit('student.passengerCar = student.screenTravel;', '''if(requiredCar(student)>=0) student.screenTravel=requiredCar(student);
        student.passengerCar = student.screenTravel;''')
edit('private int departurePhoneChoice(Student student) {','''private int departurePhoneChoice(Student student) {
    if(student.phoneSuggestion>=0 && student.phoneSuggestion<2 && requiredCar(student)>=0)
        return requiredCar(student);''')
edit('PhoneCarStart car = traffic.cars[index];\n        if (car == null) continue;',
     '''PhoneCarStart car = traffic.cars[index];
        int required=requiredCar(from,to);
        if(index<2 && required>=0 && index!=required) continue;
        if (car == null) continue;''')
edit('predictPhoneGroup(passengerCars.toArray(new PhoneCar[0]), traffic.passenger, from, to,\n        Double.POSITIVE_INFINITY, modes);',
     '''if("Base".equals(POLICY)) {
        predictPhoneGroup(passengerCars.toArray(new PhoneCar[0]), traffic.passenger, from, to,
            Double.POSITIVE_INFINITY, modes);
    } else {
        for(PhoneCar car:passengerCars) {
            predictPhoneGroup(new PhoneCar[]{car},policyPhoneQueue(traffic.passenger,car.start.index()),
                from,to,Double.POSITIVE_INFINITY,modes);
        }
    }''')
edit('return "大屏影响" + (publicScreenDecisions ? "开" : "关")','return policyDisplay()+"   ·   大屏影响" + (publicScreenDecisions ? "开" : "关")')
edit('student.boardedAt = time();','''student.boardedAt = time();
if(student.activeLift<2 && requiredCar(student)>=0 && student.activeLift!=requiredCar(student))
    throw new IllegalStateException("Wrong passenger car");''')
edit('waitSeconds += waited;\nrecordBoarding(student, waited);','waitSeconds += waited;\nstudent.measuredWait=waited;\nrecordBoarding(student, waited);')
edit('int screenTravel = -1;','double measuredWait;\nint screenTravel = -1;')
edit('rideSeconds += time() - student.boardedAt;',r'''rideRows.append(student.personKey).append(",").append(toCampusSeconds(student.runTripStartedAt)).append(",")
    .append(toCampusSeconds(student.boardedAt)).append(",").append(toCampusSeconds(time())).append(",")
    .append(student.activeLift).append(",").append(student.originFloor+1).append(",").append(student.destinationFloor+1).append(",")
    .append(toCampusSeconds(student.measuredWait)).append(",").append(toCampusSeconds(time()-student.boardedAt)).append("\n");
rideSeconds += time() - student.boardedAt;''')
edit('travelCampusSeconds += toCampusSeconds(now - student.runTripStartedAt);',r'''tripRows.append(student.personKey).append(",").append(toCampusSeconds(student.runTripStartedAt)).append(",")
    .append(toCampusSeconds(now)).append(",").append(student.originFloor+1).append(",").append(student.destinationFloor+1).append(",")
    .append(student.boardedAt>=0?String.valueOf("ABC".charAt(student.activeLift)):"stairs").append(",")
    .append(classStartSecond).append(",").append(classStartSecond>=0 && toCampusSeconds(now)>classStartSecond+1e-9).append("\n");
travelCampusSeconds += toCampusSeconds(now - student.runTripStartedAt);''')
edit('<SeedValue>42</SeedValue>','<SeedValue>42</SeedValue>\n        <AfterSimulationRunCode><![CDATA[root.saveResults();]]></AfterSimulationRunCode>')
# 1F/2F displays remain readable real-time status; the strategy label is shown in runtimeMode.
inputs=['periods.csv','residence.csv','scenario.csv','timetable.csv','3d/liftforecast-resident.dae']
for tag in ['Base','Parity','Zone']:
    d=DEST/tag
    d.mkdir(parents=True,exist_ok=True)
    for p in inputs:
        f=d/p
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(blob(p))
    # Preserve unique names/packages so AnyLogic can load all three projects at once.
    s=source.replace('POLICY_TAG',tag).replace('DormCampusLiftGuide','Full'+tag).replace('dorm_campus_lift_guide','full_'+tag.lower()).replace('realTimeScaled','virtualTime')
    ET.fromstring(s)
    (d/f'Full{tag}.alp').write_bytes(s.encode('utf-8'))
    print(tag,len(s),'model generated')
(DEST/'SOURCE_COMMIT.txt').write_text(REF+'\n',encoding='utf-8')
