const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
let n=0;
for(const tag of ['Base','Parity','Zone']){
  const dir=path.join(__dirname,tag);
  const {viewState}=require(path.join(dir,'miniprogram/app/pages/home/view-state.js'));
  const frame=JSON.parse(fs.readFileSync(path.join(dir,'.lift_mobile/live.json'),'utf8'));
  assert.equal(frame.phoneInfluence,true);
  frame.stale=false;
  for(let floor=1;floor<=12;floor++)for(let destination=1;destination<=12;destination++){
    const state=viewState(frame,{floor,destination});
    const high=Math.max(floor,destination);
    if(tag!=='Base' && high>2 && floor!==destination){
      const required=tag==='Parity'?(high%2?'A':'B'):(high>=8?'A':'B');
      const forbidden=required==='A'?'B':'A';
      const option=state.journeyOptions.find(x=>x.id===forbidden);
      assert.equal(option.totalSeconds,null);
      assert.equal(state.cars.find(x=>x.id===forbidden).availability,'分流限制');
      assert.notEqual(state.recommendedId,forbidden);
      const journey=frame.floors[floor-1].journeys[destination-1];
      assert.equal(journey[forbidden==='A'?1:2],null);
    }
    n++;
  }
}
console.log('Passed',n,'route UI / native snapshot checks');
