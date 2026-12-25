"""Copy the original mini program and make the service restriction visible per model."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parent
REF='a4ec09ccd29c48baee47b8a745217f01018d8ab8'
def main():
    paths=subprocess.check_output(['git','ls-tree','-r','--name-only',REF,'miniprogram/'],cwd=ROOT).decode().splitlines()
    for tag in ('Base','Parity','Zone'):
        d=ROOT/'comparison/full-system'/tag
        for p in paths:
            out=d/p
            out.parent.mkdir(parents=True,exist_ok=True)
            data=subprocess.check_output(['git','show',f'{REF}:{p}'],cwd=ROOT)
            if p in ('miniprogram/cabin_scene.py','miniprogram/README.md'):
                data=data.replace(b'DormCampusSchedule.alp',f'Full{tag}.alp'.encode())
            out.write_bytes(data)
        p=d/'miniprogram/app/pages/home/view-state.js'
        s=p.read_text('utf8')
        edits=[
            ("const JOURNEY_MODES = ['A', 'B', 'C', 'stairs']",f"const JOURNEY_MODES = ['A', 'B', 'C', 'stairs']\nconst SERVICE_POLICY = '{tag}'\n\nfunction requiredCar(profile) {{\n  const floor = Math.max(profile.floor, profile.destination)\n  if (floor <= 2 || SERVICE_POLICY === 'Base') return null\n  return SERVICE_POLICY === 'Parity' ? (floor % 2 ? 'A' : 'B') : (floor >= 8 ? 'A' : 'B')\n}}"),
            ('function carView(car, approach, freightOpen, usesSecondFloor) {','function carView(car, approach, freightOpen, usesSecondFloor, assignedCar) {'),
            ('const canBoard = !outOfService && (!freight || (freightOpen && !usesSecondFloor))','const policyBlocked = !freight && assignedCar && car.id !== assignedCar\n  const canBoard = !outOfService && !policyBlocked && (!freight || (freightOpen && !usesSecondFloor))'),
            ("const serviceNote = !freight ? '' : usesSecondFloor","const serviceNote = policyBlocked ? '当前分流方案不服务该行程' : !freight ? '' : usesSecondFloor"),
            ("availability: outOfService ? STATES.FAILED : !canBoard ?","availability: policyBlocked ? '分流限制' : outOfService ? STATES.FAILED : !canBoard ?"),
            ('carView(car, here.approaches[index], frame.freightOpen, usesSecondFloor)','carView(car, here.approaches[index], frame.freightOpen, usesSecondFloor, requiredCar(profile))'),
            ('const legacyRecommendation = !atDestination && !frame.stale && cars[chosen]','const legacyRecommendation = !atDestination && !frame.stale && cars[chosen] && !cars[chosen].availability ? cars[chosen] : null')]
        for old,new in edits:
            assert s.count(old)==1,old
            s=s.replace(old,new)
        p.write_text(s,encoding='utf8')
        print(tag,'mini program ready')
if __name__=='__main__':
    main()
